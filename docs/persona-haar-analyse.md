# PERSONA – Technische Analyse des Haarsystems (4.12.2026)

Ursachenanalyse vor jeder weiteren Umsetzung. In diesem Schritt wurde kein Code geändert.

Bild: `docs/bilder/haar-analyse-2026-12-04/heute.png`, Stand `main` b6b0582, Mann mit short02 und Vollbart. Es zeigt
sechs Ansichten:

- vorn, Haaransatz und Oberkopf;
- Bart nah;
- nur die Karten, ohne Haarform und Kopfhaut;
- nur Haarform und Kopfhaut, ohne Karten.

**Kurzurteil**: Haarkarten als Verfahren sind für die gewünschte Qualität geeignet; damit arbeiten auch heutige
Spiele dieser Klasse. Die *heutige Grundlage* ist es nicht:

- **Form**: Fast jede Eigenschaft der Frisur stammt aus der niedrig aufgelösten Haarform von MakeHuman:
  - die Umrisslinie;
  - der Haaransatz;
  - die Kämmrichtung;
  - die Deckung;
  - die sichtbare Unterlage.
- **Karten**: Sie sind zu breit, liegen zu flach und zu dünn über dieser Form, und ihre Textur ist nicht aus echten
  Strähnen entstanden.

Verbesserungen an Shader, Atlas oder Groom können das nicht beheben, weil die Form vorgegeben bleibt. Nötig ist ein
eigener Groom, also eine Beschreibung der Haare selbst, unabhängig von MakeHuman. Aus ihm werden Karten und
Texturen erzeugt.

---

## 1. Aktuelle Architektur

