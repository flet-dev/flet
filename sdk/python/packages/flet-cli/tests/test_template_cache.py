"""The Flet cache root, its `CACHEDIR.TAG`, and the cached build template."""

import http.server
import io
import threading
import zipfile
from pathlib import Path

import pytest

from flet_cli.utils import template_cache
from flet_cli.utils.template_cache import CACHEDIR_TAG, ensure_cache_root

INTERSTITIAL = (
    b"<html><body><h1>Authentication Required</h1>"
    b"<p>Sign in to access this resource.</p></body></html>"
)


def make_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("cookiecutter.json", "{}")
    return buffer.getvalue()


class Server:
    """Serves a fixed body and counts how many times it was asked for it."""

    def __init__(self, body, content_type):
        self.hits = 0
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                outer.hits += 1
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self._httpd = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.url = (
            f"http://127.0.0.1:{self._httpd.server_address[1]}"
            "/v1.2.3/flet-build-template.zip"
        )

    def __enter__(self):
        threading.Thread(target=self._httpd.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._httpd.shutdown()


class TestGetCachedTemplateZip:
    """`get_cached_template_zip` caches only real zip archives."""

    @pytest.fixture(autouse=True)
    def cache_dir(self, tmp_path, monkeypatch):
        """Use a fresh `FLET_CACHE_DIR` under `tmp_path`."""
        monkeypatch.setenv("FLET_CACHE_DIR", str(tmp_path))
        return tmp_path

    def test_downloads_and_caches_a_real_zip(self):
        """A valid archive is stored once and reused without re-fetching."""
        with Server(make_zip(), "application/zip") as server:
            first = template_cache.get_cached_template_zip(server.url, "1.2.3")
            second = template_cache.get_cached_template_zip(server.url, "1.2.3")

        assert first == second
        assert zipfile.is_zipfile(first)
        assert server.hits == 1

    def test_rejects_a_proxy_interstitial_instead_of_caching_it(self):
        """An HTML sign-in page served as 200 must not become the build template."""
        with Server(INTERSTITIAL, "text/html") as server:
            with pytest.raises(ValueError, match="not a zip archive"):
                template_cache.get_cached_template_zip(server.url, "1.2.3")

            cached = (
                template_cache.get_cache_root()
                / "build-template"
                / "v1.2.3"
                / "flet-build-template.zip"
            )
            assert not cached.exists()

    def test_recovers_from_an_already_poisoned_cache(self, cache_dir):
        """A cache poisoned by an older version is replaced, not trusted."""
        cached = cache_dir / "build-template" / "v1.2.3" / "flet-build-template.zip"
        cached.parent.mkdir(parents=True)
        cached.write_bytes(INTERSTITIAL)

        with Server(make_zip(), "application/zip") as server:
            result = template_cache.get_cached_template_zip(server.url, "1.2.3")
            assert server.hits == 1

        assert zipfile.is_zipfile(result)

    def test_concurrent_downloads_do_not_share_a_temporary_file(
        self, cache_dir, monkeypatch
    ):
        """Two builds that download at once both get the template.

        Each download waits just before it replaces the cache entry until the
        other one gets there too.
        """
        both_downloaded = threading.Barrier(2, timeout=10)
        replace = template_cache.os.replace

        waited = set()

        def replace_after_both_downloaded(src, dst):
            if threading.get_ident() not in waited:
                waited.add(threading.get_ident())
                both_downloaded.wait()
            replace(src, dst)

        monkeypatch.setattr(template_cache.os, "replace", replace_after_both_downloaded)
        results, errors = [], []

        def build():
            try:
                results.append(
                    template_cache.get_cached_template_zip(server.url, "1.2.3")
                )
            except Exception as e:
                errors.append(e)

        with Server(make_zip(), "application/zip") as server:
            builds = [threading.Thread(target=build) for _ in range(2)]
            for thread in builds:
                thread.start()
            for thread in builds:
                thread.join(timeout=20)

        assert errors == []
        assert len(results) == 2
        assert all(zipfile.is_zipfile(result) for result in results)
        entry_dir = cache_dir / "build-template" / "v1.2.3"
        assert [p.name for p in entry_dir.iterdir()] == ["flet-build-template.zip"]


SIGNATURE = "Signature: 8a477f597d28d172789f06886806bc55"


class TestCacheDirTag:
    """`ensure_cache_root()` tags the cache root for backup tools."""

    @pytest.fixture(autouse=True)
    def home(self, tmp_path, monkeypatch):
        """Point the home directory at `tmp_path` and unset `FLET_CACHE_DIR`."""
        home_dir = tmp_path / "home"
        home_dir.mkdir()
        monkeypatch.setattr(Path, "home", lambda: home_dir)
        monkeypatch.delenv("FLET_CACHE_DIR", raising=False)
        return home_dir

    def test_tags_default_cache_root(self, home):
        """The default `~/.flet/cache` is created with a tag."""
        root = ensure_cache_root()

        assert root == home / ".flet" / "cache"
        assert (root / CACHEDIR_TAG).read_text().startswith(SIGNATURE)

    def test_tags_existing_default_cache_root(self, home):
        """An existing `~/.flet/cache`, as left by an older Flet, is tagged."""
        root = home / ".flet" / "cache"
        (root / "pyodide").mkdir(parents=True)

        ensure_cache_root()

        assert (root / CACHEDIR_TAG).read_text().startswith(SIGNATURE)

    def test_never_tags_through_a_linked_default_cache_root(self, home, tmp_path):
        """A `~/.flet/cache` that links elsewhere is not tagged."""
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        (home / ".flet").mkdir()
        try:
            (home / ".flet" / "cache").symlink_to(elsewhere, target_is_directory=True)
        except OSError:
            pytest.skip("symbolic links are not available")

        ensure_cache_root()

        assert not (elsewhere / CACHEDIR_TAG).exists()

    @pytest.mark.parametrize("existing", [False, True], ids=["created", "existing"])
    def test_never_tags_through_a_linked_flet_dir(self, home, tmp_path, existing):
        """With `~/.flet` linked elsewhere, the cache in it is not tagged."""
        shared = tmp_path / "shared"
        shared.mkdir()
        if existing:
            (shared / "cache").mkdir()
        try:
            (home / ".flet").symlink_to(shared, target_is_directory=True)
        except OSError:
            pytest.skip("symbolic links are not available")

        ensure_cache_root()

        assert (shared / "cache").is_dir()
        assert not (shared / "cache" / CACHEDIR_TAG).exists()

    def test_tags_custom_cache_root_flet_creates(self, tmp_path, monkeypatch):
        """A custom `FLET_CACHE_DIR` that Flet creates is tagged."""
        root = tmp_path / "custom" / "cache"
        monkeypatch.setenv("FLET_CACHE_DIR", str(root))

        assert ensure_cache_root() == root
        assert (root / CACHEDIR_TAG).read_text().startswith(SIGNATURE)

    def test_keeps_existing_custom_cache_root_untagged(self, tmp_path, monkeypatch):
        """A custom `FLET_CACHE_DIR` that already exists is not tagged."""
        root = tmp_path / "shared"
        root.mkdir()
        monkeypatch.setenv("FLET_CACHE_DIR", str(root))

        ensure_cache_root()

        assert not (root / CACHEDIR_TAG).exists()

    def test_keeps_existing_tag(self, home):
        """A tag that is already there is left as it is."""
        root = home / ".flet" / "cache"
        root.mkdir(parents=True)
        (root / CACHEDIR_TAG).write_text("custom\n")

        ensure_cache_root()

        assert (root / CACHEDIR_TAG).read_text() == "custom\n"
