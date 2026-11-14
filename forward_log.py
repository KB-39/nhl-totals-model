# forward_log.py
# 1) log_predictions(): saves each game's pregame prediction ONCE, on game day, before puck drop.
# 2) score(): compares logged predictions to actual totals and writes reports/forward_scorecard.md.
import os
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
import config
from archive import append_csv

LOG_PATH = os.path.join(config.DATA_DIR, "predictions_log.csv")
LOG_FIELDS = [
    "game_id", "game_date", "away_team", "home_team", "start_time_utc",
    "logged_at_utc", "fair_total", "over_55_pct", "under_55_pct",
    "over_65_pct", "under_65_pct",
    "fair_total_goalie", "over_55_goalie_pct", "under_55_goalie_pct",
    "over_65_goalie_pct", "under_65_goalie_pct"
]
MAX_PROJECTION_AGE_HOURS = 4


def log_predictions(now=None):
    try:
        now = now or datetime.now(timezone.utc)
        today = (now - timedelta(hours=12)).strftime("%Y-%m-%d")

        proj = pd.read_csv(os.path.join(config.DATA_DIR, "projections.csv"), dtype={"game_id": str})
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"), dtype={"game_id": str})
        merged = proj.merge(sched[["game_id", "start_time_utc"]], on="game_id", how="left")

        rows = []
        for _, r in merged.iterrows():
            if str(r["date"]) != today:
                continue
            start = pd.to_datetime(r["start_time_utc"], utc=True, errors="coerce")
            if pd.isna(start) or now >= start:
                continue  # already started (or unknown start): never log after puck drop
            made_at = pd.to_datetime(r["projection_timestamp"], utc=True, errors="coerce")
            if pd.isna(made_at) or (now - made_at) > timedelta(hours=MAX_PROJECTION_AGE_HOURS):
                continue  # stale projection file

            # Capture both Pure xG and Active Goalie-Adjusted Math
            g_fair = r.get("fair_total_goalie", r["fair_total"])
            g_o55 = r.get("over_55_goalie_pct", r["over_55_pct"])
            g_u55 = r.get("under_55_goalie_pct", r["under_55_pct"])
            g_o65 = r.get("over_65_goalie_pct", r["over_65_pct"])
            g_u65 = r.get("under_65_goalie_pct", r["under_65_pct"])

            rows.append({
                "game_id": r["game_id"],
                "game_date": r["date"],
                "away_team": r["away"],
                "home_team": r["home"],
                "start_time_utc": r["start_time_utc"],
                "logged_at_utc": now.isoformat(),
                "fair_total": r["fair_total"],
                "over_55_pct": r["over_55_pct"],
                "under_55_pct": r["under_55_pct"],
                "over_65_pct": r["over_65_pct"],
                "under_65_pct": r["under_65_pct"],
                "fair_total_goalie": g_fair,
                "over_55_goalie_pct": g_o55,
                "under_55_goalie_pct": g_u55,
                "over_65_goalie_pct": g_o65,
                "under_65_goalie_pct": g_u65,
            })

        os.makedirs(config.DATA_DIR, exist_ok=True)
        added = append_csv(LOG_PATH, LOG_FIELDS, rows, ["game_id"])
        return {"status": "GREEN", "logged": added, "error": ""}
    except Exception as e:
        return {"status": "RED", "logged": 0, "error": str(e)}


def _rmse(x):
    return float(np.sqrt(np.mean(np.square(x))))


