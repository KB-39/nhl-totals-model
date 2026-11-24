# forward_log.py
# 1) log_predictions(): saves each game's pregame prediction and official actionable call.
# 2) score(): grades official actionable plays against sportsbook settlement totals.
import csv
import os
import re
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import config

LOG_PATH = os.path.join(config.DATA_DIR, "predictions_log.csv")
LOG_FIELDS = [
    "game_id", "game_date", "away_team", "home_team", "start_time_utc",
    "logged_at_utc", "fair_total", "over_55_pct", "under_55_pct",
    "over_65_pct", "under_65_pct", "fair_total_goalie",
    "over_55_goalie_pct", "under_55_goalie_pct", "over_65_goalie_pct",
    "under_65_goalie_pct", "goalies_verified", "book_line",
    "book_over_pct", "book_under_pct", "official_pick", "call_display",
    "pick_prob", "over_odds", "under_odds"
]
MAX_PROJECTION_AGE_HOURS = 4


def _ensure_log_schema():
    if not os.path.exists(LOG_PATH):
        return
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    if not rows:
        return
    header = rows[0]
    if header == LOG_FIELDS and all(len(r) == len(LOG_FIELDS) for r in rows[1:]):
        return

    clean_rows = []
    for r in rows[1:]:
        d = {k: "" for k in LOG_FIELDS}
        for idx, col in enumerate(header):
            if idx < len(r) and col in d:
                d[col] = r[idx]
        clean_rows.append(d)

    with open(LOG_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(clean_rows)


def log_predictions(now=None):
    try:
        _ensure_log_schema()
        now = now or datetime.now(timezone.utc)
        today = config.get_nhl_date(now=now)

        proj = pd.read_csv(os.path.join(config.DATA_DIR, "projections.csv"), dtype={"game_id": str})
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"), dtype={"game_id": str})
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

            gid = str(r["game_id"])
            row_dict = {}
            for k in LOG_FIELDS:
                val = r.get(k, "")
                row_dict[k] = "" if pd.isna(val) else str(val)
            row_dict["game_id"] = gid
            row_dict["game_date"] = str(r["date"])
            row_dict["away_team"] = str(r["away"])
            row_dict["home_team"] = str(r["home"])
            row_dict["start_time_utc"] = str(r["start_time_utc"])
            row_dict["logged_at_utc"] = now.isoformat()
            candidates[gid] = row_dict

        os.makedirs(config.DATA_DIR, exist_ok=True)
        if os.path.exists(LOG_PATH):
            existing_df = pd.read_csv(LOG_PATH, dtype=str, keep_default_na=False)
        else:
            existing_df = pd.DataFrame(columns=LOG_FIELDS)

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
                    for k, v in new_row.items():
                        existing_df.at[idx, k] = v
                    updated += 1

        if added > 0 or updated > 0:
            if new_rows:
                existing_df = pd.concat([existing_df, pd.DataFrame(new_rows, columns=LOG_FIELDS)], ignore_index=True)
            existing_df[LOG_FIELDS].to_csv(LOG_PATH, index=False)

        return {"status": "GREEN", "logged": added, "updated": updated, "error": ""}
    except Exception as e:
        return {"status": "RED", "logged": 0, "updated": 0, "error": str(e)}


def _is_verified_flag(val):
    return str(val).strip().lower() == "true"


def _resolve_row_pick(r):
    """
    Returns logged official_pick, or infers straight priced picks for older
    rows ONLY when goalies_verified is True (never fabricates unverified or alt picks).
    """
    pick = str(r.get("official_pick", "")).strip().upper()
    if pick and pick not in ("", "NAN", "NONE"):
        return pick

    if not _is_verified_flag(r.get("goalies_verified", "")):
        return "PASS"

    bk = pd.to_numeric(r.get("book_line"), errors="coerce")
    fair = pd.to_numeric(r.get("fair_total_goalie"), errors="coerce")
    if pd.isna(fair):
        fair = pd.to_numeric(r.get("fair_total"), errors="coerce")

    b_over = pd.to_numeric(r.get("book_over_pct"), errors="coerce")
    if pd.isna(b_over) and pd.notna(bk) and float(bk) <= 5.5:
        b_over = pd.to_numeric(r.get("over_55_goalie_pct"), errors="coerce")

    b_under = pd.to_numeric(r.get("book_under_pct"), errors="coerce")
    if pd.isna(b_under) and pd.notna(bk) and float(bk) >= 6.5:
        b_under = pd.to_numeric(r.get("under_65_goalie_pct"), errors="coerce")

    if pd.notna(bk) and pd.notna(fair):
        bk_f = float(bk)
        fair_f = float(fair)
        if pd.notna(b_over) and float(b_over) >= 0.555 and (fair_f - bk_f) >= 0.30:
            return f"OVER {bk_f:.1f}"
        if pd.notna(b_under) and float(b_under) >= 0.555 and (bk_f - fair_f) >= 0.30:
            return f"UNDER {bk_f:.1f}"

    return "PASS"


def grade_pick_outcome(pick, y):
    p = str(pick).upper()
    m = re.search(r"(\d+(?:\.\d+)?)", p)
    if not m:
        return None
    thresh = float(m.group(1))
    if "OVER" in p:
        if y > thresh:
            return "W"
        if y < thresh:
            return "L"
        return "P"
    if "UNDER" in p:
        if y < thresh:
            return "W"
        if y > thresh:
            return "L"
        return "P"
    return None


def _pick_probability(r, pick):
    p = str(pick).upper()
    prob = pd.to_numeric(r.get("pick_prob"), errors="coerce")
    if pd.notna(prob) and prob > 0:
        return float(prob)
    if "UNDER" in p:
        for col in ("book_under_pct", "under_65_goalie_pct", "under_65_pct"):
            v = pd.to_numeric(r.get(col), errors="coerce")
            if pd.notna(v) and v > 0:
                return float(v)
    elif "OVER" in p:
        for col in ("book_over_pct", "over_55_goalie_pct", "over_55_pct"):
            v = pd.to_numeric(r.get(col), errors="coerce")
            if pd.notna(v) and v > 0:
                return float(v)
    return 0.55


def compute_official_action_stats(df):
    if df.empty or "actual_total_goals" not in df.columns:
        return None
    sub = df.copy()
    y_col = "settlement_total_goals" if "settlement_total_goals" in sub.columns else "actual_total_goals"
    sub["y"] = pd.to_numeric(sub[y_col], errors="coerce")
    sub = sub.dropna(subset=["y"])

    sub["resolved_pick"] = sub.apply(_resolve_row_pick, axis=1)
    plays = sub[sub["resolved_pick"] != "PASS"].copy()
    if plays.empty:
        return None

    w, l, p = 0, 0, 0
    sw, sl, sp = 0, 0, 0
    t1_w, t1_l, t1_p = 0, 0, 0

    for _, r in plays.iterrows():
        pick = str(r["resolved_pick"]).upper()
        res = grade_pick_outcome(pick, float(r["y"]))
        if res is None:
            continue
        prob = _pick_probability(r, pick)
        is_straight = not pick.startswith("ALT ")

        if res == "W":
            w += 1
            if is_straight:
                sw += 1
            if prob >= 0.60:
                t1_w += 1
        elif res == "L":
            l += 1
            if is_straight:
                sl += 1
            if prob >= 0.60:
                t1_l += 1
        else:
            p += 1
            if is_straight:
                sp += 1
            if prob >= 0.60:
                t1_p += 1

    pct = round(w / (w + l) * 100, 1) if (w + l) > 0 else 0.0
    s_pct = round(sw / (sw + sl) * 100, 1) if (sw + sl) > 0 else 0.0
    t1_pct = round(t1_w / (t1_w + t1_l) * 100, 1) if (t1_w + t1_l) > 0 else 0.0

    return {
        "w": w, "l": l, "p": p, "pct": pct, "total": (w + l + p),
        "sw": sw, "sl": sl, "sp": sp, "s_pct": s_pct, "s_total": (sw + sl + sp),
        "t1_w": t1_w, "t1_l": t1_l, "t1_p": t1_p, "t1_pct": t1_pct
    }


def score():
    try:
        _ensure_log_schema()
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "forward_scorecard.md")

        if not os.path.exists(LOG_PATH):
            with open(out_path, "w") as f:
                f.write("# Forward Scorecard\n\nNo predictions logged yet.\n")
            return {"status": "YELLOW", "scored": 0, "error": "no log yet"}

        log = pd.read_csv(LOG_PATH)
        hist = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))

        log["game_id"] = pd.to_numeric(log["game_id"], errors="coerce")
        hist["gameId"] = pd.to_numeric(hist["gameId"], errors="coerce")
        log = log.dropna(subset=["game_id"]).copy()
        hist = hist.dropna(subset=["gameId"]).copy()
        log["game_id"] = log["game_id"].astype(int)
        hist["gameId"] = hist["gameId"].astype(int)

        hist_cols = ["gameId", "season", "away_goals", "home_goals", "actual_total_goals"]
        if "sportsbook_total_goals" in hist.columns:
            hist_cols.append("sportsbook_total_goals")

        m = log.merge(hist[hist_cols], left_on="game_id", right_on="gameId", how="inner").sort_values(["game_date", "start_time_utc"])

        if "sportsbook_total_goals" in m.columns:
            m["settlement_total_goals"] = m["sportsbook_total_goals"]
        else:
            m["settlement_total_goals"] = m.apply(
                lambda r: float(r["actual_total_goals"]) + 1.0 if float(r.get("away_goals", 0)) == float(r.get("home_goals", 0)) else float(r["actual_total_goals"]),
                axis=1
            )

        if not m.empty:
            m.to_csv(os.path.join(config.DATA_DIR, "graded_predictions.csv"), index=False)

        lines = [
            "# Official Action Scorecard", "",
            f"*Updated: {config.get_utc_timestamp()}*", "",
            f"- **Games Graded in Database:** {len(m)}", ""
        ]

        act_stats = compute_official_action_stats(m)
        if act_stats:
            rec = f"{act_stats['w']}-{act_stats['l']}" + (f"-{act_stats['p']}" if act_stats["p"] else "")
            s_rec = f"{act_stats['sw']}-{act_stats['sl']}" + (f"-{act_stats['sp']}" if act_stats["sp"] else "")
            t1_rec = f"{act_stats['t1_w']}-{act_stats['t1_l']}" + (f"-{act_stats['t1_p']}" if act_stats["t1_p"] else "")
            lines += [
                "## 🏆 Official Actionable Record",
                f"- **All Verified Plays:** **{rec} ({act_stats['pct']}%)** across {act_stats['total']} plays",
                f"- **Straight Priced Plays:** **{s_rec} ({act_stats['s_pct']}%)** across {act_stats['s_total']} plays",
                f"- **🔥🔥 Tier 1 Plays (60%+):** **{t1_rec} ({act_stats['t1_pct']}%)**",
                ""
            ]

        with open(out_path, "w") as f:
            f.write("\n".join(lines))
        return {"status": "GREEN", "scored": len(m), "error": ""}
    except Exception as e:
        return {"status": "RED", "scored": 0, "error": str(e)}


if __name__ == "__main__":
    print(log_predictions())
    print(score())
