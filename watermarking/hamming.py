"""Systematic Hamming (7,4) code: 4 data bits followed by 3 parity bits."""
import numpy as np

G = np.array(
    [
        [1, 0, 0, 0, 1, 1, 0],
        [0, 1, 0, 0, 1, 0, 1],
        [0, 0, 1, 0, 0, 1, 1],
        [0, 0, 0, 1, 1, 1, 1],
    ],
    dtype=np.uint8,
)

H = np.array(
    [
        [1, 1, 0, 1, 1, 0, 0],
        [1, 0, 1, 1, 0, 1, 0],
        [0, 1, 1, 1, 0, 0, 1],
    ],
    dtype=np.uint8,
)

# Syndrome value (s0*4 + s1*2 + s2) -> index of the bit to flip, or -1 when there is no error.
SYNDROME_TO_POSITION = np.full(8, -1, dtype=np.int8)
for _col in range(7):
    SYNDROME_TO_POSITION[H[0, _col] * 4 + H[1, _col] * 2 + H[2, _col]] = _col


def encode(bits: np.ndarray) -> tuple[np.ndarray, int]:
    """Encode a bit array; returns (code bits, original length). Pads with zeros to a multiple of 4."""
    bits = np.asarray(bits, dtype=np.uint8).ravel()
    original_length = bits.size
    if original_length % 4:
        bits = np.pad(bits, (0, 4 - original_length % 4))
    code = (bits.reshape(-1, 4) @ G) % 2
    return code.ravel().astype(np.uint8), original_length


def correct(code_bits: np.ndarray) -> np.ndarray:
    """Syndrome-decode 7-bit blocks, flipping at most one bit per block. Returns corrected blocks (n, 7)."""
    code_bits = np.asarray(code_bits, dtype=np.uint8).ravel()
    blocks = code_bits[: code_bits.size // 7 * 7].reshape(-1, 7).copy()
    syndrome = (blocks @ H.T) % 2
    position = SYNDROME_TO_POSITION[syndrome[:, 0] * 4 + syndrome[:, 1] * 2 + syndrome[:, 2]]
    rows = np.nonzero(position >= 0)[0]
    blocks[rows, position[rows]] ^= 1
    return blocks


def decode(code_bits: np.ndarray, original_length: int) -> np.ndarray:
    """Decode Hamming (7,4) code bits back to `original_length` data bits."""
    return correct(code_bits)[:, :4].ravel()[:original_length]
