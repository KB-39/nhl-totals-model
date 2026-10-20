import pandas as pd
import numpy as np
import os
import config

def generate_features():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date').reset_index(drop=True)
        
        away = df[['gameId', 'season', 'game_date', 'away_team', 'away_5v5_fxGF', 'away_5v5_fxGA', 'away_pen_for', 'away_pen_against']].copy()
        away.columns = ['gameId', 'season', 'game_date', 'team', 'fxGF', 'fxGA', 'pen_for', 'pen_against']
        
        home = df[['gameId', 'season', 'game_date', 'home_team', 'home_5v5_fxGF', 'home_5v5_fxGA', 'home_pen_for', 'home_pen_against']].copy()
        home.columns = ['gameId', 'season', 'game_date', 'team', 'fxGF', 'fxGA', 'pen_for', 'pen_against']
        
        team_games = pd.concat([away, home]).sort_values(['team', 'game_date']).reset_index(drop=True)
        
        # Total penalties involving this team (drawn + taken)
        team_games['total_pen'] = team_games['pen_for'] + team_games['pen_against']
        
        # 1. SHIFT BY 1 (Strict temporal integrity)
        team_games['past_fxGF'] = team_games.groupby('team')['fxGF'].shift(1)
        team_games['past_fxGA'] = team_games.groupby('team')['fxGA'].shift(1)
        team_games['past_total_pen'] = team_games.groupby('team')['total_pen'].shift(1)
        
        team_games['games_played_season'] = team_games.groupby(['team', 'season']).cumcount()
        
        # 2. Rolling & Expanding windows
        for col in ['fxGF', 'fxGA', 'total_pen']:
            team_games[f'roll_20_{col}'] = team_games.groupby('team')[f'past_{col}'].transform(lambda x: x.rolling(20, min_periods=1).mean())
            team_games[f'std_{col}'] = team_games.groupby(['team', 'season'])[f'past_{col}'].transform(lambda x: x.expanding().mean())
            
            fill_val = team_games[col].mean()
            team_games[f'roll_20_{col}'] = team_games[f'roll_20_{col}'].fillna(fill_val)
            team_games[f'std_{col}'] = team_games[f'std_{col}'].fillna(team_games[f'roll_20_{col}'])
            
            std_weight = (team_games['games_played_season'] / 20).clip(upper=1.0)
            team_games[f'proj_{col}'] = (team_games[f'std_{col}'] * std_weight) + (team_games[f'roll_20_{col}'] * (1 - std_weight))
            
        proj_dict = team_games.set_index(['gameId', 'team'])[['proj_fxGF', 'proj_fxGA', 'proj_total_pen']].to_dict('index')
        
        lg_avg_fxGF = team_games['fxGF'].mean()
        lg_avg_fxGA = team_games['fxGA'].mean()
        lg_avg_pen = team_games['total_pen'].mean()
        
        for side in ['away', 'home']:
            df[f'{side}_proj_fxGF'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_fxGF', lg_avg_fxGF), axis=1)
            df[f'{side}_proj_fxGA'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_fxGA', lg_avg_fxGA), axis=1)
            df[f'{side}_proj_pen'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_total_pen', lg_avg_pen), axis=1)
            
        # Matchup projected total penalties (joint discipline expectation)
        df['matchup_proj_penalties'] = (df['away_proj_pen'] + df['home_proj_pen']) / 2.0
        
        df = df.dropna(subset=['away_proj_fxGF', 'home_proj_fxGF', 'matchup_proj_penalties'])
        df.to_csv(os.path.join(config.DATA_DIR, "model_features.csv"), index=False)
        
        return {"status": "GREEN", "row_count": len(df), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}

if __name__ == "__main__":
    print(generate_features())
