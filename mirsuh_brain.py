#!/usr/bin/env python3
"""
Mirsuh Brain v2 (Cinema Edition) — Autonomous Daily 2D Reel Generator & Optional IG Publisher.

Upgrades in v2:
- Full expressive body language synced to voiceover (walk-in intro, wave, nod, shy blush, joyful jump, sway, tilt, breathing squash-and-stretch)
- Anti-jitter 30fps RMS lip-sync mouth hold (talk_closed/ee/oo/aa)
- Rich major-7th ambient lo-fi BGM + twinkling music-box chimes with automatic ducking under speech
- Mood-shifted lighting tint, Ken Burns room zoom, floating hearts/stars, and golden voice-reactive halo

Usage:
  python3 mirsuh_brain.py log --mood "calm" --note "Built my VPS automation"
  python3 mirsuh_brain.py run --lang en [--publish]
"""
import argparse
import datetime
import json
import math
import os
import random
import re
import struct
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BRAIN_DIR = Path(__file__).resolve().parent
ROOT_DIR = BRAIN_DIR.parent
PERSONA_PATH = BRAIN_DIR / "persona.json"
MEMORY_PATH = BRAIN_DIR / "memory.json"
OUTPUTS_DIR = BRAIN_DIR / "outputs"
FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"

# Wholesome episode pool (action moods: walk_in | nod | comfort | wave | jump | happy)
EPISODE_TEMPLATES_EN = [
    {
        "title": "11:58 PM Overthinking vs. Mirsuh",
        "mood_label": "11:58 PM",
        "lines": [
            ("Hey Creator... your brain is running ten tabs again, isn't it?", "walk_in"),
            ("Close nine of them. Keep just one small step for tomorrow.", "comfort"),
            ("You don't have to solve the whole year tonight. I'm right here.", "wave"),
            ("Take a breath, Creator. Tomorrow we turn thinking into visual reality!", "jump"),
        ],
    },
    {
        "title": "Tiny Steps Win Big in 2027",
        "mood_label": "TINY STEPS",
        "lines": [
            ("Wait... comparing your chapter one to someone else's chapter twenty?", "walk_in"),
            ("Relax! Even the coolest AI starts with one single line of code.", "comfort"),
            ("Build a little. Learn a little. Rest when you need to.", "wave"),
            ("Your journey in 2027 is going to be pure magic — I promise!", "jump"),
        ],
    },
    {
        "title": "Your Pocket Doraemon Reminder",
        "mood_label": "LOVE & COMFORT",
        "lines": [
            ("Quick check-in from your pocket Doraemon!", "walk_in"),
            ("Did you drink water and take one deep breath today?", "comfort"),
            ("Big dreams love calm minds — not stressed ones.", "wave"),
            ("Smile once for me. Okay... let's go build something awesome!", "jump"),
        ],
    },
]

MOOD_PALETTES = {
    "walk_in": {"tint": (26, 26, 72), "alpha": 135, "glow": (129, 140, 248), "badge": (99, 102, 241, 235), "particles": "stars"},
    "nod":     {"tint": (28, 22, 68), "alpha": 125, "glow": (139, 92, 246),  "badge": (109, 40, 217, 235), "particles": "stars"},
    "comfort": {"tint": (58, 34, 76), "alpha": 92,  "glow": (253, 186, 116), "badge": (168, 85, 247, 235), "particles": "hearts"},
    "wave":    {"tint": (56, 28, 68), "alpha": 78,  "glow": (244, 114, 182), "badge": (236, 72, 153, 235), "particles": "both"},
    "jump":    {"tint": (42, 22, 62), "alpha": 82,  "glow": (251, 191, 36),  "badge": (245, 158, 11, 235), "particles": "both"},
    "happy":   {"tint": (36, 20, 64), "alpha": 96,  "glow": (252, 211, 77),  "badge": (139, 92, 246, 235), "particles": "hearts"},
}

def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

def lerp(a, b, t):
    return a + (b - a) * t

def ease_out_cubic(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3

def ease_in_out(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)

def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def save_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)

def log_memory(mood: str, note: str, next_idea: str = "") -> None:
    mem = load_json(MEMORY_PATH)
    entry = {"date": datetime.date.today().isoformat(), "mood": mood, "note": note[:500]}
    if next_idea:
        entry["next_reel_idea"] = next_idea[:500]
    mem.setdefault("daily_memories", []).append(entry)
    mem["daily_memories"] = mem["daily_memories"][-200:]
    save_json(MEMORY_PATH, mem)
    print(f"[Mirsuh Brain] Saved memory for {entry['date']}: {mood} — {note}")

