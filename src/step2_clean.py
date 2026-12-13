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

    # 1. Unikallıq: tam dublikat sifarişləri sil
    before = len(df)
    dup_cnt = int(df.duplicated(subset=["order_id"]).sum())
    df = df.drop_duplicates(subset=["order_id"], keep="first").copy()
    log_step("orders_drop_duplicates", before, len(df), dup_cnt,
             "Unikallıq: təkrarlanan order_id sətirləri silindi")

    # 2. Ardıcıllıq: status sütununu kiçik hərflə standartlaşdır
    before = len(df)
    old_status = df["status"].copy()
    df["status"] = df["status"].str.strip().str.lower()
    log_step("orders_standardize_status", before, len(df), int((old_status != df["status"]).sum()),
             "Ardıcıllıq: 'Completed' dəyərləri 'completed' kimi standartlaşdırıldı")

    # 3. Tamlıq: 'N/A' məbləğli sətirləri sil və float tipinə çevir
    before = len(df)
    na_mask = df["amount"] == "N/A"
    na_cnt = int(na_mask.sum())
    df = df.loc[~na_mask].copy()
    df["amount"] = df["amount"].astype(float)
    log_step("orders_drop_na_amount", before, len(df), na_cnt,
             "Tamlıq: məbləği 'N/A' olan sifarişlər gəlir analizinə təsir etməmək üçün silindi")

    return df

if __name__ == "__main__":
    cust_clean = clean_customers()
    ord_clean = clean_orders()
    print("Orders (hissə 1) shape:", ord_clean.shape)
    print("Status value_counts:\n", ord_clean["status"].value_counts())
    print("Amount min / median / max:", ord_clean["amount"].min(), ord_clean["amount"].median(), ord_clean["amount"].max())
