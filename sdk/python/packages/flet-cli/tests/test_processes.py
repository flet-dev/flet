import sys
import threading
import time

import pytest

from flet_cli.utils import processes


def run_with_watchdog(
    child_code, capture_output=False, log=None, input=None, budget=20
):
    """Run `child_code` through processes.run, failing if it does not return."""
    result = {}
    done = threading.Event()

    def call():
        try:
            result["value"] = processes.run(
                [sys.executable, "-c", child_code],
                cwd=None,
                capture_output=capture_output,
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


class TestRun:
    """`processes.run` returns for commands that would otherwise stall it."""

    def test_prompting_command_does_not_hang_when_streaming(self):
        """A command that reads stdin gets end of input instead of waiting."""
        logged = []
        result = run_with_watchdog(
            "import sys; print('asking', flush=True); input()",
            log=logged.append,
        )

        assert result.returncode != 0
        assert "asking" in logged

    def test_prompting_command_does_not_hang_when_capturing(self):
        """The capturing path gives the command an empty stdin too."""
        result = run_with_watchdog("input()", capture_output=True)

        assert result.returncode != 0
        assert "EOFError" in result.stderr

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
