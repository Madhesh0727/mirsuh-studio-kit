---
name: cinematic-audio-and-captions
description: Produce warm broadcast-clean voiceover via TTS.ai, major-7th ambient BGM with automatic speech ducking, subtle SFX cues, and minimal movie-style subtitles inside Instagram Reels safe areas.
---

# Cinematic Audio and Captions

Viewers forgive modest visuals far faster than harsh audio or cluttered captions. Keep the soundscape warm, intimate, and crystal clear — and keep subtitles whisper-clean inside safe bounds.

## 1. Voiceover Synthesis & Mastering (TTS.ai)
Use the configured voices in `persona.json`:
- **English (`en`)**: `kokoro` / `af_heart` — warm, intimate, clear female voice.
- **Tamil / Tanglish (`ta`)**: `indic-parler` / `ta_kavya` — natural expressive Tamil female voice.

Clean every synthesized line with FFmpeg before assembling the timeline:
```bash
ffmpeg -y -i line_raw.wav -af \
  "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06,\
areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.14,\
areverse,loudnorm=I=-14:TP=-1.2:LRA=9" \
  -ar 44100 -ac 1 line.wav
```
- **Target loudness**: `-14 LUFS`, true peak `-1.2 dBTP`, `LRA 9`.
- Never hard-clip: finish both the `vo_only.wav` bus and final mix with `alimiter=limit=0.95`.
- Never log, print, or store `TTS_AI_KEY` in scripts, logs, or commits.

## 2. Layered Major-7th Ambient BGM + Sidechain-Style Ducking
- Build a soft, cozy harmonic bed (e.g., `Fmaj7 -> G6 -> Em7 -> Cmaj7`) crossfaded smoothly (`0.6–0.9s` overlap) across story beats.
- Layer delicate **music-box chimes** sparsely (`~1.2–1.6s` apart) with quick attack and natural exponential decay.
- **Automatic ducking**:
  - While Mirsuh is speaking (`[v_start - 0.15s, v_end + 0.18s]`): duck BGM to **`0.32–0.36`**.
  - During lead-in, pauses, and ending reaction tail: swell gently to **`0.58–0.65`**.
  - Smooth fade-in (`0.7s`) at start and fade-out (`1.4s`) at end.
- Mix ratio: BGM `0.85` against VO `1.25–1.30` so the voice always sits front-and-center on phone speakers.

## 3. Subtle SFX Cues (Less Is More)
Add restrained, story-motivated audio accents at low volume (`-18dB` to `-24dB`):
- **Soft chime / bell sparkle**: Emotional shift into warmth, blush, or hopeful ending.
- **Gentle whoosh**: Camera shot change or `walk_in` entrance.
- **Soft tap / pop**: Subtle beat reveal or pocket-Doraemon playful moment.
- Avoid loud meme horns, jarring risers, or stacked whooshes that break intimacy.

## 4. Minimal Movie-Style Subtitles (IG Reels Safe Areas)
Keep captions elegant, legible, and **never giant clunky boxes**:

- **IG Reels 1080×1920 Safe Area**:
  - Top margin: avoid `0–130px` (status bar / Reels header).
  - Bottom margin: keep captions above **`y = 1680px`** so Instagram's caption/audio chrome doesn't cover text.
  - Side margins: at least `90px` left and right (`max text width <= 900px`).
- **Preferred Styling**:
  - Crisp white bold text (`NotoSans-Bold`, `36–42px`), soft dark drop shadow (`rgba(8,6,20,0.75)` offset `2–3px`) or a **subtle translucent pill** (`alpha <= 120–145`) — never opaque heavy bordered billboards that hide the character.
  - Max **2 short lines** per beat, centered, with gentle `0.25–0.35s` fade-in via `ease_out_cubic`.
  - Thin subtle progress hairline (optional, low opacity) and small `@worldenduser` handle well inside the safe zone.
