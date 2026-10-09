import argparse
import contextlib
import errno
import logging
import os
import platform
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Optional
from urllib.parse import quote, urlparse, urlunparse

import qrcode
from rich.console import Console
from rich.style import Style
from rich.text import Text
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from flet.app import DEFAULT_ASSETS_DIR, DISPLAY_ASSETS_DIR_SUFFIX
from flet.utils import (
    get_free_tcp_port,
    get_local_ip,
    is_linux,
    is_windows,
    open_in_browser,
    random_string,
)
from flet_cli.commands.base import BaseCommand
from flet_cli.utils.pyproject_toml import load_pyproject_toml


def resolve_assets_dir(script_dir: Path, assets_dir: Optional[str]) -> Optional[str]:
    """
    Resolve the assets directory to an existing absolute path.

    A relative path is resolved against the app's script directory. A directory
    that does not exist is dropped, because the desktop view opened with it
    would have nothing to load.

    Whether that is worth reporting depends on where the value came from.
    The value falls back to `DEFAULT_ASSETS_DIR` when neither `--assets` nor
    `FLET_ASSETS_DIR` is set, whether or not the app has such a directory, so a
    missing one is unremarkable; any other value was set by the user, so a
    missing one is a mistake worth a warning.

    Args:
        script_dir: Directory of the app being run.
        assets_dir: The `--assets` or `FLET_ASSETS_DIR` value, or
            `DEFAULT_ASSETS_DIR`, absolute or relative.

    Returns:
        The resolved absolute path, or `None` if it was not set or does not
            exist.
    """

    if not assets_dir:
        return None
    requested = assets_dir
    if not Path(assets_dir).is_absolute():
        assets_dir = str(script_dir.joinpath(assets_dir).resolve())
    if Path(assets_dir).is_dir():
        return assets_dir
    if requested != DEFAULT_ASSETS_DIR:
        print(f"Warning: assets_dir does not exist: {assets_dir}")
    return None


