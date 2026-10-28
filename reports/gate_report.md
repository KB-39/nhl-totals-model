# GATE TO LIVE: CLOSING LINE VALUE (CLV) REPORT (AUDITED V7)
- **Gate Status**: NOT_ESTABLISHED (Active version v1.8.0_ShrunkMarket sample: 0 < 30)
- **Active Model Version**: `v1.8.0_ShrunkMarket`
- **Active Version Same-Line Observations**: 0
- **Active Version Mean CLV [95% CI]**: n/a
- **Pooled Legacy+Active Observations (context only, not gated)**: 36
- **Pooled Mean CLV [95% CI]**: -0.01% [-0.28%, 0.31%]

## Rejections
- Ticket price not found in feed (book unknown): 0
- Ticket only quoted at books outside DK/FD: 34
- No closing snapshot or older than 120.0m: 7
- Missing start time: 0
- Closing line differed from ticket line: 0 (favorable 0, unfavorable 0)

## Market Line Movement Diagnostic
- **Average Same-Book Line Movement (Closing - Ticket)**: 0.0 goals

*Gate Rule: Requires >= 30 same-line observations of v1.8.0_ShrunkMarket with 95% CI lower bound > 0.0% to authorize LIVE mode.*