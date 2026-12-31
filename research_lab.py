# research_lab.py
# Threshold Volume Sweep (Plays/Wk vs ROI) + Skater Weight Audit on Clean Dec 3+ Data.
import os
import numpy as np
import pandas as pd
import config
from forward_log import V2_START_DATE, calc_pick_units, grade_pick_outcome
from market_lines import american_to_implied_prob
from project import MARKET_MODEL_ALPHA, build_base_pmf, get_nhl_empirical_probs, tilt_pmf_to_mean

STAR_ONLY_START = "2026-12-03"
V43_START_DATE = "2026-12-27"


def _boot_ci(vals, n_boot=2000, seed=42):
    arr = np.asarray(vals, dtype=float)
    if len(arr) < 8:
        return "—"
    rng = np.random.default_rng(seed)
    means = [float(np.mean(rng.choice(arr, size=len(arr), replace=True))) for _ in range(n_boot)]
    lo, hi = np.percentile(means, [2.5, 97.5])
    return f"[{lo*100:+.1f}%, {hi*100:+.1f}%]"


def _load_base_pmf():
    feat_path = os.path.join(config.DATA_DIR, "model_features.csv")
    df_feat = pd.read_csv(feat_path, usecols=["season", "sportsbook_total_goals"])
    totals = df_feat[df_feat["season"] >= 2021]["sportsbook_total_goals"].dropna()
    return build_base_pmf(totals)


def _prepare_games(gp, base_pmf, min_date):
    y_col = "settlement_total_goals" if "settlement_total_goals" in gp.columns else "actual_total_goals"
    sub = gp[gp["game_date"].astype(str) >= min_date].copy()
    rows = []
    for _, r in sub.iterrows():
        if str(r.get("goalies_verified", "")).strip().lower() != "true":
            continue
        fg = pd.to_numeric(r.get("fair_total_goalie"), errors="coerce")
        ff = pd.to_numeric(r.get("fair_total_final"), errors="coerce")
        sd = pd.to_numeric(r.get("skater_delta"), errors="coerce")
        bk = pd.to_numeric(r.get("book_line"), errors="coerce")
        y = pd.to_numeric(r.get(y_col), errors="coerce")
        oo = pd.to_numeric(r.get("over_odds"), errors="coerce")
        uo = pd.to_numeric(r.get("under_odds"), errors="coerce")
        if any(pd.isna(v) for v in (fg, ff, bk, y, oo, uo)):
            continue
        imp_o = american_to_implied_prob(oo)
        imp_u = american_to_implied_prob(uo)
        if imp_o is None or imp_u is None or (imp_o + imp_u) <= 0:
            continue
        mkt_o = imp_o / (imp_o + imp_u)

        # De-vigged prob-blend using final projection
        pmf_f = tilt_pmf_to_mean(base_pmf, float(ff))
        po, pu, _ = get_nhl_empirical_probs(pmf_f, float(bk))
        if (po + pu) <= 0:
            continue
        m_over = po / (po + pu)
        p_over = MARKET_MODEL_ALPHA * m_over + (1.0 - MARKET_MODEL_ALPHA) * mkt_o
        p_under = 1.0 - p_over

        rows.append({
            "date": str(r["game_date"]),
            "fg": float(fg),
            "sd": float(sd) if pd.notna(sd) else 0.0,
            "ff": float(ff),
            "bk": float(bk),
            "y": float(y),
            "oo": float(oo),
            "uo": float(uo),
            "be_o": float(imp_o),
            "be_u": float(imp_u),
            "mkt_o": float(mkt_o),
            "p_over": float(p_over),
            "p_under": float(p_under),
        })
    return pd.DataFrame(rows)


def _eval_rule(df, prob_min, edge_min, be_buf):
    if df.empty:
        return None
    dts = pd.to_datetime(df["date"], errors="coerce").dropna()
    weeks = max(1.0, ((dts.max() - dts.min()).days + 1) / 7.0)

    w, l, p = 0, 0, 0
    u_list = []
    for _, r in df.iterrows():
        req_o = max(prob_min, r["be_o"] + be_buf)
        req_u = max(prob_min, r["be_u"] + be_buf)
        pick, odds_v = None, None
        if r["p_over"] >= req_o and (r["ff"] - r["bk"]) >= edge_min:
            pick, odds_v = f"OVER {r['bk']:.1f}", r["oo"]
        elif r["p_under"] >= req_u and (r["bk"] - r["ff"]) >= edge_min:
            pick, odds_v = f"UNDER {r['bk']:.1f}", r["uo"]
        if not pick:
            continue
        res = grade_pick_outcome(pick, r["y"])
        if res == "W":
            w += 1
        elif res == "L":
            l += 1
        elif res == "P":
            p += 1
        u = calc_pick_units(res, odds_v)
        if u is not None and res in ("W", "L"):
            u_list.append(u)

    dec = w + l
    rec = f"{w}-{l}" + (f"-{p}" if p else "")
    pct = f"{w / dec * 100:.1f}%" if dec else "—"
    units = float(np.sum(u_list)) if u_list else 0.0
    roi = f"{units / len(u_list) * 100:+.1f}%" if u_list else "—"
    return {
        "n": w + l + p,
        "pw": round((w + l + p) / weeks, 1),
        "rec": rec,
        "pct": pct,
        "u": f"`{units:+.2f}u`",
        "roi": roi,
        "ci": _boot_ci(u_list),
    }


