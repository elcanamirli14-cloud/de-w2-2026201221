import pandas as pd
from step2_clean import clean_customers, clean_orders, CUST_FILE

def main():
    cust = clean_customers()
    orders = clean_orders()

    # 3. Birləşdirmə (validate + indicator)
    merged = orders.merge(
        cust,
        on="customer_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    orphan_cnt = int((merged["_merge"] == "left_only").sum())
    matched_cnt = int((merged["_merge"] == "both").sum())
    print("=== TAPŞIRIQ 3: BİRLƏŞDİRMƏ (validate='many_to_one', indicator=True) ===")
    print(f"Cəmi təmiz sifariş: {len(orders):,}")
    print(f"Müştərisi tapılan (both): {matched_cnt:,}")
    print(f"Müştərisi tapılmayan / yetim sifarişlər (left_only): {orphan_cnt:,}")

    # Müştərisi olmayan sifarişləri (xarici açar xətası) analitikadan çıxarırıq
    valid = merged.loc[merged["_merge"] == "both"].drop(columns=["_merge"]).copy()
    valid["month"] = valid["order_date"].dt.month

    # 4(a). Şəhər x Ay gəlir pivot cədvəli (yalnız tamamlanmış sifarişlər)
    completed = valid.loc[valid["status"] == "completed"].copy()
    pivot = completed.pivot_table(
        index="city",
        columns="month",
        values="amount",
        aggfunc="sum",
        fill_value=0.0,
    ).round(2)

    print("\n=== TAPŞIRIQ 4(a): ŞƏHƏR x AY GƏLİR PİVOT (yalnız completed) ===")
    print(pivot.to_string())

    # 4(b). Müştərinin 1-ci və 2-ci sifarişi arasındakı günlərin medianası
    sorted_v = valid.sort_values(["customer_id", "order_date", "order_id"]).copy()
    sorted_v["ord_rank"] = sorted_v.groupby("customer_id").cumcount()
    first_ord = sorted_v.loc[sorted_v["ord_rank"] == 0].set_index("customer_id")["order_date"]
    second_ord = sorted_v.loc[sorted_v["ord_rank"] == 1].set_index("customer_id")["order_date"]
    diff_days = (second_ord - first_ord).dropna().dt.days
    median_days = diff_days.median()
    print("\n=== TAPŞIRIQ 4(b): 1-Cİ VƏ 2-Cİ SİFARİŞ ARASI GÜNLƏRİN MEDİANASI ===")
    print(f"Ən azı 2 sifarişi olan müştəri sayı: {len(diff_days):,} | Mediana: {median_days:.1f} gün")

    # 4(c). Gəlirin ən çox olduğu ay və şəhər
    city_totals = pivot.sum(axis=1)
    month_totals = pivot.sum(axis=0)
    top_city = city_totals.idxmax()
    top_month = int(month_totals.idxmax())
    stacked = pivot.stack()
    top_cell_city, top_cell_month = stacked.idxmax()

    print("\n=== TAPŞIRIQ 4(c): ƏN ÇOX GƏLİR OLAN ŞƏHƏR VƏ AY ===")
    print(f"Ən çox gəlir olan şəhər: {top_city} ({city_totals[top_city]:,.2f})")
    print(f"Ən çox gəlir olan ay: {top_month}-ci ay ({month_totals[top_month]:,.2f})")
    print(f"Ən yüksək (Şəhər, Ay) hüceyrəsi: {top_cell_city}, {int(top_cell_month)}-ci ay ({stacked.max():,.2f})")

    # Maraqlı sual: dublikat müştəri sətirləri qalsaydı gəlir nə qədər şişərdi?
    raw_cust = pd.read_json(CUST_FILE, lines=True)
    bad_merge = orders.loc[orders["status"] == "completed"].merge(raw_cust, on="customer_id", how="inner")
    real_rev = completed["amount"].sum()
    inflated_rev = bad_merge["amount"].sum()
    print("\n=== MARAQLI SUAL: DUBLİKAT MÜŞTƏRİNİN GƏLİRƏ TƏSİRİ ===")
    print(f"Təmiz gəlir: {real_rev:,.2f} | Dublikatla şişmiş gəlir: {inflated_rev:,.2f} | Süni artım: +{inflated_rev - real_rev:,.2f}")

if __name__ == "__main__":
    main()
