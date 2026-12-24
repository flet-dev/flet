import io
import os
import stat
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

from flet.utils import (
    files,
    is_within_directory,
    rmtree,
    safe_tar_extractall,
    safe_zip_extractall,
)


def test_rmtree_removes_readonly_files():
    temp_dir = tempfile.mkdtemp()
    sub_dir = os.path.join(temp_dir, "subdir")
    os.makedirs(sub_dir)

    readonly_file = os.path.join(sub_dir, "readonly.idx")
    with open(readonly_file, "w") as fp:
        fp.write("index-data")

    # Set file to read-only (which fails on Windows with standard shutil.rmtree)
    os.chmod(readonly_file, stat.S_IREAD)

    rmtree(temp_dir)
    assert not os.path.exists(temp_dir)


def test_rmtree_nonexistent_directory():
    # Should not raise exception
    nonexistent = os.path.join(tempfile.gettempdir(), "nonexistent_dir_12345")
    rmtree(nonexistent)


def test_rmtree_raises_permission_error_when_deletion_fails():
    temp_dir = tempfile.mkdtemp()
    test_file = os.path.join(temp_dir, "locked.txt")
    with open(test_file, "w") as fp:
        fp.write("locked")

    try:
        with (
            patch("os.unlink", side_effect=PermissionError("File locked")),
            pytest.raises(PermissionError),
        ):
            rmtree(temp_dir)
    finally:
        if os.path.exists(temp_dir):
            rmtree(temp_dir, ignore_errors=True)


def test_rmtree_ignore_errors_when_deletion_fails():
    temp_dir = tempfile.mkdtemp()
    test_file = os.path.join(temp_dir, "locked.txt")
    with open(test_file, "w") as fp:
        fp.write("locked")

    try:
        with patch("os.unlink", side_effect=PermissionError("File locked")):
            rmtree(temp_dir, ignore_errors=True)
    finally:
        if os.path.exists(temp_dir):
            import shutil

            shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-specific file locking")
def test_rmtree_raises_permission_error_on_locked_file_windows():
    temp_dir = tempfile.mkdtemp()
    test_file = os.path.join(temp_dir, "locked.txt")
    with open(test_file, "w") as fp:
        fp.write("locked")

    # On Windows, keeping an open handle locks the file from deletion
    with open(test_file), pytest.raises(PermissionError):
        rmtree(temp_dir)

    if os.path.exists(temp_dir):
        rmtree(temp_dir, ignore_errors=True)


class TestIsWithinDirectory:
    """Tests for :func:`flet.utils.is_within_directory`."""

    def test_accepts_directory_itself_and_nested_paths(self, tmp_path):
        """The directory and paths under it are within it."""
        assert is_within_directory(tmp_path, tmp_path) is True
        assert is_within_directory(tmp_path, tmp_path / "a" / "b.txt") is True

    @pytest.mark.parametrize("sibling", ["app_evil/file.txt", "app2", "application"])
    def test_rejects_sibling_sharing_name_prefix(self, tmp_path, sibling):
        """A sibling whose name starts with the directory's name is outside it."""
        assert is_within_directory(tmp_path / "app", tmp_path / sibling) is False

    def test_rejects_parent_traversal(self, tmp_path):
        """A path that climbs out with `..` is outside the directory."""
        assert is_within_directory(tmp_path / "app", tmp_path / "app/../x") is False

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
    def test_resolves_symlinks(self, tmp_path):
        """A path through a symlink to outside the directory is outside it."""
        base = tmp_path / "app"
        outside = tmp_path / "outside"
        base.mkdir()
        outside.mkdir()
        (base / "escape").symlink_to(outside)

        assert is_within_directory(base, base / "escape" / "secret.txt") is False

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
    def test_resolves_symlink_before_parent_component(self, tmp_path):
        """A `..` after a symlink resolves against the link target, not lexically."""
        base = tmp_path / "app"
        shared_docs = tmp_path / "shared" / "docs"
        base.mkdir()
        shared_docs.mkdir(parents=True)
        (base / "docs").symlink_to(shared_docs)

        assert is_within_directory(base, base / "docs" / ".." / "notes") is False


def _file(name, data=b"x"):
    """Returns a regular-file tar entry named `name` holding `data`."""
    info = tarfile.TarInfo(name)
    info.size = len(data)
    return info, data


