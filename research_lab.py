# research_lab.py
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import StringIO
import numpy as np
import pandas as pd
import requests
from scipy.optimize import minimize_scalar
import config
from teams import normalize_team


def _fetch_mp_skaters(year):
    url = f"https://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/skaters.csv"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
    r.raise_for_status()
    df = pd.read_csv(StringIO(r.text))
    df = df[df["situation"] == "all"].copy()
    df["team_norm"] = df["team"].apply(normalize_team)

    id_col = next((c for c in df.columns if c.lower() == "playerid"), None)
    df["pid"] = pd.to_numeric(df[id_col], errors="coerce") if id_col else np.nan
    df["icetime_mins"] = pd.to_numeric(df["icetime"], errors="coerce").fillna(0.0) / 60.0
    df["gp"] = pd.to_numeric(df["games_played"], errors="coerce").fillna(1.0).clip(lower=1.0)

    on_tot = pd.to_numeric(df["OnIce_F_xGoals"], errors="coerce").fillna(0.0) + pd.to_numeric(df["OnIce_A_xGoals"], errors="coerce").fillna(0.0)
    off_tot = pd.to_numeric(df["OffIce_F_xGoals"], errors="coerce").fillna(0.0) + pd.to_numeric(df["OffIce_A_xGoals"], errors="coerce").fillna(0.0)

    on_hrs = (df["icetime_mins"] / 60.0).clip(lower=0.1)
    off_hrs = ((df["gp"] * 60.0 - df["icetime_mins"]) / 60.0).clip(lower=0.5)
    df["on_off_xg60"] = (on_tot / on_hrs) - (off_tot / off_hrs)
    df["toi_per_game_hrs"] = (df["icetime_mins"] / df["gp"]) / 60.0
    return df[df["icetime_mins"] >= 60.0].copy()


def _derive_skater_k(sk_dict):
    pairs = []
    yrs = ["2023", "2024", "2025"]
    for i in range(len(yrs) - 1):
        p_df = sk_dict.get(yrs[i])
        n_df = sk_dict.get(yrs[i + 1])
        if p_df is None or n_df is None:
            continue
        m = n_df.merge(p_df, on="pid", suffixes=("_n", "_p")).dropna(subset=["pid"])
        m = m[(m["icetime_mins_p"] >= 200.0) & (m["icetime_mins_n"] >= 200.0)]
        for _, r in m.iterrows():
            pairs.append((float(r["icetime_mins_p"]), float(r["on_off_xg60_p"]), float(r["icetime_mins_n"]), float(r["on_off_xg60_n"])))

    if len(pairs) < 50:
        return 1000.0

    mp = np.array([x[0] for x in pairs])
    rp = np.array([x[1] for x in pairs])
    mn = np.array([x[2] for x in pairs])
    rn = np.array([x[3] for x in pairs])

    def loss(k):
        pred = rp * (mp / (mp + k))
        return float(np.sum(mn * ((rn - pred) ** 2)))

    res = minimize_scalar(loss, bounds=(100.0, 15000.0), method="bounded")
    return round(float(res.x), 1) if res.success else 1000.0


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


def run_skater_backtest():
    sk_dict = {yr: _fetch_mp_skaters(yr) for yr in ("2023", "2024", "2025")}
    k_skater = _derive_skater_k(sk_dict)

    # Strictly pre-2026 skater on-off impact per game (zero 2026 lookahead)
    s25 = sk_dict["2025"].dropna(subset=["pid"]).drop_duplicates("pid")
    impact_map = {}
    for _, r in s25.iterrows():
        mins = float(r["icetime_mins"])
        shrunk_diff60 = float(r["on_off_xg60"]) * (mins / (mins + k_skater))
        impact_map[int(r["pid"])] = shrunk_diff60 * float(r["toi_per_game_hrs"])

    hold = pd.read_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"))
    h26 = hold[hold["season"] == 2026].sort_values("game_date").copy()
    gids = h26["gameId"].astype(int).tolist()

    box_map = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(_fetch_boxscore_rosters, gid) for gid in gids]
        for fut in as_completed(futs):
            gid, res = fut.result()
            if res:
                box_map[gid] = res

    # Walk chronologically through 2026 games: track each team's recent core skaters
    team_history = defaultdict(list)  # team -> list of sets of pids dressed in past games
    eval_rows = []

    for _, g in h26.iterrows():
        gid = int(g["gameId"])
        rosters = box_map.get(gid)
        if not rosters:
            continue

        away = g["away_team"]
        home = g["home_team"]
        a_dressed = rosters["awayTeam"]
        h_dressed = rosters["homeTeam"]

        a_hist = team_history[away]
        h_hist = team_history[home]

        if len(a_hist) >= 6 and len(h_hist) >= 6:
            def calc_missing_delta(hist_list, dressed_set):
                recent = hist_list[-10:]
                counts = defaultdict(int)
                last_seen_ago = {}
                for ago, pset in enumerate(reversed(recent), start=1):
                    for pid in pset:
                        counts[pid] += 1
                        if pid not in last_seen_ago:
                            last_seen_ago[pid] = ago - 1
                delta = 0.0
                for pid, cnt in counts.items():
                    if cnt >= 4 and pid not in dressed_set:
                        unpriced_frac = 0.5 ** (last_seen_ago[pid] / 15.0)
                        delta -= impact_map.get(pid, 0.0) * unpriced_frac
                return delta

            a_delta = calc_missing_delta(a_hist, a_dressed)
            h_delta = calc_missing_delta(h_hist, h_dressed)
            eval_rows.append({
                "y": float(g["sportsbook_total_goals"]),
                "base": float(g["model_pred"]),
                "skater_delta": a_delta + h_delta,
                "abs_delta": abs(a_delta) + abs(h_delta),
            })

        team_history[away].append(a_dressed)
        team_history[home].append(h_dressed)

    edf = pd.DataFrame(eval_rows)
    resid = edf["y"] - edf["base"]
    x = edf["skater_delta"].values
    denom = float(np.sum(x ** 2))
    emp_w = float(np.sum(x * resid) / denom) if denom > 0 else 0.0
    se_w = float(np.std(resid - emp_w * x, ddof=1) / np.sqrt(denom)) if denom > 0 else 0.0

    rmse_0 = float(np.sqrt(np.mean(resid ** 2)))
    rmse_1 = float(np.sqrt(np.mean((resid - x) ** 2)))
    rmse_emp = float(np.sqrt(np.mean((resid - emp_w * x) ** 2)))

    lines = [
        "# 2026 Skater Injury/Scratch Empirical Backtest",
        "",
        f"- **Data-Derived Skater EB Constant:** `K_skater = {k_skater}` mins (from 2023->2024->2025 transitions)",
        f"- **2026 Boxscores Matched:** {len(box_map)} / {len(gids)}",
        f"- **2026 Games Evaluated (after 6-game core baseline):** {len(edf)}",
        f"- **Avg Absolute Skater Adjustment:** `{edf['abs_delta'].mean():.4f}` goals/game",
        f"- **Empirical Transfer Weight (Slope on skater_delta):** **{emp_w:.3f} ± {se_w:.3f}**",
        f"- **RMSE (Weight = 0.00 / No Skaters):** {rmse_0:.4f}",
        f"- **RMSE (Weight = 1.00 / Full On-Off):** {rmse_1:.4f}",
        f"- **RMSE (Weight = {emp_w:.3f} / Empirical Fit):** {rmse_emp:.4f}",
    ]

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_skater_backtest())
