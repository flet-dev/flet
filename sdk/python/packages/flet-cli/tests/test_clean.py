"""`flet clean`: the app's `build` directory, `--cache` and `--sdks`.

Every test runs against a fake home directory under `tmp_path` (see the
autouse `home` fixture), so nothing here can reach the real caches or SDKs.
"""

import json
import os
import stat
import sys
from pathlib import Path

import pytest

from flet_cli.cli import get_parser
from flet_cli.utils.android_sdk import ANDROID_CMDLINE_TOOLS_VERSION, AndroidSDK
from flet_cli.utils.clean_targets import (
    CleanTarget,
    check_protected,
    dir_size,
    format_size,
    remove_path,
    write_build_dir_marker,
)
from flet_cli.utils.flutter import get_flutter_url
from flet_cli.utils.jdk import get_jdk_dir

FLUTTER_VERSION = "3.47.9"
OLD_FLUTTER_VERSION = "3.44.8"


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """Point the home directory and every SDK-related variable at `tmp_path`."""
    home_dir = tmp_path / "home"
    home_dir.mkdir()
    monkeypatch.setenv("HOME", str(home_dir))
    monkeypatch.setenv("USERPROFILE", str(home_dir))
    monkeypatch.setattr(Path, "home", lambda: home_dir)
    for name in (
        "FLET_CACHE_DIR",
        "FLUTTER_ROOT",
        "JAVA_HOME",
        "ANDROID_HOME",
        "ANDROID_SDK_ROOT",
    ):
        monkeypatch.delenv(name, raising=False)
    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    monkeypatch.setenv("PATH", str(empty_bin))
    monkeypatch.setattr("flet.version.flutter_version", FLUTTER_VERSION)
    # A path Android Studio never uses, so Flet's own SDK dir is never "Studio's".
    monkeypatch.setattr(
        AndroidSDK,
        "studio_android_home_dir",
        staticmethod(lambda: home_dir / "studio-sdk"),
    )
    return home_dir


@pytest.fixture
def app(tmp_path):
    """An empty app directory."""
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    return app_dir


def _clean(*args) -> int:
    """Run `flet clean ...` and return its exit code (0 when it returns)."""
    parsed = get_parser().parse_args(["clean", *map(str, args)])
    try:
        parsed.handler(parsed)
    except SystemExit as e:
        return e.code or 0
    return 0


def _write(path: Path, data: str = "x") -> Path:
    """Create a file and its parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data)
    return path


HASH_STAMP = "0123456789abcdef" * 4
"""A `HashStamp` file's contents: a SHA-256 digest in hex."""

PUBSPEC = "name: my_app\ndependencies:\n  flet: 1.2.0\n  serious_python: 6.1.4\n"
"""The `pubspec.yaml` of a Flutter project generated from Flet's build template."""


def _flet_build_dir(app_dir: Path) -> Path:
    """Create a `build` dir as `flet build` leaves it."""
    build_dir = app_dir / "build"
    build_dir.mkdir(parents=True)
    write_build_dir_marker(build_dir)
    _write(build_dir / ".python-version", "3.12")
    return build_dir


def _foreign_build_dir(app_dir: Path) -> Path:
    """Create a `build` dir that Flet didn't create; return a file in it."""
    return _write(app_dir / "build" / "keep.txt")


def _cache(home: Path) -> Path:
    """Create a file in Flet's default build cache."""
    return _write(home / ".flet" / "cache" / "pyodide" / "f")


def _flutter_sdk(home: Path, version: str = FLUTTER_VERSION) -> Path:
    """Create a Flutter SDK as `install_flutter` lays it out."""
    sdk = home / "flutter" / version
    _write(sdk / "bin" / "flutter", "#!/bin/sh\n").chmod(0o755)
    _write(sdk / "bin" / "flutter.bat", "@echo off\n")
    return sdk


def _jdk() -> Path:
    """Create the JDK as `install_jdk` lays it out."""
    return _write(get_jdk_dir() / "bin" / "java").parents[1]


def _android_sdk(home: Path) -> Path:
    """Create the Android SDK as Flet installs it."""
    sdk = home / "Android" / "sdk"
    tools = sdk / "cmdline-tools" / ANDROID_CMDLINE_TOOLS_VERSION / "bin"
    for tool in (sdk / "platform-tools" / "adb", tools / "sdkmanager"):
        _write(tool, "#!/bin/sh\n").chmod(0o755)
        _write(tool.with_name(f"{tool.name}.exe"), "")
        _write(tool.with_name(f"{tool.name}.bat"), "@echo off\n")
    return sdk


