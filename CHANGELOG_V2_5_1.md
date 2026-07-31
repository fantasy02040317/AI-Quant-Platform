# V2.5.1 Test Update

## Main changes

1. Graduated account drawdown control
   - Below 8%: normal position sizing.
   - 8%-12%: new position sizing reduced to 50%.
   - 12%-16%: only AI Score 95+ may enter, at 35% risk size.
   - 16% or more: new risk positions paused.
   - Existing positions continue to be evaluated at every level.

2. Exit Score
   - Combines slow/fast moving-average damage, RSI, heavy-volume weakness,
     five-day decline, current position loss and AI-score protection.
   - Avoids selling solely because a fixed stop level was touched.

3. High-score Recovery Watch
   - A non-core position at the stop threshold is not automatically liquidated
     when AI Score remains high and technical damage is not confirmed.
   - Deep losses of 20% or more remain emergency exits for non-core positions.

4. Earnings Reaction Mode
   - Existing holdings enter observation mode for two days after earnings unless
     exit damage is fully confirmed.
   - New entries are blocked during the same post-earnings observation window.

5. Partial risk reduction
   - New REDUCE action trims 33% or 50% rather than always selling 100%.

## Safety note

This is a paper-trading test release. It does not implement live brokerage,
short selling or automatic hedging. Keep live trading disconnected.
