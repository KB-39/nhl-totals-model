import requests
import csv
import os
import config

def run_audit():
    report = ["# PHASE 1 HISTORICAL AUDIT", ""]
    
    # 1. Direct MoneyPuck Probe (With Browser Headers)
    report.append("## 1. MoneyPuck Data Assets (Direct Endpoints)")
    
    target_urls = [
        "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv",
        "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_goalies.csv"
    ]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/csv,application/csv,text/html,*/*",
        "Referer": "https://moneypuck.com/data.htm"
    }
    
    for url in target_urls:
        report.append(f"\n### Auditing: {url.split('/')[-1]}")
        try:
            with requests.get(url, headers=headers, stream=True, timeout=15) as r_csv:
                if r_csv.status_code == 200:
                    lines = (line.decode('utf-8', errors='ignore') for line in r_csv.iter_lines())
                    reader = csv.reader(lines)
                    headers_row = next(reader)
                    
                    # Detect if we still got blocked with HTML
                    if len(headers_row) == 1 and '<html' in headers_row[0].lower():
                        report.append("- **Result:** BLOCKED (Returned HTML/Security Page)")
                        continue
                        
                    report.append(f"- **Status:** 200 OK")
                    report.append(f"- **Columns ({len(headers_row)}):** {', '.join(headers_row[:15])}...")
                    
                    season_idx = headers_row.index('season') if 'season' in headers_row else -1
                    game_idx = headers_row.index('gameId') if 'gameId' in headers_row else -1
                    
                    xg_idx = -1
                    if 'xGoalsFor' in headers_row: xg_idx = headers_row.index('xGoalsFor')
                    elif 'xGoals' in headers_row: xg_idx = headers_row.index('xGoals')
                    
                    seasons = set()
                    row_count = 0
                    for row in reader:
                        row_count += 1
                        if season_idx != -1 and len(row) > season_idx:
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
