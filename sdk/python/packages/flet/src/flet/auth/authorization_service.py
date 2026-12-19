import base64
import contextlib
import hashlib
import inspect
import json
import secrets
import time
from collections.abc import Mapping
from typing import Any, Optional
from urllib.parse import parse_qsl, urlencode

from flet.auth.authorization import Authorization
from flet.auth.oauth_provider import OAuthProvider
from flet.auth.oauth_token import OAuthToken
from flet.auth.user import User
from flet.utils.platform_utils import is_pyodide
from flet.version import flet_version

__all__ = ["AuthorizationService"]


def _generate_pkce_pair() -> tuple[str, str]:
    """Return `(code_verifier, S256 code_challenge)` for one auth request."""
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


async def _pyfetch_text(
    url: str,
    *,
    method: str,
    headers: dict[str, str],
    body: Optional[str] = None,
) -> str:
    """Fetch `url` in the browser (Pyodide) and return the response text.

    `httpx` cannot run on Emscripten (no sockets), so Pyodide apps go
    through the browser's `fetch` via `pyodide.http.pyfetch` instead.
    Non-2xx responses raise `RuntimeError` naming the status, mirroring
    `httpx`'s `raise_for_status()` on the non-Pyodide path.
    """
    from pyodide.http import pyfetch

    kwargs: dict[str, Any] = {"method": method, "headers": headers}
    if body is not None:
        kwargs["body"] = body
    response = await pyfetch(url, **kwargs)
    read_text = getattr(response, "string", None) or response.text
    text = read_text()
    if inspect.isawaitable(text):
        text = await text
    if response.status >= 400:
        raise RuntimeError(f"HTTP {response.status} requesting {url}: {text}")
    return text


def _parse_token_payload(text: str) -> dict[str, Any]:
    """Parse a token response, JSON or form-encoded (stdlib `oauthlib` stand-in)."""
    try:
        payload = json.loads(text)
    except ValueError:
        payload = dict(parse_qsl(text))
    if not isinstance(payload, dict):
        raise ValueError(f"Invalid token response: {text}")
    if payload.get("error"):
        description = payload.get("error_description") or payload["error"]
        raise ValueError(f"Token request failed: {description}")
    if "access_token" not in payload:
        raise ValueError(f"Token response has no access_token: {text}")
    if payload.get("expires_at") is None and payload.get("expires_in") is not None:
        with contextlib.suppress(TypeError, ValueError):
            payload["expires_at"] = time.time() + float(payload["expires_in"])
    if isinstance(payload.get("scope"), str):
        payload["scope"] = payload["scope"].split()
    return payload


