# abc123 (Linux)

Toddler letters and numbers game for Ubuntu: full screen, cursor hidden, starts on the A Card. The Sequence is A–Z then 0–9. In Step, any letter or digit key (top row or numpad) shows the next Card, wrapping 9 to A. In Jump, each letter key shows that letter's Card and each digit key shows that number's Card. In both Modes, clicking the right half of the screen goes forward, the left half goes back. Every other key does nothing. Inputs closer than 300 ms apart are ignored.

Letter words, pictures, and sounds are read in place from `../../roku-games/abcs/`.

Number Cards come from `numbers.json` (numeral, word, Twemoji codepoint, background colour). A number Card shows the numeral, its word, and that many copies of its picture (0 shows none), and says the word ("Three."). `images/` and `sounds/` hold the generated number pictures and audio, plus `sounds/yay.wav` for Quiz.

## Regenerating number assets

After editing `numbers.json`, set up the asset tools described in `../../roku-games/abcs/README.md`, then run `python tools/gen_assets.py twemoji-svg/package numbers` from `roku-games/abcs/`. It uses the same Piper voice and loudness settings as the letters.

## Run

Needs Python 3 and pygame: `sudo apt install python3-pygame`, then `python3 abc123.py` (Step) or `python3 abc123.py jump`. The command-line Mode is a stopgap until the parent menu exists.

There is no quit key yet (the parent menu comes later). Stop it with `pkill -f abc123.py` from another terminal or SSH.

## Checks

Both exit non-zero on failure and need no display:

- `python3 check_logic.py`: game logic, no pygame
- `python3 check_shell.py`: pygame shell, with real key and mouse events under SDL's dummy video and audio drivers

## Attribution

Number pictures are [Twemoji](https://github.com/jdecked/twemoji) graphics, copyright Twitter, Inc and other contributors, licensed under [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/). Speech is synthesized with [Piper](https://github.com/OHF-Voice/piper1-gpl) using the en_US-ryan-high voice.
