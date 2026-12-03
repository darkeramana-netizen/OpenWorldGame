// Haarkarten (Figurenbaukasten, Stufe 3): Strähnen aus dem Atlas (werkzeuge/haar_atlas.py), gefärbt mit der Haarfarbe.
// - Farbe: Grau des Atlas (je Haar etwas anders, zur Wurzel dunkler) mal Haarfarbe; die inneren Lagen dunkler (im
//   Schatten der äußeren, wie im Inneren echter Frisuren).
// - Deckung: weiche Kanten (Alpha zu Abdeckung), Spitzen laufen aus.
// - Licht: eigenes Haarlicht nach Kajiya-Kay mit zwei Glanzbändern wie bei echtem Haar (Marschner): ein helles,
//   zur Spitze verschobenes (Reflexion an der Oberfläche) und ein breiteres, in der Haarfarbe getöntes, zur Wurzel
//   verschobenes (Licht, das durch das Haar läuft), dieses je Haar gesprenkelt; dazu weich umlaufendes Streulicht.
//   Faserrichtung: Binormale (Tangenten aus den UV, Engine), je Haar leicht geneigt (Atlas); Stärke je Haar aus der
//   Helligkeit des Atlas, damit der Glanz in Fasern statt in Flächen liegt.
// - Bewegung (nah, physik = 1): Das Engine-Modul (HaarStraenge, Ziel-Material) rechnet die Leithaare mit Schwerkraft,
//   Trägheit, Wind und Zusammenstößen und gibt je Bild ihren Versatz gegen die Ruhelage (Weltraum) als leit_versatz;
//   jede Ecke folgt ihrem Leithaar an ihrer Stelle (Daten je Ecke in CUSTOM0: x Stelle 0 Wurzel … 1 Spitze,
//   y Nummer des Leithaars, z Lage 0 innen … 1 außen; Float, denn Eckfarben haben nur 8 Bit).
shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;
#include "res://szenen/figuren/haar_karten_kern.gdshaderinc"
