import io
import os
import stat
import sys
import tarfile
import tempfile
import zipfile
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
            "_tar_filter_kwargs",
            lambda: {"filter": "fully_trusted"} if supported else {},
        )
    return request.param


@pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
@pytest.mark.usefixtures("data_filter")
class TestSafeTarExtractall:
    """Tests for :func:`flet.utils.safe_tar_extractall`."""

    def _extract(self, tmp_path, entries, members=None):
        """Archives `entries` and extracts them into `tmp_path / "out"`."""
        arc = tmp_path / "test.tar"
        dest = tmp_path / "out"
        dest.mkdir(exist_ok=True)
        _make_tar(arc, entries)
        with tarfile.open(arc) as tf:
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
            pytest.param([_hardlink("hard", "../escaped.txt")], id="hardlink-escape"),
            pytest.param(
                [_symlink("s", "a"), _hardlink("hard", "s")], id="hardlink-to-symlink"
            ),
            pytest.param(
                [_symlink("s", "."), _hardlink("s/../hard", "benign.txt")],
                id="hardlink-name-traversal",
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

    def test_rejects_preexisting_destination_symlink_without_writing(self, tmp_path):
        """Pre-existing directory or leaf symlinks in destination reject upfront."""
        outside = tmp_path / "outside"
        outside.mkdir()
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "sub").symlink_to(outside)

        with pytest.raises(RuntimeError):
            self._extract(
                tmp_path,
                [_file("benign.txt", b"ok"), _file("sub/pwn.txt", b"pwn")],
            )

        assert not (dest / "benign.txt").exists()
        assert not (outside / "pwn.txt").exists()

        secret = outside / "secret.txt"
        secret.write_bytes(b"orig")
        (dest / "leaf.txt").symlink_to(secret)
        with pytest.raises(RuntimeError):
            self._extract(
                tmp_path,
                [_file("benign.txt", b"ok"), _file("leaf.txt", b"pwn")],
            )

        assert not (dest / "benign.txt").exists()
        assert secret.read_bytes() == b"orig"

    @pytest.mark.parametrize(
        ("link_setup", "entries"),
        [
            pytest.param(
                ("docs", "shared/docs"),
                [_symlink("link", "docs/../notes")],
                id="direct-parent-over-existing-link",
            ),
            pytest.param(
                ("sub/docs", "shared/docs"),
                [
                    _symlink("alias", "sub"),
                    _symlink("link", "alias/docs/../notes"),
                ],
                id="archive-link-then-existing-link-parent",
            ),
            pytest.param(
                ("sub/docs", "shared/docs"),
                [
                    _symlink("link", "alias/docs/../notes"),
                    _symlink("alias", "sub"),
                ],
                id="forward-ref-archive-link-to-existing-link-parent",
            ),
        ],
    )
    def test_rejects_symlink_target_parent_over_preexisting_internal_link(
        self, tmp_path, link_setup, entries
    ):
        """Existing links in a symlink target reject before `..` collapses them."""
        dest = tmp_path / "out"
        link_rel, target_rel = link_setup
        target_dir = dest / target_rel
        target_dir.mkdir(parents=True)
        link_path = dest / link_rel
        link_path.parent.mkdir(parents=True, exist_ok=True)
        link_path.symlink_to(target_dir)

        with pytest.raises(RuntimeError):
            self._extract(tmp_path, [_file("benign.txt", b"ok"), *entries])

        assert not os.path.lexists(dest / "benign.txt")
        assert not os.path.lexists(dest / "link")

    def test_case_variant_alongside_preexisting_link(self, tmp_path):
        """Distinct-case names extract on case-sensitive FS and reject otherwise."""
        dest = tmp_path / "out"
        target_dir = dest / "shared/docs"
        target_dir.mkdir(parents=True)
        (dest / "docs").symlink_to(target_dir)

        if os.path.lexists(dest / "DOCS"):
            sub_docs = dest / "Sub/Docs"
            sub_docs.parent.mkdir(parents=True)
            sub_docs.symlink_to(target_dir)
            with pytest.raises(RuntimeError):
                self._extract(
                    tmp_path,
                    [
                        _file("benign.txt", b"ok"),
                        _symlink("Alias", "Sub"),
                        _symlink("link", "alias/docs/../notes"),
                    ],
                )
            assert not os.path.lexists(dest / "benign.txt")
            assert not os.path.lexists(dest / "link")
        else:
            self._extract(tmp_path, [_file("Docs/data.txt", b"ok")])
            assert (dest / "Docs/data.txt").read_bytes() == b"ok"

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
                zinfo = zipfile.ZipInfo(name)
                zinfo.filename = name
                zf.writestr(zinfo, "data")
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
            "folder\\notes.txt",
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

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
    def test_rejects_preexisting_destination_symlink_without_writing(self, tmp_path):
        """Pre-existing directory or leaf symlinks in destination reject upfront."""
        outside = tmp_path / "outside"
        outside.mkdir()
        dest = tmp_path / "out"
        dest.mkdir()
        (dest / "sub").symlink_to(outside)

        arc = self._zip(tmp_path, ["benign.txt", "sub/pwn.txt"])
        with zipfile.ZipFile(arc) as zf, pytest.raises(RuntimeError):
            safe_zip_extractall(zf, dest)

        assert not (dest / "benign.txt").exists()
        assert not (outside / "pwn.txt").exists()

        secret = outside / "secret.txt"
        secret.write_text("orig")
        (dest / "leaf.txt").symlink_to(secret)
        arc2 = self._zip(tmp_path, ["benign.txt", "leaf.txt"])
        with zipfile.ZipFile(arc2) as zf, pytest.raises(RuntimeError):
            safe_zip_extractall(zf, dest)

        assert not (dest / "benign.txt").exists()
        assert secret.read_text() == "orig"

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
    def test_rejects_backslash_entry_matching_preexisting_literal_symlink(
        self, tmp_path
    ):
        """A POSIX backslash entry matching a pre-existing symlink rejects upfront."""
        dest = tmp_path / "out"
        shared = dest / "shared"
        shared.mkdir(parents=True)
        secret = shared / "notes.txt"
        secret.write_text("orig")
        (dest / "folder\\notes.txt").symlink_to(secret)

        arc = self._zip(tmp_path, ["benign.txt", "folder\\notes.txt"])
        with zipfile.ZipFile(arc) as zf, pytest.raises(RuntimeError):
            safe_zip_extractall(zf, dest)

        assert not (dest / "benign.txt").exists()
        assert secret.read_text() == "orig"

    @pytest.mark.parametrize(
        "name",
        [
            "report?.txt",
            "sub./notes.txt",
            "sub /notes.txt",
            "foo:bar.txt",
            "a*b.txt",
            "sub/.../notes.txt",
            "sub/   /notes.txt",
        ],
    )
    def test_rejects_windows_sanitized_names_without_writing(self, tmp_path, name):
        """Names that Windows `zipfile` would rewrite reject before writing."""
        arc = self._zip(tmp_path, ["benign.txt", name])
        dest = tmp_path / "out"
        with (
            patch.object(files, "_is_windows_zip_target", return_value=True),
            zipfile.ZipFile(arc) as zf,
            pytest.raises(RuntimeError),
        ):
            safe_zip_extractall(zf, dest)

        assert not os.path.lexists(dest)

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlink privileges")
    @pytest.mark.parametrize(
        ("entry_name", "rewritten_link"),
        [
            ("report?.txt", "report_.txt"),
            ("sub./notes.txt", "sub"),
            ("sub /notes.txt", "sub"),
        ],
    )
    def test_rejects_windows_sanitized_entry_matching_preexisting_link(
        self, tmp_path, entry_name, rewritten_link
    ):
        """A Windows-rewritten name matching a pre-existing link rejects upfront."""
        dest = tmp_path / "out"
        shared = dest / "shared"
        shared.mkdir(parents=True)
        secret = shared / "notes.txt"
        secret.write_text("orig")
        link_target = shared if rewritten_link == "sub" else secret
        (dest / rewritten_link).symlink_to(link_target)

        arc = self._zip(tmp_path, ["benign.txt", entry_name])
        with (
            patch.object(files, "_is_windows_zip_target", return_value=True),
            zipfile.ZipFile(arc) as zf,
            pytest.raises(RuntimeError),
        ):
            safe_zip_extractall(zf, dest)

        assert not os.path.lexists(dest / "benign.txt")
        assert secret.read_text() == "orig"

    def test_rejects_preexisting_destination_junction_without_writing(self, tmp_path):
        """A Windows junction in the destination rejects the zip before writing."""
        dest = tmp_path / "out"
        junction = dest / "sub"
        junction.mkdir(parents=True)
        arc = self._zip(tmp_path, ["benign.txt", "sub/pwn.txt"])

        target = os.path.realpath(junction)
        with (
            patch.object(
                os.path,
                "isjunction",
                side_effect=lambda p: os.path.realpath(p) == target,
                create=True,
            ),
            zipfile.ZipFile(arc) as zf,
            pytest.raises(RuntimeError),
        ):
            safe_zip_extractall(zf, dest)

        assert not (dest / "benign.txt").exists()
        assert not (junction / "pwn.txt").exists()

    def test_rejects_reparse_point_fallback_without_isjunction(self, tmp_path):
        """When `os.path.isjunction` is absent, reparse-point lstat fallback blocks."""
        dest = tmp_path / "out"
        junction = dest / "sub"
        junction.mkdir(parents=True)
        arc = self._zip(tmp_path, ["benign.txt", "sub/pwn.txt"])

        target = os.path.normpath(os.path.realpath(junction))
        real_lstat = os.lstat
        reparse_bit = 0x0400
        matched = False

        class _FakeStat:
            st_mode = stat.S_IFDIR | 0o755
            st_file_attributes = reparse_bit

        def _fake_lstat(p):
            nonlocal matched
            if os.path.normpath(os.fspath(p)) == target:
                matched = True
                return _FakeStat()
            return real_lstat(p)

        with (
            patch.object(os.path, "isjunction", None, create=True),
            patch.object(
                stat, "FILE_ATTRIBUTE_REPARSE_POINT", reparse_bit, create=True
            ),
            patch("os.lstat", side_effect=_fake_lstat),
            zipfile.ZipFile(arc) as zf,
            pytest.raises(RuntimeError, match="Attempted Path Traversal"),
        ):
            safe_zip_extractall(zf, dest)

        assert matched is True
        assert not (dest / "benign.txt").exists()
        assert not (junction / "pwn.txt").exists()
