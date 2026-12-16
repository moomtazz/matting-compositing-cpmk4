# Analisis hasil

Semua angka di bawah berasal dari `hasil/` yang dihasilkan `python run_all.py`. Pasangan P1 (boneka ke tanaman) dan P4 (tumbler ke ambang jendela) punya foto acuan sehingga dinilai dengan PSNR, SSIM, dan LPIPS di sekitar objek, sedangkan P2 (lidah mertua ke kampus malam) dan P3 (kucing ke ruang rapat) dinilai lewat survei.

## Ringkasan survei

Survei diisi oleh lima persona AI dengan profil berbeda (fotografer, mahasiswa teknik sipil, desainer grafis, guru SD, dan mahasiswa DKV yang hobi VFX). Setiap persona melihat tiga hasil untuk tiap pasangan dalam urutan acak A/B/C tanpa mengetahui metodenya, lalu memilih yang paling terlihat alami. Gambar survei memakai harmonisasi dengan kekuatan 0,25, karena pada kekuatan penuh objek gelap memucat (kasus gagal 1) sehingga ketiga pilihan sama-sama tidak alami dan survei tidak lagi membandingkan cara blending. Suara dan alasannya ada di `data/survei_suara.csv`, dan rekapnya di `hasil/tabel_survei.csv`.

| Pasangan | feather | matte | laplace |
|---|---|---|---|
| P1 boneka → tanaman | 0 | 5 | 0 |
| P2 lidah mertua → kampus malam | 0 | 1 | 4 |
| P3 kucing → ruang rapat | 0 | 5 | 0 |
| P4 tumbler → ambang jendela | 0 | 5 | 0 |

Matte dipilih 16 dari 20 suara, sedangkan feather tidak pernah dipilih. Alasan yang paling sering disebut adalah halo atau garis warna latar lama di sekeliling objek pada feather dan kabut di tepi pada laplace. Laplace hanya menang di P2, karena daun lidah mertua bertepi tegas dan latar lama (tembok putih) tidak banyak terbawa ke trotoar yang gelap. Karena respondennya persona AI dan bukan manusia, hasil ini dipakai sebagai gambaran awal dan bukan bukti persepsi manusia.

Survei yang sama juga diisi responden asli lewat Google Form dengan gambar dan urutan A/B/C yang sama. Nama responden diganti kode R1–R5 di `data/survei_manusia.csv`, dan rekapnya ada di `hasil/tabel_survei_manusia.csv`. Satu jawaban yang masuk sebelum gambar diganti ke harmonisasi 0,25 tidak dihitung, karena responden itu menilai gambar lama dengan objek yang memucat.

| Pasangan | feather | matte | laplace |
|---|---|---|---|
| P1 boneka → tanaman | 1 | 3 | 1 |
| P2 lidah mertua → kampus malam | 1 | 2 | 2 |
| P3 kucing → ruang rapat | 0 | 5 | 0 |
| P4 tumbler → ambang jendela | 0 | 3 | 2 |

Kelima responden asli memilih `matte` 13 dari 20 kali, dengan pola yang mirip persona: `matte` menang di P1, P3, dan P4, sedangkan P2 terbagi rata antara `matte` dan `laplace`. Perbedaannya, responden asli lebih sering memilih `laplace` di P4 (2 dari 5) daripada persona (0 dari 5), mungkin karena tepi tumbler yang lebih lembut tidak terasa janggal bagi orang yang melihat sekilas. Secara umum penilaian persona tidak jauh dari persepsi manusia untuk gambar ini.

## Hipotesis dibandingkan dengan hasil

| Kode | Status | Bukti | Mengapa |
|---|---|---|---|
| H1 | Sebagian benar | Di P1 `matte` punya SSIM objek tertinggi (0,568) dan LPIPS objek terendah (0,378), dan dipilih kelima responden, tetapi PSNR objeknya (14,11 dB) sedikit di bawah `laplace` (14,15 dB) | Helai bulu memang tetap terlihat di zoom `matte`, tetapi selisih antarmetode kurang dari 0,06 dB karena nilai PSNR didominasi perbedaan pose dan kecerahan boneka antara foto objek dan foto acuan, bukan oleh tepi |
| H2 | Sebagian benar | `laplace` hanya menang di P2 (4 dari 5 suara), sedangkan di P3 dan P4 kelima persona memilih `matte`. Di zoom P3 `laplace` dan `feather` sama-sama memunculkan kabut putih di sekeliling kucing | Transisi frekuensi rendah yang lebar memang membuat sambungan cahaya halus, tetapi `laplace` dan `feather` memakai warna asli foto objek, sehingga tembok putih di belakang kucing ikut terbawa ke latar baru (lihat kasus gagal 2) |
| H3 | Sebagian benar | Harmonisasi penuh menurunkan selisih L dari 18,9 ke 1,6 (P1), 22,2 ke 6,4 (P2), 62,9 ke 4,8 (P3), dan 21,2 ke 7,0 (P4), semuanya lebih dari 50%, dan PSNR objek P1 turun dari 14,10 ke 11,83 dB. Namun PSNR turun terus sejak kekuatan 0, sehingga kekuatan terbaik menurut PSNR adalah 0, bukan 0,25–0,75 | Foto acuan diambil di tempat yang sama dengan latar, jadi warna objek di acuan memang sudah benar tanpa koreksi. Transfer statistik malah menggeser warna asli objek ke warna dominan latar, misalnya boneka krem menjadi kehijauan di P1 |
| H4 | Benar untuk P4 | Di P4 PSNR objek naik dari 12,89 dB (1 tingkat) ke puncak 13,41 dB (5 tingkat), lalu turun ke 12,82 dB (7 tingkat). Di P1 nilainya hampir tidak berubah (14,09–14,17 dB) | Di P4 latar lama (tembok biru) sangat berbeda dari latar baru, sehingga tingkat yang terlalu banyak membuat warna biru merembes jauh. Di P1 tepi boneka berbulu sudah lembut sehingga jumlah tingkat hampir tidak berpengaruh |
| H5 | Sebagian benar | SAD naik saat pita dilebarkan ke 40 px (bulu boneka 2,80 dan telinga kucing 0,64), tetapi SAD terendah justru di 3 px (1,65 dan 0,21), bukan di 10–20 px. Hanya MSE bulu boneka yang terendah di 10 px (0,021) | Trimap ablasi dibuat dari alpha closed-form yang sudah baik, sehingga pita 3 px sudah tepat berada di batas objek. Pita lebar menambah piksel tanpa batasan sehingga matting menebak lebih banyak dan galatnya naik |
| H6 | Benar | Di P3 `matte` tepi bawah kucing di atas keset abu-abu gelap terpotong kasar dan bercak, dan di P4 tumbler di semua metode tidak punya bayangan kontak sehingga tampak melayang dibanding foto acuan | Bulu hitam kucing dan keset gelap melanggar asumsi color line model karena warnanya hampir sama di jendela 3×3. Compositing hanya menempel piksel objek dan tidak memodelkan cahaya yang dihalangi objek |

