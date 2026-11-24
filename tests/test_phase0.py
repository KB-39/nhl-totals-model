import os
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import pytest

import config
import features
import forward_log
from archive import append_csv
from dailyfaceoff import _parse_status
from forward_log import _resolve_row_pick, compute_clv_stats, compute_official_action_stats, grade_pick_outcome
from goalies import lookup_goalie_gsax, normalize_goalie_name
from market_lines import american_to_implied_prob
from project import build_base_pmf, determine_official_call, get_nhl_empirical_probs, tilt_pmf_to_mean
from skaters import get_game_skater_delta
from teams import normalize_team


def test_team_normalization():
    assert normalize_team("Utah Hockey Club") == "UTA"
    assert normalize_team("Montréal Canadiens") == "MTL"
    assert normalize_team("Unknown Team") == "Unknown Team"


def test_append_csv_idempotency(tmp_path):
    filepath = os.path.join(tmp_path, "test_archive.csv")
    fieldnames = ["id", "val"]
    rows = [{"id": "1", "val": "A"}, {"id": "2", "val": "B"}]

    assert append_csv(filepath, fieldnames, rows, ["id"]) == 2
    assert append_csv(filepath, fieldnames, rows, ["id"]) == 0

    rows_new = [{"id": "2", "val": "B"}, {"id": "3", "val": "C"}]
    assert append_csv(filepath, fieldnames, rows_new, ["id"]) == 1


def test_dailyfaceoff_status_parsing():
    assert _parse_status("Confirmed") == "CONFIRMED"
    assert _parse_status("Likely") == "PROJECTED"
    assert _parse_status("") == "UNKNOWN"
    assert _parse_status(None) == "UNKNOWN"
    assert _parse_status("None") == "UNKNOWN"


def test_goalie_name_normalization_and_alias():
    assert normalize_goalie_name("Lukáš Dostál") == "lukas dostal"
    ratings = {"daniel vladar": -0.11, "lukas dostal": 0.14}
    assert lookup_goalie_gsax("Dan Vladar", ratings) == pytest.approx(-0.11)
    assert lookup_goalie_gsax("Lukáš Dostál", ratings) == pytest.approx(0.14)
    assert lookup_goalie_gsax("Unknown Rookie", ratings) == 0.0


def test_american_odds_conversion():
    assert american_to_implied_prob(-110) == pytest.approx(110 / 210, abs=1e-5)
    assert american_to_implied_prob(100) == pytest.approx(0.5, abs=1e-5)
    assert american_to_implied_prob(None) is None


def test_pmf_tilting_and_integer_line_probs():
    base = build_base_pmf([4, 5, 5, 6, 6, 6, 7, 7, 8])
    tilted = tilt_pmf_to_mean(base, 6.40)
    mean = float(np.arange(len(tilted)) @ tilted)
    assert mean == pytest.approx(6.40, abs=1e-4)

    o60, u60, p60 = get_nhl_empirical_probs(tilted, 6.0)
    assert o60 + u60 + p60 == pytest.approx(1.0, abs=1e-3)
    assert p60 > 0.0

    o55, u55, p55 = get_nhl_empirical_probs(tilted, 5.5)
    assert p55 == 0.0
    assert o55 + u55 == pytest.approx(1.0, abs=1e-3)


def test_official_call_rules():
    pick, _, _ = determine_official_call(6.60, 5.5, 0.62, 0.38, -110, -110, False)
    assert pick == "PASS"

    pick, _, _ = determine_official_call(6.60, np.nan, np.nan, np.nan, None, None, True)
    assert pick == "PASS"

    pick, _, _ = determine_official_call(6.10, 5.5, 0.57, 0.43, -140, 120, True)
    assert pick == "PASS"

    pick, _, prob = determine_official_call(6.45, 6.0, 0.58, 0.42, -110, -110, True)
    assert pick == "OVER 6.0"
    assert prob == pytest.approx(0.58)

    pick, _, _ = determine_official_call(6.65, 6.5, 0.52, 0.48, -110, -110, True)
    assert pick == "PASS"


def test_skater_injury_delta_and_decay():
    skater_map = {
        ("COL", "nathan mackinnon"): {"name": "Nathan MacKinnon", "gp": 20.0, "imp": 0.60},
        ("COL", "old ir"): {"name": "Old IR", "gp": 2.0, "imp": 0.50},
    }
    team_gp_map = {"COL": 20, "MTL": 20}
    injuries = {
        "COL": [
            ("Nathan MacKinnon", "nathan mackinnon", "Out"),
            ("Old IR", "old ir", "Injured Reserve"),
        ]
    }
    delta, notes = get_game_skater_delta("MTL", "COL", skater_map, team_gp_map, injuries, transfer_weight=0.50)
    # Only MacKinnon (gp >= 3) applies: -0.60 * 1.0 * 0.50 = -0.30
    assert delta == pytest.approx(-0.30, abs=1e-4)
    assert "COL:MacKinnon(-0.30)" in notes


