"""
Launch a `flet build` output and check that the app starts.

The build-test app prints `FLET_BUILD_TEST_READY` once `main()` has built the
page, and writes the same text to the file named by the
`FLET_BUILD_TEST_READY_FILE` environment variable when it is set. This script
starts the built app, waits for that marker, then checks that the app is
still running a few seconds later. It exits with status 1 and prints the
app's logs when the marker never shows up or the app dies.

Where the marker is read:

- Desktop (`macos`, `linux`, `windows`): the ready file, through the
  environment the app inherits.
- `android`: the device log (`adb logcat`), where the app's Python output
  goes.
- `ios-simulator`: `Library/Caches/console.log` in the app's data container,
  where the app tees its Python output.
- `web`: the browser console of a headless Chrome serving the build.

Usage:
    python check_app_launch.py macos build/macos
    python check_app_launch.py android build/apk --serial emulator-5554
    python check_app_launch.py ios-simulator build/ios-simulator --udid <UDID>
    python check_app_launch.py web build/web
"""

import argparse
import functools
import http.server
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

MARKER = "FLET_BUILD_TEST_READY"
"""Text the build-test app prints once its page is built."""

READY_FILE_ENV = "FLET_BUILD_TEST_READY_FILE"
"""Environment variable naming the file the app writes the marker to."""

POLL_INTERVAL = 2
"""Seconds between checks for the marker."""


def log(message: str) -> None:
    """Print a progress line, flushed so CI logs keep the order."""
    print(f"[check_app_launch] {message}", flush=True)


def fail(message: str, details: str = "") -> None:
    """Print the failure with any collected logs and exit with status 1."""
    if details:
        print(details.rstrip(), flush=True)
    print(f"::error::{message}", flush=True)
    sys.exit(1)


def run(args: list[str], **kwargs) -> subprocess.CompletedProcess:
    """Run a command and capture its text output, whatever its exit status."""
    return subprocess.run(
        args, check=False, capture_output=True, text=True, errors="replace", **kwargs
    )


