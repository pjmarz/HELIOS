"""Run lifecycle controls against a disposable Compose stub only."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent


class Scope(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("compose-up.sh", "compose-down.sh", "compose-refresh.sh"):
            shutil.copyfile(SCRIPTS / name, self.root / name)
            (self.root / name).chmod(0o700)
        (self.root / "_common.sh").write_text("""set -euo pipefail
HELIOS_ROOT=$LAB
SCRIPT_DIR=$LAB
LOG_FILE=$LAB/log
log() { :; }
""")
        (self.root / "stopped-neighbor").touch()
        stub = self.root / "docker"
        stub.write_text("""#!/bin/sh
echo "$*" >> "$LAB/trace"
case "$*" in
  "compose -p helios down") exit "${FAIL:-0}" ;;
  "compose -p helios up -d") exit 0 ;;
  *prune*) rm "$LAB/stopped-neighbor" ;;
  *) exit 9 ;;
esac
""")
        stub.chmod(0o700)

    def check(self, name, expected, fail=0):
        env = dict(LAB=str(self.root), PATH=f"{self.root}:/usr/bin:/bin",
                   COMPOSE_PROJECT_NAME="neighbor", FAIL=str(fail))
        res = subprocess.run([self.root / name], env=env, capture_output=True, timeout=10)
        self.assertEqual(res.returncode == 0, fail == 0)
        self.assertEqual((self.root / "trace").read_text().splitlines(), expected)
        self.assertTrue((self.root / "stopped-neighbor").exists())

    def test_down(self):
        self.check("compose-down.sh", ["compose -p helios down"])

    def test_refresh(self):
        self.check("compose-refresh.sh", ["compose -p helios down", "compose -p helios up -d"])

    def test_failed_stop_never_starts(self):
        self.check("compose-refresh.sh", ["compose -p helios down"], 4)


if __name__ == "__main__":
    unittest.main()