def _is_safe_tts_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and (host == "tts.ai" or host.endswith(".tts.ai"))

def tts_ai_synthesize(text: str, out_raw: Path, persona: dict, lang: str = "en") -> None:
    api_key = os.environ.get("TTS_AI_KEY", "").strip()
    if not api_key:
        raise RuntimeError("TTS_AI_KEY environment variable is not set.")
    vcfg = persona["voice"]["english" if lang == "en" else "tamil"]
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": "MirsuhBrain/2.0"}
    payload = {"model": vcfg["model"], "voice": vcfg["voice"], "input": text, "response_format": "wav"}
    req = urllib.request.Request(persona["voice"]["endpoint"], data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            out_raw.write_bytes(r.read())
            return
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        if e.code not in (202, 504):
            raise RuntimeError(f"TTS.ai HTTP {e.code}: {body[:300]}")
        info = json.loads(body)
        res_url = info.get("error", {}).get("result_url") or info.get("result_url")
        if not res_url or not _is_safe_tts_url(res_url):
            raise RuntimeError(f"TTS.ai async missing/unsafe result_url")
        deadline = time.time() + 180
        while time.time() < deadline:
            preq = urllib.request.Request(res_url, headers={"Authorization": f"Bearer {api_key}", "User-Agent": "MirsuhBrain/2.0"})
            with urllib.request.urlopen(preq, timeout=20) as pr:
                ctype, raw = pr.headers.get("Content-Type", ""), pr.read()
            if "audio" in ctype or raw[:4] == b"RIFF":
                out_raw.write_bytes(raw)
                return
            pinfo = json.loads(raw.decode("utf-8", "ignore"))
            aurl = pinfo.get("audio_url") or pinfo.get("url") or pinfo.get("output_url")
            if aurl and aurl != res_url:
                if aurl.startswith("/"):
                    aurl = "https://api.tts.ai" + aurl
                if not _is_safe_tts_url(aurl):
                    raise RuntimeError("TTS.ai returned unsafe audio_url host")
                dreq = urllib.request.Request(aurl, headers={"Authorization": f"Bearer {api_key}", "User-Agent": "MirsuhBrain/2.0"})
                with urllib.request.urlopen(dreq, timeout=60) as dr:
                    out_raw.write_bytes(dr.read())
                return
            time.sleep(4)
        raise TimeoutError("Timed out waiting for TTS.ai audio job.")

def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())

def publish_ig_reel(video_url: str, caption: str) -> str:
    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not ig_user_id or not token:
        raise RuntimeError("IG_USER_ID and IG_ACCESS_TOKEN are required for auto-publish.")
    create_url = f"https://graph.facebook.com/v21.0/{ig_user_id}/media"
    create_data = urllib.parse.urlencode({"media_type": "REELS", "video_url": video_url, "caption": caption, "share_to_feed": "true", "access_token": token}).encode("utf-8")
    with urllib.request.urlopen(urllib.request.Request(create_url, data=create_data, method="POST"), timeout=30) as r:
        creation_id = json.loads(r.read().decode())["id"]
    status_url = f"https://graph.facebook.com/v21.0/{creation_id}?fields=status_code&access_token={urllib.parse.quote(token)}"
    for _ in range(30):
        with urllib.request.urlopen(status_url, timeout=20) as r:
            sc = json.loads(r.read().decode()).get("status_code")
        if sc == "FINISHED":
            break
        if sc == "ERROR":
            raise RuntimeError(f"IG Reel container failed: {creation_id}")
        time.sleep(5)
    pub_url = f"https://graph.facebook.com/v21.0/{ig_user_id}/media_publish"
    pub_data = urllib.parse.urlencode({"creation_id": creation_id, "access_token": token}).encode("utf-8")
    with urllib.request.urlopen(urllib.request.Request(pub_url, data=pub_data, method="POST"), timeout=30) as r:
        return json.loads(r.read().decode())["id"]

