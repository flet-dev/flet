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
from flet_cli.utils.python_versions import MANIFEST_PATH_ENV, get_cached_manifest
from flet_cli.utils.template_cache import get_cache_root, is_link

CleanGroup = Literal["build", "cache", "sdks"]

CACHE_SUBDIRS = (
    "build-template",
    "python-build",
    "pyodide",
    "dart-bridge",
    "python-build-standalone",
    "rive_native",
)
"""Subdirectories of the build cache, whose entries are removed one by one when the
cache lives in a custom `FLET_CACHE_DIR`. `dart-bridge` and `python-build-standalone`
are written by serious_python, which receives the cache dir through the same
variable. `rive_native` holds the Rive engine that `flet build web` downloads."""

_CACHE_ENTRY_NAMES = {
    "build-template": re.compile(r"v\d+\.\d+\.\d+[0-9A-Za-z.+-]*"),
    "python-build": re.compile(
        r"manifest-\d{8}\.json(?:\.tmp)?|v\d+\.\d+\.\d+[0-9A-Za-z.+]*(?:-\d{8})?"
    ),
    "pyodide": re.compile(r"\d+\.\d+\.\d+[0-9A-Za-z.+-]*"),
    "dart-bridge": re.compile(r"v\d+\.\d+\.\d+[0-9A-Za-z.+-]*"),
    "python-build-standalone": re.compile(r"\d{8}"),
    "rive_native": re.compile(r"\d+\.\d+\.\d+[0-9A-Za-z.+-]*"),
}
"""Names of the entries Flet and serious_python write into each cache
subdirectory: `v<Flet version>`, `manifest-<date>.json`, `v<Python version>`
and `v<Python version>-<date>`, `<Pyodide version>`, `v<dart-bridge version>`,
`<release date>` and `<Rive engine version>`. In a custom `FLET_CACHE_DIR`
only these are deleted, so an unrelated directory with the same name as a
subdirectory, such as a python-build checkout, keeps its own files."""

BUILD_DIR_MARKER = ".flet-build"
"""File that `flet build` and `flet debug` write into the app's `build`
directory, so `flet clean` knows Flet created it."""

_BUILD_DIR_MARKER_CONTENTS = (
    "This directory was created by `flet build` or `flet debug`.\n"
    "`flet clean` deletes it.\n"
)

_SERIOUS_PYTHON_DEPENDENCY = re.compile(r"^\s+serious_python\s*:", re.MULTILINE)
"""The `serious_python` dependency in the `pubspec.yaml` of the Flutter project
that Flet generates from its build template."""

_HASH_STAMP = re.compile(r"[0-9a-f]{64}")
"""Contents of a `HashStamp` file: a SHA-256 digest in hex."""

LINK_REASON = "is a symbolic link, or inside one"
"""Why a target that `is_link()` reports is kept."""

_FLUTTER_DIR_NAME = re.compile(
    r"^(?P<version>\d+\.\d+\.\d+(?:[-+.][0-9A-Za-z.+-]+)?)(?P<temp>_temp)?$"
)
"""A Flutter SDK directory name as created by `install_flutter`, e.g. `3.47.9`,
optionally followed by `_temp` for an extraction that never finished."""

_JDK_DIR_NAME = re.compile(r"^\d+(?:\.\d+)*\+\d+$")
"""A JDK directory name as created by `install_jdk`, `<release>+<build>`, e.g.
`17.0.13+11` (Flet 1.1 and earlier) or `21.0.13.1+2`."""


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


def write_build_dir_marker(build_dir: Path) -> None:
    """
    Mark `build_dir` as created by Flet, for `flet clean`.

    Args:
        build_dir: The app's `build` directory, which must exist.
    """

    (build_dir / BUILD_DIR_MARKER).write_text(
        _BUILD_DIR_MARKER_CONTENTS, encoding="utf-8"
    )


