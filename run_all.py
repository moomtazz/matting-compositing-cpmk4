"""Satu perintah untuk mereproduksi semua tabel dan gambar dari data/raw/.

    python run_all.py

Masukan
  data/pasangan.csv      daftar komposisi: objek, trimap, latar, acuan, posisi
  data/raw/              foto asli (EXIF utuh)
  data/trimap/           trimap buatan sendiri, nama = nama foto objek + .png
  data/gt_alpha/         alpha acuan 200x200 dari alat/buat_alpha_acuan.py, nama <foto>__x<X>_y<Y>.png
  data/survei_suara.csv  (opsional) suara persona AI
data/survei_manusia.csv (opsional) suara responden asli
Keluaran di hasil/.
"""
import random
import re
import sys
import time
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.metrik import kotak_objek, lpips_skor, psnr_ssim, sad_mse, selisih_lab
from src.matting import alpha_closed_form
from src.registrasi import sejajarkan
from src.pipeline import METODE, PARAM_BAWAAN, baca_citra, proses, simpan_citra, titik_zoom
from src.trimap import baca_trimap, trimap_dari_mask

SEED = 5054241031 % (2 ** 32)
SURVEI_HARMON = 0.25                   # kekuatan harmonisasi untuk gambar survei
MAKS_SISI = 1200                      # resolusi kerja untuk komposisi
LEVEL_ABLASI = [1, 2, 3, 4, 5, 6, 7]  # ablasi 1: jumlah tingkat Laplacian pyramid
LEBAR_ABLASI = [3, 6, 10, 20, 40]     # ablasi 2: lebar pita unknown trimap (piksel)
HARMON_ABLASI = [0, 0.25, 0.5, 0.75, 1.0]  # ablasi 3: kekuatan harmonisasi Lab
SISI_GT = 200
MARGIN_GT = 60

AKAR = Path(__file__).parent
DATA, RAW, HASIL = AKAR / "data", AKAR / "data" / "raw", AKAR / "hasil"
GAMBAR, SURVEI = HASIL / "gambar", HASIL / "survei"


def path_trimap(baris):
    nama = baris.get("trimap")
    if isinstance(nama, str) and nama.strip():
        return DATA / "trimap" / nama.strip()
    return DATA / "trimap" / (Path(baris["fg"]).stem + ".png")


def ada(nilai):
    return isinstance(nilai, str) and nilai.strip() != ""


# ------------------------------------------------------------------ gambar
def gambar_form(id_, citra_abc):
    """Satu gambar per soal survei berisi A, B, C berdampingan untuk Google Form."""
    (SURVEI / "form").mkdir(parents=True, exist_ok=True)
    fig, axs = plt.subplots(1, 3, figsize=(15.6, 10), gridspec_kw={"wspace": 0.04})
    for ax, img, huruf in zip(axs, citra_abc, "ABC"):
        ax.imshow(img)
        ax.set_xlabel(huruf, fontsize=34, fontweight="bold", color="#233D80", labelpad=10)
        ax.set_xticks([]); ax.set_yticks([])
        for sisi in ax.spines.values():
            sisi.set_visible(False)
    fig.savefig(SURVEI / "form" / f"{id_}.jpg", dpi=105, bbox_inches="tight", pad_inches=0.15, facecolor="white")
    plt.close(fig)


def gambar_komposit(id_, hasil, acuan, zoom=False):
    kolom = METODE + (["acuan"] if acuan is not None else [])
    fig, axs = plt.subplots(2, len(kolom), figsize=(4.2 * len(kolom), 7.6))
    sl = titik_zoom(hasil["alpha_kanvas"], 200) if zoom else (slice(None), slice(None))
    for r, akhir in enumerate(["", "+harmon"]):
        for c, m in enumerate(kolom):
            ax = axs[r, c]
            img = acuan if m == "acuan" else hasil["komposit"][m + akhir]
            ax.imshow(img[sl])
            ax.set_title(("acuan (foto asli)" if m == "acuan" else m + akhir), fontsize=11)
            ax.axis("off")
    fig.suptitle(f"{id_}: baris atas tanpa harmonisasi, baris bawah dengan harmonisasi Lab" + (" (zoom tepi)" if zoom else ""))
    fig.tight_layout()
    fig.savefig(GAMBAR / f"{'zoom' if zoom else 'komposit'}_{id_}.png", dpi=110)
    plt.close(fig)


