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

## Easiest Setup — Paste This Into `agy` on Your VPS!

```text
Clone https://github.com/Madhesh0727/mirsuh-studio-kit.git into my workspace,
run bash install.sh, ask me for my:
1. TELEGRAM_BOT_TOKEN (from @BotFather)
2. TELEGRAM_ALLOWED_USER_ID (my numeric Telegram ID)
3. TTS_AI_KEY (optional, from tts.ai for voice notes & Reels)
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
