# predict.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
import os
import config
import hashlib
import math

LOGIT_BETA = 0.0
from datetime import datetime, timezone, timedelta
from betting import remove_vig_multiplicative, calculate_ev, calculate_kelly
from archive import append_csv

def calculate_logit_probs(fair_total, line, mk_over_p, mk_under_p):
    """
    Shifts the market's implied probability using the model's signal in logit space.
    Eliminates the Poisson 'fake edge' trap on 5.5 and 6.5 lines.
    """
    # 1. Empirical Push Probability (NHL totals land exactly on 6 ~13.5% of the time)
    push_p = 0.135 if line.is_integer() else 0.0
    
    # 2. Extract market's conditional probability (ignoring pushes)
    denom = mk_over_p + mk_under_p
    cond_mk_over = mk_over_p / denom if denom > 0 else 0.5
    cond_mk_over = max(0.01, min(0.99, cond_mk_over)) # Bound
    
    # 3. Convert to Log-Odds (Logit space)
    logit_mkt = math.log(cond_mk_over / (1.0 - cond_mk_over))
    
    # 4. Model Signal (How much our 5v5 projection diverges from the line)
    signal = fair_total - line
    
    # 5. Shift coefficient: 0.0 (pure market) until it is fitted from >= 600 closing-line games
    #    and its 95% CI excludes zero. See reports/market_benchmark.md before changing this.
    beta = LOGIT_BETA
    logit_model = logit_mkt + (beta * signal)
    
    # 6. Convert back to conditional probability
    cond_mod_over = 1.0 / (1.0 + math.exp(-logit_model))
    cond_mod_under = 1.0 - cond_mod_over
    
    # 7. Reconstruct absolute probabilities
    mod_over_p = cond_mod_over * (1.0 - push_p)
    mod_under_p = cond_mod_under * (1.0 - push_p)
    
    return mod_over_p, mod_under_p, push_p

