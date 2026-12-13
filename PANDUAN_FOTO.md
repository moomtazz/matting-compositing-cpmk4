# Panduan foto Tugas CPMK 4 (Track M)

Semua foto diambil sendiri dengan HP. Totalnya 10 foto data ditambah 10 frame NRP, dan semuanya disimpan di `data/raw/`.

## Sebelum memotret

1. Kalau memakai iPhone, buka **Settings → Camera → Formats** lalu pilih **Most Compatible**, supaya foto tersimpan sebagai JPG karena OpenCV tidak bisa membaca HEIC.
2. Pakai mode **Foto** biasa dengan resolusi maksimum. Jangan pakai mode Portrait atau bokeh, filter, maupun beauty.
3. Siapkan selembar kertas bertuliskan **5054241031** dan **tanggal pemotretan** dengan spidol tebal.

## Daftar foto

| Nama file | Apa yang difoto | Di mana dan kapan | Gunanya |
|---|---|---|---|
| `fg_01.jpg` | Boneka berbulu, utuh di tengah frame | Kamar kos, **malam**, lampu kamar | Tepi halus 1 dan objek untuk pasangan beda cahaya |
| `fg_02.jpg` | Tanaman pot berdaun kecil atau tipis | Dalam ruangan dekat jendela, **siang** | Tepi halus 2 dan objek untuk pasangan siang vs malam |
| `fg_03.jpg` | Dirimu setengah badan, rambut terurai atau kerudung kain tipis, pakai timer | Depan tembok polos | Tepi halus 3 (rambut atau kain tipis) |
| `fg_04.jpg` | Botol atau mug, berdiri di meja | Meja kos | Objek untuk pasangan yang punya foto acuan |
| `bg_01.jpg` | Ikon ITS (Bundaran ITS, Rektorat, atau Tower 2) **tanpa boneka**. **HP harus diam** (disandarkan atau pakai tripod) | Luar ruangan, **siang** | Latar dalam vs luar ruangan |
| `ref_01.jpg` | Tempat dan posisi HP **sama persis** dengan `bg_01`, tapi boneka `fg_01` sekarang diletakkan di situ | Sesaat setelah `bg_01` | Acuan PSNR/SSIM/LPIPS |
| `bg_02.jpg` | Sudut kampus di bawah lampu jalan atau taman | Luar ruangan, **malam** | Latar siang vs malam |
| `bg_03.jpg` | Ruang kelas, perpustakaan, atau lorong ITS | Dalam ruangan | Latar dengan cahaya mirip, sebagai pembanding mudah |
| `bg_04.jpg` | Meja lain (perpustakaan atau kantin) **tanpa botol**. **HP harus diam** | Dalam ruangan | Latar untuk acuan kedua |
| `ref_04.jpg` | Posisi HP **sama persis** dengan `bg_04`, tapi botol `fg_04` sekarang diletakkan di meja itu | Sesaat setelah `bg_04` | Acuan kedua dan kasus bayangan (objek tanpa bayangan tampak melayang) |

Setiap foto di atas didampingi **satu frame NRP**, yaitu foto kertas NRP dan tanggal di lokasi yang sama, sesaat sebelum atau sesudahnya. Beri nama `nrp_` ditambah nama foto pasangannya, misalnya `nrp_fg_01.jpg` atau `nrp_ref_04.jpg`.

## Supaya pasangan acuan bisa dibandingkan

- Waktu memotret `fg_01` dan `fg_04`, usahakan **sudut kamera, jarak, dan arah objek mirip** dengan saat nanti objek itu diletakkan di `ref_01` dan `ref_04`. Komposit kita harus bisa ditempatkan sejajar dengan foto acuan.
- Untuk `bg_01`/`ref_01` dan `bg_04`/`ref_04`, HP sama sekali tidak boleh bergeser atau di-zoom. Sandarkan HP pada tas atau tumpukan buku, lalu pakai timer 3 detik.

## Tips untuk foto objek (`fg_`)

- Objek harus tajam dan tidak goyang. Sisakan ruang di sekeliling objek dan jangan sampai terpotong frame.
- Latar di belakang objek sebaiknya polos dan warnanya berbeda dari objek, misalnya boneka putih di depan tembok gelap. Closed-form matting gagal kalau warna objek dan latar mirip.
- Tepi halus harus benar-benar terlihat, misalnya bulu boneka yang mencuat atau helai rambut yang lepas.

## Memindahkan foto ke laptop

Pakai kabel USB, Google Drive (unggah dari aplikasi Files atau Photos dengan kualitas asli), atau AirDrop/Quick Share. **Jangan lewat WhatsApp atau Telegram** karena EXIF-nya hilang. Simpan semuanya ke `data/raw/` tanpa diedit.

## Aturan lain

- Usahakan tidak ada orang lain di foto. Kalau ada, minta izin dan tulis pernyataannya di README.
- Foto data wajib **tidak boleh** dibuat dengan AI. Foto dari internet hanya boleh sebagai pembanding, dengan nama berawalan `ext_`.
