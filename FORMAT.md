# Tutorial format (version 1)

A tutorial is a folder. Built-in tutorials are in `freecad/InteractiveTutorials/tutorials/`, your own in
`<FreeCAD user data>/InteractiveTutorials/tutorials/`.

```
my-tutorial/
  tutorial.json
  texts/en.md        one file per language (de.md, fr.md, ...)
  images/            pictures of the steps (PNG)
  start.FCStd        optional: the document a tutorial starts from (only a copy is ever opened)
```

## tutorial.json

```json
{
  "format": 1,
  "id": "first-sketch",
  "freecad": "26.3",
  "workbench": "PartDesignWorkbench",
  "start": null,
  "steps": [
    {"key": "welcome"},
    {"key": "body"}
  ]
}
```

- Pictures: `images/<id>_<key>.png`, e.g. `images/first-sketch_welcome.png` – unique over all tutorials, so a
  picture saved in the wrong folder can be found and moved (creator mode does that). A step can name another
  file with `"image": "images/other.png"`, or have none with `"image": false`.
- `"image_width": 60`: the step's picture takes 60 % of the panel's width (30 to 100, default 100), for a small
  picture such as an open list. Creator mode sets it with the picture buttons − / + at the top of the panel.
- More than one picture in a step: save the next ones as `images/<id>_<key>_2.png`, `_3.png` and so on. They
  are found by name and shown below the first one, with an arrow between (for example the closed list, then
  the open one). Or name them all: `"image": ["images/a.png", "images/b.png"]`.
- Creator mode lists the step's pictures: each can be replaced straight from the clipboard (e.g. the snipping
  tool) or by copying its name, deleted (into the recycle bin, the later ones move up) or moved up and down;
  "+ New picture" pastes the next one. Pictures saved in your own
  source folder (chosen there) or in the wrong lesson are moved where they belong on "Refresh".

- `freecad`: the version the tutorial was made (recorded) with.
- `workbench`: activated when the tutorial starts (optional).
- `topics`: the workbenches the tutorial is about, e.g. `["PartDesignWorkbench", "SketcherWorkbench"]`
  (optional; without it the start workbench counts). The list of tutorials filters by them.
- `tags`: short words for the list's search, in English and lower case, e.g. `["beginner", "sketch", "pad"]`
  (optional). The search also looks at the title and intro in the user's language, and at the commands the
  steps use: their names, the user's shortcuts and FreeCAD's default ones (`resources/default_shortcuts.json`,
  read from an unchanged FreeCAD 26.3). If that finds nothing, it searches all step texts in every language,
  then similar words (one letter off), and shows where it found them.
  `beginner`, `intermediate` and `advanced` are shown as the level.
- `after`: the id of the tutorial this one builds on (optional). The list shows it indented below that one,
  like code below an `if`, and the last step offers it under "Up next".
- `icon`: a FreeCAD command name such as `"PartDesign_Pad"` (its icon) or a picture file in the tutorial's
  folder such as `"icon.png"` (optional; else the icon of the first workbench in `topics`).
- `minutes`: how long it takes (optional; else estimated: 1 per step with a check, 1/2 without).
- `pictures`: the language FreeCAD shows in the pictures in `images/`, e.g. `"en"` (optional, default `en`).

A language counts as complete when every step has its text in `texts/<code>.md` and all its pictures in that
language. The list shows a speech bubble with the flags of the languages that have the texts, and a picture
symbol with the flags of the languages that have the pictures; an unfinished one with its count (e.g. 9/16).
A language with its text but without its pictures shows the English pictures in `images/` instead (only when
those are English). "Check tutorial" lists what each language misses, as a note.

Pictures in other languages go into `images/<code>/` with the same names, e.g. `images/de/first-sketch_circle.png`.
A picture shows FreeCAD's screen, so the one shown follows **FreeCAD's** language, not the language of the
tutorial's text: an English tutorial in a German FreeCAD shows the German pictures. A picture missing in
`images/<code>/` comes from `images/`. In creator mode new pictures are sorted into `images/` when FreeCAD
shows the language of `pictures`, else into `images/<code>/`; the creator row says which, and warns when the
text being written is in another language than FreeCAD shows.

The list also shows the user's progress (a tick when finished, "7/11" when started, kept only on this
computer) and the languages ("DE ✓ EN 9/11": steps with a text in that language file). In creator mode,
"Check tutorial" lists missing pictures and texts, unknown commands, unused pictures and broken references.
The ⚑ button in the panel opens "Report a problem": a window with a text to fill in (tutorial, step,
FreeCAD version and system are already in it) and to copy, and "Open forum" for the reply page of the
addon's forum thread. The window stays open, so the text can be copied again after signing in.
- `contact`: a forum thread of your own for these reports, its number or its address (optional).

