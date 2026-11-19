# forward_log.py
# 1) log_predictions(): saves each game's pregame prediction on game day before puck drop
#    and allows pregame goalie/book-line updates ONLY while now < start_time_utc.
# 2) score(): compares logged predictions to actual totals and writes reports/forward_scorecard.md.
import csv
import os
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
import config

LOG_PATH = os.path.join(config.DATA_DIR, "predictions_log.csv")
OLD_FIELDS = [
    "game_id", "game_date", "away_team", "home_team", "start_time_utc",
    "logged_at_utc", "fair_total", "over_55_pct", "under_55_pct",
    "over_65_pct", "under_65_pct",
]
MID_FIELDS = OLD_FIELDS + [
    "fair_total_goalie", "over_55_goalie_pct", "under_55_goalie_pct",
    "over_65_goalie_pct", "under_65_goalie_pct",
]
V3_FIELDS = MID_FIELDS + ["goalies_verified"]
LOG_FIELDS = V3_FIELDS + ["book_line", "book_over_pct", "book_under_pct"]

COMPARE_FIELDS = [
    "fair_total", "over_55_pct", "under_55_pct", "over_65_pct", "under_65_pct",
    "fair_total_goalie", "over_55_goalie_pct", "under_55_goalie_pct",
    "over_65_goalie_pct", "under_65_goalie_pct", "goalies_verified",
    "book_line", "book_over_pct", "book_under_pct",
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
    needs_rewrite = (header != LOG_FIELDS) or any(len(r) != len(LOG_FIELDS) for r in rows[1:])
    if not needs_rewrite:
        return

    clean_rows = []
    for r in rows[1:]:
        if len(r) == len(OLD_FIELDS):
            d = dict(zip(OLD_FIELDS, r))
            for c in LOG_FIELDS[len(OLD_FIELDS):]:
                d[c] = ""
            clean_rows.append(d)
        elif len(r) == len(MID_FIELDS):
            d = dict(zip(MID_FIELDS, r))
            for c in LOG_FIELDS[len(MID_FIELDS):]:
                d[c] = ""
            clean_rows.append(d)
        elif len(r) == len(V3_FIELDS):
            d = dict(zip(V3_FIELDS, r))
            for c in LOG_FIELDS[len(V3_FIELDS):]:
                d[c] = ""
            clean_rows.append(d)
        elif len(r) == len(LOG_FIELDS):
            clean_rows.append(dict(zip(LOG_FIELDS, r)))

    with open(LOG_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(clean_rows)


def _row_differs(old_r, new_r):
    for c in COMPARE_FIELDS:
        ov = str(old_r.get(c, "")).strip()
        nv = str(new_r.get(c, "")).strip()
        if ov == "" and nv == "":
            continue
        if ov == "" and nv != "":
            return True
        if c == "goalies_verified":
            if ov.lower() != nv.lower():
                return True
            continue
        try:
            if abs(float(ov) - float(nv)) > 1e-6:
                return True
        except Exception:
            if ov != nv:
                return True
    return False


def _clean_opt(val):
    return "" if pd.isna(val) or str(val).strip().lower() == "nan" else str(val).strip()


def log_predictions(now=None):
    try:
        _ensure_log_schema()
        now = now or datetime.now(timezone.utc)
        today = (now - timedelta(hours=12)).strftime("%Y-%m-%d")

        proj = pd.read_csv(os.path.join(config.DATA_DIR, "projections.csv"), dtype={"game_id": str})
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"), dtype={"game_id": str})
        merged = proj.merge(sched[["game_id", "start_time_utc"]], on="game_id", how="left")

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
            candidates[gid] = {
                "game_id": gid,
                "game_date": str(r["date"]),
                "away_team": str(r["away"]),
                "home_team": str(r["home"]),
                "start_time_utc": str(r["start_time_utc"]),
                "logged_at_utc": now.isoformat(),
                "fair_total": str(r["fair_total"]),
                "over_55_pct": str(r["over_55_pct"]),
                "under_55_pct": str(r["under_55_pct"]),
                "over_65_pct": str(r["over_65_pct"]),
                "under_65_pct": str(r["under_65_pct"]),
                "fair_total_goalie": str(r.get("fair_total_goalie", r["fair_total"])),
                "over_55_goalie_pct": str(r.get("over_55_goalie_pct", r["over_55_pct"])),
                "under_55_goalie_pct": str(r.get("under_55_goalie_pct", r["under_55_pct"])),
                "over_65_goalie_pct": str(r.get("over_65_goalie_pct", r["over_65_pct"])),
                "under_65_goalie_pct": str(r.get("under_65_goalie_pct", r["under_65_pct"])),
                "goalies_verified": str(r.get("goalies_verified", "False")),
                "book_line": _clean_opt(r.get("book_line", "")),
                "book_over_pct": _clean_opt(r.get("book_over_pct", "")),
                "book_under_pct": _clean_opt(r.get("book_under_pct", "")),
            }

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
                if pd.notna(old_start) and now < old_start and _row_differs(old_row, new_row):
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


def _rmse(x):
    return float(np.sqrt(np.mean(np.square(x))))


def compute_signal_stats(df, o55_col="over_55_pct", u65_col="under_65_pct"):
    sub = df.dropna(subset=[o55_col, u65_col, "actual_total_goals"]).copy()
    if sub.empty:
        return {}

    y = sub["actual_total_goals"].astype(float)
    o55 = sub[o55_col].astype(float)
    u65 = sub[u65_col].astype(float)

    def wl(mask, won_mask):
        m_df = sub[mask]
        w = int(won_mask[mask].sum())
        l = int(len(m_df) - w)
        pct = round(w / len(m_df) * 100, 1) if len(m_df) > 0 else 0.0
        return w, l, pct

    o55_w, o55_l, o55_p = wl(o55 > 0.55, y > 5.5)
    u65_w, u65_l, u65_p = wl(u65 > 0.55, y < 6.5)

    tot_w = o55_w + u65_w
    tot_l = o55_l + u65_l
    tot_p = round(tot_w / (tot_w + tot_l) * 100, 1) if (tot_w + tot_l) > 0 else 0.0

    o60_w, o60_l, o60_p = wl(o55 > 0.60, y > 5.5)
    u60_w, u60_l, u60_p = wl(u65 > 0.60, y < 6.5)

    nt_mask = (o55 > 0.55) & (u65 > 0.55)
    nt_o_w = int(((y > 5.5) & nt_mask).sum())
    nt_u_w = int(((y < 6.5) & nt_mask).sum())
    nt_n = int(nt_mask.sum())
    nt_w = nt_o_w + nt_u_w
    nt_l = (nt_n * 2) - nt_w
    nt_p = round(nt_w / (nt_w + nt_l) * 100, 1) if (nt_w + nt_l) > 0 else 0.0
    nt_exact = int(((y == 6.0) & nt_mask).sum())

    return {
        "n_games": len(sub),
        "o55": (o55_w, o55_l, o55_p),
        "u65": (u65_w, u65_l, u65_p),
        "combined": (tot_w, tot_l, tot_p),
        "o60": (o60_w, o60_l, o60_p),
        "u60": (u60_w, u60_l, u60_p),
        "needle": (nt_w, nt_l, nt_p, nt_n, nt_exact),
    }


def compute_directional_stats(df, o55_col="over_55_pct", u65_col="under_65_pct"):
    sub = df.dropna(subset=[o55_col, u65_col, "actual_total_goals"]).copy()
    if sub.empty:
        return None
    y = sub["actual_total_goals"].astype(float)
    o55 = sub[o55_col].astype(float)
    u65 = sub[u65_col].astype(float)

    pure_over = (o55 > 0.55) & (u65 <= 0.55)
    pure_under = (u65 > 0.55) & (o55 <= 0.55)

    ow = int(((y > 5.5) & pure_over).sum())
    ol = int(pure_over.sum()) - ow
    uw = int(((y < 6.5) & pure_under).sum())
    ul = int(pure_under.sum()) - uw

    tw, tl = ow + uw, ol + ul
    tp = round(tw / (tw + tl) * 100, 1) if (tw + tl) > 0 else 0.0
    return {"o": (ow, ol), "u": (uw, ul), "combined": (tw, tl, tp)}


def compute_book_stats(df, verified_only=False):
    """Grades >55% signals strictly against the actual posted book_line."""
    if "book_line" not in df.columns:
        return None
    sub = df.copy()
    if verified_only and "goalies_verified" in sub.columns:
        sub = sub[sub["goalies_verified"].astype(str).str.lower() == "true"]
    sub["bk"] = pd.to_numeric(sub["book_line"], errors="coerce")
    sub["bo"] = pd.to_numeric(sub.get("book_over_pct"), errors="coerce")
    sub["bu"] = pd.to_numeric(sub.get("book_under_pct"), errors="coerce")
    sub["y"] = pd.to_numeric(sub["actual_total_goals"], errors="coerce")
    sub = sub.dropna(subset=["bk", "bo", "bu", "y"])
    if sub.empty:
        return None

    w, l, pushes = 0, 0, 0
    for _, r in sub.iterrows():
        y, bk, bo, bu = r["y"], r["bk"], r["bo"], r["bu"]
        if bo > 0.55:
            if y > bk: w += 1
            elif y < bk: l += 1
            else: pushes += 1
        elif bu > 0.55:
            if y < bk: w += 1
            elif y > bk: l += 1
            else: pushes += 1
    if (w + l) == 0:
        return None
    pct = round(w / (w + l) * 100, 1)
    return {"w": w, "l": l, "pushes": pushes, "pct": pct, "n_games": len(sub)}


def compute_tier_breakdown(df, o55_col="over_55_pct", u65_col="under_65_pct"):
    sub = df.dropna(subset=[o55_col, u65_col, "actual_total_goals"]).copy()
    if sub.empty:
        return []

    sigs = []
    for _, r in sub.iterrows():
        y = float(r["actual_total_goals"])
        o55 = float(r[o55_col])
        u65 = float(r[u65_col])
        if o55 > 0.55:
            sigs.append((o55, 1 if y > 5.5 else 0))
        if u65 > 0.55:
            sigs.append((u65, 1 if y < 6.5 else 0))

    if not sigs:
        return []

    tiers = [
        ("🔥🔥 Tier 1 (60.0%+)", 0.60, 1.01, True),
        ("⚡ Tier 2 (57.5%–59.9%)", 0.575, 0.60, True),
        ("✅ Tier 3 (55.0%–57.4%)", 0.55, 0.575, False),
    ]
    out = []
    for label, lo, hi, inclusive_lo in tiers:
        if inclusive_lo:
            bucket = [s for s in sigs if lo <= s[0] < hi]
        else:
            bucket = [s for s in sigs if lo < s[0] < hi]
        n = len(bucket)
        if n > 0:
            w = sum(s[1] for s in bucket)
            l = n - w
            win_pct = round(w / n * 100, 1)
            exp_pct = round(sum(s[0] for s in bucket) / n * 100, 1)
        else:
            w, l, win_pct, exp_pct = 0, 0, 0.0, 0.0
        out.append({
            "label": label, "w": w, "l": l,
            "win_pct": win_pct, "exp_pct": exp_pct, "n": n
        })
    return out


def compute_rolling_stats(df, days=7, o55_col="over_55_pct", u65_col="under_65_pct"):
    if df.empty or "game_date" not in df.columns:
        return None
    sub = df.copy()
    sub["dt"] = pd.to_datetime(sub["game_date"], errors="coerce")
    sub = sub.dropna(subset=["dt"])
    if sub.empty:
        return None
    cutoff = sub["dt"].max() - timedelta(days=days - 1)
    recent = sub[sub["dt"] >= cutoff]
    stats = compute_signal_stats(recent, o55_col, u65_col)
    return stats if stats else None


def compute_streak_and_last_n(df, n=10):
    if df.empty:
        return None
    sub = df.dropna(subset=["over_55_pct", "under_65_pct", "actual_total_goals"]).copy()
    sort_cols = [c for c in ["game_date", "start_time_utc", "game_id"] if c in sub.columns]
    if sort_cols:
        sub = sub.sort_values(sort_cols)

    outcomes = []
    for _, r in sub.iterrows():
        y = float(r["actual_total_goals"])
        o55 = float(r["over_55_pct"])
        u65 = float(r["under_65_pct"])
        if o55 > 0.55:
            outcomes.append(1 if y > 5.5 else 0)
        if u65 > 0.55:
            outcomes.append(1 if y < 6.5 else 0)

    if not outcomes:
        return None

    last_n = outcomes[-n:]
    ln_w = sum(last_n)
    ln_l = len(last_n) - ln_w
    ln_pct = round(ln_w / len(last_n) * 100, 1)

    last_val = outcomes[-1]
    streak_len = 0
    for val in reversed(outcomes):
        if val == last_val:
            streak_len += 1
        else:
            break
    streak_str = f"🔥 W{streak_len}" if last_val == 1 else f"❄️ L{streak_len}"

    return {
        "last_n": (ln_w, ln_l, ln_pct, len(last_n)),
        "streak": streak_str,
    }


def compute_trap_stats(df):
    if "fair_total_goalie" not in df.columns:
        return None
    sub = df.dropna(subset=["fair_total", "fair_total_goalie", "actual_total_goals"]).copy()
    if "goalies_verified" in sub.columns:
        sub = sub[sub["goalies_verified"].astype(str).str.lower() == "true"]
    if sub.empty:
        return None

    over_traps_total, over_traps_saved = 0, 0
    under_traps_total, under_traps_saved = 0, 0
    boosts_total, boosts_won = 0, 0

    for _, r in sub.iterrows():
        base_f = float(r["fair_total"])
        g_f = float(r["fair_total_goalie"])
        o55_base = float(r["over_55_pct"])
        u65_base = float(r["under_65_pct"])
        y = float(r["actual_total_goals"])

        net_suppression = base_f - g_f
        if o55_base > 0.55 and net_suppression >= 0.16:
            over_traps_total += 1
            if y < 5.5:
                over_traps_saved += 1
        elif u65_base > 0.55 and net_suppression <= -0.16:
            under_traps_total += 1
            if y > 6.5:
                under_traps_saved += 1
        elif o55_base > 0.55 and net_suppression <= -0.12:
            boosts_total += 1
            if y > 5.5:
                boosts_won += 1

    if (over_traps_total + under_traps_total + boosts_total) == 0:
        return None

    return {
        "over_traps": (over_traps_saved, over_traps_total),
        "under_traps": (under_traps_saved, under_traps_total),
        "boosts": (boosts_won, boosts_total),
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
        log["game_id"] = log["game_id"].astype(int)
        hist["gameId"] = hist["gameId"].astype(int)

        season_mean = hist.groupby("season")["actual_total_goals"].mean()
        season_over55 = hist.groupby("season")["actual_total_goals"].apply(lambda s: (s > 5.5).mean())
        season_over65 = hist.groupby("season")["actual_total_goals"].apply(lambda s: (s > 6.5).mean())

        m = log.merge(
            hist[["gameId", "season", "actual_total_goals"]],
            left_on="game_id", right_on="gameId", how="inner",
        ).sort_values(["game_date", "start_time_utc"])

        if not m.empty:
            m.to_csv(os.path.join(config.DATA_DIR, "graded_predictions.csv"), index=False)

        n = len(m)
        pending = len(log) - n

        lines = [
            "# Forward Scorecard", "",
            f"*Updated: {config.get_utc_timestamp()}*", "",
            f"- **Predictions logged:** {len(log)}",
            f"- **Scored (finished):** {n}",
            f"- **Pending:** {pending}", ""
        ]

        if n == 0:
            lines.append("Nothing to score yet.")
            with open(out_path, "w") as f:
                f.write("\n".join(lines))
            return {"status": "YELLOW", "scored": 0, "error": ""}

        base_stats = compute_signal_stats(m, "over_55_pct", "under_65_pct")
        dir_stats = compute_directional_stats(m, "over_55_pct", "under_65_pct")
        recent_7d = compute_rolling_stats(m, days=7)
        streak_info = compute_streak_and_last_n(m, n=10)
        if base_stats:
            ow, ol, op = base_stats["o55"]
            uw, ul, up = base_stats["u65"]
            cw, cl, cp = base_stats["combined"]
            o6w, o6l, o6p = base_stats["o60"]
            u6w, u6l, u6p = base_stats["u60"]
            nw, nl, npct, nn, nexact = base_stats["needle"]

            lines += [
                "## 🏆 Live Signal Win-Loss Record (Pure xG Baseline)",
                f"- **COMBINED HIGH CONFIDENCE (>55%):** **{cw}-{cl} ({cp}%)**",
                f"- **Over 5.5 (>55%):** {ow}-{ol} ({op}%) | **Under 6.5 (>55%):** {uw}-{ul} ({up}%)",
            ]
            if dir_stats:
                dw, dl, dp = dir_stats["combined"]
                dow, dol = dir_stats["o"]
                duw, dul = dir_stats["u"]
                lines.append(f"- **PURE DIRECTIONAL (No Toss-Ups):** **{dw}-{dl} ({dp}%)** *(Over: {dow}-{dol} | Under: {duw}-{dul})*")
            lines += [
                f"- **Extreme (>60%):** Over 5.5: {o6w}-{o6l} ({o6p}%) | Under 6.5: {u6w}-{u6l} ({u6p}%)",
                f"- **6-Goal Middle Toss-Ups:** {nw}-{nl} ({npct}%) across {nn} games ({nexact} exact 6-goal double hits)",
            ]
            if recent_7d and recent_7d.get("combined"):
                rw, rl, rp = recent_7d["combined"]
                lines.append(f"- **Last 7 Days Momentum (>55%):** **{rw}-{rl} ({rp}%)**")
            if streak_info:
                lnw, lnl, lnp, lnn = streak_info["last_n"]
                lines.append(f"- **Last {lnn} Signals:** **{lnw}-{lnl} ({lnp}%)** | **Current Streak:** {streak_info['streak']}")
            lines.append("")

        bk_all = compute_book_stats(m, verified_only=False)
        bk_ver = compute_book_stats(m, verified_only=True)
        if bk_all or bk_ver:
            lines.append("## 💎 Record vs. Posted Book Line (>55% Win Prob)")
            if bk_ver:
                lines.append(f"- **Verified Goalie Edges vs. Book:** **{bk_ver['w']}-{bk_ver['l']} ({bk_ver['pct']}%)** *({bk_ver['n_games']} games)*")
            if bk_all:
                lines.append(f"- **All Games vs. Book:** {bk_all['w']}-{bk_all['l']} ({bk_all['pct']}%) *({bk_all['n_games']} games)*")
            lines.append("")

        tiers = compute_tier_breakdown(m, "over_55_pct", "under_65_pct")
        if tiers:
            lines += [
                "## 📶 Signal Strength Tracking (Pure xG Baseline)",
                "| Signal Tier | Record | Actual Win % | Expected % |",
                "|:---|:---:|:---:|:---:|",
            ]
            for t in tiers:
                lines.append(f"| {t['label']} | {t['w']}-{t['l']} | **{t['win_pct']}%** | {t['exp_pct']}% |")
            lines.append("")

        if "goalies_verified" in m.columns:
            g_df = m[m["goalies_verified"].astype(str).str.lower() == "true"]
            if not g_df.empty:
                g_stats = compute_signal_stats(g_df, "over_55_goalie_pct", "under_65_goalie_pct")
                b_sub = compute_signal_stats(g_df, "over_55_pct", "under_65_pct")
                if g_stats and b_sub:
                    gw, gl, gp = g_stats["combined"]
                    bw, bl, bp = b_sub["combined"]
                    lines += [
                        f"## 🥅 Verified Goalie-Adjusted vs Pure xG (Live A/B Test — {g_stats['n_games']} Verified Games)",
                        f"- **Goalie-Adjusted (>55%):** **{gw}-{gl} ({gp}%)**",
                        f"- **Pure xG Same Games (>55%):** {bw}-{bl} ({bp}%)",
                    ]
                    trap_stats = compute_trap_stats(g_df)
                    if trap_stats:
                        ots, ott = trap_stats["over_traps"]
                        uts, utt = trap_stats["under_traps"]
                        bwon, btot = trap_stats["boosts"]
                        if ott > 0:
                            lines.append(f"- **🛑 Over Traps Defused (stayed <5.5):** {ots}/{ott} ({round(ots/ott*100,1)}%)")
                        if utt > 0:
                            lines.append(f"- **🛑 Under Vulnerabilities Caught (went >6.5):** {uts}/{utt} ({round(uts/utt*100,1)}%)")
                        if btot > 0:
                            lines.append(f"- **🔥 Green Light Over Boosts Won:** {bwon}/{btot} ({round(bwon/btot*100,1)}%)")
                    lines.append("")

        latest_date = str(m["game_date"].max())
        recap_df = m[m["game_date"].astype(str) == latest_date]
        if not recap_df.empty:
            lines.append(f"## 📅 Latest Completed Slate ({latest_date} — Pure xG)")
            for _, r in recap_df.iterrows():
                act = float(r["actual_total_goals"])
                o55_val = float(r["over_55_pct"])
                u65_val = float(r["under_65_pct"])
                fair_val = float(r["fair_total"])
                sigs = []
                if o55_val > 0.55:
                    sigs.append(f"O5.5 ({round(o55_val*100,1)}%) {'✅' if act > 5.5 else '❌'}")
                if u65_val > 0.55:
                    sigs.append(f"U6.5 ({round(u65_val*100,1)}%) {'✅' if act < 6.5 else '❌'}")
                sig_txt = " | ".join(sigs) if sigs else "No >55% signal"

                g_note = ""
                if str(r.get("goalies_verified", "")).lower() == "true":
                    gf = float(r["fair_total_goalie"])
                    if abs(gf - fair_val) >= 0.05:
                        g_note = f" *(🔒 Goalie Adj: {gf:.2f})*"
                bk_val = pd.to_numeric(r.get("book_line"), errors="coerce")
                bk_note = f" | Book: {bk_val}" if pd.notna(bk_val) else ""
                lines.append(f"- **{r['away_team']} @ {r['home_team']}** | Base: {fair_val:.2f}{g_note}{bk_note} | Actual: **{int(act)}** | {sig_txt}")
            lines.append("")

        y = m["actual_total_goals"].values.astype(float)
        pred = m["fair_total"].values.astype(float)
        base = m["season"].map(lambda s: season_mean.get(s - 1, np.nan)).values.astype(float)

        err = y - pred
        lines += [
            "## 📊 Total Goals Accuracy (Pure xG Baseline)",
            f"- **MAE:** {np.mean(np.abs(err)):.4f}",
            f"- **RMSE (model):** {_rmse(err):.4f}",
            f"- **Bias (mean predicted minus actual):** {np.mean(pred - y):+.4f}",
        ]

        ok = ~np.isnan(base)
        if ok.sum() > 0:
            base_rmse = _rmse(y[ok] - base[ok])
            mod_rmse = _rmse(y[ok] - pred[ok])
            imp = (base_rmse - mod_rmse) / base_rmse * 100.0
            lines += [
                f"- **RMSE (prior-season average baseline):** {base_rmse:.4f}",
                f"- **RMSE improvement vs baseline:** {imp:+.2f}%",
            ]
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

        lines += ["", "## Over/Under Probability Quality (Brier, lower is better)"]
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
