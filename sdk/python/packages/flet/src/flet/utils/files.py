import ntpath
import os
import posixpath
import shutil
import stat
import sys
import tarfile


def is_within_directory(directory, target):
    """
    Checks whether `target` is located within `directory`.

    Args:
        directory: Base directory path.
        target: Candidate path to validate.

    Returns:
        `True` if `target` resolves under `directory`, otherwise `False`.
    """
    real_directory = os.path.realpath(os.path.abspath(directory))
    real_target = os.path.realpath(os.path.abspath(target))

    try:
        return os.path.commonpath([real_directory, real_target]) == real_directory
    except ValueError:
        return False


def _is_unsafe_archive_path(name: str) -> bool:
    if "\x00" in name:
        return True
    if name.startswith(("/", "\\")) or ntpath.splitdrive(name)[0]:
        return True
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    return ".." in parts


def safe_tar_extractall(tar, path=".", members=None, *, numeric_owner=False):
    """
    Extracts a tar archive after validating member paths and link targets.

    The function prevents path traversal by ensuring each archive member,
    including symlink and hardlink targets, resolves within the destination
    directory and rejects special device/FIFO entries.

    Args:
        tar: Open `tarfile.TarFile` object.
        path: Destination directory.
        members: Optional member subset to extract.
        numeric_owner: Whether to use numeric user/group IDs.

    Raises:
        RuntimeError: If a member attempts to escape the destination directory
            or has an unsafe member type.
    """
    target_members = list(members) if members is not None else tar.getmembers()
    real_root = os.path.realpath(os.path.abspath(path))
    seen_symlinks: set[str] = set()

    for member in target_members:
        name = member.name
        if _is_unsafe_archive_path(name):
            raise RuntimeError("Attempted Path Traversal in Tar File")

        norm_rel = posixpath.normpath(name.replace("\\", "/"))
        if norm_rel != ".":
            parts = norm_rel.split("/")
            for i in range(1, len(parts)):
                if "/".join(parts[:i]).lower() in seen_symlinks:
                    raise RuntimeError("Attempted Path Traversal in Tar File")

        member_path = os.path.join(real_root, norm_rel)
        if not is_within_directory(real_root, member_path):
            raise RuntimeError("Attempted Path Traversal in Tar File")

        if member.issym() or member.islnk():
            link = member.linkname
            if (
                not link
                or "\x00" in link
                or link.startswith(("/", "\\"))
                or ntpath.splitdrive(link)[0]
            ):
                raise RuntimeError("Attempted Path Traversal in Tar File")
            norm_link = link.replace("\\", "/")
            if member.islnk() and posixpath.normpath(norm_link).lower() in seen_symlinks:
                raise RuntimeError("Attempted Path Traversal in Tar File")
            link_base = real_root if member.islnk() else os.path.dirname(member_path)
            link_target = os.path.join(link_base, norm_link)
            if not is_within_directory(real_root, link_target):
                raise RuntimeError("Attempted Path Traversal in Tar File")
            if member.issym() and norm_rel != ".":
                seen_symlinks.add(norm_rel.lower())
        elif not (member.isreg() or member.isdir()):
            raise RuntimeError(f"Unsupported tar member type: {name!r}")

    extract_kwargs = {"numeric_owner": numeric_owner}
    if hasattr(tarfile, "data_filter"):
        extract_kwargs["filter"] = "data"
    try:
        tar.extractall(path, target_members, **extract_kwargs)
    except tarfile.TarError as exc:
        raise RuntimeError(f"Attempted Path Traversal in Tar File: {exc}") from exc


def safe_zip_extractall(zf, path="."):
    """
    Extracts a zip archive after validating member paths.

    The function prevents path traversal by ensuring each archive member resolves
    within the destination directory.

    Args:
        zf: Open `zipfile.ZipFile` object.
        path: Destination directory.

    Raises:
        RuntimeError: If a member attempts to escape the destination directory.
    """
    for member in zf.namelist():
        if _is_unsafe_archive_path(member):
            raise RuntimeError("Attempted Path Traversal in Zip File")
        member_path = os.path.join(path, member)
        if not is_within_directory(path, member_path):
            raise RuntimeError("Attempted Path Traversal in Zip File")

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
