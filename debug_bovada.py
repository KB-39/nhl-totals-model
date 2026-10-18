import requests
import json

def run():
    # Bovada's hidden JSON endpoint for NHL games
    url = "https://www.bovada.lv/services/sports/event/coupon/events/A/description/hockey/nhl"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json"
    }
    
    try:
        r = requests.get(url, headers=headers, timeout=15)
        
        if r.status_code == 200:
            data = r.json()
            snippet = json.dumps(data, indent=2)[:1500]
            report = f"# BOVADA X-RAY: SUCCESS\n\n```json\n{snippet}\n```"
        else:
            report = f"# BOVADA X-RAY: FAILED\nHTTP Status: {r.status_code}\nBovada blocked the scraper or is geoblocked."
            
        with open('reports/bovada_debug.md', 'w') as f:
            f.write(report)
            
    except Exception as e:
        with open('reports/bovada_debug.md', 'w') as f:
            f.write(f"Error: {e}")

if __name__ == "__main__":
    run()
