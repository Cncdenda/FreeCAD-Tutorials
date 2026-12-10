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

- `freecad`: the version the tutorial was made (recorded) with.
- `workbench`: activated when the tutorial starts (optional).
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
{key:Std_ViewFitAll} becomes the keyboard shortcut the user has for that command.
{nav:turn}, {nav:move}, {nav:zoom}, {nav:name}, {nav:note} explain the user's own mouse navigation style.

## body | Create a body
...
```

A step missing in one language is taken from English, then German.
