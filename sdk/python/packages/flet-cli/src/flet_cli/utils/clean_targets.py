"""
Directories that `flet clean` can delete, and how to delete them safely.

Every location comes from the code that writes it, so `flet clean` only ever
deletes paths Flet itself chose: an app's `build` directory that carries a Flet
fingerprint, Flet's download caches, and the SDKs Flet installed.
"""

import os
import re
import shutil
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional

from flet_cli.utils.android_sdk import AndroidSDK
from flet_cli.utils.flutter import get_flutter_dir, get_flutter_url
from flet_cli.utils.jdk import JDK_DIR_NAME, get_jdk_dir
from flet_cli.utils.template_cache import get_cache_root

CleanGroup = Literal["build", "cache", "sdks"]

#: Subdirectories of the build cache, removed one by one when the cache lives in
#: a custom `FLET_CACHE_DIR`. `dart-bridge` and `python-build-standalone` are
#: written by serious_python, which receives the cache dir through the same
#: variable.
CACHE_SUBDIRS = (
    "build-template",
    "python-build",
    "pyodide",
    "dart-bridge",
    "python-build-standalone",
)

#: Files and directories written into an app's `build` directory by every
#: `flet build` and `flet debug` (`.python-version`, `.hash`), or by older Flet
#: versions (`flutter/pubspec.yaml`).
BUILD_DIR_FINGERPRINTS = (
    Path(".python-version"),
    Path(".hash"),
    Path("flutter", "pubspec.yaml"),
)

#: A Flutter SDK directory name as created by `install_flutter`, e.g. `3.47.9`,
#: optionally followed by `_temp` for an extraction that never finished.
_FLUTTER_DIR_NAME = re.compile(
    r"^(?P<version>\d+\.\d+\.\d+(?:[-+.][0-9A-Za-z.+-]+)?)(?P<temp>_temp)?$"
)

#: A JDK directory name as created by `install_jdk`, `<release>+<build>`, e.g.
#: `17.0.13+11` (Flet 1.1 and earlier) or `21.0.13.1+2`.
_JDK_DIR_NAME = re.compile(r"^\d+(?:\.\d+)*\+\d+$")


@dataclass
class CleanTarget:
    """
    A directory, or file, that `flet clean` deletes or deliberately keeps.
    """

    label: str
    """Short description shown in the summary, e.g. `Flutter SDK 3.47.9`."""

    path: Path
    """Absolute path of the directory or file."""

    group: CleanGroup
    """The option that selects this target."""

    note: Optional[str] = None
    """Extra information shown next to the target."""

    keep_reason: Optional[str] = None
    """Why the directory is kept; `None` when it is deleted."""

    size: Optional[int] = None
    """Size in bytes, filled in by `dir_size()` before the summary is shown."""


def is_flet_build_dir(path: Path) -> bool:
    """
    Return whether `path` looks like a `build` directory created by Flet.

    Args:
        path: Directory to check.
    """

    return any(path.joinpath(f).exists() for f in BUILD_DIR_FINGERPRINTS)


def get_build_target(app_path: Path, force: bool) -> Optional[CleanTarget]:
    """
    Return the `build` directory of an app as a target.

    Args:
        app_path: Resolved app directory.
        force: Delete the directory even when it carries no Flet fingerprint.

    Returns:
        The target, kept when it doesn't look like a Flet build directory and
            `force` is not set, or `None` when the app has no `build` directory.
    """

    build_dir = app_path / "build"
    if not build_dir.is_dir():
        return None
    target = CleanTarget("Build directory", build_dir, "build")
    if build_dir.is_symlink():
        target.keep_reason = "is a symbolic link"
    elif not force and not is_flet_build_dir(build_dir):
        target.keep_reason = "not created by `flet build` (use --force to delete it)"
    return target


def get_client_dir() -> Path:
    """
    Return the directory where flet-desktop unpacks its desktop clients.

    flet-cli doesn't depend on flet-desktop, so this mirrors
    `flet_desktop.__get_client_storage_dir()`; keep the two in sync.
    """

    return Path.home() / ".flet" / "client"


