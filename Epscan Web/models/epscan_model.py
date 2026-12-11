from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from typing import Literal, Protocol

import numpy as np


Modality = Literal["mri", "eeg"]


@dataclass(frozen=True)
class ModelOutput:
    indication_score: float


@dataclass(frozen=True)
class ModelInfo:
    mode: str
    backend_name: str
    ready: bool
    message: str


class ModalityBackend(Protocol):
    name: str

    def infer(self, tensor: np.ndarray) -> ModelOutput:
        ...


class PrototypeBackend:
    """Deterministic adapter for interface and workflow testing."""

    def __init__(self, modality: Modality) -> None:
        self.modality = modality
        self.name = f"prototype-{modality}-deterministic"

    def infer(self, tensor: np.ndarray) -> ModelOutput:
        payload = np.ascontiguousarray(tensor, dtype=np.float32).tobytes()[:131_072]
        digest = sha256(self.modality.encode("ascii") + payload).digest()
        score = 24.0 + (digest[0] / 255.0) * 58.0
        return ModelOutput(indication_score=float(np.clip(score, 0.0, 100.0)))


class EpscanModel:
    """Inference module with one small interface for both modalities."""

    def __init__(
        self,
        backends: dict[Modality, ModalityBackend],
        infos: dict[Modality, ModelInfo],
    ) -> None:
        self._backends = backends
        self._infos = infos

    def infer(self, modality: Modality, tensor: np.ndarray) -> ModelOutput:
        return self._backends[modality].infer(tensor)

    def info_for(self, modality: Modality) -> ModelInfo:
        return self._infos[modality]

    @property
    def summary(self) -> dict[str, ModelInfo]:
        return dict(self._infos)


class TorchMRIBackend:
    name = "torch-mri-resnet50-cbam"

    def __init__(self, network, device: str = "cpu") -> None:
        self._network = network
        self._device = device

    @staticmethod
    def build_network():
        try:
            import torch
            import torch.nn as nn
            from torchvision.models import resnet50
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("PyTorch dan torchvision belum terpasang.") from exc

        class ChannelAttention(nn.Module):
            def __init__(self, channels: int, reduction: int = 16) -> None:
                super().__init__()
                hidden = max(channels // reduction, 8)
                self.avg_pool = nn.AdaptiveAvgPool2d(1)
                self.max_pool = nn.AdaptiveMaxPool2d(1)
                self.mlp = nn.Sequential(
                    nn.Conv2d(channels, hidden, 1, bias=False),
                    nn.ReLU(inplace=True),
                    nn.Conv2d(hidden, channels, 1, bias=False),
                )
                self.sigmoid = nn.Sigmoid()

            def forward(self, x):
                return x * self.sigmoid(self.mlp(self.avg_pool(x)) + self.mlp(self.max_pool(x)))

        class SpatialAttention(nn.Module):
            def __init__(self) -> None:
                super().__init__()
                self.conv = nn.Conv2d(2, 1, 7, padding=3, bias=False)
                self.sigmoid = nn.Sigmoid()

            def forward(self, x):
                mean_map = torch.mean(x, dim=1, keepdim=True)
                max_map, _ = torch.max(x, dim=1, keepdim=True)
                return x * self.sigmoid(self.conv(torch.cat([mean_map, max_map], dim=1)))

        class MRIModel(nn.Module):
            def __init__(self) -> None:
                super().__init__()
                backbone = resnet50(weights=None)
                self.features = nn.Sequential(*list(backbone.children())[:-2])
                self.channel_attention = ChannelAttention(2048)
                self.spatial_attention = SpatialAttention()
                self.pool = nn.AdaptiveAvgPool2d(1)
                self.head = nn.Sequential(nn.Flatten(), nn.Linear(2048, 1))

            def forward(self, x):
                x = self.features(x)
                x = self.channel_attention(x)
                x = self.spatial_attention(x)
                x = self.pool(x)
                return self.head(x)

        return MRIModel()

    def infer(self, tensor: np.ndarray) -> ModelOutput:
        import torch

        value = torch.from_numpy(np.asarray(tensor, dtype=np.float32)).to(self._device)
        self._network.eval()
        with torch.inference_mode():
            score = torch.sigmoid(self._network(value)).item() * 100.0
        return ModelOutput(indication_score=score)


class TorchEEGBackend:
    name = "torch-eeg-spectrogram-cnn"

    def __init__(self, network, device: str = "cpu") -> None:
        self._network = network
        self._device = device

    @staticmethod
    def build_network():
        try:
            import torch.nn as nn
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("PyTorch belum terpasang.") from exc

        class EEGModel(nn.Module):
            def __init__(self) -> None:
                super().__init__()
                self.features = nn.Sequential(
                    nn.Conv2d(1, 32, 3, padding=1),
                    nn.BatchNorm2d(32),
                    nn.ReLU(inplace=True),
                    nn.MaxPool2d(2),
                    nn.Conv2d(32, 64, 3, padding=1),
                    nn.BatchNorm2d(64),
                    nn.ReLU(inplace=True),
                    nn.MaxPool2d(2),
                    nn.Conv2d(64, 128, 3, padding=1),
                    nn.BatchNorm2d(128),
                    nn.ReLU(inplace=True),
                    nn.AdaptiveAvgPool2d(1),
                )
                self.head = nn.Sequential(nn.Flatten(), nn.Linear(128, 1))

            def forward(self, x):
                return self.head(self.features(x))

        return EEGModel()

    def infer(self, tensor: np.ndarray) -> ModelOutput:
        import torch

        value = torch.from_numpy(np.asarray(tensor, dtype=np.float32)).to(self._device)
        self._network.eval()
        with torch.inference_mode():
            score = torch.sigmoid(self._network(value)).item() * 100.0
        return ModelOutput(indication_score=score)
