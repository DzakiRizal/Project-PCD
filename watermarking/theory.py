"""Analytical models used to explain the experimental results."""
from math import erf, sqrt

import numpy as np

from . import hamming


def expected_psnr(embedded_bits: int, channel_values: int) -> float:
    """Expected PSNR of 1-bit LSB embedding: each embedded value changes by 1 with probability 1/2."""
    return float(10 * np.log10(255.0 ** 2 / (0.5 * embedded_bits / channel_values)))


def hamming_ber(p: float) -> float:
    """Exact data-bit error rate after Hamming (7,4) decoding on a binary symmetric channel with flip probability p.

    Equivalent to 9p^2q^5 + 19p^3q^4 + 16p^4q^3 + 12p^5q^2 + 7p^6q + p^7 with q = 1 - p.
    """
    total = 0.0
    for pattern in range(128):
        error = np.array([(pattern >> k) & 1 for k in range(7)], dtype=np.uint8)
        weight = int(error.sum())
        wrong_data_bits = hamming.decode(error, 4).sum()  # all-zero codeword + error pattern
        total += p ** weight * (1 - p) ** (7 - weight) * wrong_data_bits / 4
    return float(total)


def block_failure_prob(p: float) -> float:
    """Probability that a 7-bit block holds two or more errors (beyond the correction capability)."""
    return float(1 - (1 - p) ** 7 - 7 * p * (1 - p) ** 6)


def crossover_p() -> float:
    """Flip probability p* above which Hamming (7,4) gives a higher BER than no coding."""
    low, high = 0.01, 0.49
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if hamming_ber(mid) < mid else (low, mid)
    return (low + high) / 2


def max_tolerable_p(target_ber: float) -> float:
    """Largest flip probability for which Hamming (7,4) keeps the BER at or below `target_ber`."""
    low, high = 0.0, 0.3
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if hamming_ber(mid) <= target_ber else (low, mid)
    return low


def gaussian_lsb_flip_prob(sigma: float, kmax: int = 50) -> float:
    """Probability that rounded zero-mean Gaussian noise is odd, i.e. flips the LSB (clipping ignored)."""

    def cdf(x: float) -> float:
        return 0.5 * (1 + erf(x / (sigma * sqrt(2))))

    return float(sum(cdf(k + 0.5) - cdf(k - 0.5) for k in range(-kmax, kmax + 1) if k % 2))
