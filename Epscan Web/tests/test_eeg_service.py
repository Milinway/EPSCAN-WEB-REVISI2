from pathlib import Path

import numpy as np

from services.eeg_service import EEGService


def test_csv_eeg_builds_fixed_spectrogram(tmp_path: Path):
    sfreq = 256.0
    seconds = 4.0
    time = np.arange(int(sfreq * seconds)) / sfreq
    ch1 = np.sin(2 * np.pi * 8 * time)
    ch2 = 0.5 * np.sin(2 * np.pi * 12 * time)
    data = np.column_stack([time, ch1, ch2])

    path = tmp_path / "eeg.csv"
    np.savetxt(path, data, delimiter=",")

    result = EEGService(
        target_sampling_rate=sfreq,
        window_seconds=4,
        spectrogram_size=64,
    ).preprocess_eeg(path)

    assert result.tensor.shape == (1, 1, 64, 64)
    assert result.channel_count == 2
    assert result.sampling_rate == sfreq
    assert result.duration_seconds == seconds
    assert np.isfinite(result.tensor).all()
