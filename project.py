# project.py
import os
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from sklearn.linear_model import Ridge
import config
from goalies import (
    fetch_and_build_goalie_ratings,
    get_goalie_delta,
    is_goalie_matched,
    write_goalie_misses,
)
from market_lines import american_to_implied_prob, fetch_market_quotes
from prediction_markets import (
    ALLOWED_TOTAL_LINES,
    CORE_EXCHANGE_LINES,
    fetch_prediction_market_books,
    select_best_exchange_play,
)
from skaters import fetch_and_build_skater_data, get_game_skater_delta

MAX_GOALS = 15
RIDGE_ALPHA = 10.0
GOALIE_TRANSFER_WEIGHT = 1.00
MARKET_MODEL_ALPHA = 0.85
MIN_STRAIGHT_EDGE = 0.30
MIN_STRAIGHT_PROB = 0.555
MIN_EV_PROB_BUFFER = 0.020
MIN_EXCHANGE_TAKE_EDGE = 0.04
EXCHANGE_MIN_COST = 0.45
PRE_DROP_LOCK_MINS = 90.0
CONFIRMED_LOCK_MINS = 180.0
EX_QUOTES_PATH = os.path.join(config.DATA_DIR, "exchange_latest_quotes.csv")
EX_QUOTE_COLS = [
    "date", "game_id", "away", "home", "line", "goalies_verified",
    "fair_total_final", "m_over", "mkt_mid", "blend_over",
    "poly_bid", "poly_ask", "poly_liq", "kalshi_bid", "kalshi_ask",
    "kalshi_vol", "projection_timestamp"
]


def _is_verified_starter(goalie_str):
    if not goalie_str or "(" not in goalie_str:
        return False, "", "UNKNOWN"
    name, rest = goalie_str.split("(", 1)
    name = name.strip()
    status = rest.replace(")", "").strip().upper()
    ok = status in ("CONFIRMED", "PROJECTED") and bool(name) and name.upper() != "UNKNOWN"
    return ok, name, status


def build_base_pmf(totals):
    k = np.clip(np.asarray(totals).astype(int), 0, MAX_GOALS)
    pmf = np.bincount(k, minlength=MAX_GOALS + 1).astype(float)
    pmf += 0.5
    return pmf / pmf.sum()


def tilt_pmf_to_mean(base_pmf, target_mean):
    g = np.arange(len(base_pmf))
    centered = g - float(g @ base_pmf)

    def mean_at(t):
        w = base_pmf * np.exp(t * centered)
        w /= w.sum()
        return float(w @ g)

    t = brentq(lambda x: mean_at(x) - target_mean, -3.0, 3.0)
    w = base_pmf * np.exp(t * centered)
    return w / w.sum()


def get_nhl_empirical_probs(pmf, line):
    if float(line).is_integer():
        k = int(line)
        p_push = float(pmf[k]) if k < len(pmf) else 0.0
        p_under = float(pmf[:k].sum())
        p_over = float(pmf[k + 1:].sum())
    else:
        k = int(np.floor(line))
        p_push = 0.0
        p_under = float(pmf[:k + 1].sum())
        p_over = float(pmf[k + 1:].sum())
    return round(p_over, 4), round(p_under, 4), round(p_push, 4)


