# skaters.py
import os
from io import StringIO
import numpy as np
import pandas as pd
import requests
import config
from goalies import candidate_names, normalize_goalie_name
from teams import normalize_team

SKATER_SOURCE_PATH = os.path.join(config.DATA_DIR, "skater_source.txt")
SKATER_MISSES_PATH = os.path.join(config.DATA_DIR, "skater_misses.csv")
SEASON_YEARS = ["2025", "2026"]

# Backtested Star-Only specification (333-game 2026 RMSE 2.3175 -> 2.2987; recent 110g 2.5196 -> 2.4988)
STAR_STABILIZATION_MINS = 1500.0
MIN_STAR_TOI_PG = 17.5
SKATER_TRANSFER_WEIGHT = 1.00
DEFINITE_OUT_STATUSES = {"out", "injured reserve", "suspension"}
REQUIRED_SKATER_COLS = [
    "name", "team", "icetime", "games_played",
    "OnIce_F_xGoals", "OnIce_A_xGoals", "OffIce_F_xGoals", "OffIce_A_xGoals"
]


def _normalize_pos_group(pos_val):
    if isinstance(pos_val, dict):
        p = str(pos_val.get("abbreviation") or pos_val.get("name") or "").strip().upper()
    else:
        p = str(pos_val or "").strip().upper()
    if p in ("D", "DEFENSE", "DEFENSEMAN", "LD", "RD"):
        return "D"
    if p in ("F", "C", "L", "R", "LW", "RW", "CENTER", "LEFT WING", "RIGHT WING", "FORWARD"):
        return "F"
    return ""


def _parse_mp_skaters_csv(csv_text):
    df = pd.read_csv(StringIO(csv_text))
    missing = [c for c in REQUIRED_SKATER_COLS if c not in df.columns]
    if missing:
        raise KeyError(f"Missing MoneyPuck skaters columns: {missing}")

    if "situation" in df.columns:
        df = df[df["situation"].astype(str).str.lower() == "all"].copy()

    id_col = next((c for c in df.columns if c.lower() == "playerid"), None)
    pos_col = next((c for c in df.columns if c.lower() == "position"), None)
    df["pid"] = pd.to_numeric(df[id_col], errors="coerce") if id_col else np.nan
    df["pos_group"] = df[pos_col].apply(_normalize_pos_group) if pos_col else ""
    df["team_norm"] = df["team"].apply(normalize_team)
    df["name_norm"] = df["name"].apply(normalize_goalie_name)
    df["icetime_mins"] = pd.to_numeric(df["icetime"], errors="coerce").fillna(0.0) / 60.0
    df["gp"] = pd.to_numeric(df["games_played"], errors="coerce").fillna(1.0).clip(lower=1.0)
    df["toi_pg"] = df["icetime_mins"] / df["gp"]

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
    df["toi_per_game_hrs"] = df["toi_pg"] / 60.0

    keep = [
        "pid", "name", "name_norm", "team_norm", "pos_group",
        "gp", "icetime_mins", "toi_pg", "on_off_xg60", "toi_per_game_hrs"
    ]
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
        except requests.RequestException:
            continue

        parsed = _parse_mp_skaters_csv(resp.text)
        if not parsed.empty:
            parsed.to_csv(cache_file, index=False)
            return parsed, True

    if os.path.exists(cache_file):
        try:
            cached = pd.read_csv(cache_file)
            if not cached.empty:
                cached["name_norm"] = cached["name_norm"].apply(normalize_goalie_name)
                if "pos_group" not in cached.columns:
                    cached["pos_group"] = ""
                else:
                    cached["pos_group"] = cached["pos_group"].fillna("").astype(str)
                if "toi_pg" not in cached.columns:
                    cached["toi_pg"] = cached["icetime_mins"] / cached["gp"].clip(lower=1.0)
                return cached, False
        except Exception:
            pass
    return None, False


def _pick_skater_entry(val, pos_group=""):
    if isinstance(val, dict):
        return val
    if not isinstance(val, list) or not val:
        return None
    if len(val) == 1:
        return val[0]
    if pos_group:
        pos_matches = [c for c in val if c.get("pos_group") == pos_group]
        if len(pos_matches) == 1:
            return pos_matches[0]
        if pos_matches:
            val = pos_matches
    return max(val, key=lambda c: (float(c.get("toi_pg", 0.0)), float(c.get("gp", 0.0))))


