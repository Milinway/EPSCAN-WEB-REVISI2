from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from models.epscan_model import EpscanModel, Modality
from services.eeg_service import EEGService
from services.preprocessing_service import PreprocessingService


class PredictionError(RuntimeError):
    pass


@dataclass(frozen=True)
class AnalysisResult:
    modality: Modality
    indication_score: float
    mode: str
    backend_name: str
    status_label: str
    interpretation: str
    model_message: str
    input_summary: str
    pipeline_summary: str
    secondary_summary: str


class PredictionService:
    """Deep analysis module. Routes only choose MRI or EEG."""

    def __init__(
        self,
        model: EpscanModel,
        preprocessing: PreprocessingService,
        eeg: EEGService,
    ) -> None:
        self._model = model
        self._preprocessing = preprocessing
        self._eeg = eeg

    @property
    def model_info(self):
        return self._model.summary

    def predict_mri(self, path: Path) -> AnalysisResult:
        preprocessed = self._preprocessing.preprocess_mri(path)
        return self._predict(
            modality="mri",
            tensor=preprocessed.tensor,
            input_summary=f"{preprocessed.original_width} x {preprocessed.original_height} px",
            pipeline_summary="Seleksi citra -> 224 x 224 -> normalisasi -> model MRI",
            secondary_summary="ResNet-50 + CBAM pada adapter model penuh",
        )

    def predict_eeg(self, path: Path) -> AnalysisResult:
        preprocessed = self._eeg.preprocess_eeg(path)
        return self._predict(
            modality="eeg",
            tensor=preprocessed.tensor,
            input_summary=f"{preprocessed.channel_count} kanal, {preprocessed.sampling_rate:.0f} Hz",
            pipeline_summary="Cleaning -> segmentasi -> STFT -> spectrogram -> model EEG",
            secondary_summary=f"Durasi terbaca {preprocessed.duration_seconds:.1f} detik",
        )

    def _predict(
        self,
        modality: Modality,
        tensor,
        input_summary: str,
        pipeline_summary: str,
        secondary_summary: str,
    ) -> AnalysisResult:
        info = self._model.info_for(modality)
        try:
            output = self._model.infer(modality, tensor)
        except Exception as exc:
            raise PredictionError(f"Backend {modality.upper()} gagal memproses input.") from exc

        score = round(float(output.indication_score), 1)
        return AnalysisResult(
            modality=modality,
            indication_score=score,
            mode=info.mode,
            backend_name=info.backend_name,
            status_label=self._status_label(score),
            interpretation=self._interpret(score, info.mode),
            model_message=info.message,
            input_summary=input_summary,
            pipeline_summary=pipeline_summary,
            secondary_summary=secondary_summary,
        )

    @staticmethod
    def _status_label(score: float) -> str:
        if score < 40:
            return "Pola sistem tidak menonjol"
        if score < 70:
            return "Pola sistem perlu ditinjau"
        return "Pola sistem menonjol"

    @staticmethod
    def _interpret(score: float, mode: str) -> str:
        if mode == "prototype":
            return (
                "Skor ini adalah simulasi deterministik untuk menguji alur website. "
                "Skor bukan probabilitas diagnosis dan tidak digunakan untuk keputusan klinis."
            )
        if score < 40:
            return "Model tidak menunjukkan pola yang menonjol pada data ini. Interpretasi tetap memerlukan tenaga kesehatan."
        if score < 70:
            return "Model menunjukkan pola yang layak ditinjau lebih lanjut bersama konteks pemeriksaan."
        return "Model menunjukkan pola yang menonjol. Hasil bukan diagnosis dan perlu dievaluasi oleh tenaga kesehatan."
