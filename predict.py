import pandas as pd
import numpy as np
from scipy.stats import poisson
from sklearn.linear_model import Ridge
import os
import config
import hashlib
from datetime import datetime, timezone, timedelta
from betting import remove_vig_multiplicative, calculate_ev, calculate_kelly
from archive import append_csv

def generate_predictions():
    try:
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
        df_feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
        
        odds_path = os.path.join(config.DATA_DIR, "odds_snapshots.csv")
        odds_full = pd.read_csv(odds_path) if os.path.exists(odds_path) else pd.DataFrame()
        
        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        dfo_full = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()
        
        features = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']
        if 'away_proj_fxGF' not in df_feat.columns:
            features = ['away_proj_xGF', 'home_proj_xGF', 'away_proj_xGA', 'home_proj_xGA']
            
        X = df_feat.dropna(subset=features + ['actual_total_goals'])[features]
        y = df_feat.dropna(subset=features + ['actual_total_goals'])['actual_total_goals']
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        
        team_states = {}
        for _, row in df_feat.sort_values('game_date').iterrows():
            team_states[row['away_team']] = {
                'proj_xGF': row[features[0]], 'proj_xGA': row[features[2]]
            }
            team_states[row['home_team']] = {
                'proj_xGF': row[features[1]], 'proj_xGA': row[features[3]]
            }
            
        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')
        
        sched['game_date'] = pd.to_datetime(sched['game_date']).dt.strftime('%Y-%m-%d')
        target_games = sched[sched['game_date'] >= today]
        
        predictions = []
        pred_timestamp = config.get_utc_timestamp()
        
        if not odds_full.empty:
            odds_full['retrieved_dt'] = pd.to_datetime(odds_full['retrieved_at_utc'], utc=True)
        if not dfo_full.empty:
            dfo_full['retrieved_dt'] = pd.to_datetime(dfo_full['retrieved_at_utc'], utc=True)
            
        for _, game in target_games.iterrows():
            away = game['away_team']
            home = game['home_team']
            game_id = str(game['game_id'])
            date = str(game['game_date'])
            
            try:
                start_dt = pd.to_datetime(game['start_time_utc'], utc=True)
            except:
                start_dt = pd.to_datetime(datetime.now(timezone.utc), utc=True) + timedelta(days=1)
            
            odds = odds_full[odds_full['retrieved_dt'] < start_dt] if not odds_full.empty else odds_full
            dfo = dfo_full[dfo_full['retrieved_dt'] < start_dt] if not dfo_full.empty else dfo_full
            
            away_state = team_states.get(away, {'proj_xGF': y.mean()/2, 'proj_xGA': y.mean()/2})
            home_state = team_states.get(home, {'proj_xGF': y.mean()/2, 'proj_xGA': y.mean()/2})
            
            X_pred = pd.DataFrame([{features[0]: away_state['proj_xGF'], features[1]: home_state['proj_xGF'], features[2]: away_state['proj_xGA'], features[3]: home_state['proj_xGA']}])
            
            fair_total = round(model.predict(X_pred)[0], 4)
            model_sd = round(np.sqrt(fair_total), 4)
            interval_low = int(poisson.ppf(0.10, fair_total))
            interval_high = int(poisson.ppf(0.90, fair_total))
            
            g_away, g_home, g_away_status, g_home_status, g_ts = "UNKNOWN", "UNKNOWN", "UNKNOWN", "UNKNOWN", "MISSING"
            if not dfo.empty and 'game_date' in dfo.columns:
                dfo['game_date_str'] = dfo['game_date'].astype(str)
                dfo_away = dfo[(dfo['team'] == away) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                dfo_home = dfo[(dfo['team'] == home) & (dfo['game_date_str'] == date)].sort_values('retrieved_at_utc').tail(1)
                
                if not dfo_away.empty:
                    g_away = dfo_away['goalie_name'].values[0]
                    g_away_status = dfo_away['status'].values[0]
                    g_ts = dfo_away['retrieved_at_utc'].values[0]
                if not dfo_home.empty:
                    g_home = dfo_home['goalie_name'].values[0]
                    g_home_status = dfo_home['status'].values[0]
                    g_ts = max(g_ts, dfo_home['retrieved_at_utc'].values[0])
                    
            both_goalies_confirmed = (str(g_away_status) == "CONFIRMED" and str(g_home_status) == "CONFIRMED")
            
            market_total, over_odds, under_odds, odds_ts = "MISSING", "MISSING", "MISSING", "MISSING"
            if not odds.empty:
                game_odds = odds[(odds['away_team'] == away) & (odds['home_team'] == home)].sort_values('retrieved_at_utc').tail(1)
                if not game_odds.empty:
                    market_total = game_odds['total'].values[0]
                    over_odds = game_odds['over_price'].values[0]
                    under_odds = game_odds['under_price'].values[0]
                    odds_ts = game_odds['retrieved_at_utc'].values[0]
            
            m_over_p, m_under_p, m_push_p, mk_over_p, mk_under_p, edge, ev, bet, units = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "PASS", 0.0
            
            if market_total != "MISSING":
                line = float(market_total)
                if line.is_integer():
                    m_push_p = poisson.pmf(int(line), fair_total)
                    m_under_p = poisson.cdf(int(line) - 1, fair_total)
                    m_over_p = 1.0 - poisson.cdf(int(line), fair_total)
                else:
                    m_push_p = 0.0
                    m_under_p = poisson.cdf(int(np.floor(line)), fair_total)
                    m_over_p = 1.0 - m_under_p
                    
                if over_odds != "MISSING" and under_odds != "MISSING":
                    mk_over_p, mk_under_p = remove_vig_multiplicative(int(over_odds), int(under_odds))
                    ev_o = calculate_ev(m_over_p / (m_over_p + m_under_p), int(over_odds)) if (m_over_p + m_under_p) > 0 else 0
                    ev_u = calculate_ev(m_under_p / (m_over_p + m_under_p), int(under_odds)) if (m_over_p + m_under_p) > 0 else 0
                    
                    best_ev = max(ev_o, ev_u)
                    
                    # FILTERS
                    MIN_EDGE = 0.01
                    MAX_EDGE = 0.08 
                    
                    if best_ev > MIN_EDGE:
                        if ev_o > ev_u:
                            edge = (m_over_p / (m_over_p + m_under_p)) - mk_over_p
                            ev = ev_o
                            bet = "PAPER_BET_OVER"
                            units = calculate_kelly(m_over_p / (m_over_p + m_under_p), int(over_odds), 0.25)
                        else:
                            edge = (m_under_p / (m_over_p + m_under_p)) - mk_under_p
                            ev = ev_u
                            bet = "PAPER_BET_UNDER"
                            units = calculate_kelly(m_under_p / (m_over_p + m_under_p), int(under_odds), 0.25)
                            
                        # APPLY THE NEW ASYMMETRIC EMPTY-NET FILTER!
                        if bet == "PAPER_BET_UNDER" and line <= 6.0:
                            bet = f"PASS (Anti-Empty Net Trap: Line {line} too low for Under)"
                            units = 0.0
                        elif edge > MAX_EDGE:
                            bet = f"PASS (Market Trap! Edge > 8%)"
                            units = 0.0
                        elif not both_goalies_confirmed:
                            bet = f"PASS (Goalies Unconfirmed. Model leans {bet})"
            
            raw_id = f"{game_id}_{odds_ts}_{g_ts}"
            pred_id = hashlib.md5(raw_id.encode()).hexdigest()[:12]
            seed = int(hashlib.md5(f"{game_id}_{date}".encode()).hexdigest(), 16) % 10**8
            
            row = {
                "date": date, "game_id": game_id, "away": away, "home": home,
                "goalie_away": g_away, "goalie_home": g_home,
                "goalie_confirmation_status": "CONFIRMED" if both_goalies_confirmed else "UNCONFIRMED",
                "goalie_source": "DailyFaceoff", "goalie_timestamp": g_ts,
                "market_snapshot_total": market_total, "snapshot_over_odds": over_odds,
                "snapshot_under_odds": under_odds, "snapshot_timestamp": odds_ts,
                "away_xg": round(away_state['proj_xGF'], 3), "home_xg": round(home_state['proj_xGF'], 3),
                "fair_total": fair_total, "model_sd": model_sd, "interval_low": interval_low,
                "interval_high": interval_high, "model_over_probability": round(m_over_p, 4),
                "model_under_probability": round(m_under_p, 4), "model_push_probability": round(m_push_p, 4),
                "market_over_probability": round(mk_over_p, 4), "market_under_probability": round(mk_under_p, 4),
                "edge": round(edge, 4), "EV": round(ev, 4), "bet": bet, "units": round(units, 3),
                "data_quality": "GREEN" if market_total != "MISSING" else "YELLOW",
                "model_version": "v1.3.0_AntiEmptyNet", "data_version": "v1.1.0", "feature_version": "v1.1.0",
                "config_version": "v1.1.0", "random_seed": seed, "simulation_count": 0,
                "data_timestamp": odds_ts, "prediction_timestamp": pred_timestamp,
                "prediction_id": pred_id, "mode": "PAPER"
            }
            predictions.append(row)
            
        if predictions:
            fieldnames = list(predictions[0].keys())
            out_path = os.path.join(config.DATA_DIR, "predictions.csv")
            added = append_csv(out_path, fieldnames, predictions, ["prediction_id"])
            return {"status": "GREEN", "new_predictions": added, "total_games_today": len(predictions), "error": ""}
            
        return {"status": "YELLOW", "new_predictions": 0, "total_games_today": 0, "error": "No games scheduled for today"}
        
    except Exception as e:
        return {"status": "RED", "new_predictions": 0, "total_games_today": 0, "error": str(e)}

if __name__ == "__main__":
    print(generate_predictions())
