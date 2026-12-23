# Enkaz-AI

Afet sonrası sosyal medyada paylaşılan Türkçe yardım mesajlarını okuyup "hangi ihtiyaç, nerede, kaç kişi, ne kadar acil" sorularına cevap veren bir öncelik listesine ve haritaya dönüştüren bir Python projesi.

Deprem gibi bir afetten sonra yardım çağrıları binlerce mesajın arasında kaybolur. Aynı adres için onlarca kişi aynı mesajı paylaşır, mesajların çoğu da yardım talebi bile değildir (geçmiş olsun, bağış duyurusu, haber). Enkaz-AI bu mesajları ayıklar, her talebin ihtiyacını, konumunu, kişi sayısını ve aciliyetini çıkarır, tekrarları tek kayıtta toplar ve en acil olandan başlayarak sıralar. Sistem karar vermez, yardım ekiplerine karar verirken destek olacak bir liste üretir.

BST207-209 Proje dersi kapsamında hazırlandı. Ders sorumlusu: Murat Topaloğlu. Hazırlayan: Mert Saka.

## Nasıl çalışıyor

Mesaj sırayla altı katmandan geçer, her katmanın çıktısı bir sonrakinin girdisidir. Üçüncü katman RAG (retrieval-augmented generation) ile çalışır.

1. Veri kaynağı: Mesajlar veri setinden, tek mesaj formundan ya da CSV dosyasından gelir ve hepsi aynı tabloya (`metin` sütunu) çevrilir.
2. Ön işleme: Link, emoji, etiket ve tekrar eden noktalama silinir, `mah.` gibi kısaltmalar açılır, telefon numaraları ve isimler `[TELEFON]` ve `[İSİM]` ile değiştirilir. Amaç kişisel verinin dışarıdaki bir LLM servisine gitmemesidir; maskeleme kural tabanlıdır ve her adı yakalayamaz (bkz. Maskeleme ölçümü).
3. Bilgi çıkarımı (RAG + LLM): Önce mesaja benzeyen yönergeler ve etiketli örnekler getirilir (aşağıda anlatılıyor), sonra bunlar prompt'a eklenip LLM'den şu JSON istenir: yardım talebi mi, ihtiyaç türü, konum, kişi sayısı, aciliyet. Gelen JSON şemaya göre doğrulanır, hatalıysa istek en fazla üç kez tekrarlanır, yine olmazsa kayıt "elle incelenmeli" olarak işaretlenir.
4. Önceliklendirme: Konumlar normalleştirilir (küçük harf, Türkçe karakter ve `mah.` sadeleştirmesi); aynı konum ve ihtiyaca ait kayıtlar birleştirilir, kaç kez paylaşıldığı tutulur. Mahallesi belli olmayan ve hangi kayda ait olduğu anlaşılamayan talepler birleştirilmez, `olasi_tekrar` olarak işaretlenir. Liste aciliyete, sonra paylaşım sayısına, sonra kişi sayısına göre sıralanır.
5. Veri katmanı: Konumlar koordinata çevrilir, kayıtlar SQLite veritabanına yazılır, pandas ile özet raporlar çıkarılır.
6. Sunum: Streamlit arayüzünde mesaj girişi, CSV yükleme, filtreler, Folium haritası ve indirilebilir öncelik listesi bulunur.

Bunların yanında ayrı bir değerlendirme modülü var. Aynı test kümesini klasik bir modele (TF-IDF + Lojistik Regresyon) ve LLM'in üç farklı kullanımına (zero-shot, few-shot, RAG) verip precision, recall, F1 ve karmaşıklık matrisini karşılaştırır.

## RAG katmanı

LLM'e her mesajda aynı sabit örnekleri vermek yerine, mesaja en çok benzeyen bilgiyi bulup prompt'a eklemek için iki ayrı kaynakta arama yapılır:

- Bilgi tabanı (`enkaz_ai/bilgi_tabani.py`): Projenin kendi etiketleme kurallarını anlatan 11 kısa yönerge belgesi. Aciliyet ölçeği, her ihtiyaç türünün kapsamı, yardım talebi sayılmayan mesajlar, konum yazımı, kişi sayısının nasıl okunacağı, maskelenmiş veriler gibi konular var. Bu belgeler bu proje için yazıldı, AFAD ya da başka bir resmi kaynaktan alınmadı.
- Etiketli örnekler (`data/ornek_mesajlar.csv`): Her mesaj için veri setindeki en benzer dört etiketli mesaj ve doğru çıktıları getirilir. Bu, her mesaj için ayrı seçilen bir few-shot örneği gibi çalışır.

Arama `enkaz_ai/erisim.py` içinde yapılır. Belgeler ve mesajlar TF-IDF ile vektöre çevrilir (karakter n-gram, 3 ile 5 harf arası), benzerlik kosinüs benzerliğiyle ölçülür. Karakter n-gram seçildi çünkü Türkçe çekim ekleri yüzünden "Defne'de", "Defne'deki", "Defne" kelime bazlı aramada ayrı kelime sayılır, karakter bazlı aramada birbirine yakın çıkar.

