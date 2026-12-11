from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "uploads"
WEIGHTS_DIR = BASE_DIR / "ml" / "weights"
MRI_MODEL_PATH = WEIGHTS_DIR / "mri_model.pth"
EEG_MODEL_PATH = WEIGHTS_DIR / "eeg_model.pth"

ALLOWED_MRI_EXTENSIONS = {"png", "jpg", "jpeg"}
ALLOWED_EEG_EXTENSIONS = {"csv", "txt", "edf"}


class Config:
    """Runtime configuration for the EPSCAN Flask application."""

    SECRET_KEY = os.getenv("EPSCAN_SECRET_KEY", "epscan-local-development-key")

    UPLOAD_FOLDER = UPLOAD_FOLDER
    MRI_MODEL_PATH = Path(os.getenv("EPSCAN_MRI_MODEL_PATH", str(MRI_MODEL_PATH)))
    EEG_MODEL_PATH = Path(os.getenv("EPSCAN_EEG_MODEL_PATH", str(EEG_MODEL_PATH)))
    MODEL_MODE = os.getenv("EPSCAN_MODEL_MODE", "auto").strip().lower()

    MAX_CONTENT_LENGTH = int(os.getenv("EPSCAN_MAX_REQUEST_BYTES", 24 * 1024 * 1024))
    MAX_FILE_BYTES = int(os.getenv("EPSCAN_MAX_FILE_BYTES", 10 * 1024 * 1024))

    ALLOWED_MRI_EXTENSIONS = ALLOWED_MRI_EXTENSIONS
    ALLOWED_EEG_EXTENSIONS = ALLOWED_EEG_EXTENSIONS

    MRI_IMAGE_SIZE = int(os.getenv("EPSCAN_MRI_IMAGE_SIZE", "224"))
    EEG_TARGET_SFREQ = float(os.getenv("EPSCAN_EEG_TARGET_SFREQ", "256"))
    EEG_WINDOW_SECONDS = float(os.getenv("EPSCAN_EEG_WINDOW_SECONDS", "10"))
    EEG_SPECTROGRAM_SIZE = int(os.getenv("EPSCAN_EEG_SPECTROGRAM_SIZE", "224"))

    CLEANUP_UPLOADS = True
    TESTING = False


class TestConfig(Config):
    TESTING = True
    MODEL_MODE = "prototype"
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024
    MAX_FILE_BYTES = 2 * 1024 * 1024
