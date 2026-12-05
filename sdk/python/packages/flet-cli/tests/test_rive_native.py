"""The Rive engine is served from the app's own server (flet-dev/flet#7071)."""

import base64
import hashlib
import io
import json
import tarfile
from pathlib import Path

import pytest

from flet_cli.utils import rive_native
from flet_cli.utils.template_cache import DOWNLOAD_TIMEOUT_SECONDS

VERSION = "44.0.0"
METADATA_URL = f"https://registry.npmjs.org/@rive-app/flutter-native-wasm/{VERSION}"
TARBALL_URL = (
    "https://registry.npmjs.org/@rive-app/flutter-native-wasm/-/"
    f"flutter-native-wasm-{VERSION}.tgz"
)
ENGINE_FILES = (
    "wasm/rive_native.js",
    "wasm/rive_native.wasm",
    "wasm_compatibility/rive_native.js",
    "wasm_compatibility/rive_native.wasm",
)


def _rive_native_package(root: Path, version: str = VERSION) -> Path:
    src = root / "lib" / "src"
    src.mkdir(parents=True)
    (src / "wasm_version.dart").write_text(f"const wasmVersion = '{version}';\n")
    return root


def _package_config(flutter_dir: Path, *packages: dict) -> None:
    dart_tool = flutter_dir / ".dart_tool"
    dart_tool.mkdir(parents=True, exist_ok=True)
    (dart_tool / "package_config.json").write_text(
        json.dumps({"configVersion": 2, "packages": list(packages)})
    )


class TestRiveEngineVersion:
    def test_reads_the_version_of_a_pub_cache_package(self, tmp_path):
        root = _rive_native_package(tmp_path / "pub-cache" / "rive_native-0.1.11")
        _package_config(
            tmp_path / "flutter",
            {"name": "flutter", "rootUri": "file:///sdk/flutter"},
            {"name": "rive_native", "rootUri": root.as_uri()},
        )

        assert rive_native.rive_native_wasm_version(tmp_path / "flutter") == VERSION

    def test_reads_the_version_of_a_path_dependency(self, tmp_path):
        _rive_native_package(tmp_path / "rive_native", version="45.1.0")
        # pub writes path dependencies relative to `.dart_tool/`
        _package_config(
            tmp_path / "flutter",
            {"name": "rive_native", "rootUri": "../../rive_native"},
        )

        assert rive_native.rive_native_wasm_version(tmp_path / "flutter") == "45.1.0"

    def test_none_when_the_app_does_not_use_rive(self, tmp_path):
        _package_config(
            tmp_path / "flutter",
            {"name": "flutter", "rootUri": "file:///sdk/flutter"},
        )

        assert rive_native.rive_native_wasm_version(tmp_path / "flutter") is None

    def test_none_before_packages_are_resolved(self, tmp_path):
        assert rive_native.rive_native_wasm_version(tmp_path / "flutter") is None


def _npm_tarball() -> bytes:
    """A tarball laid out like `@rive-app/flutter-native-wasm` on npm."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tf:
        for name in ("package.json", "README.md", *ENGINE_FILES):
            data = f"contents of {name}".encode()
            info = tarfile.TarInfo(f"package/{name}")
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _integrity(data: bytes) -> str:
    return "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()


class FakeNpm:
    """Stands in for registry.npmjs.org."""

    def __init__(self):
        self.tarball = _npm_tarball()
        self.integrity = _integrity(self.tarball)
        self.requests: list[str] = []
        self.while_downloading_tarball = None
        """Called once, mid-download, to let another build run meanwhile."""

    def fetch(self, url: str) -> bytes:
        self.requests.append(url)
        if url == METADATA_URL:
            dist = {"tarball": TARBALL_URL, "integrity": self.integrity}
            return json.dumps({"version": VERSION, "dist": dist}).encode()
        if url == TARBALL_URL:
            if self.while_downloading_tarball:
                other_build, self.while_downloading_tarball = (
                    self.while_downloading_tarball,
                    None,
                )
                other_build()
            return self.tarball
        raise OSError(f"404 Not Found: {url}")


@pytest.fixture
def npm(monkeypatch, tmp_path):
    fake = FakeNpm()
    monkeypatch.setattr(rive_native, "_fetch", fake.fetch)
    monkeypatch.setenv("FLET_CACHE_DIR", str(tmp_path / "cache"))
    return fake


class TestEnsureRiveEngine:
    def test_copies_both_engine_builds(self, npm, tmp_path):
        dest = tmp_path / "web" / "rive_native"

        rive_native.ensure_rive_native(VERSION, dest)

        for name in ENGINE_FILES:
            assert (dest / name).read_text() == f"contents of {name}"
        assert sorted(p.name for p in dest.iterdir()) == ["wasm", "wasm_compatibility"]

    def test_rejects_a_tarball_that_does_not_match_its_checksum(self, npm, tmp_path):
        npm.integrity = _integrity(b"the tarball npm published")
        dest = tmp_path / "web" / "rive_native"

        with pytest.raises(rive_native.RiveEngineError, match=TARBALL_URL):
            rive_native.ensure_rive_native(VERSION, dest)

        assert not dest.exists()

    def test_rejects_a_weaker_checksum_than_sha512(self, npm, tmp_path):
        npm.integrity = (
            "sha1-" + base64.b64encode(hashlib.sha1(npm.tarball).digest()).decode()
        )

        with pytest.raises(rive_native.RiveEngineError, match="sha512"):
            rive_native.ensure_rive_native(VERSION, tmp_path / "rive_native")

    def test_later_builds_reuse_the_cache_without_the_network(self, npm, tmp_path):
        rive_native.ensure_rive_native(VERSION, tmp_path / "first")
        npm.requests.clear()

        rive_native.ensure_rive_native(VERSION, tmp_path / "second")

        assert npm.requests == []
        for name in ENGINE_FILES:
            assert (tmp_path / "second" / name).read_text() == f"contents of {name}"

    def test_a_failed_download_names_the_url(self, npm, tmp_path):
        missing = "0.0.0"
        url = f"https://registry.npmjs.org/@rive-app/flutter-native-wasm/{missing}"

        with pytest.raises(rive_native.RiveEngineError, match=url):
            rive_native.ensure_rive_native(missing, tmp_path / "rive_native")

        # A later build retries instead of using a broken cache entry.
        assert not (tmp_path / "cache" / "rive_native" / missing).exists()

    def test_a_build_that_loses_the_download_race_reuses_the_winners_engine(
        self, npm, tmp_path
    ):
        # Two builds start with an empty cache; the other one finishes its
        # download and fills the cache while this one is still downloading.
        npm.while_downloading_tarball = lambda: rive_native.ensure_rive_native(
            VERSION, tmp_path / "other" / "rive_native"
        )
        dest = tmp_path / "web" / "rive_native"

        rive_native.ensure_rive_native(VERSION, dest)

        for name in ENGINE_FILES:
            assert (dest / name).read_text() == f"contents of {name}"
            assert (tmp_path / "other" / "rive_native" / name).is_file()


class TestFetch:
    def test_downloads_time_out(self, monkeypatch):
        # A registry or proxy that accepts the connection and then stops
        # responding must not leave the build waiting forever.
        timeouts = []

        def urlopen(url, timeout=None):
            timeouts.append(timeout)
            return io.BytesIO(b"{}")

        monkeypatch.setattr(rive_native.urllib.request, "urlopen", urlopen)

        assert rive_native._fetch(METADATA_URL) == b"{}"
        assert timeouts == [DOWNLOAD_TIMEOUT_SECONDS]
