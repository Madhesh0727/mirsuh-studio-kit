#!/usr/bin/env python3
"""
Fast, zero-token local helper tools for @Mirsuhbot Super-Agent:
- Smart reminder parser & persistent store (IST aware: UTC+05:30)
- Instant 1080x1080 Mirsuh Instagram poster / thumbnail generator
- File converter (mp3, 9:16 vertical, pdf from image, png/jpg/webp)
- Disk stats & safe _frames/ temp cleanup
- TTS.ai Kokoro af_heart voice-note sender helper
"""
import datetime
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BRAIN_DIR = Path(__file__).resolve().parent
MIRSUH_ROOT = BRAIN_DIR.parent
OUTBOX_DIR = MIRSUH_ROOT / "outbox"
OUTPUTS_DIR = BRAIN_DIR / "outputs"
MEMORY_PATH = BRAIN_DIR / "memory.json"
REMINDERS_PATH = BRAIN_DIR / "reminders.json"
SPRITE_HAPPY = MIRSUH_ROOT / "my-mirsuh" / "mirsuh-godot" / "assets" / "anime" / "happy_eyes.png"
FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
IST_OFFSET = datetime.timedelta(hours=5, minutes=30)

def now_ist() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc) + IST_OFFSET

# -------------------- 1. REMINDERS --------------------
def load_reminders() -> list[dict]:
    if not REMINDERS_PATH.exists():
        return []
    try:
        return json.loads(REMINDERS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []

def save_reminders(items: list[dict]) -> None:
    REMINDERS_PATH.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def parse_reminder(raw: str) -> tuple[datetime.datetime, str] | None:
    """
    Accepts:
      - 'in 15m drink water' / 'in 2h take a break'
      - '21:30 post reel' / '8pm meditate' / '9:15am check mail'
    Returns (due_utc_naive, message) or None.
    """
    s = raw.strip()
    now_u = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    now_i = now_u + IST_OFFSET

    m_rel = re.match(r"^in\s+(\d+)\s*(m|min|mins|h|hr|hrs|s|sec)\s+(.+)$", s, re.I)
    if m_rel:
        val, unit, msg = int(m_rel.group(1)), m_rel.group(2).lower(), m_rel.group(3).strip()
        delta = datetime.timedelta(seconds=val if unit.startswith("s") else (val * 60 if unit.startswith("m") else val * 3600))
        return now_u + delta, msg

    m_abs = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s+(.+)$", s, re.I)
    if m_abs:
        hh, mm, ampm, msg = int(m_abs.group(1)), int(m_abs.group(2) or 0), (m_abs.group(3) or "").lower(), m_abs.group(4).strip()
        if ampm == "pm" and hh < 12:
            hh += 12
        elif ampm == "am" and hh == 12:
            hh = 0
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            return None
        target_i = now_i.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target_i <= now_i:
            target_i += datetime.timedelta(days=1)
        return target_i - IST_OFFSET, msg
    return None

def add_reminder(chat_id: int, raw: str) -> str:
    parsed = parse_reminder(raw)
    if not parsed:
        return "Try:\n• /remind in 20m drink water\n• /remind 8pm post reel\n• /remind 21:30 sleep time"
    due_u, msg = parsed
    due_i = due_u + IST_OFFSET
    items = load_reminders()
    items.append({"chat_id": chat_id, "due_utc": due_u.isoformat(), "due_ist": due_i.strftime("%Y-%m-%d %H:%M IST"), "text": msg, "done": False})
    save_reminders(items)
    return f"Got it! I'll remind you at {due_i.strftime('%I:%M %p IST')}:\n\"{msg}\""

def pop_due_reminders() -> list[dict]:
    items = load_reminders()
    now_u = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    due, changed = [], False
    for it in items:
        if it.get("done"):
            continue
        dt = datetime.datetime.fromisoformat(it["due_utc"])
        if dt <= now_u:
            it["done"] = True
            due.append(it)
            changed = True
    if changed:
        # Keep recent 50 history entries
        save_reminders(items[-50:])
    return due

# -------------------- 2. POSTER / THUMBNAIL MAKER --------------------
def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textbbox((0, 0), t, font=font)[2] <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def make_mirsuh_poster(title: str, subtitle: str = "Mirsuh Studio  •  @worldenduser") -> Path:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    S = 1080
    canvas = Image.new("RGBA", (S, S), (14, 10, 34, 255))
    d = ImageDraw.Draw(canvas)
    for y in range(S):
        t = y / float(S - 1)
        d.line([(0, y), (S, y)], fill=(int(18 + 38 * t), int(12 + 18 * t), int(48 + 56 * (1 - abs(t - 0.5))), 255))

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for cx, cy, col, r in [(280, 360, (168, 85, 247), 340), (760, 720, (253, 224, 71), 300)]:
        for k in range(4, 0, -1):
            rr = int(r * k / 2.6)
            gd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(*col, int(42 / k)))
    canvas = Image.alpha_composite(canvas, glow)
    d = ImageDraw.Draw(canvas)

    # Outer neon border
    d.rounded_rectangle((36, 36, S - 36, S - 36), radius=48, outline=(196, 181, 253, 210), width=6)
    d.rounded_rectangle((52, 52, S - 52, S - 52), radius=40, outline=(253, 224, 71, 150), width=3)

    # Mirsuh happy mascot on lower right
    if SPRITE_HAPPY.exists():
        sp = Image.open(SPRITE_HAPPY).convert("RGBA")
        sp = sp.crop(sp.getbbox()) if sp.getbbox() else sp
        sc = 470.0 / sp.height
        sp = sp.resize((int(sp.width * sc), 470), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sp, (S - sp.width - 78, S - sp.height - 82))

    # Crisp title typography on top-left
    f_tag = ImageFont.truetype(FONT_BOLD, 28)
    f_title = ImageFont.truetype(FONT_BOLD, 74)
    f_sub = ImageFont.truetype(FONT_BOLD, 30)

    d.rounded_rectangle((90, 96, 395, 152), radius=28, fill=(139, 92, 246, 235))
    d.text((120, 108), "MIRSUH STUDIO", font=f_tag, fill=(255, 255, 255))

    lines = _wrap(d, title.strip(), f_title, 860)[:4]
    y_t = 215
    for ln in lines:
        d.text((92, y_t + 5), ln, font=f_title, fill=(18, 8, 42, 210))
        d.text((90, y_t), ln, font=f_title, fill=(254, 240, 138))
        y_t += 90

    d.text((90, S - 135), subtitle, font=f_sub, fill=(226, 232, 240))
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:32] or "poster"
    out = OUTBOX_DIR / f"mirsuh_poster_{slug}.png"
    canvas.convert("RGB").save(out, quality=95)
    return out

