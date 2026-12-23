import sys
from pathlib import Path

import pandas as pd

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from enkaz_ai.on_isleme import on_isle, turkce_kucuk


def main():
    yol = sys.argv[1] if len(sys.argv) > 1 else KOK / "data" / "maskeleme_testi.csv"
    df = pd.read_csv(yol, keep_default_na=False)
    toplam, kacan, fazla = 0, [], []
    for _, satir in df.iterrows():
        cikti = on_isle(satir["metin"])
        parcalar = [p for ad in satir["isimler"].split(";") for p in ad.split()]
        kelimeler = turkce_kucuk(cikti).replace("'", " ").split()
        kelimeler = [k.strip(".,:;!?") for k in kelimeler]
        for parca in parcalar:
            toplam += 1
            if turkce_kucuk(parca) in kelimeler:
                kacan.append((parca, cikti))
        if not parcalar and "[İSİM]" in cikti:
            fazla.append(cikti)
    print(f"Mesaj: {len(df)} | Ad/soyad parçası: {toplam} | Kaçan: {len(kacan)} "
          f"| Kaçırma oranı: %{100 * len(kacan) / toplam:.1f} | Yanlış maskeleme: {len(fazla)}")
    for parca, cikti in kacan:
        print(f"  KAÇTI {parca}: {cikti}")
    for cikti in fazla:
        print(f"  FAZLA: {cikti}")


if __name__ == "__main__":
    main()
