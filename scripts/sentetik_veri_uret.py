import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from enkaz_ai.config import ORNEK_VERI
from enkaz_ai.konumlar import ILCE_BILGISI

random.seed(2026)

MAHALLELER = [
    "Odabaşı", "Cumhuriyet", "Ekinci", "Armutlu", "Saraykent", "Haraparası", "Gazi",
    "Yenişehir", "Kanatlı", "Barbaros", "Şazibey", "İstiklal", "Fatih", "Atatürk",
    "Kurtuluş", "Bahçelievler", "Esentepe", "Yavuz Selim", "Hürriyet", "Akevler",
]

ISIMLER = ["Ali Yılmaz", "Ayşe Demir", "Mehmet Kaya", "Zeynep Çelik", "Mustafa Şahin", "Elif Aydın"]
EKLER = ["", "", "", " 🙏", " #deprem", " #AfetBölgesi #deprem", " https://t.co/x1y2z3", " !!!", " 😢🙏"]

TALEP_SABLONLARI = {
    "arama-kurtarma": [
        "ACİL!!! {konum_metni} {n} kişi enkaz altında ses geliyor",
        "{konum_metni} binada {n} kişi göçük altında kaldı kurtarma ekibi lazım",
        "{konum_metni} {n} kişi enkaz altında iş makinesi gerekiyor lütfen yardım",
        "Lütfen ulaşın {konum_metni} {n} kişi mahsur kaldı, vinç lazım",
    ],
    "sağlık": [
        "{konum_metni} {n} yaralı var ambulans gerekiyor acil",
        "{konum_metni} {n} kişi yaralı doktor ve ilaç lazım",
        "{konum_metni} diyaliz hastası {n} kişi var hastaneye ulaşamıyor yardım edin",
        "{konum_metni} insülin ihtiyacı var {n} kişi şeker hastası acil",
    ],
    "gıda-su": [
        "{konum_metni} {n} kişi var su ve gıda lazım",
        "{konum_metni} {n} kişiyiz içme suyu kalmadı yardım",
        "{konum_metni} {n} kişi aç kaldı erzak gönderin",
        "{konum_metni} bebek maması ve su ihtiyacı var {n} aile",
    ],
    "barınma": [
        "{konum_metni} {n} aile açıkta kaldı çadır lazım",
        "{konum_metni} {n} kişi soğuktan donuyor battaniye ve çadır gerekli",
        "{konum_metni} {n} kişi kalacak yer yok konteyner ihtiyacı var",
        "{konum_metni} {n} aileye ısıtıcı ve battaniye lazım",
    ],
}

COKLU_SABLONLAR = [
    (["arama-kurtarma", "gıda-su"], "{konum_metni} {n} kişi enkaz altında, su lazım"),
    (["arama-kurtarma", "sağlık"], "{konum_metni} {n} kişi enkaz altında yaralılar var ambulans lazım"),
    (["gıda-su", "barınma"], "{konum_metni} {n} kişi açıkta kaldı çadır ve su lazım"),
    (["sağlık", "barınma"], "{konum_metni} {n} yaralı var, çadır ve ilaç gerekiyor"),
]

OLMAYAN_SABLONLAR = [
    "Tüm deprem bölgesine geçmiş olsun, Allah yardımcımız olsun",
    "{il} için dualarımız sizinle",
    "{il} bölgesine 5 tır su ve gıda yola çıktı",
    "{ilce} ilçesine çadırlar ulaştırıldı, teşekkürler",
    "AFAD açıklama yaptı: {il} merkezli 7.7 büyüklüğünde deprem",
    "{ilce} bölgesinde enkazdan 3 kişi kurtarıldı, emeği geçen herkese teşekkür ederiz",
    "Çadır kampanyamıza bağış yapabilirsiniz, link profilde",
    "{il} için battaniye toplama merkezi belediye binasında",
    "Gönüllü olarak {il} bölgesine gidiyoruz, haber vereceğiz",
    "{ilce} için ihtiyaç kalmadı, talepler karşılandı",
    "Deprem bölgesinden son haberler: arama kurtarma çalışmaları sürüyor",
    "{il} halkına geçmiş olsun, yaralılara acil şifalar",
    "Kızılay {il} bölgesine sahra hastanesi kurdu",
    "Hayvan dostlarımızı da unutmayalım, mama bağışı yapabilirsiniz",
]

