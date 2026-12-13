"""Menempatkan objek ke latar baru dan tiga cara blending.

1. Feathering (baseline): mask biner dihaluskan dengan Gaussian blur.
2. Alpha matte: memakai alpha hasil closed-form matting.
3. Laplacian pyramid blending (Burt & Adelson, 1983), diimplementasikan
   sendiri: setiap pita frekuensi dicampur dengan mask yang kehalusannya
   sesuai pita itu, lalu piramida disusun kembali.
Semua citra bertipe float32 RGB dengan nilai [0,1].
"""
import cv2
import numpy as np


# ---------------------------------------------------------------- penempatan
def tempel(citra, alpha, latar, cx, cy, tinggi):
    """Potong objek dari `citra`, ubah ukurannya, lalu letakkan di kanvas seukuran latar.

    cx, cy  : posisi titik tengah-bawah objek, dalam pecahan lebar/tinggi latar
    tinggi  : tinggi objek sebagai pecahan tinggi latar
    Mengembalikan (citra_kanvas, alpha_kanvas) yang ukurannya sama dengan latar.
    """
    ys, xs = np.nonzero(alpha > 0.01)
    if len(ys) == 0:
        raise ValueError("Alpha kosong, objek tidak ditemukan.")
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    potong_c, potong_a = citra[y0:y1, x0:x1], alpha[y0:y1, x0:x1]

    H, W = latar.shape[:2]
    skala = tinggi * H / potong_c.shape[0]
    w, h = max(1, round(potong_c.shape[1] * skala)), max(1, round(potong_c.shape[0] * skala))
    potong_c = cv2.resize(potong_c, (w, h), interpolation=cv2.INTER_AREA if skala < 1 else cv2.INTER_CUBIC)
    potong_a = np.clip(cv2.resize(potong_a, (w, h), interpolation=cv2.INTER_LINEAR), 0, 1)

    # Titik tengah-bawah objek diletakkan di (cx, cy).
    kiri, atas = round(cx * W - w / 2), round(cy * H - h)
    kanvas_c, kanvas_a = latar.copy(), np.zeros((H, W), np.float32)
    # Bagian yang keluar dari batas latar dipotong.
    ka0, ka1 = max(0, kiri), min(W, kiri + w)
    kb0, kb1 = max(0, atas), min(H, atas + h)
    if ka0 >= ka1 or kb0 >= kb1:
        raise ValueError("Objek berada di luar latar, periksa cx/cy/tinggi.")
    sa, sb = ka0 - kiri, kb0 - atas
    kanvas_c[kb0:kb1, ka0:ka1] = potong_c[sb:sb + kb1 - kb0, sa:sa + ka1 - ka0]
    kanvas_a[kb0:kb1, ka0:ka1] = potong_a[sb:sb + kb1 - kb0, sa:sa + ka1 - ka0]
    return kanvas_c, kanvas_a


# ------------------------------------------------------------ alpha blending
def campur_alpha(objek, latar, alpha):
    """Persamaan compositing I = alpha * F + (1 - alpha) * B."""
    a = alpha[..., None]
    return a * objek + (1.0 - a) * latar


def mask_feather(alpha, radius):
    """Baseline: alpha dibulatkan jadi biner, lalu tepinya dihaluskan Gaussian."""
    biner = (alpha > 0.5).astype(np.float32)
    if radius <= 0:
        return biner
    k = 2 * int(radius) + 1
    return cv2.GaussianBlur(biner, (k, k), sigmaX=radius / 2)


# ------------------------------------------------- Laplacian pyramid blending
# Kernel binomial 5 tap [1 4 6 4 1]/16, pendekatan Gaussian yang dipakai Burt & Adelson.
_K = np.array([1, 4, 6, 4, 1], np.float32) / 16


def _haluskan(img):
    return cv2.sepFilter2D(img, -1, _K, _K, borderType=cv2.BORDER_REFLECT)


def turun(img):
    """REDUCE: haluskan, lalu ambil satu dari setiap dua piksel."""
    return _haluskan(img)[::2, ::2]


def naik(img, bentuk):
    """EXPAND: sisipkan nol di antara piksel, haluskan, lalu kali 4.

    Dikali 4 karena hanya 1 dari 4 piksel yang berisi nilai, sehingga tanpa
    pengali ini kecerahan citra turun menjadi seperempat.
    """
    besar = np.zeros((bentuk[0], bentuk[1]) + img.shape[2:], np.float32)
    besar[::2, ::2] = img
    return _haluskan(besar) * 4


def piramida_gauss(img, level):
    pir = [img]
    for _ in range(level - 1):
        pir.append(turun(pir[-1]))
    return pir


def piramida_laplace(img, level):
    """Setiap tingkat menyimpan detail yang hilang saat citra diperkecil."""
    g = piramida_gauss(img, level)
    lap = [g[i] - naik(g[i + 1], g[i].shape[:2]) for i in range(level - 1)]
    lap.append(g[-1])  # tingkat terakhir: versi paling kecil (frekuensi rendah)
    return lap


def susun_ulang(lap):
    img = lap[-1]
    for detail in reversed(lap[:-1]):
        img = naik(img, detail.shape[:2]) + detail
    return img


def blend_laplace(objek, latar, mask, level):
    """Campur setiap pita frekuensi dengan Gaussian pyramid dari mask.

    Frekuensi rendah (warna dan cahaya umum) dicampur dengan mask yang sangat
    halus sehingga transisinya lebar, sedangkan detail halus dicampur dengan
    mask yang tajam sehingga tepi objek tidak berbayang.
    """
    level = max(1, int(level))
    la, lb = piramida_laplace(objek, level), piramida_laplace(latar, level)
    gm = piramida_gauss(mask.astype(np.float32), level)
    campuran = [m[..., None] * a + (1 - m[..., None]) * b for a, b, m in zip(la, lb, gm)]
    return np.clip(susun_ulang(campuran), 0, 1)
