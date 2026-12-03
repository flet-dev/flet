import subprocess
import sys
import textwrap
import threading
import time

import pytest

from flet_cli.utils import processes


def run_with_watchdog(child_code, log=None, input=None, budget=20):
    """Run `child_code` through processes.run, failing if it does not return."""
    result = {}
    done = threading.Event()

    def call():
        try:
            result["value"] = processes.run(
                [sys.executable, "-c", child_code],
                cwd=None,
                capture_output=False,
                log=log,
                input=input,
            )
        finally:
            done.set()

    thread = threading.Thread(target=call, daemon=True)
    thread.start()
    if not done.wait(timeout=budget):
        pytest.fail(f"processes.run did not return within {budget}s")
    return result["value"]


def run_from_process_with_stdin(child_code, capture_output, stdin):
    """Call `processes.run` from a new Python process whose stdin is `stdin`.

    Under pytest, the test process's stdin is already at end of input, so a
    command that inherited it would behave as if it got none. A separate
    process with input on its stdin shows whether the command can read it.

    Returns:
        The finished process. Its stdout holds the command's output, then
            `returncode <n>` for the command.
    """
    caller = textwrap.dedent(
        f"""
        import sys
        from flet_cli.utils import processes

        result = processes.run(
            [sys.executable, "-c", {child_code!r}],
            cwd=None,
            capture_output={capture_output!r},
            log=print,
        )
        if {capture_output!r}:
            print(result.stdout + result.stderr)
        print("returncode", result.returncode)
        """
    )
    return subprocess.run(
        [sys.executable, "-c", caller],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=20,
    )


class TestRun:
    """`processes.run` returns for commands that would otherwise stall it."""

    @pytest.mark.parametrize("capture_output", [False, True])
    def test_command_does_not_read_the_callers_stdin(self, capture_output):
        """A command that reads stdin gets end of input, not the caller's input."""
        result = run_from_process_with_stdin(
            "print('asking', flush=True); print('read', input())",
            capture_output=capture_output,
            stdin="yes\n",
        )

        assert "asking" in result.stdout
        assert "read yes" not in result.stdout
        assert "EOFError" in result.stdout
        assert "returncode 0" not in result.stdout

    def test_input_is_still_written_to_stdin(self):
        """`input` reaches the command when streaming."""
        logged = []
        result = run_with_watchdog("print(input())", log=logged.append, input="yes\n")

        assert result.returncode == 0
        assert logged == ["yes"]

    def test_closed_output_does_not_busy_spin(self):
        """A running command that closed stdout and stderr is waited for idly."""
        child = (
            "import os, sys, time;"
            "sys.stdout.write('working\\n'); sys.stdout.flush();"
            "os.close(1); os.close(2);"
            "time.sleep(2)"
        )
        cpu_before = time.process_time()
        result = run_with_watchdog(child)
        cpu_used = time.process_time() - cpu_before

        assert result.returncode == 0
        assert cpu_used < 0.5, f"reading output used {cpu_used:.2f}s of CPU"
