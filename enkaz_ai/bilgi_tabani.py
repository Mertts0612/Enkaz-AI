YONERGE_BELGELERI = [
    {
        "baslik": "Aciliyet ölçeği",
        "metin": (
            "Aciliyet 1 ile 5 arasında tam sayıdır. 5: enkaz altında kişi veya hayati tehlike. "
            "4: yaralı veya acil sağlık ihtiyacı. 3: acil su veya gıda ihtiyacı. "
            "2: barınma ihtiyacı. 1: genel bilgi veya düşük öncelikli mesaj."
        ),
    },
    {
        "baslik": "Arama-kurtarma ihtiyacı",
        "metin": (
            "Enkaz altında kalan, göçük altında kalan veya mahsur kalan kişiler, enkazdan ses gelmesi, "
            "vinç, kepçe veya iş makinesi talebi arama-kurtarma ihtiyacıdır. Aciliyeti 5'tir."
        ),
    },
    {
        "baslik": "Sağlık ihtiyacı",
        "metin": (
            "Yaralı kişiler, ambulans, doktor, ilaç, insülin, diyaliz hastası, kanama ve kırık "
            "sağlık ihtiyacıdır. Aciliyeti 4'tür."
        ),
    },
    {
        "baslik": "Gıda ve su ihtiyacı",
        "metin": (
            "İçme suyu, su, gıda, yemek, ekmek, erzak, bebek maması ve aç kalan kişiler "
            "gıda-su ihtiyacıdır. Aciliyeti 3'tür."
        ),
    },
    {
        "baslik": "Barınma ihtiyacı",
        "metin": (
            "Çadır, battaniye, konteyner, ısıtıcı, soba, kalacak yer, açıkta kalan aileler ve soğukta "
            "kalmak barınma ihtiyacıdır. Aciliyeti 2'dir."
        ),
    },
    {
        "baslik": "Birden fazla ihtiyaç",
        "metin": (
            "Bir mesajda birden fazla ihtiyaç varsa hepsi ihtiyac_turu listesine yazılır. "
            "Aciliyet, listedeki en yüksek puanlı ihtiyacın puanıdır. Örneğin enkaz altında kişi ve su "
            "isteyen mesaj hem arama-kurtarma hem gıda-su sayılır ve aciliyeti 5'tir."
        ),
    },
    {
        "baslik": "Yardım talebi olmayan mesajlar",
        "metin": (
            "Geçmiş olsun, dua, haber, resmi açıklama, bağış kampanyası, yardımın yola çıktığı veya "
            "ulaştırıldığı bilgisi, kurtarılan kişiler için teşekkür ve ihtiyacın karşılandığını bildiren "
            "mesajlar yardım talebi değildir. yardim_talebi false, ihtiyac_turu boş liste, "
            "kisi_sayisi null ve aciliyet 1 yazılır."
        ),
    },
    {
        "baslik": "Konum yazımı",
        "metin": (
            "Konum Mahalle, İlçe, İl sırasıyla yazılır. mah. ve mh. Mahallesi demektir. İlçe adı varsa il "
            "tamamlanır: Antakya, İskenderun ve Defne için Hatay; Dulkadiroğlu ve Elbistan için "
            "Kahramanmaraş; Besni ve Gölbaşı için Adıyaman; Nurdağı ve İslahiye için Gaziantep. "
            "Mahalle İlçe/İl biçiminde yazılan adresler de aynı sıraya çevrilir. Mahalle yoksa yalnızca "
            "İlçe, İl yazılır."
        ),
    },
    {
        "baslik": "Kişi sayısı",
        "metin": (
            "Mesajda belirtilen sayı kisi_sayisi alanına olduğu gibi yazılır. Sayı rakamla veya yazıyla "
            "olabilir: beş 5 demektir. Kişi, yaralı veya aile sayısı verilmişse bu sayı yazılır. "
            "Mesajda sayı yoksa kisi_sayisi null olur."
        ),
    },
    {
        "baslik": "Gizlenmiş kişisel veri",
        "metin": (
            "[İSİM] ve [TELEFON] etiketleri gizlenmiş kişisel verilerdir. Bunlar konum veya ihtiyaç "
            "değildir, çıktıya yazılmaz ve kişi sayısı olarak sayılmaz."
        ),
    },
    {
        "baslik": "Tekrar paylaşımlar",
        "metin": (
            "RT, Lütfen paylaşın veya Duyalım gibi ifadelerle başlayan mesajlar tekrar paylaşımdır. "
            "Bu ifadeler mesajın türünü değiştirmez, mesaj asıl içeriğine göre değerlendirilir."
        ),
    },
]