import numpy as np
import pytest

from watermarking import attacks

ALL_ATTACKS = [
    lambda im: attacks.bit_flip(im, 0.05),
    lambda im: attacks.salt_and_pepper(im, 0.05),
    lambda im: attacks.gaussian_noise(im, 1.0),
    lambda im: attacks.jpeg(im, 90),
]


@pytest.mark.parametrize("attack", ALL_ATTACKS)
def test_deterministic_and_shape_preserving(host, attack):
    a, b = attack(host), attack(host)
    assert a.size == host.size and a.mode == "RGB"
    np.testing.assert_array_equal(np.asarray(a), np.asarray(b))


def test_bit_flip_only_touches_lsb(host):
    difference = np.asarray(host) ^ np.asarray(attacks.bit_flip(host, 0.5))
    assert set(np.unique(difference)) <= {0, 1}


def test_salt_and_pepper_sets_whole_pixels(host):
    noisy = np.asarray(attacks.salt_and_pepper(host, 0.2))
    changed = np.any(noisy != np.asarray(host), axis=2)
    values = noisy[changed]
    assert np.all((values == 0).all(axis=1) | (values == 255).all(axis=1))