def generate_rich_bgm(path: Path, scenes: list, total_dur: float, sr: int = 44100) -> None:
    """Warm major-7th ambient pad + gentle music-box chimes with automatic ducking under speech."""
    chords_pool = [
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
        [164.81, 196.00, 246.94, 293.66],  # Em7
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
    ]
    chime_notes = [523.25, 659.25, 783.99, 659.25, 880.00, 783.99, 1046.50, 783.99]
    melody = []
    t_chime = 0.45
    ni = 0
    while t_chime < total_dur - 1.2:
        melody.append((t_chime, chime_notes[ni % len(chime_notes)]))
        t_chime += 1.35
        ni += 1

    n_samp = int(total_dur * sr)
    two_pi = 2.0 * math.pi
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for i in range(n_samp):
            t = i / float(sr)
            val = 0.0
            # Warm chord progression crossfaded across scenes
            for idx, sc in enumerate(scenes):
                s, e = sc["s_start"], sc["s_end"]
                if s - 0.6 <= t <= e + 0.6:
                    env_c = clamp((t - (s - 0.6)) / 0.9) * clamp(((e + 0.6) - t) / 0.9)
                    freqs = chords_pool[idx % len(chords_pool)]
                    cs = sum(math.sin(two_pi * f * t + k * 0.4) * (0.65 if k == 0 else 0.42) for k, f in enumerate(freqs))
                    val += env_c * cs * 0.14
            # Soft music-box twinkle bells
            for mt, mf in melody:
                dt = t - mt
                if 0.0 <= dt < 1.9:
                    env_b = math.exp(-dt * 2.7) * clamp(dt / 0.015)
                    val += env_b * (math.sin(two_pi * mf * dt) + 0.25 * math.sin(two_pi * mf * 2.0 * dt) * math.exp(-dt * 4.5)) * 0.14
            # Smooth automatic ducking while Mirsuh is speaking
            speaking = any(sc["v_start"] - 0.15 <= t <= sc["v_end"] + 0.18 for sc in scenes)
            duck = 0.34 if speaking else 0.62
            master = clamp(t / 0.7) * clamp((total_dur - t) / 1.4)
            sample = max(-0.95, min(0.95, val * duck * master))
            buf.extend(struct.pack("<h", int(sample * 32767)))
        wf.writeframes(buf)

def draw_heart(draw, cx, cy, size, fill):
    pts = []
    for k in range(28):
        ang = (k / 28.0) * 2.0 * math.pi
        hx = 16 * (math.sin(ang) ** 3)
        hy = -(13 * math.cos(ang) - 5 * math.cos(2 * ang) - 2 * math.cos(3 * ang) - math.cos(4 * ang))
        pts.append((cx + hx * size / 16.0, cy + hy * size / 16.0))
    draw.polygon(pts, fill=fill)

def draw_star(draw, cx, cy, r_out, r_in, fill, rot=0.0):
    pts = []
    for i in range(8):
        ang = rot + i * (math.pi / 4.0)
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=fill)

