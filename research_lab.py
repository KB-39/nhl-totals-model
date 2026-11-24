# research_lab.py
import os
from io import StringIO
import numpy as np
import pandas as pd
import requests
from scipy.optimize import brentq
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
    col_toi = cmap.get("icetime")
    col_sv_for = cmap.get("flurryscorevenueadjustedxgoalsfor") or cmap.get("flurryadjustedxgoalsfor")
    col_sv_ag = cmap.get("flurryscorevenueadjustedxgoalsagainst") or cmap.get("flurryadjustedxgoalsagainst")
    col_fl_for = cmap.get("flurryadjustedxgoalsfor") or cmap.get("xgoalsfor")
    col_fl_ag = cmap.get("flurryadjustedxgoalsagainst") or cmap.get("xgoalsagainst")
    col_xg_for = cmap.get("xgoalsfor")
    col_xg_ag = cmap.get("xgoalsagainst")
    col_pen_for = cmap.get("penaltiesfor")
    col_pen_ag = cmap.get("penaltiesagainst")
    col_hd_for = cmap.get("highdangerxgoalsfor") or col_sv_for
    col_hd_ag = cmap.get("highdangerxgoalsagainst") or col_sv_ag

    def split_sit(sit):
        sub = raw[raw["situation"] == sit].copy()
        h = sub[sub["home_or_away"] == "HOME"].drop_duplicates("gameId").set_index("gameId")
        a = sub[sub["home_or_away"] == "AWAY"].drop_duplicates("gameId").set_index("gameId")
        return h, a

    h_all, a_all = split_sit("all")
    h_5, a_5 = split_sit("5on5")
    h_pp, a_pp = split_sit("5on4")
    h_pk, a_pk = split_sit("4on5")

    idx = h_all.index.intersection(a_all.index).intersection(h_5.index).intersection(a_5.index)

    g = pd.DataFrame(index=idx)
    g["season"] = h_all.loc[idx, "season"].astype(int)
    g["game_date"] = pd.to_datetime(h_all.loc[idx, "gameDate"].astype(str), format="%Y%m%d")
    g["away_team"] = a_all.loc[idx, "team"]
    g["home_team"] = h_all.loc[idx, "team"]

    ag = a_all.loc[idx, "goalsFor"].astype(float)
    hg = h_all.loc[idx, "goalsFor"].astype(float)
    g["actual_total"] = ag + hg
    g["sportsbook_total"] = np.where(ag == hg, ag + hg + 1.0, ag + hg)

    # Current champion raw stats
    g["away_5v5_fxGF"] = a_5.loc[idx, col_sv_for].astype(float)
    g["home_5v5_fxGF"] = h_5.loc[idx, col_sv_for].astype(float)
    g["away_5v5_fxGA"] = a_5.loc[idx, col_sv_ag].astype(float)
    g["home_5v5_fxGA"] = h_5.loc[idx, col_sv_ag].astype(float)
    g["away_sp_fxGF"] = a_all.loc[idx, col_fl_for].astype(float) - a_5.loc[idx, col_fl_for].astype(float)
    g["home_sp_fxGF"] = h_all.loc[idx, col_fl_for].astype(float) - h_5.loc[idx, col_fl_for].astype(float)
    g["away_sp_fxGA"] = a_all.loc[idx, col_fl_ag].astype(float) - a_5.loc[idx, col_fl_ag].astype(float)
    g["home_sp_fxGA"] = h_all.loc[idx, col_fl_ag].astype(float) - h_5.loc[idx, col_fl_ag].astype(float)

    # Granular situations + icetime + penalties + danger + finishing
    g["away_5v5_toi"] = a_5.loc[idx, col_toi].astype(float) if col_toi else 2800.0
    g["home_5v5_toi"] = h_5.loc[idx, col_toi].astype(float) if col_toi else 2800.0
    g["away_pp_xgf"] = a_pp.reindex(idx)[col_xg_for].fillna(0.0).astype(float)
    g["home_pp_xgf"] = h_pp.reindex(idx)[col_xg_for].fillna(0.0).astype(float)
    g["away_pp_toi"] = a_pp.reindex(idx)[col_toi].fillna(0.0).astype(float) if col_toi else 300.0
    g["home_pp_toi"] = h_pp.reindex(idx)[col_toi].fillna(0.0).astype(float) if col_toi else 300.0
    g["away_pk_xga"] = a_pk.reindex(idx)[col_xg_ag].fillna(0.0).astype(float)
    g["home_pk_xga"] = h_pk.reindex(idx)[col_xg_ag].fillna(0.0).astype(float)
    g["away_pk_toi"] = a_pk.reindex(idx)[col_toi].fillna(0.0).astype(float) if col_toi else 300.0
    g["home_pk_toi"] = h_pk.reindex(idx)[col_toi].fillna(0.0).astype(float) if col_toi else 300.0

    g["away_pen_drawn"] = a_all.loc[idx, col_pen_ag].astype(float) if col_pen_ag else 3.0
    g["home_pen_drawn"] = h_all.loc[idx, col_pen_ag].astype(float) if col_pen_ag else 3.0
    g["away_pen_taken"] = a_all.loc[idx, col_pen_for].astype(float) if col_pen_for else 3.0
    g["home_pen_taken"] = h_all.loc[idx, col_pen_for].astype(float) if col_pen_for else 3.0

    g["away_hd_for"] = a_5.loc[idx, col_hd_for].astype(float)
    g["home_hd_for"] = h_5.loc[idx, col_hd_for].astype(float)
    g["away_hd_ag"] = a_5.loc[idx, col_hd_ag].astype(float)
    g["home_hd_ag"] = h_5.loc[idx, col_hd_ag].astype(float)

    g["away_finish"] = a_all.loc[idx, "goalsFor"].astype(float) - a_all.loc[idx, col_xg_for].astype(float)
    g["home_finish"] = h_all.loc[idx, "goalsFor"].astype(float) - h_all.loc[idx, col_xg_for].astype(float)

    g = g[g["away_team"] != g["home_team"]].dropna().sort_values("game_date").reset_index()

    stat_pairs = [
        ("5v5_fxGF", 2.0), ("5v5_fxGA", 2.0), ("sp_fxGF", 0.5), ("sp_fxGA", 0.5),
        ("5v5_toi", 2800.0), ("pp_xgf", 0.5), ("pp_toi", 300.0),
        ("pk_xga", 0.5), ("pk_toi", 300.0),
        ("pen_drawn", 3.0), ("pen_taken", 3.0),
        ("hd_for", 0.8), ("hd_ag", 0.8), ("finish", 0.0),
    ]

    away_df = g[["gameId", "season", "game_date", "away_team"] + [f"away_{c}" for c, _ in stat_pairs]].copy()
    away_df.columns = ["gameId", "season", "game_date", "team"] + [c for c, _ in stat_pairs]
    home_df = g[["gameId", "season", "game_date", "home_team"] + [f"home_{c}" for c, _ in stat_pairs]].copy()
    home_df.columns = ["gameId", "season", "game_date", "team"] + [c for c, _ in stat_pairs]

    tg = pd.concat([away_df, home_df], ignore_index=True).sort_values(["game_date", "team", "gameId"]).reset_index(drop=True)
    tg["gp_season"] = tg.groupby(["team", "season"]).cumcount()

    feat_cols = []
    for c, dval in stat_pairs:
        hl = 40 if c == "finish" else 15
        tg[f"r_{c}"] = _rolling_blend(tg, c, dval, halflife=hl)
        feat_cols.append(f"r_{c}")

    tg["r_5v5_xgf60"] = (tg["r_5v5_fxGF"] / tg["r_5v5_toi"].clip(lower=600.0)) * 3600.0
    tg["r_5v5_xga60"] = (tg["r_5v5_fxGA"] / tg["r_5v5_toi"].clip(lower=600.0)) * 3600.0
    tg["r_pp_xg60"] = (tg["r_pp_xgf"] / tg["r_pp_toi"].clip(lower=60.0)) * 3600.0
    tg["r_pk_xg60"] = (tg["r_pk_xga"] / tg["r_pk_toi"].clip(lower=60.0)) * 3600.0
    feat_cols += ["r_5v5_xgf60", "r_5v5_xga60", "r_pp_xg60", "r_pk_xg60"]

    tf = tg[["gameId", "team"] + feat_cols].drop_duplicates(["gameId", "team"])
    g = g.merge(tf.rename(columns={"team": "away_team", **{c: f"a_{c}" for c in feat_cols}}), on=["gameId", "away_team"], how="left")
    g = g.merge(tf.rename(columns={"team": "home_team", **{c: f"h_{c}" for c in feat_cols}}), on=["gameId", "home_team"], how="left")

    g["a_pp_exp"] = g["a_r_pp_xg60"] * ((g["a_r_pen_drawn"] + g["h_r_pen_taken"]) / 2.0) / 30.0
    g["h_pp_exp"] = g["h_r_pp_xg60"] * ((g["h_r_pen_drawn"] + g["a_r_pen_taken"]) / 2.0) / 30.0
    g["a_pk_exp"] = g["a_r_pk_xg60"] * ((g["a_r_pen_taken"] + g["h_r_pen_drawn"]) / 2.0) / 30.0
    g["h_pk_exp"] = g["h_r_pk_xg60"] * ((g["h_r_pen_taken"] + g["a_r_pen_drawn"]) / 2.0) / 30.0

    a_net = g["a_r_5v5_xgf60"] - g["a_r_5v5_xga60"]
    h_net = g["h_r_5v5_xgf60"] - g["h_r_5v5_xga60"]
    g["parity_gap"] = np.abs(a_net - h_net)
    g["matchup_prod"] = (g["a_r_5v5_xgf60"] * g["h_r_5v5_xga60"]) + (g["h_r_5v5_xgf60"] * g["a_r_5v5_xga60"])

    meta = {
        "has_toi": col_toi is not None,
        "has_pens": col_pen_for is not None and col_pen_ag is not None,
        "has_hd": "highdangerxgoalsfor" in cmap,
    }
    return g.dropna().reset_index(drop=True), meta


