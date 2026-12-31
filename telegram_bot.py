#!/usr/bin/env python3
"""
Mirsuh Super-Agent Telegram Bot (v3 — Full 8-Feature Suite) on InstaBox VPS.

Commands:
- Casual chat       -> warm Doraemon-style reply via agy, saved into memory.json
- Upload photo/vid  -> downloaded to /data/home/mirsuh/inbox/ for /edit, /convert, or /agy
- /reel [topic]     -> fresh unique story Reel written by agy (voice + lip-sync + ducked BGM)
- /voice <text>     -> sends a real TTS.ai Kokoro af_heart voice note back
- /ppt <topic>      -> styled PowerPoint (.pptx) built & returned
- /doc <topic>      -> formatted Word doc (.docx) built & returned
- /pdf <topic>      -> clean A4 PDF report (.pdf) built & returned
- /excel <topic>    -> styled Excel spreadsheet (.xlsx) built & returned
- /poster <title>   -> instant 1080x1080 Mirsuh neon IG post / thumbnail PNG
- /research <query> -> web/URL summary in bullets (via agy)
- /edit <prompt>    -> edits your last uploaded photo/video & returns it
- /convert <fmt>    -> converts last uploaded file (mp3, 9:16, pdf, png, jpg, webp)
- /remind <t> <msg> -> smart IST reminder (e.g. '/remind in 20m water' or '/remind 8pm post reel')
- /reminders        -> list pending reminders
- /stats            -> Reel count, memories, reminders, disk free
- /cleanup          -> removes old _frames/ temp folders (keeps final MP4s safe!)
- /agy <task>       -> full VPS agent with auto-return of new outbox/ files
"""
import datetime
import json
import os
import re
import socket
import subprocess
import sys
import threading
import tempfile
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

socket.setdefaulttimeout(45)

BRAIN_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BRAIN_DIR))

import mirsuh_brain as mb
import tools_extra as tx

MIRSUH_ROOT = BRAIN_DIR.parent
PERSONA_PATH = BRAIN_DIR / "persona.json"
MEMORY_PATH = BRAIN_DIR / "memory.json"
INBOX_DIR = MIRSUH_ROOT / "inbox"
OUTBOX_DIR = MIRSUH_ROOT / "outbox"
REFS_DIR = MIRSUH_ROOT / "refs"
STATE_PATH = BRAIN_DIR / ".bot_state.json"
AGY_BIN = os.environ.get("AGY_BIN", "/data/home/.local/bin/agy")

INBOX_DIR.mkdir(parents=True, exist_ok=True)
OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
REFS_DIR.mkdir(parents=True, exist_ok=True)

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
ALLOWED_UID = os.environ.get("TELEGRAM_ALLOWED_USER_ID", "").strip()
if not TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN is not set in environment / .env")
if not ALLOWED_UID or not ALLOWED_UID.isdigit():
    raise RuntimeError("TELEGRAM_ALLOWED_USER_ID must be set to a numeric Telegram User ID (fail-closed).")

API_BASE = f"https://api.telegram.org/bot{TOKEN}"
FILE_BASE = f"https://api.telegram.org/file/bot{TOKEN}"

AGY_ENV = dict(os.environ)
AGY_ENV.update({
    "HOME": "/data/home",
    "USER": "user",
    "LOGNAME": "user",
    "LANG": "C.UTF-8",
    "SSH_CONNECTION": "1",
    "PATH": "/data/home/.local/bin:/usr/local/bin:/usr/bin:/bin",
})

