"""Membuat draf trimap untuk setiap foto objek dari kotak kasar di sekitar objek.

    python buat_trimap.py

Kotak dibaca dari data/kotak_trimap.csv dengan kolom:
    foto          nama file di data/raw, misalnya fg_01.jpg
    x0,y0,x1,y1   kotak di sekitar objek, relatif 0..1 terhadap lebar dan tinggi foto
    lebar         lebar pita unknown dalam piksel pada resolusi kerja 1200 px
    metode        grabcut, atau gelap untuk objek yang jauh lebih gelap dari latarnya
    ambang        (untuk metode gelap) piksel dengan keabuan di bawah nilai ini (0..255)
                  dianggap objek
    latar_paksa   (boleh kosong) kotak x0;y0;x1;y1 yang dipaksa menjadi latar,
                  untuk lubang yang dikelilingi objek seperti celah pegangan gelas.
                  Beberapa kotak dipisah dengan |

GrabCut memisahkan objek dari latar di dalam kotak berdasarkan model warna.
Metode gelap dipakai kalau GrabCut gagal, misalnya kucing hitam yang ikut
mengambil seluruh keset. Setelah itu mask biner diubah
menjadi trimap dengan erosi dan dilasi. Hasil ditulis ke data/trimap/<foto>.png
dan pratinjaunya ke hasil/gambar/trimap_<foto>.jpg. Periksa pratinjaunya; kalau
ada bagian yang salah, perbaiki PNG-nya dengan kuas hitam, putih, atau abu-abu.
"""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from src.pipeline import baca_citra
from src.trimap import mask_grabcut, trimap_dari_mask

AKAR = Path(__file__).resolve().parent
DATA = AKAR / "data"
MAKS_SISI = 1200          # sama dengan resolusi kerja run_all.py


def kotak_relatif(teks):
    return [tuple(float(v) for v in k.split(";")) for k in str(teks).split("|") if k.strip()]


def mask_gelap(citra, kotak, ambang):
    """Objek = piksel di dalam kotak yang keabuannya di bawah `ambang`.

    Bintik kecil dibuang dengan opening, komponen kecil yang terpisah dibuang,
    lalu lubang kecil di dalam objek (misalnya mata kucing yang terang) ditutup.
    Lubang besar seperti celah di antara daun tetap dibiarkan sebagai latar.
    """
    h, w = citra.shape[:2]
    x0, y0, x1, y1 = int(kotak[0] * w), int(kotak[1] * h), int(kotak[2] * w), int(kotak[3] * h)
    abu = cv2.cvtColor((citra * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    mask = np.zeros((h, w), np.uint8)
    mask[y0:y1, x0:x1] = (abu[y0:y1, x0:x1] < ambang).astype(np.uint8)
    return mask


def rapikan_mask(mask):
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k3)
    n, lab, stat, _ = cv2.connectedComponentsWithStats(mask, 8)
    if n <= 1:
        return mask * 255
    terbesar = stat[1:, cv2.CC_STAT_AREA].max()
    simpan = [i for i in range(1, n) if stat[i, cv2.CC_STAT_AREA] >= 0.02 * terbesar]
    mask = np.isin(lab, simpan).astype(np.uint8)
    # Tutup lubang yang tidak menyentuh tepi citra dan luasnya < 0.5% objek.
    n, lab, stat, _ = cv2.connectedComponentsWithStats(1 - mask, 4)
    H, W = mask.shape
    for i in range(1, n):
        x, y, bw, bh, luas = stat[i]
        menyentuh_tepi = x == 0 or y == 0 or x + bw == W or y + bh == H
        if not menyentuh_tepi and luas < 0.005 * mask.sum():
            mask[lab == i] = 1
    return mask * 255


def pratinjau(citra, trimap):
    """Objek pasti diberi warna asli, wilayah unknown kuning, latar pasti digelapkan."""
    rgb = (citra * 255).astype(np.uint8).copy()
    rgb[trimap == 0] = (rgb[trimap == 0] * 0.25).astype(np.uint8)
    kuning = np.array([255, 220, 0], np.uint8)
    rgb[trimap == 128] = (0.5 * rgb[trimap == 128] + 0.5 * kuning).astype(np.uint8)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def main():
    daftar = pd.read_csv(DATA / "kotak_trimap.csv", dtype=str).fillna("")
    (DATA / "trimap").mkdir(exist_ok=True)
    (AKAR / "hasil" / "gambar").mkdir(parents=True, exist_ok=True)
    for _, b in daftar.iterrows():
        citra = baca_citra(DATA / "raw" / b["foto"], MAKS_SISI)
        h, w = citra.shape[:2]
        kotak = tuple(float(b[k]) for k in ["x0", "y0", "x1", "y1"])
        if b.get("metode", "") == "gelap":
            mask = mask_gelap(citra, kotak, float(b["ambang"]))
        else:
            mask = (mask_grabcut(citra, kotak, iterasi=5, sisi_kerja=800) > 127).astype(np.uint8)
        for x0, y0, x1, y1 in kotak_relatif(b["latar_paksa"]):
            mask[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 0
        mask = rapikan_mask(mask)
        trimap = trimap_dari_mask(mask, int(b["lebar"]))
        nama = Path(b["foto"]).stem
        cv2.imwrite(str(DATA / "trimap" / f"{nama}.png"), trimap)
        cv2.imwrite(str(AKAR / "hasil" / "gambar" / f"trimap_{nama}.jpg"), pratinjau(citra, trimap))
        unknown = np.mean(trimap == 128) * 100
        print(f"{nama}: {w}x{h}, objek {np.mean(trimap == 255) * 100:.1f}%, unknown {unknown:.1f}%")


if __name__ == "__main__":
    main()