ACILIYET = {"arama-kurtarma": 5, "sağlık": 4, "gıda-su": 3, "barınma": 2}
SAYILAR = ["2", "3", "4", "5", "6", "7", "8", "10", "12", "iki", "üç", "beş"]
SAYI_DEGERI = {"iki": 2, "üç": 3, "beş": 5}


def konum_uret():
    ilce, (il, _, _) = random.choice(list(ILCE_BILGISI.items()))
    mahalle = random.choice(MAHALLELER) if random.random() < 0.65 else None
    kisaltma = random.choice(["Mahallesi", "mah.", "Mah.", "mh."])
    if mahalle:
        stil = random.choice([0, 1, 2])
        if stil == 0:
            metin = f"{il} {ilce} {mahalle} {kisaltma}"
        elif stil == 1:
            metin = f"{ilce} {mahalle} {kisaltma}"
        else:
            metin = f"{mahalle} {kisaltma} {ilce}/{il}"
        etiket = f"{mahalle} Mahallesi, {ilce}, {il}"
    else:
        metin = random.choice([f"{ilce}", f"{il} {ilce}", f"{ilce}'da" if ilce[-1] in "aıou" else f"{ilce}'de"])
        etiket = f"{ilce}, {il}"
    return metin, etiket, il, ilce


def gurultu_ekle(metin):
    if random.random() < 0.3:
        metin += f" ulaşabilecek olan {random.choice(ISIMLER)} 0{random.randint(530, 559)} {random.randint(100, 999)} {random.randint(10, 99)} {random.randint(10, 99)}"
    return metin + random.choice(EKLER)


def talep_uret():
    konum_metni, konum, _, _ = konum_uret()
    n = random.choice(SAYILAR)
    if random.random() < 0.2:
        turler, sablon = random.choice(COKLU_SABLONLAR)
    else:
        tur = random.choice(list(TALEP_SABLONLARI))
        turler, sablon = [tur], random.choice(TALEP_SABLONLARI[tur])
    metin = gurultu_ekle(sablon.format(konum_metni=konum_metni, n=n))
    return {
        "metin": metin,
        "yardim_talebi": 1,
        "ihtiyac_turu": json.dumps(turler, ensure_ascii=False),
        "konum": konum,
        "kisi_sayisi": int(n) if n.isdigit() else SAYI_DEGERI[n],
        "aciliyet": max(ACILIYET[t] for t in turler),
    }


def olmayan_uret():
    _, _, il, ilce = konum_uret()
    metin = random.choice(OLMAYAN_SABLONLAR).format(il=il, ilce=ilce)
    return {
        "metin": metin + random.choice(EKLER),
        "yardim_talebi": 0,
        "ihtiyac_turu": "[]",
        "konum": None,
        "kisi_sayisi": None,
        "aciliyet": 1,
    }


def main():
    talepler = [talep_uret() for _ in range(270)]
    tekrarlar = [dict(random.choice(talepler)) for _ in range(30)]
    for t in tekrarlar:
        t["metin"] = random.choice(["RT ", "Lütfen paylaşın: ", "Duyalım! ", ""]) + t["metin"]
    satirlar = talepler + tekrarlar + [olmayan_uret() for _ in range(200)]
    random.shuffle(satirlar)
    df = pd.DataFrame(satirlar)
    df.insert(0, "id", range(1, len(df) + 1))
    df["kisi_sayisi"] = df["kisi_sayisi"].astype("Int64")
    df.to_csv(ORNEK_VERI, index=False)
    print(f"{len(df)} mesaj yazıldı -> {ORNEK_VERI}")
    print(df["yardim_talebi"].value_counts().to_string())


if __name__ == "__main__":
    main()
