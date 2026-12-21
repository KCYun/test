from __future__ import annotations

import secrets
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlparse

AUTHORIZE_URL = "https://my.pcloud.com/oauth2/authorize"
REGIONAL_HOSTS = {1: "api.pcloud.com", 2: "eapi.pcloud.com"}


class OAuthCallbackError(ValueError):
    """Raised when an OAuth callback is invalid or cannot be trusted."""


@dataclass(frozen=True)
class OAuthCallback:
    code: str
    state: str
    location_id: int
    hostname: str


def new_state() -> str:
    """Return an unpredictable state value for CSRF protection."""
    return secrets.token_urlsafe(32)


def build_authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    if not client_id.strip() or not state.strip():
        raise ValueError("client_id and state are required")
    parsed = urlparse(redirect_uri)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("redirect_uri must be an absolute HTTP(S) URL")
    return AUTHORIZE_URL + "?" + urlencode({
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "state": state,
    })


def parse_callback(query_string: str, expected_state: str) -> OAuthCallback:
    """Validate a pCloud authorization-code callback query string."""
    values = parse_qs(query_string.lstrip("?"), keep_blank_values=True, strict_parsing=False)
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
    expected_host = REGIONAL_HOSTS.get(location_id)
    if expected_host is None or hostname != expected_host:
        raise OAuthCallbackError("pCloud locationid and hostname do not match a supported region")
    return OAuthCallback(code, state, location_id, hostname)


def exchange_code_with_mock(callback: OAuthCallback, *, mock_token: str = "mock-access-token") -> dict[str, str | int]:
    """Mock only: deterministic stand-in for pCloud oauth2_token; never performs network I/O."""
    if not callback.code:
        raise OAuthCallbackError("Authorization code is required")
    return {
        "access_token": mock_token,
        "token_type": "bearer",
        "uid": 0,
        "hostname": callback.hostname,
        "locationid": callback.location_id,
    }
