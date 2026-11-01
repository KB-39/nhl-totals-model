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
        
        # Added away_b2b and home_b2b to the feature list
        features = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA', 'away_b2b', 'home_b2b']
        if 'away_proj_fxGF' not in df.columns:
            features = ['away_proj_xGF', 'home_proj_xGF', 'away_proj_xGA', 'home_proj_xGA', 'away_b2b', 'home_b2b']
            
        df = df.dropna(subset=features + ['actual_total_goals', 'season', 'game_date'])
        df['season'] = df['season'].astype(int)
        df['game_date'] = pd.to_datetime(df['game_date'])
        
        holdout_seasons = [2024, 2025, 2026]
        train_seasons = [2021, 2022, 2023]
        
        train = df[df['season'].isin(train_seasons)].copy()
        test = df[df['season'].isin(holdout_seasons)].copy()
        
        X_train, y_train = train[features], train['actual_total_goals']
        X_test, y_test = test[features], test['actual_total_goals']
        
        # Trailing prior-season baseline (S-1)
        season_means = df.groupby('season')['actual_total_goals'].mean().to_dict()
        test['baseline_pred'] = test['season'].apply(lambda s: season_means.get(s - 1, y_train.mean()))
        baseline_rmse = float(np.sqrt(mean_squared_error(y_test, test['baseline_pred'])))
        
        model = Ridge(alpha=1.0)
        model.fit(X_train, y_train)
        
        test['model_pred'] = model.predict(X_test)
        model_rmse = float(np.sqrt(mean_squared_error(y_test, test['model_pred'])))
        rmse_improvement_pct = ((baseline_rmse - model_rmse) / baseline_rmse) * 100.0
        corr = float(np.corrcoef(test['model_pred'], y_test)[0, 1])
        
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
        
        coeffs = {k: round(float(v), 4) for k, v in zip(features, model.coef_)}
        coeffs['intercept'] = round(float(model.intercept_), 4)
        
        os.makedirs(config.DATA_DIR, exist_ok=True)
        test.to_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"), index=False)
        
        benchmark_passed = (rmse_improvement_pct > 0.0) and (ci_lower > 0.0)
        
        report = f"""# Modern-Era Joint Model Evaluation
- **Status:** GREEN

## Performance vs Trailing Baseline (S-1)
- **Baseline Total RMSE:** {round(baseline_rmse, 4)}
- **Model Total RMSE:** {round(model_rmse, 4)}
- **RMSE Improvement:** {round(rmse_improvement_pct, 2)}%
- **95% Bootstrap CI:** [{round(ci_lower, 2)}%, {round(ci_upper, 2)}%]
- **Holdout Correlation:** {round(corr, 4)}

## Model Parameters
- **Coefficients:** {coeffs}

## Acceptance Result
- **PASSED:** {benchmark_passed}
"""
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "model_evaluation.md"), "w") as f:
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
