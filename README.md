# lordzio-bot

An experimental Python helper for Lords.io that recognises screen templates for coins, mines, houses and units. It uses pixels, not a game API. Matching works with saved screenshots and does not send mouse input by default. The legacy templates may not match the current game or your display scale.

## Screenshots

Synthetic examples with fictional data.

![Synthetic test map with template matches for coins, a mine, houses and units](screenshots/template-matches.png)

![Synthetic terminal report listing matched templates and centre coordinates](screenshots/match-report.png)

## Setup

Use Python 3.10 or later. In the repository directory:

```sh
python -m venv .venv
```

Activate it (`source .venv/bin/activate` on bash/zsh, `.venv\Scripts\Activate.ps1` on PowerShell), then install the dependencies:

```sh
python -m pip install -r requirements.txt
```

Start with a screenshot from a local test. This does not need a display, game account or mouse access:

```sh
python bot.py --image screenshot.png
```

The output lists matched template names and their centre coordinates, or `No templates matched`. The PNG templates sit beside `bot.py`. Use `--templates /path/to/templates` for your own crops, keeping the filenames the same. Crop at the same pixel scale as the screenshot. The matcher does not adapt to scaling, rotation or changed artwork.

## Desktop smoke test

```sh
python bot.py
python bot.py --region 100 150 800 600 --steps 3
```

The first command inspects the primary screen once. The second inspects the given rectangle three times. Neither moves the pointer. Use an X11 session or supported Pillow screenshot backend on Linux; on macOS grant Screen Recording permission if prompted. A supported primary display and matching capture scale are required. Errors instead of matches usually mean missing display permissions, an unsupported capture environment or incorrectly sized templates.

For a local environment where automation is permitted (Linux mouse control requires X11 and Python Tk), optionally add `--control` and provide a region. Adjust the example region to match your local test window:

```sh
python bot.py --control --region 100 150 800 600 --steps 10
```

There is a three-second countdown before mouse input. Ctrl+C or moving the pointer to a primary-screen corner stops it. A run is capped at 300 frames. Keep the test window visible and fixed: the script does not verify the focused window. It picks at most one input per frame and checks a new screenshot before placing a mine or house. Real game compatibility has not been verified.

## Architecture

```mermaid
flowchart LR
    Screen[Desktop frame or saved screenshot] --> Match[Template matching]
    Templates[PNG crops] --> Match
    Match --> Planner[Control mode]
    Planner --> Input[Move or click]
    Match --> Report[Print matching coordinates]
```

## Setup at a glance

```mermaid
flowchart TD
    Repo[Clone the repo] --> Python[Install Python dependencies]
    Python --> Offline[Inspect a saved screenshot]
    Offline --> Desktop[Optional desktop scan without mouse control]
    Desktop --> Control[Optional bounded control in a local test window]
```

## Tests

```sh
python -m unittest -v
```

The tests use synthetic images and fake matches. They do not require a graphical session or play the live game.
