# evaluate_market.py
"""
Walk-forward test of whether candidate features add information BEYOND the closing line.

Method (out-of-sample, per fold):
  logit P(over) = logit(market no-vig, conditional) + w . z
  z = candidate features, each residualized against the line (so only information the
  line does not already contain survives), then standardized, all using TRAINING games only.
  w is fit by ridge logistic regression with the market logit as a fixed offset.
Score = test-fold log-loss improvement over the market-only forecast (positive = adds information).

Inputs
  data/model_features.csv      base features (the 4 projected xG columns, actual_total_goals)
  data/historical_closing.csv  columns: game_date, away_team, home_team, total, over_price, under_price
                               (if missing, falls back to last pre-puck DK/FD quote in odds_snapshots.csv)
  --extra FILE                 optional game-level features keyed by gameId (goalie, special teams, ...)
  --group name=colA,colB       candidate group from the extra file (repeatable)

Usage
  python evaluate_market.py
  python evaluate_market.py --extra data/extra_features.csv --group goalie=away_g_gsax,home_g_gsax
"""
import argparse
import os
import numpy as np
import pandas as pd
import config
from betting import remove_vig_multiplicative

BASE_COLS = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']


def load_closing():
    path = os.path.join(config.DATA_DIR, "historical_closing.csv")
    if os.path.exists(path):
        c = pd.read_csv(path)
        c['game_date'] = pd.to_datetime(c['game_date']).dt.strftime('%Y-%m-%d')
        return c[['game_date', 'away_team', 'home_team', 'total', 'over_price', 'under_price']], "historical_closing.csv"
    odds = pd.read_csv(os.path.join(config.DATA_DIR, "odds_snapshots.csv"))
    sched = pd.read_csv(os.path.join(config.DATA_DIR, "schedule.csv"))
    odds = odds[odds['sportsbook'].isin(['draftkings', 'fanduel'])].copy()
    for col in ['total', 'over_price', 'under_price']:
        odds[col] = pd.to_numeric(odds[col], errors='coerce')
    odds = odds.dropna(subset=['total', 'over_price', 'under_price'])
    odds['dt'] = pd.to_datetime(odds['retrieved_at_utc'], utc=True)
    sched['start'] = pd.to_datetime(sched['start_time_utc'], utc=True)
    rows = []
    for _, g in sched.iterrows():
        x = odds[(odds['away_team'] == g['away_team']) & (odds['home_team'] == g['home_team']) & (odds['dt'] < g['start'])].sort_values('dt')
        if not x.empty:
            q = x.iloc[-1]
            rows.append({'game_date': str(g['game_date'])[:10], 'away_team': g['away_team'], 'home_team': g['home_team'],
                         'total': q['total'], 'over_price': q['over_price'], 'under_price': q['under_price']})
    return pd.DataFrame(rows), "odds_snapshots.csv (last pre-puck DK/FD quote)"


def fit_offset_logit(Z, off, y, l2=10.0, iters=100):
    """Ridge logistic regression with a fixed offset (Newton). Returns weights."""
    k = Z.shape[1]
    w = np.zeros(k)
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(off + Z @ w)))
        grad = Z.T @ (y - p) - l2 * w
        H = (Z * (p * (1 - p))[:, None]).T @ Z + l2 * np.eye(k)
        step = np.linalg.solve(H, grad)
        w += step
        if np.max(np.abs(step)) < 1e-8:
            break
    return w