def gambar_masukan(id_, citra, trimap, alpha):
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.6))
    for ax, img, judul in zip(axs, [citra, trimap, alpha], ["foto objek", "trimap buatan sendiri", "alpha closed-form"]):
        ax.imshow(img, cmap=None if img.ndim == 3 else "gray", vmin=0, vmax=255 if img.dtype == np.uint8 else 1)
        ax.set_title(judul)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(GAMBAR / f"masukan_{id_}.png", dpi=110)
    plt.close(fig)


def grafik_ablasi(df, x, ys, judul, nama):
    fig, axs = plt.subplots(1, len(ys), figsize=(4.6 * len(ys), 3.8))
    axs = np.atleast_1d(axs)
    for ax, y in zip(axs, ys):
        for kunci, g in df.groupby("id"):
            ax.plot(g[x], g[y], marker="o", linewidth=2, label=kunci)
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.grid(alpha=0.3)
    axs[0].legend(fontsize=8)
    fig.suptitle(judul)
    fig.tight_layout()
    fig.savefig(GAMBAR / nama, dpi=120)
    plt.close(fig)


# ------------------------------------------------------- eksperimen komposit
def eksperimen_komposit(pasangan):
    baris_metrik, baris_lab, baris_waktu, baris_ablasi, baris_harmon, kunci_survei = [], [], [], [], [], []
    baris_registrasi = []
    for _, b in pasangan.iterrows():
        id_ = str(b["id"])
        print(f"[komposit] {id_}")
        citra = baca_citra(RAW / b["fg"], MAKS_SISI)
        trimap = baca_trimap(path_trimap(b), (citra.shape[1], citra.shape[0]))
        latar = baca_citra(RAW / b["bg"], MAKS_SISI)
        acuan = None
        if ada(b.get("ref")):
            # Acuan dan latar diambil sambil memegang HP, jadi acuan digeser ke bidang latar
            # dan kecerahannya disamakan sebelum dibandingkan.
            acuan, _, info = sejajarkan(baca_citra(RAW / b["ref"], MAKS_SISI), latar)
            baris_registrasi.append({"id": id_, **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in info.items()}})
            print(f"           acuan disejajarkan: {info['inlier']} titik cocok, geser maks {info['geser_px']:.0f} px")
        pos = dict(cx=float(b["cx"]), cy=float(b["cy"]), tinggi=float(b["tinggi"]))

        h = proses(citra, trimap, latar, **pos)
        gambar_masukan(id_, citra, trimap, h["alpha"])
        gambar_komposit(id_, h, acuan)
        gambar_komposit(id_, h, acuan, zoom=True)
        for m, img in h["komposit"].items():
            simpan_citra(HASIL / "komposit" / f"{id_}_{m}.jpg", img)

        a = h["alpha_kanvas"]
        for m, img in h["komposit"].items():
            d = selisih_lab(img, a)
            baris_lab.append({"id": id_, "metode": m, "dL": d[0], "da": d[1], "db": d[2]})
            if acuan is not None:
                ys, xs = kotak_objek(a)
                p_all, s_all = psnr_ssim(img, acuan)
                p_obj, s_obj = psnr_ssim(img[ys, xs], acuan[ys, xs])
                baris_metrik.append({"id": id_, "metode": m, "psnr": p_all, "ssim": s_all, "lpips": lpips_skor(img, acuan),
                                     "psnr_objek": p_obj, "ssim_objek": s_obj, "lpips_objek": lpips_skor(img[ys, xs], acuan[ys, xs])})
        baris_waktu.append({"id": id_, "ukuran": f"{citra.shape[1]}x{citra.shape[0]}", **{k: round(v, 3) for k, v in h["waktu"].items()}})

        # Ablasi 1: jumlah tingkat Laplacian pyramid, hanya untuk pasangan yang punya acuan.
        if acuan is not None:
            for lv in LEVEL_ABLASI:
                img = proses(citra, trimap, latar, **pos, param={"level": lv})["komposit"]["laplace"]
                ys, xs = kotak_objek(a)
                p, s = psnr_ssim(img[ys, xs], acuan[ys, xs])
                baris_ablasi.append({"id": id_, "level": lv, "psnr_objek": p, "ssim_objek": s, "lpips_objek": lpips_skor(img[ys, xs], acuan[ys, xs])})
            # Ablasi 3: kekuatan harmonisasi, dinilai dari kemiripan dengan acuan dan selisih Lab.
            for k in HARMON_ABLASI:
                img = proses(citra, trimap, latar, **pos, param={"harmon": k})["komposit"]["matte+harmon"]
                ys, xs = kotak_objek(a)
                p, s = psnr_ssim(img[ys, xs], acuan[ys, xs])
                dL, da, db = selisih_lab(img, a)
                baris_harmon.append({"id": id_, "kekuatan": k, "psnr_objek": p, "ssim_objek": s, "dL": dL, "dab": float(np.hypot(da, db))})

        # Bahan survei: tiga metode dengan harmonisasi lemah, urutan diacak dengan seed tetap.
        # Kekuatan penuh membuat objek gelap memucat (kasus gagal 1), jadi survei memakai SURVEI_HARMON.
        hs = proses(citra, trimap, latar, **pos, param={"harmon": SURVEI_HARMON})["komposit"]
        urutan = METODE[:]
        random.shuffle(urutan)
        for huruf, m in zip("ABC", urutan):
            simpan_citra(SURVEI / f"{id_}_{huruf}.jpg", hs[m + "+harmon"])
            kunci_survei.append({"id": id_, "pilihan": huruf, "metode": m})
        gambar_form(id_, [hs[m + "+harmon"] for m in urutan])

    if baris_registrasi:
        pd.DataFrame(baris_registrasi).to_csv(HASIL / "tabel_registrasi.csv", index=False)
    return baris_metrik, baris_lab, baris_waktu, baris_ablasi, baris_harmon, kunci_survei


