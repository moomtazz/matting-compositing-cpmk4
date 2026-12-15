"""Menyejajarkan foto acuan dengan foto latar yang diambil sambil dipegang.

Foto latar dan foto acuan seharusnya diambil dari posisi kamera yang sama. Kalau HP
bergeser sedikit atau kecerahannya berubah karena AE/AF tidak terkunci, foto acuan
digeser ke bidang foto latar dengan homografi dari titik SIFT, lalu kecerahannya
disamakan per kanal memakai piksel latar yang tidak berubah.
"""
import cv2
import numpy as np

SISI_FITUR = 1600     # resolusi pencarian titik fitur
RASIO_LOWE = 0.75
MIN_INLIER = 30


def _abu(rgb, skala):
    kecil = cv2.resize(rgb, None, fx=skala, fy=skala, interpolation=cv2.INTER_AREA)
    return cv2.cvtColor((kecil * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)


def homografi(acuan, latar):
    """Homografi yang memetakan koordinat acuan ke koordinat latar (ukuran sama)."""
    skala = min(1.0, SISI_FITUR / max(latar.shape[:2]))
    sift = cv2.SIFT_create(nfeatures=8000)
    k1, d1 = sift.detectAndCompute(_abu(acuan, skala), None)
    k2, d2 = sift.detectAndCompute(_abu(latar, skala), None)
    if d1 is None or d2 is None:
        return None, 0
    pasangan = cv2.BFMatcher(cv2.NORM_L2).knnMatch(d1, d2, k=2)
    bagus = [m for m, n in (p for p in pasangan if len(p) == 2) if m.distance < RASIO_LOWE * n.distance]
    if len(bagus) < MIN_INLIER:
        return None, len(bagus)
    src = np.float32([k1[m.queryIdx].pt for m in bagus]) / skala
    dst = np.float32([k2[m.trainIdx].pt for m in bagus]) / skala
    H, inlier = cv2.findHomography(src, dst, cv2.RANSAC, 4.0 / skala)
    n = int(inlier.sum()) if inlier is not None else 0
    return (H if n >= MIN_INLIER else None), n


def sejajarkan(acuan, latar):
    """Mengembalikan acuan yang sudah sejajar dan setara terangnya dengan latar, beserta info.

    Piksel di tepi yang tidak tertutup acuan setelah digeser diisi dengan latar, sehingga
    tidak menambah galat untuk metode mana pun.
    """
    h, w = latar.shape[:2]
    if acuan.shape[:2] != (h, w):
        acuan = cv2.resize(acuan, (w, h), interpolation=cv2.INTER_AREA)
    H, n_inlier = homografi(acuan, latar)
    info = {"inlier": n_inlier, "geser_px": 0.0, "gain_r": 1.0, "gain_g": 1.0, "gain_b": 1.0, "sejajar": H is not None}
    if H is None:
        return acuan, np.ones((h, w), bool), info

    hasil = cv2.warpPerspective(acuan, H, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    sah = cv2.warpPerspective(np.ones((h, w), np.uint8), H, (w, h), flags=cv2.INTER_NEAREST) > 0
    sah = cv2.erode(sah.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    pojok = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
    info["geser_px"] = float(np.abs(cv2.perspectiveTransform(pojok, H) - pojok).max())

    # Kecerahan: rasio median per kanal di piksel sah yang tidak berubah isinya.
    # Objek hanya ada di acuan, jadi piksel yang selisihnya paling besar dibuang dulu.
    selisih = np.abs(hasil - latar).mean(axis=2)
    statis = sah & (selisih < np.percentile(selisih[sah], 70)) & (hasil.min(axis=2) > 0.03)
    gain = np.median(latar[statis] / np.maximum(hasil[statis], 1e-3), axis=0)
    gain = np.clip(gain, 0.5, 2.0)
    info.update(gain_r=float(gain[0]), gain_g=float(gain[1]), gain_b=float(gain[2]))
    hasil = np.clip(hasil * gain, 0, 1)

    hasil[~sah] = latar[~sah]
    return hasil.astype(np.float32), sah, info
