from __future__ import annotations

from flask import Blueprint, current_app, render_template, request

from services.eeg_service import InvalidEEGError
from services.patient_service import PatientService
from services.preprocessing_service import InvalidMRIError
from services.prediction_service import PredictionError
from utils.file_handler import UploadError, save_upload, temporary_uploads
from utils.validators import VALID_MODALITIES, has_allowed_extension, validate_patient_fields


examination = Blueprint("examination", __name__)


@examination.route("/periksa", methods=["GET", "POST"])
def examination_page():
    if request.method == "GET":
        return render_template("periksa.html", active_modality="mri")

    patient_id = request.form.get("patient_id", "")
    age = request.form.get("age", "")
    sex = request.form.get("sex", "Tidak disebutkan")
    seizure_type = request.form.get("seizure_type", "Belum diketahui")
    notes = request.form.get("notes", "")
    modality = request.form.get("modality", "mri").strip().lower()

    form_data = {
        "patient_id": patient_id,
        "age": age,
        "sex": sex,
        "seizure_type": seizure_type,
        "notes": notes,
    }
    errors = validate_patient_fields(patient_id, age, sex)

    if modality not in VALID_MODALITIES:
        errors.append("Modalitas pemeriksaan tidak valid.")
        modality = "mri"

    upload = request.files.get(modality)
    allowed = (
        current_app.config["ALLOWED_MRI_EXTENSIONS"]
        if modality == "mri"
        else current_app.config["ALLOWED_EEG_EXTENSIONS"]
    )
    human_label = "MRI" if modality == "mri" else "EEG"

    if not upload or not upload.filename:
        errors.append(f"Data {human_label} wajib diunggah untuk analisis {human_label}.")
    elif not has_allowed_extension(upload.filename, allowed):
        expected = "PNG, JPG, atau JPEG" if modality == "mri" else "CSV, TXT, atau EDF"
        errors.append(f"Data {human_label} harus berupa {expected}.")

    if errors:
        return render_template(
            "periksa.html",
            errors=errors,
            form_data=form_data,
            active_modality=modality,
        ), 400

    patient = PatientService().create(patient_id, age, sex, seizure_type, notes)
    path = None
    try:
        path = save_upload(
            upload,
            current_app.config["UPLOAD_FOLDER"],
            modality,
            current_app.config["MAX_FILE_BYTES"],
        )
        with temporary_uploads(path):
            module = current_app.extensions["prediction_service"]
            result = module.predict_mri(path) if modality == "mri" else module.predict_eeg(path)
    except (UploadError, InvalidMRIError, InvalidEEGError, PredictionError) as exc:
        if path:
            path.unlink(missing_ok=True)
        return render_template(
            "periksa.html",
            errors=[str(exc)],
            form_data=form_data,
            active_modality=modality,
        ), 400

    return render_template(
        "periksa.html",
        patient=patient,
        result=result,
        active_modality=modality,
    )