def _flutter_archive(home: Path, version: str) -> Path:
    """Path of the Flutter archive that `install_flutter` downloads into home."""
    return home / os.path.basename(get_flutter_url(version))


def _symlink(link: Path, target: Path) -> None:
    """Create a directory symlink, or skip the test where links aren't allowed."""
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("symbolic links are not available")


class TestBuildDir:
    """`flet clean` without `--cache`/`--sdks` deletes only the app's `build` dir."""

    @pytest.mark.parametrize(
        "fingerprint, content",
        [
            (".flet-build", ""),
            ("flutter/pubspec.yaml", PUBSPEC),
            (".hash/flutter", HASH_STAMP),
        ],
        ids=["marker", "legacy-pubspec", "legacy-hash-stamp"],
    )
    def test_deletes_flet_build_dir(self, app, fingerprint, content):
        """A `build` dir with the marker, or of an older Flet, is deleted."""
        _write(app / "build" / fingerprint, content)

        assert _clean(app) == 0
        assert not (app / "build").exists()
        assert app.is_dir()

    def test_flet_build_writes_the_marker(self, app):
        """The marker `flet build` writes is what `flet clean` recognizes."""
        (app / "build").mkdir()
        write_build_dir_marker(app / "build")

        assert _clean(app) == 0
        assert not (app / "build").exists()

    @pytest.mark.parametrize(
        "files",
        [
            {".python-version": "3.12", "main.py": ""},
            {"flutter/pubspec.yaml": "name: other\ndependencies:\n  http: ^1.0.0\n"},
            {".hash/flutter": "not a digest"},
            {".hash/other": HASH_STAMP},
        ],
        ids=["python-version", "other-pubspec", "bad-stamp", "other-stamp"],
    )
    def test_refuses_build_dir_with_weak_fingerprint(self, app, files):
        """Files common outside Flet don't make a `build` dir Flet's."""
        for name, content in files.items():
            _write(app / "build" / name, content)

        assert _clean(app) == 1
        assert all((app / "build" / name).exists() for name in files)

    def test_nothing_to_clean(self, app):
        """An app without a `build` dir is not an error."""
        assert _clean(app) == 0

    def test_deletes_only_the_given_app(self, tmp_path):
        """Another app's `build` dir is left alone."""
        build_a = _flet_build_dir(tmp_path / "app_a")
        build_b = _flet_build_dir(tmp_path / "app_b")

        assert _clean(tmp_path / "app_a") == 0
        assert not build_a.exists()
        assert build_b.exists()

    def test_missing_app_path_fails(self, tmp_path):
        """An app path that doesn't exist exits with code 1."""
        assert _clean(tmp_path / "does-not-exist") == 1

    def test_refuses_build_dir_not_created_by_flet(self, app):
        """A `build` dir without a Flet fingerprint is kept, with exit code 1."""
        keep = _foreign_build_dir(app)

        assert _clean(app) == 1
        assert keep.exists()

    def test_force_deletes_build_dir_not_created_by_flet(self, app):
        """`--force` deletes a `build` dir without a Flet fingerprint."""
        _foreign_build_dir(app)

        assert _clean(app, "--force") == 0
        assert not (app / "build").exists()

    def test_dry_run_keeps_build_dir(self, app):
        """`--dry-run` only reports the `build` dir."""
        build_dir = _flet_build_dir(app)

        assert _clean(app, "--dry-run") == 0
        assert build_dir.exists()

    def test_leaves_caches_and_sdks_alone(self, app, home):
        """Without `--cache`/`--sdks`, the caches and SDKs are not touched."""
        _flet_build_dir(app)
        cache = _cache(home)
        sdk = _flutter_sdk(home)

        assert _clean(app) == 0
        assert cache.exists()
        assert sdk.exists()