def _dir(name):
    """Returns a directory tar entry named `name`."""
    info = tarfile.TarInfo(name)
    info.type = tarfile.DIRTYPE
    info.mode = 0o755
    return info, None


def _link(link_type, name, target):
    """Returns a symlink or hardlink tar entry named `name` pointing to `target`."""
    info = tarfile.TarInfo(name)
    info.type = link_type
    info.linkname = target
    return info, None


def _symlink(name, target):
    """Returns a symlink tar entry named `name` pointing to `target`."""
    return _link(tarfile.SYMTYPE, name, target)


def _hardlink(name, target):
    """Returns a hardlink tar entry named `name` pointing to member `target`."""
    return _link(tarfile.LNKTYPE, name, target)


def _special(name, member_type):
    """Returns a tar entry named `name` of `member_type`, such as a FIFO."""
    info = tarfile.TarInfo(name)
    info.type = member_type
    return info, None


def _make_tar(path, entries):
    """Writes a tar archive at `path` with the `(TarInfo, data)` `entries`."""
    with tarfile.open(path, "w") as tf:
        for info, data in entries:
            tf.addfile(info, io.BytesIO(data) if data is not None else None)


@pytest.fixture(
    params=[
        pytest.param(True, id="data-filter"),
        pytest.param(False, id="no-filter"),
    ]
)
def data_filter(request, monkeypatch):
    """Runs a test with the `data` extraction filter, then without any filter."""
    supported = hasattr(tarfile, "data_filter")
    if request.param and not supported:
        pytest.skip("this Python has no tar extraction filters")
    if not request.param:
        monkeypatch.setattr(
            files,
            "_tar_data_filter",
            lambda: tarfile.fully_trusted_filter if supported else None,
        )
    return request.param


@pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
@pytest.mark.usefixtures("data_filter")
class TestSafeTarExtractall:
    """Tests for :func:`flet.utils.safe_tar_extractall`."""

    def _extract(self, tmp_path, entries, members=None, extraction_filter=None):
        """Archives `entries` and extracts them into `tmp_path / "out"`, with
        `extraction_filter` as the archive's `TarFile.extraction_filter`."""
        arc = tmp_path / "test.tar"
        dest = tmp_path / "out"
        dest.mkdir(exist_ok=True)
        _make_tar(arc, entries)
        with tarfile.open(arc) as tf:
            if extraction_filter is not None:
                tf.extraction_filter = extraction_filter
            chosen = members(tf) if members else None
            safe_tar_extractall(tf, dest, chosen)
        return dest

    def test_extracts_files_and_internal_links(self, tmp_path):
        """Files, directories and links that stay inside are extracted."""
        dest = self._extract(
            tmp_path,
            [
                _dir("Framework"),
                _file("Framework/Versions/A/lib.dylib", b"dylib"),
                _symlink("Framework/Versions/Current", "A"),
                _symlink("Framework/lib.dylib", "Versions/Current/lib.dylib"),
                _symlink("Framework/bin/tool", "../Versions/A/lib.dylib"),
                _hardlink("copy.dylib", "Framework/Versions/A/lib.dylib"),
            ],
        )

        assert (dest / "Framework/lib.dylib").read_bytes() == b"dylib"
        assert (dest / "Framework/bin/tool").read_bytes() == b"dylib"
        assert (dest / "copy.dylib").read_bytes() == b"dylib"

    def test_writes_through_internal_symlink(self, tmp_path):
        """A member under a symlink that stays inside is extracted through it."""
        dest = self._extract(
            tmp_path,
            [_dir("real"), _symlink("alias", "real"), _file("alias/f.txt", b"ok")],
        )

        assert (dest / "real/f.txt").read_bytes() == b"ok"

    def test_extracts_internal_forward_reference_symlink(self, tmp_path):
        """A forward-referencing symlink that resolves inside root is allowed."""
        dest = self._extract(
            tmp_path,
            [
                _dir("Framework"),
                _symlink("Framework/lib.dylib", "Versions/Current/lib.dylib"),
                _symlink("Framework/Versions/Current", "A"),
                _file("Framework/Versions/A/lib.dylib", b"dylib"),
            ],
        )

        assert (dest / "Framework/lib.dylib").read_bytes() == b"dylib"

    @pytest.mark.parametrize(
        "entries",
        [
            pytest.param([_file("../escaped.txt")], id="parent-traversal"),
            pytest.param([_file("../out_evil/escaped.txt")], id="sibling-prefix"),
            pytest.param([_file("a/../../escaped.txt")], id="inner-traversal"),
            pytest.param([_file("/tmp/escaped.txt")], id="absolute-path"),
            pytest.param([_file("C:escaped.txt")], id="drive-prefix"),
            pytest.param([_file("a\\..\\..\\escaped.txt")], id="backslash"),
            pytest.param(
                [_symlink("sub", "/etc"), _file("sub/passwd")], id="absolute-symlink"
            ),
            pytest.param(
                [_symlink("sub/link", "../../escaped.txt")], id="relative-symlink"
            ),
            pytest.param(
                [_symlink("s", "."), _symlink("l", "s/../escaped.txt")],
                id="symlink-target-through-symlink",
            ),
            pytest.param(
                [
                    _symlink("a/b/c", "../.."),
                    _symlink("a/b/c/d", "../.."),
                    _file("a/b/c/d/escaped.txt"),
                ],
                id="chained-symlinks",
            ),
            pytest.param(
                [_symlink("loop", "loop/x"), _file("loop/f")], id="symlink-loop"
            ),
            pytest.param([_symlink("a", "b"), _symlink("b", "a")], id="two-link-cycle"),
            pytest.param(
                [_symlink("sub/a", "b/../../escaped"), _symlink("sub/b", "..")],
                id="forward-reference-symlink-escape",
            ),
            pytest.param(
                [_symlink("Up", "."), _symlink("l", "up/../escaped.txt")],
                id="symlink-in-other-case",
            ),
            pytest.param(
                [
                    _dir("a/b/c"),
                    _symlink("a/b/c/top", "../../.."),
                    _symlink("l", "a/b/c/top/../escaped.txt"),
                ],
                id="parent-after-symlink-in-target",
            ),
            pytest.param(
                [
                    _dir("a/b/c"),
                    _symlink("a/b/c/top", "../../.."),
                    _symlink("l", "a/b/c/top/../escaped"),
                    _file("l/pwn.txt"),
                ],
                id="parent-after-symlink-in-member-path",
            ),
            pytest.param(
                [
                    _dir("sub/docs"),
                    _symlink("sub/docs/up", "../.."),
                    _symlink("alias", "sub"),
                    _symlink("l", "alias/docs/up/../escaped.txt"),
                ],
                id="parent-after-symlink-reached-through-symlink",
            ),
            pytest.param(
                [
                    _dir("sub/docs"),
                    _symlink("l", "alias/docs/up/../escaped.txt"),
                    _symlink("sub/docs/up", "../.."),
                    _symlink("alias", "sub"),
                ],
                id="parent-after-forward-reference-symlinks",
            ),
            pytest.param(
                [
                    _file("versions/README", b"versions"),
                    _file("README", b"root"),
                    _dir("versions/v1"),
                    _symlink("current", "versions/v1"),
                    _symlink("release-notes", "current/../README"),
                ],
                id="inside-target-changed-by-normpath",
            ),
            pytest.param([_hardlink("hard", "../escaped.txt")], id="hardlink-escape"),
            pytest.param(
                [_symlink("s", "a"), _hardlink("hard", "s")], id="hardlink-to-symlink"
            ),
            pytest.param(
                [_symlink("s", "."), _hardlink("s/../hard", "benign.txt")],
                id="hardlink-name-traversal",
            ),
            pytest.param([_symlink("link", "./a:b")], id="normalized-target-drive"),
            pytest.param(
                [_dir("dir"), _symlink("link", "dir/../C:notes")],
                id="normalized-target-drive-after-parent",
            ),
            pytest.param([_special("pipe", tarfile.FIFOTYPE)], id="fifo"),
            pytest.param([_special("dev", tarfile.CHRTYPE)], id="char-device"),
        ],
    )
    def test_rejects_unsafe_archive_without_writing(self, tmp_path, entries):
        """An unsafe member fails the whole archive before anything is written."""
        with pytest.raises(RuntimeError):
            self._extract(tmp_path, [_file("benign.txt", b"ok"), *entries])

        assert list((tmp_path / "out").iterdir()) == []
        assert not (tmp_path / "escaped.txt").exists()

    def test_keeps_the_members_extraction_filter_drops_out(self, tmp_path):
        """Members the archive's `extraction_filter` drops aren't extracted."""
        if not hasattr(tarfile, "data_filter"):
            pytest.skip("this Python has no tar extraction filters")
        seen = []

        def html_only(member, path):
            """Keeps directories and HTML files."""
            seen.append(member.name)
            return member if member.isdir() or member.name.endswith(".html") else None

        dest = self._extract(
            tmp_path,
            [_dir("site"), _file("site/index.html", b"ok"), _file("site/notes.txt")],
            extraction_filter=html_only,
        )

        assert seen[:3] == ["site", "site/index.html", "site/notes.txt"]
        assert (dest / "site/index.html").read_bytes() == b"ok"
        assert not (dest / "site/notes.txt").exists()

    def test_rejects_extraction_filter_that_renames_without_writing(self, tmp_path):
        """An `extraction_filter` that renames a member fails before writing."""
        if not hasattr(tarfile, "data_filter"):
            pytest.skip("this Python has no tar extraction filters")

        def rename(member, path):
            """Moves every member out of the destination."""
            return member.replace(name=f"../{member.name}")

        with pytest.raises(RuntimeError, match="extraction_filter"):
            self._extract(tmp_path, [_file("benign.txt")], extraction_filter=rename)

        assert list((tmp_path / "out").iterdir()) == []
        assert not (tmp_path / "benign.txt").exists()

    def test_runs_extraction_filter_after_the_members_before(self, tmp_path):
        """`extraction_filter` sees the members extracted before the one it gets."""
        if not hasattr(tarfile, "data_filter"):
            pytest.skip("this Python has no tar extraction filters")

        def keep_first(member, path):
            """Drops a member whose file was already extracted."""
            return None if (Path(path) / member.name).exists() else member

        dest = self._extract(
            tmp_path,
            [_file("index.html", b"first"), _file("index.html", b"second")],
            extraction_filter=keep_first,
        )

        assert (dest / "index.html").read_bytes() == b"first"

    def test_rejects_extraction_filter_that_renames_in_place(self, tmp_path):
        """A member renamed in place by `extraction_filter` fails, the members
        extracted before it are removed, and the archive keeps the member's name,
        so extracting from it again fails too."""
        if not hasattr(tarfile, "data_filter"):
            pytest.skip("this Python has no tar extraction filters")

        def rename(member, path):
            """Renames `b.html` without copying its member."""
            if member.name == "b.html":
                member.name = "renamed.html"
            return member

        arc = tmp_path / "test.tar"
        _make_tar(arc, [_file("a.html", b"ok"), _file("b.html", b"ok")])
        with tarfile.open(arc) as tf:
            tf.extraction_filter = rename
            for attempt in ("first", "retry"):
                dest = tmp_path / attempt
                dest.mkdir()
                with pytest.raises(RuntimeError, match="extraction_filter"):
                    safe_tar_extractall(tf, dest)

                assert list(dest.iterdir()) == []
                assert tf.getnames() == ["a.html", "b.html"]

    def test_preserves_pax_headers_across_extractions(self, tmp_path):
        """A filter that consumes a PAX header skips the same file on retry."""
        if not hasattr(tarfile, "data_filter"):
            pytest.skip("this Python has no tar extraction filters")

        def skip_internal(member, path):
            """Skips files marked as internal in the archive."""
            if member.pax_headers.pop("comment", None) == "internal":
                return None
            return member

        arc = tmp_path / "test.tar"
        info, data = _file("notes.txt")
        info.pax_headers["comment"] = "internal"
        _make_tar(arc, [(info, data), _file("index.html")])
        with tarfile.open(arc) as tf:
            tf.extraction_filter = skip_internal
            for attempt in ("first", "retry"):
                dest = tmp_path / attempt
                safe_tar_extractall(tf, dest)
                assert (dest / "index.html").is_file()
                assert not (dest / "notes.txt").exists()
                assert tf.getmember("notes.txt").pax_headers["comment"] == "internal"

    def test_preserves_filter_output_on_failure(self, tmp_path):
        """Failed extraction removes archive entries and keeps caller files."""
        if not hasattr(tarfile, "data_filter"):
            pytest.skip("this Python has no tar extraction filters")

        def stop(member, path):
            """Records why the filter halted after the first file."""
            if member.name == "stop.html":
                (Path(path) / "site/audit.log").write_text("stopped")
                raise ValueError("stopped")
            return member

        with pytest.raises(ValueError, match="stopped"):
            self._extract(
                tmp_path,
                [_file("site/index.html"), _file("stop.html")],
                extraction_filter=stop,
            )

        assert [p.name for p in (tmp_path / "out/site").iterdir()] == ["audit.log"]
        assert (tmp_path / "out/site/audit.log").read_text() == "stopped"

    def test_preflight_failure_preserves_caller_file(self, tmp_path):
        """Validation leaves alone files created during member selection."""
        dest = tmp_path / "out"

        def chosen_members(tar):
            """Records that member selection ran."""
            (dest / "audit.log").write_text("selected")
            yield from tar.getmembers()

        with pytest.raises(RuntimeError):
            self._extract(tmp_path, [_symlink("link", "./a:b")], members=chosen_members)

        assert [p.name for p in dest.iterdir()] == ["audit.log"]

    def test_accepts_explicit_data_filter(self, tmp_path):
        """Selecting the built-in data filter accepts normal internal links."""
        if not hasattr(tarfile, "data_filter"):
            pytest.skip("this Python has no tar extraction filters")

        dest = self._extract(
            tmp_path,
            [_file("index.html", b"ok"), _symlink("index", "./index.html")],
            extraction_filter=tarfile.data_filter,
        )

        assert (dest / "index").read_bytes() == b"ok"

    def test_checks_only_the_given_members(self, tmp_path):
        """Only the members passed in are checked and extracted."""
        dest = self._extract(
            tmp_path,
            [_file("keep.txt", b"ok"), _file("../escaped.txt")],
            members=lambda tf: [tf.getmember("keep.txt")],
        )

        assert (dest / "keep.txt").read_bytes() == b"ok"

    def test_checks_the_given_members(self, tmp_path):
        """An unsafe member in the subset passed in is rejected."""
        with pytest.raises(RuntimeError):
            self._extract(
                tmp_path,
                [_file("keep.txt"), _file("../escaped.txt")],
                members=lambda tf: tf.getmembers(),
            )

    def test_rejects_hardlink_to_omitted_symlink_in_member_subset(self, tmp_path):
        """A hardlink whose target was omitted from `members` is rejected."""
        with pytest.raises(RuntimeError):
            self._extract(
                tmp_path,
                [
                    _file("target.txt", b"ok"),
                    _symlink("link", "target.txt"),
                    _hardlink("hard", "link"),
                ],
                members=lambda tf: [tf.getmember("target.txt"), tf.getmember("hard")],
            )

        assert list((tmp_path / "out").iterdir()) == []

    def test_rejects_hardlink_to_omitted_or_later_regular_file(self, tmp_path):
        """Hardlinks require a previously validated regular file in `members`."""
        with pytest.raises(RuntimeError):
            self._extract(
                tmp_path,
                [_file("target.txt", b"ok"), _hardlink("hard", "target.txt")],
                members=lambda tf: [tf.getmember("hard")],
            )
        assert list((tmp_path / "out").iterdir()) == []

        with pytest.raises(RuntimeError):
            self._extract(
                tmp_path,
                [_hardlink("hard", "target.txt"), _file("target.txt", b"ok")],
            )
        assert list((tmp_path / "out").iterdir()) == []

    def test_extracts_into_missing_destination(self, tmp_path):
        """A destination that doesn't exist yet is created."""
        arc = tmp_path / "test.tar"
        _make_tar(arc, [_file("pkg/hello.txt", b"ok")])
        with tarfile.open(arc) as tf:
            safe_tar_extractall(tf, tmp_path / "new")

        assert (tmp_path / "new/pkg/hello.txt").read_bytes() == b"ok"

    def test_rejects_non_empty_destination_without_writing(self, tmp_path):
        """A destination that already holds an entry is refused."""
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "existing.txt").write_bytes(b"orig")

        with pytest.raises(FileExistsError):
            self._extract(tmp_path, [_file("benign.txt", b"ok")])

        assert sorted(p.name for p in dest.iterdir()) == ["existing.txt"]

    def test_rejects_destination_symlink_before_parent_component(self, tmp_path):
        """A `..` after a symlink already in the destination can't redirect writes."""
        outside = tmp_path / "outside"
        (outside / "deep/dir").mkdir(parents=True)
        (outside / "deep/x").mkdir()
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "docs").symlink_to(outside / "deep/dir")

        with pytest.raises(FileExistsError):
            self._extract(
                tmp_path,
                [
                    _file("benign.txt", b"ok"),
                    _symlink("l", "docs/../x"),
                    _file("l/pwn.txt", b"pwn"),
                ],
            )

        assert not (dest / "benign.txt").exists()
        assert not (dest / "l").exists()
        assert not (outside / "deep/x/pwn.txt").exists()

    def test_rejects_destination_leaf_symlink_without_writing(self, tmp_path):
        """A symlink already in the destination can't redirect a file write."""
        secret = tmp_path / "secret.txt"
        secret.write_bytes(b"orig")
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "leaf.txt").symlink_to(secret)

        with pytest.raises(FileExistsError):
            self._extract(
                tmp_path, [_file("benign.txt", b"ok"), _file("leaf.txt", b"pwn")]
            )

        assert not (dest / "benign.txt").exists()
        assert secret.read_bytes() == b"orig"

    def test_corrupt_archive_is_not_reported_as_traversal(self, tmp_path):
        """A truncated archive raises a read error, not a traversal error."""
        arc = tmp_path / "test.tar.gz"
        with tarfile.open(arc, "w:gz") as tf:
            info, data = _file("big.bin", os.urandom(100_000))
            tf.addfile(info, io.BytesIO(data))
        arc.write_bytes(arc.read_bytes()[:50_000])
        dest = tmp_path / "out"
        dest.mkdir()

        with tarfile.open(arc) as tf, pytest.raises((tarfile.TarError, EOFError)):
            safe_tar_extractall(tf, dest)


