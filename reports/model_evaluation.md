# Bivariate Model Evaluation (Decoupled Home & Away)
- **Status:** GREEN

## Performance vs Trailing League Baseline (S-1)
- **Baseline Total RMSE:** 2.3187
- **Model Total RMSE:** 2.3208
- **RMSE Improvement:** -0.09%
- **95% Bootstrap CI:** [-0.64%, 0.43%]
- **Holdout Correlation:** 0.0701

## Individual Team Accuracy
- **Away Goals RMSE:** 1.6902
- **Home Goals RMSE:** 1.7426

## Model Parameters
- **Away Model (E[G_A]):** Intercept=-0.9786, Away_fxGF=0.9282, Home_fxGA=1.0618
- **Home Model (E[G_H]):** Intercept=-1.3316, Home_fxGF=0.9563, Away_fxGA=1.3224

## Acceptance Result
- **PASSED:** False
