import requests
from bs4 import BeautifulSoup
import json

def run():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml"
    }
    
    url = "https://www.rotowire.com/hockey/starting-goalies.php"
    
    try:
        r = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(r.text, 'html.parser')
        
        discovery = ["# ROTOWIRE DISCOVERY", ""]
        
        # Rotowire often uses a lineup card layout or a data-attribute JSON
        # Let's hunt for the word "Confirmed" and see what HTML tags surround it
        elements = soup.find_all(string=lambda text: text and 'Confirmed' in text)
        
        discovery.append(f"**Found 'Confirmed' {len(elements)} times on the page.**\n")
        
        if elements:
            # Grab the parent HTML blocks of the first two confirmations to analyze the structure
            for i, el in enumerate(elements[:2]):
                parent = el.find_parent('div')
                if parent:
                    # Get the grandparent to capture the whole game box
                    grandparent = parent.find_parent('div')
                    html_snippet = str(grandparent)[:500] if grandparent else str(parent)[:500]
                    discovery.append(f"### Example {i+1} HTML Structure:")
                    discovery.append("```html")
                    discovery.append(html_snippet)
                    discovery.append("```\n")
                    
        # Check if they have a clean JSON payload hidden
        scripts = soup.find_all('script')
        for s in scripts:
            if s.string and 'startingGoalies' in s.string:
                discovery.append("Found a hidden JSON payload in a script tag!")
                break
                
        open('reports/rotowire_debug.md', 'w').write("\n".join(discovery))
        
    except Exception as e:
        open('reports/rotowire_debug.md', 'w').write(f"Error: {str(e)}")

if __name__ == "__main__":
    run()
