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
    select_best_shadow_side,
    _pick_probability,
    _resolve_row_pick,
)
from market_lines import american_to_implied_prob
from prediction_markets import (
    CORE_EXCHANGE_LINES,
    fetch_prediction_market_books,
    kalshi_taker_fee,
)
from project import (
    CONFIRMED_LOCK_MINS,
    EXCHANGE_MIN_COST,
    MARKET_MODEL_ALPHA,
    MIN_EV_PROB_BUFFER,
    MIN_EXCHANGE_TAKE_EDGE,
    MIN_STRAIGHT_EDGE,
    MIN_STRAIGHT_PROB,
    PRE_DROP_LOCK_MINS,
    build_base_pmf,
    get_nhl_empirical_probs,
    tilt_pmf_to_mean,
)

STAR_ONLY_START = "2026-12-03"
V43_START_DATE = "2026-12-27"
LEAN_MIN_EV_PCT = 3.0
EX_MAX_SPREAD = 0.03
EX_MIN_POLY_LIQ = 2500.0
EX_MAX_COST = 0.85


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


def _fmt_cent_edge(edge_val):
    e_r = round(float(edge_val), 4)
    if 0.0395 <= e_r < MIN_EXCHANGE_TAKE_EDGE:
        return f"{e_r * 100:+.2f}¢"
    return f"{e_r * 100:+.1f}¢"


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


def _format_exchange_quote_for_line(
    books_for_game, line_val, is_over_side=True, espn_odds=None,
    only_if_beats=False, model_side_prob=None
):
    if not books_for_game or pd.isna(line_val):
        return ""
    lv = float(line_val)
    if only_if_beats and lv not in CORE_EXCHANGE_LINES:
        return ""
    p_info = books_for_game.get("poly", {}).get(lv)
    k_info = books_for_game.get("kalshi", {}).get(lv)
    if not p_info and not k_info:
        return ""

    espn_be = american_to_implied_prob(pd.to_numeric(espn_odds, errors="coerce"))
    m_prob = pd.to_numeric(model_side_prob, errors="coerce")
    side_tag = f"{'O' if is_over_side else 'U'}{lv:.1f}"
    parts = []
    beats_espn = False

    for lbl, info in (("Poly", p_info), ("Kalshi", k_info)):
        if not info:
            continue
        spread = round(float(info["ask"]) - float(info["bid"]), 4)
        if spread > (EX_MAX_SPREAD + 1e-6):
            continue
        if lbl == "Poly" and float(info.get("liq", 0.0)) < EX_MIN_POLY_LIQ:
            continue

        bid = info["bid"] if is_over_side else round(1.0 - info["ask"], 3)
        ask = info["ask"] if is_over_side else round(1.0 - info["bid"], 3)
        if only_if_beats and (ask < EXCHANGE_MIN_COST or ask > EX_MAX_COST):
            continue
        if (not only_if_beats) and (ask < 0.20 or ask > EX_MAX_COST):
            continue

        fee = kalshi_taker_fee(ask) if lbl == "Kalshi" else 0.0
        eff_ask = ask + fee
        parts.append(f"{lbl} `{round(bid * 100)}/{round(ask * 100)}¢`")

        if espn_be is not None and (espn_be - eff_ask) >= 0.015:
            if pd.isna(m_prob) or (float(m_prob) - eff_ask) >= 0.015:
                beats_espn = True

    if not parts:
        return ""
    if only_if_beats and not beats_espn:
        return ""
    return f"{side_tag} " + " · ".join(parts)


