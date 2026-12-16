# EasyQuant

**Quant is easy.** An ML trading research lab that runs entirely in the browser.

**Live site:** https://nathan-tran2.github.io/easyquant/

## What it does

- **Walk-forward backtests.** Twelve models are retrained each quarter on past data only, then trade the next quarter they've never seen, after trading costs:
  - Momentum rule (no-ML baseline)
  - Logistic regression, linear SVM, naive Bayes, decision tree, random forest, AdaBoost, k-NN, MLP
  - Linear, Ridge and Lasso regression
- **Master model.** A stacked meta-learner learns how much to trust each base model from their past out-of-sample predictions only.
- **Scoreboard.** Shows whether each model beats buy-and-hold, and by how many points a year.
- **Risk check.** Places a stock in a risk/reward quadrant and checks a trade with 2,000 simulated price paths. You get the reward-to-risk ratio, the odds of hitting the target first, expected value, position size and a half-Kelly bet size.
- **Market regimes.** k-means or DBSCAN clustering on volatility and return.
- **News overlay.** An adaptive "sell some, not all" rule, tested on real historical news events.
- **Index funds vs active funds.** A fee calculator on S&P 500 data since 1871.

## Honest results

On SPY from 2005 to 2019, none of the 14 strategies beat simply holding after costs. The stacked master came closest. The tools are easy; beating the market isn't.

## Not included in this hosted copy

These features need Claude and only work in the claude.ai version:
- AI analyst
- News watch mode
- Trend scout
- Paper-trading autopilot

## Data

Bundled data comes from open-source test datasets:
- PyPortfolioOpt: daily prices for SPY and 20 stocks
- backtrader, backtesting.py and ffn: ORCL, NVDA, YHOO, GOOG, MSFT, C
- datasets/finance-vix: VIX
- datasets/s-and-p-500 (Shiller): monthly S&P 500 since 1871

Coverage ends between 2014 and 2019. You can upload your own CSV for any ticker.

For research and learning only. Not investment advice.
