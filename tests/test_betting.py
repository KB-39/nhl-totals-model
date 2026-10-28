# tests/test_betting.py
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
    over, under = remove_vig_multiplicative(-110, -110)
    assert round(over, 4) == 0.5000
    assert round(under, 4) == 0.5000
    assert round(over + under, 4) == 1.0000
    
    over, under = remove_vig_multiplicative(-150, +120)
    assert round(over, 4) == 0.5690
    assert round(under, 4) == 0.4310
    assert round(over + under, 4) == 1.0000

def test_calculate_ev_with_and_without_push():
    # 55% win rate at +100 odds, 0 push
    ev_no_push = calculate_ev(0.55, 100)
    assert round(ev_no_push, 3) == 0.100

    # 45% win rate, 15% push rate, 40% loss rate at -110 odds (payout 0.909)
    # EV = 0.45 * 0.90909 - 0.40 * 1.0 = 0.40909 - 0.400 = +0.009
    ev_with_push = calculate_ev(0.45, -110, prob_push=0.15)
    assert round(ev_with_push, 3) == 0.009

def test_calculate_kelly_with_and_without_push():
    # Standard 55% win, 45% loss at +100 odds (b=1) -> full kelly 10% -> 25% fraction = 2.5%
    k_no_push = calculate_kelly(0.55, 100, fraction=0.25)
    assert round(k_no_push, 3) == 0.025
    
    # 45% win, 15% push, 40% loss at +100 odds (b=1) -> (1*0.45 - 0.40)/1 = 0.05 -> 25% fraction = 1.25%
    k_with_push = calculate_kelly(0.45, 100, fraction=0.25, prob_push=0.15)
    assert round(k_with_push, 4) == 0.0125

    # Negative edge returns 0.0
    k_neg = calculate_kelly(0.40, -110, fraction=0.25)
    assert k_neg == 0.0
