from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from self_funding.sync_worker import sync_queue


class FakeClient:
    def __init__(self, remote=None):
        self.remote = list(remote or [])
        self.uploads = []
        self.next_id = 900

    def ensure_folder_path(self, path):
        return 77

    def list_folder(self, folder_id):
        return {"contents": list(self.remote)}

    def upload_file(self, local_path, folder_id, rename_if_exists=True):
        self.uploads.append((Path(local_path).name, folder_id, rename_if_exists))
        data = Path(local_path).read_bytes()
        self.remote.append({
            "name": Path(local_path).name, "isfolder": False,
            "fileid": self.next_id, "size": len(data),
        })
        self.next_id += 1
        return {"result": 0}

    def checksum_file(self, file_id):
        entry = next(item for item in self.remote if item["fileid"] == file_id)
        # Test fake stores the expected digest separately for the simulated remote.
        return {"sha256": entry["sha256"]}


class SyncWorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "report.md"
        self.source.write_text("verified report", encoding="utf-8")
        self.digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.item = {
            "id": 1, "local_path": str(self.source),
            "target_path": "07_Reports/report.md", "sha256": self.digest,
            "status": "pending",
        }

    def test_upload_and_verify_before_marking_synced(self):
        client = FakeClient()
        client.upload_file = self._upload_with_digest(client)
        with patch("self_funding.sync_worker.queue_items", return_value=[self.item]), \
             patch("self_funding.sync_worker.mark_synced") as synced, \
             patch("self_funding.sync_worker.mark_failed") as failed:
            result = sync_queue(client)
        self.assertEqual(result["synced"], 1)
        synced.assert_called_once_with(1, "900")
        failed.assert_not_called()
        self.assertEqual(client.uploads[0][2], True)

    def _upload_with_digest(self, client):
        def upload(local_path, folder_id, rename_if_exists=True):
            data = Path(local_path).read_bytes()
            client.uploads.append((Path(local_path).name, folder_id, rename_if_exists))
            client.remote.append({
                "name": Path(local_path).name, "isfolder": False,
                "fileid": 900, "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            })
            return {"result": 0}
        return upload

    def test_existing_matching_remote_file_is_idempotent(self):
        remote = {"name": "report.md", "isfolder": False, "fileid": 42,
                  "sha256": self.digest, "size": self.source.stat().st_size}
        client = FakeClient([remote])
        with patch("self_funding.sync_worker.queue_items", return_value=[self.item]), \
             patch("self_funding.sync_worker.mark_synced") as synced:
            result = sync_queue(client)
        self.assertEqual(result["synced"], 1)
        self.assertEqual(client.uploads, [])
        synced.assert_called_once_with(1, "42")

    def test_remote_collision_is_not_overwritten(self):
        remote = {"name": "report.md", "isfolder": False, "fileid": 42,
                  "sha256": "0" * 64, "size": self.source.stat().st_size}
        client = FakeClient([remote])
        with patch("self_funding.sync_worker.queue_items", return_value=[self.item]), \
             patch("self_funding.sync_worker.mark_failed") as failed:
            result = sync_queue(client)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(client.uploads, [])
        self.assertIn("collision", failed.call_args.args[1].lower())

    def test_changed_staged_file_is_rejected(self):
        self.source.write_text("changed", encoding="utf-8")
        client = FakeClient()
        with patch("self_funding.sync_worker.queue_items", return_value=[self.item]), \
             patch("self_funding.sync_worker.mark_failed") as failed:
            result = sync_queue(client)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(client.uploads, [])
        self.assertIn("changed", failed.call_args.args[1].lower())


if __name__ == "__main__":
    unittest.main()
