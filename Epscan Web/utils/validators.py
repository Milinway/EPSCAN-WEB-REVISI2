from __future__ import annotations

from pathlib import Path


VALID_SEX_VALUES = {"Perempuan", "Laki-laki", "Tidak disebutkan"}
VALID_MODALITIES = {"mri", "eeg"}


def has_allowed_extension(filename: str, allowed: set[str]) -> bool:
    if not filename:
        return False
    return Path(filename).suffix.lower().lstrip(".") in allowed


def validate_patient_fields(patient_id: str, age: str, sex: str) -> list[str]:
    errors: list[str] = []
    normalized_id = " ".join((patient_id or "").strip().split())

    if not normalized_id:
        errors.append("ID pasien wajib diisi.")
    elif len(normalized_id) > 80:
        errors.append("ID pasien maksimal 80 karakter.")

    try:
        numeric_age = int(age)
        if not 0 <= numeric_age <= 18:
            errors.append("Untuk prototype pediatrik, usia harus berada pada rentang 0 sampai 18 tahun.")
    except (TypeError, ValueError):
        errors.append("Usia harus berupa angka.")

    if sex not in VALID_SEX_VALUES:
        errors.append("Pilihan jenis kelamin tidak valid.")

    return errors
