---
name: open-source-power-tools
description: Lightweight open-source Python recipes for yt-dlp media extraction, clean web article scraping (beautifulsoup4 + html2text), QR code PNG generation (qrcode), publication-ready charts (matplotlib), and reading/editing existing Excel files (openpyxl) using /data/home/mirsuh/.venv/bin/python.
---

# Open-Source Power Tools

**Always** run scripts with the dedicated venv:
```bash
/data/home/mirsuh/.venv/bin/python script.py
```
**Always** save final deliverables to `/data/home/mirsuh/outbox/` using short lowercase `snake_case` filenames. Delete temporary scratch files after running.

---

## 1. `yt-dlp` — Video/Audio Metadata & Downloads
Use `/data/home/mirsuh/.venv/bin/yt-dlp` or import `yt_dlp` in Python for YouTube & social URLs.

**Inspect metadata without downloading (fast, safe for summarizing):**
```bash
/data/home/mirsuh/.venv/bin/yt-dlp --dump-json --skip-download "<URL>" > /tmp/meta.json
```

**Download audio-only MP3 for transcription/summarizing:**
```bash
/data/home/mirsuh/.venv/bin/yt-dlp -x --audio-format mp3 --audio-quality 128K \
  -o "/data/home/mirsuh/outbox/%(title).60s.%(ext)s" "<URL>"
```

**Download best MP4 up to 1080p for editing:**
```bash
/data/home/mirsuh/.venv/bin/yt-dlp -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/b" \
  -o "/data/home/mirsuh/outbox/%(title).60s.%(ext)s" "<URL>"
```

**Python metadata snippet:**
```python
import yt_dlp

with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True}) as ydl:
    info = ydl.extract_info(url, download=False)
print(info.get("title"), info.get("duration"), info.get("uploader"))
```
- Tip: Never pass untrusted URLs directly to a shell string without quoting. Use subprocess arg lists or the Python API when automating.

---

## 2. `beautifulsoup4` + `html2text` — Clean Web Article Extraction (`/research`)
Strip scripts, styles, navbars, and footers before converting HTML to clean Markdown.

```python
import urllib.request
from bs4 import BeautifulSoup
import html2text

req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="replace")

soup = BeautifulSoup(html, "html.parser")
for tag in soup(["script", "style", "nav", "footer", "aside", "noscript"]):
    tag.decompose()

main = soup.find("article") or soup.find("main") or soup.body
h = html2text.HTML2Text()
h.ignore_links = False
h.ignore_images = True
h.body_width = 0
markdown = h.handle(str(main)).strip()

with open("/data/home/mirsuh/outbox/article.md", "w", encoding="utf-8") as f:
    f.write(markdown)
```

---

## 3. `qrcode` — Instant QR Code PNGs (Links, Wi-Fi, Instagram)
Uses `Pillow` automatically via `qrcode[pil]`.

```python
import qrcode

# Link or Instagram profile: "https://instagram.com/worldenduser"
# Wi-Fi payload: "WIFI:T:WPA;S:MyNetwork;P:MyPassword;;"
data = "https://instagram.com/worldenduser"

qr = qrcode.QRCode(
    error_correction=qrcode.constants.ERROR_CORRECT_M,
    box_size=10,
    border=4,
)
qr.add_data(data)
qr.make(fit=True)
img = qr.make_image(fill_color="#0E0C22", back_color="white")
img.save("/data/home/mirsuh/outbox/qr_code.png")
```
- Always keep `border=4` (quiet zone) and strong dark-on-light contrast so mobile cameras scan reliably.

---

## 4. `matplotlib` — Clean Charts & Graphs (PNG / Embed in Office Docs)
**Always** select the headless `Agg` backend before importing `pyplot`.

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

labels = ["Q1", "Q2", "Q3", "Q4"]
values = [12, 19, 15, 28]

fig, ax = plt.subplots(figsize=(7, 4), dpi=180)
bars = ax.bar(labels, values, color="#7C3AED", width=0.55)
ax.bar_label(bars, padding=4, fontsize=10, color="#1E1B4B")
ax.set_title("Quarterly Output", fontsize=14, fontweight="bold", color="#1E1B4B", pad=12)
ax.set_ylabel("Units", color="#27272A")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", linestyle="--", alpha=0.35)
fig.tight_layout()
fig.savefig("/data/home/mirsuh/outbox/chart.png", facecolor="white")
plt.close(fig)
```
- Use `#0E0C22` / `#7C3AED` / `#FDE047` accents to match `personal-office-tools` deliverables.
- Always call `plt.close(fig)` to free memory.

---

## 5. `openpyxl` — Read & Edit Existing `.xlsx` Files
Use `xlsxwriter` (see `personal-office-tools`) when creating rich new workbooks from scratch; use `openpyxl` when **reading or modifying** existing `.xlsx` files.

```python
import openpyxl

# Read existing workbook (data_only=True reads cached formula results)
wb = openpyxl.load_workbook("/data/home/mirsuh/outbox/input.xlsx", data_only=False)
ws = wb.active

for row in ws.iter_rows(min_row=1, values_only=True):
    print(row)

# Edit a cell and save to a new/updated output file
ws["B2"] = 99
wb.save("/data/home/mirsuh/outbox/updated.xlsx")
```
- Note: Saving with `openpyxl` strips some chart/formatting quirks from `xlsxwriter` files — keep a backup when editing complex workbooks.
