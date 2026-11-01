# project.py
import pandas as pd
import numpy as np
from scipy.stats import poisson
from sklearn.linear_model import Ridge
import os
import config
from datetime import datetime, timezone, timedelta

def generate_projections():
    try:
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
        df_feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
        
        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        dfo_full = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()
        
        away_feat = ['away_proj_fxGF', 'home_proj_fxGA']
        home_feat = ['home_proj_fxGF', 'away_proj_fxGA']
        all_feat = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']
        
        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')
        
        # Train on modern era (season >= 2021) completed games
        clean_df = df_feat[(df_feat['season'] >= 2021) & (df_feat['game_date'] < today)].dropna(
            subset=all_feat + ['actual_total_goals', 'away_goals', 'home_goals']
        )
        if clean_df.empty:
            clean_df = df_feat[df_feat['game_date'] < today].dropna(
                subset=all_feat + ['actual_total_goals', 'away_goals', 'home_goals']
            )
            
        # Fit independent Away and Home models
        model_away = Ridge(alpha=1.0)
        model_away.fit(clean_df[away_feat], clean_df['away_goals'])
        
        model_home = Ridge(alpha=1.0)
        model_home.fit(clean_df[home_feat], clean_df['home_goals'])
        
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
                        'proj_xGF': last_g.get('away_post_proj_fxGF', last_g['away_proj_fxGF']),
                        'proj_xGA': last_g.get('away_post_proj_fxGA', last_g['away_proj_fxGA'])
                    }
                else:
                    team_states[team] = {
                        'proj_xGF': last_g.get('home_post_proj_fxGF', last_g['home_proj_fxGF']),
                        'proj_xGA': last_g.get('home_post_proj_fxGA', last_g['home_proj_fxGA'])
                    }
            else:
                team_states[team] = {'proj_xGF': 2.0, 'proj_xGA': 2.0}
        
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
            
            # Predict independent goals
            X_away = pd.DataFrame([{'away_proj_fxGF': away_state['proj_xGF'], 'home_proj_fxGA': home_state['proj_xGA']}])
            X_home = pd.DataFrame([{'home_proj_fxGF': home_state['proj_xGF'], 'away_proj_fxGA': away_state['proj_xGA']}])
            
            away_pred = max(0.5, round(float(model_away.predict(X_away)[0]), 2))
            home_pred = max(0.5, round(float(model_home.predict(X_home)[0]), 2))
            fair_total = round(away_pred + home_pred, 2)
            
            # Poisson probabilities on total goals
            goal_probs = {k: float(poisson.pmf(k, fair_total)) for k in range(13)}
            most_likely_total = max(goal_probs, key=goal_probs.get)
            
            g_away, g_home = "UNKNOWN", "UNKNOWN"
            if not dfo.empty and 'game_date' in dfo.columns:
                dfo['game_date_str'] = dfo['game_date'].astype(str)
                dfo_away = dfo[(dfo['team'] == away) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                dfo_home = dfo[(dfo['team'] == home) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                if not dfo_away.empty: g_away = f"{dfo_away['goalie_name'].values[0]} ({dfo_away['status'].values[0]})"
                if not dfo_home.empty: g_home = f"{dfo_home['goalie_name'].values[0]} ({dfo_home['status'].values[0]})"
            
            row = {
                "date": date,
                "game_id": game_id,
                "away": away,
                "home": home,
                "away_goalie": g_away,
                "home_goalie": g_home,
                "away_xg": round(away_state['proj_xGF'], 3),
                "home_xg": round(home_state['proj_xGF'], 3),
                "away_projected_goals": away_pred,
                "home_projected_goals": home_pred,
                "fair_total": fair_total,
                "most_likely_total": most_likely_total,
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
