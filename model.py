# model.py
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
import os
import config

def fit_and_evaluate():
    try:
        in_path = os.path.join(config.DATA_DIR, "model_features.csv")
        df = pd.read_csv(in_path)
        
        # Features
        away_feat = ['away_proj_fxGF', 'home_proj_fxGA']
        home_feat = ['home_proj_fxGF', 'away_proj_fxGA']
        all_feat = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']
        
        df = df.dropna(subset=all_feat + ['actual_total_goals', 'away_goals', 'home_goals', 'season', 'game_date'])
        df['season'] = df['season'].astype(int)
        df['game_date'] = pd.to_datetime(df['game_date'])
        
        # Holdout: 2024-2026. Training: Modern era (2021-2023)
        holdout_seasons = [2024, 2025, 2026]
        train_seasons = [2021, 2022, 2023]
        
        train = df[df['season'].isin(train_seasons)].copy()
        test = df[df['season'].isin(holdout_seasons)].copy()
        
        # 1. Trailing Prior-Season Baseline (S-1) for honest benchmarking
        season_means = df.groupby('season')['actual_total_goals'].mean().to_dict()
        test['baseline_pred'] = test['season'].apply(lambda s: season_means.get(s - 1, train['actual_total_goals'].mean()))
        baseline_rmse = float(np.sqrt(mean_squared_error(test['actual_total_goals'], test['baseline_pred'])))
        
        # 2. MODEL A: Away Goals (Away Offense vs Home Defense)
        model_away = Ridge(alpha=1.0)
        model_away.fit(train[away_feat], train['away_goals'])
        test['pred_away'] = model_away.predict(test[away_feat])
        
        # 3. MODEL B: Home Goals (Home Offense vs Away Defense)
        model_home = Ridge(alpha=1.0)
        model_home.fit(train[home_feat], train['home_goals'])
        test['pred_home'] = model_home.predict(test[home_feat])
        
        # 4. Total Game Projection = Away Expected + Home Expected
        test['model_pred'] = test['pred_away'] + test['pred_home']
        
        # Metrics
        model_rmse = float(np.sqrt(mean_squared_error(test['actual_total_goals'], test['model_pred'])))
        away_rmse = float(np.sqrt(mean_squared_error(test['away_goals'], test['pred_away'])))
        home_rmse = float(np.sqrt(mean_squared_error(test['home_goals'], test['pred_home'])))
        rmse_improvement_pct = ((baseline_rmse - model_rmse) / baseline_rmse) * 100.0
        
        # Correlation with actual total goals
        corr = float(np.corrcoef(test['model_pred'], test['actual_total_goals'])[0, 1])
        
        # Weekly Block Bootstrap on Total Goals
        test['week'] = test['game_date'].dt.to_period('W')
        week_stats = test.groupby('week').apply(
            lambda x: pd.Series({
                'base_se': ((x['actual_total_goals'] - x['baseline_pred'])**2).sum(),
                'model_se': ((x['actual_total_goals'] - x['model_pred'])**2).sum(),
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
            "away_model": {
                "intercept": round(float(model_away.intercept_), 4),
                "away_proj_fxGF": round(float(model_away.coef_[0]), 4),
                "home_proj_fxGA": round(float(model_away.coef_[1]), 4)
            },
            "home_model": {
                "intercept": round(float(model_home.intercept_), 4),
                "home_proj_fxGF": round(float(model_home.coef_[0]), 4),
                "away_proj_fxGA": round(float(model_home.coef_[1]), 4)
            }
        }
        
        benchmark_passed = (ci_lower > 0.0)
        
        report = f"""# Bivariate Model Evaluation (Decoupled Home & Away)
- **Status:** GREEN

## Performance vs Trailing League Baseline (S-1)
- **Baseline Total RMSE:** {round(baseline_rmse, 4)}
- **Model Total RMSE:** {round(model_rmse, 4)}
- **RMSE Improvement:** {round(rmse_improvement_pct, 2)}%
- **95% Bootstrap CI:** [{round(ci_lower, 2)}%, {round(ci_upper, 2)}%]
- **Holdout Correlation:** {round(corr, 4)}

## Individual Team Accuracy
- **Away Goals RMSE:** {round(away_rmse, 4)}
- **Home Goals RMSE:** {round(home_rmse, 4)}

## Model Parameters
- **Away Model (E[G_A]):** Intercept={coeffs['away_model']['intercept']}, Away_fxGF={coeffs['away_model']['away_proj_fxGF']}, Home_fxGA={coeffs['away_model']['home_proj_fxGA']}
- **Home Model (E[G_H]):** Intercept={coeffs['home_model']['intercept']}, Home_fxGF={coeffs['home_model']['home_proj_fxGF']}, Away_fxGA={coeffs['home_model']['away_proj_fxGA']}

## Acceptance Result
- **PASSED:** {benchmark_passed}
"""
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "model_evaluation.md"), "w") as f:
            f.write(report)
            
        return {
            "status": "GREEN",
            "train_rows": len(train),
            "test_rows": len(test),
            "baseline_rmse": round(baseline_rmse, 4),
            "model_rmse": round(model_rmse, 4),
            "improvement_pct": round(rmse_improvement_pct, 2),
            "ci_lower": round(ci_lower, 2),
            "ci_upper": round(ci_upper, 2),
            "holdout_correlation": round(corr, 4),
            "coeffs": coeffs,
            "accepted": benchmark_passed,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e), "accepted": False}

if __name__ == "__main__":
    import json
    print(json.dumps(fit_and_evaluate(), indent=2))
