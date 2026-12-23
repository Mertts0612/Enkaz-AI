import re

from enkaz_ai.konumlar import IL_KOORDINATLARI, ILCE_BILGISI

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

BAGLAM_KELIMELERI = {
    "ulaşın", "ulaşabilecek olan", "ulaşılacak kişi", "irtibat", "iletişim",
    "annem", "babam", "anne", "baba", "kardeşim", "abim", "abimin", "ablam", "eşim", "oğlum",
    "kızım", "teyzem", "halam", "amcam", "dayım", "dedem", "ninem", "anneannem",
    "babaannem", "yengem", "kuzenim", "arkadaşım", "komşumuz", "yakınım", "hocam",
}
UNVANLAR = {"hanım", "bey", "teyze", "amca", "dede", "nine", "abla", "abi"}
ISIM_OLMAYAN = {
    "acil", "yardım", "lütfen", "enkaz", "göçük", "su", "çadır", "ambulans", "vinç",
    "afad", "kızılay", "allah", "deprem", "adres", "telefon", "arayın", "ulaşın",
    "irtibat", "iletişim", "teyzem", "annem", "babam", "kardeşim", "abim", "ablam",
    "eşim", "oğlum", "kızım", "amcam", "dayım", "halam", "dedem", "arkadaşım",
}
KELIME_DESENI = re.compile(r"[^\W\d_]+")


def turkce_kucuk(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower()


def turkce_buyuk(metin: str) -> str:
    return metin.replace("i", "İ").replace("ı", "I").upper()


YER_ADLARI = {turkce_kucuk(ad) for ad in [*ILCE_BILGISI, *IL_KOORDINATLARI]} | {"maraş", "antep", "urfa"}


def sadelestir(metin: str) -> str:
    return turkce_kucuk(metin).translate(str.maketrans("çğıöşüâî", "cgiosuai"))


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


def _buyuk_harfli(kelime: str) -> bool:
    return kelime[0].isupper()


def _isim_olabilir(kelime: str) -> bool:
    kucuk = turkce_kucuk(kelime)
    return (
        _buyuk_harfli(kelime)
        and kucuk not in ISIM_OLMAYAN
        and kucuk not in ADRES_KELIMELERI
        and kucuk not in UNVANLAR
        and kucuk not in YER_ADLARI
    )


def _baglamdan_sonra(onceki: str) -> bool:
    onceki = turkce_kucuk(onceki).rstrip(" :-,")
    return any(re.search(rf"(?<!\w){re.escape(b)}$", onceki) for b in BAGLAM_KELIMELERI)


def _isim_obekleri(metin: str):
    obek = []
    for eslesme in KELIME_DESENI.finditer(metin):
        if obek and metin[obek[-1].end():eslesme.start()] != " ":
            yield obek
            obek = []
        if _isim_olabilir(eslesme.group()):
            obek.append(eslesme)
        elif obek:
            yield obek
            obek = []
    if obek:
        yield obek


def _adres_mi(metin: str, bitis: int) -> bool:
    sonraki = re.match(r" ([^\W\d_]+)", metin[bitis:])
    return bool(sonraki) and turkce_kucuk(sonraki.group(1)) in ADRES_KELIMELERI


def _unvanli_mi(metin: str, bitis: int) -> bool:
    sonraki = re.match(r" ([^\W\d_]+)", metin[bitis:])
    return bool(sonraki) and turkce_kucuk(sonraki.group(1)) in UNVANLAR


def isimleri_maskele(metin: str) -> str:
    araliklar = []
    for obek in _isim_obekleri(metin):
        bas, bitis = obek[0].start(), obek[-1].end()
        if _adres_mi(metin, bitis):
            continue
        bilinen = any(turkce_kucuk(k.group()) in YAYGIN_ISIMLER for k in obek)
        if _baglamdan_sonra(metin[:bas]) or _unvanli_mi(metin, bitis) or (bilinen and len(obek) > 1):
            araliklar.append((bas, bitis))
    for bas, bitis in reversed(araliklar):
        metin = metin[:bas] + "[İSİM]" + metin[bitis:]
    return metin


def kisisel_veri_maskele(metin: str) -> str:
    metin = TELEFON_DESENI.sub("[TELEFON]", metin)
    return isimleri_maskele(metin)


def on_isle(metin: str) -> str:
    metin = metin_temizle(metin)
    metin = bas_harf_duzelt(metin)
    metin = kisaltmalari_ac(metin)
    metin = kisisel_veri_maskele(metin)
    return BOSLUK_DESENI.sub(" ", metin).strip(" ,")
