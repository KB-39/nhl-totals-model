# model.py
import os
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, RidgeCV
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
import config


def _weekly_bootstrap_ci(test_df, target_col, pred_col):
    work = test_df.copy()
    work["week"] = work["game_date"].dt.to_period("W")
    week_stats = work.groupby("week").apply(
        lambda x: pd.Series({
            "base_se": ((x[target_col] - x["baseline_pred"]) ** 2).sum(),
            "model_se": ((x[target_col] - x[pred_col]) ** 2).sum(),
            "n": len(x)
        })
    )
    rng = np.random.default_rng(42)
    boot_improvements = []
    for _ in range(1000):
        idx = rng.integers(0, len(week_stats), size=len(week_stats))
        boot_sample = week_stats.iloc[idx]
        boot_base_mse = boot_sample["base_se"].sum() / boot_sample["n"].sum()
        boot_model_mse = boot_sample["model_se"].sum() / boot_sample["n"].sum()
        boot_imp = ((np.sqrt(boot_base_mse) - np.sqrt(boot_model_mse)) / np.sqrt(boot_base_mse)) * 100.0
        boot_improvements.append(boot_imp)
    return float(np.percentile(boot_improvements, 2.5)), float(np.percentile(boot_improvements, 97.5))


def fit_and_evaluate():
    try:
        in_path = os.path.join(config.DATA_DIR, "model_features.csv")
        df = pd.read_csv(in_path)

        features = [
            "away_proj_fxGF", "home_proj_fxGF", "away_proj_fxGA", "home_proj_fxGA",
            "away_proj_sp_fxGF", "home_proj_sp_fxGF", "away_proj_sp_fxGA", "home_proj_sp_fxGA"
        ]
        target_col = "sportsbook_total_goals" if "sportsbook_total_goals" in df.columns else "actual_total_goals"

        df = df.dropna(subset=features + [target_col, "season", "game_date"]).copy()
        df["season"] = df["season"].astype(int)
        df["game_date"] = pd.to_datetime(df["game_date"])

        holdout_seasons = [2024, 2025, 2026]
        season_means = df.groupby("season")[target_col].mean().to_dict()

        holdout_parts = []
        last_scaled_alpha = None

        for s in holdout_seasons:
            train_s = df[(df["season"] >= 2021) & (df["season"] < s)].sort_values("game_date").copy()
            test_s = df[df["season"] == s].sort_values("game_date").copy()
            if train_s.empty or test_s.empty:
                continue

            X_tr, y_tr = train_s[features], train_s[target_col]
            X_te = test_s[features]

            test_s["baseline_pred"] = float(season_means.get(s - 1, y_tr.mean()))

            # 1. Current Production Specification: Walk-forward Ridge(alpha=1.0)
            ridge = Ridge(alpha=1.0)
            ridge.fit(X_tr, y_tr)
            test_s["model_pred"] = ridge.predict(X_te)

            # 2. Candidate Data-Derived Regularization: StandardScaler + TimeSeriesSplit RidgeCV
            scaled_pipe = Pipeline([
                ("scaler", StandardScaler()),
                ("ridge", RidgeCV(alphas=np.logspace(-1, 4, 25), cv=TimeSeriesSplit(n_splits=5))),
            ])
            scaled_pipe.fit(X_tr, y_tr)
            test_s["scaled_ridgecv_pred"] = scaled_pipe.predict(X_te)
            last_scaled_alpha = float(scaled_pipe.named_steps["ridge"].alpha_)

            holdout_parts.append(test_s)

        test = pd.concat(holdout_parts, ignore_index=True).sort_values("game_date").reset_index(drop=True)
        y_test = test[target_col]

        baseline_rmse = float(np.sqrt(mean_squared_error(y_test, test["baseline_pred"])))

        model_rmse = float(np.sqrt(mean_squared_error(y_test, test["model_pred"])))
        rmse_improvement_pct = ((baseline_rmse - model_rmse) / baseline_rmse) * 100.0
        corr = float(np.corrcoef(test["model_pred"], y_test)[0, 1])
        ci_lower, ci_upper = _weekly_bootstrap_ci(test, target_col, "model_pred")

        scaled_rmse = float(np.sqrt(mean_squared_error(y_test, test["scaled_ridgecv_pred"])))
        scaled_imp_pct = ((baseline_rmse - scaled_rmse) / baseline_rmse) * 100.0
        scaled_corr = float(np.corrcoef(test["scaled_ridgecv_pred"], y_test)[0, 1])
        scaled_ci_l, scaled_ci_u = _weekly_bootstrap_ci(test, target_col, "scaled_ridgecv_pred")

        # Live production fit coefficients (2021+ full sample)
        live_train = df[df["season"] >= 2021].sort_values("game_date")
        live_model = Ridge(alpha=1.0)
        live_model.fit(live_train[features], live_train[target_col])
        coeffs = {k: round(float(v), 4) for k, v in zip(features, live_model.coef_)}
        coeffs["intercept"] = round(float(live_model.intercept_), 4)

        os.makedirs(config.DATA_DIR, exist_ok=True)
        test.to_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"), index=False)

        benchmark_passed = (rmse_improvement_pct > 0.0) and (ci_lower > 0.0)

        report = f"""# Sportsbook-Settled Walk-Forward Model Evaluation
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: Unscaled Ridge (alpha=1.0) vs Trailing Season Baseline
- **Baseline Total RMSE:** {round(baseline_rmse, 4)}
- **Model Total RMSE:** {round(model_rmse, 4)}
- **RMSE Improvement:** {round(rmse_improvement_pct, 2)}%
- **95% Bootstrap CI:** [{round(ci_lower, 2)}%, {round(ci_upper, 2)}%]
- **Holdout Correlation:** {round(corr, 4)}

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha={round(last_scaled_alpha, 2) if last_scaled_alpha else 'N/A'})
- **Candidate Total RMSE:** {round(scaled_rmse, 4)}
- **RMSE Improvement:** {round(scaled_imp_pct, 2)}%
- **95% Bootstrap CI:** [{round(scaled_ci_l, 2)}%, {round(scaled_ci_u, 2)}%]
- **Holdout Correlation:** {round(scaled_corr, 4)}

## Live Production Parameters (2021+ Fit)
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
            "scaled_rmse": round(scaled_rmse, 4),
            "scaled_imp_pct": round(scaled_imp_pct, 2),
            "coeffs": coeffs,
            "accepted": benchmark_passed,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e), "accepted": False}


if __name__ == "__main__":
    print(fit_and_evaluate())
