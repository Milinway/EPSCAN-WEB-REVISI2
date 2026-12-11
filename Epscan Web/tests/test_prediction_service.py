from pathlib import Path

import numpy as np

from models.epscan_model import EpscanModel, ModelInfo, PrototypeBackend
from services.eeg_service import PreprocessedEEG
from services.prediction_service import PredictionService
from services.preprocessing_service import PreprocessedMRI


class FakeMRI:
    def preprocess_mri(self, _path: Path):
        return PreprocessedMRI(
            tensor=np.ones((1, 3, 16, 16), dtype=np.float32),
            original_width=512,
            original_height=512,
        )


class FakeEEG:
    def preprocess_eeg(self, _path: Path):
        return PreprocessedEEG(
            tensor=np.ones((1, 1, 32, 32), dtype=np.float32),
            sampling_rate=256.0,
            channel_count=2,
            sample_count=2560,
            duration_seconds=10.0,
        )


def make_model():
    return EpscanModel(
        backends={"mri": PrototypeBackend("mri"), "eeg": PrototypeBackend("eeg")},
        infos={
            "mri": ModelInfo("prototype", "prototype-mri-deterministic", True, "demo mri"),
            "eeg": ModelInfo("prototype", "prototype-eeg-deterministic", True, "demo eeg"),
        },
    )


def test_mri_and_eeg_have_independent_prediction_interfaces():
    service = PredictionService(make_model(), preprocessing=FakeMRI(), eeg=FakeEEG())

    mri_first = service.predict_mri(Path("mri.png"))
    mri_second = service.predict_mri(Path("mri.png"))
    eeg_result = service.predict_eeg(Path("eeg.csv"))

    assert mri_first == mri_second
    assert mri_first.modality == "mri"
    assert eeg_result.modality == "eeg"
    assert mri_first.mode == "prototype"
    assert 0 <= mri_first.indication_score <= 100
    assert 0 <= eeg_result.indication_score <= 100
    assert "bukan probabilitas diagnosis" in mri_first.interpretation
