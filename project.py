# project.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from scipy.stats import poisson
import os
import config
from datetime import datetime, timezone, timedelta
from goalies import fetch_and_build_goalie_ratings, get_goalie_delta
from market_lines import fetch_market_lines

MAX_K = 13  # 0 to 12 goals per team covers 99.99% of probability mass
GOALIE_TRANSFER_WEIGHT = 0.40


def compute_bivariate_probs(lambda_a, lambda_h):
    """
    Constructs a 13x13 joint Poisson probability matrix.
    Incorporates the NHL regular season tie-resolution rule:
    Any regulation tie (i == j) goes to OT/Shootout, adding exactly +1 goal to the final total.
    """
    p_a = poisson.pmf(np.arange(MAX_K), lambda_a)
    p_h = poisson.pmf(np.arange(MAX_K), lambda_h)
    grid = np.outer(p_a, p_h)
    grid /= grid.sum()  # Normalize to 1.0

    # Total goals matrix: (i + j + 1) if tied after 60 mins; (i + j) if decided in regulation
    totals_matrix = np.zeros((MAX_K, MAX_K), dtype=float)
    for i in range(MAX_K):
        for j in range(MAX_K):
            totals_matrix[i, j] = (i + j + 1.0) if i == j else (i + j)

    tie_prob = float(np.trace(grid))
    fair_total = float(np.sum(grid * totals_matrix))

    return grid, totals_matrix, tie_prob, fair_total


def get_grid_probabilities(grid, totals_matrix, line):
    """Calculates Over / Under / Push probabilities for any line (5.5, 6.0, 6.5, etc.)."""
    is_integer = float(line).is_integer()
    if is_integer:
        k = float(line)
        p_over = float(grid[totals_matrix > k].sum())
        p_under = float(grid[totals_matrix < k].sum())
        p_push = float(grid[totals_matrix == k].sum())
    else:
        k = float(line)
        p_over = float(grid[totals_matrix > k].sum())
        p_under = float(grid[totals_matrix < k].sum())
        p_push = 0.0

    return round(p_over, 4), round(p_under, 4), round(p_push, 4)


