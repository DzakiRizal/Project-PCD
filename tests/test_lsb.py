import numpy as np
import pytest
from PIL import Image

from watermarking import attacks, lsb, metrics


def test_bits_roundtrip_and_change_at_most_one(host):
    bits = np.random.default_rng(5).integers(0, 2, 5000, dtype=np.uint8)
    stego = lsb.embed_bits(host, bits)
    np.testing.assert_array_equal(lsb.extract_bits(stego, bits.size), bits)
    assert np.abs(np.asarray(host, dtype=int) - np.asarray(stego, dtype=int)).max() <= 1


def test_capacity_exceeded_raises():
    with pytest.raises(ValueError):
        lsb.embed_bits(Image.new("RGB", (4, 4)), np.zeros(4 * 4 * 3 + 1, dtype=np.uint8))


@pytest.mark.parametrize("use_hamming", [False, True])
def test_no_attack_is_lossless(host, watermark, use_hamming):
    stego, info = lsb.embed(host, watermark, use_hamming=use_hamming)
    original, _ = lsb.image_to_bits(watermark)
    image, recovered = lsb.extract(stego, info)
    assert metrics.ber(original, recovered) == 0.0
    assert image.size == watermark.size


def test_hamming_uses_seven_quarters_of_the_bits(host, watermark):
    _, plain = lsb.embed(host, watermark, use_hamming=False)
    _, coded = lsb.embed(host, watermark, use_hamming=True)
    assert coded.embedded_bits == plain.embedded_bits * 7 // 4


def test_hamming_beats_plain_lsb_under_bit_flip():
    rng = np.random.default_rng(2)
    host = Image.fromarray(rng.integers(0, 256, (256, 256, 3), dtype=np.uint8), mode="RGB")
    watermark = Image.fromarray((rng.integers(0, 2, (64, 64)) * 255).astype(np.uint8), mode="L")
    original, _ = lsb.image_to_bits(watermark)
    bers = {}
    for use_hamming in (False, True):
        stego, info = lsb.embed(host, watermark, use_hamming=use_hamming)
        _, recovered = lsb.extract(attacks.bit_flip(stego, 0.01), info)
        bers[use_hamming] = metrics.ber(original, recovered)
    assert bers[True] < bers[False]
