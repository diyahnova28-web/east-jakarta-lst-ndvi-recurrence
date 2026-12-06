# Keberulangan panas permukaan dan vegetasi rendah di Jakarta Timur
Paket pendamping naskah. Analisis menggunakan 13 tanggal Landsat 8 dan 9 pada Juni–September 2023–2025 di sepuluh kecamatan Jakarta Timur.

## Isi
Piksel_BIG_LST_NDVI_Multitemporal_Jakarta_Timur.ipynb adalah notebook pengolahan dari folder penelitian. render_peta_revisi.py membentuk lima gambar dalam bahasa Indonesia dan Inggris. East_Jakarta_Landsat_Results_2023_2025_Revisi.zip berisi tabel dan raster keluaran yang digunakan untuk memeriksa naskah. penduduk_bps_jakarta_timur.csv memuat penduduk per kecamatan dari tabel kerja pengolahan.

## Penggunaan
1. Untuk memeriksa angka tanpa menjalankan pemrosesan citra, buka arsip hasil. Baca 07_parameter_analisis.json, 04_ambang_per_tanggal.csv, 12_tabel3_kecamatan_dan_penduduk.csv, 10b_perbandingan_satu_tanggal_dan_ndbi.csv, dan 11_komposisi_rdtr_area_berulang.csv. Ringkasan uji sensitivitas terdapat pada berkas 05b, 06c, dan 08b.
2. Untuk mengulang pengolahan, buka notebook di Sandbox Piksel BIG dengan lingkungan Python yang mendukung Open Data Cube, rasterio, geopandas, numpy, pandas, xarray, requests, planetary_computer dan matplotlib. Sesuaikan direktori data Landsat lokal di sel konfigurasi. Sediakan akses ke katalog yang dipakai notebook.
3. Letakkan batas_kecamatan_jakarta_timur.gpkg (BIG), rdtr_jakarta_timur.gpkg (Jakarta Satu), penduduk_bps_jakarta_timur.csv, dan worldpop_jakarta_timur.tif (WorldPop R2025A, turunan Jakarta Timur) pada folder kerja. Tiga berkas geospasial masukan tersebut tersedia di folder penelitian penulis dan tidak dibundel di sini. Jalankan sel dari atas ke bawah di lingkungan Piksel. Pemrosesan raster populasi dalam notebook memakai penyesuaian luas sel dan tetangga terdekat.
4. Untuk menggambar ulang, tempatkan arsip hasil asli dan batas_kecamatan_jakarta_timur.gpkg bersebelahan dengan render_peta_revisi.py. Jalankan python render_peta_revisi.py.
5. Untuk memeriksa luas utama, hitung piksel bernilai 1 dalam kelas_area_berulang.tif lalu kalikan 0,09 ha. Nilai 255 menunjukkan NoData. Untuk penduduk, jumlahkan dua kolom estimasi di tabel 12 secara terpisah sebelum pembulatan.

Paket ini merupakan salinan kerja untuk penulis. Publikasi eksternal dan penetapan lisensi merupakan keputusan penulis.
