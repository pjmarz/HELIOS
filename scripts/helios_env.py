"""Validate HELIOS' private Compose input. Writes require an explicit flag."""
import argparse
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

FIELDS = """PUID PGID UMASK TZ MOVIES_DIR TV_DIR DOWNLOADS_DIR CONFIG_DIR PORTAINER_PORT
PORTAINER_SSL_PORT HOMARR_PORT TAUTULLI_PORT FLARESOLVERR_PORT SEERR_PORT RADARR_PORT
SONARR_PORT BAZARR_PORT PROWLARR_PORT SABNZBD_PORT WIZARR_PORT PLEX_URL PLEX_CONFIG
LOG_LEVEL HOMARR_ENCRYPTION_KEY""".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compose(root, path):
    subprocess.run(["docker", "compose", "--env-file", str(path), "-f", str(root/"docker-compose.yml"),
                    "config", "--quiet"], cwd=root, env={"PATH": os.environ["PATH"], "HOME": os.getenv("HOME", "/")},
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=45)


def check(root, generate=False):
    target = root / ".env"
    info = target.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o600, "Expected a private, owner-only .env with mode 0600")
    raw = target.read_bytes()
    expected = {k: os.getenv(k, "") for k in FIELDS}
    key = root / "secrets/homarr_encryption_key.txt"
    if key.is_file():
        require(stat.S_IMODE(key.stat().st_mode) == 0o600, "Check Homarr secret permissions")
        expected["HOMARR_ENCRYPTION_KEY"] = key.read_text().rstrip("\r\n")
    for name, value in expected.items():
        require(re.fullmatch(r"[A-Za-z0-9_./:=+@,%-]+", value), "Missing or unsupported value for " + name)

    # Never execute .env. Only the simple literal syntax used here is supported.
    # Preserve provisioned entries (especially Portainer's agent key) in place.
    seen, lines, drift = set(), [], []
    for line in raw.decode().splitlines(keepends=True):
        if line.strip() and not line.lstrip().startswith("#"):
            match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)=([A-Za-z0-9_./:=+@,%-]+)(\r?\n)?", line)
            require(match, "Unsupported .env syntax. Review the file privately.")
            name, value, ending = match.groups()
            require(name not in seen, "Duplicate .env entry for " + name)
            seen.add(name)
            if name in expected and expected[name] != value:
                drift.append(name)
                line = name + "=" + expected[name] + (ending or "")
        lines.append(line)
    require("PORTAINER_AGENT_SECRET" in seen, "Restore the provisioned Portainer agent entry first")
    missing = sorted(expected.keys() - seen)
    if not generate:
        require(not drift and not missing, "Review .env fields " + ", ".join(sorted(drift + missing)))
    if not missing and not drift:
        compose(root, target)
        return False

    with tempfile.NamedTemporaryFile(mode="wb", dir=root, prefix=".env-", delete=False) as f:
        path = Path(f.name)
        try:
            os.fchmod(f.fileno(), 0o600)
            os.fchown(f.fileno(), info.st_uid, info.st_gid)
            data = "".join(lines)
            if missing and not data.endswith("\n"):
                data += "\n"
            data += "".join(k + "=" + expected[k] + "\n" for k in missing)
            f.write(data.encode())
            f.flush()
            os.fsync(f.fileno())
            compose(root, path)
            now = target.lstat()
            require(os.path.samestat(now, info) and now.st_ctime_ns == info.st_ctime_ns
                    and target.read_bytes() == raw, ".env changed during validation")
            os.replace(path, target)
        finally:
            path.unlink(missing_ok=True)
    return True


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--generate-env", action="store_true")
    try:
        changed = check(Path(__file__).resolve().parents[1], cli.parse_args().generate_env)
    except (OSError, UnicodeError, subprocess.SubprocessError):
        sys.exit("Could not validate private Compose input. Check the local files and Docker Compose.")
    except ValueError as error:
        sys.exit(str(error))
    print("Updated .env (0600)" if changed else "Compose and .env validated without changes")
