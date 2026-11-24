# research_lab.py
import os
from io import StringIO
import pandas as pd
import requests
import config


def _df_md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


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
    lines.append(_df_md(sub[show_cols]))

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
        lines.append(_df_md(pd.DataFrame(rows)))

    # 3. Single NHL API boxscore check for 2026 historical roster verification
    hist = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
    g26 = hist[hist["season"] == 2026]
    if not g26.empty:
        gid = int(g26.iloc[-1]["gameId"])
        rb = requests.get(f"https://api-web.nhle.com/v1/gamecenter/{gid}/boxscore", headers=headers, timeout=15)
        if rb.status_code == 200:
            pb = rb.json().get("playerByGameStats", {})
            away_fw = pb.get("awayTeam", {}).get("forwards", [])
            sample_names = [f.get("name", {}).get("default", "") for f in away_fw[:4]]
            lines.append(f"\n## 3. NHL Boxscore Probe (`{gid}`)")
            lines.append(f"- **Status:** 200 OK | **Away Forwards Count:** {len(away_fw)} | **Sample:** `{sample_names}`")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(probe_skater_schema())