| Baustein | Ort | Was er tut |
|---|---|---|
| Haarform | MakeHuman-Proxy `hair/<frisur>.mhclo` (CC0), angepasst über `mb.passe_proxy` (`werkzeuge/haar_karten.py` ab Z. 620) | Niedrig aufgelöste Haube (wenige hundert Dreiecke) mit gemalter Haartextur und Alpha. Grundlage für alles Weitere. |
| Kämmrichtung | `flussfeld` (Z. 64) | Die Richtung je Dreieck ist die Ableitung der Lage nach der Bildhöhe der **UV der MakeHuman-Textur**, über Nachbarn geglättet. |
| Haargrenze, Dichte | `haargrenze` (Z. 226) | Eine Kopfecke gilt als „bedeckt“, wenn die Haarform weniger als 4,5 cm entfernt ist und ihre Textur deckt, abzüglich der Gesichts- und Stirnsperre (Z. 610–612: Ebene 2 cm über den Brauen). Dazu ±4 mm Rauschen und 12 mm weicher Dichteverlauf. |
| Leithaare | `Kamm` (Z. 124), `wachse` (Z. 181) | 420 (kurz) bzw. 380 (lang) Leithaare wachsen in Kämmrichtung über die Haarform; dazu Richtungsrauschen von 7°. |
| Füll- und Lückensträhnen | `fuellstraehnen` (Z. 274), `luecken_fuellen` (Z. 359) | Bei short02 entstehen 798 Strähnen: gemischt aus 2–3 Leithaaren, zur Spitze gebündelt, dazu Strähnen über unbedeckten Stellen. |
| Karten | `karten_einer_frisur` (Z. 435), Lagen `LAGEN` (Z. 32) | Drei Lagen, 1,5 / 4,0 / 6,5 mm über der **Haarform**, je **26–38 / 14–24 / 10–18 mm breit**, 8 Glieder, Normale = Normale der Haarform. short02: 2 095 Karten (299 davon Flaum), rund 54 000 Ecken und 62 000 Dreiecke. |
| Atlas | `werkzeuge/haar_atlas.py` | 4096², 8 Spalten × 3 Reihen; jede Zelle zeigt prozedural gezeichnete Haarbüschel (1–1,9 px dick), keine aus einem echten Groom gebackene Textur. |
| Unterlage | Shader `haar_unterlage.gdshader`, im Spiel immer dabei (`figur.gd` Z. 761) | Die Haarform wird **deckend** gezeichnet (Schnitt bei Alpha 0,2), mit ihrer eigenen Strähnentextur. Sie ist 5 mm von der Kamera weg versetzt (`zurueck`). |
| Kopfhaut | `haar_karten.py` Z. 740–770, Material `bartschatten_material` | Kopie der Hautdreiecke 0,3 mm über der Haut, in der Haarfarbe getönt (Eckfarbe), zur Kamera um 2 mm versetzt (`haar_bartschatten.gdshader`). |
| Karten-Shader | `haar_karten_kern.gdshaderinc` | Schnitt bei Alpha 0,35 und ein weicher Saum als zweiter Durchgang. Licht: Marschner-Näherung (R/TT/TRT), Selbstschatten aus vorgebackener Tiefe, Streulicht. |
| Bart | `haar_karten.py` Z. 785–840, `BART_LAGEN` (Z. 262) | Wurzeln aus der Bartmaske der MakeHuman-Hauttextur (`mb.bearbeite_haut`). Je Haar ein Leithaar von 12–24 mm (voll); Karten **2,2–3,6 mm breit**. Vollbart: 3 051 Haare, 6 723 Karten, rund 121 000 Ecken. Dazu der Bartschatten als getönte Hautschicht. |
| Laufzeit | `persona_bau.gd` (Materialien, Z. 201ff.), Engine `koerper.cpp` (Anhänge an Körperdreiecke gebunden, Gewichte) | Daten fertig gebacken in `haar.bin.gz` (37 MB, 33 Frisuren); zur Laufzeit wird nur gebunden und verformt. |
| Physik | Engine `HaarStraenge` (`src/stoff/haar_straenge.cpp`) | Bewegt die Leithaare; die Karten folgen über CUSTOM0. Dazu ein Versuchs-Renderer für Einzelhaare als Bänder (`haar_straenge.gdshader`, nur mit `HAAR_AN=1`). |
| Gestaltung | `figur.gd` `persona_werte` (Z. 737) | Frisur als Name aus 4 Männer- und 5 Frauenfrisuren, Haarfarbe RGB (ab 45 Jahren ergrauend), Bart „voll“ oder „kurz“. **Keine** Werte für Länge, Haaransatz, Dichte, Scheitel oder Bartform. |

## 2. Schwachstellen und Ursachen der sichtbaren Probleme

### 2.1 „Geschlossene künstliche Haarkappe“

- **Modellierung (Hauptursache)**: Form und Umriss der Frisur sind die der MakeHuman-Haube. Im Bild „nur Haarform“
  sieht man sie: eine glatte, eckige Kappe mit gerade abgeschnittenem Pony. Alle Karten liegen in festem Abstand von
  1,5 bis 6,5 mm auf dieser Hülle (`LAGEN`, Z. 32–36). Das Haar ist also nur 6,5 mm dick und folgt jeder Kante der
  Haube. Echtes kurzes Männerhaar steht 1–3 cm vom Kopf ab, ist am Oberkopf voluminöser als an den Seiten und hat
  keine Hüllfläche.
- **Geometrie**: Die Haarform selbst wird im Spiel weiterhin deckend gezeichnet (`figur.gd` Z. 761, Schnitt bei 0,2 in
  `haar_unterlage.gdshader`). Jede Lücke zwischen den Karten zeigt deshalb die dunkle Kappe statt Kopfhaut und
  tieferes Haar. Der Plan von Phase 1 („die Hülle wird zur Kopfhaut-Tönung, nicht mehr zur sichtbaren Kappe“) ist
  nicht umgesetzt: Die Hülle ist nur dunkler geworden.