def _audit_volume_sweep(gp, base_pmf):
    lines = ["## 1. Sportsbook Volume vs. ROI Sweep (De-Vigged Prob-Blend, `alpha=0.85`)", ""]
    rules = [
        ("v4.3 Current (p>=55.5%, edge>=0.30, BE+4.0%)", 0.555, 0.30, 0.040),
        ("BE+3.0% (p>=55.5%, edge>=0.30, BE+3.0%)", 0.555, 0.30, 0.030),
        ("BE+2.5% (p>=55.5%, edge>=0.30, BE+2.5%)", 0.555, 0.30, 0.025),
        ("BE+2.0% (p>=55.5%, edge>=0.30, BE+2.0%)", 0.555, 0.30, 0.020),
        ("BE+1.5% (p>=55.5%, edge>=0.30, BE+1.5%)", 0.555, 0.30, 0.015),
        ("Edge 0.20 + BE+2.5% (p>=55.5%)", 0.555, 0.20, 0.025),
        ("Edge 0.20 + BE+2.0% (p>=55.5%)", 0.555, 0.20, 0.020),
        ("No Goal Gate + BE+2.0% (p>=55.5%)", 0.555, 0.00, 0.020),
        ("Prob 55.0% + Edge 0.20 + BE+2.0%", 0.550, 0.20, 0.020),
        ("All +EV Favorites (p>=55.5%, BE+0.0%)", 0.555, 0.00, 0.000),
    ]

    for title, min_dt in (
        (f"A. Clean Star-Only Era (Since {STAR_ONLY_START})", STAR_ONLY_START),
        (f"B. Full v2 Epoch (Since {V2_START_DATE})", V2_START_DATE),
    ):
        df = _prepare_games(gp, base_pmf, min_dt)
        lines += [
            f"### {title} ({len(df)} Verified Games w/ Vig)",
            "| Rule | Plays | Plays/Wk | Record | Win % | Units | ROI | 95% Boot CI |",
            "|:---|---:|---:|:---:|:---:|:---:|:---:|:---:|",
        ]
        for lbl, pm, em, bb in rules:
            res = _eval_rule(df, pm, em, bb)
            if res:
                lines.append(
                    f"| {lbl} | {res['n']} | {res['pw']:.1f}/wk | {res['rec']} | {res['pct']} | {res['u']} | {res['roi']} | {res['ci']} |"
                )
        lines.append("")
    return lines