def score():
    try:
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "forward_scorecard.md")

        if not os.path.exists(LOG_PATH):
            with open(out_path, "w") as f:
                f.write("# Forward Scorecard\n\nNo predictions logged yet.\n")
            return {"status": "YELLOW", "scored": 0, "error": "no log yet"}

        log = pd.read_csv(LOG_PATH)
        hist = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        log["game_id"] = log["game_id"].astype(int)
        hist["gameId"] = hist["gameId"].astype(int)

        season_mean = hist.groupby("season")["actual_total_goals"].mean()
        season_over55 = hist.groupby("season")["actual_total_goals"].apply(lambda s: (s > 5.5).mean())
        season_over65 = hist.groupby("season")["actual_total_goals"].apply(lambda s: (s > 6.5).mean())

        m = log.merge(
            hist[["gameId", "season", "actual_total_goals"]],
            left_on="game_id", right_on="gameId", how="inner",
        )
        
        # Save graded predictions CSV
        if not m.empty:
            m.to_csv(os.path.join(config.DATA_DIR, "graded_predictions.csv"), index=False)

        n = len(m)
        pending = len(log) - n

        lines = ["# Forward Scorecard", "",
                 f"*Updated: {config.get_utc_timestamp()}*", "",
                 f"- **Predictions logged:** {len(log)}",
                 f"- **Scored (game finished and in dataset):** {n}",
                 f"- **Pending:** {pending}", ""]

        if n == 0:
            lines.append("Nothing to score yet.")
            with open(out_path, "w") as f:
                f.write("\n".join(lines))
            return {"status": "YELLOW", "scored": 0, "error": ""}

        y = m["actual_total_goals"].values.astype(float)
        pred = m["fair_total"].values.astype(float)
        base = m["season"].map(lambda s: season_mean.get(s - 1, np.nan)).values.astype(float)

        err = y - pred
        lines += ["## Total goals accuracy (Pure xG Baseline)",
                  f"- **MAE:** {np.mean(np.abs(err)):.4f}",
                  f"- **RMSE (model):** {_rmse(err):.4f}",
                  f"- **Bias (mean predicted minus actual):** {np.mean(pred - y):+.4f}"]

        ok = ~np.isnan(base)
        if ok.sum() > 0:
            base_rmse = _rmse(y[ok] - base[ok])
            mod_rmse = _rmse(y[ok] - pred[ok])
            imp = (base_rmse - mod_rmse) / base_rmse * 100.0
            lines += [f"- **RMSE (prior-season average baseline):** {base_rmse:.4f}",
                      f"- **RMSE improvement vs baseline:** {imp:+.2f}%"]
            if ok.sum() >= 30:
                rng = np.random.default_rng(42)
                yy, pp, bb = y[ok], pred[ok], base[ok]
                boots = []
                for _ in range(1000):
                    i = rng.integers(0, len(yy), len(yy))
                    b_r = _rmse(yy[i] - bb[i])
                    m_r = _rmse(yy[i] - pp[i])
                    boots.append((b_r - m_r) / b_r * 100.0)
                lo, hi = np.percentile(boots, [2.5, 97.5])
                lines.append(f"- **95% bootstrap CI on improvement:** [{lo:+.2f}%, {hi:+.2f}%]")
        if n >= 10 and np.std(pred) > 0:
            lines.append(f"- **Correlation (predicted vs actual):** {np.corrcoef(pred, y)[0, 1]:.4f}")

        # If Goalie Adjusted predictions are present, show their accuracy too!
        if "fair_total_goalie" in m.columns and m["fair_total_goalie"].notna().sum() >= 10:
            pred_g = m["fair_total_goalie"].dropna().values.astype(float)
            y_g = m.loc[m["fair_total_goalie"].notna(), "actual_total_goals"].values.astype(float)
            err_g = y_g - pred_g
            lines += ["", "## Total goals accuracy (Goalie-Adjusted Layer)",
                      f"- **MAE (Goalie Adjusted):** {np.mean(np.abs(err_g)):.4f}",
                      f"- **RMSE (Goalie Adjusted):** {_rmse(err_g):.4f}",
                      f"- **Bias (Goalie Adjusted):** {np.mean(pred_g - y_g):+.4f}"]

        lines += ["", "## Over/Under probability quality (Brier, lower is better)"]
        for label, col, thresh, rate in [("5.5", "over_55_pct", 5.5, season_over55),
                                         ("6.5", "over_65_pct", 6.5, season_over65)]:
            p = m[col].values.astype(float)
            o = (y > thresh).astype(float)
            brier = float(np.mean((p - o) ** 2))
            const = m["season"].map(lambda s: rate.get(s - 1, np.nan)).values.astype(float)
            ok2 = ~np.isnan(const)
            txt = f"- **Over {label}:** Brier {brier:.4f}, mean predicted {p.mean():.3f} vs actual {o.mean():.3f}"
            if ok2.sum() > 0:
                bconst = float(np.mean((const[ok2] - o[ok2]) ** 2))
                txt += f" | prior-season-rate baseline Brier {bconst:.4f}"
            lines.append(txt)

        with open(out_path, "w") as f:
            f.write("\n".join(lines))
        return {"status": "GREEN", "scored": n, "error": ""}
    except Exception as e:
        return {"status": "RED", "scored": 0, "error": str(e)}


if __name__ == "__main__":
    print(log_predictions())
    print(score())
