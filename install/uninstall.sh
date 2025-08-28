#!/usr/bin/env bash
set -euo pipefail

APP_NAME="company-agent"
SERVICE_LABEL="com.company.agent"
BIN_NAME="agent"

OS="$(uname -s)"

case "$OS" in
    Linux)
        systemctl --user disable --now "$APP_NAME.service" 2>/dev/null || true
        rm -f "$HOME/.config/systemd/user/$APP_NAME.service"
        rm -f "$HOME/.local/bin/$BIN_NAME"
        echo "Uninstalled $APP_NAME for current user."
        ;;
    Darwin)
        launchctl unload -w "$HOME/Library/LaunchAgents/$SERVICE_LABEL.plist" 2>/dev/null || true
        rm -f "$HOME/Library/LaunchAgents/$SERVICE_LABEL.plist"
        rm -f "$HOME/.local/bin/$BIN_NAME"
        echo "Uninstalled $SERVICE_LABEL."
        ;;
    *)
        echo "Unsupported OS: $OS" >&2
        exit 1
        ;;
esac

echo "Done."