def determine_official_call(
    fair_total, book_line, book_over_pct, book_under_pct,
    over_odds, under_odds, confirmed, within_lock_window=True
):
    if pd.isna(book_line):
        if not confirmed:
            return "PASS", "⏳ Pending Goalies", 0.0
        return "PASS", "➖ No Market Line", 0.0

    bk = float(book_line)
    fair = float(fair_total)

    if not confirmed:
        diff = fair - bk
        if diff >= 0.40:
            return "PASS", f"⏳ Pending (Lean O{bk:.1f})", float(book_over_pct)
        if diff <= -0.40:
            return "PASS", f"⏳ Pending (Lean U{bk:.1f})", float(book_under_pct)
        return "PASS", "⏳ Pending Goalies", 0.0

    be_over = american_to_implied_prob(over_odds)
    be_under = american_to_implied_prob(under_odds)

    req_over = max(MIN_STRAIGHT_PROB, be_over + MIN_EV_PROB_BUFFER) if be_over is not None else MIN_STRAIGHT_PROB
    req_under = max(MIN_STRAIGHT_PROB, be_under + MIN_EV_PROB_BUFFER) if be_under is not None else MIN_STRAIGHT_PROB

    line_str = f"{bk:.1f}"
    if float(book_over_pct) >= req_over and (fair - bk) >= MIN_STRAIGHT_EDGE:
        if not within_lock_window:
            return "PASS", f"⏰ Early Value (O{line_str} {round(float(book_over_pct) * 100)}%)", float(book_over_pct)
        return f"OVER {line_str}", f"🔥 Over {line_str} ({round(float(book_over_pct) * 100)}%)", float(book_over_pct)
    if float(book_under_pct) >= req_under and (bk - fair) >= MIN_STRAIGHT_EDGE:
        if not within_lock_window:
            return "PASS", f"⏰ Early Value (U{line_str} {round(float(book_under_pct) * 100)}%)", float(book_under_pct)
        return f"UNDER {line_str}", f"🧊 Under {line_str} ({round(float(book_under_pct) * 100)}%)", float(book_under_pct)

    return "PASS", f"➖ Pass ({fair:.2f} vs {line_str})", 0.0


def _current_nhl_season(date_str):
    dt = pd.to_datetime(date_str)
    return dt.year if dt.month >= 9 else dt.year - 1