## Kasus gagal

### Kasus gagal 1, kucing hitam menjadi abu-abu setelah harmonisasi (P3)

Gambar `hasil/gambar/zoom_P3.png`, baris bawah. Setelah harmonisasi penuh, kucing hitam berubah menjadi abu-abu kebiruan dengan bercak terang di dahi dan dada, padahal selisih L terhadap latar turun dari 62,9 menjadi 4,8.

Penyebabnya, transfer statistik Reinhard menganggap seluruh perbedaan warna objek dan latar berasal dari cahaya, sehingga mean dan deviasi standar L kucing disamakan dengan ruang rapat yang terang dan putih. Padahal kucing memang hitam, dan yang seharusnya dikoreksi hanya perbedaan cahaya (sekitar 3,4 stop dari EXIF), bukan warna permukaannya. Rasio deviasi standar yang dibatasi sampai 2 juga ikut memperkuat bagian bulu yang sedikit terang menjadi bercak putih.

Perbaikan yang diusulkan adalah memakai kekuatan 0,25–0,5 untuk objek yang sangat gelap atau sangat terang, atau hanya menggeser L dengan selisih kecerahan yang dihitung dari EXIF dan tidak menyamakan deviasi standar, sehingga warna permukaan objek tetap dipertahankan.

### Kasus gagal 2, kabut putih di sekeliling kucing pada feather dan Laplacian (P3)

Gambar `hasil/gambar/zoom_P3.png`, baris atas. Hasil `feather` dan `laplace` dikelilingi kabut putih selebar belasan piksel, sedangkan `matte` tidak.

Penyebabnya adalah color bleeding. Kucing difoto di depan tembok putih, sehingga piksel di sekitar tepinya adalah campuran bulu hitam dan tembok putih. `feather` mengaburkan mask biner ke luar objek, sehingga piksel tembok di luar tepi ikut ditempel dengan bobot kecil, sedangkan `laplace` mencampur pita frekuensi rendah dengan mask yang sangat halus, sehingga kecerahan tembok tersebar lebih lebar lagi. Keduanya memakai warna asli foto objek, sedangkan `matte` memakai warna objek murni F hasil `estimate_foreground_ml`, sehingga tembok putih sudah dibuang dari tepi.

Perbaikan yang diusulkan adalah memakai F hasil estimasi warna objek juga untuk `feather` dan `laplace`, atau mengikis mask beberapa piksel sebelum dihaluskan supaya kabut tidak melewati tepi objek.

### Kasus gagal 3, sisa tembok biru di sekitar pegangan tumbler (P4)

Gambar `hasil/gambar/zoom_P4.png`. Pada `matte` ada bercak biru tegas di bawah pegangan dan di tepi kanan tumbler, dan setelah harmonisasi bercak itu menjadi biru tua yang lebih mencolok, sedangkan foto acuan sama sekali tidak berwarna biru.

Penyebabnya adalah trimap. Mask GrabCut untuk tumbler sempat menelan sebagian tembok biru di sela pegangan dan di bayangan tepi kanan, dan meskipun lubang pegangan sudah dipaksa menjadi latar, sisa di luar kotak paksa tetap tertandai pasti objek. Closed-form matting tidak bisa memperbaiki wilayah yang sudah dinyatakan pasti objek, sehingga alpha di sana bernilai 1 dan warna biru ikut ditempel. Di `feather` dan `laplace` bercak itu kabur sehingga kurang terlihat, sedangkan `matte` mempertahankannya dengan tegas.

Perbaikan yang diusulkan adalah memperluas kotak latar paksa di sekitar pegangan atau merapikan trimap secara manual di Photopea, lalu menjalankan ulang. Untuk efek melayang, bayangan kontak sederhana bisa ditambahkan dengan menggelapkan latar di bawah objek memakai alpha yang dipipihkan dan dikaburkan.