def get_cache_targets() -> list[CleanTarget]:
    """
    Return Flet's download caches as targets.

    The default build cache (`~/.flet/cache`) is removed as a whole. A custom
    `FLET_CACHE_DIR` can be a directory shared with other data, so only the
    subdirectories Flet writes into it are removed.

    Returns:
        Existing cache directories.
    """

    targets = []
    cache_dir = Path(os.path.abspath(get_cache_root()))
    if _absolute(cache_dir) == _absolute(Path.home() / ".flet" / "cache"):
        targets.append(CleanTarget("Build cache", cache_dir, "cache"))
    else:
        for name in CACHE_SUBDIRS:
            targets.append(
                CleanTarget(f"Build cache: {name}", cache_dir / name, "cache")
            )

    targets.append(CleanTarget("Desktop clients", get_client_dir(), "cache"))
    targets.append(
        CleanTarget(
            "Desktop clients (Flet 0.80.2 and older)",
            Path.home() / ".flet" / "bin",
            "cache",
        )
    )
    return [t for t in targets if _exists(t)]


def get_sdk_targets(flutter_version: Optional[str]) -> list[CleanTarget]:
    """
    Return the SDKs Flet installed as targets.

    An SDK the environment still points to (`PATH`, `FLUTTER_ROOT`,
    `JAVA_HOME`, `ANDROID_HOME`, `ANDROID_SDK_ROOT`) is kept, as is an Android
    SDK that belongs to Android Studio.

    Args:
        flutter_version: Flutter version used by the installed Flet, marked in
            the summary; `None` when unknown.

    Returns:
        Existing SDK directories, and Flutter archives of unfinished installs.
    """

    targets = []

    flutter_root = Path(get_flutter_dir("0")).parent
    flutter_in_use = [
        p for p in (_which("flutter"), _env_path("FLUTTER_ROOT")) if p is not None
    ]
    if flutter_root.is_dir() and not flutter_root.is_symlink():
        for entry in sorted(flutter_root.iterdir(), key=lambda p: p.name):
            match = _FLUTTER_DIR_NAME.match(entry.name)
            if not match or not entry.is_dir():
                continue
            version = match.group("version")
            if match.group("temp"):
                target = CleanTarget(
                    f"Flutter SDK {version}", entry, "sdks", note="unfinished install"
                )
            elif _is_flutter_sdk(entry):
                target = CleanTarget(f"Flutter SDK {version}", entry, "sdks")
                if version == flutter_version:
                    target.note = "used by this Flet version"
                if any(_is_within(p, entry) for p in flutter_in_use):
                    target.keep_reason = "provides the `flutter` in use"
            else:
                continue
            targets.append(target)

    # `install_flutter` downloads the archive into the home directory and
    # deletes it once extracted, so one left there belongs to an install that
    # never finished: of the version this Flet uses, or of an unfinished
    # extraction (`<version>_temp`).
    unfinished = {flutter_version} | {
        t.path.name.removesuffix("_temp")
        for t in targets
        if t.path.name.endswith("_temp")
    }
    for version in sorted(v for v in unfinished if v):
        try:
            archive = Path.home() / os.path.basename(get_flutter_url(version))
        except ValueError:
            continue
        if archive.is_file() and not archive.is_symlink():
            targets.append(
                CleanTarget(
                    f"Flutter SDK {version} download",
                    archive,
                    "sdks",
                    note="unfinished install",
                )
            )

    # Every JDK Flet installed, not only the one this version uses, so the JDK
    # of an older Flet version goes too.
    java_root = get_jdk_dir().parent
    java_in_use = [p for p in (_which("java"), _env_path("JAVA_HOME")) if p is not None]
    if java_root.is_dir() and not java_root.is_symlink():
        for entry in sorted(java_root.iterdir(), key=lambda p: p.name):
            if not _JDK_DIR_NAME.match(entry.name) or not _is_jdk(entry):
                continue
            target = CleanTarget(f"JDK {entry.name}", entry, "sdks")
            if entry.name == JDK_DIR_NAME:
                target.note = "used by this Flet version"
            if any(_is_within(p, entry) for p in java_in_use):
                target.keep_reason = "`JAVA_HOME` or the `java` on PATH points to it"
            targets.append(target)

    android_dir = AndroidSDK.default_android_home_dir()
    if android_dir.is_dir():
        target = CleanTarget("Android SDK", android_dir, "sdks")
        studio_dir = AndroidSDK.studio_android_home_dir()
        if studio_dir.is_dir() and os.path.samefile(android_dir, studio_dir):
            target.keep_reason = "it is Android Studio's SDK"
        elif any(
            p is not None and _is_within(p, android_dir)
            for p in (_env_path("ANDROID_HOME"), _env_path("ANDROID_SDK_ROOT"))
        ):
            target.keep_reason = "`ANDROID_HOME` or `ANDROID_SDK_ROOT` points to it"
        targets.append(target)

    for target in targets:
        if target.keep_reason is None and target.path.is_symlink():
            target.keep_reason = "is a symbolic link"
    return targets


