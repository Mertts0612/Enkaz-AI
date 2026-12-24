import hashlib
import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from enkaz_ai import config
from enkaz_ai.erisim import erisim_olustur
from enkaz_ai.llm_cikarim import BilgiCikarici
from enkaz_ai.on_isleme import on_isle, turkce_kucuk
from enkaz_ai.onceliklendirme import konum_coz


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


def model_adi(saglayici: str) -> str:
    return {
        "gemini": config.GEMINI_MODEL,
        "openai": config.OPENAI_MODEL,
        "claude": config.ANTHROPIC_MODEL,
    }.get(saglayici, "kural")


def kayitlari_oku(yol) -> dict:
    if not yol or not Path(yol).exists():
        return {}
    satirlar = Path(yol).read_text(encoding="utf-8").splitlines()
    return {k["anahtar"]: k for k in map(json.loads, filter(None, satirlar))}


def llm_tahminleri(test: pd.DataFrame, saglayici: str, few_shot: bool, ilerleme=None,
                   erisim=None, kayit_yolu=None, yontem="") -> pd.DataFrame:
    cikarici = BilgiCikarici(saglayici, few_shot=few_shot, rag=erisim is not None, erisim=erisim)
    onceki = kayitlari_oku(kayit_yolu)
    satirlar = []
    for i, metin in enumerate(test["metin"], start=1):
        temiz = on_isle(metin)
        prompt = cikarici.prompt_hazirla(temiz) if saglayici != "kural" else temiz
        anahtar = hashlib.sha256(f"{model_adi(saglayici)}|{yontem}|{prompt}".encode("utf-8")).hexdigest()
        if anahtar in onceki:
            satirlar.append(onceki[anahtar]["sonuc"])
        else:
            sonuc = cikarici.cikar(temiz)
            satirlar.append(sonuc)
            if kayit_yolu and cikarici.son_yanitlar:
                kayit = {
                    "anahtar": anahtar,
                    "tarih": datetime.now().isoformat(timespec="seconds"),
                    "saglayici": saglayici,
                    "model": model_adi(saglayici),
                    "sicaklik": config.SICAKLIK,
                    "yontem": yontem,
                    "girdi": temiz,
                    "ham_yanitlar": cikarici.son_yanitlar,
                    "sonuc": sonuc,
                }
                Path(kayit_yolu).parent.mkdir(parents=True, exist_ok=True)
                with open(kayit_yolu, "a", encoding="utf-8") as dosya:
                    dosya.write(json.dumps(kayit, ensure_ascii=False) + "\n")
            if saglayici != "kural":
                time.sleep(4.5)
        if ilerleme:
            ilerleme(i, len(test))
    return pd.DataFrame(satirlar, index=test.index)


def hata_turleri(test: pd.DataFrame, tahmin: pd.DataFrame) -> dict:
    sayac = dict.fromkeys(
        ["yanlis_siniflandirma", "yanlis_ihtiyac_turu", "eksik_konum", "yanlis_konum",
         "yanlis_kisi_sayisi", "yanlis_aciliyet", "sema_veya_api_hatasi"], 0)
    for sira, gercek in test.iterrows():
        t = tahmin.loc[sira]
        if t["elle_incele"]:
            sayac["sema_veya_api_hatasi"] += 1
            continue
        talep = bool(int(gercek["yardim_talebi"]))
        sayac["yanlis_siniflandirma"] += bool(t["yardim_talebi"]) != talep
        if not talep:
            continue
        sayac["yanlis_ihtiyac_turu"] += set(json.loads(gercek["ihtiyac_turu"])) != set(t["ihtiyac_turu"])
        if not _ayni_konum(gercek["konum"], t["konum"]):
            sayac["eksik_konum" if pd.isna(t["konum"]) or not t["konum"] else "yanlis_konum"] += 1
        g = None if pd.isna(gercek["kisi_sayisi"]) else int(gercek["kisi_sayisi"])
        p = None if pd.isna(t["kisi_sayisi"]) else int(t["kisi_sayisi"])
        sayac["yanlis_kisi_sayisi"] += g != p
        sayac["yanlis_aciliyet"] += t["aciliyet"] != int(gercek["aciliyet"])
    return {ad: int(deger) for ad, deger in sayac.items()}


def _markdown_tablo(df: pd.DataFrame) -> str:
    baslik = [""] + [str(s) for s in df.columns]
    satirlar = [baslik, ["---"] * len(baslik)]
    satirlar += [[str(ad)] + [str(v) for v in satir] for ad, satir in zip(df.index, df.values)]
    return "\n".join("| " + " | ".join(s) + " |" for s in satirlar)


