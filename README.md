<div align="center">
  <a href="https://github.com/pjmarz/HELIOS">
    <img src="docs/media/HELIOS.gif" width="300" alt="HELIOS">
  </a>
</div>

---

> Note: This repository is a portfolio project demonstrating the HELIOS architecture and user experience. It is not a turnkey deployment and is not intended to be cloned or run as-is.

## 🎯 What is HELIOS?

HELIOS is a self-hosted media management and server administration system running as Docker containers inside a Proxmox VE virtual machine. It automates the full media lifecycle — request, indexing, download, post-processing, and streaming — while providing centralized dashboards for container and server operations.

This repository showcases the architecture and engineering around that system: modular Docker Compose orchestration, a shared Bash operational library, non-destructive image-update tooling with health checks, NVIDIA GPU passthrough for Plex transcoding, and file-based Docker Secrets management.

## 🛠️ System Components

<table>
  <thead>
    <tr>
      <th>Category</th>
      <th colspan="2">Service</th>
      <th>Purpose</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td rowspan="10"><b>🎬 Media Management</b></td>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/wizarr.png" width="32" height="32" alt="Wizarr"></td>
      <td><b><a href="https://github.com/wizarrrr/wizarr">Wizarr</a></b></td>
      <td>User Invitation & Onboarding</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/radarr.png" width="32" height="32" alt="Radarr"></td>
      <td><b><a href="https://github.com/Radarr/Radarr">Radarr</a></b></td>
      <td>Movie Collection & Downloads</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/sonarr.png" width="32" height="32" alt="Sonarr"></td>
      <td><b><a href="https://github.com/Sonarr/Sonarr">Sonarr</a></b></td>
      <td>TV Series Collection & Downloads</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/bazarr.png" width="32" height="32" alt="Bazarr"></td>
      <td><b><a href="https://github.com/morpheus65535/bazarr">Bazarr</a></b></td>
      <td>Subtitle Management</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/overseerr.png" width="32" height="32" alt="Seerr"></td>
      <td><b><a href="https://github.com/seerr-team/seerr">Seerr</a></b></td>
      <td>Media Request & Discovery</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/prowlarr.png" width="32" height="32" alt="Prowlarr"></td>
      <td><b><a href="https://github.com/Prowlarr/Prowlarr">Prowlarr</a></b></td>
      <td>Indexer Management</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/recyclarr.png" width="32" height="32" alt="Recyclarr"></td>
      <td><b><a href="https://github.com/recyclarr/recyclarr">Recyclarr</a></b></td>
      <td>TRaSH Guide Sync</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/sabnzbd.png" width="32" height="32" alt="SABnzbd"></td>
      <td><b><a href="https://github.com/sabnzbd/sabnzbd">SABnzbd</a></b></td>
      <td>Usenet Download Client</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/plex.png" width="32" height="32" alt="Plex"></td>
      <td><b><a href="https://github.com/plexinc/pms-docker">Plex</a></b></td>
      <td>Media Server & Streaming</td>
    </tr>
    <tr>
      <td align="center"><img src="https://avatars.githubusercontent.com/u/19256051?v=4" width="32" height="32" alt="Plex Auto Languages"></td>
      <td><b><a href="https://github.com/RemiRigal/Plex-Auto-Languages">Plex Auto Languages</a></b></td>
      <td>Automated Language Management</td>
    </tr>
    <tr>
      <td rowspan="4"><b>📊 Server Management</b></td>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/portainer.png" width="32" height="32" alt="Portainer"></td>
      <td><b><a href="https://github.com/portainer/portainer">Portainer</a></b></td>
      <td>Container Management</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/tautulli.png" width="32" height="32" alt="Tautulli"></td>
      <td><b><a href="https://github.com/Tautulli/Tautulli">Tautulli</a></b></td>
      <td>Media Server Analytics</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/homarr.png" width="40" height="24" alt="Homarr"></td>
      <td><b><a href="https://github.com/homarr-labs/homarr">Homarr</a></b></td>
      <td>Dashboard & Service Management</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/flaresolverr.png" width="40" height="24" alt="FlareSolverr"></td>
      <td><b><a href="https://github.com/FlareSolverr/FlareSolverr">FlareSolverr</a></b></td>
      <td>Proxy & Anti-Bot Protection</td>
    </tr>
    <tr>
      <td rowspan="2"><b>🔧 Infrastructure</b></td>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/proxmox.png" width="32" height="32" alt="Proxmox"></td>
      <td><b><a href="https://www.proxmox.com/en/products/proxmox-virtual-environment/overview">Proxmox VE</a></b></td>
      <td>Virtualization Platform</td>
    </tr>
    <tr>
      <td align="center"><img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/docker.png" width="36" height="24" alt="Docker"></td>
      <td><b><a href="https://www.docker.com/">Docker</a></b></td>
      <td>Containerization Platform</td>
    </tr>
  </tbody>
