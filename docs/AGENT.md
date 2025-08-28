# Company Agent (Go)

This document describes building and installing the cross-platform agent included in this repo.

## Build

```bash
make tidy
make build
```

Artifacts in `bin/`:
- `agent` (Linux amd64)
- `agent` (macOS amd64)
- `agent.exe` (Windows amd64)

## Install (Linux/macOS)

```bash
./install/install.sh --yes --url wss://example.com/ws --auth <TOKEN>
```

- User service (systemd) on Linux or LaunchAgent on macOS
- Binary installed to `~/.local/bin/agent`

## Install (Windows)

Run from elevated PowerShell:

```powershell
Set-ExecutionPolicy Bypass -Scope Process -Force
./install/windows/install.ps1 -Yes -Url "wss://example.com/ws" -Auth "<TOKEN>"
```

- Installs to `C:\Program Files\Company\Agent` and registers as `CompanyAgent` service

## Uninstall

- Linux/macOS: `./install/uninstall.sh`
- Windows (Admin PowerShell): `./install/windows/uninstall.ps1`

## Runtime flags/env

- `-url` or `AGENT_URL`
- `-auth` or `AGENT_AUTH`
- `-min-backoff` / `AGENT_MIN_BACKOFF` (e.g., `1s`)
- `-max-backoff` / `AGENT_MAX_BACKOFF` (e.g., `30s`)
- `-insecure-skip-tls-verify` (testing only)

## Consent

Installers prompt unless run with `--yes`/`-Yes`. Ensure end user consent is recorded per policy.