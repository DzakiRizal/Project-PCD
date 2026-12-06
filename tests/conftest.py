import numpy as np
import pytest
from PIL import Image


@pytest.fixture
def host():
    rng = np.random.default_rng(0)
    return Image.fromarray(rng.integers(0, 256, (96, 128, 3), dtype=np.uint8), mode="RGB")


@pytest.fixture
def watermark():
    rng = np.random.default_rng(1)
    return Image.fromarray((rng.integers(0, 2, (32, 32)) * 255).astype(np.uint8), mode="L")
