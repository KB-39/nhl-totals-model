import os
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import pytest

import config
import features
import forward_log
from archive import append_csv
from dailyfaceoff import _parse_status
from forward_log import _resolve_row_pick, compute_clv_stats, compute_official_action_stats, grade_pick_outcome
from goalies import lookup_goalie_gsax, normalize_goalie_name
from historical_backtest import _tercile_table
from market_lines import _extract_consensus_from_espn, _implied_prob_to_american, american_to_implied_prob
from prediction_markets import _to_kalshi_code, kalshi_taker_fee
from project import _is_verified_starter, build_base_pmf, determine_official_call, get_nhl_empirical_probs, tilt_pmf_to_mean
from signals import _calc_ev_and_fair_odds, _call_prefix, _format_recap_call, _safe_float
from skaters import get_game_skater_delta
from teams import normalize_team


def test_team_normalization():
    assert normalize_team("Utah Hockey Club") == "UTA"
    assert normalize_team("Montréal Canadiens") == "MTL"
    assert normalize_team("Unknown Team") == "Unknown Team"


def test_append_csv_idempotency_and_zero_byte_file(tmp_path):
    filepath = os.path.join(tmp_path, "test_archive.csv")
    open(filepath, "w").close()

    fieldnames = ["id", "val"]
    rows = [{"id": "1", "val": "A"}, {"id": "2", "val": "B"}]

    assert append_csv(filepath, fieldnames, rows, ["id"]) == 2
    assert append_csv(filepath, fieldnames, rows, ["id"]) == 0

    rows_new = [{"id": "2", "val": "B"}, {"id": "3", "val": "C"}]
    assert append_csv(filepath, fieldnames, rows_new, ["id"]) == 1

    df = pd.read_csv(filepath)
    assert list(df.columns) == fieldnames
    assert len(df) == 3


def test_dailyfaceoff_status_parsing():
    assert _parse_status("Confirmed") == "CONFIRMED"
    assert _parse_status("Likely") == "PROJECTED"
    assert _parse_status("") == "UNKNOWN"
    assert _parse_status(None) == "UNKNOWN"
    assert _parse_status("None") == "UNKNOWN"


def test_verified_starter_rejects_unknown_confirmed():
    ok, _, status = _is_verified_starter("UNKNOWN (CONFIRMED)")
    assert ok is False
    assert status == "CONFIRMED"

    ok2, name2, _ = _is_verified_starter("Connor Hellebuyck (CONFIRMED)")
    assert ok2 is True
    assert name2 == "Connor Hellebuyck"


def test_goalie_name_normalization_and_alias():
    assert normalize_goalie_name("Lukáš Dostál") == "lukas dostal"
    ratings = {"daniel vladar": -0.11, "lukas dostal": 0.14}
    assert lookup_goalie_gsax("Dan Vladar", ratings) == pytest.approx(-0.11)
    assert lookup_goalie_gsax("Lukáš Dostál", ratings) == pytest.approx(0.14)
    assert lookup_goalie_gsax("Unknown Rookie", ratings) == 0.0


def test_american_odds_and_consensus_split_guard():
    assert american_to_implied_prob(-110) == pytest.approx(110 / 210, abs=1e-5)
    assert american_to_implied_prob(100) == pytest.approx(0.5, abs=1e-5)
    assert american_to_implied_prob(None) is None
    assert _implied_prob_to_american(0.50) == 100.0

    line, oo, uo, n = _extract_consensus_from_espn([
        {"overUnder": 5.5, "overOdds": -120, "underOdds": 100},
        {"overUnder": 6.5, "overOdds": 110, "underOdds": -130},
    ])
    assert line is None and oo is None and uo is None and n == 2


def test_prediction_markets_helpers():
    assert kalshi_taker_fee(0.50) == pytest.approx(0.0175, abs=1e-5)
    assert _to_kalshi_code("TBL") == "TB"
    assert _to_kalshi_code("LAK") == "LA"
    assert _to_kalshi_code("WPG") == "WPG"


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


def test_official_call_rules_and_lock_window():
    pick, _, _ = determine_official_call(6.60, 5.5, 0.62, 0.38, -110, -110, False)
    assert pick == "PASS"

    pick, _, _ = determine_official_call(6.60, np.nan, np.nan, np.nan, None, None, True)
    assert pick == "PASS"

    pick, _, _ = determine_official_call(6.40, 5.5, 0.59, 0.41, -130, 110, True)
    assert pick == "PASS"

    pick_early, disp_early, prob_early = determine_official_call(6.45, 6.0, 0.58, 0.42, -110, -110, True, within_lock_window=False)
    assert pick_early == "PASS"
    assert "Early Value" in disp_early
    assert prob_early == pytest.approx(0.58)

    pick, _, prob = determine_official_call(6.45, 6.0, 0.58, 0.42, -110, -110, True, within_lock_window=True)
    assert pick == "OVER 6.0"
    assert prob == pytest.approx(0.58)

    pick, _, _ = determine_official_call(6.65, 6.5, 0.52, 0.48, -110, -110, True)
    assert pick == "PASS"


