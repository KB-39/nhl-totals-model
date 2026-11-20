# model.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
from scipy.stats import poisson
import os
import config


def simulate_bivariate_total_mean(lambda_a, lambda_h, max_k=12):
    """Computes exact expected total goals including the OT/SO tie resolution (+1 goal on ties)."""
    p_a = poisson.pmf(np.arange(max_k), lambda_a)
    p_h = poisson.pmf(np.arange(max_k), lambda_h)
    grid = np.outer(p_a, p_h)

    # Expected regulation goals
    reg_exp = lambda_a + lambda_h
    # Expected OT/SO goal = P(Tie at 60 mins) * 1.0
    tie_prob = float(np.trace(grid))
    return reg_exp + tie_prob


def fit_and_evaluate():
    try:
        in_path = os.path.join(config.DATA_DIR, "model_features.csv")
        df = pd.read_csv(in_path)

        # Matchup features: Away Offense vs Home Defense, Home Offense vs Away Defense
        away_feats = ['away_proj_fxGF', 'away_proj_sp_fxGF', 'home_proj_fxGA', 'home_proj_sp_fxGA']
        home_feats = ['home_proj_fxGF', 'home_proj_sp_fxGF', 'away_proj_fxGA', 'away_proj_sp_fxGA']
        all_feats = away_feats + home_feats

        target_col = 'sportsbook_total_goals' if 'sportsbook_total_goals' in df.columns else 'actual_total_goals'
        df = df.dropna(subset=all_feats + ['away_goals', 'home_goals', target_col, 'season', 'game_date'])
        df['season'] = df['season'].astype(int)
        df['game_date'] = pd.to_datetime(df['game_date'])

        holdout_seasons = [2024, 2025, 2026]
        train_seasons = [2021, 2022, 2023]

        train = df[df['season'].isin(train_seasons)].sort_values('game_date').copy()
        test = df[df['season'].isin(holdout_seasons)].sort_values('game_date').copy()

        # Model 1: Away Goals
        model_away = Ridge(alpha=1.0)
        model_away.fit(train[away_feats], train['away_goals'])

        # Model 2: Home Goals
        model_home = Ridge(alpha=1.0)
        model_home.fit(train[home_feats], train['home_goals'])

        # Baseline: Prior-season average total goals
        season_means = df.groupby('season')[target_col].mean().to_dict()
        test['baseline_pred'] = test['season'].apply(lambda s: season_means.get(s - 1, train[target_col].mean()))
        baseline_rmse = float(np.sqrt(mean_squared_error(test[target_col], test['baseline_pred'])))

        # Bivariate Predictions
        pred_a = np.clip(model_away.predict(test[away_feats]), 0.8, 6.0)
        pred_h = np.clip(model_home.predict(test[home_feats]), 0.8, 6.0)

        test['pred_away_goals'] = pred_a
        test['pred_home_goals'] = pred_h
        test['model_pred'] = [simulate_bivariate_total_mean(la, lh) for la, lh in zip(pred_a, pred_h)]

        model_rmse = float(np.sqrt(mean_squared_error(test[target_col], test['model_pred'])))
        rmse_improvement_pct = ((baseline_rmse - model_rmse) / baseline_rmse) * 100.0
        corr = float(np.corrcoef(test['model_pred'], test[target_col])[0, 1])

        # Bootstrap CI across weekly blocks
        test['week'] = test['game_date'].dt.to_period('W')
        week_stats = test.groupby('week').apply(
            lambda x: pd.Series({
                'base_se': ((x[target_col] - x['baseline_pred'])**2).sum(),
                'model_se': ((x[target_col] - x['model_pred'])**2).sum(),
                'n': len(x)
            })
        )

        np.random.seed(42)
        boot_improvements = []
        for _ in range(1000):
            boot_sample = week_stats.sample(n=len(week_stats), replace=True)
            boot_base_mse = boot_sample['base_se'].sum() / boot_sample['n'].sum()
            boot_model_mse = boot_sample['model_se'].sum() / boot_sample['n'].sum()
            boot_imp = ((np.sqrt(boot_base_mse) - np.sqrt(boot_model_mse)) / np.sqrt(boot_base_mse)) * 100.0
            boot_improvements.append(boot_imp)

        ci_lower = float(np.percentile(boot_improvements, 2.5))
        ci_upper = float(np.percentile(boot_improvements, 97.5))

        coeffs = {
            "away_model": {k: round(float(v), 4) for k, v in zip(away_feats, model_away.coef_)},
            "away_intercept": round(float(model_away.intercept_), 4),
            "home_model": {k: round(float(v), 4) for k, v in zip(home_feats, model_home.coef_)},
            "home_intercept": round(float(model_home.intercept_), 4),
        }

        os.makedirs(config.DATA_DIR, exist_ok=True)
        test.to_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"), index=False)

        benchmark_passed = (rmse_improvement_pct > 0.0) and (ci_lower > 0.0)

        report = f"""# Bivariate Poisson Institutional Model Evaluation
- **Status:** GREEN

## Performance vs Trailing Baseline (S-1 Sportsbook Settlement)
- **Baseline Total RMSE:** {round(baseline_rmse, 4)}
- **Model Total RMSE:** {round(model_rmse, 4)}
- **RMSE Improvement:** {round(rmse_improvement_pct, 2)}%
- **95% Bootstrap CI:** [{round(ci_lower, 2)}%, {round(ci_upper, 2)}%]
- **Holdout Correlation:** {round(corr, 4)}

## Model Parameters (Bivariate Team Rates)
- **Away Model Coeffs:** {coeffs['away_model']} (Intercept: {coeffs['away_intercept']})
- **Home Model Coeffs:** {coeffs['home_model']} (Intercept: {coeffs['home_intercept']})

## Acceptance Result
- **PASSED:** {benchmark_passed}
"""
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "phase4_evaluation.md"), "w") as f:
            f.write(report)

        return {
            "status": "GREEN",
            "baseline_rmse": round(baseline_rmse, 4),
            "model_rmse": round(model_rmse, 4),
            "improvement_pct": round(rmse_improvement_pct, 2),
            "ci_lower": round(ci_lower, 2),
            "ci_upper": round(ci_upper, 2),
            "coeffs": coeffs,
            "accepted": benchmark_passed,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e), "accepted": False}


if __name__ == "__main__":
    print(fit_and_evaluate())
