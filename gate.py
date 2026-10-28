# gate.py
import pandas as pd
import numpy as np
import os
import config
from datetime import datetime, timezone
from betting import remove_vig_multiplicative

CLOSING_WINDOW_MINUTES = 120.0
ACTIVE_MODEL_VERSION = "v1.8.0_ShrunkMarket"

def run_gate():
    try:
        pred_path = os.path.join(config.DATA_DIR, "predictions.csv")
        odds_path = os.path.join(config.DATA_DIR, "odds_snapshots.csv")
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        
        if not os.path.exists(pred_path) or not os.path.exists(odds_path) or not os.path.exists(sched_path):
            return {"status": "YELLOW", "gate_status": "NOT_ESTABLISHED", "error": "Missing required data files."}
            
        preds = pd.read_csv(pred_path)
        odds = pd.read_csv(odds_path)
        sched = pd.read_csv(sched_path)
        
        valid_bets = ['PAPER_BET_OVER', 'PAPER_BET_UNDER']
        bets = preds[preds['bet'].isin(valid_bets)].copy()
        
        # Deduplicate to evaluate only the earliest authorized pregame bet per game (first signal)
        bets = bets.sort_values('prediction_timestamp').drop_duplicates(subset=['game_id'], keep='first')
        
        if bets.empty:
            report = [
                "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V6)",
                "- **Gate Status**: NOT_ESTABLISHED",
                "- **Total Bets Tracked**: 0",
                "",
                "*Waiting for official PAPER_BETs to be logged.*"
            ]
            os.makedirs(config.REPORTS_DIR, exist_ok=True)
            with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
                f.write("\n".join(report))
            return {"status": "YELLOW", "gate_status": "NOT_ESTABLISHED", "error": "No valid PAPER_BETs found."}
            
        odds['retrieved_dt'] = pd.to_datetime(odds['retrieved_at_utc'], utc=True)
        sched['game_id'] = sched['game_id'].astype(str)
        sched_map = sched.set_index('game_id')['start_time_utc'].to_dict()
        
        # Hard-filter odds to DraftKings and FanDuel
        odds = odds[odds['sportsbook'].isin(['draftkings', 'fanduel'])].copy()
        
        clv_results = []
        active_version_clv = []
        rejected_missing_start = 0
        rejected_stale_close = 0
        rejected_no_exact_line = 0
        rejected_book_mismatch = 0
        line_moves = []
        
        for _, row in bets.iterrows():
            away = row['away']
            home = row['home']
            bet_type = row['bet']
            ticket_line = float(row['market_snapshot_total'])
            t_over = float(row['snapshot_over_odds'])
            t_under = float(row['snapshot_under_odds'])
            bet_version = str(row.get('model_version', 'legacy'))
            
            # Determine ticket sportsbook from config_version or timestamp match
            cfg = str(row.get('config_version', '')).strip().upper()
            if cfg == 'DK':
                ticket_book = 'draftkings'
            elif cfg == 'FD':
                ticket_book = 'fanduel'
            else:
                # Look up sportsbook in odds_snapshots at snapshot_timestamp
                snap_match = odds[
                    (odds['away_team'] == away) & 
                    (odds['home_team'] == home) & 
                    (odds['retrieved_at_utc'] == row['snapshot_timestamp'])
                ]
                ticket_book = snap_match.iloc[0]['sportsbook'] if not snap_match.empty else None
                
            if not ticket_book:
                rejected_book_mismatch += 1
                continue
                
            t_nv_over, t_nv_under = remove_vig_multiplicative(t_over, t_under)
            ticket_nv_prob = t_nv_over if 'OVER' in bet_type else t_nv_under
            if ticket_nv_prob <= 0:
                continue
                
            game_id = str(row['game_id'])
            start_str = sched_map.get(game_id, None)
            if not start_str or pd.isna(start_str):
                rejected_missing_start += 1
                continue
                
            try:
                start_dt = pd.to_datetime(start_str, utc=True)
            except:
                rejected_missing_start += 1
                continue
                
            # Filter odds strictly before puck drop AND matching the ticket's sportsbook
            same_book_odds = odds[
                (odds['away_team'] == away) & 
                (odds['home_team'] == home) & 
                (odds['sportsbook'] == ticket_book) & 
                (odds['retrieved_dt'] < start_dt)
            ].sort_values('retrieved_dt')
            
            if same_book_odds.empty:
                rejected_stale_close += 1
                continue
                
            latest_snapshot_dt = same_book_odds.iloc[-1]['retrieved_dt']
            snapshot_age_m = (start_dt - latest_snapshot_dt).total_seconds() / 60.0
            if snapshot_age_m > CLOSING_WINDOW_MINUTES:
                rejected_stale_close += 1
                continue
                
            same_line_odds = same_book_odds[same_book_odds['total'].astype(float) == ticket_line]
            if same_line_odds.empty:
                rejected_no_exact_line += 1
                continue
                
            closing_row = same_line_odds.iloc[-1]
            c_over = float(closing_row['over_price'])
            c_under = float(closing_row['under_price'])
            
            if c_over == 0 or c_under == 0:
                rejected_no_exact_line += 1
                continue
                
            c_nv_over, c_nv_under = remove_vig_multiplicative(c_over, c_under)
            closing_nv_prob = c_nv_over if 'OVER' in bet_type else c_nv_under
            
            # Same-book, same-line no-vig CLV
            clv = (closing_nv_prob / ticket_nv_prob) - 1.0
            clv_results.append(clv)
            
            if bet_version == ACTIVE_MODEL_VERSION:
                active_version_clv.append(clv)
                
            latest_any_line = float(same_book_odds.iloc[-1]['total'])
            line_moves.append(latest_any_line - ticket_line)
            
        n_total = len(clv_results)
        n_active = len(active_version_clv)
        
        # Evaluate gate strictly on active version if >= 30, otherwise mark NOT_ESTABLISHED
        target_sample = active_version_clv if n_active >= 30 else clv_results
        n_eval = len(target_sample)
        
        if n_eval == 0:
            report = [
                "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V6)",
                "- **Gate Status**: NOT_ESTABLISHED",
                f"- **Total Bets Evaluated**: {len(bets)}",
                f"- **Rejected - Book Mismatch**: {rejected_book_mismatch}",
                f"- **Rejected - Stale Snapshot (> {CLOSING_WINDOW_MINUTES}m)**: {rejected_stale_close}",
                f"- **Rejected - No Exact Line Match at Same Book**: {rejected_no_exact_line}",
                "- **Qualifying Observations**: 0"
            ]
            os.makedirs(config.REPORTS_DIR, exist_ok=True)
            with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
                f.write("\n".join(report))
            return {"status": "YELLOW", "gate_status": "NOT_ESTABLISHED", "error": "Zero qualifying observations."}
            
        mean_clv = float(np.mean(target_sample)) * 100.0
        
        np.random.seed(42)
        if n_eval > 1:
            boot_means = [float(np.mean(np.random.choice(target_sample, size=n_eval, replace=True))) * 100.0 for _ in range(1000)]
            ci_low = float(np.percentile(boot_means, 2.5))
            ci_high = float(np.percentile(boot_means, 97.5))
        else:
            ci_low, ci_high = mean_clv, mean_clv
            
        # CLV Gate Decision Logic (Audit V6 corrected)
        if n_active < 30:
            gate_status = f"NOT_ESTABLISHED (Active version {ACTIVE_MODEL_VERSION} sample: {n_active} < 30)"
            overall_status = "YELLOW"
        elif ci_low > 0.0:
            gate_status = "PASSED (Live Authorized: 95% CI > 0%)"
            overall_status = "GREEN"
        elif ci_high < 0.0:
            gate_status = "FAILED (Statistically Negative CLV: 95% CI Upper Bound < 0%)"
            overall_status = "RED"
        else:
            gate_status = "INCONCLUSIVE (CI Straddles Zero: Indistinguishable from Zero Edge)"
            overall_status = "YELLOW"
            
        report = [
            "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V6)",
            f"- **Gate Status**: {gate_status}",
            f"- **Active Model Version**: `{ACTIVE_MODEL_VERSION}`",
            f"- **Active Version Qualifying Observations**: {n_active}",
            f"- **Pooled Historical Observations (All Versions)**: {n_total}",
            f"- **Rejections**: {rejected_book_mismatch} book mismatches, {rejected_stale_close} stale (>120m), {rejected_no_exact_line} line shifts",
            f"- **Average True Same-Book No-Vig CLV**: {round(mean_clv, 2)}%",
            f"- **95% Bootstrap Confidence Interval**: [{round(ci_low, 2)}%, {round(ci_high, 2)}%]",
            "",
            "## Market Line Movement Diagnostic",
            f"- **Average Same-Book Line Movement**: {round(float(np.mean(line_moves)), 3) if line_moves else 0.0} goals",
            "",
            f"*Gate Rule: Requires >= 30 verified observations of {ACTIVE_MODEL_VERSION} with 95% CI lower bound > 0.0% to authorize LIVE mode.*"
        ]
        
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
            f.write("\n".join(report))
            
        return {"status": overall_status, "gate_status": gate_status, "mean_clv": mean_clv}
        
    except Exception as e:
        return {"status": "RED", "gate_status": "CRITICAL_ERROR", "error": str(e)}

if __name__ == "__main__":
    print(run_gate())
