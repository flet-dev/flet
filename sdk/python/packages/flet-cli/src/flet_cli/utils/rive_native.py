"""
The Rive engine (`rive_native.js` and `rive_native.wasm`) served from the app's
own server.

`rive_native` loads its engine from cdn.jsdelivr.net unless the web client is
compiled with `RIVE_NATIVE_WASM_HOST`. Flet compiles web clients with
:data:`RIVE_NATIVE_WASM_HOST` and copies the engine next to them, so a `Rive`
control loads no file from another server (flet-dev/flet#7071).
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import shutil
import tarfile
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

from flet_cli.utils.template_cache import DOWNLOAD_TIMEOUT_SECONDS, get_cache_root

RIVE_NATIVE_WASM_HOST = "rive_native/"
"""
Where web clients load the Rive engine from, relative to the app's base URL.
"""

_NPM_METADATA_URL = "https://registry.npmjs.org/@rive-app/flutter-native-wasm/{version}"
_ENGINE_DIRS = ("wasm", "wasm_compatibility")

_WASM_VERSION_RE = re.compile(r"""const\s+wasmVersion\s*=\s*['"]([^'"]+)['"]""")


def rive_native_wasm_version(flutter_dir: Path) -> str | None:
    """
    Return the Rive engine version the resolved `rive_native` package expects.

    Args:
        flutter_dir: Flutter project directory, after `flutter pub get`.

    Returns:
        The version of `@rive-app/flutter-native-wasm`, or `None` if the
            project doesn't depend on `rive_native` or its packages aren't resolved.
    """
    config = Path(flutter_dir) / ".dart_tool" / "package_config.json"
    if not config.is_file():
        return None
    packages = json.loads(config.read_text(encoding="utf-8"))["packages"]

    for package in packages:
        if package.get("name") != "rive_native":
            continue

        root_uri = package["rootUri"]
        if root_uri.startswith("file:"):
            root = Path(url2pathname(urlparse(root_uri).path))
        else:
            root = config.parent / url2pathname(root_uri)
        source = (root / "lib" / "src" / "wasm_version.dart").read_text(
            encoding="utf-8"
        )
        match = _WASM_VERSION_RE.search(source)
        return match[1] if match else None

    return None


class RiveEngineError(RuntimeError):
    """The Rive engine could not be downloaded or verified."""


def _verify(data: bytes, integrity: str, url: str) -> None:
    algorithm, _, expected = integrity.partition("-")
    if algorithm != "sha512":
        raise RiveEngineError(f"{url} has no sha512 checksum: {integrity}")
    digest = base64.b64encode(hashlib.sha512(data).digest()).decode()
    if digest != expected:
        raise RiveEngineError(f"{url} does not match its checksum {integrity}")


def _fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
        return response.read()


def _get(url: str) -> bytes:
    try:
        return _fetch(url)
    except OSError as e:
        raise RiveEngineError(
            f"Could not download the Rive engine from {url}: {e}"
        ) from e


def ensure_rive_native(version: str, dest_dir: Path) -> None:
    """
    Copy both builds of the Rive engine into `dest_dir`.

    Args:
        version: Version of `@rive-app/flutter-native-wasm`, as returned by
            :func:`rive_native_wasm_version`.
        dest_dir: Directory to copy `wasm/` and `wasm_compatibility/` into.

    Raises:
        RiveEngineError: If the engine can't be downloaded or doesn't match the
            checksum npm publishes for it.
    """
    cache_dir = get_cache_root() / "rive_native" / version
    if not cache_dir.is_dir():
        _download(version, cache_dir)

    for name in _ENGINE_DIRS:
        target = Path(dest_dir) / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(cache_dir / name, target)


def _download(version: str, cache_dir: Path) -> None:
    metadata = json.loads(_get(_NPM_METADATA_URL.format(version=version)))
    tarball_url = metadata["dist"]["tarball"]
    tarball = _get(tarball_url)
    _verify(tarball, metadata["dist"]["integrity"], tarball_url)

    # Unpacked next to the cache entry, then renamed, so an interrupted
    # download never leaves a partial engine in the cache.
    cache_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache_dir.parent) as tmp:
        staging = Path(tmp) / version
        with tarfile.open(fileobj=io.BytesIO(tarball), mode="r:gz") as tf:
            for member in tf.getmembers():
                parts = Path(member.name).parts
                if (
                    not member.isfile()
                    or len(parts) != 3
                    or parts[0] != "package"
                    or parts[1] not in _ENGINE_DIRS
                ):
                    continue
                target = staging / parts[1] / parts[2]
                target.parent.mkdir(parents=True, exist_ok=True)
                extracted = tf.extractfile(member)
                assert extracted is not None
                target.write_bytes(extracted.read())
        try:
            staging.rename(cache_dir)
        except OSError:
            if not cache_dir.is_dir():
                raise
