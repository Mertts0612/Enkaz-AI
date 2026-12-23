import pandas as pd

from enkaz_ai.kural_cikarici import kural_ile_cikar
from enkaz_ai.llm_cikarim import BilgiCikarici, dogrula, json_ayikla
from enkaz_ai.on_isleme import on_isle, turkce_kucuk
from enkaz_ai.onceliklendirme import onceliklendir
from enkaz_ai.veri_katmani import koordinat_bul

ORNEK = (
    "ACİL!!! Antakya Odabaşı mah. 5 kişi enkaz altında, su lazım #deprem 🙏 "
    "https://t.co/abc123 ulaşabilecek olan Ali Yılmaz 0500 000 00 00"
)


class SahteSaglayici:
    def __init__(self, yanitlar):
        self.yanitlar = list(yanitlar)
        self.cagri = 0

    def uret(self, sistem, kullanici):
        self.cagri += 1
        return self.yanitlar.pop(0)


def test_turkce_kucuk_harf():
    assert turkce_kucuk("İSTANBUL IRMAK") == "istanbul ırmak"


def test_on_isleme_temizler_ve_maskeler():
    temiz = on_isle(ORNEK)
    assert "http" not in temiz and "#" not in temiz and "🙏" not in temiz
    assert "Odabaşı Mahallesi" in temiz
    assert "[TELEFON]" in temiz and "[İSİM]" in temiz
    assert "Ali" not in temiz


def test_mahalle_adi_isim_sanilmaz():
    assert "Fatih Mahallesi" in on_isle("Hatay Arsuz Fatih mah. 5 kişi açıkta")


def test_kural_cikarici_ornek_mesaj():
    sonuc = kural_ile_cikar(on_isle(ORNEK))
    assert sonuc["yardim_talebi"] is True
    assert set(sonuc["ihtiyac_turu"]) == {"arama-kurtarma", "gıda-su"}
    assert sonuc["konum"] == "Odabaşı Mahallesi, Antakya, Hatay"
    assert sonuc["kisi_sayisi"] == 5
    assert sonuc["aciliyet"] == 5


def test_talep_olmayan_mesaj():
    assert kural_ile_cikar("Hatay için dualarımız sizinle")["yardim_talebi"] is False


def test_json_ayikla_kod_blogu():
    assert json_ayikla('```json\n{"a": 1}\n```') == {"a": 1}


def test_dogrulama_hatalari_yakalar():
    _, hatalar = dogrula({"yardim_talebi": True, "ihtiyac_turu": ["uçak"], "konum": "X", "aciliyet": 9})
    assert any("kisi_sayisi" in h for h in hatalar)
    assert any("uçak" in h for h in hatalar)
    assert any("aciliyet" in h for h in hatalar)


def test_dogrulama_esanlamlilari_duzeltir():
    kayit, hatalar = dogrula(
        {"yardim_talebi": "true", "ihtiyac_turu": ["su", "gıda"], "konum": None, "kisi_sayisi": "3", "aciliyet": "3"}
    )
    assert not hatalar
    assert kayit["ihtiyac_turu"] == ["gıda-su"] and kayit["kisi_sayisi"] == 3


def test_mukerrer_birlestirme_ve_siralama():
    kayitlar = pd.DataFrame(
        [
            {"metin": "a", "temiz_metin": "a", "yardim_talebi": True, "ihtiyac_turu": ["barınma"],
             "konum": "Besni, Adıyaman", "kisi_sayisi": 4, "aciliyet": 2, "elle_incele": False},
            {"metin": "b", "temiz_metin": "b", "yardim_talebi": True, "ihtiyac_turu": ["arama-kurtarma"],
             "konum": "Defne, Hatay", "kisi_sayisi": 3, "aciliyet": 5, "elle_incele": False},
            {"metin": "c", "temiz_metin": "c", "yardim_talebi": True, "ihtiyac_turu": ["arama-kurtarma"],
             "konum": "Defne, Hatay", "kisi_sayisi": 5, "aciliyet": 5, "elle_incele": False},
            {"metin": "d", "temiz_metin": "d", "yardim_talebi": False, "ihtiyac_turu": [],
             "konum": None, "kisi_sayisi": None, "aciliyet": 1, "elle_incele": False},
        ]
    )
    sonuc = onceliklendir(kayitlar)
    assert len(sonuc) == 2
    assert sonuc.iloc[0]["konum"] == "Defne, Hatay"
    assert sonuc.iloc[0]["tekrar_sayisi"] == 2
    assert sonuc.iloc[0]["kisi_sayisi"] == 5


def test_cevrimdisi_koordinat():
    enlem, boylam, duzey = koordinat_bul("İskenderun, Hatay")
    assert duzey == "ilçe" and 36 < enlem < 37 and 35 < boylam < 37


def test_llm_hatali_ciktida_tekrar_dener():
    cikarici = BilgiCikarici("kural")
    cikarici.saglayici = SahteSaglayici([
        "üzgünüm anlayamadım",
        '{"yardim_talebi": true, "ihtiyac_turu": ["sağlık"], "konum": "Defne, Hatay", "kisi_sayisi": 2, "aciliyet": 4}',
    ])
    sonuc = cikarici.cikar("Defne 2 yaralı ambulans lazım")
    assert cikarici.saglayici.cagri == 2
    assert sonuc["elle_incele"] is False and sonuc["aciliyet"] == 4


