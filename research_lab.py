# research_lab.py
import os
from io import StringIO
import numpy as np
import pandas as pd
import requests
from scipy.optimize import brentq
from scipy.stats import nbinom
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
import config
from teams import normalize_team

MAX_GOALS = 15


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


def _nbinom_pmf(target_mean, dispersion_r):
    k = np.arange(MAX_GOALS + 1)
    p = dispersion_r / (dispersion_r + max(0.5, target_mean))
    pmf = nbinom.pmf(k, n=dispersion_r, p=p)
    return pmf / pmf.sum()


def _weekly_ci(test_df, target_col, pred_col):
    work = test_df.copy()
    work["week"] = work["game_date"].dt.to_period("W")
    ws = work.groupby("week").apply(
        lambda x: pd.Series({
            "base_se": ((x[target_col] - x["baseline_pred"]) ** 2).sum(),
            "model_se": ((x[target_col] - x[pred_col]) ** 2).sum(),
            "n": len(x),
        })
    )
    rng = np.random.default_rng(42)
    boots = []
    for _ in range(1000):
        idx = rng.integers(0, len(ws), size=len(ws))
        b = ws.iloc[idx]
        bm = np.sqrt(b["base_se"].sum() / b["n"].sum())
        mm = np.sqrt(b["model_se"].sum() / b["n"].sum())
        boots.append(((bm - mm) / bm) * 100.0)
    return float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def _rolling_blend(team_games, col, default_val, halflife=15):
    past = team_games.groupby("team")[col].shift(1)
    lg_fill = past.fillna(default_val).expanding(min_periods=1).mean()
    ewm = team_games.groupby("team")[col].transform(
        lambda x: x.shift(1).ewm(halflife=halflife, min_periods=1).mean()
    ).fillna(lg_fill)
    std = team_games.groupby(["team", "season"])[col].transform(
        lambda x: x.shift(1).expanding().mean()
    ).fillna(ewm)
    w = (team_games["gp_season"] / 20.0).clip(upper=1.0) * 0.50
    return (std * w) + (ewm * (1.0 - w))