"Save and exit" in the panel (user mode) saves a copy of the tutorial's document into
`<FreeCAD user data>/InteractiveTutorials/saved/` and notes the step, the view, the workbench and the object
being edited. The next start of that tutorial asks to go on there or to start over. If the tutorial changed
in between (another number of steps, another step at that place), it starts over. Finishing it removes the
saved state.
- `start`: a file in the folder, or `null` for an empty document. Every start opens a **new** document.
- `steps`: in order; `key` links a step to its texts. A missing picture shows a placeholder.
- No code in a tutorial. What a step waits for is data, too (`check`, below).

## check – when a step is done

A step with a `check` moves on by itself as soon as it is done (Next always works, too).
A step without one waits for Next. Values are tolerant (`"tolerance"`, default 0.5 mm).

| type | done when | example |
|---|---|---|
| `object` | an object of that type exists | `{"type": "object", "typeid": "PartDesign::Body"}` |
| `dialog_or_object` | a task dialog is open, or the object exists | `{"type": "dialog_or_object", "typeid": "Sketcher::SketchObject"}` |
| `sketch_started` | a sketch is being placed (attachment dialog open) or is placed; a cancelled, unplaced one does not count | `{"type": "sketch_started", "cmd": "PartDesign_NewSketch"}` |
| `sketch_plane` | a sketch lies on that plane (hint otherwise) | `{"type": "sketch_plane", "plane": "XY_Plane"}` |
| `geometry` | the sketch has such an element | `{"type": "geometry", "kind": "Circle"}` |
| `constraint` | a dimension of that value (radius x 2 counts for a diameter) | `{"type": "constraint", "kind": "Diameter", "value": 50}` |
| `sketch_closed` | a sketch exists and is no longer edited | `{"type": "sketch_closed"}` |
| `feature` | a feature with that value, after OK; `avoid` gives a hint for a wrong one | see `first-sketch` |

| `view_turn`, `view_move`, `view_zoom`, `view_changed` | the 3D view was turned / moved sideways / zoomed / changed at all | `{"type": "view_turn"}` |
| `view_standard` | the view jumped to a fixed view (front, top, ... isometric) | `{"type": "view_standard"}` |

## Including a lesson

A step can be another tutorial, by its id:

```json
{"include": "view-navigation", "ask": true}
```

Its steps come in at that place, with their own texts, pictures and checks (pictures stay in the lesson's folder).
With `"ask": true` a question comes first: **Show me** / **I know this** – the second one skips the whole lesson
(its picture is `images/<lesson id>_intro.png` of the lesson, its text the lesson's intro).
A step with `"alone": true` only appears when the lesson runs by itself. A lesson cannot include itself,
and lessons nest at most 3 deep.

## texts/<language>.md

```markdown
# Title of the tutorial

An optional intro (shown in the question before an included lesson).

## welcome | Title of the step
Text of the step. **Bold** works.
{cmd:PartDesign_Body} becomes the name FreeCAD shows for that command, in the user's language.
In the panel the command's icon comes in front of it, taken from the user's own FreeCAD.
{key:Std_ViewFitAll} becomes the keyboard shortcut the user has for that command.
{nav:turn}, {nav:move}, {nav:zoom}, {nav:name}, {nav:note} explain the user's own mouse navigation style.

## body | Create a body
...
```

A step missing in one language is taken from English, then German.

In creator mode, "Edit text" (at the top of the creator row) changes a step's title and text right in the
panel; it is saved in the language file of the tutorial language. While the editor is open, the rest of the
creator row is hidden. Below the text, "Insert a command" searches by name or shortcut ("gc" finds the circle)
and puts {cmd:...} (or, ticked, {key:...}) at the cursor.

## Recording a tutorial (creator mode)

In creator mode the list of tutorials has a column beside it, each action with its picture and a short
explanation for the selected tutorial: "New tutorial" (made next to it, then started), "Icon, workbenches, tags",
"Lessons", "Check tutorial", "Reset progress" (this one with its lessons, or all) and "Delete tutorial".
In the panel, "Check tutorial" is in the bottom row.

Step 0 is the introduction (key `welcome`, what the tutorial makes). It is optional: a new tutorial has none,
and in creator mode step 0 is then an empty place for it. "Edit text" there writes one; without a text users
never see it. Very small tutorials usually don't need one.

After "New tutorial", for each step: "Record step", do it in FreeCAD, "Save step". The step is put in after the
step shown (on step 0 it becomes the first step; inside an included lesson it goes after the whole lesson).
Going back does not change the model, so a step recorded in the middle starts from the model as it is now.
The new step gets a suggested check (what changed decides: a feature with its value, a sketch and its plane, a dimension,
an element, leaving the sketch, a new object, another workbench; only a click gives no check), a key, a title
and a text; the editor opens for the text. "Discard step" asks first, then throws away the step being
recorded, or else the last saved one, and undoes what was done in the document since it started.
"Lessons ..." shows all other tutorials with a tick: a new tick adds that one at the end ({"include": id}),
a removed tick takes it out, "Ask first" switches the question before it. "Delete tutorial ..." moves the
tutorial's folder into the recycle bin, after a question (and a warning if another tutorial includes it).
