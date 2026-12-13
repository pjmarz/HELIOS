# [![HELIOS](docs/media/banner.svg)](https://pjmarz.github.io/HELIOS/)

**HELIOS is my self-hosted Plex stack.** It runs on Docker inside a Proxmox VM. This repository shows how a request reaches the library and how I maintain the services behind it.

[Project tour](https://pjmarz.github.io/HELIOS/) · [Compose file](docker-compose.yml) · [Script guide](scripts/README.md) · [Troubleshooting](#troubleshooting) · [Changelog](CHANGELOG.md)

## How a request becomes a stream

| Request | Select | Download | Watch |
| --- | --- | --- | --- |
| Seerr | Radarr or Sonarr | SABnzbd | Plex |

Radarr handles movies and Sonarr handles series. Once SABnzbd finishes, the requesting service imports the files into the library. Plex uses Direct Play when the client supports the file and can use the NVIDIA GPU for transcoding.

## What are you trying to do?

| Task | Start here |
| --- | --- |
| Check the host and Compose configuration | [System verification](scripts/system-verify.sh) |
| Find a service that stopped responding | [API connectivity tests](scripts/test-api-connectivity.sh) |
| Plan an image update | [Rebuild script](scripts/docker-rebuild.sh) with `--dry-run` |
| Review files before cleanup | [Safe previews](scripts/README.md#safe-previews-and-generation) |
| Find a service or maintenance script | [Service map](#service-map) · [Script inventory](#script-inventory) |

> **Before running a script**<br>
> This is a working deployment with private configuration. A fresh clone lacks the host’s environment, secrets and storage mounts.
>
> [Read the environment guide first →](scripts/README.md#environment-management)

## Service map

Select a service to open its upstream project. The two Compose files show how HELIOS connects the services.

### Media and playback

[Media Compose file](deployments/media/docker-compose.yml)

| Service | Role |
| --- | --- |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/wizarr.png" width="24" alt=""> [Wizarr](https://github.com/wizarrrr/wizarr) | Invites viewers and manages access expiry. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/seerr.png" width="24" alt=""> [Seerr](https://github.com/seerr-team/seerr) | Sends approved requests to Radarr or Sonarr. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/radarr.png" width="24" alt=""> [Radarr](https://github.com/Radarr/Radarr) | Selects movies and imports completed downloads. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/sonarr.png" width="24" alt=""> [Sonarr](https://github.com/Sonarr/Sonarr) | Tracks episodes and sorts them into seasons. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/prowlarr.png" width="24" alt=""> [Prowlarr](https://github.com/Prowlarr/Prowlarr) | Shares indexers with Radarr and Sonarr. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/recyclarr.png" width="24" alt=""> [Recyclarr](https://github.com/recyclarr/recyclarr) | Keeps quality profiles and custom formats in sync. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/sabnzbd.png" width="24" alt=""> [SABnzbd](https://github.com/sabnzbd/sabnzbd) | Downloads and unpacks files before import. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/bazarr.png" width="24" alt=""> [Bazarr](https://github.com/morpheus65535/bazarr) | Finds subtitles for movies and episodes. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/plex.png" width="24" alt=""> [Plex](https://github.com/plexinc/pms-docker) | Serves the library and transcodes when needed. |
| <img src="https://avatars.githubusercontent.com/u/19256051?v=4" width="24" alt=""> [Plex Auto Languages](https://github.com/RemiRigal/Plex-Auto-Languages) | Carries audio and subtitle choices across episodes. |

### Management

[Console Compose file](deployments/console/docker-compose.yml)

| Service | Role |
| --- | --- |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/homarr.png" width="24" alt=""> [Homarr](https://github.com/homarr-labs/homarr) | Brings service status and shortcuts into one dashboard. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/tautulli.png" width="24" alt=""> [Tautulli](https://github.com/Tautulli/Tautulli) | Tracks playback history and transcode activity. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/portainer.png" width="24" alt=""> [Portainer](https://github.com/portainer/portainer) | Manages containers, networks and volumes. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/portainer.png" width="24" alt=""> [Portainer Agent](https://github.com/portainer/agent) | Connects Portainer to the Docker host. |
| <img src="https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/flaresolverr.png" width="24" alt=""> [FlareSolverr](https://github.com/FlareSolverr/FlareSolverr) | Handles selected indexer requests for Prowlarr. |

<details>
<summary><strong>Architecture · Compose, networks, secrets and GPU</strong></summary>

**Compose layout**

The root project `helios` includes the media and console files. Each module shares configuration through YAML anchors. Start at the root so both modules inherit the same project and shared resources.

**Three networks**

Media services use `helios_default`. Homarr, Tautulli and FlareSolverr also join `helios_proxy`. Portainer talks to its agent over `helios_console_agent_network`. The agent mounts the Docker socket. Homarr also reads it for discovery.

**Configuration and secrets**

The host supplies `env.sh` and a private Compose `.env`. Keep the separately provisioned Portainer setting during recovery. Compose mounts the file-backed Plex token at `/run/secrets/plex_token` for Plex Auto Languages, which waits for Plex to pass its health check.

**GPU and temporary storage**

Proxmox passes the NVIDIA GPU to the VM. Compose reserves GPU access for Plex and mounts a 16 GiB memory-backed volume at `/transcode`. After a kernel update, check the GPU inside Plex and confirm hardware use during a transcode. Direct Play skips that step.

</details>

## Script inventory

[Script guide](scripts/README.md) · [Environment checks](scripts/README.md#environment-management)

| Maintenance script | What it does |
| --- | --- |
| [system-verify.sh](scripts/system-verify.sh) | Checks Docker, configuration, secrets and storage prerequisites. |
| [test-api-connectivity.sh](scripts/test-api-connectivity.sh) | Probes service APIs to find failures a container status check can miss. |
| [docker-rebuild.sh](scripts/docker-rebuild.sh) | Previews image updates with `--dry-run` and checks service health after an update. |
| [compose-up.sh](scripts/compose-up.sh) | Starts HELIOS from the root Compose file. |
| [compose-down.sh](scripts/compose-down.sh) | Stops the HELIOS project and keeps its volumes. |
| [compose-refresh.sh](scripts/compose-refresh.sh) | Runs the stop and start scripts in order. Expect a playback interruption. |
| [docker-restart.sh](scripts/docker-restart.sh) | Restarts Docker itself. This can interrupt **every stack on the host**. |
| [media-clean.sh](scripts/media-clean.sh) | Lists cleanup candidates by default. Applying changes requires confirmation, idle queues and verified storage. |

<details>
<summary><strong>Shared helpers and regression tests</strong></summary>

- [_common.sh](scripts/_common.sh) — Shares path detection, environment loading, logging and error handling across scripts.
- [helios_env.py](scripts/helios_env.py) — Validates the private Compose environment and writes only when explicitly requested.
- [media_clean.py](scripts/media_clean.py) — Checks paths, locks and queue activity for the cleanup script.

The tests cover [Compose scope](scripts/test_compose_scope.py), [environment handling](scripts/test_helios_env.py) and [cleanup safeguards](scripts/test_media_clean.py).

</details>

## Storage and recovery

<details>
<summary><strong>Storage, volumes and ownership</strong></summary>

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

</details>

## Troubleshooting

Start with the failing request. An active container alone cannot tell you whether playback, API access or remote access works.

<details>
<summary><strong>A request is stuck</strong></summary>

Check its status in Seerr, then the activity queue in Radarr or Sonarr. If SABnzbd completed the download, check import history and library visibility before retrying the request.

</details>

<details>
<summary><strong>Wizarr</strong></summary>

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

</details>

<details>
<summary><strong>Plex</strong></summary>

When many services share one host, they also share a cookie origin: **cookies
ignore the port**, so every service on `http://<host>:<port>` writes into the
same jar. Once that jar exceeds roughly **4 KB**, Plex starts returning
**400 Bad Request** to that browser while working fine from every other client.

It presents as "Plex is broken on my laptop only." The fix is clearing cookies
for the host, or reaching Plex on its own hostname rather than a shared IP.
When diagnosing, **capture the request on the wire** — reading the browser's
cookie store under-reports the header actually sent.

</details>

<details>
<summary><strong>Validate endpoints, not container status</strong></summary>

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

</details>

<details>
<summary><strong>GPU transcoding</strong></summary>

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

</details>

---

[Release history](CHANGELOG.md) · [License](LICENSE) · [Back to the project tour](https://pjmarz.github.io/HELIOS/)
