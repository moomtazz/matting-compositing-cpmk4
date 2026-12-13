"""Metrik evaluasi kuantitatif."""
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from .harmonisasi import statistik_lab


def sad_mse(alpha, alpha_gt, wilayah):
    """SAD dan MSE alpha matte di wilayah unknown trimap.

    SAD dibagi 1000 seperti kebiasaan benchmark alphamatting.com.
    """
    beda = alpha[wilayah] - alpha_gt[wilayah]
    return float(np.abs(beda).sum() / 1000), float((beda ** 2).mean())


def kotak_objek(alpha, tambah=0.1):
    """Kotak pembatas objek diperbesar 10% untuk mengukur metrik di sekitar objek."""
    ys, xs = np.nonzero(alpha > 0.01)
    h, w = alpha.shape
    dy, dx = int((ys.max() - ys.min()) * tambah), int((xs.max() - xs.min()) * tambah)
    return slice(max(0, ys.min() - dy), min(h, ys.max() + dy)), slice(max(0, xs.min() - dx), min(w, xs.max() + dx))


def psnr_ssim(hasil, acuan):
    psnr = peak_signal_noise_ratio(acuan, hasil, data_range=1.0)
    ssim = structural_similarity(acuan, hasil, data_range=1.0, channel_axis=2)
    return float(psnr), float(ssim)


_LPIPS = None


def lpips_skor(hasil, acuan):
    """LPIPS (makin kecil makin mirip menurut persepsi). None kalau pustaka belum terpasang."""
    global _LPIPS
    try:
        import lpips
        import torch
    except ImportError:
        return None
    if _LPIPS is None:
        _LPIPS = lpips.LPIPS(net="alex", verbose=False)

    def tensor(x):
        return torch.from_numpy(x.transpose(2, 0, 1)).float().unsqueeze(0) * 2 - 1

    with torch.no_grad():
        return float(_LPIPS(tensor(hasil), tensor(acuan)).item())


def selisih_lab(komposit, alpha):
    """Selisih mean L, a, b antara objek dan latar di sekitarnya pada citra komposit."""
    di_objek = alpha > 0.5
    ys, xs = kotak_objek(alpha, tambah=0.5)
    sekitar = np.zeros_like(di_objek)
    sekitar[ys, xs] = True
    sekitar &= alpha < 0.01
    m_o, _ = statistik_lab(komposit, di_objek)
    m_l, _ = statistik_lab(komposit, sekitar)
    return np.abs(m_o - m_l)
