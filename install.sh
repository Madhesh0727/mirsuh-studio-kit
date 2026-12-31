#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_NAME="$(whoami)"
HOME_DIR="$HOME"

echo "=== Mirsuh Studio Kit Installer ==="
echo "Install dir: $APP_DIR | User: $USER_NAME"

# 1. System packages
sudo DEBIAN_FRONTEND=noninteractive apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq   python3 python3-pip python3-pil ffmpeg imagemagick   fonts-noto-core fonts-noto-extra pango1.0-tools curl flock

# 2. Install uv if missing
if ! command -v uv >/dev/null 2>&1; then
  curl -fsSL https://astral.sh/uv/install.sh | sh
  export PATH="$HOME_DIR/.local/bin:$PATH"
fi

# 3. Create isolated venv & install all open-source tools
mkdir -p "$APP_DIR/inbox" "$APP_DIR/outbox" "$APP_DIR/refs" "$APP_DIR/outputs" "$APP_DIR/logs"
chmod 700 "$APP_DIR/inbox" "$APP_DIR/outbox" "$APP_DIR/refs"
uv venv "$APP_DIR/.venv"
uv pip install --python "$APP_DIR/.venv/bin/python" -r "$APP_DIR/requirements.txt"

# 4. Initialize starter memory & .env if missing
if [ ! -f "$APP_DIR/memory.json" ]; then
  cp "$APP_DIR/memory.json.example" "$APP_DIR/memory.json"
  chmod 600 "$APP_DIR/memory.json"
fi
if [ ! -f "$APP_DIR/.env" ]; then
  cp "$APP_DIR/.env.example" "$APP_DIR/.env"
  chmod 600 "$APP_DIR/.env"
  echo "Created .env — edit it with your TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USER_ID, and TTS_AI_KEY!"
fi

chmod +x "$APP_DIR/run_daily.sh" "$APP_DIR/mirsuh_brain.py" "$APP_DIR/telegram_bot.py" "$APP_DIR/office_validator.py" "$APP_DIR/transcribe_voice.py"

# 5. Configure systemd units
for unit in mirsuh-telegram.service mirsuh-daily.service; do
  sed -e "s|__INSTALL_DIR__|$APP_DIR|g"       -e "s|__USER__|$USER_NAME|g"       -e "s|__HOME__|$HOME_DIR|g"       "$APP_DIR/systemd/$unit.template" | sudo tee "/etc/systemd/system/$unit" >/dev/null
done
sudo cp "$APP_DIR/systemd/mirsuh-daily.timer" /etc/systemd/system/mirsuh-daily.timer
sudo systemctl daemon-reload

echo ""
echo "=== DONE! ==="
echo "Next steps:"
echo "1. Edit $APP_DIR/.env with your tokens (chmod 600)"
echo "2. Make sure agy is signed in: agy"
echo "3. Start the bot & daily timer:"
echo "   sudo systemctl enable --now mirsuh-telegram.service mirsuh-daily.timer"
