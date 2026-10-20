import pandas as pd
import os
import config

def generate_features():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date').reset_index(drop=True)
        
        away = df[['gameId', 'season', 'game_date', 'away_team', 'away_5v5_fxGF', 'away_5v5_fxGA']].copy()
        away.columns = ['gameId', 'season', 'game_date', 'team', 'fxGF', 'fxGA']
        
        home = df[['gameId', 'season', 'game_date', 'home_team', 'home_5v5_fxGF', 'home_5v5_fxGA']].copy()
        home.columns = ['gameId', 'season', 'game_date', 'team', 'fxGF', 'fxGA']
        
        team_games = pd.concat([away, home]).sort_values(['team', 'game_date']).reset_index(drop=True)
        
        team_games['past_fxGF'] = team_games.groupby('team')['fxGF'].shift(1)
        team_games['past_fxGA'] = team_games.groupby('team')['fxGA'].shift(1)
        
        team_games['games_played_season'] = team_games.groupby(['team', 'season']).cumcount()
        
        for col in ['fxGF', 'fxGA']:
            team_games[f'roll_20_{col}'] = team_games.groupby('team')[f'past_{col}'].transform(lambda x: x.rolling(20, min_periods=1).mean())
            team_games[f'std_{col}'] = team_games.groupby(['team', 'season'])[f'past_{col}'].transform(lambda x: x.expanding().mean())
        
        league_avgs = {col: team_games[col].mean() for col in ['fxGF', 'fxGA']}
        
        for col in ['fxGF', 'fxGA']:
            team_games[f'roll_20_{col}'] = team_games[f'roll_20_{col}'].fillna(league_avgs[col])
            team_games[f'std_{col}'] = team_games[f'std_{col}'].fillna(team_games[f'roll_20_{col}'])
            
            std_weight = (team_games['games_played_season'] / 20).clip(upper=1.0)
            team_games[f'proj_{col}'] = (team_games[f'std_{col}'] * std_weight) + (team_games[f'roll_20_{col}'] * (1 - std_weight))
        
        proj_dict = team_games.set_index(['gameId', 'team'])[['proj_fxGF', 'proj_fxGA']].to_dict('index')
        
        for side in ['away', 'home']:
            for metric, lg_avg in zip(['proj_fxGF', 'proj_fxGA'], ['fxGF', 'fxGA']):
                df[f'{side}_{metric}'] = df.apply(lambda x: proj_dict.get((x['gameId'], x[f'{side}_team']), {}).get(metric, league_avgs[lg_avg]), axis=1)
        
        df = df.dropna(subset=['away_proj_fxGF', 'home_proj_fxGF'])
        df.to_csv(os.path.join(config.DATA_DIR, "model_features.csv"), index=False)
        
        return {"status": "GREEN", "row_count": len(df), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}

if __name__ == "__main__":
    print(generate_features())
