# market_lines.py
import os
import requests
import numpy as np
import pandas as pd
import config
from teams import normalize_team

CACHE_PATH = os.path.join(config.DATA_DIR, "market_lines.csv")
STATUS_PATH = os.path.join(config.DATA_DIR, "market_source.txt")
CACHE_COLS = ["retrieved_at_utc", "game_date", "away_team", "home_team", "book_line", "over_odds", "under_odds"]

MIN_CONSENSUS_BOOKS = 3

ESPN_ABBREV_MAP = {
    "LA": "LAK",
    "NJ": "NJD",
    "SJ": "SJS",
    "TB": "TBL",
    "UTAH": "UTA",
    "ARI": "UTA",
    "PHX": "UTA",
    "WAS": "WSH",
    "MON": "MTL",
    "CLB": "CBJ",
    "CAL": "CGY",
    "NAS": "NSH",
    "WIN": "WPG",
}


def _norm_espn_team(display_name, abbrev):
    norm_name = normalize_team(display_name)
    if len(norm_name) == 3 and norm_name.isupper():
        return norm_name
    ab = str(abbrev).strip().upper()
    return ESPN_ABBREV_MAP.get(ab, ab)


def _parse_american_odds(val):
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip().upper()
    if s in ("", "NAN", "NONE", "NULL"):
        return None
    if s in ("EVEN", "EV", "PK"):
        return 100.0
    try:
        num = float(s.replace("+", ""))
        if abs(num) < 100.0:
            return None
        return num
    except Exception:
        return None


def american_to_implied_prob(odds):
    """Exact no-guess implied break-even probability from American odds."""
    if odds is None or pd.isna(odds):
        return None
    o = float(odds)
    if o < 0:
        return abs(o) / (abs(o) + 100.0)
    if o > 0:
        return 100.0 / (o + 100.0)
    return None


def _extract_odds_from_espn(odd_dict):
    over_val = odd_dict.get("overOdds")
    under_val = odd_dict.get("underOdds")

    if over_val is None:
        over_val = odd_dict.get("total", {}).get("over", {}).get("close", {}).get("odds")
    if under_val is None:
        under_val = odd_dict.get("total", {}).get("under", {}).get("close", {}).get("odds")

    return _parse_american_odds(over_val), _parse_american_odds(under_val)


def _extract_consensus_from_espn(odds_list):
    """
    Median overUnder + median over/under American odds across all ESPN books.
    Requires >= MIN_CONSENSUS_BOOKS books reporting the total; otherwise rejects.
    Replaces the previous 'first book' behavior which silently picked whichever
    book ESPN listed first, not a true consensus.
    """
    if not odds_list:
        return None, None, None
    totals = []
    over_odds_list = []
    under_odds_list = []
    for odd in odds_list:
        val = pd.to_numeric(odd.get("overUnder"), errors="coerce")
        if pd.isna(val) or not (3.0 <= float(val) <= 10.0):
            continue
        totals.append(float(val))
        o, u = _extract_odds_from_espn(odd)
        if o is not None:
            over_odds_list.append(o)
        if u is not None:
            under_odds_list.append(u)
    if len(totals) < MIN_CONSENSUS_BOOKS:
        return None, None, None
    consensus_total = float(np.median(totals))
    consensus_over = int(round(float(np.median(over_odds_list)))) if len(over_odds_list) >= MIN_CONSENSUS_BOOKS else None
    consensus_under = int(round(float(np.median(under_odds_list)))) if len(under_odds_list) >= MIN_CONSENSUS_BOOKS else None
    return consensus_total, consensus_over, consensus_under


def _load_cached_quotes():
    cached = {}
    if not os.path.exists(CACHE_PATH):
        return cached
    try:
        df = pd.read_csv(CACHE_PATH)
        for _, r in df.iterrows():
            key = (str(r["game_date"]), str(r["away_team"]), str(r["home_team"]))
            val = pd.to_numeric(r["book_line"], errors="coerce")
            if pd.notna(val) and val > 0:
                cached[key] = {
                    "book_line": float(val),
                    "over_odds": _parse_american_odds(r.get("over_odds")),
                    "under_odds": _parse_american_odds(r.get("under_odds")),
                }
    except Exception:
        pass
    return cached


