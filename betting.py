# betting.py

def american_to_prob(odds):
    """Convert American odds to raw implied probability."""
    if odds == 0:
        return 0.0
    if odds < 0:
        return (-odds) / (-odds + 100.0)
    else:
        return 100.0 / (odds + 100.0)

def prob_to_american(prob):
    """Convert probability to Fair American odds."""
    if prob <= 0.0:
        return "+999999"
    if prob >= 1.0:
        return "-999999"
    
    if prob > 0.5:
        odds = (prob / (1.0 - prob)) * -100.0
    else:
        odds = ((1.0 - prob) / prob) * 100.0
        
    return f"+{int(round(odds))}" if odds > 0 else str(int(round(odds)))

def remove_vig_multiplicative(over_odds, under_odds):
    """Remove vig using multiplicative normalization."""
    over_prob = american_to_prob(over_odds)
    under_prob = american_to_prob(under_odds)
    
    total_implied = over_prob + under_prob
    if total_implied == 0:
        return 0.0, 0.0
        
    true_over = over_prob / total_implied
    true_under = under_prob / total_implied
    
    return true_over, true_under

def calculate_ev(prob_win, odds, prob_push=0.0):
    """
    Calculate Expected Value for a 1-unit bet with push accounting.
    Push returns stake (0 profit, 0 loss).
    """
    prob_loss = max(0.0, 1.0 - prob_win - prob_push)
    if odds < 0:
        profit = 100.0 / abs(odds)
    else:
        profit = odds / 100.0
        
    return (prob_win * profit) - (prob_loss * 1.0)

def calculate_kelly(prob_win, odds, fraction=0.25, prob_push=0.0):
    """
    Fractional Kelly stake with push accounting.
    If expected return is negative, returns 0.0.
    """
    if odds < 0:
        b = 100.0 / abs(odds)
    else:
        b = odds / 100.0
        
    if b <= 0:
        return 0.0
        
    prob_loss = max(0.0, 1.0 - prob_win - prob_push)
    
    # Kelly fraction: (b * p - q) / b
    kelly_pct = (b * prob_win - prob_loss) / b
    
    if kelly_pct <= 0:
        return 0.0
        
    return float(kelly_pct * fraction)
