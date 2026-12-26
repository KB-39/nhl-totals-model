# research_lab.py
# Post-44 Empirical Audit for v4.2 Dual-Track (strictly observational, zero live changes).
import os
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
import config
from forward_log import (
    V2_START_DATE,
    _resolve_row_pick,
    calc_pick_units,
    grade_pick_outcome,
    pick_odds_for_row,
    select_best_shadow_side,
)
from goalies import normalize_goalie_name
from market_lines import american_to_implied_prob
from project import build_base_pmf, get_nhl_empirical_probs, tilt_pmf_to_mean

STAR_ONLY_START = "2026-12-03"


def _brier(y, p):
    return float(np.mean((y - p) ** 2))


def _logloss(y, p):
    pc = np.clip(p, 1e-6, 1.0 - 1e-6)
    return float(-np.mean(y * np.log(pc) + (1.0 - y) * np.log(1.0 - pc)))


def _boot_ci(vals, n_boot=2000, seed=42):
    arr = np.asarray(vals, dtype=float)
    if len(arr) < 5:
        return None
    rng = np.random.default_rng(seed)
    means = [float(np.mean(rng.choice(arr, size=len(arr), replace=True))) for _ in range(n_boot)]
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def _ols_alpha_estimate(y, p_model, p_mkt):
    """Regresses (y - p_mkt) on (p_model - p_mkt) without intercept to estimate optimal alpha ± SE."""
    dx = p_model - p_mkt
    dy = y - p_mkt
    denom = float(np.sum(dx * dx))
    if denom <= 1e-9 or len(y) < 10:
        return None, None
    alpha = float(np.sum(dx * dy) / denom)
    resid = dy - alpha * dx
    s2 = float(np.sum(resid * resid)) / max(1, len(y) - 1)
    se = float(np.sqrt(max(0.0, s2 / denom)))
    return alpha, se


def _summarize_bets(rows, label):
    if not rows:
        return f"| {label} | 0-0 | — | — | — | — |"
    w = sum(1 for r in rows if r["res"] == "W")
    l = sum(1 for r in rows if r["res"] == "L")
    p = sum(1 for r in rows if r["res"] == "P")
    dec = w + l
    rec = f"{w}-{l}" + (f"-{p}" if p else "")
    pct = f"{w / dec * 100:.1f}%" if dec > 0 else "—"
    u_vals = [r["u"] for r in rows if r["u"] is not None]
    priced_dec = sum(1 for r in rows if r["u"] is not None and r["res"] in ("W", "L"))
    units = float(np.sum(u_vals)) if u_vals else 0.0
    roi = f"{units / priced_dec * 100:+.1f}%" if priced_dec > 0 else "—"
    ci_txt = "—"
    dec_u = [r["u"] for r in rows if r["u"] is not None and r["res"] in ("W", "L")]
    if len(dec_u) >= 8:
        ci = _boot_ci(dec_u)
        if ci:
            ci_txt = f"[{ci[0]*100:+.1f}%, {ci[1]*100:+.1f}%]"
    return f"| {label} | {rec} | {pct} | `{units:+.2f}u` | {roi} | {ci_txt} |"


def _load_base_pmf():
    feat_path = os.path.join(config.DATA_DIR, "model_features.csv")
    df_feat = pd.read_csv(feat_path, usecols=["season", "sportsbook_total_goals"])
    totals = df_feat[df_feat["season"] >= 2021]["sportsbook_total_goals"].dropna()
    return build_base_pmf(totals)


