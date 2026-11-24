# skaters.py
import os
from io import StringIO
import numpy as np
import pandas as pd
import requests
from scipy.optimize import minimize_scalar
import config
from goalies import normalize_goalie_name
from teams import normalize_team

SKATER_SOURCE_PATH = os.path.join(config.DATA_DIR, "skater_source.txt")
SEASON_YEARS = ["2023", "2024", "2025", "2026"]
SKATER_TRANSFER_WEIGHT = 0.50
DEFINITE_OUT_STATUSES = {"out", "injured reserve", "suspension"}


def _parse_mp_skaters_csv(csv_text):
    df = pd.read_csv(StringIO(csv_text))
    if "situation" in df.columns:
        df = df[df["situation"].astype(str).str.lower() == "all"].copy()

    id_col = next((c for c in df.columns if c.lower() == "playerid"), None)
    df["pid"] = pd.to_numeric(df[id_col], errors="coerce") if id_col else np.nan
    df["team_norm"] = df["team"].apply(normalize_team)
    df["name_norm"] = df["name"].apply(normalize_goalie_name)
    df["icetime_mins"] = pd.to_numeric(df["icetime"], errors="coerce").fillna(0.0) / 60.0
    df["gp"] = pd.to_numeric(df["games_played"], errors="coerce").fillna(1.0).clip(lower=1.0)

    on_tot = (
        pd.to_numeric(df["OnIce_F_xGoals"], errors="coerce").fillna(0.0)
        + pd.to_numeric(df["OnIce_A_xGoals"], errors="coerce").fillna(0.0)
    )
    off_tot = (
        pd.to_numeric(df["OffIce_F_xGoals"], errors="coerce").fillna(0.0)
        + pd.to_numeric(df["OffIce_A_xGoals"], errors="coerce").fillna(0.0)
    )

    on_hrs = (df["icetime_mins"] / 60.0).clip(lower=0.1)
    off_hrs = ((df["gp"] * 60.0 - df["icetime_mins"]) / 60.0).clip(lower=0.5)
    df["on_off_xg60"] = (on_tot / on_hrs) - (off_tot / off_hrs)
    df["toi_per_game_hrs"] = (df["icetime_mins"] / df["gp"]) / 60.0

    keep = ["pid", "name", "name_norm", "team_norm", "gp", "icetime_mins", "on_off_xg60", "toi_per_game_hrs"]
    return df[df["icetime_mins"] >= 60.0][keep].reset_index(drop=True)


def _fetch_mp_skaters_season(year):
    os.makedirs(config.DATA_DIR, exist_ok=True)
    cache_file = os.path.join(config.DATA_DIR, f"skaters_season_{year}.csv")
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,application/csv"}
    urls = [
        f"https://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/skaters.csv",
        f"http://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/skaters.csv",
    ]
    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=25)
            if resp.status_code != 200 or len(resp.text) < 500:
                continue
            parsed = _parse_mp_skaters_csv(resp.text)
            if not parsed.empty:
                parsed.to_csv(cache_file, index=False)
                return parsed, True
        except Exception:
            continue

    if os.path.exists(cache_file):
        try:
            cached = pd.read_csv(cache_file)
            if not cached.empty:
                cached["name_norm"] = cached["name_norm"].apply(normalize_goalie_name)
                return cached, False
        except Exception:
            pass
    return None, False


def _derive_skater_eb_k(sk_dict):
    pairs = []
    hist_years = ["2023", "2024", "2025"]
    for i in range(len(hist_years) - 1):
        p_df = sk_dict.get(hist_years[i])
        n_df = sk_dict.get(hist_years[i + 1])
        if p_df is None or n_df is None or p_df.empty or n_df.empty:
            continue
        m = n_df.merge(p_df, on="pid", suffixes=("_n", "_p")).dropna(subset=["pid"])
        m = m[(m["icetime_mins_p"] >= 200.0) & (m["icetime_mins_n"] >= 200.0)]
        for _, r in m.iterrows():
            pairs.append((
                float(r["icetime_mins_p"]),
                float(r["on_off_xg60_p"]),
                float(r["icetime_mins_n"]),
                float(r["on_off_xg60_n"]),
            ))

    if len(pairs) < 50:
        return 245.0

    mp = np.array([x[0] for x in pairs])
    rp = np.array([x[1] for x in pairs])
    mn = np.array([x[2] for x in pairs])
    rn = np.array([x[3] for x in pairs])

    def loss(k):
        pred = rp * (mp / (mp + k))
        return float(np.sum(mn * ((rn - pred) ** 2)))

    res = minimize_scalar(loss, bounds=(100.0, 15000.0), method="bounded")
    return round(float(res.x), 1) if res.success else 245.0


