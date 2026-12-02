# prediction_markets.py
import re
from datetime import datetime
import pandas as pd
import requests
import config
from teams import normalize_team

ALLOWED_TOTAL_LINES = (4.5, 5.5, 6.5, 7.5)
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
