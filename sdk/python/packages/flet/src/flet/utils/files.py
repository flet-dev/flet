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


class _TarMemberChecker:
    """
    Checks that extracting tar members in order writes only inside the root.

    Each member is checked against the members added before it, as
    :meth:`add` receives them. A symlink must resolve to the same target
    whether or not `..` components are first removed from its text with
    `normpath()`, as the `"data"` extraction filter does: removing `x/..` skips
    a symlink at `x` that the OS would follow. :meth:`finish` checks every
    symlink again once all of them are known.
    """

    def __init__(self, *, fold_case):
        """
        Starts a check of an extraction.

        Args:
            fold_case: Whether to compare names case-insensitively, as a
                case-insensitive file system would.
        """
        self._fold_case = fold_case
        self._symlinks = {}
        """Resolved symlink location to target components, for the symlinks
        added so far."""
        self._symlink_entries = []
        """`(member, parent, target)` of each symlink added, for :meth:`finish`."""
        self._regular_files = set()
        """Resolved locations of the regular files added so far."""

    def _split(self, name, **kwargs):
        """Splits `name` with :func:`_split_archive_path`, folding case if asked."""
        return _split_archive_path(
            name.casefold() if self._fold_case else name, **kwargs
        )

    @staticmethod
    def _unsafe(member):
        """Returns the error to raise for `member`."""
        return RuntimeError(f"Attempted Path Traversal in Tar File: {member.name!r}")

    def add(self, member):
        """
        Checks `member`, extracted after the members added before it.

        Adding a directory or a regular file again changes nothing, as when
        `tarfile` filters directories again to set their attributes.

        Args:
            member: `tarfile.TarInfo` object.

        Raises:
            RuntimeError: If the member or its link target escapes the root,
                a hardlink doesn't refer to a regular file added before it, or
                the member has an unsupported type.
        """
        if not (member.isreg() or member.isdir() or member.issym() or member.islnk()):
            raise RuntimeError(f"Unsupported tar member type: {member.name!r}")

        parts = self._split(member.name)
        if parts is None or (not parts and not member.isdir()):
            raise self._unsafe(member)

        # A file is written through a symlink at its own path, and a hardlink
        # that can't be created is extracted as such a file.
        resolved = _resolve_archive_path(parts, self._symlinks)
        if resolved is None:
            raise self._unsafe(member)
        if member.isreg():
            self._regular_files.add(resolved)
            return
        if member.isdir():
            return

        parent = _resolve_archive_path(parts[:-1], self._symlinks)
        if parent is None:
            raise self._unsafe(member)
        location = (*parent, parts[-1])

        if member.issym():
            target = self._split(member.linkname, allow_parent=True)
            target_resolved = (
                None
                if target is None
                else _resolve_archive_path((*parent, *target), self._symlinks)
            )
            if target_resolved is None:
                raise self._unsafe(member)
            self._symlinks[location] = target
            self._regular_files.discard(location)
            self._symlink_entries.append((member, parent, target))
        else:
            # A hardlink target is relative to the root and must refer to a
            # previously validated regular file in the selected member set.
            target = self._split(member.linkname)
            if not target:
                raise self._unsafe(member)
            target_raw = _resolve_archive_path(
                target, self._symlinks, follow_last=False
            )
            target_resolved = _resolve_archive_path(target, self._symlinks)
            if (
                target_raw is None
                or target_resolved is None
                or target_raw in self._symlinks
                or target_resolved not in self._regular_files
            ):
                raise self._unsafe(member)
            self._regular_files.add(resolved)

    def finish(self):
        """
        Checks every symlink added again, now that all of them are known.

        Raises:
            RuntimeError: If a symlink escapes the root through a symlink added
                after it, or its target changes once `..` components are
                removed from its text.
        """
        for member, parent, target in self._symlink_entries:
            target_resolved = _resolve_archive_path((*parent, *target), self._symlinks)
            if target_resolved is None:
                raise self._unsafe(member)
            normalized = self._split(
                posixpath.normpath(member.linkname), allow_parent=True
            )
            if normalized is None:
                raise self._unsafe(member)
            if (
                _resolve_archive_path((*parent, *normalized), self._symlinks)
                != target_resolved
            ):
                raise RuntimeError(
                    f"Tar symlink target goes through a symlink before '..': "
                    f"{member.name!r}"
                )


