"""Attacks applied to stego images. Random attacks are reproducible through `seed`."""
from io import BytesIO

import numpy as np
from PIL import Image


def bit_flip(image: Image.Image, prob: float, seed: int = 42) -> Image.Image:
    """Flip the LSB of every channel value independently with probability `prob` (binary symmetric channel)."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    mask = (np.random.default_rng(seed).random(rgb.shape) < prob).astype(np.uint8)
    return Image.fromarray(rgb ^ mask, mode="RGB")


def salt_and_pepper(image: Image.Image, amount: float, seed: int = 42) -> Image.Image:
    """Set a fraction `amount` of pixels to black or white (all three channels)."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
    noise = np.random.default_rng(seed).random(rgb.shape[:2])
    rgb[noise < amount / 2] = 0
    rgb[noise > 1 - amount / 2] = 255
    return Image.fromarray(rgb, mode="RGB")


def gaussian_noise(image: Image.Image, sigma: float, seed: int = 42) -> Image.Image:
    """Add zero-mean Gaussian noise, then round and clip to [0, 255]."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float64)
    noisy = rgb + np.random.default_rng(seed).normal(0.0, sigma, rgb.shape)
    return Image.fromarray(np.clip(np.round(noisy), 0, 255).astype(np.uint8), mode="RGB")


def jpeg(image: Image.Image, quality: int = 90) -> Image.Image:
    """Re-encode as JPEG in memory."""
    buffer = BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")