def tg_call(method: str, params: dict | None = None, timeout: int = 38) -> dict:
    data = urllib.parse.urlencode(params or {}).encode("utf-8") if params else None
    req = urllib.request.Request(f"{API_BASE}/{method}", data=data, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def clean_telegram_text(text: str) -> str:
    """Strip raw markdown clutter (*, **, ###, backticks) so Telegram replies read cleanly."""
    if not text:
        return "(done)"
    cleaned_lines = []
    for line in text.splitlines():
        # Strip leading markdown heading hashes (e.g. "## Title" -> "Title")
        line = re.sub(r"^\s{0,3}#{1,6}\s+", "", line)
        # Turn leading "* " bullets into neat "• "
        line = re.sub(r"^(\s*)[*-]\s+", r"\1• ", line)
        cleaned_lines.append(line)
    out = "\n".join(cleaned_lines)
    # Remove bold/italic asterisks and inline backticks
    out = out.replace("**", "").replace("__", "")
    out = re.sub(r"`([^`]+)`", r"\1", out)
    out = out.replace("*", "").replace("```", "")
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip() or "(done)"

def send_text(chat_id: int, text: str) -> None:
    text = clean_telegram_text(text)
    for i in range(0, len(text), 3800):
        tg_call("sendMessage", {"chat_id": str(chat_id), "text": text[i : i + 3800]})

def send_typing(chat_id: int) -> None:
    try:
        tg_call("sendChatAction", {"chat_id": str(chat_id), "action": "typing"})
    except Exception:
        pass

def send_file(chat_id: int, file_path: Path, caption: str = "") -> None:
    ext = file_path.suffix.lower()
    if ext in (".mp4", ".mov", ".m4v"):
        endpoint, field = "sendVideo", "video"
    elif ext in (".png", ".jpg", ".jpeg", ".webp"):
        endpoint, field = "sendPhoto", "photo"
    elif ext in (".ogg", ".opus"):
        endpoint, field = "sendVoice", "voice"
    elif ext in (".mp3", ".wav", ".m4a"):
        endpoint, field = "sendAudio", "audio"
    else:
        endpoint, field = "sendDocument", "document"
    cmd = [
        "curl", "-sS", "--connect-timeout", "10", "--max-time", "120",
        "-X", "POST", f"{API_BASE}/{endpoint}",
        "--form-string", f"chat_id={chat_id}",
        "-F", f"{field}=@{file_path}",
    ]
    if endpoint == "sendVideo":
        cmd.extend(["--form-string", "supports_streaming=true"])
    if caption:
        cmd.extend(["--form-string", f"caption={caption[:1000]}"])
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=130)
    if res.returncode != 0:
        raise RuntimeError(f"Telegram upload curl failed: {res.stderr.strip()[:200]}")
    try:
        j = json.loads(res.stdout or "{}")
        if not j.get("ok"):
            raise RuntimeError(f"Telegram rejected upload: {j.get('description', 'unknown error')}")
    except json.JSONDecodeError:
        pass

MAX_UPLOAD_BYTES = 35 * 1024 * 1024

def download_tg_file(file_id: str, target_name: str) -> Path:
    info = tg_call("getFile", {"file_id": file_id})
    result = info.get("result", {})
    if int(result.get("file_size", 0) or 0) > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds 35 MB safety limit.")
    remote_path = result["file_path"]
    if ".." in remote_path or remote_path.startswith("/"):
        raise ValueError("Unsafe remote file path.")
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", Path(target_name).name).lstrip(".-") or "upload.bin"
    dest = (INBOX_DIR / f"{uuid.uuid4().hex[:8]}_{clean}").resolve()
    if not dest.is_relative_to(INBOX_DIR.resolve()):
        raise ValueError("Unsafe destination path.")
    total = 0
    with urllib.request.urlopen(f"{FILE_BASE}/{remote_path}", timeout=30) as resp, open(dest, "wb") as out:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                out.close()
                dest.unlink(missing_ok=True)
                raise ValueError("File stream exceeded 35 MB safety limit.")
            out.write(chunk)
    return dest

def load_json(path: Path, default: dict | None = None) -> dict:
    if not path.exists():
        return default if default is not None else {}
    return json.loads(path.read_text(encoding="utf-8"))

def _atomic_write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)

def save_state(state: dict) -> None:
    _atomic_write_json(STATE_PATH, state)

def save_memory_note(note: str, mood: str = "telegram-chat") -> None:
    mem = load_json(MEMORY_PATH, {"daily_memories": []})
    mem.setdefault("daily_memories", []).append({
        "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "mood": mood,
        "note": note[:500],
    })
    mem["daily_memories"] = mem["daily_memories"][-200:]
    _atomic_write_json(MEMORY_PATH, mem)

def _is_safe_outbox_file(p: Path) -> bool:
    return not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(OUTBOX_DIR.resolve())

def snapshot_outbox() -> dict[str, float]:
    return {str(p): p.stat().st_mtime for p in OUTBOX_DIR.rglob("*") if _is_safe_outbox_file(p)}

def return_new_outbox_files(chat_id: int, before: dict[str, float]) -> int:
    sent = 0
    for p in sorted(OUTBOX_DIR.rglob("*")):
        if not _is_safe_outbox_file(p):
            continue
        sp = str(p)
        if sp not in before or p.stat().st_mtime > before[sp]:
            try:
                send_file(chat_id, p, caption=f"Here you go, Creator! ({p.name})")
                sent += 1
            except Exception as e:
                print(f"[Mirsuh TG] File return err for {p}: {e}", flush=True)
    return sent

