# Stil-Inventur (5.12.2026)

Bestand gegen die Stilvorgabe (`stil-vorgabe.md`): Was bricht das einheitliche Bild, und in welcher Reihenfolge wird es
behoben. Grundlage: Quellen (`QUELLEN.md`), Code und Messung der Texturen (`werkzeuge/stil_messen.py`). Dazu der Foto-Rundgang
vom Referenzrechner (5.12.2026, alle 21 Blickpunkte, Landregen; Luftbilder 01–05 in `bilder/stil-2026-12-05/`). Im
Container lässt sich die ganze Region nicht rendern (Software-Renderer, 15 GB Speicher reichen nicht).

## 1. Bestand nach Herkunft

| Bereich | Herkunft | Stil | passt zur Vorgabe? |
|---|---|---|---|
| Gelände, Fels, Klippen | Fotoscans (Poly Haven), eigener Geländeshader | fotorealistisch | Material ja; Bild noch zu nüchtern (Licht, Farbabstimmung) |
| Bäume, Büsche, Pflanzen | Fotoscans (Poly Haven) | fotorealistisch | ja; Pflanzen deutlich gesättigter als Bauten (Messung) |
| Mauern, Burgen, Häuser | Bauskripte (Python), Fotoscan-Texturen | exakte Geometrie, saubere Flächen | **nein**: schnurgerade Kanten und Flächen, sichtbare Kachelung, wenig Verwitterung nach Ursache (Vorgabe Abschnitt 5) |
| Ausstattung | 13 Arten aus Fotoscans (`SCANS` in `ausstattung.gd`), die übrigen aus Klötzen und Zylindern im Skript | gemischt | **nein**: Scan-Fass neben Klotz-Wagen ist genau der „zusammengewürfelte“ Eindruck |
| Menschen | Persona (MakeHuman-Körper, eigene Kleidung, Groom-Haar und -Bart) | realistisch | ja |
| Kinder | Quaternius (CC0), Low-Poly | stilisiert, comicartig | **nein** |
| Tiere (Pferd, Kuh, Schaf, Schwein, Hund, Katze, Wolf, Lama) | Quaternius (CC0), Low-Poly | stilisiert | **nein**; das Lama passt auch inhaltlich nicht |
| Animationen | Quaternius-Bibliothek (43 Bewegungen) | für stilisierte Figuren gemacht | **nein**: an realistischen Körpern puppenhaft, fällt besonders beim Spielen auf |
| Himmel | `ProceduralSkyMaterial` mit fester Wolkentextur | flach | **nein**: Wolken ohne Licht und Form; der Himmel trägt das Bild nicht |
| Licht | `tageslicht.gd`, Umgebung der Regionen | warm in warm | **nein**, siehe Abschnitt 2 |

## 2. Licht und Atmosphäre: der größte Einzelhebel

Heute (Drachenstein, `region_drachenstein.tscn`, `tageslicht.gd`):

- Sonne warm (1,0 / 0,96 / 0,88), **Grundlicht im Schatten ebenfalls warm** (0,7 / 0,62 / 0,52), Dunst warm-golden
  (0,76 / 0,7 / 0,6), Himmel am Horizont grau (0,74 / 0,73 / 0,7).
- Folge: Licht und Schatten unterscheiden sich fast nur in der Helligkeit, nicht in der Farbe. Das Bild wirkt bräunlich
  und flach, die Ferne milchig statt blau. Der warm-kalt-Kontrast (warme Sonne, kühle Schatten und Ferne) ist der Kern
  der Bildsprache von Witcher 3 und fehlt ganz.
- Eine Farbabstimmung für alles (Sättigung 1,08, Kontrast 1,04), keine je Region und Tageszeit.
- Begründung damals: Im Schatten waren Fels und Mauern sonst „fast schwarzblau“. Ursache dafür war eher zu wenig
  indirektes Licht als die Farbe; das wird mit der neuen Abstimmung über Belichtung und indirektes Licht gelöst, nicht
  über warmes Grundlicht.

