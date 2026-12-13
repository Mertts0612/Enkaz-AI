import pandas as pd

from enkaz_ai.llm_cikarim import BilgiCikarici
from enkaz_ai.on_isleme import on_isle
from enkaz_ai.onceliklendirme import onceliklendir
from enkaz_ai.veri_katmani import koordinat_ekle


def mesajlari_isle(df: pd.DataFrame, cikarici: BilgiCikarici, ilerleme=None) -> pd.DataFrame:
    sonuclar = []
    toplam = len(df)
    for i, metin in enumerate(df["metin"], start=1):
        temiz = on_isle(metin)
        sonuclar.append({"metin": metin, "temiz_metin": temiz, **cikarici.cikar(temiz)})
        if ilerleme:
            ilerleme(i, toplam)
    return pd.DataFrame(sonuclar)


def tam_akis(df: pd.DataFrame, cikarici: BilgiCikarici, ilerleme=None):
    kayitlar = mesajlari_isle(df, cikarici, ilerleme)
    oncelik = onceliklendir(kayitlar)
    if not oncelik.empty:
        oncelik = koordinat_ekle(oncelik)
    return kayitlar, oncelik