def wait_for(check, timeout: float) -> bool:
    """Poll `check` until it returns true or `timeout` seconds pass."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return True
        time.sleep(POLL_INTERVAL)
    return check()


def find_one(build_dir: Path, pattern: str) -> Path:
    """Return the single entry of `build_dir` matching `pattern`."""
    matches = sorted(build_dir.glob(pattern))
    if len(matches) != 1:
        fail(f"Expected one {pattern} in {build_dir}, found {len(matches)}.")
    return matches[0]


def check_desktop(executable: Path, args: argparse.Namespace) -> None:
    """Start a desktop app, wait for its ready file, then check it still runs.

    The app's stdout and stderr go to a log file that is printed on failure.
    """
    work_dir = Path(tempfile.mkdtemp(prefix="flet-launch-"))
    ready_file = work_dir / "ready.txt"
    output_file = work_dir / "output.txt"
    env = {**os.environ, READY_FILE_ENV: str(ready_file)}

    log(f"Starting {executable}")
    with output_file.open("w") as output:
        process = subprocess.Popen(
            [str(executable)], env=env, stdout=output, stderr=subprocess.STDOUT
        )
        try:
            wait_for(
                lambda: ready_file.exists() or process.poll() is not None,
                args.timeout,
            )
            if not ready_file.exists():
                state = (
                    f"exited with code {process.returncode}"
                    if process.poll() is not None
                    else f"did not report ready within {args.timeout} s"
                )
                fail(f"The app {state}.", output_file.read_text(errors="replace"))
            log("The app reported ready.")
            time.sleep(args.settle)
            if process.poll() is not None:
                fail(
                    f"The app exited with code {process.returncode} after "
                    "reporting ready.",
                    output_file.read_text(errors="replace"),
                )
            log(f"The app is still running after {args.settle} s.")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def check_macos(args: argparse.Namespace) -> None:
    """Check the `.app` bundle of a `flet build macos` output."""
    app = find_one(args.build_dir, "*.app")
    with (app / "Contents" / "Info.plist").open("rb") as f:
        executable = plistlib.load(f)["CFBundleExecutable"]
    check_desktop(app / "Contents" / "MacOS" / executable, args)


def check_linux(args: argparse.Namespace) -> None:
    """Check the executable of a `flet build linux` output."""
    candidates = [
        p
        for p in args.build_dir.iterdir()
        if p.is_file()
        and os.access(p, os.X_OK)
        and not p.suffix
        and not p.name.startswith(".")
    ]
    if len(candidates) != 1:
        fail(f"Expected one executable in {args.build_dir}, found {candidates}.")
    check_desktop(candidates[0], args)


def check_windows(args: argparse.Namespace) -> None:
    """Check the `.exe` of a `flet build windows` output."""
    check_desktop(find_one(args.build_dir, "*.exe"), args)


def check_android(args: argparse.Namespace) -> None:
    """Install the APK on a running device, launch it and read the device log."""
    apk = find_one(args.build_dir, "*.apk")
    adb = ["adb", "-s", args.serial] if args.serial else ["adb"]
    package = args.package

    log(f"Installing {apk.name}")
    result = run([*adb, "install", "-r", "-g", str(apk)])
    if result.returncode != 0:
        fail("adb install failed.", result.stdout + result.stderr)

    # A large buffer, so that the marker isn't pushed out between two reads.
    run([*adb, "logcat", "-G", "16M"])
    run([*adb, "logcat", "-c"])
    # The last line of `resolve-activity --brief` is "<package>/<activity>".
    activity = (
        run(
            [
                *adb,
                "shell",
                "cmd",
                "package",
                "resolve-activity",
                "--brief",
                "-c",
                "android.intent.category.LAUNCHER",
                package,
            ]
        )
        .stdout.strip()
        .splitlines()[-1:]
    )
    if not activity or "/" not in activity[0]:
        fail(f"No launcher activity found for {package}.")
    log(f"Launching {activity[0]}")
    result = run([*adb, "shell", "am", "start", "-W", "-n", activity[0]])
    if result.returncode != 0 or "Error" in result.stdout:
        fail("Could not launch the app.", result.stdout + result.stderr)

    def logcat() -> str:
        return run([*adb, "logcat", "-d", "-v", "time"]).stdout

    def running() -> bool:
        return bool(run([*adb, "shell", "pidof", package]).stdout.strip())

    def crash_log() -> str:
        crashes = run([*adb, "logcat", "-d", "-b", "crash", "-v", "time"]).stdout
        return f"--- crash log ---\n{crashes}\n--- device log (tail) ---\n" + (
            "\n".join(logcat().splitlines()[-300:])
        )

    # `am start -W` returns once the activity is up, so from here on a missing
    # process means the app died.
    wait_for(lambda: MARKER in logcat() or not running(), args.timeout)
    if MARKER not in logcat():
        state = (
            f"did not report ready within {args.timeout} s"
            if running()
            else "stopped before reporting ready"
        )
        fail(f"The app {state}.", crash_log())
    log("The app reported ready.")
    time.sleep(args.settle)
    if not running():
        fail("The app stopped after reporting ready.", crash_log())
    log(f"The app is still running after {args.settle} s.")


def check_ios_simulator(args: argparse.Namespace) -> None:
    """Install the `.app` on a booted simulator, launch it, read console.log."""
    app = find_one(args.build_dir, "*.app")
    with (app / "Info.plist").open("rb") as f:
        bundle_id = plistlib.load(f)["CFBundleIdentifier"]
    simctl = ["xcrun", "simctl"]

    log(f"Installing {app.name} ({bundle_id}) on {args.udid}")
    result = run([*simctl, "install", args.udid, str(app)])
    if result.returncode != 0:
        fail("simctl install failed.", result.stdout + result.stderr)

    container = run(
        [*simctl, "get_app_container", args.udid, bundle_id, "data"]
    ).stdout.strip()
    console_log = Path(container) / "Library" / "Caches" / "console.log"
    console_log.unlink(missing_ok=True)

    log(f"Launching {bundle_id}")
    result = run([*simctl, "launch", args.udid, bundle_id])
    if result.returncode != 0:
        fail("simctl launch failed.", result.stdout + result.stderr)
    # `simctl launch` prints "<bundle id>: <pid>".
    pid = int(result.stdout.strip().rsplit(":", 1)[-1])

    def running() -> bool:
        return run(["ps", "-p", str(pid)]).returncode == 0

    def console() -> str:
        return console_log.read_text(errors="replace") if console_log.exists() else ""

    def details() -> str:
        return f"--- console.log ---\n{console()}"

    if not wait_for(lambda: MARKER in console() or not running(), args.timeout):
        fail(f"The app did not report ready within {args.timeout} s.", details())
    if MARKER not in console():
        fail("The app exited before reporting ready.", details())
    log("The app reported ready.")
    time.sleep(args.settle)
    if not running():
        fail("The app stopped after reporting ready.", details())
    log(f"The app is still running after {args.settle} s.")
    run([*simctl, "terminate", args.udid, bundle_id])


def find_chrome() -> str:
    """Return the path of a Chrome or Chromium executable."""
    candidates = [
        os.environ.get("CHROME_PATH", ""),
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    fail("Chrome was not found; set CHROME_PATH.")
    return ""


class WebAppHandler(http.server.SimpleHTTPRequestHandler):
    """Serve a web build whose page pings the server while it is responsive.

    Chrome keeps running when a page crashes or freezes, so the pings are what
    tells that the page is still alive.
    """

    PING_PATH = "/__launch_check_ping"
    """Path the page requests every second."""

    last_ping = 0.0
    """`time.monotonic()` of the latest ping."""

    def do_GET(self):
        """Record a ping, add the ping script to the page, or serve a file."""
        path = self.path.partition("?")[0]
        if path == self.PING_PATH:
            WebAppHandler.last_ping = time.monotonic()
            self.send_response(204)
            self.end_headers()
        elif path == "/":
            script = f"<script>setInterval(() => fetch('{self.PING_PATH}'), 1000)"
            page = Path(self.directory, "index.html").read_bytes()
            page += f"{script}</script>".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
        else:
            super().do_GET()

    def log_message(self, format, *args):
        """Don't log requests."""