## 2a. Befund aus dem Rundgang (5.12.2026, Landregen)

Der Rundgang lief bei Landregen, weil das Werkzeug das Wetter laufen ließ; seitdem legt es das Wetter fest (`--wetter`,
Standard klar) und blendet die Schilder in der Welt aus (Ortsnamen, Namen der Personen). Schlechtes Wetter muss aber
ebenso stimmen, daher ist der Befund wertvoll.

**Licht und Atmosphäre**

- Der Regendunst ist **sandfarben statt kühl grau-blau**: Berge, Meer und Ferne sehen aus wie im Sandsturm
  (Luftbilder, Bergfried-Dach, Ordensvorwerk). In der Draufsicht ist das ganze Bild einfarbig sepia. Ursache: Dunstfarbe und Grundlicht sind warm
  (Abschnitt 2), und Regen verstärkt den Dunst nur, ohne ihn abzukühlen.
- Am Horizont stößt das sandfarbene Meer hart an den grauen Himmel.
- Bei Regen glitzert die Sonne auf dem Wasser, und Mauern leuchten gelb wie im Sonnenlicht (Rampe, Höfe): Licht und Wetter
  passen nicht zusammen.
- Auf den Höfen liegen große, scharf begrenzte dunkle Flecken auf dem Pflaster (Burghöfe, Palas-Vorhof, Übungsplatz).
  Ursache: harte Schatten der Sonne trotz Regen (Sonne noch mit 28 % Stärke, Schatten bis 35 % Deckung, Grundlicht
  schwach), geworfen von Gebäuden außerhalb des Bilds. Die Dachkarte der Nässe ist es nicht (Abtastung von oben
  geprüft). Mit L1 fällt die Sonne bei Bedeckung auf 12 % und die Schatten auf 30 % Deckung.
- Ein greller weißer Lichtball im Palas-Hof (Palas-Vorhof), Lampen im Untergrundhafen als weiße Quadrate ohne Schein.
- Die **Nacht** (Markt) kommt dem Ziel am nächsten: blau, nasses Pflaster spiegelt, warme Fenster. Nur die Häuser sind
  schwarze Flächen ohne Zeichnung.
- Regenstreifen teils sehr lang und hell, auch in 150–650 m Höhe dicht vor der Kamera.

**Materialien und Form**

- **Ein Mauerstein für alles**: dieselbe gelbbraune Textur auf Stadtmauer, Burg, Türmen und Bergfried, stark gekachelt,
  grobes Muster; unter grauem Himmel leuchtet sie fast gelb. Daneben grauer Fels in ganz anderem Ton (Rampe) und
  dunkle Felsflächen, die als Rechtecke an der Mauer kleben (Burghof mit Pferden).
- **Gleiche Teile in Reihe**: identische Zinnen, gleiche Fachwerkhäuser, gleiche Dächer; alle Kanten schnurgerade.
- **Fachwerk**: Balken einheitlich schwarzbraun, Gefache flach und ohne Verschmutzung; Erdgeschosse als glatte Blöcke.
- **Dächer**: Ziegel einheitlich kräftig orangerot, aus der Luft wie Spielzeug (Luftbilder).
- **Pflaster**: dieselbe Kachel über ganze Plätze, ohne Rand, Schmutz, Pfützen (bei Tag trotz Regen trocken).
- **Gebirge**: grobe Dreiecke ohne Textur, scharfe Zacken wie aus Pappe
- **Felder**: einfarbige Streifen; Wälder aus der Ferne dunkle, verrauschte Flecken.

**Fremdkörper**

- Pferde (Quaternius) weiß und orange wie Spielzeug, Übungspuppe aus Klötzen, Möwen und Tauben als Klumpen auf
  Stäbchen (Markt, Drachenkai).
- Marktstände und Ausstattung aus dünnen Stäben und Kästen; Boote im Untergrundhafen als Schalen mit Klötzen.
- Kübelpflanzen und Büsche an Mauern knallgrün und klein.