</table>

## 🔄 How It Fits Together

The media stack forms an invite-to-streaming pipeline:

1. **Wizarr** — admins generate self-serve invite links with optional expiry, one-time use, and library-tier access. Invitees click the link, sign in via Plex OAuth, and walk through a multi-step onboarding wizard that hands them off to Seerr and surfaces server-status channels. Wizarr auto-adds the user as a Plex friend in the background — no manual invite handling.
2. **Seerr** — users browse and request content. Requests are routed to Radarr (movies) or Sonarr (TV). New Plex sign-ins are auto-imported with default permissions.
3. **Prowlarr** — centralized indexer manager. Feeds indexers and API keys into Sonarr and Radarr so each *arr doesn't maintain its own.
4. **Radarr / Sonarr** — monitor requests, search Prowlarr-fed indexers, hand releases to SABnzbd, then import and rename finished files into the media libraries.
5. **SABnzbd** — Usenet client. Downloads into `/mnt/usenet/incomplete/`, moves to `/mnt/usenet/complete/` on success for *arr post-processing.
6. **Recyclarr** — runs weekly (`@weekly` cron). Syncs TRaSH Guide custom formats and quality profiles into Sonarr/Radarr so their release scoring stays current without manual tuning.
7. **Bazarr** — watches Sonarr/Radarr for imports, pulls subtitles from configured providers, writes them alongside the media files.
8. **Plex** — serves the finished libraries at `/mnt/media/movies` and `/mnt/media/tv`. Transcodes via NVIDIA GPU when clients can't direct-play.
9. **Plex Auto Languages** — watches Plex sessions and auto-sets audio and subtitle preferences per user based on their configured language.

Operational services run alongside the pipeline:

- **Homarr** — landing dashboard with service status, quick links, and live Docker integration
- **Portainer** (+ Agent) — container, image, network, and volume management over an isolated agent network
- **Tautulli** — Plex watch history, stats, and notifications
- **FlareSolverr** — Cloudflare bypass proxy used by Prowlarr for protected indexers

## 🧩 Architecture Notes

- **Modular Compose**: the root `docker-compose.yml` uses Compose v2 `include` to pull in `deployments/console/docker-compose.yml` and `deployments/media/docker-compose.yml`. Each sub-stack uses `x-common` YAML anchors for DRY service configuration (restart policy, PUID/PGID, TZ, UMASK).
- **3-network topology**:
  - `helios_proxy` — external access (Homarr, Tautulli); FlareSolverr is on this network but internal-only since the 2026-08 audit (no published port — Prowlarr reaches it over the Docker network)
  - `helios_console_agent_network` — isolated Portainer ↔ Agent channel
  - `helios_default` — main network for all media services
