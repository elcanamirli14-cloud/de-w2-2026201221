# Qərar Jurnalı (DECISIONS.md)

**Tələbə:** Elcan Əmirli | **ID:** M2026201221 (`2026201221`)

## Qərar 1: Məbləği `"N/A"` olan 178 sifarişi silmək
* **Seçilən:** 178 sətir silindi. **Rədd edilən:** Median (`33.42`) ilə doldurmaq.
* **Səbəb:** `amount` əsas maliyyə sütunudur (cəmi 0.29%); süni məbləğ yazmaq olmayan gəlir yaradardı.

## Qərar 2: Ekstremal outlier-ləri (`amount > 1000`, 135 sətir) silmək
* **Seçilən:** 135 sətir silindi (təmiz maks. `937.66`). **Rədd edilən:** Saxlamaq və ya 99-cu persentilə sıxmaq.
* **Səbəb:** Median `33.42` ikən `95,930.0`-a çatan `500x` xətalı sətirlər gəlir cədvəlini təhrif edirdi.

## Qərar 3: Boş `email`-li 93 müştərini silməmək
* **Seçilən:** `"unknown@missing.local"` placeholder yazıldı. **Rədd edilən:** Müştəriləri silmək.
* **Səbəb:** Analiz `customer_id` və `city` üzərindən gedir; onları silmək etibarlı sifarişləri itirərdi.

## Qərar 4: Müştərisi tapılmayan 776 "yetim" sifarişi çıxarmaq
* **Seçilən:** `left_only` (776 sətir) analitikadan çıxarıldı. **Rədd edilən:** `"Naməlum"` şəhəri yaratmaq.
* **Səbəb:** `customer_id` 2222–2251 xarici açar pozuntusudur; şəhər müqayisəsi üçün yalnız təsdiqlənmiş (`both`, 59,700) sifarişlər saxlanıldı.

## Qərar 5: Mənfi məbləğli (315) və 2027 tarixli (117) sifarişləri silmək
* **Seçilən:** Hər iki qrup silindi. **Rədd edilən:** `abs()` götürmək və ili 2026-ya dəyişmək.
* **Səbəb:** Mənfi məbləğin refund yoxsa xəta olduğu, 2027 tarixinin isə real ayı məlum deyil.
