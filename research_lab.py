# research_lab.py
import os
import json
import requests
import config


def probe_prediction_markets():
    lines = ["# Prediction Markets NHL Probe (Polymarket & Kalshi)", ""]
    headers = {"User-Agent": "Mozilla/5.0"}

    # 1. Polymarket Gamma API (NHL events & total markets)
    lines.append("## 1. Polymarket Active NHL Events")
    try:
        r = requests.get(
            "https://gamma-api.polymarket.com/events?closed=false&limit=100&tag_slug=nhl",
            headers=headers,
            timeout=15,
        )
        r.raise_for_status()
        events = r.json()
        lines.append(f"- **Events Found:** {len(events)}")
        shown = 0
        for ev in events:
            title = ev.get("title", "")
            mkts = ev.get("markets", [])
            tot_mkts = [m for m in mkts if any(k in str(m.get("question", "")).lower() for k in ("o/u", "total", "over", "5.5", "6.5"))]
            if tot_mkts or any(t in title.upper() for t in ("TBL", "MTL", "PIT", "STL", "WPG", "UTA", "LIGHTNING", "CANADIENS", "PENGUINS", "BLUES", "JETS", "MAMMOTH")):
                lines.append(f"  - **{title}** ({len(mkts)} markets, {len(tot_mkts)} total-like)")
                for m in tot_mkts[:4]:
                    q = m.get("question", "")
                    op = m.get("outcomePrices", "")
                    liq = m.get("liquidity", "")
                    lines.append(f"    - `{q}` | prices=`{op}` | liq=`{liq}`")
                shown += 1
            if shown >= 8:
                break
    except Exception as e:
        lines.append(f"- **Polymarket Error:** `{e}`")

    # 2. Kalshi Public API (NHL / Hockey open markets)
    lines.append("\n## 2. Kalshi Public API NHL Markets")
    try:
        found = []
        for s_ticker in ("KXNHLGAME", "KXNHLTOTAL", "NHL"):
            rk = requests.get(
                f"https://api.elections.kalshi.com/trade-api/v2/markets?status=open&series_ticker={s_ticker}&limit=50",
                headers=headers,
                timeout=12,
            )
            if rk.status_code == 200:
                mk = rk.json().get("markets", [])
                if mk:
                    found.extend(mk)
                    lines.append(f"- **Series `{s_ticker}`:** {len(mk)} open markets")
                    for m in mk[:5]:
                        lines.append(
                            f"  - `{m.get('ticker')}` | {m.get('title')} | yes_bid=`{m.get('yes_bid')}` yes_ask=`{m.get('yes_ask')}` vol=`{m.get('volume')}`"
                        )
        if not found:
            re_resp = requests.get(
                "https://api.elections.kalshi.com/trade-api/v2/events?status=open&limit=200",
                headers=headers,
                timeout=15,
            )
            if re_resp.status_code == 200:
                evs = [e for e in re_resp.json().get("events", []) if "nhl" in str(e.get("title", "")).lower() or "nhl" in str(e.get("series_ticker", "")).lower()]
                lines.append(f"- **Open Events matching 'NHL':** {len(evs)}")
                for e in evs[:10]:
                    lines.append(f"  - `{e.get('series_ticker')}` | `{e.get('event_ticker')}` | {e.get('title')}")
    except Exception as e:
        lines.append(f"- **Kalshi Error:** `{e}`")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(probe_prediction_markets())
