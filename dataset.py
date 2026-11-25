# dataset.py
import os
from io import StringIO
import pandas as pd
import requests
import config
from teams import normalize_team


def build_historical_dataset():
    """
    Hard-fails (uncaught raise) on MoneyPuck schema drift rather than silently
    substituting base fxGF/fxGA for high-danger xG. Silent substitution would
    make hdGF/fxGF exact duplicates and invalidate the 12-feature Ridge.
    """
    url = "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,application/csv"}

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    df = pd.read_csv(StringIO(response.text))
    df = df[df["gameId"].astype(str).str[4:6] == "02"].copy()

    cmap = {str(c).lower(): c for c in df.columns}
    sv_col_for = cmap.get("flurryscorevenueadjustedxgoalsfor") or cmap.get("flurryadjustedxgoalsfor")
    sv_col_ag = cmap.get("flurryscorevenueadjustedxgoalsagainst") or cmap.get("flurryadjustedxgoalsagainst")
    fl_col_for = cmap.get("flurryadjustedxgoalsfor") or cmap.get("xgoalsfor")
    fl_col_ag = cmap.get("flurryadjustedxgoalsagainst") or cmap.get("xgoalsagainst")
    hd_col_for = cmap.get("highdangerxgoalsfor")
    hd_col_ag = cmap.get("highdangerxgoalsagainst")

    # --- HARD SCHEMA GUARDS (uncaught by design) ---
    if not sv_col_for or not sv_col_ag:
        raise RuntimeError(
            "MoneyPuck schema changed: score-venue-adjusted xG columns missing. "
            f"Found sv_col_for={sv_col_for!r}, sv_col_ag={sv_col_ag!r}. "
            f"Available columns (first 30): {sorted(cmap.keys())[:30]}"
        )
    if not fl_col_for or not fl_col_ag:
        raise RuntimeError(
            "MoneyPuck schema changed: flurry-adjusted xG columns missing "
            "(required for special-teams feature construction). "
            f"Found fl_col_for={fl_col_for!r}, fl_col_ag={fl_col_ag!r}."
        )
    if not hd_col_for or not hd_col_ag:
        raise RuntimeError(
            "MoneyPuck schema changed: highdangerxgoalsfor/highdangerxgoalsagainst missing. "
            "Refusing to substitute base fxGF/fxGA — that would make HD features exact "
            "duplicates of the base features and silently invalidate the 12-feature Ridge. "
            f"Found hd_col_for={hd_col_for!r}, hd_col_ag={hd_col_ag!r}."
        )

    try:
        # 1. All-situations
        df_all = df[df["situation"] == "all"].copy()
        df_all["team"] = df_all["team"].apply(normalize_team)
        home_all = df_all[df_all["home_or_away"] == "HOME"].drop_duplicates(subset=["gameId"]).set_index("gameId")
        away_all = df_all[df_all["home_or_away"] == "AWAY"].drop_duplicates(subset=["gameId"]).set_index("gameId")

        # 2. 5v5
        df_5v5 = df[df["situation"] == "5on5"].copy()
        df_5v5["team"] = df_5v5["team"].apply(normalize_team)
        home_5v5 = df_5v5[df_5v5["home_or_away"] == "HOME"].drop_duplicates(subset=["gameId"]).set_index("gameId")
        away_5v5 = df_5v5[df_5v5["home_or_away"] == "AWAY"].drop_duplicates(subset=["gameId"]).set_index("gameId")

        valid_idx = home_all.index.intersection(away_all.index).intersection(home_5v5.index).intersection(away_5v5.index)

        games = pd.DataFrame(index=valid_idx)
        games["season"] = home_all.loc[valid_idx, "season"]
        games["game_date"] = pd.to_datetime(home_all.loc[valid_idx, "gameDate"].astype(str), format="%Y%m%d").dt.strftime("%Y-%m-%d")
        games["away_team"] = away_all.loc[valid_idx, "team"]
        games["home_team"] = home_all.loc[valid_idx, "team"]

        # Targets
        games["away_goals"] = away_all.loc[valid_idx, "goalsFor"]
        games["home_goals"] = home_all.loc[valid_idx, "goalsFor"]
        games["actual_total_goals"] = games["away_goals"] + games["home_goals"]
        games["sportsbook_total_goals"] = games.apply(
            lambda r: r["actual_total_goals"] + 1.0 if r["away_goals"] == r["home_goals"] else r["actual_total_goals"],
            axis=1
        )

        # Base 5v5 (score-venue flurry-adjusted)
        games["away_5v5_fxGF"] = away_5v5.loc[valid_idx, sv_col_for]
        games["home_5v5_fxGF"] = home_5v5.loc[valid_idx, sv_col_for]
        games["away_5v5_fxGA"] = away_5v5.loc[valid_idx, sv_col_ag]
        games["home_5v5_fxGA"] = home_5v5.loc[valid_idx, sv_col_ag]

        # Special Teams (All − 5v5, flurry-adjusted)
        games["away_sp_fxGF"] = away_all.loc[valid_idx, fl_col_for] - away_5v5.loc[valid_idx, fl_col_for]
        games["home_sp_fxGF"] = home_all.loc[valid_idx, fl_col_for] - home_5v5.loc[valid_idx, fl_col_for]
        games["away_sp_fxGA"] = away_all.loc[valid_idx, fl_col_ag] - away_5v5.loc[valid_idx, fl_col_ag]
        games["home_sp_fxGA"] = home_all.loc[valid_idx, fl_col_ag] - home_5v5.loc[valid_idx, fl_col_ag]

        # 5v5 High-Danger
        games["away_5v5_hdGF"] = away_5v5.loc[valid_idx, hd_col_for]
        games["home_5v5_hdGF"] = home_5v5.loc[valid_idx, hd_col_for]
        games["away_5v5_hdGA"] = away_5v5.loc[valid_idx, hd_col_ag]
        games["home_5v5_hdGA"] = home_5v5.loc[valid_idx, hd_col_ag]

        games = games.dropna(subset=[
            "actual_total_goals", "sportsbook_total_goals",
            "away_5v5_fxGF", "home_5v5_fxGA", "away_sp_fxGF", "home_sp_fxGA",
            "away_5v5_hdGF", "home_5v5_hdGA"
        ])
        games = games.sort_values("game_date").reset_index()
        games = games[games["away_team"] != games["home_team"]]

        os.makedirs(config.DATA_DIR, exist_ok=True)
        games.to_csv(os.path.join(config.DATA_DIR, "historical_games.csv"), index=False)

        return {"status": "GREEN", "row_count": len(games), "error": ""}
    except Exception as e:
        return {"status": "RED", "row_count": 0, "error": str(e)}


if __name__ == "__main__":
    print(build_historical_dataset())