def is_flet_build_dir(path: Path) -> bool:
    """
    Return whether `path` is a `build` directory created by Flet.

    A directory is Flet's when it has the marker that `flet build` and
    `flet debug` write. Builds of Flet versions without the marker are
    recognized by the Flutter project generated from Flet's build template
    (a `flutter/pubspec.yaml` that depends on `serious_python`), or by the
    hash stamp of that step (`.hash/flutter`). A `.python-version` alone is
    not enough, as many Python projects have one.

    Args:
        path: Directory to check.
    """

    if (path / BUILD_DIR_MARKER).is_file():
        return True
    try:
        pubspec = (path / "flutter" / "pubspec.yaml").read_text(
            encoding="utf-8", errors="replace"
        )
        if _SERIOUS_PYTHON_DEPENDENCY.search(pubspec):
            return True
    except OSError:
        pass
    try:
        stamp = (path / ".hash" / "flutter").read_text(encoding="utf-8")
        return _HASH_STAMP.fullmatch(stamp.strip()) is not None
    except (OSError, UnicodeDecodeError):
        return False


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
    if is_link(build_dir):
        target.keep_reason = LINK_REASON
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


def get_cache_targets(
    flet_version: Optional[str] = None, unused: bool = False
) -> list[CleanTarget]:
    """
    Return Flet's download caches as targets.

    The default build cache (`~/.flet/cache`) is removed as a whole. A custom
    `FLET_CACHE_DIR` can be a directory shared with other data, so only the
    entries Flet writes into its subdirectories are removed, recognized by
    their names (see `_CACHE_ENTRY_NAMES`).

    Args:
        flet_version: Version of the installed Flet; `None` when unknown.
        unused: Keep what the installed Flet uses: return the entries of each
            cache subdirectory and of the desktop clients directory that it
            doesn't use, and keep a subdirectory whose used entries are unknown.

    Returns:
        Existing cache directories.
    """

    if unused:
        return _get_unused_cache_targets(flet_version)

    targets = []
    cache_dir = _cache_dir()
    if _is_default_cache_dir(cache_dir):
        targets.append(CleanTarget("Build cache", cache_dir, "cache"))
    else:
        for name in CACHE_SUBDIRS:
            targets += [
                CleanTarget(f"Build cache: {name}", entry, "cache")
                for entry in _cache_entries(cache_dir / name, custom=True)
            ]

    targets.append(CleanTarget("Desktop clients", get_client_dir(), "cache"))
    targets.append(_legacy_client_target())
    return [t for t in targets if _exists(t)]


def _get_unused_cache_targets(flet_version: Optional[str]) -> list[CleanTarget]:
    """
    Return the cache entries the installed Flet doesn't use, for `--unused`.

    Args:
        flet_version: Version of the installed Flet; `None` when unknown.
    """

    targets = []
    cache_dir = _cache_dir()
    custom = not _is_default_cache_dir(cache_dir)
    if not custom and is_link(cache_dir):
        # Entries are listed one by one, so never through a link to elsewhere.
        targets.append(
            CleanTarget("Build cache", cache_dir, "cache", keep_reason=LINK_REASON)
        )
        cache_dir = None
    used = _used_cache_entries(flet_version)
    manifest = os.environ.get(MANIFEST_PATH_ENV)
    for name in CACHE_SUBDIRS if cache_dir else ():
        subdir = cache_dir / name
        entries = _cache_entries(subdir, custom)
        if not entries:
            continue
        if used[name] is None:
            targets.append(
                CleanTarget(
                    f"Build cache: {name}",
                    subdir,
                    "cache",
                    keep_reason="the versions this Flet uses are unknown",
                )
            )
            continue
        targets += [
            CleanTarget(f"Build cache: {name}", entry, "cache")
            for entry in entries
            if entry.name not in used[name]
            # The manifest `FLET_PYTHON_BUILD_MANIFEST` names is read, not
            # downloaded again.
            and not (manifest and _is_within(Path(manifest), entry))
        ]

    client_dir = get_client_dir()
    if client_dir.is_dir() and not is_link(client_dir):
        if flet_version is None:
            targets.append(
                CleanTarget(
                    "Desktop clients",
                    client_dir,
                    "cache",
                    keep_reason="the version of this Flet is unknown",
                )
            )
        else:
            # `flet-desktop-{flavor}[-{distro}]-{version}[-{fingerprint}]`, and
            # `.{8 random characters}` while flet-desktop extracts it.
            used_client = re.compile(
                rf"-{re.escape(flet_version)}(?:-[0-9a-f]+)?(?:\.[0-9A-Za-z]{{8}})?$"
            )
            targets += [
                CleanTarget("Desktop client", entry, "cache")
                for entry in sorted(client_dir.iterdir(), key=lambda p: p.name)
                if not used_client.search(entry.name)
            ]

    targets.append(_legacy_client_target())
    return [t for t in targets if _exists(t)]


