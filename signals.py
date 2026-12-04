# signals.py
import os
import re
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import config
from exchange_log import EX_GRADED_PATH, EX_LOG_PATH, compute_exchange_stats
from forward_log import (
    LOG_PATH,
    V2_START_DATE,
    calc_pick_units,
    compute_clv_stats,
    compute_model_comparison_stats,
    compute_official_action_stats,
    grade_pick_outcome,
    pick_odds_for_row,
    _pick_probability,
    _resolve_row_pick,
)
from market_lines import american_to_implied_prob
from prediction_markets import fetch_prediction_market_books, kalshi_taker_fee
from project import MARKET_MODEL_ALPHA, build_base_pmf, get_nhl_empirical_probs, tilt_pmf_to_mean

MIN_STRAIGHT_EDGE = 0.30
MIN_STRAIGHT_PROB = 0.555
MIN_EV_PROB_BUFFER = 0.04
LEAN_MIN_EV_PCT = 3.0


def _safe_float(val, fallback=0.0):
    v = pd.to_numeric(val, errors="coerce")
    if pd.isna(v):
        return float(fallback) if fallback is not None else None
    return float(v)


def _format_ct_time(utc_str):
    try:
        dt = pd.to_datetime(utc_str, utc=True)
        ct = dt.astimezone(config.CT_TZ)
        hour = ct.strftime("%I").lstrip("0") or "12"
        return f"{hour}:{ct.strftime('%M%p').lower()} CT"
    except Exception:
        return "TBD"


def _is_game_started(utc_str, now_utc):
    dt = pd.to_datetime(utc_str, utc=True, errors="coerce")
    return bool(pd.notna(dt) and now_utc >= dt)


def _format_day_label(date_str):
    try:
        dt = datetime.strptime(str(date_str), "%Y-%m-%d")
        return f"{dt.strftime('%a, %b')} {dt.day}"
    except Exception:
        return str(date_str)


def _format_short_md(date_str):
    try:
        dt = datetime.strptime(str(date_str), "%Y-%m-%d")
        return f"{dt.month}/{dt.day}"
    except Exception:
        return str(date_str)


def _tier_badge(prob):
    if prob >= 0.60:
        return "🔥🔥"
    if prob >= 0.575:
        return "⚡"
    return "✅"


def _call_prefix(prob, is_over):
    badge = _tier_badge(prob)
    return f"{badge} 🔥" if is_over else f"{badge} 🧊"


def _compact_goalie(goalie_str):
    s = str(goalie_str)
    if "(" in s:
        name = s.split("(")[0].strip()
        status = s.split("(")[1].replace(")", "").strip().upper()
    else:
        name, status = s.strip(), "UNKNOWN"
    last_name = name.split()[-1] if name else "Unknown"
    dot = "🟢" if status == "CONFIRMED" else ("🟡" if status == "PROJECTED" else "⚪")
    return f"{dot} {last_name}"


def _format_odds_tag(odds_val):
    v = pd.to_numeric(odds_val, errors="coerce")
    if pd.isna(v):
        return ""
    iv = int(round(float(v)))
    return f" `{iv:+d}`"


def _calc_ev_and_fair_odds(prob, odds_val):
    p = _safe_float(prob, fallback=None)
    if p is None or p <= 0.0 or p >= 1.0:
        return None, None, None

    fair_odds = None
    if 0.01 < p < 0.99:
        fair_odds = -int(round(100.0 * p / (1.0 - p))) if p >= 0.5 else int(round(100.0 * (1.0 - p) / p))

    o = pd.to_numeric(odds_val, errors="coerce")
    if pd.isna(o):
        return None, None, fair_odds
    ov = float(o)
    be = american_to_implied_prob(ov)
    dec = (1.0 + 100.0 / abs(ov)) if ov < 0 else (1.0 + ov / 100.0)
    ev_pct = (p * dec - 1.0) * 100.0
    be_pct = be * 100.0 if be is not None else None
    return round(ev_pct, 1), (round(be_pct, 1) if be_pct is not None else None), fair_odds


def _get_fair_total(r):
    for col in ("fair_total_final", "fair_total_goalie", "fair_total"):
        v = pd.to_numeric(r.get(col), errors="coerce")
        if pd.notna(v):
            return float(v)
    return 0.0


def _load_base_pmf():
    try:
        feat_path = os.path.join(config.DATA_DIR, "model_features.csv")
        if not os.path.exists(feat_path):
            return None
        df_feat = pd.read_csv(feat_path, usecols=["season", "sportsbook_total_goals"])
        totals = df_feat[df_feat["season"] >= 2021]["sportsbook_total_goals"].dropna()
        return build_base_pmf(totals) if not totals.empty else None
    except Exception:
        return None


def _format_exchange_quote_for_line(books_for_game, line_val, is_over_side=True, espn_odds=None, only_if_beats=False):
    if not books_for_game or pd.isna(line_val):
        return ""
    lv = float(line_val)
    p_info = books_for_game.get("poly", {}).get(lv)
    k_info = books_for_game.get("kalshi", {}).get(lv)
    if not p_info and not k_info:
        return ""

    espn_be = american_to_implied_prob(pd.to_numeric(espn_odds, errors="coerce"))
    parts = []
    beats_espn = False

    for lbl, info in (("Poly", p_info), ("Kalshi", k_info)):
        if not info:
            continue
        bid = info["bid"] if is_over_side else round(1.0 - info["ask"], 3)
        ask = info["ask"] if is_over_side else round(1.0 - info["bid"], 3)
        parts.append(f"{lbl} `{round(bid * 100)}/{round(ask * 100)}¢`")
        if espn_be is not None:
            if (espn_be - bid) >= 0.015 or (espn_be - ask) >= 0.015:
                beats_espn = True

    if only_if_beats and not beats_espn:
        return ""
    return " · ".join(parts)


