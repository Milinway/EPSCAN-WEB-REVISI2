from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import uuid4

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


class UploadError(ValueError):
    pass


class UploadTooLargeError(UploadError):
    pass


def save_upload(
    file: FileStorage,
    upload_dir: Path,
    prefix: str,
    max_bytes: int,
) -> Path:
    """Stream an upload to a unique temporary path while enforcing a size cap."""

    upload_dir.mkdir(parents=True, exist_ok=True)
    original = secure_filename(file.filename or "upload") or "upload"
    target = upload_dir / f"{prefix}-{uuid4().hex[:12]}-{original}"

    written = 0
    try:
        with target.open("wb") as destination:
            while True:
                chunk = file.stream.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    raise UploadTooLargeError(
                        f"Ukuran file {prefix.upper()} melebihi batas {max_bytes // (1024 * 1024)} MB."
                    )
                destination.write(chunk)
    except Exception:
        target.unlink(missing_ok=True)
        raise

    if written == 0:
        target.unlink(missing_ok=True)
        raise UploadError(f"File {prefix.upper()} kosong.")

    return target


@contextmanager
def temporary_uploads(*paths: Path) -> Iterator[None]:
    try:
        yield
    finally:
        for path in paths:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
