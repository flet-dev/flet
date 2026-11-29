"""
Auth0 OAuth (PKCE, no client secret) via page.login + core WebAuth.

Create a Native application in Auth0. Register Allowed Callback URLs:
  Android/iOS: ``com.flet.webauth.auth://callback``
  Web: ``http://127.0.0.1:<port>/oauth_callback``
  Windows/Linux: ``http://127.0.0.1:<port>/callback``
    (use a fixed port via ``WEBAUTH_LOOPBACK_PORT`` if the IdP requires it)

Copy ``.env.example`` → ``.env`` with AUTH0_DOMAIN / AUTH0_CLIENT_ID.

From the repo:

  cd sdk/python
  uv run flet run --web examples/apps/webauth
  uv run flet run examples/apps/webauth          # Windows/Linux loopback
  cd examples/apps/webauth && uv run flet build apk -v --yes
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import flet as ft
from dotenv import load_dotenv
from flet.auth.providers import Auth0OAuthProvider
from flet.auth.user import User

load_dotenv(Path(__file__).resolve().parent / ".env")

CALLBACK_SCHEME = os.environ.get("WEBAUTH_CALLBACK_SCHEME", "com.flet.webauth.auth")
_LOOPBACK_PORT_RAW = os.environ.get("WEBAUTH_LOOPBACK_PORT", "").strip()
LOOPBACK_PORT = int(_LOOPBACK_PORT_RAW) if _LOOPBACK_PORT_RAW else None


def build_provider() -> Auth0OAuthProvider:
    domain = os.environ.get("AUTH0_DOMAIN", "").strip().removeprefix("https://").rstrip("/")
    client_id = os.environ.get("AUTH0_CLIENT_ID", "").strip()
    if not domain or not client_id:
        raise RuntimeError(
            "Set AUTH0_DOMAIN and AUTH0_CLIENT_ID in .env "
            "(Auth0 Native app; no client secret)."
        )
    audience = os.environ.get("AUTH0_AUDIENCE", "").strip() or None
    return Auth0OAuthProvider(
        domain=domain,
        client_id=client_id,
        client_secret="",  # public native client + PKCE
        redirect_url=f"{CALLBACK_SCHEME}://callback",
        audience=audience,
    )


def _initials(user: User) -> str:
    name = (user.get("name") or user.get("nickname") or user.get("email") or "?").strip()
    parts = [p for p in name.replace(".", " ").split() if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return name[:2].upper()


def build_profile_card(user: User) -> ft.Card:
    """Render Auth0 userinfo as a compact profile card (not raw JSON)."""
    name = user.get("name") or user.get("nickname") or "Signed in"
    email = user.get("email") or ""
    picture = user.get("picture")
    verified = user.get("email_verified")
    provider = (user.get("sub") or "").split("|", 1)[0] or "oauth"

    avatar = ft.CircleAvatar(
        radius=36,
        foreground_image_src=picture,
        content=ft.Text(_initials(user), size=20, weight=ft.FontWeight.BOLD),
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        color=ft.Colors.ON_PRIMARY_CONTAINER,
    )

    email_row = ft.Row(
        spacing=6,
        tight=True,
        controls=[
            ft.Text(email, size=13, color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )
    if verified is True:
        email_row.controls.append(
            ft.Icon(ft.Icons.VERIFIED, size=16, color=ft.Colors.PRIMARY)
        )

    return ft.Card(
        width=360,
        content=ft.Container(
            padding=20,
            content=ft.Column(
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
                controls=[
                    avatar,
                    ft.Text(name, size=18, weight=ft.FontWeight.BOLD),
                    email_row,
                    ft.Text(
                        f"via {provider}",
                        size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
        ),
    )


async def main(page: ft.Page) -> None:
    page.title = "WebAuth"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    status = ft.Text("Sign in with Auth0", size=16)
    error = ft.Text("", color=ft.Colors.RED)
    profile_slot = ft.Column(tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    is_mobile = page.platform in {
        ft.PagePlatform.ANDROID,
        ft.PagePlatform.IOS,
        "android",
        "ios",
    }
    if page.web and page.url:
        parsed = urlparse(page.url)
        scheme = {"ws": "http", "wss": "https"}.get(parsed.scheme, parsed.scheme)
        redirect_hint = urlunparse(
            (scheme, parsed.netloc, "/oauth_callback", "", "", "")
        )
    elif is_mobile:
        redirect_hint = f"{CALLBACK_SCHEME}://callback"
    else:
        port = LOOPBACK_PORT if LOOPBACK_PORT else "<ephemeral-port>"
        redirect_hint = f"http://127.0.0.1:{port}/callback"

    async def on_login(e: ft.LoginEvent) -> None:
        if e.error:
            error.value = f"{e.error}: {e.error_description or ''}".strip(": ")
            page.update()
            return
        user = page.auth.user if page.auth else None
        error.value = ""
        login_btn.visible = False
        logout_btn.visible = True
        status.visible = False
        profile_slot.controls.clear()
        if isinstance(user, User):
            profile_slot.controls.append(build_profile_card(user))
        else:
            status.visible = True
            status.value = "Signed in"
        page.update()

    async def login_click(_e: ft.ControlEvent) -> None:
        error.value = ""
        page.update()
        try:
            provider = build_provider()
        except Exception as ex:
            error.value = str(ex)
            page.update()
            return
        login_kwargs: dict = {"fetch_user": True}
        if is_mobile:
            login_kwargs["callback_scheme"] = CALLBACK_SCHEME
        elif not page.web and LOOPBACK_PORT is not None:
            login_kwargs["loopback_port"] = LOOPBACK_PORT
        await page.login(provider, **login_kwargs)

    def logout_click(_e: ft.ControlEvent) -> None:
        page.logout()
        status.value = "Sign in with Auth0"
        status.visible = True
        profile_slot.controls.clear()
        login_btn.visible = True
        logout_btn.visible = False
        page.update()

    page.on_login = on_login
    login_btn = ft.FilledButton(content="Sign in with Auth0", on_click=login_click)
    logout_btn = ft.OutlinedButton(
        content="Sign out", on_click=logout_click, visible=False
    )
    page.add(
        ft.Text("WebAuth (Auth0 native)", size=20, weight=ft.FontWeight.BOLD),
        status,
        profile_slot,
        login_btn,
        logout_btn,
        error,
        ft.Text(
            f"Register in Auth0: {redirect_hint}",
            size=11,
            color=ft.Colors.ON_SURFACE_VARIANT,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
