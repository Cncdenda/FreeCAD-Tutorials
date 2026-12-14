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

## The panel

- Width S, M or L, font size smaller or larger, text colours of your choice
- Save and exit at any step; the next start offers to go on from there
- A button to report a problem: a text to copy and the link to the forum
- Languages: as FreeCAD, or chosen in the list; flags show which languages a tutorial has
- The list can be searched by title, tag or command (e.g. "sketch" or "vf") and filtered by workbench

## Made with FreeCAD 26.3

Texts and pictures match FreeCAD 26.3. Other versions get a friendly hint; if something looks different,
please use FreeCAD 26.3.

## Use

Help menu → **Tutorials**

- **Click:** choose a tutorial and follow it.
- **Shift+click:** creator mode, for making and editing tutorials:
  - **New tutorial:** a name (the folder) and a title (what users see in the list)
  - **Record step:** do the step in FreeCAD, then **Save step**; the text is suggested and can be edited
    right in the panel, with a search for commands and shortcuts
  - Pictures per step: save them with your own screenshot tool, then click **Refresh**
  - Icon, workbenches and tags; other tutorials included as lessons; an optional introduction
  - **Check tutorial:** missing pictures and texts, unknown commands, gaps in the languages
  - **Reset progress**, **Delete tutorial** (into the recycle bin)

  In creator mode the steps do not move on by themselves. The file format: see [FORMAT.md](FORMAT.md).

## Install

Until the addon is listed in the Addon Manager: download this repository as ZIP and unpack it into
FreeCAD's `Mod` folder (Windows: `%APPDATA%\FreeCAD\v26-3\Mod\FreeCAD-Tutorials`), then restart FreeCAD.

## License

LGPL-2.1-or-later, see [LICENSE](LICENSE). © 2026 Daniel Parr

The language flags in `resources/flags` are from [flag-icons](https://github.com/lipis/flag-icons) by
Panayiotis Lipiridis, MIT License (see `resources/flags/LICENSE-flag-icons.txt`).
