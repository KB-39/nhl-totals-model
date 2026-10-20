import pandas as pd
import numpy as np
import os
import config

def generate_features():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date').reset_index(drop=True)
        
        # Capture opponent team for schedule adjustments
        away = df[['gameId', 'season', 'game_date', 'away_team', 'home_team', 'away_5v5_fxGF', 'away_5v5_fxGA']].copy()
        away.columns = ['gameId', 'season', 'game_date', 'team', 'opp_team', 'fxGF', 'fxGA']
        
        home = df[['gameId', 'season', 'game_date', 'home_team', 'away_team', 'home_5v5_fxGF', 'home_5v5_fxGA']].copy()
        home.columns = ['gameId', 'season', 'game_date', 'team', 'opp_team', 'fxGF', 'fxGA']
        
        team_games = pd.concat([away, home]).sort_values(['team', 'game_date']).reset_index(drop=True)
        
        # 1. SHIFT BY 1 (Strict temporal integrity)
        team_games['past_fxGF'] = team_games.groupby('team')['fxGF'].shift(1)
        team_games['past_fxGA'] = team_games.groupby('team')['fxGA'].shift(1)
        team_games['games_played_season'] = team_games.groupby(['team', 'season']).cumcount()
        
        # 2. Raw rolling 20 baseline for each team
        team_games['raw_roll_20_fxGF'] = team_games.groupby('team')['past_fxGF'].transform(lambda x: x.rolling(20, min_periods=1).mean())
        team_games['raw_roll_20_fxGA'] = team_games.groupby('team')['past_fxGA'].transform(lambda x: x.rolling(20, min_periods=1).mean())
        
        lg_avg_fxGF = team_games['fxGF'].mean()
        lg_avg_fxGA = team_games['fxGA'].mean()
        
        team_games['raw_roll_20_fxGF'] = team_games['raw_roll_20_fxGF'].fillna(lg_avg_fxGF)
        team_games['raw_roll_20_fxGA'] = team_games['raw_roll_20_fxGA'].fillna(lg_avg_fxGA)
        
        # 3. Map opponent's trailing strength at game time
        strength_map = team_games.set_index(['gameId', 'team'])[['raw_roll_20_fxGF', 'raw_roll_20_fxGA']].to_dict('index')
        
        team_games['opp_trailing_fxGA'] = team_games.apply(
            lambda r: strength_map.get((r['gameId'], r['opp_team']), {}).get('raw_roll_20_fxGA', lg_avg_fxGA), axis=1
        )
        team_games['opp_trailing_fxGF'] = team_games.apply(
            lambda r: strength_map.get((r['gameId'], r['opp_team']), {}).get('raw_roll_20_fxGF', lg_avg_fxGF), axis=1
        )
        
        # 4. OPPONENT ADJUSTMENT: Performance relative to opponent's defensive/offensive baseline
        team_games['past_adj_fxGF'] = team_games['past_fxGF'] - (team_games['opp_trailing_fxGA'] - lg_avg_fxGA)
        team_games['past_adj_fxGA'] = team_games['past_fxGA'] - (team_games['opp_trailing_fxGF'] - lg_avg_fxGF)
        
        # 5. Rolling & Expanding windows on opponent-adjusted stats
        for col in ['adj_fxGF', 'adj_fxGA']:
            team_games[f'roll_20_{col}'] = team_games.groupby('team')[f'past_{col}'].transform(lambda x: x.rolling(20, min_periods=1).mean())
            team_games[f'std_{col}'] = team_games.groupby(['team', 'season'])[f'past_{col}'].transform(lambda x: x.expanding().mean())
            
            fill_val = lg_avg_fxGF if 'GF' in col else lg_avg_fxGA
            team_games[f'roll_20_{col}'] = team_games[f'roll_20_{col}'].fillna(fill_val)
            team_games[f'std_{col}'] = team_games[f'std_{col}'].fillna(team_games[f'roll_20_{col}'])
            
            std_weight = (team_games['games_played_season'] / 20).clip(upper=1.0)
            team_games[f'proj_{col}'] = (team_games[f'std_{col}'] * std_weight) + (team_games[f'roll_20_{col}'] * (1 - std_weight))
            
        proj_dict = team_games.set_index(['gameId', 'team'])[['proj_adj_fxGF', 'proj_adj_fxGA']].to_dict('index')
        
        for side in ['away', 'home']:
            df[f'{side}_proj_adj_fxGF'] = df.apply(
                lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_adj_fxGF', lg_avg_fxGF), axis=1
            )
            df[f'{side}_proj_adj_fxGA'] = df.apply(
                lambda r: proj_dict.get((r['gameId'], r[f'{side}_team']), {}).get('proj_adj_fxGA', lg_avg_fxGA), axis=1
            )
            
        df = df.dropna(subset=['away_proj_adj_fxGF', 'home_proj_adj_fxGF'])
        df.to_csv(os.path.join(config.DATA_DIR, "model_features.csv"), index=False)
        
        return {"status": "GREEN", "row_count": len(df), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}

if __name__ == "__main__":
    print(generate_features())
