import hashlib
import sqlite3
from datetime import datetime

import pandas as pd

from enkaz_ai import config
from enkaz_ai.konumlar import IL_KOORDINATLARI, ILCE_BILGISI
from enkaz_ai.on_isleme import turkce_kucuk

_ONBELLEK = {}
_nominatim = None


def _kucuk_kayma(metin: str) -> tuple:
    ozet = int(hashlib.md5(metin.encode("utf-8")).hexdigest()[:8], 16)
    return ((ozet % 1000) / 1000 - 0.5) * 0.02, (((ozet // 1000) % 1000) / 1000 - 0.5) * 0.02


def _cevrimdisi_koordinat(konum: str):
    parcalar = [p.strip() for p in konum.split(",") if p.strip()]
    kucuk_parcalar = [turkce_kucuk(p) for p in parcalar]
    for ad, (_, enlem, boylam) in ILCE_BILGISI.items():
        if turkce_kucuk(ad) in kucuk_parcalar:
            if len(parcalar) > 2 or "mahallesi" in kucuk_parcalar[0]:
                kayma_enlem, kayma_boylam = _kucuk_kayma(parcalar[0])
                return enlem + kayma_enlem, boylam + kayma_boylam, "mahalle~"
            return enlem, boylam, "ilçe"
    for ad, (enlem, boylam) in IL_KOORDINATLARI.items():
        if turkce_kucuk(ad) in kucuk_parcalar:
            return enlem, boylam, "il"
    return None


def _cevrimici_koordinat(konum: str):
    global _nominatim
    from geopy.extra.rate_limiter import RateLimiter
    from geopy.geocoders import Nominatim

    if _nominatim is None:
        _nominatim = RateLimiter(
            Nominatim(user_agent="enkaz-ai-ogrenci-projesi").geocode, min_delay_seconds=1
        )
    parcalar = [p.strip() for p in konum.split(",") if p.strip()]
    duzeyler = ["mahalle", "ilçe", "il"]
    for i in range(len(parcalar)):
        sorgu = ", ".join(parcalar[i:]) + ", Türkiye"
        try:
            sonuc = _nominatim(sorgu)
        except Exception:
            return None
        if sonuc:
            duzey = duzeyler[min(i + max(0, 3 - len(parcalar)), 2)]
            return sonuc.latitude, sonuc.longitude, duzey
    return None


def koordinat_bul(konum):
    if not konum:
        return None, None, None
    if konum in _ONBELLEK:
        return _ONBELLEK[konum]
    sonuc = None
    if config.ONLINE_GEOCODING:
        sonuc = _cevrimici_koordinat(konum)
    if sonuc is None:
        sonuc = _cevrimdisi_koordinat(konum)
    if sonuc is None:
        sonuc = (None, None, None)
    _ONBELLEK[konum] = sonuc
    return sonuc


def koordinat_ekle(talepler: pd.DataFrame) -> pd.DataFrame:
    df = talepler.copy()
    koordinatlar = df["konum"].apply(koordinat_bul)
    df["enlem"] = koordinatlar.apply(lambda k: k[0])
    df["boylam"] = koordinatlar.apply(lambda k: k[1])
    df["konum_duzeyi"] = koordinatlar.apply(lambda k: k[2])
    return df


TABLO_SQL = """
CREATE TABLE IF NOT EXISTS talepler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metin TEXT,
    temiz_metin TEXT,
    ihtiyac_turu TEXT,
    konum TEXT,
    enlem REAL,
    boylam REAL,
    kisi_sayisi INTEGER,
    aciliyet INTEGER,
    tekrar_sayisi INTEGER,
    zaman TEXT
)
"""


def _baglan(yol=None):
    baglanti = sqlite3.connect(yol or config.VERITABANI)
    baglanti.execute(TABLO_SQL)
    return baglanti


def kaydet(talepler: pd.DataFrame, yol=None) -> int:
    if talepler.empty:
        return 0
    zaman = datetime.now().isoformat(timespec="seconds")
    satirlar = [
        (
            s["metin"],
            s["temiz_metin"],
            ",".join(s["ihtiyac_turu"]),
            s["konum"],
            s.get("enlem"),
            s.get("boylam"),
            None if pd.isna(s["kisi_sayisi"]) else int(s["kisi_sayisi"]),
            int(s["aciliyet"]),
            int(s["tekrar_sayisi"]),
            zaman,
        )
        for _, s in talepler.iterrows()
    ]
    with _baglan(yol) as baglanti:
        baglanti.executemany(
            "INSERT INTO talepler (metin, temiz_metin, ihtiyac_turu, konum, enlem, boylam, "
            "kisi_sayisi, aciliyet, tekrar_sayisi, zaman) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            satirlar,
        )
    return len(satirlar)


def oku(yol=None) -> pd.DataFrame:
    with _baglan(yol) as baglanti:
        df = pd.read_sql_query(
            "SELECT * FROM talepler ORDER BY aciliyet DESC, tekrar_sayisi DESC", baglanti
        )
    df["ihtiyac_turu"] = df["ihtiyac_turu"].fillna("").apply(lambda s: [t for t in s.split(",") if t])
    df["kisi_sayisi"] = df["kisi_sayisi"].astype("Int64")
    return df


def sifirla(yol=None):
    with _baglan(yol) as baglanti:
        baglanti.execute("DELETE FROM talepler")


def kategori_dagilimi(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["ihtiyac_turu", "talep_sayisi"])
    return (
        df.explode("ihtiyac_turu")["ihtiyac_turu"]
        .value_counts()
        .rename_axis("ihtiyac_turu")
        .reset_index(name="talep_sayisi")
    )


def il_dagilimi(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["il", "talep_sayisi", "toplam_kisi"])
    iller = df["konum"].fillna("Bilinmiyor").apply(lambda k: k.split(",")[-1].strip())
    return (
        df.assign(il=iller)
        .groupby("il")
        .agg(talep_sayisi=("id", "count"), toplam_kisi=("kisi_sayisi", "sum"))
        .sort_values("talep_sayisi", ascending=False)
        .reset_index()
    )


def aciliyet_dagilimi(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["aciliyet", "talep_sayisi"])
    return (
        df["aciliyet"].value_counts().sort_index(ascending=False)
        .rename_axis("aciliyet").reset_index(name="talep_sayisi")
    )
