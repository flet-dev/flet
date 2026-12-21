import collections
import ntpath
import os
import posixpath
import shutil
import stat
import sys
import tarfile

_MAX_SYMLINK_HOPS = 40
"""Symlinks followed while resolving one archive path before it counts as a loop."""

_ZIP_RENAMES_WINDOWS_NAMES = os.sep == "\\"
"""Whether `zipfile` rewrites member names that Windows can't store, as on Windows."""

_WINDOWS_ILLEGAL_NAME_CHARS = frozenset(':<>|"?*')
"""Characters `zipfile` replaces with `_` when it extracts on Windows."""


def is_within_directory(directory, target):
    """
    Checks whether `target` is located within `directory`.

    Both paths are made absolute and their symlinks resolved, then compared
    component by component, so `/app_evil` is not within `/app`.

    Args:
        directory: Base directory path.
        target: Candidate path to validate.

    Returns:
        `True` if `target` resolves to `directory` or a path under it, otherwise
            `False`, also when the two are on different Windows drives.
    """
    real_directory = os.path.realpath(directory)
    real_target = os.path.realpath(target)

    try:
        return os.path.commonpath([real_directory, real_target]) == real_directory
    except ValueError:
        return False


def _split_archive_path(name, *, allow_parent=False):
    """
    Splits a relative archive path into its components.

    Args:
        name: Member name or link target, with `/` as separator.
        allow_parent: Whether `..` components are allowed, as in symlink targets.

    Returns:
        The components without empty and `.` ones, or `None` if `name` is empty,
            absolute, has a Windows drive, a backslash, a NUL byte, or a `..`
            that isn't allowed.
    """
    if (
        not name
        or "\x00" in name
        or "\\" in name
        or name.startswith("/")
        or ntpath.splitdrive(name)[0]
    ):
        return None
    parts = tuple(p for p in name.split("/") if p not in ("", "."))
    if not allow_parent and ".." in parts:
        return None
    return parts


def _resolve_archive_path(parts, symlinks, *, follow_last=True):
    """
    Resolves an archive path through the symlinks extracted before it.

    It walks `parts` as the OS would once the archive is extracted, replacing
    each symlink by its target, relative to the symlink's own directory, before
    a later `..` removes it.

    Args:
        parts: Path components, relative to the extraction root.
        symlinks: Resolved symlink location to target components, for the
            symlinks extracted so far.
        follow_last: Whether to follow a symlink in the last component.

    Returns:
        The resolved components, or `None` if the path leaves the extraction
            root or follows more than `_MAX_SYMLINK_HOPS` symlinks.
    """
    resolved = []
    pending = collections.deque(parts)
    hops = 0
    while pending:
        part = pending.popleft()
        if part == "..":
            if not resolved:
                return None
            resolved.pop()
            continue
        resolved.append(part)
        if not pending and not follow_last:
            break
        target = symlinks.get(tuple(resolved))
        if target is not None:
            hops += 1
            if hops > _MAX_SYMLINK_HOPS:
                return None
            resolved.pop()
            pending.extendleft(reversed(target))
    return tuple(resolved)


def _require_empty_destination(path):
    """
    Checks that the extraction destination is empty or doesn't exist yet.

    Every link under an empty destination comes from the archive, so the
    archive checks know all of them.

    Args:
        path: Destination directory.

    Raises:
        FileExistsError: If `path` is a directory that isn't empty.
        NotADirectoryError: If `path` exists and isn't a directory.
    """
    try:
        with os.scandir(path) as entries:
            not_empty = any(True for _ in entries)
    except FileNotFoundError:
        return
    if not_empty:
        raise FileExistsError(f"Extraction destination is not empty: {path!r}")


def _is_rewritten_on_windows(parts):
    """
    Checks whether `zipfile` on Windows would extract `parts` under another name.

    On Windows, `zipfile` replaces the characters in
    `_WINDOWS_ILLEGAL_NAME_CHARS` with `_`, strips trailing dots and spaces from
    each component and drops the components left empty, so `report?.txt` is
    written as `report_.txt`.

    Args:
        parts: Member path components, as :func:`_split_archive_path` returns
            them.

    Returns:
        `True` if a component has one of those characters or ends with a dot or
            a space, otherwise `False`.
    """
    return any(
        part.endswith((".", " ")) or not _WINDOWS_ILLEGAL_NAME_CHARS.isdisjoint(part)
        for part in parts
    )


def _check_zip_members(infos, *, windows_names):
    """
    Checks that every zip member is written inside the root, under its own name.

    Args:
        infos: `zipfile.ZipInfo` objects of the archive.
        windows_names: Whether `zipfile` rewrites names that Windows can't
            store, as it does on Windows.

    Raises:
        RuntimeError: If a member name is empty, absolute, has a drive, a `\\`,
            a NUL byte or a `..` component, or, with `windows_names`, would be
            extracted under another name.
    """
    for info in infos:
        parts = _split_archive_path(info.filename)
        if (
            "\x00" in info.orig_filename
            or parts is None
            or (not parts and not info.is_dir())
            or (windows_names and _is_rewritten_on_windows(parts))
        ):
            raise RuntimeError(
                f"Attempted Path Traversal in Zip File: {info.orig_filename!r}"
            )