class AuthorizationService(Authorization):
    """
    OAuth authorization implementation used by :meth:`flet.Page.login`.

    The service coordinates authorization URL generation, token exchange,
    token refresh, and optional user/group resolution using the configured
    :class:`~flet.auth.OAuthProvider`.

    Args:
        provider: Configured :class:`~flet.auth.OAuthProvider`
            describing OAuth endpoints, credentials, and optional user/group APIs.
        fetch_user: Whether to request provider user profile information.
        fetch_groups: Whether to request user groups/roles.
        scope: Initial OAuth scopes. The service augments this list
            with provider defaults (`provider.scopes`) and, when enabled,
            provider user/group scopes.
    """

    def __init__(
        self,
        provider: OAuthProvider,
        fetch_user: bool,
        fetch_groups: bool,
        scope: Optional[list[str]] = None,
    ) -> None:
        self.fetch_user = fetch_user
        self.fetch_groups = fetch_groups
        self.scope = scope if scope is not None else []
        self.provider = provider
        self.__token: Optional[OAuthToken] = None
        self.user: Optional[User] = None
        self.state: Optional[str] = None
        self.__request_code_verifier: Optional[str] = None
        self.__request_redirect_url: Optional[str] = None

        # fix scopes
        self.scope.extend(self.provider.scopes)
        if self.fetch_user:
            for s in self.provider.user_scopes:
                if s not in self.scope:
                    self.scope.append(s)
        if self.fetch_groups:
            for s in self.provider.group_scopes:
                if s not in self.scope:
                    self.scope.append(s)

    async def dehydrate_token(self, saved_token: str):
        """
        Restore and validate previously persisted token state.

        The token is deserialized, refreshed when expired, and optionally used
        to load user and group metadata.

        Args:
            saved_token: JSON-serialized token data produced by
                :meth:`flet.auth.oauth_token.OAuthToken.to_json`.
        """

        self.__token = OAuthToken.from_json(saved_token)
        await self.__refresh_token()
        await self.__fetch_user_and_groups()

    async def get_token(self) -> Optional[OAuthToken]:
        """
        Return current token after applying refresh logic when required.

        Returns:
            Current :class:`~flet.auth.OAuthToken`, or `None`
                if no token is available yet.
        """

        await self.__refresh_token()
        return self.__token

    def get_authorization_data(
        self,
        extra_authorization_params: Optional[Mapping[str, str]] = None,
        *,
        redirect_url: Optional[str] = None,
        ensure_pkce: bool = False,
    ) -> tuple[str, str]:
        """
        Generate authorization URL and CSRF state for OAuth redirect flow.

        Args:
            extra_authorization_params: Optional query params for this request
                only (does not mutate the shared provider). They only fill
                gaps: a key already present in `provider.authorization_params`
                keeps the provider's value.
            redirect_url: Effective redirect URI for this request (e.g. from
                a :class:`~flet.WebAuth` session). When set, overrides
                `provider.redirect_url` for authorize and later token exchange.
            ensure_pkce: When `True`, always generate a fresh S256 PKCE
                pair for this request (even when the provider supplies its
                own challenge/verifier). Does not mutate the shared provider.

        Returns:
            A tuple of `(authorization_url, state)`.
        """
        self.state = secrets.token_urlsafe(16)
        effective_redirect = redirect_url or self.provider.redirect_url
        if not effective_redirect:
            raise ValueError(
                "redirect_url is required: pass it to get_authorization_data() "
                "(e.g. from WebAuth session.redirect_url) or set "
                "OAuthProvider.redirect_url."
            )
        self.__request_redirect_url = effective_redirect

        self.__request_code_verifier = None
        if ensure_pkce:
            # Fresh pair for this request; do not mutate shared provider fields.
            verifier, challenge = _generate_pkce_pair()
            self.__request_code_verifier = verifier
            code_challenge = challenge
            code_challenge_method = "S256"
        else:
            code_challenge = self.provider.code_challenge
            code_challenge_method = self.provider.code_challenge_method
            if self.provider.code_verifier:
                self.__request_code_verifier = self.provider.code_verifier

        params = dict(self.provider.authorization_params or {})
        if extra_authorization_params:
            # Caller-supplied extras fill gaps only; explicit provider params win.
            for key, value in extra_authorization_params.items():
                params.setdefault(key, value)
        if is_pyodide():
            # oauthlib is excluded on Emscripten: build the same URL with
            # stdlib. Extra/provider params fill in after the core fields.
            query: dict[str, Any] = {
                "response_type": "code",
                "client_id": self.provider.client_id,
                "redirect_uri": effective_redirect,
            }
            if self.scope:
                query["scope"] = " ".join(self.scope)
            query["state"] = self.state
            if code_challenge:
                query["code_challenge"] = code_challenge
                if code_challenge_method:
                    query["code_challenge_method"] = code_challenge_method
            for key, value in params.items():
                query.setdefault(key, value)
            separator = "&" if "?" in self.provider.authorization_endpoint else "?"
            return (
                f"{self.provider.authorization_endpoint}{separator}{urlencode(query)}"
            ), self.state

        from oauthlib.oauth2 import WebApplicationClient

        client = WebApplicationClient(self.provider.client_id)
        authorization_url = client.prepare_request_uri(
            self.provider.authorization_endpoint,
            effective_redirect,
            scope=self.scope,
            state=self.state,
            code_challenge=code_challenge,
            code_challenge_method=code_challenge_method,
            **params,
        )
        return authorization_url, self.state

    async def request_token(self, code: str, *, code_verifier: Optional[str] = None):
        """
        Exchange authorization code for access token and optional profile data.

        Args:
            code: Provider-issued authorization code returned to redirect URL.
            code_verifier: Optional PKCE verifier for this exchange. When set,
                used instead of the verifier from the last
                :meth:`get_authorization_data` / `provider.code_verifier` so a
                shared provider is not mutated across concurrent logins.

        Raises:
            httpx.HTTPStatusError: If token endpoint returns a non-success status.
        """

        verifier = (
            code_verifier
            if code_verifier is not None
            else self.__request_code_verifier or self.provider.code_verifier
        )
        redirect_uri = self.__request_redirect_url or self.provider.redirect_url
        headers = self.__get_default_headers()
        headers["content-type"] = "application/x-www-form-urlencoded"

        if is_pyodide():
            # httpx/oauthlib are excluded on Emscripten: POST the same
            # form body through the browser and parse JSON with stdlib.
            form: dict[str, str] = {
                "grant_type": "authorization_code",
                "code": code,
                "client_id": self.provider.client_id,
            }
            if redirect_uri:
                form["redirect_uri"] = redirect_uri
            if verifier:
                form["code_verifier"] = verifier
            if self.provider.client_secret:
                form["client_secret"] = self.provider.client_secret
            text = await _pyfetch_text(
                self.provider.token_endpoint,
                method="POST",
                headers=headers,
                body=urlencode(form),
            )
            self.__token = self.__convert_token(_parse_token_payload(text))
            await self.__fetch_user_and_groups()
            return

        import httpx
        from oauthlib.oauth2 import WebApplicationClient

        client = WebApplicationClient(self.provider.client_id)
        data = client.prepare_request_body(
            code=code,
            redirect_uri=redirect_uri,
            client_secret=self.provider.client_secret,
            include_client_id=True,
            code_verifier=verifier,
        )

        async with httpx.AsyncClient(follow_redirects=True) as client:
            resp = await client.post(
                self.provider.token_endpoint, content=data, headers=headers
            )
            resp.raise_for_status()
            client = WebApplicationClient(self.provider.client_id)
            t = client.parse_request_body_response(resp.text)
            self.__token = self.__convert_token(t)
            await self.__fetch_user_and_groups()

    async def __fetch_user_and_groups(self):
        """
        Populate user and groups according to service/provider configuration.

        Uses provider override hooks first, then optionally falls back to
        generic `user_endpoint` + `user_id_fn` retrieval.

        Raises:
            ValueError: If `user_endpoint` is configured without `user_id_fn`.
        """

        assert self.__token is not None
        if self.fetch_user:
            self.user = await self.provider._fetch_user(self.__token.access_token)
            if self.user is None and self.provider.user_endpoint is not None:
                if self.provider.user_id_fn is None:
                    raise ValueError(
                        "user_id_fn must be specified too if user_endpoint is not None"
                    )
                self.user = await self.__get_user()
            if self.fetch_groups and self.user is not None:
                self.user.groups = await self.provider._fetch_groups(
                    self.__token.access_token
                )

    def __convert_token(self, t: Mapping[str, Any]) -> OAuthToken:
        """
        Convert oauthlib token mapping to :class:`~flet.auth.OAuthToken`.

        Args:
            t: Token dictionary returned by oauthlib client parsing.

        Returns:
            Normalized token object used by Flet auth APIs.
        """

        return OAuthToken(
            access_token=t["access_token"],
            scope=t.get("scope"),
            token_type=t.get("token_type"),
            expires_in=t.get("expires_in"),
            expires_at=t.get("expires_at"),
            refresh_token=t.get("refresh_token"),
        )

    async def __refresh_token(self):
        """
        Refresh the access token when it is expired and a refresh token is available.

        The method is a no-op when token is missing, non-expiring, not expired,
        or does not include a refresh token.

        Raises:
            httpx.HTTPStatusError: If the refresh request fails.
        """

        if (
            self.__token is None
            or self.__token.expires_at is None
            or self.__token.refresh_token is None
            or time.time() < self.__token.expires_at
        ):
            return None

        assert self.__token is not None
        headers = self.__get_default_headers()
        headers["content-type"] = "application/x-www-form-urlencoded"

        if is_pyodide():
            form: dict[str, str] = {
                "grant_type": "refresh_token",
                "refresh_token": self.__token.refresh_token,
                "client_id": self.provider.client_id,
            }
            if self.provider.redirect_url:
                form["redirect_uri"] = self.provider.redirect_url
            if self.provider.client_secret:
                form["client_secret"] = self.provider.client_secret
            text = await _pyfetch_text(
                self.provider.token_endpoint,
                method="POST",
                headers=headers,
                body=urlencode(form),
            )
            t = _parse_token_payload(text)
            if t.get("refresh_token") is None:
                t["refresh_token"] = self.__token.refresh_token
            self.__token = self.__convert_token(t)
            return None

        import httpx
        from oauthlib.oauth2 import WebApplicationClient

        client = WebApplicationClient(self.provider.client_id)
        data = client.prepare_refresh_body(
            client_id=self.provider.client_id,
            client_secret=self.provider.client_secret,
            refresh_token=self.__token.refresh_token,
            redirect_uri=self.provider.redirect_url,
        )
        async with httpx.AsyncClient(follow_redirects=True) as client:
            refresh_resp = await client.post(
                self.provider.token_endpoint, content=data, headers=headers
            )
            refresh_resp.raise_for_status()
            assert self.__token is not None

            client = WebApplicationClient(self.provider.client_id)
            t = client.parse_request_body_response(refresh_resp.text)

            if t.get("refresh_token") is None:
                t["refresh_token"] = self.__token.refresh_token

            self.__token = self.__convert_token(t)

    async def __get_user(self) -> User:
        """
        Fetch user profile from provider `user_endpoint`.

        Returns:
            A :class:`~flet.auth.User` built from response payload and
                `provider.user_id_fn`.

        Raises:
            httpx.HTTPStatusError: If user endpoint request fails.
        """

        assert self.__token is not None
        assert self.provider.user_endpoint is not None

        headers = self.__get_default_headers()
        headers["Authorization"] = f"Bearer {self.__token.access_token}"

        if is_pyodide():
            text = await _pyfetch_text(
                self.provider.user_endpoint, method="GET", headers=headers
            )
            assert self.provider.user_id_fn is not None
            uj = json.loads(text)
            return User(uj, str(self.provider.user_id_fn(uj)))

        import httpx

        async with httpx.AsyncClient(follow_redirects=True) as client:
            user_resp = await client.get(self.provider.user_endpoint, headers=headers)
            user_resp.raise_for_status()
            assert self.provider.user_id_fn is not None
            uj = user_resp.json()
            return User(uj, str(self.provider.user_id_fn(uj)))

    def __get_default_headers(self) -> dict[str, str]:
        """
        Build default HTTP headers for OAuth-related requests.

        Returns:
            Base headers dictionary containing Flet user agent.
        """

        return {
            "User-Agent": f"Flet/{flet_version}",
        }