def check_protected(target: CleanTarget, app_path: Path) -> None:
    """
    Keep a target that is, or contains, the home directory, a filesystem root
    or the app directory.

    None of the targets can resolve to such a path by construction; this is a
    last line of defence against a misconfigured environment, such as
    `HOME=/`.

    Args:
        target: Target to check; its `keep_reason` is set when it is protected.
        app_path: Resolved app directory.
    """

    path = _absolute(target.path)
    protected = (_absolute(Path.home()), app_path)
    if path == Path(path.anchor) or any(_is_within(p, path) for p in protected):
        target.keep_reason = "protected directory"


def dir_size(path: Path) -> int:
    """
    Return the total size of the files under `path`, in bytes.

    Symbolic links are counted as links, not followed. Entries that disappear
    or can't be read during the walk are skipped.

    Args:
        path: Directory, or file, to measure.
    """

    if not path.is_dir():
        try:
            return path.stat().st_size
        except OSError:
            return 0
    total = 0
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        else:
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def format_size(size: int) -> str:
    """
    Format a size in bytes for people, e.g. `1.2 GB`.

    Args:
        size: Size in bytes.
    """

    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    raise AssertionError("unreachable")


def remove_path(path: Path) -> None:
    """
    Delete a directory tree, or a file.

    Symbolic links inside the tree are removed, not followed. A file that can't
    be deleted because it is read-only (Windows refuses to delete those, and
    the JDK archive ships some) is made writable and deleted again.

    On Windows, a directory with a file in use (a running desktop client)
    can't be renamed; such a directory is left whole instead of being deleted
    around the files in use.

    Args:
        path: Directory or file to delete.

    Raises:
        OSError: When something can't be deleted, e.g. a file in use on Windows.
    """

    if not path.is_dir() or path.is_symlink():
        path.unlink()
        return

    root = os.path.abspath(path)
    if os.name == "nt":
        probe = f"{root}.flet-clean"
        os.rename(root, probe)
        os.rename(probe, root)

    def retry_writable(func, failed_path, exc):
        if not isinstance(exc, PermissionError) or func not in (os.unlink, os.rmdir):
            raise exc
        try:
            os.chmod(failed_path, stat.S_IRWXU)
            # On POSIX, deleting an entry needs a writable parent directory;
            # only ever change directories inside the tree being deleted.
            parent = os.path.dirname(os.path.abspath(failed_path))
            if os.name != "nt" and parent.startswith(root):
                os.chmod(parent, stat.S_IRWXU)
            func(failed_path)
        except OSError:
            raise exc from None

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry_writable)
    else:
        shutil.rmtree(
            path,
            onerror=lambda func, failed_path, exc_info: retry_writable(
                func, failed_path, exc_info[1]
            ),
        )


def _exists(target: CleanTarget) -> bool:
    """Return whether a target exists, keeping symbolic links as such."""

    if target.path.is_symlink():
        target.keep_reason = "is a symbolic link"
        return True
    return target.path.is_dir()


def _absolute(path: Path) -> Path:
    """Return `path` made absolute and normalized, without resolving links."""

    return Path(os.path.normcase(os.path.abspath(path.expanduser())))


def _is_within(path: Path, parent: Path) -> bool:
    """Return whether `path` is `parent` or inside it, comparing real paths."""

    try:
        real_path = Path(os.path.realpath(path))
        real_parent = Path(os.path.realpath(parent))
    except OSError:
        return False
    return real_path == real_parent or real_parent in real_path.parents


def _which(command: str) -> Optional[Path]:
    """Return the resolved path of a command on PATH, or `None`."""

    found = shutil.which(command)
    return Path(found) if found else None


def _env_path(name: str) -> Optional[Path]:
    """Return the path an environment variable names, or `None` when unset."""

    value = os.environ.get(name)
    return Path(value).expanduser() if value else None


def _is_flutter_sdk(path: Path) -> bool:
    """Return whether `path` holds a Flutter SDK."""

    return (path / "bin" / "flutter").exists() or (
        path / "bin" / "flutter.bat"
    ).exists()


def _is_jdk(path: Path) -> bool:
    """Return whether `path` holds a JDK, laid out as on macOS or elsewhere."""

    return any(
        path.joinpath(*parts).exists()
        for parts in (
            ("bin", "java"),
            ("bin", "java.exe"),
            ("Contents", "Home", "bin", "java"),
        )
    )