def _audit_alpha(gp, base_pmf):
    lines = ["## 1. MARKET_MODEL_ALPHA Calibration (ESPN Two-Way De-Vigged)", ""]
    y_col = "settlement_total_goals" if "settlement_total_goals" in gp.columns else "actual_total_goals"

    def build_subset(df_in, use_closing=False):
        o_col = "closing_over_odds" if use_closing else "over_odds"
        u_col = "closing_under_odds" if use_closing else "under_odds"
        bk_col = "closing_book_line" if use_closing else "book_line"
        recs = []
        for _, r in df_in.iterrows():
            if str(r.get("goalies_verified", "")).strip().lower() != "true":
                continue
            fair = pd.to_numeric(r.get("fair_total_final"), errors="coerce")
            bk = pd.to_numeric(r.get(bk_col), errors="coerce")
            y = pd.to_numeric(r.get(y_col), errors="coerce")
            oo = pd.to_numeric(r.get(o_col), errors="coerce")
            uo = pd.to_numeric(r.get(u_col), errors="coerce")
            if any(pd.isna(v) for v in (fair, bk, y, oo, uo)):
                continue
            if float(y) == float(bk):
                continue
            imp_o = american_to_implied_prob(oo)
            imp_u = american_to_implied_prob(uo)
            if imp_o is None or imp_u is None or (imp_o + imp_u) <= 0:
                continue
            p_mkt = imp_o / (imp_o + imp_u)
            pmf_m = tilt_pmf_to_mean(base_pmf, float(fair))
            po, pu, _ = get_nhl_empirical_probs(pmf_m, float(bk))
            if (po + pu) <= 0:
                continue
            p_mod = po / (po + pu)
            recs.append({
                "date": str(r["game_date"]),
                "fair": float(fair),
                "bk": float(bk),
                "y_over": 1.0 if float(y) > float(bk) else 0.0,
                "p_mod": float(p_mod),
                "p_mkt": float(p_mkt),
            })
        return pd.DataFrame(recs)

    for label, sub_df, use_close in (
        ("Since 2026-11-24 (All Verified w/ Vig)", gp[gp["game_date"].astype(str) >= V2_START_DATE], False),
        ("Since 2026-12-03 (Star-Only Era)", gp[gp["game_date"].astype(str) >= STAR_ONLY_START], False),
        ("Since 2026-11-24 (Closing Line/Vig)", gp[gp["game_date"].astype(str) >= V2_START_DATE], True),
    ):
        adf = build_subset(sub_df, use_closing=use_close)
        if len(adf) < 15:
            lines.append(f"### {label}\n- *Insufficient sample ({len(adf)} games).*\n")
            continue
        y = adf["y_over"].values
        pm = adf["p_mod"].values
        pk = adf["p_mkt"].values

        opt_ols, opt_se = _ols_alpha_estimate(y, pm, pk)
        res_ll = minimize_scalar(lambda a: _logloss(y, a * pm + (1.0 - a) * pk), bounds=(0.0, 1.0), method="bounded")
        opt_ll = float(res_ll.x) if res_ll.success else None
        res_br = minimize_scalar(lambda a: _brier(y, a * pm + (1.0 - a) * pk), bounds=(0.0, 1.0), method="bounded")
        opt_br = float(res_br.x) if res_br.success else None

        # Mean-space grid (matches current project.py behavior ignoring vig skew)
        def mean_blend_probs(alpha):
            probs = []
            for _, row in adf.iterrows():
                fb = alpha * row["fair"] + (1.0 - alpha) * row["bk"]
                po, pu, _ = get_nhl_empirical_probs(tilt_pmf_to_mean(base_pmf, fb), row["bk"])
                probs.append(po / (po + pu) if (po + pu) > 0 else 0.5)
            return np.asarray(probs)

        lines.append(f"### {label} ({len(adf)} Games)")
        if opt_ols is not None:
            lines.append(
                f"- **OLS Slope `alpha` (prob-space):** **`{opt_ols:.3f} ± {opt_se:.3f}`** "
                f"| **LogLoss Opt:** `{opt_ll:.3f}` | **Brier Opt:** `{opt_br:.3f}`"
            )
        lines += [
            "",
            "| Alpha (Model Wt) | Prob-Blend Brier | Prob-Blend LogLoss | Mean-Blend Brier | Mean-Blend LogLoss |",
            "|---:|---:|---:|---:|---:|",
        ]
        for a in (0.00, 0.15, 0.25, 0.35, 0.50, 0.65, 0.85, 1.00):
            pb = a * pm + (1.0 - a) * pk
            mb = mean_blend_probs(a)
            lines.append(f"| `{a:.2f}` | {_brier(y, pb):.5f} | {_logloss(y, pb):.5f} | {_brier(y, mb):.5f} | {_logloss(y, mb):.5f} |")
        lines.append("")

    # Chronological split check on 2026-11-24+
    full_adf = build_subset(gp[gp["game_date"].astype(str) >= V2_START_DATE], use_closing=False)
    if len(full_adf) >= 60:
        full_adf = full_adf.sort_values("date").reset_index(drop=True)
        mid = len(full_adf) // 2
        tr, te = full_adf.iloc[:mid], full_adf.iloc[mid:]
        res_tr = minimize_scalar(
            lambda a: _logloss(tr["y_over"].values, a * tr["p_mod"].values + (1.0 - a) * tr["p_mkt"].values),
            bounds=(0.0, 1.0), method="bounded"
        )
        a_tr = float(res_tr.x)
        y_te, pm_te, pk_te = te["y_over"].values, te["p_mod"].values, te["p_mkt"].values
        lines += [
            f"### Out-of-Sample Split Check (First {len(tr)}g -> Last {len(te)}g)",
            f"- **First-half LogLoss-optimal `alpha`:** `{a_tr:.3f}`",
            f"- **Second-half Brier:** `alpha=0.00` `{_brier(y_te, pk_te):.5f}` | `alpha={a_tr:.2f}` `{_brier(y_te, a_tr*pm_te+(1-a_tr)*pk_te):.5f}` | `alpha=0.85` `{_brier(y_te, 0.85*pm_te+0.15*pk_te):.5f}` | `alpha=1.00` `{_brier(y_te, pm_te):.5f}`",
            f"- **Second-half LogLoss:** `alpha=0.00` `{_logloss(y_te, pk_te):.5f}` | `alpha={a_tr:.2f}` `{_logloss(y_te, a_tr*pm_te+(1-a_tr)*pk_te):.5f}` | `alpha=0.85` `{_logloss(y_te, 0.85*pm_te+0.15*pk_te):.5f}` | `alpha=1.00` `{_logloss(y_te, pm_te):.5f}`",
            "",
        ]
    return lines


