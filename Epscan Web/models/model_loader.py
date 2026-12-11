from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from .epscan_model import (
    EpscanModel,
    ModelInfo,
    PrototypeBackend,
    TorchEEGBackend,
    TorchMRIBackend,
)


class ModelLoadError(RuntimeError):
    pass


def load_model(mri_path: Path, eeg_path: Path, mode: str = "auto") -> EpscanModel:
    normalized_mode = (mode or "auto").strip().lower()
    if normalized_mode not in {"auto", "prototype", "torch"}:
        raise ModelLoadError("EPSCAN_MODEL_MODE harus auto, prototype, atau torch.")

    backends = {}
    infos = {}
    for modality, path in (("mri", mri_path), ("eeg", eeg_path)):
        backend, info = _load_modality(modality, path, normalized_mode)
        backends[modality] = backend
        infos[modality] = info

    return EpscanModel(backends=backends, infos=infos)


def _load_modality(modality: str, path: Path, mode: str):
    if mode == "prototype":
        return _prototype(modality, "Mode prototipe dipilih melalui konfigurasi.")

    if not path.exists() or path.stat().st_size == 0:
        message = f"Checkpoint {modality.upper()} belum tersedia. Jalur {modality.upper()} memakai mode prototipe."
        if mode == "torch":
            raise ModelLoadError(message)
        return _prototype(modality, message)

    try:
        backend = _load_torch_backend(modality, path)
    except Exception as exc:
        if mode == "torch":
            raise ModelLoadError(f"Checkpoint {modality.upper()} gagal dimuat: {exc}") from exc
        return _prototype(
            modality,
            f"Checkpoint {modality.upper()} ditemukan tetapi tidak cocok dengan arsitektur runtime. Mode prototipe digunakan.",
        )

    return backend, ModelInfo(
        mode="model",
        backend_name=backend.name,
        ready=True,
        message=f"Checkpoint {modality.upper()} cocok secara strict dan model aktif.",
    )


def _prototype(modality: str, message: str):
    backend = PrototypeBackend(modality)
    return backend, ModelInfo(
        mode="prototype",
        backend_name=backend.name,
        ready=True,
        message=message,
    )


def _load_torch_backend(modality: str, path: Path):
    try:
        import torch
    except ImportError as exc:  # pragma: no cover
        raise ModelLoadError("PyTorch belum terpasang.") from exc

    if modality == "mri":
        backend_class = TorchMRIBackend
    else:
        backend_class = TorchEEGBackend

    network = backend_class.build_network()
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    state_dict = _extract_state_dict(checkpoint)
    state_dict = _strip_prefix(state_dict, "module.")
    state_dict = _strip_prefix(state_dict, "model.")
    network.load_state_dict(state_dict, strict=True)
    network.eval()
    return backend_class(network=network, device="cpu")


def _extract_state_dict(checkpoint) -> Mapping[str, object]:
    if isinstance(checkpoint, Mapping):
        for key in ("model_state_dict", "state_dict", "model"):
            candidate = checkpoint.get(key)
            if isinstance(candidate, Mapping):
                return candidate
        if checkpoint and all(isinstance(key, str) for key in checkpoint):
            return checkpoint
    raise ModelLoadError("Format checkpoint tidak memuat state_dict yang dikenali.")


def _strip_prefix(state_dict: Mapping[str, object], prefix: str) -> dict[str, object]:
    if state_dict and all(key.startswith(prefix) for key in state_dict):
        return {key[len(prefix):]: value for key, value in state_dict.items()}
    return dict(state_dict)
