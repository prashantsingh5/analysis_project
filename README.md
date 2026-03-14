# Trader Performance vs Market Sentiment Analysis

This project analyzes how trader performance on Hyperliquid changes across Bitcoin Fear & Greed sentiment regimes.

## Objective

Explore the relationship between market sentiment and trading outcomes, uncover patterns, and derive insights that can support smarter trading strategy decisions.

## Datasets

1. `historical_data.csv`
- Hyperliquid historical trader executions
- Includes columns such as account, symbol/coin, execution price, size, side, timestamp, closed PnL, fee, leverage-related context

2. `fear_greed_index.csv`
- Daily Bitcoin Fear & Greed index
- Includes `date`, `value`, `classification`

Data source links (as provided in assignment):
- Historical data: https://drive.google.com/file/d/1IAfLZwu6rJzyWKgBToqwSmmVYU6VbjVs/view?usp=sharing
- Fear & Greed index: https://drive.google.com/file/d/1PgQC0tO8XN-wqkNyghWc_-mnrYv_nhSf/view?usp=sharing

## Project Structure

- `analyze_trader_sentiment.py`: End-to-end analysis pipeline
- `outputs/assignment_report.md`: Final written analysis and insights
- `outputs/summary_metrics.json`: Headline metrics
- `outputs/*.csv`: Aggregated analysis tables
- `outputs/*.png`: Visualizations

## Methodology

1. Load and validate both datasets.
2. Parse trade timestamps and derive `trade_date`.
3. Merge trades with same-day sentiment class/value.
4. Compute core metrics:
- Total and average closed PnL
- Win rate
- Side behavior by sentiment
- Account-level and coin-level sentiment performance
5. Run statistical tests:
- Kruskal-Wallis test across sentiment classes
- Spearman correlation between sentiment value and closed PnL
6. Export tables, charts, and a report.

## How To Run

### 1) Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 2) Place the datasets in the project root

- `historical_data.csv`
- `fear_greed_index.csv`

### 3) Run analysis

```bash
python analyze_trader_sentiment.py
```

### 4) Check outputs

Open the `outputs/` folder for report, charts, and CSV summaries.

## Key Results (Current Run)

- Trades analyzed: **211,224**
- Trades matched with sentiment: **184,263** (**87.24%**)
- Overall closed PnL: **10,296,958.94**
- Overall win rate: **41.13%**
- Statistical test result: sentiment regimes show **significant** differences in PnL distributions
  - Kruskal-Wallis p-value: **1.81e-83**

## Practical Insights

- Market sentiment is a useful regime signal for risk allocation.
- Position sizing should adapt by sentiment regime.
- Strategy routing can be improved by selecting accounts/symbols resilient across regimes.
- Lower-confidence regimes should use tighter risk controls.

## Notes

- `Unknown` sentiment indicates no same-day match in sentiment data.
- Outlier-heavy PnL is expected in leveraged trading; distribution chart is clipped for readability only.

## Author

Prashant Singh
