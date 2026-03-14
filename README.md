# Trader Performance vs Market Sentiment Analysis

This repository contains an end-to-end assignment project analyzing how Hyperliquid trader performance changes across Bitcoin Fear & Greed sentiment regimes.

## Objective

Identify the relationship between market sentiment and trading outcomes, then translate findings into practical strategy recommendations.

## Dataset Sources

- Historical trader data: https://drive.google.com/file/d/1IAfLZwu6rJzyWKgBToqwSmmVYU6VbjVs/view?usp=sharing
- Fear & Greed index: https://drive.google.com/file/d/1PgQC0tO8XN-wqkNyghWc_-mnrYv_nhSf/view?usp=sharing

## Repository Contents

Root files:
- `analyze_trader_sentiment.py` - End-to-end analysis pipeline
- `requirements.txt` - Python dependencies
- `historical_data.csv` - Input dataset (trader history)
- `fear_greed_index.csv` - Input dataset (sentiment)

Output files in `outputs/`:
- `assignment_report.md`
- `summary_metrics.json`
- `performance_by_sentiment.csv`
- `side_behavior_by_sentiment.csv`
- `account_sentiment_performance.csv`
- `coin_sentiment_performance.csv`
- `merged_trades_with_sentiment.csv`
- `avg_pnl_by_sentiment.png`
- `pnl_distribution_by_sentiment.png`
- `side_composition_by_sentiment.png`

If any large file is removed in future revisions, this section should be updated to keep the README fully consistent.

## Methodology

1. Load and validate both datasets.
2. Parse trade timestamps and derive `trade_date`.
3. Merge each trade with same-day sentiment (`classification`, `value`).
4. Compute metrics by sentiment, side, account, and coin.
5. Run statistical tests:
- Kruskal-Wallis test for PnL distribution differences across sentiment classes.
- Spearman correlation between sentiment value and closed PnL.
6. Export report, tables, and visualizations.

## How To Run

1. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

2. Ensure both input files are in project root:
- `historical_data.csv`
- `fear_greed_index.csv`

3. Run the pipeline:

```bash
python analyze_trader_sentiment.py
```

4. Review outputs in `outputs/`.

## Key Results (Current Run)

- Trades analyzed: **211,224**
- Sentiment-matched trades: **184,263** (**87.24%**)
- Overall closed PnL: **10,296,958.94**
- Overall win rate: **41.13%**
- Sentiment effect is statistically significant (Kruskal-Wallis p-value: **1.81e-83**)

## Business Insights

- Sentiment regime is a useful overlay for risk management.
- Position sizing can be adjusted by regime strength.
- Account and coin selection can be optimized for regime robustness.
- Lower-confidence regimes should enforce tighter risk controls.

## Notes

- `Unknown` sentiment means no same-day sentiment match was found.
- PnL is outlier-heavy in leveraged trading; distribution plotting is clipped for readability.

## Author

Prashant Singh
