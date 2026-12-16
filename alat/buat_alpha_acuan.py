"""Membuat alpha acuan (ground truth) untuk potongan 200x200 di data/gt_alpha/kerja/.

Metodenya keying dengan warna latar yang diketahui, sengaja dibuat berbeda dari
closed-form matting yang dinilai supaya acuan tidak menilai dirinya sendiri.

1. Mask kasar objek dari satu sifat warna yang membedakan objek dan latar
   (kroma untuk bulu putih di atas kain biru, kecerahan untuk kucing hitam di depan tembok).
   Untuk bulu boneka alpha diambil yang terkecil dari proyeksi RGB dan proyeksi kroma.
2. Di dalam mask yang dikikis alpha = 1, di luar mask yang dilebarkan alpha = 0.
3. Di pita tepi, warna latar B dan warna objek F diperkirakan dengan inpainting dari
   piksel yang pasti latar dan pasti objek, lalu alpha = proyeksi (I - B) pada (F - B).

Hasilnya diperiksa dengan mata lewat hasil/gambar/acuan_<nama>.png.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

AKAR = Path(__file__).resolve().parent.parent
KERJA = AKAR / "data" / "gt_alpha" / "kerja"
KELUAR = AKAR / "data" / "gt_alpha"
GAMBAR = AKAR / "hasil" / "gambar"

# nama potongan: (sifat warna, ambang, arah, lebar pita dalam, lebar pita luar)
ATURAN = {
    "fg_01__x643_y3594": ("kroma", 18, "kurang", 4, 30),
    "fg_03__x1481_y2376": ("terang", 85, "kurang", 3, 6),
}


def sifat(citra, jenis):
    if jenis == "kroma":
        lab = cv2.cvtColor(citra, cv2.COLOR_BGR2LAB).astype(np.float64)
        return np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    return cv2.GaussianBlur(citra, (5, 5), 0).astype(np.float64).mean(2)


def lingkaran(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def buat(nama, jenis, ambang, arah, dalam, luar):
    citra = cv2.imread(str(KERJA / f"{nama}_foto.png"))
    v = sifat(citra, jenis)
    mask = ((v < ambang) if arah == "kurang" else (v > ambang)).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    pasti_fg = cv2.erode(mask, lingkaran(dalam)) > 0
    pasti_bg = cv2.dilate(mask, lingkaran(luar)) == 0
    pita = ~(pasti_fg | pasti_bg)

    # Pelat latar dan pelat objek: isi daerah yang tidak diketahui dari tetangganya.
    B = cv2.inpaint(citra, (~pasti_bg).astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA).astype(np.float64)
    F = cv2.inpaint(citra, (~pasti_fg).astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA).astype(np.float64)
    B = cv2.GaussianBlur(B, (0, 0), 1.5)
    F = cv2.GaussianBlur(F, (0, 0), 1.5)
    I = citra.astype(np.float64)

    def proyeksi(I, F, B):
        d = F - B
        return np.clip(((I - B) * d).sum(2) / np.maximum((d * d).sum(2), 1e-6), 0, 1)

    alpha = proyeksi(I, F, B)
    if jenis == "kroma":
        # Bintil kain biru yang lebih terang lolos di proyeksi RGB, sedangkan bayangan kain biru
        # lolos di proyeksi kroma. Helai bulu putih tinggi di keduanya, jadi diambil nilai terkecil.
        def ab(x):
            lab = cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float64)
            return lab[..., 1:] - 128
        alpha = np.minimum(alpha, proyeksi(ab(I), ab(F), ab(B)))
    alpha[pasti_fg] = 1
    alpha[pasti_bg] = 0

    a8 = (alpha * 255).round().astype(np.uint8)
    cv2.imwrite(str(KELUAR / f"{nama}.png"), a8)

    # Pratinjau: foto, alpha, dan objek di atas latar hijau untuk memeriksa sisa latar.
    hijau = np.zeros_like(citra); hijau[:] = (60, 200, 60)
    komp = (citra * alpha[..., None] + hijau * (1 - alpha[..., None])).astype(np.uint8)
    pratinjau = np.hstack([citra, cv2.cvtColor(a8, cv2.COLOR_GRAY2BGR), komp])
    cv2.imwrite(str(GAMBAR / f"acuan_{nama}.png"), cv2.resize(pratinjau, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
    print(f"{nama}: pita {pita.mean():.1%}, alpha pecahan {((alpha > 0.02) & (alpha < 0.98)).mean():.1%}")


if __name__ == "__main__":
    GAMBAR.mkdir(parents=True, exist_ok=True)
    for nama, aturan in ATURAN.items():
        buat(nama, *aturan)
