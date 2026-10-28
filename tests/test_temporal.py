# tests/test_temporal.py
import pytest
import pandas as pd
import numpy as np
import os
import config
from features import generate_features
from gate import run_gate

def test_temporal_leakage_invariance(tmp_path, monkeypatch):
    """
    Audit test: Modifying future games in historical_games.csv
    must NOT alter the engineered features of past games.
    """
    test_csv = os.path.join(tmp_path, "historical_games.csv")
    out_csv = os.path.join(tmp_path, "model_features.csv")
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    
    # 3 games across 3 dates
    base_data = pd.DataFrame([
        {"gameId": 1, "season": 2023, "game_date": "2023-10-10", "away_team": "BOS", "home_team": "TOR", "away_goals": 2, "home_goals": 3, "actual_total_goals": 5, "away_5v5_fxGF": 2.1, "home_5v5_fxGF": 2.5, "away_5v5_fxGA": 2.5, "home_5v5_fxGA": 2.1},
        {"gameId": 2, "season": 2023, "game_date": "2023-10-12", "away_team": "BOS", "home_team": "MTL", "away_goals": 3, "home_goals": 1, "actual_total_goals": 4, "away_5v5_fxGF": 3.0, "home_5v5_fxGF": 1.5, "away_5v5_fxGA": 1.5, "home_5v5_fxGA": 3.0},
        {"gameId": 3, "season": 2023, "game_date": "2023-10-14", "away_team": "TOR", "home_team": "MTL", "away_goals": 4, "home_goals": 2, "actual_total_goals": 6, "away_5v5_fxGF": 2.8, "home_5v5_fxGF": 2.0, "away_5v5_fxGA": 2.0, "home_5v5_fxGA": 2.8},
    ])
    base_data.to_csv(test_csv, index=False)
    
    res1 = generate_features()
    assert res1["status"] == "GREEN"
    df1 = pd.read_csv(out_csv)
    game1_features_orig = df1.loc[df1['gameId'] == 1, ['away_proj_fxGF', 'home_proj_fxGF']].to_dict()
    
    # Corrupt game 3 (future game) with extreme values
    corrupted_data = base_data.copy()
    corrupted_data.loc[corrupted_data['gameId'] == 3, 'away_5v5_fxGF'] = 99.0
    corrupted_data.loc[corrupted_data['gameId'] == 3, 'home_5v5_fxGF'] = 99.0
    corrupted_data.to_csv(test_csv, index=False)
    
    res2 = generate_features()
    assert res2["status"] == "GREEN"
    df2 = pd.read_csv(out_csv)
    game1_features_after = df2.loc[df2['gameId'] == 1, ['away_proj_fxGF', 'home_proj_fxGF']].to_dict()
    
    # Game 1 features must remain identical regardless of future manipulation
    assert game1_features_orig == game1_features_after

def test_gate_fails_closed_on_missing_files(tmp_path, monkeypatch):
    """
    Audit test: Gate function must fail closed (YELLOW/RED) when files are missing.
    Never return GREEN on incomplete inputs.
    """
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(config, "REPORTS_DIR", str(tmp_path))
    
    res = run_gate()
    assert res["status"] in ["YELLOW", "RED"]
    assert res["status"] != "GREEN"