def _audit_sportsbook(gp):
    lines = ["## 2. Sportsbook Era Split & Selection Diagnostics", ""]
    y_col = "settlement_total_goals" if "settlement_total_goals" in gp.columns else "actual_total_goals"
    sub = gp[gp["game_date"].astype(str) >= V2_START_DATE].copy()
    if sub.empty:
        return lines + ["- *No v2 games found.*\n"]

    def make_rec(r, pick, prob, odds_v, ev_pct, bucket):
        y = pd.to_numeric(r.get(y_col), errors="coerce")
        if pd.isna(y):
            return None
        res = grade_pick_outcome(pick, float(y))
        if res is None:
            return None
        u = calc_pick_units(res, odds_v)
        fair_base = pd.to_numeric(r.get("fair_total"), errors="coerce")
        fair_fin = pd.to_numeric(r.get("fair_total_final"), errors="coerce")
        bk = pd.to_numeric(r.get("book_line"), errors="coerce")
        cat = abs(float(fair_fin) - float(fair_base)) if (pd.notna(fair_fin) and pd.notna(fair_base)) else 0.0
        g_edge = abs(float(fair_fin) - float(bk)) if (pd.notna(fair_fin) and pd.notna(bk)) else 0.0
        return {
            "date": str(r["game_date"]),
            "bucket": bucket,
            "prob": float(prob) if pd.notna(prob) else 0.5,
            "odds": float(odds_v) if odds_v is not None and pd.notna(odds_v) else None,
            "ev": float(ev_pct) if ev_pct is not None else None,
            "cat": cat,
            "g_edge": g_edge,
            "is_over": "OVER" in str(pick).upper(),
            "res": res,
            "u": u,
            "verified": str(r.get("goalies_verified", "")).strip().lower() == "true",
        }

    all_recs = []
    for _, r in sub.iterrows():
        rp = _resolve_row_pick(r)
        if rp != "PASS":
            prob = pd.to_numeric(r.get("trigger_prob"), errors="coerce")
            if pd.isna(prob):
                prob = pd.to_numeric(r.get("pick_prob"), errors="coerce")
            ov = pick_odds_for_row(r, rp)
            ev_v = None
            if ov is not None and pd.notna(prob):
                dec = (1.0 + 100.0 / abs(ov)) if ov < 0 else (1.0 + ov / 100.0)
                ev_v = (float(prob) * dec - 1.0) * 100.0
            rec = make_rec(r, rp, prob, ov, ev_v, "Official")
        else:
            sh = select_best_shadow_side(r)
            if not sh:
                continue
            sp, sprob, so, sev = sh
            ver = str(r.get("goalies_verified", "")).strip().lower() == "true"
            b = "Unverified" if not ver else ("Missed +3%+" if (sev is not None and sev >= 3.0) else ("Slight +0-3%" if (sev is not None and sev >= 0.0) else "-EV Pass"))
            rec = make_rec(r, sp, sprob, so, sev, b)
        if rec:
            all_recs.append(rec)

    lines += [
        "### A. Pre-Dec 3 (Old All-Skaters K=245m) vs. Dec 3+ (Star-Only K=1500m)",
        "| Slice | Record | Win % | Units | ROI | 95% Boot CI (ROI) |",
        "|:---|:---:|:---:|:---:|:---:|:---:|",
        _summarize_bets([x for x in all_recs if x["date"] < STAR_ONLY_START and x["bucket"] == "Official"], "Official (Nov 24–Dec 2)"),
        _summarize_bets([x for x in all_recs if x["date"] >= STAR_ONLY_START and x["bucket"] == "Official"], "Official (Dec 3+)"),
        _summarize_bets([x for x in all_recs if x["date"] >= STAR_ONLY_START and x["bucket"] == "Missed +3%+"], "Missed +3%+ EV (Dec 3+)"),
        _summarize_bets([x for x in all_recs if x["date"] >= STAR_ONLY_START and x["bucket"] == "Slight +0-3%"], "Slight +0–3% EV (Dec 3+)"),
        _summarize_bets([x for x in all_recs if x["date"] >= STAR_ONLY_START and x["bucket"] == "-EV Pass"], "Skipped -EV (Dec 3+)"),
        "",
    ]

    ver_recs = [x for x in all_recs if x["verified"]]
    pos_ev = [x for x in ver_recs if x["ev"] is not None and x["ev"] >= 0.0]

    lines += [
        "### B. All Verified Games (Since 2026-11-24) — Probability, Odds & Catalyst Splits",
        "| Slice | Record | Win % | Units | ROI | 95% Boot CI (ROI) |",
        "|:---|:---:|:---:|:---:|:---:|:---:|",
        _summarize_bets([x for x in pos_ev if x["prob"] < 0.50], "+EV & Prob < 50% (Dogs)"),
        _summarize_bets([x for x in pos_ev if 0.50 <= x["prob"] < 0.55], "+EV & Prob 50–55%"),
        _summarize_bets([x for x in pos_ev if 0.55 <= x["prob"] < 0.58], "+EV & Prob 55–58%"),
        _summarize_bets([x for x in pos_ev if x["prob"] >= 0.58], "+EV & Prob 58%+"),
        _summarize_bets([x for x in pos_ev if x["odds"] is not None and x["odds"] < 0], "+EV Favorites (< 0 odds)"),
        _summarize_bets([x for x in pos_ev if x["odds"] is not None and x["odds"] >= 100], "+EV Underdogs (+100+)"),
        _summarize_bets([x for x in pos_ev if x["g_edge"] < 0.30], "+EV & Goal Edge < 0.30"),
        _summarize_bets([x for x in pos_ev if x["g_edge"] >= 0.30], "+EV & Goal Edge >= 0.30"),
        _summarize_bets([x for x in pos_ev if x["cat"] < 0.25], "+EV Pure xG (|Δ|<0.25)"),
        _summarize_bets([x for x in pos_ev if x["cat"] >= 0.25], "+EV Catalyst (|Δ|>=0.25)"),
        _summarize_bets([x for x in pos_ev if x["is_over"]], "+EV OVER side"),
        _summarize_bets([x for x in pos_ev if not x["is_over"]], "+EV UNDER side"),
        "",
    ]
    return lines


