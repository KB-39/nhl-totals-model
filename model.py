# model.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
import os
import config
from betting import remove_vig_multiplicative

MIN_BLEND_OBS = 600

def _closing_lines(test, odds_full, sched):
    """Last pre-puck DraftKings/FanDuel quote per game. Returns {game_id: (total, over_price, under_price)}."""
    out = {}
    if odds_full.empty or sched.empty:
        return out
    odds_full = odds_full.copy()
    odds_full['retrieved_dt'] = pd.to_datetime(odds_full['retrieved_at_utc'], utc=True)
    for c in ['total', 'over_price', 'under_price']:
        odds_full[c] = pd.to_numeric(odds_full[c], errors='coerce')
    odds_close = odds_full[odds_full['sportsbook'].isin(['draftkings', 'fanduel'])].dropna(subset=['total', 'over_price', 'under_price'])
    sched = sched.copy()
    sched['game_id'] = sched['game_id'].astype(str)
    sched_map = sched.set_index('game_id')['start_time_utc'].to_dict()
    
    for _, row in test.iterrows():
        gid = str(row['gameId'])
        start_str = sched_map.get(gid)
        if not start_str or pd.isna(start_str):
            continue
        try:
            start_dt = pd.to_datetime(start_str, utc=True)
        except Exception:
            continue
        pre = odds_close[
            (odds_close['away_team'] == row['away_team']) &
            (odds_close['home_team'] == row['home_team']) &
            (odds_close['retrieved_dt'] < start_dt)
        ].sort_values('retrieved_dt')
        if not pre.empty:
            last = pre.iloc[-1]
            out[gid] = (float(last['total']), float(last['over_price']), float(last['under_price']))
    return out

