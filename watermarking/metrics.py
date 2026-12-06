"""Image quality (MSE, PSNR, SSIM) and watermark recovery (BER, NC) metrics."""
import numpy as np
from PIL import Image


def mse(a: Image.Image, b: Image.Image) -> float:
    x = np.asarray(a.convert("RGB"), dtype=np.float64)
    y = np.asarray(b.convert("RGB"), dtype=np.float64)
    return float(np.mean((x - y) ** 2))


def psnr(a: Image.Image, b: Image.Image) -> float:
    error = mse(a, b)
    return float("inf") if error == 0 else float(10 * np.log10(255.0 ** 2 / error))


def _gaussian_filter(img: np.ndarray, size: int = 11, sigma: float = 1.5) -> np.ndarray:
    """Separable Gaussian filter with 'valid' borders."""
    x = np.arange(size) - (size - 1) / 2
    kernel = np.exp(-(x ** 2) / (2 * sigma ** 2))
    kernel /= kernel.sum()
    rows = np.apply_along_axis(lambda r: np.convolve(r, kernel, mode="valid"), 1, img)
    return np.apply_along_axis(lambda c: np.convolve(c, kernel, mode="valid"), 0, rows)


def ssim(a: Image.Image, b: Image.Image) -> float:
    """Mean SSIM on luminance with an 11x11 Gaussian window, sigma 1.5 (Wang et al., 2004)."""
    x = np.asarray(a.convert("L"), dtype=np.float64)
    y = np.asarray(b.convert("L"), dtype=np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_x, mu_y = _gaussian_filter(x), _gaussian_filter(y)
    var_x = _gaussian_filter(x * x) - mu_x ** 2
    var_y = _gaussian_filter(y * y) - mu_y ** 2
    cov = _gaussian_filter(x * y) - mu_x * mu_y
    ssim_map = ((2 * mu_x * mu_y + c1) * (2 * cov + c2)) / ((mu_x ** 2 + mu_y ** 2 + c1) * (var_x + var_y + c2))
    return float(ssim_map.mean())


def ber(original: np.ndarray, recovered: np.ndarray) -> float:
    """Bit error rate in [0, 1]."""
    return float(np.mean(np.asarray(original).ravel() != np.asarray(recovered).ravel()))


def nc(original: np.ndarray, recovered: np.ndarray) -> float:
    """Normalised correlation between two bit sequences."""
    a = np.asarray(original, dtype=np.float64).ravel()
    b = np.asarray(recovered, dtype=np.float64).ravel()
    denominator = np.sqrt(np.sum(a ** 2) * np.sum(b ** 2))
    return 0.0 if denominator == 0 else float(np.sum(a * b) / denominator)