def _check_tar_members(members, *, fold_case):
    """
    Checks that extracting `members` in order writes only inside the root.

    Args:
        members: `tarfile.TarInfo` objects, in extraction order.
        fold_case: Whether to compare names case-insensitively, as a
            case-insensitive file system would.

    Raises:
        RuntimeError: If a member or link target escapes the root, a symlink's
            target changes once `..` components are removed from its text, or
            a member has an unsupported type.
    """
    checker = _TarMemberChecker(fold_case=fold_case)
    for member in members:
        checker.add(member)
    checker.finish()


def _tar_data_filter():
    """
    Returns the extraction filter that every extracted member goes through.

    Returns:
        `tarfile.data_filter` where Python supports extraction filters,
            otherwise `None`.
    """
    return getattr(tarfile, "data_filter", None)


def _checked_extraction_filter(extraction_filter, data_filter):
    """
    Wraps the archive's own extraction filter in the checks of each member.

    `tarfile` calls the returned filter right before it extracts each member,
    as it calls `extraction_filter`, so `extraction_filter` sees the members
    extracted before. A member that `extraction_filter` keeps is checked
    against the members kept before it, then goes through `data_filter`.

    Args:
        extraction_filter: The archive's `TarFile.extraction_filter`.
        data_filter: The filter every kept member goes through, or `None`.

    Returns:
        The filter to extract with, and the checkers to finish once the
            extraction is done, one comparing names case-sensitively and one
            case-insensitively.
    """
    checkers = [_TarMemberChecker(fold_case=fold_case) for fold_case in (False, True)]

    def checked_filter(member, path):
        """Runs `extraction_filter`, the member checks and `data_filter`."""
        original = (member.name, member.linkname, member.type)
        filtered = extraction_filter(member, path)
        if filtered is None:
            return None
        if (filtered.name, filtered.linkname, filtered.type) != original:
            raise RuntimeError(
                "TarFile.extraction_filter changed the name, link target or type "
                f"of tar member {original[0]!r}"
            )
        for checker in checkers:
            checker.add(filtered)
        return filtered if data_filter is None else data_filter(filtered, path)

    return checked_filter, checkers


def _empty_destination(path, existed):
    """
    Removes what an extraction wrote into `path`, which was empty before.

    Symlinks are removed, not followed.

    Args:
        path: Destination directory.
        existed: Whether `path` existed before the extraction, so it is kept.
    """
    if not existed:
        rmtree(path, ignore_errors=True)
        return
    try:
        entries = list(os.scandir(path))
    except OSError:
        return
    for entry in entries:
        try:
            if entry.is_dir(follow_symlinks=False):
                rmtree(entry.path, ignore_errors=True)
            else:
                os.unlink(entry.path)
        except OSError:
            pass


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
    selected members. Nothing is left in `path` if a check fails.

    Where Python supports extraction filters, the `"data"` filter also runs
    while extracting. If `tar.extraction_filter` is set, it runs right before
    each member is extracted, as `tarfile` runs it, so it sees the members
    extracted before: the members it drops aren't extracted, and each one it
    keeps is checked against the ones kept before it, before it's written. It
    must not change a member's name, link target or type.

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
    existed = os.path.lexists(path)
    members = list(members) if members is not None else tar.getmembers()
    data_filter = _tar_data_filter()
    extraction_filter = getattr(tar, "extraction_filter", None)
    try:
        if extraction_filter is None:
            for fold_case in (False, True):
                _check_tar_members(members, fold_case=fold_case)
            kwargs = {} if data_filter is None else {"filter": data_filter}
            tar.extractall(path, members, numeric_owner=numeric_owner, **kwargs)
        else:
            checked_filter, checkers = _checked_extraction_filter(
                extraction_filter, data_filter
            )
            tar.extractall(
                path, members, numeric_owner=numeric_owner, filter=checked_filter
            )
            for checker in checkers:
                checker.finish()
    except getattr(tarfile, "FilterError", ()) as e:
        _empty_destination(path, existed)
        raise RuntimeError(f"Attempted Path Traversal in Tar File: {e}") from e
    except BaseException:
        _empty_destination(path, existed)
        raise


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