**Was schon trägt**: Grundriss, Staffelung und Silhouette von Burg und Stadt, Wasser, Nacht, Schiffe aus mittlerer
Entfernung. Die Formen stimmen; was nicht stimmt, sind Licht, Farbe und Oberflächen.

## 3. Messung der Texturen

`python3 werkzeuge/stil_messen.py` (sRGB-Helligkeit 0–255 und Sättigung je Farbtextur, Mittel der Rauheit). Ohne
Tönungen, die Materialien oder Skripte darüberlegen.

| Herkunft | Farbtexturen | Helligkeit Mittel (Spanne) | Sättigung | Rauheit | Kante px |
|---|---|---|---|---|---|
| texturen (Gelände und Bauten) | 19 | 111 (39–165) | 0,29 | 0,76 | 2048 |
| modelle/felsen | 10 | 92 (67–143) | 0,22 | 0,68 | 2048 |
| modelle/baeume | 10 | 80 (49–104) | 0,24 | – | 1024 |
| modelle/natur | 8 | 74 (33–106) | 0,38 | – | 1024 |
| modelle/pflanzen | 3 | 89 (83–99) | 0,64 | – | 1024 |
| modelle/ausstattung | 13 | 75 (27–128) | 0,39 | 0,53 | 1024 |
| modelle/hafen | 5 | 76 (71–85) | 0,42 | – | 1024 |
| modelle/figuren (Quaternius) | 7 | 110 (57–144) | 0,39 | 0,78 | 1024 |

Befunde:

- **Sättigung uneinheitlich**: Putz 0,14, Schiefer 0,08 gegen Gras 0,56, Sumpf 0,66, Pflanzen 0,64. Graue Bauten
  stehen in knallgrüner Vegetation; zusammen mit dem flachen Licht wirkt das wie zwei verschiedene Spiele. Die
  Vorgabe verlangt mäßige Sättigung in den Texturen und Farbkraft aus Licht und Farbabstimmung.
- **Rauheit zu niedrig** (glänzt zu stark): Gras-Boden 0,26 (Wiesen glänzen im Gegenlicht wie nass), Quader 0,52,
  Ausstattung (Hocker) 0,53. Vorgabe: Gras 0,6–0,9, Stein und Holz 0,7–0,95.
- **Helligkeit** überwiegend in den Bereichen der Vorgabe. Ausreißer nach unten: Holz der Bauten 69 (untere Grenze),
  Schildbeschlag 27 (zu dunkel).
- **Auflösung**: Gelände und Bauten 2048, Ausstattung 1024, Persona-Anhänge 512. Die Texeldichte im Spiel hängt von
  der UV-Skalierung ab und ist noch zu messen (geplanter Materialtest, Vorgabe Abschnitt 8).

## 4. Reihenfolge

Nach Wirkung auf das Gesamtbild, jede Stufe vorher und nachher an denselben Blickpunkten verglichen:

| Stufe | Inhalt | Wirkung |
|---|---|---|
| L1 | Licht und Atmosphäre: warme Sonne gegen kühlen Schatten, blaue Luftperspektive, Belichtung, Farbabstimmung je Region und Tageszeit | trifft jedes Bild |
| G1 | Gelände neu mit Terrain3D: Lagen nach Höhenstruktur, Steuerkarte aus Regeln (ATLAS), feineres Gitter, Wetter am Boden (`g1-gelaende.md`) | jedes Außenbild, Grundlage für Bewuchs und Wege |
| L2 | Himmel mit beleuchteten Wolken (eigener Himmelsshader), farbige Dämmerung | ein Drittel jedes Außenbilds |
| M1 | Materialien angleichen: Sättigung, Rauheit, Helligkeit der Texturen in die Bereiche der Vorgabe; Materialtest gegen Rückfälle | Zusammenhalt Bauten–Natur |
| F1 | Bauten handgemacht: Durchbiegung, Versatz, Verwitterung nach Ursache, Übergänge Mauer–Boden | Städte und Burg |
| A1 | Ausstattung: die Klotz-Arten durch Scans oder eigene Modelle mit Fotoscan-Materialien ersetzen | Höfe, Markt, Hafen |
| T1 | Tiere und Kinder realistisch (Kinder aus Persona; Tiere: freie Scans/Modelle CC BY, Gang aus PULSE) – erledigt 9.12. | stilisierte Fremdkörper |
| N1 | Animationen: Ersatz der Quaternius-Bewegungen (CC0-Motion-Capture, z. B. CMU-Daten mit freier Nutzung, prüfen) – Stufe 1 (Stehen, Reden, Gehen, Joggen, Rennen) erledigt 9.12. | Gefühl beim Spielen |

