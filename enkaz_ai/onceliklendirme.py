import pandas as pd

from enkaz_ai.on_isleme import turkce_kucuk


def _birlestirme_anahtari(satir) -> str:
    if not satir["konum"]:
        return f"__konumsuz_{satir.name}"
    konum = turkce_kucuk(str(satir["konum"])).replace(" ", "")
    ihtiyac = ",".join(sorted(satir["ihtiyac_turu"]))
    return f"{konum}|{ihtiyac}"


def mukerrerleri_birlestir(talepler: pd.DataFrame) -> pd.DataFrame:
    if talepler.empty:
        return talepler.assign(tekrar_sayisi=pd.Series(dtype=int))
    df = talepler.copy()
    df["_anahtar"] = df.apply(_birlestirme_anahtari, axis=1)
    gruplar = df.groupby("_anahtar", sort=False)
    birlesik = gruplar.agg(
        metin=("metin", "first"),
        temiz_metin=("temiz_metin", "first"),
        ihtiyac_turu=("ihtiyac_turu", "first"),
        konum=("konum", "first"),
        kisi_sayisi=("kisi_sayisi", "max"),
        aciliyet=("aciliyet", "max"),
        tekrar_sayisi=("metin", "size"),
    ).reset_index(drop=True)
    return birlesik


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
    return (
        f"{satir['konum'] or 'Konum bilinmiyor'} – {', '.join(satir['ihtiyac_turu'])} – "
        f"{kisi} – aciliyet {satir['aciliyet']} – {satir['tekrar_sayisi']} kez paylaşıldı"
    )
