from typing import Optional

from flet.auth.group import Group
from flet.auth.oauth_provider import OAuthProvider
from flet.auth.user import User
from flet.version import flet_version

__all__ = ["GitHubOAuthProvider"]

GITHUB_API_BASE_URL = "https://api.github.com"


class GitHubOAuthProvider(OAuthProvider):
    """
    OAuth provider preset for GitHub.

    Uses GitHub OAuth endpoints and fetches user profile/groups via GitHub REST
    APIs (`/user`, `/user/emails`, `/user/teams`).
    """

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_url: Optional[str] = None,
    ) -> None:
        super().__init__(
            client_id=client_id,
            client_secret=client_secret,
            authorization_endpoint="https://github.com/login/oauth/authorize",
            token_endpoint="https://github.com/login/oauth/access_token",
            redirect_url=redirect_url,
            user_scopes=["read:user", "user:email"],
            group_scopes=["read:org"],
        )

    async def _fetch_groups(self, access_token: str) -> list[Group]:
        """
        Retrieves GitHub teams for the authenticated user.

        Args:
            access_token: OAuth access token.

        Returns:
            A list of :class:`~flet.auth.Group` mapped from `/user/teams`.
        """

        import httpx

        async with httpx.AsyncClient(
            base_url=GITHUB_API_BASE_URL, follow_redirects=True
        ) as client:

            teams_resp = await client.get(
                "/user/teams", headers=self.__get_client_headers(access_token)
            )
            teams_resp.raise_for_status()
            groups = []

            for t in teams_resp.json():
                groups.append(
                    Group(
                        t,
                        name=t["name"],
                    )
                )
            return groups

    async def _fetch_user(self, access_token: str) -> Optional[User]:
        """
        Retrieves the GitHub user profile and primary email.

        Args:
            access_token: OAuth access token.

        Returns:
            A :class:`~flet.auth.User` built from `/user`; its `email` is populated
                from the primary address in `/user/emails` when available.
        """

        import httpx

        async with httpx.AsyncClient(
            base_url=GITHUB_API_BASE_URL, follow_redirects=True
        ) as client:

            user_resp = await client.get(
                "/user", headers=self.__get_client_headers(access_token)
            )
            user_resp.raise_for_status()
            uj = user_resp.json()

            emails_resp = await client.get(
                "/user/emails", headers=self.__get_client_headers(access_token)
            )
            emails_resp.raise_for_status()
            ej = emails_resp.json()

            for e in ej:
                if e["primary"]:
                    uj["email"] = e["email"]
                    break
            return User(uj, id=str(uj["id"]))

    def __get_client_headers(self, access_token: str) -> dict[str, str]:
        """
        Builds common GitHub API request headers.

        Args:
            access_token: OAuth access token.

        Returns:
            Headers with `Authorization` bearer token and Flet `User-Agent`.
        """
        return {
            "Authorization": f"Bearer {access_token}",
            "User-Agent": f"Flet/{flet_version}",
        }
