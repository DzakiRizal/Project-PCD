import numpy as np
import pytest
from PIL import Image

from watermarking import hamming, lsb, metrics, theory


def test_hamming_ber_matches_closed_form():
    for p in [0.001, 0.01, 0.1, 0.3]:
        q = 1 - p
        closed = 9 * p**2 * q**5 + 19 * p**3 * q**4 + 16 * p**4 * q**3 + 12 * p**5 * q**2 + 7 * p**6 * q + p**7
        assert theory.hamming_ber(p) == pytest.approx(closed)


def test_hamming_ber_matches_simulation():
    rng = np.random.default_rng(7)
    p = 0.05
    data = rng.integers(0, 2, 400_000, dtype=np.uint8)
    code, length = hamming.encode(data)
    noisy = code ^ (rng.random(code.size) < p).astype(np.uint8)
    simulated = np.mean(hamming.decode(noisy, length) != data)
    assert simulated == pytest.approx(theory.hamming_ber(p), rel=0.05)


def test_crossover_point():
    p_star = theory.crossover_p()
    assert theory.hamming_ber(p_star) == pytest.approx(p_star, rel=1e-6)
    assert 0.2 < p_star < 0.22


@pytest.mark.parametrize("sigma", [0.5, 1.0, 2.0])
def test_gaussian_flip_prob_matches_simulation(sigma):
    noise = np.round(np.random.default_rng(11).normal(0.0, sigma, 1_000_000)).astype(int)
    assert np.mean(noise % 2 == 1) == pytest.approx(theory.gaussian_lsb_flip_prob(sigma), abs=0.003)


def test_expected_psnr_matches_embedding():
    rng = np.random.default_rng(9)
    host = Image.fromarray(rng.integers(0, 256, (200, 300, 3), dtype=np.uint8), mode="RGB")
    bits = rng.integers(0, 2, 20_000, dtype=np.uint8)
    stego = lsb.embed_bits(host, bits)
    assert metrics.psnr(host, stego) == pytest.approx(theory.expected_psnr(bits.size, 300 * 200 * 3), abs=0.1)
