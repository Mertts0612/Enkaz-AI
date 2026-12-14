import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from enkaz_ai import config, veri_katmani
from enkaz_ai.akis import tam_akis
from enkaz_ai.degerlendirme import karsilastir, sonuc_tablosu
from enkaz_ai.harita import yardim_haritasi
from enkaz_ai.llm_cikarim import BilgiCikarici
from enkaz_ai.on_isleme import on_isle
from enkaz_ai.saglayicilar import SaglayiciHatasi
from enkaz_ai.veri_kaynagi import csv_yukle, ornek_veri_yukle, tekli_mesaj

ORNEK_MESAJ = (
    "ACİL!!! Antakya Odabaşı mah. 5 kişi enkaz altında, su lazım #deprem 🙏 "
    "https://t.co/abc123 ulaşabilecek olan Ali Yılmaz 0500 000 00 00"
)
SAGLAYICI_SECENEKLERI = ["kural", "gemini", "openai", "claude"]

st.set_page_config(page_title="Enkaz-AI", page_icon="🚨", layout="wide")


def cikarici_al(saglayici, few_shot=True):
    try:
        return BilgiCikarici(saglayici, few_shot=few_shot)
    except SaglayiciHatasi as hata:
        st.error(str(hata))
        st.stop()


def isle_ve_kaydet(df, saglayici):
    cubuk = st.progress(0.0, text="Mesajlar işleniyor…")
    kayitlar, oncelik = tam_akis(
        df, cikarici_al(saglayici), lambda i, t: cubuk.progress(i / t, text=f"{i}/{t} mesaj işlendi")
    )
    cubuk.empty()
    eklenen = veri_katmani.kaydet(oncelik)
    st.success(
        f"{len(kayitlar)} mesaj işlendi · {int((kayitlar['yardim_talebi'] == True).sum())} yardım talebi · "
        f"{eklenen} birleştirilmiş kayıt veritabanına eklendi · "
        f"{int(kayitlar['elle_incele'].sum())} mesaj elle incelenmeli"
    )
    elle = kayitlar[kayitlar["elle_incele"]]
    if not elle.empty:
        with st.expander("Elle incelenmesi gereken mesajlar"):
            st.dataframe(elle[["metin", "hata"]], use_container_width=True)
    return kayitlar


with st.sidebar:
    st.title("🚨 Enkaz-AI")
    st.caption("Afet sonrası yardım talebi sınıflandırıcı")
    varsayilan = config.LLM_SAGLAYICI if config.LLM_SAGLAYICI in SAGLAYICI_SECENEKLERI else "kural"
    saglayici = st.selectbox(
        "Bilgi çıkarım motoru",
        SAGLAYICI_SECENEKLERI,
        index=SAGLAYICI_SECENEKLERI.index(varsayilan),
        help="'kural' API anahtarı gerektirmeyen yedek yöntemdir; LLM kullanmaz.",
    )
    if saglayici == "kural":
        st.info("Kural tabanlı mod: LLM yerine anahtar kelime kuralları çalışır.")
    st.divider()
    if st.button("Veritabanını sıfırla", use_container_width=True):
        veri_katmani.sifirla()
        st.toast("Veritabanı temizlendi.")

sekme_mesaj, sekme_toplu, sekme_liste, sekme_rapor, sekme_deger = st.tabs(
    ["Tek mesaj", "Toplu yükleme", "Öncelik listesi & harita", "Raporlar", "Değerlendirme"]
)

with sekme_mesaj:
    metin = st.text_area("Sosyal medya mesajı", ORNEK_MESAJ, height=110)
    if st.button("Analiz et", type="primary"):
        temiz = on_isle(metin)
        sol, sag = st.columns(2)
        with sol:
            st.markdown("**Katman 2 – Temizlenmiş ve maskelenmiş mesaj**")
            st.code(temiz, language=None)
        with sag:
            st.markdown("**Katman 3 – Çıkarılan bilgi (JSON)**")
            cikarici = cikarici_al(saglayici)
            sonuc = cikarici.cikar(temiz)
            st.json(sonuc)
            if cikarici.son_getirilen:
                with st.expander("RAG: LLM'e verilen bilgi"):
                    st.markdown("**Bilgi tabanından getirilen yönergeler**")
                    for yonerge in cikarici.son_getirilen["yonergeler"]:
                        st.write(f"{yonerge['baslik']} (benzerlik {yonerge['puan']:.2f})")
                    st.markdown("**Veri setinden getirilen benzer örnekler**")
                    for ornek in cikarici.son_getirilen["ornekler"]:
                        st.write(f"{ornek['mesaj']} (benzerlik {ornek['puan']:.2f})")
        if sonuc.get("yardim_talebi"):
            isle_ve_kaydet(tekli_mesaj(metin), saglayici)