def _audit_skater_weights(gp, base_pmf):
    lines = [f"## 2. Star-Only `SKATER_TRANSFER_WEIGHT` on Top of `+ Goalies` (Since {STAR_ONLY_START})", ""]
    sub = gp[gp["game_date"].astype(str) >= STAR_ONLY_START].copy()
    y_col = "settlement_total_goals" if "settlement_total_goals" in sub.columns else "actual_total_goals"

    req = ["fair_total_goalie", "skater_delta", y_col]
    for c in req:
        sub[c] = pd.to_numeric(sub[c], errors="coerce")
    sub = sub.dropna(subset=req).copy()
    if sub.empty:
        return lines + ["- *No Star-Only games found.*\n"]

    y = sub[y_col].values
    y_o55 = (y > 5.5).astype(float)
    y_u65 = (y < 6.5).astype(float)

    lines += [
        f"- **Games Evaluated:** `{len(sub)}`",
        "",
        "| `SKATER_TRANSFER_WEIGHT` | RMSE | MAE | Brier (O5.5) | Brier (U6.5) | Sim `BE+2.5%` ROI |",
        "|---:|---:|---:|---:|---:|---:|",
    ]

    for w in (0.00, 0.25, 0.50, 0.75, 1.00):
        preds = np.clip(sub["fair_total_goalie"].values + w * sub["skater_delta"].values, 2.5, 12.0)
        rmse = float(np.sqrt(np.mean((y - preds) ** 2)))
        mae = float(np.mean(np.abs(y - preds)))
        p_o55, p_u65 = [], []

        sim_rows = []
        for idx, (_, r) in enumerate(sub.iterrows()):
            pmf_w = tilt_pmf_to_mean(base_pmf, float(preds[idx]))
            po55, _, _ = get_nhl_empirical_probs(pmf_w, 5.5)
            _, pu65, _ = get_nhl_empirical_probs(pmf_w, 6.5)
            p_o55.append(po55)
            p_u65.append(pu65)

            if str(r.get("goalies_verified", "")).strip().lower() != "true":
                continue
            bk = pd.to_numeric(r.get("book_line"), errors="coerce")
            oo = pd.to_numeric(r.get("over_odds"), errors="coerce")
            uo = pd.to_numeric(r.get("under_odds"), errors="coerce")
            if any(pd.isna(v) for v in (bk, oo, uo)):
                continue
            imp_o = american_to_implied_prob(oo)
            imp_u = american_to_implied_prob(uo)
            if imp_o is None or imp_u is None or (imp_o + imp_u) <= 0:
                continue
            mkt_o = imp_o / (imp_o + imp_u)
            po_m, pu_m, _ = get_nhl_empirical_probs(pmf_w, float(bk))
            if (po_m + pu_m) <= 0:
                continue
            p_o = MARKET_MODEL_ALPHA * (po_m / (po_m + pu_m)) + (1.0 - MARKET_MODEL_ALPHA) * mkt_o
            p_u = 1.0 - p_o
            sim_rows.append({
                "date": str(r["game_date"]), "ff": float(preds[idx]), "bk": float(bk),
                "y": float(r[y_col]), "oo": float(oo), "uo": float(uo),
                "be_o": float(imp_o), "be_u": float(imp_u),
                "p_over": float(p_o), "p_under": float(p_u),
            })

        b_o55 = float(np.mean((y_o55 - np.asarray(p_o55)) ** 2))
        b_u65 = float(np.mean((y_u65 - np.asarray(p_u65)) ** 2))
        sim_res = _eval_rule(pd.DataFrame(sim_rows), 0.555, 0.30, 0.025) if sim_rows else None
        sim_txt = f"{sim_res['rec']} ({sim_res['roi']})" if sim_res else "—"
        lines.append(f"| `{w:.2f}` | {rmse:.4f} | {mae:.4f} | {b_o55:.5f} | {b_u65:.5f} | {sim_txt} |")

    lines.append("")
    return lines


def _audit_exchange_eras():
    lines = ["## 3. Exchange Performance by Era (`v4.2` vs. `v4.3`)", ""]
    ex_path = os.path.join(config.DATA_DIR, "graded_exchange.csv")
    if not os.path.exists(ex_path):
        return lines + ["- *No graded_exchange.csv found.*\n"]
    df = pd.read_csv(ex_path)
    y_col = "settlement_total_goals" if "settlement_total_goals" in df.columns else "actual_total_goals"

    def summarize(sub_df, label):
        w, l, units = 0, 0, []
        for _, r in sub_df.iterrows():
            pick = str(r.get("trigger_pick") or r.get("ex_pick") or "").strip().upper()
            cost = pd.to_numeric(r.get("trigger_eff_cost") or r.get("ex_eff_cost"), errors="coerce")
            y = pd.to_numeric(r.get(y_col), errors="coerce")
            if not pick.startswith(("OVER ", "UNDER ")) or pd.isna(cost) or pd.isna(y):
                continue
            c = float(cost)
            res = grade_pick_outcome(pick, float(y))
            if res == "W":
                w += 1
                units.append((1.0 - c) / c)
            elif res == "L":
                l += 1
                units.append(-1.0)
        n = w + l
        if n == 0:
            return f"| {label} | 0-0 | — | — | — |"
        u_sum = float(np.sum(units))
        return f"| {label} | {w}-{l} | {w/n*100:.1f}% | `{u_sum:+.2f}u` | {u_sum/n*100:+.1f}% |"

    lines += [
        "| Era | Record | Win % | Units | ROI |",
        "|:---|:---:|:---:|:---:|:---:|",
        summarize(df[df["game_date"].astype(str) < V43_START_DATE], f"v4.2 (Pre-{V43_START_DATE})"),
        summarize(df[df["game_date"].astype(str) >= V43_START_DATE], f"v4.3 ({V43_START_DATE}+)"),
        summarize(df, "All Exchange Plays"),
        "",
    ]
    return lines


def run_empirical_audit():
    gp_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    gp = pd.read_csv(gp_path)
    base_pmf = _load_base_pmf()

    lines = [
        "# Volume Sensitivity & Skater Weight R&D Audit", "",
        f"*Run Time (UTC): {config.get_utc_timestamp()}*",
        f"- **Total Graded Predictions:** {len(gp)} (`2026-12-03+`: {(gp['game_date'].astype(str) >= STAR_ONLY_START).sum()})",
        "",
    ]
    lines.extend(_audit_volume_sweep(gp, base_pmf))
    lines.extend(_audit_skater_weights(gp, base_pmf))
    lines.extend(_audit_exchange_eras())

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_empirical_audit())