class Command(BaseCommand):
    """
    Run a Flet application in hot reload mode.

    Detailed usage guide: https://flet.dev/docs/getting-started/running-app
    """

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """
        Register CLI arguments for the `flet run` command.

        Args:
            parser: Argument parser configured by the command runner.
        """

        parser.add_argument(
            "script",
            type=str,
            nargs="?",
            default=".",
            help="Path to the Python script that starts your Flet app",
        )
        parser.add_argument(
            "script_args",
            type=str,
            nargs="*",
            default=[],
            metavar="args",
            help="Arguments to pass to your app script, available there as "
            "`sys.argv[1:]`. Separate them from Flet's own options with `--`, "
            "e.g. `flet run --web app.py -- --verbose`",
        )
        parser.add_argument(
            "-p",
            "--port",
            dest="port",
            type=int,
            default=None,
            help="Custom TCP or HTTP (if `--web` option is used) port to run the Flet "
            "app on. If not specified, a random port will be chosen",
        )
        parser.add_argument(
            "--host",
            dest="host",
            type=str,
            default=None,
            help='The host to run Flet web app on. Use "*" to listen on all IPs',
        )
        parser.add_argument(
            "--name",
            dest="app_name",
            type=str,
            default=None,
            help="A unique name for your app. "
            "Useful when running multiple apps on the same port",
        )
        parser.add_argument(
            "-m",
            "--module",
            dest="module",
            action="store_true",
            default=False,
            help="Treat the script as a python module path instead of a file path. "
            "Example: flet run -m my_app.main",
        )
        parser.add_argument(
            "-d",
            "--directory",
            dest="directory",
            action="store_true",
            default=False,
            help="Watch the directory of the script for changes "
            "and hot reload the app accordingly",
        )
        parser.add_argument(
            "-r",
            "--recursive",
            dest="recursive",
            action="store_true",
            default=False,
            help="Watch script directory and all its "
            "sub-directories recursively for file changes",
        )
        parser.add_argument(
            "-n",
            "--hidden",
            dest="hidden",
            action="store_true",
            default=False,
            help="Start the application with the window hidden",
        )
        parser.add_argument(
            "--no-impeller",
            dest="no_impeller",
            action="store_true",
            default=False,
            help="Render the desktop app with Skia instead of Impeller, Flutter's "
            "default renderer (or set `impeller = false` under [tool.flet]) "
            "[env: FLET_NO_IMPELLER=]",
        )
        parser.add_argument(
            "-w",
            "--web",
            dest="web",
            action="store_true",
            default=False,
            help="Launch the Flet app as a dynamic website and automatically "
            "open it in your web browser after startup",
        )
        parser.add_argument(
            "--ios",
            dest="ios",
            action="store_true",
            default=False,
            help="Launch the app on an iOS device",
        )
        parser.add_argument(
            "--android",
            dest="android",
            action="store_true",
            default=False,
            help="Launch the app on an Android device",
        )
        parser.add_argument(
            "-a",
            "--assets",
            dest="assets_dir",
            type=str,
            default=None,
            help="Path to a directory containing static assets "
            "used by the app (e.g. images, fonts); overrides the app's own "
            f"`assets_dir` (default: {DEFAULT_ASSETS_DIR}) [env: FLET_ASSETS_DIR=]",
        )
        parser.add_argument(
            "--ignore-dirs",
            dest="ignore_dirs",
            type=str,
            default=None,
            help="Comma-separated list of directories to ignore when watching for "
            "file changes, relative to the script directory. The `.flet` directory "
            "is always ignored",
        )

    def handle(self, options: argparse.Namespace) -> None:
        """
        Resolve runtime settings, start file watching, and run hot-reload loop.

        This method prepares the script/module path, selects transport
        configuration (port or UDS), resolves assets and ignore directories,
        starts file watching, then starts the child app process through
        `Handler`, and keeps the observer running until termination.

        If starting the observer raises `OSError`, for example because the
        Linux inotify watch or instance limit is reached, a warning is printed
        and the app runs without reloading on changes.

        The `.flet/` directory is always ignored by the file watcher: `flet run` starts
        the app with its working directory set to `.flet/storage/data` and its temp
        directory set to `.flet/storage/temp`, so files the app writes through relative
        paths or `tempfile` are not code changes. Ignored directories are matched both
        as given and with symlinks resolved, because events carry one form or the other
        depending on the platform and on how the script path was given.

        An assets directory set with `--assets` or `FLET_ASSETS_DIR` is exported
        to the app as an absolute `FLET_ASSETS_DIR` even when it doesn't exist,
        so the user's choice still overrides the app's own `assets_dir`, and a
        warning names the missing directory. The `"assets"` default is not
        exported, so the app's own `assets_dir` applies.

        The desktop client is opened from this process, whose working directory
        is where `flet run` was started, so `[tool.flet].desktop_flavor` of the
        nearest `pyproject.toml` at or above the app's script is exported as
        `FLET_DESKTOP_FLAVOR` when that variable is not set. That file may belong
        to an enclosing project rather than the app, so if it can't be read or
        parsed it is ignored instead of stopping the app.

        Args:
            options: Parsed command options produced by :meth:`add_arguments`.
        """

        if options.verbose > 0:
            logging.basicConfig(
                level=logging.DEBUG if options.verbose > 1 else logging.INFO
            )

        from flet.utils.pip import (
            ensure_flet_desktop_package_installed,
            ensure_flet_web_package_installed,
        )

        # `--web`, `--ios` and `--android` all serve the app over the web server
        # (and none of them opens a native window), so need only `flet-web`.
        if options.web or options.ios or options.android:
            ensure_flet_web_package_installed()
        else:
            ensure_flet_desktop_package_installed()

        if options.module:
            script_path = Path(options.script.replace(".", "/"))
            if script_path.is_dir():
                script_path = script_path.joinpath("__main__.py")
            else:
                script_path = script_path.with_suffix(".py")
        else:
            script_path = Path(options.script)
            if not script_path.is_absolute():
                script_path = Path(os.getcwd()).joinpath(script_path).resolve()
            if script_path.is_dir():
                script_path = script_path.joinpath("main.py")

        script_dir = script_path.parent
        project_dir = Path(script_dir)

        get_pyproject = load_pyproject_toml(project_dir)

        config_platform = {"Darwin": "macos", "Windows": "windows"}.get(
            platform.system(), "linux"
        )
        impeller = get_pyproject(f"tool.flet.{config_platform}.impeller")
        if impeller is None:
            impeller = get_pyproject("tool.flet.impeller")
        no_impeller = options.no_impeller or impeller is False
        if options.no_impeller and (options.web or options.ios or options.android):
            print("Warning: --no-impeller applies only to the desktop app.")

        flavor_dir = next(
            (
                d
                for d in [script_dir.resolve(), *script_dir.resolve().parents]
                if d.joinpath("pyproject.toml").is_file()
            ),
            None,
        )
        desktop_flavor = None
        if flavor_dir:
            with contextlib.suppress(OSError, ValueError, AttributeError, TypeError):
                desktop_flavor = load_pyproject_toml(flavor_dir)(
                    "tool.flet.desktop_flavor"
                )
        if desktop_flavor and not os.environ.get("FLET_DESKTOP_FLAVOR"):
            os.environ["FLET_DESKTOP_FLAVOR"] = str(desktop_flavor)

        if get_pyproject("tool.flet.app.path"):
            script_dir = script_dir.joinpath(get_pyproject("tool.flet.app.path"))
            script_path = script_dir.joinpath(
                os.path.basename(script_path),
            )

        if not script_path.exists():
            print(f"File or directory not found: {script_path}")
            sys.exit(1)

        port = options.port
        if port is None and (options.ios or options.android):
            port = 8551
        elif port is None and (is_windows() or options.web):
            port = get_free_tcp_port()

        uds_path = None
        if port is None and not is_windows():
            uds_path = str(Path(tempfile.gettempdir()).joinpath(random_string(10)))

        requested_assets_dir = options.assets_dir or os.getenv("FLET_ASSETS_DIR")
        assets_dir = resolve_assets_dir(
            script_dir, requested_assets_dir or DEFAULT_ASSETS_DIR
        )
        exported_assets_dir = (
            str(script_dir.joinpath(requested_assets_dir).resolve())
            if requested_assets_dir
            else None
        )

        ignore_dirs = []
        for directory in options.ignore_dirs.split(",") if options.ignore_dirs else []:
            ignore_dir = script_dir.joinpath(directory)
            ignore_dirs.extend(
                dict.fromkeys([os.path.abspath(ignore_dir), str(ignore_dir.resolve())])
            )

        # Dev-mode app storage under a hidden, Flet-namespaced `.flet/` dir so
        # it stays out of the way and is git-ignored. Mirrors a built app: the
        # data dir becomes the process cwd; data/cache/temp map to the three
        # FLET_APP_STORAGE_* env vars.
        flet_storage_dir = project_dir / ".flet" / "storage"
        flet_app_data_dir = flet_storage_dir / "data"
        flet_app_cache_dir = flet_storage_dir / "cache"
        flet_app_temp_dir = flet_storage_dir / "temp"
        for d in (flet_app_data_dir, flet_app_cache_dir, flet_app_temp_dir):
            d.mkdir(parents=True, exist_ok=True)
        # Self-ignore the whole `.flet/` dir in any repo, independent of the
        # project's root .gitignore.
        flet_dir = project_dir / ".flet"
        flet_gitignore = flet_dir / ".gitignore"
        if not flet_gitignore.exists():
            flet_gitignore.write_text("*\n", encoding="utf-8")
        # Drop a short note explaining what this dir is, next to .gitignore.
        flet_readme = flet_dir / "README.md"
        if not flet_readme.exists():
            flet_readme.write_text(
                "# `.flet/`\n"
                "\n"
                "This directory is created by `flet run` to hold per-project "
                "development state. It is local to your machine, safe to delete "
                "(it will be recreated on the next run), and git-ignored via the "
                "`.gitignore` next to this file.\n"
                "\n"
                "While `flet run` is active, your app's working directory is "
                "`storage/data` and the three storage locations are exposed to "
                "your Python code through the `FLET_APP_STORAGE_*` environment "
                "variables — matching how a packaged app behaves on a device.\n"
                "\n"
                "## `storage/`\n"
                "\n"
                "- **`data/`** (`FLET_APP_STORAGE_DATA`) — durable application "
                "data: databases, settings, user files. This is also the "
                "process current working directory, so relative paths "
                '(e.g. `sqlite3.connect("my.db")`) land here. Persists across '
                "runs; the equivalent of this dir is preserved across app "
                "updates on a device.\n"
                "- **`cache/`** (`FLET_APP_STORAGE_CACHE`) — regenerable cache "
                "data. The OS may purge the equivalent dir on a device under "
                "storage pressure, so only store things you can rebuild.\n"
                "- **`temp/`** (`FLET_APP_STORAGE_TEMP`) — throwaway scratch "
                "space. Python's `tempfile` is pointed here too. May be cleared "
                "at any time.\n",
                encoding="utf-8",
            )
        # On Windows a leading dot doesn't hide a dir (that's a POSIX
        # convention); set the FILE_ATTRIBUTE_HIDDEN attribute explicitly so
        # `.flet/` stays out of Explorer / file pickers like it does elsewhere.
        if is_windows():
            try:
                import ctypes

                FILE_ATTRIBUTE_HIDDEN = 0x02
                ctypes.windll.kernel32.SetFileAttributesW(
                    str(flet_dir), FILE_ATTRIBUTE_HIDDEN
                )
            except Exception:
                pass

        ignore_dirs.extend(
            dict.fromkeys([os.path.abspath(flet_dir), str(flet_dir.resolve())])
        )

        my_event_handler = Handler(
            args=[sys.executable, "-u"]
            + ["-m"] * options.module
            + [options.script if options.module else script_path]
            + list(options.script_args),
            watch_directory=options.directory or options.recursive,
            script_path=str(script_path),
            port=port,
            host=options.host,
            page_name=options.app_name,
            uds_path=uds_path,
            web=options.web,
            ios=options.ios,
            android=options.android,
            hidden=options.hidden,
            no_impeller=no_impeller,
            assets_dir=assets_dir,
            exported_assets_dir=exported_assets_dir,
            ignore_dirs=ignore_dirs,
            flet_app_data_dir=str(flet_app_data_dir),
            flet_app_cache_dir=str(flet_app_cache_dir),
            flet_app_temp_dir=str(flet_app_temp_dir),
            verbose=options.verbose,
        )

        my_observer = Observer()
        my_observer.schedule(my_event_handler, script_dir, recursive=options.recursive)
        try:
            my_observer.start()
        except OSError as e:
            hint = (
                " To enable it, raise the inotify limits: "
                "https://flet.dev/docs/getting-started/running-app#linux-inotify-limits"
                if is_linux() and e.errno in (errno.ENOSPC, errno.EMFILE)
                else ""
            )
            print(
                f"Warning: file watching is unavailable ({e.strerror or e}), "
                f"so the app won't reload on changes.{hint}"
            )
            my_observer = None

        my_event_handler.start_process()

        try:
            while True:
                if my_event_handler.terminate.wait(1):
                    break
        except KeyboardInterrupt:
            pass

        # `pid_file` is set only by `Handler.open_flet_view_and_wait`, so it is
        # `None` unless there is a window to close.
        if my_event_handler.pid_file is not None:
            from flet_desktop import close_flet_view

            close_flet_view(my_event_handler.pid_file)

        if my_observer is not None:
            my_observer.stop()
            my_observer.join()

        if my_event_handler.error:
            print(f"Error: {my_event_handler.error}")
            sys.exit(1)


