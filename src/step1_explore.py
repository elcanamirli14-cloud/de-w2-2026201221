import pandas as pd

CUST_FILE = "customers_2026201221.jsonl"
ORD_FILE = "orders_2026201221.csv"

cust = pd.read_json(CUST_FILE, lines=True)
ord_df = pd.read_csv(ORD_FILE, keep_default_na=False)

print("=== 1. CUSTOMERS ===")
print("Shape:", cust.shape)
print(cust.info())
print("\nMissing (isna().sum()):\n", cust.isna().sum())
print("\nCity value_counts:\n", cust["city"].value_counts(dropna=False))
print("\nDuplicate customer_id:", cust["customer_id"].duplicated().sum())

print("\n=== 2. ORDERS ===")
print("Shape:", ord_df.shape)
print(ord_df.info())
print("\nMissing / 'N/A' in amount:", (ord_df["amount"] == "N/A").sum())
print("\nStatus value_counts:\n", ord_df["status"].value_counts(dropna=False))
print("\nDuplicate exact rows:", ord_df.duplicated().sum())
print("Duplicate order_id:", ord_df["order_id"].duplicated().sum())

print("\n=== 3. SAMPLE(15) & DESCRIBE (Məsləhətlər) ===")
print(ord_df.sample(15, random_state=1).to_string(index=False))
print("\nOrders describe(include='all'):\n", ord_df.describe(include="all"))
