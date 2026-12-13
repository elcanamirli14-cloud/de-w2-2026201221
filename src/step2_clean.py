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

    # 1. Unikallıq: dublikat customer_id-ləri sil
    before = len(df)
    dup_cnt = int(df.duplicated(subset=["customer_id"]).sum())
    df = df.drop_duplicates(subset=["customer_id"], keep="first").copy()
    log_step("customers_drop_duplicates", before, len(df), dup_cnt,
             "Unikallıq: eyni customer_id təkrarlanır; birləşdirmədə gəliri 2 qat artırmamaq üçün silindi")

    # 2. Ardıcıllıq: şəhər adlarını 4 standart ada gətir (NFC + strip + mapping)
    before = len(df)
    old_city = df["city"].copy()
    df["city"] = df["city"].apply(normalize_city)
    changed_city = int((old_city != df["city"]).sum())
    log_step("customers_standardize_city", before, len(df), changed_city,
             "Ardıcıllıq: 11 fərqli şəhər yazılışı (BAKU, baki, ' Bakı ', Gence və s.) 4 standart ada gətirildi")

    # 3. Düzgünlük/Ardıcıllıq: telefon nömrələrini vahid (+994-XX-XXXXXXX) formata sal
    before = len(df)
    old_phone = df["phone"].copy()
    df["phone"] = df["phone"].apply(normalize_phone)
    changed_phone = int((old_phone != df["phone"]).sum())
    log_step("customers_standardize_phone", before, len(df), changed_phone,
             "Düzgünlük: müxtəlif telefon formatları (+994 50, 050-, (055)) vahid +994-XX-XXXXXXX formatına salındı")

    # 4. Tamlıq: boş email-lər (silmirik, çünki sifariş və şəhər analizinə mane olmur)
    before = len(df)
    missing_email = int(df["email"].isna().sum())
    df["email"] = df["email"].fillna("unknown@missing.local")
    log_step("customers_fill_missing_email", before, len(df), missing_email,
             "Tamlıq: boş email-li müştəriləri silmək əvəzinə placeholder yazıldı ki, sifariş məlumatı itməsin")

    return df

if __name__ == "__main__":
    cust_clean = clean_customers()
    print("Təmizlənmiş customers shape:", cust_clean.shape)
    print("City value_counts:\n", cust_clean["city"].value_counts())
    print("\nİlk 3 təmizlənmiş sətir:\n", cust_clean.head(3).to_string(index=False))
