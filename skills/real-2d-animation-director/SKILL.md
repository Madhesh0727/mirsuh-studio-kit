---
name: real-2d-animation-director
description: Direct 2D character animation so Mirsuh Reels feel like genuinely alive animated shorts instead of static sprite swaps — multi-shot camera staging, easing, blinks, breathing, parallax depth, and emotional lighting shifts.
---

# Real 2D Animation Director

Static sprites with a flat tint scream "automated template." Every frame should carry **camera intent, living physics, depth, and mood**.

## 1. Multi-Shot Camera Staging (Never One Locked Camera)
Cut or glide between distinct framings matched to each story beat:

| Beat Purpose | Shot Type | Scale & Framing | Camera Move |
|---|---|---|---|
| Entry / Hook | **Wide Establishing** | Character ~68–75% height, room breathes around her | Slow push-in (`1.00 -> 1.04`) |
| Dialogue / Check-in | **Medium Shot** | Character ~80–86% height, waist-up feel | Gentle horizontal drift (`±14px`) |
| Vulnerability / Comfort | **Tight Emotional Close-Up** | Character ~95–108% height, face & eyes framed near upper-third | Soft micro-zoom (`1.02 -> 1.05`) |
| Ending / Release | **Pull-Back Reveal** | Pull back to wide (`1.04 -> 0.98`) | Slow settle into calm room |

- Transition shots with eased motion (`ease_in_out` or `ease_out_cubic`) or clean motivated cuts on beat boundaries — never jarring linear snaps.
- Shift character baseline slightly with shot scale so feet/shadows stay grounded on wide shots and eyes sit cleanly above subtitles on close-ups.

## 2. Principles of Living Motion
Apply **all** of these continuously so the character never looks frozen:

- **Anticipation & Follow-Through**:
  - Before a happy jump or wave, add a brief `0.10–0.16s` dip (squash down `dy +10px`, `sy 0.96, sx 1.04`) before rising.
  - On landing, overshoot lightly (`sy 0.95 -> 1.02 -> 1.00`) over `0.20s` so motion has weight.
- **Smooth Cubic Easing**:
  - Use `ease_out_cubic(t) = 1 - (1 - t)**3` for entrances, gestures, and UI fades.
  - Use smoothstep `ease_in_out(t) = t*t*(3 - 2*t)` for camera glides, lighting crossfades, and intro/outro fades.
- **Natural Blink Intervals**:
  - Blink every **2.8–4.2 seconds** (seeded/randomized per beat, never a robotic fixed metronome).
  - Hold `idle_blink.png` for `4–5 frames` (`0.13–0.17s`), and suppress blinks during big `surprised` or peak-energy `talk_aa` moments.
- **Breathing Squash-and-Stretch**:
  - Continuous gentle breath cycle (`~2.0–2.2 rad/s` / `~0.33 Hz` natural calm breathing): subtle vertical stretch (`±1.1%`) with inverse horizontal squash (`∓0.55%`) to preserve volume.
- **Idle Head / Ear Sway**:
  - Layered low-frequency tilt (`±1.0°–2.2°`) and horizontal sway (`±6–12px`) so Mirsuh shifts her weight like a real person listening.

## 3. Three-Layer Parallax Depth
Always separate the scene into three planes moving at different rates:

1. **Background Plane** (`0.4×` drift): Room image (`bg_room.jpg`) with slow Ken Burns zoom/pan and soft vignette.
2. **Midground Plane** (`1.0×` drift): Mirsuh character + grounded contact shadow that scales and softens with jump height.
3. **Foreground Plane** (`1.5×–1.8×` drift): Soft drifting bokeh orbs, twinkling stars, or gentle floating hearts (blurred/translucent, low alpha so they never obscure her eyes or subtitles).

Keep a small amount of depth separation during camera pans so the room feels 3D-staged rather than painted onto the character's back.

## 4. Emotional Lighting Mood Shifts
Never slap one constant dark filter across the whole Reel. **Crossfade** lighting tint, halo glow, and particle palette across emotional beats:

- **Late-night overthinking / Hook**: Cool midnight indigo tint, crisp lavender halo, slow drifting stars.
- **Honest struggle / Shift**: Deep plum-violet, softened contrast, gentle downward vignette.
- **Warm comfort / Care**: Soft warm amber-rose lift, peach/pink rim glow, sparse floating hearts.
- **Hope / Ending**: Balanced golden-violet twilight, gentle open glow, subtle sparkle lift.

Crossfade tint RGB and alpha over `0.6–0.9s` between beats so the room *breathes with the emotion*.
