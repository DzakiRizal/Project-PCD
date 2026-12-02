from io import BytesIO
import numpy as np
from PIL import Image

# Systematic Hamming (7,4): 4 data bits followed by 3 parity bits.
_G = np.array(
    [
        [1, 0, 0, 0, 1, 1, 0],
        [0, 1, 0, 0, 1, 0, 1],
        [0, 0, 1, 0, 0, 1, 1],
        [0, 0, 0, 1, 1, 1, 1],
    ],
    dtype=np.uint8,
)

_H = np.array(
    [
        [1, 1, 0, 1, 1, 0, 0],
        [1, 0, 1, 1, 0, 1, 0],
        [0, 1, 1, 1, 0, 0, 1],
    ],
    dtype=np.uint8,
)

# Maps 3-bit syndrome (s0*4 + s1*2 + s2) to the 0-based bit index to flip, or -1 if no error.
_SYNDROME_TO_POS = np.full(8, -1, dtype=np.int8)
for _col in range(7):
    _syn = int(_H[0, _col]) * 4 + int(_H[1, _col]) * 2 + int(_H[2, _col])
    _SYNDROME_TO_POS[_syn] = _col


def image_to_bits(img: Image.Image, mode: str = "1") -> tuple[np.ndarray, tuple[int, int]]:
    """Convert a watermark image to a 1D uint8 bit array and return (bits, (height, width))."""
    if mode == "1":
        arr = np.asarray(img.convert("L"), dtype=np.uint8)
        bits = (arr >= 128).astype(np.uint8).ravel()
        return bits, arr.shape
    if mode == "L":
        arr = np.asarray(img.convert("L"), dtype=np.uint8)
        bits = np.unpackbits(arr.ravel())
        return bits, arr.shape
    raise ValueError(f"Unsupported watermark mode: {mode}")


def bits_to_image(bits: np.ndarray, shape: tuple[int, int], mode: str = "1") -> Image.Image:
    """Reconstruct a watermark image from a 1D bit array."""
    h, w = shape
    if mode == "1":
        expected = h * w
        arr = (bits[:expected].reshape(h, w) * 255).astype(np.uint8)
        return Image.fromarray(arr, mode="L")
    if mode == "L":
        expected = h * w * 8
        packed = np.packbits(bits[:expected].astype(np.uint8))
        return Image.fromarray(packed.reshape(h, w), mode="L")
    raise ValueError(f"Unsupported watermark mode: {mode}")


def hamming74_encode(bits: np.ndarray) -> tuple[np.ndarray, int]:
    """Encode a 1D bit array using Hamming (7,4), returning (encoded_bits, original_len)."""
    bits = np.asarray(bits, dtype=np.uint8).ravel()
    orig_len = bits.size
    rem = orig_len % 4
    if rem != 0:
        bits = np.pad(bits, (0, 4 - rem), constant_values=0)
    blocks = bits.reshape(-1, 4)
    encoded = (blocks @ _G) % 2
    return encoded.ravel().astype(np.uint8), orig_len


