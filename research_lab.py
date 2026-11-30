# research_lab.py
import os
import numpy as np
import pandas as pd
import config
from market_lines import american_to_implied_prob
from project import build_base_pmf, get_nhl_empirical_probs, tilt_pmf_to_mean


def run_calibration_and_market_audit():
    gd = pd.read_csv(os.path.join(config.DATA_DIR, "graded_predictions.csv"))
    mkt = pd.read_csv(os.path.join(config.DATA_DIR, "market_lines.csv"))
    feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
    base_pmf = build_base_pmf(feat[feat["season"] >= 2021]["sportsbook_total_goals"].dropna())

    y_col = "settlement_total_goals" if "settlement_total_goals" in gd.columns else "actual_total_goals"
    gd["y"] = pd.to_numeric(gd[y_col], errors="coerce")
    gd["fair_base"] = pd.to_numeric(gd["fair_total"], errors="coerce")
    gd["fair_goalie"] = pd.to_numeric(gd["fair_total_goalie"], errors="coerce")
    gd["fair_final"] = pd.to_numeric(gd.get("fair_total_final"), errors="coerce")
    gd["bk"] = pd.to_numeric(gd.get("book_line"), errors="coerce")
    gd["oo"] = pd.to_numeric(gd.get("over_odds"), errors="coerce")
    gd["uo"] = pd.to_numeric(gd.get("under_odds"), errors="coerce")

    mkt["bk_m"] = pd.to_numeric(mkt["book_line"], errors="coerce")
    mkt["oo_m"] = pd.to_numeric(mkt.get("over_odds"), errors="coerce")
    mkt["uo_m"] = pd.to_numeric(mkt.get("under_odds"), errors="coerce")
    mkt_dedup = mkt[["game_date", "away_team", "home_team", "bk_m", "oo_m", "uo_m"]].drop_duplicates(
        ["game_date", "away_team", "home_team"], keep="last"
    )
    gd = gd.merge(mkt_dedup, on=["game_date", "away_team", "home_team"], how="left")
    gd["bk"] = gd["bk"].fillna(gd["bk_m"])
    gd["oo"] = gd["oo"].fillna(gd["oo_m"])
    gd["uo"] = gd["uo"].fillna(gd["uo_m"])

    lines = ["# Live 102-Game Goalie & Market-Blend Audit", ""]

    # 1. All rows where goalie delta was applied (fair_base != fair_goalie)
    g_sub = gd.dropna(subset=["y", "fair_base", "fair_goalie"]).copy()
    g_active = g_sub[(g_sub["fair_base"] - g_sub["fair_goalie"]).abs() > 1e-6].copy()
    if len(g_active) >= 15:
        # fair_goalie = fair_base - 0.40 * net_gsax => implied -net_gsax = (fair_goalie - fair_base) / 0.40
        x = ((g_active["fair_goalie"] - g_active["fair_base"]) / 0.40).values
        resid = (g_active["y"] - g_active["fair_base"]).values
        xm = np.column_stack([np.ones(len(x)), x])
        coef, _, _, _ = np.linalg.lstsq(xm, resid, rcond=None)
        inter, slope = float(coef[0]), float(coef[1])
        s2 = float(np.sum((resid - xm @ coef) ** 2)) / max(1, len(g_active) - 2)
        se = float(np.sqrt(max(0.0, (s2 * np.linalg.pinv(xm.T @ xm))[1, 1])))
        lines += [
            f"## 1. Goalie Transfer Weight Across {len(g_active)} Active-Goalie Games",
            f"- **Empirical Transfer Weight (currently `0.40`):** **`{slope:.3f} ± {se:.3f}`** (intercept `{inter:+.3f}`)",
            f"- **RMSE (w=0.00):** {np.sqrt(np.mean(resid ** 2)):.4f} | **RMSE (w=0.40):** {np.sqrt(np.mean((resid - 0.40 * x) ** 2)):.4f} | **RMSE (w=0.80):** {np.sqrt(np.mean((resid - 0.80 * x) ** 2)):.4f} | **RMSE (w=1.00):** {np.sqrt(np.mean((resid - 1.00 * x) ** 2)):.4f}",
            "",
        ]

    # 2. Simulated betting & Brier across all games with live market line & odds
    bm = gd.dropna(subset=["y", "fair_goalie", "bk", "oo", "uo"]).copy()
    lines += [
        f"## 2. Simulated Decision Audit ({len(bm)} Games w/ Book Line & Vig)",
        "",
        "| Spec (`alpha * Model + (1-alpha) * Book`) | Plays | W-L-P | Win % | Units | ROI % | Brier vs Book |",
        "|:---|---:|:---|---:|---:|---:|---:|",
    ]

    def sim_spec(label, use_skaters, alpha, min_raw_edge=0.30, buf=0.03):
        w, l, p, units = 0, 0, 0, 0.0
        briers = []
        for _, r in bm.iterrows():
            mod = float(r["fair_final"]) if (use_skaters and pd.notna(r["fair_final"])) else float(r["fair_goalie"])
            bk = float(r["bk"])
            post = alpha * mod + (1.0 - alpha) * bk
            pmf = tilt_pmf_to_mean(base_pmf, post)
            bo, bu, _ = get_nhl_empirical_probs(pmf, bk)
            dec = bo + bu
            if dec <= 0:
                continue
            po, pu = bo / dec, bu / dec
            y = float(r["y"])
            if y != bk:
                briers.append(((1.0 if y > bk else 0.0) - po) ** 2)

            be_o = american_to_implied_prob(float(r["oo"]))
            be_u = american_to_implied_prob(float(r["uo"]))
            req_o = max(0.555, be_o + buf)
            req_u = max(0.555, be_u + buf)

            pick, odds = None, None
            if po >= req_o and (mod - bk) >= min_raw_edge:
                pick, odds = "OVER", float(r["oo"])
            elif pu >= req_u and (bk - mod) >= min_raw_edge:
                pick, odds = "UNDER", float(r["uo"])

            if pick:
                if y == bk:
                    p += 1
                elif (pick == "OVER" and y > bk) or (pick == "UNDER" and y < bk):
                    w += 1
                    units += (100.0 / abs(odds)) if odds < 0 else (odds / 100.0)
                else:
                    l += 1
                    units -= 1.0

        n_dec = w + l
        wp = round(w / n_dec * 100, 1) if n_dec else 0.0
        roi = round(units / n_dec * 100, 1) if n_dec else 0.0
        br = float(np.mean(briers)) if briers else 0.0
        lines.append(f"| {label} | {n_dec + p} | {w}-{l}-{p} | {wp}% | {units:+.2f}u | {roi:+.1f}% | {br:.5f} |")

    for use_sk, sk_lbl in [(True, "Goalie+Skater"), (False, "Goalie Only (No Skaters)")]:
        for alpha in (1.00, 0.65, 0.50, 0.35):
            sim_spec(f"{sk_lbl} · a={alpha:.2f} (edge>=0.30)", use_sk, alpha, 0.30, 0.03)
        sim_spec(f"{sk_lbl} · a=0.50 (edge>=0.50)", use_sk, 0.50, 0.50, 0.03)

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_calibration_and_market_audit())