## 5. Stand der Stufen

### L1 Licht und Atmosphäre (5.12.2026)

- **Stimmung je Region** in `daten/stimmung.json` („standard“ und Abweichungen je Region), gerechnet von
  `szenen/welt/stimmung.gd`, angewendet von `szenen/welt/tageslicht.gd` (jede Region, Bauskript unverändert). Die
  Werte der Umgebung in den Szenen sind nur noch Startwerte.
- **Warm gegen kühl**: Sonne warm (mittags 1,0 / 0,94 / 0,84, zur goldenen Stunde 1,0 / 0,56 / 0,27), Grundlicht im
  Schatten kühl-blau (0,62 / 0,72 / 0,95), Himmel tiefblau mit hellblauem Horizont, Dunst bläulich mit
  Luftperspektive 0,65 (die Ferne nimmt die Farbe des Himmels an), Sonnenstreuung zum Licht hin golden.
- **Wetter steuert das Licht**: Bedeckung aus Bewölkung, Niederschlag und Nebel (EDEN). Bedeckt: Sonne auf 12 %, keine
  Glanzlichter der Sonne (kein Glitzern auf dem Wasser im Regen), weiche Schatten, Himmel, Dunst und Wolken kühl-grau,
  Dunst so hell wie der Horizont (keine Kante zwischen Meer und Himmel), Farben gedämpft.
- **Tageszeit**: Wolken nehmen das Licht an (abends angestrahlt, nachts dunkel statt weiß); Nacht blau mit
  stärkerem Mond und höherer Belichtung, damit Umrisse lesbar bleiben.
- **Farbabstimmung**: Sättigung und Kontrast je Tageszeit und Wetter, dazu Kurven je Kanal (Schatten leicht kühl,
  Lichter leicht warm; Schwarz und Weiß bleiben).
- **Prüfung**: `tests/test_stimmung.gd` (Regeln der Vorgabe als Messung); Probeszene `tests/_stimmung_probe.gd` (nicht im Repo) mit
  altem Licht zum Vergleich (`ALT=1`, `tests/_tageslicht_alt.gd`).
- **Offen**: Rundgang mit `--wetter klar` und `--wetter regen` auf dem Referenzrechner (bestätigen, dass die harten
  Schatten bei Regen weg sind); greller Lichtball im Palas-Vorhof; Abstimmung je Region im Spiel.

### L2 Himmel (9.12.2026)

- **Eigener Himmelsshader** `szenen/welt/himmel.gdshader` (ersetzt ProceduralSkyMaterial und `texturen/wolken.png`),
  in allen Regionen über `werkzeuge/bau/grundlage.py`, Werte jedes Bild aus `tageslicht.gd` (Stimmung und EDEN).
- **Dämmerung mit Richtung**: zur Sonne warm (Gold bis Rot), gegenüber Erdschatten und violetter Gürtel; Sonnenhof mit
  Vorwärtsstreuung (Henyey-Greenstein).
- **Wolken beleuchtet**: Schicht in 1800 m aus Rauschen, drei Schritte Eigenschatten zur Sonne, Silberrand im
  Gegenlicht, dunkle Unterseiten; Menge aus der EDEN-Bewölkung, Zug mit dem Wind; bei Bedeckung geschlossene Decke.
