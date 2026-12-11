from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Patient:
    patient_id: str
    age: int
    sex: str
    seizure_type: str
    notes: str


class PatientService:
    """Normalizes examination metadata without persistence."""

    def create(
        self,
        patient_id: str,
        age: str,
        sex: str,
        seizure_type: str = "Belum diketahui",
        notes: str = "",
    ) -> Patient:
        return Patient(
            patient_id=" ".join(patient_id.strip().split()),
            age=int(age),
            sex=sex.strip() or "Tidak disebutkan",
            seizure_type=(seizure_type or "Belum diketahui").strip(),
            notes=" ".join((notes or "").strip().split()),
        )
