# [![HELIOS](docs/media/banner.svg)](https://pjmarz.github.io/HELIOS/)

**HELIOS is my self-hosted Plex stack.** It runs on Docker inside a Proxmox VM. This repository shows how a request reaches the library and how I maintain the services behind it.

[Project tour](https://pjmarz.github.io/HELIOS/) · [Compose file](docker-compose.yml) · [Script guide](scripts/README.md) · [Troubleshooting](#troubleshooting) · [Changelog](CHANGELOG.md)

## How a request becomes a stream

| 1 · Request | 2 · Select | 3 · Download | 4 · Watch |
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
| Follow the media and management services | [Service map](#service-map) |

> **Before running a script**<br>
> This is a working deployment with private configuration. A fresh clone lacks the host’s environment, secrets and storage mounts.
>
> [Read the environment guide first →](scripts/README.md#environment-management)

## Service map

The root Compose file includes two modules. The media module moves requests through the library. The console module provides administration and monitoring.

| Module | Services | Purpose |
| --- | --- | --- |
| [Media](deployments/media/docker-compose.yml) | Wizarr, Seerr | Manage invitations and requests. |
| Media | Radarr, Sonarr, Prowlarr, Recyclarr | Select releases, coordinate indexers and synchronize quality profiles. |
| Media | SABnzbd, Bazarr | Download files and find subtitles. |
| Media | Plex, Plex Auto Languages | Serve the library and remember playback preferences across episodes. |
| [Console](deployments/console/docker-compose.yml) | Homarr, Tautulli | Show service status and playback activity. |
| Console | Portainer, Portainer Agent, FlareSolverr | Manage containers and support indexer requests. |

<details>
<summary><strong>Networks, configuration and GPU</strong></summary>

- The media services use the default network. The proxy network connects the dashboard and supporting services. A separate network carries Portainer’s agent traffic.
- The host supplies `env.sh`, a private Compose `.env` and file-based Docker secrets. Preserve the separately provisioned Portainer entry during recovery.
- Plex uses GPU passthrough and a 16 GiB memory-backed transcode volume. Verify hardware access from inside the container after a kernel change.

</details>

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
<summary><strong>Wizarr — invite expiry</strong></summary>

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
<summary><strong>Plex — HTTP 400 from a shared host IP</strong></summary>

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
