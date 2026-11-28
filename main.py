import os
import sys
import traceback
import config
from nhl_api import fetch_schedule
from dailyfaceoff import fetch_goalies
from archive import append_csv


def main():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    os.makedirs(config.REPORTS_DIR, exist_ok=True)

    sched_res = fetch_schedule()
    sched_added = append_csv(
        os.path.join(config.DATA_DIR, "schedule.csv"),
        ["game_id", "game_date", "start_time_utc", "away_team", "home_team", "status"],
        sched_res.get("games", []),
        ["game_id"]
    )

    dfo_res = fetch_goalies()
    dfo_added = append_csv(
        os.path.join(config.DATA_DIR, "dfo_snapshots.csv"),
        ["retrieved_at_utc", "game_date", "team", "goalie_name", "status"],
        dfo_res.get("goalies", []),
        ["retrieved_at_utc", "game_date", "team", "goalie_name"]
    )

    report_path = os.path.join(config.REPORTS_DIR, "latest.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"### Run Time: {config.get_utc_timestamp()}\n")
        f.write(f"- NHL Schedule: {sched_res['status']} ({sched_added} new games)\n")
        f.write(f"- DFO Goalies: {dfo_res['status']} ({dfo_added} new rows)\n")

        if dfo_res["status"] in ["YELLOW", "RED"]:
            f.write(f"**DFO Discovery:** {dfo_res.get('snippet', '')}\n")
        if any(r.get("error") for r in [sched_res, dfo_res]):
            f.write("**Errors:**\n")
            if sched_res.get("error"):
                f.write(f"- NHL: {sched_res['error']}\n")
            if dfo_res.get("error"):
                f.write(f"- DFO: {dfo_res['error']}\n")

    if sched_res.get("status") == "RED" and dfo_res.get("status") == "RED":
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        report_path = os.path.join(config.REPORTS_DIR, "latest.md")
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("### CRITICAL FAILURE\n")
            f.write("\n".join(traceback.format_exc().splitlines()[-15:]))
        sys.exit(1)
