"""
Auth0 OAuth via page.login + core WebAuth (native/public client + PKCE).

Create a Native application in Auth0 and register its callback URLs:
  Android/iOS: the scheme from `flet build`, here
    `dev.flet.auth0-mobile.auth://oauth_callback` (see pyproject.toml)
  Web: `<app origin>/web_auth_callback.html`
  Windows/Linux/macOS: `http://127.0.0.1:8550/oauth_callback` (Auth0 needs
    the exact port, so the app pins it with `loopback_port`)
Leave client_secret empty — do not embed a secret in a packaged Flet app.

Requires:
  - AUTH0_DOMAIN / AUTH0_CLIENT_ID env vars (e.g. via python-dotenv + .env)
"""

import os

import flet as ft
from flet.auth.providers import Auth0OAuthProvider

AUTH0_DOMAIN = (
    os.getenv("AUTH0_DOMAIN", "").strip().removeprefix("https://").rstrip("/")
)
AUTH0_CLIENT_ID = os.getenv("AUTH0_CLIENT_ID", "").strip()
assert AUTH0_DOMAIN and AUTH0_CLIENT_ID, "set AUTH0_DOMAIN and AUTH0_CLIENT_ID"


def main(page: ft.Page):
    provider = Auth0OAuthProvider(
        domain=AUTH0_DOMAIN,
        client_id=AUTH0_CLIENT_ID,
        client_secret="",  # public native client
        # No redirect_url: WebAuth supplies it on every platform. Setting one
        # would select the server-callback path on served web apps.
        audience=os.getenv("AUTH0_AUDIENCE") or None,
    )

    status = ft.Text()

    async def on_login(e: ft.LoginEvent):
        if e.error:
            status.value = f"Login error: {e.error}"
        else:
            status.value = f"Logged in as {page.auth.user}"

    page.on_login = on_login

    async def login_click(e):
        # The callback scheme is the one `flet build` registered; the port
        # applies to desktop only.
        await page.login(provider, loopback_port=8550)

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Button("Sign in with Auth0", on_click=login_click),
                    status,
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
