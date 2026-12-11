import io

import numpy as np
import pytest
from PIL import Image

pytest.importorskip("flask")

from app import create_app  # noqa: E402
from config import TestConfig  # noqa: E402


def test_public_pages_render():
    client = create_app(TestConfig).test_client()
    for path in ["/", "/periksa", "/edukasi", "/panduan", "/api/status"]:
        assert client.get(path).status_code == 200


def test_legacy_guide_routes_redirect_to_combined_guide():
    client = create_app(TestConfig).test_client()
    assert client.get("/arsitektur").status_code in {301, 302, 308}
    assert client.get("/sop").status_code in {301, 302, 308}


def test_mri_can_be_submitted_without_eeg():
    client = create_app(TestConfig).test_client()
    buffer = io.BytesIO()
    Image.fromarray(np.full((64, 64), 120, dtype=np.uint8)).save(buffer, format="PNG")
    buffer.seek(0)

    response = client.post(
        "/periksa",
        data={
            "patient_id": "Pasien-001",
            "age": "10",
            "sex": "Tidak disebutkan",
            "seizure_type": "Belum diketahui",
            "notes": "demo",
            "modality": "mri",
            "mri": (buffer, "scan.png"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert b"ANALISIS MRI" in response.data


def test_eeg_can_be_submitted_without_mri():
    client = create_app(TestConfig).test_client()
    sfreq = 256
    time = np.arange(sfreq * 4) / sfreq
    data = np.column_stack([time, np.sin(2 * np.pi * 8 * time), np.sin(2 * np.pi * 12 * time)])
    payload = io.BytesIO()
    np.savetxt(payload, data, delimiter=",")
    payload.seek(0)

    response = client.post(
        "/periksa",
        data={
            "patient_id": "Pasien-002",
            "age": "9",
            "sex": "Perempuan",
            "seizure_type": "Belum diketahui",
            "notes": "demo",
            "modality": "eeg",
            "eeg": (payload, "signal.csv"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert b"ANALISIS EEG" in response.data
