import os
import shutil
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

DOWNLOAD_TIMEOUT_SECONDS = 30
"""
Seconds the build template download may wait on the network at a time.

It applies to each socket operation, not to the whole transfer, so a slow
download that keeps receiving data still completes, and a stalled one fails.
"""

REPLACE_ATTEMPTS = 50
"""
Times a finished download tries to replace the cache entry, 0.1 s apart.

Windows refuses to replace a file while another process replaces or reads it.
"""


def get_cache_root() -> Path:
    """Resolve the Flet on-disk cache root.

    Uses `$FLET_CACHE_DIR` if set, otherwise `~/.flet/cache`. The resolved
    path is exported back into the process environment so child processes
    (notably the Gradle build of `serious_python_android`) share the same
    cache root by default.
    """
    root = os.environ.get("FLET_CACHE_DIR")
    cache_root = Path(root).expanduser() if root else Path.home() / ".flet" / "cache"
    os.environ["FLET_CACHE_DIR"] = str(cache_root)
    return cache_root


CACHEDIR_TAG = "CACHEDIR.TAG"
"""Marks a directory as a cache, as the Cache Directory Tagging Specification
(https://bford.info/cachedir/) defines, so backup tools that follow it, such as
`tar --exclude-caches`, `borg` and `restic`, skip it."""

_CACHEDIR_TAG_CONTENTS = (
    "Signature: 8a477f597d28d172789f06886806bc55\n"
    "# This file is a cache directory tag created by Flet.\n"
    "# For information about cache directory tags, see:\n"
    "#\thttps://bford.info/cachedir/\n"
)


def is_link(path: Path) -> bool:
    """
    Return whether `path` is a symbolic link, or a junction on Windows, or is
    reached through one below the home directory.

    For a path in the home directory, such as `~/.flet/cache`, every directory
    between the home directory and `path` is checked, so a linked `~/.flet`
    counts too. The home directory itself may be a link.

    Args:
        path: Path to check.
    """
    if os.path.islink(path):
        return True
    absolute = Path(os.path.abspath(path))
    home = Path(os.path.abspath(Path.home()))
    try:
        unlinked = os.path.join(os.path.realpath(home), absolute.relative_to(home))
    except ValueError:
        unlinked = os.path.join(os.path.realpath(absolute.parent), absolute.name)
    real = os.path.realpath(path)
    return os.path.normcase(real) != os.path.normcase(os.path.normpath(unlinked))


def ensure_cache_root() -> Path:
    """
    Return the Flet cache root, created if it doesn't exist.

    The cache root gets a `CACHEDIR.TAG`. The default `~/.flet/cache` always
    gets one, unless it, or `~/.flet`, is a link to another directory. A custom
    `FLET_CACHE_DIR` gets one only when Flet creates it, since a directory that
    already exists may hold files that need a backup.

    Returns:
        The cache root, as `get_cache_root()` resolves it.
    """
    cache_root = get_cache_root()
    created = not cache_root.exists()
    cache_root.mkdir(parents=True, exist_ok=True)
    default = cache_root == Path.home() / ".flet" / "cache"
    tag = not is_link(cache_root) if default else created
    if tag:
        try:
            # "x" never overwrites a tag, nor writes through a symlink.
            with open(cache_root / CACHEDIR_TAG, "x", encoding="utf-8") as f:
                f.write(_CACHEDIR_TAG_CONTENTS)
        except OSError:
            pass
    return cache_root


def get_cached_template_zip(url: str, version: str) -> Path:
    """Return a local path to `flet-build-template.zip` for `version`.

    A versioned release URL is immutable, so this is "use if present, else
    download once" — but the bytes are checked to be a zip. A proxy answering
    200 with an HTML sign-in page would otherwise be cached under this name and
    served to every later build until the cache is deleted by hand.

    Each download goes to its own temporary file next to the cache entry and
    replaces the entry once it's complete, so builds running at the same time
    don't interfere with each other's download. When the entry can't be
    replaced because another build is using it, that build's archive is kept
    and the download is discarded.

    Raises:
        ValueError: The downloaded payload is not a zip archive.
    """
    cache_path = (
        ensure_cache_root()
        / "build-template"
        / f"v{version}"
        / "flet-build-template.zip"
    )

    if cache_path.exists() and zipfile.is_zipfile(cache_path):
        return cache_path

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f"{cache_path.name}.", suffix=".tmp", dir=cache_path.parent
    )
    tmp_path = Path(tmp_name)

    try:
        with (
            os.fdopen(fd, "wb") as out,
            urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as resp,
        ):
            shutil.copyfileobj(resp, out)
            out.flush()
            os.fsync(out.fileno())
        if not zipfile.is_zipfile(tmp_path):
            raise ValueError(
                f"Downloaded build template from {url} is not a zip archive. "
                "A proxy or network portal may have replaced the response; "
                "check your connection and try again."
            )
        for _ in range(REPLACE_ATTEMPTS - 1):
            try:
                os.replace(tmp_path, cache_path)
                break
            except PermissionError:
                if zipfile.is_zipfile(cache_path):
                    tmp_path.unlink()
                    break
                time.sleep(0.1)
        else:
            os.replace(tmp_path, cache_path)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return cache_path