class TestCache:
    """`--cache` deletes the build cache and the desktop clients."""

    def test_deletes_cache_and_clients(self, app, home):
        """The build cache, desktop clients and legacy `bin` dir go; `~/.flet` stays."""
        _write(home / ".flet" / "cache" / "build-template" / "v1" / "t.zip")
        _write(home / ".flet" / "client" / "flet-desktop-full-1.0.0" / "flet")
        _write(home / ".flet" / "bin" / "flet-0.80.2" / "flet")

        assert _clean(app, "--cache", "--yes") == 0
        assert not (home / ".flet" / "cache").exists()
        assert not (home / ".flet" / "client").exists()
        assert not (home / ".flet" / "bin").exists()
        assert (home / ".flet").is_dir()

    def test_also_deletes_flet_build_dir(self, app, home):
        """The app's Flet `build` dir is deleted with the caches."""
        build_dir = _flet_build_dir(app)
        _cache(home)

        assert _clean(app, "--cache", "--yes") == 0
        assert not build_dir.exists()

    def test_keeps_build_dir_not_created_by_flet(self, app, home):
        """A foreign `build` dir is listed as kept instead of failing the run."""
        keep = _foreign_build_dir(app)
        _cache(home)

        assert _clean(app, "--cache", "--yes") == 0
        assert keep.exists()
        assert not (home / ".flet" / "cache").exists()

    def test_custom_cache_dir_deletes_only_flet_entries(
        self, app, tmp_path, monkeypatch
    ):
        """A custom `FLET_CACHE_DIR` keeps itself and everything Flet didn't write."""
        cache_dir = tmp_path / "shared"
        deleted = [
            _write(cache_dir / "build-template" / "v1.2.0" / "t.zip"),
            _write(cache_dir / "python-build" / "manifest-20261027.json"),
            _write(cache_dir / "python-build" / "v3.14.10" / "f"),
            _write(cache_dir / "python-build" / "v3.14.10-20261027" / "f"),
            _write(cache_dir / "pyodide" / "314.0.7" / "f"),
            _write(cache_dir / "dart-bridge" / "v1.11.0" / "f"),
            _write(cache_dir / "python-build-standalone" / "20261026" / "f"),
            _write(cache_dir / "rive_native" / "44.0.0" / "f"),
        ]
        kept = [
            _write(cache_dir / "not-flet" / "data"),
            _write(cache_dir / "pyodide" / "notes.txt"),
            _write(cache_dir / "rive_native" / "notes.txt"),
        ]
        monkeypatch.setenv("FLET_CACHE_DIR", str(cache_dir))

        assert _clean(app, "--cache", "--yes") == 0
        for path in deleted:
            assert not path.exists(), path
        for path in kept:
            assert path.exists(), path

    @pytest.mark.parametrize("unused", [False, True], ids=["all", "unused"])
    def test_custom_cache_dir_keeps_unrelated_checkout(
        self, app, tmp_path, monkeypatch, unused
    ):
        """A python-build checkout in a shared `FLET_CACHE_DIR` is left whole."""
        cache_dir = tmp_path / "shared"
        checkout = [
            _write(cache_dir / "python-build" / ".git" / "HEAD"),
            _write(cache_dir / "python-build" / "README.md"),
            _write(cache_dir / "python-build" / "scripts" / "build.sh"),
        ]
        download = _write(cache_dir / "python-build" / "v3.14.7-20200101" / "f")
        monkeypatch.setenv("FLET_CACHE_DIR", str(cache_dir))
        monkeypatch.setattr("flet.version.flet_version", "1.2.0")
        _write(
            cache_dir / "python-build" / "manifest.json",
            json.dumps(
                {
                    "release": "20990101",
                    "dart_bridge_version": "1",
                    "pythons": {},
                }
            ),
        )
        monkeypatch.setenv(
            "FLET_PYTHON_BUILD_MANIFEST",
            str(cache_dir / "python-build" / "manifest.json"),
        )

        args = ["--cache", "--unused"] if unused else ["--cache"]
        assert _clean(app, *args, "--yes") == 0
        for path in checkout:
            assert path.exists(), path
        assert not download.exists()

    def test_keeps_cache_through_linked_flet_dir(self, app, home, tmp_path):
        """With `~/.flet` linked elsewhere, nothing in it is deleted."""
        shared = tmp_path / "shared"
        kept = [
            _write(shared / "cache" / "pyodide" / "314.0.7" / "f"),
            _write(shared / "client" / "flet-desktop-full-1.0.0" / "flet"),
            _write(shared / "bin" / "flet-0.80.2" / "flet"),
        ]
        _symlink(home / ".flet", shared)

        assert _clean(app, "--cache", "--yes") == 0
        for path in kept:
            assert path.exists(), path

    def test_unused_keeps_cache_through_linked_flet_dir(self, app, home, tmp_path):
        """`--unused` doesn't list entries through a linked `~/.flet` either."""
        shared = tmp_path / "shared"
        kept = [
            _write(shared / "cache" / "build-template" / "v0.1.0" / "f"),
            _write(shared / "client" / "flet-desktop-full-0.1.0" / "flet"),
        ]
        _symlink(home / ".flet", shared)

        assert _clean(app, "--cache", "--unused", "--yes") == 0
        for path in kept:
            assert path.exists(), path

    def test_leaves_sdks_alone(self, app, home):
        """`--cache` alone doesn't touch the SDKs."""
        sdk = _flutter_sdk(home)
        _cache(home)

        assert _clean(app, "--cache", "--yes") == 0
        assert sdk.exists()


