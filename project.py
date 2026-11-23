# project.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from scipy.optimize import brentq
import os
import config
from datetime import datetime, timezone, timedelta
from goalies import fetch_and_build_goalie_ratings, get_goalie_delta
from market_lines import fetch_market_lines

MAX_GOALS = 15
GOALIE_TRANSFER_WEIGHT = 0.40
MIN_STRAIGHT_EDGE = 0.30       # Calibrated 0.30 goal discrepancy over market line
MIN_STRAIGHT_PROB = 0.555      # 55.5% minimum win probability for straight plays
MIN_ALT_OVER_PROB = 0.595      # 59.5% minimum probability to justify Alt 5.5 juice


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


def determine_official_call(fair_total, book_line, o55, u65, confirmed):
    """
    Calibrated Decision Engine:
    - Straight plays require >= 0.30 goal edge & >= 55.5% prob.
    - Alt Over 5.5 requires >= 59.5% prob against a 6.5 book line.
    - Unconfirmed games are tagged as Pending, never raw PASS.
    """
    if pd.isna(book_line):
        if not confirmed:
            return "PASS", "⏳ Pending Goalies", 0.0
        if o55 >= 0.58:
            return "OVER 5.5", f"🔥 Over 5.5 ({round(o55*100)}%)", o55
        elif u65 >= 0.58:
            return "UNDER 6.5", f"🧊 Under 6.5 ({round(u65*100)}%)", u65
        return "PASS", "➖ Pass (Toss-Up)", 0.0

    bk = float(book_line)
    fair = float(fair_total)

    if not confirmed:
        diff = fair - bk
        if diff >= 0.40:
            return "PASS", f"⏳ Pending (Lean O{bk:.1f})", o55
        elif diff <= -0.40:
            return "PASS", f"⏳ Pending (Lean U{bk:.1f})", u65
        return "PASS", "⏳ Pending Goalies", 0.0

    # 1. Straight Book Line Edges
    if bk <= 5.5 and o55 >= MIN_STRAIGHT_PROB and (fair - bk) >= MIN_STRAIGHT_EDGE:
        return "OVER 5.5", f"🔥 Over 5.5 ({round(o55*100)}%)", o55
    elif bk >= 6.5 and u65 >= MIN_STRAIGHT_PROB and (bk - fair) >= MIN_STRAIGHT_EDGE:
        return "UNDER 6.5", f"🧊 Under 6.5 ({round(u65*100)}%)", u65

    # 2. High-Conviction Alt Over 5.5 (Single clean probability gate)
    elif bk >= 6.5 and o55 >= MIN_ALT_OVER_PROB:
        return "ALT OVER 5.5", f"🎯 Alt O5.5 ({round(o55*100)}%)", o55

    return "PASS", f"➖ Pass ({fair:.2f} vs {bk:.1f})", 0.0


