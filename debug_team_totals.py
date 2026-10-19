import requests
import json
import config

def run():
    url = "https://api.the-odds-api.com/v4/sports/icehockey_nhl/odds/"
    params = {
        "apiKey": config.ODDS_API_KEY,
        "regions": "us",
        "markets": "team_totals", # Asking for Team Totals!
        "oddsFormat": "american"
    }
    
    try:
        r = requests.get(url, params=params, timeout=10)
        
        req_used = r.headers.get("x-requests-used", "MISSING")
        req_rem = r.headers.get("x-requests-remaining", "MISSING")
        
        if r.status_code == 200:
            data = r.json()
            if len(data) > 0 and 'bookmakers' in data[0] and len(data[0]['bookmakers']) > 0:
                markets = data[0]['bookmakers'][0].get('markets', [])
                market_keys = [m['key'] for m in markets]
                
                snippet = json.dumps(markets[0], indent=2)[:1000] if markets else "No markets returned."
                
                report = f"# TEAM TOTALS SUCCESS\n- Credits Used This Pull: {req_used}\n- Credits Remaining: {req_rem}\n- Markets Found: {market_keys}\n\n```json\n{snippet}\n```"
            else:
                report = f"# TEAM TOTALS YELLOW\nData returned, but no bookmakers had Team Totals posted right now.\nCredits Used: {req_used} | Remaining: {req_rem}"
        else:
            report = f"# TEAM TOTALS FAILED\nHTTP {r.status_code}\n{r.text}"
            
        with open('reports/team_totals_debug.md', 'w') as f:
            f.write(report)
            
    except Exception as e:
        with open('reports/team_totals_debug.md', 'w') as f:
            f.write(f"Error: {e}")

if __name__ == "__main__":
    run()