def _compute_exchange_opportunities(df_scope, books, base_pmf):
    if df_scope.empty or not books or base_pmf is None:
        return [], [], 0

    drawer_rows = []
    today_top_spots = []
    edge_count = 0

    for _, r in df_scope.sort_values(["date", "start_time_utc"]).iterrows():
        key = (str(r["date"]), str(r["away"]), str(r["home"]))
        b = books.get(key)
        if not b:
            continue

        fair = _get_fair_total(r)
        pmf_m = tilt_pmf_to_mean(base_pmf, fair)
        d_short = _format_short_md(r["date"])
        match_lbl = f"**{r['away']} @ {r['home']}** ({d_short})"

        poly_map = b.get("poly", {})
        kalshi_map = b.get("kalshi", {})
        all_lines = sorted(set(poly_map.keys()) | set(kalshi_map.keys()))

        for lv in all_lines:
            m_over, _, _ = get_nhl_empirical_probs(pmf_m, lv)
            p_info = poly_map.get(lv)
            k_info = kalshi_map.get(lv)

            mids = [x["mid"] for x in (p_info, k_info) if x]
            mkt_mid = float(np.mean(mids)) if mids else m_over
            blend_over = MARKET_MODEL_ALPHA * m_over + (1.0 - MARKET_MODEL_ALPHA) * mkt_mid
            blend_under = 1.0 - blend_over

            best_edge, best_txt, best_short = -99.0, "➖ Fair", ""
            for ex_name, info in (("Poly", p_info), ("Kalshi", k_info)):
                if not info:
                    continue
                o_bid, o_ask = info["bid"], info["ask"]
                u_bid, u_ask = round(1.0 - o_ask, 3), round(1.0 - o_bid, 3)

                for side_lbl, p_est, s_bid, s_ask in (
                    ("O", blend_over, o_bid, o_ask),
                    ("U", blend_under, u_bid, u_ask),
                ):
                    fee = kalshi_taker_fee(s_ask) if ex_name == "Kalshi" else 0.0
                    take_edge = p_est - (s_ask + fee)
                    make_edge = p_est - s_bid
                    if take_edge >= 0.025 and take_edge > best_edge:
                        best_edge = take_edge
                        best_txt = f"🔥 **{ex_name} Take {side_lbl}{lv:.1f}** @{round(s_ask*100)}¢ *({take_edge*100:+.1f}¢)*"
                        best_short = f"**{r['away']} @ {r['home']}** {ex_name} Take {side_lbl}{lv:.1f} `{round(s_ask*100)}¢` *({take_edge*100:+.1f}¢)*"
                    elif make_edge >= 0.035 and make_edge > best_edge:
                        best_edge = make_edge
                        best_txt = f"💡 **{ex_name} Bid {side_lbl}{lv:.1f}** @{round(s_bid*100)}¢ *({make_edge*100:+.1f}¢)*"
                        best_short = f"**{r['away']} @ {r['home']}** {ex_name} Bid {side_lbl}{lv:.1f} `{round(s_bid*100)}¢` *({make_edge*100:+.1f}¢)*"

            if lv not in (5.5, 6.5) and best_edge < 0.035:
                continue
            if best_edge >= 0.025:
                edge_count += 1
                if r.get("_is_today", False) and best_short:
                    today_top_spots.append((best_edge, best_short))

            p_str = f"`{round(p_info['bid']*100)}/{round(p_info['ask']*100)}¢`" if p_info else "-"
            k_str = f"`{round(k_info['bid']*100)}/{round(k_info['ask']*100)}¢`" if k_info else "-"
            drawer_rows.append(
                f"| {match_lbl} | **{lv:.1f}** | `{round(blend_over*100)}¢` | {p_str} | {k_str} | {best_txt} |"
            )

    today_top_spots.sort(key=lambda x: x[0], reverse=True)
    return drawer_rows, [x[1] for x in today_top_spots[:4]], edge_count


def _check_on_deck(r):
    disp = str(r.get("call_display", ""))
    is_early = "Early Value" in disp
    verified = str(r.get("goalies_verified", "")).strip().lower() == "true"
    if verified and not is_early:
        return None

    bk = pd.to_numeric(r.get("book_line"), errors="coerce")
    bo = pd.to_numeric(r.get("book_over_pct"), errors="coerce")
    bu = pd.to_numeric(r.get("book_under_pct"), errors="coerce")
    if pd.isna(bk) or pd.isna(bo) or pd.isna(bu):
        return None

    fair = _get_fair_total(r)
    bk_f, bo_f, bu_f = float(bk), float(bo), float(bu)
    o_odds, u_odds = r.get("over_odds"), r.get("under_odds")
    be_o = american_to_implied_prob(pd.to_numeric(o_odds, errors="coerce"))
    be_u = american_to_implied_prob(pd.to_numeric(u_odds, errors="coerce"))
    req_o = max(MIN_STRAIGHT_PROB, be_o + MIN_EV_PROB_BUFFER) if be_o is not None else MIN_STRAIGHT_PROB
    req_u = max(MIN_STRAIGHT_PROB, be_u + MIN_EV_PROB_BUFFER) if be_u is not None else MIN_STRAIGHT_PROB
    tag = " [T-90m]" if is_early else ""

    if bo_f >= req_o and (fair - bk_f) >= MIN_STRAIGHT_EDGE:
        ev_pct, _, _ = _calc_ev_and_fair_odds(bo_f, o_odds)
        ev_s = f" (EV {ev_pct:+.1f}%)" if ev_pct is not None else ""
        return f"**{r['away']} @ {r['home']}** O{bk_f:.1f} `{round(bo_f * 100)}%`{_format_odds_tag(o_odds)}{ev_s}{tag}"
    if bu_f >= req_u and (bk_f - fair) >= MIN_STRAIGHT_EDGE:
        ev_pct, _, _ = _calc_ev_and_fair_odds(bu_f, u_odds)
        ev_s = f" (EV {ev_pct:+.1f}%)" if ev_pct is not None else ""
        return f"**{r['away']} @ {r['home']}** U{bk_f:.1f} `{round(bu_f * 100)}%`{_format_odds_tag(u_odds)}{ev_s}{tag}"
    return None