def test_skater_injury_delta_star_filter_and_alias():
    skater_map = {
        ("COL", "nathan mackinnon"): {"name": "Nathan MacKinnon", "gp": 20.0, "toi_pg": 22.0, "imp": 0.30},
        ("ANA", "alexander killorn"): {"name": "Alexander Killorn", "gp": 20.0, "toi_pg": 18.0, "imp": 0.10},
        ("COL", "role player"): {"name": "Role Player", "gp": 20.0, "toi_pg": 11.5, "imp": 0.40},
        ("COL", "old ir"): {"name": "Old IR", "gp": 2.0, "toi_pg": 19.0, "imp": 0.50},
    }
    team_gp_map = {"COL": 20, "ANA": 20}
    injuries = {
        "COL": [
            ("Nathan MacKinnon", "nathan mackinnon", "Out"),
            ("Role Player", "role player", "Out"),
            ("Old IR", "old ir", "Injured Reserve"),
        ],
        "ANA": [
            ("Alex Killorn", "alex killorn", "Out"),
        ],
    }
    delta, notes = get_game_skater_delta("ANA", "COL", skater_map, team_gp_map, injuries, transfer_weight=1.00)
    # Only stars >= 17.5m with gp >= 3 apply: -0.30 - 0.10 = -0.40 (Role Player 11.5m skipped)
    assert delta == pytest.approx(-0.40, abs=1e-4)
    assert "COL:MacKinnon(-0.30)" in notes
    assert "ANA:Killorn(-0.10)" in notes
    assert "Role" not in notes


def test_signals_nan_safety_recap_and_prefix():
    assert _safe_float(np.nan, 0.0) == 0.0
    assert _calc_ev_and_fair_odds(np.nan, -110) == (None, None, None)
    assert _call_prefix(0.62, True) == "🔥🔥 🔥"
    assert _call_prefix(0.62, False) == "🔥🔥 🧊"
    assert _format_recap_call({"call_display": "➖ Pass (6.53 vs 6.5)", "trigger_prob": 0.56}, "UNDER 6.5") == "🧊 UNDER 6.5 (56%)"


def test_tercile_table_handles_ties():
    df_ties = pd.DataFrame({
        "fair": [6.2, 6.2, 6.2, 6.2, 6.2, 6.2],
        "actual": [5.0, 6.0, 7.0, 5.0, 6.0, 8.0],
    })
    lines = _tercile_table(df_ties, 5.5, "5.5")
    assert any("Insufficient unique" in l for l in lines)


def test_clv_trigger_and_revert_preservation(tmp_path, monkeypatch):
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

    t1 = datetime(2026, 11, 24, 23, 45, tzinfo=timezone.utc)
    proj1 = pd.DataFrame([{
        "date": "2026-11-24", "game_id": "2026020999", "away": "VGK", "home": "EDM",
        "fair_total": 6.20, "fair_total_goalie": 6.20, "fair_total_final": 6.20,
        "goalies_verified": True, "book_line": 5.5, "over_odds": -110, "under_odds": -110,
        "book_over_pct": 0.61, "book_under_pct": 0.39,
        "official_pick": "OVER 5.5", "call_display": "🔥 Over 5.5 (61%)", "pick_prob": 0.61,
        "projection_timestamp": t1.isoformat(),
    }])
    proj1.to_csv(tmp_path / "projections.csv", index=False)
    assert forward_log.log_predictions(now=t1)["logged"] == 1

    t2 = datetime(2026, 11, 25, 0, 45, tzinfo=timezone.utc)
    proj2 = proj1.copy()
    proj2["book_line"] = 6.0
    proj2["official_pick"] = "PASS"
    proj2["call_display"] = "⏳ Pending Goalies"
    proj2["pick_prob"] = 0.0
    proj2["projection_timestamp"] = t2.isoformat()
    proj2.to_csv(tmp_path / "projections.csv", index=False)
    assert forward_log.log_predictions(now=t2)["updated"] == 1

    logged = pd.read_csv(tmp_path / "predictions_log.csv")
    row = logged.iloc[0]
    assert str(row["was_triggered"]).lower() == "true"
    assert row["trigger_pick"] == "OVER 5.5"
    assert float(row["trigger_prob"]) == pytest.approx(0.61)
    assert float(row["trigger_book_line"]) == pytest.approx(5.5)
    assert float(row["closing_book_line"]) == pytest.approx(6.0)
    assert _resolve_row_pick(row) == "OVER 5.5"

    logged["game_date"] = "2026-11-24"
    clv = compute_clv_stats(logged, min_date="2026-11-24")
    assert clv["avg_line_clv"] == pytest.approx(0.5)


def test_forward_log_no_fabrication_and_push_grading():
    legacy_blank = {
        "official_pick": "",
        "was_triggered": "",
        "goalies_verified": "True",
        "book_line": 5.5,
        "fair_total_goalie": 6.40,
        "over_55_goalie_pct": 0.61,
    }
    assert _resolve_row_pick(legacy_blank) == "PASS"

    assert grade_pick_outcome("OVER 6.0", 6.0) == "P"
    assert grade_pick_outcome("OVER 6.0", 7.0) == "W"
    assert grade_pick_outcome("UNDER 6.0", 5.0) == "W"

    df = pd.DataFrame([
        {
            "actual_total_goals": 7.0, "settlement_total_goals": 7.0,
            "official_pick": "OVER 6.0", "was_triggered": "True", "trigger_pick": "OVER 6.0",
            "trigger_prob": 0.61, "pick_prob": 0.57,
        },
        {
            "actual_total_goals": 6.0, "settlement_total_goals": 6.0,
            "official_pick": "OVER 6.0", "was_triggered": "True", "trigger_pick": "OVER 6.0",
            "trigger_prob": 0.58, "pick_prob": 0.58,
        },
        {
            "actual_total_goals": 5.0, "settlement_total_goals": 5.0,
            "official_pick": "PASS", "was_triggered": "True", "trigger_pick": "UNDER 6.5",
            "trigger_prob": 0.62, "pick_prob": 0.0,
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
