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
        
        # Clean up the output so it's readable in chat (truncate long URLs)
        clean_game = {}
        for k, v in game.items():
            if isinstance(v, str) and len(v) > 50:
                clean_game[k] = v[:50] + "..."
            else:
                clean_game[k] = v
                
        report = f"# FULL GAME OBJECT DUMP\n\n```json\n{json.dumps(clean_game, indent=2)}\n```"
        open('reports/dfo_debug.md', 'w').write(report)

if __name__ == "__main__":
    run()
