import requests
from bs4 import BeautifulSoup
import json
import time

def run():
    headers = {"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"}
    url = f"https://www.dailyfaceoff.com/starting-goalies?_nocache={int(time.time())}"
    
    r = requests.get(url, headers=headers)
    soup = BeautifulSoup(r.text, 'html.parser')
    data_json = json.loads(soup.find('script', id='__NEXT_DATA__').string)
    page_data = data_json.get("props", {}).get("pageProps", {}).get("data", [])
    
    statuses = ["# DFO VOCABULARY DUMP", ""]
    for g in page_data:
        statuses.append(f"- **{g.get('homeTeamName')}**: {g.get('homeNewsStrengthName')}")
        statuses.append(f"- **{g.get('awayTeamName')}**: {g.get('awayNewsStrengthName')}")
        
    open('reports/dfo_debug.md', 'w').write("\n".join(statuses))

if __name__ == "__main__":
    run()
