# lordzio-bot

A Python desktop helper that matches small images on the primary screen. The original actions are moving towards coins, building mines and houses, creating units, and responding to respawn and out-of-bounds prompts. It does not log into a game, call its APIs, or run as a server.

## Try screen matching first

Use Python 3.10 or later and a graphical desktop supported by PyAutoGUI. On Linux, use X11 and install Tk and a screenshot utility (`sudo apt install python3-tk scrot` on Debian or Ubuntu). macOS may require Screen Recording permission for matching and Accessibility permission for mouse control.

```sh
python -m venv .venv
# Activate .venv for your shell, then:
python -m pip install -r requirements.txt
python bot.py
```

Without flags, the script scans once and sends no mouse input. The included templates are from the original game UI: if the game looks different at your resolution, scaling, or zoom, the matches may fail. The current live game UI has not been verified.

Only use mouse control in a local or otherwise permitted test session. The script reads the whole primary screen and cannot tell which window is active. Close unrelated windows first. A bounded test is `python bot.py --control --steps 10`; mouse control starts after three seconds. Use Ctrl+C or move the pointer to a screen corner to stop.

## Offline tests

```sh
python -m unittest -v test_bot
```

The tests use a fake desktop and never click anything on your computer.
