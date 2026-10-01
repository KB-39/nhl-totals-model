import pandas as pd
import os
import config

def generate_features():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date').reset_index(drop=True)
        
        away = df[['gameId', 'season', 'game_date', 'away_team', 'away_5v5_xGF', 'away_5v5_xGA', 'home_goals', 'away_all_xGA']].copy()
        away.columns = ['gameId', 'season', 'game_date', 'team', 'xGF', 'xGA', 'goals_allowed', 'all_xGA']
        
        home = df[['gameId', 'season', 'game_date', 'home_team', 'home_5v5_xGF', 'home_5v5_xGA', 'away_goals', 'home_all_xGA']].copy()
        home.columns = ['gameId', 'season', 'game_date', 'team', 'xGF', 'xGA', 'goals_allowed', 'all_xGA']
        
        team_games = pd.concat([away, home]).sort_values(['team', 'game_date']).reset_index(drop=True)
        
        # 1. SHIFT TO PREVENT LOOK-AHEAD
        team_games['past_xGF'] = team_games.groupby('team')['xGF'].shift(1)
        team_games['past_xGA'] = team_games.groupby('team')['xGA'].shift(1)
        team_games['past_goals_allowed'] = team_games.groupby('team')['goals_allowed'].shift(1)
        team_games['past_all_xGA'] = team_games.groupby('team')['all_xGA'].shift(1)
        
        # 2. CALCULATE GSAx (Goals Saved Above Expected)
        team_games['past_GSAx'] = team_games['past_all_xGA'] - team_games['past_goals_allowed']
        
        # 3. ROLLING AVERAGES
        team_games['games_played_season'] = team_games.groupby(['team', 'season']).cumcount()
        
        team_games['roll_20_xGF'] = team_games.groupby('team')['past_xGF'].transform(lambda x: x.rolling(20, min_periods=1).mean())
        team_games['roll_20_xGA'] = team_games.groupby('team')['past_xGA'].transform(lambda x: x.rolling(20, min_periods=1).mean())
        team_games['roll_20_GSAx'] = team_games.groupby('team')['past_GSAx'].transform(lambda x: x.rolling(20, min_periods=1).mean())
        
        team_games['std_xGF'] = team_games.groupby(['team', 'season'])['past_xGF'].transform(lambda x: x.expanding().mean())
        team_games['std_xGA'] = team_games.groupby(['team', 'season'])['past_xGA'].transform(lambda x: x.expanding().mean())
        team_games['std_GSAx'] = team_games.groupby(['team', 'season'])['past_GSAx'].transform(lambda x: x.expanding().mean())
        
        # 4. SHRINKAGE TO LEAGUE AVERAGE
        league_avg_xGF = team_games['xGF'].mean()
        league_avg_xGA = team_games['xGA'].mean()
        league_avg_GSAx = 0.0 # By definition, expected saves average out to actual goals allowed league-wide
        
        team_games['roll_20_xGF'] = team_games['roll_20_xGF'].fillna(league_avg_xGF)
        team_games['roll_20_xGA'] = team_games['roll_20_xGA'].fillna(league_avg_xGA)
        team_games['roll_20_GSAx'] = team_games['roll_20_GSAx'].fillna(league_avg_GSAx)
        
        team_games['std_xGF'] = team_games['std_xGF'].fillna(team_games['roll_20_xGF'])
        team_games['std_xGA'] = team_games['std_xGA'].fillna(team_games['roll_20_xGA'])
        team_games['std_GSAx'] = team_games['std_GSAx'].fillna(team_games['roll_20_GSAx'])

        std_weight = (team_games['games_played_season'] / 20).clip(upper=1.0)
        team_games['proj_xGF'] = (team_games['std_xGF'] * std_weight) + (team_games['roll_20_xGF'] * (1 - std_weight))
        team_games['proj_xGA'] = (team_games['std_xGA'] * std_weight) + (team_games['roll_20_xGA'] * (1 - std_weight))
        team_games['proj_GSAx'] = (team_games['std_GSAx'] * std_weight) + (team_games['roll_20_GSAx'] * (1 - std_weight))
        
        # 5. MAP TO GAMES
        proj_dict = team_games.set_index(['gameId', 'team'])[['proj_xGF', 'proj_xGA', 'proj_GSAx']].to_dict('index')
        
        df['away_proj_xGF'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['away_team']), {}).get('proj_xGF', league_avg_xGF), axis=1)
        df['away_proj_xGA'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['away_team']), {}).get('proj_xGA', league_avg_xGA), axis=1)
        df['away_proj_GSAx'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['away_team']), {}).get('proj_GSAx', league_avg_GSAx), axis=1)
        
        df['home_proj_xGF'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['home_team']), {}).get('proj_xGF', league_avg_xGF), axis=1)
        df['home_proj_xGA'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['home_team']), {}).get('proj_xGA', league_avg_xGA), axis=1)
        df['home_proj_GSAx'] = df.apply(lambda x: proj_dict.get((x['gameId'], x['home_team']), {}).get('proj_GSAx', league_avg_GSAx), axis=1)
        
        df = df.dropna(subset=['away_proj_GSAx', 'home_proj_GSAx'])
        df.to_csv(os.path.join(config.DATA_DIR, "model_features.csv"), index=False)
        
        return {"status": "GREEN", "row_count": len(df), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}

if __name__ == "__main__":
    print(generate_features())
