# gate.py
import pandas as pd
import numpy as np
import os
import config
from datetime import datetime, timezone
from betting import remove_vig_multiplicative

def run_gate():
    try:
        pred_path = os.path.join(config.DATA_DIR, "predictions.csv")
        odds_path = os.path.join(config.DATA_DIR, "odds_snapshots.csv")
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        
        if not os.path.exists(pred_path) or not os.path.exists(odds_path):
            return {"status": "YELLOW", "error": "Missing data files."}
            
        preds = pd.read_csv(pred_path)
        odds = pd.read_csv(odds_path)
        sched = pd.read_csv(sched_path) if os.path.exists(sched_path) else pd.DataFrame()
        
        valid_bets = ['PAPER_BET_OVER', 'PAPER_BET_UNDER']
        bets = preds[preds['bet'].isin(valid_bets)].copy()
        
        # Deduplicate to only evaluate the final authorized pregame bet per game
        bets = bets.sort_values('prediction_timestamp').drop_duplicates(subset=['game_id'], keep='last')
        
        if bets.empty:
            report = [
                "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT",
                "- **Gate Status**: NOT_ESTABLISHED",
                "- **Total Bets Tracked**: 0",
                "",
                "*Waiting for official PAPER_BETs to be logged.*"
            ]
            os.makedirs(config.REPORTS_DIR, exist_ok=True)
            with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
                f.write("\n".join(report))
            return {"status": "YELLOW", "error": "No valid PAPER_BETs found."}
            
        # Parse timestamps for strict temporal verification
        odds['retrieved_dt'] = pd.to_datetime(odds['retrieved_at_utc'], utc=True)
        if not sched.empty:
            sched_map = sched.set_index('game_id')['start_time_utc'].to_dict()
        else:
            sched_map = {}
            
        clv_results = []
        matched_bets = 0
        line_moves = []
        
        for _, row in bets.iterrows():
            away = row['away']
            home = row['home']
            bet_type = row['bet']
            ticket_line = float(row['market_snapshot_total'])
            ticket_odds = float(row['snapshot_over_odds']) if 'OVER' in bet_type else float(row['snapshot_under_odds'])
            
            # 1. Decimal Payout for 1 unit
            if ticket_odds < 0:
                payout = (100.0 / abs(ticket_odds)) + 1.0
            else:
                payout = (ticket_odds / 100.0) + 1.0
                
            # 2. Strict Pre-Puck Cutoff
            game_id = row['game_id']
            start_str = sched_map.get(game_id, None)
            if start_str and pd.notna(start_str):
                try:
                    start_dt = pd.to_datetime(start_str, utc=True)
                except:
                    start_dt = pd.to_datetime(datetime.now(timezone.utc), utc=True)
            else:
                start_dt = pd.to_datetime(datetime.now(timezone.utc), utc=True)
                
            # 3. Match game strictly BEFORE puck drop
            game_odds = odds[
                (odds['away_team'] == away) & 
                (odds['home_team'] == home) & 
                (odds['retrieved_dt'] < start_dt)
            ].sort_values('retrieved_dt')
            
            if not game_odds.empty:
                # 4. FIX AUDIT FLAW: Match the EXACT same total line!
                same_line_odds = game_odds[game_odds['total'].astype(float) == ticket_line]
                
                if not same_line_odds.empty:
                    closing_row = same_line_odds.iloc[-1]
                    c_over = float(closing_row['over_price'])
                    c_under = float(closing_row['under_price'])
                    
                    if c_over != 0 and c_under != 0:
                        c_prob_over, c_prob_under = remove_vig_multiplicative(c_over, c_under)
                        
                        if 'OVER' in bet_type:
                            clv = (c_prob_over * payout) - 1.0
                        else:
                            clv = (c_prob_under * payout) - 1.0
                            
                        clv_results.append(clv)
                        matched_bets += 1
                        
                # Track overall market line movement independently
                latest_any_line = float(game_odds.iloc[-1]['total'])
                line_moves.append(latest_any_line - ticket_line)
                
        if len(clv_results) == 0:
            return {"status": "YELLOW", "error": "Zero bets matched exact closing line."}
            
        mean_clv = np.mean(clv_results) * 100
        
        # Bootstrap
        np.random.seed(42)
        boot_means = []
        n_samples = len(clv_results)
        if n_samples > 1:
            for _ in range(1000):
                sample = np.random.choice(clv_results, size=n_samples, replace=True)
                boot_means.append(np.mean(sample) * 100)
            ci_low = np.percentile(boot_means, 2.5)
            ci_high = np.percentile(boot_means, 97.5)
        else:
            ci_low, ci_high = mean_clv, mean_clv
            
        gate_status = "NOT_ESTABLISHED (Sample < 30)"
        if n_samples >= 30 and ci_low > 0:
            gate_status = "PASSED (Statistically Verified Edge Against Closing Market)"
        elif n_samples >= 30:
            gate_status = "FAILED (Negative or Indistinguishable from Zero CLV)"
            
        report = [
            "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (V2 AUDITED)",
            f"- **Gate Status**: {gate_status}",
            f"- **Verified Pre-Puck Bets Matched (Exact Line)**: {n_samples} of {len(bets)}",
            f"- **Average True CLV (Expected ROI vs Closing No-Vig)**: {round(mean_clv, 2)}%",
            f"- **95% Bootstrap Confidence Interval**: [{round(ci_low, 2)}%, {round(ci_high, 2)}%]",
            "",
            "## Market Line Movement Diagnostic",
            f"- **Average Line Shift (Closing Total - Ticket Total)**: {round(np.mean(line_moves), 3) if line_moves else 0.0} goals",
            "",
            "*Protocol: Requires >= 30 exact-line matched pre-puck bets with a 95% CI lower bound > 0.0% to authorize LIVE mode.*"
        ]
        
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
            f.write("\n".join(report))
            
        return {"status": "GREEN"}
        
    except Exception as e:
        return {"status": "RED", "error": str(e)}

if __name__ == "__main__":
    run_gate()
