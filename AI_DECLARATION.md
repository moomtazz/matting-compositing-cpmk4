# Deklarasi Penggunaan AI

| Alat | Tujuan | Prompt utama | Bagian dari AI | Yang saya ubah |
|---|---|---|---|---|
| Claude (Anthropic), Claude Code, model Opus 5.5 | Membaca soal, menyusun struktur repositori, menulis kode pipeline dan skrip eksperimen | "tolong buat [repositori dan kode untuk Tugas CPMK 4], lalu foto apa yang diminta" | `src/*.py`, `run_all.py`, `demo.py`, kerangka `README.md`, `PANDUAN_FOTO.md`, draf `HIPOTESIS.md` yang saya baca lalu saya setujui tanpa perubahan | _(isi sendiri: bagian yang kamu ubah atau tulis ulang, dan alasannya)_ |

AI tidak dipakai untuk membuat foto data, menulis analisis kasus gagal, maupun menulis perbandingan hipotesis dengan hasil.

## Contoh saran AI yang salah atau kurang tepat

_(isi sendiri dengan kejadian nyata selama mengerjakan. Satu kandidat yang sudah terlihat:)_

- **Saran AI:** harmonisasi Lab dijalankan dengan kekuatan penuh (1.0) sebagai bawaan, sesuai bunyi soal, tanpa peringatan apa pun.
- **Cara mendeteksi:** pada uji citra sintetis (`LOGBOOK.md`, 13-12-2026), objek oranye berubah menjadi kebiruan karena mean kanal a dan b objek ikut disamakan dengan latar, dan PSNR terhadap acuan turun dari 31,3 dB menjadi 13,1 dB.
- **Cara memperbaiki:** _(isi sendiri setelah melihat ablasi kekuatan harmonisasi pada foto asli)_

Kandidat kedua:

- **Saran AI:** panduan foto menganggap pasangan latar dan acuan bisa diambil dengan HP diam dan AE/AF terkunci, sehingga kedua foto langsung bisa dibandingkan piksel demi piksel.
- **Cara mendeteksi:** pada set 1 (`LOGBOOK.md`, 15-12-2026) HP bergeser sekitar 60 piksel dan ISO berubah dari 100 menjadi 200 karena AE/AF tidak mau terkunci, sehingga selisih median di luar objek mencapai 0,18.
- **Cara memperbaiki:** menambahkan `src/registrasi.py` yang menyejajarkan foto acuan dengan homografi SIFT dan RANSAC lalu menyamakan kecerahan per kanal, sehingga selisihnya turun menjadi 0,075.
