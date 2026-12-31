---
name: lip-sync-and-acting
description: Drive Mirsuh's 2D lip-sync and expressive body language from 30fps RMS voice loudness with minimum 4-frame mouth holds, energy-coupled gestures, and authentic silence-beat reactions.
---

# Lip-Sync and Acting

Good voice acting fails if the mouth chatters like a flickering sticker or the body goes stiff between sentences. Tie **mouth, breath, posture, and silence reactions** tightly to the audio energy.

## 1. 30fps RMS Loudness Lip-Sync
Extract the normalized RMS envelope from the **isolated voice-only track** (`vo_only.wav`, never the BGM mix) at 30fps:

1. Compute per-frame RMS over `hop = sr / 30` samples.
2. Normalize against the **90th percentile** of non-silent frames (`v > 0.01`), clamped to `[0.0, 1.0]`.
3. Smooth energy for body motion with an exponential filter:
   - `smooth = smooth * 0.72 + amp * 0.28`
4. Map raw/lightly-smoothed amplitude to the 4 mouth sprites:
   - `amp < 0.08` → `talk_closed.png`
   - `0.08 <= amp < 0.28` → `talk_ee.png`
   - `0.28 <= amp < 0.56` → `talk_oo.png`
   - `amp >= 0.56` → `talk_aa.png`

## 2. Anti-Jitter Minimum 4-Frame Hold (Anime on 3s/4s)
Never flip mouth shapes every frame:
- Enforce a **minimum 4-frame hold** (`~0.13s` at 30fps) before switching between open mouth shapes (`ee` / `oo` / `aa`).
- Allow an immediate snap to `talk_closed.png` only on crisp pauses (`amp < 0.08`) so words end cleanly.
- Outside `[v_start, v_end]`, keep the mouth closed and hand control back to acting/reaction sprites.

## 3. Energy-Coupled Body Language
Pair every story beat's `action` with smooth, voice-reactive physical acting using the available sprites (`my-mirsuh/mirsuh-godot/assets/anime`):

- **`walk_in`**: Enter smoothly from left (`lerp(-170, 0, ease_out_cubic(p))`) cycling `walk_1..4.png` with subtle step-bob (`-abs(sin) * 12px`).
- **`nod`**: Gentle downward head/body dip using `nod_down.png` during affirmations or listening pauses.
- **`comfort` / `blush`**: Lead in with `shy_blush.png` or warm tilt (`±1.9°`), wider calm sway (`±10px`), soft voice lift.
- **`wave`**: Alternate `wave_1.png` / `wave_2.png` on lead-in and tail-out at a relaxed `~2.8 Hz` cadence with gentle upward bounce.
- **`happy_jump`**: Brief `surprised.png` anticipation, then parabolic jump (`-sin(p * pi) * 52px`) on `happy_jump.png`, landing into `happy_eyes.png`.
- **While speaking (`in_vo`)**:
  - Subtle vertical emphasis (`dy = -smooth * 10..14px`) driven by speech energy.
  - Micro volume-preserving squash-and-stretch (`sx = 1 - smooth*0.016`, `sy = 1 + smooth*0.025`).
  - Dynamic tilt slightly amplified on louder syllables (`±1.9°–2.2°`).

## 4. Silence-Beat Reactions (The Soul of Acting)
The frames *before* and *after* a line often hit harder than the line itself:

- **Lead-in (`0.55–0.90s`)**: Establish intent before speaking (`walk_in`, `shy_blush`, `surprised`, or `wave`).
- **Mid-line micro-pauses**: Close the mouth cleanly and let breathing + idle tilt carry the stillness.
- **Reaction tail (`0.95–1.45s`)**: Never cut right after the last syllable. Hold a warm expression (`happy_eyes.png`, `nod_down.png`, `idle_blink.png`, or a soft wave) so the emotion lands.
- **Dynamic Contact Shadow**: Shrink and soften the floor ellipse proportionally as `abs(extra_dy)` rises so jumps feel airborne and walks feel planted.
