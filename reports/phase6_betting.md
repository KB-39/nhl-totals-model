# Phase 6 Betting Engine Tests
## Pytest Results
```text
over, under = remove_vig_multiplicative(-150, +120)
>       assert round(over, 4) == 0.5692
E       assert 0.569 == 0.5692
E        +  where 0.569 = round(0.5689655172413793, 4)

tests/test_betting.py:24: AssertionError
=========================== short test summary info ============================
FAILED tests/test_betting.py::test_remove_vig - assert 0.569 == 0.5692
 +  where 0.569 = round(0.5689655172413793, 4)
========================= 1 failed, 4 passed in 0.03s ==========================

```
