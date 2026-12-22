from __future__ import annotations

from pathlib import Path
from typing import Any

from .pcloud import PCloudClient
from .storage import safe_relative_path, sha256_file
from .sync_queue import mark_failed, mark_synced, queue_items


def _remote_sha256(client: PCloudClient, metadata: dict[str, Any]) -> str:
    file_id = metadata.get("fileid")
    if not file_id:
        raise RuntimeError("Remote file metadata has no fileid; cannot verify upload.")
    checksums = client.checksum_file(int(file_id))
    digest = str(checksums.get("sha256", "")).lower()
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise RuntimeError("pCloud did not return a valid SHA-256 checksum; item was not marked synced.")
    return digest


def sync_queue(client: PCloudClient | None = None, limit: int = 0,
               include_failed: bool = False) -> dict[str, int]:
    """Upload queued artifacts and mark synced only after remote SHA-256 verification.

    Existing same-name/same-content files are treated as already uploaded. A
    same-name/different-content file is a collision and is never overwritten.
    """
    if limit < 0:
        raise ValueError("limit must be zero (unlimited) or a positive integer")
    client = client or PCloudClient()
    pending = queue_items("pending")
    failed = queue_items("failed") if include_failed else []
    items = sorted([*pending, *failed], key=lambda row: int(row["id"]))
    if limit:
        items = items[:limit]

    stats = {"selected": len(items), "synced": 0, "failed": 0, "skipped": 0}
    for item in items:
        item_id = int(item["id"])
        try:
            local_path = Path(str(item["local_path"])).expanduser()
            if not local_path.is_file():
                raise FileNotFoundError("Staged source file is missing.")
            actual_sha = sha256_file(local_path)
            if actual_sha != str(item["sha256"]).lower():
                raise RuntimeError("Staged file SHA-256 changed after it was queued; refusing upload.")

            relative = safe_relative_path(str(item["target_path"]))
            if len(relative.parts) < 2:
                raise ValueError("Target path must include a project folder and filename.")
            if relative.parts[0] not in {
                "01_Market_Research", "02_Opportunity_Analysis", "03_Product",
                "04_Marketing", "05_Customers", "06_Finance", "07_Reports", "08_Backups",
            }:
                raise ValueError("Target path must begin with one of the eight project folders.")
            folder_path = "AI-Self-Funding/" + "/".join(relative.parts[:-1])
            folder_id = client.ensure_folder_path(folder_path)
            listing = client.list_folder(folder_id)
            matches = [
                entry for entry in listing.get("contents", [])
                if not entry.get("isfolder") and entry.get("name") == relative.name
            ]
            if len(matches) > 1:
                raise RuntimeError("Multiple remote files have the target name; manual review required.")
            if matches:
                remote_sha = _remote_sha256(client, matches[0])
                if remote_sha != actual_sha:
                    raise RuntimeError("Remote filename collision: existing file has different content; not overwritten.")
                mark_synced(item_id, str(matches[0].get("fileid", "")))
                stats["synced"] += 1
                continue

            # rename_if_exists avoids overwriting if another client creates the
            # same name between our preflight listing and upload.
            client.upload_file(local_path, folder_id, rename_if_exists=True)
            verify_listing = client.list_folder(folder_id)
            verified = [
                entry for entry in verify_listing.get("contents", [])
                if not entry.get("isfolder") and entry.get("name") == relative.name
            ]
            if len(verified) != 1:
                raise RuntimeError("Upload completed but the exact target filename is absent or ambiguous; not marked synced.")
            remote_sha = _remote_sha256(client, verified[0])
            if remote_sha != actual_sha:
                raise RuntimeError("Remote SHA-256 does not match staged source; not marked synced.")
            mark_synced(item_id, str(verified[0].get("fileid", "")))
            stats["synced"] += 1
        except Exception as exc:
            # Store only a concise error string. API client errors never include
            # bearer tokens; secrets and callback URLs are not part of queue data.
            mark_failed(item_id, str(exc) or type(exc).__name__)
            stats["failed"] += 1
    return stats
