"""Isolated entry point checks with fixture credentials and a fake Docker CLI."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from helios_env import FIELDS


class ComposeInput(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("system-verify.sh", "helios_env.py"):
            shutil.copyfile(Path(__file__).with_name(name), scripts/name)
        (self.root/"env.sh").write_text("".join("export "+k+"=fixture\n" for k in FIELDS))
        self.env = self.root/".env"
        self.env.write_text("".join(k+"=fixture\n" for k in FIELDS) +
                            "# preserve\nPORTAINER_AGENT_SECRET=fixture-private\nEXTRA=untouched\n")
        self.env.chmod(0o600)
        stub = self.root/"docker"
        stub.write_text("""#!/bin/sh
test "$1 $2 $6 $7" = "compose --env-file config --quiet" || exit 9
test "$(stat -c %a "$3")" = 600 || exit 9
test -z "$PUID" || exit 9
echo fixture-private >&2
test ! -f fail
""")
        stub.chmod(0o700)

    def invoke(self, *args, ok=False, unchanged=True):
        before = self.env.read_bytes(), self.env.stat()
        result = subprocess.run(["bash", "scripts/system-verify.sh", *args], cwd=self.root,
                                env={"PATH":str(self.root)+":/usr/bin:/bin","HOME":str(self.root)},
                                capture_output=True, timeout=8)
        self.assertNotIn(b"fixture-private", result.stdout+result.stderr)
        self.assertEqual(result.returncode == 0, ok)
        self.assertFalse(list(self.root.glob(".env-*")))
        self.assertFalse((self.root/"logs").exists())
        if unchanged:
            self.assertEqual(self.env.read_bytes(), before[0])
            self.assertEqual(self.env.stat().st_mode, before[1].st_mode)
            self.assertEqual(self.env.stat().st_ctime_ns, before[1].st_ctime_ns)

    def test_default_rejects_drift_and_invalid_args(self):
        self.env.write_bytes(self.env.read_bytes().replace(b"PUID=fixture", b"PUID=old"))
        self.invoke()
        self.invoke("--generate-env","extra")
        self.invoke("--unknown")

    def test_validate_and_idempotent_generation(self):
        self.invoke("--check-env",ok=True)
        self.invoke("--generate-env",ok=True)
        (self.root/"fail").touch()
        self.invoke("--check-env")

    def test_explicit_generation_preserves_local_values_and_permissions(self):
        desired = self.env.read_bytes()
        self.env.write_bytes(desired.replace(b"PUID=fixture", b"PUID=old"))
        (self.root/"fail").touch()
        self.invoke("--generate-env")
        (self.root/"fail").unlink()
        self.invoke("--generate-env",ok=True,unchanged=False)
        self.assertEqual(self.env.read_bytes(),desired)
        self.assertEqual(self.env.stat().st_mode & 0o777,0o600)

    def test_duplicate_agent_missing_agent_and_expansion_block_writes(self):
        for tail in ("", "PORTAINER_AGENT_SECRET=a\nPORTAINER_AGENT_SECRET=b", "OTHER=$(touch should-not-run)"):
            self.env.write_text(tail)
            self.invoke("--generate-env")
            self.assertFalse((self.root/"should-not-run").exists())

    def test_unsafe_mode_and_link(self):
        self.env.chmod(0o644)
        self.invoke("--generate-env")
        self.env.chmod(0o600)
        other = self.env.rename(self.root/"other")
        self.env.symlink_to(other)
        self.invoke("--generate-env")


if __name__ == "__main__":
    unittest.main()
