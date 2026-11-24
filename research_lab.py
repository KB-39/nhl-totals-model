# research_lab.py
import os
from io import StringIO
import numpy as np
import pandas as pd
import requests
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import mean_squared_error
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import config


def _weekly_ci(test_df, target_col, pred_col):
    work = test_df.copy()
    work["week"] = work["game_date"].dt.to_period("W")
    ws = work.groupby("week").apply(
        lambda x: pd.Series({
            "base_se": ((x[target_col] - x["baseline_pred"]) ** 2).sum(),
            "model_se": ((x[target_col] - x[pred_col]) ** 2).sum(),
            "n": len(x),
        })
    )
    rng = np.random.default_rng(42)
    boots = []
    for _ in range(1000):
        idx = rng.integers(0, len(ws), size=len(ws))
        b = ws.iloc[idx]
        bm = np.sqrt(b["base_se"].sum() / b["n"].sum())
        mm = np.sqrt(b["model_se"].sum() / b["n"].sum())
        boots.append(((bm - mm) / bm) * 100.0)
    return float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def _add_schedule_density(df):
    away = df[["gameId", "game_date", "away_team"]].rename(columns={"away_team": "team"})
    home = df[["gameId", "game_date", "home_team"]].rename(columns={"home_team": "team"})
    tg = pd.concat([away, home], ignore_index=True).sort_values(["team", "game_date", "gameId"]).reset_index(drop=True)

    tg["days_rest"] = tg.groupby("team")["game_date"].diff().dt.days.fillna(4).clip(1, 5)
    tg["is_3in4"] = ((tg["game_date"] - tg.groupby("team")["game_date"].shift(2)).dt.days <= 3).astype(float)

    tf = tg[["gameId", "team", "days_rest", "is_3in4"]].drop_duplicates(["gameId", "team"])
    df = df.merge(tf.rename(columns={"team": "away_team", "days_rest": "away_rest", "is_3in4": "away_3in4"}), on=["gameId", "away_team"], how="left")
    df = df.merge(tf.rename(columns={"team": "home_team", "days_rest": "home_rest", "is_3in4": "home_3in4"}), on=["gameId", "home_team"], how="left")

    df["rest_diff"] = df["home_rest"] - df["away_rest"]
    df["tired_road_vs_rested_home"] = ((df["away_rest"] == 1) & (df["home_rest"] >= 2)).astype(float)
    df["both_tired"] = ((df["away_rest"] == 1) & (df["home_rest"] == 1)).astype(float)
    df["total_3in4"] = df["away_3in4"] + df["home_3in4"]
    return df


def _probe_free_skater_feeds():
    notes = []
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        r = requests.get("https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/skaters.csv", headers=headers, timeout=20)
        if r.status_code == 200 and len(r.text) > 500:
            sk = pd.read_csv(StringIO(r.text), nrows=5)
            cols = [c for c in sk.columns if any(k in c.lower() for k in ("name", "team", "situation", "icetime", "xgoals"))]
            notes.append(f"- **MoneyPuck 2026 Skaters:** GREEN (200 OK, key cols sample: `{cols[:10]}`)")
        else:
            notes.append(f"- **MoneyPuck 2026 Skaters:** YELLOW (status={r.status_code})")
    except Exception as e:
        notes.append(f"- **MoneyPuck 2026 Skaters:** RED ({e})")

    try:
        r2 = requests.get("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries", headers=headers, timeout=15)
        if r2.status_code == 200:
            data = r2.json()
            teams = data.get("injuries", [])
            total_inj = sum(len(t.get("injuries", [])) for t in teams)
            notes.append(f"- **ESPN NHL Injuries API:** GREEN (200 OK, {len(teams)} teams, {total_inj} listed injuries)")
        else:
            notes.append(f"- **ESPN NHL Injuries API:** YELLOW (status={r2.status_code})")
    except Exception as e:
        notes.append(f"- **ESPN NHL Injuries API:** RED ({e})")
    return notes