def _eval_experiment(df, feat_list, alpha=1.0):
    holdout_seasons = [2024, 2025, 2026]
    season_means = df.groupby("season")["sportsbook_total"].mean().to_dict()
    parts = []
    for s in holdout_seasons:
        tr = df[(df["season"] >= 2021) & (df["season"] < s)].sort_values("game_date")
        te = df[df["season"] == s].sort_values("game_date").copy()
        te["baseline_pred"] = float(season_means.get(s - 1, tr["sportsbook_total"].mean()))
        m = Ridge(alpha=alpha).fit(tr[feat_list], tr["sportsbook_total"])
        te["pred"] = m.predict(te[feat_list])

        base_pmf = _build_base_pmf(tr["sportsbook_total"].values)
        p55, u65 = [], []
        for p in te["pred"].values:
            pt = _tilt_pmf(base_pmf, float(p))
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

    champ_feats = [
        "a_r_5v5_fxGF", "h_r_5v5_fxGF", "a_r_5v5_fxGA", "h_r_5v5_fxGA",
        "a_r_sp_fxGF", "h_r_sp_fxGF", "a_r_sp_fxGA", "h_r_sp_fxGA",
    ]
    exp_per60_clean_st = [
        "a_r_5v5_xgf60", "h_r_5v5_xgf60", "a_r_5v5_xga60", "h_r_5v5_xga60",
        "a_r_pp_xg60", "h_r_pp_xg60", "a_r_pk_xg60", "h_r_pk_xg60",
    ]
    exp_discipline = exp_per60_clean_st + [
        "a_r_pen_drawn", "h_r_pen_drawn", "a_r_pen_taken", "h_r_pen_taken",
        "a_pp_exp", "h_pp_exp", "a_pk_exp", "h_pk_exp",
    ]
    exp_hd = champ_feats + ["a_r_hd_for", "h_r_hd_for", "a_r_hd_ag", "h_r_hd_ag"]
    exp_parity = champ_feats + ["parity_gap", "matchup_prod"]
    exp_finish = champ_feats + ["a_r_finish", "h_r_finish"]
    exp_hybrid = champ_feats + ["a_pp_exp", "h_pp_exp", "a_pk_exp", "h_pk_exp", "parity_gap"]

    experiments = [
        ("0. Current Champion (8-feat Ridge a=1)", champ_feats, 1.0),
        ("A1. Per-60 5v5 + Clean 5on4/4on5 (a=1)", exp_per60_clean_st, 1.0),
        ("A2. Per-60 5v5 + Clean 5on4/4on5 (a=10)", exp_per60_clean_st, 10.0),
        ("B1. Clean Per-60 + Discipline/PPxPK (a=10)", exp_discipline, 10.0),
        ("B2. Clean Per-60 + Discipline/PPxPK (a=25)", exp_discipline, 25.0),
        ("C. Champion + High-Danger 5v5 xG (a=5)", exp_hd, 5.0),
        ("D. Champion + Parity & Interaction (a=5)", exp_parity, 5.0),
        ("E. Champion + Damped Finishing (a=5)", exp_finish, 5.0),
        ("F. Hybrid: Champ + PPxPK + Parity (a=10)", exp_hybrid, 10.0),
    ]

    lines = [
        "# NHL Totals R&D Lab — Strict Walk-Forward 2024-2026",
        "",
        f"- **MoneyPuck Columns Detected:** `iceTime={meta['has_toi']}`, `penalties={meta['has_pens']}`, `highDanger={meta['has_hd']}`",
        f"- **Holdout Games Evaluated:** {len(df[df['season'].isin([2024, 2025, 2026])])}",
        "",
        "| Experiment | RMSE | Imp % | 95% Boot CI | Brier O5.5 | Brier U6.5 |",
        "|:---|---:|---:|:---:|---:|---:|",
    ]

    for name, feats, alpha in experiments:
        rmse, imp, cl, cu, b55, b65 = _eval_experiment(df, feats, alpha=alpha)
        lines.append(f"| {name} | {rmse:.4f} | {imp:+.2f}% | [{cl:+.2f}%, {cu:+.2f}%] | {b55:.5f} | {b65:.5f} |")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_lab())
