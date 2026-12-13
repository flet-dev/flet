"""Static checks that the Python controls and the Dart extension agree."""

import re
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
PYTHON = SRC / "flet_ads"
DART = SRC / "flutter" / "flet_ads" / "lib" / "src"


def _read(folder: Path, pattern: str) -> str:
    return "\n".join(p.read_text("utf-8") for p in folder.glob(pattern))


class DartBindingsTests(unittest.TestCase):
    def test_every_control_has_a_dart_case(self):
        controls = set(re.findall(r'@ft\.control\("(\w+)"\)', _read(PYTHON, "*.py")))
        cases = set(
            re.findall(r"""case ["'](\w+)["']""", _read(DART, "extension.dart"))
        )
        self.assertEqual(controls - cases, set())

    def test_every_invoked_method_is_handled_in_dart(self):
        invoked = set(re.findall(r'_invoke_method\(\s*"(\w+)"', _read(PYTHON, "*.py")))
        dart = _read(DART, "*.dart")
        missing = {n for n in invoked if not re.search(rf"""["']{n}["']""", dart)}
        self.assertEqual(missing, set())
