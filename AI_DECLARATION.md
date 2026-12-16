# Deklarasi Penggunaan AI

## Alat yang dipakai

Claude Code dengan model Claude Opus 5.5 dari Anthropic dipakai untuk membantu menulis kode pipeline dan skrip eksperimen, menyusun panduan foto, menjalankan eksperimen, mengisi survei persona, dan membantu menyusun analisis, slide, serta naskah video. Pemotretan kesepuluh foto beserta frame KTM, pemilihan objek dan lokasi, penyebaran survei ke responden asli, eksekusi notebook demo di Kaggle, dan pemeriksaan hasil secara visual dilakukan sendiri.

## Prompt utama

1. "tolong buat, lalu foto apa yang diminta" setelah AI membaca soal Tugas CPMK 4 di myITS Classroom
2. "oke pertama kamu jalanin sub agent untuk kerjain 5 persona untuk survei … kerjain yang 3 hipotesis gagal … videonya bikinin naskah, lalu buatin slide make template"
3. "jujur hasilnya gada yg kliatan alami tau, apalagi yg kucing, kek kenapa bercahaya semua", yang memicu perbaikan gambar survei

## Bagian yang dikerjakan dengan bantuan AI

| Bagian | Peran AI | Pemeriksaan yang dilakukan sendiri |
|---|---|---|
| Kode `src/`, `run_all.py`, `demo.py`, `buat_trimap.py`, `alat/buat_alpha_acuan.py` | Menulis kode matting, blending, harmonisasi, registrasi, metrik, pembuat trimap, dan alpha acuan | Memeriksa hasil komposit, trimap, dan zoom tepi, lalu meminta perbaikan saat hasilnya terlihat tidak alami |
| Panduan foto | Menyusun daftar foto dan cara memotret | Memotret sendiri, memilih objek dan lokasi, serta mengganti foto diri dengan kucing |
| Hipotesis | Menyusun draf `HIPOTESIS.md` | Membaca dan menyetujui sebelum eksperimen pada foto asli |
| Survei | Mengisi survei dengan lima persona AI dan membuat Google Form | Menyebarkan form ke lima responden asli, yang hasilnya dilaporkan terpisah |
| Analisis dan logbook | Menyusun `ANALISIS.md`, termasuk kasus gagal dan perbandingan hipotesis, serta mencatat logbook | Memberikan input dan memeriksa kecocokan analisis dengan gambar hasil |
| Slide, naskah video, dan notebook demo Kaggle | Menyusun slide dengan template ITS, naskah video, dan notebook demo | Mereview slide, merekam video, dan menjalankan demo |

## Kasus saran atau kode AI yang salah

| Saran atau kode AI | Bagaimana kesalahannya ketahuan | Perbaikan | Bukti |
|---|---|---|---|
| Gambar survei dibuat dengan harmonisasi Lab kekuatan penuh (1,0), sama dengan parameter bawaan eksperimen | Saat melihat Google Form, semua pilihan terlihat tidak alami dan kucing hitam berubah menjadi abu-abu bercahaya, karena transfer statistik menyamakan kecerahan kucing dengan ruang rapat yang terang. Satu jawaban responden sudah terlanjur masuk dengan gambar lama | Gambar survei dibuat ulang dengan kekuatan 0,25, survei persona diulang, gambar di Google Form diganti, dan jawaban yang masuk sebelum perbaikan tidak dihitung | `LOGBOOK.md` 16-12-2026, commit `79090e5` |
| Panduan foto menganggap foto latar dan foto acuan bisa diambil dengan HP diam dan AE/AF terkunci, sehingga keduanya langsung bisa dibandingkan piksel demi piksel | Pada set 1 HP bergeser sekitar 60 piksel dan ISO berubah dari 100 menjadi 200 karena AE/AF tidak mau terkunci, sehingga selisih median di luar objek mencapai 0,18 | Menambahkan `src/registrasi.py` yang menyejajarkan foto acuan dengan homografi SIFT dan RANSAC lalu menyamakan kecerahan per kanal, sehingga selisihnya turun menjadi 0,075 | `LOGBOOK.md` 15-12-2026, commit `e7624f8`, `hasil/tabel_registrasi.csv` |
| Trimap untuk keempat objek dibuat dengan GrabCut dari kotak kasar | GrabCut menelan keset gelap di bawah kucing hitam dan tembok di sela daun lidah mertua, karena warnanya mirip objek | `buat_trimap.py` memakai cara yang berbeda untuk tiap objek, misalnya ambang kecerahan untuk kucing, dan menandai lubang pegangan tumbler sebagai latar | `LOGBOOK.md` 16-12-2026, commit `379b3db` |
