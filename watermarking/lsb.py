"""1-bit LSB embedding of a binary watermark into the R, G, B channels of a host image."""
from dataclasses import dataclass

import numpy as np
from PIL import Image

from . import hamming


@dataclass(frozen=True)
class EmbedInfo:
    """What the extractor needs to know (shared secret between embedder and extractor)."""

    shape: tuple[int, int]
    use_hamming: bool
    data_bits: int
    embedded_bits: int


def image_to_bits(watermark: Image.Image) -> tuple[np.ndarray, tuple[int, int]]:
    """Binarise a watermark image (threshold 128) into a flat bit array."""
    pixels = np.asarray(watermark.convert("L"), dtype=np.uint8)
    return (pixels >= 128).astype(np.uint8).ravel(), pixels.shape


def bits_to_image(bits: np.ndarray, shape: tuple[int, int]) -> Image.Image:
    """Rebuild a black/white watermark image from a flat bit array."""
    h, w = shape
    return Image.fromarray((bits[: h * w].reshape(h, w) * 255).astype(np.uint8), mode="L")


def embed_bits(host: Image.Image, bits: np.ndarray) -> Image.Image:
    """Write `bits` sequentially into the least significant bit of every channel value."""
    rgb = np.asarray(host.convert("RGB"), dtype=np.uint8).copy()
    flat = rgb.ravel()
    if bits.size > flat.size:
        raise ValueError(f"Watermark needs {bits.size} bits but the host holds only {flat.size}.")
    flat[: bits.size] = (flat[: bits.size] & 0xFE) | bits.astype(np.uint8)
    return Image.fromarray(flat.reshape(rgb.shape), mode="RGB")


def extract_bits(stego: Image.Image, count: int) -> np.ndarray:
    """Read `count` bits sequentially from the least significant bits."""
    flat = np.asarray(stego.convert("RGB"), dtype=np.uint8).ravel()
    if count > flat.size:
        raise ValueError(f"Requested {count} bits but the image holds only {flat.size}.")
    return (flat[:count] & 1).astype(np.uint8)


def embed(host: Image.Image, watermark: Image.Image, use_hamming: bool = True) -> tuple[Image.Image, EmbedInfo]:
    """Embed a watermark with plain LSB or with Hamming (7,4) + LSB."""
    data, shape = image_to_bits(watermark)
    payload = hamming.encode(data)[0] if use_hamming else data
    info = EmbedInfo(shape=shape, use_hamming=use_hamming, data_bits=data.size, embedded_bits=payload.size)
    return embed_bits(host, payload), info


def extract(stego: Image.Image, info: EmbedInfo) -> tuple[Image.Image, np.ndarray]:
    """Extract (and Hamming-decode if needed) the watermark; returns (image, bits)."""
    payload = extract_bits(stego, info.embedded_bits)
    bits = hamming.decode(payload, info.data_bits) if info.use_hamming else payload[: info.data_bits]
    return bits_to_image(bits, info.shape), bits
