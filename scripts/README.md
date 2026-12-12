# HELIOS Scripts

This directory contains operational scripts for managing the HELIOS system.

## Naming Convention

Scripts follow a consistent prefix-based naming pattern:

- `compose-*.sh` - Docker Compose operations
- `docker-*.sh` - Docker engine management
- `media-*.sh` - Media management operations
- `system-*.sh` - System configuration and verification
- `test-*.sh` - Connectivity and health testing
- `_common.sh` - Shared library (sourced, not executed directly)

## Script Overview

| Script | Description |
|--------|-------------|
| `_common.sh` | Shared library providing shell options, path detection, env sourcing, logging, colors, error handling, and traps |
| `compose-up.sh` | Starts all Docker Compose services using the root docker-compose.yml |
| `compose-down.sh` | Stops only the HELIOS Compose project and retains unrelated containers and volumes |
| `compose-refresh.sh` | Refreshes all services by delegating to `compose-down.sh` and `compose-up.sh` |
| `docker-rebuild.sh` | Non-destructive image update: pulls latest images, recreates only containers whose image changed (never runs `compose down`), then prunes *dangling* images only. Includes retry/backoff, NVIDIA CDI regen, Plex version-drift check, and a health-check gate with structured exit codes |
| `docker-restart.sh` | Restarts the Docker service and all containers |
| `media-clean.sh` | Previews paths by default. Explicit --apply requires confirmation, idle queues and verified storage |
| `system-verify.sh` | Verifies environment configuration, Docker setup, secrets, networking, and security best practices |
| `test-api-connectivity.sh` | Tests API connectivity to all HELIOS services using secrets from `./secrets/` |

## Shared Library (`_common.sh`)

All scripts source `_common.sh` for common boilerplate:

```bash
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/_common.sh"
```

The library provides (in order):

1. **Shell options** — `set -euo pipefail` by default
2. **Path detection** — `HELIOS_ROOT` and `SCRIPT_DIR`
3. **Environment sourcing** — loads `env.sh`
4. **Logging setup** — `LOG_DIR`, `LOG_FILE`, log directory creation
5. **Color constants** — `GREEN`, `RED`, `YELLOW`, `NC`
6. **Logging functions** — `log()` (tee to file) and `log_color()` (colored console + plain file)
7. **Error handling** — `handle_error()` with ERR trap
8. **Cleanup** — `cleanup()` with EXIT trap
9. **Start banner** — `=== Script Start ===`

### Optional variables (set before sourcing)

| Variable | Effect |
|----------|--------|
| `HELIOS_NO_ERREXIT=1` | Uses `set +e` instead of `set -e`, skips ERR trap. Used by `test-api-connectivity.sh`. |
| `HELIOS_START_MSG="…"` | Customizes the start banner text. Used by `docker-rebuild.sh`. |

- `NOTIFY_WEBHOOK` — POST a one-line alert to this URL when a script fails.
  Optional; unset (the default) keeps the current log-only behaviour. The
  payload is `{"content":"…"}`, which a Discord webhook accepts as-is, but any
  endpoint expecting that shape works.

  ```bash
  NOTIFY_WEBHOOK="https://discord.com/api/webhooks/…" ./compose-refresh.sh
  ```

  Fire-and-forget by design: a webhook that is slow, down, or misconfigured
  never changes the script's own exit code, and the URL is never written to the
  log.

## Usage

All scripts are designed to be run from the project root:

```bash
./scripts/compose-up.sh    # Start all services
./scripts/compose-down.sh  # Stop all services
./scripts/system-verify.sh # Verify configuration
```

## Logs

All scripts generate logs in the `logs/` directory, named after the script (e.g., `compose-up.log`). `compose-refresh.sh` produces three log files: `compose-refresh.log`, `compose-down.log`, and `compose-up.log`.

## Environment Management

- **`env.sh`** — Repo-local, gitignored source of truth: environment variables with `export` statements. Loaded by direnv (`.envrc`) and sourced by `_common.sh`; `system-verify.sh` generates `.env` from it.
- **`.env`** — Private Compose input (0600). Restore the provisioned `PORTAINER_AGENT_SECRET` entry first. Keep this file out of Git.
- **`secrets/`** — Symlink to `/etc/HELIOS/secrets/`. Contains Docker Secrets files (chmod 600).

## Safe previews and generation

Run `./scripts/system-verify.sh --check-env` for Compose validation. The default
also checks runtime prerequisites. Both leave files, permissions and logs alone.
The trusted local `env.sh` supplies runtime variables. The private `.env` also
carries the separately provisioned Portainer agent entry. Back up that file
privately before any deliberate change.

Only `./scripts/system-verify.sh --generate-env` may replace `.env`. It requires
an existing private file, preserves external entries, validates the candidate
with Compose and uses a same-directory replacement. It refuses duplicate names,
missing provisioning, links and unsupported quoting or expansion. Do not use it
as a bootstrap command. Restore the private file from recovery first.

`./scripts/media-clean.sh` and `./scripts/media-clean.sh --dry-run` preview the
selected entries. `--apply` requests removal after confirmation. `--yes` bypasses
the question only with explicit apply. Check downloads, import queues, the media
mount and SABnzbd readiness. Scoped lifecycle commands do no host-wide pruning.