class TestSdks:
    """`--sdks` deletes the SDKs Flet installed and keeps the ones in use."""

    def test_deletes_flet_installed_sdks(self, app, home):
        """Flutter SDKs, an unfinished install, the JDK and the Android SDK go."""
        old = _flutter_sdk(home, OLD_FLUTTER_VERSION)
        current = _flutter_sdk(home)
        temp = _write(home / "flutter" / f"{FLUTTER_VERSION}_temp" / "f").parent
        jdk = _jdk()
        android = _android_sdk(home)

        assert _clean(app, "--sdks", "--yes") == 0
        for path in (old, current, temp, jdk, android):
            assert not path.exists(), path

    def test_deletes_archive_of_unfinished_install(self, app, home):
        """Flutter archives of the current or an unfinished install are deleted."""
        current = _write(_flutter_archive(home, FLUTTER_VERSION))
        _write(home / "flutter" / f"{OLD_FLUTTER_VERSION}_temp" / "f")
        unfinished = _write(_flutter_archive(home, OLD_FLUTTER_VERSION))
        unrelated = _write(_flutter_archive(home, "3.41.0"))

        assert _clean(app, "--sdks", "--yes") == 0
        assert not current.exists()
        assert not unfinished.exists()
        assert unrelated.exists()

    def test_ignores_unknown_dirs(self, app, home):
        """Dirs that aren't a version-named SDK Flet installed are kept."""
        notes = _write(home / "flutter" / "notes" / "todo.txt")
        no_sdk = _write(home / "flutter" / "3.0.0" / "readme.txt")
        other_jdk = _write(home / "java" / "21.0.1" / "bin" / "java")

        assert _clean(app, "--sdks", "--yes") == 0
        assert notes.exists()
        assert no_sdk.exists()
        assert other_jdk.exists()

    def test_ignores_flutter_checkout_in_home(self, app, home):
        """A Flutter checkout of the user's own at `~/flutter` is kept."""
        flutter = _write(home / "flutter" / "bin" / "flutter", "#!/bin/sh\n")
        packages = _write(home / "flutter" / "packages" / "flutter" / "pubspec.yaml")

        assert _clean(app, "--sdks", "--yes") == 0
        assert flutter.exists()
        assert packages.exists()

    def test_keeps_flutter_on_path(self, app, home, monkeypatch):
        """The Flutter SDK that provides the `flutter` on `PATH` is kept."""
        sdk = _flutter_sdk(home, OLD_FLUTTER_VERSION)
        monkeypatch.setenv("PATH", str(sdk / "bin"))

        assert _clean(app, "--sdks", "--yes") == 0
        assert sdk.exists()

    def test_keeps_flutter_root(self, app, home, monkeypatch):
        """The Flutter SDK named by `FLUTTER_ROOT` is kept."""
        sdk = _flutter_sdk(home, OLD_FLUTTER_VERSION)
        monkeypatch.setenv("FLUTTER_ROOT", str(sdk))

        assert _clean(app, "--sdks", "--yes") == 0
        assert sdk.exists()

    @pytest.mark.parametrize(
        "java",
        [("bin", "java"), ("bin", "java.exe"), ("Contents", "Home", "bin", "java")],
    )
    def test_deletes_jdk_of_older_flet(self, app, home, java):
        """A JDK an older Flet installed (`17.0.13+11`) goes too, in any layout."""
        old = _write(home.joinpath("java", "17.0.13+11", *java)).parents[len(java) - 1]

        assert _clean(app, "--sdks", "--yes") == 0
        assert not old.exists()

    def test_keeps_every_sdk_on_path(self, app, home, monkeypatch):
        """Each Flutter SDK and JDK on `PATH` is kept, not just the first one."""
        current, old = _flutter_sdk(home), _flutter_sdk(home, OLD_FLUTTER_VERSION)
        jdk = _jdk()
        old_jdk = _write(home / "java" / "17.0.13+11" / "bin" / "java").parents[1]
        monkeypatch.setenv(
            "PATH",
            os.pathsep.join(str(p / "bin") for p in (current, old, jdk, old_jdk)),
        )

        assert _clean(app, "--sdks", "--yes") == 0
        for sdk in (current, old, jdk, old_jdk):
            assert sdk.exists(), sdk

    def test_keeps_java_home(self, app, monkeypatch):
        """Flet's JDK is kept while `JAVA_HOME` points into it."""
        jdk = _jdk()
        monkeypatch.setenv("JAVA_HOME", str(jdk))

        assert _clean(app, "--sdks", "--yes") == 0
        assert jdk.exists()

    @pytest.mark.parametrize("variable", ["ANDROID_HOME", "ANDROID_SDK_ROOT"])
    def test_keeps_android_sdk_in_env(self, app, home, monkeypatch, variable):
        """Flet's Android SDK is kept while an Android variable points to it."""
        android = _android_sdk(home)
        monkeypatch.setenv(variable, str(android))

        assert _clean(app, "--sdks", "--yes") == 0
        assert android.exists()

    def test_keeps_android_studio_sdk(self, app, home, monkeypatch):
        """Flet's Android SDK dir is kept when it is also Android Studio's SDK."""
        android = _android_sdk(home)
        monkeypatch.setattr(
            AndroidSDK, "studio_android_home_dir", staticmethod(lambda: android)
        )

        assert _clean(app, "--sdks", "--yes") == 0
        assert android.exists()

    def test_ignores_android_dir_without_sdk(self, app, home):
        """`~/Android/sdk` without the SDK's `cmdline-tools` is left alone."""
        notes = _write(home / "Android" / "sdk" / "notes.txt")

        assert _clean(app, "--sdks", "--yes") == 0
        assert notes.exists()

    @pytest.mark.parametrize(
        "tool",
        [("platform-tools",), ("cmdline-tools", ANDROID_CMDLINE_TOOLS_VERSION, "bin")],
    )
    def test_keeps_android_sdk_whose_tools_are_on_path(
        self, app, home, monkeypatch, tool
    ):
        """The Android SDK is kept while the `adb` or `sdkmanager` in use is in it."""
        android = _android_sdk(home)
        monkeypatch.setenv("PATH", str(android.joinpath(*tool)))

        assert _clean(app, "--sdks", "--yes") == 0
        assert android.exists()

    def test_leaves_cache_alone(self, app, home):
        """`--sdks` alone doesn't touch the build cache."""
        cache = _cache(home)
        _flutter_sdk(home)

        assert _clean(app, "--sdks", "--yes") == 0
        assert cache.exists()