def _build_rich_dataset():
    url = "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv"
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
    resp.raise_for_status()
    raw = pd.read_csv(StringIO(resp.text))
    raw = raw[raw["gameId"].astype(str).str[4:6] == "02"].copy()
    raw["team"] = raw["team"].apply(normalize_team)

    cmap = {str(c).lower(): c for c in raw.columns}
    col_sv_for = cmap.get("flurryscorevenueadjustedxgoalsfor") or cmap.get("flurryadjustedxgoalsfor")
    col_sv_ag = cmap.get("flurryscorevenueadjustedxgoalsagainst") or cmap.get("flurryadjustedxgoalsagainst")
    col_fl_for = cmap.get("flurryadjustedxgoalsfor") or cmap.get("xgoalsfor")
    col_fl_ag = cmap.get("flurryadjustedxgoalsagainst") or cmap.get("xgoalsagainst")

    col_hd_for = cmap.get("highdangerxgoalsfor") or col_sv_for
    col_hd_ag = cmap.get("highdangerxgoalsagainst") or col_sv_ag
    col_md_for = cmap.get("mediumdangerxgoalsfor")
    col_md_ag = cmap.get("mediumdangerxgoalsagainst")
    col_reb_for = cmap.get("reboundxgoalsfor") or cmap.get("xreboundsfor")
    col_reb_ag = cmap.get("reboundxgoalsagainst") or cmap.get("xreboundsagainst")

    def split_sit(sit):
        sub = raw[raw["situation"] == sit].copy()
        h = sub[sub["home_or_away"] == "HOME"].drop_duplicates("gameId").set_index("gameId")
        a = sub[sub["home_or_away"] == "AWAY"].drop_duplicates("gameId").set_index("gameId")
        return h, a

    h_all, a_all = split_sit("all")
    h_5, a_5 = split_sit("5on5")
    idx = h_all.index.intersection(a_all.index).intersection(h_5.index).intersection(a_5.index)

    g = pd.DataFrame(index=idx)
    g["season"] = h_all.loc[idx, "season"].astype(int)
    g["game_date"] = pd.to_datetime(h_all.loc[idx, "gameDate"].astype(str), format="%Y%m%d")
    g["away_team"] = a_all.loc[idx, "team"]
    g["home_team"] = h_all.loc[idx, "team"]

    ag = a_all.loc[idx, "goalsFor"].astype(float)
    hg = h_all.loc[idx, "goalsFor"].astype(float)
    g["sportsbook_total"] = np.where(ag == hg, ag + hg + 1.0, ag + hg)

    g["away_5v5_fxGF"] = a_5.loc[idx, col_sv_for].astype(float)
    g["home_5v5_fxGF"] = h_5.loc[idx, col_sv_for].astype(float)
    g["away_5v5_fxGA"] = a_5.loc[idx, col_sv_ag].astype(float)
    g["home_5v5_fxGA"] = h_5.loc[idx, col_sv_ag].astype(float)

    g["away_sp_fxGF"] = a_all.loc[idx, col_fl_for].astype(float) - a_5.loc[idx, col_fl_for].astype(float)
    g["home_sp_fxGF"] = h_all.loc[idx, col_fl_for].astype(float) - h_5.loc[idx, col_fl_for].astype(float)
    g["away_sp_fxGA"] = a_all.loc[idx, col_fl_ag].astype(float) - a_5.loc[idx, col_fl_ag].astype(float)
    g["home_sp_fxGA"] = h_all.loc[idx, col_fl_ag].astype(float) - h_5.loc[idx, col_fl_ag].astype(float)

    g["away_hd_for"] = a_5.loc[idx, col_hd_for].astype(float)
    g["home_hd_for"] = h_5.loc[idx, col_hd_for].astype(float)
    g["away_hd_ag"] = a_5.loc[idx, col_hd_ag].astype(float)
    g["home_hd_ag"] = h_5.loc[idx, col_hd_ag].astype(float)

    g["away_all_hd_for"] = a_all.loc[idx, col_hd_for].astype(float)
    g["home_all_hd_for"] = h_all.loc[idx, col_hd_for].astype(float)
    g["away_all_hd_ag"] = a_all.loc[idx, col_hd_ag].astype(float)
    g["home_all_hd_ag"] = h_all.loc[idx, col_hd_ag].astype(float)

    g["away_md_for"] = a_5.loc[idx, col_md_for].astype(float) if col_md_for else 0.0
    g["home_md_for"] = h_5.loc[idx, col_md_for].astype(float) if col_md_for else 0.0
    g["away_md_ag"] = a_5.loc[idx, col_md_ag].astype(float) if col_md_ag else 0.0
    g["home_md_ag"] = h_5.loc[idx, col_md_ag].astype(float) if col_md_ag else 0.0

    g["away_reb_for"] = a_5.loc[idx, col_reb_for].astype(float) if col_reb_for else 0.0
    g["home_reb_for"] = h_5.loc[idx, col_reb_for].astype(float) if col_reb_for else 0.0
    g["away_reb_ag"] = a_5.loc[idx, col_reb_ag].astype(float) if col_reb_ag else 0.0
    g["home_reb_ag"] = h_5.loc[idx, col_reb_ag].astype(float) if col_reb_ag else 0.0

    g = g[g["away_team"] != g["home_team"]].dropna().sort_values("game_date").reset_index()

    stat_pairs = [
        ("5v5_fxGF", 2.0), ("5v5_fxGA", 2.0), ("sp_fxGF", 0.5), ("sp_fxGA", 0.5),
        ("hd_for", 0.8), ("hd_ag", 0.8),
        ("all_hd_for", 1.2), ("all_hd_ag", 1.2),
        ("md_for", 0.7), ("md_ag", 0.7),
        ("reb_for", 0.3), ("reb_ag", 0.3),
    ]

    away_df = g[["gameId", "season", "game_date", "away_team"] + [f"away_{c}" for c, _ in stat_pairs]].copy()
    away_df.columns = ["gameId", "season", "game_date", "team"] + [c for c, _ in stat_pairs]
    home_df = g[["gameId", "season", "game_date", "home_team"] + [f"home_{c}" for c, _ in stat_pairs]].copy()
    home_df.columns = ["gameId", "season", "game_date", "team"] + [c for c, _ in stat_pairs]

    tg = pd.concat([away_df, home_df], ignore_index=True).sort_values(["game_date", "team", "gameId"]).reset_index(drop=True)
    tg["gp_season"] = tg.groupby(["team", "season"]).cumcount()

    feat_cols = []
    for c, dval in stat_pairs:
        tg[f"r_{c}"] = _rolling_blend(tg, c, dval, halflife=15)
        feat_cols.append(f"r_{c}")
        if c in ("hd_for", "hd_ag"):
            tg[f"r10_{c}"] = _rolling_blend(tg, c, dval, halflife=10)
            tg[f"r25_{c}"] = _rolling_blend(tg, c, dval, halflife=25)
            feat_cols += [f"r10_{c}", f"r25_{c}"]

    tf = tg[["gameId", "team"] + feat_cols].drop_duplicates(["gameId", "team"])
    g = g.merge(tf.rename(columns={"team": "away_team", **{c: f"a_{c}" for c in feat_cols}}), on=["gameId", "away_team"], how="left")
    g = g.merge(tf.rename(columns={"team": "home_team", **{c: f"h_{c}" for c in feat_cols}}), on=["gameId", "home_team"], how="left")

    meta = {
        "has_md": col_md_for is not None,
        "has_reb": col_reb_for is not None,
        "reb_col": col_reb_for,
    }
    return g.dropna().reset_index(drop=True), meta


