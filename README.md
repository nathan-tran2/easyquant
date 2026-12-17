# Stock Overflow

**14 models vs. doing nothing.** An ML trading research lab that runs entirely in the browser.

**Live site:** https://nathan-tran2.github.io/easyquant/

## What it does

- **Walk-forward backtests.** Twelve models are retrained each quarter on past data only, then trade the next quarter they've never seen, after trading costs:
  - Momentum rule (no-ML baseline)
  - Logistic regression, linear SVM, naive Bayes, decision tree, random forest, AdaBoost, k-NN, MLP
  - Linear, Ridge and Lasso regression
- **Master model.** A stacked meta-learner learns how much to trust each base model from their past out-of-sample predictions only.
- **Scoreboard.** Shows whether each model beats buy-and-hold, by how many points a year, and whether the gap is statistically real (p-value).
- **Every market (25 stocks plus SPY, from 2005 or the earliest year with enough history):**

| "When unsure" setting | Master beat holding | Real wins | Real losses | Median gap |
|---|---|---|---|---|
| Sit in cash | 4 of 25 | 0 | 3 | −5.2 pts/yr |
| Stay invested | 6 of 25 | 0 | 3 | −1.5 pts/yr |
| Crash shield | 7 of 25 | 0 | 0 | −0.1 pts/yr (mean +0.2) |
| **Crash shield + volatility brake (default)** | **11 of 25** | 0 | **0** | −0.3 pts/yr (mean +0.5) |

Crash shield only sells when the master predicts a drop **and** the price is below its 200-day average. I tried three versions of the shield on these same markets and kept the best one, so treat its numbers as slightly optimistic.

**Volatility brake.** Each position is scaled by (the stock's normal volatility ÷ its current volatility), capped at 100%. "Normal" uses past data only. I picked it using only 2005–2011, then checked it on 2012 onward. In those held-out years it still cut the worst drop in 20 of 25 markets. With it on, the master had a better Sharpe ratio than buy-and-hold in 14 of 25 markets (up from 8), and a smaller worst drop in 21 (up from 15). Its median worst drop went from −64% to −53%, vs −65% for holding.

**What didn't help:** predicting 5 or 20 days ahead instead of 1. Median AUC stayed about 0.50.

**Rank, don't predict (Lab → Momentum).** Once a month, rank the ~24 stocks by their past-12-month return, skipping the latest month, and hold the top 8 in equal amounts. Results, 2005–2018 at 5 bps per trade:

| | Return a year | Sharpe | Worst drop |
|---|---|---|---|
| Momentum top 8 | 22.2% | 0.95 | −48% |
| Equal weight, same stocks | 12.7% | 0.64 | −60% |
| S&P 500 | 8.5% | 0.52 | −55% |

It beat equal weight in 12 of 14 years (t = 2.82). Split into a choosing half and a held-out half, it gained +11.9 pts/yr in 2005–2011 (t 2.35) and +6.7 pts/yr in 2012–2018 (t 1.56). It stays positive with 4 to 12 holdings and at 4× the trading cost. **Big caveat:** the stock list was picked in hindsight by library authors, and most of the stocks survived, which flatters any strategy that buys winners.

**Brake variants tried and rejected:** 60-day volatility, a VIX-based (market fear) brake, the lower of own and VIX, a square-root (gentler) brake, and a no-trade band. None beat the plain 20-day brake on the held-out years.

**The humbling part:** a one-line rule ("be out when the price is below its 200-day average") had a shallower worst drop than the master in 20 of 25 markets. The master had the better Sharpe ratio in 15 of 25. Every backtest now shows this rule as a baseline row.

**What the master is actually good at:** sitting out stocks that collapse, like Sears and Citigroup in 2008. Its average AUC is 0.50, a coin flip, so it isn't predicting daily moves.

The tools are easy. Beating the market isn't.

## Starter plan (practice account)

Answer three questions (when you need the money, how you'd react to a 20% drop, your goal) and it builds a starter portfolio the standard way:

- **Core:** low-cost index funds (VTI, VXUS, BND, SGOV), with the stock/bond split set by your profile (Conservative, Balanced or Growth).
- **Picks:** a few individual stocks on the side, capped at 5–12% total and 2.5–3% each, one per sector.
- **Scan:** Claude pulls current prices and fundamentals. Each stock is scored on quality, trend, stability, value, momentum and news, and labeled Steady, Opportunity, Watch or Wait.
- **Rebalance:** only trades a slice that has drifted past its band.
- **Adaptive:** shifts toward bonds and cash when the S&P 500 is below its 200-day average, or when the account falls past your comfort level.
- **Learns:** every scanned idea is graded against the S&P 500 after 7 and 30 days, bought or not. Factors that picked winners gain weight, with each weight capped between 4% and 45%.

## Not included in this hosted copy

These features need Claude and only work in the claude.ai version:
- AI analyst
- News watch mode
- Trend scout
- Paper-trading autopilot and starter plan

## Data

Bundled data comes from open-source test datasets:
- PyPortfolioOpt: daily prices for SPY and 20 stocks
- backtrader, backtesting.py and ffn: ORCL, NVDA, YHOO, GOOG, MSFT, C
- datasets/finance-vix: VIX
- datasets/s-and-p-500 (Shiller): monthly S&P 500 since 1871

Coverage ends between 2014 and 2019. You can upload your own CSV for any ticker.

For research and learning only. Not investment advice.
