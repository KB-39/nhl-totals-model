import pandas as pd
import numpy as np
from scipy.stats import poisson, nbinom
from scipy.optimize import minimize
import os
import config

def evaluate_distributions():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"))
        y = df['actual_total_goals'].values
        mu = df['model_pred'].values
        
        # 1. Poisson Negative Log-Likelihood (Lower is better)
        poisson_nll = -np.sum(poisson.logpmf(y, mu)) / len(y)
        
        # 2. Negative Binomial (Fit dispersion parameter 'alpha')
        # Variance = mu + alpha * mu^2 (Captures empty-net overdispersion)
        def nbinom_nll(alpha):
            var = mu + alpha[0] * mu**2
            var = np.maximum(var, mu + 1e-6) # Prevent division by zero
            p = mu / var
            n = mu**2 / (var - mu)
            return -np.sum(nbinom.logpmf(y, n, p))
            
        res = minimize(nbinom_nll, x0=[0.05], bounds=[(0.001, 1.0)])
        best_alpha = res.x[0]
        nb_nll = res.fun / len(y)
        
        return {
            "status": "GREEN",
            "poisson_nll": round(poisson_nll, 4),
            "negbin_nll": round(nb_nll, 4),
            "dispersion_alpha": round(best_alpha, 4),
            "winner": "Negative Binomial" if nb_nll < poisson_nll else "Poisson",
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "error": str(e)}

if __name__ == "__main__":
    print(evaluate_distributions())
