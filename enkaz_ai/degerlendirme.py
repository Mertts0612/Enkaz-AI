import json
import time

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from enkaz_ai.erisim import erisim_olustur
from enkaz_ai.llm_cikarim import BilgiCikarici
from enkaz_ai.on_isleme import on_isle, turkce_kucuk


def veriyi_bol(df: pd.DataFrame, test_orani=0.3, tohum=42):
    return train_test_split(df, test_size=test_orani, random_state=tohum, stratify=df["yardim_talebi"])


def klasik_model_egit(egitim: pd.DataFrame):
    model = make_pipeline(
        TfidfVectorizer(preprocessor=lambda m: turkce_kucuk(on_isle(m)), ngram_range=(1, 2), min_df=1),
        LogisticRegression(max_iter=1000),
    )
    model.fit(egitim["metin"], egitim["yardim_talebi"].astype(int))
    return model


def metrikler(gercek, tahmin) -> dict:
    gercek = [int(g) for g in gercek]
    tahmin = [int(t) for t in tahmin]
    return {
        "precision": round(precision_score(gercek, tahmin, zero_division=0), 3),
        "recall": round(recall_score(gercek, tahmin, zero_division=0), 3),
        "f1": round(f1_score(gercek, tahmin, zero_division=0), 3),
        "karmasiklik_matrisi": confusion_matrix(gercek, tahmin, labels=[0, 1]).tolist(),
    }


def llm_tahminleri(test: pd.DataFrame, saglayici: str, few_shot: bool, ilerleme=None,
                   erisim=None) -> pd.DataFrame:
    cikarici = BilgiCikarici(saglayici, few_shot=few_shot, rag=erisim is not None, erisim=erisim)
    satirlar = []
    for i, metin in enumerate(test["metin"], start=1):
        satirlar.append(cikarici.cikar(on_isle(metin)))
        if saglayici != "kural":
            time.sleep(4.5)
        if ilerleme:
            ilerleme(i, len(test))
    return pd.DataFrame(satirlar, index=test.index)


def _ayni_konum(gercek, tahmin) -> bool:
    if pd.isna(gercek) or not gercek:
        return not tahmin
    if not tahmin:
        return False
    g = {turkce_kucuk(p.strip()) for p in str(gercek).split(",")}
    t = {turkce_kucuk(p.strip()) for p in str(tahmin).split(",")}
    return g == t


def cikarim_dogrulugu(test: pd.DataFrame, tahmin: pd.DataFrame) -> dict:
    talepler = test[test["yardim_talebi"] == 1]
    if talepler.empty:
        return {}
    t = tahmin.loc[talepler.index]
    gercek_kisi = talepler["kisi_sayisi"].apply(lambda x: None if pd.isna(x) else int(x))
    tahmin_kisi = t["kisi_sayisi"].apply(lambda x: None if x is None or pd.isna(x) else int(x))
    gercek_tur = talepler["ihtiyac_turu"].apply(lambda s: set(json.loads(s)))
    tahmin_tur = t["ihtiyac_turu"].apply(set)
    return {
        "konum_dogrulugu": round(
            sum(_ayni_konum(g, p) for g, p in zip(talepler["konum"], t["konum"])) / len(talepler), 3
        ),
        "kisi_sayisi_dogrulugu": round((gercek_kisi == tahmin_kisi).mean(), 3),
        "ihtiyac_turu_tam_eslesme": round((gercek_tur == tahmin_tur).mean(), 3),
        "aciliyet_dogrulugu": round((talepler["aciliyet"].astype(int) == t["aciliyet"]).mean(), 3),
    }


def karsilastir(df: pd.DataFrame, saglayici: str, ilerleme=None) -> dict:
    egitim, test = veriyi_bol(df)
    model = klasik_model_egit(egitim)
    sonuclar = {
        "TF-IDF + Lojistik Regresyon": metrikler(test["yardim_talebi"], model.predict(test["metin"]))
    }
    cikarim = {}
    erisim = erisim_olustur(egitim) if saglayici != "kural" else None
    ayarlar = [("zero-shot", False, None), ("few-shot", True, None), ("RAG", False, erisim)]
    for ad, few_shot, ayar_erisim in ayarlar:
        if saglayici == "kural" and ad != "few-shot":
            continue
        tahmin = llm_tahminleri(test, saglayici, few_shot, ilerleme, ayar_erisim)
        talep_tahmini = tahmin["yardim_talebi"].fillna(False).astype(bool)
        etiket = f"{saglayici} ({ad})" if saglayici != "kural" else "Kural tabanlı (LLM yok)"
        sonuclar[etiket] = metrikler(test["yardim_talebi"], talep_tahmini)
        sonuclar[etiket]["elle_incele"] = int(tahmin["elle_incele"].sum())
        cikarim[etiket] = cikarim_dogrulugu(test, tahmin)
    return {"test_boyutu": len(test), "siniflandirma": sonuclar, "cikarim": cikarim}


def sonuc_tablosu(rapor: dict) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"model": ad, "precision": m["precision"], "recall": m["recall"], "f1": m["f1"]}
            for ad, m in rapor["siniflandirma"].items()
        ]
    )