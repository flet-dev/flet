import os
import shutil
import urllib.request
from pathlib import Path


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

    The build template at a versioned release URL is immutable, so caching
    is a simple "use if present, else download once" — no revalidation.
    """
    cache_path = (
        ensure_cache_root()
        / "build-template"
        / f"v{version}"
        / "flet-build-template.zip"
    )

    if cache_path.exists() and cache_path.stat().st_size > 0:
        return cache_path

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(cache_path.suffix + ".tmp")

    try:
        with urllib.request.urlopen(url) as resp, open(tmp_path, "wb") as out:
            shutil.copyfileobj(resp, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp_path, cache_path)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return cache_path