class TestUnused:
    """`--unused` keeps what the installed Flet uses."""

    FLET_VERSION = "1.2.0"
    RELEASE = "20990101"

    @pytest.fixture(autouse=True)
    def flet_version(self, monkeypatch):
        """Pin the installed Flet version and the python-build release date."""
        monkeypatch.setattr("flet.version.flet_version", self.FLET_VERSION)
        monkeypatch.setenv("FLET_PYTHON_BUILD_RELEASE_DATE", self.RELEASE)

    def _manifest(self, home: Path) -> None:
        """Cache the python-build manifest of the pinned release."""
        manifest = {
            "release": self.RELEASE,
            "dart_bridge_version": "1.11.0",
            "pythons": {
                "3.14": {
                    "full_version": "3.14.10",
                    "pyodide_version": "314.0.7",
                    "standalone_release_date": "20261026",
                }
            },
        }
        _write(
            home / ".flet" / "cache" / "python-build" / f"manifest-{self.RELEASE}.json",
            json.dumps(manifest),
        )

    def test_sdks_keeps_the_sdks_this_flet_uses(self, app, home):
        """Older Flutter SDKs and JDKs go; the current ones and Android stay."""
        old = _flutter_sdk(home, OLD_FLUTTER_VERSION)
        current = _flutter_sdk(home)
        temp = _write(home / "flutter" / f"{FLUTTER_VERSION}_temp" / "f").parent
        old_jdk = _write(home / "java" / "17.0.13+11" / "bin" / "java").parents[1]
        jdk = _jdk()
        android = _android_sdk(home)

        assert _clean(app, "--sdks", "--unused", "--yes") == 0
        for path in (old, temp, old_jdk):
            assert not path.exists(), path
        for path in (current, jdk, android):
            assert path.exists(), path

    @pytest.mark.parametrize("version", ["", "0"])
    def test_sdks_keeps_flutter_sdks_of_unknown_version(
        self, app, home, monkeypatch, version
    ):
        """Every Flutter SDK is kept when the Flutter version Flet uses is unknown.

        `flet.version` reports an unknown version as `"0"`.
        """
        monkeypatch.setattr("flet.version.flutter_version", version)
        old = _flutter_sdk(home, OLD_FLUTTER_VERSION)
        current = _flutter_sdk(home)

        assert _clean(app, "--sdks", "--unused", "--yes") == 0
        assert old.exists()
        assert current.exists()

    def test_cache_keeps_the_downloads_this_flet_uses(self, app, home):
        """Cached downloads and clients of other versions go; the current ones stay."""
        self._manifest(home)
        cache = home / ".flet" / "cache"
        clients = home / ".flet" / "client"
        kept = [
            cache / "build-template" / "v1.2.0",
            cache / "python-build" / f"manifest-{self.RELEASE}.json",
            cache / "python-build" / "v3.14.10",
            cache / "python-build" / f"v3.14.10-{self.RELEASE}",
            cache / "pyodide" / "314.0.7",
            cache / "python-build-standalone" / "20261026",
            cache / "dart-bridge" / "v1.11.0",
            # The Rive engine version comes from each app, so it's unknown here.
            cache / "rive_native" / "44.0.0",
            clients / "flet-desktop-full-1.2.0",
            clients / "flet-desktop-full-1.2.0-0a1b2c3d",
            clients / "flet-desktop-light-ubuntu-1.2.0",
        ]
        deleted = [
            cache / "build-template" / "v1.1.0",
            cache / "python-build" / "manifest-20200101.json",
            cache / "python-build" / "v3.14.7-20200101",
            cache / "pyodide" / "0.27.0",
            cache / "python-build-standalone" / "20200101",
            cache / "dart-bridge" / "v1.10.0",
            clients / "flet-desktop-full-1.1.4",
            clients / "flet-desktop-full-1.2.0.dev1",
            home / ".flet" / "bin",
        ]
        for path in kept[2:] + deleted:
            _write(path / "f")
        _write(kept[0] / "f")

        assert _clean(app, "--cache", "--unused", "--yes") == 0
        for path in kept:
            assert path.exists(), path
        for path in deleted:
            assert not path.exists(), path

    def test_cache_keeps_current_client_being_extracted(self, app, home):
        """The current client's extraction dir (`.{8 random}` suffix) is kept."""
        clients = home / ".flet" / "client"
        extracting = _write(clients / "flet-desktop-full-1.2.0.a1B2c3D4" / "f")

        assert _clean(app, "--cache", "--unused", "--yes") == 0
        assert extracting.exists()

    def test_cache_keeps_manifest_named_by_env(self, app, home, monkeypatch):
        """The manifest `FLET_PYTHON_BUILD_MANIFEST` names stays, whatever its name."""
        manifest = home / ".flet" / "cache" / "python-build" / "manifest.json"
        content = {"release": self.RELEASE, "dart_bridge_version": "1", "pythons": {}}
        _write(manifest, json.dumps(content))
        monkeypatch.setenv("FLET_PYTHON_BUILD_MANIFEST", str(manifest))

        assert _clean(app, "--cache", "--unused", "--yes") == 0
        assert manifest.exists()

    def test_cache_keeps_python_downloads_without_manifest(self, app, home):
        """Without a cached manifest, the Python and dart-bridge downloads stay."""
        cache = home / ".flet" / "cache"
        kept = [
            _write(cache / name / "v0" / "f")
            for name in (
                "python-build",
                "pyodide",
                "python-build-standalone",
                "dart-bridge",
            )
        ]
        old_template = _write(cache / "build-template" / "v1.1.0" / "f")

        assert _clean(app, "--cache", "--unused", "--yes") == 0
        assert all(path.exists() for path in kept)
        assert not old_template.exists()

    def test_alone_cleans_cache_and_sdks_but_keeps_build_dir(self, app, home):
        """`--unused` alone applies to the cache and the SDKs, and keeps `build`."""
        build = _flet_build_dir(app)
        old = _flutter_sdk(home, OLD_FLUTTER_VERSION)
        old_template = _write(
            home / ".flet" / "cache" / "build-template" / "v1.1.0" / "f"
        )

        assert _clean(app, "--unused", "--yes") == 0
        assert build.exists()
        assert not old.exists()
        assert not old_template.exists()


