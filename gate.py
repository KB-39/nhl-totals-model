import pandas as pd
import numpy as np
import os
import config
from betting import remove_vig_multiplicative

def run_gate():
    try:
        pred_path = os.path.join(config.DATA_DIR, "predictions.csv")
        odds_path = os.path.join(config.DATA_DIR, "odds_snapshots.csv")
        
        if not os.path.exists(pred_path) or not os.path.exists(odds_path):
            return {"status": "YELLOW", "error": "Missing data files."}
            
        preds = pd.read_csv(pred_path)
        odds = pd.read_csv(odds_path)
        
        # STRICT FIX: Exact matches only, ignore "PASS" rows
        valid_bets = ['PAPER_BET_OVER', 'PAPER_BET_UNDER']
        bets = preds[preds['bet'].isin(valid_bets)].copy()
        
        # DEDUPLICATE: Only grade the final snapshot of the bet
        bets = bets.sort_values('prediction_timestamp').drop_duplicates(subset=['game_id'], keep='last')
        
        if bets.empty:
            report = [
                "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT",
                "- **Gate Status**: NOT_ESTABLISHED",
                "- **Total Bets Tracked**: 0",
                "- **Average Expected ROI (CLV)**: N/A",
                "- **95% Confidence Interval**: N/A",
                "",
                "*Note: Waiting for official PAPER_BETs to be logged.*"
            ]
            os.makedirs(config.REPORTS_DIR, exist_ok=True)
            with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
                f.write("\n".join(report))
            return {"status": "YELLOW", "error": "No valid PAPER_BETs found."}
            
        clv_results = []
        
        for _, row in bets.iterrows():
            away = row['away']
            home = row['home']
            bet_type = row['bet']
            
            ticket_odds = float(row['snapshot_over_odds']) if 'OVER' in bet_type else float(row['snapshot_under_odds'])
            
            if ticket_odds < 0:
                payout = (100.0 / abs(ticket_odds)) + 1.0
            else:
                payout = (ticket_odds / 100.0) + 1.0
                
            game_odds = odds[(odds['away_team'] == away) & (odds['home_team'] == home)].sort_values('retrieved_at_utc').tail(1)
            
            if not game_odds.empty:
                c_over = game_odds['over_price'].values[0]
                c_under = game_odds['under_price'].values[0]
                
                if c_over != "MISSING" and c_under != "MISSING":
                    c_over, c_under = float(c_over), float(c_under)
                    c_prob_over, c_prob_under = remove_vig_multiplicative(c_over, c_under)
                    
                    if 'OVER' in bet_type:
                        clv = (c_prob_over * payout) - 1.0
                    else:
                        clv = (c_prob_under * payout) - 1.0
                        
                    clv_results.append(clv)
                    
        n_bets = len(clv_results)
        if n_bets == 0:
            return {"status": "YELLOW", "error": "Could not match bets to closing lines."}
            
        mean_clv = np.mean(clv_results) * 100
        
        np.random.seed(42)
        boot_means = []
        if n_bets > 1:
            for _ in range(1000):
                sample = np.random.choice(clv_results, size=n_bets, replace=True)
                boot_means.append(np.mean(sample) * 100)
            ci_low = np.percentile(boot_means, 2.5)
            ci_high = np.percentile(boot_means, 97.5)
        else:
            ci_low, ci_high = mean_clv, mean_clv
            
        gate_status = "NOT_ESTABLISHED (Need >= 30 bets to test statistical power)"
        if n_bets >= 30 and ci_low > 0:
            gate_status = "PASSED (Live Ready - Mathematically Beating the Closing Line)"
        elif n_bets >= 30:
            gate_status = "FAILED (Negative or Zero CLV - Do not transition to Live)"
            
        report = [
            "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT",
            f"- **Gate Status**: {gate_status}",
            f"- **Total Bets Tracked**: {n_bets}",
            f"- **Average Expected ROI (CLV)**: {round(mean_clv, 2)}%",
            f"- **95% Confidence Interval**: [{round(ci_low, 2)}%, {round(ci_high, 2)}%]",
            "",
            "*Note: To pass the gate, we need a sample size of at least 30 bets, with the lower bound of the 95% Confidence Interval remaining safely above 0.0%.*"
        ]
        
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
            f.write("\n".join(report))
            
        return {"status": "GREEN"}
        
    except Exception as e:
        return {"status": "RED", "error": str(e)}

if __name__ == "__main__":
    run_gate()
