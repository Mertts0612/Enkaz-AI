import json

SISTEM_MESAJI = (
    "Sen bir afet yardım talebi analiz asistanısın. Görevin, deprem sonrası sosyal medyada "
    "paylaşılan Türkçe mesajlardan yapılandırılmış bilgi çıkarmaktır. Yalnızca geçerli JSON döndür, "
    "açıklama yazma."
)

KURALLAR = """Mesajdan aşağıdaki alanları çıkar ve YALNIZCA şu JSON nesnesini döndür:
{
  "yardim_talebi": true/false,
  "ihtiyac_turu": [listeden bir veya birkaç değer],
  "konum": "Mahalle, İlçe, İl" biçiminde metin veya null,
  "kisi_sayisi": tam sayı veya null,
  "aciliyet": 1-5 arası tam sayı
}

Kurallar:
- ihtiyac_turu yalnızca şu değerlerden oluşabilir: "arama-kurtarma", "gıda-su", "barınma", "sağlık".
- Mesaj bir yardım talebi değilse (haber, dua, geçmiş olsun, bağış duyurusu, ulaştırıldı bilgisi vb.)
  yardim_talebi=false, ihtiyac_turu=[], aciliyet=1 olmalıdır.
- Aciliyet ölçeği: 5 = enkaz altında kişi / hayati tehlike, 4 = yaralı veya acil sağlık ihtiyacı,
  3 = acil su-gıda ihtiyacı, 2 = barınma ihtiyacı, 1 = genel bilgi veya düşük öncelik.
- Konumda bilinen il/ilçe adlarını tamamla (ör. "Antakya" → "Antakya, Hatay").
- Mesajda olmayan bilgiyi uydurma; bilinmiyorsa null yaz.
- [İSİM] ve [TELEFON] etiketleri gizlenmiş kişisel verilerdir, onları çıktıya ekleme."""

ORNEKLER = [
    (
        "İskenderun'da 2 yaralı var ambulans gerekli",
        '{"yardim_talebi": true, "ihtiyac_turu": ["sağlık"], "konum": "İskenderun, Hatay", '
        '"kisi_sayisi": 2, "aciliyet": 4}',
    ),
    (
        "Kahramanmaraş Dulkadiroğlu Şazibey Mahallesi 3 kişi enkaz altında ses geliyor",
        '{"yardim_talebi": true, "ihtiyac_turu": ["arama-kurtarma"], '
        '"konum": "Şazibey Mahallesi, Dulkadiroğlu, Kahramanmaraş", "kisi_sayisi": 3, "aciliyet": 5}',
    ),
    (
        "Adıyaman Besni'de 4 aile açıkta kaldı çadır ve battaniye lazım",
        '{"yardim_talebi": true, "ihtiyac_turu": ["barınma"], "konum": "Besni, Adıyaman", '
        '"kisi_sayisi": 4, "aciliyet": 2}',
    ),
    (
        "Tüm deprem bölgesine geçmiş olsun, Allah yardımcımız olsun",
        '{"yardim_talebi": false, "ihtiyac_turu": [], "konum": null, '
        '"kisi_sayisi": null, "aciliyet": 1}',
    ),
]


def rag_prompt_olustur(mesaj: str, getirilen: dict) -> str:
    parcalar = [KURALLAR]
    if getirilen["yonergeler"]:
        parcalar.append("Bilgi tabanından getirilen ilgili yönergeler:")
        for yonerge in getirilen["yonergeler"]:
            parcalar.append(f"- {yonerge['baslik']}: {yonerge['metin']}")
    if getirilen["ornekler"]:
        parcalar.append("Veri setinden getirilen benzer etiketli örnekler:")
        for ornek in getirilen["ornekler"]:
            cikti = json.dumps(ornek["cikti"], ensure_ascii=False)
            parcalar.append(f'Mesaj: "{ornek["mesaj"]}"\nÇıktı: {cikti}')
    parcalar.append(f'Mesaj: "{mesaj}"\nÇıktı:')
    return "\n\n".join(parcalar)


def prompt_olustur(mesaj: str, few_shot: bool = True) -> str:
    parcalar = [KURALLAR]
    if few_shot:
        parcalar.append("Örnekler:")
        for girdi, cikti in ORNEKLER:
            parcalar.append(f'Mesaj: "{girdi}"\nÇıktı: {cikti}')
    parcalar.append(f'Mesaj: "{mesaj}"\nÇıktı:')
    return "\n\n".join(parcalar)