def _format_master_call(r, started=False, books_for_game=None):
    pick = str(r.get("official_pick", "PASS")).strip().upper()
    prob = _safe_float(r.get("pick_prob"), fallback=0.0)
    disp = str(r.get("call_display", "Pass"))
    if disp.lower() in ("", "nan", "none"):
        disp = "Pass"

    bk = pd.to_numeric(r.get("book_line"), errors="coerce")

    if pick.startswith("OVER "):
        odds_val = r.get("over_odds")
        ev_pct, _, _ = _calc_ev_and_fair_odds(prob, odds_val)
        ev_str = f"<br>*EV {ev_pct:+.1f}%*" if ev_pct is not None else ""
        ex_note = _format_exchange_quote_for_line(books_for_game, bk, True, odds_val, only_if_beats=True)
        ex_str = f"<br>🏦 {ex_note}" if ex_note else ""
        return f"{_call_prefix(prob, True)} **{pick} ({round(prob * 100)}%)**{_format_odds_tag(odds_val)}{ev_str}{ex_str}"

    if pick.startswith("UNDER "):
        odds_val = r.get("under_odds")
        ev_pct, _, _ = _calc_ev_and_fair_odds(prob, odds_val)
        ev_str = f"<br>*EV {ev_pct:+.1f}%*" if ev_pct is not None else ""
        ex_note = _format_exchange_quote_for_line(books_for_game, bk, False, odds_val, only_if_beats=True)
        ex_str = f"<br>🏦 {ex_note}" if ex_note else ""
        return f"{_call_prefix(prob, False)} **{pick} ({round(prob * 100)}%)**{_format_odds_tag(odds_val)}{ev_str}{ex_str}"

    bo = pd.to_numeric(r.get("book_over_pct"), errors="coerce")
    bu = pd.to_numeric(r.get("book_under_pct"), errors="coerce")

    if pd.notna(bk) and pd.notna(bo) and pd.notna(bu):
        is_over = float(bo) >= float(bu)
        if is_over:
            side, sp, s_odds = "O", float(bo), r.get("over_odds")
        else:
            side, sp, s_odds = "U", float(bu), r.get("under_odds")
        odds_tag = _format_odds_tag(s_odds)
        ev_pct, _, _ = _calc_ev_and_fair_odds(sp, s_odds)
        ev_tag = f" *(EV {ev_pct:+.1f}%)*" if ev_pct is not None else ""
        if "Early Value" in disp:
            prefix = "⏰ Early"
        elif "Pending" in disp:
            prefix = "⏳ Pending"
        elif (not started) and (ev_pct is not None) and (ev_pct >= LEAN_MIN_EV_PCT):
            prefix = "💡 Lean"
        else:
            prefix = "Pass"
        ex_str = ""
        if not started:
            ex_note = _format_exchange_quote_for_line(books_for_game, bk, is_over, s_odds, only_if_beats=True)
            if ex_note:
                ex_str = f"<br>🏦 {ex_note}"
        return f"*{prefix} · {side}{float(bk):.1f} {round(sp * 100)}%*{odds_tag}{ev_tag}{ex_str}"

    if "Pending" in disp:
        return f"*{disp}*"
    return f"*{disp.replace('➖ ', '')}*"


