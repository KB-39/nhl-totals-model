# features.py
import pandas as pd
import numpy as np
import os
import config

def generate_features():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date').reset_index(drop=True)
        
        away = df[['gameId', 'season', 'game_date', 'away_team', 'away_5v5_fxGF', 'away_5v5_fxGA', 'away_sp_fxGF', 'away_sp_fxGA', 'away_GSAx']].copy()
        away.columns = ['gameId', 'season', 'game_date', 'team', 'fxGF', 'fxGA', 'sp_fxGF', 'sp_fxGA', 'GSAx']
        
        home = df[['gameId', 'season', 'game_date', 'home_team', 'home_5v5_fxGF', 'home_5v5_fxGA', 'home_sp_fxGF', 'home_sp_fxGA', 'home_GSAx']].copy()
        home.columns = ['gameId', 'season', 'game_date', 'team', 'fxGF', 'fxGA', 'sp_fxGF', 'sp_fxGA', 'GSAx']
        
        team_games = pd.concat([away, home]).sort_values(['game_date', 'team']).reset_index(drop=True)
        
        team_games['games_played_season'] = team_games.groupby(['team', 'season']).cumcount()
        
        for col in ['fxGF', 'fxGA', 'sp_fxGF', 'sp_fxGA', 'GSAx']:
            team_games[f'past_{col}'] = team_games.groupby('team')[col].shift(1)
            
            if 'sp_' in col: fill_val = 0.5
            elif col == 'GSAx': fill_val = 0.0
            else: fill_val = 2.0
            
            past_clean = team_games[f'past_{col}'].fillna(fill_val)
            team_games[f'trailing_lg_{col}'] = past_clean.expanding(min_periods=1).mean()
            
            team_games[f'roll_20_{col}'] = team_games.groupby('team')[f'past_{col}'].transform(
                lambda x: x.rolling(20, min_periods=1).mean()
            )
            team_games[f'std_{col}'] = team_games.groupby(['team', 'season'])[f'past_{col}'].transform(
                lambda x: x.expanding().mean()
            )
            lg_fill = team_games[f'trailing_lg_{col}']
            team_games[f'roll_20_{col}'] = team_games[f'roll_20_{col}'].fillna(lg_fill)
            team_games[f'std_{col}'] = team_games[f'std_{col}'].fillna(team_games[f'roll_20_{col}'])
            
            std_weight = (team_games['games_played_season'] / 20).clip(upper=1.0)
            team_games[f'proj_{col}'] = (team_games[f'std_{col}'] * std_weight) + (team_games[f'roll_20_{col}'] * (1 - std_weight))

            team_games['completed_gp'] = team_games['games_played_season'] + 1
            team_games[f'post_roll_20_{col}'] = team_games.groupby('team')[col].transform(
                lambda x: x.rolling(20, min_periods=1).mean()
            )
            team_games[f'post_std_{col}'] = team_games.groupby(['team', 'season'])[col].transform(
                lambda x: x.expanding().mean()
            )
            team_games[f'post_roll_20_{col}'] = team_games[f'post_roll_20_{col}'].fillna(lg_fill)
            team_games[f'post_std_{col}'] = team_games[f'post_std_{col}'].fillna(team_games[f'post_roll_20_{col}'])
            
            post_weight = (team_games['completed_gp'] / 20).clip(upper=1.0)
            team_games[f'post_proj_{col}'] = (team_games[f'post_std_{col}'] * post_weight) + (team_games[f'post_roll_20_{col}'] * (1 - post_weight))
            
        proj_dict = team_games.set_index(['gameId', 'team'])[
            ['proj_fxGF', 'proj_fxGA', 'post_proj_fxGF', 'post_proj_fxGA',
             'proj_sp_fxGF', 'proj_sp_fxGA', 'post_proj_sp_fxGF', 'post_proj_sp_fxGA',
             'proj_GSAx', 'post_proj_GSAx']
        ].to_dict('index')
        
        for side in ['away', 'home']:
            df[f'{side}_proj_fxGF'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_fxGF', 2.0), axis=1)
            df[f'{side}_proj_fxGA'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_fxGA', 2.0), axis=1)
            df[f'{side}_post_proj_fxGF'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('post_proj_fxGF', 2.0), axis=1)
            df[f'{side}_post_proj_fxGA'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('post_proj_fxGA', 2.0), axis=1)
            
            df[f'{side}_proj_sp_fxGF'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_sp_fxGF', 0.5), axis=1)
            df[f'{side}_proj_sp_fxGA'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_sp_fxGA', 0.5), axis=1)
            df[f'{side}_post_proj_sp_fxGF'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('post_proj_sp_fxGF', 0.5), axis=1)
            df[f'{side}_post_proj_sp_fxGA'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('post_proj_sp_fxGA', 0.5), axis=1)

            df[f'{side}_proj_GSAx'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_GSAx', 0.0), axis=1)
            df[f'{side}_post_proj_GSAx'] = df.apply(lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('post_proj_GSAx', 0.0), axis=1)
            
        df = df.dropna(subset=['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_sp_fxGF', 'away_proj_GSAx'])
        df.to_csv(os.path.join(config.DATA_DIR, "model_features.csv"), index=False)
        
        return {"status": "GREEN", "row_count": len(df), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}

if __name__ == "__main__":
    print(generate_features())
