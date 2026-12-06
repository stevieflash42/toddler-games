#!/usr/bin/env python3
"""Regenerate sounds/, images/ and icons. Usage: tools/gen_assets.py TWEMOJI_SVG_DIR [letters|icons|numbers ...]
With no target names, it regenerates all three. `numbers` writes number pictures, number audio and
yay.wav into linux-games/abc123/ (images/, sounds/), from that folder's numbers.json.
The SVG dir is the contents of `npm pack @twemoji/svg` (the extracted package/ folder).
Needs: inkscape CLI; ffmpeg; Pillow; pip install piper-tts;
the voice files en_US-ryan-high.onnx and .onnx.json in voices/ (from rhasspy/piper-voices)."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = "C:/Windows/Fonts/arialbd.ttf"
WORDS = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))
LINUX = ROOT.parent.parent / "linux-games" / "abc123"
VOICE = "en_US-ryan-high"
VOICES = ROOT / "voices"
LENGTH_SCALE = 1.1
CHEER_LENGTH_SCALE = 1.3  # slower than the Card audio so the cheer is clear
PAUSE_S = 0.6
# True speaks the IPA in words.json "phonetic" instead of the letter.
PHONETIC = False

def run(*a):
    subprocess.run(a, check=True)

def speak(text, out, length_scale):
    run(sys.executable, "-m", "piper", "-m", VOICE, "--data-dir", str(VOICES),
        "--length-scale", str(length_scale), "--sentence-silence", str(PAUSE_S),
        "-f", str(out), "--", text)

def icon(path, w, h):
    im = Image.new("RGB", (w, h), "#FFD23F")
    d = ImageDraw.Draw(im)
    cols = ["#EE4266", "#3BCEAC", "#0EAD69"]
    f = ImageFont.truetype(FONT, int(h * 0.6))
    total = d.textlength("ABC", font=f)
    x = (w - total) / 2
    for ch, c in zip("ABC", cols):
        d.text((x, h / 2), ch, font=f, fill=c, anchor="lm", stroke_width=max(2, h // 60), stroke_fill="white")
        x += d.textlength(ch, font=f)
    im.save(path)

def emoji_png(svg_dir, cp, out):
    run("inkscape", "-w", "512", "-h", "512", "-o", str(out), str(svg_dir / f"{cp}.svg"))

def voice(text, out, length_scale=LENGTH_SCALE):
    raw = out.with_name(f"_{out.name}")
    speak(text, raw, length_scale)
    # apad: Roku stays silent on WAVs under 64 KiB; 2 s at 22050 Hz mono s16 is 88 KB.
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
        "-af", "loudnorm=I=-16:TP=-1.5,apad=whole_dur=2", "-ar", "22050", "-ac", "1", "-c:a", "pcm_s16le",
        str(out))
    raw.unlink()

def letters(svg_dir):
    for w in WORDS:
        l, word, cp = w["letter"].lower(), w["word"], w["emoji"]
        spoken = w["phonetic"] if PHONETIC else w["letter"]
        emoji_png(svg_dir, cp, ROOT / f"images/{l}.png")
        voice(f"{spoken}, is for {word}.", ROOT / f"sounds/{l}.wav")

def icons(svg_dir):
    icon(ROOT / "images/icon_focus_fhd.png", 540, 405)
    icon(ROOT / "images/icon_focus_hd.png", 290, 218)
    icon(ROOT / "images/splash_fhd.png", 1920, 1080)

def numbers(svg_dir):
    (LINUX / "images").mkdir(exist_ok=True)
    (LINUX / "sounds").mkdir(exist_ok=True)
    for n in json.loads((LINUX / "numbers.json").read_text(encoding="utf-8")):
        if n["emoji"]:
            emoji_png(svg_dir, n["emoji"], LINUX / f"images/{n['number']}.png")
        voice(f"{n['word']}.", LINUX / f"sounds/{n['number']}.wav")
    voice("Yaaaay!", LINUX / "sounds/yay.wav", CHEER_LENGTH_SCALE)

TARGETS = {"letters": letters, "icons": icons, "numbers": numbers}

def main(svg_dir, *names):
    for name in names or TARGETS:
        TARGETS[name](Path(svg_dir))

if __name__ == "__main__":
    main(*sys.argv[1:])
