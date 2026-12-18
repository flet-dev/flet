import collections
import ntpath
import os
import shutil
import stat
import sys
import tarfile

_MAX_SYMLINK_HOPS = 40
"""Symlinks followed while resolving one archive path before it counts as a loop."""

_WINDOWS_ZIP_ILLEGAL_CHARS = frozenset(':<>|"?*')
"""Characters `zipfile` replaces with `_` when extracting on Windows."""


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


def _swap_ascii_case(name):
    """Swaps ASCII letter case in `name`, leaving other characters unchanged."""
    return "".join(
        ch.swapcase() if ch.isascii() and ch.isalpha() else ch for ch in name
    )


def _is_case_insensitive_dir(path):
    """
    Checks whether an existing non-empty directory `path` is case-insensitive.

    Args:
        path: Real path of the directory to inspect.

    Returns:
        `True` if `path` exists, is non-empty, and resolves ASCII case variants
            to the same directory entry, otherwise `False`.
    """
    empty = True
    try:
        with os.scandir(path) as entries:
            for idx, entry in enumerate(entries):
                empty = False
                if idx >= 32:
                    break
                swapped = _swap_ascii_case(entry.name)
                if swapped != entry.name:
                    try:
                        st = os.lstat(entry.path)
                    except OSError:
                        continue
                    if not (stat.S_ISDIR(st.st_mode) or st.st_nlink == 1):
                        continue
                    try:
                        return os.path.samestat(
                            st, os.lstat(os.path.join(path, swapped))
                        )
                    except OSError:
                        return False
    except OSError:
        return False

    if empty:
        return False

    cur = path
    while True:
        parent, name = os.path.split(cur)
        if not name or parent == cur:
            return os.path.normcase("A") == os.path.normcase("a")
        swapped = _swap_ascii_case(name)
        if swapped != name:
            try:
                return os.path.samestat(
                    os.lstat(cur), os.lstat(os.path.join(parent, swapped))
                )
            except OSError:
                return False
        cur = parent


def _is_existing_link(dest_root, cur):
    """
    Checks whether an existing path `cur` under `dest_root` is a link.

    Args:
        dest_root: Real path of the extraction root directory.
        cur: Candidate path under `dest_root`.

    Returns:
        `True` if `cur` is a symlink, junction, Windows reparse point, or
            resolves outside `dest_root`, otherwise `False`.
    """
    is_junction = getattr(os.path, "isjunction", None)
    reparse_flag = (
        getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0) if is_junction is None else 0
    )
    if os.path.islink(cur) or (is_junction is not None and is_junction(cur)):
        return True
    if not os.path.lexists(cur):
        return False
    if reparse_flag and (
        getattr(os.lstat(cur), "st_file_attributes", 0) & reparse_flag
    ):
        return True
    return not is_within_directory(dest_root, cur)


