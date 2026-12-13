"""Ekstraksi alpha matte dengan closed-form matting (Levin dkk., 2008).

Persamaan compositing: I = alpha * F + (1 - alpha) * B.
Closed-form matting menganggap di setiap jendela kecil 3x3 alpha adalah
fungsi linear dari warna (alpha = a * I + b). Dari asumsi itu a dan b bisa
dieliminasi sehingga yang tersisa adalah sistem linear L * alpha = 0
(L = matting Laplacian), dengan batasan nilai alpha di wilayah pasti dari
trimap. Penyelesaiannya dikerjakan oleh pustaka pymatting.
"""
import numpy as np
from pymatting import estimate_alpha_cf, estimate_foreground_ml


def alpha_closed_form(citra, trimap):
    """citra: RGB float [0,1]; trimap: uint8 0/128/255. Mengembalikan alpha [0,1]."""
    t = trimap.astype(np.float64) / 255.0
    if not (t == 0).any() or not (t == 1).any():
        raise ValueError("Trimap harus punya wilayah pasti objek (putih) dan pasti latar (hitam).")
    alpha = estimate_alpha_cf(citra.astype(np.float64), t)
    return np.clip(alpha, 0.0, 1.0)


def warna_objek(citra, alpha):
    """Perkirakan warna objek murni F supaya warna latar lama tidak ikut terbawa.

    Di tepi rambut, warna piksel adalah campuran objek dan latar lama. Kalau
    citra asli langsung ditempel, latar lama ikut muncul (color bleeding).
    estimate_foreground_ml menyelesaikan F dari I = alpha F + (1 - alpha) B.
    """
    return np.clip(estimate_foreground_ml(citra.astype(np.float64), alpha), 0.0, 1.0)
