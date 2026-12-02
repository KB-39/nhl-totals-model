# research_lab.py
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import StringIO
import numpy as np
import pandas as pd
import requests
import config
from teams import normalize_team


def _fetch_mp_skaters(year):
    url = f"https://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/skaters.csv"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
    r.raise_for_status()
    df = pd.read_csv(StringIO(r.text))
    df = df[df["situation"] == "all"].copy()
    id_col = next((c for c in df.columns if c.lower() == "playerid"), None)
    df["pid"] = pd.to_numeric(df[id_col], errors="coerce") if id_col else np.nan
    df["icetime_mins"] = pd.to_numeric(df["icetime"], errors="coerce").fillna(0.0) / 60.0
    df["gp"] = pd.to_numeric(df["games_played"], errors="coerce").fillna(1.0).clip(lower=1.0)
    df["toi_pg"] = df["icetime_mins"] / df["gp"]

    on_tot = pd.to_numeric(df["OnIce_F_xGoals"], errors="coerce").fillna(0.0) + pd.to_numeric(df["OnIce_A_xGoals"], errors="coerce").fillna(0.0)
    off_tot = pd.to_numeric(df["OffIce_F_xGoals"], errors="coerce").fillna(0.0) + pd.to_numeric(df["OffIce_A_xGoals"], errors="coerce").fillna(0.0)
    on_hrs = (df["icetime_mins"] / 60.0).clip(lower=0.1)
    off_hrs = ((df["gp"] * 60.0 - df["icetime_mins"]) / 60.0).clip(lower=0.5)
    df["on_off_xg60"] = (on_tot / on_hrs) - (off_tot / off_hrs)
    df["toi_pg_hrs"] = df["toi_pg"] / 60.0
    return df[df["icetime_mins"] >= 60.0].copy()


def _fetch_boxscore_rosters(gid):
    url = f"https://api-web.nhle.com/v1/gamecenter/{int(gid)}/boxscore"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return int(gid), None
        pb = r.json().get("playerByGameStats", {})
        out = {}
        for side in ("awayTeam", "homeTeam"):
            td = pb.get(side, {})
            pids = set()
            for grp in ("forwards", "defense"):
                for p in td.get(grp, []):
                    pid = p.get("playerId")
                    if pid is not None:
                        pids.add(int(pid))
            out[side] = pids
        return int(gid), out
    except Exception:
        return int(gid), None


def run_star_skater_test():
    s25 = _fetch_mp_skaters("2025").dropna(subset=["pid"]).drop_duplicates("pid")

    # Build 3 candidate strictly pre-2026 impact maps (zero 2026 lookahead)
    def make_map(k_mins, min_toi_pg, min_abs_imp):
        mp = {}
        for _, r in s25.iterrows():
            if float(r["toi_pg"]) < min_toi_pg:
                continue
            m = float(r["icetime_mins"])
            val = float(r["on_off_xg60"]) * (m / (m + k_mins)) * float(r["toi_pg_hrs"])
            if abs(val) >= min_abs_imp:
                mp[int(r["pid"])] = val
        return mp

    maps = {
        "All (K=245, raw)": make_map(245.0, 0.0, 0.0),
        "Stars (TOI>=17.5, K=1500)": make_map(1500.0, 17.5, 0.0),
        "Elite Only (TOI>=18.5, K=1500, |imp|>=0.08)": make_map(1500.0, 18.5, 0.08),
    }

    hold = pd.read_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"))
    h26 = hold[hold["season"] == 2026].sort_values("game_date").copy()
    gids = h26["gameId"].astype(int).tolist()

    box_map = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        for gid, res in [f.result() for f in as_completed([ex.submit(_fetch_boxscore_rosters, g) for g in gids])]:
            if res:
                box_map[gid] = res

    team_history = defaultdict(list)
    rows = []
    for _, g in h26.iterrows():
        gid = int(g["gameId"])
        rosters = box_map.get(gid)
        if not rosters:
            continue
        away, home = g["away_team"], g["home_team"]
        ad, hd = rosters["awayTeam"], rosters["homeTeam"]
        ah, hh = team_history[away], team_history[home]
        if len(ah) >= 6 and len(hh) >= 6:
            rec = {"game_date": str(g["game_date"])[:10], "y": float(g["sportsbook_total_goals"]), "base": float(g["model_pred"])}
            for lbl, imp_map in maps.items():
                def calc_d(hist_list, dressed_set):
                    recent = hist_list[-10:]
                    counts, last_ago = defaultdict(int), {}
                    for ago, pset in enumerate(reversed(recent), start=1):
                        for pid in pset:
                            counts[pid] += 1
                            if pid not in last_ago:
                                last_ago[pid] = ago - 1
                    d = 0.0
                    for pid, cnt in counts.items():
                        if cnt >= 4 and pid not in dressed_set:
                            d -= imp_map.get(pid, 0.0) * (0.5 ** (last_ago[pid] / 15.0))
                    return d
                rec[lbl] = calc_d(ah, ad) + calc_d(hh, hd)
            rows.append(rec)
        team_history[away].append(ad)
        team_history[home].append(hd)

    edf = pd.DataFrame(rows)
    lines = ["# Star-Only vs. All-Skaters Backtest (2026 NHL Boxscores)", "", f"- **Games Evaluated:** {len(edf)}", ""]
    lines += ["## 1. Full 2026 Season Sample", "| Spec | Avg |Delta| | Slope ± SE | RMSE (w=0.00) | RMSE (w=0.50) | RMSE (w=1.00) |", "|:---|---:|:---:|---:|---:|---:|"]

    y = edf["y"].values
    b = edf["base"].values
    r0 = float(np.sqrt(np.mean((y - b) ** 2)))
    for lbl in maps.keys():
        x = edf[lbl].values
        resid = y - b
        xm = np.column_stack([np.ones(len(x)), x])
        coef, _, _, _ = np.linalg.lstsq(xm, resid, rcond=None)
        s2 = float(np.sum((resid - xm @ coef) ** 2)) / max(1, len(edf) - 2)
        cov = s2 * np.linalg.pinv(xm.T @ xm)
        se = float(np.sqrt(max(0.0, cov[1, 1])))
        r05 = float(np.sqrt(np.mean((y - (b + 0.50 * x)) ** 2)))
        r10 = float(np.sqrt(np.mean((y - (b + 1.00 * x)) ** 2)))
        lines.append(f"| {lbl} | {np.mean(np.abs(x)):.4f} | {coef[1]:.3f} ± {se:.3f} | {r0:.4f} | {r05:.4f} | {r10:.4f} |")

    # Also inspect unseen recent games (>= 2026-11-15)
    sub = edf[edf["game_date"] >= "2026-11-15"]
    if len(sub) >= 20:
        lines += ["", f"## 2. Recent Sample (>= 2026-11-15, {len(sub)} Games)", "| Spec | RMSE (w=0.00) | RMSE (w=0.50) | RMSE (w=1.00) |", "|:---|---:|---:|---:|"]
        ys, bs = sub["y"].values, sub["base"].values
        rs0 = float(np.sqrt(np.mean((ys - bs) ** 2)))
        for lbl in maps.keys():
            xs = sub[lbl].values
            rs05 = float(np.sqrt(np.mean((ys - (bs + 0.50 * xs)) ** 2)))
            rs10 = float(np.sqrt(np.mean((ys - (bs + 1.00 * xs)) ** 2)))
            lines.append(f"| {lbl} | {rs0:.4f} | {rs05:.4f} | {rs10:.4f} |")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_star_skater_test())
