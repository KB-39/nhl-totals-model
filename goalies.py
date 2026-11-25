# goalies.py
import json
import os
import re
import unicodedata
from io import StringIO
import numpy as np
import pandas as pd
import requests
from scipy.optimize import minimize_scalar
import config

GOALIES_CACHE = os.path.join(config.DATA_DIR, "live_goalies.csv")
SOURCE_STATUS_PATH = os.path.join(config.DATA_DIR, "goalie_source.txt")
GOALIE_K_PATH = os.path.join(config.DATA_DIR, "goalie_k.json")
GOALIE_MISSES_PATH = os.path.join(config.DATA_DIR, "goalie_misses.csv")
SEASON_YEARS = ["2022", "2023", "2024", "2025", "2026"]

# Common first-name variants between Daily Faceoff / ESPN and MoneyPuck
FIRST_NAME_ALIASES = {
    "alex": "alexander",
    "alexander": "alex",
    "dan": "daniel",
    "daniel": "dan",
    "sam": "samuel",
    "samuel": "sam",
    "matt": "matthew",
    "matthew": "matt",
    "mike": "michael",
    "michael": "mike",
    "cam": "cameron",
    "cameron": "cam",
    "phil": "phillip",
    "phillip": "phil",
    "jon": "jonathan",
    "jonathan": "jon",
    "joe": "joseph",
    "joseph": "joe",
    "chris": "christopher",
    "christopher": "chris",
    "nik": "nikita",
    "nikita": "nik",
}


def normalize_goalie_name(name):
    if not name:
        return ""
    s = unicodedata.normalize("NFKD", str(name))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().strip()
    s = s.replace("'", "").replace(".", "")
    s = re.sub(r"\s+", " ", s)
    return s


def candidate_names(name):
    norm = normalize_goalie_name(name)
    if not norm:
        return []
    candidates = [norm]
    parts = norm.split(" ", 1)
    if len(parts) == 2:
        first, rest = parts
        if first in FIRST_NAME_ALIASES:
            candidates.append(f"{FIRST_NAME_ALIASES[first]} {rest}")
        if "-" in first:
            candidates.append(f"{first.replace('-', ' ')} {rest}")
    return candidates


_candidate_names = candidate_names


def _parse_mp_goalies_csv(csv_text):
    df = pd.read_csv(StringIO(csv_text))
    df.columns = [str(c).strip().lower() for c in df.columns]

    if "situation" in df.columns:
        df = df[df["situation"].astype(str).str.lower() == "all"].copy()

    toi_col = next((c for c in df.columns if c in ["icetime", "timeonice"]), None)
    name_col = next((c for c in df.columns if c in ["name", "player", "goalie"]), None)
    if not toi_col or not name_col:
        return None

    gsax_col = next((c for c in df.columns if ("saved" in c and "expected" in c) or "gsax" in c), None)
    xg_col = next((c for c in df.columns if c in ["flurryadjustedxgoals", "xgoals", "xgoalsagainst"]), None)
    g_col = next((c for c in df.columns if c in ["goals", "goalsagainst"]), None)

    if gsax_col:
        df["raw_gsax"] = pd.to_numeric(df[gsax_col], errors="coerce").fillna(0.0)
    elif xg_col and g_col:
        df["raw_gsax"] = (
            pd.to_numeric(df[xg_col], errors="coerce").fillna(0.0)
            - pd.to_numeric(df[g_col], errors="coerce").fillna(0.0)
        )
    else:
        return None

    df["icetime_mins"] = pd.to_numeric(df[toi_col], errors="coerce").fillna(0.0) / 60.0
    df["name_clean"] = df[name_col].apply(normalize_goalie_name)
    df = df[df["icetime_mins"] >= 10.0].copy()
    return df[["name_clean", "icetime_mins", "raw_gsax"]].reset_index(drop=True)


def _fetch_mp_season(year):
    os.makedirs(config.DATA_DIR, exist_ok=True)
    cache_file = os.path.join(config.DATA_DIR, f"goalies_season_{year}.csv")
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
            parsed = _parse_mp_goalies_csv(resp.text)
            if parsed is not None and not parsed.empty:
                parsed.to_csv(cache_file, index=False)
                return parsed, True
        except Exception:
            continue

    if os.path.exists(cache_file):
        try:
            cached = pd.read_csv(cache_file)
            if not cached.empty:
                cached["name_clean"] = cached["name_clean"].apply(normalize_goalie_name)
                return cached, False
        except Exception:
            pass
    return None, False


def _derive_empirical_bayes_k(season_dfs):
    pairs = []
    hist_years = ["2022", "2023", "2024", "2025"]
    for idx in range(len(hist_years) - 1):
        y_prev, y_next = hist_years[idx], hist_years[idx + 1]
        df_p = season_dfs.get(y_prev)
        df_n = season_dfs.get(y_next)
        if df_p is None or df_n is None or df_p.empty or df_n.empty:
            continue

        p_sub = df_p[df_p["icetime_mins"] >= 180.0].copy()
        n_sub = df_n[df_n["icetime_mins"] >= 180.0].copy()
        merged = n_sub.merge(p_sub, on="name_clean", suffixes=("_next", "_prev"))
        for _, r in merged.iterrows():
            m_prev = float(r["icetime_mins_prev"])
            m_next = float(r["icetime_mins_next"])
            r_next = float(r["raw_gsax_next"]) / (m_next / 60.0)
            pairs.append((m_prev, float(r["raw_gsax_prev"]), m_next, r_next))

    if len(pairs) < 15:
        return None

    m_prev_arr = np.array([p[0] for p in pairs])
    gsax_prev_arr = np.array([p[1] for p in pairs])
    m_next_arr = np.array([p[2] for p in pairs])
    r_next_arr = np.array([p[3] for p in pairs])

    def loss(k_mins):
        pred = gsax_prev_arr / ((m_prev_arr / 60.0) + (k_mins / 60.0))
        return float(np.sum(m_next_arr * ((r_next_arr - pred) ** 2)))

    res = minimize_scalar(loss, bounds=(300.0, 12000.0), method="bounded")
    return round(float(res.x), 1) if res.success else None


