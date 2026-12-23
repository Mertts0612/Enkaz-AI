import json
import re
import time

from enkaz_ai import config
from enkaz_ai.erisim import varsayilan_erisim
from enkaz_ai.kural_cikarici import kural_ile_cikar
from enkaz_ai.promptlar import SISTEM_MESAJI, prompt_olustur, rag_prompt_olustur
from enkaz_ai.saglayicilar import SaglayiciHatasi, saglayici_olustur

ALANLAR = ["yardim_talebi", "ihtiyac_turu", "konum", "kisi_sayisi", "aciliyet"]

IHTIYAC_ESLESTIRME = {
    "arama-kurtarma": "arama-kurtarma",
    "arama kurtarma": "arama-kurtarma",
    "kurtarma": "arama-kurtarma",
    "gıda-su": "gıda-su",
    "gıda": "gıda-su",
    "su": "gıda-su",
    "gida-su": "gıda-su",
    "barınma": "barınma",
    "barinma": "barınma",
    "sağlık": "sağlık",
    "saglik": "sağlık",
}


def json_ayikla(metin: str) -> dict:
    metin = re.sub(r"^```(?:json)?|```$", "", metin.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(metin)
    except json.JSONDecodeError:
        eslesme = re.search(r"\{.*\}", metin, flags=re.DOTALL)
        if not eslesme:
            raise ValueError("Yanıtta JSON bulunamadı.")
        return json.loads(eslesme.group(0))


def dogrula(veri: dict):
    hatalar = []
    if not isinstance(veri, dict):
        return None, ["Çıktı bir JSON nesnesi değil."]

    eksik = [a for a in ALANLAR if a not in veri]
    if eksik:
        hatalar.append(f"Eksik alanlar: {eksik}")

    talep = veri.get("yardim_talebi")
    if isinstance(talep, str):
        talep = talep.strip().lower() in ("true", "evet", "1")
    if not isinstance(talep, bool):
        hatalar.append("yardim_talebi true/false olmalı.")
        talep = False

    ham_turler = veri.get("ihtiyac_turu") or []
    if isinstance(ham_turler, str):
        ham_turler = [ham_turler]
    turler = []
    for tur in ham_turler:
        karsilik = IHTIYAC_ESLESTIRME.get(str(tur).strip().lower())
        if karsilik is None:
            hatalar.append(f"İzin verilmeyen ihtiyaç türü: {tur}")
        elif karsilik not in turler:
            turler.append(karsilik)

    try:
        aciliyet = int(veri.get("aciliyet"))
        if not 1 <= aciliyet <= 5:
            raise ValueError
    except (TypeError, ValueError):
        hatalar.append("aciliyet 1-5 arası tam sayı olmalı.")
        aciliyet = None

    kisi = veri.get("kisi_sayisi")
    if kisi in ("", "null"):
        kisi = None
    if kisi is not None:
        try:
            kisi = int(kisi)
        except (TypeError, ValueError):
            hatalar.append("kisi_sayisi tam sayı veya null olmalı.")
            kisi = None

    konum = veri.get("konum")
    konum = str(konum).strip() if konum not in (None, "", "null") else None

    kayit = {
        "yardim_talebi": talep,
        "ihtiyac_turu": turler if talep else [],
        "konum": konum,
        "kisi_sayisi": kisi,
        "aciliyet": aciliyet if talep else 1,
    }
    return kayit, hatalar


class BilgiCikarici:
    def __init__(self, saglayici_adi: str = None, few_shot: bool = True, max_deneme: int = 3,
                 bekleme_suresi: float = 6, rag: bool = None, erisim=None):
        self.saglayici_adi = (saglayici_adi or config.LLM_SAGLAYICI).lower()
        self.few_shot = few_shot
        self.max_deneme = max_deneme
        self.bekleme_suresi = bekleme_suresi
        self.saglayici = None if self.saglayici_adi == "kural" else saglayici_olustur(self.saglayici_adi)
        rag_istendi = config.RAG_AKTIF if rag is None else rag
        self.rag = rag_istendi and self.saglayici is not None
        self.erisim = erisim
        if self.rag and self.erisim is None:
            self.erisim = varsayilan_erisim()
        self.son_getirilen = None
        self.son_yanitlar = []

    def prompt_hazirla(self, temiz_mesaj: str) -> str:
        if self.rag:
            self.son_getirilen = self.erisim.getir(temiz_mesaj)
            return rag_prompt_olustur(temiz_mesaj, self.son_getirilen)
        return prompt_olustur(temiz_mesaj, few_shot=self.few_shot)

    def cikar(self, temiz_mesaj: str) -> dict:
        if self.saglayici is None:
            kayit, _ = dogrula(kural_ile_cikar(temiz_mesaj))
            return {**kayit, "elle_incele": False, "hata": ""}

        prompt = self.prompt_hazirla(temiz_mesaj)
        self.son_yanitlar = []
        son_hata = ""
        for deneme in range(self.max_deneme):
            try:
                ham = self.saglayici.uret(SISTEM_MESAJI, prompt)
                self.son_yanitlar.append(ham)
                kayit, hatalar = dogrula(json_ayikla(ham))
                if not hatalar:
                    return {**kayit, "elle_incele": False, "hata": ""}
                son_hata = "; ".join(hatalar)
            except (SaglayiciHatasi, ValueError) as hata:
                son_hata = str(hata)
            if deneme < self.max_deneme - 1:
                time.sleep(self.bekleme_suresi * (deneme + 1))

        return {
            "yardim_talebi": None,
            "ihtiyac_turu": [],
            "konum": None,
            "kisi_sayisi": None,
            "aciliyet": None,
            "elle_incele": True,
            "hata": son_hata,
        }