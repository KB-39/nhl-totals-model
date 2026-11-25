# historical_backtest.py
import os
import numpy as np
import pandas as pd
from scipy.optimize import brentq
import config

MAX_GOALS = 15


def _build_base_pmf(totals):
    k = np.clip(np.asarray(totals).astype(int), 0, MAX_GOALS)
    pmf = np.bincount(k, minlength=MAX_GOALS + 1).astype(float)
    pmf += 0.5
    return pmf / pmf.sum()


def _tilt_pmf_to_mean(base_pmf, target_mean):
    g = np.arange(len(base_pmf))
    centered = g - float(g @ base_pmf)

    def mean_at(t):
        w = base_pmf * np.exp(t * centered)
        w /= w.sum()
        return float(w @ g)

    t = brentq(lambda x: mean_at(x) - target_mean, -3.0, 3.0)
    w = base_pmf * np.exp(t * centered)
    return w / w.sum()


def _prob_over(pmf, thresh):
    k = int(np.floor(thresh))
    return float(pmf[k + 1:].sum())


def _brier(y_bin, p):
    return float(np.mean((y_bin - p) ** 2))


def _logloss(y_bin, p):
    pc = np.clip(p, 1e-6, 1.0 - 1e-6)
    return float(-np.mean(y_bin * np.log(pc) + (1.0 - y_bin) * np.log(1.0 - pc)))


def _tercile_table(df, thresh, label):
    lines = [f"\n## Threshold: {label} Goals (Sportsbook Settlement)", ""]
    base_over = (df["actual"] > thresh).mean() * 100
    lines.append(f"- **Base rate (all games) Over {label}:** {round(base_over, 1)}%")
    lines.append(f"- **Base rate Under {label}:** {round(100 - base_over, 1)}%")
    lines.append("")

    q_bins = pd.qcut(df["fair"], 3, labels=False, duplicates="drop")
    if q_bins.nunique() < 3:
        lines.append("- *Insufficient unique `fair_total` values for 3 distinct terciles.*")
        return lines

    groups = q_bins.map({0: "Low third", 1: "Middle third", 2: "High third"})
    lines.append(f"| Model fair_total group | Games | Avg fair_total | Avg settled total | Over {label} hit % |")
    lines.append("|---|---|---|---|---|")
    rates = {}
    for g in ["Low third", "Middle third", "High third"]:
        sub = df[groups == g]
        rates[g] = (sub["actual"] > thresh).astype(float).values
        lines.append(
            f"| {g} | {len(sub)} | {sub['fair'].mean():.2f} | {sub['actual'].mean():.2f} | "
            f"{(sub['actual'] > thresh).mean() * 100:.1f} |"
        )
    hi, lo = rates["High third"], rates["Low third"]
    diff = (hi.mean() - lo.mean()) * 100
    rng = np.random.default_rng(42)
    boots = []
    for _ in range(1000):
        a = rng.choice(hi, len(hi))
        b = rng.choice(lo, len(lo))
        boots.append((a.mean() - b.mean()) * 100)
    ci = np.percentile(boots, [2.5, 97.5])
    lines.append("")
    lines.append(
        f"- **High third minus Low third (Over {label} hit %):** {diff:+.1f} points "
        f"(95% bootstrap CI [{ci[0]:+.1f}, {ci[1]:+.1f}])"
    )
    return lines


def _calibration_table(df, pred_col, y_bin_col, title):
    lines = [f"\n## Probability Calibration: {title}", ""]
    p = df[pred_col].values
    y = df[y_bin_col].values
    base_p = np.full_like(p, y.mean())

    b_model, b_base = _brier(y, p), _brier(y, base_p)
    ll_model, ll_base = _logloss(y, p), _logloss(y, base_p)
    lines.append(f"- **Model Brier:** {b_model:.5f} vs **Base Rate Brier:** {b_base:.5f} (diff: {b_model - b_base:+.5f})")
    lines.append(f"- **Model Log Loss:** {ll_model:.5f} vs **Base Rate Log Loss:** {ll_base:.5f} (diff: {ll_model - ll_base:+.5f})")
    lines.append("")
    lines.append("| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |")
    lines.append("|---|---:|---:|---:|---:|")

    bins = [0.0, 0.50, 0.525, 0.555, 0.58, 0.60, 1.0]
    labels = ["<50.0%", "50.0-52.5%", "52.5-55.5%", "55.5-58.0%", "58.0-60.0%", "60.0%+"]
    buckets = pd.cut(df[pred_col], bins=bins, labels=labels, include_lowest=True)
    for lbl in labels:
        sub = df[buckets == lbl]
        if sub.empty:
            continue
        ap = sub[pred_col].mean() * 100.0
        ah = sub[y_bin_col].mean() * 100.0
        lines.append(f"| {lbl} | {len(sub)} | {ap:.1f}% | {ah:.1f}% | {ah - ap:+.1f}% |")
    return lines


