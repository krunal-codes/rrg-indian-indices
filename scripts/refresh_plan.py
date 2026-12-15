"""Refresh order: independent market feeds/calculations, then explicitly paced sources.

Market providers can still throttle. Never treat phase one as unlimited permission.
The stock refresh precedes breadth, which reads those observed stock caches.
"""
MARKET_STEPS=(
 ('india','India RRG'),('world','World RRG'),('riskRegime','Risk Regime'),
 ('stage2','Stage 2 & Saved Stocks'),('terminal','Macro, Breadth & Phase'),
 ('athBreakouts','ATH Breakout'),
)
MARKET_PHASE='market'
PACED_PHASE='paced'
