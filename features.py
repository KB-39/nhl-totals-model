# features.py
import os
import pandas as pd
import numpy as np
import config


def generate_features():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "historical_games.csv"))
        df["game_date"] = pd.to_datetime(df["game_date"])
        df = df.sort_values("game_date").reset_index(drop=True)

        away = df[[
            "gameId", "season", "game_date", "away_team",
            "away_5v5_fxGF", "away_5v5_fxGA", "away_sp_fxGF", "away_sp_fxGA",
            "away_5v5_hdGF", "away_5v5_hdGA"
        ]].copy()
        away.columns = ["gameId", "season", "game_date", "team", "fxGF", "fxGA", "sp_fxGF", "sp_fxGA", "hdGF", "hdGA"]

        home = df[[
            "gameId", "season", "game_date", "home_team",
            "home_5v5_fxGF", "home_5v5_fxGA", "home_sp_fxGF", "home_sp_fxGA",
            "home_5v5_hdGF", "home_5v5_hdGA"
        ]].copy()
        home.columns = ["gameId", "season", "game_date", "team", "fxGF", "fxGA", "sp_fxGF", "sp_fxGA", "hdGF", "hdGA"]

        team_games = pd.concat([away, home]).sort_values(["game_date", "team", "gameId"]).reset_index(drop=True)

        team_games["games_played_season"] = team_games.groupby(["team", "season"]).cumcount()
        team_games["completed_gp"] = team_games["games_played_season"] + 1

        defaults = {"fxGF": 2.0, "fxGA": 2.0, "sp_fxGF": 0.5, "sp_fxGA": 0.5, "hdGF": 0.8, "hdGA": 0.8}
        halflives = {"fxGF": 15, "fxGA": 15, "sp_fxGF": 15, "sp_fxGA": 15, "hdGF": 25, "hdGA": 25}

        for col in ["fxGF", "fxGA", "sp_fxGF", "sp_fxGA", "hdGF", "hdGA"]:
            hl = halflives[col]
            team_games[f"past_{col}"] = team_games.groupby("team")[col].shift(1)

            past_clean = team_games[f"past_{col}"].fillna(defaults[col])
            team_games[f"trailing_lg_{col}"] = past_clean.expanding(min_periods=1).mean()
            lg_fill = team_games[f"trailing_lg_{col}"]

            team_games[f"ewm_{col}"] = team_games.groupby("team")[f"past_{col}"].transform(
                lambda x: x.ewm(halflife=hl, min_periods=1).mean()
            )
            team_games[f"std_{col}"] = team_games.groupby(["team", "season"])[f"past_{col}"].transform(
                lambda x: x.expanding().mean()
            )
            team_games[f"ewm_{col}"] = team_games[f"ewm_{col}"].fillna(lg_fill)
            team_games[f"std_{col}"] = team_games[f"std_{col}"].fillna(team_games[f"ewm_{col}"])

            std_weight = (team_games["games_played_season"] / 20).clip(upper=1.0) * 0.50
            team_games[f"proj_{col}"] = (team_games[f"std_{col}"] * std_weight) + (team_games[f"ewm_{col}"] * (1 - std_weight))

            team_games[f"post_ewm_{col}"] = team_games.groupby("team")[col].transform(
                lambda x: x.ewm(halflife=hl, min_periods=1).mean()
            )
            team_games[f"post_std_{col}"] = team_games.groupby(["team", "season"])[col].transform(
                lambda x: x.expanding().mean()
            )
            team_games[f"post_ewm_{col}"] = team_games[f"post_ewm_{col}"].fillna(lg_fill)
            team_games[f"post_std_{col}"] = team_games[f"post_std_{col}"].fillna(team_games[f"post_ewm_{col}"])

            post_weight = (team_games["completed_gp"] / 20).clip(upper=1.0) * 0.50
            team_games[f"post_proj_{col}"] = (team_games[f"post_std_{col}"] * post_weight) + (team_games[f"post_ewm_{col}"] * (1 - post_weight))

        stat_cols = [
            "proj_fxGF", "proj_fxGA", "post_proj_fxGF", "post_proj_fxGA", "post_ewm_fxGF", "post_ewm_fxGA",
            "proj_sp_fxGF", "proj_sp_fxGA", "post_proj_sp_fxGF", "post_proj_sp_fxGA", "post_ewm_sp_fxGF", "post_ewm_sp_fxGA",
            "proj_hdGF", "proj_hdGA", "post_proj_hdGF", "post_proj_hdGA", "post_ewm_hdGF", "post_ewm_hdGA",
        ]
        team_feats = team_games[["gameId", "team"] + stat_cols].drop_duplicates(subset=["gameId", "team"])

        away_feats = team_feats.rename(columns={"team": "away_team", **{c: f"away_{c}" for c in stat_cols}})
        home_feats = team_feats.rename(columns={"team": "home_team", **{c: f"home_{c}" for c in stat_cols}})

        df = df.merge(away_feats, on=["gameId", "away_team"], how="left")
        df = df.merge(home_feats, on=["gameId", "home_team"], how="left")

        df = df.dropna(subset=["away_proj_fxGF", "home_proj_fxGF", "away_proj_sp_fxGF", "away_proj_hdGF"])
        df.to_csv(os.path.join(config.DATA_DIR, "model_features.csv"), index=False)

        return {"status": "GREEN", "row_count": len(df), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}


if __name__ == "__main__":
    print(generate_features())