def hamming74_decode(encoded_bits: np.ndarray, original_len: int) -> np.ndarray:
    """Decode Hamming (7,4) bits with single-bit error correction per 7-bit block."""
    encoded_bits = np.asarray(encoded_bits, dtype=np.uint8).ravel()
    usable = (encoded_bits.size // 7) * 7
    blocks = encoded_bits[:usable].reshape(-1, 7).copy()

    syndromes = (blocks @ _H.T) % 2
    syn_idx = syndromes[:, 0] * 4 + syndromes[:, 1] * 2 + syndromes[:, 2]
    err_pos = _SYNDROME_TO_POS[syn_idx]

    has_err = err_pos >= 0
    if np.any(has_err):
        row_idx = np.nonzero(has_err)[0]
        blocks[row_idx, err_pos[has_err]] ^= 1

    decoded = blocks[:, :4].ravel()
    return decoded[:original_len]


def embed_lsb(host_img: Image.Image, bits: np.ndarray) -> Image.Image:
    """Embed a 1D bit array into the 1-bit LSB of an RGB host image."""
    rgb = np.asarray(host_img.convert("RGB"), dtype=np.uint8).copy()
    flat = rgb.ravel()
    if bits.size > flat.size:
        raise ValueError(
            f"Watermark requires {bits.size} bits, but host capacity is {flat.size} bits."
        )
    flat[: bits.size] = (flat[: bits.size] & 0xFE) | bits.astype(np.uint8)
    return Image.fromarray(flat.reshape(rgb.shape), mode="RGB")


def extract_lsb(stego_img: Image.Image, num_bits: int) -> np.ndarray:
    """Extract num_bits from the 1-bit LSB of an RGB stego image."""
    rgb = np.asarray(stego_img.convert("RGB"), dtype=np.uint8)
    flat = rgb.ravel()
    if num_bits > flat.size:
        raise ValueError(
            f"Requested {num_bits} bits, but image only has {flat.size} channel values."
        )
    return (flat[:num_bits] & 1).astype(np.uint8)


def embed_watermark(
    host_img: Image.Image,
    watermark_img: Image.Image,
    use_hamming: bool = True,
    wm_mode: str = "1",
) -> tuple[Image.Image, dict]:
    """Embed watermark into host_img using plain LSB or Hamming (7,4) + LSB."""
    raw_bits, wm_shape = image_to_bits(watermark_img, mode=wm_mode)
    if use_hamming:
        payload_bits, orig_len = hamming74_encode(raw_bits)
    else:
        payload_bits, orig_len = raw_bits, raw_bits.size

    stego_img = embed_lsb(host_img, payload_bits)
    meta = {
        "wm_shape": wm_shape,
        "wm_mode": wm_mode,
        "use_hamming": use_hamming,
        "orig_bits": orig_len,
        "embedded_bits": int(payload_bits.size),
    }
    return stego_img, meta


def extract_watermark(stego_img: Image.Image, meta: dict) -> tuple[Image.Image, np.ndarray]:
    """Extract and optionally Hamming-decode the watermark from stego_img."""
    extracted_bits = extract_lsb(stego_img, meta["embedded_bits"])
    if meta["use_hamming"]:
        decoded_bits = hamming74_decode(extracted_bits, meta["orig_bits"])
    else:
        decoded_bits = extracted_bits[: meta["orig_bits"]]
    wm_img = bits_to_image(decoded_bits, meta["wm_shape"], mode=meta["wm_mode"])
    return wm_img, decoded_bits


def compute_mse(img_a: Image.Image, img_b: Image.Image) -> float:
    """Compute Mean Squared Error between two RGB images."""
    a = np.asarray(img_a.convert("RGB"), dtype=np.float64)
    b = np.asarray(img_b.convert("RGB"), dtype=np.float64)
    return float(np.mean((a - b) ** 2))


def compute_psnr(img_a: Image.Image, img_b: Image.Image) -> float:
    """Compute Peak Signal-to-Noise Ratio (dB) between two RGB images."""
    mse = compute_mse(img_a, img_b)
    if mse == 0.0:
        return float("inf")
    return float(10.0 * np.log10((255.0 ** 2) / mse))


def compute_ssim(img_a: Image.Image, img_b: Image.Image) -> float:
    """Compute global luminance SSIM on grayscale conversion for dependency-free evaluation."""
    a = np.asarray(img_a.convert("L"), dtype=np.float64)
    b = np.asarray(img_b.convert("L"), dtype=np.float64)
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    mu_a = a.mean()
    mu_b = b.mean()
    var_a = a.var()
    var_b = b.var()
    cov_ab = np.mean((a - mu_a) * (b - mu_b))
    num = (2 * mu_a * mu_b + c1) * (2 * cov_ab + c2)
    den = (mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2)
    return float(num / den)


def compute_ber(orig_bits: np.ndarray, recovered_bits: np.ndarray) -> float:
    """Compute Bit Error Rate in [0, 1]."""
    orig = np.asarray(orig_bits, dtype=np.uint8).ravel()
    rec = np.asarray(recovered_bits, dtype=np.uint8).ravel()
    return float(np.mean(orig != rec))


def compute_nc(orig_bits: np.ndarray, recovered_bits: np.ndarray) -> float:
    """Compute Normalized Correlation between binary bit sequences."""
    a = np.asarray(orig_bits, dtype=np.float64).ravel()
    b = np.asarray(recovered_bits, dtype=np.float64).ravel()
    denom = np.sqrt(np.sum(a ** 2) * np.sum(b ** 2))
    if denom == 0.0:
        return 0.0
    return float(np.sum(a * b) / denom)


def attack_lsb_bit_flip(stego_img: Image.Image, prob: float, seed: int = 42) -> Image.Image:
    """Flip the LSB of each RGB channel independently with probability prob."""
    rng = np.random.default_rng(seed)
    rgb = np.asarray(stego_img.convert("RGB"), dtype=np.uint8).copy()
    mask = (rng.random(rgb.shape) < prob).astype(np.uint8)
    return Image.fromarray(rgb ^ mask, mode="RGB")


def attack_salt_and_pepper(stego_img: Image.Image, amount: float, seed: int = 42) -> Image.Image:
    """Apply salt-and-pepper noise to a fraction of pixels."""
    rng = np.random.default_rng(seed)
    rgb = np.asarray(stego_img.convert("RGB"), dtype=np.uint8).copy()
    h, w, _ = rgb.shape
    noise_mask = rng.random((h, w))
    rgb[noise_mask < (amount / 2.0)] = 0
    rgb[noise_mask > 1.0 - (amount / 2.0)] = 255
    return Image.fromarray(rgb, mode="RGB")


def attack_gaussian_noise(stego_img: Image.Image, sigma: float, seed: int = 42) -> Image.Image:
    """Add zero-mean Gaussian noise with standard deviation sigma."""
    rng = np.random.default_rng(seed)
    rgb = np.asarray(stego_img.convert("RGB"), dtype=np.float64)
    noisy = np.clip(np.round(rgb + rng.normal(0.0, sigma, rgb.shape)), 0, 255).astype(np.uint8)
    return Image.fromarray(noisy, mode="RGB")


def attack_jpeg_compression(stego_img: Image.Image, quality: int = 90) -> Image.Image:
    """Re-encode the stego image with lossy JPEG compression in memory."""
    buf = BytesIO()
    stego_img.convert("RGB").save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    return Image.open(buf).convert("RGB")
