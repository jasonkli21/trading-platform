import hashlib
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Protocol

from .core import Row, Settings, digest, encode


class Storage(Protocol):
    def put(self, key: str, data: bytes) -> str: ...
    def read(self, key: str, generation: str) -> bytes: ...


class Files:
    def __init__(self, path: Path):
        self.path = path

    def read(self, key, generation):
        if not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("Invalid object key")
        return (self.path / key).read_bytes()

    def put(self, key, data):
        self.path.mkdir(mode=0o700, exist_ok=True, parents=True)
        with NamedTemporaryFile(dir=self.path, delete=False) as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, self.path / key)
        return key


class Bucket:
    def __init__(self, name):
        from google.cloud.storage import Client

        self.bucket = Client().bucket(name)

    def put(self, key, data):
        from google.api_core.exceptions import PreconditionFailed

        blob = self.bucket.blob(key)
        try:
            blob.upload_from_string(data, if_generation_match=0, timeout=8, retry=None)
        except PreconditionFailed:
            blob.reload(timeout=8, retry=None)
        return str(blob.generation)

    def read(self, key, generation):
        return self.bucket.blob(key, generation=int(generation)).download_as_bytes(
            timeout=8, retry=None
        )


def store(s: Settings) -> Storage:
    return Bucket(s.env["BUCKET"]) if s.hosted else Files(s.objects)


def verify(storage: Storage, key, generation):
    if hashlib.sha256(storage.read(key, generation)).hexdigest() != key:
        raise ValueError("Corrupt evidence " + key)


def prepare(storage: Storage, items: list[Row]):
    out = []
    for data in items:
        key = digest(data)
        generation = storage.put(key, encode(data).encode())
        verify(storage, key, generation)
        out.append((data, key, generation))
    return out


def quarantine_orphans(root: Path, referenced: set[str], before: float) -> int:
    """Offline maintenance. Move only old unreferenced content, never delete evidence."""
    quarantine = root / ".quarantine"
    count = 0
    for path in root.iterdir():
        if not re.fullmatch("[0-9a-f]{64}", path.name) or path.name in referenced:
            continue
        if path.is_symlink() or not path.is_file() or path.stat().st_mtime >= before:
            continue
        quarantine.mkdir(mode=0o700, exist_ok=True)
        path.rename(quarantine / path.name)
        count += 1
    return count
