# exchange_log.py
# Separate forward logger & Risk-1u grader for Polymarket / Kalshi official Take plays.
import os
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import config
from forward_log import grade_pick_outcome

EX_LOG_PATH = os.path.join(config.DATA_DIR, "exchange_log.csv")
EX_GRADED_PATH = os.path.join(config.DATA_DIR, "graded_exchange.csv")
EX_FIELDS = [
    "game_id", "game_date", "away_team", "home_team", "start_time_utc",
    "logged_at_utc", "fair_total_final", "goalies_verified",
    "ex_venue", "ex_pick", "ex_line", "ex_price", "ex_fee",
    "ex_eff_cost", "ex_fair_prob", "ex_edge",
    "was_triggered", "trigger_venue", "trigger_pick", "trigger_eff_cost",
    "trigger_fair_prob", "trigger_edge"
]
MAX_PROJECTION_AGE_HOURS = 4


def _is_ex_pick(val):
    p = str(val or "").strip().upper()
    return p.startswith(("OVER ", "UNDER "))


def log_exchange_plays(now=None):
    try:
        now = now or datetime.now(timezone.utc)
        today = config.get_nhl_date(now=now)

        proj_path = os.path.join(config.DATA_DIR, "projections.csv")
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if not os.path.exists(proj_path) or not os.path.exists(sched_path):
            return {"status": "YELLOW", "logged": 0, "updated": 0, "error": "missing projections or schedule"}

        proj = pd.read_csv(proj_path, dtype={"game_id": str})
        if "ex_pick" not in proj.columns:
            return {"status": "YELLOW", "logged": 0, "updated": 0, "error": "no ex_pick column yet"}

        sched = pd.read_csv(sched_path, dtype={"game_id": str})
        merged = proj.merge(sched[["game_id", "start_time_utc"]].drop_duplicates("game_id"), on="game_id", how="left")

        candidates = {}
        for _, r in merged.iterrows():
            if str(r["date"]) != today:
                continue
            start = pd.to_datetime(r["start_time_utc"], utc=True, errors="coerce")
            if pd.isna(start) or now >= start:
                continue
            made_at = pd.to_datetime(r["projection_timestamp"], utc=True, errors="coerce")
            if pd.isna(made_at) or (now - made_at) > timedelta(hours=MAX_PROJECTION_AGE_HOURS):
                continue

            epick = str(r.get("ex_pick", "")).strip().upper()
            if not _is_ex_pick(epick):
                continue

            gid = str(r["game_id"])
            row_dict = {k: ("" if pd.isna(r.get(k, "")) else str(r.get(k, ""))) for k in EX_FIELDS}
            row_dict["game_id"] = gid
            row_dict["game_date"] = str(r["date"])
            row_dict["away_team"] = str(r["away"])
            row_dict["home_team"] = str(r["home"])
            row_dict["start_time_utc"] = str(r["start_time_utc"])
            row_dict["logged_at_utc"] = now.isoformat()
            row_dict["was_triggered"] = "True"
            row_dict["trigger_venue"] = row_dict["ex_venue"]
            row_dict["trigger_pick"] = epick
            row_dict["trigger_eff_cost"] = row_dict["ex_eff_cost"]
            row_dict["trigger_fair_prob"] = row_dict["ex_fair_prob"]
            row_dict["trigger_edge"] = row_dict["ex_edge"]
            candidates[gid] = row_dict

        os.makedirs(config.DATA_DIR, exist_ok=True)
        if os.path.exists(EX_LOG_PATH):
            existing_df = pd.read_csv(EX_LOG_PATH, dtype=str, keep_default_na=False)
        else:
            existing_df = pd.DataFrame(columns=EX_FIELDS)

        existing_map = {str(gid): idx for idx, gid in enumerate(existing_df["game_id"])}
        added, updated = 0, 0
        new_rows = []

        for gid, new_row in candidates.items():
            if gid not in existing_map:
                new_rows.append(new_row)
                added += 1
            else:
                idx = existing_map[gid]
                old_row = existing_df.loc[idx].to_dict()
                old_start = pd.to_datetime(old_row.get("start_time_utc"), utc=True, errors="coerce")
                if pd.notna(old_start) and now < old_start:
                    if str(old_row.get("was_triggered", "")).strip().lower() == "true":
                        for tf in ("trigger_venue", "trigger_pick", "trigger_eff_cost", "trigger_fair_prob", "trigger_edge"):
                            if str(old_row.get(tf, "")).strip():
                                new_row[tf] = old_row[tf]
                    for k, v in new_row.items():
                        existing_df.at[idx, k] = v
                    updated += 1

        if added > 0 or updated > 0:
            if new_rows:
                existing_df = pd.concat([existing_df, pd.DataFrame(new_rows, columns=EX_FIELDS)], ignore_index=True)
            existing_df[EX_FIELDS].to_csv(EX_LOG_PATH, index=False)

        return {"status": "GREEN", "logged": added, "updated": updated, "error": ""}
    except Exception as e:
        return {"status": "RED", "logged": 0, "updated": 0, "error": str(e)}


