---
name: media-editor-studio
description: Pro-grade zero-error rule book for photo editing (Pillow, ImageMagick) and video editing (FFmpeg 7.1) on the VPS, saving final deliverables to /data/home/mirsuh/outbox/.
---

# Media Editor Studio — Pro Image & Video Editing Rule Book

Incoming uploads from Creator are saved to `/data/home/mirsuh/inbox/`.
**Always** save final edited outputs to `/data/home/mirsuh/outbox/` so `@Mirsuhbot` sends them back automatically.
**Always** run Python scripts with `/data/home/mirsuh/.venv/bin/python`.
**Never** overwrite the original file in `/data/home/mirsuh/inbox/`.

---

## 1. Pro Image Editing (Pillow + ImageMagick `convert`)

### Quality & Format Standards
- Always preserve aspect ratio (never stretch faces or logos) using `Image.Resampling.LANCZOS`.
- Social presets:
  - **IG Feed / Post**: `1080x1080` (1:1) or `1080x1350` (4:5)
  - **IG Reel / Story / Cover**: `1080x1920` (9:16)
  - **YouTube Thumbnail**: `1280x720` (16:9)
- Save final photos as high-quality `.png` (graphics/text/transparency) or `.jpg` (`quality=94, optimize=True`).

### Color Grading, Glow & Portrait Polish
- Subtle cinematic pop:
  ```python
  img = ImageEnhance.Contrast(img).enhance(1.08)
  img = ImageEnhance.Color(img).enhance(1.10)
  img = ImageEnhance.Sharpness(img).enhance(1.15)
  ```
- Soft neon violet (`#A855F7`) / gold (`#FDE047`) aura behind subject:
  draw radial ellipses on an RGBA overlay -> `ImageFilter.GaussianBlur(radius=32)` -> `Image.alpha_composite`.
- Anti-aliased circular avatar mask: draw white ellipse on `"L"` mask -> `GaussianBlur(1.2)`.
- Soft studio white-background removal: flood-fill BFS from outer image borders (keep internal whites like shirts/eyes untouched!) -> `GaussianBlur(2.0)` on alpha edge.
- Clean typography: use `/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf` with soft drop shadow `(0, 4)` and high contrast over darkened gradient scrim.
- Verify output dimensions and non-zero size before finishing.

### ImageMagick Quick Recipes
- Crisp blur-fill vertical resize:
  `convert input.jpg -resize 1080x1920^ -gravity center -extent 1080x1920 -blur 0x18 \( input.jpg -resize 1080x1920 \) -gravity center -composite /data/home/mirsuh/outbox/vertical.jpg`
- Dramatic vignette:
  `convert input.jpg -background black -vignette 0x65+0+0 /data/home/mirsuh/outbox/vignette.jpg`

---

## 2. Pro Video Editing (FFmpeg 7.1)

### Mandatory Export Standard (Instagram / Telegram Safe)
```bash
ffmpeg -y -i input.mp4 -c:v libx264 -pix_fmt yuv420p -preset medium -crf 20 \
  -c:a aac -b:a 192k -ar 44100 -movflags +faststart /data/home/mirsuh/outbox/final.mp4
```

### Core Editing Recipes
1. **Trim cleanly (re-encode for frame accuracy)**:
   `ffmpeg -y -ss 00:00:02 -t 15 -i in.mp4 -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart out.mp4`
2. **Landscape -> 9:16 Vertical with Blurred Background**:
   `ffmpeg -y -i in.mp4 -lavfi "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5[bg];[0:v]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2" -c:v libx264 -pix_fmt yuv420p -c:a copy out_9x16.mp4`
3. **Smooth Fade In & Fade Out (Video + Audio)**:
   `ffmpeg -y -i in.mp4 -vf "fade=t=in:st=0:d=0.6,fade=t=out:st=14.4:d=0.6" -af "afade=t=in:st=0:d=0.5,afade=t=out:st=14.4:d=0.6" -c:v libx264 -pix_fmt yuv420p -c:a aac out_fade.mp4`
4. **Cinematic Color Grade (warm highlights, richer contrast)**:
   `ffmpeg -y -i in.mp4 -vf "eq=contrast=1.08:saturation=1.14:brightness=0.02,colorbalance=rs=0.03:bs=-0.02:rh=0.04:bh=-0.03" -c:v libx264 -pix_fmt yuv420p -c:a copy out_graded.mp4`
5. **Speed Ramp (smooth slow-mo 0.75x or snappy 1.25x)**:
   - Video + audio synced 1.25x: `-filter_complex "[0:v]setpts=0.8*PTS[v];[0:a]atempo=1.25[a]" -map "[v]" -map "[a]"`
6. **Mix Background Music Ducked Under Voiceover**:
   `ffmpeg -y -i voice.mp4 -i bgm.mp3 -filter_complex "[1:a]volume=0.22[bg];[0:a]loudnorm=I=-14:TP=-1.2:LRA=9[vo];[bg][vo]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" -map 0:v:0 -map "[a]" -c:v copy -c:a aac -b:a 192k out_bgm.mp4`
7. **Concatenate Multiple Clips Safely** (normalize to same size/fps first or use concat filter):
   `ffmpeg -y -i c1.mp4 -i c2.mp4 -filter_complex "[0:v]scale=1080:1920,setsar=1,fps=30[v0];[1:v]scale=1080:1920,setsar=1,fps=30[v1];[v0][0:a][v1][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -pix_fmt yuv420p -c:a aac out_joined.mp4`

### Mandatory Verification Before Returning
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,codec_type /data/home/mirsuh/outbox/final.mp4
```
Confirm valid duration, `yuv420p`, `1080x1920` (for Reels), and playable audio stream!
