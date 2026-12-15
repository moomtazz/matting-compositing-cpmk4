# Matting dan Compositing Foto Sendiri (Tugas CPMK 4 Visi Komputer)

Objek dengan tepi halus (bulu boneka, serat kemoceng, daun) dipotong dari fotonya dengan closed-form matting, lalu ditempel ke latar di kampus ITS dengan tiga cara blending yang dibandingkan secara kuantitatif dan kualitatif.

## Penugasan NRP

NRP 5054241031, sehingga D3 = 0, D2 = 3, dan D1 = 1.

| Digit | Aturan | Hasil |
|---|---|---|
| D1 = 1 (ganjil) | Track | **Track M: Matting & Compositing**, dengan alpha blending (feathering) sebagai baseline dan harmonisasi Lab (mean dan deviasi standar per kanal) |
| D2 = 3, 3 mod 3 = 0 | Metode pembanding wajib | **Laplacian pyramid blending, implementasi sendiri** (`src/blending.py`) |
| D3 = 0, 0 mod 2 = 0 | Variasi eksperimen | **Closed-form matting dengan trimap buatan sendiri** (`src/matting.py`, trimap di `data/trimap/`) |

## Metode

| Nama di hasil | Cara kerja |
|---|---|
| `feather` | Alpha dibulatkan menjadi mask biner, tepinya dihaluskan Gaussian (radius `feather`), lalu `I = a F + (1 - a) B` |
| `matte` | Alpha closed-form (Levin dkk., 2008) dan warna objek murni F hasil `estimate_foreground_ml` |
| `laplace` | Laplacian pyramid blending (Burt & Adelson, 1983) dengan mask alpha closed-form dan `level` tingkat |
| `+harmon` | Sebelum blending, mean dan deviasi standar tiap kanal Lab objek disamakan dengan latar (Reinhard dkk., 2001), dengan kekuatan `harmon` |

Foto acuan diambil sambil memegang HP, sehingga posisinya sedikit bergeser dari foto latar dan kecerahannya berbeda karena eksposur otomatis. Sebelum dibandingkan, `src/registrasi.py` menyejajarkan foto acuan ke foto latar dengan homografi dari titik SIFT (RANSAC) lalu menyamakan kecerahan tiap kanal memakai piksel latar yang tidak berubah. Jumlah titik cocok, pergeseran, dan faktor kecerahannya dicatat di `hasil/tabel_registrasi.csv`.

## Cara menjalankan

```bash
pip install -r requirements.txt
python run_all.py
```

`run_all.py` membaca `data/` dan menghasilkan semua tabel serta gambar di `hasil/`. Seed acak ditetapkan dari NRP, jadi urutan survei selalu sama.

Demo langsung dengan citra dan mask baru:

```bash
python demo.py --citra foto.jpg --kotak 0.2,0.3,0.8,0.9
python demo.py --citra foto.jpg --mask mask.png
python demo.py --citra foto.jpg --mask mask.png --level 2 --harmon 0.5
python demo.py --citra foto.jpg --mask mask.png --latar data/raw/bg_02.jpg --lebar 30
```

`--mask` boleh mask biner atau trimap. Mask biner diubah menjadi trimap dengan pita unknown selebar `--lebar` piksel. Tanpa `--mask`, mask awal dibuat dengan GrabCut dari kotak kasar `--kotak x0,y0,x1,y1` (relatif 0..1) di sekitar objek, sehingga foto baru bisa langsung diproses. GrabCut cenderung mengisi lubang yang dikelilingi objek, misalnya celah pegangan gelas, jadi untuk hasil terbaik tetap pakai trimap buatan sendiri. Kalau `--acuan` diberikan, foto acuan disejajarkan dulu dengan `src/registrasi.py`. Hasilnya disimpan di `hasil_demo/`.

Pada laptop penulis, satu kali `demo.py` untuk citra 1000 piksel memakan sekitar 18 detik dari terminal baru, dengan rincian kira-kira 7 detik impor pustaka, 1 detik GrabCut, 3 detik pemrosesan, dan sisanya membaca foto serta menyimpan gambar. Kalau dijalankan berulang dalam satu sesi Python atau Jupyter (`%run demo.py ...`), waktunya turun menjadi sekitar 9 detik.

| Parameter | Arti | Bawaan |
|---|---|---|
| `--level` | Jumlah tingkat Laplacian pyramid | 5 |
| `--feather` | Radius Gaussian untuk baseline feathering | 15 |
| `--harmon` | Kekuatan harmonisasi Lab, 0 sampai 1 | 1.0 |
| `--lebar` | Lebar pita unknown trimap otomatis (piksel) | 10 |
| `--cx`, `--cy`, `--tinggi` | Posisi tengah-bawah dan tinggi objek di latar (pecahan) | 0.5, 0.95, 0.6 |