def _goalie_residual_audit(holdout):
    """
    Out-of-sample 2026 audit using pre-puck-drop DFO snapshots and strictly
    pre-2026 MoneyPuck goalie priors (2022-2025) with full OLS intercept.
    """
    lines = ["\n## Empirical Goalie Transfer Audit (2026 Out-of-Sample)", ""]
    dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
    sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
    if not (os.path.exists(dfo_path) and os.path.exists(sched_path)):
        lines.append("- *Skipped: missing dfo_snapshots.csv or schedule.csv.*")
        return lines

    try:
        from goalies import _fetch_mp_season, _derive_empirical_bayes_k, lookup_goalie_gsax

        pre_seasons = {}
        for yr in ["2022", "2023", "2024", "2025"]:
            df_yr, _ = _fetch_mp_season(yr)
            if df_yr is not None and not df_yr.empty:
                pre_seasons[yr] = df_yr

        if not pre_seasons:
            lines.append("- *Skipped: pre-2026 MoneyPuck goalie priors unavailable.*")
            return lines

        k_mins = _derive_empirical_bayes_k(pre_seasons) or 9189.3
        pre_ratings = {}
        for yr in sorted(pre_seasons.keys()):
            for _, r in pre_seasons[yr].iterrows():
                nm = r["name_clean"]
                m = float(r["icetime_mins"])
                rate = float(r["raw_gsax"]) / (m / 60.0)
                prior = pre_ratings.get(nm, 0.0)
                pre_ratings[nm] = ((m * rate) + (k_mins * prior)) / (m + k_mins)

        dfo = pd.read_csv(dfo_path)
        dfo["retrieved_dt"] = pd.to_datetime(dfo["retrieved_at_utc"], utc=True, errors="coerce")
        dfo["game_date_str"] = dfo["game_date"].astype(str)

        sched = pd.read_csv(sched_path)
        sched["game_id"] = pd.to_numeric(sched["game_id"], errors="coerce")
        sched["start_dt"] = pd.to_datetime(sched["start_time_utc"], utc=True, errors="coerce")

        h26 = holdout[holdout["season"] == 2026].copy()
        h26["gameId"] = pd.to_numeric(h26["gameId"], errors="coerce")
        h26 = h26.merge(sched[["game_id", "start_dt"]], left_on="gameId", right_on="game_id", how="inner")
        if h26.empty:
            lines.append("- *No matched 2026 holdout games yet.*")
            return lines

        rows = []
        for _, g in h26.iterrows():
            start_dt = g["start_dt"]
            gd = str(g["game_date"])[:10]
            if pd.isna(start_dt):
                continue
            valid_dfo = dfo[(dfo["retrieved_dt"] < start_dt) & (dfo["game_date_str"] == gd)]
            da = valid_dfo[valid_dfo["team"] == g["away_team"]].sort_values("retrieved_at_utc").tail(1)
            dh = valid_dfo[valid_dfo["team"] == g["home_team"]].sort_values("retrieved_at_utc").tail(1)
            if da.empty or dh.empty:
                continue
            sa = str(da["status"].values[0]).upper()
            sh = str(dh["status"].values[0]).upper()
            na = str(da["goalie_name"].values[0]).strip().upper()
            nh = str(dh["goalie_name"].values[0]).strip().upper()
            if sa not in ("CONFIRMED", "PROJECTED") or sh not in ("CONFIRMED", "PROJECTED"):
                continue
            if na == "UNKNOWN" or nh == "UNKNOWN":
                continue

            ag = lookup_goalie_gsax(da["goalie_name"].values[0], pre_ratings)
            hg = lookup_goalie_gsax(dh["goalie_name"].values[0], pre_ratings)
            rows.append({
                "y": float(g["sportsbook_total_goals"]),
                "base": float(g["model_pred"]),
                "net_gsax": ag + hg,
            })

        if len(rows) < 10:
            lines.append(f"- *Only {len(rows)} verified 2026 games matched so far; waiting for larger sample.*")
            return lines

        gdf = pd.DataFrame(rows)
        resid = (gdf["y"] - gdf["base"]).values
        x = (-gdf["net_gsax"]).values

        X_mat = np.column_stack([np.ones(len(x)), x])
        coef, _, _, _ = np.linalg.lstsq(X_mat, resid, rcond=None)
        intercept_w, emp_w = float(coef[0]), float(coef[1])
        y_hat = X_mat @ coef
        s2 = float(np.sum((resid - y_hat) ** 2)) / max(1, len(gdf) - 2)
        cov = s2 * np.linalg.pinv(X_mat.T @ X_mat)
        se_w = float(np.sqrt(max(0.0, cov[1, 1])))

        rmse_0 = float(np.sqrt(np.mean((gdf["y"] - gdf["base"]) ** 2)))
        rmse_040 = float(np.sqrt(np.mean((gdf["y"] - (gdf["base"] - 0.40 * gdf["net_gsax"])) ** 2)))
        rmse_emp = float(np.sqrt(np.mean((gdf["y"] - (gdf["base"] + intercept_w + emp_w * x)) ** 2)))

        lines.append(f"- **Pre-2026 EB Stabilization Constant:** `K = {round(k_mins, 1)}` mins")
        lines.append(f"- **Verified 2026 Games Analyzed:** {len(gdf)}")
        lines.append(f"- **Empirical Transfer Weight (OLS w/ intercept):** **{emp_w:.3f} ± {se_w:.3f}** (intercept: `{intercept_w:+.3f}`)")
        lines.append(f"- **RMSE (Weight=0.00 / No Goalies):** {rmse_0:.4f}")
        lines.append(f"- **RMSE (Weight=0.40 / Current):** {rmse_040:.4f}")
        lines.append(f"- **RMSE (OLS Fit w/ Intercept):** {rmse_emp:.4f}")
    except Exception as e:
        lines.append(f"- *Audit error: {e}*")
    return lines


