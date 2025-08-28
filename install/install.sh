#!/usr/bin/env bash
set -euo pipefail

# Cross-platform (Linux/macOS) installer with explicit consent and standard autostart

APP_NAME="company-agent"
SERVICE_LABEL="com.company.agent"
BIN_NAME="agent"
DEFAULT_URL="wss://example.com/ws"

consent=${CONSENT:-}
url=${AGENT_URL:-$DEFAULT_URL}
auth=${AGENT_AUTH:-}

print_usage() {
    echo "Usage: $0 [--yes] [--url URL] [--auth TOKEN]"
    echo "  --yes            non-interactive consent to install"
    echo "  --url URL        WebSocket URL (default: $DEFAULT_URL or AGENT_URL)"
    echo "  --auth TOKEN     Bearer token (default: AGENT_AUTH)"
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --yes|-y)
            consent=yes
            shift
            ;;
        --url)
            url="$2"; shift 2
            ;;
        --auth)
            auth="$2"; shift 2
            ;;
        --help|-h)
            print_usage; exit 0
            ;;
        *)
            echo "Unknown argument: $1" >&2
            print_usage; exit 1
            ;;
    esac
done

if [[ -z "$consent" ]]; then
    echo "This will install $APP_NAME for the current user and enable auto-start using standard OS mechanisms."
    echo "URL: $url"
    if [[ -n "$auth" ]]; then echo "Auth: [provided]"; else echo "Auth: [none]"; fi
    read -r -p "Proceed? [y/N] " answer || true
    case "${answer,,}" in
        y|yes) consent=yes ;;
        *) echo "Aborted."; exit 1 ;;
    esac
fi

OS="$(uname -s)"
ARCH="$(uname -m)"

bin_src_dir="$(cd "$(dirname "$0")"/.. && pwd)"

install_dir="$HOME/.local/bin"
mkdir -p "$install_dir"

# Locate built binary next to this script or in project root's bin
if [[ -x "$bin_src_dir/bin/$BIN_NAME" ]]; then
    cp "$bin_src_dir/bin/$BIN_NAME" "$install_dir/$BIN_NAME"
elif [[ -x "$bin_src_dir/$BIN_NAME" ]]; then
    cp "$bin_src_dir/$BIN_NAME" "$install_dir/$BIN_NAME"
else
    echo "Agent binary not found. Build it first (see README)." >&2
    exit 1
fi

chmod 0755 "$install_dir/$BIN_NAME"

case "$OS" in
    Linux)
        systemd_user_dir="$HOME/.config/systemd/user"
        mkdir -p "$systemd_user_dir"
        service_path="$systemd_user_dir/$APP_NAME.service"
        cat > "$service_path" <<EOF
[Unit]
Description=Company Agent
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=$install_dir/$BIN_NAME -url "$url" ${auth:+-auth "$auth"}
Restart=always
RestartSec=5
Environment=AGENT_URL=$url
EOF

        systemctl --user daemon-reload
        systemctl --user enable --now "$APP_NAME.service"
        echo "Installed and started systemd user service: $APP_NAME"
        ;;
    Darwin)
        launch_agents_dir="$HOME/Library/LaunchAgents"
        mkdir -p "$launch_agents_dir"
        plist="$launch_agents_dir/$SERVICE_LABEL.plist"
        cat > "$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
  <dict>
    <key>Label</key><string>$SERVICE_LABEL</string>
    <key>ProgramArguments</key>
    <array>
      <string>$install_dir/$BIN_NAME</string>
      <string>-url</string><string>$url</string>
      ${auth:+<string>-auth</string><string>$auth</string>}
    </array>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><true/>
    <key>StandardOutPath</key><string>$HOME/Library/Logs/$APP_NAME.out</string>
    <key>StandardErrorPath</key><string>$HOME/Library/Logs/$APP_NAME.err</string>
  </dict>
  </plist>
EOF
        launchctl unload -w "$plist" 2>/dev/null || true
        launchctl load -w "$plist"
        echo "Installed and loaded LaunchAgent: $SERVICE_LABEL"
        ;;
    *)
        echo "Unsupported OS: $OS" >&2
        exit 1
        ;;
esac

echo "Done."

