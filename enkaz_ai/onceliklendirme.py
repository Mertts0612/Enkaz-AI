import re

import pandas as pd

from enkaz_ai.konumlar import IL_KOORDINATLARI, ILCE_BILGISI
from enkaz_ai.on_isleme import sadelestir


MAHALLE_EKI = re.compile(r"\b(mahallesi|mahalle|mah|mh)\b\.?")
ILCELER = {sadelestir(ad): sadelestir(il) for ad, (il, _, _) in ILCE_BILGISI.items()}
ILLER = {sadelestir(ad) for ad in IL_KOORDINATLARI}


def konum_coz(konum):
    mahalle, ilce, il, diger = "", "", "", []
    for parca in re.split(r"[,/]", sadelestir(str(konum or ""))):
        parca = " ".join(parca.split())
        if not parca:
            continue
        if MAHALLE_EKI.search(parca):
            mahalle = " ".join(MAHALLE_EKI.sub(" ", parca).split())
        elif parca in ILCELER:
            ilce = parca
        elif parca in ILLER:
            il = parca
        else:
            diger.append(parca)
    return mahalle, ilce, il or ILCELER.get(ilce, ""), " ".join(diger)


def _gruplari_bul(df: pd.DataFrame):
    cozumler = [konum_coz(k) for k in df["konum"]]
    ihtiyaclar = [",".join(sorted(t)) for t in df["ihtiyac_turu"]]
    metinler = [sadelestir(str(m)) for m in df["temiz_metin"]]
    mahalleliler = {(c, i) for c, i in zip(cozumler, ihtiyaclar) if c[0]}
    anahtarlar, olasi = [], []
    for sira, (cozum, ihtiyac, metin) in enumerate(zip(cozumler, ihtiyaclar, metinler)):
        mahalle, ilce, il, diger = cozum
        supheli = False
        if not any(cozum):
            anahtarlar.append(f"__konumsuz_{sira}")
            olasi.append(False)
            continue
        if not mahalle:
            adaylar = [
                c for c, i in mahalleliler
                if i == ihtiyac and c[2] == il and (not ilce or c[1] == ilce)
            ]
            gecen = [c for c in adaylar if re.search(rf"\b{re.escape(c[0])}\b", metin)]
            if len(gecen) == 1:
                cozum = gecen[0]
            else:
                supheli = bool(adaylar)
        anahtarlar.append("|".join(cozum) + "|" + ihtiyac)
        olasi.append(supheli)
    return anahtarlar, olasi


def mukerrerleri_birlestir(talepler: pd.DataFrame) -> pd.DataFrame:
    if talepler.empty:
        return talepler.assign(tekrar_sayisi=pd.Series(dtype=int), olasi_tekrar=pd.Series(dtype=bool))
    df = talepler.copy()
    df["_anahtar"], df["olasi_tekrar"] = _gruplari_bul(df)
    df["_ayrinti"] = df["konum"].apply(lambda k: sum(bool(p) for p in konum_coz(k)))
    df = df.sort_values("_ayrinti", ascending=False, kind="stable")
    return df.groupby("_anahtar", sort=False).agg(
        metin=("metin", "first"),
        temiz_metin=("temiz_metin", "first"),
        ihtiyac_turu=("ihtiyac_turu", "first"),
        konum=("konum", "first"),
        kisi_sayisi=("kisi_sayisi", "max"),
        aciliyet=("aciliyet", "max"),
        tekrar_sayisi=("metin", "size"),
        olasi_tekrar=("olasi_tekrar", "max"),
    ).reset_index(drop=True)


def onceliklendir(kayitlar: pd.DataFrame) -> pd.DataFrame:
    talepler = kayitlar[(kayitlar["yardim_talebi"] == True) & (~kayitlar["elle_incele"])]
    birlesik = mukerrerleri_birlestir(talepler)
    if birlesik.empty:
        return birlesik
    birlesik["kisi_sayisi"] = birlesik["kisi_sayisi"].astype("Int64")
    birlesik["aciliyet"] = birlesik["aciliyet"].astype(int)
    return birlesik.sort_values(
        ["aciliyet", "tekrar_sayisi", "kisi_sayisi"],
        ascending=[False, False, False],
        na_position="last",
    ).reset_index(drop=True)


def ozet_satiri(satir) -> str:
    kisi = f"{satir['kisi_sayisi']} kişi" if pd.notna(satir["kisi_sayisi"]) else "kişi sayısı bilinmiyor"
    uyari = " – olası tekrar" if satir.get("olasi_tekrar", False) else ""
    return (
        f"{satir['konum'] or 'Konum bilinmiyor'} – {', '.join(satir['ihtiyac_turu'])} – "
        f"{kisi} – aciliyet {satir['aciliyet']} – {satir['tekrar_sayisi']} kez paylaşıldı{uyari}"
    )