def test_clv_trigger_preservation(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(forward_log, "LOG_PATH", str(tmp_path / "predictions_log.csv"))

    sched = pd.DataFrame([{
        "game_id": "2026020999",
        "game_date": "2026-11-24",
        "start_time_utc": "2026-11-25T01:00:00Z",
        "away_team": "VGK",
        "home_team": "EDM",
        "status": "FUT",
    }])
    sched.to_csv(tmp_path / "schedule.csv", index=False)

    t1 = datetime(2026, 11, 24, 18, 0, tzinfo=timezone.utc)
    proj1 = pd.DataFrame([{
        "date": "2026-11-24", "game_id": "2026020999", "away": "VGK", "home": "EDM",
        "fair_total": 6.20, "fair_total_goalie": 6.20, "fair_total_final": 6.20,
        "goalies_verified": True, "book_line": 5.5, "over_odds": -110, "under_odds": -110,
        "book_over_pct": 0.58, "book_under_pct": 0.42,
        "official_pick": "OVER 5.5", "call_display": "🔥 Over 5.5 (58%)", "pick_prob": 0.58,
        "projection_timestamp": t1.isoformat(),
    }])
    proj1.to_csv(tmp_path / "projections.csv", index=False)
    res1 = forward_log.log_predictions(now=t1)
    assert res1["logged"] == 1

    # Market moves from 5.5 -> 6.0 before puck drop; trigger_book_line must stay 5.5 while closing updates to 6.0
    t2 = datetime(2026, 11, 25, 0, 45, tzinfo=timezone.utc)
    proj2 = proj1.copy()
    proj2["book_line"] = 6.0
    proj2["projection_timestamp"] = t2.isoformat()
    proj2.to_csv(tmp_path / "projections.csv", index=False)
    res2 = forward_log.log_predictions(now=t2)
    assert res2["updated"] == 1

    logged = pd.read_csv(tmp_path / "predictions_log.csv")
    assert float(logged.iloc[0]["trigger_book_line"]) == pytest.approx(5.5)
    assert float(logged.iloc[0]["closing_book_line"]) == pytest.approx(6.0)
    logged["game_date"] = "2026-11-24"
    clv = compute_clv_stats(logged, min_date="2026-11-24")
    assert clv["avg_line_clv"] == pytest.approx(0.5)


def test_forward_log_gate_and_push_grading():
    unverified_row = {
        "official_pick": "",
        "goalies_verified": "False",
        "book_line": 5.5,
        "fair_total_goalie": 6.40,
        "over_55_goalie_pct": 0.61,
    }
    assert _resolve_row_pick(unverified_row) == "PASS"

    assert grade_pick_outcome("OVER 6.0", 6.0) == "P"
    assert grade_pick_outcome("OVER 6.0", 7.0) == "W"
    assert grade_pick_outcome("UNDER 6.0", 5.0) == "W"

    df = pd.DataFrame([
        {
            "actual_total_goals": 7.0, "settlement_total_goals": 7.0,
            "official_pick": "OVER 6.0", "pick_prob": 0.61,
        },
        {
            "actual_total_goals": 6.0, "settlement_total_goals": 6.0,
            "official_pick": "OVER 6.0", "pick_prob": 0.58,
        },
        {
            "actual_total_goals": 5.0, "settlement_total_goals": 5.0,
            "official_pick": "", "goalies_verified": "True",
            "book_line": 6.5, "fair_total_goalie": 5.8,
            "book_under_pct": 0.62, "over_55_goalie_pct": 0.40,
        },
    ])
    stats = compute_official_action_stats(df)
    assert stats["w"] == 2 and stats["l"] == 0 and stats["p"] == 1
    assert stats["t1_w"] == 2 and stats["t1_l"] == 0


def test_features_no_lookahead(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    rows = [
        {"gameId": 1, "season": 2026, "game_date": "2026-10-10", "away_team": "BOS", "home_team": "NYR",
         "away_goals": 2, "home_goals": 3, "actual_total_goals": 5, "sportsbook_total_goals": 5,
         "away_5v5_fxGF": 1.5, "home_5v5_fxGF": 2.2, "away_5v5_fxGA": 2.2, "home_5v5_fxGA": 1.5,
         "away_sp_fxGF": 0.4, "home_sp_fxGF": 0.6, "away_sp_fxGA": 0.6, "home_sp_fxGA": 0.4,
         "away_5v5_hdGF": 0.6, "home_5v5_hdGF": 1.1, "away_5v5_hdGA": 1.1, "home_5v5_hdGA": 0.6},
        {"gameId": 2, "season": 2026, "game_date": "2026-10-12", "away_team": "NYR", "home_team": "BOS",
         "away_goals": 8, "home_goals": 7, "actual_total_goals": 15, "sportsbook_total_goals": 15,
         "away_5v5_fxGF": 5.0, "home_5v5_fxGF": 4.5, "away_5v5_fxGA": 4.5, "home_5v5_fxGA": 5.0,
         "away_sp_fxGF": 2.0, "home_sp_fxGF": 2.0, "away_sp_fxGA": 2.0, "home_sp_fxGA": 2.0,
         "away_5v5_hdGF": 2.5, "home_5v5_hdGF": 2.2, "away_5v5_hdGA": 2.2, "home_5v5_hdGA": 2.5},
    ]
    pd.DataFrame(rows).to_csv(os.path.join(tmp_path, "historical_games.csv"), index=False)
    res = features.generate_features()
    assert res["status"] == "GREEN"

    df_out = pd.read_csv(os.path.join(tmp_path, "model_features.csv"))
    g2 = df_out[df_out["gameId"] == 2].iloc[0]
    assert g2["away_proj_fxGF"] == pytest.approx(2.2, abs=1e-6)
    assert g2["away_proj_hdGF"] == pytest.approx(1.1, abs=1e-6)
