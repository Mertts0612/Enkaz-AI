import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from enkaz_ai.config import IHTIYAC_TURLERI
from enkaz_ai.on_isleme import on_isle
from enkaz_ai.veri_kaynagi import csv_yukle

SUTUNLAR = ["id", "metin", "yardim_talebi", "ihtiyac_turu", "konum", "kisi_sayisi", "aciliyet"]


class Cikis(Exception):
    pass


def sor(soru: str, gecerli=None) -> str:
    while True:
        yanit = input(soru).strip()
        if yanit.lower() == "q":
            raise Cikis
        if gecerli is None or gecerli(yanit):
            return yanit
        print("Geçersiz giriş.")


def etiket_al(metin: str) -> dict:
    ek = sor("Maskelenmemiş ad kaldıysa yaz (virgülle), yoksa Enter: ")
    for ad in filter(None, (a.strip() for a in ek.split(","))):
        metin = metin.replace(ad, "[İSİM]")
    talep = sor("Yardım talebi mi? (e/h): ", lambda y: y in ("e", "h")) == "e"
    turler, konum, kisi, aciliyet = [], "", "", 1
    if talep:
        secenekler = ", ".join(f"{i}={t}" for i, t in enumerate(IHTIYAC_TURLERI, start=1))
        numaralar = sor(
            f"İhtiyaç ({secenekler}), ör. 1 veya 13: ",
            lambda y: y != "" and all(h in "1234" for h in y),
        )
        turler = [IHTIYAC_TURLERI[int(h) - 1] for h in sorted(set(numaralar))]
    konum = sor("Konum (Mahalle Mahallesi, İlçe, İl), yoksa Enter: ")
    if talep:
        kisi = sor("Kişi sayısı, belli değilse Enter: ", lambda y: y == "" or y.isdigit())
        aciliyet = int(sor("Aciliyet (1-5): ", lambda y: y in ("1", "2", "3", "4", "5")))
    return {
        "metin": metin,
        "yardim_talebi": int(talep),
        "ihtiyac_turu": json.dumps(turler, ensure_ascii=False),
        "konum": konum,
        "kisi_sayisi": kisi,
        "aciliyet": aciliyet,
    }


def main():
    ayristirici = argparse.ArgumentParser(description="Elle etiketleme aracı (q: kaydedip çık)")
    ayristirici.add_argument("--girdi", required=True)
    ayristirici.add_argument("--cikti", required=True)
    ayristirici.add_argument("--adet", type=int, default=200)
    ayristirici.add_argument("--ayni", help="ikinci etiketleyici: ilk etiket dosyası")
    args = ayristirici.parse_args()

    df = csv_yukle(args.girdi).drop_duplicates("metin")
    df["id"] = df["metin"].apply(lambda m: hashlib.sha256(m.encode("utf-8")).hexdigest()[:12])
    if args.ayni:
        df = df[df["id"].isin(pd.read_csv(args.ayni, dtype={"id": str})["id"])]
    df = df.sample(n=min(args.adet, len(df)), random_state=42)

    cikti = Path(args.cikti)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    biten = set(pd.read_csv(cikti, dtype={"id": str})["id"]) if cikti.exists() else set()

    try:
        for _, satir in df[~df["id"].isin(biten)].iterrows():
            temiz = on_isle(satir["metin"])
            print(f"\n[{len(biten) + 1}/{len(df)}] {temiz}")
            kayit = {"id": satir["id"], **etiket_al(temiz)}
            pd.DataFrame([kayit], columns=SUTUNLAR).to_csv(
                cikti, mode="a", header=not cikti.exists(), index=False, encoding="utf-8"
            )
            biten.add(satir["id"])
    except (Cikis, KeyboardInterrupt):
        print(f"\nKaydedildi: {len(biten)} mesaj")


if __name__ == "__main__":
    main()
