# Enkaz-AI

Afet sonrası sosyal medyada paylaşılan Türkçe yardım mesajlarını okuyup bunları "hangi ihtiyaç, nerede, kaç kişi, ne kadar acil" sorularına cevap veren bir öncelik listesine ve haritaya dönüştüren bir Python projesi.

Deprem gibi bir afetten sonra yardım çağrıları binlerce mesajın arasında kaybolur. Aynı adres için onlarca kişi aynı mesajı paylaşır, mesajların çoğu da yardım talebi bile değildir (geçmiş olsun, bağış duyurusu, haber). Enkaz-AI bu mesajları ayıklar, her talebin ihtiyacını, konumunu, kişi sayısını ve aciliyetini çıkarır, tekrarları tek kayıtta toplar ve en acil olandan başlayarak sıralar. Sistem karar vermez, yardım ekiplerine karar verirken destek olacak bir liste üretir.

Python Programlama dersi dönem projesi olarak hazırlandı. Ders sorumlusu: Murat Topaloğlu. Hazırlayan: Mert Saka.

## Nasıl çalışıyor

Mesaj sırayla altı katmandan geçer, her katmanın çıktısı bir sonrakinin girdisidir.

1. Veri kaynağı: Mesajlar veri setinden, tek mesaj formundan ya da CSV dosyasından gelir ve hepsi aynı tabloya (`metin` sütunu) çevrilir.
2. Ön işleme: Link, emoji, etiket ve tekrar eden noktalama silinir, `mah.` gibi kısaltmalar açılır, telefon numaraları ve isimler `[TELEFON]` ve `[İSİM]` ile değiştirilir. Böylece kişisel veri dışarıdaki bir LLM servisine gitmez.
3. Bilgi çıkarımı: Temizlenen mesajdan LLM ile şu JSON çıkarılır: yardım talebi mi, ihtiyaç türü, konum, kişi sayısı, aciliyet. Gelen JSON şemaya göre doğrulanır, hatalıysa istek en fazla üç kez tekrarlanır, yine olmazsa kayıt "elle incelenmeli" olarak işaretlenir.
4. Önceliklendirme: Aynı konum ve aynı ihtiyaca ait kayıtlar birleştirilir, kaç kez paylaşıldığı tutulur. Liste aciliyete, sonra paylaşım sayısına, sonra kişi sayısına göre sıralanır.
5. Veri katmanı: Konumlar koordinata çevrilir, kayıtlar SQLite veritabanına yazılır, pandas ile özet raporlar çıkarılır.
6. Sunum: Streamlit arayüzünde mesaj girişi, CSV yükleme, filtreler, Folium haritası ve indirilebilir öncelik listesi bulunur.

Bunların yanında ayrı bir değerlendirme modülü var. Aynı test kümesini klasik bir modele (TF-IDF + Lojistik Regresyon) ve LLM'e verip precision, recall, F1 ve karmaşıklık matrisini karşılaştırır.

Aciliyet ölçeği:

- 5: enkaz altında kişi, hayati tehlike
- 4: yaralı ya da acil sağlık ihtiyacı
- 3: acil su ve gıda ihtiyacı
- 2: barınma ihtiyacı
- 1: genel bilgi ya da düşük öncelikli mesaj

İhtiyaç türleri: arama-kurtarma, gıda-su, barınma, sağlık. Bir mesaj birden fazla türe ait olabilir, aciliyet en yüksek türün puanıdır.

## Kurulum

Python 3.11 ile geliştirildi.

```
pip install -r requirements.txt
```

LLM kullanmak için `.env.example` dosyasının adını `.env` yapıp içine anahtarı yaz:

```
LLM_SAGLAYICI=gemini
GEMINI_API_KEY=anahtarin
```

`LLM_SAGLAYICI` olarak `gemini`, `openai` veya `claude` seçilebilir (ilgili anahtar alanı da doldurulmalı). Hiçbir anahtar girilmezse varsayılan değer `kural` olur: bu modda LLM yerine anahtar kelime kurallarına dayanan yedek bir yöntem çalışır. Proje anahtarsız da denenebilir, ama asıl hedef LLM katmanıdır.