def generate_projections():
    try:
        out_path = os.path.join(config.DATA_DIR, "projections.csv")
        prev_proj_map = {}
        if os.path.exists(out_path):
            try:
                prev_df = pd.read_csv(out_path, dtype={"game_id": str})
                if "fair_total_final" in prev_df.columns and "ex_pick" in prev_df.columns:
                    for _, pr in prev_df.iterrows():
                        prev_proj_map[str(pr["game_id"])] = pr.to_dict()
            except Exception:
                prev_proj_map = {}

        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
        df_feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))

        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        dfo_full = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()

        goalie_ratings = fetch_and_build_goalie_ratings()
        skater_map, injuries_by_team = fetch_and_build_skater_data()

        features = [
            "away_proj_fxGF", "home_proj_fxGF", "away_proj_fxGA", "home_proj_fxGA",
            "away_proj_sp_fxGF", "home_proj_sp_fxGF", "away_proj_sp_fxGA", "home_proj_sp_fxGA",
            "away_proj_hdGF", "home_proj_hdGF", "away_proj_hdGA", "home_proj_hdGA"
        ]
        post_features = [
            "away_post_proj_fxGF", "home_post_proj_fxGF", "away_post_proj_fxGA", "home_post_proj_fxGA",
            "away_post_proj_sp_fxGF", "home_post_proj_sp_fxGF", "away_post_proj_sp_fxGA", "home_post_proj_sp_fxGA",
            "away_post_proj_hdGF", "home_post_proj_hdGF", "away_post_proj_hdGA", "home_post_proj_hdGA"
        ]
        post_ewm_features = [
            "away_post_ewm_fxGF", "home_post_ewm_fxGF", "away_post_ewm_fxGA", "home_post_ewm_fxGA",
            "away_post_ewm_sp_fxGF", "home_post_ewm_sp_fxGF", "away_post_ewm_sp_fxGA", "home_post_ewm_sp_fxGA",
            "away_post_ewm_hdGF", "home_post_ewm_hdGF", "away_post_ewm_hdGA", "home_post_ewm_hdGA"
        ]

        now_utc = datetime.now(timezone.utc)
        today = config.get_nhl_date(now=now_utc)
        current_season = _current_nhl_season(today)
        target_col = "sportsbook_total_goals" if "sportsbook_total_goals" in df_feat.columns else "actual_total_goals"

        clean_df = df_feat[(df_feat["season"] >= 2021) & (df_feat["game_date"] < today)].dropna(
            subset=features + [target_col, "away_goals", "home_goals"]
        )
        if clean_df.empty:
            clean_df = df_feat[df_feat["game_date"] < today].dropna(subset=features + [target_col, "away_goals", "home_goals"])

        X = clean_df[features]
        y = clean_df[target_col]
        model = Ridge(alpha=RIDGE_ALPHA)
        model.fit(X, y)
        base_pmf = build_base_pmf(y)

        away_split_model = Ridge(alpha=RIDGE_ALPHA).fit(X, clean_df["away_goals"])
        home_split_model = Ridge(alpha=RIDGE_ALPHA).fit(X, clean_df["home_goals"])

        completed_features = df_feat[df_feat["game_date"] < today].sort_values("game_date")
        season_games = completed_features[completed_features["season"] == current_season]
        team_gp_map = {}
        for col in ("away_team", "home_team"):
            for t, cnt in season_games[col].value_counts().items():
                team_gp_map[t] = team_gp_map.get(t, 0) + int(cnt)

        sched["game_date"] = pd.to_datetime(sched["game_date"]).dt.strftime("%Y-%m-%d")
        target_games = sched[sched["game_date"] >= today]

        market_quotes = fetch_market_quotes(target_games["game_date"].unique())

        upcoming_keys = []
        for _, g in target_games.iterrows():
            st = pd.to_datetime(g.get("start_time_utc"), utc=True, errors="coerce")
            if pd.isna(st) or now_utc < st:
                upcoming_keys.append((str(g["game_date"]), str(g["away_team"]), str(g["home_team"])))
        exchange_books = fetch_prediction_market_books(upcoming_keys) if upcoming_keys else {}

        unique_teams = np.unique(sched[["away_team", "home_team"]].values)
        team_states = {}
        for team in unique_teams:
            th = completed_features[(completed_features["away_team"] == team) | (completed_features["home_team"] == team)]
            if not th.empty:
                last_g = th.iloc[-1]
                same_season = int(last_g["season"]) >= current_season
                src = post_features if same_season else post_ewm_features
                if last_g["away_team"] == team:
                    team_states[team] = {
                        "proj_xGF": last_g.get(src[0], last_g[features[0]]),
                        "proj_xGA": last_g.get(src[2], last_g[features[2]]),
                        "proj_sp_fxGF": last_g.get(src[4], last_g[features[4]]),
                        "proj_sp_fxGA": last_g.get(src[6], last_g[features[6]]),
                        "proj_hdGF": last_g.get(src[8], last_g[features[8]]),
                        "proj_hdGA": last_g.get(src[10], last_g[features[10]]),
                    }
                else:
                    team_states[team] = {
                        "proj_xGF": last_g.get(src[1], last_g[features[1]]),
                        "proj_xGA": last_g.get(src[3], last_g[features[3]]),
                        "proj_sp_fxGF": last_g.get(src[5], last_g[features[5]]),
                        "proj_sp_fxGA": last_g.get(src[7], last_g[features[7]]),
                        "proj_hdGF": last_g.get(src[9], last_g[features[9]]),
                        "proj_hdGA": last_g.get(src[11], last_g[features[11]]),
                    }
            else:
                team_states[team] = {
                    "proj_xGF": float(clean_df[features[0]].mean()),
                    "proj_xGA": float(clean_df[features[2]].mean()),
                    "proj_sp_fxGF": float(clean_df[features[4]].mean()),
                    "proj_sp_fxGA": float(clean_df[features[6]].mean()),
                    "proj_hdGF": float(clean_df[features[8]].mean()),
                    "proj_hdGA": float(clean_df[features[10]].mean()),
                }

        projections = []
        ex_quote_rows = []
        goalie_misses = []
        pred_timestamp = config.get_utc_timestamp()

        if not dfo_full.empty:
            dfo_full = dfo_full.copy()
            dfo_full["retrieved_dt"] = pd.to_datetime(dfo_full["retrieved_at_utc"], utc=True)

        for _, game in target_games.iterrows():
            away = game["away_team"]
            home = game["home_team"]
            game_id = str(game["game_id"])
            date = str(game["game_date"])

            try:
                scheduled_start = pd.to_datetime(game["start_time_utc"], utc=True)
            except Exception:
                scheduled_start = pd.to_datetime(now_utc, utc=True)

            if pd.notna(scheduled_start) and now_utc >= scheduled_start and game_id in prev_proj_map:
                projections.append(prev_proj_map[game_id])
                continue

            mins_to_start = (scheduled_start - now_utc).total_seconds() / 60.0 if pd.notna(scheduled_start) else 999.0

            dfo = dfo_full[dfo_full["retrieved_dt"] < scheduled_start].copy() if not dfo_full.empty else dfo_full

            away_state = team_states[away]
            home_state = team_states[home]

            X_pred = pd.DataFrame([{
                features[0]: away_state["proj_xGF"],
                features[1]: home_state["proj_xGF"],
                features[2]: away_state["proj_xGA"],
                features[3]: home_state["proj_xGA"],
                features[4]: away_state["proj_sp_fxGF"],
                features[5]: home_state["proj_sp_fxGF"],
                features[6]: away_state["proj_sp_fxGA"],
                features[7]: home_state["proj_sp_fxGA"],
                features[8]: away_state["proj_hdGF"],
                features[9]: home_state["proj_hdGF"],
                features[10]: away_state["proj_hdGA"],
                features[11]: home_state["proj_hdGA"],
            }])

            fair_total_xg = round(float(model.predict(X_pred)[0]), 2)
            pmf_base = tilt_pmf_to_mean(base_pmf, fair_total_xg)
            p_o55_xg, p_u55_xg, _ = get_nhl_empirical_probs(pmf_base, 5.5)
            p_o65_xg, p_u65_xg, _ = get_nhl_empirical_probs(pmf_base, 6.5)

            g_away, g_home = "UNKNOWN", "UNKNOWN"
            if not dfo.empty and "game_date" in dfo.columns:
                dfo["game_date_str"] = dfo["game_date"].astype(str)
                dfo_away = dfo[(dfo["team"] == away) & (dfo["game_date_str"] == date)].sort_values("retrieved_at_utc").tail(1)
                dfo_home = dfo[(dfo["team"] == home) & (dfo["game_date_str"] == date)].sort_values("retrieved_at_utc").tail(1)
                if not dfo_away.empty:
                    g_away = f"{dfo_away['goalie_name'].values[0]} ({dfo_away['status'].values[0]})"
                if not dfo_home.empty:
                    g_home = f"{dfo_home['goalie_name'].values[0]} ({dfo_home['status'].values[0]})"

            a_ok, a_name, a_status = _is_verified_starter(g_away)
            h_ok, h_name, h_status = _is_verified_starter(g_home)
            goalies_verified = a_ok and h_ok

            both_confirmed = goalies_verified and a_status == "CONFIRMED" and h_status == "CONFIRMED"
            lock_limit = CONFIRMED_LOCK_MINS if both_confirmed else PRE_DROP_LOCK_MINS
            within_lock_window = (0.0 < mins_to_start <= lock_limit)

            if goalie_ratings:
                if a_ok and not is_goalie_matched(a_name, goalie_ratings):
                    goalie_misses.append({"game_date": date, "team": away, "dfo_name": a_name, "status": a_status, "reason": "not_in_mp_ratings"})
                if h_ok and not is_goalie_matched(h_name, goalie_ratings):
                    goalie_misses.append({"game_date": date, "team": home, "dfo_name": h_name, "status": h_status, "reason": "not_in_mp_ratings"})

            a_gsax, h_gsax, _ = get_goalie_delta(g_away, g_home, goalie_ratings)

            pred_a = max(0.5, float(away_split_model.predict(X_pred)[0]))
            pred_h = max(0.5, float(home_split_model.predict(X_pred)[0]))
            a_share = pred_a / (pred_a + pred_h)

            base_away_score = max(0.5, fair_total_xg * a_share)
            base_home_score = max(0.5, fair_total_xg - base_away_score)

            if goalies_verified:
                active_away_score = max(0.5, base_away_score - (h_gsax * GOALIE_TRANSFER_WEIGHT))
                active_home_score = max(0.5, base_home_score - (a_gsax * GOALIE_TRANSFER_WEIGHT))
                fair_total_goalie = round(active_away_score + active_home_score, 2)
                active_delta = round(fair_total_xg - fair_total_goalie, 3)
            else:
                active_away_score = base_away_score
                active_home_score = base_home_score
                fair_total_goalie = fair_total_xg
                active_delta = 0.0

            pmf_goalie = tilt_pmf_to_mean(base_pmf, fair_total_goalie)
            p_o55_g, p_u55_g, _ = get_nhl_empirical_probs(pmf_goalie, 5.5)
            p_o65_g, p_u65_g, _ = get_nhl_empirical_probs(pmf_goalie, 6.5)

            skater_delta, skater_notes = get_game_skater_delta(
                away, home, skater_map, team_gp_map, injuries_by_team
            )
            fair_total_final = round(max(2.5, fair_total_goalie + skater_delta), 2)

            if abs(skater_delta) > 0:
                g_sum = active_away_score + active_home_score
                final_a_share = (active_away_score / g_sum) if g_sum > 0 else 0.5
                final_away_score = max(0.5, fair_total_final * final_a_share)
                final_home_score = max(0.5, fair_total_final - final_away_score)
            else:
                final_away_score = active_away_score
                final_home_score = active_home_score

            pmf_final = tilt_pmf_to_mean(base_pmf, fair_total_final)
            p_o55_f, p_u55_f, _ = get_nhl_empirical_probs(pmf_final, 5.5)
            p_o65_f, p_u65_f, _ = get_nhl_empirical_probs(pmf_final, 6.5)

            quote = market_quotes.get((date, away, home), {})
            book_line = quote.get("book_line", np.nan)
            over_odds = quote.get("over_odds")
            under_odds = quote.get("under_odds")

            if pd.notna(book_line):
                bk_f = float(book_line)
                p_o_mod, p_u_mod, _ = get_nhl_empirical_probs(pmf_final, bk_f)
                dec_mod = p_o_mod + p_u_mod
                m_over = (p_o_mod / dec_mod) if dec_mod > 0 else 0.5

                imp_o = american_to_implied_prob(over_odds)
                imp_u = american_to_implied_prob(under_odds)
                if imp_o is not None and imp_u is not None and (imp_o + imp_u) > 0:
                    mkt_over = imp_o / (imp_o + imp_u)
                    book_over_pct = round(MARKET_MODEL_ALPHA * m_over + (1.0 - MARKET_MODEL_ALPHA) * mkt_over, 4)
                    book_under_pct = round(1.0 - book_over_pct, 4)
                else:
                    fair_post = round(MARKET_MODEL_ALPHA * fair_total_final + (1.0 - MARKET_MODEL_ALPHA) * bk_f, 3)
                    pmf_post = tilt_pmf_to_mean(base_pmf, fair_post)
                    b_over, b_under, _ = get_nhl_empirical_probs(pmf_post, bk_f)
                    decisive = b_over + b_under
                    book_over_pct = round(b_over / decisive, 4) if decisive > 0 else 0.5
                    book_under_pct = round(b_under / decisive, 4) if decisive > 0 else 0.5
                market_edge = round(fair_total_final - bk_f, 2)
            else:
                book_over_pct, book_under_pct, market_edge = np.nan, np.nan, np.nan

            official_pick, call_display, pick_prob = determine_official_call(
                fair_total_final, book_line, book_over_pct, book_under_pct,
                over_odds, under_odds, goalies_verified, within_lock_window=within_lock_window
            )

            game_books = exchange_books.get((date, away, home))
            if game_books and (pd.isna(scheduled_start) or now_utc < scheduled_start):
                p_map = game_books.get("poly", {})
                k_map = game_books.get("kalshi", {})
                for lv in CORE_EXCHANGE_LINES:
                    p_info = p_map.get(lv)
                    k_info = k_map.get(lv)
                    if not p_info and not k_info:
                        continue
                    m_ov = get_nhl_empirical_probs(pmf_final, lv)[0]
                    mids = [x["mid"] for x in (p_info, k_info) if x]
                    mkt_mid = float(np.mean(mids))
                    blend_ov = MARKET_MODEL_ALPHA * m_ov + (1.0 - MARKET_MODEL_ALPHA) * mkt_mid
                    ex_quote_rows.append({
                        "date": date, "game_id": game_id, "away": away, "home": home,
                        "line": lv, "goalies_verified": goalies_verified,
                        "fair_total_final": fair_total_final,
                        "m_over": round(m_ov, 4), "mkt_mid": round(mkt_mid, 4), "blend_over": round(blend_ov, 4),
                        "poly_bid": p_info["bid"] if p_info else np.nan,
                        "poly_ask": p_info["ask"] if p_info else np.nan,
                        "poly_liq": p_info.get("liq", 0.0) if p_info else np.nan,
                        "kalshi_bid": k_info["bid"] if k_info else np.nan,
                        "kalshi_ask": k_info["ask"] if k_info else np.nan,
                        "kalshi_vol": k_info.get("vol", 0.0) if k_info else np.nan,
                        "projection_timestamp": pred_timestamp,
                    })

            ex_best = None
            if goalies_verified and within_lock_window:
                m_probs = {lv: get_nhl_empirical_probs(pmf_final, lv)[0] for lv in ALLOWED_TOTAL_LINES}
                ex_best = select_best_exchange_play(
                    m_probs,
                    game_books,
                    market_alpha=MARKET_MODEL_ALPHA,
                    min_take_edge=MIN_EXCHANGE_TAKE_EDGE,
                    min_cost=EXCHANGE_MIN_COST,
                    allowed_lines=CORE_EXCHANGE_LINES,
                )

            expected_score_str = f"{away} {final_away_score:.2f} - {home} {final_home_score:.2f}"

            row = {
                "date": date,
                "game_id": game_id,
                "away": away,
                "home": home,
                "away_goalie": g_away,
                "home_goalie": g_home,
                "goalies_verified": goalies_verified,
                "away_gsax": a_gsax,
                "home_gsax": h_gsax,
                "net_goalie_delta": active_delta,
                "skater_delta": skater_delta,
                "skater_notes": skater_notes,
                "fair_total": fair_total_xg,
                "fair_total_goalie": fair_total_goalie,
                "fair_total_final": fair_total_final,
                "book_line": book_line,
                "over_odds": over_odds if over_odds is not None else np.nan,
                "under_odds": under_odds if under_odds is not None else np.nan,
                "market_edge": market_edge,
                "book_over_pct": book_over_pct,
                "book_under_pct": book_under_pct,
                "over_55_pct": p_o55_xg,
                "under_55_pct": p_u55_xg,
                "over_65_pct": p_o65_xg,
                "under_65_pct": p_u65_xg,
                "over_55_goalie_pct": p_o55_g,
                "under_55_goalie_pct": p_u55_g,
                "over_65_goalie_pct": p_o65_g,
                "under_65_goalie_pct": p_u65_g,
                "over_55_final_pct": p_o55_f,
                "under_55_final_pct": p_u55_f,
                "over_65_final_pct": p_o65_f,
                "under_65_final_pct": p_u65_f,
                "official_pick": official_pick,
                "call_display": call_display,
                "pick_prob": pick_prob,
                "ex_venue": ex_best["ex_venue"] if ex_best else "",
                "ex_pick": ex_best["ex_pick"] if ex_best else "",
                "ex_line": ex_best["ex_line"] if ex_best else np.nan,
                "ex_price": ex_best["ex_price"] if ex_best else np.nan,
                "ex_fee": ex_best["ex_fee"] if ex_best else np.nan,
                "ex_eff_cost": ex_best["ex_eff_cost"] if ex_best else np.nan,
                "ex_fair_prob": ex_best["ex_fair_prob"] if ex_best else np.nan,
                "ex_edge": ex_best["ex_edge"] if ex_best else np.nan,
                "expected_score": expected_score_str,
                "projection_timestamp": pred_timestamp
            }
            projections.append(row)

        write_goalie_misses(goalie_misses)
        pd.DataFrame(ex_quote_rows, columns=EX_QUOTE_COLS).to_csv(EX_QUOTES_PATH, index=False)

        if projections:
            df_proj = pd.DataFrame(projections)
            df_proj.to_csv(out_path, index=False)
            return {"status": "GREEN", "games_projected": len(projections), "error": ""}

        return {"status": "YELLOW", "games_projected": 0, "error": "No games scheduled"}

    except Exception as e:
        return {"status": "RED", "games_projected": 0, "error": str(e)}


if __name__ == "__main__":
    print(generate_projections())
