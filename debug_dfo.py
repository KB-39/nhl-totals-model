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
        # Print every single key that has the word "goalie" in it
        goalie_keys = [k for k in game.keys() if 'goalie' in k.lower()]
        
        # Also print the actual values for the home goalie so we can see what a confirmed one looks like
        home_vals = {k: game[k] for k in goalie_keys if 'home' in k.lower()}
        
        report = f"# DFO KEY DISCOVERY\n\n**All Goalie Keys:**\n{goalie_keys}\n\n**Home Goalie Values:**\n{home_vals}"
        open('reports/dfo_debug.md', 'w').write(report)

if __name__ == "__main__":
    run()
