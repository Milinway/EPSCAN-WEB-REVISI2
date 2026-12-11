from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageOps, UnidentifiedImageError


class InvalidMRIError(ValueError):
    pass


@dataclass(frozen=True)
class PreprocessedMRI:
    tensor: np.ndarray
    original_width: int
    original_height: int


class PreprocessingService:
    """MRI preprocessing module for the independent MRI analysis path."""

    IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
    IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]

    def __init__(self, image_size: int = 224) -> None:
        self._image_size = int(image_size)

    def preprocess_mri(self, path: Path) -> PreprocessedMRI:
        try:
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                original_width, original_height = image.size
                grayscale = image.convert("L")
                grayscale = ImageOps.autocontrast(grayscale)
                grayscale = ImageEnhance.Contrast(grayscale).enhance(1.1)
                resized = grayscale.resize(
                    (self._image_size, self._image_size),
                    Image.Resampling.LANCZOS,
                )
                array = np.asarray(resized, dtype=np.float32) / 255.0
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise InvalidMRIError("Berkas MRI tidak dapat dibaca sebagai citra yang valid.") from exc

        if array.size == 0 or not np.isfinite(array).all():
            raise InvalidMRIError("Citra MRI tidak mengandung data piksel yang valid.")

        rgb = np.stack([array, array, array], axis=0)
        normalized = (rgb - self.IMAGENET_MEAN) / self.IMAGENET_STD
        tensor = normalized[None, ...].astype(np.float32, copy=False)

        return PreprocessedMRI(
            tensor=tensor,
            original_width=original_width,
            original_height=original_height,
        )
