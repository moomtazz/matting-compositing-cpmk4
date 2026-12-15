"""Membaca trimap buatan sendiri dan membuat trimap dari mask biner.

Trimap punya tiga nilai: 0 = pasti latar, 255 = pasti objek, 128 = belum
diketahui (wilayah unknown). Closed-form matting hanya menghitung alpha di
wilayah unknown, jadi kualitas trimap sangat menentukan hasil.
"""
import cv2
import numpy as np


def baca_trimap(path, ukuran=None):
    """Baca trimap PNG lalu rapikan ke tiga nilai 0/128/255.

    Kuas di Photopea sering menghasilkan nilai di antara (misalnya 120 atau
    250), jadi nilai dibulatkan ke kelas terdekat. `ukuran` = (lebar, tinggi)
    kalau trimap perlu disamakan dengan citra yang sudah diperkecil.
    """
    t = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if t is None:
        raise FileNotFoundError(f"Trimap tidak ditemukan: {path}")
    if ukuran is not None and (t.shape[1], t.shape[0]) != tuple(ukuran):
        # INTER_NEAREST supaya tidak muncul nilai campuran baru di tepi.
        t = cv2.resize(t, ukuran, interpolation=cv2.INTER_NEAREST)
    return rapikan(t)


def rapikan(t):
    hasil = np.full(t.shape, 128, np.uint8)
    hasil[t < 64] = 0
    hasil[t > 191] = 255
    return hasil


def adalah_trimap(gambar):
    """True kalau gambar sudah berisi wilayah abu-abu (bukan mask biner)."""
    abu = np.count_nonzero((gambar > 30) & (gambar < 225))
    return abu > 0.005 * gambar.size


def trimap_dari_mask(mask, lebar):
    """Buat trimap dari mask biner dengan pita unknown selebar `lebar` piksel.

    Erosi mengecilkan objek sehingga sisanya pasti objek, dilasi
    membesarkannya sehingga di luarnya pasti latar. Pita di antara keduanya
    menjadi wilayah unknown dengan lebar total sekitar 2 x `lebar`.
    """
    biner = (mask > 127).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * lebar + 1, 2 * lebar + 1))
    pasti_objek = cv2.erode(biner, kernel)
    mungkin_objek = cv2.dilate(biner, kernel)
    t = np.full(mask.shape, 128, np.uint8)
    t[mungkin_objek == 0] = 0
    t[pasti_objek == 1] = 255
    return t


def mask_grabcut(citra, kotak, iterasi=4, sisi_kerja=480):
    """Mask biner cepat dari kotak kasar di sekitar objek, untuk demo langsung.

    `kotak` = (x0, y0, x1, y1) relatif 0..1. GrabCut memodelkan warna objek dan
    latar dengan campuran Gaussian lalu memisahkannya dengan graph cut. Hasilnya
    hanya titik awal trimap, sedangkan tepi halusnya tetap dihitung oleh
    closed-form matting di wilayah unknown.
    """
    h, w = citra.shape[:2]
    s = min(1.0, sisi_kerja / max(h, w))
    kecil = cv2.resize(citra, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    bgr = cv2.cvtColor((kecil * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    kh, kw = bgr.shape[:2]
    x0, y0, x1, y1 = kotak
    rect = (int(x0 * kw), int(y0 * kh), max(1, int((x1 - x0) * kw)), max(1, int((y1 - y0) * kh)))
    m = np.zeros((kh, kw), np.uint8)
    cv2.grabCut(bgr, m, rect, np.zeros((1, 65)), np.zeros((1, 65)), iterasi, cv2.GC_INIT_WITH_RECT)
    biner = np.where((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    # Simpan komponen terbesar saja supaya serpihan latar tidak ikut.
    n, lab, st, _ = cv2.connectedComponentsWithStats(biner)
    if n > 1:
        biner = np.where(lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]), 255, 0).astype(np.uint8)
    return cv2.resize(biner, (w, h), interpolation=cv2.INTER_NEAREST)
