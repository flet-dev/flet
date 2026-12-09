import argparse
import os
import sys
from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.prompt import Confirm
from rich.style import Style
from rich.table import Table

import flet.version
from flet_cli.commands.base import BaseCommand
from flet_cli.utils.clean_targets import (
    CleanTarget,
    check_protected,
    dir_size,
    drop_nested,
    format_size,
    get_build_target,
    get_cache_targets,
    get_sdk_targets,
    remove_path,
)

error_style = Style(color="red1", bold=True)
success_style = Style(color="green", bold=True)
console = Console(log_path=False)


class Command(BaseCommand):
    """
    Delete the build output of a Flet app, and optionally Flet's caches and SDKs.

    By default, removes the `build` directory created by `flet build` and
    `flet debug` in the given app directory: the Flutter bootstrap project,
    cached artifacts, and generated output.

    `--cache` also removes the files Flet downloads as it builds and runs apps,
    and `--sdks` the SDKs Flet installed. Both show what will be deleted, with
    sizes, and ask before deleting anything. `--unused` limits them to what the
    installed Flet version doesn't use.
    """

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """
        Register command-line options for cleaning an app and Flet's caches.

        Args:
            parser: Argument parser configured by the command runner.
        """

        parser.add_argument(
            "python_app_path",
            type=str,
            nargs="?",
            default=".",
            help="Path to a directory with a Flet Python program "
            "whose `build` directory should be deleted",
        )
        parser.add_argument(
            "--cache",
            action="store_true",
            default=False,
            help="Also delete the files Flet downloads as it builds and runs apps: "
            "the build cache (`~/.flet/cache`, or the downloads Flet wrote into "
            "`FLET_CACHE_DIR` when it is set) and the desktop clients in "
            "`~/.flet/client`. They are downloaded again when needed",
        )
        parser.add_argument(
            "--sdks",
            action="store_true",
            default=False,
            help="Also delete the SDKs Flet installed: the Flutter SDKs in "
            "`~/flutter`, the JDKs in `~/java` and the Android SDK in "
            "`~/Android/sdk` (Android emulators that use it stop working until it "
            "is installed again). The SDK at Android Studio's default location, and "
            "an SDK that `PATH`, `FLUTTER_ROOT`, `JAVA_HOME`, `ANDROID_HOME` or "
            "`ANDROID_SDK_ROOT` point to, are kept. "
            "The SDKs are downloaded again when a build needs them",
        )
        parser.add_argument(
            "--unused",
            action="store_true",
            default=False,
            help="Delete only what the installed Flet version doesn't use: older "
            "Flutter SDKs and JDKs, and the cached downloads and desktop clients "
            "of other versions. The app's `build` directory and the Android SDK "
            "are kept. Applies to `--cache` and `--sdks`, or to both when neither "
            "is given",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Show what would be deleted, with sizes, without deleting anything",
        )
        parser.add_argument(
            "-y",
            "--yes",
            dest="non_interactive",
            action="store_true",
            default=False,
            help="Delete without asking for confirmation. Required with `--cache` "
            "or `--sdks` when the input is not a terminal",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            default=False,
            help="Delete the app's `build` directory even when it was not created "
            "by `flet build` or `flet debug`",
        )

    def handle(self, options: argparse.Namespace) -> None:
        """
        Delete the selected directories and files.

        Args:
            options: Parsed command-line options.
        """

        app_path = Path(options.python_app_path).resolve()
        if not app_path.is_dir():
            console.print(
                "Path to Flet app does not exist or is not a directory: "
                f"{_escape(app_path)}",
                style=error_style,
            )
            sys.exit(1)

        build_target = get_build_target(app_path, force=options.force)
        if build_target is not None and build_target.keep_reason is None:
            check_protected(build_target, app_path)
        unused = options.unused
        cache = options.cache or (unused and not options.sdks)
        sdks = options.sdks or (unused and not options.cache)
        if not cache and not sdks:
            self._clean_build_dir(app_path, build_target, options)
            return

        # `--unused` keeps the app's `build` directory, which this Flet uses.
        targets: list[CleanTarget] = (
            [build_target] if build_target and not unused else []
        )
        if cache:
            targets += get_cache_targets(flet.version.flet_version or None, unused)
        if sdks:
            targets += get_sdk_targets(_flutter_version(), unused)
        for target in targets:
            if target.keep_reason is None:
                check_protected(target, app_path)

        to_delete = drop_nested([t for t in targets if t.keep_reason is None])
        kept = [t for t in targets if t.keep_reason is not None]

        if not to_delete:
            console.print("Nothing to clean.")
            self._print_kept(kept)
            return

        with console.status("Measuring...", spinner="dots"):
            for target in to_delete:
                target.size = dir_size(target.path)

        verb = "would be" if options.dry_run else "will be"
        console.print(f"The following {verb} deleted:\n")
        self._print_targets(to_delete)
        self._print_kept(kept)

        if options.dry_run:
            return

        if not options.non_interactive:
            if not sys.stdin.isatty():
                console.print(
                    "Re-run with --yes to delete without confirmation.",
                    style=error_style,
                )
                sys.exit(1)
            if not Confirm.ask("Delete them?", default=False):
                console.print("Nothing was deleted.")
                return

        freed = 0
        failed: list[tuple[CleanTarget, OSError]] = []
        for target in to_delete:
            if options.verbose > 0:
                console.print(f"[cyan]Deleting[/cyan] {_escape(target.path)}")
            try:
                remove_path(target.path)
                freed += target.size or 0
            except FileNotFoundError:
                pass
            except OSError as e:
                failed.append((target, e))

        console.print(
            f"Deleted {len(to_delete) - len(failed)} of {len(to_delete)} "
            f"items, {format_size(freed)} freed.",
            style=success_style if not failed else None,
        )
        if failed:
            for target, e in failed:
                console.print(
                    f"Could not delete {target.label} at {_escape(target.path)}: "
                    f"{_escape(e)}",
                    style=error_style,
                )
            if any(isinstance(e, PermissionError) for _, e in failed):
                console.print(
                    "Close running Flet apps and SDK tools that may use these "
                    "files, then run `flet clean` again."
                )
            sys.exit(1)

    def _clean_build_dir(
        self,
        app_path: Path,
        target: CleanTarget | None,
        options: argparse.Namespace,
    ) -> None:
        """
        Delete the app's `build` directory, the default `flet clean` action.

        Args:
            app_path: Resolved app directory.
            target: The app's `build` directory, or `None` when there is none.
            options: Parsed command-line options.
        """

        if target is None:
            console.print(
                "Nothing to clean: no `build` directory at "
                f"{_escape(app_path / 'build')}."
            )
            return

        if target.keep_reason is not None:
            console.print(
                f"Not deleting {_escape(target.path)}: {target.keep_reason}.",
                style=error_style,
            )
            if not options.dry_run:
                sys.exit(1)
            return

        if options.dry_run:
            console.print(
                f"Would delete build directory: {_escape(target.path)} "
                f"({format_size(dir_size(target.path))})"
            )
            return

        if options.verbose > 0:
            console.print(f"[cyan]Deleting[/cyan] {_escape(target.path)}")

        try:
            remove_path(target.path)
        except OSError as e:
            console.print(
                f"Error deleting build directory {_escape(target.path)}: {_escape(e)}",
                style=error_style,
            )
            sys.exit(1)

        console.print(
            f"Removed build directory: {_escape(target.path)}", style=success_style
        )

    def _print_targets(self, targets: list[CleanTarget]) -> None:
        """
        Print the directories to delete, with their sizes and a total.

        Args:
            targets: Measured targets.
        """

        table = Table(box=None, show_header=False, pad_edge=False, padding=(0, 2))
        table.add_column()
        table.add_column(overflow="fold")
        table.add_column(justify="right", no_wrap=True)
        table.add_column(style="dim")
        for target in targets:
            table.add_row(
                target.label,
                _escape(_display_path(target.path)),
                format_size(target.size or 0),
                target.note or "",
            )
        table.add_row("", "", "", "")
        table.add_row(
            "Total",
            "",
            format_size(sum(t.size or 0 for t in targets)),
            "",
            style="bold",
        )
        console.print(table)

    def _print_kept(self, targets: list[CleanTarget]) -> None:
        """
        Print the directories that are kept, and why.

        Args:
            targets: Kept targets.
        """

        if not targets:
            return
        console.print("\nKept:")
        for target in targets:
            console.print(
                f"  {target.label} at {_escape(_display_path(target.path))}: "
                f"{target.keep_reason}"
            )
        console.print()


def _flutter_version() -> str | None:
    """
    Return the Flutter version the installed Flet uses, or `None` when unknown.

    `flet.version` reports an unknown version as `"0"`.
    """

    version = flet.version.flutter_version
    return version if version and version != "0" else None


def _display_path(path: Path) -> str:
    """
    Shorten a path below the working directory to a relative path, and one
    below the home directory to `~/...` (also when the working directory is
    the home directory).

    Args:
        path: Absolute path.
    """

    try:
        cwd = Path.cwd()
        if cwd != Path.home():
            return str(path.relative_to(cwd))
    except (OSError, ValueError):
        pass
    try:
        return os.path.join("~", path.relative_to(Path.home()))
    except ValueError:
        return str(path)


def _escape(value: object) -> str:
    """
    Return `value` as text that Rich prints as is, even with `[` in it.

    Args:
        value: A path, an error or any other value.
    """

    return escape(str(value))
