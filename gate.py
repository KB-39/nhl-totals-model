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
        
        # Filter to actual placed PAPER_BETs
        bets = preds[preds['bet'].str.contains('PAPER_BET', na=False)].copy()
        if bets.empty:
            return {"status": "YELLOW", "error": "No PAPER_BETs found to evaluate."}
            
        clv_results = []
        
        for _, row in bets.iterrows():
            away = row['away']
            home = row['home']
            bet_type = row['bet']
            
            # The odds we locked in on our Paper Bet
            ticket_odds = float(row['snapshot_over_odds']) if 'OVER' in bet_type else float(row['snapshot_under_odds'])
            
            # Calculate decimal payout for 1 unit
            if ticket_odds < 0:
                payout = (100.0 / abs(ticket_odds)) + 1.0
            else:
                payout = (ticket_odds / 100.0) + 1.0
                
            # Find the absolute latest Closing Odds snapshot for this game
            game_odds = odds[(odds['away_team'] == away) & (odds['home_team'] == home)].sort_values('retrieved_at_utc').tail(1)
            
            if not game_odds.empty:
                c_over = game_odds['over_price'].values[0]
                c_under = game_odds['under_price'].values[0]
                
                if c_over != "MISSING" and c_under != "MISSING":
                    c_over, c_under = float(c_over), float(c_under)
                    
                    # Remove the sportsbook juice from the closing line
                    c_prob_over, c_prob_under = remove_vig_multiplicative(c_over, c_under)
                    
                    # CLV = Expected ROI against the sharp closing line
                    if 'OVER' in bet_type:
                        clv = (c_prob_over * payout) - 1.0
                    else:
                        clv = (c_prob_under * payout) - 1.0
                        
                    clv_results.append(clv)
                    
        n_bets = len(clv_results)
        if n_bets == 0:
            return {"status": "YELLOW", "error": "Could not match bets to closing lines."}
            
        mean_clv = np.mean(clv_results) * 100 # Convert to percentage
        
        # Block Bootstrap by Bet (95% Confidence Interval)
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
            
        # The Section 13 GATE Logic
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
