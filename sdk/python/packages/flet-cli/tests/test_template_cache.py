"""The Flet cache root and its `CACHEDIR.TAG`."""

from pathlib import Path

import pytest

from flet_cli.utils.template_cache import CACHEDIR_TAG, ensure_cache_root

SIGNATURE = "Signature: 8a477f597d28d172789f06886806bc55"


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """Point the home directory at `tmp_path` and unset `FLET_CACHE_DIR`."""
    home_dir = tmp_path / "home"
    home_dir.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home_dir)
    monkeypatch.delenv("FLET_CACHE_DIR", raising=False)
    return home_dir


class TestCacheDirTag:
    """`ensure_cache_root()` tags the cache root for backup tools."""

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
