from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

DEFAULT_ROOT = Path(os.environ.get("SELF_FUNDING_STAGING", "data/staging"))
PROJECT_DIRS = (
    "01_Market_Research",
    "02_Opportunity_Analysis",
    "03_Product",
    "04_Marketing",
    "05_Customers",
    "06_Finance",
    "07_Reports",
    "08_Backups",
)


class StorageBackend(Protocol):
    def put(self, source: Path, destination: str) -> str: ...
    def exists(self, destination: str) -> bool: ...


def safe_relative_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or not path.parts or any(part in {"..", "."} for part in path.parts):
        raise ValueError("destination must be a safe relative path")
    return path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass
class LocalStagingBackend:
    root: Path = DEFAULT_ROOT

    def __post_init__(self) -> None:
        self.root = self.root.expanduser().resolve()

    def initialize(self) -> list[Path]:
        created = []
        for name in PROJECT_DIRS:
            target = self.root / name
            target.mkdir(parents=True, exist_ok=True)
            created.append(target)
        return created

    def put(self, source: Path, destination: str) -> str:
        source = source.expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(source)
        relative = safe_relative_path(destination)
        target = (self.root / relative).resolve()
        if self.root not in target.parents:
            raise ValueError("destination escapes staging root")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Avoid silently overwriting a different staged artifact.
        if target.exists() and sha256_file(target) != sha256_file(source):
            raise FileExistsError(f"staging destination already exists with different content: {target}")
        if not target.exists():
            target.write_bytes(source.read_bytes())
        return str(target.relative_to(self.root))
    
    def exists(self, destination: str) -> bool:
        target = (self.root / safe_relative_path(destination)).resolve()
        return self.root in target.parents and target.is_file()
