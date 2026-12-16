# Deklarasi Penggunaan AI

## Alat yang dipakai

Claude Code dengan model Claude Opus 5.5 dari Anthropic dipakai untuk membantu menulis kode, menyusun panduan, dan menyusun slide. Pemotretan, pemilihan objek dan lokasi, penyebaran survei, eksekusi demo, dan pemeriksaan hasil dilakukan sendiri.

## Prompt utama

1. "tolong buat, lalu foto apa yang diminta" setelah AI membaca soal Tugas CPMK 4
2. "videonya bikinin naskah, lalu buatin slide make template"

## Bagian yang dikerjakan dengan bantuan AI

| Bagian | Peran AI | Pemeriksaan yang dilakukan sendiri |
|---|---|---|
| Kode | Menulis kode pipeline dan eksperimen | Menjalankan dan memeriksa hasilnya |
| Panduan dan logbook | Menyusun panduan foto dan logbook | Memotret dan memberikan input |
| Slide | Menyusun slide dengan template ITS | Mereview isi slide |

## Kasus saran atau kode AI yang salah

| Saran atau kode AI | Bagaimana kesalahannya ketahuan | Perbaikan | Bukti |
|---|---|---|---|
| Gambar survei memakai harmonisasi Lab kekuatan penuh | Kucing hitam berubah menjadi abu-abu sehingga semua pilihan survei terlihat tidak alami | Kekuatan diturunkan menjadi 0,25 dan gambar survei dibuat ulang | `LOGBOOK.md` 16-12-2026 |
| Panduan foto menganggap HP bisa diam dan AE/AF bisa terkunci saat memotret latar dan acuan | Foto latar dan acuan bergeser sekitar 60 piksel dan kecerahannya berbeda | Menambahkan penyejajaran otomatis di `src/registrasi.py` | `LOGBOOK.md` 15-12-2026 |
