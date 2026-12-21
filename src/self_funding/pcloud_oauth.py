from __future__ import annotations

import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

AUTHORIZE_URL = "https://my.pcloud.com/oauth2/authorize"
REGIONAL_HOSTS = {1: "api.pcloud.com", 2: "eapi.pcloud.com"}
KEYRING_SERVICE = "ai-self-funding-pcloud"


class OAuthCallbackError(ValueError):
    """Raised when an OAuth callback is invalid or cannot be trusted."""


@dataclass(frozen=True)
class OAuthCallback:
    code: str
    state: str
    location_id: int
    hostname: str


def new_state() -> str:
    return secrets.token_urlsafe(32)


def build_authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    if not client_id.strip() or not state.strip():
        raise ValueError("client_id and state are required")
    parsed = urllib.parse.urlparse(redirect_uri)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port:
        raise ValueError("redirect_uri must use an explicit local HTTP loopback address and port")
    return AUTHORIZE_URL + "?" + urllib.parse.urlencode({
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "state": state,
    })


def parse_callback(query_string: str, expected_state: str) -> OAuthCallback:
    values = urllib.parse.parse_qs(query_string.lstrip("?"), keep_blank_values=True)
    if "error" in values:
        raise OAuthCallbackError("pCloud authorization was denied or failed")
    def one(name: str) -> str:
        items = values.get(name, [])
        if len(items) != 1 or not items[0]:
            raise OAuthCallbackError(f"Missing or repeated OAuth callback parameter: {name}")
        return items[0]
    state = one("state")
    if not secrets.compare_digest(state, expected_state):
        raise OAuthCallbackError("OAuth state mismatch")
    code = one("code")
    try:
        location_id = int(one("locationid"))
    except ValueError:
        raise OAuthCallbackError("Invalid pCloud locationid") from None
    hostname = one("hostname").lower()
    if REGIONAL_HOSTS.get(location_id) != hostname:
        raise OAuthCallbackError("pCloud locationid and hostname do not match a supported region")
    return OAuthCallback(code, state, location_id, hostname)


def exchange_code(callback: OAuthCallback, client_id: str, client_secret: str,
                  timeout: int = 30) -> dict[str, Any]:
    """Exchange an authorization code over HTTPS; never log the request URL or response token."""
    if not client_id or not client_secret:
        raise ValueError("PCLOUD_CLIENT_ID and PCLOUD_CLIENT_SECRET are required")
    body = urllib.parse.urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "code": callback.code,
    }).encode("ascii")
    request = urllib.request.Request(
        f"https://{callback.hostname}/oauth2_token", data=body,
        headers={"User-Agent": "ai-self-funding/0.3", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            import json
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise OAuthCallbackError(f"pCloud token exchange failed (HTTP {exc.code})") from None
    except urllib.error.URLError:
        raise OAuthCallbackError("Could not reach pCloud token endpoint") from None
    except (UnicodeDecodeError, ValueError):
        raise OAuthCallbackError("pCloud returned an invalid token response") from None
    if not isinstance(payload, dict) or payload.get("result") != 0:
        code = payload.get("result", "unknown") if isinstance(payload, dict) else "unknown"
        raise OAuthCallbackError(f"pCloud rejected the authorization code (result {code})")
    if payload.get("token_type", "").lower() != "bearer" or not payload.get("access_token"):
        raise OAuthCallbackError("pCloud token response did not contain a bearer access token")
    return payload


def _keyring():
    try:
        import keyring
    except ImportError:
        raise RuntimeError('Install the auth extra first: pip install -e ".[auth]"') from None
    backend = keyring.get_keyring()
    module = type(backend).__module__
    secure_modules = (
        "keyring.backends.macOS", "keyring.backends.Windows",
        "keyring.backends.SecretService", "keyring.backends.kwallet",
    )
    if getattr(backend, "priority", 0) <= 0 or not module.startswith(secure_modules):
        raise RuntimeError("No supported secure OS Keyring backend is active; refusing to store the pCloud token.")
    return keyring


def save_token(access_token: str, uid: str | int) -> None:
    if not access_token:
        raise ValueError("access_token is required")
    kr = _keyring()
    kr.set_password(KEYRING_SERVICE, "access_token", access_token)
    kr.set_password(KEYRING_SERVICE, "uid", str(uid))


def load_token() -> str | None:
    return _keyring().get_password(KEYRING_SERVICE, "access_token")


def delete_token() -> None:
    kr = _keyring()
    for username in ("access_token", "uid"):
        try:
            kr.delete_password(KEYRING_SERVICE, username)
        except kr.errors.PasswordDeleteError:
            pass


def authorize_local(client_id: str, client_secret: str, redirect_uri: str,
                    expected_region: str = "us", timeout: int = 180,
                    open_browser: bool = True) -> dict[str, Any]:
    """Run a loopback authorization-code flow and save the token to OS Keyring."""
    if expected_region not in {"us", "eu"}:
        raise ValueError("expected_region must be 'us' or 'eu'")
    parsed = urllib.parse.urlparse(redirect_uri)
    if parsed.hostname != "127.0.0.1" or parsed.scheme != "http" or not parsed.port:
        raise ValueError("Redirect URI must be an explicit HTTP loopback URL")
    state = new_state()
    authorize_url = build_authorize_url(client_id, redirect_uri, state)
    result: dict[str, Any] = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            request_url = urllib.parse.urlparse(self.path)
            if request_url.path != (parsed.path or "/"):
                self.send_error(404)
                return
            try:
                callback = parse_callback(request_url.query, state)
                expected_id = 1 if expected_region == "us" else 2
                if callback.location_id != expected_id:
                    raise OAuthCallbackError(
                        f"pCloud account region mismatch: expected {expected_region.upper()}, "
                        f"received locationid={callback.location_id}"
                    )
                token_payload = exchange_code(callback, client_id, client_secret)
                save_token(token_payload["access_token"], token_payload.get("uid", "unknown"))
                result.update({"uid": token_payload.get("uid"), "hostname": callback.hostname})
                body = b"pCloud authorization completed. You may close this browser tab."
                self.send_response(200)
            except (OAuthCallbackError, ValueError, RuntimeError) as exc:
                result["error"] = str(exc)
                body = b"pCloud authorization failed. Return to the terminal for details."
                self.send_response(400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = HTTPServer((parsed.hostname, parsed.port), CallbackHandler)
    server.timeout = 1
    try:
        if open_browser:
            webbrowser.open(authorize_url)
        else:
            print(authorize_url)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and not result:
            server.handle_request()
    finally:
        server.server_close()
    if not result:
        raise TimeoutError(f"No pCloud callback received within {timeout} seconds.")
    if "error" in result:
        raise OAuthCallbackError(result["error"])
    return result


def exchange_code_with_mock(callback: OAuthCallback, *, mock_token: str = "mock-access-token") -> dict[str, str | int]:
    if not callback.code:
        raise OAuthCallbackError("Authorization code is required")
    return {
        "access_token": mock_token,
        "token_type": "bearer",
        "uid": 0,
        "hostname": callback.hostname,
        "locationid": callback.location_id,
    }
