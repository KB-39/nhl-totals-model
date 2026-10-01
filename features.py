import pandas as pd
import os
import config

def generate_features():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date').reset_index(drop=True)
        
        away = df[['gameId', 'season', 'game_date', 'away_team', 'away_5v5_xGF', 'away_5v5_xGA', 'away_all_xGF']].copy()
        away.columns = ['gameId', 'season', 'game_date', 'team', 'xGF', 'xGA', 'all_xGF']
        
        home = df[['gameId', 'season', 'game_date', 'home_team', 'home_5v5_xGF', 'home_5v5_xGA', 'home_all_xGF']].copy()
        home.columns = ['gameId', 'season', 'game_date', 'team', 'xGF', 'xGA', 'all_xGF']
        
        team_games = pd.concat([away, home]).sort_values(['team', 'game_date']).reset_index(drop=True)
        
        # SPECIAL TEAMS MATH (All xGF - 5v5 xGF = PP/Extra Attacker xGF)
        team_games['pp_xGF'] = team_games['all_xGF'] - team_games['xGF']
        
        # REST / B2B MATH (Known before puck drop)
        team_games['prev_game_date'] = team_games.groupby('team')['game_date'].shift(1)
        team_games['rest_days'] = (team_games['game_date'] - team_games['prev_game_date']).dt.days
        team_games['b2b'] = (team_games['rest_days'] == 1).astype(int)
        
        # SHIFT TO PREVENT LOOK-AHEAD
        team_games['past_xGF'] = team_games.groupby('team')['xGF'].shift(1)
        team_games['past_xGA'] = team_games.groupby('team')['xGA'].shift(1)
        team_games['past_pp_xGF'] = team_games.groupby('team')['pp_xGF'].shift(1)
        
        # ROLLING AVERAGES
        team_games['games_played_season'] = team_games.groupby(['team', 'season']).cumcount()
        
        for col in ['xGF', 'xGA', 'pp_xGF']:
            team_games[f'roll_20_{col}'] = team_games.groupby('team')[f'past_{col}'].transform(lambda x: x.rolling(20, min_periods=1).mean())
            team_games[f'std_{col}'] = team_games.groupby(['team', 'season'])[f'past_{col}'].transform(lambda x: x.expanding().mean())
        
        # LEAGUE AVERAGES FOR SHRINKAGE
        league_avgs = {col: team_games[col].mean() for col in ['xGF', 'xGA', 'pp_xGF']}
        
        for col in ['xGF', 'xGA', 'pp_xGF']:
            team_games[f'roll_20_{col}'] = team_games[f'roll_20_{col}'].fillna(league_avgs[col])
            team_games[f'std_{col}'] = team_games[f'std_{col}'].fillna(team_games[f'roll_20_{col}'])
            
            std_weight = (team_games['games_played_season'] / 20).clip(upper=1.0)
            team_games[f'proj_{col}'] = (team_games[f'std_{col}'] * std_weight) + (team_games[f'roll_20_{col}'] * (1 - std_weight))
        
        # MAP TO GAMES
        proj_dict = team_games.set_index(['gameId', 'team'])[['proj_xGF', 'proj_xGA', 'proj_pp_xGF', 'b2b']].to_dict('index')
        
        for side in ['away', 'home']:
            for metric, lg_avg in zip(['proj_xGF', 'proj_xGA', 'proj_pp_xGF'], ['xGF', 'xGA', 'pp_xGF']):
                df[f'{side}_{metric}'] = df.apply(lambda x: proj_dict.get((x['gameId'], x[f'{side}_team']), {}).get(metric, league_avgs[lg_avg]), axis=1)
            df[f'{side}_b2b'] = df.apply(lambda x: proj_dict.get((x['gameId'], x[f'{side}_team']), {}).get('b2b', 0), axis=1)
        
        df = df.dropna(subset=['away_proj_xGF', 'home_proj_xGF'])
        df.to_csv(os.path.join(config.DATA_DIR, "model_features.csv"), index=False)
        
        return {"status": "GREEN", "row_count": len(df), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}

if __name__ == "__main__":
    print(generate_features())