- **Nacht**: Sterne (verdeckt von Wolken), Mondscheibe.
- **Prüfung**: `tests/test_stimmung.gd` (Mittag, Wind, Abend, Nacht, Regen); Abnahme der Optik auf dem Referenzrechner.

### M1 Materialien angleichen (9.12.2026)

- **Materialarten** in `daten/materialarten.json`: Bereiche aus der Stilvorgabe (Abschnitt 4) und Zuordnung aller
  Farbtexturen (Bauten, Geländelagen, Felsen, Bäume, Pflanzen, Ausstattung, Hafen; Figuren und Tiere ausgenommen bis
  T1). Baumaterialien (`material/*.tres`) zählen mit ihrem Farbton.
- **Werkzeug** `werkzeuge/angleichen.py`: schiebt Helligkeit (linear), Sättigung (zum Grau gleicher Helligkeit) und
  Rauheit (Verschiebung) in den Bereich ihrer Art, Muster bleiben; was passt, bleibt unberührt. Die Ladewerkzeuge
  (`texturen_laden.py`, `modell_laden.py`, `baum_laden.py`, `gelaende_lagen.py`) rufen es am Ende auf.
- **Angeglichen** (71 Dateien): Basalt 76 → 85 und ohne Abdunkeln im Material (Schwarzer Bergfried nicht mehr fast
  schwarz), Klippen und Küstenfelsen 71–76 → 85, Quader-Rauheit 0,52 → 0,72 (Mauern glänzen nicht mehr), Fels- und
  Wiesenrauheit der Scans, Pflanzen und Laub von 0,61–0,71 auf 0,53 Sättigung, Kisten, Eimer und Fässer von 0,6 auf
  0,43, Sumpf 39 → 54, Putz 136 → 154, Schildbeschlag 27 → 94.
- **Farbtöne**: Mauer 1,24/1,18/1,08 → 1,18/1,16/1,12 (der Mauerstein leuchtete gelb), Dach 0,92/0,6/0,48 →
  0,82/0,76/0,74 (Ziegel orangerot wie Spielzeug, Sättigung 0,69 → 0,43), Stoff gedecktes Krapprot, Metall heller.
- **Prüfung**: `tests/test_material.gd` (94 Farbtexturen, 17 Baumaterialien).
- **Offen**: Farben, die Skripte zur Laufzeit setzen (Fachwerk und Putz in `stadthaeuser.gd`, Klotz-Ausstattung: mit
  A1 und F1), Texeldichte, Figuren und Tiere (T1). `werkzeuge/texturen_erzeugen.py material` ist nicht mehr auf dem
  Stand der Materialdateien (Dach mit eigenem Shader, Mauer mit Regen und Flicken) und darf nicht laufen, bevor es
  nachgezogen ist.

### F1 Bauten handgemacht (9.12.2026)

- **Verformung** (`szenen/welt/verformung.gd`, Rechnung in FORGE `ForgeFlaeche.verschiebe`, GDScript als Rückfall):
  ein Feld aus Sinuswellen im Weltraum verschiebt Mauern, Türme und Häuser um bis zu etwa 7 cm waagrecht und 1 cm
  senkrecht (Bauchungen, schiefe Kanten); gleiche Punkte wandern gleich, Bauteile bleiben ohne Spalt. Dächer der
  Stadthäuser hängen in der Mitte des Firsts durch (3–10 cm je Länge, an der Traufe 40 %). Kollision verformt mit.
  Zinnen ±5 cm in der Breite. Bauzeit einer Region 19,4 → 21,6 s.
  Schräge, unsichtbare Laufflächen über Treppenstufen werden vorher in Dreiecke bis 0,5 m Kantenlänge geteilt: Ungeteilt
  blieb eine 7 m lange Lauffläche eben, die Stufenkanten folgten dem gekrümmten Feld und standen bis zu 2 cm hindurch,
  drei Burggebäude und ein Fachwerkhaus waren nicht mehr begehbar (Prüfung in `tests/test_forge.gd`).
