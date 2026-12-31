#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Prevent overlapping scheduled + manual runs
LOCK_FILE="/tmp/mirsuh-daily.lock"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "[run_daily] Another Reel run is already active — skipping."
  exit 0
fi

if [ -f "$DIR/.env" ]; then
  set -a
  source "$DIR/.env"
  set +a
fi

ARGS=(run --lang "${MIRSUH_LANG:-en}")
if [ -n "${IG_USER_ID:-}" ] && [ -n "${IG_ACCESS_TOKEN:-}" ] && [ -n "${PUBLIC_BASE_URL:-}" ]; then
  ARGS+=(--publish)
fi

mkdir -p "$DIR/logs"
python3 "$DIR/mirsuh_brain.py" "${ARGS[@]}" >> "$DIR/logs/daily.log" 2>&1

# Auto-deliver the latest rendered Reel MP4 + caption to Creator on Telegram (@Mirsuhbot)
if [ -n "${TELEGRAM_BOT_TOKEN:-}" ] && [ -n "${TELEGRAM_ALLOWED_USER_ID:-}" ]; then
  python3 - "$DIR" >> "$DIR/logs/daily.log" 2>&1 <<'PY'
import json, os, subprocess, sys
from pathlib import Path

brain_dir = Path(sys.argv[1])
mem = json.loads((brain_dir / "memory.json").read_text(encoding="utf-8"))
ep_num = mem.get("last_episode_number", 0)
latest = next((e for e in reversed(mem.get("episodes", [])) if e.get("episode") == ep_num), None)
if not latest:
    print("[TG Deliver] No latest episode found.")
    sys.exit(0)

mp4 = (brain_dir.parent / latest["video_path"]).resolve()
if not mp4.is_relative_to(brain_dir.parent.resolve()) or not mp4.exists():
    print(f"[TG Deliver] MP4 missing or unsafe: {mp4}")
    sys.exit(0)

cap_file = mp4.parent / "caption.txt"
cap = cap_file.read_text(encoding="utf-8").strip() if cap_file.exists() else latest.get("title", "")

tok = os.environ["TELEGRAM_BOT_TOKEN"].strip()
cid = os.environ["TELEGRAM_ALLOWED_USER_ID"].strip()
header = "🎬 Ready to post on @worldenduser\n\n"
res = subprocess.run([
    "curl", "-sS", "--connect-timeout", "10", "--max-time", "120",
    "-X", "POST", f"https://api.telegram.org/bot{tok}/sendVideo",
    "--form-string", f"chat_id={cid}",
    "-F", f"video=@{mp4}",
    "--form-string", "supports_streaming=true",
    "--form-string", f"caption={(header + cap)[:1000]}",
], capture_output=True, text=True, timeout=130)
if res.returncode != 0:
    print(f"[TG Deliver] curl error: {res.stderr.strip()[:200]}")
    sys.exit(1)
try:
    j = json.loads(res.stdout or "{}")
    print(f"[TG Deliver] Sent {mp4.name} | ok={j.get('ok')} | desc={j.get('description', '')}")
except json.JSONDecodeError:
    print(f"[TG Deliver] Non-JSON response for {mp4.name}")
PY
fi