class Handler(FileSystemEventHandler):
    """
    File-system event handler that manages app process lifecycle for hot reload.

    The handler starts the Python app process, watches for code changes, and
    restarts the process when relevant files change. It also handles launch of
    desktop view or browser/QR output depending on runtime mode.
    """

    def __init__(
        self,
        args,
        watch_directory,
        script_path,
        port,
        host,
        page_name,
        uds_path,
        web,
        ios,
        android,
        hidden,
        no_impeller,
        assets_dir,
        exported_assets_dir,
        ignore_dirs,
        flet_app_data_dir,
        flet_app_cache_dir,
        flet_app_temp_dir,
        verbose,
    ) -> None:
        super().__init__()
        self.args = args
        self.watch_directory = watch_directory
        self.script_path = script_path
        self.port = port
        self.host = host
        self.page_name = page_name
        self.uds_path = uds_path
        self.web = web
        self.ios = ios
        self.android = android
        self.hidden = hidden
        self.no_impeller = no_impeller
        self.assets_dir = assets_dir
        self.exported_assets_dir = exported_assets_dir
        self.ignore_dirs = ignore_dirs
        self.last_time = time.time()
        self.is_running = False
        self.fvp = None
        self.pid_file = None
        self.page_url_prefix = f"PAGE_URL_{time.time()}"
        self.page_url = None
        self.flet_app_data_dir = flet_app_data_dir
        self.flet_app_cache_dir = flet_app_cache_dir
        self.flet_app_temp_dir = flet_app_temp_dir
        self.verbose = verbose
        self.terminate = threading.Event()
        # Why the desktop view could not be opened, if it could not.
        self.error = None

    def start_process(self):
        """
        Start the application subprocess with computed Flet environment variables.

        The method configures server/display settings, storage paths, encoding
        behavior, and then starts background output processing.
        """

        p_env = {**os.environ}
        if self.web or self.ios or self.android:
            p_env["FLET_FORCE_WEB_SERVER"] = "true"

            # force page name for ios
            if self.ios or self.android:
                p_env["FLET_WEB_APP_PATH"] = "/".join(Path(self.script_path).parts[-2:])
        if self.port is not None:
            p_env["FLET_SERVER_PORT"] = str(self.port)
        if self.host is not None:
            p_env["FLET_SERVER_IP"] = str(self.host)
        if self.page_name:
            p_env["FLET_WEB_APP_PATH"] = self.page_name
        if self.uds_path is not None:
            p_env["FLET_SERVER_UDS_PATH"] = self.uds_path
        if self.exported_assets_dir is not None:
            p_env["FLET_ASSETS_DIR"] = self.exported_assets_dir
        # The app runs with its cwd set to the storage directory below, so a
        # relative path the user typed in their shell has to be resolved here
        # while that meaning still holds.
        web_path = p_env.get("FLET_WEB_PATH")
        if web_path and not Path(web_path).is_absolute():
            p_env["FLET_WEB_PATH"] = str(Path(web_path).resolve())

        p_env["FLET_DISPLAY_URL_PREFIX"] = self.page_url_prefix
        if self.verbose > 0:
            p_env["FLET_LOG_LEVEL"] = "debug" if self.verbose > 1 else "info"

        p_env["FLET_APP_STORAGE_DATA"] = self.flet_app_data_dir
        p_env["FLET_APP_STORAGE_CACHE"] = self.flet_app_cache_dir
        p_env["FLET_APP_STORAGE_TEMP"] = self.flet_app_temp_dir

        # Point Python's temp machinery at the project-local temp dir so
        # tempfile.gettempdir() agrees with FLET_APP_STORAGE_TEMP and dev scratch
        # stays inside the git-ignored .flet/.
        p_env["TMPDIR"] = self.flet_app_temp_dir
        p_env["TEMP"] = self.flet_app_temp_dir
        p_env["TMP"] = self.flet_app_temp_dir

        # We launch the app with cwd = the data dir (matches a built app, where
        # the app bundle is read-only and writes go to app-support). Keep the
        # app importable by putting the original working directory — where
        # `flet run` was invoked and where `-m` modules resolve — on PYTHONPATH.
        invocation_cwd = os.getcwd()
        existing_pythonpath = p_env.get("PYTHONPATH", "")
        p_env["PYTHONPATH"] = (
            invocation_cwd + os.pathsep + existing_pythonpath
            if existing_pythonpath
            else invocation_cwd
        )

        p_env["PYTHONIOENCODING"] = "utf-8"
        p_env["PYTHONWARNINGS"] = "default::DeprecationWarning"

        self.p = subprocess.Popen(
            self.args,
            env=p_env,
            cwd=self.flet_app_data_dir,
            stdout=subprocess.PIPE,
            encoding="utf-8",
        )

        self.is_running = True
        th = threading.Thread(target=self.print_output, args=[self.p], daemon=True)
        th.start()

    def on_any_event(self, event):
        """
        React to file-system events and trigger a debounced process restart.

        Events coming from ignored directories are skipped; a path on another
        drive than an ignored directory (Windows) is never inside it. Restart is
        performed for create/modify/delete/move events either on the target
        script or within the watched directory tree.
        """

        child = os.path.abspath(event.src_path)
        for directory in self.ignore_dirs:
            try:
                common = os.path.commonpath([directory, child])
            except ValueError:
                continue
            if os.path.commonpath([directory]) == common:
                return

        if (
            self.watch_directory or event.src_path == self.script_path
        ) and event.event_type in ["modified", "deleted", "created", "moved"]:
            current_time = time.time()
            if (current_time - self.last_time) > 0.5 and self.is_running:
                self.last_time = current_time
                th = threading.Thread(target=self.restart_program, args=(), daemon=True)
                th.start()

    def print_output(self, p):
        """
        Stream subprocess output and react to initial app display URL signal.

        When a display URL line is detected, this method either prints/open it,
        renders a QR code for mobile mode, or opens desktop view and waits for
        that process to finish.

        The app reports its resolved assets directory on a line of its own just
        before the URL line. It replaces `assets_dir`, so the desktop view opens
        with the directory the app uses, including one set with `ft.run()`.

        Args:
            p: Running child process whose stdout is consumed.
        """

        while True:
            line = p.stdout.readline()
            if not line:
                break
            line = line.rstrip("\r\n")
            assets_line_prefix = self.page_url_prefix + DISPLAY_ASSETS_DIR_SUFFIX
            if line.startswith(assets_line_prefix):
                self.assets_dir = line[len(assets_line_prefix) + 1 :] or None
            elif line.startswith(self.page_url_prefix):
                if not self.page_url:
                    parts = line[len(self.page_url_prefix) + 1 :].split(" ", 1)
                    self.page_url = parts[0]
                    if len(parts) > 1 and parts[1] == "flet_app_hidden":
                        self.hidden = True
                    if (
                        self.page_url.startswith("http")
                        and not self.ios
                        and not self.android
                    ):
                        print(self.page_url)
                    if self.ios or self.android:
                        self.print_qr_code(self.page_url, self.android)
                    elif self.web:
                        open_in_browser(self.page_url)
                    else:
                        th = threading.Thread(
                            target=self.open_flet_view_and_wait, args=(), daemon=True
                        )
                        th.start()
            else:
                print(line)

    def open_flet_view_and_wait(self):
        """
        Open desktop view for the current page URL and block until it exits.

        After the desktop view process exits, or when it cannot be opened, the
        child app process is terminated and the handler termination event is
        set. A desktop view that cannot be opened, such as on a system without
        a Flet desktop client build, is recorded in `error`.
        """

        try:
            from flet_desktop import explain_client_exit, open_flet_view

            self.fvp, self.pid_file = open_flet_view(
                self.page_url,
                self.assets_dir,
                self.hidden,
                no_impeller=self.no_impeller,
                app_dir=os.path.dirname(self.script_path),
            )
            returncode = self.fvp.wait()
            explain_client_exit(returncode)
            if returncode != 0:
                self.error = f"Desktop client exited with status {returncode}."
        except Exception as e:
            # Exceptions in this worker must reach the CLI main thread.
            self.error = str(e) or type(e).__name__
        finally:
            self.p.send_signal(signal.SIGTERM)
            try:
                self.p.wait(2)
            except subprocess.TimeoutExpired:
                self.p.kill()
            self.terminate.set()

    def restart_program(self):
        """
        Restart the child app process used for hot reload.

        The current process is terminated first, then a fresh process is started
        with the same runtime arguments and environment.
        """

        self.is_running = False
        self.p.send_signal(signal.SIGTERM)
        self.p.wait()
        self.start_process()

    def print_qr_code(self, orig_url: str, android: bool):
        """
        Print a LAN URL and terminal QR code for connecting from a mobile device.

        The link encoded in the QR code is also printed as text below it, so it
        can be opened on the device when the code can't be scanned or shown.

        Args:
            orig_url: URL emitted by the running app process.
            android: Whether to generate an Android launcher URL format.
        """

        u = urlparse(orig_url)
        ip_addr = get_local_ip()
        lan_url = urlunparse(
            (u.scheme, f"{ip_addr}:{u.port}", u.path, None, None, None)
        )
        # self.clear_console()
        print("App is running on:", lan_url)
        print("")
        qr_url = (
            urlunparse(
                (
                    "https",
                    "android.flet.dev",
                    quote(f"{ip_addr}:{u.port}{u.path}", safe="/"),
                    None,
                    None,
                    None,
                )
            )
            if android
            else urlunparse(
                ("flet", "flet-host", quote(lan_url, safe=""), None, None, None)
            )
        )
        if print_terminal_qr_code(qr_url):
            print("")
            print("Scan QR code above with Camera app, or open on the device:")
        else:
            print("Open on the device:")
        print(qr_url)

    def clear_console(self):
        """
        Clear the current terminal screen on supported platforms.
        """

        if platform.system() == "Windows":
            if platform.release() in {"10", "11"}:
                subprocess.run(
                    "", shell=True
                )  # Needed to fix a bug regarding Windows 10; not sure about Windows 11
                print("\033c", end="")
            else:
                subprocess.run(["cls"])
        else:  # Linux and Mac
            print("\033c", end="")


