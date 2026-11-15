# goalies.py
import pandas as pd
import requests
from io import StringIO
import os
import config

GOALIES_CACHE = os.path.join(config.DATA_DIR, "live_goalies.csv")
SOURCE_STATUS_PATH = os.path.join(config.DATA_DIR, "goalie_source.txt")

STABILIZATION_MINS = 1500.0  # ~25 full games required for 50% weight on current season
MAX_GOALIE_GSAX = 0.45       # Realistic single-goalie GSAx/60 ceiling/floor

EMPIRICAL_GOALIE_BASELINES = {
    # Elite / Above-Average Starters
    "connor hellebuyck": 0.42,
    "igor shesterkin": 0.36,
    "thatcher demko": 0.32,
    "jeremy swayman": 0.30,
    "ilya sorokin": 0.29,
    "juuse saros": 0.28,
    "andrei vasilevskiy": 0.24,
    "jake oettinger": 0.22,
    "anthony stolarz": 0.22,
    "linus ullmark": 0.22,
    "sergei bobrovsky": 0.20,
    "frederik andersen": 0.20,
    "joseph woll": 0.18,
    "logan thompson": 0.18,
    "joey daccord": 0.18,
    "adin hill": 0.16,
    "pyotr kochetkov": 0.15,
    "ukko-pekka luukkonen": 0.15,
    "darcy kuemper": 0.14,
    "lukas dostal": 0.14,
    "jordan binnington": 0.12,
    "jacob markstrom": 0.12,
    "laurent brossoit": 0.12,
    "semyon varlamov": 0.12,
    "mackenzie blackwood": 0.10,
    "dustin wolf": 0.10,
    "kevin lankinen": 0.10,
    "charlie lindgren": 0.08,
    "cam talbot": 0.08,
    "connor ingram": 0.08,
    "jonathan quick": 0.08,
    "sam montembeault": 0.06,
    "stuart skinner": 0.05,
    "joel hofer": 0.05,
    "justus annunen": 0.05,
    "scott wedgewood": 0.05,
    "john gibson": 0.05,
    "yaroslav askarov": 0.05,
    "alex lyon": 0.04,
    "jesper wallstedt": 0.04,
    "marc-andre fleury": 0.04,
    "karel vejmelka": 0.02,
    "jake allen": 0.02,
    "jakub dobes": 0.02,
    "casey desmith": 0.02,

    # Average / Volatile / Backup Tier
    "devon levi": -0.02,
    "anton forsberg": -0.04,
    "calvin pickard": -0.05,
    "samuel ersson": -0.05,
    "tristan jarry": -0.05,
    "devin cooley": -0.05,
    "spencer knight": -0.08,
    "akira schmid": -0.08,
    "dennis hildeby": -0.08,
    "vitek vanecek": -0.08,
    "alex nedeljkovic": -0.10,
    "dylan garand": -0.10,
    "james reimer": -0.10,
    "leevi merilainen": -0.12,
    "petr mrazek": -0.12,
    "daniil tarasov": -0.12,
    "joonas korpisalo": -0.12,
    "dan vladar": -0.15,
    "arturs silovs": -0.15,
    "ivan fedotov": -0.15,
    "ville husso": -0.15,
    "kaapo kahkonen": -0.15,
    "phillip grubauer": -0.18,
    "elvis merzlikins": -0.20,
    "cayden primeau": -0.25,
    "arvid soderblom": -0.32,
}