def generate_predictions():
    try:
        sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
        df_feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
        
        odds_path = os.path.join(config.DATA_DIR, "odds_snapshots.csv")
        odds_full = pd.read_csv(odds_path) if os.path.exists(odds_path) else pd.DataFrame()
        
        dfo_path = os.path.join(config.DATA_DIR, "dfo_snapshots.csv")
        dfo_full = pd.read_csv(dfo_path) if os.path.exists(dfo_path) else pd.DataFrame()
        
        # Hard-filter odds strictly to DK/FD
        if not odds_full.empty and 'sportsbook' in odds_full.columns:
            odds_full = odds_full[odds_full['sportsbook'].isin(['draftkings', 'fanduel'])].copy()
            
        features = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']
        post_features = ['away_post_proj_fxGF', 'home_post_proj_fxGF', 'away_post_proj_fxGA', 'home_post_proj_fxGA']
        
        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')
        
        # Train strictly on modern era (>= 2021) completed games
        clean_df = df_feat[(df_feat['season'] >= 2021) & (df_feat['game_date'] < today)].dropna(subset=features + ['actual_total_goals'])
        if clean_df.empty:
            clean_df = df_feat[df_feat['game_date'] < today].dropna(subset=features + ['actual_total_goals'])
            
        X = clean_df[features]
        y = clean_df['actual_total_goals']
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        
        # AUDIT FIX: Unlagged team states (post-game state of their last played game)
        completed_features = df_feat[df_feat['game_date'] < today].sort_values('game_date')
        sched['game_date'] = pd.to_datetime(sched['game_date']).dt.strftime('%Y-%m-%d')
        target_games = sched[sched['game_date'] >= today]
        
        unique_teams = np.unique(sched[['away_team', 'home_team']].values)
        team_states = {}
        for team in unique_teams:
            th = completed_features[(completed_features['away_team'] == team) | (completed_features['home_team'] == team)]
            if not th.empty:
                last_g = th.iloc[-1]
                if last_g['away_team'] == team:
                    team_states[team] = {
                        'proj_xGF': last_g[post_features[0]] if post_features[0] in last_g else last_g[features[0]],
                        'proj_xGA': last_g[post_features[2]] if post_features[2] in last_g else last_g[features[2]]
                    }
                else:
                    team_states[team] = {
                        'proj_xGF': last_g[post_features[1]] if post_features[1] in last_g else last_g[features[1]],
                        'proj_xGA': last_g[post_features[3]] if post_features[3] in last_g else last_g[features[3]]
                    }
            else:
                team_states[team] = {'proj_xGF': y.mean() / 2.0, 'proj_xGA': y.mean() / 2.0}
        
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
                scheduled_start = pd.to_datetime(game['start_time_utc'], utc=True)
                lock_cutoff = scheduled_start + timedelta(minutes=15)
            except:
                scheduled_start = pd.to_datetime(datetime.now(timezone.utc), utc=True)
                lock_cutoff = scheduled_start + timedelta(days=1)
            
            odds = odds_full[odds_full['retrieved_dt'] < lock_cutoff] if not odds_full.empty else odds_full
            dfo = dfo_full[dfo_full['retrieved_dt'] < lock_cutoff] if not dfo_full.empty else dfo_full
            
            away_state = team_states.get(away, {'proj_xGF': y.mean() / 2.0, 'proj_xGA': y.mean() / 2.0})
            home_state = team_states.get(home, {'proj_xGF': y.mean() / 2.0, 'proj_xGA': y.mean() / 2.0})
            
            X_pred = pd.DataFrame([{
                features[0]: away_state['proj_xGF'],
                features[1]: home_state['proj_xGF'],
                features[2]: away_state['proj_xGA'],
                features[3]: home_state['proj_xGA']
            }])
            
            fair_total = round(float(model.predict(X_pred)[0]), 4)
            
            # Temporary placeholders for legacy columns
            model_sd = 2.45
            interval_low = max(0, int(fair_total - 2.45))
            interval_high = int(fair_total + 2.45)
            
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
            m_over_p, m_under_p, m_push_p, mk_over_p, mk_under_p = 0.0, 0.0, 0.0, 0.0, 0.0
            edge, ev, bet, units = 0.0, 0.0, "PASS", 0.0
            book_tag = "MISSING"
            
            matching_odds = odds[(odds['away_team'] == away) & (odds['home_team'] == home)] if not odds.empty else pd.DataFrame()
            candidates = []
            
            if not matching_odds.empty:
                for book in matching_odds['sportsbook'].unique():
                    book_latest = matching_odds[matching_odds['sportsbook'] == book].sort_values('retrieved_at_utc').tail(1)
                    if not book_latest.empty:
                        cand_total = book_latest['total'].values[0]
                        cand_over = book_latest['over_price'].values[0]
                        cand_under = book_latest['under_price'].values[0]
                        cand_ts = book_latest['retrieved_at_utc'].values[0]
                        
                        if cand_total != "MISSING" and cand_over != "MISSING" and cand_under != "MISSING":
                            try:
                                candidates.append({
                                    'book': book,
                                    'line': float(cand_total),
                                    'over_price': int(float(cand_over)),
                                    'under_price': int(float(cand_under)),
                                    'odds_ts': cand_ts
                                })
                            except:
                                continue

            if candidates:
                best_candidate = None
                best_candidate_ev = -999.0
                best_candidate_side = None
                best_candidate_edge = 0.0
                best_candidate_units = 0.0
                best_probs = None
                
                for cand in candidates:
                    line = cand['line']
                    o_odds = cand['over_price']
                    u_odds = cand['under_price']
                        
                    cand_mk_over_p, cand_mk_under_p = remove_vig_multiplicative(o_odds, u_odds)
                    
                    # AUDIT FIX: Calculate model probabilities via Logit Shift
                    cand_over_p, cand_under_p, cand_push_p = calculate_logit_probs(fair_total, line, cand_mk_over_p, cand_mk_under_p)
                    
                    ev_o = calculate_ev(cand_over_p, o_odds, prob_push=cand_push_p)
                    ev_u = calculate_ev(cand_under_p, u_odds, prob_push=cand_push_p)
                    
                    cand_best_ev = max(ev_o, ev_u)
                    cand_side = 'OVER' if ev_o > ev_u else 'UNDER'
                    
                    # Edge defined on conditional scale
                    denom = cand_over_p + cand_under_p
                    cond_over = cand_over_p / denom if denom > 0 else 0
                    cond_under = cand_under_p / denom if denom > 0 else 0
                    
                    cand_mk_denom = cand_mk_over_p + cand_mk_under_p
                    cond_mk_over = cand_mk_over_p / cand_mk_denom if cand_mk_denom > 0 else 0
                    cond_mk_under = cand_mk_under_p / cand_mk_denom if cand_mk_denom > 0 else 0
                    
                    cand_edge = (cond_over - cond_mk_over) if cand_side == 'OVER' else (cond_under - cond_mk_under)
                    
                    if cand_best_ev > best_candidate_ev:
                        best_candidate_ev = cand_best_ev
                        best_candidate = cand
                        best_candidate_side = cand_side
                        best_candidate_edge = cand_edge
                        best_probs = (cand_over_p, cand_under_p, cand_push_p, cand_mk_over_p, cand_mk_under_p)
                        
                        prob_val = cand_over_p if cand_side == 'OVER' else cand_under_p
                        odds_val = o_odds if cand_side == 'OVER' else u_odds
                        raw_k = calculate_kelly(prob_val, odds_val, fraction=0.25, prob_push=cand_push_p)
                        best_candidate_units = min(raw_k, 0.030)
                        
                if best_candidate is not None:
                    market_total = best_candidate['line']
                    over_odds = best_candidate['over_price']
                    under_odds = best_candidate['under_price']
                    odds_ts = best_candidate['odds_ts']
                    m_over_p, m_under_p, m_push_p, mk_over_p, mk_under_p = best_probs
                    
                    raw_book = str(best_candidate.get('book', '')).lower()
                    book_tag = "DK" if "draftkings" in raw_book else ("FD" if "fanduel" in raw_book else raw_book.upper()[:4])
                    
                    MIN_EDGE = 0.025
                    if best_candidate_ev > MIN_EDGE:
                        edge = best_candidate_edge
                        ev = best_candidate_ev
                        units = best_candidate_units
                        
                        if both_goalies_confirmed:
                            bet = f"PAPER_BET_{best_candidate_side}"
                        else:
                            bet = f"PASS (Goalies Unconfirmed. Model leans PAPER_BET_{best_candidate_side})"
            
            model_ver = "v1.9.0_LogitShift"
            raw_id = f"{game_id}_{odds_ts}_{g_ts}_{book_tag}_{model_ver}"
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
                "model_version": model_ver, "data_version": "v1.1.0", "feature_version": "v1.2.0",
                "config_version": book_tag,
                "random_seed": seed, "simulation_count": 0,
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