def generate_projections():
    try:
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
        df_feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))

        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        dfo_full = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()

        goalie_ratings = fetch_and_build_goalie_ratings()

        features = [
            'away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA',
            'away_proj_sp_fxGF', 'home_proj_sp_fxGF', 'away_proj_sp_fxGA', 'home_proj_sp_fxGA'
        ]
        post_features = [
            'away_post_proj_fxGF', 'home_post_proj_fxGF', 'away_post_proj_fxGA', 'home_post_proj_fxGA',
            'away_post_proj_sp_fxGF', 'home_post_proj_sp_fxGF', 'away_post_proj_sp_fxGA', 'home_post_proj_sp_fxGA'
        ]

        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')

        target_col = 'sportsbook_total_goals' if 'sportsbook_total_goals' in df_feat.columns else 'actual_total_goals'

        clean_df = df_feat[(df_feat['season'] >= 2021) & (df_feat['game_date'] < today)].dropna(
            subset=features + [target_col]
        )
        if clean_df.empty:
            clean_df = df_feat[df_feat['game_date'] < today].dropna(subset=features + [target_col])

        X = clean_df[features]
        y = clean_df[target_col]
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        base_pmf = build_base_pmf(y)

        completed_features = df_feat[df_feat['game_date'] < today].sort_values('game_date')
        sched['game_date'] = pd.to_datetime(sched['game_date']).dt.strftime('%Y-%m-%d')
        target_games = sched[sched['game_date'] >= today]

        market_lines = fetch_market_lines(target_games['game_date'].unique())

        unique_teams = np.unique(sched[['away_team', 'home_team']].values)
        team_states = {}
        for team in unique_teams:
            th = completed_features[(completed_features['away_team'] == team) | (completed_features['home_team'] == team)]
            if not th.empty:
                last_g = th.iloc[-1]
                if last_g['away_team'] == team:
                    team_states[team] = {
                        'proj_xGF': last_g.get(post_features[0], last_g[features[0]]),
                        'proj_xGA': last_g.get(post_features[2], last_g[features[2]]),
                        'proj_sp_fxGF': last_g.get(post_features[4], last_g[features[4]]),
                        'proj_sp_fxGA': last_g.get(post_features[6], last_g[features[6]]),
                    }
                else:
                    team_states[team] = {
                        'proj_xGF': last_g.get(post_features[1], last_g[features[1]]),
                        'proj_xGA': last_g.get(post_features[3], last_g[features[3]]),
                        'proj_sp_fxGF': last_g.get(post_features[5], last_g[features[5]]),
                        'proj_sp_fxGA': last_g.get(post_features[7], last_g[features[7]]),
                    }
            else:
                team_states[team] = {'proj_xGF': 2.0, 'proj_xGA': 2.0, 'proj_sp_fxGF': 0.5, 'proj_sp_fxGA': 0.5}

        projections = []
        pred_timestamp = config.get_utc_timestamp()

        if not dfo_full.empty:
            dfo_full['retrieved_dt'] = pd.to_datetime(dfo_full['retrieved_at_utc'], utc=True)

        for _, game in target_games.iterrows():
            away = game['away_team']
            home = game['home_team']
            game_id = str(game['game_id'])
            date = str(game['game_date'])

            try:
                scheduled_start = pd.to_datetime(game['start_time_utc'], utc=True)
                lock_cutoff = scheduled_start + timedelta(minutes=15)
            except Exception:
                scheduled_start = pd.to_datetime(datetime.now(timezone.utc), utc=True)
                lock_cutoff = scheduled_start + timedelta(days=1)

            dfo = dfo_full[dfo_full['retrieved_dt'] < lock_cutoff] if not dfo_full.empty else dfo_full

            away_state = team_states.get(away, {'proj_xGF': 2.0, 'proj_xGA': 2.0, 'proj_sp_fxGF': 0.5, 'proj_sp_fxGA': 0.5})
            home_state = team_states.get(home, {'proj_xGF': 2.0, 'proj_xGA': 2.0, 'proj_sp_fxGF': 0.5, 'proj_sp_fxGA': 0.5})

            X_pred = pd.DataFrame([{
                features[0]: away_state['proj_xGF'],
                features[1]: home_state['proj_xGF'],
                features[2]: away_state['proj_xGA'],
                features[3]: home_state['proj_xGA'],
                features[4]: away_state['proj_sp_fxGF'],
                features[5]: home_state['proj_sp_fxGF'],
                features[6]: away_state['proj_sp_fxGA'],
                features[7]: home_state['proj_sp_fxGA']
            }])

            fair_total_xg = round(float(model.predict(X_pred)[0]), 2)
            pmf_base = tilt_pmf_to_mean(base_pmf, fair_total_xg)
            p_o55_xg, p_u55_xg, _ = get_nhl_empirical_probs(pmf_base, 5.5)
            p_o65_xg, p_u65_xg, _ = get_nhl_empirical_probs(pmf_base, 6.5)

            g_away, g_home = "UNKNOWN", "UNKNOWN"
            if not dfo.empty and 'game_date' in dfo.columns:
                dfo['game_date_str'] = dfo['game_date'].astype(str)
                dfo_away = dfo[(dfo['team'] == away) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                dfo_home = dfo[(dfo['team'] == home) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                if not dfo_away.empty: g_away = f"{dfo_away['goalie_name'].values[0]} ({dfo_away['status'].values[0]})"
                if not dfo_home.empty: g_home = f"{dfo_home['goalie_name'].values[0]} ({dfo_home['status'].values[0]})"

            a_ok = "CONFIRMED" in g_away.upper() or "PROJECTED" in g_away.upper()
            h_ok = "CONFIRMED" in g_home.upper() or "PROJECTED" in g_home.upper()
            goalies_verified = a_ok and h_ok

            a_gsax, h_gsax, raw_goalie_delta = get_goalie_delta(g_away, g_home, goalie_ratings)

            away_off = away_state['proj_xGF'] + away_state['proj_sp_fxGF']
            home_off = home_state['proj_xGF'] + home_state['proj_sp_fxGF']
            total_off = away_off + home_off
            a_share = (away_off / total_off) if total_off > 0 else 0.50

            base_away_score = max(0.5, (fair_total_xg - 0.25) * a_share)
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

            book_line = market_lines.get((date, away, home))
            if book_line is not None:
                b_over, b_under, _ = get_nhl_empirical_probs(pmf_goalie, book_line)
                decisive = b_over + b_under
                book_over_pct = round(b_over / decisive, 4) if decisive > 0 else 0.5
                book_under_pct = round(b_under / decisive, 4) if decisive > 0 else 0.5
                market_edge = round(fair_total_goalie - book_line, 2)
            else:
                book_over_pct, book_under_pct, market_edge = np.nan, np.nan, np.nan

            # Determine official actionable call with balanced calibration
            official_pick, call_display, pick_prob = determine_official_call(
                fair_total_goalie, book_line, p_o55_g, p_u65_g, goalies_verified
            )

            expected_score_str = f"{away} {active_away_score:.2f} - {home} {active_home_score:.2f}"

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
                "fair_total": fair_total_xg,
                "fair_total_goalie": fair_total_goalie,
                "book_line": book_line if book_line is not None else np.nan,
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
                "official_pick": official_pick,
                "call_display": call_display,
                "pick_prob": pick_prob,
                "expected_score": expected_score_str,
                "projection_timestamp": pred_timestamp
            }
            projections.append(row)

        if projections:
            df_proj = pd.DataFrame(projections)
            out_path = os.path.join(config.DATA_DIR, "projections.csv")
            df_proj.to_csv(out_path, index=False)
            return {"status": "GREEN", "games_projected": len(projections), "error": ""}

        return {"status": "YELLOW", "games_projected": 0, "error": "No games scheduled"}

    except Exception as e:
        return {"status": "RED", "games_projected": 0, "error": str(e)}


if __name__ == "__main__":
    print(generate_projections())