def _eval_experiment(df, feat_list, alpha=1.0, pmf_mode="empirical"):
    holdout_seasons = [2024, 2025, 2026]
    season_means = df.groupby("season")["sportsbook_total"].mean().to_dict()
    parts = []
    for s in holdout_seasons:
        tr = df[(df["season"] >= 2021) & (df["season"] < s)].sort_values("game_date")
        te = df[df["season"] == s].sort_values("game_date").copy()
        te["baseline_pred"] = float(season_means.get(s - 1, tr["sportsbook_total"].mean()))
        m = Ridge(alpha=alpha).fit(tr[feat_list], tr["sportsbook_total"])
        te["pred"] = m.predict(te[feat_list])

        y_tr = tr["sportsbook_total"].values
        base_pmf = _build_base_pmf(y_tr)
        mu_tr = float(np.mean(y_tr))
        var_tr = float(np.var(y_tr))
        disp_r = (mu_tr ** 2) / max(0.1, var_tr - mu_tr)

        p55, u65 = [], []
        for p in te["pred"].values:
            pf = float(p)
            pt_emp = _tilt_pmf(base_pmf, pf)
            if pmf_mode == "empirical":
                pt = pt_emp
            elif pmf_mode == "nbinom":
                pt = _nbinom_pmf(pf, disp_r)
            else:
                pt = 0.5 * pt_emp + 0.5 * _nbinom_pmf(pf, disp_r)
            p55.append(float(pt[6:].sum()))
            u65.append(float(pt[:7].sum()))
        te["p55"] = p55
        te["u65"] = u65
        parts.append(te)

    test = pd.concat(parts, ignore_index=True)
    y = test["sportsbook_total"].values
    b_rmse = float(np.sqrt(mean_squared_error(y, test["baseline_pred"])))
    m_rmse = float(np.sqrt(mean_squared_error(y, test["pred"])))
    imp = ((b_rmse - m_rmse) / b_rmse) * 100.0
    ci_l, ci_u = _weekly_ci(test, "sportsbook_total", "pred")
    brier_55 = float(np.mean(((y > 5.5).astype(float) - test["p55"].values) ** 2))
    brier_65 = float(np.mean(((y < 6.5).astype(float) - test["u65"].values) ** 2))
    return m_rmse, imp, ci_l, ci_u, brier_55, brier_65


