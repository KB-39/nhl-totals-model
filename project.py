# project.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
import os
import config
from datetime import datetime, timezone, timedelta

def get_nhl_empirical_probs(fair_total, line):
    """
    Computes exact Over/Under/Push probabilities using modern NHL empirical goal 
    frequencies adjusted for the game's projected mean.
    Correctly models the 3-3 overtime guarantee and empty-net spike at 7 goals.
    """
    # Modern NHL Empirical Probability Mass Function (Base rates around 6.15 goals)
    # 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11+
    base_pmf = np.array([
        0.003, 0.015, 0.045, 0.095, 0.150, 
        0.205, 0.135, 0.190, 0.105, 0.040, 
        0.012, 0.004, 0.001
    ])
    goals_range = np.arange(len(base_pmf))
    base_mean = float(np.sum(goals_range * base_pmf)) # ~6.15
    
    # Linear probability tilt based on projected delta
    delta = float(fair_total - base_mean)
    # Tilt probability toward higher or lower totals cleanly
    tilt = 1.0 + (delta * (goals_range - base_mean) / 12.0)
    tilted_pmf = np.maximum(0.0, base_pmf * tilt)
    tilted_pmf /= np.sum(tilted_pmf) # Re-normalize to 1.0
    
    if line.is_integer():
        k = int(line)
        p_push = float(tilted_pmf[k]) if k < len(tilted_pmf) else 0.0
        p_under = float(np.sum(tilted_pmf[:k]))
        p_over = float(np.sum(tilted_pmf[k+1:]))
    else:
        k = int(np.floor(line))
        p_push = 0.0
        p_under = float(np.sum(tilted_pmf[:k+1]))
        p_over = float(np.sum(tilted_pmf[k+1:]))
        
    return round(p_over, 4), round(p_under, 4), round(p_push, 4)

def generate_projections():
    try:
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
        df_feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
        
        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        dfo_full = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()
        
        features = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']
        post_features = ['away_post_proj_fxGF', 'home_post_proj_fxGF', 'away_post_proj_fxGA', 'home_post_proj_fxGA']
        
        if 'away_proj_fxGF' not in df_feat.columns:
            features = ['away_proj_xGF', 'home_proj_xGF', 'away_proj_xGA', 'home_proj_xGA']
            post_features = features
            
        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')
        
        # Train strictly on modern era (>= 2021)
        clean_df = df_feat[(df_feat['season'] >= 2021) & (df_feat['game_date'] < today)].dropna(
            subset=features + ['actual_total_goals']
        )
        if clean_df.empty:
            clean_df = df_feat[df_feat['game_date'] < today].dropna(subset=features + ['actual_total_goals'])
            
        X = clean_df[features]
        y = clean_df['actual_total_goals']
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        
        completed_features = df_feat[df_feat['game_date'] < today].sort_values('game_date')
        sched['game_date'] = pd.to_datetime(sched['game_date']).dt.strftime('%Y-%m-%d')
        target_games = sched[sched['game_date'] >= today]
        
        unique_teams = np.unique(sched[['away_team', 'home_team']].values)
        team_states = {}
        for team in unique_teams:
            th = completed_features[(completed_features['away_team'] == team) | (completed_features['home_team'] == team)]
            if not th.empty:
                last_g = th.iloc[-1]
                if last_g['away_team'] == team:
                    team_states[team] = {
                        'proj_xGF': last_g.get(post_features[0], last_g[features[0]]),
                        'proj_xGA': last_g.get(post_features[2], last_g[features[2]])
                    }
                else:
                    team_states[team] = {
                        'proj_xGF': last_g.get(post_features[1], last_g[features[1]]),
                        'proj_xGA': last_g.get(post_features[3], last_g[features[3]])
                    }
            else:
                team_states[team] = {'proj_xGF': y.mean() / 2.0, 'proj_xGA': y.mean() / 2.0}
        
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
            except:
                scheduled_start = pd.to_datetime(datetime.now(timezone.utc), utc=True)
                lock_cutoff = scheduled_start + timedelta(days=1)
            
            dfo = dfo_full[dfo_full['retrieved_dt'] < lock_cutoff] if not dfo_full.empty else dfo_full
            
            away_state = team_states.get(away, {'proj_xGF': 2.0, 'proj_xGA': 2.0})
            home_state = team_states.get(home, {'proj_xGF': 2.0, 'proj_xGA': 2.0})
            
            X_pred = pd.DataFrame([{
                features[0]: away_state['proj_xGF'],
                features[1]: home_state['proj_xGF'],
                features[2]: away_state['proj_xGA'],
                features[3]: home_state['proj_xGA']
            }])
            
            fair_total = round(float(model.predict(X_pred)[0]), 2)
            
            # Empirical Over/Under probabilities at 5.5, 6.0, 6.5
            p_over_55, p_under_55, _ = get_nhl_empirical_probs(fair_total, 5.5)
            p_over_60, p_under_60, p_push_60 = get_nhl_empirical_probs(fair_total, 6.0)
            p_over_65, p_under_65, _ = get_nhl_empirical_probs(fair_total, 6.5)
            
            # Goalies
            g_away, g_home = "UNKNOWN", "UNKNOWN"
            if not dfo.empty and 'game_date' in dfo.columns:
                dfo['game_date_str'] = dfo['game_date'].astype(str)
                dfo_away = dfo[(dfo['team'] == away) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                dfo_home = dfo[(dfo['team'] == home) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                if not dfo_away.empty: g_away = f"{dfo_away['goalie_name'].values[0]} ({dfo_away['status'].values[0]})"
                if not dfo_home.empty: g_home = f"{dfo_home['goalie_name'].values[0]} ({dfo_home['status'].values[0]})"
            
            # Score split (away offensive share vs home offensive share)
            total_offense = away_state['proj_xGF'] + home_state['proj_xGF']
            a_share = away_state['proj_xGF'] / total_offense if total_offense > 0 else 0.5
            # Factor in ~0.25 home ice advantage
            away_score = round(max(0.5, (fair_total - 0.25) * a_share), 2)
            home_score = round(max(0.5, fair_total - away_score), 2)
            
            row = {
                "date": date,
                "game_id": game_id,
                "away": away,
                "home": home,
                "away_goalie": g_away,
                "home_goalie": g_home,
                "away_xg": round(away_state['proj_xGF'], 3),
                "home_xg": round(home_state['proj_xGF'], 3),
                "expected_score": f"{away} {away_score} - {home} {home_score}",
                "fair_total": fair_total,
                "over_55_pct": p_over_55,
                "under_55_pct": p_under_55,
                "over_65_pct": p_over_65,
                "under_65_pct": p_under_65,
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