def _compute_exchange_opportunities(df_scope, books, base_pmf, fired_ex_gids=None):
    if df_scope.empty or not books or base_pmf is None:
        return [], [], 0, 0

    fired_ex_gids = fired_ex_gids or set()
    drawer_rows = []
    today_top_spots = []
    verified_edge_count = 0
    watch_count = 0

    for _, r in df_scope.sort_values(["date", "start_time_utc"]).iterrows():
        key = (str(r["date"]), str(r["away"]), str(r["home"]))
        b = books.get(key)
        if not b:
            continue

        gid = str(r.get("game_id", ""))
        is_today = bool(r.get("_is_today", False))
        fair = _get_fair_total(r)
        pmf_m = tilt_pmf_to_mean(base_pmf, fair)
        d_short = _format_short_md(r["date"])
        is_verified = str(r.get("goalies_verified", "")).strip().lower() == "true"
        g_flag = "" if is_verified else " ⏳"
        match_lbl = f"**{r['away']} @ {r['home']}** ({d_short}{g_flag})"

        poly_map = b.get("poly", {})
        kalshi_map = b.get("kalshi", {})
        all_lines = sorted(lv for lv in (set(poly_map.keys()) | set(kalshi_map.keys())) if lv in CORE_EXCHANGE_LINES)

        for lv in all_lines:
            m_over, _, _ = get_nhl_empirical_probs(pmf_m, lv)
            p_info = poly_map.get(lv)
            k_info = kalshi_map.get(lv)

            mids = [x["mid"] for x in (p_info, k_info) if x]
            mkt_mid = float(np.mean(mids)) if mids else m_over
            blend_over = MARKET_MODEL_ALPHA * m_over + (1.0 - MARKET_MODEL_ALPHA) * mkt_mid
            blend_under = 1.0 - blend_over

            best_take_edge, best_take_txt, best_take_short = -99.0, "", ""
            best_bid_edge, best_bid_txt, best_bid_short = -99.0, "", ""
            best_filt_edge, best_filt_txt = -99.0, ""

            for ex_name, info in (("Poly", p_info), ("Kalshi", k_info)):
                if not info:
                    continue
                spread = round(float(info["ask"]) - float(info["bid"]), 4)
                if spread > (EX_MAX_SPREAD + 1e-6):
                    continue
                if ex_name == "Poly" and float(info.get("liq", 0.0)) < EX_MIN_POLY_LIQ:
                    continue

                o_bid, o_ask = info["bid"], info["ask"]
                u_bid, u_ask = round(1.0 - o_ask, 3), round(1.0 - o_bid, 3)

                for side_lbl, p_est, s_bid, s_ask in (
                    ("O", blend_over, o_bid, o_ask),
                    ("U", blend_under, u_bid, u_ask),
                ):
                    fee = kalshi_taker_fee(s_ask) if ex_name == "Kalshi" else 0.0
                    take_edge_r = round(p_est - (s_ask + fee), 4)
                    if EXCHANGE_MIN_COST <= s_ask <= EX_MAX_COST:
                        if take_edge_r >= 0.025 and take_edge_r > best_take_edge:
                            best_take_edge = take_edge_r
                            is_official_edge = is_verified and take_edge_r >= MIN_EXCHANGE_TAKE_EDGE
                            icon = "🔥" if is_official_edge else ("💡" if is_verified else "⏳")
                            best_take_txt = f"{icon} **{ex_name} Take {side_lbl}{lv:.1f}** @{round(s_ask*100)}¢ *({_fmt_cent_edge(take_edge_r)})*"
                            best_take_short = f"**{r['away']} @ {r['home']}** {ex_name} Take {side_lbl}{lv:.1f} `{round(s_ask*100)}¢` *({_fmt_cent_edge(take_edge_r)})*"
                    elif 0.20 <= s_ask < EXCHANGE_MIN_COST:
                        if take_edge_r >= MIN_EXCHANGE_TAKE_EDGE and take_edge_r > best_filt_edge:
                            best_filt_edge = take_edge_r
                            best_filt_txt = f"▫️ {ex_name} {side_lbl}{lv:.1f} @{round(s_ask*100)}¢ *({_fmt_cent_edge(take_edge_r)} · <45¢)*"

                    if EXCHANGE_MIN_COST <= s_bid <= EX_MAX_COST:
                        make_edge_r = round(p_est - s_bid, 4)
                        if make_edge_r >= 0.035 and make_edge_r > best_bid_edge:
                            best_bid_edge = make_edge_r
                            icon = "⚖️" if is_verified else "⏳"
                            best_bid_txt = f"{icon} **{ex_name} Bid {side_lbl}{lv:.1f}** @{round(s_bid*100)}¢ *({_fmt_cent_edge(make_edge_r)})*"
                            best_bid_short = f"**{r['away']} @ {r['home']}** {ex_name} Bid {side_lbl}{lv:.1f} `{round(s_bid*100)}¢` *({_fmt_cent_edge(make_edge_r)})*"

            if best_take_txt:
                edge_val, status_txt, short_txt, is_take, is_eligible = best_take_edge, best_take_txt, best_take_short, True, True
            elif best_bid_txt:
                edge_val, status_txt, short_txt, is_take, is_eligible = best_bid_edge, best_bid_txt, best_bid_short, False, True
            elif best_filt_txt:
                edge_val, status_txt, short_txt, is_take, is_eligible = -99.0, best_filt_txt, "", False, False
            else:
                edge_val, status_txt, short_txt, is_take, is_eligible = -99.0, "➖ Fair", "", False, False

            if is_eligible and is_verified and (is_take or edge_val >= 0.035):
                verified_edge_count += 1
                if is_today and (gid not in fired_ex_gids) and short_txt and (not is_take or edge_val >= 0.030):
                    rank_off = 1 if (is_take and edge_val >= MIN_EXCHANGE_TAKE_EDGE) else 0
                    today_top_spots.append((rank_off, 1 if is_take else 0, edge_val, short_txt))
            elif is_eligible and (not is_verified) and (is_take or edge_val >= 0.035):
                watch_count += 1

            # Show all 5.5/6.5 rows for today; for tomorrow show only genuine watches to keep table crisp
            if (not is_today) and (not is_eligible):
                continue

            p_str = f"`{round(p_info['bid']*100)}/{round(p_info['ask']*100)}¢`" if p_info else "-"
            k_str = f"`{round(k_info['bid']*100)}/{round(k_info['ask']*100)}¢`" if k_info else "-"
            drawer_rows.append(
                f"| {match_lbl} | **{lv:.1f}** | `{round(blend_over*100)}¢` | {p_str} | {k_str} | {status_txt} |"
            )

    today_top_spots.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return drawer_rows, [x[3] for x in today_top_spots[:3]], verified_edge_count, watch_count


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

    both_conf = "(CONFIRMED)" in str(r.get("away_goalie", "")).upper() and "(CONFIRMED)" in str(r.get("home_goalie", "")).upper()
    lock_mins = int(CONFIRMED_LOCK_MINS if both_conf else PRE_DROP_LOCK_MINS)
    tag = f" [T-{lock_mins}m]" if is_early else ""

    if bo_f >= req_o and (fair - bk_f) >= MIN_STRAIGHT_EDGE:
        ev_pct, _, _ = _calc_ev_and_fair_odds(bo_f, o_odds)
        ev_s = f" (EV {ev_pct:+.1f}%)" if ev_pct is not None else ""
        return f"**{r['away']} @ {r['home']}** O{bk_f:.1f} `{round(bo_f * 100)}%`{_format_odds_tag(o_odds)}{ev_s}{tag}"
    if bu_f >= req_u and (bk_f - fair) >= MIN_STRAIGHT_EDGE:
        ev_pct, _, _ = _calc_ev_and_fair_odds(bu_f, u_odds)
        ev_s = f" (EV {ev_pct:+.1f}%)" if ev_pct is not None else ""
        return f"**{r['away']} @ {r['home']}** U{bk_f:.1f} `{round(bu_f * 100)}%`{_format_odds_tag(u_odds)}{ev_s}{tag}"
    return None


