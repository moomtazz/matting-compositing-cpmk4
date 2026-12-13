"""Harmonisasi warna di ruang Lab (transfer statistik ala Reinhard dkk., 2001).

Objek yang difoto di tempat lain punya warna dan kecerahan berbeda dari latar.
Setiap kanal Lab objek digeser dan diskalakan supaya mean dan deviasi
standarnya sama dengan latar: x' = (x - mean_objek) / std_objek * std_latar + mean_latar.
Lab dipakai karena kecerahan (L) terpisah dari warna (a, b).
"""
import cv2
import numpy as np


def ke_lab(rgb):
    return cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2LAB)


def ke_rgb(lab):
    return np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)


def statistik_lab(rgb, mask):
    lab = ke_lab(rgb)[mask]
    return lab.mean(axis=0), lab.std(axis=0) + 1e-6


def harmonisasi_lab(objek, alpha, latar, kekuatan=1.0):
    """objek & latar seukuran (kanvas), alpha menandai letak objek.

    `kekuatan` 0 = tanpa harmonisasi, 1 = statistik disamakan penuh.
    Statistik latar dihitung dari latar di luar objek.
    """
    di_objek = alpha > 0.5
    if di_objek.sum() < 10:
        return objek
    m_o, s_o = statistik_lab(objek, di_objek)
    m_l, s_l = statistik_lab(latar, ~di_objek)
    lab = ke_lab(objek)
    # Rasio std dibatasi 0.5-2 supaya objek yang hampir satu warna (std ~ 0)
    # tidak diperkuat berlebihan sampai teksturnya pecah.
    rasio = np.clip(s_l / s_o, 0.5, 2.0)
    baru = (lab - m_o) * rasio + m_l
    return ke_rgb((1 - kekuatan) * lab + kekuatan * baru)
