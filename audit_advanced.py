import requests
import csv
import os
import config

def run_advanced_audit():
    report = ["# MULTI-STRATEGY R&D AUDIT", ""]
    
    # 1. MoneyPuck Advanced Metrics Discovery
    report.append("## 1. MoneyPuck Advanced Columns")
    url = "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/csv"
    }
    
    try:
        with requests.get(url, headers=headers, stream=True, timeout=15) as r:
            if r.status_code == 200:
                lines = (line.decode('utf-8', errors='ignore') for line in r.iter_lines())
                csv_reader = csv.reader(lines)
                columns = next(csv_reader)
                
                # Hunt for Pace, High-Danger, and Flurry-Adjusted stats
                advanced_cols = [c for c in columns if any(keyword in c.lower() for keyword in ['danger', 'corsi', 'flurry', 'fenwick'])]
                
                report.append("- **Status:** 200 OK")
                report.append(f"- **Advanced Columns Found:** {advanced_cols}")
            else:
                report.append(f"- **Status:** Failed ({r.status_code})")
    except Exception as e:
        report.append(f"- **Error:** {e}")

    # 2. Odds API 1st Period Discovery
    report.append("\n## 2. Odds API 1st Period Totals")
    if not config.ODDS_API_KEY:
        report.append("- **Status:** RED (Missing API Key)")
    else:
        odds_url = config.ODDS_API_URL
        params = {
            "apiKey": config.ODDS_API_KEY,
            "regions": "us",
            "markets": "totals_1st_period", # Requesting 1st period specifically
            "oddsFormat": "american"
        }
        try:
            r2 = requests.get(odds_url, params=params, timeout=10)
            if r2.status_code == 200:
                data = r2.json()
                if len(data) > 0 and 'bookmakers' in data[0] and len(data[0]['bookmakers']) > 0:
                    markets = data[0]['bookmakers'][0].get('markets', [])
                    market_keys = [m['key'] for m in markets]
                    
                    report.append("- **Status:** 200 OK")
                    report.append(f"- **Markets Returned:** {market_keys}")
                    if 'totals_1st_period' in market_keys:
                        report.append("- **Verdict:** GREEN! Free Tier supports 1st Period Totals!")
                    else:
                        report.append("- **Verdict:** YELLOW. Endpoint reached, but 1st Period Totals were not returned.")
                else:
                    report.append("- **Status:** YELLOW (No games available right now to check)")
            else:
                report.append(f"- **Status:** Failed ({r2.status_code} - {r2.text})")
        except Exception as e:
            report.append(f"- **Error:** {e}")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "advanced_audit.md"), "w") as f:
        f.write("\n".join(report))

if __name__ == "__main__":
    run_advanced_audit()
