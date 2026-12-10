# Deine erste Skizze – ein runder Sockel | Skizze

## welcome | Willkommen
Dieses Fenster führt dich Schritt für Schritt. Am Ende steht ein runder Sockel: **50 mm Durchmesser, 30 mm hoch**.

Zu klein oder zu groß? Oben rechts im Fenster wechselst du die Größe (**S**, **M**, **L**).
Ein Klick auf das Bild zeigt es groß, noch ein Klick macht es wieder klein.

Mit **Weiter** und **Zurück** blätterst du. Das Tutorial läuft in einem neuen Dokument – deine eigenen Dateien bleiben unberührt.

## workbench | Der Arbeitsbereich Part Design
FreeCAD hat für jede Aufgabe einen eigenen **Arbeitsbereich** mit passenden Werkzeugen.
Für feste Teile ist das **Part Design** – gerade ist aber **Part** offen.

1. Klicke oben in der Symbolleiste auf die Auswahlliste, in der **Part** steht.
2. Wähle darin **Part Design**.

Die Symbolleisten wechseln – jetzt siehst du die Werkzeuge für feste Teile.

Statt einer Liste siehst du Reiter? Dann klicke auf den Reiter **Part Design**.

## body | Einen Körper anlegen
Klicke oben auf {cmd:PartDesign_Body}.

Links in der Baumansicht erscheint **Body** (Körper). Er hält alles zusammen, was zu deinem Sockel gehört.

## sketch | Eine Skizze anlegen
Klicke auf {cmd:PartDesign_NewSketch}.

Eine **gelbe Fläche** erscheint: Das ist deine neue Skizze. Sie hat noch keinen Platz – im Aufgabenbereich steht **Not attached** (nicht angehängt).

## plane | Die Ebene wählen
Jetzt bekommt die Skizze ihren Platz. Du siehst drei Ebenen: **XY** (blau, liegend wie der Boden), **XZ** und **YZ** (stehend).

Klicke in der Ansicht auf die blaue Ebene **XY** – oder links im Baum unter **Origin** auf **XY_Plane**.
Im Aufgabenbereich steht dann der Name der Ebene. Klicke **OK**.

Die Ansicht dreht sich von oben auf deine Skizze.

## circle | Einen Kreis zeichnen
Wähle {cmd:Sketcher_CreateCircle}.

Fahre mit der Maus in die Mitte, wo sich die rote und die grüne Achse kreuzen.
**Achte auf das kleine Symbol am Mauszeiger:** Erscheint es, rastet der Punkt genau auf dem Mittelpunkt ein. Erst dann klicken.

Solche Symbole zeigen dir immer, was FreeCAD beim Klicken festmacht – hier: „Punkt liegt auf Punkt“. Ohne Symbol liegt der Kreis nur ungefähr in der Mitte.

Bewege die Maus nach außen und klicke noch einmal. Die Größe muss noch nicht stimmen.

Falsch geklickt? **Esc** bricht das Werkzeug ab, **Strg+Z** nimmt das Gezeichnete zurück (manchmal braucht es zweimal, bis alles weg ist).

## diameter | Den Durchmesser festlegen
Jetzt bekommt der Kreis eine genaue Größe.

Wähle {cmd:Sketcher_Dimension} – merk dir **D** wie Dimension: Dieses eine Werkzeug bemaßt fast alles und erkennt selbst, was gemeint ist.

1. Klicke auf die Kreislinie – beim Kreis wird daraus ein Durchmesser.
2. Das Maß hängt jetzt an der Maus: Bewege sie an eine freie Stelle und **klicke noch einmal**. Dort bleibt das Maß stehen.
3. Tippe **50 mm** ein und bestätige mit **Enter**.

Danach ist das Werkzeug noch aktiv: **Rechtsklick** oder **Esc** beendet es.

Der Kreis hat jetzt genau 50 mm Durchmesser.

## close | Die Skizze schließen
Die Skizze ist fertig. Klicke im Aufgabenbereich auf **OK** oder oben auf {cmd:Sketcher_LeaveSketch}.

Die Ansicht kippt wieder schräg.

## pad | Aufpolstern
Die Skizze ist noch gewählt. Klicke auf {cmd:PartDesign_Pad}.

Achtung: nicht {cmd:PartDesign_Pocket} – die Tasche schneidet Material weg, statt es aufzubauen.

Aus dem flachen Kreis wird sofort ein Zylinder – noch mit der vorgeschlagenen Länge.

## length | Die Länge eingeben
Im Aufgabenbereich steht jetzt **Länge**.

Tippe dort **30 mm** ein und klicke **OK**.

**Tipp:** Schalte im Aufgabenbereich die Vorschau ein (**Show preview overlay**). Dann siehst du die neue Form schon beim Tippen durchsichtig über dem Teil – so merkst du sofort, ob die Länge passt.

## done | Fertig
Dein runder Sockel steht: **50 mm breit, 30 mm hoch**.

Das Dokument bleibt offen. Ob du es speicherst, entscheidest du: **Datei → Speichern unter**.