- **Beleuchtung**: Jede Karte übernimmt die Normale der Haarform (Z. 510–511 in `karten_einer_frisur`). Benachbarte
  Karten haben also dieselbe Normale, und das Licht verläuft über den Kopf wie über eine glatte Kugel. Echte Haare
  sind Zylinder in vielen Richtungen. Ihre Helligkeit wechselt von Strähne zu Strähne, nicht in einem großen Verlauf.

### 2.2 Unnatürlicher, teilweise gezackter Haaransatz

- **Verteilung**: Die Haargrenze ist *abgeleitet*: Kopfhaut gilt dort als bedeckt, wo die MakeHuman-Haube nah ist und
  ihre Textur deckt (`haargrenze`, Z. 236–238). Entschieden wird je **Ecke des Grundkörpers**, und diese Ecken liegen
  am Kopf 5–8 mm auseinander. Die Grenze folgt deshalb Dreieckskanten des Körpers und der Haube (gezackt). Die
  ±4 mm Rauschen machen sie unruhig, aber nicht anatomisch. Geheimratsecken, Schläfenbogen, Koteletten und
  Nackenlinie kommen nur vor, wenn die Haube sie zufällig hat.
- **Modellierung (Hauptursache)**: Die Haare werden von hinten nach vorn gekämmt (Flussfeld der MakeHuman-UV). An der
  Stirn kommen deshalb die **Spitzen** der Strähnen an, nicht ihre Wurzeln. Die Stirnsperre (Z. 612, waagerechte
  Ebene 2 cm über den Brauen) schneidet sie ab, und Reste unter 2,5 cm entfallen (`MINDEST_STRAEHNE`). Im Bild „vorn“
  bleiben dunkle, spitze Büschel auf der Stirn. Am echten Haaransatz liegen **Wurzeln**: sehr feine, kurze,
  helle Haare, deren Dichte über 5–15 mm zunimmt und die aus der Haut *herauswachsen*.
- **Kopfhaut**: Die Kopfhaut ist ein flacher Farbschleier (Eckfarbe, 0,3 mm über der Haut), keine Hautinformation. Es
  gibt keine Haarwurzeln, keine Follikelpunkte und keinen Übergang im Hautshader selbst.

### 2.3 Strähnenstruktur zu grob und gleichmäßig

- **Geometrie**: Die Karten der inneren Lage sind 2,6–3,8 cm breit, die der mittleren 1,4–2,4 cm. Bei kurzem Haar
  sind Strähnen 3–8 mm breit. Eine Karte zeigt daher einen ganzen Fächer paralleler Haare, und ihre Ränder
  zeichnen sich als Rechtecke ab (Bild „Haaransatz“, „Oberkopf“).
- **Verteilung**: Alle Strähnen folgen *einem* glatten Flussfeld und laufen in drei gleichen Lagen übereinander. Das
  Richtungsrauschen (7°) und die Mischung aus 2–3 Leithaaren glätten zusätzlich. Echte Frisuren haben einen Wirbel,
  Gegenläufe, Strähnen, die sich teilen und kreuzen, und unterschiedliche Längen.
- **Material**: Der Atlas zeichnet die Büschel prozedural (8 Arten). Er ist nicht aus einem Groom gebacken. Deckung,
  Richtung je Pixel und Tiefe entsprechen also nicht der Geometrie, auf der die Textur liegt. Dieselben 8 Zellen
  wiederholen sich auf Tausenden von Karten.

### 2.4 Zu wenig Tiefenwirkung

- **Geometrie**: Drei Lagen in 6,5 mm, darunter die deckende Haube (2.1), ergeben keine Parallaxe. Man sieht nicht
  *ins* Haar.
- **Beleuchtung**: Die Selbstverschattung ist je Ecke vorgebacken (Tiefe in `CUSTOM0.w`) und kennt keine
  Lichtrichtung. Godot bietet für Haar keine Deep Opacity Maps, und die Schattenkarte sieht nur die Karten mit hartem
  Alpha-Schnitt.
