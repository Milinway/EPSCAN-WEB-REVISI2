import io

import pytest

werkzeug = pytest.importorskip("werkzeug")
from werkzeug.datastructures import FileStorage  # noqa: E402

from utils.file_handler import UploadTooLargeError, save_upload  # noqa: E402


def test_save_upload_enforces_file_limit(tmp_path):
    file = FileStorage(stream=io.BytesIO(b"123456"), filename="demo.csv")
    with pytest.raises(UploadTooLargeError):
        save_upload(file, tmp_path, "eeg", max_bytes=5)
