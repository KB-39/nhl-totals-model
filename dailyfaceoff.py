import requests
from bs4 import BeautifulSoup
import json
import random
import config
from teams import normalize_team


def _parse_status(raw_val):
    raw = str(raw_val or "").strip().lower()
    if "confirm" in raw:
        return "CONFIRMED"
    if raw not in ("", "none", "null", "unknown"):
        return "PROJECTED"
    return "UNKNOWN"


def fetch_goalies():
    headers = {
        "User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/{random.randint(110, 128)}.0.0.0 Safari/537.36",
        "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
        "Pragma": "no-cache",
        "Cookie": f"visit_id={random.randint(100000, 999999)};"
    }
    retrieved_at = config.get_utc_timestamp()
    url = f"{config.DFO_URL}?bypass={random.random()}"

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        goalies = []
        next_data = soup.find("script", id="__NEXT_DATA__")

        if next_data and next_data.string:
            data_json = json.loads(next_data.string)
            page_data = data_json.get("props", {}).get("pageProps", {}).get("data", [])

            if isinstance(page_data, list):
                for item in page_data:
                    game_date = item.get("date")
                    if not game_date:
                        continue

                    for side in ("home", "away"):
                        team = item.get(f"{side}TeamName")
                        if not team:
                            continue

                        raw_goalie = item.get(f"{side}GoalieName")
                        goalie_name = str(raw_goalie).strip() if raw_goalie else ""
                        if not goalie_name or goalie_name.lower() in ("none", "null", "tbd"):
                            goalie_name = "UNKNOWN"
                            status = "UNKNOWN"
                        else:
                            status = _parse_status(item.get(f"{side}NewsStrengthName"))

                        goalies.append({
                            "retrieved_at_utc": retrieved_at,
                            "game_date": game_date,
                            "team": normalize_team(team),
                            "goalie_name": goalie_name,
                            "status": status
                        })

        if goalies:
            return {"status": "GREEN", "goalies": goalies, "error": "", "snippet": ""}
        return {"status": "YELLOW", "goalies": [], "error": "Schema changed or no games today", "snippet": ""}

    except Exception as e:
        return {"status": "RED", "goalies": [], "error": str(e), "snippet": ""}
