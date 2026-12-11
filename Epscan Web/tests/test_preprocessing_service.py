from pathlib import Path

import numpy as np
from PIL import Image

from services.preprocessing_service import PreprocessingService


def test_mri_preprocessing_returns_resnet_ready_tensor(tmp_path: Path):
    path = tmp_path / "mri.png"
    image = Image.fromarray(np.arange(64 * 64, dtype=np.uint8).reshape(64, 64))
    image.save(path)

    result = PreprocessingService(image_size=224).preprocess_mri(path)

    assert result.tensor.shape == (1, 3, 224, 224)
    assert result.tensor.dtype == np.float32
    assert np.isfinite(result.tensor).all()
    assert (result.original_width, result.original_height) == (64, 64)