def _load_or_save_pinned_k(derived_k):
    if derived_k is not None:
        try:
            with open(GOALIE_K_PATH, "w", encoding="utf-8") as f:
                json.dump({"k_mins": derived_k, "updated_at_utc": config.get_utc_timestamp()}, f)
        except Exception:
            pass
        return derived_k, f"EB K={round(derived_k)}m"

    if os.path.exists(GOALIE_K_PATH):
        try:
            with open(GOALIE_K_PATH, "r", encoding="utf-8") as f:
                pinned = float(json.load(f)["k_mins"])
            return pinned, f"pinned K={round(pinned)}m"
        except Exception:
            pass
    return None, None


def fetch_and_build_goalie_ratings():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    season_dfs = {}
    live_flags = {}

    for yr in SEASON_YEARS:
        df_yr, is_live = _fetch_mp_season(yr)
        if df_yr is not None and not df_yr.empty:
            season_dfs[yr] = df_yr
            live_flags[yr] = is_live

    if not season_dfs:
        try:
            with open(SOURCE_STATUS_PATH, "w", encoding="utf-8") as f:
                f.write("🔴 MoneyPuck Goalies Unavailable (Using 0.00 League Average)")
        except Exception:
            pass
        return {}

    derived_k = _derive_empirical_bayes_k(season_dfs)
    k_mins, k_label = _load_or_save_pinned_k(derived_k)
    if k_mins is None:
        try:
            with open(SOURCE_STATUS_PATH, "w", encoding="utf-8") as f:
                f.write("🔴 Goalies K-Derivation Failed & No Pinned K (Using 0.00)")
        except Exception:
            pass
        return {}

    ratings = {}
    for yr in sorted(season_dfs.keys()):
        df_yr = season_dfs[yr]
        for _, r in df_yr.iterrows():
            name = r["name_clean"]
            mins = float(r["icetime_mins"])
            raw_rate = float(r["raw_gsax"]) / (mins / 60.0)
            prior_rate = ratings.get(name, 0.0)
            updated = ((mins * raw_rate) + (k_mins * prior_rate)) / (mins + k_mins)
            ratings[name] = round(float(updated), 4)

    df_2026 = season_dfs.get("2026")
    if df_2026 is not None and not df_2026.empty:
        df_2026[["name_clean", "icetime_mins", "raw_gsax"]].to_csv(GOALIES_CACHE, index=False)
        live_26 = live_flags.get("2026", False)
        prefix = "🟢 Live MoneyPuck Synced" if live_26 else "🟡 Cached MoneyPuck Used"
        synced_msg = f"{prefix} ({len(df_2026)} goalies, {k_label})"
    else:
        synced_msg = f"🟡 Historical MoneyPuck Only ({len(ratings)} goalies, {k_label})"

    try:
        with open(SOURCE_STATUS_PATH, "w", encoding="utf-8") as f:
            f.write(synced_msg)
    except Exception:
        pass

    return ratings


def is_goalie_matched(goalie_name, ratings):
    if not ratings or not goalie_name:
        return False
    return any(cand in ratings for cand in candidate_names(goalie_name))


def lookup_goalie_gsax(goalie_name, ratings):
    if not ratings or not goalie_name:
        return 0.0
    for cand in candidate_names(goalie_name):
        if cand in ratings:
            return float(ratings[cand])
    return 0.0


def write_goalie_misses(misses):
    os.makedirs(config.DATA_DIR, exist_ok=True)
    cols = ["game_date", "team", "dfo_name", "status", "reason"]
    df = pd.DataFrame(misses, columns=cols).drop_duplicates() if misses else pd.DataFrame(columns=cols)
    df.to_csv(GOALIE_MISSES_PATH, index=False)
    if not df.empty and os.path.exists(SOURCE_STATUS_PATH):
        try:
            with open(SOURCE_STATUS_PATH, "r", encoding="utf-8") as f:
                cur = f.read().strip()
            if "unmatched" not in cur:
                with open(SOURCE_STATUS_PATH, "w", encoding="utf-8") as f:
                    f.write(f"{cur} [{len(df)} unmatched]")
        except Exception:
            pass


def get_goalie_delta(away_str, home_str, ratings):
    """
    Only applies GSAx rating if netminder is CONFIRMED or PROJECTED and non-UNKNOWN.
    """
    def parse_name_and_status(s):
        if not s or "(" not in s:
            return "", "UNKNOWN"
        parts = s.split("(")
        name = parts[0].strip()
        status = parts[1].replace(")", "").strip().upper()
        return name, status

    a_name, a_status = parse_name_and_status(away_str)
    h_name, h_status = parse_name_and_status(home_str)

    a_valid = a_status in ("CONFIRMED", "PROJECTED") and a_name.upper() != "UNKNOWN"
    h_valid = h_status in ("CONFIRMED", "PROJECTED") and h_name.upper() != "UNKNOWN"

    a_gsax = lookup_goalie_gsax(a_name, ratings) if a_valid else 0.0
    h_gsax = lookup_goalie_gsax(h_name, ratings) if h_valid else 0.0

    net_delta = round(a_gsax + h_gsax, 3)
    return a_gsax, h_gsax, net_delta