def _get_b2b_teams(target_date_str):
    b2b = set()
    try:
        yesterday = (datetime.strptime(target_date_str, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if os.path.exists(sched_path):
            sched = pd.read_csv(sched_path)
            sched["gd"] = pd.to_datetime(sched["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
            yest = sched[sched["gd"] == yesterday]
            b2b.update(yest["away_team"].dropna().astype(str))
            b2b.update(yest["home_team"].dropna().astype(str))
    except Exception:
        pass
    return b2b


def _read_feed_status():
    parts = []
    for fname in ("goalie_source.txt", "skater_source.txt", "market_source.txt"):
        fpath = os.path.join(config.DATA_DIR, fname)
        if os.path.exists(fpath):
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    txt = f.read().strip()
                if txt:
                    txt = re.sub(r"\s*\[\d+\s+(?:unmatched|unmapped)\]", "", txt)
                    txt = (
                        txt.replace("Live MoneyPuck Synced", "Goalies")
                        .replace("Star Skaters & ESPN", "Stars/Inj")
                        .replace("Cached Skaters & Live ESPN", "Cached Stars/ESPN")
                        .replace("ESPN Market Lines", "ESPN")
                    )
                    parts.append(txt)
            except Exception:
                pass
    return " · ".join(parts) if parts else "🟡 Feed Status Unknown"


def _load_triggered_today_map(today_str):
    tmap = {}
    if not os.path.exists(LOG_PATH):
        return tmap
    try:
        log_df = pd.read_csv(LOG_PATH, dtype=str, keep_default_na=False)
        sub = log_df[log_df["game_date"] == today_str]
        for _, r in sub.iterrows():
            if str(r.get("was_triggered", "")).strip().lower() == "true":
                tp = str(r.get("trigger_pick", "")).strip().upper()
                if tp.startswith(("OVER ", "UNDER ")):
                    tmap[str(r["game_id"])] = r.to_dict()
    except Exception:
        pass
    return tmap


def _load_triggered_exchange_today_map(today_str):
    tmap = {}
    if not os.path.exists(EX_LOG_PATH):
        return tmap
    try:
        log_df = pd.read_csv(EX_LOG_PATH, dtype=str, keep_default_na=False)
        sub = log_df[log_df["game_date"] == today_str]
        for _, r in sub.iterrows():
            if str(r.get("was_triggered", "")).strip().lower() == "true":
                tp = str(r.get("trigger_pick", "")).strip().upper()
                if tp.startswith(("OVER ", "UNDER ")):
                    tmap[str(r["game_id"])] = r.to_dict()
    except Exception:
        pass
    return tmap


def _fmt_record(w, l, p):
    return f"{w}-{l}" + (f"-{p}" if p > 0 else "")


def _build_hud_table():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if os.path.exists(graded_path):
        try:
            m = pd.read_csv(graded_path)
        except Exception:
            m = pd.DataFrame()
    else:
        m = pd.DataFrame()

    stats = compute_official_action_stats(m, min_date=V2_START_DATE)
    rec = _fmt_record(stats["w"], stats["l"], stats["p"])
    t1_rec = _fmt_record(stats["t1_w"], stats["t1_l"], stats["t1_p"])
    pct_str = f"{stats['pct']}%" if (stats["w"] + stats["l"]) > 0 else "—"
    unit_str = f"**{stats['units']:+.2f}u**" if stats["priced_n"] > 0 else "**—**"

    ex_m = pd.DataFrame()
    if os.path.exists(EX_GRADED_PATH):
        try:
            ex_m = pd.read_csv(EX_GRADED_PATH)
        except Exception:
            ex_m = pd.DataFrame()
    ex_stats = compute_exchange_stats(ex_m)
    ex_rec = _fmt_record(ex_stats["w"], ex_stats["l"], ex_stats["p"])
    ex_pct = f"{ex_stats['pct']}%" if (ex_stats["w"] + ex_stats["l"]) > 0 else "—"
    ex_units = f"**{ex_stats['units']:+.2f}u**" if ex_stats["total"] > 0 else "**—**"

    lines = [
        f"## 🏆 Official Records (Since {V2_START_DATE})",
        "| Track | Record | Win % | Units | Tier 1 (60%+) |",
        "|:---|:---:|:---:|:---:|:---:|",
        f"| **Sportsbook (ESPN)** | **{rec}** | **{pct_str}** | {unit_str} | **{t1_rec}** |",
        f"| **Exchange (Poly/Kalshi)** | **{ex_rec}** | **{ex_pct}** | {ex_units} | — |",
    ]

    clv = compute_clv_stats(m, min_date=V2_START_DATE)
    if clv:
        prob_txt = f" · Prob CLV: **{clv['avg_prob_clv_pct']:+.2f}%**" if clv["avg_prob_clv_pct"] is not None else ""
        p_word = "play" if clv["n"] == 1 else "plays"
        lines.append(f"\n*ESPN CLV ({clv['n']} {p_word}): Line CLV **{clv['avg_line_clv']:+.3f}**{prob_txt}*")

    lines.append("")
    return lines


def _build_injury_drawer(df_all, today, tomorrow):
    sub = df_all[df_all["date"].isin([today, tomorrow])].copy()
    if sub.empty or "skater_delta" not in sub.columns:
        return []
    sub["abs_inj"] = pd.to_numeric(sub["skater_delta"], errors="coerce").abs().fillna(0.0)
    sub["notes_clean"] = sub.get("skater_notes", pd.Series("", index=sub.index)).astype(str).replace({"nan": "", "None": ""}).str.strip()
    impacted = sub[(sub["abs_inj"] >= 0.03) & (sub["notes_clean"] != "")].sort_values("abs_inj", ascending=False)
    if impacted.empty:
        return []

    g_word = "Game" if len(impacted) == 1 else "Games"
    lines = [
        "<details>",
        f"<summary>🏥 Star Injury Impacts ({len(impacted)} {g_word} — TOI>=17.5m, Active 1.00x) — Tap to expand</summary>",
        "",
        "| Date | Matchup | Adj | Missing Star Skaters |",
        "|:---|:---|---:|:---|",
    ]
    for _, r in impacted.iterrows():
        d_short = _format_short_md(r["date"])
        sd = float(r["skater_delta"])
        lines.append(f"| {d_short} | **{r['away']} @ {r['home']}** | `{sd:+.2f}` | {r['notes_clean']} |")

    lines += ["", "</details>", ""]
    return lines


def _build_tomorrow_lookahead(df_all, tomorrow_str):
    df_tom = df_all[df_all["date"] == tomorrow_str].copy()
    if df_tom.empty:
        return []

    day_lbl = _format_day_label(tomorrow_str)
    short_md = _format_short_md(tomorrow_str)
    table_rows = []
    lean_count = 0

    for _, r in df_tom.sort_values("start_time_utc").iterrows():
        fair = _get_fair_total(r)
        sk_d = pd.to_numeric(r.get("skater_delta"), errors="coerce")
        inj_note = f"<br>*(🏥{float(sk_d):+.2f})*" if pd.notna(sk_d) and abs(float(sk_d)) >= 0.04 else ""
        tm = _format_ct_time(r.get("start_time_utc", ""))

        bk = pd.to_numeric(r.get("book_line"), errors="coerce")
        bo = pd.to_numeric(r.get("book_over_pct"), errors="coerce")
        bu = pd.to_numeric(r.get("book_under_pct"), errors="coerce")

        if pd.notna(bk) and pd.notna(bo) and pd.notna(bu):
            bk_f, bo_f, bu_f = float(bk), float(bo), float(bu)
            fb_str = f"**{fair:.2f}** vs {bk_f:.1f}{inj_note}"

            o_odds = r.get("over_odds")
            u_odds = r.get("under_odds")
            be_o = american_to_implied_prob(pd.to_numeric(o_odds, errors="coerce"))
            be_u = american_to_implied_prob(pd.to_numeric(u_odds, errors="coerce"))
            req_o = max(MIN_STRAIGHT_PROB, be_o + MIN_EV_PROB_BUFFER) if be_o is not None else MIN_STRAIGHT_PROB
            req_u = max(MIN_STRAIGHT_PROB, be_u + MIN_EV_PROB_BUFFER) if be_u is not None else MIN_STRAIGHT_PROB

            if bo_f >= req_o and (fair - bk_f) >= MIN_STRAIGHT_EDGE:
                lean_count += 1
                ev_pct, _, _ = _calc_ev_and_fair_odds(bo_f, o_odds)
                ev_s = f" *(EV {ev_pct:+.1f}%)*" if ev_pct is not None else ""
                lean = f"{_call_prefix(bo_f, True)} **O{bk_f:.1f} ({round(bo_f * 100)}%)**{_format_odds_tag(o_odds)}{ev_s}"
            elif bu_f >= req_u and (bk_f - fair) >= MIN_STRAIGHT_EDGE:
                lean_count += 1
                ev_pct, _, _ = _calc_ev_and_fair_odds(bu_f, u_odds)
                ev_s = f" *(EV {ev_pct:+.1f}%)*" if ev_pct is not None else ""
                lean = f"{_call_prefix(bu_f, False)} **U{bk_f:.1f} ({round(bu_f * 100)}%)**{_format_odds_tag(u_odds)}{ev_s}"
            else:
                side, sp, s_o = ("O", bo_f, o_odds) if bo_f >= bu_f else ("U", bu_f, u_odds)
                ev_pct, _, _ = _calc_ev_and_fair_odds(sp, s_o)
                ev_s = f" *(EV {ev_pct:+.1f}%)*" if ev_pct is not None else ""
                is_ev_lean = (ev_pct is not None and ev_pct >= LEAN_MIN_EV_PCT)
                if is_ev_lean:
                    lean_count += 1
                tag = "💡 Lean" if is_ev_lean else "➖ Pass"
                lean = f"{tag} · {side}{bk_f:.1f} {round(sp * 100)}%{_format_odds_tag(s_o)}{ev_s}"
        else:
            o55 = _safe_float(r.get("over_55_final_pct"), _safe_float(r.get("over_55_pct"), 0.5))
            u65 = _safe_float(r.get("under_65_final_pct"), _safe_float(r.get("under_65_pct"), 0.5))
            fb_str = f"**{fair:.2f}** vs -{inj_note}"
            if o55 >= 0.555:
                lean_count += 1
                lean = f"{_call_prefix(o55, True)} O5.5 ({round(o55 * 100)}%)"
            elif u65 >= 0.555:
                lean_count += 1
                lean = f"{_call_prefix(u65, False)} U6.5 ({round(u65 * 100)}%)"
            else:
                lean = "➖ Pass"

        table_rows.append(f"| **{r['away']} @ {r['home']}**<br>{short_md} · {tm} | {fb_str} | {lean} |")

    g_word = "Game" if len(df_tom) == 1 else "Games"
    l_word = "Lean" if lean_count == 1 else "Leans"
    lines = [
        "<details>",
        f"<summary>🔮 Tomorrow's Market Lookahead ({day_lbl} — {len(df_tom)} {g_word} · {lean_count} {l_word}) — Tap to expand</summary>",
        "",
        "| Matchup | Fair / Book | Market Lean (Unverified Goalies) |",
        "|:---|:---:|:---|",
    ] + table_rows + ["", "</details>", ""]
    return lines


def _format_recap_call(r, pick):
    disp = str(r.get("call_display", "")).strip()
    dl = disp.lower()
    if disp and not any(w in dl for w in ("nan", "none", "pass", "pending", "early")):
        return disp
    prob = _pick_probability(r, pick)
    icon = "🔥" if "OVER" in pick else ("🧊" if "UNDER" in pick else "🎯")
    return f"{icon} {pick} ({round(prob * 100)}%)"


def _format_recap_bullets(rows, y_col):
    rw, rl, rp = 0, 0, 0
    bullets = []
    for _, r in rows.iterrows():
        act = float(r[y_col])
        pick = str(r["resolved_pick"]).upper()
        g_fair = _get_fair_total(r)
        res = grade_pick_outcome(pick, act)
        if res == "W":
            rw += 1
            badge = "✅"
        elif res == "L":
            rl += 1
            badge = "❌"
        else:
            rp += 1
            badge = "🅿️"

        odds_v = pick_odds_for_row(r, pick)
        u_val = calc_pick_units(res, odds_v)
        u_tag = f" `{u_val:+.2f}u`" if u_val is not None else ""
        odds_tag = _format_odds_tag(odds_v)
        sig_disp = _format_recap_call(r, pick)
        bk_raw = pd.to_numeric(r.get("book_line"), errors="coerce")
        bk_val = f"{float(bk_raw):.1f}" if pd.notna(bk_raw) else "-"
        bullets.append(
            f"- **{r['away_team']} @ {r['home_team']}** | Model: {g_fair:.2f} (Book: {bk_val}) | Final: **{int(act)}** | {sig_disp}{odds_tag} {badge}{u_tag}"
        )
    return rw, rl, rp, bullets


def _build_latest_slate_drawer():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if not os.path.exists(graded_path):
        return []
    try:
        m = pd.read_csv(graded_path)
        if m.empty:
            return []
        m_v4 = m[m["game_date"].astype(str) >= V2_START_DATE].copy()
        pool = m_v4 if not m_v4.empty else m.copy()
        y_col = "settlement_total_goals" if "settlement_total_goals" in pool.columns else "actual_total_goals"
        pool["resolved_pick"] = pool.apply(_resolve_row_pick, axis=1)

        latest_date = str(pool["game_date"].max())
        recap = pool[pool["game_date"].astype(str) == latest_date].copy()
        if recap.empty:
            return []

        action_recap = recap[recap["resolved_pick"] != "PASS"].copy()
        if action_recap.empty:
            lines = [
                "<details>",
                f"<summary>📅 Latest Slate ({latest_date}): <em>0 ESPN Official Plays (Disciplined Passes Only)</em></summary>",
                "", "*All games on this slate were disciplined sportsbook passes.*",
            ]
            past_actions = pool[(pool["resolved_pick"] != "PASS") & (pool["game_date"].astype(str) < latest_date)]
            if not past_actions.empty:
                prev_dt = str(past_actions["game_date"].max())
                prev_rows = past_actions[past_actions["game_date"].astype(str) == prev_dt]
                _, _, _, prev_bullets = _format_recap_bullets(prev_rows, y_col)
                lines += ["", f"**Most Recent Graded Sportsbook Action ({prev_dt}):**"] + prev_bullets
            lines += ["", "</details>", ""]
            return lines

        rw, rl, rp, recap_bullets = _format_recap_bullets(action_recap, y_col)
        rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
        rec_str = _fmt_record(rw, rl, rp)
        return [
            "<details>",
            f"<summary>📅 Latest Slate ({latest_date}): <strong>{rec_str} ({rpct}%)</strong> — Tap to expand</summary>",
            "",
        ] + recap_bullets + ["", "</details>", ""]
    except Exception:
        return []


def _bold_min(vals, fmt):
    best = min(vals)
    return [f"**{fmt.format(v)}**" if v == best else fmt.format(v) for v in vals]


def _build_accuracy_drawer():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if not os.path.exists(graded_path):
        return []
    try:
        m = pd.read_csv(graded_path)
        if m.empty:
            return []

        comp_v2 = compute_model_comparison_stats(m, min_date=V2_START_DATE)
        comp_all = compute_model_comparison_stats(m, min_date=None)
        active = comp_v2 or comp_all
        if not active:
            return []

        g_word = "Game" if active["n"] == 1 else "Games"
        lines = [
            "<details>",
            f"<summary>📊 Model Layer Accuracy ({active['n']} {g_word}) — Tap to expand</summary>",
            "",
        ]
        blocks = []
        if comp_v2:
            gw = "Game" if comp_v2["n"] == 1 else "Games"
            blocks.append((f"Since {V2_START_DATE} ({comp_v2['n']} {gw})", comp_v2))
        if comp_all:
            gw = "Game" if comp_all["n"] == 1 else "Games"
            blocks.append((f"All Graded Pregame Logs w/ Goalies ({comp_all['n']} {gw})", comp_all))

        for title, c in blocks:
            has_fin = "final_rmse" in c
            lines.append(f"**{title}**")
            if has_fin:
                r_cells = _bold_min([c["base_rmse"], c["goalie_rmse"], c["final_rmse"]], "{:.4f}")
                m_cells = _bold_min([c["base_mae"], c["goalie_mae"], c["final_mae"]], "{:.4f}")
                o_cells = _bold_min([c["base_brier_o55"], c["goalie_brier_o55"], c["final_brier_o55"]], "{:.5f}")
                u_cells = _bold_min([c["base_brier_u65"], c["goalie_brier_u65"], c["final_brier_u65"]], "{:.5f}")
                lines += [
                    "| Metric | Base xG | + Goalies | + Skaters (Final) |",
                    "|:---|---:|---:|---:|",
                    f"| RMSE | {r_cells[0]} | {r_cells[1]} | {r_cells[2]} |",
                    f"| MAE | {m_cells[0]} | {m_cells[1]} | {m_cells[2]} |",
                    f"| Brier (O5.5) | {o_cells[0]} | {o_cells[1]} | {o_cells[2]} |",
                    f"| Brier (U6.5) | {u_cells[0]} | {u_cells[1]} | {u_cells[2]} |",
                    "",
                ]
            else:
                r_cells = _bold_min([c["base_rmse"], c["goalie_rmse"]], "{:.4f}")
                m_cells = _bold_min([c["base_mae"], c["goalie_mae"]], "{:.4f}")
                o_cells = _bold_min([c["base_brier_o55"], c["goalie_brier_o55"]], "{:.5f}")
                u_cells = _bold_min([c["base_brier_u65"], c["goalie_brier_u65"]], "{:.5f}")
                lines += [
                    "| Metric | Base xG | + Goalies | Goalie Edge |",
                    "|:---|---:|---:|---:|",
                    f"| RMSE | {r_cells[0]} | {r_cells[1]} | {c['goalie_rmse'] - c['base_rmse']:+.4f} |",
                    f"| MAE | {m_cells[0]} | {m_cells[1]} | {c['goalie_mae'] - c['base_mae']:+.4f} |",
                    f"| Brier (O5.5) | {o_cells[0]} | {o_cells[1]} | {c['goalie_brier_o55'] - c['base_brier_o55']:+.5f} |",
                    f"| Brier (U6.5) | {u_cells[0]} | {u_cells[1]} | {c['goalie_brier_u65'] - c['base_brier_u65']:+.5f} |",
                    "",
                ]
        lines += ["</details>", ""]
        return lines
    except Exception:
        return []


def generate_signals_report():
    try:
        proj_path = os.path.join(config.DATA_DIR, "projections.csv")
        if not os.path.exists(proj_path):
            return {"status": "YELLOW", "error": "No projections.csv found."}

        df_all = pd.read_csv(proj_path, dtype={"game_id": str})
        if df_all.empty:
            return {"status": "YELLOW", "error": "projections.csv is empty."}

        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if os.path.exists(sched_path):
            sched = pd.read_csv(sched_path, dtype={"game_id": str})
            df_all = df_all.merge(sched[["game_id", "start_time_utc"]].drop_duplicates("game_id"), on="game_id", how="left")

        now_utc = datetime.now(timezone.utc)
        today = config.get_nhl_date(now=now_utc)
        tomorrow = (datetime.strptime(today, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
        today_lbl = _format_day_label(today)
        now_ct = config.format_ct_timestamp(now=now_utc)
        feed_status = _read_feed_status()
        triggered_map = _load_triggered_today_map(today)
        ex_triggered_map = _load_triggered_exchange_today_map(today)

        base_pmf = _load_base_pmf()
        scope_df = df_all[df_all["date"].isin([today, tomorrow])].copy()
        scope_df = scope_df[~scope_df["start_time_utc"].apply(lambda s: _is_game_started(s, now_utc))].copy()
        scope_df["_is_today"] = scope_df["date"] == today
        books = {}
        if not scope_df.empty:
            try:
                sched_keys = [(str(r["date"]), str(r["away"]), str(r["home"])) for _, r in scope_df.iterrows()]
                books = fetch_prediction_market_books(sched_keys)
            except Exception:
                books = {}

        drawer_rows, today_ex_spots, ex_edge_count = _compute_exchange_opportunities(scope_df, books, base_pmf)

        b2b_teams = _get_b2b_teams(today)
        df = df_all[df_all["date"] == today].copy()

        report = [
            "# 🏒 NHL Totals Command Center",
            f"*{now_ct}*",
            f"*{feed_status}*",
            "",
        ]

        repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
        if repo:
            p_url = f"https://github.com/{repo}/actions/workflows/phase7_project.yml"
            e_url = f"https://github.com/{repo}/actions/workflows/phase2_pipeline.yml"
            report.append(
                f"[![Run Projections](https://img.shields.io/badge/Run_Projections-238636?style=for-the-badge&logo=githubactions&logoColor=white)]({p_url}) "
                f"[![Score Yesterday](https://img.shields.io/badge/Score_Yesterday-1f6feb?style=for-the-badge&logo=githubactions&logoColor=white)]({e_url})\n"
            )

        report.extend(_build_hud_table())
        report.append("---\n")

        if df.empty:
            report += [
                f"## 🎯 TODAY'S BOARD ({today_lbl}): OFF DAY",
                f"*No NHL games scheduled for {today_lbl}.*\n",
            ]
        else:
            df["_started"] = df["start_time_utc"].apply(lambda s: _is_game_started(s, now_utc))
            df["_sort_ts"] = pd.to_datetime(df["start_time_utc"], utc=True, errors="coerce")
            df = df.sort_values(["_started", "_sort_ts"]).reset_index(drop=True)

            cur_official_mask = df["official_pick"].astype(str).str.upper().str.startswith(("OVER ", "UNDER "))
            triggered_mask = df["game_id"].astype(str).isin(triggered_map.keys())
            official_mask = cur_official_mask | triggered_mask
            official_plays = df[official_mask].copy()

            cur_ex_mask = df.get("ex_pick", pd.Series("", index=df.index)).astype(str).str.upper().str.startswith(("OVER ", "UNDER "))
            trig_ex_mask = df["game_id"].astype(str).isin(ex_triggered_map.keys())
            ex_plays = df[cur_ex_mask | trig_ex_mask].copy()

            on_deck_items = []
            for _, r in df[~df["_started"] & ~official_mask].iterrows():
                od = _check_on_deck(r)
                if od:
                    on_deck_items.append(od)

            report.append(f"## 🎯 Today's Official Plays ({today_lbl})")
            if not official_plays.empty:
                for _, best in official_plays.iterrows():
                    gid = str(best["game_id"])
                    cur_pick = str(best.get("official_pick", "")).upper()
                    t_rec = triggered_map.get(gid)
                    reverted = bool(t_rec and not cur_pick.startswith(("OVER ", "UNDER ")))

                    if reverted:
                        pick = str(t_rec["trigger_pick"]).upper()
                        prob = _safe_float(t_rec.get("trigger_prob"), _safe_float(best.get("pick_prob"), 0.55))
                        bk = t_rec.get("trigger_book_line") or best["book_line"]
                        is_over = pick.startswith("OVER ")
                        odds_val = t_rec.get("trigger_over_odds") if is_over else t_rec.get("trigger_under_odds")
                        if pd.isna(pd.to_numeric(odds_val, errors="coerce")):
                            odds_val = best.get("over_odds") if is_over else best.get("under_odds")
                        revert_note = " *(Locked pre-drop; later snapshot shifted to Pass)*"
                    else:
                        pick = cur_pick
                        prob = _safe_float(best.get("pick_prob"), fallback=0.0)
                        bk = best["book_line"]
                        is_over = pick.startswith("OVER ")
                        odds_val = best.get("over_odds") if is_over else best.get("under_odds")
                        revert_note = ""

                    tm = _format_ct_time(best.get("start_time_utc", ""))
                    lock_tag = "🔒 Started · " if best["_started"] else ""
                    fair = _get_fair_total(best)
                    g_a = _compact_goalie(best["away_goalie"])
                    g_h = _compact_goalie(best["home_goalie"])
                    sc = f" | Proj: `{best['expected_score']}`" if pd.notna(best.get("expected_score")) else ""
                    sk_n = str(best.get("skater_notes", "")).strip()
                    inj_str = f" | 🏥 `{sk_n}`" if sk_n and sk_n.lower() != "nan" else ""
                    b2b = " 🔋" if (str(best["away"]) in b2b_teams or str(best["home"]) in b2b_teams) else ""

                    ev_pct, be_pct, fair_odds = _calc_ev_and_fair_odds(prob, odds_val)
                    label = f"**{pick} (`{round(prob * 100)}%`)**{_format_odds_tag(odds_val)}{revert_note}"

                    ev_bits = []
                    if ev_pct is not None:
                        ev_bits.append(f"EV: **`{ev_pct:+.1f}%`**")
                    if be_pct is not None:
                        ev_bits.append(f"BE: `{be_pct:.1f}%`")
                    if fair_odds is not None:
                        ev_bits.append(f"Fair Odds: `{fair_odds:+d}`")
                    ev_line = (" | " + " · ".join(ev_bits)) if ev_bits else ""

                    b_game = books.get((str(best["date"]), str(best["away"]), str(best["home"])))
                    ex_note = _format_exchange_quote_for_line(b_game, bk, is_over, odds_val, only_if_beats=False)
                    ex_line = f"\n🏦 **Exchange:** {ex_note}" if ex_note else ""

                    report.append(
                        f"### {_call_prefix(prob, is_over)} {best['away']} @ {best['home']}{b2b} — {label}\n"
                        f"**{lock_tag}{tm}** | Model: **`{fair:.2f}`** vs ESPN: **`{bk}`**{ev_line}\n"
                        f"{g_a} / {g_h}{sc}{inj_str}{ex_line}\n"
                    )
            else:
                report.append("*No ESPN official plays active right now.*\n")

            if not ex_plays.empty:
                report.append("### 💎 Official Exchange Plays (Poly / Kalshi · T-90m Take)")
                for _, exr in ex_plays.iterrows():
                    gid = str(exr["game_id"])
                    cur_ep = str(exr.get("ex_pick", "")).upper()
                    t_ex = ex_triggered_map.get(gid)
                    if t_ex and not cur_ep.startswith(("OVER ", "UNDER ")):
                        e_pick = str(t_ex["trigger_pick"]).upper()
                        e_venue = str(t_ex["trigger_venue"])
                        e_cost = _safe_float(t_ex.get("trigger_eff_cost"), 0.5)
                        e_fair_p = _safe_float(t_ex.get("trigger_fair_prob"), 0.5)
                        e_edge = _safe_float(t_ex.get("trigger_edge"), 0.0)
                    else:
                        e_pick = cur_ep
                        e_venue = str(exr.get("ex_venue", ""))
                        e_cost = _safe_float(exr.get("ex_eff_cost"), 0.5)
                        e_fair_p = _safe_float(exr.get("ex_fair_prob"), 0.5)
                        e_edge = _safe_float(exr.get("ex_edge"), 0.0)

                    tm = _format_ct_time(exr.get("start_time_utc", ""))
                    lock_tag = "🔒 Started · " if exr["_started"] else ""
                    fair = _get_fair_total(exr)
                    g_a = _compact_goalie(exr["away_goalie"])
                    g_h = _compact_goalie(exr["home_goalie"])
                    sk_n = str(exr.get("skater_notes", "")).strip()
                    inj_str = f" | 🏥 `{sk_n}`" if sk_n and sk_n.lower() != "nan" else ""
                    report.append(
                        f"- **{exr['away']} @ {exr['home']}** ({lock_tag}{tm}) — **{e_venue} Take {e_pick}** @ **`{round(e_cost * 100)}¢`** *(Fair `{round(e_fair_p * 100)}¢` · {e_edge * 100:+.1f}¢ Edge)* | Model `{fair:.2f}` | {g_a} / {g_h}{inj_str}"
                    )
                report.append("")

            if on_deck_items:
                report.append("**👀 On Deck (ESPN):** " + " · ".join(on_deck_items) + "\n")

            if today_ex_spots:
                report.append("**💎 Best Exchange Spots (Poly / Kalshi):**\n" + "\n".join(f"- {s}" for s in today_ex_spots) + "\n")

            report.append("---\n")

            report.append(f"## 📋 Today's Slate ({today_lbl})")
            report.append("| Matchup | Goalies | Fair / Book | Call |")
            report.append("|:---|:---|:---:|:---|")

            for _, r in df.iterrows():
                tm = _format_ct_time(r.get("start_time_utc", ""))
                tm_lbl = f"🔒 {tm}" if r["_started"] else tm
                b2b = " 🔋" if (str(r["away"]) in b2b_teams or str(r["home"]) in b2b_teams) else ""
                match_str = f"**{r['away']} @ {r['home']}**{b2b}<br>{tm_lbl}"

                g_str = f"{_compact_goalie(r['away_goalie'])} / {_compact_goalie(r['home_goalie'])}"
                sk_d = pd.to_numeric(r.get("skater_delta"), errors="coerce")
                if pd.notna(sk_d) and abs(float(sk_d)) >= 0.04:
                    g_str += f"<br>🏥 *{float(sk_d):+.2f}*"

                fair_val = _get_fair_total(r)
                bk_val = pd.to_numeric(r.get("book_line"), errors="coerce")
                if pd.notna(bk_val):
                    edge = fair_val - float(bk_val)
                    fb_str = f"**{fair_val:.2f}** vs {float(bk_val):.1f}<br>*({edge:+.2f})*"
                else:
                    fb_str = f"**{fair_val:.2f}** vs -"

                b_game = books.get((str(r["date"]), str(r["away"]), str(r["home"])))
                call_str = _format_master_call(r, started=bool(r["_started"]), books_for_game=b_game)
                report.append(f"| {match_str} | {g_str} | {fb_str} | {call_str} |")

            report.append("\n---\n")

        report.append("## 📂 Deep Dives (Tap to Expand)")
        if drawer_rows:
            e_word = "Edge" if ex_edge_count == 1 else "Edges"
            report += [
                "<details>",
                f"<summary>💎 Prediction Markets: Polymarket & Kalshi ({len(drawer_rows)} Lines · {ex_edge_count} {e_word}) — Tap to expand</summary>",
                "",
                "| Matchup | Line | Fair O | Poly (B/A) | Kalshi (B/A) | Exchange Edge |",
                "|:---|:---:|:---:|:---:|:---:|:---|",
            ] + drawer_rows + [
                "",
                "*Note: Fair O blends 85% Model + 15% Exchange Mid; Kalshi Take includes `0.07*P*(1-P)` taker fee.*",
                "</details>",
                "",
            ]
        report.extend(_build_injury_drawer(df_all, today, tomorrow))
        report.extend(_build_tomorrow_lookahead(df_all, tomorrow))
        report.extend(_build_latest_slate_drawer())
        report.extend(_build_accuracy_drawer())

        report.append("---\n*Legend: 🔥🔥 60%+ | ⚡ 57.5%+ | ✅ 55.5%+ | 🔥 Over | 🧊 Under | 💡 +3%+ EV Lean | 🏦 Better Exchange Price | ⏰ Locks at T-90m | 🟢 Confirmed | 🟡 Projected | ⚪ Unknown | 🔒 Started | 🏥 Star Inj | 🔋 Back-to-Back*\n")

        full_output = "\n".join(report)

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "daily_signals.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(full_output)

        with open("README.md", "w", encoding="utf-8") as f:
            f.write(full_output)

        return {"status": "GREEN", "error": ""}

    except Exception as e:
        return {"status": "RED", "error": str(e)}


if __name__ == "__main__":
    print(generate_signals_report())