- **Grenze des Verfahrens**: Ohne reihenfolgeunabhängige Transparenz (Godot Forward+ sortiert nur je Objekt) muss
  Haar mit Alpha-Schnitt plus Saum oder gestreutem Alpha arbeiten. Mit 2× MSAA werden feine Haare zu Stufen.

### 2.5 Künstlicher, übermäßiger Glanz

- **Shader**: In 2.6 habe ich `glanz_r` auf 2,5 gesetzt, um die Dunkelheit der ersten Fassung auszugleichen. Die
  R-Keule ist schmal (`haar_rauheit` 0,32, also β ≈ 0,10). Weil alle Karten einer Gegend dieselbe Normale haben (2.1),
  liegt der Glanz als zusammenhängendes Band über vielen Karten (graue Glanzstreifen im Bild „Oberkopf“). Bei echtem
  Haar zerfällt er in viele kleine Lichter.
- **Material**: Zusätzlich setzt der Shader `SPECULAR = glanz` (Z. 71). Godot rechnet damit trotz eigener
  `light()`-Funktion Umgebungsreflexionen (Himmel) mit Rauheit 0,75, ein grauer Schleier über dunklem Haar. Im
  Spiel mit Himmel stärker als in der Probe mit fester Umgebungsfarbe. Das ist noch nicht gemessen und gehört in die
  Abnahme.
- **Atlas**: Der Glanz hängt an `faser_hell²` (Helligkeit des Atlas). Helle Atlashaare glänzen, dunkle nicht.
  Daraus entsteht ein Muster der 8 Atlaszellen, nicht der Geometrie.

### 2.6 Bart aus einzelnen Spitzen

- **Geometrie (Hauptursache)**: Jedes Barthaar ist eine eigene Karte von 2,2–3,6 mm Breite und 12–24 mm Länge
  (`BART_LAGEN`, Z. 262). Auf ihr liegt eine ganze Atlaszelle mit vielen Haaren, zur Spitze verjüngt (`spitze`) und
  zur Wurzel schmal (`wurzel=0.5`). Jede Karte wird so zu einem spitzen Dreieck aus mehreren Haaren, im Bild „Bart
  nah“ deutlich. Ein echtes Barthaar ist 0,1–0,15 mm dick. Ein Bart besteht aus tausenden einzelnen Haaren und einer
  dichten Masse.
- **Verteilung**: 3 051 Wurzeln auf rund 150 cm² Bartfläche sind etwa 20 je cm². Echter Bart hat 50–150 je cm². Die
  Lücken füllt der Bartschatten als flache Tönung. Die Bereiche Schnurrbart, Kinn, Wange und Hals unterscheiden sich
  nur über einfache Regeln für Länge und Richtung (Z. 805–815), nicht über eigene Wuchsfelder.
- **Modellierung**: Die Bartfläche stammt aus der Maske der MakeHuman-Hauttextur (`mb.bearbeite_haut`). Ihre
  Oberkante an der Wange ist eine weiche Maskenkante, keine Wuchslinie. Kurzer Bart und Stoppeln gibt es nicht als
  Hautdetail.

### 2.7 Übergänge Haar – Kopfhaut – Gesicht

- **Kopfhaut**: Es gibt drei Schichten (Haut, Kopfhaut-Schleier, deckende Haube) mit Versatz zur Kamera von +2 mm
  bzw. −5 mm, damit sie sich nicht gegenseitig zerstückeln. Solche Versätze sind ein Notbehelf; an Ohren und
  Umrissen erzeugen sie Fehler. Die Fläche am Hals in 2.5b war ein solcher Fall.
- **Gesicht**: Die Sperren für Gesicht und Stirn (Z. 610–612) sind achsparallele Grenzen, keine Haarlinie.

### 2.8 Gestaltung

Frisuren sind fertig gebackene Stücke, je Name eines. Länge, Haaransatz (Alter, Geheimratsecken), Dichte, Scheitel
und Bartform lassen sich nicht einstellen, ohne das Bauskript neu laufen zu lassen. Das liegt am Verfahren: Aus einer
fremden Haube abgeleitete Haare lassen sich nicht sinnvoll parametrieren.

