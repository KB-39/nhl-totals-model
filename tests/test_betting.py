import pytest
from betting import american_to_prob, prob_to_american, remove_vig_multiplicative, calculate_ev, calculate_kelly

def test_american_to_prob():
    assert round(american_to_prob(-110), 4) == 0.5238
    assert round(american_to_prob(150), 4) == 0.4000
    assert round(american_to_prob(-200), 4) == 0.6667
    assert round(american_to_prob(100), 4) == 0.5000

def test_prob_to_american():
    assert prob_to_american(0.5238) == "-110"
    assert prob_to_american(0.4000) == "+150"
    assert prob_to_american(0.5000) == "+100"

def test_remove_vig():
    # Standard -110 / -110 market
    over, under = remove_vig_multiplicative(-110, -110)
    assert round(over, 4) == 0.5000
    assert round(under, 4) == 0.5000
    assert round(over + under, 4) == 1.0000
    
    # Asymmetric market
    over, under = remove_vig_multiplicative(-150, +120)
    assert round(over, 4) == 0.5692
    assert round(under, 4) == 0.4308
    assert round(over + under, 4) == 1.0000

def test_calculate_ev():
    # 55% win rate at +100 odds
    ev = calculate_ev(0.55, 100)
    assert round(ev, 3) == 0.100 # +0.10 units EV
    
    # 50% win rate at -110 odds
    ev = calculate_ev(0.50, -110)
    assert round(ev, 3) == -0.045 # -0.045 units EV (Juice)

def test_calculate_kelly():
    # 55% win rate at +100 odds (b=1). Full Kelly = 10%. Quarter Kelly = 2.5%
    k = calculate_kelly(0.55, 100, fraction=0.25)
    assert round(k, 3) == 0.025
    
    # Negative EV should yield 0
    k_neg = calculate_kelly(0.50, -110)
    assert k_neg == 0.0
