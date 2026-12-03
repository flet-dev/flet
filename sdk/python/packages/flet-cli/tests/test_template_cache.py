import http.server
import io
import threading
import zipfile

import pytest

from flet_cli.utils import template_cache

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


@pytest.fixture(autouse=True)
def cache_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_CACHE_DIR", str(tmp_path))
    return tmp_path


class TestGetCachedTemplateZip:
    """`get_cached_template_zip` caches only real zip archives."""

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
