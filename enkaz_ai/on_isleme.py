import re

URL_DESENI = re.compile(r"https?://\S+|www\.\S+")
ETIKET_DESENI = re.compile(r"[#@]\w+")
EMOJI_DESENI = re.compile(
    "["
    "\U0001F000-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U00002B00-\U00002BFF"
    "\U0000FE0F"
    "\U0000200D"
    "]+"
)
TEKRAR_NOKTALAMA = re.compile(r"([!?.,])\1+")
BOSLUK_DESENI = re.compile(r"\s+")

TELEFON_DESENI = re.compile(
    r"(?:\+90[\s-]?|0)?\(?5\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}"
)

KISALTMALAR = {
    r"\bmah\.?(?=\s|$|,)": "Mahallesi",
    r"\bmh\.?(?=\s|$|,)": "Mahallesi",
    r"\bsok\.?(?=\s|$|,)": "Sokak",
    r"\bsk\.?(?=\s|$|,)": "Sokak",
    r"\bcad\.?(?=\s|$|,)": "Caddesi",
    r"\bcd\.?(?=\s|$|,)": "Caddesi",
    r"\bapt\.?(?=\s|$|,)": "Apartmanı",
    r"\bblv\.?(?=\s|$|,)": "Bulvarı",
}

YAYGIN_ISIMLER = {
    "ahmet", "mehmet", "mustafa", "ali", "hüseyin", "hasan", "ibrahim", "ismail",
    "osman", "yusuf", "murat", "ömer", "emre", "burak", "mert", "can", "kemal",
    "halil", "ramazan", "fatih", "serkan", "onur", "cem", "kerem", "eren",
    "ayşe", "fatma", "emine", "hatice", "zeynep", "elif", "meryem", "şerife",
    "zehra", "hanife", "merve", "esra", "özlem", "yasemin", "büşra", "derya",
    "selin", "ebru", "sevgi", "gül", "leyla", "aslı", "nur", "sultan", "hülya",
}

ADRES_KELIMELERI = {
    "mahallesi", "sokak", "sokağı", "caddesi", "apartmanı", "bulvarı", "köyü", "sitesi",
    "camii", "parkı", "hastanesi", "okulu", "ilkokulu", "lisesi",
}

ISIM_ANAHTAR_KELIMELERI = re.compile(
    r"((?i:ulaşabilecek olan|ulaşılacak kişi|irtibat|iletişim))\s*:?\s*"
    r"([A-ZÇĞİÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+){0,2})"
)
BUYUK_HARFLI_IKILI = re.compile(
    r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]+)\s+([A-ZÇĞİÖŞÜ][a-zçğıöşü]+)\b"
)


def turkce_kucuk(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower()


def turkce_buyuk(metin: str) -> str:
    return metin.replace("i", "İ").replace("ı", "I").upper()


def metin_temizle(metin: str) -> str:
    metin = URL_DESENI.sub(" ", metin)
    metin = ETIKET_DESENI.sub(" ", metin)
    metin = EMOJI_DESENI.sub(" ", metin)
    metin = TEKRAR_NOKTALAMA.sub(r"\1", metin)
    return BOSLUK_DESENI.sub(" ", metin).strip()


def kisaltmalari_ac(metin: str) -> str:
    for desen, karsilik in KISALTMALAR.items():
        metin = re.sub(desen, karsilik, metin, flags=re.IGNORECASE)
    return metin


def bas_harf_duzelt(metin: str) -> str:
    kelimeler = []
    for kelime in metin.split(" "):
        harfler = [h for h in kelime if h.isalpha()]
        if len(harfler) > 2 and all(h.isupper() for h in harfler):
            kucuk = turkce_kucuk(kelime)
            kelime = turkce_buyuk(kucuk[0]) + kucuk[1:]
        kelimeler.append(kelime)
    return " ".join(kelimeler)


def kisisel_veri_maskele(metin: str) -> str:
    metin = TELEFON_DESENI.sub("[TELEFON]", metin)
    metin = ISIM_ANAHTAR_KELIMELERI.sub(lambda m: f"{m.group(1)} [İSİM]", metin)

    def ikili_degistir(eslesme):
        if turkce_kucuk(eslesme.group(2)) in ADRES_KELIMELERI:
            return eslesme.group(0)
        if turkce_kucuk(eslesme.group(1)) in YAYGIN_ISIMLER:
            return "[İSİM]"
        return eslesme.group(0)

    return BUYUK_HARFLI_IKILI.sub(ikili_degistir, metin)


def on_isle(metin: str) -> str:
    metin = metin_temizle(metin)
    metin = bas_harf_duzelt(metin)
    metin = kisaltmalari_ac(metin)
    metin = kisisel_veri_maskele(metin)
    return BOSLUK_DESENI.sub(" ", metin).strip(" ,")
