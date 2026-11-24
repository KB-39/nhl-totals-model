# research_lab.py
import os
import re
import unicodedata
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import StringIO
import numpy as np
import pandas as pd
import requests
from scipy.optimize import brentq, minimize_scalar
import config
from teams import normalize_team

MAX_GOALS = 15


def _norm_name(name):
    s = unicodedata.normalize("NFKD", str(name or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().strip().replace(".", "").replace("'", "")
    return re.sub(r"\s+", " ", s)


def _df_md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def _build_base_pmf(totals):
    k = np.clip(np.asarray(totals).astype(int), 0, MAX_GOALS)
    pmf = np.bincount(k, minlength=MAX_GOALS + 1).astype(float) + 0.5
    return pmf / pmf.sum()


def _tilt_pmf(base_pmf, target_mean):
    g = np.arange(len(base_pmf))
    centered = g - float(g @ base_pmf)

    def mean_at(t):
        w = base_pmf * np.exp(t * centered)
        w /= w.sum()
        return float(w @ g)

    t = brentq(lambda x: mean_at(x) - target_mean, -3.0, 3.0)
    w = base_pmf * np.exp(t * centered)
    return w / w.sum()


def _fetch_mp_skaters(year):
    url = f"https://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/skaters.csv"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
    r.raise_for_status()
    df = pd.read_csv(StringIO(r.text))
    df = df[df["situation"] == "all"].copy()
    df["team_norm"] = df["team"].apply(normalize_team)
    df["name_norm"] = df["name"].apply(_norm_name)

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

    mp = np.array([x[0] for x in pairs])
    rp = np.array([x[1] for x in pairs])
    mn = np.array([x[2] for x in pairs])
    rn = np.array([x[3] for x in pairs])

    def loss(k):
        pred = rp * (mp / (mp + k))
        return float(np.sum(mn * ((rn - pred) ** 2)))

    res = minimize_scalar(loss, bounds=(100.0, 15000.0), method="bounded")
    return round(float(res.x), 1) if res.success else 245.0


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


def run_validation_and_dryrun():
    sk_dict = {yr: _fetch_mp_skaters(yr) for yr in ("2023", "2024", "2025", "2026")}
    k_skater = _derive_skater_k(sk_dict)

    # Pre-2026 map for strict out-of-sample 2026 split-half test
    s25 = sk_dict["2025"].dropna(subset=["pid"]).drop_duplicates("pid")
    impact_pre26 = {}
    for _, r in s25.iterrows():
        mins = float(r["icetime_mins"])
        shrunk = float(r["on_off_xg60"]) * (mins / (mins + k_skater))
        impact_pre26[int(r["pid"])] = shrunk * float(r["toi_per_game_hrs"])

    hold = pd.read_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"))
    feat_df = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
    base_pmf = _build_base_pmf(feat_df[(feat_df["season"] >= 2021) & (feat_df["season"] < 2026)]["sportsbook_total_goals"].dropna())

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
            def calc_delta(hist_list, dressed_set):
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
                        d -= impact_pre26.get(pid, 0.0) * (0.5 ** (last_ago[pid] / 15.0))
                return d

            rows.append({
                "y": float(g["sportsbook_total_goals"]),
                "base": float(g["model_pred"]),
                "delta": calc_delta(ah, ad) + calc_delta(hh, hd),
            })
        team_history[away].append(ad)
        team_history[home].append(hd)

    edf = pd.DataFrame(rows)
    mid = len(edf) // 2
    tr, te = edf.iloc[:mid].copy(), edf.iloc[mid:].copy()

    # Fit w strictly on first half, evaluate on unseen second half
    r_tr = tr["y"] - tr["base"]
    x_tr = tr["delta"].values
    w_half1 = float(np.sum(x_tr * r_tr) / np.sum(x_tr ** 2))

    y2 = te["y"].values
    b2 = te["base"].values
    d2 = te["delta"].values

    def eval_pred(pred_arr):
        rmse = float(np.sqrt(np.mean((y2 - pred_arr) ** 2)))
        p55, u65 = [], []
        for pv in pred_arr:
            pt = _tilt_pmf(base_pmf, float(pv))
            p55.append(float(pt[6:].sum()))
            u65.append(float(pt[:7].sum()))
        b55 = float(np.mean(((y2 > 5.5).astype(float) - np.array(p55)) ** 2))
        b65 = float(np.mean(((y2 < 6.5).astype(float) - np.array(u65)) ** 2))
        return rmse, b55, b65

    lines = [
        "# Skater Layer Split-Half Out-of-Sample Validation & Live Dry-Run", "",
        f"- **EB Constant:** `K_skater = {k_skater}` mins | **1st-Half Fitted Weight:** `w = {w_half1:.3f}`",
        f"- **Unseen 2nd-Half Sample:** {len(te)} games", "",
        "| Spec on Unseen 2nd Half | RMSE | Brier O5.5 | Brier U6.5 |",
        "|:---|---:|---:|---:|",
    ]
    for lbl, mult in [
        ("No Skaters (w=0.00)", 0.0),
        (f"1st-Half Empirical (w={w_half1:.3f})", w_half1),
        ("Conservative Half (w=0.50)", 0.50),
        ("Full On-Off (w=1.00)", 1.00),
    ]:
        rm, b5, b6 = eval_pred(b2 + mult * d2)
        lines.append(f"| {lbl} | {rm:.4f} | {b5:.5f} | {b6:.5f} |")

    # Live Sequential 2025->2026 Skater Map + ESPN Injuries Dry-Run
    sk_rates = {}
    for _, r in sk_dict["2025"].iterrows():
        m = float(r["icetime_mins"])
        sk_rates[int(r["pid"])] = float(r["on_off_xg60"]) * (m / (m + k_skater))

    sk_live_by_team_name = {}
    for _, r in sk_dict["2026"].iterrows():
        pid = int(r["pid"]) if pd.notna(r["pid"]) else None
        m = float(r["icetime_mins"])
        prior = sk_rates.get(pid, 0.0) if pid else 0.0
        blended60 = ((m * float(r["on_off_xg60"])) + (k_skater * prior)) / (m + k_skater)
        imp_game = blended60 * float(r["toi_per_game_hrs"])
        sk_live_by_team_name[(r["team_norm"], r["name_norm"])] = {
            "gp": float(r["gp"]),
            "imp": imp_game,
            "name": r["name"],
        }

    # Team GP in 2026
    h26_hist = feat_df[feat_df["season"] == 2026]
    team_gp = defaultdict(int)
    for _, r in h26_hist.iterrows():
        team_gp[r["away_team"]] += 1
        team_gp[r["home_team"]] += 1

    r_inj = requests.get("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries", headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
    inj_out = defaultdict(list)
    for t in r_inj.json().get("injuries", []):
        tnorm = normalize_team(t.get("displayName", ""))
        for item in t.get("injuries", []):
            st = str(item.get("status", "")).strip().lower()
            if st in ("out", "injured reserve", "suspension"):
                pname = item.get("athlete", {}).get("displayName", "")
                pnorm = _norm_name(pname)
                info = sk_live_by_team_name.get((tnorm, pnorm))
                if info and info["gp"] >= 3:
                    tgp = max(info["gp"], float(team_gp.get(tnorm, 20)))
                    missed = max(0.0, tgp - info["gp"])
                    unpriced = (info["gp"] / tgp) * (0.5 ** (missed / 15.0))
                    adj = -info["imp"] * unpriced
                    inj_out[tnorm].append((info["name"], item.get("status", ""), round(adj, 3)))

    proj_path = os.path.join(config.DATA_DIR, "projections.csv")
    if os.path.exists(proj_path):
        proj = pd.read_csv(proj_path)
        dry_rows = []
        for _, r in proj.head(15).iterrows():
            a, h = r["away"], r["home"]
            ad = sum(x[2] for x in inj_out.get(a, []))
            hd = sum(x[2] for x in inj_out.get(h, []))
            notes = [f"{a}:{x[0]}({x[2]:+.2f})" for x in inj_out.get(a, []) if abs(x[2]) >= 0.03] + \
                    [f"{h}:{x[0]}({x[2]:+.2f})" for x in inj_out.get(h, []) if abs(x[2]) >= 0.03]
            dry_rows.append({
                "date": r["date"],
                "matchup": f"{a} @ {h}",
                "v3_goalie": r["fair_total_goalie"],
                "raw_sk_delta": round(ad + hd, 3),
                "w05_proj": round(float(r["fair_total_goalie"]) + 0.50 * (ad + hd), 2),
                "key_absences": ", ".join(notes) if notes else "-",
            })
        lines += ["", "## Live ESPN Injuries Dry-Run (Out / IR / Susp Only)", ""]
        lines.append(_df_md(pd.DataFrame(dry_rows)))

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_validation_and_dryrun())
