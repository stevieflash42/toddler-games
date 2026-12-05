# abc123 (Linux)

Toddler letters game for Ubuntu: full screen, cursor hidden, starts on the A Card. In Step, any letter or digit key (top row or numpad) shows the next Card, wrapping Z to A. Clicking the right half of the screen goes forward, the left half goes back. Every other key does nothing. Inputs closer than 300 ms apart are ignored.

Letter words, pictures, and sounds are read in place from `../../roku-games/abcs/`.

## Run

Needs Python 3 and pygame: `sudo apt install python3-pygame`, then `python3 abc123.py`.

There is no quit key yet (the parent menu comes later). Stop it with `pkill -f abc123.py` from another terminal or SSH.

## Checks

Both exit non-zero on failure and need no display:

- `python3 check_logic.py`: game logic, no pygame
- `python3 check_shell.py`: pygame shell, with real key and mouse events under SDL's dummy video and audio drivers