def raporu_yaz(rapor: dict, yol, saglayici: str, veri_adi: str) -> None:
    siniflandirma = sonuc_tablosu(rapor).set_index("model")
    bolumler = [
        f"# Değerlendirme sonuçları: {veri_adi}",
        f"Model: {model_adi(saglayici)} · Sıcaklık: {config.SICAKLIK} · "
        f"Tarih: {datetime.now():%Y-%m-%d %H:%M} · Test: {rapor['test_boyutu']} mesaj",
        "## Sınıflandırma", _markdown_tablo(siniflandirma),
        "## Bilgi çıkarımı", _markdown_tablo(pd.DataFrame(rapor["cikarim"]).T),
        "## Hata türleri", _markdown_tablo(pd.DataFrame(rapor["hatalar"]).T),
    ]
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    Path(yol).write_text("\n\n".join(bolumler) + "\n", encoding="utf-8")


def _ayni_konum(gercek, tahmin) -> bool:
    if pd.isna(gercek) or not gercek:
        return not tahmin
    if not tahmin:
        return False
    g = {turkce_kucuk(p.strip()) for p in str(gercek).split(",")}
    t = {turkce_kucuk(p.strip()) for p in str(tahmin).split(",")}
    return g == t


ACILIYET_PUANI = {"arama-kurtarma": 5, "sağlık": 4, "gıda-su": 3, "barınma": 2}


def _konum_parcalari(konum) -> set:
    if pd.isna(konum) or not konum:
        return set()
    mahalle, ilce, il, diger = konum_coz(konum)
    diger = " ".join(k for k in diger.split() if k not in ("merkez", "ilcesi"))
    ilce = ilce.replace(" ilcesi", "")
    return {p for p in (mahalle, ilce, il, diger) if p}


def _kurala_gore_aciliyet(satir) -> int:
    turler = json.loads(satir["ihtiyac_turu"])
    if turler == ["sağlık"] and int(satir["aciliyet"]) == 2:
        return 2
    return max((ACILIYET_PUANI[t] for t in turler), default=1)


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
        "konum_dogrulugu_normalize": round(
            sum(_konum_parcalari(g) == _konum_parcalari(p) for g, p in zip(talepler["konum"], t["konum"]))
            / len(talepler), 3
        ),
        "kisi_sayisi_dogrulugu": round((gercek_kisi.fillna(-1) == tahmin_kisi.fillna(-1)).mean(), 3),
        "ihtiyac_turu_tam_eslesme": round((gercek_tur == tahmin_tur).mean(), 3),
        "aciliyet_dogrulugu": round((talepler["aciliyet"].astype(int) == t["aciliyet"]).mean(), 3),
        "aciliyet_kurala_gore": round((talepler.apply(_kurala_gore_aciliyet, axis=1) == t["aciliyet"]).mean(), 3),
    }


def karsilastir(df: pd.DataFrame, saglayici: str, ilerleme=None, test_orani=0.3, kayit_yolu=None) -> dict:
    egitim, test = veriyi_bol(df, test_orani)
    model = klasik_model_egit(egitim)
    sonuclar = {
        "TF-IDF + Lojistik Regresyon": metrikler(test["yardim_talebi"], model.predict(test["metin"]))
    }
    cikarim = {}
    hatalar = {}
    erisim = erisim_olustur(egitim) if saglayici != "kural" else None
    ayarlar = [("zero-shot", False, None), ("few-shot", True, None), ("RAG", False, erisim)]
    for ad, few_shot, ayar_erisim in ayarlar:
        if saglayici == "kural" and ad != "few-shot":
            continue
        tahmin = llm_tahminleri(test, saglayici, few_shot, ilerleme, ayar_erisim, kayit_yolu, ad)
        talep_tahmini = tahmin["yardim_talebi"].fillna(False).astype(bool)
        etiket = f"{saglayici} ({ad})" if saglayici != "kural" else "Kural tabanlı (LLM yok)"
        sonuclar[etiket] = metrikler(test["yardim_talebi"], talep_tahmini)
        sonuclar[etiket]["elle_incele"] = int(tahmin["elle_incele"].sum())
        cikarim[etiket] = cikarim_dogrulugu(test, tahmin)
        hatalar[etiket] = hata_turleri(test, tahmin)
    return {"test_boyutu": len(test), "siniflandirma": sonuclar, "cikarim": cikarim, "hatalar": hatalar}


def sonuc_tablosu(rapor: dict) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"model": ad, "precision": m["precision"], "recall": m["recall"], "f1": m["f1"]}
            for ad, m in rapor["siniflandirma"].items()
        ]
    )