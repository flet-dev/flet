"""OIDCProvider.discover — OIDC issuer discovery only."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from flet.auth.oidc_provider import OIDCProvider

DISCOVERY_DOC = {
    "issuer": "https://example.auth0.com",
    "authorization_endpoint": "https://example.auth0.com/authorize",
    "token_endpoint": "https://example.auth0.com/oauth/token",
    "userinfo_endpoint": "https://example.auth0.com/userinfo",
    "jwks_uri": "https://example.auth0.com/.well-known/jwks.json",
    "end_session_endpoint": "https://example.auth0.com/v2/logout",
}


def _mock_response(payload: dict, status_code: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = json.dumps(payload)
    resp.json.return_value = payload
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error",
            request=MagicMock(),
            response=resp,
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


@pytest.mark.asyncio
async def test_discover_populates_endpoints_not_redirect():
    mock_get = AsyncMock(return_value=_mock_response(DISCOVERY_DOC))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        provider = await OIDCProvider.discover(
            "https://example.auth0.com",
            client_id="cid",
            client_secret="",
            scopes=["openid", "profile"],
        )

    assert isinstance(provider, OIDCProvider)
    assert provider.client_id == "cid"
    assert provider.client_secret == ""
    assert provider.authorization_endpoint == DISCOVERY_DOC["authorization_endpoint"]
    assert provider.token_endpoint == DISCOVERY_DOC["token_endpoint"]
    assert provider.user_endpoint == DISCOVERY_DOC["userinfo_endpoint"]
    assert provider.redirect_url in (None, "")
    assert provider.scopes == ["openid", "profile"]
    assert provider.issuer == DISCOVERY_DOC["issuer"]
    assert provider.jwks_uri == DISCOVERY_DOC["jwks_uri"]
    assert provider.end_session_endpoint == DISCOVERY_DOC["end_session_endpoint"]
    called_url = mock_get.await_args.args[0]
    assert called_url == "https://example.auth0.com/.well-known/openid-configuration"


@pytest.mark.asyncio
async def test_discover_strips_trailing_slash_on_issuer():
    # The discovery URL is built without a double slash, but the issuer
    # comparison itself is exact: doc issuer "https://example.auth0.com"
    # does not equal the requested "https://example.auth0.com/".
    mock_get = AsyncMock(return_value=_mock_response(DISCOVERY_DOC))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        with pytest.raises(ValueError, match="issuer"):
            await OIDCProvider.discover(
                "https://example.auth0.com/",
                client_id="cid",
            )

    assert (
        mock_get.await_args.args[0]
        == "https://example.auth0.com/.well-known/openid-configuration"
    )


@pytest.mark.asyncio
async def test_discover_issuer_mismatch_raises():
    bad = dict(DISCOVERY_DOC, issuer="https://evil.example.com")
    mock_get = AsyncMock(return_value=_mock_response(bad))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        with pytest.raises(ValueError, match="issuer"):
            await OIDCProvider.discover("https://example.auth0.com", client_id="cid")


@pytest.mark.asyncio
async def test_discover_missing_issuer_raises():
    bad = dict(DISCOVERY_DOC)
    del bad["issuer"]
    mock_get = AsyncMock(return_value=_mock_response(bad))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        with pytest.raises(ValueError, match="issuer"):
            await OIDCProvider.discover("https://example.auth0.com", client_id="cid")


@pytest.mark.asyncio
async def test_discover_defaults_user_id_fn_to_sub():
    mock_get = AsyncMock(return_value=_mock_response(DISCOVERY_DOC))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        provider = await OIDCProvider.discover(
            "https://example.auth0.com", client_id="cid"
        )

    assert provider.user_endpoint == DISCOVERY_DOC["userinfo_endpoint"]
    assert provider.user_id_fn is not None
    assert provider.user_id_fn({"sub": "user-123"}) == "user-123"


@pytest.mark.asyncio
async def test_discover_explicit_user_id_fn_preserved():
    mock_get = AsyncMock(return_value=_mock_response(DISCOVERY_DOC))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        provider = await OIDCProvider.discover(
            "https://example.auth0.com",
            client_id="cid",
            user_id_fn=lambda u: u["oid"],
        )

    assert provider.user_id_fn({"oid": "x"}) == "x"


@pytest.mark.asyncio
async def test_discover_missing_authorization_endpoint_raises():
    bad = dict(DISCOVERY_DOC)
    del bad["authorization_endpoint"]
    mock_get = AsyncMock(return_value=_mock_response(bad))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        with pytest.raises(ValueError, match="authorization_endpoint"):
            await OIDCProvider.discover("https://example.auth0.com", client_id="cid")


@pytest.mark.asyncio
async def test_discover_http_error_raises():
    mock_get = AsyncMock(return_value=_mock_response({}, status_code=404))
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = mock_get
        client_cls.return_value = client

        with pytest.raises(httpx.HTTPStatusError):
            await OIDCProvider.discover("https://example.auth0.com", client_id="cid")


@pytest.mark.asyncio
async def test_discover_uses_the_browser_fetch_in_pyodide(monkeypatch):
    """httpx isn't installed on Emscripten."""
    import json

    import flet.auth.oidc_provider as oidc

    fetched: list[str] = []

    async def fake_fetch(url, *, method, headers, body=None):
        fetched.append(url)
        return json.dumps(DISCOVERY_DOC)

    monkeypatch.setattr(oidc, "is_pyodide", lambda: True)
    monkeypatch.setattr(oidc, "_pyfetch_text", fake_fetch)
    with patch("httpx.AsyncClient", side_effect=AssertionError("httpx used")):
        provider = await OIDCProvider.discover(
            "https://example.auth0.com", client_id="cid", client_secret=""
        )
    assert fetched == ["https://example.auth0.com/.well-known/openid-configuration"]
    assert provider.token_endpoint == DISCOVERY_DOC["token_endpoint"]


@pytest.mark.asyncio
async def test_discover_issuer_with_only_a_trailing_slash_names_the_one_to_pass():
    """An issuer that differs only by a trailing slash names the issuer to pass."""
    doc = dict(DISCOVERY_DOC, issuer="https://example.auth0.com/")
    with patch("httpx.AsyncClient") as client_cls:
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = None
        client.get = AsyncMock(return_value=_mock_response(doc))
        client_cls.return_value = client

        with pytest.raises(
            ValueError, match=r"Pass issuer='https://example.auth0.com/'"
        ):
            await OIDCProvider.discover("https://example.auth0.com", client_id="cid")
