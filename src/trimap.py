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
