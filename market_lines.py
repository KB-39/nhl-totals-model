# market_lines.py
import os
import requests
import pandas as pd
import config
from teams import normalize_team

CACHE_PATH = os.path.join(config.DATA_DIR, "market_lines.csv")
STATUS_PATH = os.path.join(config.DATA_DIR, "market_source.txt")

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


def _load_cached_lines():
    cached = {}
    if not os.path.exists(CACHE_PATH):
        return cached
    try:
        df = pd.read_csv(CACHE_PATH)
        for _, r in df.iterrows():
            key = (str(r["game_date"]), str(r["away_team"]), str(r["home_team"]))
            val = pd.to_numeric(r["book_line"], errors="coerce")
            if pd.notna(val) and val > 0:
                cached[key] = float(val)
    except Exception:
        pass
    return cached


def fetch_market_lines(target_dates):
    """
    Fetches pregame consensus Over/Under lines (5.5, 6.0, 6.5) from ESPN's public scoreboard API.
    Strictly ignores live/in-game lines ('state != pre') and falls back to cached pregame lines.
    """
    os.makedirs(config.DATA_DIR, exist_ok=True)
    lines = _load_cached_lines()
    fresh_rows = []
    live_count = 0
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

                # Anti-lookahead: never pull live in-play or post-game odds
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

                book_total = None
                for odd in comp.get("odds", []):
                    val = pd.to_numeric(odd.get("overUnder"), errors="coerce")
                    if pd.notna(val) and 3.0 <= float(val) <= 10.0:
                        book_total = float(val)
                        break

                if book_total is not None:
                    key = (date_str, away_team, home_team)
                    lines[key] = book_total
                    live_count += 1
                    fresh_rows.append({
                        "retrieved_at_utc": now_utc,
                        "game_date": date_str,
                        "away_team": away_team,
                        "home_team": home_team,
                        "book_line": book_total,
                    })
        except Exception:
            continue

    if fresh_rows:
        try:
            df_new = pd.DataFrame(fresh_rows)
            if os.path.exists(CACHE_PATH):
                df_old = pd.read_csv(CACHE_PATH)
                df_all = pd.concat([df_old, df_new], ignore_index=True)
            else:
                df_all = df_new
            df_all = df_all.drop_duplicates(subset=["game_date", "away_team", "home_team"], keep="last")
            df_all.to_csv(CACHE_PATH, index=False)
        except Exception:
            pass

    status_msg = (
        f"🟢 ESPN Market Lines ({live_count} pregame lines synced)"
        if live_count > 0
        else f"🟡 Cached/Fallback Lines ({len(lines)} total cached)"
    )
    try:
        with open(STATUS_PATH, "w", encoding="utf-8") as f:
            f.write(status_msg)
    except Exception:
        pass

    return lines


if __name__ == "__main__":
    from datetime import datetime, timezone, timedelta
    today = (datetime.now(timezone.utc) - timedelta(hours=12)).strftime("%Y-%m-%d")
    res = fetch_market_lines([today])
    print(f"Found {len(res)} lines. Sample:", list(res.items())[:5])
