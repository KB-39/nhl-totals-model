def american_to_prob(odds):
    """Convert American odds to raw implied probability."""
    if odds == 0:
        return 0.0
    if odds < 0:
        return (-odds) / (-odds + 100)
    else:
        return 100 / (odds + 100)

def prob_to_american(prob):
    """Convert probability to Fair American odds."""
    if prob <= 0.0:
        return "+999999"
    if prob >= 1.0:
        return "-999999"
    
    if prob > 0.5:
        odds = (prob / (1 - prob)) * -100
    else:
        odds = ((1 - prob) / prob) * 100
        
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

def calculate_ev(prob_win, odds):
    """
    Calculate Expected Value for a 1-unit bet.
    Push probability is assumed to be 0 (or handled prior).
    """
    prob_loss = 1.0 - prob_win
    if odds < 0:
        profit = 100 / abs(odds)
    else:
        profit = odds / 100
        
    return (prob_win * profit) - (prob_loss * 1.0)

def calculate_kelly(prob_win, odds, fraction=0.25):
    """
    Calculate Fractional Kelly stake.
    If edge is negative, returns 0.
    """
    if odds < 0:
        decimal_odds = (100 / abs(odds)) + 1
    else:
        decimal_odds = (odds / 100) + 1
        
    b = decimal_odds - 1
    q = 1.0 - prob_win
    
    kelly_pct = (b * prob_win - q) / b
    
    if kelly_pct <= 0:
        return 0.0
        
    return kelly_pct * fraction