### 2.9 Zuordnung der Ursachen

| Problem | Geometrie | Material/Shader | Verteilung | Modellierung | Licht | Verfahrensgrenze |
|---|---|---|---|---|---|---|
| Haarkappe | deckende Haube, 6,5 mm Volumen | – | – | **Form = MakeHuman-Haube** | eine Normale je Gegend | – |
| Haaransatz | – | Kopfhaut nur Schleier | **Grenze aus Haube und Körperecken** | **Spitzen statt Wurzeln an der Stirn** | – | – |
| Grobe Strähnen | **Karten 1,4–3,8 cm breit** | Atlas nicht gebacken, 8 Arten | ein glattes Flussfeld | – | – | – |
| Wenig Tiefe | 3 Lagen, Haube darunter | Alpha-Schnitt | – | – | Schatten ohne Lichtrichtung | keine OIT, keine Deep Opacity |
| Glanz | – | `glanz_r` 2,5, `SPECULAR` | – | – | **Glanzband über gleiche Normalen** | – |
| Bartspitzen | **eine breite Karte je Haar** | Atlaszelle auf 3 mm | zu wenige Haare | Maske statt Wuchsfelder | – | – |

---

## 3. Vergleich der Verfahren

Bewertet für eine kurze Männerfrisur in diesem Spiel: viele NPCs, Godot 4 Forward+, C++-Module in
`custodum-engine`.

| Verfahren | Bildqualität nah | Leistung | Gestaltbarkeit | Einbindung | Urteil |
|---|---|---|---|---|---|
| **A Karten wie heute, verbessert** (Shader, Atlas, Groom-Feinheiten) | begrenzt: Kappe, Ansatz und Umriss bleiben die der Haube | gut | schlecht (je Frisur gebacken) | vorhanden | **ungeeignet** als Grundlage; die letzten Schritte zeigen die Grenze |
| **B Karten aus eigenem Groom** (Strähnen erzeugen, zu schmalen Büschelkarten bündeln, Texturen aus den echten Strähnen backen) | hoch; Industriestandard für Spiele dieser Klasse | gut (5–8 k Karten je Kopf) | gut, wenn der Groom aus Werten entsteht | Bauskript neu, Laufzeit und Bindung bleiben | **empfohlen** als Hauptverfahren |
| **C Echte Strähnengeometrie** (20–60 k Haare als Bänder, wie UE Groom, TressFX, Frostbite) | am höchsten, wenn Kantenglättung und Sortierung stimmen | teuer: 0,5–1 Mio. Dreiecke je Kopf; in Godot ohne Rasterung unter Pixelbreite flimmernd, braucht TAA | sehr gut | Versuch vorhanden (`HaarStraenge`, `HAAR_AN`); Rendern unter Godot ist das Risiko | nur für Spieler und Nahaufnahmen, später |
| **D Hybrid**: B als Masse, Einzelhaare (C) nur an Haaransatz, Umriss und Abstehern, Haardetail in der Kopfhaut | höchster Nutzen je Kosten: die auffälligen Stellen (Ansatz, Umriss) bekommen echte Haare | B plus rund 2–5 k Bänder | gut | B plus vorhandener Bandrenderer | **empfohlen** als Ausbau nach der Referenz |
| **E Schalen (Shells/Fins)** für sehr kurzes Haar und Stoppeln | gut bis 1 cm (Stoppeln, Kurzbart, Nacken) | günstig | gut (Dichtekarte) | neuer Shader | **empfohlen für Stoppeln und Kurzbart**, nicht für 3–6 cm |
| **F Volumen** (Dichtegitter, Raymarching) | weich, aber ohne Einzelhaare | teuer, passt nicht zu Forward+ | – | – | nein |
| **G Prozedurale Erzeugung** zur Laufzeit in C++ (Groom aus Werten) | wie B | Erzeugen beim Figurenbau: Ziel < 20 ms je Figur | **am besten**: Länge, Ansatz, Dichte, Scheitel als Werte | neues Modul `persona/groom` | **Ziel** nach der Referenz; erst offline in Python klären, dann übertragen |