def print_terminal_qr_code(data: str) -> bool:
    """
    Print `data` as a QR code to the terminal.

    The code is normally drawn with the half-block characters `▀`, `▄` and `█`,
    which fit two rows of modules into each line. How they look depends on the
    console font, and CJK console fonts often lack `▀` and draw `▄` and `█` two
    cells wide, which smears the code beyond scanning. On a console likely using
    such a font (see `is_cjk_console()`), the code is therefore drawn with
    background colors instead, two spaces per module, which no font can distort.
    That takes one line per module, twice the height of half blocks, so it is
    not used elsewhere, and its quiet zone is two modules instead of the usual
    four, which scanners tolerate, to keep it compact. When the console window
    is too small to show the whole code, a line below it asks to enlarge the
    window or zoom out.

    Args:
        data: The text to encode.

    Returns:
        `True` if the code was printed, `False` if the output can show neither
            form: it is not a color terminal on a CJK console, and its encoding
            lacks the half blocks, as with a legacy code page when redirected.
    """

    console = Console(highlight=False)
    if is_cjk_console() and console.color_system and not console.no_color:
        qr = qrcode.QRCode(border=2)
        qr.add_data(data)
        matrix = qr.get_matrix()
        light, dark = Style(bgcolor="bright_white"), Style(bgcolor="black")
        code = Text()
        for row in matrix:
            for module in row:
                code.append("  ", dark if module else light)
            code.append("\n")
        console.print(code, end="", soft_wrap=True)
        if console.width < 2 * len(matrix) or console.height < len(matrix) + 4:
            console.print("Enlarge the window or zoom out to show the whole QR code.")
        return True

    try:
        "\u2580\u2584\u2588\u00a0".encode(sys.stdout.encoding or "utf-8")
    except (LookupError, UnicodeEncodeError):
        return False
    qr = qrcode.QRCode()
    qr.add_data(data)
    qr.print_ascii(invert=True)
    return True


def is_cjk_console() -> bool:
    """
    Tell whether the console likely uses a CJK font.

    On Windows, that is when the console's output code page, or the OEM code page
    that new consoles start with, is Japanese (932), Simplified Chinese (936),
    Korean (949) or Traditional Chinese (950). Elsewhere, it is when the
    character-type locale (`LC_ALL`, `LC_CTYPE` or `LANG`) is Chinese, Japanese
    or Korean.

    Returns:
        `True` if the console likely uses a CJK font, `False` otherwise.
    """

    if is_windows():
        import ctypes

        kernel32 = ctypes.windll.kernel32
        code_pages = {kernel32.GetConsoleOutputCP(), kernel32.GetOEMCP()}
        return not code_pages.isdisjoint({932, 936, 949, 950})
    locale_name = (
        os.environ.get("LC_ALL")
        or os.environ.get("LC_CTYPE")
        or os.environ.get("LANG")
        or ""
    )
    return locale_name.lower().startswith(("zh", "ja", "ko"))
