import folium
import pandas as pd

from enkaz_ai.config import ACILIYET_RENKLERI

DEPREM_BOLGESI_MERKEZI = (37.2, 37.0)


def yardim_haritasi(talepler: pd.DataFrame) -> folium.Map:
    harita = folium.Map(location=DEPREM_BOLGESI_MERKEZI, zoom_start=7, tiles="OpenStreetMap")
    if talepler.empty:
        return harita
    konumlu = talepler.dropna(subset=["enlem", "boylam"])
    for _, satir in konumlu.iterrows():
        kisi = satir["kisi_sayisi"] if pd.notna(satir["kisi_sayisi"]) else "?"
        aciklama = (
            f"<b>{satir['konum']}</b><br>"
            f"İhtiyaç: {', '.join(satir['ihtiyac_turu'])}<br>"
            f"Kişi: {kisi}<br>"
            f"Aciliyet: {satir['aciliyet']}<br>"
            f"Paylaşım: {satir['tekrar_sayisi']} kez<br>"
            f"<i>{satir['temiz_metin']}</i>"
        )
        folium.Marker(
            location=[satir["enlem"], satir["boylam"]],
            popup=folium.Popup(aciklama, max_width=300),
            tooltip=f"Aciliyet {satir['aciliyet']} – {satir['konum']}",
            icon=folium.Icon(color=ACILIYET_RENKLERI.get(int(satir["aciliyet"]), "gray"), icon="info-sign"),
        ).add_to(harita)
    if len(konumlu) > 0:
        harita.fit_bounds(konumlu[["enlem", "boylam"]].values.tolist(), max_zoom=12)
    return harita
