# historical_backtest.py
import pandas as pd
import numpy as np
import os
import config


def _tercile_table(df, col, thresh, label):
    lines = [f"\n## Threshold: {label} Goals", ""]
    base_over = (df['actual'] > thresh).mean() * 100
    lines.append(f"- **Base rate (all games) Over {label}:** {round(base_over, 1)}%")
    lines.append(f"- **Base rate Under {label}:** {round(100 - base_over, 1)}%")
    lines.append("- A model with no skill hits the base rate no matter which side it picks.")
    lines.append("")
    lines.append(f"| Model fair_total group | Games | Avg fair_total | Avg actual total | Over {label} hit % |")
    lines.append("|---|---|---|---|---|")
    groups = pd.qcut(df['fair'], 3, labels=['Low third', 'Middle third', 'High third'])
    rates = {}
    for g in ['Low third', 'Middle third', 'High third']:
        sub = df[groups == g]
        rates[g] = (sub['actual'] > thresh).astype(float).values
        lines.append(f"| {g} | {len(sub)} | {sub['fair'].mean():.2f} | {sub['actual'].mean():.2f} | "
                     f"{(sub['actual'] > thresh).mean() * 100:.1f} |")
    hi, lo = rates['High third'], rates['Low third']
    diff = (hi.mean() - lo.mean()) * 100
    rng = np.random.default_rng(42)
    boots = []
    for _ in range(1000):
        a = rng.choice(hi, len(hi))
        b = rng.choice(lo, len(lo))
        boots.append((a.mean() - b.mean()) * 100)
    ci = np.percentile(boots, [2.5, 97.5])
    lines.append("")
    lines.append(f"- **High third minus Low third (Over {label} hit %):** {diff:+.1f} points "
                 f"(95% bootstrap CI [{ci[0]:+.1f}, {ci[1]:+.1f}])")
    lines.append("- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.")
    return lines


def run_backtest_analysis():
    try:
        holdout = pd.read_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"))
        df = pd.DataFrame({
            'season': holdout['season'],
            'actual': holdout['actual_total_goals'],
            'fair': holdout['model_pred'],
        }).dropna()

        report = ["# Historical Backtest (Holdout Seasons 2024-2026)", ""]
        report.append(f"**Total Games Scored:** {len(df)}")
        report.append(f"**Overall Mean Absolute Error (MAE):** {round(np.mean(np.abs(df['fair'] - df['actual'])), 3)} goals")
        report.append(f"**Average actual total:** {round(df['actual'].mean(), 3)} | **Average fair_total:** {round(df['fair'].mean(), 3)}")

        report += _tercile_table(df, 'fair', 5.5, "5.5")
        report += _tercile_table(df, 'fair', 6.5, "6.5")

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "historical_backtest.md")
        with open(out_path, "w") as f:
            f.write("\n".join(report))

        print(f"Success! Report written to {out_path}")
        return "GREEN"

    except Exception as e:
        print(f"Error: {e}")
        return "RED"


if __name__ == "__main__":
    run_backtest_analysis()
