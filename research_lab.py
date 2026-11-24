# research_lab.py
import os
from io import StringIO
import pandas as pd
import requests
import config


def probe_skater_schema():
    lines = ["# Free Skater & Injury Feed Schema Inspection", ""]
    headers = {"User-Agent": "Mozilla/5.0"}

    # 1. MoneyPuck skaters.csv columns & sample
    r = requests.get("https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/skaters.csv", headers=headers, timeout=20)
    r.raise_for_status()
    sk = pd.read_csv(StringIO(r.text))
    lines.append("## 1. MoneyPuck 2026 Skaters")
    lines.append(f"- **Rows:** {len(sk)} | **Situations:** `{sk['situation'].unique().tolist()}`")
    relevant = [c for c in sk.columns if any(k in c.lower() for k in ("name", "team", "pos", "games", "icetime", "onice", "office", "xgoals"))]
    lines.append(f"- **Key Columns:** `{relevant}`")

    sub = sk[sk["situation"] == "all"].sort_values("icetime", ascending=False).head(5)
    show_cols = [c for c in ["name", "team", "position", "games_played", "icetime", "onIce_F_xGoals", "onIce_A_xGoals", "offIce_F_xGoals", "offIce_A_xGoals"] if c in sub.columns]
    lines.append("\nTop 5 TOI Skaters (`situation == all`):")
    lines.append(sub[show_cols].to_markdown(index=False))

    # 2. ESPN NHL Injuries sample
    r2 = requests.get("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries", headers=headers, timeout=15)
    r2.raise_for_status()
    inj = r2.json().get("injuries", [])
    lines.append("\n## 2. ESPN NHL Injuries Sample")
    rows = []
    for t in inj:
        tname = t.get("displayName", "")
        for item in t.get("injuries", [])[:3]:
            ath = item.get("athlete", {})
            rows.append({
                "team": tname,
                "player": ath.get("displayName", ""),
                "pos": ath.get("position", {}).get("abbreviation", ""),
                "status": item.get("status", ""),
                "type": item.get("type", {}).get("description", ""),
            })
        if len(rows) >= 15:
            break
    if rows:
        lines.append(pd.DataFrame(rows).to_markdown(index=False))

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(probe_skater_schema())