class TestConfirmation:
    """`--cache`/`--sdks` show what they would delete and ask first."""

    @pytest.mark.parametrize("extra", [[], ["--yes"]])
    def test_dry_run_deletes_nothing(self, app, home, extra):
        """`--dry-run` deletes nothing, even with `--yes`."""
        build_dir = _flet_build_dir(app)
        cache = _cache(home)
        sdk = _flutter_sdk(home)

        assert _clean(app, "--cache", "--sdks", "--dry-run", *extra) == 0
        assert build_dir.exists()
        assert cache.exists()
        assert sdk.exists()

    def test_requires_yes_without_terminal(self, app, home, monkeypatch):
        """Without a terminal and without `--yes`, nothing is deleted (exit 1)."""
        cache = _cache(home)
        monkeypatch.setattr(sys.stdin, "isatty", lambda: False)

        assert _clean(app, "--cache") == 1
        assert cache.exists()

    @pytest.mark.parametrize("answer", [True, False])
    def test_prompt_decides(self, app, home, monkeypatch, answer):
        """The answer to the confirmation prompt decides whether anything goes."""
        cache = _cache(home)
        monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
        monkeypatch.setattr(
            "flet_cli.commands.clean.Confirm.ask", lambda *args, **kwargs: answer
        )

        assert _clean(app, "--cache") == 0
        assert cache.exists() is not answer


