import requests
from bs4 import BeautifulSoup

def run():
    url = "https://www.rotowire.com/hockey/starting-goalies.php"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers)
    soup = BeautifulSoup(r.text, 'html.parser')
    
    discovery = ["# ROTOWIRE EXACT SCHEMA", ""]
    
    # Hunt down the first player link and grab his entire game box
    player_links = soup.find_all('a', href=lambda h: h and '/hockey/player.php?id=' in h)
    
    if player_links:
        # Go up the HTML tree to find the box containing the whole game
        game_box = player_links[0].find_parent('div', class_=lambda c: c and 'lineup' in c.lower() and 'box' in c.lower())
        if not game_box:
            game_box = player_links[0].parent.parent.parent.parent
            
        discovery.append("```html")
        discovery.append(str(game_box)[:1500])
        discovery.append("```")
    else:
        discovery.append("No player links found. Dumping body...")
        discovery.append(str(soup.body)[:1000])
        
    open('reports/rotowire_debug.md', 'w').write("\n".join(discovery))

if __name__ == "__main__":
    run()