def _check_tar_members(members, *, fold_case):
    """
    Checks that extracting `members` in order writes only inside the root.

    A symlink must resolve to the same target whether or not `..` components are
    first removed from its text with `normpath()`, as the `"data"` extraction
    filter does: removing `x/..` skips a symlink at `x` that the OS would
    follow.

    Args:
        members: `tarfile.TarInfo` objects, in extraction order.
        fold_case: Whether to compare names case-insensitively, as a
            case-insensitive file system would.

    Raises:
        RuntimeError: If a member or link target escapes the root, a symlink's
            target changes once `..` components are removed from its text, or
            a member has an unsupported type.
    """

    def split(name, **kwargs):
        """Splits `name` with :func:`_split_archive_path`, folding case if asked."""
        return _split_archive_path(name.casefold() if fold_case else name, **kwargs)

    def unsafe(member):
        """Returns the error to raise for `member`."""
        return RuntimeError(f"Attempted Path Traversal in Tar File: {member.name!r}")

    symlinks = {}
    symlink_entries = []
    regular_files = set()
    for member in members:
        if not (member.isreg() or member.isdir() or member.issym() or member.islnk()):
            raise RuntimeError(f"Unsupported tar member type: {member.name!r}")

        parts = split(member.name)
        if parts is None or (not parts and not member.isdir()):
            raise unsafe(member)

        # A file is written through a symlink at its own path, and a hardlink
        # that can't be created is extracted as such a file.
        resolved = _resolve_archive_path(parts, symlinks)
        if resolved is None:
            raise unsafe(member)
        if member.isreg():
            regular_files.add(resolved)
            continue
        if member.isdir():
            continue

        parent = _resolve_archive_path(parts[:-1], symlinks)
        if parent is None:
            raise unsafe(member)
        location = (*parent, parts[-1])

        if member.issym():
            target = split(member.linkname, allow_parent=True)
            target_resolved = (
                None
                if target is None
                else _resolve_archive_path((*parent, *target), symlinks)
            )
            if target_resolved is None:
                raise unsafe(member)
            symlinks[location] = target
            regular_files.discard(location)
            symlink_entries.append((member, parent, target))
        else:
            # A hardlink target is relative to the root and must refer to a
            # previously validated regular file in the selected member set.
            target = split(member.linkname)
            if not target:
                raise unsafe(member)
            target_raw = _resolve_archive_path(target, symlinks, follow_last=False)
            target_resolved = _resolve_archive_path(target, symlinks)
            if (
                target_raw is None
                or target_resolved is None
                or target_raw in symlinks
                or target_resolved not in regular_files
            ):
                raise unsafe(member)
            regular_files.add(resolved)

    # Recheck every symlink once the full symlink graph is known so forward
    # references and multi-link cycles are rejected before extraction.
    for member, parent, target in symlink_entries:
        target_resolved = _resolve_archive_path((*parent, *target), symlinks)
        if target_resolved is None:
            raise unsafe(member)
        normalized = split(posixpath.normpath(member.linkname), allow_parent=True)
        if _resolve_archive_path((*parent, *normalized), symlinks) != target_resolved:
            raise RuntimeError(
                f"Tar symlink target goes through a symlink before '..': "
                f"{member.name!r}"
            )


def _tar_filter_kwargs():
    """
    Returns the `TarFile.extractall()` arguments that select the `"data"` filter.

    Returns:
        `{"filter": "data"}` where Python supports extraction filters, otherwise
            an empty dict.
    """
    return {"filter": "data"} if hasattr(tarfile, "data_filter") else {}


def _apply_extraction_filter(tar, members, path):
    """
    Runs the archive's own extraction filter over `members` before extraction.

    Args:
        tar: Open `tarfile.TarFile` object.
        members: `tarfile.TarInfo` objects, in extraction order.
        path: Destination directory.

    Returns:
        The members that `tar.extraction_filter` keeps, as it returns them, or
            `members` if `tar` has no extraction filter.

    Raises:
        RuntimeError: If the filter changes a member's name, link target or type.
    """
    extraction_filter = getattr(tar, "extraction_filter", None)
    if extraction_filter is None:
        return members

    kept = []
    for member in members:
        filtered = extraction_filter(member, os.fspath(path))
        if filtered is None:
            continue
        if (filtered.name, filtered.linkname, filtered.type) != (
            member.name,
            member.linkname,
            member.type,
        ):
            raise RuntimeError(
                "TarFile.extraction_filter changed the name, link target or type "
                f"of tar member {member.name!r}"
            )
        kept.append(filtered)
    return kept