class TestSafeZipExtractall:
    """Tests for :func:`flet.utils.safe_zip_extractall`."""

    def _zip(self, tmp_path, names):
        """Writes a zip archive holding one small file for each of `names`."""
        arc = tmp_path / "test.zip"
        with zipfile.ZipFile(arc, "w") as zf:
            for name in names:
                zf.writestr(name, "data")
        return arc

    def test_extracts_valid_archive(self, tmp_path):
        """A zip of relative paths and directory entries is extracted."""
        arc = self._zip(tmp_path, ["./", "pkg/", "pkg/hello.txt"])
        with zipfile.ZipFile(arc) as zf:
            safe_zip_extractall(zf, tmp_path / "out")

        assert (tmp_path / "out/pkg/hello.txt").read_text() == "data"

    @pytest.mark.parametrize(
        "name",
        [
            "../out_evil/pwn.txt",
            "../evil_dir/",
            "/abs.txt",
            "C:/drive.txt",
            "a\\..\\..\\pwn.txt",
        ],
    )
    def test_rejects_unsafe_name_without_writing(self, tmp_path, name):
        """An unsafe member name fails the whole archive before anything is written."""
        arc = self._zip(tmp_path, ["benign.txt", name])
        with zipfile.ZipFile(arc) as zf, pytest.raises(RuntimeError):
            safe_zip_extractall(zf, tmp_path / "out")

        assert not (tmp_path / "out").exists()

    def test_rejects_embedded_nul_in_orig_filename_without_writing(self, tmp_path):
        """An embedded NUL in `orig_filename` rejects the archive before writing."""
        arc = tmp_path / "nul.zip"
        with zipfile.ZipFile(arc, "w") as zf:
            zf.writestr("benign.txt", "ok")
            zinfo = zipfile.ZipInfo("good.txt")
            zinfo.filename = "good.txt\x00../evil.txt"
            zf.writestr(zinfo, "data")

        dest = tmp_path / "out"
        with zipfile.ZipFile(arc) as zf, pytest.raises(RuntimeError):
            safe_zip_extractall(zf, dest)

        assert not dest.exists()

    def test_rejects_non_empty_destination_without_writing(self, tmp_path):
        """A destination that already holds an entry is refused."""
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "existing.txt").write_text("orig")
        arc = self._zip(tmp_path, ["benign.txt"])

        with zipfile.ZipFile(arc) as zf, pytest.raises(FileExistsError):
            safe_zip_extractall(zf, dest)

        assert sorted(p.name for p in dest.iterdir()) == ["existing.txt"]

    @pytest.mark.skipif(sys.platform == "win32", reason="`\\` is a separator")
    def test_rejects_backslash_in_name_without_writing(self, tmp_path):
        """A `\\` in a name, a literal character outside Windows, is refused."""
        arc = self._zip(tmp_path, ["benign.txt", "folder\\notes.txt"])

        with zipfile.ZipFile(arc) as zf, pytest.raises(RuntimeError):
            safe_zip_extractall(zf, tmp_path / "out")

        assert not (tmp_path / "out").exists()

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
    def test_rejects_destination_symlink_at_literal_name_without_writing(
        self, tmp_path
    ):
        """A symlink named like a `\\` member can't redirect its write."""
        secret = tmp_path / "secret.txt"
        secret.write_text("orig")
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "folder\\notes.txt").symlink_to(secret)
        arc = self._zip(tmp_path, ["benign.txt", "folder\\notes.txt"])

        with zipfile.ZipFile(arc) as zf, pytest.raises(FileExistsError):
            safe_zip_extractall(zf, dest)

        assert not (dest / "benign.txt").exists()
        assert secret.read_text() == "orig"

    @pytest.mark.skipif(sys.platform != "win32", reason="`\\` is a separator")
    def test_extracts_backslash_separated_name_on_windows(self, tmp_path):
        """On Windows, a `\\` in a name separates folders, as in `zipfile`."""
        arc = self._zip(tmp_path, ["folder\\notes.txt"])

        with zipfile.ZipFile(arc) as zf:
            safe_zip_extractall(zf, tmp_path / "out")

        assert (tmp_path / "out/folder/notes.txt").read_text() == "data"

    @pytest.mark.parametrize(
        "name",
        [
            "report?.txt",
            "a:b.txt",
            "file.txt:stream",
            'q"<>|*.txt',
            "notes.txt.",
            "notes.txt ",
            "dir./notes.txt",
            "dir /notes.txt",
            "dir.../",
            "dir/   /notes.txt",
        ],
    )
    def test_rejects_name_rewritten_on_windows(self, tmp_path, name):
        """With Windows name rewriting, a name `zipfile` would change is refused."""
        arc = self._zip(tmp_path, ["benign.txt", name])
        with (
            patch.object(files, "_ZIP_RENAMES_WINDOWS_NAMES", True),
            zipfile.ZipFile(arc) as zf,
            pytest.raises(RuntimeError),
        ):
            safe_zip_extractall(zf, tmp_path / "out")

        assert not (tmp_path / "out").exists()

    @pytest.mark.parametrize(
        "name", ["report_.txt", ".hidden", "dir.d/notes.txt", "a b/c.txt"]
    )
    def test_extracts_name_kept_on_windows(self, tmp_path, name):
        """With Windows name rewriting, a name `zipfile` keeps is extracted."""
        arc = self._zip(tmp_path, [name])
        with (
            patch.object(files, "_ZIP_RENAMES_WINDOWS_NAMES", True),
            zipfile.ZipFile(arc) as zf,
        ):
            safe_zip_extractall(zf, tmp_path / "out")

        assert (tmp_path / "out" / name).read_text() == "data"

    @pytest.mark.skipif(sys.platform == "win32", reason="`?` is a valid name here")
    def test_extracts_name_with_windows_illegal_characters(self, tmp_path):
        """Outside Windows, `zipfile` keeps `?` in a name, so it is extracted."""
        arc = self._zip(tmp_path, ["report?.txt"])
        with zipfile.ZipFile(arc) as zf:
            safe_zip_extractall(zf, tmp_path / "out")

        assert (tmp_path / "out/report?.txt").read_text() == "data"

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
    def test_rejects_destination_symlink_at_rewritten_name_without_writing(
        self, tmp_path
    ):
        """A symlink at the name Windows writes can't redirect the write."""
        secret = tmp_path / "secret.txt"
        secret.write_text("orig")
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "report_.txt").symlink_to(secret)
        arc = self._zip(tmp_path, ["benign.txt", "report?.txt"])

        with (
            patch.object(files, "_ZIP_RENAMES_WINDOWS_NAMES", True),
            zipfile.ZipFile(arc) as zf,
            pytest.raises(FileExistsError),
        ):
            safe_zip_extractall(zf, dest)

        assert not (dest / "benign.txt").exists()
        assert secret.read_text() == "orig"

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows-only rewriting")
    def test_rejects_rewritten_name_on_windows_without_writing(self, tmp_path):
        """On Windows, a name `zipfile` would write as `report_.txt` is refused."""
        arc = self._zip(tmp_path, ["benign.txt", "report?.txt"])
        with zipfile.ZipFile(arc) as zf:
            assert zf.extract("report?.txt", tmp_path / "plain").endswith("report_.txt")
            with pytest.raises(RuntimeError):
                safe_zip_extractall(zf, tmp_path / "out")

        assert not (tmp_path / "out").exists()
