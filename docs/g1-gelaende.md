# G1: Gelände neu mit Terrain3D

Stand 9.12.2026. Entscheidung des Entwicklers: Das Gelände wird mit Terrain3D neu aufgebaut, im Stil von Witcher 3
(`stil-vorgabe.md`), und die eigenen Module der Custodum-Engine werden direkt eingebunden. Die Entscheidung vom
18.11.2026 (`03-messgrundlage.md`, Punkt 3: eigenes Gelände bleibt) hatte nur die Bildzeit gemessen; für das Aussehen
reicht das eigene Gelände nicht: eine Farbmaske mit 2,5 m je Bildpunkt, weiche Überblendungen statt Übergängen nach
Struktur, kein Lagensystem, Gitter mit 2,5 m Abstand.

## 1. Aufteilung

| Teil | Aufgabe |
|---|---|
| **Terrain3D** (addons/terrain_3d, MIT) | Zeichnet: Gitter um die Kamera mit Detailstufen auf der Grafikkarte, Texturlagen mit Mischung nach Höhenstruktur, Entkachelung, Projektion an Steilhängen, Makrovariation, Farbkarte, optional Tessellierung mit Verschiebung. |
| **ATLAS** (custodum-engine, C++) | Liefert die Landschaftsdaten: verfeinerte Höhen (2,5 m → 1 m, bikubisch), die Steuerkarte (welche Lage wo, nach Regeln aus Hang, Höhe, Krümmung, Wasser, Wegen, Höfen, Feldern und Rauschen), die Farbkarte (Makrofarbe) und die Abfrage „Untergrund an einem Punkt“ für die anderen Module. Allgemein, ohne Bezug auf dieses Spiel: die Regeln sind Daten. |
| **gelaende.gd** | Lädt die Daten einer Region, ruft ATLAS, übergibt an Terrain3D, baut die Kollision aus denselben verfeinerten Höhen (Darstellung und Kollision stimmen überein). |
| **EDEN** | Wetter auf dem Gelände im Shader: Nässe (dunkler, glatter, Pfützen zuerst in Senken und Fugen, nach Höhenstruktur), Schnee (deckt zuerst die Erhebungen, nach Höhenstruktur), Dachkarte wie bisher. |
| **Klang, KINETIC, Bewuchs, Felsmassiv** | Fragen ATLAS nach dem Untergrund statt selbst die Maske zu lesen (Schritte, Einschläge, Grasdichte, Felsen). |
| **SCOPE** | Messpunkte für den Aufbau (Verfeinern, Steuerkarte, Übergabe an Terrain3D). |
| **ORBIT** | Vorerst kein Eingriff: eine Region passt ganz auf die Grafikkarte (Drachenstein mit 1 m: 2200 × 1450 Punkte, je Karte 13 MB). Bei größeren Welten (Phase 2) schaltet ORBIT Terrain3D-Regionen zu und ab; die Schnittstelle dafür entsteht mit der Steuerkarte je Region. |

Das eigene Kachelgelände (`gelaende.gdshader`, Kacheln aus ATLAS mit Detailstufen) entfällt danach; es gibt nur noch
einen Weg, das Gelände zu zeichnen.

## 2. Lagen

Alle Lagen sind CC0-Fotoscans (Poly Haven, ambientCG) mit Höhenkarte, gepackt wie Terrain3D sie braucht: Farbe + Höhe
(Alpha), Normale (OpenGL) + Rauheit (Alpha), 2048 px. Werkzeug `werkzeuge/gelaende_lagen.py` lädt, packt und gleicht
an (Albedo-Mittel und Rauheit in die Bereiche der Stilvorgabe, Abschnitt 4; Hochfrequenz beruhigen); die Liste steht als
Daten in `daten/gelaende_lagen.json` (Kennung, Quelle, Kachelgröße in Metern, Entkachelung, Färbung), Quellen in
`texturen/gelaende/QUELLEN.md`.

| Lage | Wofür |
|---|---|
| Wiese | Grundlage im Grünland (das Gras selbst steht als Bewuchs darauf) |
| Wiese, trocken | Kuppen, Südhänge, Wegränder |
| Waldboden | unter Bäumen, Hangfüße |
| Erde | offene Stellen, Ränder |
| Feldweg | Wege: festgetretene Erde mit Spuren |
| Kiesweg | befestigte Wege, Straßen |
| Kopfsteinpflaster | Höfe, Gassen |
| Felsgrund | Höfe auf dem Burgfels, Pfade über Fels |
| Fels | Hänge ab etwa 35° |
| Klippe | Steilwände, mit Projektion |
| Geröll | Hangfüße unter Fels und Klippen |
| Sand | Strand |
| Strandkies | Brandungssaum, Ufer |
| Schlamm | Senken, Sumpfränder, Viehtrieb |
| Sumpf | Sumpfflächen |
| Acker | Felder (Furchenrichtung aus der Flurkarte) |
| Schnee | über der Schneegrenze |

## 3. Regeln der Steuerkarte

