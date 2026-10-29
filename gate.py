# gate.py
import pandas as pd
import numpy as np
import os
import config
from betting import remove_vig_multiplicative

CLOSING_WINDOW_MINUTES = 120.0
FALLBACK_MODEL_VERSION = "v1.9.0_LogitShift"
ALLOWED_BOOKS = ['draftkings', 'fanduel']

def run_gate():
    try:
        pred_path = os.path.join(config.DATA_DIR, "predictions.csv")
        odds_path = os.path.join(config.DATA_DIR, "odds_snapshots.csv")
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")

        if not os.path.exists(pred_path) or not os.path.exists(odds_path) or not os.path.exists(sched_path):
            return {"status": "YELLOW", "gate_status": "NOT_ESTABLISHED", "error": "Missing required data files."}

        preds = pd.read_csv(pred_path)
        # Active version = the version of the most recent logged prediction, so predict.py and the
        # gate can never drift apart. A version bump therefore resets the active sample automatically.
        ACTIVE_MODEL_VERSION = FALLBACK_MODEL_VERSION
        if 'model_version' in preds.columns and not preds.empty:
            latest_ver = preds.sort_values('prediction_timestamp')['model_version'].dropna()
            if not latest_ver.empty:
                ACTIVE_MODEL_VERSION = str(latest_ver.iloc[-1])
        odds_all = pd.read_csv(odds_path)
        sched = pd.read_csv(sched_path)

        valid_bets = ['PAPER_BET_OVER', 'PAPER_BET_UNDER']
        bets = preds[preds['bet'].isin(valid_bets)].copy()
        
        # First signal per game
        bets = bets.sort_values('prediction_timestamp').drop_duplicates(subset=['game_id'], keep='first')

        if bets.empty:
            report = [
                "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V7)",
                "- **Gate Status**: NOT_ESTABLISHED",
                "- **Total Bets Tracked**: 0",
                "",
                "*Waiting for official PAPER_BETs to be logged.*"
            ]
            os.makedirs(config.REPORTS_DIR, exist_ok=True)
            with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
                f.write("\n".join(report))
            return {"status": "YELLOW", "gate_status": "NOT_ESTABLISHED", "error": "No valid PAPER_BETs found."}

        odds_all['retrieved_dt'] = pd.to_datetime(odds_all['retrieved_at_utc'], utc=True)
        for c in ['total', 'over_price', 'under_price']:
            odds_all[c] = pd.to_numeric(odds_all[c], errors='coerce')
            
        odds_close = odds_all[odds_all['sportsbook'].isin(ALLOWED_BOOKS)].copy()

        sched['game_id'] = sched['game_id'].astype(str)
        sched_map = sched.set_index('game_id')['start_time_utc'].to_dict()

        clv_results = []
        active_version_clv = []
        rejected_missing_start = 0
        rejected_stale_close = 0
        rejected_line_shift = 0
        rejected_unknown_book = 0
        rejected_offbook = 0
        shift_favorable = 0
        shift_unfavorable = 0
        line_moves = []

        for _, row in bets.iterrows():
            away = row['away']
            home = row['home']
            bet_type = row['bet']
            ticket_line = float(row['market_snapshot_total'])
            t_over = float(row['snapshot_over_odds'])
            t_under = float(row['snapshot_under_odds'])
            bet_version = str(row.get('model_version', 'legacy'))
            is_over = 'OVER' in bet_type

            # Identify quoting sportsbook for legacy tickets
            quoted = odds_all[
                (odds_all['away_team'] == away) &
                (odds_all['home_team'] == home) &
                (odds_all['retrieved_at_utc'] == row['snapshot_timestamp']) &
                (odds_all['total'] == ticket_line) &
                (odds_all['over_price'] == t_over) &
                (odds_all['under_price'] == t_under)
            ]
            if quoted.empty:
                rejected_unknown_book += 1
                continue
                
            quoted_books = quoted['sportsbook'].unique().tolist()
            cfg = str(row.get('config_version', '')).strip().upper()
            preferred = {'DK': 'draftkings', 'FD': 'fanduel'}.get(cfg)
            if preferred and preferred in quoted_books:
                ticket_book = preferred
            else:
                allowed = [b for b in quoted_books if b in ALLOWED_BOOKS]
                if not allowed:
                    rejected_offbook += 1
                    continue
                ticket_book = allowed[0]

            t_nv_over, t_nv_under = remove_vig_multiplicative(t_over, t_under)
            ticket_nv_prob = t_nv_over if is_over else t_nv_under
            if ticket_nv_prob <= 0:
                continue

            game_id = str(row['game_id'])
            start_str = sched_map.get(game_id, None)
            if not start_str or pd.isna(start_str):
                rejected_missing_start += 1
                continue
            try:
                start_dt = pd.to_datetime(start_str, utc=True)
            except Exception:
                rejected_missing_start += 1
                continue

            same_book_odds = odds_close[
                (odds_close['away_team'] == away) &
                (odds_close['home_team'] == home) &
                (odds_close['sportsbook'] == ticket_book) &
                (odds_close['retrieved_dt'] < start_dt)
            ].sort_values('retrieved_dt')

            if same_book_odds.empty:
                rejected_stale_close += 1
                continue

            latest = same_book_odds.iloc[-1]
            snapshot_age_m = (start_dt - latest['retrieved_dt']).total_seconds() / 60.0
            if snapshot_age_m > CLOSING_WINDOW_MINUTES:
                rejected_stale_close += 1
                continue

            latest_total = float(latest['total'])
            line_moves.append(latest_total - ticket_line)

            # Tally direction of line shifts
            if latest_total != ticket_line:
                rejected_line_shift += 1
                moved_up = latest_total > ticket_line
                if (is_over and moved_up) or ((not is_over) and (not moved_up)):
                    shift_favorable += 1
                else:
                    shift_unfavorable += 1
                continue

            c_over = float(latest['over_price'])
            c_under = float(latest['under_price'])
            if c_over == 0 or c_under == 0:
                rejected_line_shift += 1
                continue

            c_nv_over, c_nv_under = remove_vig_multiplicative(c_over, c_under)
            closing_nv_prob = c_nv_over if is_over else c_nv_under
            clv = (closing_nv_prob / ticket_nv_prob) - 1.0
            clv_results.append(clv)
            if bet_version == ACTIVE_MODEL_VERSION:
                active_version_clv.append(clv)

        n_total = len(clv_results)
        n_active = len(active_version_clv)

        def summarize(sample):
            if len(sample) == 0:
                return None, None, None
            mean_ = float(np.mean(sample)) * 100.0
            if len(sample) < 2:
                return mean_, mean_, mean_
            rng = np.random.default_rng(42)
            arr = np.asarray(sample, dtype=float)
            boots = [float(np.mean(rng.choice(arr, size=len(arr), replace=True))) * 100.0 for _ in range(1000)]
            return mean_, float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))

        a_mean, a_lo, a_hi = summarize(active_version_clv)
        p_mean, p_lo, p_hi = summarize(clv_results)

        if n_active < 30:
            gate_status = f"NOT_ESTABLISHED (Active version {ACTIVE_MODEL_VERSION} sample: {n_active} < 30)"
            overall_status = "YELLOW"
        elif a_lo > 0.0:
            gate_status = "PASSED (Live Authorized: 95% CI > 0%)"
            overall_status = "GREEN"
        elif a_hi < 0.0:
            gate_status = "FAILED (Statistically Negative CLV: 95% CI Upper Bound < 0%)"
            overall_status = "RED"
        else:
            gate_status = "INCONCLUSIVE (CI Straddles Zero: Indistinguishable from Zero Edge)"
            overall_status = "YELLOW"

        def fmt(m, lo, hi):
            return "n/a" if m is None else f"{round(m, 2)}% [{round(lo, 2)}%, {round(hi, 2)}%]"

        report = [
            "# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V7)",
            f"- **Gate Status**: {gate_status}",
            f"- **Active Model Version**: `{ACTIVE_MODEL_VERSION}`",
            f"- **Active Version Same-Line Observations**: {n_active}",
            f"- **Active Version Mean CLV [95% CI]**: {fmt(a_mean, a_lo, a_hi)}",
            f"- **Pooled Legacy+Active Observations (context only, not gated)**: {n_total}",
            f"- **Pooled Mean CLV [95% CI]**: {fmt(p_mean, p_lo, p_hi)}",
            "",
            "## Rejections",
            f"- Ticket price not found in feed (book unknown): {rejected_unknown_book}",
            f"- Ticket only quoted at books outside DK/FD: {rejected_offbook}",
            f"- No closing snapshot or older than {CLOSING_WINDOW_MINUTES}m: {rejected_stale_close}",
            f"- Missing start time: {rejected_missing_start}",
            f"- Closing line differed from ticket line: {rejected_line_shift} (favorable {shift_favorable}, unfavorable {shift_unfavorable})",
            "",
            "## Market Line Movement Diagnostic",
            f"- **Average Same-Book Line Movement (Closing - Ticket)**: {round(float(np.mean(line_moves)), 3) if line_moves else 0.0} goals",
            "",
            f"*Gate Rule: Requires >= 30 same-line observations of {ACTIVE_MODEL_VERSION} with 95% CI lower bound > 0.0% to authorize LIVE mode.*"
        ]

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "gate_report.md"), "w") as f:
            f.write("\n".join(report))

        return {"status": overall_status, "gate_status": gate_status, "mean_clv": a_mean}

    except Exception as e:
        return {"status": "RED", "gate_status": "CRITICAL_ERROR", "error": str(e)}

if __name__ == "__main__":
    print(run_gate())
