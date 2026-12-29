#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
test "$(id -un)" = ubuntu || { echo "Run as the existing ubuntu SSH user, not root."; exit 1; }
test -f "$HOME/server-dj/data/server_dj_control.json"
target="$HOME/.local/lib/server-dj-public-status"
config="$HOME/.config/server-dj-public-status"
unit=/etc/systemd/system/server-dj-public-status.service
timer=/etc/systemd/system/server-dj-public-status.timer
if [[ -e "$unit" || -e "$timer" || -e "$config/github-token" ]]; then
  echo "Existing public-status installation found. Stop rather than overwrite."; exit 1
fi
/usr/bin/python3 -B -m unittest -v test_status.py
echo "=== READ-ONLY CLOUD HEALTH PREVIEW ==="
/usr/bin/python3 -B status_publish.py
echo "Upload the website ZIP files first, including status.json."
echo "Use a NEW fine-grained GitHub token limited to NVusFrost/server-dj-website, Contents read/write."
read -r -p "Type PUBLISH to authorize periodic status.json commits: " confirmation
[[ "$confirmation" == PUBLISH ]] || { echo "Cancelled. No changes made."; exit 1; }
sudo -v
install -m 700 -d "$target" "$config"
install -m 600 status_publish.py "$target/status_publish.py"
read -rs -p "Paste GitHub token (hidden) and press Enter: " credential
printf '\n'
[[ -n "$credential" ]] || { echo "No token supplied."; exit 1; }
printf '%s\n' "$credential" > "$config/github-token"
unset credential
chmod 600 "$config/github-token"
echo "=== FIRST PUBLIC STATUS UPDATE ==="
/usr/bin/python3 -B "$target/status_publish.py" --publish
sudo tee "$unit" >/dev/null <<'EOF'
[Unit]
Description=Server DJ aggregate website status publisher
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
User=ubuntu
ExecStart=/usr/bin/python3 -B /home/ubuntu/.local/lib/server-dj-public-status/status_publish.py --publish
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
UMask=0077
TimeoutStartSec=90
EOF
sudo tee "$timer" >/dev/null <<'EOF'
[Unit]
Description=Publish public Server DJ status every 15 minutes
[Timer]
OnBootSec=5min
OnUnitActiveSec=15min
AccuracySec=30s
Unit=server-dj-public-status.service
[Install]
WantedBy=timers.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now server-dj-public-status.timer
systemctl list-timers server-dj-public-status.timer --no-pager
echo "=== PUBLIC STATUS TIMER INSTALLED ==="
echo "No bot restarts, no public inbound port changes."
