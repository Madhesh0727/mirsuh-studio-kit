---
name: mirsuh-gen-emo-storyteller
description: Craft unique, emotionally alive standalone 2D animated Reel scripts from Creator's real Telegram conversations and daily moods in memory.json. Forbids repetitive EP #0X badges and recycled templates.
---

# Mirsuh Gen-Emo Storyteller

Every Reel is a **standalone animated short film** born from something real Creator felt, built, or said — never a numbered episode template.

## 1. Ground Every Story in Real Memory
Before writing a single line of dialogue:
1. Read `/data/home/mirsuh/mirsuh-brain/memory.json` (locally: `mirsuh-brain/memory.json`).
2. Prioritize the latest entries in `daily_memories` (and any `telegram_chats` / `conversations` / `next_reel_idea` fields), plus recent IG feedback if present.
3. Extract the **emotional core** in one sentence — e.g.:
   - *Overthinking* at 11:58 PM when ten mental tabs are open
   - *Love & quiet warmth* — feeling seen without having to perform
   - *Dreams & ambition* — turning rough ideas into visual reality in 2027
   - *Late-night coding* — bugs, fatigue, small breakthroughs, shipping one step
   - *Pocket Doraemon comfort* — playful check-ins, grounding breaths, gentle teasing
4. Pick a **specific, lived moment** (time of night, detail from chat, an unspoken feeling) rather than generic motivational advice.

## 2. Four-Beat Story Arc (18–35 seconds total)
Write every script as **4–6 natural spoken beats** that move emotionally:

1. **Hook (0–3s)**: Drop straight into a relatable, intimate moment or question. No "Hey guys", no "Welcome back", no intro card reading "EP #04".
   - *Good:* `"Still staring at that one line of code at midnight?"`
   - *Bad:* `"EP #04! Here are 3 tips to stop overthinking!"`
2. **Emotional Shift (3–12s)**: Name the real feeling honestly — the heaviness, doubt, excitement, or quiet loneliness — with warmth and gentle Doraemon-like humor.
3. **Warm Comfort (12–24s)**: Offer one grounded truth, small action, or reassuring presence. Speak *to* Creator (and the viewer who feels the exact same way).
4. **Memorable Ending (24–32s)**: Close with a line that lingers, a soft smile, and a breathing/reaction tail (`1.0–1.5s`) before fading out.

## 3. Title & Badge Rules (No Episode Numbers!)
- **NEVER** put `EP #01`, `EP #04`, `Episode 5`, or recycled boilerplate in the top badge, title, caption, or filename slug shown to viewers.
- Set `"no_episode_numbers": true` in spirit and in code.
- Derive the top badge from the **actual story title or mood**, e.g.:
  - `MIRSUH STUDIO • 11:58 PM`
  - `MIRSUH STUDIO • LOVE & COMFORT`
  - `MIRSUH STUDIO • MIDNIGHT CODE`
  - `MIRSUH STUDIO • QUIET DREAMS`
- Keep the badge short (max ~38 chars uppercase) so it never crowds the top safe area.

## 4. Voice & Dialogue Quality
- Write **spoken** sentences, not essay text: contractions, soft pauses (`...`), short clauses that breathe naturally through TTS.
- Keep each beat **under ~16 words** for crisp subtitle pacing and emotional timing.
- Match language to the moment: warm English (`en` / `kokoro/af_heart`) or expressive Tamil/Tanglish (`ta` / `indic-parler/ta_kavya`).
- Never repeat the exact same opening line, beat sequence, or sign-off from the last 5 entries in `memory.json["episodes"]`.

## 5. Story Output Contract
Before rendering, lock a compact beat sheet:
```json
{
  "title": "11:58 PM — Ten Tabs Open",
  "mood_label": "11:58 PM",
  "emotional_core": "Exhausted overthinking softened by quiet company",
  "beats": [
    {"text": "Hey Creator... your brain is running ten tabs again, isn't it?", "action": "walk_in", "shot": "wide"},
    {"text": "Close nine of them. Keep just one small step for tomorrow.", "action": "comfort", "shot": "medium"},
    {"text": "You don't have to solve the whole year tonight. I'm right here.", "action": "wave", "shot": "closeup"},
    {"text": "Take one calm breath, Creator. Tomorrow we build magic.", "action": "jump", "shot": "pullback"}
  ]
}
```
If the beat sheet sounds like a listicle or could swap in a generic creator's name without losing soul, rewrite it from the real chat note.