def fetch_and_build_skater_data():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    sk_dict = {}
    live_flags = {}

    for yr in SEASON_YEARS:
        df_yr, is_live = _fetch_mp_skaters_season(yr)
        if df_yr is not None and not df_yr.empty:
            sk_dict[yr] = df_yr
            live_flags[yr] = is_live

    k_skater = _derive_skater_eb_k(sk_dict)

    # Sequential Bayesian update from 2025 -> 2026
    prior_by_pid = {}
    if "2025" in sk_dict:
        for _, r in sk_dict["2025"].iterrows():
            if pd.notna(r["pid"]):
                m = float(r["icetime_mins"])
                prior_by_pid[int(r["pid"])] = float(r["on_off_xg60"]) * (m / (m + k_skater))

    skater_map = {}
    df_2026 = sk_dict.get("2026")
    if df_2026 is not None and not df_2026.empty:
        for _, r in df_2026.iterrows():
            m = float(r["icetime_mins"])
            prior = prior_by_pid.get(int(r["pid"]), 0.0) if pd.notna(r["pid"]) else 0.0
            blended60 = ((m * float(r["on_off_xg60"])) + (k_skater * prior)) / (m + k_skater)
            imp_game = blended60 * float(r["toi_per_game_hrs"])
            skater_map[(r["team_norm"], r["name_norm"])] = {
                "name": str(r["name"]),
                "gp": float(r["gp"]),
                "imp": float(imp_game),
            }

    injuries_by_team = {}
    total_listed = 0
    inj_ok = False
    try:
        resp = requests.get(
            "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=12,
        )
        if resp.status_code == 200:
            inj_ok = True
            for team_obj in resp.json().get("injuries", []):
                tnorm = normalize_team(team_obj.get("displayName", ""))
                for item in team_obj.get("injuries", []):
                    total_listed += 1
                    st = str(item.get("status", "")).strip().lower()
                    if st in DEFINITE_OUT_STATUSES:
                        pname = item.get("athlete", {}).get("displayName", "")
                        if pname:
                            injuries_by_team.setdefault(tnorm, []).append(
                                (pname, normalize_goalie_name(pname), item.get("status", ""))
                            )
    except Exception:
        pass

    live_26 = live_flags.get("2026", False)
    if inj_ok and skater_map:
        prefix = "🟢 Skaters & ESPN Injuries" if live_26 else "🟡 Cached Skaters & Live ESPN Injuries"
        msg = f"{prefix} ({total_listed} listed, K={round(k_skater)}m)"
    elif skater_map:
        msg = f"🟡 Skaters Only (ESPN Injuries Unavailable, K={round(k_skater)}m)"
    else:
        msg = "🟡 Skater Layer Unavailable (Adj=0.00)"

    try:
        with open(SKATER_SOURCE_PATH, "w", encoding="utf-8") as f:
            f.write(msg)
    except Exception:
        pass

    return skater_map, injuries_by_team


def get_game_skater_delta(away, home, skater_map, team_gp_map, injuries_by_team, transfer_weight=SKATER_TRANSFER_WEIGHT):
    if not skater_map or not injuries_by_team:
        return 0.0, ""

    total_raw_delta = 0.0
    notes = []

    for team in (away, home):
        t_gp_hist = float(team_gp_map.get(team, 0))
        for _, pnorm, _ in injuries_by_team.get(team, []):
            info = skater_map.get((team, pnorm))
            if not info or info["gp"] < 3:
                continue
            tgp = max(info["gp"], t_gp_hist)
            missed = max(0.0, tgp - info["gp"])
            unpriced = (info["gp"] / tgp) * (0.5 ** (missed / 15.0))
            raw_adj = -info["imp"] * unpriced
            total_raw_delta += raw_adj
            weighted_adj = raw_adj * transfer_weight
            if abs(weighted_adj) >= 0.04:
                last_name = info["name"].split()[-1]
                notes.append(f"{team}:{last_name}({weighted_adj:+.2f})")

    return round(total_raw_delta * transfer_weight, 3), ", ".join(notes)