def compute_exchange_stats(df):
    if df.empty or "settlement_total_goals" not in df.columns:
        return {"w": 0, "l": 0, "p": 0, "pct": 0.0, "total": 0, "units": 0.0, "roi": 0.0}

    w, l, p, units_sum = 0, 0, 0, 0.0
    for _, r in df.iterrows():
        pick = str(r.get("trigger_pick") or r.get("ex_pick") or "").strip().upper()
        y = pd.to_numeric(r.get("settlement_total_goals"), errors="coerce")
        cost = pd.to_numeric(r.get("trigger_eff_cost") or r.get("ex_eff_cost"), errors="coerce")
        if not _is_ex_pick(pick) or pd.isna(y) or pd.isna(cost) or float(cost) <= 0.0 or float(cost) >= 1.0:
            continue

        res = grade_pick_outcome(pick, float(y))
        c = float(cost)
        if res == "W":
            w += 1
            units_sum += (1.0 - c) / c
        elif res == "L":
            l += 1
            units_sum -= 1.0
        elif res == "P":
            p += 1

    n_dec = w + l
    pct = round(w / n_dec * 100, 1) if n_dec > 0 else 0.0
    roi = round(units_sum / n_dec * 100, 1) if n_dec > 0 else 0.0
    return {
        "w": w, "l": l, "p": p, "pct": pct, "total": (w + l + p),
        "units": round(units_sum, 2), "roi": roi
    }


def score_exchange():
    try:
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "exchange_scorecard.md")

        if not os.path.exists(EX_LOG_PATH):
            with open(out_path, "w") as f:
                f.write("# Exchange Scorecard\n\nNo exchange plays logged yet.\n")
            return {"status": "YELLOW", "scored": 0, "error": "no exchange log yet"}

        log = pd.read_csv(EX_LOG_PATH)
        hist = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        log["game_id"] = pd.to_numeric(log["game_id"], errors="coerce")
        hist["gameId"] = pd.to_numeric(hist["gameId"], errors="coerce")
        log = log.dropna(subset=["game_id"]).copy()
        hist = hist.dropna(subset=["gameId"]).copy()
        log["game_id"] = log["game_id"].astype(int)
        hist["gameId"] = hist["gameId"].astype(int)

        hist_cols = ["gameId", "away_goals", "home_goals", "actual_total_goals"]
        if "sportsbook_total_goals" in hist.columns:
            hist_cols.append("sportsbook_total_goals")

        m = log.merge(hist[hist_cols], left_on="game_id", right_on="gameId", how="inner").sort_values(["game_date", "start_time_utc"])
        if "sportsbook_total_goals" in m.columns:
            m["settlement_total_goals"] = m["sportsbook_total_goals"]
        else:
            m["settlement_total_goals"] = m["actual_total_goals"]

        if not m.empty:
            m.to_csv(EX_GRADED_PATH, index=False)

        st = compute_exchange_stats(m)
        rec = f"{st['w']}-{st['l']}" + (f"-{st['p']}" if st["p"] else "")
        lines = [
            "# Prediction Market Exchange Scorecard (Risk-1u)", "",
            f"*Updated: {config.get_utc_timestamp()}*", "",
            f"- **Exchange Record:** **{rec} ({st['pct']}%)** across {st['total']} plays",
            f"- **Net Units (Risk 1u):** **`{st['units']:+.2f}u` ({st['roi']:+.1f}% ROI)**",
            "",
        ]

        if not m.empty:
            lines += [
                "## 📋 Graded Exchange Plays",
                "| Date | Matchup | Venue & Play | Cost | Fair | Final | Result |",
                "|:---|:---|:---|:---:|:---:|:---:|:---:|",
            ]
            for _, r in m.sort_values(["game_date", "start_time_utc"], ascending=[False, False]).iterrows():
                pick = str(r.get("trigger_pick") or r.get("ex_pick") or "").strip().upper()
                cost = pd.to_numeric(r.get("trigger_eff_cost") or r.get("ex_eff_cost"), errors="coerce")
                fair_p = pd.to_numeric(r.get("trigger_fair_prob") or r.get("ex_fair_prob"), errors="coerce")
                y = pd.to_numeric(r.get("settlement_total_goals"), errors="coerce")
                if not _is_ex_pick(pick) or pd.isna(cost) or pd.isna(y):
                    continue
                c = float(cost)
                res = grade_pick_outcome(pick, float(y))
                u = ((1.0 - c) / c) if res == "W" else (-1.0 if res == "L" else 0.0)
                badge = "✅" if res == "W" else ("❌" if res == "L" else "🅿️")
                venue = str(r.get("trigger_venue") or r.get("ex_venue") or "")
                ag = pd.to_numeric(r.get("away_goals"), errors="coerce")
                hg = pd.to_numeric(r.get("home_goals"), errors="coerce")
                fin = f"{int(ag)}-{int(hg)} (**{int(y)}**)" if (pd.notna(ag) and pd.notna(hg)) else f"**{int(y)}**"
                f_str = f"`{round(float(fair_p) * 100)}¢`" if pd.notna(fair_p) else "-"
                lines.append(
                    f"| {str(r['game_date'])[5:]} | **{r['away_team']} @ {r['home_team']}** | {venue} {pick} | `{round(c * 100)}¢` | {f_str} | {fin} | {badge} `{u:+.2f}u` |"
                )
            lines.append("")

        with open(out_path, "w") as f:
            f.write("\n".join(lines))
        return {"status": "GREEN", "scored": len(m), "error": ""}
    except Exception as e:
        return {"status": "RED", "scored": 0, "error": str(e)}


if __name__ == "__main__":
    print(log_exchange_plays())
    print(score_exchange())
