import re
import unicodedata
import pandas as pd

SID = "2026201221"
CUST_FILE = f"customers_{SID}.jsonl"
ORD_FILE = f"orders_{SID}.csv"

log_rows = []

def log_step(step_name, before_n, after_n, affected_n, reason):
    log_rows.append({
        "addım": step_name,
        "əvvəl_sətir": before_n,
        "sonra_sətir": after_n,
        "təsir_edən_sətir": affected_n,
        "səbəb": reason,
    })

def normalize_city(val):
    s = unicodedata.normalize("NFC", str(val)).strip().lower()
    mapping = {
        "bakı": "Bakı", "baki": "Bakı", "baku": "Bakı",
        "gəncə": "Gəncə", "gence": "Gəncə", "ganja": "Gəncə",
        "sumqayıt": "Sumqayıt", "sumgait": "Sumqayıt",
        "lənkəran": "Lənkəran", "lankaran": "Lənkəran",
    }
    return mapping.get(s, val)

def normalize_phone(val):
    digits = re.sub(r"\D", "", str(val))
    if digits.startswith("0") and len(digits) == 10:
        digits = "994" + digits[1:]
    elif len(digits) == 9:
        digits = "994" + digits
    return f"+{digits[:3]}-{digits[3:5]}-{digits[5:]}"

def clean_customers():
    df = pd.read_json(CUST_FILE, lines=True)

    before = len(df)
    dup_cnt = int(df.duplicated(subset=["customer_id"]).sum())
    df = df.drop_duplicates(subset=["customer_id"], keep="first").copy()
    log_step("customers_drop_duplicates", before, len(df), dup_cnt,
             "Unikallıq: təkrarlanan customer_id-lər birləşdirmədə gəliri 2 qat artırmamaq üçün silindi")

    before = len(df)
    old_city = df["city"].copy()
    df["city"] = df["city"].apply(normalize_city)
    log_step("customers_standardize_city", before, len(df), int((old_city != df["city"]).sum()),
             "Ardıcıllıq: 11 fərqli şəhər yazılışı 4 standart ada gətirildi")

    before = len(df)
    old_phone = df["phone"].copy()
    df["phone"] = df["phone"].apply(normalize_phone)
    log_step("customers_standardize_phone", before, len(df), int((old_phone != df["phone"]).sum()),
             "Düzgünlük: müxtəlif telefon formatları +994-XX-XXXXXXX formatına salındı")

    before = len(df)
    missing_email = int(df["email"].isna().sum())
    df["email"] = df["email"].fillna("unknown@missing.local")
    log_step("customers_fill_missing_email", before, len(df), missing_email,
             "Tamlıq: boş email-li müştərilər silinmədi, placeholder yazıldı")

    return df

def clean_orders():
    df = pd.read_csv(ORD_FILE, keep_default_na=False)

    # 1. Unikallıq: dublikat order_id
    before = len(df)
    dup_cnt = int(df.duplicated(subset=["order_id"]).sum())
    df = df.drop_duplicates(subset=["order_id"], keep="first").copy()
    log_step("orders_drop_duplicates", before, len(df), dup_cnt,
             "Unikallıq: təkrarlanan order_id sətirləri silindi")

    # 2. Ardıcıllıq: status standartlaşdırma
    before = len(df)
    old_status = df["status"].copy()
    df["status"] = df["status"].str.strip().str.lower()
    log_step("orders_standardize_status", before, len(df), int((old_status != df["status"]).sum()),
             "Ardıcıllıq: 'Completed' dəyərləri 'completed' kimi standartlaşdırıldı")

    # 3. Tamlıq: 'N/A' məbləğlər
    before = len(df)
    na_mask = df["amount"] == "N/A"
    df = df.loc[~na_mask].copy()
    df["amount"] = df["amount"].astype(float)
    log_step("orders_drop_na_amount", before, len(df), int(na_mask.sum()),
             "Tamlıq: məbləği 'N/A' olan sifarişlər silindi")

    # 4. Düzgünlük: mənfi və ya sıfır məbləğlər
    before = len(df)
    neg_mask = df["amount"] <= 0
    df = df.loc[~neg_mask].copy()
    log_step("orders_drop_negative_amount", before, len(df), int(neg_mask.sum()),
             "Düzgünlük: mənfi məbləğli (<=0) xətalı sifarişlər silindi")

    # 5. Vaxtında olma: tarix formatı və gələcək (2027) tarixlər
    before = len(df)
    df["order_date"] = pd.to_datetime(df["order_date"], format="%d.%m.%Y")
    future_mask = df["order_date"] > pd.Timestamp("2026-12-31")
    df = df.loc[~future_mask].copy()
    log_step("orders_drop_future_dates", before, len(df), int(future_mask.sum()),
             "Vaxtında olma: 2027-ci ilə aid qeyri-real gələcək tarixli sifarişlər silindi")

    # 6. Dəqiqlik: ekstremal outlier-lər (amount > 1000)
    before = len(df)
    out_mask = df["amount"] > 1000
    df = df.loc[~out_mask].copy()
    log_step("orders_drop_extreme_outliers", before, len(df), int(out_mask.sum()),
             "Dəqiqlik: 500x xətalı ekstremal outlier-lər (amount > 1000) gəliri təhrif etməmək üçün silindi")

    return df

if __name__ == "__main__":
    log_rows.clear()
    cust_clean = clean_customers()
    ord_clean = clean_orders()

    log_df = pd.DataFrame(log_rows)
    log_df.to_csv("cleaning_log.csv", index=False, encoding="utf-8")

    print("=== CLEANING LOG (cleaning_log.csv) ===")
    print(log_df[["addım", "əvvəl_sətir", "sonra_sətir", "təsir_edən_sətir"]].to_string(index=False))
    print(f"\nYekun customers: {len(cust_clean):,} | Yekun orders: {len(ord_clean):,}")
    print(f"Təmiz amount -> min: {ord_clean['amount'].min():.2f}, median: {ord_clean['amount'].median():.2f}, max: {ord_clean['amount'].max():.2f}")