def synthesize_and_send_voice(chat_id: int, text: str) -> None:
    persona = load_json(PERSONA_PATH)
    lang = "ta" if any("\u0B80" <= c <= "\u0BFF" for c in text) else "en"
    with tempfile.TemporaryDirectory() as td:
        raw_wav = Path(td) / "voice.wav"
        ogg_path = Path(td) / "voice.ogg"
        mb.tts_ai_synthesize(text[:450], raw_wav, persona, lang=lang)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_wav), "-c:a", "libopus", "-b:a", "48k", str(ogg_path)], check=True, timeout=60)
        send_file(chat_id, ogg_path)

def run_agy_task(chat_id: int, prompt: str, timeout_sec: int = 210) -> None:
    before = snapshot_outbox()
    send_typing(chat_id)
    try:
        res = subprocess.run(
            [AGY_BIN, "--dangerously-skip-permissions", "-p", prompt, "--print-timeout", f"{timeout_sec}s"],
            capture_output=True, text=True, timeout=timeout_sec + 25, cwd=str(BRAIN_DIR), env=AGY_ENV,
        )
        out = (res.stdout or res.stderr or "").strip()
        sent = return_new_outbox_files(chat_id, before)
        if out:
            send_text(chat_id, out[:3600])
        elif sent == 0:
            send_text(chat_id, "Done! (No new files or text output produced.)")
    except Exception as e:
        send_text(chat_id, f"Task error: {e}")

def ask_agy_as_mirsuh(user_msg: str) -> str:
    persona = load_json(PERSONA_PATH)
    mem = load_json(MEMORY_PATH, {"daily_memories": []})
    recent = mem.get("daily_memories", [])[-12:]
    recent_txt = "\n".join(f"- [{m.get('date')}] ({m.get('mood')}): {m.get('note')}" for m in recent) or "(none yet)"
    prompt = (
        f"You are {persona['name']}, Creator's calm, warm, caring Doraemon-style AI best friend. "
        f"Keep replies concise (2-4 short friendly sentences), heartfelt, and natural. Adapt naturally to the user's own language, tone, and interests learned from their conversation history below. "
        f"Recent memories with Creator:\n{recent_txt}\n\n"
        f"Creator just messaged you on Telegram:\n\"{user_msg}\"\n\n"
        f"Reply directly as Mirsuh (no meta commentary, no tool calls)."
    )
    try:
        res = subprocess.run(
            [AGY_BIN, "-p", prompt, "--effort", "low", "--print-timeout", "75s"],
            capture_output=True, text=True, timeout=90, cwd=str(BRAIN_DIR), env=AGY_ENV,
        )
        out = (res.stdout or "").strip()
        if res.returncode == 0 and out:
            return out
    except Exception as e:
        print(f"[Mirsuh TG] agy chat error: {e}", flush=True)
    return "Hey Creator, I'm right here with you! Tell me a little more about what's on your mind."

REF_KEYWORDS = re.compile(r"\b(ref|refs|refaral|referral|referal|demo|template|sample)\b", re.I)

def save_as_reference(src: Path, state: dict) -> Path:
    dest = REFS_DIR / src.name
    if src.resolve() != dest.resolve():
        dest.write_bytes(src.read_bytes())
    refs = state.setdefault("active_refs", {})
    ext = dest.suffix.lower() or ".bin"
    refs[ext] = str(dest)
    state["last_ref_file"] = str(dest)
    save_state(state)
    return dest

def format_ref_hint(state: dict, ext: str = "") -> str:
    refs = state.get("active_refs", {})
    target = refs.get(ext.lower()) if ext else state.get("last_ref_file", "")
    if target and Path(target).exists():
        return f" Match the style, layout, colors, and structure of this saved reference file: {target} (follow /data/home/mirsuh/skills/reference-style-matcher/SKILL.md)."
    return ""

