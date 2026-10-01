import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
import os
import config

def fit_and_evaluate():
    try:
        in_path = os.path.join(config.DATA_DIR, "model_features.csv")
        if not os.path.exists(in_path):
            return {"status": "RED", "error": "model_features.csv not found"}
        
        df = pd.read_csv(in_path)
        
        # Features & Target
        features = ['away_proj_xGF', 'home_proj_xGF', 'away_proj_xGA', 'home_proj_xGA', 'away_proj_pp_xGF', 'home_proj_pp_xGF', 'away_b2b', 'home_b2b']
        df = df.dropna(subset=features + ['actual_total_goals', 'season', 'game_date'])
        
        df['season'] = df['season'].astype(int)
        df['game_date'] = pd.to_datetime(df['game_date'])
        
        # Lock Holdout Seasons (2024-2025, 2025-2026, and current 2026-2027)
        holdout_seasons = [2024, 2025, 2026] 
        
        train = df[~df['season'].isin(holdout_seasons)].copy()
        test = df[df['season'].isin(holdout_seasons)].copy()
        
        if len(test) == 0:
            return {"status": "RED", "error": "No data in holdout seasons."}
            
        X_train, y_train = train[features], train['actual_total_goals']
        X_test, y_test = test[features], test['actual_total_goals']
        
        # 1. Baseline Model: Trailing League Average
        baseline_pred = y_train.mean()
        test['baseline_pred'] = baseline_pred
        
        baseline_rmse = np.sqrt(mean_squared_error(y_test, test['baseline_pred']))
        
        # 2. Base Team Model (Ridge Regression mapping 5v5 metrics to Total Goals)
        model = Ridge(alpha=1.0)
        model.fit(X_train, y_train)
        
        test['model_pred'] = model.predict(X_test)
        model_rmse = np.sqrt(mean_squared_error(y_test, test['model_pred']))
        
        # 3. Acceptance Criteria (Block Bootstrap by week)
        rmse_improvement_pct = ((baseline_rmse - model_rmse) / baseline_rmse) * 100
        
        test['week'] = test['game_date'].dt.to_period('W')
        
        # Pre-aggregate squared errors by week for fast bootstrapping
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
            boot_imp = ((np.sqrt(boot_base_mse) - np.sqrt(boot_model_mse)) / np.sqrt(boot_base_mse)) * 100
            boot_improvements.append(boot_imp)
            
        ci_lower = np.percentile(boot_improvements, 2.5)
        ci_upper = np.percentile(boot_improvements, 97.5)
        
        # Save model coefficients for transparency
        coeffs = dict(zip(features, np.round(model.coef_, 4)))
        coeffs['intercept'] = round(model.intercept_, 4)
        
        accepted = (ci_lower > 0) and (rmse_improvement_pct >= 2.0)
        
        return {
            "status": "GREEN",
            "train_rows": len(train),
            "test_rows": len(test),
            "baseline_rmse": round(baseline_rmse, 4),
            "model_rmse": round(model_rmse, 4),
            "improvement_pct": round(rmse_improvement_pct, 2),
            "ci_lower": round(ci_lower, 2),
            "ci_upper": round(ci_upper, 2),
            "coeffs": coeffs,
            "accepted": accepted,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e)}

if __name__ == "__main__":
    print(fit_and_evaluate())