# -------------------- 3. FILE CONVERTER --------------------
def convert_file(src: Path, target: str) -> Path:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    t = target.strip().lower().lstrip(".")
    stem = src.stem
    if t == "mp3":
        out = OUTBOX_DIR / f"{stem}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vn", "-c:a", "libmp3lame", "-b:a", "192k", str(out)], check=True)
        return out
    if t in ("9:16", "vertical", "reel"):
        out = OUTBOX_DIR / f"{stem}_9x16.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
            "-lavfi", "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5[bg];[0:v]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out),
        ], check=True)
        return out
    if t in ("png", "jpg", "jpeg", "webp"):
        ext = "jpg" if t == "jpeg" else t
        out = OUTBOX_DIR / f"{stem}.{ext}"
        im = Image.open(src).convert("RGB" if ext == "jpg" else "RGBA")
        im.save(out, quality=95)
        return out
    if t == "pdf":
        out = OUTBOX_DIR / f"{stem}.pdf"
        im = Image.open(src).convert("RGB")
        im.save(out, "PDF", resolution=150.0)
        return out
    raise ValueError(f"Unsupported target '{target}'. Use: mp3, 9:16, pdf, png, jpg, webp")

# -------------------- 4. STATS & CLEANUP --------------------
def get_stats() -> str:
    mem = json.loads(MEMORY_PATH.read_text(encoding="utf-8")) if MEMORY_PATH.exists() else {}
    rems = [r for r in load_reminders() if not r.get("done")]
    total_r, used_r, free_r = shutil.disk_usage("/")
    total_d, used_d, free_d = shutil.disk_usage("/data")
    mp4s = list(OUTPUTS_DIR.rglob("*.mp4")) if OUTPUTS_DIR.exists() else []
    return (
        "Mirsuh Studio Stats\n"
        f"• Reels generated: {len(mp4s)} (memory counter: {mem.get('last_episode_number', 0)})\n"
        f"• Memories saved: {len(mem.get('daily_memories', []))}\n"
        f"• Active reminders: {len(rems)}\n"
        f"• Root disk free: {free_r // (1024**3)}G / {total_r // (1024**3)}G\n"
        f"• /data disk free: {free_d // (1024**3)}G / {total_d // (1024**3)}G\n"
        f"• Time (IST): {now_ist().strftime('%Y-%m-%d %I:%M %p')}"
    )

def cleanup_temp_frames() -> tuple[int, float]:
    removed_dirs, freed_bytes = 0, 0
    if OUTPUTS_DIR.exists():
        for d in OUTPUTS_DIR.rglob("_frames"):
            if d.is_dir():
                for f in d.rglob("*"):
                    if f.is_file():
                        freed_bytes += f.stat().st_size
                shutil.rmtree(d, ignore_errors=True)
                removed_dirs += 1
    return removed_dirs, freed_bytes / (1024 * 1024)
