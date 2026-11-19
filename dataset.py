# dataset.py
import pandas as pd
import requests
import os
import config
from teams import normalize_team
from io import StringIO


def build_historical_dataset():
    try:
        url = "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv"
        headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,application/csv"}

        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        df = pd.read_csv(StringIO(response.text))
        df = df[df['gameId'].astype(str).str[4:6] == '02'].copy()

        # 1. All-situations
        df_all = df[df['situation'] == 'all'].copy()
        df_all['team'] = df_all['team'].apply(normalize_team)
        home_all = df_all[df_all['home_or_away'] == 'HOME'].drop_duplicates(subset=['gameId']).set_index('gameId')
        away_all = df_all[df_all['home_or_away'] == 'AWAY'].drop_duplicates(subset=['gameId']).set_index('gameId')

        # 2. 5v5
        df_5v5 = df[df['situation'] == '5on5'].copy()
        df_5v5['team'] = df_5v5['team'].apply(normalize_team)
        home_5v5 = df_5v5[df_5v5['home_or_away'] == 'HOME'].drop_duplicates(subset=['gameId']).set_index('gameId')
        away_5v5 = df_5v5[df_5v5['home_or_away'] == 'AWAY'].drop_duplicates(subset=['gameId']).set_index('gameId')

        valid_idx = home_all.index.intersection(away_all.index).intersection(home_5v5.index).intersection(away_5v5.index)

        games = pd.DataFrame(index=valid_idx)
        games['season'] = home_all.loc[valid_idx, 'season']
        games['game_date'] = pd.to_datetime(home_all.loc[valid_idx, 'gameDate'].astype(str), format='%Y%m%d').dt.strftime('%Y-%m-%d')
        games['away_team'] = away_all.loc[valid_idx, 'team']
        games['home_team'] = home_all.loc[valid_idx, 'team']

        # Target
        games['away_goals'] = away_all.loc[valid_idx, 'goalsFor']
        games['home_goals'] = home_all.loc[valid_idx, 'goalsFor']
        games['actual_total_goals'] = games['away_goals'] + games['home_goals']

        # Base 5v5 (Score-Venue Adjusted)
        sv_col_for = 'flurryScoreVenueAdjustedxGoalsFor' if 'flurryScoreVenueAdjustedxGoalsFor' in away_5v5.columns else 'flurryAdjustedxGoalsFor'
        sv_col_ag = 'flurryScoreVenueAdjustedxGoalsAgainst' if 'flurryScoreVenueAdjustedxGoalsAgainst' in away_5v5.columns else 'flurryAdjustedxGoalsAgainst'

        games['away_5v5_fxGF'] = away_5v5.loc[valid_idx, sv_col_for]
        games['home_5v5_fxGF'] = home_5v5.loc[valid_idx, sv_col_for]
        games['away_5v5_fxGA'] = away_5v5.loc[valid_idx, sv_col_ag]
        games['home_5v5_fxGA'] = home_5v5.loc[valid_idx, sv_col_ag]

        # Special Teams / Other Situations xG (All - 5v5)
        games['away_sp_fxGF'] = away_all.loc[valid_idx, 'flurryAdjustedxGoalsFor'] - away_5v5.loc[valid_idx, 'flurryAdjustedxGoalsFor']
        games['home_sp_fxGF'] = home_all.loc[valid_idx, 'flurryAdjustedxGoalsFor'] - home_5v5.loc[valid_idx, 'flurryAdjustedxGoalsFor']
        games['away_sp_fxGA'] = away_all.loc[valid_idx, 'flurryAdjustedxGoalsAgainst'] - away_5v5.loc[valid_idx, 'flurryAdjustedxGoalsAgainst']
        games['home_sp_fxGA'] = home_all.loc[valid_idx, 'flurryAdjustedxGoalsAgainst'] - home_5v5.loc[valid_idx, 'flurryAdjustedxGoalsAgainst']

        # NEW: 5v5 Pace (Total Unblocked Shot Attempts in game)
        pace_for = 'unblockedShotAttemptsFor' if 'unblockedShotAttemptsFor' in away_5v5.columns else 'shotAttemptsFor'
        pace_ag = 'unblockedShotAttemptsAgainst' if 'unblockedShotAttemptsAgainst' in away_5v5.columns else 'shotAttemptsAgainst'
        games['away_5v5_pace'] = away_5v5.loc[valid_idx, pace_for] + away_5v5.loc[valid_idx, pace_ag]
        games['home_5v5_pace'] = home_5v5.loc[valid_idx, pace_for] + home_5v5.loc[valid_idx, pace_ag]

        games = games.dropna(subset=['actual_total_goals', 'away_5v5_fxGF', 'home_5v5_fxGA', 'away_sp_fxGF', 'home_sp_fxGA', 'away_5v5_pace', 'home_5v5_pace'])
        games = games.sort_values('game_date').reset_index()
        games = games[games['away_team'] != games['home_team']]

        os.makedirs(config.DATA_DIR, exist_ok=True)
        games.to_csv(os.path.join(config.DATA_DIR, "historical_games.csv"), index=False)

        return {"status": "GREEN", "row_count": len(games), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}


if __name__ == "__main__":
    print(build_historical_dataset())