def check_web(args: argparse.Namespace) -> None:
    """Serve the web build, open it in headless Chrome, read its console.

    Chrome writes console messages to its stderr with `--enable-logging`.
    """
    handler = functools.partial(WebAppHandler, directory=str(args.build_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/"

    work_dir = Path(tempfile.mkdtemp(prefix="flet-launch-"))
    output_file = work_dir / "chrome.txt"
    log(f"Opening {url} in headless Chrome")
    with output_file.open("w") as output:
        process = subprocess.Popen(
            [
                find_chrome(),
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--no-first-run",
                "--enable-logging=stderr",
                "--v=0",
                f"--user-data-dir={work_dir / 'profile'}",
                "--remote-debugging-port=0",
                url,
            ],
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        try:

            def chrome_output() -> str:
                return output_file.read_text(errors="replace")

            def console() -> str:
                return "\n".join(
                    line for line in chrome_output().splitlines() if ":CONSOLE" in line
                )

            if not wait_for(lambda: MARKER in chrome_output(), args.timeout):
                fail(
                    f"The app did not report ready within {args.timeout} s.", console()
                )
            log("The app reported ready.")
            time.sleep(args.settle)
            settled = time.monotonic()
            if not wait_for(lambda: WebAppHandler.last_ping > settled, 30):
                fail("The page crashed or froze after reporting ready.", console())
            log(f"The app is still running after {args.settle} s.")
        finally:
            process.kill()
            process.wait()
            server.shutdown()


CHECKS = {
    "macos": check_macos,
    "linux": check_linux,
    "windows": check_windows,
    "android": check_android,
    "ios-simulator": check_ios_simulator,
    "web": check_web,
}


def main() -> None:
    """Parse the arguments and run the platform's check."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("platform", choices=CHECKS)
    parser.add_argument("build_dir", type=Path, help="The `flet build` output.")
    parser.add_argument(
        "--timeout",
        type=float,
        default=240,
        help="Seconds to wait for the app to report ready (default: 240).",
    )
    parser.add_argument(
        "--settle",
        type=float,
        default=10,
        help="Seconds the app must keep running after it reports ready (default: 10).",
    )
    parser.add_argument("--serial", help="adb device serial (android).")
    parser.add_argument(
        "--package",
        default="com.flet.flet_build_test",
        help="Application id (android, default: com.flet.flet_build_test).",
    )
    parser.add_argument("--udid", default="booted", help="Simulator UDID.")
    args = parser.parse_args()
    args.build_dir = args.build_dir.resolve()
    CHECKS[args.platform](args)


if __name__ == "__main__":
    main()
