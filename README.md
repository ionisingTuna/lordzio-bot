# lordzio-bot

A bot to perform the following functions:

- Locate coins and take them.
- Locate ore and build mines on them.
- Build houses periodically
- Build units periodically

## Architecture

```mermaid
flowchart LR
    Screen[Game window on the desktop] --> Match[PyAutoGUI image matching]
    Assets[PNG templates in this repository] --> Match
    Match --> Loop[Decision loop in bot.py]
    Loop --> Input[Mouse movement and clicks]
    Input --> Screen
```

## Setup at a glance

```mermaid
flowchart TD
    Repo[Open a checkout on a graphical desktop] --> Python[Install Python and PyAutoGUI]
    Python --> Assets[Keep the PNG templates beside bot.py]
    Assets --> Game[Open the supported game window]
    Game --> Run[Run bot.py from the checkout]
```

The script uses screen images and desktop input rather than a game API. It needs a matching visible game layout, takes over the pointer, and loops until stopped. No supported Python version or dependency lockfile is recorded here.