def _used_cache_entries(flet_version: Optional[str]) -> dict[str, Optional[set[str]]]:
    """
    Return, for each cache subdirectory, the names of the entries in it that the
    installed Flet uses, or `None` when they are unknown.

    The Python builds, Pyodide runtimes and dart-bridge versions come from the
    python-build manifest, read only when it is already cached.

    Args:
        flet_version: Version of the installed Flet; `None` when unknown.
    """

    used: dict[str, Optional[set[str]]] = dict.fromkeys(CACHE_SUBDIRS)
    if flet_version is not None:
        used["build-template"] = {f"v{flet_version}"}

    manifest = get_cached_manifest()
    try:
        date = manifest["release"]
        pythons = list(manifest["pythons"].values())
        # Android names a Python build `v{version}`, other platforms
        # `v{version}-{date}`.
        python_builds = {f"manifest-{date}.json"} | {
            name
            for p in pythons
            for name in (f"v{p['full_version']}", f"v{p['full_version']}-{date}")
        }
        pyodides = {p["pyodide_version"] for p in pythons}
        standalones = {p["standalone_release_date"] for p in pythons}
        dart_bridges = {f"v{manifest['dart_bridge_version']}"}
    except (KeyError, TypeError, AttributeError):
        return used
    used["python-build"] = python_builds
    used["pyodide"] = pyodides
    used["python-build-standalone"] = standalones
    used["dart-bridge"] = dart_bridges
    return used


def _cache_entries(subdir: Path, custom: bool) -> list[Path]:
    """
    Return the entries of a build cache subdirectory, sorted by name.

    Args:
        subdir: A subdirectory of the build cache; nothing is listed when it
            doesn't exist or is a link.
        custom: The cache is a custom `FLET_CACHE_DIR`: list only the entries
            whose names Flet writes.
    """

    if not subdir.is_dir() or is_link(subdir):
        return []
    pattern = _CACHE_ENTRY_NAMES[subdir.name]
    return sorted(
        (
            entry
            for entry in subdir.iterdir()
            if not custom or pattern.fullmatch(entry.name)
        ),
        key=lambda p: p.name,
    )


def _legacy_client_target() -> CleanTarget:
    """Return the desktop clients directory of Flet 0.80.2 and older."""

    return CleanTarget(
        "Desktop clients (Flet 0.80.2 and older)",
        Path.home() / ".flet" / "bin",
        "cache",
    )


def get_sdk_targets(
    flutter_version: Optional[str], unused: bool = False
) -> list[CleanTarget]:
    """
    Return the SDKs Flet installed as targets.

    An SDK the environment still points to (`PATH`, `FLUTTER_ROOT`,
    `JAVA_HOME`, `ANDROID_HOME`, `ANDROID_SDK_ROOT`) is kept, as is an Android
    SDK at Android Studio's default location.

    Args:
        flutter_version: Flutter version used by the installed Flet, marked in
            the summary; `None` when unknown.
        unused: Keep the SDKs the installed Flet uses: its Flutter SDK, its JDK
            and the Android SDK. With an unknown `flutter_version`, every
            Flutter SDK is kept.

    Returns:
        Existing SDK directories, and Flutter archives of unfinished installs.
    """

    targets = []

    flutter_root = Path(get_flutter_dir("0")).parent
    flutter_in_use = [
        p for p in (_which("flutter"), _env_path("FLUTTER_ROOT")) if p is not None
    ] + _path_dirs()
    if flutter_root.is_dir() and not is_link(flutter_root):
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
                    target.keep_reason = "`PATH` or `FLUTTER_ROOT` points into it"
                elif unused and flutter_version is None:
                    target.keep_reason = "the Flutter version this Flet uses is unknown"
                elif unused and version == flutter_version:
                    target.keep_reason = "used by this Flet version"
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

    # Every JDK Flet installed, older Flet versions' too.
    java_root = get_jdk_dir().parent
    java_in_use = [
        p for p in (_which("java"), _env_path("JAVA_HOME")) if p is not None
    ] + _path_dirs()
    if java_root.is_dir() and not is_link(java_root):
        for entry in sorted(java_root.iterdir(), key=lambda p: p.name):
            if not _JDK_DIR_NAME.match(entry.name) or not _is_jdk(entry):
                continue
            target = CleanTarget(f"JDK {entry.name}", entry, "sdks")
            if entry.name == JDK_DIR_NAME:
                target.note = "used by this Flet version"
            if any(_is_within(p, entry) for p in java_in_use):
                target.keep_reason = "`JAVA_HOME` or `PATH` points into it"
            elif unused and entry.name == JDK_DIR_NAME:
                target.keep_reason = "used by this Flet version"
            targets.append(target)

    # Only a directory the installer itself would take for an SDK.
    android_dir = AndroidSDK.default_android_home_dir()
    if android_dir.is_dir() and AndroidSDK.cmdline_tools_bin(android_dir):
        target = CleanTarget("Android SDK", android_dir, "sdks")
        studio_dir = AndroidSDK.studio_android_home_dir()
        android_tools_in_use = [
            p for p in (_which("adb"), _which("sdkmanager")) if p is not None
        ] + _path_dirs()
        if studio_dir.is_dir() and os.path.samefile(android_dir, studio_dir):
            target.keep_reason = "it is at Android Studio's default SDK location"
        elif any(
            p is not None and _is_within(p, android_dir)
            for p in (_env_path("ANDROID_HOME"), _env_path("ANDROID_SDK_ROOT"))
        ):
            target.keep_reason = "`ANDROID_HOME` or `ANDROID_SDK_ROOT` points to it"
        elif any(_is_within(p, android_dir) for p in android_tools_in_use):
            target.keep_reason = "`PATH` points into it"
        if unused and target.keep_reason is None:
            target.keep_reason = "used by this Flet version"
        targets.append(target)

    for target in targets:
        if target.keep_reason is None and is_link(target.path):
            target.keep_reason = LINK_REASON
    return targets


