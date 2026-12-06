# abc123 (Linux)

Toddler letters and numbers game for Ubuntu: full screen, cursor hidden, starts on the A Card. The Sequence is A–Z then 0–9. In Step, any letter or digit key (top row or numpad) shows the next Card, wrapping 9 to A. In Jump, each letter key shows that letter's Card and each digit key shows that number's Card. In both Modes, clicking the right half of the screen goes forward, the left half goes back.

Quiz shows a Card and waits for its key, either in Sequence order (`quiz`) or in random order (`quiz-random`: every Card once in shuffled order, then a new shuffle, never the same Card twice in a row). A wrong letter or digit key gives the Try-again cue: the Card shakes under a faint red overlay, with no sound. The right key plays "Yaaaay!" with a green flash, and every key is ignored until it finishes; then the next Card shows and plays its audio. Clicks do nothing in Quiz.

In every Mode, every other key does nothing. Inputs closer than 300 ms apart are ignored.

Letter words, pictures, and sounds are read in place from `../../roku-games/abcs/`.

Number Cards come from `numbers.json` (numeral, word, Twemoji codepoint, background colour). A number Card shows the numeral, its word, and that many copies of its picture (0 shows none), and says the word ("Three."). `images/` and `sounds/` hold the generated number pictures and audio, plus `sounds/yay.wav` for Quiz.

## Regenerating number assets

After editing `numbers.json`, set up the asset tools described in `../../roku-games/abcs/README.md`, then run `python tools/gen_assets.py twemoji-svg/package numbers` from `roku-games/abcs/`. It uses the same Piper voice and loudness settings as the letters.

## Recording your own voice

`python tools/record.py` walks through every clip in `sounds/` (0-9, then yay) and shows what to say. For each one, Enter starts recording, Enter stops, and the take plays back. Then press k to keep it, r to redo, p to hear it again, or s to skip. Kept takes are trimmed, brought to the same loudness as the generated clips, and written over `sounds/<clip>.wav`. Name clips to record only those: `python tools/record.py 3 yay`. It needs ffmpeg and ffplay. On Windows it uses the first DirectShow microphone unless `--device` names one (`ffmpeg -list_devices true -f dshow -i dummy` lists them). On Linux it uses the default PulseAudio/PipeWire source. Quiz waits as long as the recorded "Yaaaay!" lasts before the next Card. Regenerating number assets overwrites recordings.

## Run

Needs Python 3 and pygame: `sudo apt install python3-pygame`, then `python3 abc123.py`. It starts in the last Mode chosen from the parent menu (Step the first time). To try a Mode without saving it, name it: `python3 abc123.py step`, `quiz`, `quiz-random`, or `jump`.

## Kiosk session (Child lock)

On the Ubuntu box, run once from this folder: `sudo ./setup-kiosk.sh`. It installs cage and pygame from Ubuntu's packages (cage is in the universe repository) and adds a "Toddler Games" entry to the login screen. Running it again is safe: it rewrites the same entry. The entry runs `env SDL_VIDEODRIVER=wayland cage -d -- /usr/bin/python3 <this folder>/abc123.py`, so keep the game where it was when you ran the script, or run the script again after moving it. The folder's path may only contain letters, digits, and `/ . _ -`.

To start it, pick your user at the login screen, choose "Toddler Games" from the gear menu, and log in. cage shows only the game full screen: there is no desktop, panel, or other window, and it has no shortcuts of its own, so Super and Alt+Tab do nothing. It also blocks Ctrl+Alt+F-key console switching. Ctrl+Alt+Del, SysRq, and the power button can't be blocked. Quitting from the parent menu ends the session and returns to the login screen.

The game saves `abc123.conf` in this folder, so the user who logs in needs write access to it.

Not yet checked on the Ubuntu box: that cage installs from Ubuntu's repositories, that the shortcuts above are blocked, that audio plays and the cursor is hidden, that pygame receives numpad keys and the volume keys under cage, that `wpctl` reaches PipeWire in the cage session, and that quitting returns to the login screen.

## Parent password and parent menu

The first launch creates `abc123.conf` next to the game (gitignored, never committed):

```
password=parent
mode=step
```

Change `password` to your own word, letters and digits only (case doesn't matter). The game refuses to start if it has anything else, such as spaces.

Type the Parent password within 5 seconds to open the parent menu. Its keys act as normal game presses while you type, and any other key in between starts it over. In the menu, press 1 for Step, 2 for Quiz in order, 3 for Quiz random, 4 for Jump, or 5 to quit (top-row or numpad digits). Clicks and other keys do nothing while the menu is open. The keyboard's volume up and down keys (Fn+F-key on many laptops) change the system volume by 5%, up to 100%, and unmute it, using PipeWire's `wpctl`. Each press plays the current Card's audio at the new level and shows the level in the menu, which stays open. Outside the menu the volume keys do nothing. A Mode chosen here starts from its first Card and is saved to `mode=` in `abc123.conf`, so the next launch starts in it. Your other lines in the file are kept.

## Checks

Both exit non-zero on failure and need no display:

- `python3 check_logic.py`: game logic, no pygame
- `python3 check_shell.py`: pygame shell, with real key and mouse events under SDL's dummy video and audio drivers

## Attribution

Number pictures are [Twemoji](https://github.com/jdecked/twemoji) graphics, copyright Twitter, Inc and other contributors, licensed under [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/). Speech is synthesized with [Piper](https://github.com/OHF-Voice/piper1-gpl) using the en_US-ryan-high voice.
