import requests
from bs4 import BeautifulSoup
import os
import config

def run_audit():
    report = ["# PHASE 1 HISTORICAL AUDIT - LINK DISCOVERY", ""]
    
    url = "https://moneypuck.com/data.htm"
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
    }
    
    report.append(f"### Fetching: {url}")
    
    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, 'html.parser')
            links = soup.find_all('a', href=True)
            
            # Find any link pointing to a CSV or ZIP file
            data_links = [a['href'] for a in links if '.csv' in a['href'].lower() or '.zip' in a['href'].lower()]
            
            report.append(f"- **Status:** 200 OK")
            report.append(f"- **Data Links Found on Page:**")
            
            for link in sorted(list(set(data_links))):
                report.append(f"  - `{link}`")
                
            if not data_links:
                report.append("- **Warning:** No .csv or .zip links found in the HTML. Here is a snippet of the raw HTML instead:")
                report.append("```html")
                report.append(r.text[:1000])
                report.append("```")
        else:
            report.append(f"- **Status:** Failed ({r.status_code})")
    except Exception as e:
        report.append(f"- **Error:** {e}")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "audit_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))

if __name__ == "__main__":
    run_audit()
