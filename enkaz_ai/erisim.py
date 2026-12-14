import json

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from enkaz_ai import config
from enkaz_ai.bilgi_tabani import YONERGE_BELGELERI
from enkaz_ai.on_isleme import on_isle, turkce_kucuk


class Dizin:
    def __init__(self, metinler, kayitlar):
        self.metinler = metinler
        self.kayitlar = kayitlar
        self.vektorlestirici = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            preprocessor=turkce_kucuk,
        )
        self.matris = self.vektorlestirici.fit_transform(metinler)

    def getir(self, sorgu, k=3, haric_metin=None):
        vektor = self.vektorlestirici.transform([sorgu])
        benzerlik = (self.matris @ vektor.T).toarray().ravel()
        sonuc = []
        for i in benzerlik.argsort()[::-1]:
            if benzerlik[i] <= 0:
                break
            if haric_metin is not None and self.metinler[i] == haric_metin:
                continue
            sonuc.append({"puan": float(benzerlik[i]), **self.kayitlar[i]})
            if len(sonuc) == k:
                break
        return sonuc


class Erisim:
    def __init__(self, yonerge_dizini, ornek_dizini, k_yonerge=3, k_ornek=4):
        self.yonerge_dizini = yonerge_dizini
        self.ornek_dizini = ornek_dizini
        self.k_yonerge = k_yonerge
        self.k_ornek = k_ornek

    def getir(self, temiz_mesaj):
        return {
            "yonergeler": self.yonerge_dizini.getir(temiz_mesaj, self.k_yonerge),
            "ornekler": self.ornek_dizini.getir(temiz_mesaj, self.k_ornek, haric_metin=temiz_mesaj),
        }


def yonerge_dizini_olustur():
    metinler = [f"{b['baslik']}. {b['metin']}" for b in YONERGE_BELGELERI]
    return Dizin(metinler, YONERGE_BELGELERI)


def ornek_dizini_olustur(df):
    metinler = []
    kayitlar = []
    for _, satir in df.iterrows():
        temiz = on_isle(satir["metin"])
        talep = bool(int(satir["yardim_talebi"]))
        turler = json.loads(satir["ihtiyac_turu"]) if isinstance(satir["ihtiyac_turu"], str) else []
        cikti = {
            "yardim_talebi": talep,
            "ihtiyac_turu": turler if talep else [],
            "konum": None if pd.isna(satir["konum"]) else satir["konum"],
            "kisi_sayisi": None if pd.isna(satir["kisi_sayisi"]) else int(satir["kisi_sayisi"]),
            "aciliyet": int(satir["aciliyet"]),
        }
        metinler.append(temiz)
        kayitlar.append({"mesaj": temiz, "cikti": cikti})
    return Dizin(metinler, kayitlar)


def erisim_olustur(etiketli_df):
    return Erisim(yonerge_dizini_olustur(), ornek_dizini_olustur(etiketli_df))


_VARSAYILAN = None


def varsayilan_erisim():
    global _VARSAYILAN
    if _VARSAYILAN is None:
        _VARSAYILAN = erisim_olustur(pd.read_csv(config.ORNEK_VERI))
    return _VARSAYILAN