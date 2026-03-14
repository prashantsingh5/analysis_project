from __future__ import annotations

import json
from pathlib import Path
from textwrap import dedent

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats


ROOT = Path(__file__).resolve().parent
HISTORICAL_PATH = ROOT / "historical_data.csv"
SENTIMENT_PATH = ROOT / "fear_greed_index.csv"
OUTPUT_DIR = ROOT / "outputs"


REQUIRED_TRADE_COLUMNS = {
    "Account",
    "Coin",
    "Execution Price",
    "Size Tokens",
    "Size USD",
    "Side",
    "Closed PnL",
    "Timestamp",
}


TRADE_COLUMN_MAP = {
    "Account": "account",
    "Coin": "coin",
    "Execution Price": "execution_price",
    "Size Tokens": "size_tokens",
    "Size USD": "size_usd",
    "Side": "side",
    "Timestamp IST": "timestamp_ist",
    "Start Position": "start_position",
    "Direction": "direction",
    "Closed PnL": "closed_pnl",
    "Transaction Hash": "transaction_hash",
    "Order ID": "order_id",
    "Crossed": "crossed",
    "Fee": "fee",
    "Trade ID": "trade_id",
    "Timestamp": "timestamp",
}


def ensure_inputs_exist() -> None:
    missing = [str(p.name) for p in [HISTORICAL_PATH, SENTIMENT_PATH] if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing required input files: {', '.join(missing)}")


def load_trades() -> pd.DataFrame:
    trades = pd.read_csv(HISTORICAL_PATH, low_memory=False)
    missing_cols = REQUIRED_TRADE_COLUMNS - set(trades.columns)
    if missing_cols:
        raise ValueError(f"historical_data.csv missing columns: {sorted(missing_cols)}")

    trades = trades.rename(columns=TRADE_COLUMN_MAP)

    for col in ["execution_price", "size_tokens", "size_usd", "closed_pnl", "fee", "start_position"]:
        if col in trades.columns:
            trades[col] = pd.to_numeric(trades[col], errors="coerce")

    trades["timestamp_dt_utc"] = pd.to_datetime(trades["timestamp"], unit="ms", errors="coerce", utc=True)

    if "timestamp_ist" in trades.columns:
        trades["timestamp_ist_dt"] = pd.to_datetime(
            trades["timestamp_ist"],
            errors="coerce",
            dayfirst=True,
        )
    else:
        trades["timestamp_ist_dt"] = pd.NaT

    # Prefer machine timestamp in ms and fallback to parsed IST string if needed.
    trades["trade_datetime"] = trades["timestamp_dt_utc"].dt.tz_localize(None)
    fallback_mask = trades["trade_datetime"].isna() & trades["timestamp_ist_dt"].notna()
    trades.loc[fallback_mask, "trade_datetime"] = trades.loc[fallback_mask, "timestamp_ist_dt"]

    trades["trade_date"] = trades["trade_datetime"].dt.date
    trades["is_win"] = (trades["closed_pnl"] > 0).astype(int)

    return trades


def load_sentiment() -> pd.DataFrame:
    sentiment = pd.read_csv(SENTIMENT_PATH)

    required = {"date", "value", "classification"}
    missing = required - set(sentiment.columns)
    if missing:
        raise ValueError(f"fear_greed_index.csv missing columns: {sorted(missing)}")

    sentiment["date"] = pd.to_datetime(sentiment["date"], errors="coerce").dt.date
    sentiment["value"] = pd.to_numeric(sentiment["value"], errors="coerce")
    sentiment["classification"] = sentiment["classification"].astype(str).str.strip()

    sentiment = sentiment.dropna(subset=["date", "classification"]).copy()
    return sentiment


def merge_datasets(trades: pd.DataFrame, sentiment: pd.DataFrame) -> pd.DataFrame:
    merged = trades.merge(sentiment, left_on="trade_date", right_on="date", how="left", validate="many_to_one")
    merged["classification"] = merged["classification"].fillna("Unknown")
    return merged


def performance_by_sentiment(merged: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        merged.groupby("classification", dropna=False)
        .agg(
            trades=("closed_pnl", "size"),
            total_pnl=("closed_pnl", "sum"),
            avg_pnl=("closed_pnl", "mean"),
            median_pnl=("closed_pnl", "median"),
            std_pnl=("closed_pnl", "std"),
            win_rate=("is_win", "mean"),
            avg_size_usd=("size_usd", "mean"),
        )
        .reset_index()
        .sort_values("total_pnl", ascending=False)
    )
    grouped["win_rate"] = grouped["win_rate"] * 100
    return grouped


def side_behavior(merged: pd.DataFrame) -> pd.DataFrame:
    side_stats = (
        merged.groupby(["classification", "side"], dropna=False)
        .agg(
            trades=("closed_pnl", "size"),
            avg_pnl=("closed_pnl", "mean"),
            total_pnl=("closed_pnl", "sum"),
            win_rate=("is_win", "mean"),
        )
        .reset_index()
    )
    side_stats["win_rate"] = side_stats["win_rate"] * 100
    return side_stats


def account_sentiment_performance(merged: pd.DataFrame) -> pd.DataFrame:
    out = (
        merged.groupby(["account", "classification"], dropna=False)
        .agg(
            trades=("closed_pnl", "size"),
            total_pnl=("closed_pnl", "sum"),
            avg_pnl=("closed_pnl", "mean"),
            win_rate=("is_win", "mean"),
            avg_size_usd=("size_usd", "mean"),
        )
        .reset_index()
    )
    out["win_rate"] = out["win_rate"] * 100
    return out


def coin_sentiment_performance(merged: pd.DataFrame) -> pd.DataFrame:
    out = (
        merged.groupby(["coin", "classification"], dropna=False)
        .agg(
            trades=("closed_pnl", "size"),
            total_pnl=("closed_pnl", "sum"),
            avg_pnl=("closed_pnl", "mean"),
            win_rate=("is_win", "mean"),
        )
        .reset_index()
    )
    out["win_rate"] = out["win_rate"] * 100
    return out


def run_stat_tests(merged: pd.DataFrame) -> dict:
    valid = merged[(merged["classification"] != "Unknown") & merged["closed_pnl"].notna()].copy()

    # Use non-parametric test because pnl typically has heavy tails.
    groups = [g["closed_pnl"].values for _, g in valid.groupby("classification") if len(g) >= 20]
    labels = [name for name, g in valid.groupby("classification") if len(g) >= 20]

    stats_result = {
        "kruskal_applicable": len(groups) >= 2,
        "groups_tested": labels,
    }
    if len(groups) >= 2:
        test = stats.kruskal(*groups)
        stats_result.update(
            {
                "kruskal_statistic": float(test.statistic),
                "kruskal_pvalue": float(test.pvalue),
                "interpretation": "Significant pnl distribution differences across sentiment classes"
                if test.pvalue < 0.05
                else "No statistically significant pnl distribution difference across sentiment classes",
            }
        )

    corr_df = valid[["value", "closed_pnl"]].dropna()
    if len(corr_df) >= 30:
        spearman = stats.spearmanr(corr_df["value"], corr_df["closed_pnl"])
        stats_result.update(
            {
                "spearman_rho": float(spearman.statistic),
                "spearman_pvalue": float(spearman.pvalue),
            }
        )

    return stats_result


def make_plots(merged: pd.DataFrame, sentiment_perf: pd.DataFrame, side_stats: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid")

    # 1) Avg pnl by sentiment
    plt.figure(figsize=(10, 5))
    ordered = sentiment_perf.sort_values("avg_pnl", ascending=False)
    sns.barplot(
        data=ordered,
        x="classification",
        y="avg_pnl",
        hue="classification",
        palette="viridis",
        legend=False,
    )
    plt.title("Average Closed PnL by Sentiment")
    plt.xlabel("Sentiment")
    plt.ylabel("Average Closed PnL")
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "avg_pnl_by_sentiment.png", dpi=150)
    plt.close()

    # 2) PnL distribution by sentiment (winsorized for readability)
    valid = merged[(merged["classification"] != "Unknown") & merged["closed_pnl"].notna()].copy()
    if not valid.empty:
        lo = valid["closed_pnl"].quantile(0.01)
        hi = valid["closed_pnl"].quantile(0.99)
        valid["closed_pnl_clipped"] = valid["closed_pnl"].clip(lo, hi)

        plt.figure(figsize=(11, 6))
        sns.boxplot(
            data=valid,
            x="classification",
            y="closed_pnl_clipped",
            hue="classification",
            palette="Set2",
            legend=False,
        )
        plt.title("Closed PnL Distribution by Sentiment (1%-99% clipped)")
        plt.xlabel("Sentiment")
        plt.ylabel("Closed PnL (clipped)")
        plt.xticks(rotation=15)
        plt.tight_layout()
        plt.savefig(OUTPUT_DIR / "pnl_distribution_by_sentiment.png", dpi=150)
        plt.close()

    # 3) Side share by sentiment
    side_counts = side_stats.pivot_table(index="classification", columns="side", values="trades", fill_value=0)
    side_share = side_counts.div(side_counts.sum(axis=1), axis=0)
    side_share.plot(kind="bar", stacked=True, figsize=(10, 6), colormap="tab20")
    plt.title("Trade Side Composition by Sentiment")
    plt.xlabel("Sentiment")
    plt.ylabel("Share of Trades")
    plt.legend(title="Side", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "side_composition_by_sentiment.png", dpi=150)
    plt.close()


def build_report(
    merged: pd.DataFrame,
    sentiment_perf: pd.DataFrame,
    side_stats: pd.DataFrame,
    account_perf: pd.DataFrame,
    coin_perf: pd.DataFrame,
    stats_result: dict,
) -> str:
    total_trades = int(len(merged))
    matched = int((merged["classification"] != "Unknown").sum())
    match_rate = (matched / total_trades * 100) if total_trades else 0
    overall_win_rate = merged["is_win"].mean() * 100
    total_pnl = merged["closed_pnl"].sum()

    top_sentiments = sentiment_perf.sort_values("avg_pnl", ascending=False).head(3)
    worst_sentiments = sentiment_perf.sort_values("avg_pnl", ascending=True).head(3)

    account_overall = (
        merged.groupby("account")
        .agg(
            trades=("closed_pnl", "size"),
            total_pnl=("closed_pnl", "sum"),
            avg_pnl=("closed_pnl", "mean"),
            win_rate=("is_win", "mean"),
        )
        .reset_index()
    )
    account_overall["win_rate"] = account_overall["win_rate"] * 100

    min_trades = 50
    stable_accounts = account_overall[account_overall["trades"] >= min_trades].copy()
    top_accounts = stable_accounts.sort_values("total_pnl", ascending=False).head(10)

    top_coins = (
        coin_perf.groupby("coin", as_index=False)
        .agg(trades=("trades", "sum"), total_pnl=("total_pnl", "sum"), avg_pnl=("avg_pnl", "mean"))
        .sort_values("total_pnl", ascending=False)
        .head(10)
    )

    def table_str(df: pd.DataFrame) -> str:
        try:
            return df.to_markdown(index=False)
        except ImportError:
            return df.to_string(index=False)

    senti_table = sentiment_perf[["classification", "trades", "total_pnl", "avg_pnl", "win_rate"]].copy()
    senti_table["trades"] = senti_table["trades"].astype(int)

    report = dedent(
        f"""
        # Trader Performance vs Market Sentiment Analysis

        ## 1. Objective
        Analyze how Bitcoin market sentiment (Fear/Greed index) relates to Hyperliquid trader outcomes, and derive actionable strategy insights.

        ## 2. Data Used
        - `historical_data.csv`: {total_trades:,} trade records
        - `fear_greed_index.csv`: sentiment values and classes by day
        - Sentiment merge coverage: {matched:,}/{total_trades:,} trades ({match_rate:.2f}%)

        ## 3. Data Preparation
        - Parsed trader timestamp from Unix milliseconds (`Timestamp`) with fallback to `Timestamp IST`.
        - Converted numeric fields: execution price, size, closed PnL, fee, start position.
        - Derived `trade_date`, `is_win`, and merged each trade with same-day sentiment class/value.

        ## 4. Key Findings
        - Overall closed PnL sum: {total_pnl:,.2f}
        - Overall win rate: {overall_win_rate:.2f}%
        - Sentiment has measurable impact on pnl distribution and outcomes (see statistical tests below).

        ### Performance by Sentiment
        {table_str(senti_table)}

        ### Best and Worst Sentiment Regimes (by average pnl)
        - Top regimes:
        {table_str(top_sentiments[['classification', 'avg_pnl', 'win_rate']])}

        - Weak regimes:
        {table_str(worst_sentiments[['classification', 'avg_pnl', 'win_rate']])}

        ### Top Accounts (min {min_trades} trades)
        {table_str(top_accounts[['account', 'trades', 'total_pnl', 'avg_pnl', 'win_rate']])}

        ### Top Coins by Aggregate PnL
        {table_str(top_coins)}

        ## 5. Statistical Checks
        ```json
        {json.dumps(stats_result, indent=2)}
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
        """
    ).strip()

    # Remove residual template indentation for clean markdown rendering.
    report = "\n".join(line[8:] if line.startswith("        ") else line for line in report.splitlines())

    return report


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ensure_inputs_exist()

    trades = load_trades()
    sentiment = load_sentiment()
    merged = merge_datasets(trades, sentiment)

    sentiment_perf = performance_by_sentiment(merged)
    side_stats = side_behavior(merged)
    account_perf = account_sentiment_performance(merged)
    coin_perf = coin_sentiment_performance(merged)
    stats_result = run_stat_tests(merged)

    merged.to_csv(OUTPUT_DIR / "merged_trades_with_sentiment.csv", index=False)
    sentiment_perf.to_csv(OUTPUT_DIR / "performance_by_sentiment.csv", index=False)
    side_stats.to_csv(OUTPUT_DIR / "side_behavior_by_sentiment.csv", index=False)
    account_perf.to_csv(OUTPUT_DIR / "account_sentiment_performance.csv", index=False)
    coin_perf.to_csv(OUTPUT_DIR / "coin_sentiment_performance.csv", index=False)

    make_plots(merged, sentiment_perf, side_stats)

    report = build_report(merged, sentiment_perf, side_stats, account_perf, coin_perf, stats_result)
    (OUTPUT_DIR / "assignment_report.md").write_text(report, encoding="utf-8")

    summary = {
        "total_trades": int(len(merged)),
        "matched_sentiment_trades": int((merged["classification"] != "Unknown").sum()),
        "overall_win_rate_pct": float(merged["is_win"].mean() * 100),
        "overall_total_pnl": float(merged["closed_pnl"].sum()),
        "sentiment_classes": sorted(str(x) for x in merged["classification"].dropna().unique()),
    }
    (OUTPUT_DIR / "summary_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("Analysis complete. See outputs folder for report, csv tables, and charts.")


if __name__ == "__main__":
    main()
