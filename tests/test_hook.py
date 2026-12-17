import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SessionStartHookTest(unittest.TestCase):
    def test_hook_survives_a_broken_python3_first_on_path(self):
        # Apple Silicon Macs can carry an Intel-only /usr/local/bin/python3 that dies with "Bad CPU type".
        command = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp, "bin")
            broken.mkdir()
            fake = broken / "python3"
            fake.write_text("#!/bin/sh\necho 'Bad CPU type in executable' >&2\nexit 126\n")
            fake.chmod(0o755)
            env = {
                "PATH": f"{broken}:/usr/bin:/bin:/opt/homebrew/bin",
                "CLAUDE_PLUGIN_ROOT": str(ROOT),
                "IWS_HOME": str(Path(tmp, "home")),
                "HOME": tmp,
            }
            result = subprocess.run(["/bin/sh", "-c", command], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