def wrap_lines(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def render_episode(ep_num: int, template: dict, lang: str, persona: dict, no_mascot: bool = False) -> tuple[Path, str]:
    ep_dir = OUTPUTS_DIR / f"ep_{ep_num:03d}_{datetime.date.today().isoformat()}"
    vo_dir = ep_dir / "_vo"
    frames_dir = ep_dir / "_frames"
    vo_dir.mkdir(parents=True, exist_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate voice clips via TTS.ai (with calm lead-in & reaction tails)
    cursor = 0.0
    scenes = []
    for idx, (text, action) in enumerate(template["lines"]):
        raw_p = vo_dir / f"line_{idx}_raw.wav"
        clean_p = vo_dir / f"line_{idx}.wav"
        if not clean_p.exists():
            print(f"[TTS.ai] Generating line {idx + 1}/{len(template['lines'])}...")
            tts_ai_synthesize(text, raw_p, persona, lang=lang)
            af = (
                "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06,"
                "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.14,"
                "areverse,loudnorm=I=-14:TP=-1.2:LRA=9"
            )
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_p), "-af", af, "-ar", "44100", "-ac", "1", str(clean_p)], check=True)
        dur = wav_duration(clean_p)
        lead_in = 0.90 if action == "walk_in" else 0.58
        tail_out = 1.45 if idx == len(template["lines"]) - 1 else 0.95
        s_start = cursor
        v_start = cursor + lead_in
        v_end = v_start + dur
        s_end = v_end + tail_out
        scenes.append({"index": idx, "text": text, "action": action, "s_start": s_start, "v_start": v_start, "v_end": v_end, "s_end": s_end, "wav": clean_p})
        cursor = s_end
    total_dur = round(cursor + 0.35, 2)

    # 2. Build VO timeline & rich ducked BGM
    vo_only = vo_dir / "vo_only.wav"
    inputs, fparts, labels = [], [], []
    for i, sc in enumerate(scenes):
        inputs += ["-i", str(sc["wav"])]
        d_ms = int(sc["v_start"] * 1000)
        fparts.append(f"[{i}:a]adelay={d_ms}|{d_ms},apad=whole_dur={total_dur}[v{i}]")
        labels.append(f"[v{i}]")
    fc = ";".join(fparts) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0,alimiter=limit=0.95[out]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc, "-map", "[out]", "-t", str(total_dur), "-ar", "44100", "-ac", "1", str(vo_only)], check=True)

    bg_wav = vo_dir / "bg_v2.wav"
    print(f"[BGM] Composing warm major-7th lo-fi bed + music-box chimes ({total_dur:.2f}s)...")
    generate_rich_bgm(bg_wav, scenes, total_dur)

    final_wav = ep_dir / "audio.wav"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(bg_wav), "-i", str(vo_only),
        "-filter_complex", "[0:a]volume=0.85[b];[1:a]volume=1.28[v];[b][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[o]",
        "-map", "[o]", "-t", str(total_dur), "-ar", "44100", "-ac", "1", str(final_wav),
    ], check=True)

    # 3. Extract 30fps RMS envelope
    W, H, FPS = 1080, 1920, 30
    with wave.open(str(vo_only), "rb") as wf:
        sr = wf.getframerate()
        samples = struct.unpack(f"<{wf.getnframes()}h", wf.readframes(wf.getnframes()))
    hop = int(sr / FPS)
    total_frames = int(FPS * total_dur)
    env = []
    for f in range(total_frames):
        seg = samples[f * hop : (f + 1) * hop]
        env.append(math.sqrt(sum((s / 32768.0) ** 2 for s in seg) / len(seg)) if seg else 0.0)
    nz = sorted([v for v in env if v > 0.01])
    ref = max(nz[int(len(nz) * 0.90)] if nz else 1.0, 0.05)
    env = [min(1.0, v / ref) for v in env]

    # 4. Load room background + ALL 17 Mirsuh sprites
    bg_path = ROOT_DIR / persona["visual_style"]["background_asset"]
    sp_dir = ROOT_DIR / persona["visual_style"]["sprites_dir"]
    bg_raw = Image.open(bg_path).convert("RGB")
    bg_sc = H / float(bg_raw.height)
    bg_r = bg_raw.resize((int(bg_raw.width * bg_sc), H), Image.Resampling.LANCZOS)
    bg_base = bg_r.crop(((bg_r.width - W) // 2, 0, (bg_r.width + W) // 2, H)).convert("RGBA")

    def load_sp(name):
        im = Image.open(sp_dir / name).convert("RGBA")
        im = im.crop(im.getbbox()) if im.getbbox() else im
        sc = 810.0 / im.height
        return im.resize((int(im.width * sc), 810), Image.Resampling.LANCZOS)

    all_sp = [
        "idle_open.png", "idle_blink.png", "nod_down.png", "shy_blush.png", "surprised.png",
        "talk_closed.png", "talk_ee.png", "talk_oo.png", "talk_aa.png",
        "walk_1.png", "walk_2.png", "walk_3.png", "walk_4.png",
        "wave_1.png", "wave_2.png", "happy_jump.png", "happy_eyes.png",
    ]
    sprites = {k: load_sp(k) for k in all_sp}

    f_badge = ImageFont.truetype(FONT_BOLD, 30)
    f_sub = ImageFont.truetype(FONT_BOLD, 38)
    f_foot = ImageFont.truetype(FONT_BOLD, 28)

    rng = random.Random(ep_num * 97 + 2027)
    stars = [{"x": rng.uniform(60, W - 60), "y": rng.uniform(120, H - 160), "r": rng.uniform(6, 16), "sp": rng.uniform(16, 40), "ph": rng.uniform(0, 6.28)} for _ in range(28)]
    hearts = [{"x": rng.uniform(140, W - 140), "y": rng.uniform(500, 1450), "s": rng.uniform(12, 22), "sp": rng.uniform(26, 48), "ph": rng.uniform(0, 6.28)} for _ in range(14)]

    prev_mouth, hold, smooth = "talk_closed.png", 4, 0.0
    print(f"[Render] Rendering {total_frames} frames for EP #{ep_num:03d} ({total_dur:.2f}s @ {FPS}fps)...")
    for fi in range(total_frames):
        t = fi / float(FPS)
        sc = next((s for s in scenes if s["s_start"] <= t < s["s_end"]), scenes[-1])
        pal = MOOD_PALETTES.get(sc["action"], MOOD_PALETTES["happy"])
        in_vo = sc["v_start"] <= t <= sc["v_end"]
        after_vo = t > sc["v_end"]
        amp = env[fi] if in_vo else 0.0
        smooth = smooth * 0.72 + amp * 0.28

        # Anti-jitter mouth hold (anime lip-sync on 4s)
        desired = "talk_closed.png" if amp < 0.08 else ("talk_ee.png" if amp < 0.28 else ("talk_oo.png" if amp < 0.56 else "talk_aa.png"))
        if desired == prev_mouth:
            hold += 1
        elif hold >= 4 or desired == "talk_closed.png":
            prev_mouth, hold = desired, 1
        else:
            hold += 1

        # Subtle Ken Burns room zoom & pan
        zoom = 1.0 + 0.055 * math.sin(t * 0.13)
        zw, zh = int(W * zoom), int(H * zoom)
        bg = bg_base.resize((zw, zh), Image.Resampling.BILINEAR)
        ox = max(0, min(zw - W, (zw - W) // 2 + int(math.sin(t * 0.19) * 14)))
        oy = max(0, min(zh - H, (zh - H) // 2))
        canvas = bg.crop((ox, oy, ox + W, oy + H)).convert("RGBA")
        canvas = Image.alpha_composite(canvas, Image.new("RGBA", (W, H), (*pal["tint"], pal["alpha"])))

        # Readability vignette + voice-reactive golden halo ring
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for y in range(0, 380):
            od.line([(0, y), (W, y)], fill=(12, 8, 28, int(145 * (1.0 - y / 380.0))))
        for y in range(H - 520, H):
            od.line([(0, y), (W, y)], fill=(12, 8, 28, int(195 * ((y - (H - 520)) / 520.0))))

        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gr, gg, gb = pal["glow"]
        pulse = 1.0 + 0.05 * math.sin(t * 2.0) + 0.14 * smooth
        for rs in range(4, 0, -1):
            rad = int(155 * rs * pulse)
            gd.ellipse((W // 2 - rad, 1040 - rad, W // 2 + rad, 1040 + rad), fill=(gr, gg, gb, min(255, int((95 + 40 * smooth) * 0.28 / rs))))
        if in_vo and smooth > 0.09:
            rr = int(225 + smooth * 115)
            gd.ellipse((W // 2 - rr, 1040 - rr, W // 2 + rr, 1040 + rr), outline=(253, 224, 71, int(98 * smooth)), width=4)
        overlay = Image.alpha_composite(overlay, glow)
        od = ImageDraw.Draw(overlay)

        # Floating stars & hearts matched to scene mood
        if pal["particles"] in ("stars", "both"):
            for sp_p in stars:
                sy = (sp_p["y"] - t * sp_p["sp"]) % (H - 220) + 110
                sx = sp_p["x"] + math.cos(t * 0.9 + sp_p["ph"]) * 14
                tw = 0.55 + 0.45 * math.sin(t * 2.8 + sp_p["ph"] * 2.0)
                draw_star(od, sx, sy, sp_p["r"] * tw, sp_p["r"] * tw * 0.34, (254, 243, 199, int(205 * tw)), rot=t * 0.4 + sp_p["ph"])
        if pal["particles"] in ("hearts", "both"):
            for hp in hearts:
                hy = hp["y"] - ((t * hp["sp"] + hp["ph"] * 120) % 900)
                hx = hp["x"] + math.sin(t * 1.2 + hp["ph"]) * 20
                ah = int(165 * clamp(1.0 - abs(hy - 950) / 500.0))
                if ah > 12:
                    draw_heart(od, hx, hy, hp["s"], (244, 114, 182, ah) if sc["action"] == "comfort" else (252, 211, 77, ah))

        # Top badge pill (story title/mood instead of repetitive EP #0X)
        raw_label = (template.get("mood_label") or template.get("title") or "STORY TIME").strip()
        if len(raw_label) > 22:
            raw_label = raw_label[:21].rstrip() + "…"
        badge = f"MIRSUH STUDIO  •  {raw_label.upper()}"
        btw = od.textbbox((0, 0), badge, font=f_badge)[2]
        od.rounded_rectangle(((W - btw) // 2 - 34, 138, (W + btw) // 2 + 34, 202), radius=32, fill=pal["badge"], outline=(255, 255, 255, 115), width=2)
        od.text(((W - btw) // 2, 150), badge, font=f_badge, fill=(255, 255, 255))

        # === FULL VOICE-SYNCED BODY LANGUAGE ===
        walk_x = 0
        extra_dy = 0
        tilt = math.sin(t * 1.6) * 1.0
        sway_x = int(math.sin(t * 1.25) * 6)
        act = sc["action"]

        if act == "walk_in":
            if not in_vo and not after_vo:
                wp = ease_out_cubic((t - sc["s_start"]) / max(0.2, sc["v_start"] - sc["s_start"]))
                walk_x = int(lerp(-170, 0, wp))
                sp_name = f"walk_{(int((t - sc['s_start']) * 4.8) % 4) + 1}.png"
                extra_dy = int(-abs(math.sin((t - sc["s_start"]) * 4.8)) * 12)
            elif in_vo:
                sp_name = prev_mouth
                tilt = math.sin(t * 2.2) * 1.9
                extra_dy = int(-smooth * 11)
            else:
                sp_name = "idle_blink.png" if (t - sc["v_end"]) > 0.55 else "nod_down.png"
        elif act == "comfort":
            if not in_vo and not after_vo:
                sp_name = "shy_blush.png"
            elif in_vo:
                sp_name = prev_mouth
                tilt = math.sin(t * 2.0) * 1.9
                sway_x = int(math.sin(t * 1.4) * 10)
                extra_dy = int(-smooth * 11)
            else:
                sp_name = "happy_eyes.png"
        elif act == "wave":
            if not in_vo and not after_vo:
                sp_name = "wave_1.png" if int(t * 2.8) % 2 == 0 else "wave_2.png"
            elif in_vo:
                sp_name = prev_mouth
                tilt = math.sin(t * 2.4) * 2.2
                sway_x = int(math.sin(t * 1.6) * 12)
                extra_dy = int(-smooth * 12)
            else:
                sp_name = "wave_1.png" if int(t * 2.8) % 2 == 0 else "wave_2.png"
                extra_dy = int(-abs(math.sin(t * 2.8)) * 10)
        elif act == "jump":
            if not in_vo and not after_vo:
                sp_name = "surprised.png"
                pj = clamp((t - sc["s_start"]) / 0.55)
                extra_dy = int(-math.sin(pj * math.pi) * 22)
            elif in_vo:
                sp_name = prev_mouth
                tilt = math.sin(t * 2.5) * 2.2
                extra_dy = int(-smooth * 14)
            else:
                rem = t - sc["v_end"]
                if rem < 0.85:
                    sp_name = "happy_jump.png"
                    extra_dy = int(-math.sin((rem / 0.85) * math.pi) * 52)
                else:
                    sp_name = "happy_eyes.png"
        else:
            sp_name = prev_mouth if in_vo else "happy_eyes.png"
            extra_dy = int(-smooth * 10) if in_vo else int(math.sin(t * 2.0) * -6)

        sp = sprites[sp_name]
        breath = math.sin(t * 2.1) * 0.011
        sx_f = 1.0 - smooth * 0.016 - breath * 0.5
        sy_f = 1.0 + smooth * 0.025 + breath
        sp_d = sp.resize((max(1, int(sp.width * sx_f)), max(1, int(sp.height * sy_f))), Image.Resampling.BILINEAR)
        if abs(tilt) > 0.12:
            sp_d = sp_d.rotate(tilt, resample=Image.Resampling.BICUBIC, expand=True)

        cx = W // 2 + sway_x + walk_x
        sh_scale = 1.0 - min(0.32, abs(extra_dy) / 140.0)
        if not no_mascot:
            od.ellipse((cx - int(208 * sh_scale), 1455 - int(32 * sh_scale), cx + int(208 * sh_scale), 1455 + int(32 * sh_scale)), fill=(16, 10, 34, 105))

        canvas = Image.alpha_composite(canvas, overlay)
        if not no_mascot:
            canvas.alpha_composite(sp_d, (cx - sp_d.width // 2, 1465 - sp_d.height + extra_dy))
        else:
            # Faceless cinematic mode: large glowing centered typography!
            f_hero = ImageFont.truetype(FONT_BOLD, 66)
            hero_lines = wrap_lines(od, sc["text"], f_hero, W - 160)
            yh = 940 - (len(hero_lines) * 86) // 2
            hd = ImageDraw.Draw(canvas)
            for hln in hero_lines:
                hw = hd.textbbox((0, 0), hln, font=f_hero)[2]
                hd.text(((W - hw) // 2 + 2, yh + 4), hln, font=f_hero, fill=(10, 6, 24, 210))
                hd.text(((W - hw) // 2, yh), hln, font=f_hero, fill=(254, 243, 199, 255))
                yh += 86

        # Subtitle glass card + progress bar
        ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ud = ImageDraw.Draw(ui)
        sfade = ease_out_cubic(min(1.0, (t - sc["s_start"]) / 0.35))
        ud.rounded_rectangle((58, 1525, W - 58, 1735), radius=34, fill=(18, 14, 40, int(222 * sfade)), outline=(253, 224, 71, int(155 * sfade)), width=3)
        wrapped = wrap_lines(ud, sc["text"], f_sub, W - 180)
        yt = 1630 - (len(wrapped) * 52) // 2
        for ln in wrapped:
            lw = ud.textbbox((0, 0), ln, font=f_sub)[2]
            ud.text(((W - lw) // 2, yt), ln, font=f_sub, fill=(255, 255, 255, int(255 * sfade)))
            yt += 52

        pw = int((W - 180) * (t / total_dur))
        ud.rounded_rectangle((90, 1785, W - 90, 1795), radius=5, fill=(255, 255, 255, 65))
        if pw > 5:
            ud.rounded_rectangle((90, 1785, 90 + pw, 1795), radius=5, fill=(251, 191, 36, 235))
        fw = ud.textbbox((0, 0), "@worldenduser  •  Mirsuh AI", font=f_foot)[2]
        ud.text(((W - fw) // 2, 1818), "@worldenduser  •  Mirsuh AI", font=f_foot, fill=(226, 232, 240, 220))

        out_rgb = Image.alpha_composite(canvas, ui).convert("RGB")
        if t < 0.45:
            out_rgb = Image.blend(Image.new("RGB", (W, H), (8, 6, 20)), out_rgb, ease_in_out(t / 0.45))
        elif t > total_dur - 0.75:
            out_rgb = Image.blend(out_rgb, Image.new("RGB", (W, H), (8, 6, 20)), ease_in_out((t - (total_dur - 0.75)) / 0.75))
        out_rgb.save(frames_dir / f"frame_{fi:04d}.jpg", quality=92)

    out_mp4 = ep_dir / f"mirsuh_ep_{ep_num:03d}.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
        "-i", str(frames_dir / "frame_%04d.jpg"), "-i", str(final_wav),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4),
    ], check=True)

    tags = " ".join(persona["default_hashtags"])
    caption = template.get("caption") or f"{template['title']} ✨💜\n\n{template['lines'][0][0]}\n\n{tags}"
    (ep_dir / "caption.txt").write_text(caption + "\n", encoding="utf-8")
    if out_mp4.exists() and out_mp4.stat().st_size > 0:
        import shutil
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4, caption

def generate_unique_script_via_agy(persona: dict, mem: dict, topic: str = "", lang: str = "en") -> dict | None:
    """Ask agy to write a brand-new, unique 4-beat Reel script from Creator's real memories & topic."""
    agy_bin = os.environ.get("AGY_BIN", "/data/home/.local/bin/agy")
    if not os.path.exists(agy_bin):
        return None
    recent_mems = mem.get("daily_memories", [])[-10:]
    mem_txt = "\n".join(f"- [{m.get('date')}] ({m.get('mood')}): {m.get('note')}" for m in recent_mems) or "(no memories yet)"
    past_titles = [e.get("title", "") for e in mem.get("episodes", [])[-12:] if e.get("title")]
    past_txt = ", ".join(past_titles) or "none"
    lang_label = "clear natural English" if lang == "en" else "warm natural Tamil script"
    topic_block = f"User requested topic: \"{topic}\"" if topic else "No fixed topic — pick a fresh, heartfelt angle inspired by Creator's latest chats above."

    prompt = (
        f"You are {persona['name']}, Creator's caring Doraemon-style AI best friend.\n"
        f"{topic_block}\n"
        f"Recent memories/chats with Creator:\n{mem_txt}\n\n"
        f"Past Reel titles (DO NOT repeat these):\n{past_txt}\n\n"
        f"Write ONE completely fresh, original, emotionally warm 4-line Instagram Reel script in {lang_label}.\n"
        f"Each line must be short (under 14 words), natural to speak aloud, and heartfelt.\n"
        f"Allowed actions in order: walk_in, comfort, wave, jump (or nod/happy).\n"
        f"Respond with ONLY valid JSON (no markdown fences, no commentary) matching:\n"
        f'{{"title":"Short Unique Title","mood_label":"SHORT UPPERCASE BADGE","lines":[["line 1","walk_in"],["line 2","comfort"],["line 3","wave"],["line 4","jump"]],"caption":"Instagram caption with 6-9 hashtags"}}'
    )
    agy_env = dict(os.environ)
    agy_env.update({
        "HOME": "/data/home",
        "USER": "user",
        "LOGNAME": "user",
        "LANG": "C.UTF-8",
        "SSH_CONNECTION": "1",
        "PATH": "/data/home/.local/bin:/usr/local/bin:/usr/bin:/bin",
    })
    try:
        res = subprocess.run(
            [agy_bin, "-p", prompt, "--effort", "low", "--print-timeout", "75s"],
            capture_output=True, text=True, timeout=90, cwd=str(BRAIN_DIR), env=agy_env,
        )
        raw = (res.stdout or "").strip()
        if "{" in raw and "}" in raw:
            raw_json = raw[raw.index("{") : raw.rindex("}") + 1]
            data = json.loads(raw_json)
            lines = data.get("lines", [])
            if isinstance(lines, list) and len(lines) >= 3 and all(isinstance(x, list) and len(x) == 2 for x in lines):
                return {
                    "title": str(data.get("title", "Mirsuh Moment")).strip(),
                    "mood_label": str(data.get("mood_label", "MIRSUH")).strip().upper()[:22],
                    "lines": [(str(t).strip(), str(a).strip()) for t, a in lines[:5]],
                    "caption": str(data.get("caption", "")).strip(),
                }
    except Exception as e:
        print(f"[Mirsuh Brain] agy script writer fallback ({e})")
    return None

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_log = sub.add_parser("log", help="Save a daily Creator x Mirsuh memory")
    p_log.add_argument("--mood", required=True)
    p_log.add_argument("--note", required=True)
    p_log.add_argument("--next-idea", default="")
    p_run = sub.add_parser("run", help="Generate next unique Reel MP4 + caption (and optionally publish to IG)")
    p_run.add_argument("--lang", default=os.environ.get("MIRSUH_LANG", "en"), choices=["en", "ta"])
    p_run.add_argument("--topic", default="", help="Optional custom story topic")
    p_run.add_argument("--no-mascot", action="store_true", help="Render faceless kinetic typography Reel without character sprite")
    p_run.add_argument("--publish", action="store_true")
    args = parser.parse_args()

    if args.cmd == "log":
        log_memory(args.mood, args.note, args.next_idea)
        return

    persona = load_json(PERSONA_PATH)
    mem = load_json(MEMORY_PATH)
    ep_num = int(mem.get("last_episode_number", 0)) + 1

    print("[Mirsuh Brain] Asking agy for a fresh, unique story from your chats...")
    template = generate_unique_script_via_agy(persona, mem, topic=args.topic, lang=args.lang)
    if template:
        print(f"[Mirsuh Brain] Unique story created: {template['title']} [{template['mood_label']}]")
    else:
        print("[Mirsuh Brain] Using fallback template (agy unavailable).")
        template = EPISODE_TEMPLATES_EN[ep_num % len(EPISODE_TEMPLATES_EN)]

    topic_low = (args.topic or "").lower()
    no_mascot = args.no_mascot or bool(re.search(r"\b(without|no|hide|skip|remove)\s+(mirsuh|mascot|character|avatar|bot)\b|\bfaceless\b", topic_low))
    if no_mascot:
        print("[Mirsuh Brain] Faceless mode enabled — rendering WITHOUT character sprite!")
    mp4_path, caption = render_episode(ep_num, template, args.lang, persona, no_mascot=no_mascot)
    status = "ready_to_post"
    if args.publish:
        base_url = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
        if not base_url:
            raise RuntimeError("Set PUBLIC_BASE_URL so Meta Graph API can fetch the rendered MP4.")
        rel = mp4_path.relative_to(OUTPUTS_DIR).as_posix()
        media_id = publish_ig_reel(f"{base_url}/{rel}", caption)
        status = f"published:{media_id}"

    mem["last_episode_number"] = ep_num
    mem.setdefault("episodes", []).append({
        "episode": ep_num,
        "date": datetime.date.today().isoformat(),
        "language": args.lang,
        "title": template["title"],
        "mood_label": template.get("mood_label", "MIRSUH"),
        "video_path": str(mp4_path.relative_to(ROOT_DIR)),
        "status": status,
    })
    save_json(MEMORY_PATH, mem)
    print(f"[Mirsuh Brain v2] Complete! Title: {template['title']} | Video: {mp4_path} | Status: {status}")

if __name__ == "__main__":
    main()
