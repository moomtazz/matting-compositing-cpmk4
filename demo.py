"""Demo langsung: citra + mask baru dari dosen -> matte -> komposit ke latar.

Contoh:
    python demo.py --citra foto_dosen.jpg --kotak 0.2,0.3,0.8,0.9
    python demo.py --citra foto_dosen.jpg --mask mask_dosen.png
    python demo.py --citra foto_dosen.jpg --mask mask_dosen.png --level 2
    python demo.py --citra foto_dosen.jpg --mask mask_dosen.png --lebar 30 --harmon 0

--mask boleh berupa mask biner (hitam-putih) atau trimap (ada abu-abu).
Kalau biner, trimap dibuat otomatis dengan pita unknown selebar --lebar piksel.
Tanpa --mask, mask dibuat dengan GrabCut dari kotak --kotak (x0,y0,x1,y1 relatif
0..1) di sekitar objek, sehingga foto baru bisa langsung diproses saat demo.
"""
import argparse
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np

from src.metrik import kotak_objek, psnr_ssim, selisih_lab
from src.registrasi import sejajarkan
from src.pipeline import METODE, PARAM_BAWAAN, baca_citra, proses, simpan_citra, titik_zoom
from src.trimap import adalah_trimap, mask_grabcut, rapikan, trimap_dari_mask

AKAR = Path(__file__).parent


def latar_bawaan():
    kandidat = sorted((AKAR / "data" / "raw").glob("bg_*.*"))
    if not kandidat:
        raise SystemExit("Berikan --latar karena data/raw/bg_*.jpg belum ada.")
    return kandidat[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--citra", required=True, help="foto berisi objek")
    ap.add_argument("--mask", help="mask biner atau trimap untuk objek")
    ap.add_argument("--kotak", default="0.1,0.1,0.9,0.95", help="tanpa --mask: kotak kasar objek x0,y0,x1,y1 (0..1)")
    ap.add_argument("--latar", help="foto latar tujuan (bawaan: data/raw/bg_ pertama)")
    ap.add_argument("--acuan", help="opsional: foto objek benar-benar di latar, untuk PSNR/SSIM")
    ap.add_argument("--lebar", type=int, default=10, help="lebar pita unknown trimap otomatis (piksel)")
    ap.add_argument("--feather", type=float, default=PARAM_BAWAAN["feather"], help="radius feathering baseline")
    ap.add_argument("--level", type=int, default=PARAM_BAWAAN["level"], help="jumlah tingkat Laplacian pyramid")
    ap.add_argument("--harmon", type=float, default=PARAM_BAWAAN["harmon"], help="kekuatan harmonisasi Lab 0..1")
    ap.add_argument("--cx", type=float, default=0.5, help="posisi horizontal tengah objek (0..1)")
    ap.add_argument("--cy", type=float, default=0.95, help="posisi bawah objek (0..1)")
    ap.add_argument("--tinggi", type=float, default=0.6, help="tinggi objek relatif terhadap latar")
    ap.add_argument("--maks", type=int, default=1000, help="sisi terpanjang saat diproses")
    ap.add_argument("--tanpa-tampil", action="store_true", help="hanya simpan gambar, tidak membuka jendela")
    arg = ap.parse_args()

    citra = baca_citra(arg.citra, arg.maks)
    if arg.mask:
        mask = cv2.imread(arg.mask, cv2.IMREAD_GRAYSCALE)
        if mask is None:
            raise SystemExit(f"Mask tidak terbaca: {arg.mask}")
        mask = cv2.resize(mask, (citra.shape[1], citra.shape[0]), interpolation=cv2.INTER_NEAREST)
    else:
        kotak = [float(v) for v in arg.kotak.split(",")]
        mask = mask_grabcut(citra, kotak)
    if not arg.mask:
        trimap, asal = trimap_dari_mask(mask, arg.lebar), f"GrabCut kotak {arg.kotak}, pita {arg.lebar} px"
    elif adalah_trimap(mask):
        trimap, asal = rapikan(mask), "trimap dari dosen"
    else:
        trimap, asal = trimap_dari_mask(mask, arg.lebar), f"trimap otomatis, pita {arg.lebar} px"
    latar = baca_citra(arg.latar or latar_bawaan(), arg.maks)

    param = {"feather": arg.feather, "level": arg.level, "harmon": arg.harmon}
    h = proses(citra, trimap, latar, arg.cx, arg.cy, arg.tinggi, param)

    print(f"Ukuran objek {citra.shape[1]}x{citra.shape[0]}, latar {latar.shape[1]}x{latar.shape[0]} | {asal}")
    print("Parameter:", param)
    print("Waktu (detik):", {k: round(v, 3) for k, v in h["waktu"].items()})
    acuan = None
    if arg.acuan:
        acuan, _, info = sejajarkan(baca_citra(arg.acuan, arg.maks), latar)
        print(f"Acuan disejajarkan: {info['inlier']} titik cocok, geser maks {info['geser_px']:.0f} px")
    a = h["alpha_kanvas"]
    for m in METODE:
        img = h["komposit"][m + "+harmon"]
        dL, da, db = selisih_lab(img, a)
        teks = f"  {m:8s} selisih Lab objek-latar: L {dL:5.1f}  a {da:5.1f}  b {db:5.1f}"
        if acuan is not None:
            ys, xs = kotak_objek(a)
            p, s = psnr_ssim(img[ys, xs], acuan[ys, xs])
            teks += f" | PSNR {p:5.2f}  SSIM {s:.3f}"
        print(teks)

    # Satu gambar ringkas: masukan di baris atas, hasil di tengah, zoom tepi di bawah.
    zy, zx = titik_zoom(a, 160)
    fig, axs = plt.subplots(3, 3, figsize=(13, 12))
    for ax, img, judul in zip(axs[0], [citra, trimap, h["alpha"]], ["citra", asal, "alpha closed-form"]):
        ax.imshow(img, cmap=None if img.ndim == 3 else "gray")
        ax.set_title(judul)
    for c, m in enumerate(METODE):
        img = h["komposit"][m + "+harmon"]
        axs[1, c].imshow(img)
        axs[1, c].set_title(f"{m} + harmonisasi")
        axs[2, c].imshow(img[zy, zx])
        axs[2, c].set_title(f"zoom tepi: {m}")
    for ax in axs.flat:
        ax.axis("off")
    fig.suptitle(f"level={arg.level}  feather={arg.feather}  harmon={arg.harmon}  lebar={arg.lebar}")
    fig.tight_layout()

    keluar = AKAR / "hasil_demo"
    keluar.mkdir(exist_ok=True)
    nama = f"{Path(arg.citra).stem}_L{arg.level}_F{arg.feather:g}_H{arg.harmon:g}_W{arg.lebar}"
    fig.savefig(keluar / f"{nama}.png", dpi=100)
    for m in METODE:
        simpan_citra(keluar / f"{nama}_{m}.jpg", h["komposit"][m + "+harmon"])
    print(f"Tersimpan di {keluar / (nama + '.png')}")
    if not arg.tanpa_tampil:
        plt.show()


if __name__ == "__main__":
    main()