# ----------------------------------------------------------- evaluasi matte
POLA_GT = re.compile(r"^(?P<foto>.+)__x(?P<x>\d+)_y(?P<y>\d+)\.png$")


def cari_foto(stem):
    for f in RAW.iterdir():
        if f.stem == stem:
            return f
    raise FileNotFoundError(f"Foto asli untuk alpha acuan '{stem}' tidak ada di data/raw/")


def eksperimen_matte():
    """Closed-form dijalankan di resolusi asli pada potongan sekitar crop acuan."""
    baris, baris_ablasi = [], []
    for f in sorted((DATA / "gt_alpha").glob("*.png")):
        m = POLA_GT.match(f.name)
        if not m:
            print(f"  lewati {f.name}: nama harus <foto>__x<X>_y<Y>.png")
            continue
        foto, x, y = m["foto"], int(m["x"]), int(m["y"])
        print(f"[matte] {f.name}")
        citra = baca_citra(cari_foto(foto))
        trimap = baca_trimap(DATA / "trimap" / f"{foto}.png", (citra.shape[1], citra.shape[0]))
        gt = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE).astype(np.float64) / 255.0

        H, W = trimap.shape
        y0, x0 = max(0, y - MARGIN_GT), max(0, x - MARGIN_GT)
        y1, x1 = min(H, y + SISI_GT + MARGIN_GT), min(W, x + SISI_GT + MARGIN_GT)
        c, t = citra[y0:y1, x0:x1], trimap[y0:y1, x0:x1]
        dalam = (slice(y - y0, y - y0 + SISI_GT), slice(x - x0, x - x0 + SISI_GT))
        wilayah = t[dalam] == 128
        if wilayah.sum() == 0:
            print("  crop tidak berisi wilayah unknown, dilewati")
            continue

        tm = time.perf_counter()
        alpha = alpha_closed_form(c, t)
        dt = time.perf_counter() - tm
        sad, mse = sad_mse(alpha[dalam], gt, wilayah)
        baris.append({"crop": f.stem, "trimap": "buat_trimap", "sad": sad, "mse": mse, "piksel_unknown": int(wilayah.sum()), "waktu_s": round(dt, 3)})
        cv2.imwrite(str(GAMBAR / f"alpha_{f.stem}.png"), (np.hstack([alpha[dalam], gt]) * 255).round().astype(np.uint8))

        # Ablasi 2: trimap otomatis dari mask biner dengan lebar pita berbeda.
        # Wilayah penilaian tetap wilayah unknown trimap dari buat_trimap.py supaya adil.
        mask = (alpha > 0.5).astype(np.uint8) * 255
        for lebar in LEBAR_ABLASI:
            try:
                a2 = alpha_closed_form(c, trimap_dari_mask(mask, lebar))
            except ValueError:
                continue
            s2, m2 = sad_mse(a2[dalam], gt, wilayah)
            baris_ablasi.append({"id": f.stem, "lebar_pita": lebar, "sad": s2, "mse": m2})
    return baris, baris_ablasi


