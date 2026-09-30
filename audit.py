import requests
from bs4 import BeautifulSoup
import csv
import os
import config

def run_audit():
    report = ["# PHASE 1 HISTORICAL AUDIT", ""]
    
    # 1. MoneyPuck Discovery
    report.append("## 1. MoneyPuck Data Assets")
    try:
        r = requests.get("https://moneypuck.com/data.htm", timeout=10)
        soup = BeautifulSoup(r.text, 'html.parser')
        links = [a['href'] for a in soup.find_all('a', href=True) if a['href'].endswith('.csv')]
        
        target_urls = []
        for link in links:
            url = link if link.startswith('http') else f"https://moneypuck.com{link}"
            if 'all_teams.csv' in url.lower() or 'all_goalies.csv' in url.lower():
                target_urls.append(url)
                
        if not target_urls:
            report.append("Could not find standard all_teams.csv or all_goalies.csv on data.htm.")
        
        for url in target_urls:
            report.append(f"\n### Auditing: {url.split('/')[-1]}")
            with requests.get(url, stream=True) as r_csv:
                r_csv.raise_for_status()
                lines = (line.decode('utf-8') for line in r_csv.iter_lines())
                reader = csv.reader(lines)
                headers = next(reader)
                
                report.append(f"- **Columns ({len(headers)}):** {', '.join(headers[:15])}...")
                
                season_idx = headers.index('season') if 'season' in headers else -1
                game_idx = headers.index('gameId') if 'gameId' in headers else -1
                
                # Check for xGoals column name variations
                xg_idx = -1
                if 'xGoalsFor' in headers: xg_idx = headers.index('xGoalsFor')
                elif 'xGoals' in headers: xg_idx = headers.index('xGoals')
                elif 'xG' in headers: xg_idx = headers.index('xG')
                
                seasons = set()
                row_count = 0
                for row in reader:
                    row_count += 1
                    if season_idx != -1:
                        seasons.add(row[season_idx])
                        
                report.append(f"- **Total Rows:** {row_count}")
                if season_idx != -1:
                    report.append(f"- **Seasons Found:** {sorted(list(seasons))}")
                report.append(f"- **Contains gameId:** {game_idx != -1}")
                report.append(f"- **Contains xGoals:** {xg_idx != -1}")

    except Exception as e:
        report.append(f"MoneyPuck Error: {e}")

    # 2. NHL API Historical Test
    report.append("\n## 2. NHL API Historical Endpoint (/v1/score/{date})")
    try:
        # Test a known date from a past season
        test_date = "2023-11-01"
        r = requests.get(f"https://api-web.nhle.com/v1/score/{test_date}", timeout=10)
        if r.status_code == 200:
            data = r.json()
            games = data.get("games", [])
            report.append(f"- **Status:** 200 OK")
            report.append(f"- **Games on {test_date}:** {len(games)}")
            if games:
                report.append(f"- **Game Keys:** {', '.join(list(games[0].keys())[:10])}...")
                if "awayTeam" in games[0]:
                    report.append(f"- **Team Keys:** {', '.join(list(games[0]['awayTeam'].keys()))}")
        else:
            report.append(f"- **Status:** {r.status_code}")
    except Exception as e:
        report.append(f"NHL API Error: {e}")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "audit_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))

if __name__ == "__main__":
    run_audit()