def fetch_and_build_skater_data():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    sk_dict = {}
    live_flags = {}

    try:
        for yr in SEASON_YEARS:
            df_yr, is_live = _fetch_mp_skaters_season(yr)
            if df_yr is not None and not df_yr.empty:
                sk_dict[yr] = df_yr
                live_flags[yr] = is_live
    except KeyError as ke:
        msg = f"🔴 Skaters Schema Error: {ke} (Adj=0.00)"
        try:
            with open(SKATER_SOURCE_PATH, "w", encoding="utf-8") as f:
                f.write(msg)
        except Exception:
            pass
        return {}, {}

    k_skater = STAR_STABILIZATION_MINS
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
            pid_val = int(r["pid"]) if pd.notna(r["pid"]) else None
            prior = prior_by_pid.get(pid_val, 0.0) if pid_val is not None else 0.0
            blended60 = ((m * float(r["on_off_xg60"])) + (k_skater * prior)) / (m + k_skater)
            imp_game = blended60 * float(r["toi_per_game_hrs"])
            entry = {
                "pid": pid_val,
                "name": str(r["name"]),
                "pos_group": str(r.get("pos_group", "") or ""),
                "gp": float(r["gp"]),
                "toi_pg": float(r["toi_pg"]),
                "imp": float(imp_game),
            }
            key = (r["team_norm"], r["name_norm"])
            existing = skater_map.setdefault(key, [])
            if pid_val is not None:
                existing[:] = [e for e in existing if e.get("pid") != pid_val]
            existing.append(entry)

    injuries_by_team = {}
    misses = []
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
                        athlete = item.get("athlete", {})
                        pname = athlete.get("displayName", "")
                        if pname:
                            pnorm = normalize_goalie_name(pname)
                            pos_group = _normalize_pos_group(athlete.get("position"))
                            injuries_by_team.setdefault(tnorm, []).append(
                                (pname, pnorm, item.get("status", ""), pos_group)
                            )
                            if skater_map:
                                matched = any((tnorm, c) in skater_map for c in candidate_names(pname))
                                if not matched:
                                    misses.append({
                                        "team": tnorm,
                                        "espn_name": pname,
                                        "status": item.get("status", ""),
                                        "reason": "not_in_2026_skaters"
                                    })
    except Exception:
        pass

    pd.DataFrame(misses, columns=["team", "espn_name", "status", "reason"]).drop_duplicates().to_csv(
        SKATER_MISSES_PATH, index=False
    )

    live_26 = live_flags.get("2026", False)
    if inj_ok and skater_map:
        prefix = "🟢 Star Skaters & ESPN" if live_26 else "🟡 Cached Skaters & Live ESPN"
        miss_tag = f" [{len(misses)} unmapped]" if misses else ""
        msg = f"{prefix} ({total_listed} listed, TOI>={MIN_STAR_TOI_PG}m, K={round(k_skater)}m){miss_tag}"
    elif skater_map:
        msg = f"🟡 Star Skaters Only (ESPN Unavailable, K={round(k_skater)}m)"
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
        for inj_item in injuries_by_team.get(team, []):
            raw_name = inj_item[0]
            pos_group = inj_item[3] if len(inj_item) >= 4 else ""
            info = None
            for cand in candidate_names(raw_name):
                info = _pick_skater_entry(skater_map.get((team, cand)), pos_group=pos_group)
                if info:
                    break
            if not info or info["gp"] < 3:
                continue
            if float(info.get("toi_pg", 20.0)) < MIN_STAR_TOI_PG:
                continue
            tgp = max(info["gp"], t_gp_hist)
            missed = max(0.0, tgp - info["gp"])
            unpriced = (info["gp"] / tgp) * (0.5 ** (missed / 15.0))
            raw_adj = -info["imp"] * unpriced
            total_raw_delta += raw_adj
            weighted_adj = raw_adj * transfer_weight
            if abs(weighted_adj) >= 0.03:
                last_name = info["name"].split()[-1]
                notes.append(f"{team}:{last_name}({weighted_adj:+.2f})")

    return round(total_raw_delta * transfer_weight, 3), ", ".join(notes)
