import argparse
import json
from pathlib import Path

import pandas as pd

from enkaz_ai import config
from enkaz_ai.akis import tam_akis
from enkaz_ai.degerlendirme import karsilastir, raporu_yaz, sonuc_tablosu
from enkaz_ai.harita import yardim_haritasi
from enkaz_ai.llm_cikarim import BilgiCikarici
from enkaz_ai.on_isleme import on_isle
from enkaz_ai.onceliklendirme import ozet_satiri
from enkaz_ai.veri_kaynagi import csv_yukle, ornek_veri_yukle
from enkaz_ai import veri_katmani


def tek_mesaj(metin: str, saglayici: str):
    temiz = on_isle(metin)
    print("Temizlenmiş mesaj:", temiz)
    cikarici = BilgiCikarici(saglayici)
    sonuc = cikarici.cikar(temiz)
    if cikarici.son_getirilen:
        print("\nGetirilen yönergeler:")
        for yonerge in cikarici.son_getirilen["yonergeler"]:
            print(f"  - {yonerge['baslik']} (benzerlik {yonerge['puan']:.2f})")
        print("Getirilen benzer örnekler:")
        for ornek in cikarici.son_getirilen["ornekler"]:
            print(f"  - {ornek['mesaj']} (benzerlik {ornek['puan']:.2f})")
        print()
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))


def toplu(yol, saglayici: str, adet: int):
    df = csv_yukle(open(yol, "rb")) if yol else ornek_veri_yukle()
    if adet:
        df = df.head(adet)

    def ilerleme(i, toplam):
        print(f"\rİşleniyor: {i}/{toplam}", end="", flush=True)

    kayitlar, oncelik = tam_akis(df, BilgiCikarici(saglayici), ilerleme)
    print()
    print(f"Toplam mesaj: {len(kayitlar)} | Yardım talebi: {int((kayitlar['yardim_talebi'] == True).sum())} "
          f"| Birleştirilmiş talep: {len(oncelik)} | Elle incelenecek: {int(kayitlar['elle_incele'].sum())}")
    print("\nİlk 10 öncelikli talep:")
    for i, (_, satir) in enumerate(oncelik.head(10).iterrows(), start=1):
        print(f"{i:>2}. {ozet_satiri(satir)}")

    veri_katmani.sifirla()
    veri_katmani.kaydet(oncelik)
    print(f"\nVeritabanına yazıldı: {config.VERITABANI}")

    cikti = config.VERI_KLASORU / "oncelik_listesi.csv"
    oncelik.to_csv(cikti, index=False, encoding="utf-8-sig")
    harita_yolu = config.VERI_KLASORU / "yardim_haritasi.html"
    yardim_haritasi(oncelik).save(harita_yolu)
    print(f"CSV: {cikti}\nHarita: {harita_yolu}")


def degerlendir(saglayici: str, adet: int, veri: str, test_orani: float):
    df = csv_yukle(veri) if veri else ornek_veri_yukle()
    veri_adi = Path(veri).stem if veri else "sentetik"
    klasor = config.PROJE_KOKU / "sonuclar"
    if adet:
        df = df.sample(n=min(adet, len(df)), random_state=1)
    rapor = karsilastir(
        df, saglayici, lambda i, t: print(f"\rLLM: {i}/{t}", end="", flush=True),
        test_orani=test_orani, kayit_yolu=klasor / f"llm_{veri_adi}_{saglayici}.jsonl",
    )
    tablo_yolu = klasor / f"tablo_{veri_adi}_{saglayici}.md"
    raporu_yaz(rapor, tablo_yolu, saglayici, veri_adi)
    print(f"\n\nTest kümesi: {rapor['test_boyutu']} mesaj\n")
    print(sonuc_tablosu(rapor).to_string(index=False))
    for ad, m in rapor["siniflandirma"].items():
        print(f"\n{ad} karmaşıklık matrisi [[TN, FP], [FN, TP]]: {m['karmasiklik_matrisi']} | elle incelenecek: {m.get('elle_incele', 0)}")
    print("\nBilgi çıkarım doğruluğu (yalnızca gerçek talepler):")
    print(pd.DataFrame(rapor["cikarim"]).T.to_string())
    print("\nHata türleri:")
    print(pd.DataFrame(rapor["hatalar"]).T.to_string())
    print(f"\nTablo dosyası: {tablo_yolu}")


def main():
    ayristirici = argparse.ArgumentParser(description="Enkaz-AI komut satırı")
    ayristirici.add_argument("komut", choices=["mesaj", "toplu", "degerlendir"])
    ayristirici.add_argument("--metin", help="mesaj komutu için metin")
    ayristirici.add_argument("--csv", help="toplu komutu için CSV yolu (boşsa örnek veri)")
    ayristirici.add_argument("--saglayici", default=config.LLM_SAGLAYICI,
                             choices=["kural", "gemini", "openai", "claude"])
    ayristirici.add_argument("--adet", type=int, default=0, help="yalnızca ilk N mesajı işle")
    ayristirici.add_argument("--veri", help="degerlendir için elle etiketlenmiş CSV")
    ayristirici.add_argument("--test-orani", type=float, default=0.3)
    argumanlar = ayristirici.parse_args()

    if argumanlar.komut == "mesaj":
        tek_mesaj(argumanlar.metin or input("Mesaj: "), argumanlar.saglayici)
    elif argumanlar.komut == "toplu":
        toplu(argumanlar.csv, argumanlar.saglayici, argumanlar.adet)
    else:
        degerlendir(argumanlar.saglayici, argumanlar.adet, argumanlar.veri, argumanlar.test_orani)


if __name__ == "__main__":
    main()
