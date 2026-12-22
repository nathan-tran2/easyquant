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
- **Every market, now 79 stocks and funds through Dec 2026** (crash shield + volatility brake, the default):

- Beat buy-and-hold on return: 25 of 79 (median gap −0.4 pts/yr)
- Better Sharpe ratio: 54 of 79
- Smaller worst drop: 75 of 79 (median −45% vs −59% for holding)
- Statistically real wins: 0. Real losses: 7 (Tesla, Broadcom, Pfizer, Best Buy, XLC, and two cash-like funds by under 1 pt/yr)
- Average AUC: 0.50, a coin flip

It's a risk reducer, not a return booster. The original 25-stock run (to 2018) is in the git history.

**Volatility brake.** Each position is scaled by (the stock's normal volatility ÷ its current volatility), capped at 100%. "Normal" uses past data only. I picked it using only 2005–2011, then checked it on 2012 onward. In those held-out years it still cut the worst drop in 20 of 25 markets. With it on, the master had a better Sharpe ratio than buy-and-hold in 14 of 25 markets (up from 8), and a smaller worst drop in 21 (up from 15). Its median worst drop went from −64% to −53%, vs −65% for holding.

**Rechecked on 2015–2026 data:** the per-stock brake still cut the worst drop in 75 of 77 markets, but it cost about 0.9 points a year of return during the long bull run. It's a real trade-off, not a free lunch.

**Factor decay.** On hindsight-free fund lists (the 9 sector funds, and 8 asset classes), everything that helped from 1999 to 2014 faded from 2015 to 2026. Asset-class momentum went from +5.6 to −0.7 points a year vs an equal mix, and a momentum crash filter went from +2.9 to −1.6. Once a pattern is published and widely traded, it tends to stop paying.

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

## Data (updates itself)

A GitHub Action (`.github/workflows/update-data.yml` running `update_data.py`) runs every weekday after the U.S. close. It downloads split- and dividend-adjusted daily prices from Yahoo Finance (Stooq as backup) for about 80 stocks and funds, refreshes the monthly S&P 500 since 1871 (datasets/s-and-p-500), VIX and the Fama–French factors (Ken French data library), then commits `data.json`. GitHub Pages serves the new data automatically. Sears and Yahoo keep their older bundled history because they no longer trade.

Daily data starts in 1993, when SPY launched. Markets before then (decimal pricing, index funds, electronic trading) worked differently enough that I didn't mix them into the daily tests.

## Signal lab (Lab → Signal lab)

- **AI forecasting ledger.** Every weekday after the close, `signals.py` records each forecaster's probability that each of 22 tickers closes higher in 1, 5 and 20 trading days, in `ledger.json`. Git history proves when each forecast was made, and the site grades them (hit rate and Brier score vs a coin flip). Baseline forecasters run every day. Claude joins if an `ANTHROPIC_API_KEY` repository secret is added, and another model if `OPENAI_API_KEY` plus an `OPENAI_MODEL` variable are added. The claude.ai version also has an "Ask Claude with today's news" button that saves Claude's web-informed forecast to your account. AI forecasts can only be tested forward: a model trained on later data would leak the future into any backtest.
- **Attention (Wikipedia page views).** Weekly views for 50 companies since July 2015 (`attention.json`). Each month, the most-searched third (vs its own past year) vs the least-searched third, 2016–2026: −1.9 pts/yr, t = −0.38. No reliable signal. By the time a company is trending, the price has usually already moved.
- **Congress trades (`congress.py`, monthly workflow).** 5,352 Senate stock trades from periodic transaction reports, 2012–2020 (senate-stock-watcher-data), scored as calendar-time portfolios vs SPY so overlapping trades aren't double-counted (checked against random prices: |t| ≤ 1.3). Senators' own buys at 60 days: −1.8 pts/yr, t = −0.53. Copying them 45 days later: −0.5, t = −0.14. Big buys only: no consistent sign. Stocks they sold lagged by 5.7 pts/yr, t = 1.32. Nothing significant. Recent House/Senate filings come from LuxAlgo's open dataset with links to the official PDFs.

## Risk tools (what actually works)
- **Risk forecast** (Risk check): next-month volatility and the chance of a 10% drop for any market, from a pooled linear/logistic model on recent volatility, the VIX, trend and the last month's move. Fit on 2005-2014 and graded on 2015-2026: volatility R² 0.73 (just using today's volatility: 0.65; HAR, the textbook model: 0.70, about 11% less error, 90% CI 3-17%); 10%-drop AUC 0.75 pooled, 0.60 median within single markets (better than chance in 69 of 71). It's a risk gauge, not a timing signal: sizing positions by it did no better than the plain volatility brake.
- **Grow your money**: start amount, monthly add, years and mix; replays every start month (U.S. market since 1963 from Fama-French, SPY since 1993) and shows the worst, typical and best result, the drop you'd have sat through, and what an extra 1% fee costs. Optional: a goal (it shows the monthly add that would have reached it in a typical start month and in 9 of 10), and an after-inflation view using U.S. CPI from FRED.
- **Stress test**: any mix of tickers and weights (monthly rebalance) through 2008, 2011, Q4 2018, COVID and 2022: worst drop and months back to even, next to the S&P 500. One click loads your starter plan or practice account; for years before a fund existed, a similar older fund stands in (VXUS→EFA, SGOV→SHY, BND→AGG) and the page says so.
- **Portfolio X-ray**: last-12-month expected swing, average correlation, effective number of holdings, and each holding's share of money vs. share of risk.
- **The mistakes that cost beginners the most**: staying invested vs. missing the 5/10/20 best days vs. selling after a 10/20/30% drop and buying back only past the old high (SPY from 2000: $80,015 vs. $34,735 vs. $34,196).
- **Fair baseline**: the scoreboard compares the master to holding the same average exposure with the rest in T-bills. After 2015 that plain mix earned 0.7 pts/yr more; the timing only made the worst drop about 4 points smaller.
- **Frozen live test**: the rules were frozen on Dec 18, 2026. The scoreboard tracks results only on days after that, the one test nothing here could have been tuned on.
- **Minimum-variance mix** (Quant playbook): 8 asset classes, Ledoit-Wolf covariance, long-only, max 35% each. Better risk-adjusted return than equal weight in both periods, lower return.
- **Idea graveyard** (Signal lab): every idea tested, with its 2005-2014 and 2015-2026 results.
- Accessibility: WCAG 2 AA checks (axe-core) pass in every view at desktop and phone widths; visible keyboard focus everywhere.