Schluss: Das Darstellungsverfahren „Karten“ ist nicht die Grenze. Die Grenze ist die *Quelle*: Die Karten entstehen
aus einer fremden Haube statt aus einer Beschreibung echter Haare.

---

## 4. Empfohlene Architektur

```
Groom (Daten, unabhängig von MakeHuman)
  Kopfhaut-Parametrierung: Haut-UV des Grundkörpers (Kopf)
  Karten auf der Kopfhaut (UV-Raum, z. B. 512²):
    Dichte (Haaransatz anatomisch: Stirnbogen, Schläfen, Koteletten, Nacken; Werte für Geheimratsecken, Alter)
    Länge (Oberkopf, Seiten, Nacken; Schnitt)
    Richtung (Wirbel als Quelle, Scheitel, Stirn nach vorn/oben; Wuchswinkel zur Haut)
    Büschel (Größe, Zug zur Spitze), Wellen/Krause
  → Strähnen: 30–60 k Kurven (Wurzel auf der Haut, 8–16 Punkte), mit Kollision gegen den Kopf
        │
        ├── Karten (Hauptverfahren): Strähnen zu Büscheln gebündelt (4–8 mm), je Büschel eine Karte,
        │   ihre Textur aus den echten Strähnen gerastert (Deckung, Richtung, Tiefe, Wurzel/Spitze, ID)
        ├── Einzelhaare (Hybrid, später): Ansatz, Umriss, Abstehhaare als Bänder
        ├── Kopfhaut im Hautshader: Wurzeldichte und Follikel aus derselben Dichtekarte
        └── Leithaare (Physik, später): eine Auswahl der Strähnen
```

Grundsätze:

- **Eine Quelle**: Karten, Einzelhaare, Kopfhaut und später die Physik entstehen aus demselben Groom. Die
  MakeHuman-Haube und `haar_unterlage` entfallen für die neue Frisur.
- **Wachsen statt Abschneiden**: Haare wachsen aus der Haut in ihre Richtung. Die Haargrenze ist eine
  Dichtekarte, keine Sperrebene. An der Stirn liegen Wurzeln, nicht Spitzen.
- **Volumen aus Wuchswinkel und Länge**: Haar steht im Wuchswinkel ab und legt sich unter seinem Gewicht und gegen
  die Nachbarn. Kein fester Abstand zu einer Hülle.
- **Normalen je Karte** aus der Strähne (quer zur Faser, zur Außenseite des Büschels), nicht von einer Hülle.
- **Kopfhaut im Hautmaterial** statt einer versetzten Zusatzschicht (keine Kameraversätze).
- **Bart als eigener Groom**: eigene Regionen (Schnurrbart, Kinn, Wangen, Hals) mit eigenen Wuchsfeldern; dazu
  Stoppeln und Kurzbart als Schalen oder im Hautshader, Vollbart als feine Büschelkarten bzw. Einzelhaare.
- **Engine**: zuerst offline (Python, wie heute), um das Bild zu klären. Danach der Groom aus Werten als C++-Modul
  (`custodum-engine`, `persona/groom`), modular und nicht an dieses Spiel gebunden. Bindung, Verformung und Gewichte
  bleiben wie heute (`koerper.cpp`).

---

## 5. Umsetzungsschritte (erste Referenz: eine kurze, natürliche Männerfrisur)

Ohne Haarphysik und ohne EDEN. Kopfhaar und Gesichtsbehaarung getrennt.

### Kopfhaar