Getirilen yönergeler ve örnekler `promptlar.py` içindeki `rag_prompt_olustur` ile prompt'a eklenir. Arayüzdeki tek mesaj sekmesinde ve `python main.py mesaj` komutunda LLM'e hangi bilginin verildiği görülebilir.

İki ayrıntı sonucun dürüst olması için önemli:

- Değerlendirmede örnek dizini yalnızca eğitim bölümünden kurulur. Test mesajları ve cevapları aramaya girmez.
- Aranan mesajın kendisi sonuçlardan çıkarılır, aksi halde cevap prompt'ta hazır görünürdü.

RAG yalnızca LLM sağlayıcılarıyla çalışır. `kural` modunda kullanılmaz. `.env` içinde `RAG=0` yapılırsa kapatılır ve sistem eski sabit few-shot prompt'a döner.

## Kurulum

Python 3.11 ile geliştirildi.

```
pip install -r requirements.txt
```

LLM kullanmak için `.env.example` dosyasının adını `.env` yapıp içine anahtarı yaz:

```
LLM_SAGLAYICI=gemini
GEMINI_API_KEY=anahtarin
GEMINI_MODEL=gemini-3.5-flash-lite
RAG=1
```

`LLM_SAGLAYICI` olarak `gemini`, `openai` veya `claude` seçilebilir (ilgili anahtar alanı da doldurulmalı). Hiçbir anahtar girilmezse varsayılan değer `kural` olur: bu modda LLM yerine anahtar kelime kurallarına dayanan yedek bir yöntem çalışır. Proje anahtarsız da denenebilir, ama asıl hedef LLM ve RAG katmanıdır. `.env` dosyası `.gitignore` içindedir, anahtar GitHub'a gitmez.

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

`toplu` komutu `data/` klasörüne üç çıktı yazar: `enkaz_ai.db` (SQLite), `oncelik_listesi.csv` ve `yardim_haritasi.html`. LLM ile çalıştırmak için komutlara `--saglayici gemini` eklenir. API çağrısı kotaya girdiği için ilk denemede `--adet 20` ile az mesaj kullanmak iyi olur.

Testler:

```
pytest
```

## Değerlendirme

`python main.py degerlendir --saglayici gemini --adet 80` komutu veriden 80 mesaj seçer, %30'unu test kümesi yapar ve aynı mesajları şu yöntemlerle sınıflandırır:

- TF-IDF + Lojistik Regresyon (klasik model, eğitim kümesiyle eğitilir)
- LLM zero-shot (örneksiz prompt)
- LLM few-shot (4 sabit örnekli prompt)
- LLM + RAG (her mesaj için getirilen yönerge ve örneklerle prompt)

Ücretsiz Gemini kotasında dakikadaki istek sayısı sınırlı olduğu için her çağrı arasında 4,5 saniye beklenir, bu yüzden komut birkaç dakika sürer. Hatalı gelen yanıtlar "elle incelenecek" sütununda ayrıca sayılır.

`gemini-3.5-flash-lite` ile 24 mesajlık test kümesinde (9 yardım talebi olmayan, 15 yardım talebi) sonuçlar:

| Yöntem | Precision | Recall | F1 |
| --- | --- | --- | --- |
| TF-IDF + Lojistik Regresyon | 1.0 | 1.0 | 1.0 |
| Gemini zero-shot | 1.0 | 1.0 | 1.0 |
| Gemini few-shot | 1.0 | 1.0 | 1.0 |
| Gemini RAG | 1.0 | 1.0 | 1.0 |

Bilgi çıkarım doğruluğu (yalnızca gerçek talepler):

| Yöntem | Konum | Kişi sayısı | İhtiyaç türü | Aciliyet |
| --- | --- | --- | --- | --- |
| zero-shot | 1.0 | 0.867 | 0.933 | 1.0 |
| few-shot | 1.0 | 1.0 | 1.0 | 1.0 |
| RAG | 1.0 | 1.0 | 1.0 | 1.0 |

Bu sayılar küçük ve sentetik bir veri üzerinde alındı, sonuç olarak değil eğilim olarak okunmalı. Zero-shot ile few-shot arasındaki fark kişi sayısında 2, ihtiyaç türünde 1 mesajdan geliyor. Sınıflandırmada üç yöntem de tavana yakın çıktığı için asıl ayrım bilgi çıkarımında görülüyor.
RAG, zero-shot'a göre kişi sayısı ve ihtiyaç türünde farkı kapattı, few-shot ile aynı sonucu verdi. Test kümesi 24 mesaj ve veri sentetik olduğu için few-shot ile RAG arasında bir üstünlük iddia etmiyorum. Bu veride iki yöntem ayrışmadı.

## Gerçek veriyle değerlendirme

Ham veri `data/ham/` içine konur ve GitHub'a gönderilmez. Etiket dosyasına yalnızca maskelenmiş metin yazılır.

```
python scripts/etiketle.py --girdi data/ham/kaggle.csv --cikti data/gercek_etiketli.csv --adet 200
python scripts/etiketle.py --girdi data/ham/kaggle.csv --cikti data/ikinci_etiket.csv --ayni data/gercek_etiketli.csv --adet 50
python scripts/kappa.py data/gercek_etiketli.csv data/ikinci_etiket.csv
python main.py degerlendir --saglayici gemini --veri data/gercek_etiketli.csv --test-orani 0.5
```

