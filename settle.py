# settle.py
import pandas as pd
import requests
import os
import config
from archive import append_csv

def run_settlement():
    try:
        pred_path = os.path.join(config.DATA_DIR, "predictions.csv")
        settle_path = os.path.join(config.DATA_DIR, "settlements.csv")
        
        if not os.path.exists(pred_path):
            return {"status": "YELLOW", "message": "No predictions to settle."}
            
        preds = pd.read_csv(pred_path)
        
        # Strict match for actual bets only
        valid_bets = ['PAPER_BET_OVER', 'PAPER_BET_UNDER']
        bets = preds[preds['bet'].isin(valid_bets)].copy()
        
        if bets.empty:
            return {"status": "YELLOW", "message": "No bets to settle."}
            
        # Only grade the LAST snapshot taken before the game
        bets = bets.sort_values('prediction_timestamp').drop_duplicates(subset=['game_id'], keep='last')
        
        settled_ids = set()
        if os.path.exists(settle_path):
            settled = pd.read_csv(settle_path)
            if 'prediction_id' in settled.columns:
                settled_ids = set(settled['prediction_id'].values)
                
        unsettled = bets[~bets['prediction_id'].isin(settled_ids)].copy()
        new_settlements = []
        unique_dates = unsettled['date'].unique()
        
        for date in unique_dates:
            url = f"https://api-web.nhle.com/v1/score/{date}"
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
            if r.status_code != 200: 
                continue
                
            games = r.json().get("games", [])
            game_results = {}
            
            for g in games:
                if g.get("gameState") in ["FINAL", "OFF"]:
                    away_score = g.get("awayTeam", {}).get("score", 0)
                    home_score = g.get("homeTeam", {}).get("score", 0)
                    
                    # DRAFTKINGS & FANDUEL RULE:
                    # Shootout winner's +1 goal DOES count toward the final game total!
                    total_goals = away_score + home_score
                        
                    game_results[str(g.get("id"))] = total_goals
            
            date_bets = unsettled[unsettled['date'] == date]
            for _, row in date_bets.iterrows():
                gid = str(row['game_id'])
                if gid in game_results:
                    actual_goals = game_results[gid]
                    line = float(row['market_snapshot_total'])
                    bet_type = row['bet']
                    units = float(row['units'])
                    
                    result = "PENDING"
                    profit = 0.0
                    odds = 0
                    
                    if "OVER" in bet_type:
                        odds = float(row['snapshot_over_odds'])
                        if actual_goals > line: 
                            result = "WIN"
                        elif actual_goals < line: 
                            result = "LOSS"
                        else: 
                            result = "PUSH"
                    elif "UNDER" in bet_type:
                        odds = float(row['snapshot_under_odds'])
                        if actual_goals < line: 
                            result = "WIN"
                        elif actual_goals > line: 
                            result = "LOSS"
                        else: 
                            result = "PUSH"
                            
                    if result == "WIN":
                        profit = units * (100.0 / abs(odds)) if odds < 0 else units * (odds / 100.0)
                    elif result == "LOSS":
                        profit = -units
                        
                    new_settlements.append({
                        "prediction_id": row['prediction_id'],
                        "date": row['date'],
                        "away": row['away'],
                        "home": row['home'],
                        "bet": bet_type,
                        "line": line,
                        "actual_goals": actual_goals,
                        "result": result,
                        "units_staked": units,
                        "profit": round(profit, 4)
                    })
                    
        if new_settlements:
            fieldnames = list(new_settlements[0].keys())
            added = append_csv(settle_path, fieldnames, new_settlements, ["prediction_id"])
            return {"status": "GREEN", "graded_bets": added}
            
        return {"status": "YELLOW", "message": "Waiting for games to finish."}
    except Exception as e:
        return {"status": "RED", "error": str(e)}

if __name__ == "__main__":
    print(run_settlement())