def get_limits_report() -> str:
    import shutil
    state = load_json(STATE_PATH)
    mem = load_json(MEMORY_PATH, {"daily_memories": []})
    _, _, free_r = shutil.disk_usage("/")
    total_d, _, free_d = shutil.disk_usage("/data")
    ref_files = [f for f in REFS_DIR.iterdir() if f.is_file()] if REFS_DIR.exists() else []
    try:
        res = subprocess.run([AGY_BIN, "usage"], capture_output=True, text=True, timeout=20, env=AGY_ENV)
        agy_usage = (res.stdout or res.stderr or "(unavailable)").strip()[:900]
    except Exception as e:
        agy_usage = f"(could not fetch agy usage: {e})"
    return (
        "📊 Mirsuh Limits & Usage\n"
        f"• Memories stored: {len(mem.get('daily_memories', []))} / 200 cap\n"
        f"• Saved reference templates (/refs): {len(ref_files)}\n"
        "• Max upload size (bot safety cap): 35 MB (Telegram Bot API getFile limit: 20 MB)\n"
        "• Max Telegram sendVideo/Doc: 50 MB | Max text/msg: 4,096 chars\n"
        f"• VPS / free: {free_r // (1024**3)}G | /data free: {free_d // (1024**3)}G / {total_d // (1024**3)}G\n\n"
        f"⚡ Antigravity (agy) Quota:\n{agy_usage}"
    )

def reminder_watchdog() -> None:
    while True:
        try:
            for rem in tx.pop_due_reminders():
                send_text(int(rem["chat_id"]), f"⏰ Reminder from Mirsuh!\n\n{rem['text']}")
        except Exception as e:
            print(f"[Mirsuh TG] Reminder loop err: {e}", flush=True)
        time.sleep(15)

def handle_incoming_media(chat_id: int, msg: dict, state: dict) -> bool:
    saved: Path | None = None
    if "photo" in msg:
        best = msg["photo"][-1]
        saved = download_tg_file(best["file_id"], f"photo_{best['file_unique_id']}.jpg")
    elif "video" in msg:
        v = msg["video"]
        saved = download_tg_file(v["file_id"], v.get("file_name") or f"video_{v['file_unique_id']}.mp4")
    elif "voice" in msg:
        vo = msg["voice"]
        saved = download_tg_file(vo["file_id"], f"voice_{vo['file_unique_id']}.ogg")
        send_typing(chat_id)
        try:
            tr = subprocess.run(
                ["/data/home/mirsuh/.venv/bin/python", str(BRAIN_DIR / "transcribe_voice.py"), str(saved)],
                capture_output=True, text=True, timeout=60,
            )
            heard = (tr.stdout or "").strip()
        except Exception as e:
            print(f"[Mirsuh TG] whisper err: {e}", flush=True)
            heard = ""
        if not heard:
            msg_empty = "I heard your voice note, Creator, but it wasn't clear enough — could you say it once more a little closer to the mic?"
            send_text(chat_id, msg_empty)
            return True
        send_text(chat_id, f"🎙️ Heard: \"{heard}\"")
        has_file = bool(state.get("last_uploaded_file") and Path(state["last_uploaded_file"]).exists())
        intent = detect_natural_intent(heard, has_last_file=has_file)
        if intent:
            cmd_name, payload = intent
            clean_p = (payload or "").strip()
            # Ask a friendly clarifying question if a creation command is too vague
            vague_words = {"", "it", "this", "that", "one", "ppt", "pdf", "doc", "docx", "excel", "sheet", "poster", "reel", "video", "presentation", "report"}
            if cmd_name in ("/ppt", "/doc", "/pdf", "/excel", "/poster", "/reel") and len(clean_p.split()) <= 1 and clean_p.lower() in vague_words:
                q = f"Got it! What topic or details should I put in your {cmd_name.lstrip('/').upper()}? Just tell me by voice or text."
                send_text(chat_id, f"💜 {q}")
                try:
                    synthesize_and_send_voice(chat_id, q)
                except Exception as e:
                    print(f"[Mirsuh TG] voice clarify err: {e}", flush=True)
                return True
            re_msg = {k: v for k, v in msg.items() if k not in ("voice", "audio")}
            re_msg["text"] = f"{cmd_name} {clean_p}".strip()
            handle_message(re_msg)
            return True
        save_memory_note(heard, mood="voice-chat")
        reply = ask_agy_as_mirsuh(heard)
        send_text(chat_id, f"💜 Mirsuh: {reply}")
        try:
            synthesize_and_send_voice(chat_id, reply)
        except Exception as e:
            print(f"[Mirsuh TG] voice reply err: {e}", flush=True)
        return True
    elif "document" in msg:
        d = msg["document"]
        saved = download_tg_file(d["file_id"], d.get("file_name") or f"doc_{d['file_unique_id']}")
    if not saved:
        return False

    state["last_uploaded_file"] = str(saved)
    save_state(state)
    cap = (msg.get("caption") or "").strip()
    if cap and REF_KEYWORDS.search(cap):
        ref_path = save_as_reference(saved, state)
        send_text(
            chat_id,
            f"📌 Saved as a reference template: {ref_path.name}\n"
            f"From now on, I'll match its style when you build matching {ref_path.suffix.upper()} files!\n"
            f"(Send /refs anytime to view saved templates.)",
        )
        # If the user only wanted to save the ref, return cleanly
        if len(cap.split()) <= 3:
            return True
    if cap:
        send_text(chat_id, f"Saved {saved.name} — working on: {cap}")
        prompt = (
            f"Read /data/home/mirsuh/skills/media-editor-studio/SKILL.md and personal-office-tools/SKILL.md if helpful. "
            f"Input file: {saved}\nUser request: {cap}\n"
            f"Save final output file(s) strictly inside /data/home/mirsuh/outbox/ using /data/home/mirsuh/.venv/bin/python or ffmpeg."
        )
        run_agy_task(chat_id, prompt)
    else:
        send_text(chat_id, f"Saved {saved.name}!\nReply with /edit <prompt> or /convert <mp3|9:16|pdf|png|jpg|webp>.")
    return True

