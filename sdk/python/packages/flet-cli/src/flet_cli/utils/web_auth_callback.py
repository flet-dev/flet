"""Helpers for wiring the WebAuth callback scheme into Flutter mobile projects."""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

# RFC 3986 scheme: ALPHA *( ALPHA / DIGIT / "+" / "-" / "." )
_SCHEME_SAFE = re.compile(r"[^a-z0-9+.-]+")
_SCHEME_VALID = re.compile(r"^[a-z][a-z0-9+.-]*$")


class ResolvedWebAuthScheme(NamedTuple):
    scheme: str | None
    source: str


def sanitize_callback_scheme(name: str) -> str | None:
    """Turn a product/project/bundle id into a valid URL scheme fragment."""
    raw = str(name).strip().lower().replace("_", "-").replace(" ", "-")
    cleaned = _SCHEME_SAFE.sub("", raw).strip(".-+")
    if not cleaned or not cleaned[0].isalpha():
        return None
    return cleaned


def validate_callback_scheme(scheme: str | None) -> str | None:
    """
    Normalize an explicitly configured callback scheme, or return `None`.

    Explicit schemes are validated, never rewritten: a scheme that is not a
    valid RFC 3986 scheme (e.g. it contains an underscore or starts with a
    digit) is a configuration error, because silently changing it would
    produce a redirect URI the author never registered with their provider.
    """
    if not scheme:
        return None
    normalized = str(scheme).strip().lower()
    if not _SCHEME_VALID.match(normalized):
        return None
    return normalized


def _explicit_scheme(raw: str | None, source: str) -> ResolvedWebAuthScheme:
    scheme = validate_callback_scheme(raw)
    if scheme is None:
        raise ValueError(
            f"Invalid WebAuth callback scheme {raw!r} (from {source}). "
            "A scheme must start with a letter and contain only letters, "
            "digits, '+', '-' and '.' (RFC 3986) — note that underscores "
            "are not allowed. Fix the configured value; it is used as the "
            "OAuth redirect scheme and must match the value registered "
            "with your provider."
        )
    return ResolvedWebAuthScheme(scheme, source)


def callback_scheme_from_bundle_id(
    bundle_id: str | None,
) -> ResolvedWebAuthScheme:
    """
    Default scheme: ``sanitize(<bundle id>).auth``.

    The bundle id passed here is the one already derived for the template's
    applicationId (CLI `--bundle-id`/`--org`, platform settings, org +
    project slug) — this function is the *only* place it is turned into a
    scheme, so the scheme can never diverge from the applicationId.

    An empty bundle id means no default; a non-empty bundle id that cannot
    be sanitized into a scheme raises `ValueError` so the build fails
    loudly instead of silently shipping without a registered scheme.
    """
    if not bundle_id:
        return ResolvedWebAuthScheme(None, "no bundle id")
    base = sanitize_callback_scheme(str(bundle_id))
    if not base:
        raise ValueError(
            f"Could not derive a WebAuth callback scheme from bundle id "
            f"({bundle_id!r}): it cannot be sanitized into a scheme. Set "
            f"tool.flet.web_auth.callback_scheme explicitly."
        )
    return ResolvedWebAuthScheme(f"{base}.auth", f"bundle id ({bundle_id!r})")


def resolve_web_auth_callback_scheme_info(
    *,
    cli_scheme: str | None,
    get_pyproject: Callable[..., str | None],
    config_platform: str | None = None,
    bundle_id: str | None = None,
) -> ResolvedWebAuthScheme:
    """
    Resolve WebAuth callback scheme.

    Precedence:
    1. CLI ``--web-auth-callback-scheme``
    2. ``tool.flet.<platform>.web_auth.callback_scheme``
    3. ``tool.flet.web_auth.callback_scheme``
    4. Default ``sanitize(<derived bundle id>).auth``

    Explicit values (1–3) are validated and raise `ValueError` when they are
    not valid RFC 3986 schemes; the default (4) is sanitized from the bundle
    id the build derived for applicationId.
    """
    if cli_scheme:
        return _explicit_scheme(cli_scheme, "CLI --web-auth-callback-scheme")

    if config_platform:
        key = f"tool.flet.{config_platform}.web_auth.callback_scheme"
        value = get_pyproject(key)
        if value:
            return _explicit_scheme(value, key)

    key = "tool.flet.web_auth.callback_scheme"
    value = get_pyproject(key)
    if value:
        return _explicit_scheme(value, key)

    return callback_scheme_from_bundle_id(bundle_id)


def resolve_web_auth_callback_scheme(
    *,
    cli_scheme: str | None,
    get_pyproject: Callable[..., str | None],
    config_platform: str | None = None,
    bundle_id: str | None = None,
) -> str | None:
    return resolve_web_auth_callback_scheme_info(
        cli_scheme=cli_scheme,
        get_pyproject=get_pyproject,
        config_platform=config_platform,
        bundle_id=bundle_id,
    ).scheme