## Kullanım

Arayüz:

```
streamlit run app.py
```

Komut satırı:

```
python main.py mesaj --metin "Defne Fatih mah. 3 kişi enkaz altında, su lazım"
python main.py toplu
python main.py toplu --csv dosyam.csv
python main.py degerlendir
```

`toplu` komutu `data/` klasörüne üç çıktı yazar: `enkaz_ai.db` (SQLite), `oncelik_listesi.csv` ve `yardim_haritasi.html`. LLM ile çalıştırmak için komuta `--saglayici gemini` eklenir. API çağrısı kotaya girdiği için ilk denemede `--adet 20` ile az mesaj kullanmak iyi olur.

Testler:

```
pytest
```

## Dosya yapısı

```
Enkaz-AI/
├── app.py                    Streamlit arayüzü
├── main.py                   Komut satırı girişi
├── enkaz_ai/
│   ├── config.py             Ayarlar, .env okuma
│   ├── veri_kaynagi.py       Katman 1
│   ├── on_isleme.py          Katman 2
│   ├── promptlar.py          Prompt şablonu ve few-shot örnekleri
│   ├── saglayicilar.py       Gemini, OpenAI, Claude bağlantıları
│   ├── llm_cikarim.py        Katman 3: JSON çıkarımı ve doğrulama
│   ├── kural_cikarici.py     LLM'siz yedek yöntem
│   ├── onceliklendirme.py    Katman 4
│   ├── konumlar.py           İl ve ilçe koordinat tablosu
│   ├── veri_katmani.py       Katman 5: koordinat, SQLite, raporlar
│   ├── harita.py             Katman 6: Folium haritası
│   ├── akis.py               Katmanları birbirine bağlayan akış
│   └── degerlendirme.py      Değerlendirme modülü
├── data/ornek_mesajlar.csv   Örnek veri seti
├── scripts/sentetik_veri_uret.py
└── tests/test_katmanlar.py
```

## Veri seti

`data/ornek_mesajlar.csv` gerçek tweetlerden oluşmuyor. 500 mesajı (300'ü yardım talebi, 200'ü değil) `scripts/sentetik_veri_uret.py` ile şablonlardan ürettim. Amacı kodu geliştirmek ve test etmek. Mesajlar kuralların tahmin ettiği kalıplarla üretildiği için klasik model ve kural tabanlı yöntem bu veride neredeyse hatasız çalışıyor. Bu oranlar projenin gerçek başarısını göstermez.

Gerçek bir veri setiyle denemek için CSV'de en az şu sütunlar olmalı: `metin` ve `yardim_talebi` (0 ya da 1). Bilgi çıkarımının doğruluğunu da ölçmek için elle etiketlenmiş `ihtiyac_turu`, `konum`, `kisi_sayisi` ve `aciliyet` sütunları eklenebilir. Dosya yolu `enkaz_ai/config.py` içindeki `ORNEK_VERI` ile değiştirilir.

## Sınırlar

- Konumlar çevrimdışı bir il ve ilçe tablosuyla koordinata çevriliyor. Mahalle için gerçek koordinat yok, ilçe koordinatına küçük bir kaydırma ekleniyor. `.env` içinde `ONLINE_GEOCODING=1` yapılırsa geopy ile gerçek arama denenir, ama saniyede bir istekle sınırlı olduğu için toplu işlemde yavaştır.
- Maskeleme bilinen isim listesine ve "irtibat", "ulaşabilecek olan" gibi ifadelere dayanıyor. Listede olmayan bir isim maskelenmeyebilir.
- Yedek kural yöntemi yazım hatası, argo ve dolaylı anlatımı yakalayamaz. Gerçek mesajlarda LLM katmanının farkının asıl orada görülmesi beklenir.
- Kişi sayısı ve aciliyet mesajdaki ifadelerden çıkarılıyor, doğrulanmış bilgi değil. Sonuçlar karar vermek için değil, öncelik sırası önermek için kullanılmalı.