- **File-based Docker Secrets** stored at `/etc/HELIOS/secrets/` (symlinked into the repo). Keeps credentials out of env files and out of git.
- **Environment**: `env.sh` is the repo-local, gitignored source of truth for configuration, auto-loaded by direnv on `cd` (via `.envrc`). The `.env` consumed by Docker Compose is checked by `system-verify.sh`. Preserve the separately provisioned Portainer agent setting in the private file.
- **NVIDIA GPU passthrough** for Plex, paired with an inline 16 GB `plex_transcode` tmpfs volume — faster transcoding and auto-cleanup on container stop.
- **Docker socket integration** for Homarr: the container runs as root and reads the mounted Docker socket directly, so the dashboard surfaces live container state without `privileged` (a read-scoped socket proxy is the recommended next hardening step).

## 🧰 What's in the Repo

The engineering surface lives in `scripts/` and the Compose files:

- **`scripts/_common.sh`** — shared Bash library for lifecycle scripts. Provides `set -euo pipefail`, path and root detection, env sourcing, color logging, ERR/EXIT traps, and opt-out flags: `HELIOS_NO_ERREXIT=1` for scripts that need to continue past failures (e.g. `test-api-connectivity.sh`), and `HELIOS_START_MSG` for custom banners.
- **`scripts/docker-rebuild.sh`** — non-destructive image update. Never runs `compose down`; only `pull` + `up --remove-orphans`, so containers with unchanged images are left running. Features: `--dry-run`, `--skip-prune`, `--skip-health-check`, `--project-dir`; structured exit codes (`0` healthy / `1` partial / `2` complete failure); NVIDIA CDI spec regeneration after driver updates; Plex version drift detection against the PlexPass/public channel; `jq`-based post-update health check with severity assessment; up to 3 retry attempts for transient D-state failures.
- **`scripts/system-verify.sh`** — validates Docker/Compose availability, env vars, secrets file presence and `600` permissions, and external networks/volumes. Read-only by default. Use `--check-env` to validate just the private Compose inputs and `--generate-env` to update them explicitly.
- **`scripts/test-api-connectivity.sh`** — end-to-end API probes across all services using per-service tokens (Plex token, Homarr API key via `ApiKey` header, Portainer token via `X-API-Key` over HTTPS 9443).
- **`scripts/compose-up.sh` / `compose-down.sh` / `compose-refresh.sh`** — lifecycle scripts. `compose-refresh` delegates to the other two as subprocesses so each phase produces its own log file.
- **`scripts/media-clean.sh`** — previews the selected download paths. Use `--apply` with confirmation for scoped cleanup only after imports and queues are idle.

Lifecycle commands log to the console and `logs/<script>.log`. Validation writes only to the console.

## 💾 Storage & Data Layout

```
/mnt                          # Base storage location (LOAS - Location Of All Storage)
├── media/                    # Media library root
│   ├── movies/               # Movie library (mounted to Radarr, Bazarr, Plex)
│   └── tv/                   # TV library (mounted to Sonarr, Bazarr, Plex)
└── usenet/                   # Download directory
    ├── complete/             # Completed downloads (processed by *arr services)
    └── incomplete/           # Active downloads (SABnzbd working directory)

/etc/HELIOS/                  # Centralized configuration root
├── config/                   # Service configuration directories
│   ├── wizarr/               # Wizarr configuration (SQLite DB + onboarding state)
│   ├── seerr/                # Seerr configuration
│   ├── radarr/               # Radarr configuration
│   ├── sonarr/               # Sonarr configuration
│   ├── bazarr/               # Bazarr configuration
│   ├── prowlarr/             # Prowlarr configuration
│   ├── recyclarr/            # Recyclarr configuration
│   ├── sabnzbd/              # SABnzbd configuration
│   ├── plex/                 # Plex Media Server configuration
│   ├── plexautolanguages/    # Plex Auto Languages configuration
│   ├── tautulli/             # Tautulli configuration
│   ├── flaresolverr/         # FlareSolverr configuration
│   └── homarr/               # Homarr configuration
└── secrets/                  # Docker Secrets (symlinked from project root)
```

