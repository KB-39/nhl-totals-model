import requests
from bs4 import BeautifulSoup
import config

def fetch_goalies():
    # EXPERIMENTAL / UNVERIFIED DOM SCHEMA
    headers = {"User-Agent": "Mozilla/5.0"}
    retrieved_at = config.get_utc_timestamp()
    
    try:
        response = requests.get(config.DFO_URL, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Discovery payload for latest.md
        html_snippet = response.text[:250].replace('\n', ' ')
        
        soup = BeautifulSoup(response.text, 'html.parser')
        goalies = []
        
        # Best-effort scrape (will be refined once live schema is proven)
        # Assuming goalies might be listed in standard article/div blocks
        blocks = soup.find_all(['article', 'div'], class_=lambda x: x and 'goalie' in x.lower())
        
        if not blocks:
            return {"status": "YELLOW", "goalies": [], "error": "UNVERIFIED DOM. Found 0 blocks.", "snippet": html_snippet}
        
        for block in blocks:
            # Minimal parsing placeholder until schema is validated
            goalies.append({
                "retrieved_at_utc": retrieved_at,
                "team": "UNVERIFIED",
                "goalie_name": "UNVERIFIED",
                "status": "UNVERIFIED"
            })
            
        return {"status": "YELLOW", "goalies": goalies, "error": "Schema needs validation", "snippet": "Found blocks"}
    except Exception as e:
        return {"status": "RED", "goalies": [], "error": str(e), "snippet": ""}
