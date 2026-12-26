# prediction_markets.py
import re
from datetime import datetime
import numpy as np
import pandas as pd
import requests
import config
from teams import normalize_team

ALLOWED_TOTAL_LINES = (4.5, 5.5, 6.5, 7.5)
CORE_EXCHANGE_LINES = (5.5, 6.5)
KALSHI_CODE_MAP = {
    "LAK": "LA",
    "NJD": "NJ",
    "SJS": "SJ",
    "TBL": "TB",
}


def _to_kalshi_code(team_abbrev):
    return KALSHI_CODE_MAP.get(team_abbrev, team_abbrev)


def kalshi_taker_fee(prob):
    """Kalshi standard taker fee per $1 contract: 0.07 * P * (1 - P)."""
    p = float(prob)
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return 0.07 * p * (1.0 - p)


def _fetch_polymarket_nhl():
    """Returns {(date_str, t1, t2): {line_float: {'bid': float, 'ask': float, 'mid': float, 'liq': float}}}."""
    out = {}
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(
            "https://gamma-api.polymarket.com/events?closed=false&limit=100&tag_slug=nhl",
            headers=headers,
            timeout=12,
        )
        if resp.status_code != 200:
            return out

        for ev in resp.json():
            title = str(ev.get("title", ""))
            parts = re.split(r"\s+vs\.?\s+", title, flags=re.IGNORECASE)
            if len(parts) != 2:
                continue
            t1 = normalize_team(parts[0].strip())
            t2 = normalize_team(parts[1].strip())
            if len(t1) != 3 or len(t2) != 3:
                continue

            slug = str(ev.get("slug", ""))
            m_dt = re.search(r"(\d{4}-\d{2}-\d{2})", slug)
            if m_dt:
                d_str = m_dt.group(1)
            else:
                end_dt = pd.to_datetime(ev.get("endDate"), utc=True, errors="coerce")
                d_str = end_dt.astimezone(config.CT_TZ).strftime("%Y-%m-%d") if pd.notna(end_dt) else ""
            if not d_str:
                continue

            lines_dict = {}
            for mkt in ev.get("markets", []):
                q = str(mkt.get("question", ""))
                lm = re.search(r"O/U\s*(\d+\.\d+)", q, flags=re.IGNORECASE)
                if not lm:
                    continue
                line_val = float(lm.group(1))
                if line_val not in ALLOWED_TOTAL_LINES:
                    continue
                bid = pd.to_numeric(mkt.get("bestBid"), errors="coerce")
                ask = pd.to_numeric(mkt.get("bestAsk"), errors="coerce")
                liq = float(pd.to_numeric(mkt.get("liquidityNum", mkt.get("liquidity")), errors="coerce") or 0.0)
                if pd.isna(bid) or pd.isna(ask) or (float(ask) - float(bid)) > 0.10 or liq < 500.0:
                    continue
                b_f, a_f = float(bid), float(ask)
                lines_dict[line_val] = {
                    "bid": round(b_f, 3),
                    "ask": round(a_f, 3),
                    "mid": round((b_f + a_f) / 2.0, 4),
                    "liq": round(liq, 0),
                }

            if lines_dict:
                out[(d_str, t1, t2)] = lines_dict
                out[(d_str, t2, t1)] = lines_dict
    except Exception:
        pass
    return out


def _fetch_kalshi_nhl(scheduled_games):
    """
    Matches Kalshi KXNHLTOTAL contracts against scheduled (date, away, home) games.
    Returns {(date_str, away, home): {line_float: {'bid': float, 'ask': float, 'mid': float, 'vol': float}}}.
    """
    out = {}
    headers = {"User-Agent": "Mozilla/5.0"}
    pair_lookup = {}
    for d_str, away, home in scheduled_games:
        try:
            dt_tag = datetime.strptime(d_str, "%Y-%m-%d").strftime("%y%b%d").upper()
        except Exception:
            continue
        k1 = _to_kalshi_code(away) + _to_kalshi_code(home)
        k2 = away + home
        pair_lookup[(dt_tag, k1)] = (d_str, away, home)
        pair_lookup[(dt_tag, k2)] = (d_str, away, home)

    try:
        resp = requests.get(
            "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&series_ticker=KXNHLTOTAL&limit=200",
            headers=headers,
            timeout=12,
        )
        if resp.status_code != 200:
            return out

        for mkt in resp.json().get("markets", []):
            ticker = str(mkt.get("ticker", ""))
            parts = ticker.split("-")
            if len(parts) != 3:
                continue
            tag, line_code = parts[1], parts[2]
            if len(tag) < 10:
                continue
            dt_tag, teams_tag = tag[:7], tag[7:]
            game_key = pair_lookup.get((dt_tag, teams_tag))
            if not game_key:
                continue

            try:
                line_val = int(line_code) - 0.5
            except Exception:
                continue
            if line_val not in ALLOWED_TOTAL_LINES:
                continue

            yb = pd.to_numeric(mkt.get("yes_bid_dollars"), errors="coerce")
            ya = pd.to_numeric(mkt.get("yes_ask_dollars"), errors="coerce")
            vol = float(pd.to_numeric(mkt.get("volume_fp"), errors="coerce") or 0.0)
            if pd.isna(yb) or pd.isna(ya) or (float(ya) - float(yb)) > 0.10:
                continue
            b_f, a_f = float(yb), float(ya)
            out.setdefault(game_key, {})[line_val] = {
                "bid": round(b_f, 3),
                "ask": round(a_f, 3),
                "mid": round((b_f + a_f) / 2.0, 4),
                "vol": round(vol, 1),
            }
    except Exception:
        pass
    return out


