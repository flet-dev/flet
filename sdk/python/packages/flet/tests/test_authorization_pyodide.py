"""Pyodide (flet build web) page.login must have a working Authorization.

Regression: `_default_authorization_impl()` returned the abstract
`Authorization` base on Pyodide, so `Page.login()` crashed with
`TypeError: Authorization() takes no arguments`. `httpx`/`oauthlib` are
excluded on Emscripten (see flet's pyproject markers), so the Pyodide
path must build the authorize URL with stdlib and do HTTP via pyfetch.
"""

from __future__ import annotations

import sys
import time
import types
from urllib.parse import parse_qs, urlparse

import pytest

import flet.auth.authorization_service as auth_service
import flet.controls.page as page_module
from flet.auth.authorization_service import AuthorizationService
from flet.auth.providers.auth0_oauth_provider import Auth0OAuthProvider


class _FakeFetchResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._payload = payload
        self.status = status

    async def string(self) -> str:
        import json

        return json.dumps(self._payload)

    async def json(self) -> dict:
        return self._payload


def _install_fake_pyfetch(monkeypatch, calls: list[dict]):
    async def pyfetch(url, **kwargs):
        calls.append({"url": url, **kwargs})
        if url.endswith("/oauth/token"):
            return _FakeFetchResponse(
                {
                    "access_token": "access-123",
                    "token_type": "Bearer",
                    "expires_in": 3600,
                    "refresh_token": "refresh-123",
                    "scope": "openid profile email",
                }
            )
        if url.endswith("/userinfo"):
            assert kwargs["headers"]["Authorization"] == "Bearer access-123"
            return _FakeFetchResponse(
                {"sub": "auth0|123", "name": "Test User", "email": "t@e.com"}
            )
        raise AssertionError(f"unexpected pyfetch url: {url}")

    pyodide = types.ModuleType("pyodide")
    pyodide_http = types.ModuleType("pyodide.http")
    pyodide_http.pyfetch = pyfetch  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pyodide", pyodide)
    monkeypatch.setitem(sys.modules, "pyodide.http", pyodide_http)


def _simulate_pyodide(monkeypatch):
    """Pretend sys.platform == 'emscripten' and oauthlib/httpx are absent."""
    monkeypatch.setattr(auth_service, "is_pyodide", lambda: True, raising=False)
    # `from oauthlib.oauth2 import ...` raises ImportError when the
    # sys.modules entry is None - exactly the Emscripten situation.
    monkeypatch.setitem(sys.modules, "oauthlib.oauth2", None)
    monkeypatch.setitem(sys.modules, "httpx", None)


def _make_service() -> AuthorizationService:
    provider = Auth0OAuthProvider(
        domain="example.auth0.com", client_id="cid", client_secret=""
    )
    return AuthorizationService(provider, fetch_user=True, fetch_groups=False)


def test_default_authorization_impl_on_pyodide_is_concrete(monkeypatch):
    monkeypatch.setattr(page_module, "is_pyodide", lambda: True)

    impl = page_module._default_authorization_impl()

    assert impl is AuthorizationService


def test_pyodide_get_authorization_data_without_oauthlib(monkeypatch):
    _simulate_pyodide(monkeypatch)
    service = _make_service()

    url, state = service.get_authorization_data(
        redirect_url="http://127.0.0.1:8550/web_auth_callback.html",
        ensure_pkce=True,
    )

    parsed = urlparse(url)
    qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}
    assert parsed.netloc == "example.auth0.com"
    assert parsed.path == "/authorize"
    assert qs["response_type"] == "code"
    assert qs["client_id"] == "cid"
    assert qs["redirect_uri"] == "http://127.0.0.1:8550/web_auth_callback.html"
    assert qs["state"] == state
    assert "openid" in qs["scope"]
    assert qs["code_challenge"]
    assert qs["code_challenge_method"] == "S256"


@pytest.mark.asyncio
async def test_pyodide_request_token_and_user_via_pyfetch(monkeypatch):
    _simulate_pyodide(monkeypatch)
    calls: list[dict] = []
    _install_fake_pyfetch(monkeypatch, calls)
    service = _make_service()

    _url, _state = service.get_authorization_data(
        redirect_url="http://127.0.0.1:8550/web_auth_callback.html",
        ensure_pkce=True,
    )
    await service.request_token("code-123")

    token_call = next(c for c in calls if c["url"].endswith("/oauth/token"))
    assert token_call["method"] == "POST"
    body = {k: v[0] for k, v in parse_qs(token_call["body"]).items()}
    assert body["grant_type"] == "authorization_code"
    assert body["code"] == "code-123"
    assert body["client_id"] == "cid"
    assert body["code_verifier"]

    token = await service.get_token()
    assert token is not None
    assert token.access_token == "access-123"
    assert service.user is not None
    assert service.user.id == "auth0|123"
    assert service.user.get("email") == "t@e.com"


def test_a_form_encoded_token_response_parses_like_json():
    """A form-encoded token response gives the same token as a JSON one."""
    token = auth_service._parse_token_payload(
        "access_token=a&token_type=bearer&expires_in=60"
    )
    assert token["access_token"] == "a"
    assert token["expires_at"] > time.time()
