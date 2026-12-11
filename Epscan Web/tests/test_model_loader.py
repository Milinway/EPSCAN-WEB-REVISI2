from pathlib import Path

import pytest

from models.model_loader import ModelLoadError, load_model


def test_auto_mode_falls_back_per_modality_for_empty_checkpoints(tmp_path: Path):
    mri = tmp_path / "mri_model.pth"
    eeg = tmp_path / "eeg_model.pth"
    mri.touch()
    eeg.touch()

    model = load_model(mri, eeg, "auto")

    assert model.info_for("mri").mode == "prototype"
    assert model.info_for("eeg").mode == "prototype"
    assert "belum tersedia" in model.info_for("mri").message


def test_torch_mode_fails_closed_when_checkpoint_is_empty(tmp_path: Path):
    mri = tmp_path / "mri_model.pth"
    eeg = tmp_path / "eeg_model.pth"
    mri.touch()
    eeg.touch()

    with pytest.raises(ModelLoadError):
        load_model(mri, eeg, "torch")