def generate_projections():
    try:
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
        df_feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))

        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        dfo_full = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()

        goalie_ratings = fetch_and_build_goalie_ratings()

        away_feats = ['away_proj_fxGF', 'away_proj_sp_fxGF', 'home_proj_fxGA', 'home_proj_sp_fxGA']
        home_feats = ['home_proj_fxGF', 'home_proj_sp_fxGF', 'away_proj_fxGA', 'away_proj_sp_fxGA']
        all_feats = away_feats + home_feats

        away_post = ['away_post_proj_fxGF', 'away_post_proj_sp_fxGF', 'home_post_proj_fxGA', 'home_post_proj_sp_fxGA']
        home_post = ['home_post_proj_fxGF', 'home_post_proj_sp_fxGF', 'away_post_proj_fxGA', 'away_post_proj_sp_fxGA']

        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')

        clean_df = df_feat[(df_feat['season'] >= 2021) & (df_feat['game_date'] < today)].dropna(
            subset=all_feats + ['away_goals', 'home_goals']
        )
        if clean_df.empty:
            clean_df = df_feat[df_feat['game_date'] < today].dropna(subset=all_feats + ['away_goals', 'home_goals'])

        # Train Bivariate Models
        model_away = Ridge(alpha=1.0)
        model_away.fit(clean_df[away_feats], clean_df['away_goals'])

        model_home = Ridge(alpha=1.0)
        model_home.fit(clean_df[home_feats], clean_df['home_goals'])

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
                        'fxGF': last_g.get('away_post_proj_fxGF', last_g.get('away_proj_fxGF', 2.0)),
                        'sp_fxGF': last_g.get('away_post_proj_sp_fxGF', last_g.get('away_proj_sp_fxGF', 0.5)),
                        'fxGA': last_g.get('away_post_proj_fxGA', last_g.get('away_proj_fxGA', 2.0)),
                        'sp_fxGA': last_g.get('away_post_proj_sp_fxGA', last_g.get('away_proj_sp_fxGA', 0.5)),
                    }
                else:
                    team_states[team] = {
                        'fxGF': last_g.get('home_post_proj_fxGF', last_g.get('home_proj_fxGF', 2.0)),
                        'sp_fxGF': last_g.get('home_post_proj_sp_fxGF', last_g.get('home_proj_sp_fxGF', 0.5)),
                        'fxGA': last_g.get('home_post_proj_fxGA', last_g.get('home_proj_fxGA', 2.0)),
                        'sp_fxGA': last_g.get('home_post_proj_sp_fxGA', last_g.get('home_proj_sp_fxGA', 0.5)),
                    }
            else:
                team_states[team] = {'fxGF': 2.0, 'sp_fxGF': 0.5, 'fxGA': 2.0, 'sp_fxGA': 0.5}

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

            away_st = team_states.get(away, {'fxGF': 2.0, 'sp_fxGF': 0.5, 'fxGA': 2.0, 'sp_fxGA': 0.5})
            home_st = team_states.get(home, {'fxGF': 2.0, 'sp_fxGF': 0.5, 'fxGA': 2.0, 'sp_fxGA': 0.5})

            X_away = pd.DataFrame([{
                away_feats[0]: away_st['fxGF'],
                away_feats[1]: away_st['sp_fxGF'],
                away_feats[2]: home_st['fxGA'],
                away_feats[3]: home_st['sp_fxGA'],
            }])

            X_home = pd.DataFrame([{
                home_feats[0]: home_st['fxGF'],
                home_feats[1]: home_st['sp_fxGF'],
                home_feats[2]: away_st['fxGA'],
                home_feats[3]: away_st['sp_fxGA'],
            }])

            # Baseline Regulation Scoring Rates
            lambda_a_base = float(np.clip(model_away.predict(X_away)[0], 0.8, 5.5))
            lambda_h_base = float(np.clip(model_home.predict(X_home)[0], 0.8, 5.5))

            grid_base, tot_base, _, fair_total_xg = compute_bivariate_probs(lambda_a_base, lambda_h_base)
            fair_total_xg = round(fair_total_xg, 2)
            p_o55_xg, p_u55_xg, _ = get_grid_probabilities(grid_base, tot_base, 5.5)
            p_o65_xg, p_u65_xg, _ = get_grid_probabilities(grid_base, tot_base, 6.5)

            # Goalie Status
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

            # STRUCTURAL GOALIE ADJUSTMENT:
            # Home Goalie directly suppresses Away Scoring Rate (lambda_a)
            # Away Goalie directly suppresses Home Scoring Rate (lambda_h)
            if goalies_verified:
                lambda_a_adj = float(np.clip(lambda_a_base - (h_gsax * GOALIE_TRANSFER_WEIGHT), 0.8, 5.5))
                lambda_h_adj = float(np.clip(lambda_h_base - (a_gsax * GOALIE_TRANSFER_WEIGHT), 0.8, 5.5))
                active_delta = round((raw_goalie_delta * GOALIE_TRANSFER_WEIGHT), 3)
            else:
                lambda_a_adj = lambda_a_base
                lambda_h_adj = lambda_h_base
                active_delta = 0.0

            grid_g, tot_g, tie_prob_g, fair_total_goalie = compute_bivariate_probs(lambda_a_adj, lambda_h_adj)
            fair_total_goalie = round(fair_total_goalie, 2)
            p_o55_g, p_u55_g, _ = get_grid_probabilities(grid_g, tot_g, 5.5)
            p_o65_g, p_u65_g, _ = get_grid_probabilities(grid_g, tot_g, 6.5)

            # Actual Book Line Evaluation
            book_line = market_lines.get((date, away, home))
            if book_line is not None:
                b_over, b_under, _ = get_grid_probabilities(grid_g, tot_g, book_line)
                decisive = b_over + b_under
                book_over_pct = round(b_over / decisive, 4) if decisive > 0 else 0.5
                book_under_pct = round(b_under / decisive, 4) if decisive > 0 else 0.5
                market_edge = round(fair_total_goalie - book_line, 2)
            else:
                book_over_pct, book_under_pct, market_edge = np.nan, np.nan, np.nan

            expected_score_str = f"{away} {lambda_a_adj:.2f} - {home} {lambda_h_adj:.2f}"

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
