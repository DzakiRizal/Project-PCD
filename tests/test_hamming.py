import numpy as np
import pytest

from watermarking import hamming


def test_generator_and_parity_check_are_orthogonal():
    assert not np.any((hamming.G @ hamming.H.T) % 2)


def test_parity_check_columns_are_unique_and_nonzero():
    columns = {tuple(hamming.H[:, i]) for i in range(7)}
    assert len(columns) == 7 and (0, 0, 0) not in columns


@pytest.mark.parametrize("n", [4, 7, 100, 4096])
def test_roundtrip_without_errors(n):
    bits = np.random.default_rng(n).integers(0, 2, n, dtype=np.uint8)
    code, length = hamming.encode(bits)
    assert code.size == -(-n // 4) * 7
    np.testing.assert_array_equal(hamming.decode(code, length), bits)


def test_corrects_every_single_bit_error():
    for value in range(16):
        data = np.array([(value >> k) & 1 for k in range(4)], dtype=np.uint8)
        code, length = hamming.encode(data)
        for position in range(7):
            corrupted = code.copy()
            corrupted[position] ^= 1
            np.testing.assert_array_equal(hamming.decode(corrupted, length), data)


def test_corrects_one_error_in_every_block():
    rng = np.random.default_rng(3)
    bits = rng.integers(0, 2, 400, dtype=np.uint8)
    code, length = hamming.encode(bits)
    for block in range(code.size // 7):
        code[block * 7 + rng.integers(0, 7)] ^= 1
    np.testing.assert_array_equal(hamming.decode(code, length), bits)


def test_two_errors_are_miscorrected_into_three():
    zero = np.zeros(7, dtype=np.uint8)
    for i in range(7):
        for j in range(i + 1, 7):
            received = zero.copy()
            received[[i, j]] = 1
            assert hamming.correct(received).sum() == 3
