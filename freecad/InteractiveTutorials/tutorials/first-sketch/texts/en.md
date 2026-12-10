# Your first sketch – a round base | Sketch

## welcome | Welcome
This panel guides you step by step. At the end there is a round base: **50 mm in diameter, 30 mm high**.

Too small or too large? Change the size at the top right of the panel (**S**, **M**, **L**).
A click on the picture shows it large, another click makes it small again.

Use **Next** and **Back** to move through the steps. The tutorial runs in a new document – your own files stay untouched.

## workbench | The Part Design workbench
FreeCAD has its own **workbench** with the right tools for each kind of task.
For solid parts this is **Part Design** – but right now **Part** is open.

1. At the top, click the list in the toolbar that shows **Part**.
2. Choose **Part Design** in it.

The toolbars change – now you see the tools for solid parts.

You see tabs instead of a list? Then click the tab **Part Design**.

## body | Create a body
Click {cmd:PartDesign_Body} at the top.

**Body** appears in the tree view on the left. It holds everything that belongs to your base.

## sketch | Create a sketch
Click {cmd:PartDesign_NewSketch}.

A **yellow area** appears: that is your new sketch. It has no place yet – the task panel says **Not attached**.

## plane | Choose the plane
Now the sketch gets its place. You see three planes: **XY** (blue, lying like the ground), **XZ** and **YZ** (standing).

Click the blue plane **XY** in the view – or **XY_Plane** under **Origin** in the tree on the left.
The task panel then shows the plane's name. Click **OK**.

The view turns to look down on your sketch.

## circle | Draw a circle
Choose {cmd:Sketcher_CreateCircle}.

Move the mouse to the middle, where the red and the green axis cross.
**Watch the small symbol at the mouse pointer:** when it appears, the point snaps exactly onto the centre. Only then click.

Such symbols always show what FreeCAD fixes when you click – here: "point on point". Without the symbol the circle is only roughly in the middle.

Move the mouse outwards and click once more. The size does not have to be right yet.

Clicked wrong? **Esc** cancels the tool, **Ctrl+Z** undoes what you drew (sometimes it takes twice until all of it is gone).

## diameter | Set the diameter
Now the circle gets an exact size.

Choose {cmd:Sketcher_Dimension} – remember **D** for dimension: this one tool sizes almost everything and works out by itself what is meant.

1. Click the circle's line – for a circle that becomes a diameter.
2. The dimension now follows the mouse: move it to a free spot and **click once more**. The dimension stays there.
3. Type **50 mm** and confirm with **Enter**.

Afterwards the tool is still active: **right-click** or **Esc** leaves it.

The circle now has a diameter of exactly 50 mm.

## close | Close the sketch
The sketch is done. Click **OK** in the task panel, or {cmd:Sketcher_LeaveSketch} at the top.

The view tilts back.

## pad | Pad
The sketch is still selected. Click {cmd:PartDesign_Pad}.

Careful: not {cmd:PartDesign_Pocket} – a pocket cuts material away instead of adding it.

The flat circle becomes a cylinder at once – still with the suggested length.

## length | Enter the length
The task panel now shows **Length**.

Type **30 mm** there and click **OK**.

**Tip:** Switch on the preview in the task panel (**Show preview overlay**). Then you see the new shape see-through over the part while you type – so you notice at once whether the length is right.

## done | Done
Your round base is ready: **50 mm wide, 30 mm high**.

The document stays open. Whether you save it is up to you: **File → Save As**.
