# research_lab.py
import os
import numpy as np
import pandas as pd
import config
from market_lines import american_to_implied_prob
from project import build_base_pmf, get_nhl_empirical_probs, tilt_pmf_to_mean


def run_w100_sweep():
    gd = pd.read_csv(os.path.join(config.DATA_DIR, "graded_predictions.csv"))
    mkt = pd.read_csv(os.path.join(config.DATA_DIR, "market_lines.csv"))
    feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
    base_pmf = build_base_pmf(feat[feat["season"] >= 2021]["sportsbook_total_goals"].dropna())

    y_col = "settlement_total_goals" if "settlement_total_goals" in gd.columns else "actual_total_goals"
    gd["y"] = pd.to_numeric(gd[y_col], errors="coerce")
    gd["fair_base"] = pd.to_numeric(gd["fair_total"], errors="coerce")
    gd["fair_goalie_040"] = pd.to_numeric(gd["fair_total_goalie"], errors="coerce")
    gd["fair_goalie_100"] = gd["fair_base"] + 2.5 * (gd["fair_goalie_040"] - gd["fair_base"])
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

    bm = gd.dropna(subset=["y", "fair_goalie_100", "bk", "oo", "uo"]).copy()

    lines = [
        f"# Goalies w=1.00 + Market Blend & Vig Sweep ({len(bm)} Games w/ Book & Vig)",
        "",
        "| Spec | Plays | W-L-P | Win % | Units | ROI % | Brier vs Book |",
        "|:---|---:|:---|---:|---:|---:|---:|",
    ]

    def sim(label, g_col, alpha, buf, min_prob=0.555, min_edge=0.30):
        w, l, p, units = 0, 0, 0, 0.0
        briers = []
        for _, r in bm.iterrows():
            mod = float(r[g_col])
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
            req_o = max(min_prob, be_o + buf)
            req_u = max(min_prob, be_u + buf)

            pick, odds = None, None
            if po >= req_o and (mod - bk) >= min_edge:
                pick, odds = "OVER", float(r["oo"])
            elif pu >= req_u and (bk - mod) >= min_edge:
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

    sim("Old w=0.40 · a=1.00 · buf=3%", "fair_goalie_040", 1.00, 0.03)
    for alpha in (1.00, 0.85, 0.75):
        for buf in (0.03, 0.04, 0.05):
            sim(f"Goalies w=1.00 · a={alpha:.2f} · buf={round(buf*100)}%", "fair_goalie_100", alpha, buf)

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_w100_sweep())