class TestSafety:
    """Failures, symbolic links and protected dirs."""

    def test_continues_after_a_failure(self, app, home, monkeypatch):
        """A dir that can't be deleted doesn't stop the others; exit code 1."""
        client = _write(home / ".flet" / "client" / "flet-desktop-full-1.0.0" / "f")
        cache = _cache(home)

        def fail_on_client(path):
            if path.name == "client":
                raise PermissionError("in use")
            remove_path(path)

        monkeypatch.setattr("flet_cli.commands.clean.remove_path", fail_on_client)

        assert _clean(app, "--cache", "--yes") == 1
        assert client.exists()
        assert not cache.exists()

    def test_unused_keeps_symlinked_cache_and_its_contents(self, app, home, tmp_path):
        """`--unused` doesn't list entries through a linked `~/.flet/cache`."""
        elsewhere = _write(tmp_path / "elsewhere" / "build-template" / "v0" / "f")
        (home / ".flet").mkdir()
        _symlink(home / ".flet" / "cache", tmp_path / "elsewhere")

        assert _clean(app, "--cache", "--unused", "--yes") == 0
        assert elsewhere.exists()

    def test_dotdot_cache_dir_through_link_is_not_the_default(
        self, app, home, tmp_path, monkeypatch
    ):
        """`~/.flet/link/../cache` isn't taken for `~/.flet/cache` by its spelling."""
        (tmp_path / "elsewhere" / "child").mkdir(parents=True)
        (home / ".flet").mkdir()
        _symlink(home / ".flet" / "redirect", tmp_path / "elsewhere" / "child")
        cache_dir = os.path.join(home / ".flet" / "redirect", "..", "cache")
        monkeypatch.setenv("FLET_CACHE_DIR", cache_dir)
        written = _write(Path(cache_dir) / "pyodide" / "314.0.7" / "f")
        keep = _write(home / ".flet" / "cache" / "keep.txt")

        assert _clean(app, "--cache", "--yes") == 0
        assert not written.exists()
        assert keep.exists()

    def test_build_dir_that_is_home_is_kept(self, app, monkeypatch):
        """A `build` dir that is the home directory is never deleted."""
        build = _flet_build_dir(app)
        monkeypatch.setattr(Path, "home", lambda: build)

        assert _clean(app, "--force") == 1
        assert build.exists()

    def test_custom_cache_dir_resolved_as_builds_resolve_it(
        self, app, home, tmp_path, monkeypatch
    ):
        """With a link and `..` in `FLET_CACHE_DIR`, the dir builds write to goes.

        POSIX follows the link before `..`, Windows applies `..` first.
        """
        (tmp_path / "shared" / "cache").mkdir(parents=True)
        (tmp_path / "links").mkdir()
        _symlink(tmp_path / "links" / "cache", tmp_path / "shared" / "cache")
        cache_dir = os.path.join(tmp_path / "links" / "cache", "..")
        monkeypatch.setenv("FLET_CACHE_DIR", cache_dir)
        written = _write(Path(cache_dir) / "pyodide" / "314.0.7" / "f")
        side = "links" if (tmp_path / "links" / "pyodide").exists() else "shared"
        other = "shared" if side == "links" else "links"
        unrelated = _write(tmp_path / other / "pyodide" / "314.0.7" / "f")

        assert _clean(app, "--cache", "--yes") == 0
        assert not written.exists()
        assert unrelated.exists()

    def test_deletes_cache_inside_build_dir_once(self, app, home, monkeypatch):
        """A cache inside the app's `build` dir goes with it, without errors."""
        _flet_build_dir(app)
        _write(app / "build" / "cache" / "pyodide" / "f")
        monkeypatch.setenv("FLET_CACHE_DIR", str(app / "build" / "cache"))

        assert _clean(app, "--cache", "--yes") == 0
        assert not (app / "build").exists()

    def test_keeps_sdk_named_in_another_case(self, app, home, monkeypatch):
        """On a case-insensitive file system, `JAVA_HOME` in another case keeps it."""
        jdk = _jdk()
        other_case = Path(str(jdk).swapcase())
        if not other_case.exists():
            pytest.skip("the file system is case-sensitive")
        monkeypatch.setenv("JAVA_HOME", str(other_case))

        assert _clean(app, "--sdks", "--yes") == 0
        assert jdk.exists()

    def test_keeps_symlinked_target_and_its_contents(self, app, home, tmp_path):
        """A target that is a symbolic link is kept, and what it points to too."""
        elsewhere = _write(tmp_path / "elsewhere" / "precious.txt")
        (home / ".flet").mkdir()
        _symlink(home / ".flet" / "cache", elsewhere.parent)

        assert _clean(app, "--cache", "--yes") == 0
        assert (home / ".flet" / "cache").is_symlink()
        assert elsewhere.exists()

    def test_does_not_follow_symlinks_inside_targets(self, app, home, tmp_path):
        """A link inside a deleted dir is removed, not what it points to."""
        elsewhere = _write(tmp_path / "elsewhere" / "precious.txt")
        cache = home / ".flet" / "cache"
        cache.mkdir(parents=True)
        _symlink(cache / "link", elsewhere.parent)

        assert _clean(app, "--cache", "--yes") == 0
        assert not cache.exists()
        assert elsewhere.exists()

    @pytest.mark.parametrize("which", ["home", "home's parent", "app", "root"])
    def test_check_protected_keeps(self, app, home, which):
        """The home dir, its parents, the app dir and the root are never deleted."""
        path = {
            "home": home,
            "home's parent": home.parent,
            "app": app,
            "root": Path(home.anchor),
        }[which]
        target = CleanTarget("x", path, "cache")

        check_protected(target, app)

        assert target.keep_reason == "protected directory"

    def test_check_protected_allows_cache(self, app, home):
        """A dir inside the home dir that holds neither home nor app may go."""
        target = CleanTarget("x", home / ".flet" / "cache", "cache")

        check_protected(target, app)

        assert target.keep_reason is None


