# Mirsuh Studio Kit — Your Own Private AI Super-Agent

Deploy a **100% private, end-to-end controlled Telegram AI agent** on your own Linux VPS (Ubuntu/Debian or InstaBox) powered by **Antigravity CLI (`agy`)**.

### What You Get
- **Natural Chat Control (no `/` required!)** — chat normally or say *"make a PPT about AI"*, *"export a PDF report"*, *"build an Excel tracker"*, *"make a poster"*, *"remind me in 20m"*, *"make a reel about..."*.
- **Voice-to-Agent (`faster-whisper` small + FFmpeg)** — hold the mic in Telegram, speak English or Tamil, and your agent acts automatically (or asks a clarifying question if details are missing!).
- **Zero-Error Office Suite + Validator** — `.pptx`, `.docx`, `.pdf`, `.xlsx` validated automatically before sending.
- **Reference Template Matching (`ref`, `referral`, `demo`, `template`)** — upload any sample PPT/PDF/DOCX/image and future files clone its style.
- **Open-Source Power Tools (`8` skills included)**: `yt-dlp`, `beautifulsoup4`, `html2text`, `qrcode`, `matplotlib`, `openpyxl`, `python-pptx`, `python-docx`, `reportlab`, `pypdf`, `ffmpeg`, `ImageMagick`.
- **Hardened by Default** — fail-closed Telegram User ID lock, symlink guard, 35 MB streaming upload cap, SSRF host allowlist, atomic JSON writes, `flock` lock, systemd `UMask=0077` / `NoNewPrivileges` / `PrivateTmp`.

---

## Step 0 — Install `agy` CLI & Prerequisites (First Time Only)

On any **Ubuntu / Debian VPS** (or InstaBox sandbox):

1. **Install basic prerequisites (`curl`, `git`, `sudo`)**:
   ```bash
   sudo apt update && sudo apt install -y curl git sudo
   ```
2. **Install official Google Antigravity CLI (`agy`)**:
   ```bash
   curl -fsSL https://antigravity.google/cli/install.sh | bash
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
   agy --version
   ```
3. **Sign in to `agy` once**:
   ```bash
   agy login
   ```
   *(Over headless SSH, use `agy --hub` if you prefer its browser sign-in UI.)*
4. **Launch `agy` with Turbo (Auto-Approve) or Auto Mode**:
   - **Safer Auto Mode (recommended)**:
     ```bash
     agy --mode auto
     ```
   - **Full Turbo Mode** *(auto-approves all tool calls — only use with trusted repos & prompts!)*:
     ```bash
     agy --dangerously-skip-permissions
     ```
5. **Pre-create your free keys** (keep them private — never share publicly!):
   - **Telegram Bot Token**: message **`@BotFather`** → `/newbot` → copy the token.
   - **Your Telegram User ID**: message **`@userinfobot`** (or send `/myid` to your bot later) → copy the numeric ID.
   - **Optional — TTS.ai API Key**: sign up at [tts.ai](https://tts.ai/?ref=7Sve7PrQ9d) for voice notes & 2D Reels (`kokoro / af_heart` English & `indic-parler / ta_kavya` Tamil).

---

## Step 1 — Paste This One-Shot Prompt Into `agy`!

```text
Clone https://github.com/Madhesh0727/mirsuh-studio-kit.git into my workspace,
run bash install.sh, ask me for my:
1. TELEGRAM_BOT_TOKEN (from @BotFather)
2. TELEGRAM_ALLOWED_USER_ID (my numeric Telegram ID)
3. TTS_AI_KEY (optional, from https://tts.ai/?ref=7Sve7PrQ9d for voice notes & Reels)
Write them securely to .env (chmod 600 — never print them back),
enable mirsuh-telegram.service and mirsuh-daily.timer,
and run a quick health check confirming both services are active!
```

---

## Manual 3-Step Setup
```bash
git clone https://github.com/Madhesh0727/mirsuh-studio-kit.git
cd mirsuh-studio-kit
bash install.sh
nano .env   # add TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USER_ID, TTS_AI_KEY
sudo systemctl enable --now mirsuh-telegram.service mirsuh-daily.timer
```

## Security Notice
- **Never commit `.env`, `memory.json`, `inbox/`, `outbox/`, or `refs/`** (already blocked by `.gitignore`).
- `TELEGRAM_ALLOWED_USER_ID` is **mandatory** — the bot refuses to start without it so strangers cannot access your VPS.
- Each user runs on their **own** VPS with their **own** keys and full end-to-end control.