def fetch_market_quotes(target_dates):
    """
    Fetches pregame CONSENSUS Over/Under lines (median across >= 3 ESPN books)
    and median American odds. Strictly ignores live/in-game lines ('state != pre').
    """
    os.makedirs(config.DATA_DIR, exist_ok=True)
    quotes = _load_cached_quotes()
    fresh_rows = []
    live_count = 0
    odds_count = 0
    rejected_count = 0
    now_utc = config.get_utc_timestamp()
    headers = {"User-Agent": "Mozilla/5.0"}

    unique_dates = sorted({str(d).strip() for d in target_dates if d})
    for date_str in unique_dates:
        yyyymmdd = date_str.replace("-", "")
        url = f"https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard?dates={yyyymmdd}"
        try:
            resp = requests.get(url, headers=headers, timeout=12)
            if resp.status_code != 200:
                continue
            data = resp.json()

            for event in data.get("events", []):
                comps = event.get("competitions", [])
                if not comps:
                    continue
                comp = comps[0]

                state = str(event.get("status", {}).get("type", {}).get("state", "")).lower()
                if state != "pre":
                    continue

                away_team, home_team = None, None
                for c in comp.get("competitors", []):
                    t_info = c.get("team", {})
                    norm_t = _norm_espn_team(t_info.get("displayName", ""), t_info.get("abbreviation", ""))
                    if c.get("homeAway") == "away":
                        away_team = norm_t
                    elif c.get("homeAway") == "home":
                        home_team = norm_t

                if not away_team or not home_team:
                    continue

                book_total, over_odds, under_odds = _extract_consensus_from_espn(comp.get("odds", []))
                if book_total is None:
                    rejected_count += 1
                    continue

                key = (date_str, away_team, home_team)
                quotes[key] = {
                    "book_line": book_total,
                    "over_odds": over_odds,
                    "under_odds": under_odds,
                }
                live_count += 1
                if over_odds is not None and under_odds is not None:
                    odds_count += 1
                fresh_rows.append({
                    "retrieved_at_utc": now_utc,
                    "game_date": date_str,
                    "away_team": away_team,
                    "home_team": home_team,
                    "book_line": book_total,
                    "over_odds": over_odds,
                    "under_odds": under_odds,
                })
        except Exception:
            continue

    if fresh_rows:
        try:
            df_new = pd.DataFrame(fresh_rows, columns=CACHE_COLS)
            if os.path.exists(CACHE_PATH):
                df_old = pd.read_csv(CACHE_PATH)
                for col in CACHE_COLS:
                    if col not in df_old.columns:
                        df_old[col] = None
                df_all = pd.concat([df_old[CACHE_COLS], df_new], ignore_index=True)
            else:
                df_all = df_new
            df_all = df_all.drop_duplicates(subset=["game_date", "away_team", "home_team"], keep="last")
            df_all.to_csv(CACHE_PATH, index=False)
        except Exception:
            pass

    if live_count > 0:
        odds_note = f", {odds_count} w/ vig" if odds_count > 0 else ""
        reject_note = f", {rejected_count} rejected (<{MIN_CONSENSUS_BOOKS} books)" if rejected_count > 0 else ""
        status_msg = f"🟢 ESPN Consensus Lines ({live_count} pregame{odds_note}{reject_note})"
    else:
        status_msg = f"🟡 Cached ESPN Lines ({len(quotes)} cached, no live consensus feed)"

    try:
        with open(STATUS_PATH, "w", encoding="utf-8") as f:
            f.write(status_msg)
    except Exception:
        pass

    return quotes


def fetch_market_lines(target_dates):
    """Backward-compatible wrapper returning {key: float_book_line}."""
    quotes = fetch_market_quotes(target_dates)
    return {k: v["book_line"] for k, v in quotes.items()}


if __name__ == "__main__":
    today = config.get_nhl_date()
    res = fetch_market_quotes([today])
    print(f"Found {len(res)} consensus quotes for {today}. Sample:", list(res.items())[:5])
