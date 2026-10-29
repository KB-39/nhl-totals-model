# model.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
import os
import config

MIN_BLEND_OBS = 600

def _closing_lines(test, odds_full, sched):
    """Last pre-puck DraftKings/FanDuel total per game. Returns {game_id: total}."""
    out = {}
    if odds_full.empty or sched.empty:
        return out
    odds_full = odds_full.copy()
    odds_full['retrieved_dt'] = pd.to_datetime(odds_full['retrieved_at_utc'], utc=True)
    odds_full['total'] = pd.to_numeric(odds_full['total'], errors='coerce')
    odds_close = odds_full[odds_full['sportsbook'].isin(['draftkings', 'fanduel'])].dropna(subset=['total'])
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
            out[gid] = float(pre.iloc[-1]['total'])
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
            "obs": 0, "line_rmse": None, "model_rmse": None, "blend50_rmse": None,
            "blend_slope": None, "blend_ci": [None, None], "blend_used": False,
        }
        closing = _closing_lines(test, odds_full, sched)
        if closing:
            test['closing_line'] = test['gameId'].astype(str).map(closing)
            mdf = test.dropna(subset=['closing_line'])
            n = len(mdf)
            market["obs"] = n
            if n >= 2:
                y_mdf = mdf['actual_total_goals'].values
                line = mdf['closing_line'].values
                mp = mdf['model_pred'].values
                rm = lambda p: float(np.sqrt(np.mean((y_mdf - p) ** 2)))
                market["line_rmse"] = rm(line)
                market["model_rmse"] = rm(mp)
                market["blend50_rmse"] = rm(0.5 * mp + 0.5 * line)

                def slope(idx):
                    x = (mp - line)[idx]
                    t = (y_mdf - line)[idx]
                    xc = x - x.mean()
                    denom = float((xc ** 2).sum())
                    return float((xc * (t - t.mean())).sum() / denom) if denom > 0 else 0.0

                all_idx = np.arange(n)
                market["blend_slope"] = slope(all_idx)
                rng = np.random.default_rng(42)
                boots = [slope(rng.integers(0, n, n)) for _ in range(1000)]
                market["blend_ci"] = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]
                market["blend_used"] = n >= MIN_BLEND_OBS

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
- **Games with a DK/FD closing total:** {market['obs']}
- **Closing line RMSE:** {r4(market['line_rmse'])}
- **Model RMSE:** {r4(market['model_rmse'])}
- **50/50 blend RMSE:** {r4(market['blend50_rmse'])}
- **Fitted model weight (actual - line on model - line):** {r4(market['blend_slope'])}
- **95% bootstrap CI on that weight:** [{r4(market['blend_ci'][0]) if market['blend_ci'][0] is not None else 'N/A'}, {r4(market['blend_ci'][1]) if market['blend_ci'][1] is not None else 'N/A'}]
- **Weight used in predict.py:** {'fitted' if market['blend_used'] else f'fixed 0.50 until >= {MIN_BLEND_OBS} games'}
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
            "blend_slope": r4(market["blend_slope"]),
            "accepted": benchmark_passed,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e), "accepted": False}


if __name__ == "__main__":
    import json
    print(json.dumps(fit_and_evaluate(), indent=2))
