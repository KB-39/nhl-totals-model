import pandas as pd
import os
import config

def generate_features():
    try:
        in_path = os.path.join(config.DATA_DIR, "historical_games.csv")
        if not os.path.exists(in_path):
            return {"status": "RED", "error": "historical_games.csv not found"}
        
        df = pd.read_csv(in_path)
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date').reset_index(drop=True)
        
        # Flatten to team-level chronological log
        away = df[['gameId', 'season', 'game_date', 'away_team', 'away_5v5_xGF', 'away_5v5_xGA']].copy()
        away.columns = ['gameId', 'season', 'game_date', 'team', 'xGF', 'xGA']
        
        home = df[['gameId', 'season', 'game_date', 'home_team', 'home_5v5_xGF', 'home_5v5_xGA']].copy()
        home.columns = ['gameId', 'season', 'game_date', 'team', 'xGF', 'xGA']
        
        team_games = pd.concat([away, home]).sort_values(['team', 'game_date']).reset_index(drop=True)
        
        # 1. SHIFT BY 1 TO PREVENT LOOK-AHEAD
        team_games['past_xGF'] = team_games.groupby('team')['xGF'].shift(1)
        team_games['past_xGA'] = team_games.groupby('team')['xGA'].shift(1)
        
        # 2. CALCULATE ROLLING FEATURES
        team_games['games_played_season'] = team_games.groupby(['team', 'season']).cumcount()
        
        # Cross-season rolling 20 (captures prior season end for cold-start)
        team_games['roll_20_xGF'] = team_games.groupby('team')['past_xGF'].transform(lambda x: x.rolling(20, min_periods=1).mean())
        team_games['roll_20_xGA'] = team_games.groupby('team')['past_xGA'].transform(lambda x: x.rolling(20, min_periods=1).mean())
        
        # Season-to-date
        team_games['std_xGF'] = team_games.groupby(['team', 'season'])['past_xGF'].transform(lambda x: x.expanding().mean())
        team_games['std_xGA'] = team_games.groupby(['team', 'season'])['past_xGA'].transform(lambda x: x.expanding().mean())
        
        # 3. LEAGUE AVERAGES (For absolute start)
        league_avg_xGF = team_games['xGF'].mean()
        league_avg_xGA = team_games['xGA'].mean()
        
        team_games['roll_20_xGF'] = team_games['roll_20_xGF'].fillna(league_avg_xGF)
        team_games['roll_20_xGA'] = team_games['roll_20_xGA'].fillna(league_avg_xGA)
        team_games['std_xGF'] = team_games['std_xGF'].fillna(team_games['roll_20_xGF'])
        team_games['std_xGA'] = team_games['std_xGA'].fillna(team_games['roll_20_xGA'])

        # 4. SHRINKAGE (Blend Season-to-Date with Trailing 20 based on sample size)
        # Weight ramps up to 1.0 by Game 20 of the current season
        std_weight = (team_games['games_played_season'] / 20).clip(upper=1.0)
        team_games['proj_xGF'] = (team_games['std_xGF'] * std_weight) + (team_games['roll_20_xGF'] * (1 - std_weight))
        team_games['proj_xGA'] = (team_games['std_xGA'] * std_weight) + (team_games['roll_20_xGA'] * (1 - std_weight))
        
        # 5. MAP BACK TO MAIN GAMES LOG
        proj_dict = team_games.set_index(['gameId', 'team'])[['proj_xGF', 'proj_xGA', 'games_played_season']].to_dict('index')
        
        df['away_proj_xGF'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['away_team']), {}).get('proj_xGF', league_avg_xGF), axis=1)
        df['away_proj_xGA'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['away_team']), {}).get('proj_xGA', league_avg_xGA), axis=1)
        df['away_gp'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['away_team']), {}).get('games_played_season', 0), axis=1)
        
        df['home_proj_xGF'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['home_team']), {}).get('proj_xGF', league_avg_xGF), axis=1)
        df['home_proj_xGA'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['home_team']), {}).get('proj_xGA', league_avg_xGA), axis=1)
        df['home_gp'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['home_team']), {}).get('games_played_season', 0), axis=1)
        
        # Calculate Base Fair Model Output Before Goalies
        df['base_fair_total_xG'] = df['away_proj_xGF'] + df['home_proj_xGF']
        
        # Write Out
        df = df.dropna(subset=['away_proj_xGF', 'home_proj_xGF'])
        os.makedirs(config.DATA_DIR, exist_ok=True)
        out_path = os.path.join(config.DATA_DIR, "model_features.csv")
        df.to_csv(out_path, index=False)
        
        return {
            "status": "GREEN",
            "row_count": len(df),
            "features_created": ["away_proj_xGF", "home_proj_xGF", "away_proj_xGA", "home_proj_xGA", "base_fair_total_xG"],
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "row_count": 0, "features_created": [], "error": str(e)}

if __name__ == "__main__":
    res = generate_features()
    print(res)
