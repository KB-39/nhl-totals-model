import requests
import csv
import os
import config

def run_audit():
    report = ["# PHASE 1 HISTORICAL AUDIT - GOALIE SEARCH", ""]
    
    goalie_urls = [
        "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/goalies.csv",
        "https://moneypuck.com/moneypuck/playerData/seasonSummary/goalies.csv",
        "https://moneypuck.com/moneypuck/playerData/seasonSummary/all_goalies.csv",
        "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/skaters.csv"
    ]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept": "text/csv,application/csv,text/html,*/*",
        "Referer": "https://moneypuck.com/data.htm"
    }
    
    for url in goalie_urls:
        report.append(f"\n### Probing: {url.split('/')[-2]}/{url.split('/')[-1]}")
        try:
            with requests.get(url, headers=headers, stream=True, timeout=15) as r_csv:
                if r_csv.status_code == 200:
                    lines = (line.decode('utf-8', errors='ignore') for line in r_csv.iter_lines())
                    reader = csv.reader(lines)
                    headers_row = next(reader)
                    
                    if len(headers_row) == 1 and '<html' in headers_row[0].lower():
                        report.append("- **Result:** BLOCKED (HTML)")
                        continue
                        
                    report.append(f"- **Status:** 200 OK (FOUND IT!)")
                    report.append(f"- **Columns ({len(headers_row)}):** {', '.join(headers_row[:15])}...")
                    break # Stop probing once we find a 200 OK for goalies
                else:
                    report.append(f"- **Status:** Failed ({r_csv.status_code})")
        except Exception as e:
            report.append(f"- **Error:** {e}")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "audit_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))

if __name__ == "__main__":
    run_audit()
