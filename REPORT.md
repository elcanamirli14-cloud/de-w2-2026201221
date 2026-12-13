# Həftə 2 — Hesabat: Çirkli Datanın Təmizlənməsi

**Tələbə:** Elcan Əmirli | **ID:** M2026201221 (`2026201221`) | **Qrup:** M656a  
**Fayllar:** `customers_2026201221.jsonl` (2,248 sətir) və `orders_2026201221.csv` (61,597 sətir).

## 1. İlkin Tanıma — İlk Baxışda 3 Şübhəli Məqam
1. **Şəhər adları və dublikat müştərilər:** `customers` faylında 4 şəhər əvəzinə **11 fərqli yazılış** (`" Bakı "`, `BAKU`, `baki`, `Gence`, `GANJA` və s.), **27 dublikat `customer_id`** və **93 boş `email`** aşkarlandı.
2. **Sifarişlərdə dublikat, status və `"N/A"`:** `orders` faylında **376 tam dublikat**, **179 `"N/A"` məbləğ** və `status` sütununda həm `completed` (15,591), həm `Completed` (15,252) var.
3. **Referensial bütövlük xətası (`describe`):** `orders`-da `customer_id` maks. **2251** olsa da, `customers`-da **2,221** unikal müştəri var (bazada olmayan müştərilərə aid sifarişlər).

## 2. Altı Keyfiyyət Ölçüsü (`cleaning_log.csv`)
* **Başlanğıc:** `customers` = 2,248, `orders` = 61,597 | **Təmiz:** `customers` = 2,221, `orders` = 60,476 (birləşdirmədən sonra: **59,700**)

| Keyfiyyət ölçüsü | Tapılan problem | Təsir edən sətir | Görülən tədbir |
| :--- | :--- | :---: | :--- |
| **1. Unikallıq** | Dublikat `customer_id` (27) və `order_id` (376) | **403** | İlk sətir saxlanılmaqla silindi |
| **2. Tamlıq** | Boş `email` (93) və `"N/A"` məbləğ (178 unikal) | **271** | Email-ə placeholder; `"N/A"` silindi |
| **3. Ardıcıllıq** | 11 şəhər yazılışı (1,312) və `Completed` (15,173) | **16,485** | 4 standart şəhər və `completed` edildi |
| **4. Düzgünlük** | Telefon formatları (2,221) və mənfi məbləğ (`<=0`, 315) | **2,536** | `+994-XX-XXXXXXX`; mənfilər silindi |
| **5. Vaxtında olma** | 2027-ci il (`15.03.2027`) gələcək tarixləri | **117** | `order_date > 2026-12-31` silindi |
| **6. Dəqiqlik** | `500x` outlier-lər (`amount > 1000`, max `95,930.0`) | **135** | Ekstremal outlier-lər silindi |

*(Təmiz `amount`: min `0.89`, median `33.42`, max `937.66`).*

## 3. Birləşdirmə (`validate="many_to_one"`, `indicator=True`)
* 27 dublikat müştəri əvvəlcədən silindiyi üçün `validate="many_to_one"` xətasız keçdi.
* 60,476 sifarişdən **59,700** (`both`) uyğunlaşdı, **776** (`left_only`, `customer_id` 2222–2251) müştərisi tapılmadığı üçün şəhər analitikasından çıxarıldı.

## 4. Analitik Cədvəllər
### (a) Şəhər × Ay Gəlir Pivot (yalnız `completed`)
| Şəhər | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bakı** | 27279.86 | 29976.96 | 29335.19 | 28152.48 | 29737.00 | 29233.37 | 29199.61 | 27569.61 | 29060.77 | 29770.45 | 29737.59 | 28236.58 |
| **Gəncə** | 27669.49 | 26649.79 | 27427.53 | 27793.29 | 29117.46 | 29655.55 | 27795.36 | 28586.53 | 27476.22 | 29486.77 | 26827.47 | 27226.61 |
| **Lənkəran** | 28902.30 | 26675.77 | 29852.88 | 30115.44 | **31887.04** | 29074.55 | 30334.81 | 29200.16 | 31120.03 | 29917.44 | 30736.93 | 28410.40 |
| **Sumqayıt** | 28242.86 | 27084.42 | 28678.88 | 28361.14 | 29594.95 | 29615.98 | 25539.24 | 25119.14 | 27633.78 | 27837.18 | 29284.35 | 27808.58 |

* **(b) 1-ci və 2-ci sifariş arası günlərin medianası:** **9.0 gün** (2,221 müştəri).
* **(c) Lider şəhər və ay:** **Lənkəran** (`356,227.75`), **5-ci ay** (`120,336.45`), ən yüksək hüceyrə: **Lənkəran, 5-ci ay** (`31,887.04`).

## 5. Pandas vs Polars Lazy API (3 ölçmənin ortası)
* **Pandas:** `0.0635 s` (`0.0688, 0.0619, 0.0599`) | **Polars Lazy API:** `0.0228 s` (`0.0303, 0.0198, 0.0184`)
* **Sürət fərqi:** Polars **2.78x daha sürətlidir**, maksimum fərq `0.000000` (nəticələr 100% eynidir).
* **`lf.explain(optimized=True)`:** Polars `customers` faylından yalnız 2 sütunu (`PROJECT 2/4 COLUMNS`) oxuyur və bütün filtrləri (`status == "completed"`, `amount != "N/A"`, `0 < amount <= 1000`, `order_date <= 2026-12-31`) `INNER JOIN`-dan əvvələ çəkir.

## 6. Sınanmış Peşəkar Məsləhətlər
1. **`sample(15)` və `describe(include="all")`:** `customer_id` maks. (2251) > unikal müştəri (2221) uyğunsuzluğunu dərhal aşkarladı.
2. **`unicodedata.normalize("NFC", s)`:** Şəhər adlarındakı Unicode bayt fərqlərinin qarşısını aldı.
3. **`lf.explain(optimized=True)`:** Polars-ın projection/predicate pushdown optimallaşdırmasını göstərdi.
4. **Dublikat müştərinin gəlirə təsiri:** 27 dublikat silinməsəydi, gəlir `1,374,029.79` əvəzinə `1,390,732.95` olacaqdı (**+16,703.16** süni artım).
