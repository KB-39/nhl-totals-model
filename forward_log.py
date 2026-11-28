# forward_log.py
# 1) log_predictions(): saves pregame predictions, trigger state/prob/odds, and closing odds (CLV).
# 2) score(): grades official actionable plays, flat-1u units, and Base xG vs Goalie vs Skater+Goalie accuracy.
import csv
import os
import re
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import config
from market_lines import american_to_implied_prob

LOG_PATH = os.path.join(config.DATA_DIR, "predictions_log.csv")
LOG_FIELDS = [
    "game_id", "game_date", "away_team", "home_team", "start_time_utc",
    "logged_at_utc", "fair_total", "over_55_pct", "under_55_pct",
    "over_65_pct", "under_65_pct", "fair_total_goalie",
    "over_55_goalie_pct", "under_55_goalie_pct", "over_65_goalie_pct",
    "under_65_goalie_pct", "skater_delta", "skater_notes", "fair_total_final",
    "over_55_final_pct", "under_55_final_pct", "over_65_final_pct",
    "under_65_final_pct", "goalies_verified", "book_line",
    "book_over_pct", "book_under_pct", "official_pick", "call_display",
    "pick_prob", "over_odds", "under_odds",
    "was_triggered", "trigger_pick", "trigger_prob",
    "trigger_book_line", "trigger_over_odds", "trigger_under_odds",
    "closing_book_line", "closing_over_odds", "closing_under_odds"
]
MAX_PROJECTION_AGE_HOURS = 4
V2_START_DATE = "2026-11-24"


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
        if not d["was_triggered"] and _is_action_pick(d.get("official_pick")):
            d["was_triggered"] = "True"
            d["trigger_pick"] = str(d.get("official_pick", "")).strip().upper()
        if d["was_triggered"] == "True":
            if not str(d.get("trigger_prob", "")).strip():
                d["trigger_prob"] = d.get("pick_prob", "")
            if not str(d.get("trigger_book_line", "")).strip():
                d["trigger_book_line"] = d.get("book_line", "")
            if not str(d.get("trigger_over_odds", "")).strip():
                d["trigger_over_odds"] = d.get("over_odds", "")
            if not str(d.get("trigger_under_odds", "")).strip():
                d["trigger_under_odds"] = d.get("under_odds", "")
        clean_rows.append(d)

    with open(LOG_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(clean_rows)


def _is_action_pick(pick_str):
    p = str(pick_str or "").strip().upper()
    return p.startswith(("OVER ", "UNDER ", "ALT "))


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
            row_dict["closing_book_line"] = row_dict["book_line"]
            row_dict["closing_over_odds"] = row_dict["over_odds"]
            row_dict["closing_under_odds"] = row_dict["under_odds"]
            if _is_action_pick(row_dict["official_pick"]):
                row_dict["was_triggered"] = "True"
                row_dict["trigger_pick"] = str(row_dict["official_pick"]).strip().upper()
                row_dict["trigger_prob"] = row_dict["pick_prob"]
                row_dict["trigger_book_line"] = row_dict["book_line"]
                row_dict["trigger_over_odds"] = row_dict["over_odds"]
                row_dict["trigger_under_odds"] = row_dict["under_odds"]
            else:
                row_dict["was_triggered"] = "False"
                row_dict["trigger_pick"] = ""
                row_dict["trigger_prob"] = ""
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
                    prev_triggered = (
                        str(old_row.get("was_triggered", "")).strip().lower() == "true"
                        or _is_action_pick(old_row.get("official_pick"))
                    )
                    if prev_triggered:
                        new_row["was_triggered"] = "True"
                        tpick = str(old_row.get("trigger_pick", "")).strip().upper()
                        if not _is_action_pick(tpick):
                            tpick = str(old_row.get("official_pick", "")).strip().upper()
                        new_row["trigger_pick"] = tpick
                        new_row["trigger_prob"] = str(old_row.get("trigger_prob", "")).strip() or str(old_row.get("pick_prob", ""))
                        new_row["trigger_book_line"] = str(old_row.get("trigger_book_line", "")).strip() or str(old_row.get("book_line", ""))
                        new_row["trigger_over_odds"] = str(old_row.get("trigger_over_odds", "")).strip() or str(old_row.get("over_odds", ""))
                        new_row["trigger_under_odds"] = str(old_row.get("trigger_under_odds", "")).strip() or str(old_row.get("under_odds", ""))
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


def _resolve_row_pick(r):
    if str(r.get("was_triggered", "")).strip().lower() == "true":
        tp = str(r.get("trigger_pick", "")).strip().upper()
        if _is_action_pick(tp):
            return tp

    pick = str(r.get("official_pick", "")).strip().upper()
    if _is_action_pick(pick):
        return pick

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


def pick_odds_for_row(r, pick):
    p = str(pick).upper()
    cols = ("trigger_over_odds", "over_odds") if "OVER" in p else ("trigger_under_odds", "under_odds")
    for c in cols:
        v = pd.to_numeric(r.get(c), errors="coerce")
        if pd.notna(v) and abs(float(v)) >= 100.0:
            return float(v)
    return None


def calc_pick_units(res, odds_val):
    if odds_val is None or pd.isna(odds_val):
        return None
    if res == "P":
        return 0.0
    if res == "L":
        return -1.0
    if res == "W":
        o = float(odds_val)
        return (100.0 / abs(o)) if o < 0 else (o / 100.0)
    return None


def _pick_probability(r, pick):
    p = str(pick).upper()
    for col in ("trigger_prob", "pick_prob"):
        prob = pd.to_numeric(r.get(col), errors="coerce")
        if pd.notna(prob) and prob > 0:
            return float(prob)
    if "UNDER" in p:
        for col in ("book_under_pct", "under_65_final_pct", "under_65_goalie_pct", "under_65_pct"):
            v = pd.to_numeric(r.get(col), errors="coerce")
            if pd.notna(v) and v > 0:
                return float(v)
    elif "OVER" in p:
        for col in ("book_over_pct", "over_55_final_pct", "over_55_goalie_pct", "over_55_pct"):
            v = pd.to_numeric(r.get(col), errors="coerce")
            if pd.notna(v) and v > 0:
                return float(v)
    return 0.55


def compute_official_action_stats(df, min_date=None, max_date=None):
    empty_stats = {
        "w": 0, "l": 0, "p": 0, "pct": 0.0, "total": 0,
        "sw": 0, "sl": 0, "sp": 0, "s_pct": 0.0, "s_total": 0,
        "t1_w": 0, "t1_l": 0, "t1_p": 0, "t1_pct": 0.0,
        "units": 0.0, "roi": 0.0, "priced_n": 0
    }
    if df.empty or "actual_total_goals" not in df.columns:
        return empty_stats if min_date else None

    sub = df.copy()
    if "game_date" in sub.columns:
        gd = sub["game_date"].astype(str)
        if min_date:
            sub = sub[gd >= min_date].copy()
        if max_date:
            sub = sub[gd < max_date].copy()

    y_col = "settlement_total_goals" if "settlement_total_goals" in sub.columns else "actual_total_goals"
    sub["y"] = pd.to_numeric(sub[y_col], errors="coerce")
    sub = sub.dropna(subset=["y"])
    if sub.empty:
        return empty_stats if min_date else None

    sub["resolved_pick"] = sub.apply(_resolve_row_pick, axis=1)
    plays = sub[sub["resolved_pick"] != "PASS"].copy()
    if plays.empty:
        return empty_stats if min_date else None

    w, l, p = 0, 0, 0
    sw, sl, sp = 0, 0, 0
    t1_w, t1_l, t1_p = 0, 0, 0
    units_sum, priced_n = 0.0, 0

    for _, r in plays.iterrows():
        pick = str(r["resolved_pick"]).upper()
        res = grade_pick_outcome(pick, float(r["y"]))
        if res is None:
            continue
        prob = _pick_probability(r, pick)
        is_straight = not pick.startswith("ALT ")

        u = calc_pick_units(res, pick_odds_for_row(r, pick))
        if u is not None:
            units_sum += u
            if res in ("W", "L"):
                priced_n += 1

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
    roi = round(units_sum / priced_n * 100, 1) if priced_n > 0 else 0.0

    return {
        "w": w, "l": l, "p": p, "pct": pct, "total": (w + l + p),
        "sw": sw, "sl": sl, "sp": sp, "s_pct": s_pct, "s_total": (sw + sl + sp),
        "t1_w": t1_w, "t1_l": t1_l, "t1_p": t1_p, "t1_pct": t1_pct,
        "units": round(units_sum, 2), "roi": roi, "priced_n": priced_n
    }


def compute_clv_stats(df, min_date=V2_START_DATE):
    if df.empty or "trigger_book_line" not in df.columns or "closing_book_line" not in df.columns:
        return None
    sub = df.copy()
    if min_date and "game_date" in sub.columns:
        sub = sub[sub["game_date"].astype(str) >= min_date].copy()
    sub["resolved_pick"] = sub.apply(_resolve_row_pick, axis=1)
    plays = sub[sub["resolved_pick"] != "PASS"].copy()
    if plays.empty:
        return None

    prob_clvs, line_clvs = [], []
    for _, r in plays.iterrows():
        pick = str(r["resolved_pick"]).upper()
        t_line = pd.to_numeric(r.get("trigger_book_line"), errors="coerce")
        c_line = pd.to_numeric(r.get("closing_book_line"), errors="coerce")
        if pd.notna(t_line) and pd.notna(c_line):
            line_clvs.append(float(c_line - t_line) if "OVER" in pick else float(t_line - c_line))
            if float(c_line) == float(t_line):
                o_col = "over_odds" if "OVER" in pick else "under_odds"
                t_o = pd.to_numeric(r.get(f"trigger_{o_col}"), errors="coerce")
                c_o = pd.to_numeric(r.get(f"closing_{o_col}"), errors="coerce")
                tp = american_to_implied_prob(t_o)
                cp = american_to_implied_prob(c_o)
                if tp is not None and cp is not None:
                    prob_clvs.append((cp - tp) * 100.0)

    if not line_clvs:
        return None
    return {
        "n": len(line_clvs),
        "avg_line_clv": round(float(np.mean(line_clvs)), 3),
        "n_prob": len(prob_clvs),
        "avg_prob_clv_pct": round(float(np.mean(prob_clvs)), 2) if prob_clvs else None,
    }


def compute_model_comparison_stats(df, min_date=None):
    if df.empty:
        return None
    sub = df.copy()
    if min_date and "game_date" in sub.columns:
        sub = sub[sub["game_date"].astype(str) >= min_date].copy()

    y_col = "settlement_total_goals" if "settlement_total_goals" in sub.columns else "actual_total_goals"
    req_cols = [
        y_col, "fair_total", "fair_total_goalie",
        "over_55_pct", "over_55_goalie_pct", "under_65_pct", "under_65_goalie_pct"
    ]
    for c in req_cols:
        if c not in sub.columns:
            return None
        sub[c] = pd.to_numeric(sub[c], errors="coerce")

    sub = sub.dropna(subset=req_cols).copy()
    if sub.empty:
        return None

    y = sub[y_col].values
    y_o55 = (y > 5.5).astype(float)
    y_u65 = (y < 6.5).astype(float)

    b_pred = sub["fair_total"].values
    g_pred = sub["fair_total_goalie"].values

    res = {
        "n": len(sub),
        "base_rmse": round(float(np.sqrt(np.mean((y - b_pred) ** 2))), 4),
        "goalie_rmse": round(float(np.sqrt(np.mean((y - g_pred) ** 2))), 4),
        "base_mae": round(float(np.mean(np.abs(y - b_pred))), 4),
        "goalie_mae": round(float(np.mean(np.abs(y - g_pred))), 4),
        "base_brier_o55": round(float(np.mean((y_o55 - sub["over_55_pct"].values) ** 2)), 5),
        "goalie_brier_o55": round(float(np.mean((y_o55 - sub["over_55_goalie_pct"].values) ** 2)), 5),
        "base_brier_u65": round(float(np.mean((y_u65 - sub["under_65_pct"].values) ** 2)), 5),
        "goalie_brier_u65": round(float(np.mean((y_u65 - sub["under_65_goalie_pct"].values) ** 2)), 5),
    }

    if "fair_total_final" in sub.columns:
        f_sub = sub.dropna(subset=["fair_total_final", "over_55_final_pct", "under_65_final_pct"]).copy()
        if len(f_sub) == len(sub) and not f_sub.empty:
            fy = f_sub[y_col].values
            fy_o55 = (fy > 5.5).astype(float)
            fy_u65 = (fy < 6.5).astype(float)
            f_pred = f_sub["fair_total_final"].values
            res["final_n"] = len(f_sub)
            res["final_rmse"] = round(float(np.sqrt(np.mean((fy - f_pred) ** 2))), 4)
            res["final_mae"] = round(float(np.mean(np.abs(fy - f_pred))), 4)
            res["final_brier_o55"] = round(float(np.mean((fy_o55 - f_sub["over_55_final_pct"].values) ** 2)), 5)
            res["final_brier_u65"] = round(float(np.mean((fy_u65 - f_sub["under_65_final_pct"].values) ** 2)), 5)

    return res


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
            f"- **Total Games Graded in Database:** {len(m)}", ""
        ]

        v2_stats = compute_official_action_stats(m, min_date=V2_START_DATE)
        if v2_stats:
            rec = f"{v2_stats['w']}-{v2_stats['l']}" + (f"-{v2_stats['p']}" if v2_stats["p"] else "")
            t1_rec = f"{v2_stats['t1_w']}-{v2_stats['t1_l']}" + (f"-{v2_stats['t1_p']}" if v2_stats["t1_p"] else "")
            unit_txt = f" | **{v2_stats['units']:+.2f}u ({v2_stats['roi']:+.1f}% ROI)**" if v2_stats["priced_n"] > 0 else ""
            lines += [
                f"## 🏆 Official Record (Since {V2_START_DATE})",
                f"- **Official Plays:** **{rec} ({v2_stats['pct']}%)** across {v2_stats['total']} plays{unit_txt}",
                f"- **🔥🔥 Tier 1 Plays (60%+):** **{t1_rec} ({v2_stats['t1_pct']}%)**",
                ""
            ]

        clv = compute_clv_stats(m, min_date=V2_START_DATE)
        if clv:
            lines.append(
                f"- **Closing Line Value ({clv['n']} plays):** Avg Line CLV `{clv['avg_line_clv']:+.3f}` goals"
                + (f" | Avg Implied Prob CLV `{clv['avg_prob_clv_pct']:+.2f}%` ({clv['n_prob']} plays)" if clv["avg_prob_clv_pct"] is not None else "")
            )
            lines.append("")

        leg_stats = compute_official_action_stats(m, max_date=V2_START_DATE)
        if leg_stats and leg_stats["total"] > 0:
            l_rec = f"{leg_stats['w']}-{leg_stats['l']}" + (f"-{leg_stats['p']}" if leg_stats["p"] else "")
            ls_rec = f"{leg_stats['sw']}-{leg_stats['sl']}" + (f"-{leg_stats['sp']}" if leg_stats["sp"] else "")
            lines += [
                f"## 📦 Legacy v1 Archive (Pre-{V2_START_DATE})",
                f"- **Verified Plays:** **{l_rec} ({leg_stats['pct']}%)** | Straight Priced: **{ls_rec} ({leg_stats['s_pct']}%)**",
                ""
            ]

        for label, dt in ((f"Since {V2_START_DATE}", V2_START_DATE), ("All Graded Games w/ Goalies", None)):
            comp = compute_model_comparison_stats(m, min_date=dt)
            if comp:
                has_fin = "final_rmse" in comp
                hdr = "| Metric | Base xG | + Goalies | + Skaters (Final) |" if has_fin else "| Metric | Base xG | + Goalies | Goalie Edge |"
                sep = "|:---|---:|---:|---:|"
                lines += [
                    f"## 📊 Model Layer Accuracy — {label} ({comp['n']} Games)",
                    hdr, sep,
                    f"| **RMSE** | {comp['base_rmse']:.4f} | {comp['goalie_rmse']:.4f} | {comp['final_rmse']:.4f} |" if has_fin else f"| **RMSE** | {comp['base_rmse']:.4f} | {comp['goalie_rmse']:.4f} | {comp['goalie_rmse'] - comp['base_rmse']:+.4f} |",
                    f"| **MAE** | {comp['base_mae']:.4f} | {comp['goalie_mae']:.4f} | {comp['final_mae']:.4f} |" if has_fin else f"| **MAE** | {comp['base_mae']:.4f} | {comp['goalie_mae']:.4f} | {comp['goalie_mae'] - comp['base_mae']:+.4f} |",
                    f"| **Brier (O5.5)** | {comp['base_brier_o55']:.5f} | {comp['goalie_brier_o55']:.5f} | {comp['final_brier_o55']:.5f} |" if has_fin else f"| **Brier (O5.5)** | {comp['base_brier_o55']:.5f} | {comp['goalie_brier_o55']:.5f} | {comp['goalie_brier_o55'] - comp['base_brier_o55']:+.5f} |",
                    f"| **Brier (U6.5)** | {comp['base_brier_u65']:.5f} | {comp['goalie_brier_u65']:.5f} | {comp['final_brier_u65']:.5f} |" if has_fin else f"| **Brier (U6.5)** | {comp['base_brier_u65']:.5f} | {comp['goalie_brier_u65']:.5f} | {comp['goalie_brier_u65'] - comp['base_brier_u65']:+.5f} |",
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
