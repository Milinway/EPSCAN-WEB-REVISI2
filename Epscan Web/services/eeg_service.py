from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image


class InvalidEEGError(ValueError):
    pass


@dataclass(frozen=True)
class PreprocessedEEG:
    tensor: np.ndarray
    sampling_rate: float
    channel_count: int
    sample_count: int
    duration_seconds: float


class EEGService:
    """EEG pipeline: load signal -> normalize -> spectrogram -> model tensor."""

    def __init__(
        self,
        target_sampling_rate: float = 256.0,
        window_seconds: float = 10.0,
        spectrogram_size: int = 128,
    ) -> None:
        self._target_sfreq = float(target_sampling_rate)
        self._window_seconds = float(window_seconds)
        self._spectrogram_size = int(spectrogram_size)

    def preprocess_eeg(self, path: Path) -> PreprocessedEEG:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            channels, sfreq = self._load_delimited(path, delimiter=",")
        elif suffix == ".txt":
            channels, sfreq = self._load_delimited(path, delimiter=None)
        elif suffix == ".edf":
            channels, sfreq = self._load_edf(path)
        else:
            raise InvalidEEGError("Format EEG tidak didukung.")

        channels = self._sanitize_channels(channels)
        channels = self._resample(channels, sfreq, self._target_sfreq)
        channels = self._window(channels)
        channels = self._filter(channels, self._target_sfreq)
        channels = self._standardize(channels)

        spectrogram = self._build_spectrogram(channels, self._target_sfreq)
        tensor = spectrogram[None, None, ...].astype(np.float32, copy=False)

        sample_count = channels.shape[1]
        return PreprocessedEEG(
            tensor=tensor,
            sampling_rate=self._target_sfreq,
            channel_count=channels.shape[0],
            sample_count=sample_count,
            duration_seconds=sample_count / self._target_sfreq,
        )

    def _load_delimited(self, path: Path, delimiter: str | None) -> tuple[np.ndarray, float]:
        try:
            raw = np.genfromtxt(
                path,
                delimiter=delimiter,
                dtype=np.float64,
                invalid_raise=False,
            )
        except (OSError, ValueError) as exc:
            raise InvalidEEGError("Berkas EEG tidak dapat dibaca.") from exc

        raw = np.asarray(raw, dtype=np.float64)
        if raw.ndim == 0:
            raw = raw.reshape(1)

        if raw.ndim == 1:
            signal = raw[np.isfinite(raw)]
            if signal.size < 32:
                raise InvalidEEGError("Data EEG terlalu pendek untuk dianalisis.")
            return signal[None, :], self._target_sfreq

        if raw.ndim > 2:
            raw = raw.reshape(raw.shape[0], -1)

        keep_rows = ~np.all(~np.isfinite(raw), axis=1)
        keep_cols = ~np.all(~np.isfinite(raw), axis=0)
        raw = raw[keep_rows][:, keep_cols]
        if raw.size == 0:
            raise InvalidEEGError("Data EEG tidak mengandung angka yang valid.")

        sfreq, signal_matrix = self._extract_time_column(raw)
        if signal_matrix.shape[0] >= signal_matrix.shape[1]:
            channels = signal_matrix.T
        else:
            channels = signal_matrix

        return channels, sfreq

    def _extract_time_column(self, raw: np.ndarray) -> tuple[float, np.ndarray]:
        if raw.shape[1] < 2:
            return self._target_sfreq, raw

        candidate = raw[:, 0]
        finite = np.isfinite(candidate)
        candidate = candidate[finite]
        if candidate.size < max(16, int(raw.shape[0] * 0.8)):
            return self._target_sfreq, raw

        diffs = np.diff(candidate)
        if diffs.size == 0 or not np.all(diffs > 0):
            return self._target_sfreq, raw

        median_dt = float(np.median(diffs))
        if median_dt <= 0:
            return self._target_sfreq, raw

        variability = float(np.std(diffs) / max(abs(median_dt), 1e-12))
        inferred = 1.0 / median_dt
        if variability < 0.1 and 20.0 <= inferred <= 5000.0:
            return inferred, raw[:, 1:]

        return self._target_sfreq, raw

    @staticmethod
    def _load_edf(path: Path) -> tuple[np.ndarray, float]:
        try:
            import mne
        except ImportError as exc:  # pragma: no cover - optional full runtime
            raise InvalidEEGError(
                "EDF membutuhkan paket MNE. Pasang dependency penuh dari requirements.txt."
            ) from exc

        try:
            raw = mne.io.read_raw_edf(path, preload=True, verbose="ERROR")
            picks = mne.pick_types(raw.info, eeg=True, exclude="bads")
            if len(picks) == 0:
                raise InvalidEEGError("EDF tidak memiliki kanal EEG yang dapat dipakai.")
            data = raw.get_data(picks=picks)
            sfreq = float(raw.info["sfreq"])
        except InvalidEEGError:
            raise
        except Exception as exc:
            raise InvalidEEGError("Berkas EDF tidak dapat dibaca.") from exc

        return np.asarray(data, dtype=np.float64), sfreq

    @staticmethod
    def _sanitize_channels(channels: np.ndarray) -> np.ndarray:
        channels = np.asarray(channels, dtype=np.float64)
        if channels.ndim != 2:
            raise InvalidEEGError("Bentuk data EEG tidak valid.")

        if channels.shape[0] > 64:
            channels = channels[:64]

        cleaned: list[np.ndarray] = []
        for channel in channels:
            finite = np.isfinite(channel)
            if finite.sum() < 32:
                continue
            if not finite.all():
                fill = float(np.nanmedian(np.where(finite, channel, np.nan)))
                channel = np.where(finite, channel, fill)
            cleaned.append(channel.astype(np.float64, copy=False))

        if not cleaned:
            raise InvalidEEGError("Tidak ada kanal EEG dengan data numerik yang cukup.")

        min_length = min(len(channel) for channel in cleaned)
        if min_length < 32:
            raise InvalidEEGError("Data EEG terlalu pendek untuk dianalisis.")

        return np.stack([channel[:min_length] for channel in cleaned], axis=0)

    @staticmethod
    def _resample(channels: np.ndarray, source_sfreq: float, target_sfreq: float) -> np.ndarray:
        if source_sfreq <= 0:
            raise InvalidEEGError("Sampling rate EEG tidak valid.")
        if abs(source_sfreq - target_sfreq) < 1e-6:
            return channels

        try:
            from scipy.signal import resample
        except ImportError as exc:  # pragma: no cover
            raise InvalidEEGError("SciPy diperlukan untuk resampling EEG.") from exc

        target_samples = max(32, int(round(channels.shape[1] * target_sfreq / source_sfreq)))
        return resample(channels, target_samples, axis=1)

    def _window(self, channels: np.ndarray) -> np.ndarray:
        target_samples = max(32, int(round(self._target_sfreq * self._window_seconds)))
        current = channels.shape[1]
        if current == target_samples:
            return channels
        if current > target_samples:
            start = (current - target_samples) // 2
            return channels[:, start : start + target_samples]

        padding = target_samples - current
        left = padding // 2
        right = padding - left
        return np.pad(channels, ((0, 0), (left, right)), mode="edge")

    @staticmethod
    def _filter(channels: np.ndarray, sfreq: float) -> np.ndarray:
        try:
            from scipy.signal import butter, sosfiltfilt
        except ImportError:  # pragma: no cover
            return channels

        nyquist = sfreq / 2.0
        low = 0.5 / nyquist
        high = min(40.0 / nyquist, 0.99)
        if not 0 < low < high < 1:
            return channels

        sos = butter(4, [low, high], btype="bandpass", output="sos")
        try:
            return sosfiltfilt(sos, channels, axis=1)
        except ValueError:
            return channels

    @staticmethod
    def _standardize(channels: np.ndarray) -> np.ndarray:
        mean = channels.mean(axis=1, keepdims=True)
        std = channels.std(axis=1, keepdims=True)
        std = np.where(std < 1e-8, 1.0, std)
        return (channels - mean) / std

    def _build_spectrogram(self, channels: np.ndarray, sfreq: float) -> np.ndarray:
        try:
            from scipy.signal import spectrogram
        except ImportError as exc:  # pragma: no cover
            raise InvalidEEGError("SciPy diperlukan untuk membuat spektrogram EEG.") from exc

        nperseg = min(256, channels.shape[1])
        if nperseg < 32:
            raise InvalidEEGError("Data EEG terlalu pendek untuk spektrogram.")
        noverlap = nperseg // 2

        channel_specs: list[np.ndarray] = []
        for channel in channels:
            frequencies, _, power = spectrogram(
                channel,
                fs=sfreq,
                nperseg=nperseg,
                noverlap=noverlap,
                scaling="density",
                mode="psd",
            )
            mask = (frequencies >= 0.5) & (frequencies <= 40.0)
            selected = power[mask]
            if selected.size:
                channel_specs.append(np.log1p(np.maximum(selected, 0.0)))

        if not channel_specs:
            raise InvalidEEGError("Spektrogram EEG tidak dapat dibentuk.")

        merged = np.mean(np.stack(channel_specs, axis=0), axis=0)
        resized = Image.fromarray(merged.astype(np.float32), mode="F").resize(
            (self._spectrogram_size, self._spectrogram_size),
            Image.Resampling.BILINEAR,
        )
        array = np.asarray(resized, dtype=np.float32)
        mean = float(array.mean())
        std = float(array.std())
        if std < 1e-8:
            std = 1.0
        return (array - mean) / std
