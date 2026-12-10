# Interactive tutorials for FreeCAD

Step-by-step tutorials inside FreeCAD for beginners: a panel on the right shows each step with text and a picture,
checks by itself whether the step is done, moves on, and gives a friendly hint when something else was chosen.
Every lesson starts in a new document, so your own files are never touched. Works offline – no AI service, no account needed.

> **Status: early development.** Two tutorials so far, in English and German.

## Tutorials

- **Your first sketch – a round base:** workbench, body, sketch, circle, diameter, pad (50 mm × 30 mm).
  Includes the lesson below, which you can skip if you know it.
- **Moving the view:** fit all, turn, move, zoom and fixed views – explained for your own mouse
  navigation style (Blender, CAD, Gesture, …).

Each step checks itself: when it is done, the tutorial moves on. Chose something else? A hint says what
was meant. Undone a step (Ctrl+Z, Cancel)? The tutorial goes back with you. Command names and keyboard
shortcuts are taken from your own FreeCAD.

## Made with FreeCAD 26.3

Texts and pictures match FreeCAD 26.3. Other versions get a friendly hint; if something looks different,
please use FreeCAD 26.3.

## Use

Help menu → **Tutorials**

- **Click:** choose a tutorial and follow it.
- **Shift+click:** creator mode – steps do not move on by themselves, and pictures for each step can be taken
  (button with a delay for open menus, or **F12** at once). Writing your own tutorials: see [FORMAT.md](FORMAT.md).

## Install

Until the addon is listed in the Addon Manager: download this repository as ZIP and unpack it into
FreeCAD's `Mod` folder (Windows: `%APPDATA%\FreeCAD\v26-3\Mod\FreeCAD-Tutorials`), then restart FreeCAD.

## License

LGPL-2.1-or-later, see [LICENSE](LICENSE). © 2026 Daniel Parr