def drop_nested(targets: list[CleanTarget]) -> list[CleanTarget]:
    """
    Return `targets` without those inside another of them, which go with it.

    Args:
        targets: Targets to delete.
    """

    return [
        t
        for t in targets
        if not any(u is not t and _is_within(t.path, u.path) for u in targets)
    ]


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
            # chmod follows links, which would change a directory outside the
            # tree.
            if not os.path.islink(failed_path):
                os.chmod(failed_path, stat.S_IRWXU)
            # On POSIX, deleting an entry needs a writable parent directory;
            # only ever change directories inside the tree being deleted.
            parent = os.path.dirname(os.path.abspath(failed_path))
            if os.name != "nt" and (parent + os.sep).startswith(root + os.sep):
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

    if is_link(target.path):
        target.keep_reason = LINK_REASON
        return True
    return target.path.exists()


def _absolute(path: Path) -> Path:
    """Return `path` made absolute and normalized, without resolving links."""

    return Path(os.path.normcase(os.path.abspath(path.expanduser())))


def _cache_dir() -> Path:
    """
    Return the build cache directory as the code that writes into it sees it.

    A custom `FLET_CACHE_DIR` is resolved as the file system resolves it when
    builds write there: links before `..` on POSIX, `..` first on Windows. The
    default `~/.flet/cache` is not resolved, so a link there stays a link. A path
    with `..` in it is always resolved, even when it reads as the default.
    """

    root = get_cache_root()
    default = Path.home() / ".flet" / "cache"
    if ".." not in Path(root).parts and _absolute(root) == _absolute(default):
        return Path(os.path.abspath(default))
    return Path(os.path.realpath(root))


def _is_default_cache_dir(cache_dir: Path) -> bool:
    """Return whether `cache_dir` is the default `~/.flet/cache`."""

    return _absolute(cache_dir) == _absolute(Path.home() / ".flet" / "cache")


def _is_within(path: Path, parent: Path) -> bool:
    """
    Return whether `path` is `parent` or inside it.

    Compares file identity, not spelling, so links and another letter case of
    the same directory on a case-insensitive file system match too.
    """

    try:
        parent_stat = os.stat(parent)
        real_path = Path(os.path.realpath(path))
    except (OSError, ValueError):
        return False
    for candidate in (real_path, *real_path.parents):
        try:
            if os.path.samestat(os.stat(candidate), parent_stat):
                return True
        except OSError:
            continue
    return False


def _which(command: str) -> Optional[Path]:
    """Return the resolved path of a command on PATH, or `None`."""

    found = shutil.which(command)
    return Path(found) if found else None


def _path_dirs() -> list[Path]:
    """
    Return the directories on `PATH`.

    `shutil.which()` finds only the first of several SDKs on `PATH`, so each SDK is
    also checked against every directory.
    """

    return [
        Path(entry).expanduser()
        for entry in os.environ.get("PATH", "").split(os.pathsep)
        if entry
    ]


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