def safe_tar_extractall(tar, path=".", members=None, *, numeric_owner=False):
    """
    Extracts a tar archive into an empty directory after checking its members.

    `path` must be empty or not exist yet, so every link the extraction can
    follow comes from the archive itself. Every member must be a regular file,
    a directory, a symlink or a hardlink, with a relative name that has no
    backslash. The members are checked in order and again against the
    completed link graph, both case-sensitively and case-insensitively: no
    member, symlink target or hardlink target may lead outside `path`, and
    every hardlink must resolve to a previously validated regular file in the
    selected members. Nothing is written if a check fails.

    Where Python supports extraction filters, the `"data"` filter also runs
    while extracting. If `tar.extraction_filter` is set, it runs over the
    members first: the members it drops aren't extracted, and the others are
    checked as it returns them. It must not change a member's name, link
    target or type.

    Args:
        tar: Open `tarfile.TarFile` object.
        path: Destination directory, empty or not existing yet.
        members: Optional member subset to extract, in extraction order.
        numeric_owner: Whether to use numeric user/group IDs.

    Raises:
        FileExistsError: If `path` is a directory that isn't empty.
        RuntimeError: If a member could write outside `path`, a symlink
            depends on a symlink before a `..` in its target, a member has an
            unsupported type, or `tar.extraction_filter` changes a member's
            name, link target or type.
        tarfile.TarError: If the archive can't be read.
    """
    _require_empty_destination(path)
    members = list(members) if members is not None else tar.getmembers()
    try:
        members = _apply_extraction_filter(tar, members, path)
        for fold_case in (False, True):
            _check_tar_members(members, fold_case=fold_case)

        tar.extractall(
            path, members, numeric_owner=numeric_owner, **_tar_filter_kwargs()
        )
    except getattr(tarfile, "FilterError", ()) as e:
        raise RuntimeError(f"Attempted Path Traversal in Tar File: {e}") from e


def safe_zip_extractall(zf, path="."):
    """
    Extracts a zip archive into an empty directory after checking its members.

    `path` must be empty or not exist yet; a zip archive can't create links, so
    nothing the extraction writes goes through one. Each member's `filename`,
    the name `zipfile` extracts, must be relative, without a drive or a `..`
    component, and with `/` as its only separator. On Windows, `zipfile`
    already turns `\\` into `/` in `filename`; on other systems a `\\` would
    be part of a file name, so the member is rejected. On Windows, a name that
    `zipfile` would write under another one, because a component has one of
    `:<>|"?*` or ends with a dot or a space, is rejected too. The raw
    `orig_filename` must not have a NUL byte. Nothing is written if a check
    fails.

    Args:
        zf: Open `zipfile.ZipFile` object.
        path: Destination directory, empty or not existing yet.

    Raises:
        FileExistsError: If `path` is a directory that isn't empty.
        RuntimeError: If a member attempts to escape the destination directory
            or, on Windows, would be extracted under another name.
    """
    _require_empty_destination(path)
    _check_zip_members(zf.infolist(), windows_names=_ZIP_RENAMES_WINDOWS_NAMES)

    zf.extractall(path)


def copy_tree(src, dst, ignore=None):
    """
    Copies a directory tree into `dst`.

    This wrapper preserves symlinks and allows copying into an existing
    destination directory.

    Args:
        src: Source directory path.
        dst: Destination directory path.
        ignore: Optional callable used to ignore names during copy.

    Returns:
        The destination directory path.
    """
    return shutil.copytree(src, dst, ignore=ignore, symlinks=True, dirs_exist_ok=True)


# https://stackoverflow.com/questions/377017/test-if-executable-exists-in-python
def which(program, exclude_exe=None):
    """
    Finds the first executable matching `program` in `PATH`.

    Args:
        program: Executable filename to search for.
        exclude_exe: Absolute executable path to skip when searching.

    Returns:
        Absolute path to the first matching executable, or `None` if not found.
    """
    import os

    def is_exe(fpath):
        """
        Checks whether `fpath` points to an executable file.

        Args:
            fpath: Candidate file path.

        Returns:
            `True` if `fpath` exists and is executable, otherwise `False`.
        """
        return os.path.isfile(fpath) and os.access(fpath, os.X_OK)

    for path in os.environ["PATH"].split(os.pathsep):
        exe_file = os.path.join(path, program)
        if is_exe(exe_file) and (
            exclude_exe is None
            or (exclude_exe is not None and exclude_exe.lower() != exe_file.lower())
        ):
            return exe_file

    return None


def get_current_script_dir():
    """
    Returns the absolute directory of the current script entry point.

    Returns:
        Absolute directory path derived from `sys.argv[0]`.
    """
    pathname = os.path.dirname(sys.argv[0])
    return os.path.abspath(pathname)


def rmtree(path, ignore_errors=False):
    """
    Recursively deletes a directory tree, safely handling read-only files on Windows.

    Args:
        path: Directory path to remove.
        ignore_errors: Whether to ignore errors during deletion.
    """
    p = str(path)
    if not os.path.exists(p):
        return

    def _remove_readonly(func, file_path, _):
        os.chmod(file_path, stat.S_IWRITE)
        func(file_path)

    if sys.version_info >= (3, 12):
        shutil.rmtree(p, ignore_errors=ignore_errors, onexc=_remove_readonly)
    else:
        shutil.rmtree(p, ignore_errors=ignore_errors, onerror=_remove_readonly)
