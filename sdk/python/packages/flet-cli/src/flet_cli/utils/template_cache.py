import os
import shutil
import urllib.request
import zipfile
from pathlib import Path

DOWNLOAD_TIMEOUT_SECONDS = 30
"""
Seconds the build template download may wait on the network at a time.

It applies to each socket operation, not to the whole transfer, so a slow
download that keeps receiving data still completes, and a stalled one fails.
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


def get_cached_template_zip(url: str, version: str) -> Path:
    """Return a local path to `flet-build-template.zip` for `version`.

    A versioned release URL is immutable, so this is "use if present, else
    download once" — but the bytes are checked to be a zip. A proxy answering
    200 with an HTML sign-in page would otherwise be cached under this name and
    served to every later build until the cache is deleted by hand.

    Raises:
        ValueError: The downloaded payload is not a zip archive.
    """
    cache_path = (
        get_cache_root() / "build-template" / f"v{version}" / "flet-build-template.zip"
    )

    if cache_path.exists() and zipfile.is_zipfile(cache_path):
        return cache_path

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(cache_path.suffix + ".tmp")

    try:
        with (
            urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as resp,
            open(tmp_path, "wb") as out,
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
        os.replace(tmp_path, cache_path)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return cache_path
