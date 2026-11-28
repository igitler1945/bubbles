[Uploading README.md…]()
# 🫧 Soap Bubbles — soap bubbles floating across your desktop

**🌐 Languages:** English · [Русский](README.ru.md)

A tiny Windows program: every so often, soap bubbles drift up from the bottom of your screen. Pop them with a click. Some bubbles have the icons of your own apps inside, and popping one launches that app.

A single file, standard-library Python only. No `pip install` needed.

<!-- Add a screenshot or GIF here: ![demo](demo.gif) -->

## Features

- 🫧 Bubbles rise from the bottom, sway side to side and shimmer. Some pop on their own along the way.
- 🖱️ Click a bubble to pop it with a little splash. The click doesn't leak through to the window underneath.
- 🚀 **App bubbles:** a bubble can hold the icon of an app from your folder. Pop it and the app launches.
- 🎈 **Empty bubbles** float among the others, just for popping for fun.
- 🔊 A soft popping sound, synthesized on the fly. Big bubbles pop lower, small ones higher.
- 🪟 The overlay is transparent and always on top, but stays out of your way: clicks that miss a bubble pass straight through.
- ⏱️ Bubbles arrive in small waves every 20–60 seconds (configurable).
- 🔁 Optional autostart with Windows.

## Requirements

- Windows 10 / 11
- [Python 3.8+](https://www.python.org/downloads/) with tkinter (included in the standard installer from python.org)

## Quick start

1. Download `bubbles.pyw`.
2. Double-click it. No console window will appear.
3. An `apps` folder is created next to the file. Drop shortcuts (`.lnk`) or `.exe`, `.url`, `.bat`, `.cmd` files into it. Their icons will show up inside the bubbles.
4. Press **Ctrl + Shift + Q** to quit.

The `apps` folder is rescanned with every new wave of bubbles, so you don't need to restart after adding shortcuts. If the folder is empty, you'll just get empty bubbles.

## Settings

All settings live at the top of `bubbles.pyw`, in the `НАСТРОЙКИ` (settings) block. Open the file in any text editor.

| Setting | Default | What it does |
|---|---|---|
| `APPS_FOLDER` | `apps` folder next to the file | Where to take apps for the bubbles from |
| `APP_EXT` | `.lnk .exe .url .bat .cmd` | Which files in the folder are used |
| `AUTOSTART` | `True` | Start together with Windows |
| `SOUND` | `True` | Popping sound |
| `VOLUME` | `0.35` | Sound volume, 0 to 1 |
| `INTERVAL_MIN` / `INTERVAL_MAX` | `20` / `60` | Pause between waves, in seconds |
| `BUBBLES_MIN` / `BUBBLES_MAX` | `6` / `14` | Bubbles per wave |
| `SIZE_MIN` / `SIZE_MAX` | `28` / `50` | Bubble radius, in px |
| `EMPTY_CHANCE` | `0.4` | Chance that a bubble is empty (no icon) |
| `EMPTY_SIZE_MIN` | `12` | Minimum radius of empty bubbles |
| `SPEED_MIN` / `SPEED_MAX` | `1.0` / `2.6` | Rising speed |
| `POP_CHANCE` | `0.3` | Chance that a bubble pops by itself before reaching the top |
| `FRAME_MS` | `16` | Frame time in ms (≈60 FPS) |

Example: want more bubbles, more often? Set `INTERVAL_MAX = 25` and `BUBBLES_MAX = 25`.

## Autostart

On launch the program adds itself to the current user's startup entries (registry key `HKCU\...\CurrentVersion\Run`, value `SoapBubbles`). No administrator rights needed.

- **To turn it off:** set `AUTOSTART = False` and run the program once. The entry is removed. You can also remove it manually in Task Manager → Startup.
- If you move or rename the file, run it once from its new location so the autostart entry gets updated.

## What it does to your system

For transparency, here is exactly what happens:

- Opens a transparent window covering your primary monitor.
- Installs a low-level mouse hook (`WH_MOUSE_LL`) so that clicks landing on a bubble are swallowed. All other clicks are left alone. It doesn't record or send anything anywhere.
- Reads file icons from the `apps` folder via `SHGetFileInfo`.
- Launches a file from `apps` only when you click its bubble.
- Writes a few short `.wav` files to `%TEMP%\soapbubbles_sounds`.
- Adds a startup entry for the current user (see above).
- Uses no network.

Some antivirus tools are wary of scripts that use mouse hooks. The source is a single readable file, so you can see for yourself what it does.

## Troubleshooting

- **Nothing shows up.** Give it up to a minute. The first wave starts right away, but the bubbles may still be at the bottom. If the screen stays empty, run `python bubbles.pyw` from a console to see errors (they are hidden in `.pyw` mode).
- **No icons.** Make sure the files are in the `apps` folder and have one of the supported extensions.
- **No sound.** Check that `SOUND = True` and that your system volume is up.
- **Quitting when the hotkey doesn't work:** Task Manager → `pythonw.exe` → End task.

## Limitations

- Windows only (uses WinAPI, `winreg`, `winsound`).
- Bubbles are shown on the primary monitor only.
- Icons are taken at 32×32 px.
- If you pop several bubbles in very quick succession, a new sound cuts off the previous one.

## License

[MIT](LICENSE) — do whatever you like with the code. (Add a `LICENSE` file if you choose this license.)