with sekme_toplu:
    st.write("CSV dosyasında `metin`, `text` veya `tweet` adlı bir sütun olmalıdır.")
    yuklenen = st.file_uploader("CSV yükle", type="csv")
    ornek_adet = st.slider("Örnek veri setinden işlenecek mesaj sayısı", 10, 500, 100, step=10)
    sol, sag = st.columns(2)
    if sol.button("Yüklenen CSV'yi işle", disabled=yuklenen is None):
        isle_ve_kaydet(csv_yukle(yuklenen.getvalue()), saglayici)
    if sag.button("Örnek veri setini işle"):
        isle_ve_kaydet(ornek_veri_yukle().head(ornek_adet), saglayici)

with sekme_liste:
    kayitlar = veri_katmani.oku()
    if kayitlar.empty:
        st.info("Henüz kayıt yok. 'Tek mesaj' veya 'Toplu yükleme' sekmesinden mesaj işleyin.")
    else:
        f1, f2 = st.columns(2)
        secili_turler = f1.multiselect("İhtiyaç türü", config.IHTIYAC_TURLERI, default=config.IHTIYAC_TURLERI)
        min_aciliyet = f2.slider("En düşük aciliyet", 1, 5, 1)
        filtreli = kayitlar[
            kayitlar["ihtiyac_turu"].apply(lambda t: bool(set(t) & set(secili_turler)))
            & (kayitlar["aciliyet"] >= min_aciliyet)
        ]
        st.subheader(f"Yardım haritası ({len(filtreli)} talep)")
        st_folium(yardim_haritasi(filtreli), height=480, use_container_width=True, returned_objects=[])
        st.subheader("Öncelik listesi")
        gosterim = filtreli.assign(ihtiyac_turu=filtreli["ihtiyac_turu"].apply(", ".join))[
            ["aciliyet", "konum", "ihtiyac_turu", "kisi_sayisi", "tekrar_sayisi", "temiz_metin", "zaman"]
        ]
        st.dataframe(gosterim, use_container_width=True, hide_index=True)
        st.download_button(
            "CSV olarak indir",
            gosterim.to_csv(index=False).encode("utf-8-sig"),
            file_name="enkaz_ai_oncelik_listesi.csv",
            mime="text/csv",
        )

with sekme_rapor:
    kayitlar = veri_katmani.oku()
    if kayitlar.empty:
        st.info("Rapor için önce mesaj işleyin.")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Toplam talep", len(kayitlar))
        m2.metric("Aciliyet 5", int((kayitlar["aciliyet"] == 5).sum()))
        m3.metric("Tahmini kişi sayısı", int(kayitlar["kisi_sayisi"].fillna(0).sum()))
        sol, sag = st.columns(2)
        with sol:
            st.markdown("**İhtiyaç türü dağılımı**")
            kategori = veri_katmani.kategori_dagilimi(kayitlar)
            st.bar_chart(kategori, x="ihtiyac_turu", y="talep_sayisi")
        with sag:
            st.markdown("**Aciliyet dağılımı**")
            aciliyet = veri_katmani.aciliyet_dagilimi(kayitlar)
            st.bar_chart(aciliyet.assign(aciliyet=aciliyet["aciliyet"].astype(str)), x="aciliyet", y="talep_sayisi")
        st.markdown("**İl bazında talepler**")
        st.dataframe(veri_katmani.il_dagilimi(kayitlar), use_container_width=True, hide_index=True)

with sekme_deger:
    st.write(
        "Aynı test kümesi klasik modele (TF-IDF + Lojistik Regresyon) ve seçili bilgi çıkarım "
        "motoruna verilir. LLM seçiliyse zero-shot ve few-shot ayrı ayrı ölçülür."
    )
    adet = st.slider("Değerlendirmede kullanılacak mesaj sayısı", 50, 500, 100, step=50)
    if st.button("Değerlendirmeyi çalıştır"):
        if saglayici != "kural":
            cikarici_al(saglayici)
        cubuk = st.progress(0.0)
        veri = ornek_veri_yukle().sample(n=adet, random_state=1)
        rapor = karsilastir(veri, saglayici, lambda i, t: cubuk.progress(i / t))
        cubuk.empty()
        st.caption(f"Test kümesi: {rapor['test_boyutu']} mesaj")
        st.dataframe(sonuc_tablosu(rapor), use_container_width=True, hide_index=True)
        kolonlar = st.columns(len(rapor["siniflandirma"]))
        for kolon, (ad, m) in zip(kolonlar, rapor["siniflandirma"].items()):
            kolon.markdown(f"**{ad}**")
            kolon.dataframe(
                pd.DataFrame(
                    m["karmasiklik_matrisi"],
                    index=["Gerçek: değil", "Gerçek: talep"],
                    columns=["Tahmin: değil", "Tahmin: talep"],
                )
            )
        st.markdown("**Bilgi çıkarım doğruluğu (gerçek talepler üzerinde)**")
        st.dataframe(pd.DataFrame(rapor["cikarim"]).T, use_container_width=True)
