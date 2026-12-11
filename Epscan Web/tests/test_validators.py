from utils.validators import has_allowed_extension, validate_patient_fields


def test_extension_validation_is_case_insensitive():
    assert has_allowed_extension("scan.JPG", {"jpg", "jpeg"})
    assert has_allowed_extension("recording.EdF", {"edf"})
    assert not has_allowed_extension("scan.exe", {"jpg", "jpeg"})


def test_patient_validation_accepts_valid_pediatric_data():
    assert validate_patient_fields("Pasien-001", "17", "Tidak disebutkan") == []


def test_patient_validation_rejects_invalid_input():
    errors = validate_patient_fields("", "200", "invalid")
    assert len(errors) == 3
