# gate.py
import pandas as pd
import numpy as np
import os
import config
from datetime import datetime, timezone
from betting import remove_vig_multiplicative

# Section 5 Config: Maximum allowed age (in minutes) of a pre-puck snapshot to qualify as CLOSING_VERIFIED
CLOSING_WINDOW_MINUTES = 120.0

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
        
        # Deduplicate to evaluate only the final authorized pregame bet per game
        bets = bets.sort_values('prediction_timestamp').drop_duplicates(subset=['game_id'], keep='last')
        
        if bets.empty:
            report = [
                "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V4)",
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
        
        clv_results = []
        rejected_missing_start = 0
        rejected_stale_close = 0
        rejected_no_exact_line = 0
        line_moves = []
        
        for _, row in bets.iterrows():
            away = row['away']
            home = row['home']
            bet_type = row['bet']
            ticket_line = float(row['market_snapshot_total'])
            ticket_odds = float(row['snapshot_over_odds']) if 'OVER' in bet_type else float(row['snapshot_under_odds'])
            
            # Decimal Payout
            if ticket_odds < 0:
                payout = (100.0 / abs(ticket_odds)) + 1.0
            else:
                payout = (ticket_odds / 100.0) + 1.0
                
            # AUDIT FIX 1: Reject bets without verified scheduled start time (NO fallback to now())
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
                
            # Filter odds strictly before verified puck drop
            pre_puck_odds = odds[
                (odds['away_team'] == away) & 
                (odds['home_team'] == home) & 
                (odds['retrieved_dt'] < start_dt)
            ].sort_values('retrieved_dt')
            
            if pre_puck_odds.empty:
                rejected_stale_close += 1
                continue
                
            # AUDIT FIX 2: Enforce CLOSING_WINDOW_MINUTES. Reject snapshots older than window.
            latest_snapshot_dt = pre_puck_odds.iloc[-1]['retrieved_dt']
            snapshot_age_m = (start_dt - latest_snapshot_dt).total_seconds() / 60.0
            if snapshot_age_m > CLOSING_WINDOW_MINUTES:
                rejected_stale_close += 1
                continue
                
            # AUDIT FIX 3: Match exact same total line
            same_line_odds = pre_puck_odds[pre_puck_odds['total'].astype(float) == ticket_line]
            if same_line_odds.empty:
                rejected_no_exact_line += 1
                continue
                
            closing_row = same_line_odds.iloc[-1]
            c_over = float(closing_row['over_price'])
            c_under = float(closing_row['under_price'])
            
            if c_over == 0 or c_under == 0:
                rejected_no_exact_line += 1
                continue
                
            c_prob_over, c_prob_under = remove_vig_multiplicative(c_over, c_under)
            if 'OVER' in bet_type:
                clv = (c_prob_over * payout) - 1.0
            else:
                clv = (c_prob_under * payout) - 1.0
                
            clv_results.append(clv)
            
            latest_any_line = float(pre_puck_odds.iloc[-1]['total'])
            line_moves.append(latest_any_line - ticket_line)
            
        n_samples = len(clv_results)
        if n_samples == 0:
            report = [
                "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V4)",
                "- **Gate Status**: NOT_ESTABLISHED",
                f"- **Total Bets Authorized**: {len(bets)}",
                f"- **Rejected - Missing Start Time**: {rejected_missing_start}",
                f"- **Rejected - Stale Snapshot (> {CLOSING_WINDOW_MINUTES}m)**: {rejected_stale_close}",
                f"- **Rejected - No Exact Line Match**: {rejected_no_exact_line}",
                "- **Qualifying CLV Observations**: 0",
                "",
                "*Zero bets satisfied verified closing criteria.*"
            ]
            os.makedirs(config.REPORTS_DIR, exist_ok=True)
            with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
                f.write("\n".join(report))
            return {"status": "YELLOW", "gate_status": "NOT_ESTABLISHED", "error": "Zero bets qualified."}
            
        mean_clv = float(np.mean(clv_results)) * 100.0
        
        np.random.seed(42)
        if n_samples > 1:
            boot_means = []
            for _ in range(1000):
                sample = np.random.choice(clv_results, size=n_samples, replace=True)
                boot_means.append(float(np.mean(sample)) * 100.0)
            ci_low = float(np.percentile(boot_means, 2.5))
            ci_high = float(np.percentile(boot_means, 97.5))
        else:
            ci_low, ci_high = mean_clv, mean_clv
            
        # AUDIT FIX 4: Fail Closed. Only return GREEN if the gate actually passes.
        if n_samples < 30:
            gate_status = "NOT_ESTABLISHED (Sample < 30)"
            overall_status = "YELLOW"
        elif ci_low > 0.0:
            gate_status = "PASSED (Live Authorized: 95% CI > 0%)"
            overall_status = "GREEN"
        else:
            gate_status = "FAILED (Negative or Zero CLV: Live Mode Blocked)"
            overall_status = "RED"
            
        report = [
            "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V4)",
            f"- **Gate Status**: {gate_status}",
            f"- **Total Bets Authorized**: {len(bets)}",
            f"- **Qualifying Verified Closing Observations**: {n_samples}",
            f"- **Rejected - Stale Snapshot (> {CLOSING_WINDOW_MINUTES}m)**: {rejected_stale_close}",
            f"- **Rejected - No Exact Line Match**: {rejected_no_exact_line}",
            f"- **Rejected - Missing Start Time**: {rejected_missing_start}",
            f"- **Average True CLV**: {round(mean_clv, 2)}%",
            f"- **95% Bootstrap Confidence Interval**: [{round(ci_low, 2)}%, {round(ci_high, 2)}%]",
            "",
            "## Market Line Movement Diagnostic",
            f"- **Average Line Shift**: {round(float(np.mean(line_moves)), 3) if line_moves else 0.0} goals",
            "",
            f"*Gate Criterion: >= 30 verified observations with 95% CI lower bound > 0.0%. Current Status: {gate_status}*"
        ]
        
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
            f.write("\n".join(report))
            
        return {"status": overall_status, "gate_status": gate_status, "mean_clv": mean_clv}
        
    except Exception as e:
        return {"status": "RED", "gate_status": "CRITICAL_ERROR", "error": str(e)}

if __name__ == "__main__":
    res = run_gate()
    print(res)