- **Mauerfuß** (ATLAS-Maske `mauerfuss` aus den Grundrissen von Burgbau und Stadthäusern): Erde bis 2,6 m vor jeder
  Mauer, Geröll im ersten dreiviertel Meter (Regeln in `daten/gelaende_regeln.json`).
- **Hauswände** mit eigenem Shader `szenen/welt/hauswand.gdshader`: je Haus Helligkeit, Vergrauung, Schmutz und
  Putzton (Instanzdaten), Spritzwasserzone am Sockel mit grünlichem Anflug, Vergrauung des Holzes, Nässe aus EDEN.
  Dächer je Haus heller oder dunkler, mit Flechten. Putz in Kalkweiß, Ocker und Rosé (Sättigung bis 0,32), Fachwerk
  graubraun. Der Materialtest prüft die zehn Hausmaterialien mit.
- **Offen**: Verwitterung der Burgmauern nach Ursache (Wasserläufe unter Gesimsen, Moos auf der Wetterseite), Fenster
  und Türen leicht schief, Texeldichte.

### A1 Ausstattung (9.12.2026)

- **Fotoscan-Materialien für die gebauten Arten** (`szenen/welt/ausstattung.gd`, Tabelle `FAMILIEN`): 29 bisher
  einfarbige Materialien (Holz, Bootsrumpf, Deck, Schindeln, Weide, Korb, Kork, Stoffe, Segel, Markisen, Seil, Netz,
  Leder, Erde, Mist, Schlamm, Lehm, Heu) tragen Farbe, Normalen und Rauheit eines Scans, weltbezogen triplanar. Der
  Ton trifft die frühere Farbe, soweit die Bereiche der Materialart es zulassen (gerechnet im Modell des
  Materialtests: Textur mal Ton, linear). Heu aus einem neuen Strohscan (ambientCG ThatchedRoof001A, CC0,
  `texturen/stroh_*`, Art „dach“). Kleine Dächer (Brunnen, Unterstand) aus denselben Ziegeln wie die Stadthäuser;
  Brunnen, Tränke, Esse und Schutt aus Bruchstein mit dem Steinshader statt aus eingefärbter Klippe (wirkte wie
  Marmor). Einfarbig bleiben mit Absicht: Laub, Blüten, Farbtöpfe, Tiere, Fisch, Glut, Wasser, Glas, Kohle, Ruß,
  Wachs, Knochen, Pfützen, Späne. `tests/test_material.gd` prüft die Familien.
- **CC0-Scans** (Poly Haven, `modelle/ausstattung/QUELLEN.md`): Marktstand mit zwei flachen Weidenkörben voller
  Äpfel und Zwiebeln (vorher farbige Klötze in Zylindern), Tisch mit einer Schale Äpfel und zwei gedrechselten
  Schalen. Speisen haben eine eigene Materialart `speise` (Sättigung bis 0,8; Stilvorgabe ergänzt).
- **Geprüft und verworfen**: Krug `jug_01` (modernes Porzellan mit Tulpen), Baumstumpf als Hackklotz (Scan mit
  Wurzeln und Erdhügel), Schatztruhe (verziert, 100 000 Dreiecke). Der Hackklotz bleibt gebaut, jetzt mit Holzscan.
- **Offen**: Formen der gebauten Arten (Heuhaufen aus gestapelten Zylindern, kantige Säcke und Karren) brauchen
  eigene Modelle; eine Truhe und ein Tonkrug gibt es unter CC0 noch nicht passend.

### T1 Kinder und Tiere (9.12.2026)

- **Kinder** aus Persona (`figur.gd`): Alter 9 bis 13, Kinderkörper in natürlicher Größe (Meta `natur_hoehe`), immer
  mit Haar, ohne Bart; die Bauskripte setzen keine Verkleinerung mehr. Ohne Persona bleibt der verkleinerte
  Erwachsenenkörper als Rückfall.
