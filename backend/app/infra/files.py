"""Keep uploaded files on disk, under LOCAL_BLOB_PATH.

Keys are built from database IDs only, so a file name can't choose where it is stored.
"""

from pathlib import Path

from app.config.settings import get_settings


def _path(key: str) -> Path:
    root = Path(get_settings().local_blob_path).resolve()
    path = (root / key).resolve()
    if not path.is_relative_to(root):
        raise ValueError("The file key leaves the storage folder")
    return path


def save(key: str, content: bytes) -> None:
    path = _path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def read(key: str) -> bytes | None:
    path = _path(key)
    return path.read_bytes() if path.is_file() else None


def delete(key: str) -> None:
    _path(key).unlink(missing_ok=True)
