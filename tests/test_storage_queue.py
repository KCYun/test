from pathlib import Path

import pytest

from self_funding.ledger import init_db
from self_funding.sync_queue import queue_items, stage_file
from self_funding.storage import LocalStagingBackend

def test_local_backend_creates_standard_folders(tmp_path: Path):
    backend = LocalStagingBackend(tmp_path / "staging")
    folders = backend.initialize()
    assert len(folders) == 8
    assert all(folder.is_dir() for folder in folders)

def test_stage_file_creates_pending_queue_item(tmp_path: Path, monkeypatch):
    db = tmp_path / "ledger.sqlite3"
    monkeypatch.setenv("SELF_FUNDING_DB", str(db))
    init_db()
    source = tmp_path / "report.md"
    source.write_text("# Research\n", encoding="utf-8")
    item_id = stage_file(source, "01_Market_Research/report.md", tmp_path / "stage")
    items = queue_items("pending")
    assert len(items) == 1
    assert items[0]["id"] == item_id
    assert items[0]["sha256"]
    assert Path(items[0]["local_path"]).read_text(encoding="utf-8") == "# Research\n"

def test_rejects_path_traversal(tmp_path: Path):
    backend = LocalStagingBackend(tmp_path / "stage")
    source = tmp_path / "a.txt"
    source.write_text("a", encoding="utf-8")
    with pytest.raises(ValueError):
        backend.put(source, "../escape.txt")