| Schritt | Inhalt | Ergebnis, Prüfung |
|---|---|---|
| K1 Referenz festlegen | Kurzer Schnitt, 2–5 cm (Oberkopf 4–5, Seiten 2–3, Nacken 1–2 cm), Wirbel am Hinterkopf, Stirn leicht nach vorn. Freie Fotovorlagen (CC0) von vorn, seitlich, hinten, Haaransatz nah sammeln (Quellen in `QUELLEN.md`) | Vorlagenblatt; Maße als Zahlen |
| K2 Kopfhaut-Parametrierung und Karten | Haut-UV des Kopfes; Dichte-, Längen- und Richtungskarte (Wirbel, Wuchswinkel 20–40° zur Haut); Haaransatz als Kurve mit Verlauf 5–15 mm, Schläfen, Koteletten, Nacken | Bild der Karten auf dem Kopf; Haaransatz als Linie ohne Zacken (Abtastung < 1 mm) |
| K3 Strähnen | 30–60 k Kurven aus den Karten; Kollision mit dem Kopf; Büschelbildung (Clumping) mit wechselnder Stärke; Längen gestaffelt | Probe als Linienbild (Einzelhaare, ohne Karten): Form, Volumen 1–3 cm, Umriss |
| K4 Karten aus Strähnen | Strähnen zu Büscheln (4–8 mm) bündeln, je Büschel eine Karte entlang der Mittelkurve; Texturen je Büschelart aus den echten Strähnen rastern (Deckung, Richtung, Tiefe, Wurzel/Spitze) | 5–8 k Karten; Bild nah, Bild 3 m |
| K5 Kopfhaut im Hautshader | Wurzeldichte und feine Follikel aus der Dichtekarte im Hautmaterial; kein Zusatz-Mesh, keine Haube | Haaransatz nah ohne Kante; keine Kameraversätze |
| K6 Shader | Normale je Karte aus der Strähne; Marschner neu abgestimmt (R schwächer und breiter, `SPECULAR` für Haar auf Umgebungsglanz geprüft); Alpha: Vergleich Schnitt + Saum gegen gestreutes Alpha + TAA an der neuen Frisur | Lichtsatz wie 2.6 (Sonne, Gegenlicht, bedeckt, Fackel; 5 Farben) |
| K7 Einbinden | Neue Frisur als zusätzliches Stück neben den alten (Name z. B. `haare/kurz_natur`), alte unverändert | Tests grün; Entwickler-Abnahme im Spiel |

### Gesichtsbehaarung (nach K4, eigener Strang)

| Schritt | Inhalt | Ergebnis, Prüfung |
|---|---|---|
| B1 Regionen und Wuchsfelder | Schnurrbart (nach außen unten), Kinn (unten), Wangen (unten, flach), Hals (nach oben zum Kinn), Oberkante der Wange als Wuchslinie | Karten auf dem Gesicht |
| B2 Stoppeln und Kurzbart | Dichte 50–150 Haare je cm²; Stoppeln (0,5–3 mm) als Hautdetail bzw. Schalen | Nahbild Wange; kein Farbschleier |
| B3 Vollbart | Einzelhaare (0,1 mm) als feine Büschelkarten bzw. Bänder, 15–40 k Haare, Längen 1–4 cm, Kräuselung | Bild nah, seitlich; keine Spitzen-Dreiecke |

Danach, gesondert freizugeben: Groom aus Werten in C++ (Gestaltung: Länge, Haaransatz, Dichte, Scheitel), weitere
Frisuren, Einzelhaare an Ansatz und Umriss, Physik auf Leithaaren aus dem Groom, EDEN.

---

## 6. Erwartete Leistung

Die Zahlen sind aus den Kartenzahlen gerechnet. Zeiten aus Lavapipe taugen nur als Verhältnis; die GPU-Zeit muss
auf dem Rechner des Entwicklers gemessen werden (SCOPE).