def _format_master_call(r, started=False, books_for_game=None, triggered_rec=None, ex_triggered_rec=None):
    pick = str(r.get("official_pick", "PASS")).strip().upper()
    prob = _safe_float(r.get("pick_prob"), fallback=0.0)
    disp = str(r.get("call_display", "Pass"))
    if disp.lower() in ("", "nan", "none"):
        disp = "Pass"

    bk = pd.to_numeric(r.get("book_line"), errors="coerce")
    call_lines = []

    if pick.startswith(("OVER ", "UNDER ")):
        is_over = pick.startswith("OVER ")
        odds_val = r.get("over_odds") if is_over else r.get("under_odds")
        ev_pct, _, _ = _calc_ev_and_fair_odds(prob, odds_val)
        ev_str = f"<br>*EV {ev_pct:+.1f}%*" if (not started and ev_pct is not None) else ""
        ex_note = "" if started else _format_exchange_quote_for_line(
            books_for_game, bk, is_over, odds_val, only_if_beats=True, model_side_prob=prob
        )
        ex_str = f"<br>🏦 {ex_note}" if ex_note else ""
        call_lines.append(
            f"{_call_prefix(prob, is_over)} **{pick} ({round(prob * 100)}%)**{_format_odds_tag(odds_val)}{ev_str}{ex_str}"
        )
    elif triggered_rec:
        tpick = str(triggered_rec.get("trigger_pick", "")).strip().upper()
        tprob = _safe_float(triggered_rec.get("trigger_prob"), 0.55)
        is_over = tpick.startswith("OVER ")
        t_odds = triggered_rec.get("trigger_over_odds") if is_over else triggered_rec.get("trigger_under_odds")
        if pd.isna(pd.to_numeric(t_odds, errors="coerce")):
            t_odds = r.get("over_odds") if is_over else r.get("under_odds")
        call_lines.append(f"{_call_prefix(tprob, is_over)} **{tpick} ({round(tprob * 100)}%)**{_format_odds_tag(t_odds)}")
    else:
        bo = pd.to_numeric(r.get("book_over_pct"), errors="coerce")
        bu = pd.to_numeric(r.get("book_under_pct"), errors="coerce")

        if pd.notna(bk) and pd.notna(bo) and pd.notna(bu):
            is_over = float(bo) >= float(bu)
            side, sp, s_odds = ("O", float(bo), r.get("over_odds")) if is_over else ("U", float(bu), r.get("under_odds"))
            odds_tag = _format_odds_tag(s_odds)
            ev_pct, _, _ = _calc_ev_and_fair_odds(sp, s_odds)
            is_lean = (not started) and (ev_pct is not None) and (ev_pct >= LEAN_MIN_EV_PCT)
            show_ev = (not started) and (ev_pct is not None) and (ev_pct >= 0.0) and ("Early Value" in disp or is_lean)
            ev_tag = f" *(EV {ev_pct:+.1f}%)*" if show_ev else ""
            if started:
                prefix = "Pass"
            elif "Early Value" in disp:
                prefix = "⏰ Early"
            elif "Pending" in disp:
                prefix = "⏳ Pending"
            elif is_lean:
                prefix = "💡 Lean"
            else:
                prefix = "Pass"
            ex_str = ""
            if is_lean:
                ex_note = _format_exchange_quote_for_line(
                    books_for_game, bk, is_over, s_odds, only_if_beats=True, model_side_prob=sp
                )
                if ex_note:
                    ex_str = f"<br>🏦 {ex_note}"
            call_lines.append(f"*{prefix} · {side}{float(bk):.1f} {round(sp * 100)}%*{odds_tag}{ev_tag}{ex_str}")
        elif started:
            call_lines.append("*Pass*")
        elif "Pending" in disp:
            call_lines.append(f"*{disp}*")
        else:
            call_lines.append(f"*{disp.replace('➖ ', '')}*")

    cur_ep = str(r.get("ex_pick", "")).strip().upper()
    if cur_ep.startswith(("OVER ", "UNDER ")):
        ev_venue = str(r.get("ex_venue", ""))
        e_cost = _safe_float(r.get("ex_eff_cost"), 0.5)
        e_edge = _safe_float(r.get("ex_edge"), 0.0)
        call_lines.append(f"💎 **{ev_venue} {cur_ep}** @{round(e_cost * 100)}¢ *({e_edge * 100:+.1f}¢)*")
    elif ex_triggered_rec:
        tp = str(ex_triggered_rec.get("trigger_pick", "")).strip().upper()
        tv = str(ex_triggered_rec.get("trigger_venue", ""))
        tc = _safe_float(ex_triggered_rec.get("trigger_eff_cost"), 0.5)
        te = _safe_float(ex_triggered_rec.get("trigger_edge"), 0.0)
        call_lines.append(f"💎 **{tv} {tp}** @{round(tc * 100)}¢ *({te * 100:+.1f}¢)*")

    return "<br>".join(call_lines)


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
    rec_cell = f"**{rec}** *({stats['pct']}%)*" if (stats["w"] + stats["l"]) > 0 else f"**{rec}** *(—)*"
    unit_cell = f"**{stats['units']:+.2f}u** *({stats['roi']:+.1f}%)*" if stats["priced_n"] > 0 else "**—**"

    ex_m = pd.DataFrame()
    if os.path.exists(EX_GRADED_PATH):
        try:
            ex_m = pd.read_csv(EX_GRADED_PATH)
        except Exception:
            ex_m = pd.DataFrame()
    ex_stats = compute_exchange_stats(ex_m)
    ex_rec = _fmt_record(ex_stats["w"], ex_stats["l"], ex_stats["p"])
    ex_rec_cell = f"**{ex_rec}** *({ex_stats['pct']}%)*" if (ex_stats["w"] + ex_stats["l"]) > 0 else f"**{ex_rec}** *(—)*"
    ex_unit_cell = f"**{ex_stats['units']:+.2f}u** *({ex_stats['roi']:+.1f}%)*" if ex_stats["total"] > 0 else "**—**"

    lines = [
        f"## 🏆 Official Records (Since {V2_START_DATE})",
        "| Track | Record | Units (ROI) |",
        "|:---|:---:|:---:|",
        f"| **Sportsbook (ESPN)** | {rec_cell} | {unit_cell} |",
        f"| **Exchange (Poly/Kalshi)** | {ex_rec_cell} | {ex_unit_cell} |",
    ]

    # v4.3 Out-of-sample split line (for tracking Dec 27+ cleanly alongside full epoch)
    v43_sb = compute_official_action_stats(m, min_date=V43_START_DATE)
    v43_ex_df = ex_m[ex_m["game_date"].astype(str) >= V43_START_DATE].copy() if (not ex_m.empty and "game_date" in ex_m.columns) else pd.DataFrame()
    v43_ex = compute_exchange_stats(v43_ex_df)
    v43_bits = []
    if v43_sb and v43_sb["total"] > 0:
        sb_r = _fmt_record(v43_sb["w"], v43_sb["l"], v43_sb["p"])
        v43_bits.append(f"ESPN **{sb_r}** (`{v43_sb['units']:+.2f}u`)")
    if v43_ex and v43_ex["total"] > 0:
        ex_r = _fmt_record(v43_ex["w"], v43_ex["l"], v43_ex["p"])
        v43_bits.append(f"Exchange **{ex_r}** (`{v43_ex['units']:+.2f}u`)")
    if v43_bits:
        lines.append(f"\n*v4.3 Out-of-Sample (12/27+): {' · '.join(v43_bits)}*")

    clv = compute_clv_stats(m, min_date=V2_START_DATE)
    if clv:
        prob_txt = f" · Prob **{clv['avg_prob_clv_pct']:+.2f}%**" if clv["avg_prob_clv_pct"] is not None else ""
        p_word = "play" if clv["n"] == 1 else "plays"
        lines.append(f"*ESPN CLV ({clv['n']} {p_word}): Line **{clv['avg_line_clv']:+.3f}**{prob_txt} · Tier 1 (60%+): **{t1_rec}***")

    lines.append(
        "*[📋 All Games & Shadow Audit](reports/forward_scorecard.md) · "
        "[💎 Exchange Ledger](reports/exchange_scorecard.md) · "
        "[🧪 R&D Audit](reports/research_lab.md)*"
    )
    lines.append("")
    return lines


