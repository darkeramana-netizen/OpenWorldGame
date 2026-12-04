// Haarkarten (Figurenbaukasten, Stufe 3): Strähnen aus dem Atlas (werkzeuge/haar_atlas.py), gefärbt mit der Haarfarbe.
// - Farbe: Grau des Atlas (je Haar etwas anders, zur Wurzel dunkler) mal Haarfarbe; die inneren Lagen dunkler (im
//   Schatten der äußeren, wie im Inneren echter Frisuren).
// - Deckung: weiche Kanten (Alpha zu Abdeckung), Spitzen laufen aus.
// - Licht (2.6): Marschner-Näherung nach Karis (haar_karten_kern.gdshaderinc): R (Oberfläche, weiß, zur Spitze
//   verschoben), TT (durch das Haar, Gegenlicht, in der Haarfarbe), TRT (innen gespiegelt, getönt, zur Wurzel);
//   Absorption aus der Haarfarbe (Gestaltung bleibt RGB). Selbstverschattung aus der vorgebackenen Tiefe im
//   Haarvolumen (CUSTOM0.w − 1), dazu weiches, gefärbtes Streulicht. Faserrichtung: Binormale (Tangenten aus den UV,
//   Engine), je Haar leicht geneigt (Atlas); Glanz nur auf den Haaren des Atlas, nicht flächig.
// - Bewegung (nah, physik = 1): Das Engine-Modul (HaarStraenge, Ziel-Material) rechnet die Leithaare mit Schwerkraft,
//   Trägheit, Wind und Zusammenstößen und gibt je Bild ihren Versatz gegen die Ruhelage (Weltraum) als leit_versatz;
//   jede Ecke folgt ihrem Leithaar an ihrer Stelle (Daten je Ecke in CUSTOM0: x Stelle 0 Wurzel … 1 Spitze,
//   y Nummer des Leithaars, z Lage 0 innen … 1 außen, w 1 + Tiefe; Float, denn Eckfarben haben nur 8 Bit).
shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;
#include "res://szenen/figuren/haar_karten_kern.gdshaderinc"
