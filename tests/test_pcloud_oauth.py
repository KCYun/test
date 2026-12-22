from urllib.parse import parse_qs, urlparse

import pytest

from self_funding.pcloud_oauth import (
    OAuthCallbackError,
    build_authorize_url,
    exchange_code_with_mock,
    new_state,
    parse_callback,
)


def test_build_authorize_url_contains_code_flow_and_state():
    state = new_state()
    url = build_authorize_url("client-123", "http://127.0.0.1:8765/callback", state)
    query = parse_qs(urlparse(url).query)
    assert query["response_type"] == ["code"]
    assert query["client_id"] == ["client-123"]
    assert query["state"] == [state]


def test_parse_and_mock_exchange_us_callback():
    state = new_state()
    callback = parse_callback(
        f"code=sample-code&state={state}&locationid=1&hostname=api.pcloud.com",
        state,
    )
    result = exchange_code_with_mock(callback)
    assert result["access_token"] == "mock-access-token"
    assert result["hostname"] == "api.pcloud.com"


def test_parse_eu_callback():
    state = new_state()
    callback = parse_callback(
        f"code=sample-code&state={state}&locationid=2&hostname=eapi.pcloud.com",
        state,
    )
    assert callback.location_id == 2
    assert callback.hostname == "eapi.pcloud.com"


def test_reject_state_mismatch():
    with pytest.raises(OAuthCallbackError, match="state mismatch"):
        parse_callback("code=x&state=wrong&locationid=1&hostname=api.pcloud.com", "right")


def test_reject_region_host_mismatch():
    state = new_state()
    with pytest.raises(OAuthCallbackError, match="do not match"):
        parse_callback(
            f"code=x&state={state}&locationid=1&hostname=eapi.pcloud.com",
            state,
        )


def test_reject_missing_or_repeated_code():
    state = new_state()
    with pytest.raises(OAuthCallbackError):
        parse_callback(
            f"code=x&code=y&state={state}&locationid=1&hostname=api.pcloud.com",
            state,
        )


def test_exchange_code_posts_secret_in_body_not_url(monkeypatch):
    import json
    from io import BytesIO
    from urllib.request import Request
    from self_funding.pcloud_oauth import exchange_code, OAuthCallback

    captured = {}
    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({
                "result": 0, "access_token": "test-token",
                "token_type": "bearer", "uid": 123,
            }).encode()

    def fake_urlopen(request, timeout):
        captured["request"] = request
        return FakeResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    callback = OAuthCallback("auth-code", "state", 1, "api.pcloud.com")
    result = exchange_code(callback, "client-id", "client-secret")
    request = captured["request"]
    assert result["uid"] == 123
    assert request.full_url == "https://api.pcloud.com/oauth2_token"
    assert b"client-secret" in request.data
    assert b"client-secret" not in request.full_url.encode()
    assert request.get_method() == "POST"