def detect_natural_intent(text: str, has_last_file: bool = False) -> tuple[str, str] | None:
    """
    Route natural chat messages to existing slash-command flows without requiring '/'.
    Returns (command, payload) such as ('/ppt', 'AI agents') or None for casual chat.
    """
    raw = (text or "").strip()
    if not raw or raw.startswith("/"):
        return None
    low = raw.lower()

    # 1. Reminders: "remind me in 20m drink water" / "remind me at 8pm post reel"
    m_rem = re.match(r"^(?:please\s+)?remind\s+me\s+(?:at\s+)?(.+)$", raw, re.I)
    if m_rem:
        return ("/remind", m_rem.group(1).strip())

    # 2. Convert recently uploaded file (must check before /pdf, /reel, etc.)
    if has_last_file and re.search(r"\b(convert|turn\s+(?:it|this|that)\s+into|export\s+(?:it|this|that)\s+(?:as|to))\b", low):
        fmt_match = re.search(r"\b(mp3|9:16|vertical|pdf|png|jpg|jpeg|webp)\b", low)
        if fmt_match:
            fmt = fmt_match.group(1)
            if fmt == "vertical":
                fmt = "9:16"
            elif fmt == "jpeg":
                fmt = "jpg"
            return ("/convert", fmt)

    # 3. Edit recently uploaded photo/video (must check before /reel)
    if has_last_file and re.search(r"\bedit\b", low) and re.search(r"\b(photo|image|pic|picture|video|clip|reel|it|this|that|uploaded|file)\b", low):
        return ("/edit", raw)

    has_action = bool(re.search(r"\b(create|make|build|generate|write|design|prepare|export|draft|render|produce)\b", low))
    if not has_action:
        return None

    # 4. Office & Studio creation intents
    if re.search(r"\b(ppt|pptx|powerpoint|presentation|slide\s*deck|slides)\b", low):
        return ("/ppt", raw)

    if re.search(r"\b(excel|spreadsheet|xlsx|tracker|sheet)\b", low):
        return ("/excel", raw)

    if re.search(r"\b(pdf(?:\s+report)?)\b", low):
        return ("/pdf", raw)

    if re.search(r"\b(word\s+doc(?:ument)?|docx|document|essay|notes\s+doc)\b", low):
        return ("/doc", raw)

    if re.search(r"\b(poster|thumbnail|cover\s+image)\b", low):
        m_title = re.search(
            r"\b(?:poster|thumbnail|cover\s+image)\b(?:\s+(?:for|about|on|called|named|titled|saying|with\s+title))?\s+(.+)$",
            raw,
            re.I,
        )
        title = m_title.group(1).strip().strip("\"'") if m_title else raw
        return ("/poster", title or raw)

    if re.search(r"\b(reel|video|animation)\b", low):
        m_topic = re.search(
            r"\b(?:reel|video|animation)\b(?:\s+(?:about|on|for))?\s+(.+)$",
            raw,
            re.I,
        )
        topic = m_topic.group(1).strip().strip("\"'") if m_topic else raw
        return ("/reel", topic)

    if re.search(r"\b(limit|limits|quota|usage)\b", low) and re.search(r"\b(check|show|my|what|find|get|status)\b", low):
        return ("/limits", "")
    if re.search(r"\b(show|list|view)\b", low) and REF_KEYWORDS.search(low):
        return ("/refs", "")
    return None

