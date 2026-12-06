#!/usr/bin/env python3
"""Record your own voice over the clips in sounds/. Usage: python tools/record.py [--device NAME] [clip ...]
Clips are 0-9 and yay; name some to record only those. For each clip: Enter starts, Enter stops, then it plays
back and you keep, redo or skip it. Kept takes are trimmed, loudness-normalized and written over sounds/<clip>.wav.
Needs ffmpeg and ffplay. Windows records from the first DirectShow microphone unless --device names one
(list them: ffmpeg -list_devices true -f dshow -i dummy); Linux records from the default PulseAudio/PipeWire source."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME_DIR))
from logic import speech_end_ms  # noqa: E402

SOUNDS = GAME_DIR / "sounds"
# Drop the last 150 ms (the Enter key that stopped the recording), trim silence at both ends (areverse trims
# the tail), then match the generated clips' loudness and format.
CLEANUP = ("areverse,atrim=start=0.15,"
           "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
           "silenceremove=start_periods=1:start_threshold=-45dB,"
           "loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.1")


def clips():
    """(name, what to say) for every clip in sounds/, in play order."""
    numbers = json.loads((GAME_DIR / "numbers.json").read_text(encoding="utf-8"))
    return [(n["number"], f"{n['word']}.") for n in numbers] + [("yay", "Yaaaay!")]


def first_dshow_mic():
    ffmpeg = subprocess.run(["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    names = re.findall(r'"([^"]+)" \(audio\)', ffmpeg.stderr)
    if not names:
        sys.exit("No DirectShow microphone found; pass --device.")
    return names[0]


def mic_input(device):
    if sys.platform == "win32":
        mic = device or first_dshow_mic()
        return ["-f", "dshow", "-i", f"audio={mic}"]
    return ["-f", "pulse", "-i", device or "default"]


def record(mic, raw):
    """Record until Enter; ffmpeg stops cleanly when sent 'q'. Returns False if the microphone failed."""
    raw.unlink(missing_ok=True)  # never clean up the previous take by mistake
    ffmpeg = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *mic, str(raw)],
                              stdin=subprocess.PIPE)
    input("  Recording... press Enter to stop.")
    ffmpeg.communicate(b"q")
    return ffmpeg.returncode == 0 and raw.exists()


def clean(raw, out):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", CLEANUP,
                    "-ar", "22050", "-ac", "1", "-c:a", "pcm_s16le", str(out)], check=True)


def play(path):
    subprocess.run(["ffplay", "-hide_banner", "-loglevel", "error", "-nodisp", "-autoexit", str(path)])


def take_clip(name, mic, raw, take):
    """Record takes of one clip until one is kept or the clip is skipped. Returns "q" to stop recording."""
    while True:
        start = input("  Enter to record, s to skip, q to quit: ").strip().lower()
        if start in ("s", "q"):
            return start
        recorded = record(mic, raw)
        if not recorded:
            print("  The microphone didn't record; check it (or --device) and try again.")
            continue
        clean(raw, take)
        speech_ms = speech_end_ms(take)
        if not speech_ms:
            print("  Heard nothing; check the microphone and try again.")
            continue
        answer = "p"
        while answer == "p":
            play(take)
            answer = input("  k keep, r redo, p play again, s skip: ").strip().lower()
        if answer == "k":
            (SOUNDS / f"{name}.wav").write_bytes(take.read_bytes())
            print(f"  Saved sounds/{name}.wav")
            return answer
        if answer == "s":
            return answer


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--device", help="microphone name (Windows: DirectShow name; Linux: Pulse source)")
    parser.add_argument("clip", nargs="*", help="clips to record (default: all)")
    args = parser.parse_args()
    all_clips = clips()
    chosen_clips = [c for c in all_clips if not args.clip or c[0] in args.clip]
    unknown = sorted(set(args.clip) - {name for name, _ in chosen_clips})
    if unknown:
        known = ", ".join(name for name, _ in all_clips)
        sys.exit(f"Unknown clip(s): {', '.join(unknown)}. Clips: {known}")
    mic = mic_input(args.device)
    print(f"Microphone: {mic[-1]}")
    with tempfile.TemporaryDirectory() as work:
        raw = Path(work) / "raw.wav"
        take = Path(work) / "take.wav"
        for name, text in chosen_clips:
            print(f'\n{name}.wav  Say: "{text}"')
            action = take_clip(name, mic, raw, take)
            if action == "q":
                return


if __name__ == "__main__":
    main()
