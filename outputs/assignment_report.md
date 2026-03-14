# Trader Performance vs Market Sentiment Analysis

## 1. Objective
Analyze how Bitcoin market sentiment (Fear/Greed index) relates to Hyperliquid trader outcomes, and derive actionable strategy insights.

## 2. Data Used
- `historical_data.csv`: 211,224 trade records
- `fear_greed_index.csv`: sentiment values and classes by day
- Sentiment merge coverage: 184,263/211,224 trades (87.24%)

## 3. Data Preparation
- Parsed trader timestamp from Unix milliseconds (`Timestamp`) with fallback to `Timestamp IST`.
- Converted numeric fields: execution price, size, closed PnL, fee, start position.
- Derived `trade_date`, `is_win`, and merged each trade with same-day sentiment class/value.

## 4. Key Findings
- Overall closed PnL sum: 10,296,958.94
- Overall win rate: 41.13%
- Sentiment has measurable impact on pnl distribution and outcomes (see statistical tests below).

### Performance by Sentiment
classification  trades    total_pnl   avg_pnl  win_rate
  Fear  133871 6.699925e+06 50.047622 41.514592
 Greed   36289 3.189617e+06 87.894859 44.647138
 Extreme Greed    6962 1.769655e+05 25.418772 49.008905
       Neutral    7141 1.587424e+05 22.229713 31.718247
       Unknown   26961 7.170935e+04  2.659744 34.917102

### Best and Worst Sentiment Regimes (by average pnl)
- Top regimes:
classification   avg_pnl  win_rate
 Greed 87.894859 44.647138
  Fear 50.047622 41.514592
 Extreme Greed 25.418772 49.008905

- Weak regimes:
classification   avg_pnl  win_rate
       Unknown  2.659744 34.917102
       Neutral 22.229713 31.718247
 Extreme Greed 25.418772 49.008905

### Top Accounts (min 50 trades)
                                   account  trades    total_pnl    avg_pnl  win_rate
0xb1231a4a2dd02f2276fa3c5e2a2f3436e6bfed23   14733 2.143383e+06 145.481748 33.713432
0x083384f897ee0f19899168e3b1bec365f52a9012    3818 1.600230e+06 419.127768 35.961236
0xbaaaf6571ab7d571043ff1e313a9609a10637864   21192 9.401638e+05  44.364091 46.758211
0x513b8629fe877bb581bf244e326a047b249c4ff1   12236 8.404226e+05  68.684419 40.119320
0xbee1707d6b44d4d52bfe19e41f8a828645437aab   40184 8.360806e+05  20.806305 42.823014
0x4acb90e786d897ecffb614dc822eb231b4ffb9f4    4356 6.777471e+05 155.589314 48.622590
0x72743ae2822edd658c0c50608fd7c5c501b2afbd    1590 4.293556e+05 270.034947 34.591195
0x430f09841d65beb3f27765503d0f850b8bce7713    1237 4.165419e+05 336.735548 48.423605
0x72c6a4624e1dffa724e6d00d64ceae698af892a0    1430 4.030115e+05 281.826227 30.629371
0x75f7eeb85dc639d5e99c78f95393aa9a5f1170d4    9893 3.790954e+05  38.319560 81.087638

### Top Coins by Aggregate PnL
   coin  trades    total_pnl    avg_pnl
   @107   29992 2.783913e+06  68.521877
   HYPE   68005 1.948485e+06  17.794671
    SOL   10691 1.639556e+06  69.134006
    ETH   11158 1.319979e+06 -23.487586
    BTC   26064 8.680447e+05  31.548814
MELANIA    4428 3.903511e+05  80.932883
    ENA     990 2.173295e+05 176.016122
    SUI    1979 1.992688e+05  95.822854
    ZRO    1239 1.837778e+05 450.416854
   DOGE     826 1.475432e+05 158.426345

## 5. Statistical Checks
```json
{
  "kruskal_applicable": true,
  "groups_tested": [
    "Extreme Greed",
    "Fear",
    "Greed",
    "Neutral"
  ],
  "kruskal_statistic": 386.54799025444476,
  "kruskal_pvalue": 1.814810923882187e-83,
  "interpretation": "Significant pnl distribution differences across sentiment classes",
  "spearman_rho": 0.021315742771814236,
  "spearman_pvalue": 5.643777612887274e-20
}
```

## 6. Strategy Implications
- Use sentiment regime as a risk overlay: adapt position sizing when transitioning into historically weak regimes.
- Prioritize symbols and trader cohorts that stay profitable across multiple sentiment states.
- During lower-confidence regimes, tighten stop/risk limits and reduce average notional exposure.
- Track account-level regime specialization to route strategies by market condition.

## 7. Output Artifacts
- `outputs/merged_trades_with_sentiment.csv`
- `outputs/performance_by_sentiment.csv`
- `outputs/side_behavior_by_sentiment.csv`
- `outputs/account_sentiment_performance.csv`
- `outputs/coin_sentiment_performance.csv`
- `outputs/avg_pnl_by_sentiment.png`
- `outputs/pnl_distribution_by_sentiment.png`
- `outputs/side_composition_by_sentiment.png`

## 8. Notes
- `Unknown` sentiment means no same-day match in the sentiment file.
- PnL outliers are expected in leverage trading; boxplot is winsorized only for readability.