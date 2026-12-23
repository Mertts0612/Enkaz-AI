import json
import sys

import pandas as pd
from sklearn.metrics import cohen_kappa_score


def main():
    if len(sys.argv) != 3:
        sys.exit("Kullanım: python scripts/kappa.py birinci.csv ikinci.csv")
    a, b = (pd.read_csv(yol, dtype={"id": str}) for yol in sys.argv[1:3])
    ortak = a.merge(b, on="id", suffixes=("_1", "_2"))
    print(f"Ortak mesaj: {len(ortak)}")
    print(f"Yardım talebi kappa: {cohen_kappa_score(ortak['yardim_talebi_1'], ortak['yardim_talebi_2']):.3f}")
    for tur in ["arama-kurtarma", "gıda-su", "barınma", "sağlık"]:
        x, y = (ortak[f"ihtiyac_turu_{i}"].apply(lambda s: tur in json.loads(s)) for i in (1, 2))
        print(f"{tur} kappa: {cohen_kappa_score(x, y):.3f}")
    agirlikli = cohen_kappa_score(ortak["aciliyet_1"], ortak["aciliyet_2"], weights="quadratic")
    print(f"Aciliyet ağırlıklı kappa: {agirlikli:.3f}")


if __name__ == "__main__":
    main()