def run_backtest_analysis():
    try:
        holdout = pd.read_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"))
        feat_df = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
        target_col = "sportsbook_total_goals" if "sportsbook_total_goals" in holdout.columns else "actual_total_goals"

        df = pd.DataFrame({
            "season": holdout["season"].astype(int),
            "actual": holdout[target_col].astype(float),
            "fair": holdout["model_pred"].astype(float),
        }).dropna().reset_index(drop=True)

        o55_probs = np.zeros(len(df))
        u65_probs = np.zeros(len(df))
        for s in sorted(df["season"].unique()):
            prior_y = feat_df[(feat_df["season"] >= 2021) & (feat_df["season"] < s)][target_col].dropna()
            base_pmf = _build_base_pmf(prior_y)
            mask = df["season"] == s
            for idx in df[mask].index:
                pmf_t = _tilt_pmf_to_mean(base_pmf, df.at[idx, "fair"])
                o55_probs[idx] = _prob_over(pmf_t, 5.5)
                u65_probs[idx] = 1.0 - _prob_over(pmf_t, 6.5)

        df["p_o55"] = o55_probs
        df["p_u65"] = u65_probs
        df["y_o55"] = (df["actual"] > 5.5).astype(float)
        df["y_u65"] = (df["actual"] < 6.5).astype(float)

        report = ["# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)", ""]
        report.append(f"**Total Games Scored:** {len(df)}")
        report.append(f"**Target:** `{target_col}`")
        report.append(f"**Overall Mean Absolute Error (MAE):** {round(np.mean(np.abs(df['fair'] - df['actual'])), 3)} goals")
        report.append(f"**Average settled total:** {round(df['actual'].mean(), 3)} | **Average fair_total:** {round(df['fair'].mean(), 3)}")

        report += _tercile_table(df, 5.5, "5.5")
        report += _tercile_table(df, 6.5, "6.5")
        report += _calibration_table(df, "p_o55", "y_o55", "Over 5.5")
        report += _calibration_table(df, "p_u65", "y_u65", "Under 6.5")
        report += _goalie_residual_audit(holdout)

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "historical_backtest.md")
        with open(out_path, "w") as f:
            f.write("\n".join(report))

        print(f"Success! Report written to {out_path}")
        return "GREEN"

    except Exception as e:
        print(f"Error: {e}")
        return "RED"


if __name__ == "__main__":
    run_backtest_analysis()