## Data

| Lokasi | Isi |
|---|---|
| `data/raw/` | Foto asli dengan EXIF utuh (`fg_` objek, `bg_` latar, `ref_` acuan, `nrp_` frame NRP). Daftarnya di `PANDUAN_FOTO.md` |
| `data/trimap/` | Trimap buatan sendiri, nama = nama foto objek, misalnya `fg_01.png` |
| `data/gt_alpha/` | Alpha acuan anotasi manual 200×200, nama `fg_01__x<X>_y<Y>.png` dengan X, Y = pojok kiri atas crop di foto asli |
| `data/pasangan.csv` | Daftar komposisi. Salin dari `data/pasangan_contoh.csv` |
| `data/survei_suara.csv` | Suara responden dengan kolom `responden,id,pilihan` |

### Membuat trimap

```bash
python buat_trimap.py
```

Skrip ini membaca kotak kasar di sekitar setiap objek dari `data/kotak_trimap.csv`, lalu membuat mask biner dengan salah satu dari dua cara. GrabCut dipakai untuk boneka dan tumbler, sedangkan ambang keabuan dipakai untuk tanaman dan kucing karena objeknya jauh lebih gelap dari latar dan GrabCut ikut mengambil keset di bawah kucing. Kolom `latar_paksa` menandai wilayah yang pasti latar, misalnya celah pegangan tumbler dan lis hitam di belakang pot. Mask lalu diubah menjadi trimap dengan erosi dan dilasi selebar kolom `lebar`, dan pratinjaunya disimpan di `hasil/gambar/trimap_<foto>.jpg` dengan wilayah unknown berwarna kuning.

Kalau pratinjau menunjukkan bagian yang salah, buka `data/trimap/<foto>.png` di [photopea.com](https://www.photopea.com) lalu perbaiki dengan kuas hitam (latar), putih (objek), atau abu-abu `#808080` (unknown).

### Membuat alpha acuan (minimal 2 crop)

1. Pilih wilayah 200×200 yang banyak bulu atau serat di `fg_01` dan `fg_03`, lalu catat koordinat pojok kiri atasnya dari panel Info.
2. Buat alpha dengan **Select → Refine Edge**, lalu koreksi helai demi helai dengan kuas pada zoom besar. Putih berarti objek dan hitam berarti latar.
3. Potong tepat 200×200 dan simpan sebagai `data/gt_alpha/fg_01__x<X>_y<Y>.png`.

### Mengisi `pasangan.csv`

`cx`, `cy`, dan `tinggi` menentukan letak objek di latar. Untuk pasangan yang punya `ref`, buka `hasil/gambar/komposit_<id>.png`, bandingkan dengan kolom acuan, lalu ubah angkanya sampai objek sejajar.

## Keluaran

| Berkas di `hasil/` | Isi |
|---|---|
| `tabel_komposit.csv` | PSNR, SSIM, LPIPS terhadap acuan (seluruh citra dan sekitar objek) |
| `tabel_matte.csv` | SAD dan MSE alpha di wilayah unknown crop acuan |
| `tabel_lab.csv` | Selisih mean L, a, b objek dan latar sekitarnya, sebelum dan sesudah harmonisasi |
| `tabel_waktu.csv` | Waktu proses per langkah |
| `tabel_registrasi.csv` | Hasil penyejajaran foto acuan ke foto latar |
| `ablasi_level.csv`, `ablasi_lebar_pita.csv`, `ablasi_harmon.csv` | Hasil ablasi, grafiknya di `gambar/` |
| `gambar/` | Grid berdampingan, potongan zoom tepi, alpha vs acuan |
| `survei/` | Hasil tiga metode dengan urutan acak (A/B/C) dan `kunci.csv` |

## Izin foto

Semua foto diambil sendiri di kamar kos dan lingkungan kampus ITS. Orang yang muncul di foto: belum ada.

## Referensi

- Levin, A., Lischinski, D., & Weiss, Y. (2008). A Closed-Form Solution to Natural Image Matting. IEEE TPAMI, 30(2), 228–242.
- Burt, P. J., & Adelson, E. H. (1983). A Multiresolution Spline with Application to Image Mosaics. ACM Transactions on Graphics, 2(4), 217–236.
- Reinhard, E., Ashikhmin, M., Gooch, B., & Shirley, P. (2001). Color Transfer between Images. IEEE Computer Graphics and Applications, 21(5), 34–41.
- Germer, T., Uelwer, T., Conrad, S., & Harmeling, S. (2020). PyMatting: A Python Library for Alpha Matting. Journal of Open Source Software, 5(54), 2481.