### Docker Named Volumes

- **`helios_portainer_data`** — Portainer settings and management data
- **`helios_homarr_data`** — Homarr dashboard data and application state
- **`plex_transcode`** — inline 16 GB tmpfs volume for Plex transcoding (RAM-backed, auto-cleanup on container stop)
- **`plex_downloads`** — disk-backed volume for Plex download staging (`/downloads` inside the container)

### File Ownership & Permissions

Follows LinuxServer.io conventions: PUID=1000, PGID=984, UMASK=002. Media libraries, config directories, and download directories are all owned `1000:984` with `755`; UMASK=002 makes new files group-writable for multi-user access.

## 🧠 Operational Notes

Behaviours that cost real debugging time here. Documented because none of them
are obvious from the upstream projects' docs.

### Wizarr — invite expiry

Wizarr drives Plex access by setting an expiry on a user and letting its own
scheduler remove them (`expiry_action=delete`, which runs every 15 minutes).
Three things are worth knowing before automating against its API:

- **Clearing an expiry needs an empty body.** `PUT /api/users/{id}/update-expiry`
  with `{}` sets *unlimited*. Sending `{"expires": null}` or `{"expires": ""}`
  both return **400** — `{}` is the only form that works.
- **The cleanup loop stops after one deletion per cycle.** When several users
  expire at the same moment, only the first is removed; the rest wait for a
  later cycle (`delete_user` commits internally, so the surrounding savepoint
  commit then fails on an already-closed transaction and the loop aborts).
  If you set expiries in bulk, **stagger them** — ~20 minutes apart keeps it to
  at most one expiry per cleanup cycle.
- Removing the Wizarr record does not by itself revoke the Plex share; the
  scheduler's delete is what removes it. Verify against Plex, not Wizarr.

### Plex — HTTP 400 from a shared host IP

When many services share one host, they also share a cookie origin: **cookies
ignore the port**, so every service on `http://<host>:<port>` writes into the
same jar. Once that jar exceeds roughly **4 KB**, Plex starts returning
**400 Bad Request** to that browser while working fine from every other client.

It presents as "Plex is broken on my laptop only." The fix is clearing cookies
for the host, or reaching Plex on its own hostname rather than a shared IP.
When diagnosing, **capture the request on the wire** — reading the browser's
cookie store under-reports the header actually sent.

### Validate endpoints, not container status

After a host or VM reboot, `docker ps` is not sufficient evidence that a stack
is healthy:

- Both Plex containers have come back reporting **`Up` while being internally
  broken** — a `stop` + `start` fixes them, a `restart` does not always.
- A container can exit **127** in a way `restart: always` will not retry, so it
  stays down while the stack looks fine.

This is why `test-api-connectivity.sh` exists and why `system-verify.sh` checks
service endpoints. Treat an HTTP response as the health signal; treat
`docker ps` as necessary but not sufficient. Some services are simply slow to
bind (Bazarr routinely needs ~60s), so poll rather than sampling once.

### GPU transcoding

Hardware transcoding needs the NVIDIA driver on the host **and**
`nvidia-container-toolkit` so the runtime can expose the GPU to the container.
Two things keep it stable:

- **Pin the driver to the production branch** rather than tracking the newest
  release. A newer feature-branch driver is not necessarily the one Plex is
  built against, and the numbering does not tell you which branch a release is
  on — check the vendor's published branch designations.
- After a kernel upgrade the kernel module must rebuild for the new kernel
  (DKMS). Confirm the GPU is actually visible **inside the container**, not just
  on the host, before assuming transcoding survived a reboot.

## 📝 Changelog

Full version history in [CHANGELOG.md](CHANGELOG.md).

---

<div align="center">
  <img src="docs/media/sun.apng" alt="HELIOS" width="200" height="200">
</div>