def test_llm_surekli_hatada_elle_incele():
    cikarici = BilgiCikarici("kural")
    cikarici.saglayici = SahteSaglayici(["hata"] * 3)
    assert cikarici.cikar("x")["elle_incele"] is True



def test_erisim_ilgili_yonerge_getirir():
    from enkaz_ai.erisim import varsayilan_erisim
    getirilen = varsayilan_erisim().getir("insulin ilaç lazım yaralı var ambulans")
    assert len(getirilen["yonergeler"]) > 0
    assert len(getirilen["ornekler"]) > 0


def test_erisim_sorgu_metnini_haric_tutar():
    from enkaz_ai.erisim import varsayilan_erisim
    erisim = varsayilan_erisim()
    ilk = erisim.ornek_dizini.metinler[0]
    getirilen = erisim.getir(ilk)
    assert all(o["mesaj"] != ilk for o in getirilen["ornekler"])


def test_rag_prompt_getirilen_bilgiyi_icerir():
    from enkaz_ai.erisim import varsayilan_erisim
    from enkaz_ai.promptlar import rag_prompt_olustur
    mesaj = "defne 3 kişi enkaz altında"
    prompt = rag_prompt_olustur(mesaj, varsayilan_erisim().getir(mesaj))
    assert "Bilgi tabanından getirilen" in prompt
    assert "benzer etiketli örnekler" in prompt
    assert prompt.rstrip().endswith("Çıktı:")


def test_rag_ile_llm_cikarimi():
    from enkaz_ai.erisim import varsayilan_erisim
    cikarici = BilgiCikarici("kural", bekleme_suresi=0)
    cikarici.saglayici = SahteSaglayici(
        ['{"yardim_talebi": true, "ihtiyac_turu": ["arama-kurtarma"], "konum": "Defne, Hatay", "kisi_sayisi": 3, "aciliyet": 5}']
    )
    cikarici.rag = True
    cikarici.erisim = varsayilan_erisim()
    sonuc = cikarici.cikar("defne 3 kişi enkaz altında")
    assert sonuc["aciliyet"] == 5
    assert cikarici.son_getirilen["yonergeler"]

def test_soyad_ve_listede_olmayan_ad_maskelenir():
    assert on_isle("Ulaşın: Fatma Nur Kılıçarslan 0532-111-22-33") == "Ulaşın: [İSİM] [TELEFON]"
    assert on_isle("teyzem Gülizar Ateş enkaz altında") == "teyzem [İSİM] enkaz altında"


def test_farkli_yazimlar_tek_kayitta_birlesir():
    from enkaz_ai.akis import tam_akis
    mesajlar = [
        "Antakya Odabaşı mah. 5 kişi enkaz altında",
        "antakya odabası mahallesi 5 kisi enkazda",
        "Hatay Antakya Odabaşı mahallesinde 5 kişi enkaz altında kaldı",
        "Odabaşı Antakya 5 kişi enkaz altında acil!!",
    ]
    _, oncelik = tam_akis(pd.DataFrame({"metin": mesajlar}), BilgiCikarici("kural"))
    assert len(oncelik) == 1 and oncelik.iloc[0]["tekrar_sayisi"] == 4


def test_farkli_mahalleler_birlesmez():
    from enkaz_ai.onceliklendirme import mukerrerleri_birlestir
    ortak = {"temiz_metin": "x", "ihtiyac_turu": ["barınma"], "kisi_sayisi": 2, "aciliyet": 2}
    df = pd.DataFrame([
        {**ortak, "metin": "a", "konum": "Cebrail Mahallesi, Antakya, Hatay"},
        {**ortak, "metin": "b", "konum": "Akasya Mahallesi, Antakya, Hatay"},
        {**ortak, "metin": "c", "konum": "Antakya, Hatay"},
    ])
    sonuc = mukerrerleri_birlestir(df)
    assert len(sonuc) == 3 and sonuc["olasi_tekrar"].sum() == 1


def test_llm_kaydi_yazilir_ve_tekrar_kullanilir(tmp_path, monkeypatch):
    from enkaz_ai import degerlendirme
    yanit = '{"yardim_talebi": false, "ihtiyac_turu": [], "konum": null, "kisi_sayisi": null, "aciliyet": 1}'
    sahte = SahteSaglayici([yanit])
    monkeypatch.setattr("enkaz_ai.llm_cikarim.saglayici_olustur", lambda ad: sahte)
    monkeypatch.setattr(degerlendirme.time, "sleep", lambda s: None)
    test = pd.DataFrame({"metin": ["geçmiş olsun"]})
    yol = tmp_path / "kayit.jsonl"
    for _ in range(2):
        degerlendirme.llm_tahminleri(test, "gemini", False, kayit_yolu=yol, yontem="zero-shot")
    assert sahte.cagri == 1 and len(yol.read_text(encoding="utf-8").splitlines()) == 1