def _resolve_archive_path(parts, symlinks, *, follow_last=True, dest_root=None):
    """
    Resolves an archive path through the symlinks extracted before it.

    It walks `parts` as the OS would once the archive is extracted, replacing
    each symlink by its target, relative to the symlink's own directory. When
    `dest_root` is given, every prefix visited on the way (including prefixes
    reached through archive links) is checked for pre-existing destination
    links before any `..` component can remove it.

    Args:
        parts: Path components, relative to the extraction root.
        symlinks: Resolved symlink location to target components, for the
            symlinks extracted so far.
        follow_last: Whether to follow a symlink in the last component.
        dest_root: Optional real path of the destination directory; when given,
            existing destination links along any visited prefix cause resolution
            to fail.

    Returns:
        The resolved components, or `None` if the path leaves the extraction
            root, visits a pre-existing destination link, or follows more than
            `_MAX_SYMLINK_HOPS` symlinks.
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
        if dest_root is not None and _is_existing_link(
            dest_root, os.path.join(dest_root, *resolved)
        ):
            return None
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


def _has_existing_link_on_path(dest_root, parts):
    """
    Checks whether any existing component of `parts` under `dest_root` is a link.

    Args:
        dest_root: Real path of the extraction root directory.
        parts: Relative path components under `dest_root`.

    Returns:
        `True` if an existing prefix is a symlink, junction, or resolves outside
            `dest_root`, otherwise `False`.
    """
    cur = dest_root
    for part in parts:
        cur = os.path.join(cur, part)
        if _is_existing_link(dest_root, cur):
            return True
        if not os.path.lexists(cur):
            break
    return False


def _check_tar_members(members, *, fold_case, dest_root=None):
    """
    Checks that extracting `members` in order writes only inside the root.

    Args:
        members: `tarfile.TarInfo` objects, in extraction order.
        fold_case: Whether to compare names case-insensitively, as a
            case-insensitive file system would.
        dest_root: Optional real path of the destination directory; when given,
            existing destination components along member and link paths are
            rejected if they contain links.

    Raises:
        RuntimeError: If a member or link target escapes the root, targets an
            existing destination link, or has an unsupported type.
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
        if dest_root is not None and _has_existing_link_on_path(dest_root, parts):
            raise unsafe(member)

        # A file is written through a symlink at its own path, and a hardlink
        # that can't be created is extracted as such a file.
        resolved = _resolve_archive_path(parts, symlinks, dest_root=dest_root)
        if resolved is None:
            raise unsafe(member)
        if member.isreg():
            regular_files.add(resolved)
            continue
        if member.isdir():
            continue

        parent = _resolve_archive_path(parts[:-1], symlinks, dest_root=dest_root)
        if parent is None:
            raise unsafe(member)
        location = (*parent, parts[-1])

        if member.issym():
            target = split(member.linkname, allow_parent=True)
            target_resolved = (
                None
                if target is None
                else _resolve_archive_path(
                    (*parent, *target), symlinks, dest_root=dest_root
                )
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
            target_raw = _resolve_archive_path(
                target, symlinks, follow_last=False, dest_root=dest_root
            )
            target_resolved = _resolve_archive_path(
                target, symlinks, dest_root=dest_root
            )
            if (
                target_raw is None
                or target_resolved is None
                or target_raw in symlinks
                or target_resolved not in regular_files
            ):
                raise unsafe(member)
            regular_files.add(resolved)

    # Recheck every symlink once the full symlink graph is known so forward
    # references, multi-link cycles, and pre-existing links reached through
    # archive symlinks are rejected before extraction.
    for member, parent, target in symlink_entries:
        target_resolved = _resolve_archive_path(
            (*parent, *target), symlinks, dest_root=dest_root
        )
        if target_resolved is None:
            raise unsafe(member)


def _tar_filter_kwargs():
    """
    Returns the `TarFile.extractall()` arguments that select the `"data"` filter.

    Returns:
        `{"filter": "data"}` where Python supports extraction filters, otherwise
            an empty dict.
    """
    return {"filter": "data"} if hasattr(tarfile, "data_filter") else {}


def safe_tar_extractall(tar, path=".", members=None, *, numeric_owner=False):
    """
    Extracts a tar archive after checking that it writes only inside `path`.

    Every member must be a regular file, a directory, a symlink or a hardlink,
    with a relative name. The members are checked in order and again against
    the completed link graph, both case-sensitively and case-insensitively:
    no member, symlink target or hardlink target may lead outside `path` or
    traverse a pre-existing link in `path`, and every hardlink must resolve to
    a previously validated regular file in the selected members. Nothing is
    written if a check fails.

    Where Python supports extraction filters, the `"data"` filter also runs
    while extracting.

    Args:
        tar: Open `tarfile.TarFile` object.
        path: Destination directory.
        members: Optional member subset to extract, in extraction order.
        numeric_owner: Whether to use numeric user/group IDs.

    Raises:
        RuntimeError: If a member could write outside `path` or has an
            unsupported type.
        tarfile.TarError: If the archive can't be read.
    """
    members = list(members) if members is not None else tar.getmembers()
    dest_root = os.path.realpath(path)
    case_insensitive_dest = _is_case_insensitive_dir(dest_root)
    for fold_case in (False, True):
        _check_tar_members(
            members,
            fold_case=fold_case,
            dest_root=dest_root if (not fold_case or case_insensitive_dest) else None,
        )

    try:
        tar.extractall(
            path, members, numeric_owner=numeric_owner, **_tar_filter_kwargs()
        )
    except getattr(tarfile, "FilterError", ()) as e:
        raise RuntimeError(f"Attempted Path Traversal in Tar File: {e}") from e


def _is_windows_zip_target():
    """Returns whether `zipfile` applies Windows filename sanitization."""
    return os.path.sep == "\\"


def _has_windows_zip_rewrite(parts):
    """
    Checks whether Windows `zipfile` extraction would rewrite any component.

    On Windows (`os.path.sep == "\\\\"`), `zipfile.ZipFile._extract_member`
    replaces `:<>|"?*` with `_`, strips trailing dots and spaces from each
    component, and drops components that become empty.
    """
    return any(
        part.endswith((".", " "))
        or any(ch in _WINDOWS_ZIP_ILLEGAL_CHARS for ch in part)
        for part in parts
    )


def safe_zip_extractall(zf, path="."):
    """
    Extracts a zip archive after validating member paths.

    Every member name (including its raw `orig_filename`) must be relative,
    without a drive, a NUL byte, a backslash, or a `..` component, must not be
    rewritten by Windows `zipfile` filename sanitization on Windows, and must
    not traverse a pre-existing link in `path`. Nothing is written if a check
    fails.

    Args:
        zf: Open `zipfile.ZipFile` object.
        path: Destination directory.

    Raises:
        RuntimeError: If a member attempts to escape the destination directory.
    """
    dest_root = os.path.realpath(path)
    check_windows_rewrite = _is_windows_zip_target()
    for info in zf.infolist():
        orig_name = info.orig_filename
        orig_parts = _split_archive_path(orig_name)
        parts = _split_archive_path(info.filename)
        if (
            orig_parts is None
            or parts is None
            or (not parts and not info.is_dir())
            or (
                check_windows_rewrite
                and (
                    _has_windows_zip_rewrite(orig_parts)
                    or _has_windows_zip_rewrite(parts)
                )
            )
            or _has_existing_link_on_path(dest_root, parts)
        ):
            raise RuntimeError(f"Attempted Path Traversal in Zip File: {orig_name!r}")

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