def fetch_prediction_market_books(scheduled_games):
    """
    Returns { (date_str, away, home): {'poly': {...}, 'kalshi': {...}} }
    Never raises on network errors.
    """
    poly = _fetch_polymarket_nhl()
    kalshi = _fetch_kalshi_nhl(scheduled_games)
    combined = {}
    for key in scheduled_games:
        p_lines = poly.get(key, {})
        k_lines = kalshi.get(key, {})
        if p_lines or k_lines:
            combined[key] = {"poly": p_lines, "kalshi": k_lines}
    return combined


def select_best_exchange_play(
    model_over_probs, books_for_game, market_alpha=0.85,
    min_take_edge=0.04, max_spread=0.03, min_poly_liq=2500.0,
    min_cost=0.45, max_cost=0.85, allowed_lines=CORE_EXCHANGE_LINES
):
    """
    v4.3: Selects at most ONE highest-edge fillable Taker ('Take') play across
    core lines (5.5 / 6.5) on Polymarket or Kalshi:
    - Requires spread <= 3c, Poly liquidity >= $2,500, and contract cost in [0.45, 0.85].
    - Subtracts Kalshi taker fee 0.07*P*(1-P) before testing edge >= 4.0c.
    """
    if not books_for_game or not model_over_probs:
        return None

    poly_map = books_for_game.get("poly", {})
    kalshi_map = books_for_game.get("kalshi", {})
    best = None

    for lv in sorted(set(poly_map.keys()) | set(kalshi_map.keys())):
        if lv not in model_over_probs or lv not in allowed_lines:
            continue
        m_over = float(model_over_probs[lv])
        p_info = poly_map.get(lv)
        k_info = kalshi_map.get(lv)

        mids = [x["mid"] for x in (p_info, k_info) if x]
        if not mids:
            continue
        mkt_mid = float(np.mean(mids))
        blend_over = market_alpha * m_over + (1.0 - market_alpha) * mkt_mid
        blend_under = 1.0 - blend_over

        for venue, info in (("Poly", p_info), ("Kalshi", k_info)):
            if not info:
                continue
            spread = round(float(info["ask"]) - float(info["bid"]), 4)
            if spread > (max_spread + 1e-6):
                continue
            if venue == "Poly" and float(info.get("liq", 0.0)) < min_poly_liq:
                continue

            o_ask = float(info["ask"])
            u_ask = round(1.0 - float(info["bid"]), 4)

            for side_lbl, p_est, ask_price in (
                ("OVER", blend_over, o_ask),
                ("UNDER", blend_under, u_ask),
            ):
                if ask_price < min_cost or ask_price > max_cost:
                    continue
                fee = round(kalshi_taker_fee(ask_price), 4) if venue == "Kalshi" else 0.0
                eff_cost = round(ask_price + fee, 4)
                edge = round(p_est - eff_cost, 4)
                if edge >= min_take_edge:
                    if best is None or edge > best["ex_edge"]:
                        best = {
                            "ex_venue": venue,
                            "ex_pick": f"{side_lbl} {lv:.1f}",
                            "ex_line": float(lv),
                            "ex_price": round(ask_price, 4),
                            "ex_fee": fee,
                            "ex_eff_cost": eff_cost,
                            "ex_fair_prob": round(p_est, 4),
                            "ex_edge": edge,
                        }
    return best