def fit_and_evaluate():
    try:
        in_path = os.path.join(config.DATA_DIR, "model_features.csv")
        df = pd.read_csv(in_path)

        odds_path = os.path.join(config.DATA_DIR, "odds_snapshots.csv")
        odds_full = pd.read_csv(odds_path) if os.path.exists(odds_path) else pd.DataFrame()
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        sched = pd.read_csv(sched_path) if os.path.exists(sched_path) else pd.DataFrame()

        features = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']
        if 'away_proj_fxGF' not in df.columns:
            features = ['away_proj_xGF', 'home_proj_xGF', 'away_proj_xGA', 'home_proj_xGA']

        df = df.dropna(subset=features + ['actual_total_goals', 'season', 'game_date'])
        df['season'] = df['season'].astype(int)
        df['game_date'] = pd.to_datetime(df['game_date'])

        holdout_seasons = [2024, 2025, 2026]
        train_seasons = [2021, 2022, 2023]

        train = df[df['season'].isin(train_seasons)].copy()
        test = df[df['season'].isin(holdout_seasons)].copy()

        X_train, y_train = train[features], train['actual_total_goals']
        X_test, y_test = test[features], test['actual_total_goals']

        # Trailing prior-season baseline (S-1)
        season_means = df.groupby('season')['actual_total_goals'].mean().to_dict()
        test['baseline_pred'] = test['season'].apply(lambda s: season_means.get(s - 1, y_train.mean()))
        baseline_rmse = float(np.sqrt(mean_squared_error(y_test, test['baseline_pred'])))

        model = Ridge(alpha=1.0)
        model.fit(X_train, y_train)

        test['model_pred'] = model.predict(X_test)
        model_rmse = float(np.sqrt(mean_squared_error(y_test, test['model_pred'])))
        rmse_improvement_pct = ((baseline_rmse - model_rmse) / baseline_rmse) * 100.0
        corr = float(np.corrcoef(test['model_pred'], y_test)[0, 1])

        # ---- Closing-line benchmark (same games for every comparison) ----
        market = {
            "obs": 0, "line_rmse": None, "model_rmse": None,
            "beta": None, "beta_se": None, "beta_ci": [None, None], "signal_sd": None,
            "games_for_power": None, "beta_usable": False,
            "beta_inc": None, "beta_inc_se": None, "beta_inc_ci": [None, None], "signal_inc_sd": None,
            "games_for_power_inc": None,
        }
        closing = _closing_lines(test, odds_full, sched)
        if closing:
            test['closing_line'] = test['gameId'].astype(str).map(lambda g: closing.get(g, (np.nan,))[0])
            test['closing_over'] = test['gameId'].astype(str).map(lambda g: closing.get(g, (np.nan, np.nan))[1])
            test['closing_under'] = test['gameId'].astype(str).map(lambda g: closing.get(g, (np.nan, np.nan, np.nan))[2])
            mdf = test.dropna(subset=['closing_line', 'closing_over', 'closing_under'])
            n = len(mdf)
            market["obs"] = n
            if n >= 2:
                y = mdf['actual_total_goals'].values
                line = mdf['closing_line'].values
                mp = mdf['model_pred'].values
                rm = lambda p: float(np.sqrt(np.mean((y - p) ** 2)))
                market["line_rmse"] = rm(line)
                market["model_rmse"] = rm(mp)

                # Data-derived logit shift: logit P(over) = logit(market no-vig, conditional) + beta * (model - line)
                keep = y != line  # pushes carry no over/under information
                offs, sigs, wins = [], [], []
                for yy, ll, mm, po, pu in zip(y[keep], line[keep], mp[keep], mdf['closing_over'].values[keep], mdf['closing_under'].values[keep]):
                    nv_o, nv_u = remove_vig_multiplicative(po, pu)
                    cm = nv_o / (nv_o + nv_u)
                    cm = min(max(cm, 0.01), 0.99)
                    offs.append(np.log(cm / (1.0 - cm)))
                    sigs.append(mm - ll)
                    wins.append(1.0 if yy > ll else 0.0)
                offs, sigs, wins = np.array(offs), np.array(sigs), np.array(wins)

                def fit_beta(o_, s_, w_):
                    b = 0.0
                    h = 1e-9
                    for _ in range(50):
                        p_ = 1.0 / (1.0 + np.exp(-(o_ + b * s_)))
                        g_ = float(((w_ - p_) * s_).sum())
                        h = float((p_ * (1.0 - p_) * s_ ** 2).sum())
                        if h <= 1e-12:
                            break
                        step = g_ / h
                        b += step
                        if abs(step) < 1e-8:
                            break
                    return b, (1.0 / np.sqrt(h) if h > 1e-12 else float('nan'))

                m_n = len(offs)
                if m_n >= 10:
                    beta, se = fit_beta(offs, sigs, wins)
                    rng = np.random.default_rng(42)
                    boots = []
                    for _ in range(500):
                        idx = rng.integers(0, m_n, m_n)
                        boots.append(fit_beta(offs[idx], sigs[idx], wins[idx])[0])
                    market["beta"] = float(beta)
                    market["beta_se"] = float(se)
                    market["beta_ci"] = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]
                    market["signal_sd"] = float(np.std(sigs))
                    # Games needed to detect a true beta of 0.30 with ~80% power (needs beta/SE ~ 2.8)
                    target_se = 0.30 / 2.8
                    market["games_for_power"] = int(np.ceil(m_n * (se / target_se) ** 2)) if se == se else None

                    # Incremental signal: the part of (model - line) NOT explained by the line level itself.
                    # This is the model's own information beyond the market. Fit on the same games.
                    lines_kept = line[keep]
                    slope_, icpt_ = np.polyfit(lines_kept, mp[keep], 1)
                    inc_sigs = mp[keep] - (icpt_ + slope_ * lines_kept)
                    beta_i, se_i = fit_beta(offs, inc_sigs, wins)
                    boots_i = []
                    for _ in range(500):
                        idx = rng.integers(0, m_n, m_n)
                        boots_i.append(fit_beta(offs[idx], inc_sigs[idx], wins[idx])[0])
                    market["beta_inc"] = float(beta_i)
                    market["beta_inc_se"] = float(se_i)
                    market["beta_inc_ci"] = [float(np.percentile(boots_i, 2.5)), float(np.percentile(boots_i, 97.5))]
                    market["signal_inc_sd"] = float(np.std(inc_sigs))
                    market["games_for_power_inc"] = int(np.ceil(m_n * (se_i / target_se) ** 2)) if se_i == se_i else None
                    # Only the incremental (model-beyond-line) coefficient can justify turning the shift on
                    market["beta_usable"] = bool(m_n >= MIN_BLEND_OBS and market["beta_inc_ci"][0] > 0.0)

        # ---- Weekly block bootstrap vs prior-season baseline ----
        test['week'] = test['game_date'].dt.to_period('W')
        week_stats = test.groupby('week').apply(
            lambda x: pd.Series({
                'base_se': ((x['actual_total_goals'] - x['baseline_pred']) ** 2).sum(),
                'model_se': ((x['actual_total_goals'] - x['model_pred']) ** 2).sum(),
                'n': len(x)
            })
        )

        np.random.seed(42)
        boot_improvements = []
        for _ in range(1000):
            boot_sample = week_stats.sample(n=len(week_stats), replace=True)
            boot_base_mse = boot_sample['base_se'].sum() / boot_sample['n'].sum()
            boot_model_mse = boot_sample['model_se'].sum() / boot_sample['n'].sum()
            boot_imp = ((np.sqrt(boot_base_mse) - np.sqrt(boot_model_mse)) / np.sqrt(boot_base_mse)) * 100.0
            boot_improvements.append(boot_imp)

        ci_lower = float(np.percentile(boot_improvements, 2.5))
        ci_upper = float(np.percentile(boot_improvements, 97.5))

        coeffs = {k: round(float(v), 4) for k, v in zip(features, model.coef_)}
        coeffs['intercept'] = round(float(model.intercept_), 4)

        os.makedirs(config.DATA_DIR, exist_ok=True)
        test.to_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"), index=False)

        benchmark_passed = (rmse_improvement_pct > 0.0) and (ci_lower > 0.0)

        # Write the independent market benchmark report
        r4 = lambda v: 'N/A' if v is None else round(v, 4)
        report = f"""# Closing-Line Benchmark (same games for every row)
- **Games with a DK/FD closing quote:** {market['obs']}
- **Closing line RMSE:** {r4(market['line_rmse'])}
- **Model RMSE:** {r4(market['model_rmse'])}

## Logit-shift coefficient (data-derived)
Two versions. The first matches how predict.py defines its signal (model - line). It is mostly the line level itself, so it measures "do totals revert toward the league mean", not model skill. The second removes the line-level part and measures only what the model adds beyond the market.

- **Signal = model - line.** beta {r4(market['beta'])} (SE {r4(market['beta_se'])}), 95% CI [{r4(market['beta_ci'][0])}, {r4(market['beta_ci'][1])}], signal SD {r4(market['signal_sd'])} goals, games for ~80% power at true beta 0.30: {market['games_for_power'] if market['games_for_power'] is not None else 'N/A'}
- **Signal = model beyond the line (incremental).** beta {r4(market['beta_inc'])} (SE {r4(market['beta_inc_se'])}), 95% CI [{r4(market['beta_inc_ci'][0])}, {r4(market['beta_inc_ci'][1])}], signal SD {r4(market['signal_inc_sd'])} goals, games for ~80% power at true beta 0.30: {market['games_for_power_inc'] if market['games_for_power_inc'] is not None else 'N/A'}
- **beta used in predict.py:** LOGIT_BETA = 0.0 (hardcoded). Change it only with >= {MIN_BLEND_OBS} games AND an incremental-signal CI lower bound above 0. Usable now: {market['beta_usable']}
"""
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "market_benchmark.md"), "w") as f:
            f.write(report)

        return {
            "status": "GREEN",
            "train_rows": len(train),
            "test_rows": len(test),
            "training_seasons": train_seasons,
            "baseline_rmse": round(baseline_rmse, 4),
            "model_rmse": round(model_rmse, 4),
            "improvement_pct": round(rmse_improvement_pct, 2),
            "ci_lower": round(ci_lower, 2),
            "ci_upper": round(ci_upper, 2),
            "holdout_correlation": round(corr, 4),
            "coeffs": coeffs,
            "market_obs": market["obs"],
            "closing_line_rmse": r4(market["line_rmse"]),
            "market_model_rmse": r4(market["model_rmse"]),
            "logit_beta_vs_line": r4(market["beta"]),
            "logit_beta_vs_line_ci": [r4(market["beta_ci"][0]), r4(market["beta_ci"][1])],
            "logit_beta_incremental": r4(market["beta_inc"]),
            "logit_beta_incremental_ci": [r4(market["beta_inc_ci"][0]), r4(market["beta_inc_ci"][1])],
            "games_for_power_incremental": market["games_for_power_inc"],
            "accepted": benchmark_passed,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e), "accepted": False}


if __name__ == "__main__":
    import json
    print(json.dumps(fit_and_evaluate(), indent=2))