Je Rasterpunkt bestimmt ATLAS aus Regeln ein Gewicht je Lage; die zwei stärksten werden Grundlage und Auflage, ihr
Verhältnis die Mischung. Jede Regel hat weiche Ränder und Rauschen, damit Grenzen natürlich verlaufen (keine Treppen
im Raster, keine Linien). Die Regeln stehen in `daten/gelaende_regeln.json` (gemeinsame Regeln, je Region ergänzbar),
nicht im Code. Beispiele: Hang über 35° → Fels; über 55° → Klippe; unter Fels und am Hangfuß → Geröll; Höhe nahe dem
Meeresspiegel am Ufer → Strandkies, dann Sand; Weg (Maske Rot) → Feldweg oder Kiesweg mit ausfransendem Rand und
Erde daneben; Hof (Blau 1) → Kopfsteinpflaster, (Blau 0,5) → Felsgrund; Feld (Flurkarte) → Acker mit Furchenrichtung,
Wiese oder Weide; Senke (Krümmung) → Schlamm oder Waldboden; Kuppe → trockene Wiese.

## 4. Stilmittel (Witcher 3)

- Übergänge nach Struktur: Gras wächst zuerst in den Fugen, Erde füllt die Lücken im Pflaster, Kies liegt in den
  Vertiefungen (Höhenkarten der Lagen).
- Große Farbflächen statt Rauschen: Makrovariation und Farbkarte (feuchte Senken dunkler und grüner, Kuppen
  ausgeblichen) in großen, ruhigen Flächen.
- Keine Kachelmuster: Entkachelung je Lage, doppelte Maßstäbe in der Ferne.
- Wetter liest man am Boden: Pfützen in Senken und Spuren, nasser Glanz, Schnee zuerst auf Erhebungen.

## 5. Prüfung

- Tests: Darstellung ist Terrain3D, Höhen von Darstellung und Kollision gleich, Steuerkarte gegen Regeln an
  Stichpunkten (Hof = Pflaster, Steilwand = Klippe, Weg = Weg, Strand = Sand), Untergrund-Abfrage, Importe der Lagen.
- Vorher-Nachher-Rundgang an denselben Blickpunkten (klar und Regen), Messung der Bildzeit gegen den Stand vorher.

## 6. Schritte

1. Lagen: Werkzeug, Texturen, Liste.
2. ATLAS: Verfeinern, Regeln, Steuer- und Farbkarte, Untergrund-Abfrage (mit C++-Tests).
3. Gelände: Terrain3D als einzige Darstellung, Kollision aus den verfeinerten Höhen, eigenes Kachelgelände entfernt.
4. Shader: aus Terrain3D erzeugt (Projektion, Makrovariation, doppelte Maßstäbe) mit EDEN-Wetter.
5. Module: Klang, Bewuchs, Felsmassiv, Fernberge über ATLAS; SCOPE-Messpunkte.
6. Alle Regionen, Tests, Baucache, Rundgang, Messung, Mängelliste.

## 7. Stand der Umsetzung

- **Lagen** (Schritt 1): 17 Lagen in `texturen/gelaende/` (2048 px, WebP, als BC7 mit Mipmaps importiert, zusammen
  124 MB), Liste `daten/gelaende_lagen.json`. Das Werkzeug setzt nach einem Abbruch fort (ohne Namen nur fehlende
  Lagen, `--alle` alle neu).
- **ATLAS** (Schritt 2, custodum-engine `src/atlas/landschaft.h/.cpp`, Godot: `AtlasGelaende`): `verfeinere`,
  `setze_maske`, `setze_regeln` (Daten wie in `daten/gelaende_regeln.json`), `berechne_landschaft` (auf alle Kerne
  verteilt), `steuerbild`/`farbbild` im Format von Terrain3D, `untergrund_bei`, `gewichte_bei`. C++-Tests in
  `tests/atlas/landschaft_test.cpp`. Farbkarte: großes Rauschen, Senken dunkler und kühler, Kuppen ausgeblichen;
  Alpha = Feuchte (Senken glatter).
- **Gelände** (Schritt 3): `gelaende.gd` verfeinert auf 1 m, setzt Masken (weg, sumpf, hof aus `maske.png`, flur,
  stadt aus den Pflasterflächen) und Regeln, Terrain3D zeichnet als einzige Darstellung; Kollision, `hoehe_bei()`,
  Verdecker aus den verfeinerten Höhen. Die eigenen Kacheln sind entfernt. Genaue Schnitte (Abgänge): Terrain3D kennt
  Löcher nur je Rasterpunkt (1 m), die Kollision bleibt genau beschnitten.
- **Shader** (Schritt 4): `werkzeuge/gelaende_t3d_shader.gd` erzeugt `szenen/welt/gelaende_t3d_eden.gdshader` aus
  Terrain3D (doppelter Maßstab, Makrovariation, Projektion) mit EDEN: Nässe, Pfützen in den Vertiefungen der
  Lagen und in Senken, Schnee zuerst auf Erhebungen, Jahreszeit, trocken unter Dächern.
- **Module** (Schritt 5): Klang fragt `untergrund_bei()` (Klang je Lage), Bewuchs wächst nur auf Lagen, die ihn
  tragen (kein Gras auf gezeichnetem Fels, Pflaster, Weg, Sand). Felsmassiv liest weiter die Maske (Felsgrund
  Blau 0,5), dieselbe Quelle wie die Regel für Felsgrund.
