import os
from pathlib import Path

from flet_web.patch_index import (
    patch_font_manifest_json,
    patch_index_html,
    patch_manifest_json,
)


def _is_complete_web_dir(path: Path) -> bool:
    """True when ``path`` looks like a Flutter web build, not an empty stub."""
    if not (path / "index.html").is_file():
        return False
    return any(
        (path / name).is_file()
        for name in ("main.dart.js", "flutter_bootstrap.js", "flutter.js")
    )


def get_package_web_dir():
    """
    Returns directory containing bundled web runtime assets.

    Resolution order:
    1. ``FLET_WEB_PATH`` if set
    2. Package-local ``flet_web/web`` when it is a complete Flutter web build
       (published wheels)
    3. ``client/build/web`` in a Flet git checkout (editable ``flet-web`` often
       only has a stub ``web/``; maintainers run ``flutter build web`` once)
    4. Package-local ``web`` even if incomplete (callers surface a clear error)
    """

    env_path = os.environ.get("FLET_WEB_PATH")
    if env_path:
        return env_path

    package_web = Path(__file__).resolve().parent / "web"
    if _is_complete_web_dir(package_web):
        return str(package_web)

    for parent in Path(__file__).resolve().parents:
        client_web = parent / "client" / "build" / "web"
        if _is_complete_web_dir(client_web) and (parent / ".git").exists():
            return str(client_web)

    return str(package_web)


__all__ = [
    "get_package_web_dir",
    "patch_font_manifest_json",
    "patch_index_html",
    "patch_manifest_json",
]
