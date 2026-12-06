"""
Skrip otomatis untuk merender seluruh visualisasi revisi Tahap 2 (versi Bahasa
Indonesia *_ID.png dan Bahasa Inggris *_EN.png) dari arsip hasil analisis
East_Jakarta_Landsat_Results_2023_2025_Revisi.zip.

Kompatibel dengan lingkungan Piksel Sandbox (rasterio) maupun QGIS Python (osgeo.gdal).
Jalankan:
    python render_peta_revisi.py
"""

from pathlib import Path
import tempfile
import zipfile

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

try:
    import rasterio
    from rasterio.plot import plotting_extent
    HAS_RASTERIO = True
except ImportError:
    from osgeo import gdal
    gdal.UseExceptions()
    HAS_RASTERIO = False

WORKDIR = Path(__file__).resolve().parent
ZIP_PATH = WORKDIR / "East_Jakarta_Landsat_Results_2023_2025_Revisi.zip"
GPKG_PATH = WORKDIR / "batas_kecamatan_jakarta_timur.gpkg"

NORMALISASI_KECAMATAN = {
    "Kramatjati": "Kramat Jati",
    "Pulogadung": "Pulo Gadung",
}


def read_tif(path):
    """Baca band-1 GeoTIFF beserta extent (xmin, xmax, ymin, ymax) dan WKT CRS."""
    if HAS_RASTERIO:
        with rasterio.open(path) as src:
            arr = src.read(1)
            extent = plotting_extent(src)
            crs_wkt = src.crs.to_wkt() if src.crs else None
            nodata = src.nodata
        return arr, extent, crs_wkt, nodata

    ds = gdal.Open(str(path))
    band = ds.GetRasterBand(1)
    arr = band.ReadAsArray()
    nodata = band.GetNoDataValue()
    gt = ds.GetGeoTransform()
    xmin = gt[0]
    ymax = gt[3]
    xmax = xmin + gt[1] * ds.RasterXSize
    ymin = ymax + gt[5] * ds.RasterYSize
    crs_wkt = ds.GetProjection()
    ds = None
    return arr, (xmin, xmax, ymin, ymax), crs_wkt, nodata


def find_district_column(gdf):
    for col in gdf.columns:
        if any(k in col.lower() for k in ("wadmkc", "namobj", "kec", "name")):
            return col
    raise KeyError("Kolom nama kecamatan tidak ditemukan pada GeoPackage.")


def add_scalebar_and_north(ax, extent, lang="ID", length_m=3000):
    """Tambahkan batang skala dan panah utara (U untuk ID, N untuk EN)."""
    xmin, xmax, ymin, ymax = extent
    dx = xmax - xmin
    dy = ymax - ymin

    x0 = xmin + 0.05 * dx
    y0 = ymin + 0.05 * dy
    ax.plot([x0, x0 + length_m], [y0, y0], color="#1f2937", linewidth=2.5)
    ax.text(
        x0 + length_m / 2, y0 + 0.015 * dy, f"{length_m // 1000} km",
        ha="center", va="bottom", fontsize=8.5, color="#1f2937", fontweight="bold",
    )

    nx = xmax - 0.07 * dx
    ny_tip = ymax - 0.05 * dy
    ny_base = ymax - 0.13 * dy
    north_lbl = "U" if lang == "ID" else "N"
    ax.annotate(
        north_lbl, xy=(nx, ny_tip), xytext=(nx, ny_base),
        ha="center", va="center", fontsize=10, fontweight="bold", color="#1f2937",
        arrowprops=dict(arrowstyle="-|>", color="#1f2937", lw=1.5),
    )