- **Tiere** (`szenen/figuren/tier.gd`, `modelle/tiere/`): acht realistische Modelle unter CC BY 4.0 (Herkunft und
  Übernahmeaufrufe in `modelle/tiere/QUELLEN.md`, Werkzeug `werkzeuge/tiere_uebernehmen.py`: Texturen 1024 bzw.
  2048 als JPEG neben der .glb, nur gebrauchte Netze und Animationen; zusammen rund 39 MB statt 290 MB). Größe,
  Drehung und Fußhöhe misst das Tier einmal je Art an der Haut in Stehhaltung (die Hülle der Netze stimmt bei
  FBX-Abkömmlingen nicht). Eigene Gänge mit Wurzelbewegung (Esel) werden davon befreit, ihr Tempo bestimmt die
  Abspielgeschwindigkeit.
- **Gangarten aus PULSE** (Engine, `PulseGang`, PULSE Stufe 2) für Kuh, Schaf, Schwein, Hund, Katze, Wolf: Schritt in
  lateraler Folge, Trab in diagonalen Paaren, Dauer nach Beinlänge, schlupffreie Schwungweite, Gelenke nach dem Bau
  der Säugetierbeine (Vorderknie nach hinten, Sprunggelenk nach vorn).
- **Historisch**: mittelalterliche Rassen kleiner (Pferd 1,95 m bis zum Kopf, Kuh 1,45 m), keine schwarzbunte Kuh
  (getönt rotbraun-bunt), kein rosiges Schwein, keine Westernsättel.
- **Geprüft und verworfen**: Modelle unter NC/ND, aus Spielen gezogene Wildschweine (70 bis 80 Animationen ohne
  Herkunft), Wolf ohne Skelett, Lama (passt nicht nach Mitteleuropa).
- **Offen**: Schwein und Kuh als Texturen eigener Rassen statt getönt; Ruf des Esels; Liegen und Schlafen.

### N1 Bewegungen aus Motion Capture, Stufe 1 (9.12.2026)

- **Quellen** (`modelle/figuren/QUELLEN.md`): 100STYLE (Mason, Starke, Komura 2022; CC BY 4.0; 100 Gangstile, nur
  auf engem Raum im Kreis aufgenommen, daher langsam) für das Stehen; CMU Graphics Lab Motion Capture Database (frei
  kopier-, änder- und weitergebbar) für Reden, Gehen, Joggen, Rennen mit langen geraden Wegen. Die Dateien holt das
  Werkzeug einzeln (100STYLE per Range-Anfragen aus der 1,5-GB-Zip) und hält sie im Lager außerhalb des Repos.
- **Übertragung** (`werkzeuge/bewegungen_uebernehmen.py`, BVH und ASF/AMC): Weltdrehung je Knochen mit Ausgleich der
  Ruhehaltungen (kleinste Drehung, die die Richtung des Zielknochens auf die des Quellknochens legt), Becken nach dem
  Verhältnis der Beinlängen, Füße auf den Boden; Gangarten als ein gerader Doppelschritt auf der Stelle, Ruhe als
  Fenster mit ähnlichem Anfang und Ende; Schleife durch Verteilen des Restfehlers. Schutzprüfung: Jeder Fuß hebt sich
  im Zyklus genau einmal (die Probanden 141 und 143 der CMU-Liste laufen mit der angegebenen Bildrate unmöglich
  schnell, 5,7 Schritte/s; verworfen).
- **Figur** (`figur.gd`): neue Bewegungen ersetzen die gleichnamigen der Quaternius-Bibliothek; Gehen, Joggen,
  Rennen mit Tempo / Eigentempo, Wechsel nahe dem geometrischen Mittel; Aufsetzen der Füße für die Schritte nach
  der Sinkgeschwindigkeit (`Figur.fuss_aufsetzen`).
- **Offen** (Stufe 2): Sitzen und Reden im Sitzen (Sitzhöhe muss zu Bänken passen), Knien, Arbeiten, Aufheben,
  Kampf (Schwert, Faust), Treffer und Tod; schnelleres Rennen (frei verfügbare Aufnahmen bis 4,1 m/s); Stile je
  Person (100STYLE: alt, stolz, müde) und Übergänge (Anlaufen, Anhalten).