def prep(train, test, cols):
    """Residualize each feature on the line (train fit), then standardize with train stats."""
    Ztr, Zte = [], []
    for c in cols:
        b, a = np.polyfit(train['total'].values, train[c].values, 1)
        r_tr = train[c].values - (a + b * train['total'].values)
        r_te = test[c].values - (a + b * test['total'].values)
        sd = r_tr.std() if r_tr.std() > 0 else 1.0
        Ztr.append(r_tr / sd)
        Zte.append(r_te / sd)
    return np.column_stack(Ztr), np.column_stack(Zte)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extra', default=None)
    ap.add_argument('--group', action='append', default=[])
    ap.add_argument('--min_train', type=int, default=100)
    args = ap.parse_args()

    feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
    feat['game_date'] = pd.to_datetime(feat['game_date']).dt.strftime('%Y-%m-%d')
    closing, src = load_closing()
    d = feat.merge(closing, on=['game_date', 'away_team', 'home_team'], how='inner')

    groups = {'xG model only': BASE_COLS}
    if args.extra:
        extra = pd.read_csv(args.extra)
        d = d.merge(extra, on='gameId', how='left')
        for g in args.group:
            name, cols = g.split('=')
            groups[f'xG + {name}'] = BASE_COLS + cols.split(',')
            groups[f'{name} only'] = cols.split(',')
    for cols in groups.values():
        d = d.dropna(subset=cols)

    d = d[d['actual_total_goals'] != d['total']].copy()  # pushes carry no over/under information
    d['y'] = (d['actual_total_goals'] > d['total']).astype(float)
    nv = [remove_vig_multiplicative(o, u) for o, u in zip(d['over_price'], d['under_price'])]
    cm = np.clip(np.array([a / (a + b) for a, b in nv]), 0.01, 0.99)
    d['off'] = np.log(cm / (1 - cm))
    d['p_mkt'] = cm
    d['game_date_dt'] = pd.to_datetime(d['game_date'])

    n_seasons = d['season'].nunique()
    d['fold'] = d['season'] if n_seasons >= 3 else d['game_date_dt'].dt.strftime('%G-W%V')
    d = d.sort_values('game_date_dt').reset_index(drop=True)
    fold_order = list(dict.fromkeys(d['fold']))
    fold_kind = 'season' if n_seasons >= 3 else 'ISO week'

    ll = lambda y, p: -(y * np.log(p) + (1 - y) * np.log(1 - p))
    results = {k: [] for k in groups}
    base_loss = []
    meta = []
    for i, fk in enumerate(fold_order):
        train = d[d['fold'].isin(fold_order[:i])]
        test = d[d['fold'] == fk]
        if len(train) < args.min_train or len(test) == 0:
            continue
        meta.append((fk, len(train), len(test)))
        base_loss.append(pd.DataFrame({'week': test['game_date_dt'].dt.strftime('%G-W%V').values, 'l': ll(test['y'].values, test['p_mkt'].values)}))
        for name, cols in groups.items():
            Ztr, Zte = prep(train, test, cols)
            w = fit_offset_logit(Ztr, train['off'].values, train['y'].values)
            p = np.clip(1 / (1 + np.exp(-(test['off'].values + Zte @ w))), 1e-6, 1 - 1e-6)
            results[name].append(pd.DataFrame({'l': ll(test['y'].values, p)}))

    lines = [f"# Feature screen vs closing line", f"- Closing source: {src}",
             f"- Games with line and outcome (pushes excluded): {len(d)}",
             f"- Walk-forward folds ({fold_kind}): {[(m[0], m[2]) for m in meta]}"]
    if not meta:
        lines.append(f"- NOT ENOUGH DATA: need >= {args.min_train} training games before the first test fold.")
    else:
        B = pd.concat(base_loss).reset_index(drop=True)
        lines.append(f"- Test games scored: {len(B)} | market-only log-loss: {B['l'].mean():.5f}")
        lines.append("")
        lines.append("| Feature set | Log-loss gain vs market (x1000) | 95% CI (x1000) | Verdict |")
        lines.append("|---|---|---|---|")
        rng = np.random.default_rng(42)
        weeks = B['week'].values
        for name in groups:
            Lm = pd.concat(results[name]).reset_index(drop=True)['l'].values
            diff = B['l'].values - Lm  # positive = model beats market
            per_w = pd.DataFrame({'w': weeks, 'd': diff}).groupby('w')['d'].agg(['sum', 'count'])
            boots = []
            for _ in range(1000):
                s = per_w.sample(len(per_w), replace=True, random_state=int(rng.integers(1e9)))
                boots.append(s['sum'].sum() / s['count'].sum())
            lo, hi = np.percentile(boots, [2.5, 97.5])
            verdict = "ADDS INFORMATION" if lo > 0 else ("HURTS" if hi < 0 else "inconclusive")
            lines.append(f"| {name} | {diff.mean()*1000:+.2f} | [{lo*1000:+.2f}, {hi*1000:+.2f}] | {verdict} |")
    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "feature_screen.md"), "w") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
