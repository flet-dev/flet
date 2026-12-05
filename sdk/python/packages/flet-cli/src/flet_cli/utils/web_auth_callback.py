"""Helpers for wiring the WebAuth callback scheme into Flutter mobile projects."""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

_SCHEME_SAFE = re.compile(r"[^a-z0-9+.-]+")
"""The characters an RFC 3986 scheme can't contain, once lowercased."""

_SCHEME_VALID = re.compile(r"^[a-z][a-z0-9+.-]*$")
"""An RFC 3986 scheme, lowercased: `ALPHA *( ALPHA / DIGIT / "+" / "-" / "." )`."""


class ResolvedWebAuthScheme(NamedTuple):
    """A WebAuth callback scheme and where it came from."""

    scheme: str | None
    """The scheme, or `None` when the build has none."""

    source: str
    """Where the scheme came from: a CLI option, a `pyproject.toml` key or the
    bundle id, for build messages."""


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
    """
    Validate a scheme the user configured.

    Raises:
        ValueError: If `raw` isn't a valid RFC 3986 scheme.
    """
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
    The default scheme, `sanitize(<bundle id>).auth`, which `callback_scheme =
    true` and `--web-auth-callback-scheme` without a value register.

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
    cli_scheme: str | bool | None,
    get_pyproject: Callable[..., str | bool | None],
    config_platform: str | None = None,
    bundle_id: str | None = None,
) -> ResolvedWebAuthScheme:
    """
    Resolve the WebAuth callback scheme a build registers, if any.

    Apps opt in. The first of these that is set wins:

    1. CLI: `--web-auth-callback-scheme [SCHEME]` (`cli_scheme` is the scheme,
       or `True` without one) or `--no-web-auth-callback-scheme` (`False`)
    2. `tool.flet.<platform>.web_auth.callback_scheme`
    3. `tool.flet.web_auth.callback_scheme`

    `True` registers the default scheme, `sanitize(<bundle id>).auth`, from the
    bundle id the build derived for applicationId. A string registers that
    scheme, and raises `ValueError` when it isn't a valid RFC 3986 scheme.
    `False` registers none, so a platform's `false` overrides a shared opt-in.

    With none of them set, the build registers no scheme: the Android app has
    no WebAuth redirect activity, and WebAuth on Android and iOS needs a
    `callback_scheme` passed in code.
    """
    if cli_scheme is False:
        return ResolvedWebAuthScheme(None, "CLI --no-web-auth-callback-scheme")
    if cli_scheme is True:
        return _default_scheme(bundle_id, "CLI --web-auth-callback-scheme")
    if cli_scheme:
        return _explicit_scheme(cli_scheme, "CLI --web-auth-callback-scheme")

    keys = ["tool.flet.web_auth.callback_scheme"]
    if config_platform:
        keys.insert(0, f"tool.flet.{config_platform}.web_auth.callback_scheme")
    for key in keys:
        value = get_pyproject(key)
        if value is False:
            return ResolvedWebAuthScheme(None, f"{key} = false")
        if value is True:
            return _default_scheme(bundle_id, f"{key} = true")
        if value:
            return _explicit_scheme(value, key)

    return ResolvedWebAuthScheme(None, "not configured")


def _default_scheme(bundle_id: str | None, origin: str) -> ResolvedWebAuthScheme:
    """The default scheme for `bundle_id`, with `origin` (the setting that asked
    for it) in its source."""
    resolved = callback_scheme_from_bundle_id(bundle_id)
    return resolved._replace(source=f"{origin}, {resolved.source}")


def resolve_web_auth_callback_scheme(
    *,
    cli_scheme: str | bool | None,
    get_pyproject: Callable[..., str | bool | None],
    config_platform: str | None = None,
    bundle_id: str | None = None,
) -> str | None:
    """The scheme :func:`resolve_web_auth_callback_scheme_info` resolves, without
    its source."""
    return resolve_web_auth_callback_scheme_info(
        cli_scheme=cli_scheme,
        get_pyproject=get_pyproject,
        config_platform=config_platform,
        bundle_id=bundle_id,
    ).scheme