def _audit_exchange():
    lines = ["## 3. Exchange Audit (`data/graded_exchange.csv` — Risk 1u)", ""]
    ex_path = os.path.join(config.DATA_DIR, "graded_exchange.csv")
    if not os.path.exists(ex_path):
        return lines + ["- *No graded_exchange.csv found.*\n"]

    df = pd.read_csv(ex_path)
    y_col = "settlement_total_goals" if "settlement_total_goals" in df.columns else "actual_total_goals"
    recs = []
    for _, r in df.iterrows():
        pick = str(r.get("trigger_pick") or r.get("ex_pick") or "").strip().upper()
        y = pd.to_numeric(r.get(y_col), errors="coerce")
        cost = pd.to_numeric(r.get("trigger_eff_cost") or r.get("ex_eff_cost"), errors="coerce")
        fair = pd.to_numeric(r.get("trigger_fair_prob") or r.get("ex_fair_prob"), errors="coerce")
        edge = pd.to_numeric(r.get("trigger_edge") or r.get("ex_edge"), errors="coerce")
        if not pick.startswith(("OVER ", "UNDER ")) or pd.isna(y) or pd.isna(cost):
            continue
        c = float(cost)
        if c <= 0.0 or c >= 1.0:
            continue
        res = grade_pick_outcome(pick, float(y))
        if res is None:
            continue
        u = ((1.0 - c) / c) if res == "W" else (-1.0 if res == "L" else 0.0)
        side, line_s = pick.split(" ", 1)
        recs.append({
            "pick": pick,
            "side": side,
            "line": float(line_s),
            "cost": c,
            "fair": float(fair) if pd.notna(fair) else np.nan,
            "edge": float(edge) if pd.notna(edge) else (float(fair) - c if pd.notna(fair) else np.nan),
            "y_win": 1.0 if res == "W" else 0.0,
            "res": res,
            "u": u,
            "venue": str(r.get("trigger_venue") or r.get("ex_venue") or ""),
        })

    if not recs:
        return lines + ["- *No valid exchange records.*\n"]

    edf = pd.DataFrame(recs)
    valid_f = edf.dropna(subset=["fair"])
    avg_c = float(edf["cost"].mean())
    avg_f = float(valid_f["fair"].mean()) if not valid_f.empty else np.nan
    avg_w = float(edf["y_win"].mean())
    b_ex = _brier(valid_f["y_win"].values, valid_f["fair"].values) if not valid_f.empty else np.nan
    b_c = _brier(edf["y_win"].values, edf["cost"].values)

    lines += [
        f"- **Total Plays:** `{len(edf)}` | **Actual Hit %:** **`{avg_w*100:.1f}%`** | **Avg Cost:** `{avg_c*100:.1f}¢` | **Avg Fair Prob:** `{avg_f*100:.1f}¢` | **Calib Gap (Act - Fair):** **`{(avg_w - avg_f)*100:+.1f}%`**",
        f"- **Brier Score:** Model Fair `{b_ex:.5f}` vs. Exchange Ask `{b_c:.5f}` (`{'Model Wins' if b_ex < b_c else 'Market Ask Wins'}`)",
        "",
        "### A. Breakdown by Cost, Line, Side & Edge",
        "| Slice | Record | Win % | Units | ROI | 95% Boot CI (ROI) |",
        "|:---|:---:|:---:|:---:|:---:|:---:|",
        _summarize_bets(recs, "All Exchange Plays"),
        _summarize_bets([x for x in recs if x["cost"] < 0.40], "Cost < 40¢"),
        _summarize_bets([x for x in recs if 0.40 <= x["cost"] < 0.45], "Cost 40–44¢"),
        _summarize_bets([x for x in recs if 0.45 <= x["cost"] < 0.50], "Cost 45–49¢"),
        _summarize_bets([x for x in recs if x["cost"] >= 0.50], "Cost >= 50¢"),
        _summarize_bets([x for x in recs if x["line"] in (4.5, 7.5)], "Alt Lines (4.5 / 7.5)"),
        _summarize_bets([x for x in recs if x["line"] in (5.5, 6.5)], "Core Lines (5.5 / 6.5)"),
        _summarize_bets([x for x in recs if x["side"] == "OVER" and x["line"] == 6.5], "OVER 6.5"),
        _summarize_bets([x for x in recs if x["side"] == "UNDER" and x["line"] == 6.5], "UNDER 6.5"),
        _summarize_bets([x for x in recs if x["side"] == "UNDER" and x["line"] == 5.5], "UNDER 5.5"),
        _summarize_bets([x for x in recs if x["side"] == "OVER" and x["line"] == 5.5], "OVER 5.5"),
        _summarize_bets([x for x in recs if x["side"] == "OVER" and x["line"] == 7.5], "OVER 7.5"),
        _summarize_bets([x for x in recs if pd.notna(x["edge"]) and x["edge"] < 0.06], "Edge 4.0–5.9¢"),
        _summarize_bets([x for x in recs if pd.notna(x["edge"]) and 0.06 <= x["edge"] < 0.075], "Edge 6.0–7.4¢"),
        _summarize_bets([x for x in recs if pd.notna(x["edge"]) and x["edge"] >= 0.075], "Edge >= 7.5¢"),
        "",
        "### B. Counterfactual Rule Checks (Flagging Overfitting Risk)",
        "| Filter Candidate | Record | Win % | Units | ROI | 95% Boot CI (ROI) |",
        "|:---|:---:|:---:|:---:|:---:|:---:|",
        _summarize_bets([x for x in recs if x["cost"] >= 0.40], "cost >= 40¢"),
        _summarize_bets([x for x in recs if x["cost"] >= 0.45], "cost >= 45¢"),
        _summarize_bets([x for x in recs if x["cost"] >= 0.50], "cost >= 50¢"),
        _summarize_bets([x for x in recs if x["line"] in (5.5, 6.5) and x["cost"] >= 0.45], "5.5/6.5 & cost >= 45¢"),
        _summarize_bets([x for x in recs if pd.notna(x["edge"]) and x["edge"] >= 0.06], "edge >= 6.0¢"),
        _summarize_bets([x for x in recs if pd.notna(x["edge"]) and x["edge"] >= 0.07], "edge >= 7.0¢"),
        "",
    ]

    # Calibration table by cost bucket
    lines += [
        "### C. Exchange Calibration by Cost Bucket",
        "| Cost Bucket | Plays | Avg Cost | Avg Fair | Actual Hit % | Gap (Act - Fair) |",
        "|:---|---:|---:|---:|---:|---:|",
    ]
    for lbl, mask in (
        ("< 40¢", edf["cost"] < 0.40),
        ("40–44¢", (edf["cost"] >= 0.40) & (edf["cost"] < 0.45)),
        ("45–49¢", (edf["cost"] >= 0.45) & (edf["cost"] < 0.50)),
        (">= 50¢", edf["cost"] >= 0.50),
    ):
        sub = edf[mask]
        if sub.empty:
            continue
        lines.append(
            f"| {lbl} | {len(sub)} | {sub['cost'].mean()*100:.1f}¢ | {sub['fair'].mean()*100:.1f}¢ | {sub['y_win'].mean()*100:.1f}% | {(sub['y_win'].mean()-sub['fair'].mean())*100:+.1f}% |"
        )
    lines.append("")
    return lines