## Cash, leverage and the boost that failed
- Money not in the market earns the T-bill rate (Fama-French RF). Borrowing above 100% pays T-bill + 1%/yr. Sharpe ratios are excess over T-bills. This added about 0.25 pts/yr to the master; it now beats holding in 26 of 79 markets (median -0.27 pts/yr).
- A volatility-managed boost (hold up to 1.25-2x in calm stretches) beat holding in 17 of 17 broad index funds in 2005-2014 and 0 of 20 in 2015-2026. Rejected.
- Tested offline on saved forecasts (`dump.py`, `rx.py` in the research folder): 20+ position rules and a model pooled across all 79 markets. None beat the current rule in both periods. The volatility brake alone matches the AI plus the brake.

## Quant playbook (Lab → Quant playbook)

Published strategies with fixed rules, run on ETFs through today: 60/40, Harry Browne's Permanent Portfolio, Mebane Faber's 10-month trend rule, Gary Antonacci's dual momentum, risk parity and sector momentum. Common window 2006–2026:

| Strategy | Per year | Sharpe | Worst drop |
|---|---|---|---|
| S&P 500 | 10.9% | 0.63 | −55% |
| 60/40 | 8.1% | 0.77 | −33% |
| Permanent Portfolio | 6.8% | 0.91 | −19% |
| 10-month trend | 6.4% | 0.81 | −14% |
| Dual momentum | 7.0% | 0.51 | −36% |
| Risk parity | 6.9% | **1.05** | −17% |
| Sector momentum | 10.7% | 0.64 | −45% |

None beat the S&P 500's return in this long bull market. Several cut the worst drop by two-thirds or more.

**The momentum reality check.** On hand-picked stocks, ranking by past-year return beats equal weight (+7.2 pts/yr through 2026, t 2.66). A Fama–French regression even shows +9.1%/yr of "alpha" (t 3.85). On the 9 sector funds, a list nobody chose with hindsight, the same rule earns −0.4 pts/yr (t −0.38). Most of the stock "edge" is knowing which companies would win.

For research and learning only. Not investment advice.

## Earnings data (optional, needs your own key)
`fmp_earnings.py` pulls EPS estimate vs. actual history from Financial Modeling Prep. Add your key as the repository secret `FMP_API_KEY`, then run the "Earnings history (FMP)" workflow by hand. It writes `fmp_earnings.json`; nothing on the site uses it until a test passes on both 2005–2014 and 2015–2026.
