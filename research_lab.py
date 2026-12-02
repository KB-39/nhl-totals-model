# research_lab.py
import os
import requests
import config


def probe_tonight_books():
    lines = ["# Tonight's Live Prediction Market Order Books (Dec 2, 2026)", ""]
    headers = {"User-Agent": "Mozilla/5.0"}

    # 1. Polymarket real bestBid / bestAsk for tonight's 3 NHL games
    lines.append("## 1. Polymarket Exact Bid / Ask Spreads")
    try:
        r = requests.get(
            "https://gamma-api.polymarket.com/events?closed=false&limit=100&tag_slug=nhl",
            headers=headers,
            timeout=15,
        )
        r.raise_for_status()
        for ev in r.json():
            title = ev.get("title", "")
            if not any(t in title for t in ("Lightning", "Penguins", "Jets")):
                continue
            lines.append(f"\n### {title}")
            lines.append("| Market | Mid (Over) | Bid / Ask | Spread | Liquidity |")
            lines.append("|:---|---:|:---:|---:|---:|")
            for m in ev.get("markets", []):
                q = str(m.get("question", ""))
                if not any(k in q for k in ("O/U 4.5", "O/U 5.5", "O/U 6.5", "O/U 7.5")):
                    continue
                op = m.get("outcomePrices", [])
                mid = op[0] if isinstance(op, list) and op else str(op)
                bid = m.get("bestBid", "-")
                ask = m.get("bestAsk", "-")
                spr = m.get("spread", "-")
                liq = round(float(m.get("liquidityNum", m.get("liquidity", 0)) or 0), 0)
                lines.append(f"| {q} | {mid} | `{bid}` / `{ask}` | {spr} | ${liq:,.0f} |")
    except Exception as e:
        lines.append(f"- **Polymarket Error:** `{e}`")

    # 2. Kalshi KXNHLTOTAL filtered for Dec 2 (26DEC02) with *_dollars fields
    lines.append("\n## 2. Kalshi `KXNHLTOTAL` Tonight (`26DEC02`)")
    try:
        rk = requests.get(
            "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&series_ticker=KXNHLTOTAL&limit=200",
            headers=headers,
            timeout=15,
        )
        rk.raise_for_status()
        mkts = rk.json().get("markets", [])
        tonight = [m for m in mkts if "26DEC02" in str(m.get("ticker", ""))]
        lines.append(f"- **Total Open `KXNHLTOTAL`:** {len(mkts)} | **Tonight (`26DEC02`):** {len(tonight)}")
        if mkts:
            sample_keys = [k for k in mkts[0].keys() if any(w in k for w in ("bid", "ask", "price", "vol", "liq"))]
            lines.append(f"- **Kalshi Price/Vol Keys:** `{sample_keys}`")
        if tonight:
            lines.append("\n| Ticker | Title | Yes Bid / Ask | Vol |")
            lines.append("|:---|:---|:---:|---:|")
            for m in tonight:
                yb = m.get("yes_bid_dollars", m.get("yes_bid", "-"))
                ya = m.get("yes_ask_dollars", m.get("yes_ask", "-"))
                vol = m.get("volume_fp", m.get("volume", "-"))
                lines.append(f"| `{m.get('ticker')}` | {m.get('title')} | `{yb}` / `{ya}` | {vol} |")
    except Exception as e:
        lines.append(f"- **Kalshi Error:** `{e}`")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(probe_tonight_books())
