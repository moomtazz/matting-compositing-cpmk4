"""Pipeline lengkap: baca citra -> alpha matte -> tempel -> harmonisasi -> tiga blending.

Dipakai bersama oleh run_all.py (semua eksperimen) dan demo.py (demo langsung).
"""
import time

import cv2
import numpy as np

from .blending import blend_laplace, campur_alpha, mask_feather, tempel
from .harmonisasi import harmonisasi_lab
from .matting import alpha_closed_form, warna_objek

METODE = ["feather", "matte", "laplace"]
PARAM_BAWAAN = {"feather": 15, "level": 5, "harmon": 1.0}


def baca_citra(path, maks_sisi=None):
    """Baca foto sebagai RGB float32 [0,1]. Orientasi EXIF ikut diterapkan oleh OpenCV."""
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(f"Citra tidak ditemukan: {path}")
    if maks_sisi and max(bgr.shape[:2]) > maks_sisi:
        s = maks_sisi / max(bgr.shape[:2])
        bgr = cv2.resize(bgr, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def simpan_citra(path, rgb):
    bgr = cv2.cvtColor((np.clip(rgb, 0, 1) * 255).round().astype(np.uint8), cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(path), bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])


def proses(citra, trimap, latar, cx=0.5, cy=0.95, tinggi=0.6, param=None):
    """Jalankan semua metode untuk satu objek dan satu latar.

    Mengembalikan dict berisi alpha (ukuran citra), alpha_kanvas (ukuran
    latar), komposit per metode (dengan dan tanpa harmonisasi), serta waktu.
    """
    p = {**PARAM_BAWAAN, **(param or {})}
    waktu = {}

    t = time.perf_counter()
    alpha = alpha_closed_form(citra, trimap)
    waktu["matting"] = time.perf_counter() - t

    t = time.perf_counter()
    F = warna_objek(citra, alpha)
    waktu["warna_objek"] = time.perf_counter() - t

    # Objek asli dipakai feathering dan Laplacian, objek F dipakai alpha matte.
    obj, a = tempel(citra, alpha, latar, cx, cy, tinggi)
    obj_f, _ = tempel(F.astype(np.float32), alpha, latar, cx, cy, tinggi)

    komposit = {}
    for harmon in (False, True):
        if harmon:
            t = time.perf_counter()
            o = harmonisasi_lab(obj, a, latar, p["harmon"])
            of = harmonisasi_lab(obj_f, a, latar, p["harmon"])
            waktu["harmonisasi"] = time.perf_counter() - t
        else:
            o, of = obj, obj_f
        akhir = "+harmon" if harmon else ""

        t = time.perf_counter()
        komposit["feather" + akhir] = campur_alpha(o, latar, mask_feather(a, p["feather"]))
        waktu["feather" + akhir] = time.perf_counter() - t

        t = time.perf_counter()
        komposit["matte" + akhir] = campur_alpha(of, latar, a)
        waktu["matte" + akhir] = time.perf_counter() - t

        t = time.perf_counter()
        komposit["laplace" + akhir] = blend_laplace(o, latar, a, p["level"])
        waktu["laplace" + akhir] = time.perf_counter() - t

    return {"alpha": alpha, "alpha_kanvas": a, "objek_kanvas": obj, "komposit": komposit, "waktu": waktu, "param": p}


def titik_zoom(alpha, sisi):
    """Pusat potongan zoom: tempat wilayah transisi alpha (tepi rambut/bulu) paling padat."""
    transisi = ((alpha > 0.05) & (alpha < 0.95)).astype(np.float32)
    if transisi.sum() == 0:
        transisi = (alpha > 0.5).astype(np.float32)
    padat = cv2.boxFilter(transisi, -1, (sisi, sisi))
    y, x = np.unravel_index(np.argmax(padat), padat.shape)
    h, w = alpha.shape
    y0 = int(np.clip(y - sisi // 2, 0, max(0, h - sisi)))
    x0 = int(np.clip(x - sisi // 2, 0, max(0, w - sisi)))
    return slice(y0, y0 + sisi), slice(x0, x0 + sisi)
