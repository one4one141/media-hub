#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="mediahub"
APP_PORT="4546"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_USER="${SUDO_USER:-$USER}"
APP_HOME="$(getent passwd "$APP_USER" | cut -d: -f6)"
DATA_DIR="$APP_HOME/.local/share/mediahub"
CONFIG_DIR="$APP_HOME/.config/mediahub"
ENV_FILE="$CONFIG_DIR/mediahub.env"
SERVICE_FILE="/etc/systemd/system/mediahub.service"

if [[ "$EUID" -eq 0 ]]; then
  echo "Please run this installer as your normal Ubuntu user, not with sudo."
  exit 1
fi
if ! command -v sudo >/dev/null 2>&1; then
  echo "sudo is required."
  exit 1
fi

echo "======================================"
echo "          MediaHub Installer"
echo "======================================"
echo "Project: $PROJECT_DIR"
echo "User:    $APP_USER"
echo "Port:    $APP_PORT"
echo
echo "This installs MediaHub separately. It does not modify CinemaHub."

echo "[1/8] Installing system packages..."
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip nodejs npm

echo "[2/8] Creating persistent data and configuration folders..."
mkdir -p "$DATA_DIR" "$CONFIG_DIR"
chmod 700 "$DATA_DIR" "$CONFIG_DIR"

echo "[3/8] Creating Python environment and installing backend requirements..."
python3 -m venv "$PROJECT_DIR/venv"
"$PROJECT_DIR/venv/bin/python" -m pip install --upgrade pip
"$PROJECT_DIR/venv/bin/pip" install -r "$PROJECT_DIR/backend/requirements.txt"

echo "[4/8] Installing frontend dependencies and building the app..."
cd "$PROJECT_DIR"
npm install
npm run build

echo "[5/8] Creating persistent encryption key..."
if [[ ! -f "$ENV_FILE" ]]; then
  SECRET_KEY="$("$PROJECT_DIR/venv/bin/python" -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
  umask 077
  cat > "$ENV_FILE" <<EOF
MEDIAHUB_DATA_DIR=$DATA_DIR
MEDIAHUB_SECRET_KEY=$SECRET_KEY
MEDIAHUB_SESSION_DAYS=7
MEDIAHUB_COOKIE_SECURE=false
EOF
  chmod 600 "$ENV_FILE"
  echo "Created a new private MediaHub configuration."
else
  echo "Existing configuration found; preserving encryption key and settings."
fi

echo "[6/8] Creating your administrator login..."
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
cd "$PROJECT_DIR"
"$PROJECT_DIR/venv/bin/python" -m backend.setup_admin

echo "[7/8] Installing and enabling the MediaHub service..."
sudo tee "$SERVICE_FILE" >/dev/null <<EOF
[Unit]
Description=MediaHub self-hosted media dashboard
After=network.target

[Service]
Type=simple
User=$APP_USER
WorkingDirectory=$PROJECT_DIR
EnvironmentFile=$ENV_FILE
ExecStart=$PROJECT_DIR/venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port $APP_PORT
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=$DATA_DIR

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable mediahub
sudo systemctl restart mediahub

echo "[8/8] Checking service health..."
sleep 3
if ! sudo systemctl is-active --quiet mediahub; then
  echo "MediaHub did not start. Recent logs:"
  sudo journalctl -u mediahub -n 60 --no-pager
  exit 1
fi
if command -v curl >/dev/null 2>&1; then
  curl --fail --silent http://127.0.0.1:$APP_PORT/api/health || true
  echo
fi

echo
echo "======================================"
echo "MediaHub installation complete."
echo "Open: http://$(hostname -I | awk '{print $1}'):$APP_PORT"
echo "Service: sudo systemctl status mediahub"
echo "Logs:    sudo journalctl -u mediahub -f"
echo "======================================"