def render_fig1_location(batas, extent, lang="ID"):
    """Gambar 1: Peta Lokasi Penelitian 10 Kecamatan di Jakarta Timur."""
    fig, ax = plt.subplots(figsize=(7.6, 8.2), constrained_layout=True)

    cmap = plt.get_cmap("tab20")
    colors = [cmap(i / 10.0) for i in range(len(batas))]
    batas.plot(ax=ax, color=colors, edgecolor="#1f2937", linewidth=0.9, alpha=0.72)

    # Geser label kecil agar tidak bertumpuk di utara (Matraman/Pulo Gadung/Jatinegara)
    offsets = {
        "Matraman": (-550, 200),
        "Pulo Gadung": (350, 250),
        "Jatinegara": (-450, -150),
        "Kramat Jati": (-250, -250),
        "Makasar": (300, 150),
    }
    for _, row in batas.iterrows():
        nama = row["kecamatan"]
        pt = row.geometry.representative_point()
        ox, oy = offsets.get(nama, (0, 0))
        ax.text(
            pt.x + ox, pt.y + oy, f"{nama}\n({row['luas_km2']:.1f} km²)",
            ha="center", va="center", fontsize=8.0, fontweight="bold", color="#111827",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#9ca3af", lw=0.5, alpha=0.86),
        )

    xmin, xmax, ymin, ymax = extent
    pad_x = (xmax - xmin) * 0.06
    pad_y = (ymax - ymin) * 0.05
    ax.set_xlim(xmin - pad_x, xmax + pad_x)
    ax.set_ylim(ymin - pad_y, ymax + pad_y)
    add_scalebar_and_north(ax, (xmin - pad_x, xmax + pad_x, ymin - pad_y, ymax + pad_y), lang=lang)

    ax.set_xlabel("Easting UTM 48S (m)" if lang == "EN" else "Timur / Easting UTM 48S (m)", fontsize=9.5)
    ax.set_ylabel("Northing UTM 48S (m)" if lang == "EN" else "Utara / Northing UTM 48S (m)", fontsize=9.5)
    ax.tick_params(labelsize=8)
    ax.grid(True, linestyle=":", alpha=0.35, color="#6b7280")

    title = (
        "Peta Lokasi Penelitian: 10 Kecamatan di Kota Administrasi Jakarta Timur"
        if lang == "ID"
        else "Study Area: Ten Sub-Districts of East Jakarta Administrative City"
    )
    ax.set_title(title, fontsize=11.5, fontweight="bold", pad=10)

    out_name = "gambar1_lokasi_penelitian_ID.png" if lang == "ID" else "gambar1_study_area_location_EN.png"
    fig.savefig(WORKDIR / out_name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_name


def render_fig2_frequency(freq_utama, n_valid, batas, extent, n_dates, lang="ID"):
    """Gambar 2: Frekuensi rata-rata tahunan & cakupan pengamatan (L8 + L9)."""
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.2), constrained_layout=True)

    cmap1 = plt.get_cmap("inferno").copy()
    cmap1.set_bad("#b0b8c1")
    im1 = axes[0].imshow(freq_utama, extent=extent, origin="upper", cmap=cmap1, vmin=0, vmax=100, interpolation="nearest")
    batas.boundary.plot(ax=axes[0], color="#676767", linewidth=0.55)
    axes[0].set_title("(a) Frekuensi rata-rata tahunan" if lang == "ID" else "(a) Mean annual co-occurrence frequency", fontsize=11)
    axes[0].set_axis_off()
    add_scalebar_and_north(axes[0], extent, lang=lang)
    axes[0].legend(
        handles=[Patch(facecolor="#b0b8c1", edgecolor="none", label="Tidak memenuhi syarat" if lang == "ID" else "Ineligible")],
        loc="lower right", frameon=True, fontsize=8.5,
    )
    fig.colorbar(im1, ax=axes[0], shrink=0.63, label="Kemunculan bersama (%)" if lang == "ID" else "High LST & low NDVI (%)")

    cmap2 = plt.get_cmap("viridis").copy()
    cmap2.set_bad("white")
    im2 = axes[1].imshow(n_valid, extent=extent, origin="upper", cmap=cmap2, vmin=0, vmax=n_dates, interpolation="nearest")
    batas.boundary.plot(ax=axes[1], color="#676767", linewidth=0.55)
    axes[1].set_title("(b) Cakupan pengamatan" if lang == "ID" else "(b) Valid observations per pixel", fontsize=11)
    axes[1].set_axis_off()
    fig.colorbar(im2, ax=axes[1], shrink=0.63, label="Jumlah tanggal valid" if lang == "ID" else "Number of valid dates")

    sup = (
        f"Jakarta Timur • Landsat 8 & 9 ({n_dates} tanggal) • Juni–September, 2023–2025"
        if lang == "ID"
        else f"East Jakarta • Landsat 8 & 9 ({n_dates} dates) • June–September, 2023–2025"
    )
    fig.suptitle(sup, fontsize=12.5, fontweight="bold")
    out_name = "gambar2_frekuensi_dan_observasi_ID.png" if lang == "ID" else "gambar2_frequency_and_observations_EN.png"
    fig.savefig(WORKDIR / out_name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_name


def render_fig3_recurrent(freq_utama, freq_gab, kelas_utama, n_valid, batas, extent, lang="ID"):
    """Gambar 3: Area berulang bobot tahun sama vs penggabungan tanggal."""
    layak_mask = ~np.isnan(freq_utama)
    panel_a = np.full(kelas_utama.shape, 255, dtype=np.uint8)
    panel_a[~np.isnan(n_valid) & ~layak_mask] = 2
    panel_a[layak_mask & (kelas_utama == 0)] = 0
    panel_a[layak_mask & (kelas_utama == 1)] = 1

    panel_b = np.full(kelas_utama.shape, 255, dtype=np.uint8)
    panel_b[~np.isnan(n_valid) & ~layak_mask] = 2
    panel_b[layak_mask & (freq_gab < 50)] = 0
    panel_b[layak_mask & (freq_gab >= 50)] = 1

    cmap_cls = ListedColormap(["#e5e7eb", "#b45309", "#9ca3af"])
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.4), constrained_layout=True)
    target_labels = {"Matraman", "Jatinegara", "Kramat Jati", "Cakung"}

    titles = (
        ["(a) Bobot tahun sama", "(b) Penggabungan tanggal"]
        if lang == "ID"
        else ["(a) Equal annual weights", "(b) Pooled valid dates"]
    )
    for ax, data, title in zip(axes, [np.ma.masked_equal(panel_a, 255), np.ma.masked_equal(panel_b, 255)], titles):
        ax.imshow(data, extent=extent, origin="upper", cmap=cmap_cls, vmin=0, vmax=2, interpolation="nearest")
        batas.boundary.plot(ax=ax, color="#4b5563", linewidth=0.6)
        for _, row in batas.iterrows():
            nama = row["kecamatan"]
            if nama in target_labels:
                pt = row.geometry.representative_point()
                ax.plot(pt.x, pt.y, marker="o", markersize=4, color="#111827")
                ax.text(
                    pt.x, pt.y + 420, nama, ha="center", va="bottom", fontsize=8.5, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.82),
                )
        ax.set_title(title, fontsize=11)
        ax.set_axis_off()

    add_scalebar_and_north(axes[0], extent, lang=lang)
    labels_leg = (
        ["Berulang (≥50%)", "Layak, di bawah 50%", "Observasi tidak memadai"]
        if lang == "ID"
        else ["Recurrent (≥50%)", "Eligible, below 50%", "Insufficient observations"]
    )
    fig.legend(
        handles=[
            Patch(facecolor="#b45309", label=labels_leg[0]),
            Patch(facecolor="#e5e7eb", label=labels_leg[1]),
            Patch(facecolor="#9ca3af", label=labels_leg[2]),
        ],
        loc="lower center", ncol=3, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, -0.04),
    )

    out_name = "gambar3_area_berulang_ID.png" if lang == "ID" else "gambar3_recurrent_area_EN.png"
    fig.savefig(WORKDIR / out_name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_name


def render_fig4_lodo(df_lodo, df_ringkas, df_rentang, lang="ID"):
    """Gambar 4: Stabilitas peringkat LODO (a) dan rentang proporsi per kecamatan (b)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 6.2), constrained_layout=True)

    # Panel (a): Heatmap/line stabilitas peringkat
    rank_cols = [c for c in df_lodo.columns if c.startswith("rank_tanpa_")]
    dates = [c.replace("rank_tanpa_", "") for c in rank_cols]
    sensor_map = dict(zip(df_ringkas["tanggal_dibuang"], df_ringkas["sensor"]))
    x_labels = [f"{d[2:]}\n({sensor_map.get(d, '')})" for d in dates]

    df_plot = df_lodo.sort_values("peringkat_utama").reset_index(drop=True)
    x = np.arange(len(dates))
    palette = plt.get_cmap("tab10")
    for idx, row in df_plot.iterrows():
        y_vals = [row[c] for c in rank_cols]
        lw = 2.4 if row["kecamatan"] in {"Matraman", "Jatinegara", "Kramat Jati", "Cakung", "Pasar Rebo"} else 1.3
        alpha = 0.95 if row["kecamatan"] in {"Cakung", "Pasar Rebo", "Matraman", "Jatinegara", "Kramat Jati"} else 0.55
        axes[0].plot(x, y_vals, marker="o", markersize=4.5, linewidth=lw, alpha=alpha, color=palette(idx % 10),
                     label=f"{int(row['peringkat_utama'])}. {row['kecamatan']}")

    axes[0].invert_yaxis()
    axes[0].set_yticks(range(1, 11))
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(x_labels, rotation=45, ha="right", fontsize=7.5)
    axes[0].set_ylabel("Peringkat kecamatan" if lang == "ID" else "Sub-district rank", fontsize=9.5)
    axes[0].set_xlabel("Tanggal yang dihapus pada uji LODO" if lang == "ID" else "Omitted date in LODO test", fontsize=9.5)
    axes[0].set_title(
        "(a) Stabilitas peringkat (13 skenario LODO, ρ = 0,988–1,000)"
        if lang == "ID"
        else "(a) Rank stability (13 LODO scenarios, ρ = 0.988–1.000)",
        fontsize=10.5,
    )
    axes[0].grid(True, linestyle=":", alpha=0.4)
    axes[0].legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=7.8, frameon=False)

    # Panel (b): Rentang proporsi min-maks
    dr = df_rentang.sort_values("peringkat_utama", ascending=False).reset_index(drop=True)
    y_pos = np.arange(len(dr))
    axes[1].hlines(y=y_pos, xmin=dr["prop_min_pct"], xmax=dr["prop_max_pct"], color="#d97706", linewidth=4.5, alpha=0.85,
                   label="Rentang LODO" if lang == "ID" else "LODO range")
    axes[1].scatter(dr["proporsi_utama_pct"], y_pos, color="#111827", zorder=3, s=38,
                    label="Skenario utama" if lang == "ID" else "Main scenario")
    for yp, (_, r) in zip(y_pos, dr.iterrows()):
        axes[1].text(r["prop_max_pct"] + 0.7, yp, f"{r['prop_min_pct']:.1f}–{r['prop_max_pct']:.1f}%",
                     va="center", fontsize=8.0, color="#374151")

    axes[1].set_yticks(y_pos)
    axes[1].set_yticklabels([f"#{int(r['peringkat_utama'])} {r['kecamatan']}" for _, r in dr.iterrows()], fontsize=8.8)
    axes[1].set_xlim(0, dr["prop_max_pct"].max() + 10)
    axes[1].set_xlabel("Proporsi area berulang (%)" if lang == "ID" else "Recurrent area share (%)", fontsize=9.5)
    axes[1].set_title(
        "(b) Rentang proporsi area berulang per kecamatan"
        if lang == "ID"
        else "(b) Recurrent share range by sub-district",
        fontsize=10.5,
    )
    axes[1].grid(True, axis="x", linestyle=":", alpha=0.4)
    axes[1].legend(loc="lower right", fontsize=8.5)

    out_name = "gambar4_uji_leave_one_date_out_ID.png" if lang == "ID" else "gambar4_leave_one_date_out_EN.png"
    fig.savefig(WORKDIR / out_name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_name


def render_fig5_value_and_rdtr(df_bu, df_rdtr, lang="ID"):
    """Gambar 5: Pemilahan suhu lahan terbangun (a) dan komposisi zonasi RDTR (b)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.4, 6.2), constrained_layout=True)

    # Panel (a): Built-up Berulang vs Non-Berulang LST
    db = df_bu[df_bu["kecamatan"] != "Jakarta Timur (Total)"].sort_values("delta_lst_c", ascending=True).reset_index(drop=True)
    y = np.arange(len(db))
    axes[0].hlines(y=y, xmin=db["lst_builtup_nonberulang_c"], xmax=db["lst_builtup_berulang_c"], color="#9ca3af", lw=2.5)
    axes[0].scatter(db["lst_builtup_nonberulang_c"], y, color="#2563eb", s=55, zorder=3,
                    label="Terbangun non-berulang" if lang == "ID" else "Non-recurrent built-up")
    axes[0].scatter(db["lst_builtup_berulang_c"], y, color="#dc2626", s=55, zorder=3,
                    label="Terbangun berulang" if lang == "ID" else "Recurrent built-up")
    for yp, (_, r) in zip(y, db.iterrows()):
        axes[0].text(r["lst_builtup_berulang_c"] + 0.12, yp, f"+{r['delta_lst_c']:.2f} °C",
                     va="center", fontsize=8.0, fontweight="bold", color="#991b1b")

    axes[0].set_yticks(y)
    axes[0].set_yticklabels(db["kecamatan"], fontsize=8.8)
    axes[0].set_xlim(db["lst_builtup_nonberulang_c"].min() - 0.6, db["lst_builtup_berulang_c"].max() + 1.3)
    axes[0].set_xlabel("Rata-rata LST (°C)" if lang == "ID" else "Mean LST (°C)", fontsize=9.5)
    axes[0].set_title(
        "(a) Pemilahan suhu di dalam lahan terbangun (WorldCover)"
        if lang == "ID"
        else "(a) Thermal differentiation within built-up land",
        fontsize=10.5,
    )
    axes[0].grid(True, axis="x", linestyle=":", alpha=0.4)
    axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=8.5, frameon=False)

    # Panel (b): Stacked bar komposisi RDTR
    dr = df_rdtr.copy()
    dr["kecamatan"] = dr["kecamatan"].replace({"Jakarta Timur (Total)": "Jakarta Timur\n(Total)" if lang == "ID" else "East Jakarta\n(Total)"})
    order_kec = [
        "Matraman", "Jatinegara", "Kramat Jati", "Cakung", "Pasar Rebo",
        "Pulo Gadung", "Duren Sawit", "Ciracas", "Makasar", "Cipayung",
        "Jakarta Timur\n(Total)" if lang == "ID" else "East Jakarta\n(Total)",
    ]
    dr = dr.set_index("kecamatan").reindex(order_kec).iloc[::-1]

    cols_rdtr = [
        ("Permukiman (%)", "#f59e0b", "Permukiman" if lang == "ID" else "Residential"),
        ("Industri & Pergudangan (%)", "#7c3aed", "Industri & Pergudangan" if lang == "ID" else "Industrial & Warehousing"),
        ("Perdagangan, Jasa & Perkantoran (%)", "#ef4444", "Perdagangan & Jasa" if lang == "ID" else "Commercial & Services"),
        ("Jalan & Transportasi (%)", "#4b5563", "Jalan & Transportasi" if lang == "ID" else "Roads & Transport"),
        ("Fasilitas Umum & Lainnya (%)", "#3b82f6", "Fasilitas Umum" if lang == "ID" else "Public Facilities"),
        ("RTH, Pertanian & Badan Air (%)", "#10b981", "RTH & Air" if lang == "ID" else "Green Space & Water"),
    ]
    left = np.zeros(len(dr))
    y_r = np.arange(len(dr))
    for col, color, lbl in cols_rdtr:
        vals = dr[col].fillna(0).values
        axes[1].barh(y_r, vals, left=left, color=color, height=0.72, label=lbl, edgecolor="white", linewidth=0.4)
        left += vals

    axes[1].set_yticks(y_r)
    axes[1].set_yticklabels(dr.index, fontsize=8.5)
    axes[1].set_xlim(0, 100)
    axes[1].set_xlabel("Proporsi area berulang menurut zona RDTR (%)" if lang == "ID" else "Share of recurrent area by RDTR zone (%)", fontsize=9.5)
    axes[1].set_title(
        "(b) Komposisi zonasi RDTR DKI Jakarta (Pergub 31/2022)"
        if lang == "ID"
        else "(b) Zoning composition of recurrent areas (RDTR 2022)",
        fontsize=10.5,
    )
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.48, -0.13), ncol=3, fontsize=8.0, frameon=False)

    out_name = "gambar5_nilai_tambah_dan_rdtr_ID.png" if lang == "ID" else "gambar5_added_value_and_rdtr_EN.png"
    fig.savefig(WORKDIR / out_name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_name


def main():
    if not ZIP_PATH.is_file():
        raise FileNotFoundError(f"Arsip hasil tidak ditemukan: {ZIP_PATH}")

    batas = gpd.read_file(GPKG_PATH, layer="administrasi_ar_kecamatan")
    dist_col = find_district_column(batas)
    batas = batas[[dist_col, "geometry"]].rename(columns={dist_col: "kecamatan"})
    batas["kecamatan"] = batas["kecamatan"].astype(str).str.strip().replace(NORMALISASI_KECAMATAN)

    generated = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            zf.extractall(tmp)

        freq_utama, extent, crs_wkt, _ = read_tif(tmp / "frekuensi_utama_persen.tif")
        freq_utama = freq_utama.astype("float32")
        freq_utama[freq_utama < 0] = np.nan

        if crs_wkt:
            batas = batas.to_crs(crs_wkt)
        else:
            batas = batas.to_crs("EPSG:32748")
        batas = batas.dissolve(by="kecamatan", as_index=False)
        batas["luas_km2"] = batas.geometry.area / 1e6

        freq_gab, _, _, _ = read_tif(tmp / "frekuensi_gabungan_persen.tif")
        freq_gab = freq_gab.astype("float32")
        freq_gab[freq_gab < 0] = np.nan

        kelas_utama, _, _, _ = read_tif(tmp / "kelas_area_berulang.tif")
        n_valid, _, _, _ = read_tif(tmp / "observasi_valid_total.tif")
        n_valid = n_valid.astype("float32")
        n_valid[n_valid == 65535] = np.nan

        df_tgl = pd.read_csv(tmp / "05_jumlah_tanggal_per_tahun.csv")
        n_dates = int(df_tgl["tanggal_dipakai"].sum())
        df_lodo = pd.read_csv(tmp / "08_uji_leave_one_date_out.csv")
        df_ringkas = pd.read_csv(tmp / "08b_ringkasan_leave_one_date_out.csv")
        df_rentang = pd.read_csv(tmp / "08c_rentang_lodo_per_kecamatan.csv")
        df_bu = pd.read_csv(tmp / "10a_perbedaan_builtup_berulang.csv")
        df_rdtr = pd.read_csv(tmp / "11_komposisi_rdtr_area_berulang.csv")

        for lang in ("ID", "EN"):
            generated.append(render_fig1_location(batas, extent, lang=lang))
            generated.append(render_fig2_frequency(freq_utama, n_valid, batas, extent, n_dates, lang=lang))
            generated.append(render_fig3_recurrent(freq_utama, freq_gab, kelas_utama, n_valid, batas, extent, lang=lang))
            generated.append(render_fig4_lodo(df_lodo, df_ringkas, df_rentang, lang=lang))
            generated.append(render_fig5_value_and_rdtr(df_bu, df_rdtr, lang=lang))

    print("Berhasil merender 10 berkas gambar (ID & EN):")
    for g in generated:
        print(" -", g)


if __name__ == "__main__":
    main()