class TestRemovePath:
    """`remove_path` deletes what plain `shutil.rmtree` can't."""

    @pytest.mark.skipif(os.name == "nt", reason="POSIX permissions")
    def test_never_changes_what_a_link_points_to(self, tmp_path):
        """A link in a read-only dir is deleted without changing its target."""
        if os.geteuid() == 0:
            pytest.skip("root ignores permissions")
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        elsewhere.chmod(0o755)
        sub = tmp_path / "tree" / "sub"
        sub.mkdir(parents=True)
        _symlink(sub / "link", elsewhere)
        sub.chmod(stat.S_IREAD | stat.S_IEXEC)

        remove_path(tmp_path / "tree")

        assert not (tmp_path / "tree").exists()
        assert stat.S_IMODE(elsewhere.stat().st_mode) == 0o755

    def test_deletes_read_only_entries(self, tmp_path):
        """Read-only files, and on POSIX read-only dirs, are deleted."""
        tree = tmp_path / "tree"
        read_only = _write(tree / "sub" / "file.jsa")
        read_only.chmod(stat.S_IREAD)
        if os.name != "nt":
            (tree / "sub").chmod(stat.S_IREAD | stat.S_IEXEC)

        remove_path(tree)

        assert not tree.exists()

    def test_deletes_a_file(self, tmp_path):
        """A file target, like a leftover Flutter archive, is deleted."""
        archive = _write(tmp_path / "flutter.tar.xz")

        remove_path(archive)

        assert not archive.exists()


class TestSizes:
    """Sizes in the summary table."""

    def test_dir_size_counts_files_not_link_targets(self, tmp_path):
        """Files count by size; a symbolic link doesn't add what it points to."""
        _write(tmp_path / "dir" / "a", "x" * 100)
        _write(tmp_path / "dir" / "sub" / "b", "x" * 50)
        _write(tmp_path / "big" / "c", "x" * 10_000)
        _symlink(tmp_path / "dir" / "link", tmp_path / "big")

        assert 150 <= dir_size(tmp_path / "dir") < 10_000

    def test_dir_size_of_a_file(self, tmp_path):
        """A file's size is its own size."""
        assert dir_size(_write(tmp_path / "f", "x" * 42)) == 42

    @pytest.mark.parametrize(
        "size, expected",
        [
            (0, "0 B"),
            (1023, "1023 B"),
            (1024, "1.0 KB"),
            (5 * 1024**2, "5.0 MB"),
            (3 * 1024**3, "3.0 GB"),
            (2048 * 1024**3, "2048.0 GB"),
        ],
    )
    def test_format_size(self, size, expected):
        """Sizes use 1024-based units up to GB."""
        assert format_size(size) == expected