def _audit_goalie_timing():
    lines = ["## 4. Goalie Switch Rate by Lead Time (`dfo_snapshots.csv`)", ""]
    dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
    sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
    if not (os.path.exists(dfo_path) and os.path.exists(sched_path)):
        return lines + ["- *Missing dfo_snapshots.csv or schedule.csv.*\n"]

    dfo = pd.read_csv(dfo_path)
    sched = pd.read_csv(sched_path)
    dfo["retrieved_dt"] = pd.to_datetime(dfo["retrieved_at_utc"], utc=True, errors="coerce")
    dfo["gd"] = dfo["game_date"].astype(str).str[:10]
    dfo["name_norm"] = dfo["goalie_name"].apply(normalize_goalie_name)
    dfo["status_up"] = dfo["status"].astype(str).str.strip().str.upper()
    dfo = dfo.dropna(subset=["retrieved_dt"])

    now_utc = datetime.now(timezone.utc)
    sched["start_dt"] = pd.to_datetime(sched["start_time_utc"], utc=True, errors="coerce")
    sched["gd"] = sched["game_date"].astype(str).str[:10]
    past = sched[(sched["start_dt"].notna()) & (sched["start_dt"] <= now_utc) & (sched["gd"] >= "2026-11-01")].copy()
    if past.empty:
        return lines + ["- *No completed games matched.*\n"]

    # Index DFO rows by (gd, team) for fast lookup
    grouped = {}
    for (gd, tm), gdf in dfo.groupby(["gd", "team"]):
        grouped[(gd, tm)] = gdf.sort_values("retrieved_dt")

    leads = [360, 240, 180, 120, 90, 60]
    stats = {ld: {"CONFIRMED": [0, 0], "PROJECTED": [0, 0]} for ld in leads}

    for _, g in past.iterrows():
        gd = g["gd"]
        st_dt = g["start_dt"]
        for tm in (g["away_team"], g["home_team"]):
            gdf = grouped.get((gd, tm))
            if gdf is None or gdf.empty:
                continue
            pre = gdf[(gdf["retrieved_dt"] < st_dt) & (gdf["name_norm"] != "unknown") & (gdf["status_up"].isin(["CONFIRMED", "PROJECTED"]))]
            if pre.empty:
                continue
            final_name = str(pre.iloc[-1]["name_norm"])
            for ld in leads:
                cutoff = st_dt - timedelta(minutes=ld)
                snap = pre[pre["retrieved_dt"] <= cutoff]
                if snap.empty:
                    continue
                last = snap.iloc[-1]
                st_lbl = str(last["status_up"])
                if st_lbl in ("CONFIRMED", "PROJECTED"):
                    stats[ld][st_lbl][1] += 1
                    if str(last["name_norm"]) != final_name:
                        stats[ld][st_lbl][0] += 1

    lines += [
        "| Lead Time Before Drop | `CONFIRMED` Switch Rate | `PROJECTED` Switch Rate |",
        "|:---|:---:|:---:|",
    ]
    for ld in leads:
        cs, cn = stats[ld]["CONFIRMED"]
        ps, pn = stats[ld]["PROJECTED"]
        c_str = f"{cs}/{cn} ({cs/cn*100:.1f}%)" if cn else "—"
        p_str = f"{ps}/{pn} ({ps/pn*100:.1f}%)" if pn else "—"
        lines.append(f"| **T-{ld}m** ({ld/60:.1f}h) | {c_str} | {p_str} |")
    lines.append("")
    return lines


def run_empirical_audit():
    gp_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    gp = pd.read_csv(gp_path)
    base_pmf = _load_base_pmf()

    lines = [
        "# Post-44 Empirical R&D Audit (v4.2 Dual-Track)", "",
        f"*Run Time (UTC): {config.get_utc_timestamp()}*",
        f"- **Graded Predictions Loaded:** {len(gp)} (v2 since {V2_START_DATE}: {(gp['game_date'].astype(str) >= V2_START_DATE).sum()} | Star-Only since {STAR_ONLY_START}: {(gp['game_date'].astype(str) >= STAR_ONLY_START).sum()})",
        "",
    ]
    lines.extend(_audit_alpha(gp, base_pmf))
    lines.extend(_audit_sportsbook(gp))
    lines.extend(_audit_exchange())
    lines.extend(_audit_goalie_timing())

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_empirical_audit())