def run_next_level_lab():
    df = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
    df["season"] = df["season"].astype(int)
    df["game_date"] = pd.to_datetime(df["game_date"])
    df = df.sort_values("game_date").reset_index(drop=True)
    df = _add_schedule_density(df)

    f_v3 = [
        "away_proj_fxGF", "home_proj_fxGF", "away_proj_fxGA", "home_proj_fxGA",
        "away_proj_sp_fxGF", "home_proj_sp_fxGF", "away_proj_sp_fxGA", "home_proj_sp_fxGA",
        "away_proj_hdGF", "home_proj_hdGF", "away_proj_hdGA", "home_proj_hdGA",
    ]
    df = df.dropna(subset=f_v3 + ["sportsbook_total_goals", "actual_total_goals", "away_goals", "home_goals"]).copy()
    df["is_so"] = (df["away_goals"] == df["home_goals"]).astype(float)
    df["net_diff_abs"] = np.abs(
        (df["away_proj_fxGF"] - df["away_proj_fxGA"]) - (df["home_proj_fxGF"] - df["home_proj_fxGA"])
    )

    holdout_seasons = [2024, 2025, 2026]
    season_means = df.groupby("season")["sportsbook_total_goals"].mean().to_dict()

    parts = []
    for s in holdout_seasons:
        tr = df[(df["season"] >= 2021) & (df["season"] < s)].copy()
        te = df[df["season"] == s].copy()
        te["baseline_pred"] = float(season_means.get(s - 1, tr["sportsbook_total_goals"].mean()))

        # 0. Current v3.0 Champion
        m0 = Ridge(alpha=10.0).fit(tr[f_v3], tr["sportsbook_total_goals"])
        te["p_v3"] = m0.predict(te[f_v3])

        # 1. Two-Stage Decomposition: E[Reg+OT] + P(Shootout)
        m_reg = Ridge(alpha=10.0).fit(tr[f_v3], tr["actual_total_goals"])
        tr["reg_pred"] = m_reg.predict(tr[f_v3])
        te["reg_pred"] = m_reg.predict(te[f_v3])
        so_feats = ["net_diff_abs", "reg_pred"]
        m_so = Pipeline([("s", StandardScaler()), ("lr", LogisticRegression(C=0.5))]).fit(tr[so_feats], tr["is_so"])
        te["p_decomp"] = te["reg_pred"] + m_so.predict_proba(te[so_feats])[:, 1]

        # 2. v3.0 + Rest/3in4 Schedule Density
        f_sched = f_v3 + ["rest_diff", "tired_road_vs_rested_home", "both_tired", "total_3in4"]
        m_sched = Ridge(alpha=10.0).fit(tr[f_sched], tr["sportsbook_total_goals"])
        te["p_sched"] = m_sched.predict(te[f_sched])

        # 3. Decomp + Schedule Density
        m_reg_s = Ridge(alpha=10.0).fit(tr[f_sched], tr["actual_total_goals"])
        te["p_decomp_sched"] = m_reg_s.predict(te[f_sched]) + m_so.predict_proba(te[so_feats])[:, 1]

        parts.append(te)

    test = pd.concat(parts, ignore_index=True)
    y = test["sportsbook_total_goals"].values
    b_rmse = float(np.sqrt(mean_squared_error(y, test["baseline_pred"])))

    lines = ["# Next-Level R&D Lab: Shootout Decomposition, Schedule Density & Skater Feeds", ""]
    lines.append("## 1. Walk-Forward Experiments (2024-2026, 3,008 Games)")
    lines.append("| Model | RMSE | Imp % | 95% Boot CI | 2026 RMSE |")
    lines.append("|:---|---:|---:|:---:|---:|")

    t26 = test[test["season"] == 2026]
    y26 = t26["sportsbook_total_goals"].values

    for label, col in [
        ("0. Current v3.0 Champion", "p_v3"),
        ("1. Two-Stage Reg+OT + P(SO)", "p_decomp"),
        ("2. v3.0 + Schedule Density/Rest", "p_sched"),
        ("3. Two-Stage + Schedule Density", "p_decomp_sched"),
    ]:
        rmse = float(np.sqrt(mean_squared_error(y, test[col])))
        imp = ((b_rmse - rmse) / b_rmse) * 100.0
        cl, cu = _weekly_ci(test, "sportsbook_total_goals", col)
        rmse26 = float(np.sqrt(mean_squared_error(y26, t26[col])))
        lines.append(f"| {label} | {rmse:.4f} | {imp:+.2f}% | [{cl:+.2f}%, {cu:+.2f}%] | {rmse26:.4f} |")

    lines += ["", "## 2. Free Skater & Injury Feed Probe"] + _probe_free_skater_feeds()

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_next_level_lab())