def _build_slate_rows(sub_df, b2b_teams, books, triggered_map, ex_triggered_map):
    rows = []
    for _, r in sub_df.iterrows():
        gid = str(r["game_id"])
        tm = _format_ct_time(r.get("start_time_utc", ""))
        tm_lbl = f"🔒 {tm}" if r["_started"] else tm
        b2b = " 🔋" if (str(r["away"]) in b2b_teams or str(r["home"]) in b2b_teams) else ""
        match_str = f"**{r['away']} @ {r['home']}**{b2b}<br>{tm_lbl}"

        g_str = f"{_compact_goalie(r['away_goalie'])} / {_compact_goalie(r['home_goalie'])}"
        sk_d = pd.to_numeric(r.get("skater_delta"), errors="coerce")
        if pd.notna(sk_d) and abs(float(sk_d)) >= 0.08:
            g_str += f"<br>🏥 *{float(sk_d):+.2f}*"

        fair_val = _get_fair_total(r)
        bk_val = pd.to_numeric(r.get("book_line"), errors="coerce")
        if pd.notna(bk_val):
            edge = fair_val - float(bk_val)
            fb_str = f"**{fair_val:.2f}** vs {float(bk_val):.1f}<br>*({edge:+.2f})*"
        else:
            fb_str = f"**{fair_val:.2f}** vs -"

        b_game = books.get((str(r["date"]), str(r["away"]), str(r["home"])))
        call_str = _format_master_call(
            r,
            started=bool(r["_started"]),
            books_for_game=b_game,
            triggered_rec=triggered_map.get(gid),
            ex_triggered_rec=ex_triggered_map.get(gid),
        )
        rows.append(f"| {match_str} | {g_str} | {fb_str} | {call_str} |")
    return rows