def _fetch_mp_season(year):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,application/csv"}
    urls = [
        f"https://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/goalies.csv",
        f"http://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/goalies.csv",
    ]
    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=25)
            if resp.status_code != 200 or len(resp.text) < 500:
                continue

            df = pd.read_csv(StringIO(resp.text))
            df.columns = [str(c).strip().lower() for c in df.columns]

            if "situation" in df.columns:
                df = df[df["situation"].astype(str).str.lower() == "all"].copy()

            toi_col = next((c for c in df.columns if c in ["icetime", "timeonice"]), None)
            name_col = next((c for c in df.columns if c in ["name", "player", "goalie"]), None)
            if not toi_col or not name_col:
                continue

            gsax_col = next((c for c in df.columns if ("saved" in c and "expected" in c) or "gsax" in c), None)
            xg_col = next((c for c in df.columns if c in ["flurryadjustedxgoals", "xgoals", "xgoalsagainst"]), None)
            g_col = next((c for c in df.columns if c in ["goals", "goalsagainst"]), None)

            if gsax_col:
                df["raw_gsax"] = pd.to_numeric(df[gsax_col], errors="coerce").fillna(0)
            elif xg_col and g_col:
                df["raw_gsax"] = (
                    pd.to_numeric(df[xg_col], errors="coerce").fillna(0)
                    - pd.to_numeric(df[g_col], errors="coerce").fillna(0)
                )
            else:
                continue

            df["icetime_mins"] = pd.to_numeric(df[toi_col], errors="coerce").fillna(0) / 60.0
            df["name_clean"] = df[name_col].astype(str).str.strip().str.lower()
            return df[df["icetime_mins"] >= 60.0].copy()
        except Exception:
            continue
    return None


def fetch_and_build_goalie_ratings():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    priors = dict(EMPIRICAL_GOALIE_BASELINES)

    # 1. Pull 2025 full-season stats as the Bayesian prior (shrunk toward 0 for small samples)
    df_2025 = _fetch_mp_season("2025")
    if df_2025 is not None and not df_2025.empty:
        for _, r in df_2025.iterrows():
            mins = float(r["icetime_mins"])
            raw_rate = float(r["raw_gsax"]) / (mins / 60.0)
            shrunk = raw_rate * (mins / (mins + 1000.0))
            priors[r["name_clean"]] = max(-MAX_GOALIE_GSAX, min(MAX_GOALIE_GSAX, round(shrunk, 3)))

    ratings = dict(priors)
    synced_msg = "🟡 Empirical Baseline Seed (MoneyPuck live sync unavailable)"

    # 2. Pull 2026 live stats and Bayesian-blend with the 2025/empirical prior
    df_2026 = _fetch_mp_season("2026")
    if df_2026 is not None and not df_2026.empty:
        live_count = 0
        for _, r in df_2026.iterrows():
            name = r["name_clean"]
            mins = float(r["icetime_mins"])
            raw_rate = float(r["raw_gsax"]) / (mins / 60.0)
            prior_rate = priors.get(name, 0.00)

            blended = ((mins * raw_rate) + (STABILIZATION_MINS * prior_rate)) / (mins + STABILIZATION_MINS)
            ratings[name] = max(-MAX_GOALIE_GSAX, min(MAX_GOALIE_GSAX, round(blended, 3)))
            live_count += 1

        if live_count > 0:
            df_2026[["name_clean", "icetime_mins", "raw_gsax"]].to_csv(GOALIES_CACHE, index=False)
            synced_msg = f"🟢 Live MoneyPuck Synced ({live_count} goalies, Bayesian 2025+2026 blend)"

    try:
        with open(SOURCE_STATUS_PATH, "w", encoding="utf-8") as f:
            f.write(synced_msg)
    except Exception:
        pass

    return ratings


def get_goalie_delta(away_str, home_str, ratings):
    """
    Only applies GSAx rating if netminder is CONFIRMED or PROJECTED.
    UNKNOWN netminders strictly receive 0.00 (League Average).
    """
    def parse_name_and_status(s):
        if not s or "(" not in s:
            return "", "UNKNOWN"
        parts = s.split("(")
        name = parts[0].strip().lower()
        status = parts[1].replace(")", "").strip().upper()
        return name, status

    a_name, a_status = parse_name_and_status(away_str)
    h_name, h_status = parse_name_and_status(home_str)

    a_gsax = ratings.get(a_name, 0.00) if a_status in ["CONFIRMED", "PROJECTED"] else 0.00
    h_gsax = ratings.get(h_name, 0.00) if h_status in ["CONFIRMED", "PROJECTED"] else 0.00

    net_delta = round(a_gsax + h_gsax, 3)
    return a_gsax, h_gsax, net_delta
