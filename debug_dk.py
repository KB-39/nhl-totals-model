import requests
import json

def run():
    # This is the hidden DraftKings API URL for NHL games (Event Group 42133)
    url = "https://sportsbook.draftkings.com/sites/US-SB/api/v5/eventgroups/42133?format=json"
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept": "application/json"
    }
    
    try:
        r = requests.get(url, headers=headers, timeout=15)
        
        if r.status_code == 200:
            data = r.json()
            # Grab a 1500 character snippet of the raw JSON to see if 1st Period Totals are inside!
            snippet = json.dumps(data, indent=2)[:1500]
            report = f"# DRAFTKINGS X-RAY: SUCCESS\n\n```json\n{snippet}\n```"
        else:
            report = f"# DRAFTKINGS X-RAY: FAILED\nHTTP Status: {r.status_code}\nDraftKings blocked the scraper."
            
        open('reports/dk_debug.md', 'w').write(report)
        
    except Exception as e:
        open('reports/dk_debug.md', 'w').write(f"Error: {e}")

if __name__ == "__main__":
    run()
