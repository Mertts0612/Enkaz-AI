import re

from enkaz_ai.konumlar import IL_KOORDINATLARI, ILCE_BILGISI, MARAS_ESLERI
from enkaz_ai.on_isleme import sadelestir, turkce_kucuk

IHTIYAC_KELIMELERI = {
    "arama-kurtarma": [
        r"enkaz", r"göçük", r"altında kal", r"ses geliyor", r"ses var", r"kurtarma",
        r"vinç", r"kepçe", r"iş makines", r"sıkış", r"mahsur",
    ],
    "sağlık": [
        r"yaralı", r"ambulans", r"ilaç", r"doktor", r"hastane", r"insülin", r"diyaliz",
        r"kanama", r"kırık", r"ateş",
    ],
    "gıda-su": [
        r"\bsu\b", r"\bsuy", r"içme suyu", r"gıda", r"yemek", r"ekmek", r"mama", r"erzak",
        r"\baç\b", r"aç kald", r"yiyecek", r"kumanya",
    ],
    "barınma": [
        r"çadır", r"battaniye", r"barın", r"konteyner", r"ısıtıcı", r"soba", r"açıkta",
        r"kalacak yer", r"uyku tulum", r"donuyor", r"soğuk",
    ],
}

TALEP_ISARETLERI = [
    r"lazım", r"gerek", r"acil", r"yardım", r"ulaşın", r"ulaşamıyor", r"bekliyor",
    r"altında", r"enkazda", r"ihtiya[çc]", r"\byok\b", r"gönderin", r"kalmadı", r"ses geliyor", r"mahsur",
    r"açıkta", r"donuyor", r"\bvar\b",
]

TALEP_DEGIL_ISARETLERI = [
    r"geçmiş olsun", r"\bdua", r"allah", r"bağış (yaptık|yapabilirsiniz|kampanya)",
    r"ulaştırıldı", r"kurtarıldı", r"çıkarıldı", r"teşekkür", r"ihtiyaç kalmadı",
    r"açıklama yaptı", r"haber", r"büyüklüğünde", r"toplama merkez", r"gönüllü olarak",
    r"tır yola çıktı", r"yola çıktı", r"karşılandı",
]

SAYI_KELIMELERI = {
    "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7,
    "sekiz": 8, "dokuz": 9, "on": 10,
}
KISI_DESENI = re.compile(
    r"(\d+|" + "|".join(SAYI_KELIMELERI) + r")\s*(kişi|kişilik|yaralı|çocuk|aile|hane|vatandaş|yaşlı|bebek)"
)
MAHALLE_DESENI = re.compile(r"((?:[A-ZÇĞİÖŞÜ][\wçğıöşü]+\s+){1,2})Mahallesi")
YER_ADLARI = {turkce_kucuk(ad) for ad in list(ILCE_BILGISI) + list(IL_KOORDINATLARI)}

ACILIYET_SIRASI = [("arama-kurtarma", 5), ("sağlık", 4), ("gıda-su", 3), ("barınma", 2)]


def mahalle_bul(metin: str):
    eslesme = MAHALLE_DESENI.search(metin)
    if not eslesme:
        return None
    kelimeler = eslesme.group(1).split()
    while kelimeler and turkce_kucuk(kelimeler[0]) in YER_ADLARI | {"acil"}:
        kelimeler.pop(0)
    return " ".join(kelimeler) or None


def _turkce_karaktersiz(metin: str) -> bool:
    return not re.search("[çğöşü]", metin)


def _herhangi(desenler, metin):
    if _turkce_karaktersiz(metin):
        desenler, metin = [sadelestir(d) for d in desenler], sadelestir(metin)
    return any(re.search(d, metin) for d in desenler)


def ihtiyaclari_bul(kucuk: str) -> list:
    return [tur for tur, desenler in IHTIYAC_KELIMELERI.items() if _herhangi(desenler, kucuk)]


def talep_mi(kucuk: str, ihtiyaclar: list) -> bool:
    if _herhangi(TALEP_DEGIL_ISARETLERI, kucuk):
        return False
    return bool(ihtiyaclar) and _herhangi(TALEP_ISARETLERI, kucuk)


def kisi_sayisi_bul(kucuk: str):
    desen, sayilar = KISI_DESENI, SAYI_KELIMELERI
    if _turkce_karaktersiz(kucuk):
        desen = re.compile(sadelestir(KISI_DESENI.pattern))
        sayilar = {sadelestir(ad): deger for ad, deger in SAYI_KELIMELERI.items()}
        kucuk = sadelestir(kucuk)
    eslesme = desen.search(kucuk)
    if not eslesme:
        return None
    deger = eslesme.group(1)
    return int(deger) if deger.isdigit() else sayilar[deger]


def konum_bul(metin: str):
    kelimeler = [turkce_kucuk(k) for k in re.findall(r"[\wçğıöşüÇĞİÖŞÜ]+", metin)]
    ilce = il = None
    kelimeler = [sadelestir(k) for k in kelimeler]
    for ad, (ilce_ili, _, _) in ILCE_BILGISI.items():
        if any(k.startswith(sadelestir(ad)) for k in kelimeler):
            ilce, il = ad, ilce_ili
            break
    if il is None:
        for ad in IL_KOORDINATLARI:
            if any(k.startswith(sadelestir(ad)) for k in kelimeler):
                il = ad
                break
    if il is None:
        for kisa, tam in MARAS_ESLERI.items():
            if any(k.startswith(sadelestir(kisa)) for k in kelimeler):
                il = tam
                break
    mahalle = mahalle_bul(metin)
    parcalar = []
    if mahalle:
        parcalar.append(f"{mahalle} Mahallesi")
    if ilce:
        parcalar.append(ilce)
    if il:
        parcalar.append(il)
    return ", ".join(parcalar) if parcalar else None


def kural_ile_cikar(metin: str) -> dict:
    kucuk = turkce_kucuk(metin)
    ihtiyaclar = ihtiyaclari_bul(kucuk)
    if not talep_mi(kucuk, ihtiyaclar):
        return {
            "yardim_talebi": False,
            "ihtiyac_turu": [],
            "konum": konum_bul(metin),
            "kisi_sayisi": None,
            "aciliyet": 1,
        }
    aciliyet = next((puan for tur, puan in ACILIYET_SIRASI if tur in ihtiyaclar), 1)
    return {
        "yardim_talebi": True,
        "ihtiyac_turu": ihtiyaclar,
        "konum": konum_bul(metin),
        "kisi_sayisi": kisi_sayisi_bul(kucuk),
        "aciliyet": aciliyet,
    }
