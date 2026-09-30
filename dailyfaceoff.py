import requests
from bs4 import BeautifulSoup
import json
import config

def fetch_goalies():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml"
    }
    retrieved_at = config.get_utc_timestamp()
    
    try:
        response = requests.get(config.DFO_URL, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        discovery = []
        
        # 1. Check for Next.js JSON state
        next_data = soup.find('script', id='__NEXT_DATA__')
        if next_data:
            data = json.loads(next_data.string)
            discovery.append("NEXT_DATA: " + ", ".join(data.keys()))
            props = data.get("props", {}).get("pageProps", {})
            discovery.append("pageProps: " + ", ".join(props.keys()))
            
        # 2. Check for typical HTML elements if no state or as a supplement
        matches = soup.find_all('div', class_=lambda c: c and 'matchup' in c.lower())
        discovery.append(f"Matchup divs: {len(matches)}")
        
        h3s = [h.get_text(strip=True) for h in soup.find_all('h3')][:3]
        h4s = [h.get_text(strip=True) for h in soup.find_all('h4')][:3]
        discovery.append(f"h3: {h3s}")
        discovery.append(f"h4: {h4s}")
            
        snippet = " | ".join(discovery)[:250]
        
        return {"status": "YELLOW", "goalies": [], "error": "Awaiting schema discovery", "snippet": snippet}
    except Exception as e:
        return {"status": "RED", "goalies": [], "error": str(e), "snippet": ""}
