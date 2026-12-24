import io

import pandas as pd

from enkaz_ai.config import ORNEK_VERI

METIN_SUTUNU_ADAYLARI = ["metin", "text", "tweet", "tweets", "content", "mesaj", "message"]


def _metin_sutununu_bul(df: pd.DataFrame) -> str:
    kucuk = {s.lower(): s for s in df.columns}
    for aday in METIN_SUTUNU_ADAYLARI:
        if aday in kucuk:
            return kucuk[aday]
    raise ValueError(
        f"Metin sütunu bulunamadı. Beklenen sütunlardan biri: {METIN_SUTUNU_ADAYLARI}. "
        f"Dosyadaki sütunlar: {list(df.columns)}"
    )


def standartlastir(df: pd.DataFrame, kaynak: str) -> pd.DataFrame:
    sutun = _metin_sutununu_bul(df)
    sonuc = df.rename(columns={sutun: "metin"}).copy()
    sonuc["metin"] = sonuc["metin"].astype(str).str.strip()
    sonuc = sonuc[sonuc["metin"] != ""].reset_index(drop=True)
    sonuc["kaynak"] = kaynak
    return sonuc


def ornek_veri_yukle(yol=ORNEK_VERI) -> pd.DataFrame:
    return standartlastir(pd.read_csv(yol), kaynak="veri_seti")


def tekli_mesaj(metin: str) -> pd.DataFrame:
    return standartlastir(pd.DataFrame({"metin": [metin]}), kaynak="form")


def csv_yukle(dosya) -> pd.DataFrame:
    if isinstance(dosya, (bytes, bytearray)):
        dosya = io.BytesIO(dosya)
    return standartlastir(pd.read_csv(dosya), kaynak="csv")
