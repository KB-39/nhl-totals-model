import requests
from bs4 import BeautifulSoup
import json

def run():
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get("https://www.dailyfaceoff.com/starting-goalies", headers=headers)
    soup = BeautifulSoup(r.text, 'html.parser')
    next_data = soup.find('script', id='__NEXT_DATA__')
    
    data_json = json.loads(next_data.string)
    page_data = data_json.get("props", {}).get("pageProps", {}).get("data", [])
    
    if page_data:
        game = page_data[0]
        all_keys = list(game.keys())
        
        # Grab any key that sounds like a confirmation status
        status_vals = {k: game[k] for k in all_keys if any(x in k.lower() for x in ['stat', 'start', 'conf', 'prob'])}
        
        report = f"# DFO KEY DISCOVERY V2\n\n**Status/Starter Keys Found:**\n{status_vals}\n\n**All Keys (First 20):**\n{all_keys[:20]}"
        open('reports/dfo_debug.md', 'w').write(report)

if __name__ == "__main__":
    run()
