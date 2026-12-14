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


def test_is_within_directory_rejects_sibling_prefix(tmp_path):
    base = tmp_path / "app"
    base.mkdir()
    inside = base / "nested" / "file.txt"
    sibling = tmp_path / "app_evil" / "file.txt"

    assert is_within_directory(base, base) is True
    assert is_within_directory(base, inside) is True
    assert is_within_directory(base, sibling) is False


def test_is_within_directory_resolves_symlinks(tmp_path):
    if sys.platform == "win32":
        pytest.skip("Symlink creation requires elevated privileges on Windows")
    base = tmp_path / "app"
    outside = tmp_path / "outside"
    base.mkdir()
    outside.mkdir()
    link = base / "escape"
    link.symlink_to(outside)

    assert is_within_directory(base, link / "secret.txt") is False


def _make_tar(path, entries):
    with tarfile.open(path, "w") as tf:
        for info, data in entries:
            if data is not None:
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
            else:
                tf.addfile(info)


def _tar_link(link_type, name, target):
    info = tarfile.TarInfo(name)
    info.type = link_type
    info.linkname = target
    return info


def test_safe_tar_extractall_allows_valid_archive_and_internal_links(tmp_path):
    arc = tmp_path / "valid.tar"
    dest = tmp_path / "out"
    dest.mkdir()
    _make_tar(
        arc,
        [
            (tarfile.TarInfo("Framework/Versions/A/lib.dylib"), b"dylib"),
            (
                _tar_link(
                    tarfile.SYMTYPE,
                    "Framework/Versions/Current",
                    "A",
                ),
                None,
            ),
            (
                _tar_link(
                    tarfile.SYMTYPE,
                    "Framework/bin/tool",
                    "../Versions/A/lib.dylib",
                ),
                None,
            ),
        ],
    )

    with tarfile.open(arc, "r") as tf:
        safe_tar_extractall(tf, dest)

    assert (dest / "Framework/Versions/A/lib.dylib").read_bytes() == b"dylib"
    assert (dest / "Framework/bin/tool").read_bytes() == b"dylib"


@pytest.mark.parametrize(
    "case,entries",
    [
        ("parent_traversal", [(tarfile.TarInfo("../escaped.txt"), b"x")]),
        (
            "sibling_prefix",
            [(tarfile.TarInfo("../out_evil/escaped.txt"), b"x")],
        ),
        ("absolute_path", [(tarfile.TarInfo("/tmp/escaped.txt"), b"x")]),
        ("drive_prefix", [(tarfile.TarInfo("C:escaped.txt"), b"x")]),
        (
            "symlink_escape",
            [
                (_tar_link(tarfile.SYMTYPE, "sub", "/etc"), None),
                (tarfile.TarInfo("sub/passwd"), b"x"),
            ],
        ),
        (
            "symlink_relative_escape",
            [(_tar_link(tarfile.SYMTYPE, "sub/link", "../../outside"), None)],
        ),
        (
            "chained_symlink_escape",
            [
                (_tar_link(tarfile.SYMTYPE, "a/b/c", "../.."), None),
                (_tar_link(tarfile.SYMTYPE, "a/b/c/d", "../.."), None),
                (tarfile.TarInfo("a/b/c/d/escaped.txt"), b"x"),
            ],
        ),
        (
            "hardlink_escape",
            [(_tar_link(tarfile.LNKTYPE, "hard", "../outside"), None)],
        ),
        (
            "fifo_entry",
            [(tarfile.TarInfo("pipe"), None)],
        ),
    ],
)
def test_safe_tar_extractall_rejects_unsafe_members(tmp_path, case, entries):
    if case == "fifo_entry":
        entries[0][0].type = tarfile.FIFOTYPE
    arc = tmp_path / f"{case}.tar"
    dest = tmp_path / "out"
    dest.mkdir()
    _make_tar(arc, [(tarfile.TarInfo("benign.txt"), b"ok"), *entries])

    with tarfile.open(arc, "r") as tf, pytest.raises(RuntimeError):
        safe_tar_extractall(tf, dest)

    assert not (dest / "benign.txt").exists()
    assert not (tmp_path / "escaped.txt").exists()
    assert not (tmp_path / "out_evil" / "escaped.txt").exists()


def test_safe_zip_extractall_valid_and_rejects_sibling_prefix(tmp_path):
    dest = tmp_path / "out"
    dest.mkdir()

    ok_zip = tmp_path / "ok.zip"
    with zipfile.ZipFile(ok_zip, "w") as zf:
        zf.writestr("pkg/hello.txt", "hi")
    with zipfile.ZipFile(ok_zip, "r") as zf:
        safe_zip_extractall(zf, dest)
    assert (dest / "pkg/hello.txt").read_text(encoding="utf-8") == "hi"

    bad_zip = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../out_evil/pwn.txt", "bad")
    with zipfile.ZipFile(bad_zip, "r") as zf, pytest.raises(RuntimeError):
        safe_zip_extractall(zf, dest)
    assert not (tmp_path / "out_evil" / "pwn.txt").exists()
