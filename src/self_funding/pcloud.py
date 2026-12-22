from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API_HOSTS = {"us": "https://api.pcloud.com", "eu": "https://eapi.pcloud.com"}
DEFAULT_FOLDERS = (
    "AI-Self-Funding",
    "01_Market_Research",
    "02_Opportunity_Analysis",
    "03_Product",
    "04_Marketing",
    "05_Customers",
    "06_Finance",
    "07_Reports",
    "08_Backups",
)


class PCloudError(RuntimeError):
    """Safe-to-display pCloud API error; never includes credentials."""


def normalize_user_info(payload: dict[str, Any]) -> dict[str, Any]:
    """Accept both documented top-level fields and legacy nested userinfo payloads."""
    nested = payload.get("userinfo")
    return nested if isinstance(nested, dict) else payload


class PCloudClient:
    """pCloud HTTP API client; reads a token from env or OS Keyring."""

    def __init__(self, token: str | None = None, region: str | None = None, timeout: int = 30):
        self.token = (token or os.environ.get("PCLOUD_ACCESS_TOKEN", "")).strip()
        if not self.token:
            try:
                from .pcloud_oauth import load_token
                self.token = (load_token() or "").strip()
            except RuntimeError:
                self.token = ""
        self.region = (region or os.environ.get("PCLOUD_REGION", "eu")).strip().lower()
        self.timeout = timeout
        if self.region not in API_HOSTS:
            raise PCloudError("PCLOUD_REGION must be 'us' or 'eu'.")
        if not self.token:
            raise PCloudError("No pCloud token found. Run `self-funding pcloud auth` or set PCLOUD_ACCESS_TOKEN locally.")
        self.base_url = API_HOSTS[self.region]

    def _request(self, method: str, params: dict[str, Any] | None = None,
                 body: bytes | None = None, content_type: str | None = None) -> dict[str, Any]:
        query = urllib.parse.urlencode(params or {})
        url = f"{self.base_url}/{method}"
        if query:
            url += f"?{query}"
        headers = {"Authorization": f"Bearer {self.token}", "User-Agent": "ai-self-funding/0.3"}
        if content_type:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(url, data=body, headers=headers, method="POST" if body is not None else "GET")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise PCloudError(f"pCloud HTTP error {exc.code}. Check connectivity and API permissions.") from None
        except urllib.error.URLError:
            raise PCloudError("Could not reach pCloud. Check network connectivity and region.") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise PCloudError("pCloud returned an invalid JSON response.") from None
        if not isinstance(payload, dict):
            raise PCloudError("Unexpected pCloud API response.")
        result = payload.get("result")
        if result != 0:
            raise PCloudError(f"pCloud API returned result code {result}.")
        return payload

    def user_info(self) -> dict[str, Any]:
        return self._request("userinfo")

    def list_folder(self, folder_id: int = 0) -> dict[str, Any]:
        return self._request("listfolder", {"folderid": int(folder_id)}).get("metadata", {})

    def checksum_file(self, file_id: int) -> dict[str, Any]:
        """Return pCloud's server-computed checksums (SHA-256 is available in EU)."""
        return self._request("checksumfile", {"fileid": int(file_id)})

    def create_folder(self, parent_folder_id: int, name: str) -> dict[str, Any]:
        if not name or name in {".", ".."} or "/" in name or chr(92) in name or chr(0) in name:
            raise ValueError("Folder name must be a single non-empty path segment.")
        return self._request("createfolder", {"folderid": int(parent_folder_id), "name": name}).get("metadata", {})

    def ensure_folder_path(self, path: str) -> int:
        parts = [part for part in path.strip("/").split("/") if part]
        current_id = 0
        for part in parts:
            listing = self.list_folder(current_id)
            found = next((item for item in listing.get("contents", [])
                          if item.get("isfolder") and item.get("name") == part), None)
            if found:
                current_id = int(found.get("folderid", str(found.get("id", "d0")).lstrip("d")))
            else:
                created = self.create_folder(current_id, part)
                current_id = int(created["folderid"])
        return current_id

    def upload_file(self, local_path: str | Path, folder_id: int, rename_if_exists: bool = True) -> dict[str, Any]:
        path = Path(local_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(path)
        boundary = "----AISelfFundingBoundary7MA4YWxkTrZu0gW"
        filename = path.name.replace('"', "")
        chunks = [
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="folderid"\r\n\r\n{int(folder_id)}\r\n'.encode(),
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode(),
            b"Content-Type: application/octet-stream\r\n\r\n",
            path.read_bytes(),
            f"\r\n--{boundary}--\r\n".encode(),
        ]
        return self._request(
            "uploadfile",
            {"renameifexists": 1 if rename_if_exists else 0, "nopartial": 1},
            b"".join(chunks),
            f"multipart/form-data; boundary={boundary}",
        )

    def initialize_project_folders(self) -> dict[str, int]:
        root_id = self.ensure_folder_path(DEFAULT_FOLDERS[0])
        result = {"AI-Self-Funding": root_id}
        for name in DEFAULT_FOLDERS[1:]:
            result[name] = self.ensure_folder_path(f"AI-Self-Funding/{name}")
        return result
