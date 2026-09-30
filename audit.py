import requests
import csv
import os
import config

def run_audit():
    report = ["# PHASE 1 HISTORICAL AUDIT", ""]
    
    # 1. Direct MoneyPuck Probe
    report.append("## 1. MoneyPuck Data Assets (Direct Endpoints)")
    
    target_urls = [
        "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv",
        "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_goalies.csv"
    ]
    
    for url in target_urls:
        report.append(f"\n### Auditing: {url.split('/')[-1]}")
        try:
            with requests.get(url, stream=True, timeout=10) as r_csv:
                if r_csv.status_code == 200:
                    lines = (line.decode('utf-8') for line in r_csv.iter_lines())
                    reader = csv.reader(lines)
                    headers = next(reader)
                    
                    report.append(f"- **Status:** 200 OK")
                    report.append(f"- **Columns ({len(headers)}):** {', '.join(headers[:15])}...")
                    
                    season_idx = headers.index('season') if 'season' in headers else -1
                    game_idx = headers.index('gameId') if 'gameId' in headers else -1
                    
                    xg_idx = -1
                    if 'xGoalsFor' in headers: xg_idx = headers.index('xGoalsFor')
                    elif 'xGoals' in headers: xg_idx = headers.index('xGoals')
                    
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
                    report.append(f"- **Contains xG:** {xg_idx != -1}")
                else:
                    report.append(f"- **Status:** Failed ({r_csv.status_code})")
        except Exception as e:
            report.append(f"- **Error:** {e}")

    # 2. Final Output
    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "audit_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))

if __name__ == "__main__":
    run_audit()
