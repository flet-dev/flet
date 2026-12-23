import collections
import contextlib
import copy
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
        """
        Runs `extraction_filter` on a copy of `member`, then the member checks
        and `data_filter`.

        The copy keeps a change that `extraction_filter` makes in place out of
        the archive's cached members, so it is rejected again on a later
        extraction from the same archive.
        """
        original = (member.name, member.linkname, member.type)
        filtered = extraction_filter(copy.copy(member), path)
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


class _TarExtractionOutputs:
    """Tracks new archive entries and their implicit parent directories."""

    def __init__(self, path):
        """Starts tracking within the resolved extraction directory."""
        self._root = os.path.realpath(os.fsdecode(path))
        """The resolved extraction directory."""
        self._pending = None
        """Missing paths to check after extracting the current member."""
        self._created = {}
        """Paths created by extraction and their last observed stat results."""

    def members(self, members, path, *, unfiltered):
        """Yields members and records output before processing the next member."""
        for member in members:
            self._pending = []
            if unfiltered:
                self.before_write(member, path)
            yield member
            self._record_created()

    def before_write(self, member, path):
        """Records paths affected by the accepted member before tarfile writes."""
        if self._pending != []:
            return
        self._pending = None
        target = os.path.join(os.fsdecode(path), member.name.rstrip("/"))
        if member.issym():
            parent, name = os.path.split(target)
            target = os.path.join(os.path.realpath(parent), name)
        else:
            target = os.path.realpath(target)
        # The filter can be invoked again for link fallbacks and directory
        # metadata. The first accepted member determines the output path.
        pending = []
        while target == self._root or is_within_directory(
            self._root, os.path.dirname(target)
        ):
            try:
                current = os.lstat(target)
            except FileNotFoundError:
                pending.append(target)
            except OSError:
                break
            else:
                created = self._created.get(target)
                if created is not None and os.path.samestat(created, current):
                    pending.append(target)
                break
            if target == self._root:
                break
            target = os.path.dirname(target)
        self._pending = pending or None

    def _record_created(self):
        """Records the filesystem entries created while extracting one member."""
        for target in reversed(self._pending or ()):
            with contextlib.suppress(OSError):
                self._created[target] = os.lstat(target)
        self._pending = None

    def rollback(self):
        """Removes tracked entries and leaves other files and directories alone."""
        self._record_created()
        for target, created in reversed(self._created.items()):
            try:
                parent = os.path.dirname(target)
                if os.path.realpath(parent) != parent:
                    continue
                current = os.lstat(target)
                if not os.path.samestat(created, current):
                    continue
                if stat.S_ISDIR(current.st_mode):
                    os.rmdir(target)
                else:
                    os.unlink(target)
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
    selected members. If extraction fails, newly extracted entries are removed
    where possible. Files created by the caller or its filter are left in place.

    Where Python supports extraction filters, the `"data"` filter also runs
    while extracting. If `tar.extraction_filter` is set, it runs right before
    each member is extracted, as `tarfile` runs it, so it sees the members
    extracted before: the members it drops aren't extracted, and each one it
    keeps is checked against the ones kept before it, before it's written. It
    must not change a member's name, link target or type. It gets a copy of
    each member, so a change it makes in place doesn't reach `tar`'s members.
    Selecting :func:`tarfile.data_filter` explicitly is equivalent to the
    default.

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
    data_filter = _tar_data_filter()
    extraction_filter = getattr(tar, "extraction_filter", None)
    if extraction_filter is not None and extraction_filter is getattr(
        tarfile, "data_filter", None
    ):
        data_filter = extraction_filter
        extraction_filter = None

    checkers = []
    if extraction_filter is None:
        for fold_case in (False, True):
            _check_tar_members(members, fold_case=fold_case)
        member_filter = data_filter
    else:
        member_filter, checkers = _checked_extraction_filter(
            extraction_filter, data_filter
        )

    outputs = _TarExtractionOutputs(path)

    def track_filtered_member(member, destination):
        """Tracks the actual output path for members that pass filtering."""
        filtered = member_filter(member, destination)
        if filtered is not None:
            outputs.before_write(filtered, destination)
        return filtered

    kwargs = {} if member_filter is None else {"filter": track_filtered_member}
    tracked_members = outputs.members(members, path, unfiltered=member_filter is None)
    try:
        tar.extractall(path, tracked_members, numeric_owner=numeric_owner, **kwargs)
        for checker in checkers:
            checker.finish()
    except getattr(tarfile, "FilterError", ()) as e:
        outputs.rollback()
        raise RuntimeError(f"Attempted Path Traversal in Tar File: {e}") from e
    except BaseException:
        outputs.rollback()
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
