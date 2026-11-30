# research_lab.py
import os
import numpy as np
import pandas as pd
import config


def run_live_postmortem():
    gd_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    mkt_path = os.path.join(config.DATA_DIR, "market_lines.csv")
    df = pd.read_csv(gd_path)
    y_col = "settlement_total_goals" if "settlement_total_goals" in df.columns else "actual_total_goals"
    df["y"] = pd.to_numeric(df[y_col], errors="coerce")
    df["fair_base"] = pd.to_numeric(df["fair_total"], errors="coerce")
    df["fair_goalie"] = pd.to_numeric(df["fair_total_goalie"], errors="coerce")
    df["fair_final"] = pd.to_numeric(df.get("fair_total_final"), errors="coerce")
    df["a_gsax"] = pd.to_numeric(df.get("away_gsax"), errors="coerce")
    df["h_gsax"] = pd.to_numeric(df.get("home_gsax"), errors="coerce")
    df["sk_delta"] = pd.to_numeric(df.get("skater_delta"), errors="coerce")
    df["bk"] = pd.to_numeric(df.get("book_line"), errors="coerce")

    if os.path.exists(mkt_path):
        mkt = pd.read_csv(mkt_path)
        mkt["bk_m"] = pd.to_numeric(mkt["book_line"], errors="coerce")
        df = df.merge(
            mkt[["game_date", "away_team", "home_team", "bk_m"]].drop_duplicates(["game_date", "away_team", "home_team"]),
            on=["game_date", "away_team", "home_team"],
            how="left",
        )
        df["bk"] = df["bk"].fillna(df["bk_m"])

    lines = ["# Live Logged Games Post-Mortem Audit", ""]

    # 1. Goalie OLS across all verified logged games
    gv = df[df["goalies_verified"].astype(str).str.lower() == "true"].dropna(subset=["y", "fair_base", "a_gsax", "h_gsax"]).copy()
    if len(gv) >= 10:
        x = (-(gv["a_gsax"] + gv["h_gsax"])).values
        resid = (gv["y"] - gv["fair_base"]).values
        xm = np.column_stack([np.ones(len(x)), x])
        coef, _, _, _ = np.linalg.lstsq(xm, resid, rcond=None)
        inter, slope = float(coef[0]), float(coef[1])
        s2 = float(np.sum((resid - xm @ coef) ** 2)) / max(1, len(gv) - 2)
        se = float(np.sqrt(max(0.0, (s2 * np.linalg.pinv(xm.T @ xm))[1, 1])))
        rmse_0 = float(np.sqrt(np.mean(resid ** 2)))
        rmse_04 = float(np.sqrt(np.mean((gv["y"] - gv["fair_goalie"]) ** 2)))
        rmse_10 = float(np.sqrt(np.mean((resid - 1.0 * x) ** 2)))
        lines += [
            f"## 1. Live Goalie Layer ({len(gv)} Verified Games)",
            f"- **Empirical Goalie Slope (with intercept `{inter:+.3f}`):** **`{slope:.3f} ± {se:.3f}`**",
            f"- **RMSE (w=0.00):** {rmse_0:.4f} | **RMSE (logged fair_goalie):** {rmse_04:.4f} | **RMSE (w=1.00):** {rmse_10:.4f}",
            "",
        ]

    # 2. Skater OLS across v4.0 games
    sv = df.dropna(subset=["y", "fair_goalie", "sk_delta"]).copy()
    if len(sv) >= 10:
        xs = sv["sk_delta"].values
        rs = (sv["y"] - sv["fair_goalie"]).values
        xm = np.column_stack([np.ones(len(xs)), xs])
        coef, _, _, _ = np.linalg.lstsq(xm, rs, rcond=None)
        inter_s, slope_s = float(coef[0]), float(coef[1])
        s2 = float(np.sum((rs - xm @ coef) ** 2)) / max(1, len(sv) - 2)
        se_s = float(np.sqrt(max(0.0, (s2 * np.linalg.pinv(xm.T @ xm))[1, 1])))
        rmse_nog = float(np.sqrt(np.mean(rs ** 2)))
        rmse_sk = float(np.sqrt(np.mean((sv["y"] - sv["fair_final"]) ** 2)))
        lines += [
            f"## 2. Live Skater Layer ({len(sv)} v4.0 Games)",
            f"- **Empirical Skater Multiplier on `skater_delta` (`0.50x` logged):** **`{slope_s:.3f} ± {se_s:.3f}`** (intercept `{inter_s:+.3f}`)",
            f"- **RMSE (+Goalies only):** {rmse_nog:.4f} | **RMSE (+Skaters):** {rmse_sk:.4f}",
            "",
        ]

    # 3. Model vs Market Line Comparison & Blend
    bm = df.dropna(subset=["y", "fair_goalie", "bk"]).copy()
    if not bm.empty:
        bm["model_use"] = bm["fair_final"].fillna(bm["fair_goalie"])
        rmse_mod = float(np.sqrt(np.mean((bm["y"] - bm["model_use"]) ** 2)))
        rmse_mkt = float(np.sqrt(np.mean((bm["y"] - bm["bk"]) ** 2)))
        lines += [
            f"## 3. Model vs. Market Line ({len(bm)} Games w/ Book Line)",
            f"- **Model RMSE:** `{rmse_mod:.4f}` | **Market `book_line` RMSE:** `{rmse_mkt:.4f}`",
            f"- **Avg Settled Total:** `{bm['y'].mean():.3f}` | **Avg Model:** `{bm['model_use'].mean():.3f}` | **Avg Book:** `{bm['bk'].mean():.3f}`",
            "",
            "| Model Weight (`alpha * Model + (1-alpha) * Book`) | RMSE |",
            "|---:|---:|",
        ]
        for a in (1.0, 0.75, 0.50, 0.35, 0.25, 0.0):
            blend = a * bm["model_use"] + (1.0 - a) * bm["bk"]
            lines.append(f"| {a:.2f} | {np.sqrt(np.mean((bm['y'] - blend) ** 2)):.4f} |")

        lines += ["", "### Breakdown by Book Line", "| Book Line | Games | Avg Actual | Avg Model | Over Hit % | Under Hit % |", "|---:|---:|---:|---:|---:|---:|"]
        for line_val, sub in bm.groupby("bk"):
            ov = (sub["y"] > line_val).mean() * 100.0
            un = (sub["y"] < line_val).mean() * 100.0
            lines.append(f"| {line_val:.1f} | {len(sub)} | {sub['y'].mean():.2f} | {sub['model_use'].mean():.2f} | {ov:.1f}% | {un:.1f}% |")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_live_postmortem())