def _build_injury_drawer(df_all, today, tomorrow):
    sub = df_all[df_all["date"].isin([today, tomorrow])].copy()
    if sub.empty or "skater_delta" not in sub.columns:
        return []
    sub["abs_inj"] = pd.to_numeric(sub["skater_delta"], errors="coerce").abs().fillna(0.0)
    sub["notes_clean"] = sub.get("skater_notes", pd.Series("", index=sub.index)).astype(str).replace({"nan": "", "None": ""}).str.strip()
    impacted = sub[(sub["abs_inj"] >= 0.15) & (sub["notes_clean"] != "")].sort_values("abs_inj", ascending=False)
    if impacted.empty:
        return []

    g_word = "Game" if len(impacted) == 1 else "Games"
    lines = [
        "<details>",
        f"<summary>🏥 Key Star Injuries ({len(impacted)} {g_word}, |Adj|≥0.15) — Tap to expand</summary>",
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
        has_big_inj = pd.notna(sk_d) and abs(float(sk_d)) >= 0.25
        inj_note = f"<br>*(🏥{float(sk_d):+.2f})*" if (pd.notna(sk_d) and abs(float(sk_d)) >= 0.10) else ""
        tm = _format_ct_time(r.get("start_time_utc", ""))

        bk = pd.to_numeric(r.get("book_line"), errors="coerce")
        bo = pd.to_numeric(r.get("book_over_pct"), errors="coerce")
        bu = pd.to_numeric(r.get("book_under_pct"), errors="coerce")

        show_row = False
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
                show_row = True
                ev_pct, _, _ = _calc_ev_and_fair_odds(bo_f, o_odds)
                ev_s = f" *(EV {ev_pct:+.1f}%)*" if ev_pct is not None else ""
                lean = f"{_call_prefix(bo_f, True)} **O{bk_f:.1f} ({round(bo_f * 100)}%)**{_format_odds_tag(o_odds)}{ev_s}"
            elif bu_f >= req_u and (bk_f - fair) >= MIN_STRAIGHT_EDGE:
                lean_count += 1
                show_row = True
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
                show_row = is_ev_lean or has_big_inj
                tag = "💡 Lean" if is_ev_lean else "➖ Watch"
                lean = f"{tag} · {side}{bk_f:.1f} {round(sp * 100)}%{_format_odds_tag(s_o)}{ev_s}"
        else:
            o55 = _safe_float(r.get("over_55_final_pct"), _safe_float(r.get("over_55_pct"), 0.5))
            u65 = _safe_float(r.get("under_65_final_pct"), _safe_float(r.get("under_65_pct"), 0.5))
            fb_str = f"**{fair:.2f}** vs -{inj_note}"
            if o55 >= 0.555:
                lean_count += 1
                show_row = True
                lean = f"{_call_prefix(o55, True)} O5.5 ({round(o55 * 100)}%)"
            elif u65 >= 0.555:
                lean_count += 1
                show_row = True
                lean = f"{_call_prefix(u65, False)} U6.5 ({round(u65 * 100)}%)"
            elif has_big_inj:
                show_row = True
                lean = "🏥 Injury Watch"
            else:
                lean = "➖ Pass"

        if show_row:
            table_rows.append(f"| **{r['away']} @ {r['home']}**<br>{short_md} · {tm} | {fb_str} | {lean} |")

    g_word = "Game" if len(df_tom) == 1 else "Games"
    l_word = "Lean" if lean_count == 1 else "Leans"
    lines = [
        "<details>",
        f"<summary>🔮 Tomorrow Lookahead ({day_lbl} — {len(df_tom)} {g_word} · {lean_count} {l_word}) — Tap to expand</summary>",
        "",
    ]
    if table_rows:
        lines += [
            "| Matchup | Fair / Book | Market Lean (Unverified Goalies) |",
            "|:---|:---:|:---|",
        ] + table_rows
    else:
        lines.append(f"*No early leans or major injuries across {len(df_tom)} scheduled {g_word.lower()}.*")
    lines += ["", "</details>", ""]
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


def _format_exchange_recap_bullets(rows, y_col):
    ew, el, ep = 0, 0, 0
    bullets = []
    for _, r in rows.iterrows():
        pick = str(r.get("trigger_pick") or r.get("ex_pick") or "").strip().upper()
        act = pd.to_numeric(r.get(y_col), errors="coerce")
        cost = pd.to_numeric(r.get("trigger_eff_cost") or r.get("ex_eff_cost"), errors="coerce")
        if not pick.startswith(("OVER ", "UNDER ")) or pd.isna(act) or pd.isna(cost):
            continue
        c = float(cost)
        if c <= 0.0 or c >= 1.0:
            continue
        res = grade_pick_outcome(pick, float(act))
        if res == "W":
            ew += 1
            badge = "✅"
            u_val = (1.0 - c) / c
        elif res == "L":
            el += 1
            badge = "❌"
            u_val = -1.0
        elif res == "P":
            ep += 1
            badge = "🅿️"
            u_val = 0.0
        else:
            continue
        venue = str(r.get("trigger_venue") or r.get("ex_venue") or "Ex")
        bullets.append(
            f"- **{r['away_team']} @ {r['home_team']}** | {venue} Take {pick} `{round(c * 100)}¢` | Final: **{int(float(act))}** | {badge} `{u_val:+.2f}u`"
        )
    return ew, el, ep, bullets


def _build_latest_slate_table(recap, ex_recap, y_col):
    if recap.empty:
        return []
    ex_by_gid = {}
    if not ex_recap.empty and "game_id" in ex_recap.columns:
        for _, er in ex_recap.iterrows():
            ex_by_gid[str(er["game_id"])] = er

    lines = [
        "**All Games on Slate:**",
        "| Matchup | Fair / Book | Final | Call / Result |",
        "|:---|:---:|:---:|:---|",
    ]
    sort_cols = [c for c in ("start_time_utc", "game_id") if c in recap.columns]
    ordered = recap.sort_values(sort_cols) if sort_cols else recap
    for _, r in ordered.iterrows():
        matchup = f"**{r['away_team']} @ {r['home_team']}**"
        fair = _get_fair_total(r)
        bk = pd.to_numeric(r.get("book_line"), errors="coerce")
        fb = f"{fair:.2f} / {float(bk):.1f}" if pd.notna(bk) else f"{fair:.2f} / -"

        y = pd.to_numeric(r.get(y_col), errors="coerce")
        ag = pd.to_numeric(r.get("away_goals"), errors="coerce")
        hg = pd.to_numeric(r.get("home_goals"), errors="coerce")
        if pd.notna(ag) and pd.notna(hg) and pd.notna(y):
            fin = f"{int(ag)}-{int(hg)} (**{int(y)}**)"
        elif pd.notna(y):
            fin = f"**{int(y)}**"
        else:
            fin = "-"

        parts = []
        rpick = str(r.get("resolved_pick", "PASS")).upper()
        if rpick != "PASS" and pd.notna(y):
            prob = _pick_probability(r, rpick)
            odds_v = pick_odds_for_row(r, rpick)
            res = grade_pick_outcome(rpick, float(y))
            u = calc_pick_units(res, odds_v)
            badge = "✅" if res == "W" else ("❌" if res == "L" else "🅿️")
            u_str = f" `{u:+.2f}u`" if u is not None else ""
            parts.append(f"🔥 **{rpick} ({round(prob * 100)}%)**{_format_odds_tag(odds_v)} {badge}{u_str}")
        else:
            shadow = select_best_shadow_side(r)
            if shadow and pd.notna(y):
                spick, sp, s_odds, ev_pct = shadow
                res = grade_pick_outcome(spick, float(y))
                badge = "✅" if res == "W" else ("❌" if res == "L" else "🅿️")
                verified = str(r.get("goalies_verified", "")).strip().lower() == "true"
                prefix = "💡 Lean" if (verified and ev_pct is not None and ev_pct >= LEAN_MIN_EV_PCT) else "Pass"
                ev_str = f" *({ev_pct:+.1f}%)*" if ev_pct is not None else ""
                side_short = spick.replace("OVER ", "O").replace("UNDER ", "U")
                parts.append(f"*{prefix} · {side_short} {round(sp * 100)}%*{_format_odds_tag(s_odds)}{ev_str} {badge}")
            else:
                parts.append("*Pass (No Line)*")

        er = ex_by_gid.get(str(r.get("game_id", "")))
        if er is not None and pd.notna(y):
            epick = str(er.get("trigger_pick") or er.get("ex_pick") or "").strip().upper()
            cost = pd.to_numeric(er.get("trigger_eff_cost") or er.get("ex_eff_cost"), errors="coerce")
            if epick.startswith(("OVER ", "UNDER ")) and pd.notna(cost) and 0.0 < float(cost) < 1.0:
                c = float(cost)
                eres = grade_pick_outcome(epick, float(y))
                eu = ((1.0 - c) / c) if eres == "W" else (-1.0 if eres == "L" else 0.0)
                ebadge = "✅" if eres == "W" else ("❌" if eres == "L" else "🅿️")
                evenue = str(er.get("trigger_venue") or er.get("ex_venue") or "Ex")
                parts.append(f"💎 {evenue} {epick} `{round(c * 100)}¢` {ebadge} `{eu:+.2f}u`")

        lines.append(f"| {matchup} | {fb} | {fin} | {'<br>'.join(parts)} |")
    lines.append("")
    return lines


def _build_latest_slate_drawer():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    m = pd.DataFrame()
    if os.path.exists(graded_path):
        try:
            m = pd.read_csv(graded_path)
        except Exception:
            m = pd.DataFrame()

    ex_m = pd.DataFrame()
    if os.path.exists(EX_GRADED_PATH):
        try:
            ex_m = pd.read_csv(EX_GRADED_PATH)
        except Exception:
            ex_m = pd.DataFrame()

    if m.empty and ex_m.empty:
        return []

    try:
        dates = []
        pool = pd.DataFrame()
        y_col = "settlement_total_goals"
        if not m.empty:
            m_v4 = m[m["game_date"].astype(str) >= V2_START_DATE].copy()
            pool = m_v4 if not m_v4.empty else m.copy()
            y_col = "settlement_total_goals" if "settlement_total_goals" in pool.columns else "actual_total_goals"
            pool["resolved_pick"] = pool.apply(_resolve_row_pick, axis=1)
            dates.append(str(pool["game_date"].max()))

        ex_y_col = "settlement_total_goals"
        if not ex_m.empty:
            ex_y_col = "settlement_total_goals" if "settlement_total_goals" in ex_m.columns else "actual_total_goals"
            dates.append(str(ex_m["game_date"].max()))

        latest_date = max(dates)
        recap = pool[pool["game_date"].astype(str) == latest_date].copy() if not pool.empty else pd.DataFrame()
        action_recap = recap[recap["resolved_pick"] != "PASS"].copy() if not recap.empty else pd.DataFrame()
        ex_recap = ex_m[ex_m["game_date"].astype(str) == latest_date].copy() if not ex_m.empty else pd.DataFrame()

        n_games = len(recap) if not recap.empty else len(ex_recap)
        g_word = "Game" if n_games == 1 else "Games"
        summary_bits = []
        body = []

        if not action_recap.empty:
            rw, rl, rp, recap_bullets = _format_recap_bullets(action_recap, y_col)
            rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
            summary_bits.append(f"ESPN <strong>{_fmt_record(rw, rl, rp)} ({rpct}%)</strong>")
            body += ["**Official Sportsbook (ESPN):**"] + recap_bullets + [""]

        if not ex_recap.empty:
            ew, el, ep, ex_bullets = _format_exchange_recap_bullets(ex_recap, ex_y_col)
            if ex_bullets:
                epct = round(ew / (ew + el) * 100, 1) if (ew + el) > 0 else 0.0
                summary_bits.append(f"Exch <strong>{_fmt_record(ew, el, ep)} ({epct}%)</strong>")
                body += ["**Official Exchange (Poly/Kalshi):**"] + ex_bullets + [""]

        if not summary_bits:
            summary_txt = f"<em>0 Official · {n_games} {g_word} Reviewed</em>"
            if not pool.empty:
                past_actions = pool[(pool["resolved_pick"] != "PASS") & (pool["game_date"].astype(str) < latest_date)]
                if not past_actions.empty:
                    prev_dt = str(past_actions["game_date"].max())
                    prev_rows = past_actions[past_actions["game_date"].astype(str) == prev_dt]
                    _, _, _, prev_bullets = _format_recap_bullets(prev_rows, y_col)
                    body += [f"**Most Recent Graded Sportsbook Action ({prev_dt}):**"] + prev_bullets + [""]
            if not ex_m.empty:
                past_ex = ex_m[ex_m["game_date"].astype(str) < latest_date]
                if not past_ex.empty:
                    prev_ex_dt = str(past_ex["game_date"].max())
                    _, _, _, ex_prev_bullets = _format_exchange_recap_bullets(
                        past_ex[past_ex["game_date"].astype(str) == prev_ex_dt], ex_y_col
                    )
                    if ex_prev_bullets:
                        body += [f"**Most Recent Graded Exchange Action ({prev_ex_dt}):**"] + ex_prev_bullets + [""]
        else:
            summary_txt = " · ".join(summary_bits) + f" · {n_games} {g_word}"

        body.extend(_build_latest_slate_table(recap, ex_recap, y_col))

        return [
            "<details>",
            f"<summary>📅 Latest Slate ({latest_date}): {summary_txt} — Tap to expand</summary>",
            "",
        ] + body + ["</details>", ""]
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

        comp_star = compute_model_comparison_stats(m, min_date=STAR_ONLY_START)
        comp_v2 = compute_model_comparison_stats(m, min_date=V2_START_DATE)
        active = comp_star or comp_v2
        if not active:
            return []

        g_word = "Game" if active["n"] == 1 else "Games"
        lines = [
            "<details>",
            f"<summary>📊 Model Layer Accuracy ({active['n']} Star-Only {g_word}) — Tap to expand</summary>",
            "",
        ]
        blocks = []
        if comp_star:
            gw = "Game" if comp_star["n"] == 1 else "Games"
            blocks.append((f"Since {STAR_ONLY_START} — Star-Only Era ({comp_star['n']} {gw})", comp_star))
        if comp_v2:
            gw = "Game" if comp_v2["n"] == 1 else "Games"
            blocks.append((f"Since {V2_START_DATE} — Full v2 Epoch ({comp_v2['n']} {gw})", comp_v2))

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

        b2b_teams = _get_b2b_teams(today)
        df = df_all[df_all["date"] == today].copy()
        fired_ex_gids = set(ex_triggered_map.keys())
        if not df.empty and "ex_pick" in df.columns:
            fired_ex_gids |= set(
                df[df["ex_pick"].astype(str).str.upper().str.startswith(("OVER ", "UNDER "))]["game_id"].astype(str)
            )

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

        drawer_rows, today_ex_spots, ex_edge_count, ex_watch_count = _compute_exchange_opportunities(
            scope_df, books, base_pmf, fired_ex_gids=fired_ex_gids
        )

        report = [
            "# 🏒 NHL Totals Command Center",
            f"*{now_ct} · v4.3 Dual-Track*",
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
                        if best["_started"] and "Early Value" in str(best.get("call_display", "")):
                            revert_note = " *(Locked pre-drop)*"
                        else:
                            revert_note = " *(Locked pre-drop; later shifted to Pass)*"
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
            elif ex_plays.empty:
                report.append("*No ESPN or Exchange official plays active right now.*\n")

            if not ex_plays.empty:
                report.append("### 💎 Official Exchange Plays (Poly / Kalshi · Core 5.5/6.5 · ≥45¢)")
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
                        ex_revert = " *(Locked pre-drop; later shifted off)*"
                    else:
                        e_pick = cur_ep
                        e_venue = str(exr.get("ex_venue", ""))
                        e_cost = _safe_float(exr.get("ex_eff_cost"), 0.5)
                        e_fair_p = _safe_float(exr.get("ex_fair_prob"), 0.5)
                        e_edge = _safe_float(exr.get("ex_edge"), 0.0)
                        ex_revert = ""

                    tm = _format_ct_time(exr.get("start_time_utc", ""))
                    lock_tag = "🔒 Started · " if exr["_started"] else ""
                    fair = _get_fair_total(exr)
                    g_a = _compact_goalie(exr["away_goalie"])
                    g_h = _compact_goalie(exr["home_goalie"])
                    sk_n = str(exr.get("skater_notes", "")).strip()
                    inj_str = f" | 🏥 `{sk_n}`" if sk_n and sk_n.lower() != "nan" else ""
                    report.append(
                        f"- **{exr['away']} @ {exr['home']}** ({lock_tag}{tm}) — **{e_venue} Take {e_pick}** @ **`{round(e_cost * 100)}¢`** *(Fair `{round(e_fair_p * 100)}¢` · {_fmt_cent_edge(e_edge)} Edge)*{ex_revert} | Model `{fair:.2f}` | {g_a} / {g_h}{inj_str}"
                    )
                report.append("")

            if on_deck_items:
                report.append("**👀 On Deck (ESPN):** " + " · ".join(on_deck_items) + "\n")

            if today_ex_spots:
                report.append("**💎 Best Exchange Spots (Watchlist · Core 5.5/6.5 · ≥45¢):**\n" + "\n".join(f"- {s}" for s in today_ex_spots) + "\n")

            report.append("---\n")

            df_upcoming = df[~df["_started"]].copy()
            df_started = df[df["_started"]].copy()

            if not df_upcoming.empty:
                g_word = "Game" if len(df_upcoming) == 1 else "Games"
                report.append(f"## 📋 Active Slate ({today_lbl} · {len(df_upcoming)} {g_word})")
                report.append("| Matchup | Goalies | Fair / Book | Call |")
                report.append("|:---|:---|:---:|:---|")
                report.extend(_build_slate_rows(df_upcoming, b2b_teams, books, triggered_map, ex_triggered_map))
                report.append("")
            else:
                report.append(f"## 📋 Active Slate ({today_lbl})")
                report.append(f"*All {len(df)} scheduled games have started — expand Started Games below to review.*\n")

            if not df_started.empty:
                g_word = "Game" if len(df_started) == 1 else "Games"
                report += [
                    "<details>",
                    f"<summary>🔒 Started Games ({len(df_started)} {g_word}) — Tap to expand</summary>",
                    "",
                    "| Matchup | Goalies | Fair / Book | Call |",
                    "|:---|:---|:---:|:---|",
                ] + _build_slate_rows(df_started, b2b_teams, books, triggered_map, ex_triggered_map) + [
                    "",
                    "</details>",
                    "",
                ]

            report.append("---\n")

        report.append("## 📂 Deep Dives (Tap to Expand)")
        if drawer_rows:
            e_word = "Verified Edge" if ex_edge_count == 1 else "Verified Edges"
            w_tag = f" · {ex_watch_count} Pre-Goalie" if ex_watch_count > 0 else ""
            report += [
                "<details>",
                f"<summary>💎 Prediction Markets: Core 5.5/6.5 ({ex_edge_count} {e_word}{w_tag}) — Tap to expand</summary>",
                "",
                "| Matchup | Line | Fair O | Poly (B/A) | Kalshi (B/A) | Exchange Edge |",
                "|:---|:---:|:---:|:---:|:---:|:---|",
            ] + drawer_rows + [
                "",
                "*Note: Today shows all 5.5/6.5 lines; tomorrow shows watches only. v4.3 official requires 5.5/6.5, ask ≥45¢, spread ≤3¢ & Poly liq ≥$2.5k. Kalshi Take includes `0.07*P*(1-P)` taker fee.*",
                "</details>",
                "",
            ]
        report.extend(_build_injury_drawer(df_all, today, tomorrow))
        report.extend(_build_tomorrow_lookahead(df_all, tomorrow))
        report.extend(_build_latest_slate_drawer())
        report.extend(_build_accuracy_drawer())

        report.append("---\n*Legend: 🔥🔥 60%+ | ⚡ 57.5%+ | ✅ 55.5%+ | 🔥 Over/Take | 🧊 Under | 💎 Exchange | ⚖️ Bid | 💡 Lean | ▫️ <45¢ | 🏦 +EV Exchange | ⏰ T-180m (🟢🟢)/T-90m (🟡) | ⏳ Pending | 🔒 Started | 🏥 Star Inj | 🔋 B2B*\n")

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