`degerlendir` komutu her LLM çağrısının maskelenmiş girdisini ve ham yanıtını `sonuclar/llm_*.jsonl` dosyasına, sonuç tablosunu `sonuclar/tablo_*.md` dosyasına yazar. Komut yarıda kalırsa tekrar çalıştırıldığında kayıtlı çağrılar yeniden yapılmaz.

## Maskeleme ölçümü

`python scripts/maskeleme_olc.py` komutu `data/maskeleme_testi.csv` üzerinde ölçüm yapar. 32 mesajdaki 46 ad/soyad parçasının 6'sı kaçıyor (%13). Test mesajları maskeleme kurallarıyla birlikte yazıldığı için bu oran iyimserdir.

## Veri gizliliği

Gemini API ek koşullarına göre ücretsiz katmanda gönderilen içerik ve yanıtlar Google ürünlerini geliştirmek için kullanılabilir ve insan incelemesinden geçebilir; Google bu katmana kişisel veri gönderilmemesini ister (https://ai.google.dev/gemini-api/terms). Maskeleme kusursuz olmadığı için gerçek kişilere ait mesajlar ücretsiz katmana gönderilmeden önce elle kontrol edilmelidir.

## Dosya yapısı

```
Enkaz-AI/
├── app.py                    Streamlit arayüzü
├── main.py                   Komut satırı girişi
├── enkaz_ai/
│   ├── config.py             Ayarlar, .env okuma
│   ├── veri_kaynagi.py       Katman 1
│   ├── on_isleme.py          Katman 2
│   ├── bilgi_tabani.py       RAG: yönerge belgeleri
│   ├── erisim.py             RAG: TF-IDF ile arama
│   ├── promptlar.py          Prompt şablonları (zero-shot, few-shot, RAG)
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
├── scripts/etiketle.py       Elle etiketleme aracı
├── scripts/kappa.py          Etiketleyici uyumu
├── scripts/maskeleme_olc.py  Maskeleme ölçümü
├── data/maskeleme_testi.csv  Maskeleme test seti
└── tests/test_katmanlar.py
```

## Veri seti

`data/ornek_mesajlar.csv` gerçek tweetlerden oluşmuyor. 500 mesajı (300'ü yardım talebi, 200'ü değil) `scripts/sentetik_veri_uret.py` ile şablonlardan ürettim. Amacı kodu geliştirmek ve test etmek. Mesajlar kuralların tahmin ettiği kalıplarla üretildiği için klasik model ve kural tabanlı yöntem bu veride neredeyse hatasız çalışıyor. Bu oranlar projenin gerçek başarısını göstermez.

Gerçek bir veri setiyle denemek için CSV'de en az şu sütunlar olmalı: `metin` ve `yardim_talebi` (0 ya da 1). Bilgi çıkarımının doğruluğunu ve RAG'ın örnek dizinini beslemek için elle etiketlenmiş `ihtiyac_turu`, `konum`, `kisi_sayisi` ve `aciliyet` sütunları da gerekir. Dosya yolu `enkaz_ai/config.py` içindeki `ORNEK_VERI` ile değiştirilir.

## Sınırlar

- Veri seti sentetik olduğu için RAG'ın getirdiği benzer örnekler çoğu zaman aynı şablondan üretilmiş mesajlar oluyor. Bu yüzden RAG ile few-shot arasında fark çıkmadı. Gerçek ve düzensiz mesajlarda RAG'ın katkısı farklı olabilir, bunu ölçmedim.
- Arayüzde ve tek mesaj komutunda örnek dizini tüm veri setinden kurulur. Yalnızca değerlendirme modülü eğitim ve test ayrımına uyar.
- Bilgi tabanı 11 kısa belgeden oluşuyor ve bu projenin kendi kurallarını anlatıyor, resmi bir afet yönergesi değil.
- Konumlar çevrimdışı bir il ve ilçe tablosuyla koordinata çevriliyor. Mahalle için gerçek koordinat yok, ilçe koordinatına küçük bir kaydırma ekleniyor. `.env` içinde `ONLINE_GEOCODING=1` yapılırsa geopy ile gerçek arama denenir, ama saniyede bir istekle sınırlı olduğu için toplu işlemde yavaştır.
- Maskeleme bağlam sözcüklerine ("irtibat", "teyzem" gibi), unvanlara ("Hanım", "Amca") ve yardımcı isim listesine dayanıyor. Küçük harfle yazılan adlar ile bağlamsız ve listede olmayan adlar maskelenmeyebilir.
- Yedek kural yöntemi yazım hatası, argo ve dolaylı anlatımı yakalayamaz.
- Değerlendirme test kümesi küçük (24 mesaj), sonuçlar kesin ölçüm sayılmaz.
- Kişi sayısı ve aciliyet mesajdaki ifadelerden çıkarılıyor, doğrulanmış bilgi değil. Sonuçlar karar vermek için değil, öncelik sırası önermek için kullanılmalı.