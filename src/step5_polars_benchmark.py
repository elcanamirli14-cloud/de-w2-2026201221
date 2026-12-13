import time
import pandas as pd
import polars as pl
from step2_clean import clean_customers, clean_orders, CUST_FILE, ORD_FILE

CITY_MAP = {
    "bakı": "Bakı", "baki": "Bakı", "baku": "Bakı",
    "gəncə": "Gəncə", "gence": "Gəncə", "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt", "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran", "lankaran": "Lənkəran",
}

def run_pandas_pipeline():
    cust = clean_customers()
    orders = clean_orders()
    merged = orders.merge(cust, on="customer_id", how="inner", validate="many_to_one")
    completed = merged.loc[merged["status"] == "completed"].copy()
    completed["month"] = completed["order_date"].dt.month
    pivot = completed.pivot_table(
        index="city", columns="month", values="amount", aggfunc="sum", fill_value=0.0
    ).round(2)
    return pivot

def build_polars_lazy():
    cust_lf = (
        pl.scan_ndjson(CUST_FILE)
        .unique(subset=["customer_id"], keep="first", maintain_order=True)
        .with_columns(
            pl.col("city")
            .str.strip_chars()
            .str.to_lowercase()
            .replace(CITY_MAP)
            .alias("city")
        )
        .select(["customer_id", "city"])
    )

    ord_lf = (
        pl.scan_csv(ORD_FILE, schema_overrides={"amount": pl.Utf8})
        .unique(subset=["order_id"], keep="first", maintain_order=True)
        .with_columns(
            pl.col("status").str.strip_chars().str.to_lowercase().alias("status")
        )
        .filter(pl.col("amount") != "N/A")
        .with_columns(
            pl.col("amount").cast(pl.Float64),
            pl.col("order_date").str.to_date("%d.%m.%Y"),
        )
        .filter(
            (pl.col("amount") > 0)
            & (pl.col("amount") <= 1000)
            & (pl.col("order_date") <= pl.date(2026, 12, 31))
            & (pl.col("status") == "completed")
        )
        .with_columns(pl.col("order_date").dt.month().alias("month"))
        .select(["customer_id", "month", "amount"])
    )

    return (
        ord_lf.join(cust_lf, on="customer_id", how="inner")
        .group_by(["city", "month"])
        .agg(pl.col("amount").sum().round(2).alias("revenue"))
    )

def run_polars_pipeline():
    return build_polars_lazy().collect()

def avg_time(func, runs=3):
    times = []
    res = None
    for _ in range(runs):
        t0 = time.perf_counter()
        res = func()
        times.append(time.perf_counter() - t0)
    return res, sum(times) / len(times), times

def main():
    pd_res, pd_avg, pd_times = avg_time(run_pandas_pipeline, runs=3)
    pl_res, pl_avg, pl_times = avg_time(run_polars_pipeline, runs=3)

    # Nəticələrin eyniliyini yoxla
    pl_dict = {(r["city"], int(r["month"])): float(r["revenue"]) for r in pl_res.iter_rows(named=True)}
    max_diff = 0.0
    for city in pd_res.index:
        for month in pd_res.columns:
            diff = abs(float(pd_res.loc[city, month]) - pl_dict[(city, int(month))])
            if diff > max_diff:
                max_diff = diff

    print("=== TAPŞIRIQ 5: PANDAS vs POLARS LAZY API (3 ölçmənin ortası) ===")
    print(f"Pandas  -> orta: {pd_avg:.4f} s (ölçmələr: {[round(t, 4) for t in pd_times]})")
    print(f"Polars  -> orta: {pl_avg:.4f} s (ölçmələr: {[round(t, 4) for t in pl_times]})")
    print(f"Sürət fərqi: Polars {pd_avg / pl_avg:.2f}x daha sürətlidir")
    print(f"Maksimum fərq (Pandas vs Polars): {max_diff:.6f} -> Nəticələr eynidir: {'Bəli' if max_diff < 0.01 else 'Xeyr'}")

    print("\n=== POLARS OPTIMIZED QUERY PLAN (lf.explain(optimized=True)) ===")
    print(build_polars_lazy().explain(optimized=True))

if __name__ == "__main__":
    main()