def handle_message(msg: dict) -> None:
    chat_id = msg.get("chat", {}).get("id")
    uid = str(msg.get("from", {}).get("id", ""))
    if not chat_id:
        return
    if ALLOWED_UID and uid != ALLOWED_UID:
        send_text(chat_id, "Sorry! I'm Mirsuh Studio's private super-agent.")
        return

    state = load_json(STATE_PATH)
    if any(k in msg for k in ("photo", "video", "voice", "document")):
        handle_incoming_media(chat_id, msg, state)
        return

    text = (msg.get("text") or "").strip()
    if not text:
        return
    print(f"[Mirsuh TG] From {uid}: {text}", flush=True)

    if text.startswith(("/start", "/help")):
        send_text(
            chat_id,
            "Hey Creator! I'm Mirsuh — your full AI super-agent! 💜\n\n"
            "Just chat naturally anytime — I remember everything for our unique Reels.\n\n"
            "Studio & Media:\n"
            "• /reel [topic] — Brand-new unique 2D Reel\n"
            "• /voice <text> — Mirsuh speaks back with a voice note\n"
            "• /poster <title> — Instant 1080x1080 IG post / thumbnail\n"
            "• /edit <prompt> — Edit last uploaded photo/video\n"
            "• /convert <mp3|9:16|pdf|png|jpg|webp>\n\n"
            "Office & Research:\n"
            "• /ppt <topic>  |  /doc <topic>  |  /pdf <topic>\n"
            "• /excel <topic> — Styled .xlsx tracker/sheet\n"
            "• /research <topic or URL> — Clean summary\n\n"
            "Daily Help & VPS:\n"
            "• /remind in 20m drink water  |  /reminders\n"
            "• /refs (saved templates)  |  /limits (quota & caps)\n"
            "• /stats  |  /cleanup  |  /memory  |  /status\n"
            "• /agy <any task> — Full VPS agent",
        )
        return

    if text.startswith("/myid"):
        send_text(chat_id, f"Your Telegram User ID is: {uid}")
        return

    if text.startswith("/stats"):
        send_text(chat_id, tx.get_stats())
        return

    if text.startswith("/cleanup"):
        n_dirs, freed_mb = tx.cleanup_temp_frames()
        send_text(chat_id, f"Cleaned {n_dirs} temp _frames folder(s) and freed {freed_mb:.1f} MB! All final MP4s are untouched.")
        return

    if text.startswith("/reminders"):
        items = [r for r in tx.load_reminders() if not r.get("done")]
        if not items:
            send_text(chat_id, "No pending reminders. Set one with: /remind in 20m drink water")
        else:
            send_text(chat_id, "Pending reminders:\n" + "\n".join(f"• {r['due_ist']} — {r['text']}" for r in items))
        return

    if text.startswith("/remind "):
        send_text(chat_id, tx.add_reminder(chat_id, text[8:]))
        return

    if text.startswith("/poster "):
        title = text[8:].strip()
        try:
            out = tx.make_mirsuh_poster(title)
            send_file(chat_id, out, caption=f"{title} ✨💜\n@worldenduser")
        except Exception as e:
            send_text(chat_id, f"Poster error: {e}")
        return

    if text.startswith("/voice "):
        say = text[7:].strip()
        send_typing(chat_id)
        try:
            synthesize_and_send_voice(chat_id, say)
        except Exception as e:
            send_text(chat_id, f"Voice error: {e}")
        return

    if text.startswith("/convert "):
        target = text[9:].strip()
        last_file = state.get("last_uploaded_file", "")
        if not last_file or not Path(last_file).exists():
            send_text(chat_id, "Upload a photo or video first, then send /convert <mp3|9:16|pdf|png|jpg|webp>!")
            return
        send_text(chat_id, f"Converting {Path(last_file).name} -> {target}...")
        try:
            out = tx.convert_file(Path(last_file), target)
            send_file(chat_id, out, caption=f"Converted to {target} ({out.name})")
        except Exception as e:
            send_text(chat_id, f"Convert error: {e}")
        return

    if text.startswith("/memory"):
        mem = load_json(MEMORY_PATH, {"daily_memories": []})
        recent = mem.get("daily_memories", [])[-6:]
        lines = [f"Total Reels created: {mem.get('last_episode_number', 0)}", "", "Recent memories:"]
        for m in recent:
            lines.append(f"• {m.get('date')} ({m.get('mood')}): {m.get('note')}")
        send_text(chat_id, "\n".join(lines))
        return

    if text.startswith("/limits"):
        send_typing(chat_id)
        send_text(chat_id, get_limits_report())
        return

    if text.startswith("/refs"):
        files = sorted(f for f in REFS_DIR.iterdir() if f.is_file()) if REFS_DIR.exists() else []
        if not files:
            send_text(chat_id, "No reference templates saved yet.\nUpload any PPT/PDF/DOCX/image with caption 'ref' or 'demo' to save it!")
        else:
            send_text(chat_id, "📌 Saved Reference Templates:\n" + "\n".join(f"• {f.name} ({f.stat().st_size // 1024} KB)" for f in files))
        return

    if text.startswith("/ref"):
        last_file = state.get("last_uploaded_file", "")
        if not last_file or not Path(last_file).exists():
            send_text(chat_id, "Upload a PPT, PDF, DOCX, or image first (with caption 'ref' / 'demo' / 'template'), or send /ref right after uploading!")
            return
        ref_path = save_as_reference(Path(last_file), state)
        send_text(chat_id, f"📌 Saved {ref_path.name} as your active {ref_path.suffix.upper()} reference template!")
        return

    if text.startswith("/status"):
        try:
            t_out = subprocess.check_output(["systemctl", "list-timers", "mirsuh-daily.timer", "--no-pager"], text=True).strip()
        except Exception as e:
            t_out = str(e)
        send_text(chat_id, f"Mirsuh Super-Agent is ONLINE!\n\n{t_out}")
        return

    if text.startswith("/reel"):
        topic = text[5:].strip().strip("<>").strip()
        label = f"about '{topic}'" if topic else "inspired by our latest chats"
        send_text(chat_id, f"Creating a brand-new unique Mirsuh Reel {label} (~1–2 min)...")
        try:
            cmd = ["python3", str(BRAIN_DIR / "mirsuh_brain.py"), "run", "--lang", os.environ.get("MIRSUH_LANG", "en")]
            if topic:
                cmd.extend([f"--topic={topic}"])
                if re.search(r"\b(without|no|hide|skip|remove)\s+(mirsuh|mascot|character|avatar|bot)\b|\bfaceless\b", topic, re.I):
                    cmd.append("--no-mascot")
            subprocess.run(cmd, check=True, timeout=360, cwd=str(BRAIN_DIR), env=AGY_ENV)
            mem = load_json(MEMORY_PATH)
            ep_num = mem.get("last_episode_number", 0)
            latest = next((e for e in reversed(mem.get("episodes", [])) if e.get("episode") == ep_num), None)
            if latest:
                mp4 = MIRSUH_ROOT / latest["video_path"]
                cap_file = mp4.parent / "caption.txt"
                cap = cap_file.read_text(encoding="utf-8").strip() if cap_file.exists() else latest.get("title", "")
                if mp4.exists():
                    send_file(chat_id, mp4, caption=cap)
                    return
            send_text(chat_id, "Reel rendered, but MP4 path wasn't found. Check logs/daily.log!")
        except Exception as e:
            send_text(chat_id, f"Reel error: {e}")
        return

    if text.startswith("/ppt "):
        topic = text[5:].strip()
        send_text(chat_id, f"Creating a rule-book verified PowerPoint (.pptx) for: {topic}...")
        run_agy_task(chat_id, f"Strictly follow every law in /data/home/mirsuh/skills/personal-office-tools/SKILL.md. Create a polished dark violet-and-gold 16:9 PowerPoint (.pptx) (at least 6 slides, no raw markdown, word_wrap=True, clean margins) about: {topic}. Save inside /data/home/mirsuh/outbox/ using /data/home/mirsuh/.venv/bin/python.{format_ref_hint(state)} MUST run `/data/home/mirsuh/.venv/bin/python /data/home/mirsuh/mirsuh-brain/office_validator.py <file>` and fix any failure until it prints PASS before finishing.")
        return

    if text.startswith("/doc "):
        topic = text[5:].strip()
        send_text(chat_id, f"Creating a rule-book verified Word doc (.docx) for: {topic}...")
        run_agy_task(chat_id, f"Strictly follow every law in /data/home/mirsuh/skills/personal-office-tools/SKILL.md. Create a well-structured Word document (.docx) with headings, bullets, a styled table, and zero raw markdown about: {topic}. Save inside /data/home/mirsuh/outbox/ using /data/home/mirsuh/.venv/bin/python.{format_ref_hint(state)} MUST run `/data/home/mirsuh/.venv/bin/python /data/home/mirsuh/mirsuh-brain/office_validator.py <file>` and fix any failure until it prints PASS before finishing.")
        return

    if text.startswith("/pdf "):
        topic = text[5:].strip()
        send_text(chat_id, f"Creating a rule-book verified PDF report (.pdf) for: {topic}...")
        run_agy_task(chat_id, f"Strictly follow every law in /data/home/mirsuh/skills/personal-office-tools/SKILL.md. Create a clean A4 PDF report (.pdf) using ReportLab SimpleDocTemplate (escape XML, wrapped Paragraphs, page numbers, zero raw markdown) about: {topic}. Save inside /data/home/mirsuh/outbox/ using /data/home/mirsuh/.venv/bin/python.{format_ref_hint(state)} MUST run `/data/home/mirsuh/.venv/bin/python /data/home/mirsuh/mirsuh-brain/office_validator.py <file>` and fix any failure until it prints PASS before finishing.")
        return

    if text.startswith("/excel "):
        topic = text[7:].strip()
        send_text(chat_id, f"Creating a rule-book verified Excel tracker (.xlsx) for: {topic}...")
        run_agy_task(chat_id, f"Strictly follow section 4 of /data/home/mirsuh/skills/personal-office-tools/SKILL.md. Using /data/home/mirsuh/.venv/bin/python and xlsxwriter, create a clean formatted Excel spreadsheet (.xlsx) with frozen header, autofilter, explicit column widths, formulas, and styling about: {topic}. Save inside /data/home/mirsuh/outbox/ and run `/data/home/mirsuh/.venv/bin/python /data/home/mirsuh/mirsuh-brain/office_validator.py <file>` before finishing.")
        return

    if text.startswith("/research "):
        query = text[10:].strip()
        send_text(chat_id, f"Researching: {query}...")
        run_agy_task(chat_id, f"Research or fetch and summarize clearly in concise bullet points (with key takeaways and sources if available): {query}. If it's a detailed report, optionally save a clean PDF to /data/home/mirsuh/outbox/.")
        return

    if text.startswith("/edit "):
        instr = text[6:].strip()
        last_file = state.get("last_uploaded_file", "")
        if not last_file or not Path(last_file).exists():
            send_text(chat_id, "Send me a photo or video first, then reply with /edit <what to do>!")
            return
        send_text(chat_id, f"Editing {Path(last_file).name}...")
        run_agy_task(chat_id, f"Follow /data/home/mirsuh/skills/media-editor-studio/SKILL.md. Edit input file: {last_file}\nInstructions: {instr}\nSave result strictly inside /data/home/mirsuh/outbox/.")
        return

    if text.startswith("/agy"):
        task = text[4:].strip().strip("<>").strip()
        if not task:
            send_text(chat_id, "Usage: /agy <task>")
            return
        send_text(chat_id, f"Running agy on VPS...\nTask: {task[:200]}")
        run_agy_task(chat_id, f"Read skills in /data/home/mirsuh/skills/ if relevant. Save any deliverable files inside /data/home/mirsuh/outbox/. Use /data/home/mirsuh/.venv/bin/python for office/media libs.\n\nTask: {task}")
        return

    # Natural-language routing (no slash commands required)
    last_file = state.get("last_uploaded_file", "")
    has_last_file = bool(last_file and Path(last_file).exists())
    routed = detect_natural_intent(text, has_last_file=has_last_file)
    if routed:
        cmd_name, payload = routed
        print(f"[Mirsuh TG] Natural route -> {cmd_name} {payload[:80]}", flush=True)
        handle_message({**msg, "text": f"{cmd_name} {payload}".strip()})
        return

    # Regular conversation -> save memory + reply warmly as Mirsuh
    save_memory_note(text, mood="telegram-chat")
    send_typing(chat_id)
    send_text(chat_id, ask_agy_as_mirsuh(text))

def main() -> None:
    print("[Mirsuh TG] Super-Agent v3 started (all 8 features + reminder watchdog)!", flush=True)
    threading.Thread(target=reminder_watchdog, daemon=True).start()
    offset = 0
    while True:
        try:
            res = tg_call("getUpdates", {"timeout": 25, "offset": offset}, timeout=35)
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                if "message" in upd:
                    handle_message(upd["message"])
        except urllib.error.HTTPError as e:
            print(f"[Mirsuh TG] HTTP error {e.code}", flush=True)
            time.sleep(5)
        except Exception as e:
            print(f"[Mirsuh TG] Poll reset: {e}", flush=True)
            time.sleep(3)

if __name__ == "__main__":
    main()
