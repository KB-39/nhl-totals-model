import os
from datetime import datetime, timezone, timedelta
import pandas as pd
import config


def run_audit():
    report = ["# PIPELINE X-RAY AUDIT", ""]

    try:
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        mkt_path = os.path.join(config.DATA_DIR, "market_lines.csv")

        if not os.path.exists(sched_path):
            return "Missing schedule.csv"

        sched = pd.read_csv(sched_path)
        dfo = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()
        mkt = pd.read_csv(mkt_path) if os.path.exists(mkt_path) else pd.DataFrame()

        today = config.get_nhl_date()

        sched["game_date"] = pd.to_datetime(sched["game_date"]).dt.strftime("%Y-%m-%d")
        target_games = sched[sched["game_date"] == today]

        report.append("## Date & Database Info")
        report.append(f"- **Active NHL Slate Date:** {today}")
        report.append(f"- **Games scheduled today:** {len(target_games)}")

        if not dfo.empty:
            dfo["retrieved_dt"] = pd.to_datetime(dfo["retrieved_at_utc"], utc=True)
            report.append(f"- **Total DFO rows:** {len(dfo)} | **Latest pull:** {dfo['retrieved_at_utc'].max()}")
        else:
            report.append("- **DFO Data:** EMPTY!")

        if not mkt.empty:
            report.append(f"- **Total Market Line rows:** {len(mkt)} | **Latest pull:** {mkt['retrieved_at_utc'].max()}")
        else:
            report.append("- **Market Lines:** EMPTY!")

        report.append("\n## Game-by-Game Breakdown")

        for _, game in target_games.iterrows():
            away = game["away_team"]
            home = game["home_team"]
            date = game["game_date"]
            start_str = game["start_time_utc"]

            report.append(f"\n### {away} @ {home} ({date})")
            report.append(f"- **Start Time (UTC):** {start_str}")

            try:
                start_dt = pd.to_datetime(start_str, utc=True)
            except Exception:
                start_dt = pd.to_datetime(datetime.now(timezone.utc), utc=True) + timedelta(days=1)

            if not dfo.empty and "game_date" in dfo.columns:
                valid_dfo = dfo[dfo["retrieved_dt"] < start_dt]
                dfo_away = valid_dfo[(valid_dfo["team"] == away) & (valid_dfo["game_date"] == date)]
                dfo_home = valid_dfo[(valid_dfo["team"] == home) & (valid_dfo["game_date"] == date)]

                report.append(f"- **Away Goalie Matches:** {len(dfo_away)}")
                if not dfo_away.empty:
                    last_a = dfo_away.sort_values("retrieved_at_utc").iloc[-1]
                    report.append(f"  - *Found:* {last_a['goalie_name']} ({last_a['status']})")

                report.append(f"- **Home Goalie Matches:** {len(dfo_home)}")
                if not dfo_home.empty:
                    last_h = dfo_home.sort_values("retrieved_at_utc").iloc[-1]
                    report.append(f"  - *Found:* {last_h['goalie_name']} ({last_h['status']})")
            else:
                report.append("- **Goalie Data:** No valid DFO columns found to check.")

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "pipeline_audit.md"), "w") as f:
            f.write("\n".join(report))

    except Exception as e:
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "pipeline_audit.md"), "w") as f:
            f.write(f"# ERROR\n{str(e)}")


if __name__ == "__main__":
    run_audit()