| | heute (short02 + Vollbart) | Referenz (Plan) |
|---|---|---|
| Kopfhaar | 2 095 Karten, ca. 54 k Ecken, 62 k Dreiecke, 2 Durchgänge (Kern + Saum), dazu Haube und Kopfhaut | 5–8 k Karten zu 2 × 9 Ecken: ca. 90–145 k Ecken, 80–130 k Dreiecke; keine Haube, keine Kopfhautschicht |
| Bart (voll) | 6 723 Karten, ca. 121 k Ecken | Ziel ≤ 120 k Ecken (Büschelkarten statt Karte je Haar) plus Hautdetail |
| Speicher | 37 MB für 33 Frisuren | eine Frisur etwa 3–5 MB Geometrie, Büscheltexturen 4096² BC7 (~16 MB) |
| GPU nah (1080p) | nicht auf echter GPU gemessen; Lavapipe: Saum +35 % | Ziel ≤ 1,0 ms Kopfhaar + 0,5 ms Bart je Kopf nah; Ferne über bestehende Abstufung (`_fern`) |
| Bauzeit offline | ~5 min für alle Frisuren | Groom + Backen für eine Frisur: Minuten (offline); später zur Laufzeit Ziel < 20 ms je Figur ohne Texturbacken |

Risiko: Mehr und schmalere Karten erhöhen die Überzeichnung. Gegenmittel: Karten der inneren Lagen deckend und
breiter, nur außen fein; Abstufung nach Entfernung.

---

## 7. Test- und Abnahmekriterien

Automatisch (neue Testreihe, z. B. `test_groom`, headless):

1. **Keine Haube**: Die Referenzfrisur hat kein Stück `haarform/…`; kein Material zeichnet eine Hülle.
2. **Haaransatz**: Wurzeldichte steigt über 5–15 mm von 0 auf voll. Entlang der Grenze gibt es keine Sprünge über
   1 mm, also keine Zacken aus Körperecken. An der Stirn liegen Wurzeln: Kein Strähnenende liegt näher als 3 mm vor
   der Grenze.
3. **Volumen**: Der Abstand der äußeren Haare von der Kopfhaut beträgt am Oberkopf 1,5–3 cm, an den Seiten
   0,8–1,5 cm und im Nacken < 1 cm.
4. **Strähnenbreite**: 90 % der Karten sind 3–8 mm breit; keine Karte über 12 mm.
5. **Richtung**: Wirbel vorhanden. Die Richtung weicht zwischen Nachbarbüscheln um 5–25° ab, nicht 0°.
6. **Bart**: Dichte ≥ 50 Haare je cm² in der vollen Bartfläche; keine Karte breiter als 1,5 mm je dargestelltem
   Einzelhaar.
7. **Leistung**: Ecken und Dreiecke unter den Grenzen aus 6; Messpunkt in SCOPE.
8. Alle bisherigen Testreihen bleiben grün (die alten Frisuren bleiben unverändert).

Sichtprüfung (Bildsatz, vom Entwickler abzunehmen):

- vorn, seitlich, hinten, oben, Haaransatz nah, Wirbel nah;
- Lichtsatz Sonne, Gegenlicht, bedeckt, Fackel;
- Farben schwarz, braun, blond, rot, grau;
- je Bild neben einer Fotovorlage.

Abnahme, wenn:

- keine Kappe zu erkennen ist und man ins Haar sieht;
- der Haaransatz aus feinen Wurzeln besteht;
- Strähnen in Breite und Richtung wechseln;
- der Glanz in kleine Lichter zerfällt, ohne flächiges Band;
- der Bart nah aus Haaren besteht, nicht aus Spitzen.

---

## 8. Freigabe

Vor jeder Umsetzung: Freigabe durch den Entwickler. Zu entscheiden:

1. Empfehlung **B (Karten aus eigenem Groom)** als Hauptverfahren, D und E als Ausbau.
2. Referenzfrisur wie K1 beschrieben (oder eine andere Vorgabe).
3. Reihenfolge: Kopfhaar K1–K7, danach Bart B1–B3.
