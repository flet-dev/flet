from collections.abc import Mapping
from typing import Any, Optional

__all__ = ["Authorization"]


class Authorization:
    """
    Abstract authorization contract used by Flet authentication workflows.

    Implementations provide OAuth-style authorization URL/state generation,
    token exchange, token hydration from persisted storage, and token retrieval.
    """

    async def dehydrate_token(self, saved_token: str) -> None:
        """
        Restore token state from previously persisted token data.

        Args:
            saved_token: Serialized token payload.
        """

        raise NotImplementedError()

    async def get_token(self) -> Any:
        """
        Return the current token, refreshing it when needed.

        Returns:
            Current authorization token object.
        """

        raise NotImplementedError()

    def get_authorization_data(
        self,
        extra_authorization_params: Optional[Mapping[str, str]] = None,
        *,
        redirect_url: Optional[str] = None,
        ensure_pkce: bool = False,
    ) -> tuple[str, str]:
        """
        Build authorization URL and state for starting auth flow.

        Implementations written against the older no-argument signature keep
        working: `Page.login` detects them and calls them without the new
        arguments (their authorization URL is then built exactly as before).

        Args:
            extra_authorization_params: Optional query params for this
                request only.
            redirect_url: Effective redirect URI for this request (e.g. from
                a `WebAuth` session), overriding the provider's.
            ensure_pkce: Generate a fresh S256 PKCE pair for this request.

        Returns:
            A tuple containing authorization URL and generated state value.
        """

        raise NotImplementedError()

    async def request_token(
        self, code: str, *, code_verifier: Optional[str] = None
    ) -> None:
        """
        Exchange authorization code for access/refresh token data.

        Implementations written against the older `request_token(code)`
        signature keep working: `Page.login` detects them and calls them
        without `code_verifier`.

        Args:
            code: Authorization code returned by provider redirect.
            code_verifier: PKCE verifier generated for this request, when
                `ensure_pkce` was used to build the authorization URL.
        """

        raise NotImplementedError()