def run_lab():
    df, meta = _build_rich_dataset()

    champ = [
        "a_r_5v5_fxGF", "h_r_5v5_fxGF", "a_r_5v5_fxGA", "h_r_5v5_fxGA",
        "a_r_sp_fxGF", "h_r_sp_fxGF", "a_r_sp_fxGA", "h_r_sp_fxGA",
    ]
    hd_15 = champ + ["a_r_hd_for", "h_r_hd_for", "a_r_hd_ag", "h_r_hd_ag"]
    hd_10 = champ + ["a_r10_hd_for", "h_r10_hd_for", "a_r10_hd_ag", "h_r10_hd_ag"]
    hd_25 = champ + ["a_r25_hd_for", "h_r25_hd_for", "a_r25_hd_ag", "h_r25_hd_ag"]
    hd_all = champ + ["a_r_all_hd_for", "h_r_all_hd_for", "a_r_all_hd_ag", "h_r_all_hd_ag"]
    hd_reb = hd_15 + ["a_r_reb_for", "h_r_reb_for", "a_r_reb_ag", "h_r_reb_ag"]
    hd_md = hd_15 + ["a_r_md_for", "h_r_md_for", "a_r_md_ag", "h_r_md_ag"]

    experiments = [
        ("0. Old Champion (8-feat a=1)", champ, 1.0, "empirical"),
        ("C1. Champ + 5v5 HD xG (a=1)", hd_15, 1.0, "empirical"),
        ("C2. Champ + 5v5 HD xG (a=5)", hd_15, 5.0, "empirical"),
        ("C3. Champ + 5v5 HD xG (a=10)", hd_15, 10.0, "empirical"),
        ("C4. Champ + 5v5 HD xG (a=20)", hd_15, 20.0, "empirical"),
        ("C5. Champ + 5v5 HD xG (a=35)", hd_15, 35.0, "empirical"),
        ("C_hl10. HD halflife=10 (a=10)", hd_10, 10.0, "empirical"),
        ("C_hl25. HD halflife=25 (a=10)", hd_25, 10.0, "empirical"),
        ("C_all. Champ + All-Sit HD (a=10)", hd_all, 10.0, "empirical"),
        ("C_reb. HD 5v5 + Rebounds (a=10)", hd_reb, 10.0, "empirical"),
        ("C_md. HD 5v5 + Med-Danger (a=10)", hd_md, 10.0, "empirical"),
        ("PMF_nb. HD (a=10) + NegBinom PMF", hd_15, 10.0, "nbinom"),
        ("PMF_mix. HD (a=10) + 50/50 PMF", hd_15, 10.0, "mix"),
    ]

    lines = [
        "# NHL Totals R&D Lab Round 2 — High-Danger & PMF Optimization",
        "",
        f"- **Columns Detected:** `mediumDanger={meta['has_md']}`, `rebounds={meta['has_reb']} ({meta['reb_col']})`",
        f"- **Holdout Games Evaluated:** {len(df[df['season'].isin([2024, 2025, 2026])])}",
        "",
        "| Experiment | RMSE | Imp % | 95% Boot CI | Brier O5.5 | Brier U6.5 |",
        "|:---|---:|---:|:---:|---:|---:|",
    ]

    for name, feats, alpha, mode in experiments:
        rmse, imp, cl, cu, b55, b65 = _eval_experiment(df, feats, alpha=alpha, pmf_mode=mode)
        lines.append(f"| {name} | {rmse:.4f} | {imp:+.2f}% | [{cl:+.2f}%, {cu:+.2f}%] | {b55:.5f} | {b65:.5f} |")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_lab())
