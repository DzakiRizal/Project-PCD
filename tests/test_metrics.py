import numpy as np
import pytest
from PIL import Image

from watermarking import attacks, metrics


def test_identical_images(host):
    assert metrics.mse(host, host) == 0.0
    assert metrics.psnr(host, host) == float("inf")
    assert metrics.ssim(host, host) == pytest.approx(1.0)


def test_psnr_known_value():
    a = Image.new("RGB", (8, 8), (100, 100, 100))
    b = Image.new("RGB", (8, 8), (101, 101, 101))  # MSE = 1
    assert metrics.psnr(a, b) == pytest.approx(10 * np.log10(255 ** 2))


def test_ssim_drops_with_strong_noise(host):
    assert metrics.ssim(host, attacks.gaussian_noise(host, 20.0)) < 0.99


def test_ber_and_nc():
    a = np.array([1, 0, 1, 1])
    b = np.array([1, 1, 1, 0])
    assert metrics.ber(a, b) == 0.5
    assert metrics.nc(a, a) == pytest.approx(1.0)
    assert metrics.nc(a, np.zeros(4)) == 0.0
