from __future__ import annotations

from flask import Flask, render_template
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from models.model_loader import ModelLoadError, load_model
from routes import education, examination, main
from services.eeg_service import EEGService
from services.prediction_service import PredictionService
from services.preprocessing_service import PreprocessingService


def create_app(config_object: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)

    model = load_model(
        app.config["MRI_MODEL_PATH"],
        app.config["EEG_MODEL_PATH"],
        app.config["MODEL_MODE"],
    )
    prediction_module = PredictionService(
        model=model,
        preprocessing=PreprocessingService(app.config["MRI_IMAGE_SIZE"]),
        eeg=EEGService(
            target_sampling_rate=app.config["EEG_TARGET_SFREQ"],
            window_seconds=app.config["EEG_WINDOW_SECONDS"],
            spectrogram_size=app.config["EEG_SPECTROGRAM_SIZE"],
        ),
    )
    app.extensions["prediction_service"] = prediction_module

    app.register_blueprint(main)
    app.register_blueprint(examination)
    app.register_blueprint(education)

    @app.context_processor
    def inject_global_context():
        return {"epscan_model_info": prediction_module.model_info}

    @app.errorhandler(RequestEntityTooLarge)
    def handle_too_large(_error):
        return render_template(
            "periksa.html",
            errors=["Ukuran total unggahan melebihi batas aplikasi."],
            active_modality="mri",
        ), 413

    @app.errorhandler(404)
    def handle_not_found(_error):
        return render_template("base.html", standalone_message="Halaman tidak ditemukan."), 404

    return app


try:
    app = create_app()
except ModelLoadError as exc:
    raise RuntimeError(f"EPSCAN gagal memulai backend model: {exc}") from exc


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
