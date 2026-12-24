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
- `web`: the browser console of a headless Chrome serving the build. The
  app also prints `FLET_BUILD_TEST_ALIVE` every second, and a new one must
  show up after the settle interval, because the page outlives its Python
  worker.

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
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

MARKER = "FLET_BUILD_TEST_READY"
"""Text the build-test app prints once its page is built."""

ALIVE_MARKER = "FLET_BUILD_TEST_ALIVE"
"""Text the build-test app prints every second once its page is built."""

ALIVE_TIMEOUT = 15
"""Seconds to wait for a heartbeat after the settle interval (web)."""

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


def find_apk(build_dir: Path, adb: list[str]) -> Path:
    """Return the APK of `build_dir` that runs on the device.

    A `--split-per-abi` build has one APK per ABI, named like
    `app-x86_64-release.apk`. The first ABI the device lists that has an APK
    wins.
    """
    apks = sorted(build_dir.glob("*.apk"))
    if len(apks) == 1:
        return apks[0]
    if not apks:
        fail(f"No .apk in {build_dir}.")
    abis = run([*adb, "shell", "getprop", "ro.product.cpu.abilist"]).stdout
    abis = [abi for abi in abis.strip().split(",") if abi]
    for abi in abis:
        pattern = rf"(?:^|-){re.escape(abi)}(?:-|$)"
        matches = [apk for apk in apks if re.search(pattern, apk.stem)]
        if len(matches) == 1:
            return matches[0]
    fail(f"None of {[apk.name for apk in apks]} matches the device ABIs {abis}.")
    return apks[0]


def find_aapt2() -> str:
    """Return the path of `aapt2`, from `PATH` or the newest SDK build tools."""
    if aapt2 := shutil.which("aapt2"):
        return aapt2
    for var in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        if sdk := os.environ.get(var):
            tools = sorted(
                Path(sdk, "build-tools").glob("*/aapt2"),
                key=lambda p: [int(n) for n in re.findall(r"\d+", p.parent.name)],
            )
            if tools:
                return str(tools[-1])
    fail("aapt2 was not found. Set ANDROID_HOME, or pass --package.")
    return ""


def check_android(args: argparse.Namespace) -> None:
    """Install the APK on a running device, launch it and read the device log.

    The check follows the process that `am start` created: the marker must
    come from it, and it must still be running after the settle interval. An
    app that crashes and gets restarted by Android therefore fails.
    """
    adb = ["adb", "-s", args.serial] if args.serial else ["adb"]
    apk = find_apk(args.build_dir, adb)
    package = args.package
    if not package:
        result = run([find_aapt2(), "dump", "packagename", str(apk)])
        package = result.stdout.strip()
        if result.returncode != 0 or not package:
            fail(f"Could not read the application id of {apk.name}.", result.stderr)

    log(f"Installing {apk.name} ({package})")
    result = run([*adb, "install", "-r", "-g", str(apk)])
    if result.returncode != 0:
        fail("adb install failed.", result.stdout + result.stderr)

    # A large buffer, so that the marker isn't pushed out between two reads.
    run([*adb, "logcat", "-G", "16M"])
    run([*adb, "logcat", "-c"])

    def pids() -> list[str]:
        return run([*adb, "shell", "pidof", package]).stdout.split()

    def device_log(*options: str) -> str:
        return run([*adb, "logcat", "-d", "-v", "time", *options]).stdout

    def crash_log() -> str:
        crashes = device_log("-b", "crash")
        tail = "\n".join(device_log().splitlines()[-300:])
        return f"--- crash log ---\n{crashes}\n--- device log (tail) ---\n{tail}"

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

    # `am start -W` returns once the activity is up, so the app's process
    # exists unless it already died.
    launched = pids()
    if not launched:
        fail("The app stopped right after it was launched.", crash_log())
    pid = launched[0]
    log(f"The app runs as process {pid}.")

    def running() -> bool:
        return pid in pids()

    def ready() -> bool:
        return MARKER in device_log(f"--pid={pid}")

    wait_for(lambda: ready() or not running(), args.timeout)
    if not ready():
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


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Serve files without logging each request."""

    def log_message(self, format, *args):
        """Don't log requests."""


def check_web(args: argparse.Namespace) -> None:
    """Serve the web build, open it in headless Chrome, read its console.

    Chrome writes console messages to its stderr with `--enable-logging`.
    Python runs in a web worker and its output reaches the console through
    the page, so a new heartbeat after the settle interval shows that both
    are still running.
    """
    handler = functools.partial(QuietHandler, directory=str(args.build_dir))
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

            def console_lines() -> list[str]:
                text = output_file.read_text(errors="replace")
                return [line for line in text.splitlines() if ":CONSOLE" in line]

            def console() -> str:
                return "\n".join(console_lines())

            def heartbeats() -> int:
                return sum(ALIVE_MARKER in line for line in console_lines())

            if not wait_for(lambda: MARKER in console(), args.timeout):
                fail(
                    f"The app did not report ready within {args.timeout} s.", console()
                )
            log("The app reported ready.")
            time.sleep(args.settle)
            settled = heartbeats()
            if not wait_for(lambda: heartbeats() > settled, ALIVE_TIMEOUT):
                fail("Python stopped running after the app reported ready.", console())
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
        help="Application id (android, default: read from the APK with aapt2).",
    )
    parser.add_argument("--udid", default="booted", help="Simulator UDID.")
    args = parser.parse_args()
    args.build_dir = args.build_dir.resolve()
    CHECKS[args.platform](args)


if __name__ == "__main__":
    main()