# ------------------------------------------------------------------ survei
def rekap_survei(nama="survei_suara.csv"):
    """Hitung suara per metode. survei_suara.csv berisi persona AI, survei_manusia.csv responden asli."""
    path = DATA / nama
    kunci = HASIL / "survei" / "kunci.csv"
    if not path.exists() or not kunci.exists():
        return None
    suara = pd.read_csv(path)            # kolom: responden, id, pilihan (A/B/C)
    gabung = suara.merge(pd.read_csv(kunci), on=["id", "pilihan"], how="left")
    tabel = gabung.groupby(["id", "metode"]).size().unstack(fill_value=0)
    return tabel.reindex(columns=METODE, fill_value=0)


def main():
    random.seed(SEED)
    np.random.seed(SEED)
    for d in [HASIL, GAMBAR, SURVEI, HASIL / "komposit"]:
        d.mkdir(parents=True, exist_ok=True)

    path_pasangan = DATA / "pasangan.csv"
    if not path_pasangan.exists():
        sys.exit("data/pasangan.csv belum ada. Salin data/pasangan_contoh.csv lalu isi sesuai foto Anda.")
    pasangan = pd.read_csv(path_pasangan, dtype=str).fillna("")

    metrik, lab, waktu, ablasi, harmon, kunci = eksperimen_komposit(pasangan)
    pd.DataFrame(lab).round(3).to_csv(HASIL / "tabel_lab.csv", index=False)
    pd.DataFrame(waktu).to_csv(HASIL / "tabel_waktu.csv", index=False)
    pd.DataFrame(kunci).to_csv(SURVEI / "kunci.csv", index=False)
    if metrik:
        pd.DataFrame(metrik).round(4).to_csv(HASIL / "tabel_komposit.csv", index=False)
    if ablasi:
        df = pd.DataFrame(ablasi).round(4)
        df.to_csv(HASIL / "ablasi_level.csv", index=False)
        ys = ["psnr_objek", "ssim_objek"] + (["lpips_objek"] if df["lpips_objek"].notna().any() else [])
        grafik_ablasi(df, "level", ys, "Ablasi jumlah tingkat Laplacian pyramid", "ablasi_level.png")
    if harmon:
        df = pd.DataFrame(harmon).round(4)
        df.to_csv(HASIL / "ablasi_harmon.csv", index=False)
        grafik_ablasi(df, "kekuatan", ["psnr_objek", "dL", "dab"], "Ablasi kekuatan harmonisasi Lab (alpha matte)", "ablasi_harmon.png")

    matte, ablasi_matte = eksperimen_matte()
    if matte:
        pd.DataFrame(matte).round(4).to_csv(HASIL / "tabel_matte.csv", index=False)
    if ablasi_matte:
        df = pd.DataFrame(ablasi_matte).round(4)
        df.to_csv(HASIL / "ablasi_lebar_pita.csv", index=False)
        grafik_ablasi(df, "lebar_pita", ["sad", "mse"], "Ablasi lebar pita unknown trimap", "ablasi_lebar_pita.png")

    survei = rekap_survei()
    if survei is not None:
        survei.to_csv(HASIL / "tabel_survei.csv")
    manusia = rekap_survei("survei_manusia.csv")
    if manusia is not None:
        manusia.to_csv(HASIL / "tabel_survei_manusia.csv")

    print("\nSelesai. Parameter bawaan:", PARAM_BAWAAN)
    if metrik:
        print(pd.DataFrame(metrik).groupby("metode")[["psnr_objek", "ssim_objek", "lpips_objek"]].mean().round(4))
    if matte:
        print(pd.DataFrame(matte)[["crop", "sad", "mse"]])
    print(f"Semua tabel dan gambar ada di {HASIL}")


if __name__ == "__main__":
    main()
