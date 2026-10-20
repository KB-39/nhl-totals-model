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
        
        # Testing 5v5 Flurry xG + Matchup Penalty Environment
        features = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA', 'matchup_proj_penalties']
        df = df.dropna(subset=features + ['actual_total_goals', 'season', 'game_date'])
        
        df['season'] = df['season'].astype(int)
        df['game_date'] = pd.to_datetime(df['game_date'])
        
        holdout_seasons = [2024, 2025, 2026] 
        
        train = df[~df['season'].isin(holdout_seasons)].copy()
        test = df[df['season'].isin(holdout_seasons)].copy()
        
        X_train, y_train = train[features], train['actual_total_goals']
        X_test, y_test = test[features], test['actual_total_goals']
        
        baseline_pred = y_train.mean()
        test['baseline_pred'] = baseline_pred
        baseline_rmse = np.sqrt(mean_squared_error(y_test, test['baseline_pred']))
        
        model = Ridge(alpha=1.0)
        model.fit(X_train, y_train)
        
        test['model_pred'] = model.predict(X_test)
        model_rmse = np.sqrt(mean_squared_error(y_test, test['model_pred']))
        
        rmse_improvement_pct = ((baseline_rmse - model_rmse) / baseline_rmse) * 100
        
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
            boot_imp = ((np.sqrt(boot_base_mse) - np.sqrt(boot_model_mse)) / np.sqrt(boot_base_mse)) * 100
            boot_improvements.append(boot_imp)
            
        ci_lower = np.percentile(boot_improvements, 2.5)
        ci_upper = np.percentile(boot_improvements, 97.5)
        
        coeffs = dict(zip(features, np.round(model.coef_, 4)))
        coeffs['intercept'] = round(model.intercept_, 4)
        
        os.makedirs(config.DATA_DIR, exist_ok=True)
        test.to_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"), index=False)
        
        # Must beat 1.57% benchmark with CI lower bound above zero
        benchmark_passed = (rmse_improvement_pct > 1.57) and (ci_lower > 0)
        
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
            "accepted": benchmark_passed,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e)}

if __name__ == "__main__":
    print(fit_and_evaluate())
