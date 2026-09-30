import requests
from bs4 import BeautifulSoup
import json
import config

def fetch_goalies():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    retrieved_at = config.get_utc_timestamp()
    
    try:
        response = requests.get(config.DFO_URL, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        snippet = ""
        next_data = soup.find('script', id='__NEXT_DATA__')
        
        if next_data:
            data_json = json.loads(next_data.string)
            page_data = data_json.get("props", {}).get("pageProps", {}).get("data", None)
            
            if isinstance(page_data, list):
                if len(page_data) > 0:
                    item = page_data[0]
                    snippet = f"LIST. item[0]: {list(item.keys())}"
                    for k, v in item.items():
                        if isinstance(v, dict):
                            snippet += f" | {k}: {list(v.keys())}"
                        elif isinstance(v, list) and len(v)>0 and isinstance(v[0], dict):
                            snippet += f" | {k}[0]: {list(v[0].keys())}"
            elif isinstance(page_data, dict):
                snippet = f"DICT. keys: {list(page_data.keys())}"
                for k, v in page_data.items():
                    if isinstance(v, list) and len(v) > 0 and isinstance(v[0], dict):
                        snippet += f" | {k}[0]: {list(v[0].keys())}"
                    elif isinstance(v, dict):
                        snippet += f" | {k}: {list(v.keys())}"
                        
        return {"status": "YELLOW", "goalies": [], "error": "Final schema drill-down", "snippet": snippet[:250]}
    except Exception as e:
        return {"status": "RED", "goalies": [], "error": str(e), "snippet": ""}
