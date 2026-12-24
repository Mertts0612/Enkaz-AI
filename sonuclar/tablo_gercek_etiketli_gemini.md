# Değerlendirme sonuçları: gercek_etiketli

Model: gemini-3.5-flash-lite · Sıcaklık: 0 · Tarih: 2026-12-24 21:03 · Test: 101 mesaj

## Sınıflandırma

|  | precision | recall | f1 |
| --- | --- | --- | --- |
| TF-IDF + Lojistik Regresyon | 0.705 | 1.0 | 0.827 |
| gemini (zero-shot) | 0.981 | 0.964 | 0.972 |
| gemini (few-shot) | 0.964 | 0.982 | 0.973 |
| gemini (RAG) | 0.982 | 0.982 | 0.982 |

## Bilgi çıkarımı

|  | konum_dogrulugu | konum_dogrulugu_normalize | kisi_sayisi_dogrulugu | ihtiyac_turu_tam_eslesme | aciliyet_dogrulugu | aciliyet_kurala_gore |
| --- | --- | --- | --- | --- | --- | --- |
| gemini (zero-shot) | 0.364 | 0.436 | 0.836 | 0.473 | 0.291 | 0.6 |
| gemini (few-shot) | 0.4 | 0.473 | 0.873 | 0.545 | 0.327 | 0.655 |
| gemini (RAG) | 0.4 | 0.509 | 0.855 | 0.618 | 0.455 | 0.527 |

## Hata türleri

|  | yanlis_siniflandirma | yanlis_ihtiyac_turu | eksik_konum | yanlis_konum | yanlis_kisi_sayisi | yanlis_aciliyet | sema_veya_api_hatasi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gemini (zero-shot) | 3 | 29 | 2 | 33 | 9 | 39 | 0 |
| gemini (few-shot) | 3 | 25 | 2 | 31 | 7 | 37 | 0 |
| gemini (RAG) | 2 | 21 | 2 | 31 | 8 | 30 | 0 |
