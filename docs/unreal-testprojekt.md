# Unreal-Testprojekt: Plan

Stand 19.12.2026. Ziel: Bevor das ganze Spiel umzieht, prüfen wir in einem kleinen Testprojekt, ob Unreal Engine 5 die
Schwachstellen von Godot wirklich löst und ob die Zusammenarbeit (ich schreibe, du prüfst am Rechner) im Alltag
funktioniert. Das Godot-Spiel bleibt bis zur Entscheidung unverändert und spielbar (`main`).

## 1. Was der Test beweisen soll

| Frage | Woran wir es messen |
|---|---|
| Kleiderphysik | Eine Frau im langen Kleid geht, rennt, kniet und setzt sich: kein Stoff in den Beinen, kein Zittern, der Saum schwingt nach |
| Haarphysik | Langes Haar (Zopf oder offen) als Strähnen: folgt dem Kopf, weht im Wind, liegt beim Stillstehen ruhig |
| Burghof | Ein Hof wie in Drachenstein mit Mauern, Türmen, Pflaster, Fachwerk: Nanite, Lumen, Schatten, Nebel |
| Leistung | Bilder pro Sekunde auf deinem Rechner in 1080p und 1440p, Hoch und Episch |
| Zusammenarbeit | Ich kann Szenen per Skript aufbauen, du startest sie, Bilder und Protokolle kommen zu mir zurück |
| Kosten | Alles ohne Geld: Engine, Werkzeuge, Assets |

Gilt eine Zeile nicht, ziehen wir nicht um. Gelten alle, schätze ich den Umzug (Abschnitt 6) genau.

## 2. Was du installierst (einmalig, kostenlos)

1. **Epic Games Launcher**, darin **Unreal Engine 5** in der neuesten 5.x-Version (Tab „Unreal Engine“ →
   „Bibliothek“). Etwa 60 GB.
2. **Visual Studio 2022 Community** mit den Workloads „Spieleentwicklung mit C++“ und „Desktopentwicklung mit C++“,
   dazu das passende Windows-SDK. Nötig, sobald das Projekt eigenen C++-Code hat.
3. **Git** und **Git LFS**.
4. Platz: etwa 150 GB frei auf einer SSD (Engine, Projekt, Zwischenspeicher).

Unreal ist kostenlos, bis ein Spiel mehr als 1 Mio. US-Dollar Umsatz macht (danach 5 % Lizenzgebühr). MetaHuman,
Groom-Haar und Chaos Cloth sind Teil der Engine bzw. kostenlos.

**Bitte prüfen und mir schicken:** Grafikkarte, Prozessor, Arbeitsspeicher und Windows-Version (Windows-Taste →
„dxdiag“ → „Informationen speichern“). Lumen und Nanite brauchen eine Grafikkarte mit DirectX 12; davon hängt ab, welche
Stufe wir als Maßstab nehmen.

**Rechner des Entwicklers (dxdiag vom 19.12.2026):** Windows 11 Pro, AMD Ryzen 7 9800X3D (8 Kerne), 64 GB RAM,
NVIDIA GeForce RTX 5060 Ti mit 16 GB (DirectX 12, Feature Level 12_2), Bildschirm 1920×1080 mit 165 Hz, auf C: rund
400 GB frei. Das Third-Person-Beispiel läuft mit 120 Bildern pro Sekunde (8,33 ms). Maßstab für den Test:
**Lumen mit Hardware-Raytracing, Nanite, „Episch“ bei 1080p**, Ziel mindestens 60 Bilder pro Sekunde im Burghof.

## 3. Aufbau des Testprojekts

Neues Projekt „CustodumTest“ aus der Vorlage **Third Person, C++**. In Git kommen nur Quelltext, Einstellungen und meine
Skripte (`Source/`, `Config/`, `Scripts/`); große Assets bleiben auf deinem Rechner oder werden von Skripten erzeugt.
Grund: GitHub LFS ist kostenlos nur bis 1 GB, ein Unreal-Projekt hat schnell 20 GB.

### Schritt A: Figur mit Kleid und Haar

- Frau aus **MetaHuman** (im Editor über das MetaHuman-Plugin erstellt, kostenlos für Unreal-Projekte).
- **Haar:** Groom-Haar des MetaHuman (Strähnen) mit eingeschalteter Physik (Niagara-Haarsimulation); Zopf als eigener
  Groom, falls der Vorrat keinen hat.
- **Kleid:** ein langes Leinenkleid als Mesh (in Blender aus unserem bestehenden Schnitt, `werkzeuge/stoff_schnitt.py`,
  oder ein freies Fab-Asset), simuliert mit **Chaos Cloth** (Clothing-Werkzeug im Skeletal-Mesh-Editor: Bereiche
  bemalen, Kollision mit dem Körper, Wind).
- Bewegungen: Gehen, Rennen, Knien, Sitzen. Für Knien und Sitzen nehmen wir freie Aufnahmen (Unreal-Beispielanimationen
  oder unsere 100STYLE/CMU-Aufnahmen, auf das MetaHuman-Skelett übertragen mit dem IK-Retargeter).
- Prüfbild: dieselben vier Posen wie bei unseren Godot-Proben (`tests/_x2_kleid_pose.gd`), damit wir direkt vergleichen.

### Schritt B: Burghof

- Unseren echten Hof übernehmen: Ich schreibe ein Godot-Skript, das den gebauten Hof der Oberburg von Drachenstein
  (Mauern, Türme, Häuser aus `burgbau.gd`) als glTF ausgibt. Das läuft hier im Container.
- In Unreal mit **Nanite** importieren, Materialien neu aus unseren Texturen (Poly Haven, CC0) und freien Fab-Materialien.
- Licht: **Lumen**, Himmel und Wolken aus Unreal (Sky Atmosphere, Volumetric Clouds), Nebel.
- Pflaster, Schmutz, Pfützen als Decals und Material-Ebenen; ein paar Fässer, Kisten, ein Karren.
- Prüfbild: derselbe Blickpunkt wie im Rundgang (`werkzeuge/rundgang/drachenstein.json`, Oberburg).

### Schritt C: Zusammenarbeit prüfen

- Ich schreibe **Unreal-Python-Skripte** (`Scripts/`), die Level und Assets aufbauen; du führst sie im Editor aus
  („Werkzeuge“ → „Python-Skript ausführen“) oder per Befehlszeile.
- Besser noch: Du gibst dieser Sitzung über **Remote Control** einen Ordner auf deinem Rechner frei. Dann kann ich dort
  selbst Unreal-Befehle ohne Fenster starten (Import, Python-Skripte, automatisierte Tests, Bilder in hoher Auflösung)
  und die Ergebnisse ansehen. Du siehst und erlaubst jede Verbindung.
- Testreihen: Unreal Automation Tests (C++ oder Python), die wie unsere `tests/test_*.gd` laufen.

## 4. Lizenzregel anpassen

Unsere Regel ist „nur CC0 oder freie Lizenzen“. Unreal-Inhalte haben eigene Bedingungen:

- MetaHuman: frei, aber nur zum Rendern in Unreal.
- Fab-Assets unter der Standardlizenz: kostenlos nutzbar im Spiel, aber nicht CC0 und nicht weitergebbar.
- Megascans auf Fab: ob und welche kostenlos sind, prüfe ich vor jeder Nutzung, weil Epic die Bedingungen geändert hat.

Entschieden (19.12.2026): Erlaubt ist alles Kostenlose, dessen Lizenz die Nutzung im Spiel erlaubt, auch bei Verkauf
(CC0, freie Lizenzen, kostenlose Epic-/Fab-Inhalte), jeweils mit Quelle und Lizenz in `QUELLEN.md`. Nicht
weitergebbare Inhalte (Fab-Standardlizenz, MetaHuman) kommen nie ins Repository, nur in den lokalen Projektordner.
Die Regel steht so auch in `CLAUDE.md`.

## 5. Ablauf und Aufwand

| Schritt | Wer | Ungefähr |
|---|---|---|
| Installation, Rechnerdaten schicken | du | ein Abend |
| Projekt anlegen, Remote Control einrichten | du, ich leite an | ein Abend |
| Hof als glTF aus Godot, Skripte für Hof und Figur | ich | ein bis zwei Sitzungen |
| Kleid und Haar einrichten, Posen und Bilder | ich per Skript, du prüfst | zwei bis drei Sitzungen |
| Vergleichsbilder Godot / Unreal, Messung, Entscheidung | beide | eine Sitzung |

## 6. Was bei einem Umzug mitkäme und was neu entstünde

| Bleibt | Muss neu |
|---|---|
| Vision, Lore, Spielkonzept, Mängellisten, Grundrisse | Alle GDScript-Systeme (Spieler, Figuren, Dialoge, Speichern, Wetter, Zellen …) |
| Dialoge und Daten (JSON) | Szenen der Regionen |
| Texturen, Fotoscans, Tiere, Klänge | Bauskripte: aus Python schreiben statt `.tscn` Unreal-Python oder PCG |
| Grundrisse und Maße der Bauskripte | Shader (Stein, Gelände, Wasser) als Unreal-Materialien |
| Rechenkerne von `custodum-engine` (reines C++) | Anbindung an Godot (GDExtension) → Unreal-Plugin |

Vieles in `custodum-engine` hat Unreal schon eingebaut (Streaming mit World Partition, Stoff, Haar, Gelände, Wetter
teilweise). Dort nehmen wir das Fertige statt unserer Module.

## 7. Grenzen, die du kennen solltest

- Im Container läuft Unreal nicht (keine Grafikkarte, kein Windows). Ohne Remote Control bin ich auf deine Bilder und
  Protokolle angewiesen; jede Runde dauert dann länger als jetzt.
- Unreal-Projekte sind groß und Bauzeiten für C++ lang; Änderungen am Code brauchen einen Neustart des Editors.
- MetaHumans und Groom-Haar sind teuer in der Darstellung. Für viele Leute in einer Stadt brauchen wir Detailstufen
  (Haarkarten statt Strähnen in der Ferne), wie bei uns jetzt auch.

## 8. Stand des Tests (19.12.2026)

Projekt `CustodumTest` auf dem Rechner des Entwicklers (Unreal 5.9), eigenes lokales Git-Repository (nur `Source/`,
`Config/`, `Scripts/`). Claude arbeitet über Remote Control direkt in diesem Ordner.

**Arbeitsweise:** Szenen entstehen per Python-Skript (`Scripts/*.py`, ausgeführt ohne Fenster mit
`Scripts/ausfuehren.ps1 <name>`). Bilder macht `Scripts/foto.ps1 -Zeiten "…"`: startet die Karte im Spielmodus,
schaltet auf `Kamera_Front`, fotografiert zu festen Spielzeiten (Befehl `Shot`, damit die zeitliche Glättung für
Strähnenhaar greift) und beendet sich. Der Editor muss dabei geschlossen sein, sonst hält er Dateien fest.

**Erreicht:**
- Testfrau aus dem MetaHuman Creator (im Editor, 5.9), lange offene Haare als Groom (`Hair_L_StraightBangs`).
- Testszene `/Game/Test/Lvl_Kleidtest`: Boden, Sonne, Himmelsatmosphäre, Wolken, Nebel, Lumen, feste Belichtung,
  ohne Bewegungsunschärfe.
- Lauftest: MetaHumans eigene Gehen-/Stehen-Animationen (auf der Stelle) als Spur in `/Game/Test/Seq_Laufen`,
  die Sequenz schiebt die Figur mit dem gemessenen Gehtempo (1,84 m/s, aus dem gleitenden Standfuß) über den Boden.
  Kein Fußrutschen sichtbar, Gang natürlich.
- Haar: Strähnenphysik (Niagara, Winkelfedern) folgt dem Gang und weht im Wind. Achtung: `air_velocity` wirkt mit
  umgekehrtem Vorzeichen gegenüber der Erwartung (+Y in Gehrichtung ergibt Gegenwind, das Haar weht nach hinten).

**Probleme:**
- Movie Render Queue stürzt ab, sobald sie die Qualitätsstufe umstellt („Driver crashed while creating texture“,
  Treiber 621.14 auf RTX 5060 Ti). Ersatz: Fotos im Spielmodus. Für Videos später neuer Treiber oder 5.9-Hotfix.
- Ein vom Blueprint unabhängig gesetzter Animationsmodus am Körper wird im Spiel überschrieben; Animationen daher
  immer über Sequenz oder Animations-Blueprint.

**Kleid (Chaos Cloth):** langes Wollkleid in Waidblau, Mieder und Ärmel eng, Rock bodenlang.
- Form: `Scripts/blender/kleid_bauen.py` (Blender 5.3, ohne Fenster) baut das Kleid aus dem exportierten
  MetaHuman-Körper (`Scripts/koerper_export.py`). Mieder = Körperhaut um 6 mm nach außen, hüftlang, ohne Hals und Hände,
  geglättet und gegen den Körper geprüft. Rock = Ringe um die Körperumrisse, ab der Hüfte mit 17° ausgestellt,
  nie nach unten enger, 2 cm Abstand zur Hüfte (bei 1,2 cm schaute die Unterwäsche des MetaHumans durch).
  Blender immer mit absoluten Pfaden aufrufen.
- Stoff: `Scripts/kleid_einrichten.py` (mit `-MitGrafik`, damit Materialien übersetzt werden) baut das Cloth-Asset
  aus der Dataflow-Vorlage `DF_StaticMeshClothTemplate` per `DataflowScriptingSubsystem`. Statt Gewichte zu malen
  setzt ein Höhenverlauf (Linear Gradient → Remap, Potenz 2 → Sampler to Attribute) die MaxDistance: über 103 cm
  fest am Körper, bis 50 cm frei (40 cm). Dichte 0,35 kg/m², Biegung flach, Reibung 0,25, Eigenkollision,
  Physik-Asset des MetaHumans als Kollision.
- Pflicht: nach dem Graphen `DataflowBlueprintLibrary.regenerate_asset_from_dataflow`, sonst bleibt das Asset leer
  und die Komponente unsichtbar. Material braucht die Verwendungen „Skeletal Mesh“ und „Clothing“, sonst
  Schachbrett. Wolltextur aus Poly Haven (CC0), Farbe als Parameter.
- `Scripts/kleid_anziehen.py` hängt eine `ChaosClothComponent` unter den Körper des Blueprints; die Leitpose setzt
  der MetaHuman-Blueprint selbst.
- Ergebnis: Im Stand fällt der Rock in natürlichen Falten bis zum Boden, beim Gehen schwingt er mit, ohne
  hochzurutschen oder zu zerreißen. Deutlich besser als unser Godot-Stoff; Aufwand etwa ein Arbeitstag inklusive
  Einarbeitung, jedes weitere Kleidungsstück ginge mit denselben Skripten schneller.
- Noch offen: Gürtel über der Naht, Saum mit Dicke, Rock vorab drapieren (Ruheform).

**Knien und Sitzen (Motion Capture):** dieselben CMU-Aufnahmen wie im Godot-Spiel (23_03 Knien auf ein Knie und
wieder auf, 13_04 Hinsetzen, Sitzen, Aufstehen), auf den MetaHuman übertragen.
- `Scripts/blender/mocap_bauen.py` liest ASF/AMC (Abschrift des Lesers aus `werkzeuge/bewegungen_uebernehmen.py`,
  nur numpy), schreibt BVH und baut daraus in Blender eine FBX mit Skelett, Stabmodell (Unreal importiert kein
  reines Skelett) und Bewegung. Fallstricke: in Zentimetern arbeiten (Szenenmaßstab 0,01), sonst trägt der
  Wurzelknochen den Faktor 100 und der Retargeter schiebt das Becken um 70 m; die Ruhehaltung braucht das Becken auf
  Standhöhe; Bildrate nach dem BVH-Import fest auf 60 setzen (Blender ließ 59,999 stehen, Unreal verwarf die
  Animation).
- `Scripts/mocap_einrichten.py`: IK Rig des MetaHumans per Vorlage (`apply_auto_generated_retarget_definition`), das
  CMU-Rig von Hand mit denselben Kettennamen über eine Knochenzuordnung; Fingerketten entfernt und Zielhaltung aus
  dem MetaHuman-Stehen übernommen (die Aufnahmen haben keine Finger, sonst gespreizte Hände); Ketten an die T-Haltung
  der Quelle angeglichen; Übertragung mit `IKRetargetBatchOperation.run_batch_retarget`. Ein erneuter FBX-Import
  übernimmt nur das Modell, nicht die Bewegung: alte Assets vorher in Verweisreihenfolge löschen.
- `Scripts/posentest_bauen.py`: Sequenz schräg zur Kamera; beim Sitzen ein Holzschemel aus dem Spiel
  (`wooden_stool_01`, Poly Haven, CC0) in der aus der Bewegung gemessenen Sitzhöhe.
- Kleid dafür angepasst: Mieder hüftlang (bis 84 cm, folgt der Haut), Rockbund 1,2 cm über der Haut darüber. Beim
  Knien stach vorher an der gebeugten Hüfte die Unterwäsche durch den kaum beweglichen Rockbund; mehr Spiel für den
  Rock machte es schlimmer (die Kapseln des Physik-Assets decken die Hüfte nicht genau ab).
- Ergebnis: Knie am Boden, Rock legt sich über das Knie und fällt zum Boden, Sitzen auf dem Schemel mit Rock über
  den Knien; keine Durchstiche mehr. Deutlich besser als in Godot (dort zerknüllte der Rock, Beine stachen durch).
- Noch offen: Übergang von Gehen zu Knien/Sitzen (Animations-Blueprint), Ausrichtung am Sitzmöbel zur Laufzeit
  (Motion Warping), Hände ohne Fingeraufnahme.

**Burghof (Schritt B):** der echte Hof der Oberburg von Drachenstein, Blick wie Rundgang `17_oberburg`.

![Burghof: Godot links, Unreal rechts](bilder/unreal-2026-12-19/burghof_vergleich.jpg)

- Export: `werkzeuge/burghof_export.gd` (Godot, Ausschnitt `-80 -210 80 60`) schreibt alles Gebaute (Burgbau, CSG)
  als ein Netz je Material in Weltkoordinaten, jedes fertige Modell (Fotoscans, Häuser, Ausstattung) einmal als
  eigene glb mit seinen Lagen (`_teile.json`) und eine Materialliste mit Texturpfaden, Kachelgröße und Tönung
  (`_materialien.json`). Gelände als 1-m-Raster, ein Netz je ATLAS-Lage, die gepackten Terrain3D-Texturen entpackt.
  Gras und Moos bleiben weg (Unreal bekommt eigenen Bewuchs). Ergebnis: ~150 MB Hauptnetz, 77 Teile, 1736 Lagen.
- **Mit Renderer exportieren, nicht `--headless`:** Der Platzhalter-Renderer gibt für MultiMesh-Instanzen nur
  Einheitsmatrizen zurück; das erste Bild war schwarz, weil alle Häuser im Ursprung um die Kamera standen.
- Achsen (mit Probedreieck geprüft): Godot (x, y, z) in m → Unreal (x, z, y) in cm. Lagen: M = P·B·P, bei negativer
  Determinante die x-Skalierung spiegeln.
- Unreal-Seite `Scripts/burghof_einrichten.py` in Phasen (`PHASE=texturen|materialien|netze|karte`):
  rund 250 Texturen; drei Grundmaterialien (`M_Welt` weltbezogen dreifach projiziert wie unsere Steinshader, `M_UV` für
  Fotoscans und UV-Dächer, `M_Farbe`) und je Godot-Material eine Instanz; Import mit Interchange, Nanite an;
  Karte mit Sonne, Sky Atmosphere, Volumetric Clouds, Höhennebel, Lumen, fester Belichtung und den Kameras
  `Oberburg` und `Links` (`foto.ps1 -Kamera <Tag>`).
- **Falle:** Grundmaterialien brauchen das Nutzungsflag „Nanite“. Fehlt es, setzt der Editor es still, das Spiel
  aber zeichnet nur die grobe Ersatzgeometrie (bei einem Netz über die ganze Burg ~6000 Dreiecke): Hauswände fehlten,
  schräge Flächen liefen durch Häuser. Für ein echtes Level sollten die Bauten ohnehin je Gebäude statt je Material
  zusammengefasst werden (bessere Ersatzgeometrie für Lumen und Ferne, einzeln bearbeitbar).
- Godot-Shader ohne Gegenstück (Fensterraum mit Innenraum-Parallaxe, Fahnen) sind vorerst schlichte Flächen; Glas ist
  dunkel und spiegelnd, weil Nanite keine Durchsicht kann.
- Ergebnis: Gleiche Bauten, deutlich mehr Tiefe durch Lumen (Licht im Schatten der Mauer, Kontaktschatten in Fenstern
  und Gesimsen), Wolken mit Volumen, Pflaster plastischer. Unterschiede: Marktstände ohne Stoffdach (Stoff wird in
  Godot erst zur Laufzeit gebaut), keine Fernberge, Ziegel weniger rot, rechte Häuser im Schatten noch zu dunkel.
- Aufwand: etwa eine Sitzung für Export, Import und Fehlersuche; ein Neuimport läuft danach in wenigen Minuten.
- Noch offen: Decals (Schmutz, Pfützen), Bewuchs in den Fugen, Fernberge, Stoffdächer, Leistung messen.

**Entscheidung: nativer Neubau statt 1:1-Import.** Der Import aus Godot bringt die Kompromisse von dort mit (ein
Netz je Material, weltbezogene Projektion, Platzhalter für Shader ohne Gegenstück) und erzeugt Folgefehler. Die Welt
wird deshalb Stück für Stück direkt in Unreal neu gebaut, mit Unreals Mitteln (Nanite, Tessellierung, Lumen,
Fotoscans, MetaHumans). Inhaltlich (Orte, Maße, Geschichte) bleibt das Godot-Spiel die Vorlage.

**Testlevel Hof (`/Game/Testlevel/Lvl_Hof`, Startkarte):** kleiner Burghof als erster Spielbereich mit eigener Figur.

![Testlevel: Hof](bilder/unreal-2026-12-19/testlevel_hof.jpg)
![Testlevel: Spielfigur vor dem Tor](bilder/unreal-2026-12-19/testlevel_figur.jpg)
![Testlevel: Fässer (Poly Haven, CC0)](bilder/unreal-2026-12-19/testlevel_faesser.jpg)

- Spielfigur `/Game/Spieler/BP_Spielfigur`: die Testfrau (MetaHuman) mit Kleid (Chaos Cloth) und Strähnenhaar als
  Third-Person-Figur; Laufen/Stehen/Springen aus der Vorlage (Quinn) per IK-Retargeting auf den MetaHuman übertragen
  (`Scripts/spieler_anim.py`, `Scripts/spielfigur_bauen.py`). Spielmodus `BP_SpielModus` in den Welteinstellungen.
- Bauten aus `Scripts/testlevel_bauen.py` (Phasen `texturen|material|netze|ausstattung|karte`), Geometrie mit
  GeometryScript: Ringmauer 2 m stark mit Zinnen und Wehrgang, Treppe, Tor, Haus mit Satteldach, Brunnen, Gelände.
  Maße in cm, UV 1 je Meter, Kachelgröße je Material als Parameter.
- Oberflächen: Poly-Haven-Fotoscans (CC0, 4K, `Scripts/texturen_laden.ps1`) mit echter Verschiebung über
  Nanite-Tessellierung (`r.Nanite.AllowTessellation=1`, Material `enable_tessellation`, Höhe 10 cm). Netze fein
  unterteilt; eine Kantenmaske in der Eckpunktfarbe setzt die Verschiebung an Körperkanten auf null, sonst reißen
  Kanten auf und Licht fällt durch Fugen (am Tor sichtbar).
- Ausstattung: Poly-Haven-Modelle (CC0, `Scripts/modelle_laden.ps1`), Teile vorher in Blender vereint
  (`Scripts/blender/modelle_vereinen.py`), Nanite an.
- **Falle:** Ein Textur-Parameter mit Sampler „Masks“ braucht eine Vorgabetextur mit Kompression Masks. Mit einer
  Graustufentextur kompiliert das Material nicht und Unreal zeichnet still das graue Rastermaterial (Fässer waren grau
  mit Kachelmuster).
- Zinnenschatten mit Virtual Shadow Maps und tessellierten Flächen wirken etwas zerfranst; Lage stimmt (Vergleich
  mit/ohne VSM), vorerst so belassen.
- Noch offen: Laterne (braucht Glasmaterial), Bewuchs und Schmutz, Innenraum des Hauses, Leistung messen, Probespiel
  durch den Entwickler (Gang, Kleid und Haar in Bewegung).

### Probespiel und Leistung (22.12.2026)

Rückmeldung aus dem ersten Probespiel: 19 Bilder je Sekunde (51 ms), Kleid hinten offen, Beine bewegen sich beim
Laufen nicht, Richtungswechsel unnatürlich. Gemessen wird mit `Scripts/spieltest.ps1` (Spielmodus 1080p, je
Grafikfunktion eine Stufe, dann Lauftest mit Bildern; `-Befehle` für Konsolenbefehle) und `csv_auswerten.py`
(CSV-Profil: GameThread-Zeit, kritischer Pfad, `EventWait/Cloth`).

- **Leistung:** Die GPU brauchte nur ~9 ms; der Spielthread wartete ~42 ms auf die Stoffsimulation des Kleids
  (8100 Punkte mit globaler Eigenkollision). Jetzt **7,6 ms je Bild (~130 Bilder/s)**.
- **Kleid:** `Scripts/blender/kleid_sim.py` vergröbert das Kleid (Anteil 0,7, ~5700 Punkte, UVs bleiben).
  `Scripts/kleid_leistung.py` lädt es als `SM_Kleid_Sim` und liefert Simulation und Darstellung aus **einem**
  Import. Die Simulation ist ohne UV-Schnittteile verschweißt (`UVChannel -1`), daher ist die Naht hinten zu.
  Ohne Eigenkollision, 4 Unterschritte, Dicke 4 cm, kontinuierliche Kollision.
- **Fallen:**
  - Mit Proxy-Deformer (grobes Simulations-, feines Darstellungsnetz) blieb der Rock in UE 5.9 völlig starr.
  - Ein leeres `SelectionFilterSets` am Proxy-Knoten bringt das Asset beim Laden zum Absturz; das Asset musste
    neu angelegt werden.
  - Zwei getrennte Importe für Simulation und Darstellung lassen den Rock an den UV-Nähten aufreißen.
  - Unterschritte sind teuer: 4 → 7,6 ms, 6 → 21 ms, 8 → 35 ms.
- **Rock an den Beinen:** Die übertragenen Hautgewichte hängten den Rock an Ober- und Unterschenkel. Er wurde
  zwischen die Beine gezogen (Hosenform), durchdrang sich in den Falten, und die Waden stießen durch. Eine
  `InpaintMask` ab der Hüfte (104 → 96 cm) füllt die Rockgewichte jetzt von der Taille her auf. Der Rock hängt
  am Becken, die Beine schieben ihn über die Kollision.
- **Beine:** `CR_Mannequin_FootIK` las die Knochen `ik_foot_l/r`, die das MetaHuman-Skelett nicht hat. Die Füße
  blieben deshalb in der Ruhehaltung. `Scripts/fuss_ik.py` stellt den Rig auf `foot_l/foot_r` um; die Füße
  schwingen jetzt ±55 cm.
- **Bewegung:** Die Vorlagenwerte (500 cm/s, 500 °/s) ließen die Figur in ~0,2 s herumschnappen. Jetzt
  360 cm/s, 260 °/s, sanfteres Anlaufen und Bremsen: 90° in ~0,3 s.
- Noch offen: Die Figur neigt sich in Kurven nicht und hat keine Start-, Stopp- und Wendeanimationen (die
  Vorlage-ABP kennt nur Stehen/Gehen/Laufen). Dafür kommen Motion Matching aus dem kostenlosen „Game Animation
  Sample“ oder die MetaHuman-Fortbewegungsanimationen in Frage.

**Offen:** Probespiel durch den Entwickler mit dem neuen Stand.

### Welt Drachenstein, Schritt 1: Gelände (22.12.2026)

Neue Startkarte `/Game/Welt/Lvl_Drachenstein` (World Partition). Die Region wird nativ in Unreal neu aufgebaut; Orte
und Höhen kommen aus dem Godot-Spiel (`daten/gelaende/hoehen.r32`, Achsen wie beim Burghof).

![Welt Drachenstein: Wiese am Startpunkt, links der Burgfelsen](bilder/unreal-2026-12-22-welt-start.jpg)

- `Scripts/blender/gelaende_raster.py` (numpy in Blender) tastet das 2,5-m-Raster mit Catmull-Rom auf 1 m ab
  (2287 × 1525 Punkte, 2,29 × 1,52 km) und begrenzt das Überschwingen an Steilkanten auf die umgebenden
  Rasterwerte (sonst gezackte Oberkante am Burgfelsen).
- `Scripts/welt_gelaende.py` (Phasen `texturen|bewuchs|material|karte`) legt die Landschaft per
  `LandscapeEditorSubsystem.create_landscape` / `set_heightmap_data` an: 9 × 6 Komponenten zu 2 × 127 Quads.
- Material ohne gemalte Lagen: Gras, Erdflecken (Rauschen), Sand bis 2 m über dem Meer, Fels an Hängen steiler
  als ~30°, dreiseitig projiziert. Texturen Poly Haven (CC0): `forrest_ground_01`, `forest_ground_04`,
  `aerial_rocks_02`, `coast_sand_01`. Prüfbild der Masken mit `MASKEN=1`.
- Wiese als Landschaftsgras: Poly-Haven-Büsche `grass_medium_01/02` (CC0), einzeln zerlegt
  (`Scripts/blender/gras_teilen.py`), Nanite, zweiseitiges Blattmaterial, grüner getönt; bis 80 m sichtbar.
  Die Graslage des Bodens ist auf das Grasgrün abgedunkelt, damit dahinter kein heller Sprung entsteht.
- Meer: Ebene 8 × 8 km auf −20 m mit Single Layer Water und Wellennormalen `T_Water_N` aus dem Engine-Plugin
  DatasmithContent (Epic, Teil der Unreal Engine, Nutzung nach Unreal-EULA, nicht im Repository).
- Quellen der Welt: alle Texturen und Grasmodelle von polyhaven.com, CC0; Liste mit Links in
  `CustodumTest/Quellen/QUELLEN.md` (erzeugt von `texturen_laden.ps1`/`modelle_laden.ps1`).
- Licht wie im Testhof; Belichtung 9,0 statt 10,0, weil offenes Gelände in der Sonne heller ist als der Hof.
- Fotokameras (`Scripts/welt_fotos.ps1`) dürfen nicht räumlich geladen werden (`is_spatially_loaded = False`),
  sonst lädt World Partition sie fern vom Spieler nicht.
- **Leistung:** 10–11 ms (90–98 Bilder/s) mit Figur, Kleid, Haar und Wiese.
- **Offen:** Burgfelsen ist noch eine glatte, fast senkrechte Geländewand (in Godot Felsscans); Wege, Bäume,
  Fernberge, Burg und Stadt fehlen. Grenze Gras/Boden in 40–80 m noch sichtbar.

### Welt Drachenstein, Schritt 2: Felsen am Burgfelsen und an den Steilküsten (22.12.2026)

![Nordspitze des Burgfelsens vom Wasser aus](bilder/unreal-2026-12-22-burgfelsen.jpg)

![Überblick mit Burgfelsen, Bucht und Bergen im Norden](bilder/unreal-2026-12-22-ueberblick.jpg)

- Felsscans von Poly Haven (CC0, 4K-Texturen für die großen): `mountainside`, `namaqualand_cliff_01/02`,
  `rock_face_01/02`; Blöcke `boulder_01`, `namaqualand_boulder_03/04/05`.
- `Scripts/blender/felsen_vorbereiten.py` dreht jeden Wandfelsen so, dass seine mittlere Flächennormale
  waagerecht nach vorn zeigt, und legt den Drehpunkt an den vordersten Punkt. In Unreal ergibt die Lage der
  Bounding Box die Blickrichtung nach dem Achsentausch des glTF-Imports, ohne Raten.
- `Scripts/blender/felsen_verteilen.py`: Steilzellen (> 45°, Höhenspanne im 9-m-Fenster > 15 m) im spielbaren
  Bereich, Spalten alle 6,5 m (Poisson-Scheibe). Je Spalte stehen Wandfelsen von 8 bis 17 m Höhe übereinander,
  vom Wandfuß bis knapp über die Oberkante. Die waagerechte Lage wird je Höhe entlang der Außenrichtung gesucht.
  Die Schauseite steht im Mittel 0,3 bis 1,8 m vor der Geländewand, am Fuß liegen Blöcke. Ergebnis: 1295 Felsen,
  feste Zufallszahl, also wiederholbar.
- `Scripts/welt_felsen.py` (Phasen `import|setzen`): Nanite, Kollision aus dem Netz, Akteure im Ordner
  `Felsen`, immer geladen. **Achtung:** `welt_gelaende.py` mit Phase `karte` legt die Karte neu an, danach
  `welt_felsen.py` mit Phase `setzen` wiederholen.
- Geländetextur an freien Steilhängen jetzt `rock_face` (Felswand, entsättigt) statt `aerial_rocks_02`. Diese
  Luftaufnahme von Geröll wirkte seitlich projiziert wie Mauerwerk.
- **Behoben:** Ohne HLOD lud World Partition die entfernten Geländestücke im Spiel nicht. Dadurch fehlten Berge
  und Küste, und Felsen schwebten frei. Die 15 Geländestücke sind jetzt immer geladen.
- **Leistung:** 10,4–11,4 ms, also unverändert.
- **Offen:** Die Oberkante des Burgfelsens ist noch sehr gerade, die Form stammt aus Godot. Die Felsen wirken
  eher wie aufgehäufte Brocken als wie geschichtete Felswand. Terrassenstufen unter 15 m (Vorburg, Stadt)
  haben noch das bogenförmige Muster aus dem Raster. Die Berge im Norden sind glatt und ohne Felsen.

### Welt Drachenstein, Schritt 3: die Burg (22.12.2026)

![Burg vom Meer aus](bilder/unreal-2026-12-22-burg-burg_see.jpg)

![Draufsicht: Vorburg, Mittelburg, Oberburg, Palas (links)](bilder/unreal-2026-12-22-burg-burg_oben.jpg)

![In der Oberburg, Blick zum Bergfried](bilder/unreal-2026-12-22-burg-burghof.jpg)

- **Plan:** `Scripts/blender/burg_planen.py` liest `werkzeuge/bau/plan_drachenstein.py` (mit `grundriss3.py`)
  direkt aus diesem Repository. Daraus rechnet es mit denselben Regeln wie `teil_drachenstein.py` und
  `teil_mauern.py` die Bauteile; Unterkante und Krone der Mauern ergeben sich aus dem Unreal-Höhenraster:
  - 12 Mauerringe in Stücken bis 16 m, mit Brustwehr, Zinnen und niedriger Hofmauer;
  - 11 Tore mit Sturz, Laibung und Tortürmen;
  - 25 Rund- und Ecktürme mit Kegel- oder Zeltdach bzw. Zinnenkranz;
  - der Bergfried (18,5 m, bis +76 m), der Palas bis an den Bergfried und die Kapelle;
  - 8 weitere Steinbauten und 35 Häuser (Stein unten, Putz oben, Ziegeldach) in den übrigen Bauten des Plans.

  Die Godot-Koordinaten (x, z) sind die Unreal-Koordinaten (x, y). Die Hofhöhen stimmen genau: Vorburg −8,
  Mittelburg +6, Oberburg +14, Palas +16.
- `Scripts/welt_burg.py` (Phasen `material|netze|setzen`) baut die Netze:
  - je Gruppe und Material ein Nanite-Netz per GeometryScript, 55 Netze in 40 s;
  - Eckpunktmaske, damit Kanten bei der Verschiebung nicht aufreißen;
  - Materialien sind die `M_Stein`-Instanzen des Testhofs, dazu Dächer in Schiefer und Ziegel;
  - Akteure im Ordner `Burg`, immer geladen;
  - Kameras `Burg`, `Burg_See`, `Burghof`, `Burg_Oben`.

  Nach `welt_gelaende.py` mit Phase `karte` muss `welt_burg.py` mit Phase `setzen` wiederholt werden.
- **Wegekarte:** `burg_planen.py` schreibt auch `Saved/Burg/wegekarte.png` (1 Bildpunkt je Meter). Rot sind die
  Burghöfe und Zwinger, Grün die Burgwege und Straßen. `M_Landschaft` liest sie über Landschaftskoordinaten. In
  den Höfen liegt Pflaster mit Erdflecken, auf Wegen Erde, und dort wächst kein Gras. Die Graskarten entstehen
  jetzt zur Laufzeit (`grass.GrassMap.UseRuntimeGeneration=1` in `DefaultEngine.ini`). Sonst blieben die alten,
  gespeicherten Graskarten stehen.
- **Leistung:** 10,4 ms, also unverändert.
- **Offen:**
  - In der Oberburg wächst noch dünnes Gras in einem Raster. Es verschwindet nur, wenn das Gras ganz
    abgeschaltet ist; die Ursache im Graspass ist nicht gefunden.
  - Mauern und Türme sind glatte Körper aus Bruchstein, ohne Fenster, Schießscharten, Anlauf oder Gesimse.
  - Die Häuser sind schlichte Blöcke ohne Fachwerk, Türen und Fenster.
  - Die Tore haben keine Torflügel.
  - Es gibt keine Treppen auf die Wehrgänge.
  - Die Stadt fehlt noch.

### Welt Drachenstein, Schritt 3b: Burg verfeinert (22.12.2026)

![Oberburg: Steinbau mit Fenstern, Fachwerkhaus, Bergfried](bilder/unreal-2026-12-22-burg2-burghof.jpg)

![Nordtor mit Torflügeln, Schießscharten an Türmen und Torhaus](bilder/unreal-2026-12-22-burg2-start.jpg)

![Freitreppe auf den Wehrgang der Oberburg](bilder/unreal-2026-12-22-burg2-burg_treppe.jpg)

![Gesamtansicht mit Schieferdächern](bilder/unreal-2026-12-22-burg2-burg_see.jpg)

Alles kommt weiter aus `burg_planen.py`: 119 Netze aus rund 12 000 Bauteilen.

- **Öffnungen:** Fenster und Türen bestehen aus einem Gewände (Sturz, Bank, Pfosten aus Quadern, bei
  Fachwerk aus Holz), das 8–18 cm vor der Wand steht. Dahinter liegt eine dunkle Füllung (`MI_Burg_Dunkel`) oder
  bei Türen Holz. Löcher in die Wand werden nicht geschnitten. Im Einzelnen:
  - Palas: Saalfenster mit Mittelpfosten im obersten Geschoss, darunter einfache Fenster und Scharten.
  - Kapelle: hohe Fenster und ein Fenster im Giebel.
  - Steinbauten: Fenster je Geschoss (3,6 m), Portal zur Hofseite.
  - Bergfried: Hocheingang 11 m über dem Palashof zum Hof hin mit Holzpodest, Fenster im obersten Geschoss.
  - Zusammen 518 Fenster und 42 Türen.
- **Wehrbau:**
  - 700 Schießscharten an allen Türmen, in Geschossen alle 4 m versetzt und nur über dem Gelände; dazu eine
    Scharte in jeder zweiten Zinne.
  - Sockel aus Quadern an Mauern und Rundtürmen, Eckquader an Ecktürmen und Steinbauten.
  - In allen elf Toren stehen offene Torflügel aus Bohlen mit Querriegeln.
- **Häuser:**
  - Fachwerk vor dem Putz des Obergeschosses: Ständer etwa alle 1,3 m, Rähm, Brustriegel, Streben in den
    Endfeldern und Fenster in jedem zweiten Feld. Ab 4,2 m Höhe sind es zwei Stockwerke.
  - Im Erdgeschoss Tür und kleines Fenster zum Hof.
  - Schräge Balken sind gekippte Kästen (`neig`); `welt_burg.py` dreht sie um ihre Mitte.
- **Treppen:** Jeder Mauerring bekommt eine gemauerte Freitreppe an der Hofseite (7 Stück). Gewählt wird das
  längste Stück, hinter dem ein Hof liegt, mit 3–10 m Steighöhe und ohne Bauten im Weg. Die Stufen sind 0,3 m tief
  und höchstens 0,2 m hoch, oben liegt ein Podest.
- **Dächer:** Der Schiefer ist jetzt eine eigene Textur (Poly Haven `roof_slates_02`, CC0, über
  `texturen_laden.ps1`), blaugrau getönt.
- **Leistung:** 10,7 ms, vorher 10,4 ms.
- **Offen:**
  - Die Öffnungen sind nicht in die Wand geschnitten, durch Fenster und Tore kommt man nicht hinein.
  - Die Torflügel stehen fest.
  - Die Häuser haben keine Innenräume.
  - Das Restgras im Hof (U7) ist noch da.
  - Gezackte Schatten an Mauern unter den Zinnen.

### Welt Drachenstein, Schritt 4: Stadt und Drachenhafen (22.12.2026)

![Stadt von Süden: Stadtmauer mit Südtor, Fachwerkhäuser, St. Marien, Marktplatz, Hafenbecken](bilder/unreal-2026-12-22-stadt-stadt.jpg)

![Marktplatz mit Stockbrunnen und Ständen, dahinter der Turm von St. Marien](bilder/unreal-2026-12-22-stadt-markt.jpg)

![Hafeneinfahrt mit Hafenturm, Speicher und Kaimauern](bilder/unreal-2026-12-22-stadt-hafen.jpg)

![Giebel eines Schieferhauses aus der Nähe](bilder/unreal-2026-12-22-stadt-giebel.jpg)

Neu ist `Scripts/blender/teil_stadt.py`, das `burg_planen.py` im selben Namensraum ausführt. Es setzt die Regeln
aus `werkzeuge/bau/teil_stadt.py` um; die Hausformen stammen aus `stadthaeuser.gd`. Zusammen sind es jetzt 235 Netze
aus rund 49 000 Bauteilen.

- **Stadtmauer:** 8 m hoch mit Wehrgang und Südtor. Rundtürme mit Kegeldach an den Ecken und alle 70 m, an der Süd-
  und der Hafenecke zwei breite Bastionen mit Zinnen.
- **Häuser:** 215 Fachwerkhäuser, 149 davon an den Gassen und um den Markt, die übrigen dicht in den
  Hinterhöfen, jedes nach der nächsten Gasse ausgerichtet.
  - Aufbau: Erdgeschoss aus Quadern oder Putz, je Obergeschoss 0,35 m vorkragend mit Schwelle und Fachwerk.
  - Dach: Satteldach mit 52°, giebel- oder traufständig, mit Ziegel oder Schiefer.
  - Öffnungen: Tür und Fenster zur Gasse.
  - Freigehalten werden Gassen, Markt, Kirche, Vorburg, Türme und ein Abstand zu den Mauern.
- **St. Marien:** Saalbau aus Quadern mit hohen Fenstern. Der Turm ist 32 m hoch, hat Scharten,
  Schallarkaden und einen Zeltdachhelm aus Schiefer.
- **Marktplatz:**
  - Stockbrunnen: achteckige Stufe und Becken, Brunnenstock.
  - 8 Stände mit Tisch, Pfosten und schräger Plane.
- **Drachenhafen:**
  - Kaimauern um das Becken; die Einfahrt und der Kanal zum Wassertor bleiben offen.
  - Hafenmauer, dazu der Speicherkai mit der Molenpforte.
  - Zwei Rundtürme an der Einfahrt.
  - Speicher aus Holz, drei Kaihäuser am Ostkai.
- **Boden:** Stadtumriss, Markt und Hafenbezirk sind in der Wegekarte Pflaster bzw. festgetretene Erde, ohne
  Gras.
- **Behobene Fehler:**
  - Wegekarte: Sie wurde bisher nie ersetzt. Das Löschen schlug fehl, solange das Landschaftsmaterial sie
    benutzte, und dann blieb die alte Karte stehen. Jetzt wird sie ersetzend eingelesen.
  - Prismen: Die gezogenen Prismen (Dächer, Giebel) waren nach innen gekehrt, die Giebel wirkten dadurch offen
    oder schwarz. Sie werden jetzt gewendet, die Normalen je Fläche neu gesetzt, und die Giebelspitze liegt unter
    der Dachhaut.
- **Leistung:** 11,7 ms (85 fps), vorher 10,7 ms.
- **Noch nicht übernommen:**
  - Torhaus über dem Wassertor, Untergrundhafen, Meereshöhlen.
  - Koggen und Boote, Stege, Kräne, Hafenkram.
  - Hausbäume, Tauben und Tiere.
  - Innenräume.

### Welt Drachenstein, Schritt 4b: Hafen vervollständigt (22.12.2026)

![Nordkai mit Steg, Koggen und Ruderboot](bilder/unreal-2026-12-22-hafen-kai.jpg)
![Torhaus über dem Wassertor](bilder/unreal-2026-12-22-hafen-wassertor.jpg)
![Hafenbecken von der Einfahrt](bilder/unreal-2026-12-22-hafen-becken.jpg)

- **Schiffe und Kräne** kommen aus `Scripts/blender/teil_schiffe.py`. Sie sind aus `szenen/welt/ausstattung.gd`
  übertragen: Rumpf, Kogge, Kastell, Ruderboot, Tretradkran.
  - Jede Form entsteht einmal als Dreiecksliste je Material und landet in `teile.json` unter `formen`.
  - `welt_burg.py` baut daraus mit `AppendBuffersToMesh` ein Netz und setzt es an jedem Liegeplatz ein.
  - Unreal sieht die Dreiecke andersherum als die Vorlage. Die Reihenfolge wird beim ersten Netz geprüft und
    gewendet.
- **Liegeplätze** wie in Godot:
  - vier Koggen im Becken, zwei mit aufgetuchtem Segel und zwei mit lose zum Trocknen gesetztem;
  - zwei Koggen unter vollem Segel in der Bucht;
  - acht Ruderboote an den Stegen;
  - zwei Tretradkräne am Ostkai und am Nordkai.
- **Torhaus über dem Wassertor:**
  - zwei eckige Türme (5 × 5,4 m) mit Scharten, Eckquadern und Zeltdach aus Schiefer;
  - dazwischen auf der Mauerkrone ein Fachwerkhaus, 11,6 m lang, das über die Mauer vorkragt, mit Ziegeldach.
- **Landungsstege:** vier Stege mit Bohlendeck auf Kaihöhe, alle 2,9 m ein Joch aus zwei Pfählen mit Holm.
  In Godot war das ein Fotoscan.
- **Hafenkram:** 28 Fässer, Kisten und Säcke in Gruppen am Nordkai und an der Wand des Speichers. Sie stehen nur
  auf ebenem Kai und lassen den Kaiweg frei.
- **Materialien:** neu sind dunkles Holz, Teer unter der Wasserlinie, Segelleinen und Tauwerk. Die Segel sind
  gestreift, Leinen im Wechsel mit Rotbraun.
- **Kameras:** neu sind `Hafen_Kai` und `Wassertor`.
- **Leistung:** 10,7–11,7 ms (86–94 fps), unverändert gegenüber Schritt 4.
- **Noch nicht übernommen:**
  - Untergrundhafen mit Prahmen und Kran;
  - Meereshöhlen;
  - Karren und Fischernetze am Kai;
  - begehbare Stege (sie haben Kollision, sind aber nicht geprüft).

### Welt Drachenstein, Schritt 5: Bäume und Fernberge (22.12.2026)

![Wald vor der Stadtmauer](bilder/unreal-2026-12-22-wald.jpg)
![Blick nach Westen auf die Fernberge](bilder/unreal-2026-12-22-fernberge.jpg)
![Überblick über Burg, Stadt und Gebirge](bilder/unreal-2026-12-22-ueberblick-gebirge.jpg)

- **Bäume** (`Scripts/welt_baeume.py`): 5211 Exemplare aus zehn Modellen von Poly Haven (CC0), davon 3146 Nadelbäume,
  946 Laubbäume und 1119 Büsche.
  - Die Scans laufen mit voller Dreieckszahl als Nanite-Netze mit Flächenerhalt.
  - Die Verteilung folgt den Regeln aus Godot (`baeume_verteilen.py`): Waldanteil, Dichten, Nadelanteil, Steilheit,
    Schneegrenze.
  - Neu ist ein freies Vorfeld von 18 m um Mauern, Stadt, Hafen und Höfe (Büsche 6 m).
- **Laub- und Rindenmaterial** ersetzen die Materialien aus dem glTF-Import, die nur grau zeichneten. Texturparameter
  im Grundmaterial brauchen eine Vorgabetextur. Ohne sie zeichnet Unreal das graue Ersatzmaterial, ohne Meldung im Log.
  `laub_fuellen.py` füllt den schwarzen Hintergrund der Blatttexturen, damit er in der Ferne nicht ins Laub mischt.
- **Fernberge** (`Scripts/welt_fernberge.py`): Gebirgsketten bis 621 m Höhe, etwa 3 km über den Rand der Region hinaus.
  - Grundlage sind die Höhen aus Godot. Das 40-m-Raster allein ergab Pyramiden, mit Rauschen nur Buckel.
  - `fernberge_erosion.py` verfeinert auf 10 m und rechnet 60 Schritte Flusserosion mit Hangrutschung. Daraus entstehen
    Täler und Grate, die am Rand der Region an das Gelände anschließen.
  - Der Außenrand liegt fest auf höchstens 20 m, sonst stand dort eine graue Wand am Horizont.
  - Vier Glättungsgänge am Ende entfernen das Treppenmuster an den Graten.
  - Das Material hat Fels an Hängen, dunkle Waldflecken, Schnee um 440 m und Luftdunst mit der Entfernung.
  - Das Netz hat keine Kollision und wirft keinen Schatten.
- **Randstreifen der Landschaft:** Unreals Landschaft reicht im Osten und Süden 74–86 m über das Godot-Gelände hinaus.
  Dort waren nur die Randhöhen verlängert, was kastenförmige Stufen ergab. Jetzt liegen dort die Höhen der Fernberge.
  Nach `gelaende_raster.py` muss `fernberge_erosion.py` erneut laufen, sonst sind die Stufen wieder da.
- **Kameras:** neu sind `Wald`, `Wald_Sonne`, `Baum_Nah`, `Laub_Nah`, `Fern_West`, `Fern_Nord` und `Fern_Sued`.
- **Leistung:** 12,7–13,7 ms (73–79 fps), vorher 10,7–11,7 ms. Die 2 ms kosten die Bäume, die Fernberge sind nicht
  messbar.
- **Offen:**
  - Stämme ohne Kollision, kein Wind;
  - einzelne Bäume stehen am Strand im Sand;
  - die Grate der Fernberge sind durch die Glättung etwas weich, schroffer Fels fehlt;
  - die nahen Berge der Region sind glatter als die Fernberge und zeigen Streifen in der Felstextur (U5).

### Welt Drachenstein, Schritt 5c: nahe Berge mit Relief (22.12.2026)

![Nahe Berge und Fernberge im Westen](bilder/unreal-2026-12-22-nahberge.jpg)
![Südwand vom Fuß aus](bilder/unreal-2026-12-22-nahberge-fuss.jpg)
![Überblick](bilder/unreal-2026-12-22-nahberge-ueberblick.jpg)

- **Ursache der Streifen:** Die Randberge aus Godot waren glatte Rampen, bis 160 m hoch. Darauf kachelte eine
  7-m-Textur.
- **Relief** (`Scripts/blender/nahberge_relief.py`, wirkt auf 73 ha): Verwerfung (Vorsprünge und Buchten),
  Flusserosion auf 2 m (Rinnen und Rippen), geneigte Gesteinsbänke.
  - Unverändert bleiben Burgfelsen, Stadt, Bucht, Wege und Nordpass, ebenso die Bauplätze von Gravemarch und
    Gravecrest samt Auffahrt. Das Skript prüft das bei jedem Lauf.
  - Das Gelände weicht hier von Godot ab.
- **Reihenfolge der Höhen:** `gelaende_raster.py`, dann `fernberge_erosion.py` (beide schreiben `hoehen_basis.f32`),
  dann `nahberge_relief.py` (schreibt `hoehen_ue.f32`). Danach `welt_fernberge` (alle), `welt_felsen` (setzen),
  `baeume_verteilen.py` und `welt_baeume` (setzen).
- **Felsmaterial der Landschaft:** nah 7 m, ab 60–250 m Abstand 31 m Kachelgröße. Dazu kommen Gesteinsbänder, eine
  ausgefranste Kante zum Gras und richtig beleuchtete Seitenwände.
- **Fernberge:** Gratrauschen und Felsnormalen; sie waren nach der Glättung zu weich.
- **Felsscans:** 530 alte Exemplare auf den früheren glatten Wänden entfernt, 765 am Burgfelsen bleiben.
- **Kameras:** neu sind `Berg_Sued`, `Berg_West` und `Berg_Nord`.
- **Leistung:** 13,2–14,2 ms (70–76 fps), vorher 12,7–13,7 ms.
- **Offen:**
  - aus der Nähe wirken manche Wände noch weich; es fehlen Felsscans und Geröll am Fuß;
  - einzelne spitze Zacken auf fernen Kämmen;
  - die Flanke von Gravecrest zur Burgseite ist noch recht glatt.

### Welt Drachenstein, Schritt 6: Burg begehbar (22.12.2026)

![Saal im Palas](bilder/unreal-2026-12-22-begehbar-saal.jpg)
![Ritterhaus, Obergeschoss](bilder/unreal-2026-12-22-begehbar-ritterhaus.jpg)
![Kapelle](bilder/unreal-2026-12-22-begehbar-kapelle.jpg)
![Treppe auf die Hafenmauer](bilder/unreal-2026-12-22-begehbar-hafentreppe.jpg)
![Burg von oben](bilder/unreal-2026-12-22-begehbar-oben.jpg)

- **Bau** (`Scripts/blender/teil_begehbar.py`): Wehrgänge mit gemauerten Treppen und Brüstungen, hohle Türme, zehn
  eingerichtete Steinbauten mit Obergeschossen (Palas, Kapelle, Küche, Zeughaus, Stall, Schmiede, Gesindehaus, Lager,
  Ritterhaus, Kanzlei). Öffnungen sind wirklich in die Wand geschnitten.
- **Begehungstest** (`Scripts/burg_begehen.ps1`, etwa 2,5 Minuten): Eine Kapsel in Größe der Spielfigur flutet die Welt
  auf einem 25-cm-Raster. Erreicht sind 318 von 339 Zielen: alle Höfe, alle Innenräume samt Obergeschossen und alle
  Tore außer dem Hafentor, das im Wasser liegt. Der Test muss im Spielmodus laufen, im Editor treffen Strahlen die
  Netze nicht.
- **Kollision:** Sie nutzt das Ersatznetz von Nanite. Das bleibt deshalb in voller Genauigkeit, sonst fehlen dünne
  Treppenstufen.
- **Schatten:** Nanite-Tessellierung ist im Schattendurchgang aus. Dort lief der Speicher über, die Schatten bekamen
  Löcher und Sonne schien durch Mauern und Dächer.
- **Belichtung:** Augenanpassung in engen Grenzen statt fester Belichtung (`PHASE=licht` in `welt_gelaende.py`). In der
  Sonne bleibt das Bild wie bisher.
- **Holz:** Die Maserung läuft jetzt längs der Balken und Bretter.
- **Hafen:**
  - Der Speicher steht längs der Mauer; in Godot steht er quer über Kai und Becken.
  - Ein Bohlensteg führt über den Kanal. In der Fahrrinne lagen neun Felsen, `welt_felsen.py` hält sie jetzt frei.
  - Die Treppe zur Hafenmauer endete im Dach eines Schuppens. Dafür stehen am Ostkai zwei statt drei Schuppen.
- **Gras:** Der Graspass der Landschaft rechnet beim Start teils mit falschen Höhen; dann stand Gras auf dem Meer und in
  Innenräumen. Das Grasmaterial blendet deshalb nach der Wegekarte aus (Rot Höfe, Grün Wege, neu Blau Meer). Warum die
  Höhen anfangs falsch sind, ist nicht geklärt.
- **Leistung:** 13,4–14,4 ms (69–75 fps), vorher 13,2–14,2 ms.
- **Offen:** siehe U6 in `maengel-drachenstein.md`.

### Welt Drachenstein, Schritt 7: Türen, Tore und Feuer (23.12.2026)

![Gesindehaus](bilder/unreal-2026-12-23-feuer-gesindehaus.jpg)

- **Türen und Tore** (`Source/CustodumTest/Umgebung/Tuer.*`, `Interaktion.*`): 23 Türen und Tore öffnen und schließen mit
  Taste E, mit Hinweistext und Klang. Ein Flügel wartet, wenn jemand im Schwenkweg steht.
- **Feuer** (`Feuer.*`, `Scripts/welt_feuer.py`): Flammen aus einer in Blender gerechneten Bildfolge, flackerndes Licht,
  Glut und Klang.
- **Licht:** Die ausgebrannten Kamine kamen von mehrfach gestapelten Lichtern. Beim Neusetzen wurden räumlich
  geladene Akteure nicht gelöscht; das ist behoben. Alle zweigeschossigen Bauten haben jetzt Radleuchter in jedem Geschoss.
- **Test** (`Scripts/tueren_pruefen.ps1`): 104 Prüfungen bestanden.

### Welt Drachenstein, Schritt 7b: Maßstab (23.12.2026)

![Tür der Kanzlei](bilder/unreal-2026-12-23-massstab-tuer.jpg)
![Raum in der Kanzlei](bilder/unreal-2026-12-23-massstab-raum.jpg)
![Markt](bilder/unreal-2026-12-23-massstab-markt.jpg)
![Wald](bilder/unreal-2026-12-23-massstab-wald.jpg)

Die Spielfigur ist 1,68 m groß und war nie das Problem. Vier andere Dinge verzerrten den Maßstab:

| | vorher | jetzt |
|---|---|---|
| Spielkamera | 90° Bildwinkel, Drehpunkt 0,98 m hoch, 3 m Abstand | 70°, 1,48 m, 3,5 m |
| Portale einfacher Bauten | 1,5 × 2,6 m | 1,15 × 2,1 m |
| Portale Palas / Kapelle | 2,0 × 3,4 m | 1,7 × 2,7 m / 1,6 × 2,6 m |
| Nadelbäume | 11–20 m, die Hälfte hochskalierte Jungbäume | 16–32 m, nur alte Bäume |
| Laubbäume | 6–12 m, hochskalierte Kleinbäume | 4–21 m, Mitte 15 m, große aus `jacaranda_tree` |
| Hofpflaster | Kachel 1,8 m | 1,3 m |

- Der Weitwinkel ließ die Figur vorn riesig und Räume, Mauern und Bäume dahinter klein wirken. Die Raummaße selbst sind
  unverändert (etwa 3,6 m von Boden zu Boden, Säle ab 10 m Länge).
- Jungbäume stehen jetzt als Unterwuchs in ihrer wirklichen Größe (2–8 m).
- Innen liegen Steinplatten (Palas, Kapelle, Küche) und Pflaster (Stall, Schmiede) statt Mauersteinen auf dem Boden.
- **Werkzeuge:** `Scripts/kamera_einstellen.py` (nach `spielfigur_mm_bauen.py` erneut ausführen),
  `Scripts/massstab_fotos.ps1` (Bilder mit Figur und Spielkamera), `Source/CustodumTest/Werkzeug/Eigenschaften.*`.
- **Prüfung:** Türtest 104 von 104, Begehung 318 von 339 Zielen wie vorher, Leistung 14,2–15,1 ms (66–70 fps).

### Welt Drachenstein, Schritt 8: Begehbare Stadthäuser, Bleiglas, Brunnen (23.12.2026)

![Schenke](bilder/unreal-2026-12-23-schenke.jpg)
![Kammer im Obergeschoss](bilder/unreal-2026-12-23-kammer.jpg)
![Marktbrunnen](bilder/unreal-2026-12-23-brunnen.jpg)

- **Stadthäuser** (`Scripts/blender/teil_haeuser.py`): 8 der 215 Häuser haben innen Erdgeschoss und erstes Obergeschoss
  mit beweglicher Tür, Treppe, Kamin, Möbeln und Licht: drei Wohnhäuser, dazu Schenke, Krämer, Böttcher, Weber und
  Schreiber. Gewählt werden nur Häuser auf ebenem Grund, in deren Räume kein Nachbardach ragt. Alle anderen
  Häuser sind unverändert. Weitere Geschosse und der Dachboden sind noch zu.
- **Kollision:** Massive Stadthäuser behalten die vereinfachte Kollision. Begehbare liegen in eigenen Netzen
  (`Stadt_Offen…`) mit genauer Kollision, sonst verschließt die Vereinfachung die Türöffnungen.
- **Glas:** `MI_Burg_Scheibe` (durchscheinendes Bleiglas) in Palas, Kapelle und begehbaren Häusern, `MI_Burg_Glas`
  (undurchsichtig, für Nanite) an allen übrigen Fenstern. Einfache Burgbauten behalten offene Fenster mit Holzkreuz.
- **Marktbrunnen:** hohles Becken mit spiegelndem Wasser statt dunkler Bretter.
- **Palas:** Wandleuchter an der Rückwand und im Saal, Radleuchter gleichmäßig bis ans untere Saalende.
- **Prüfung:** Türtest 136 von 136; Begehung 334 von 355 Zielen, alle 16 Hausgeschosse erreichbar (die 21 fehlenden
  sind so viele wie vorher); Leistung 14,2–15,1 ms (66–70 fps), unverändert.

### Welt Drachenstein, Schritt 9: Räume eingerichtet (23.12.2026)

![Burgküche](bilder/unreal-2026-12-23-raum-kueche.jpg)
![Lager](bilder/unreal-2026-12-23-raum-lager.jpg)
![Schenke](bilder/unreal-2026-12-23-raum-schenke.jpg)

- **Einrichtung** (`Scripts/blender/teil_einrichtung.py`): Jeder Raum bekommt Möbel nach seiner Nutzung (`burg_ausstatten`,
  `haus_ausstatten`). Eine Belegungsprüfung hält Türen, Treppen, Fenster und Wege frei. Dazu kommen gedeckte Tische, gefüllte
  Regale, Kräuter und Schinken an Stangen, Kessel über dem Feuer, Wandbehänge, Waffen und Kleider an der Wand.
- **Modelle:** 23 weitere von Poly Haven (CC0, siehe `Quellen/Modelle/QUELLEN.md` im Testprojekt), insgesamt 845 gesetzte
  Stücke. Krüge, Säcke, Brot, Käse, Kräuter u. a. sind eigene Drehformen; ein Prüflauf bricht ab, wenn eine Form umgestülpt ist.
- **Licht:** zweite Reihe Radleuchter im Palas (Erdgeschoss und erstes Obergeschoss), die Rückseite ist nicht mehr dunkel.
- **Prüfung:** Türtest 136 von 136; Begehung 334 von 355 Zielen, wie vorher; Leistung 14,3–15,1 ms (66–70 fps).
- **Offen:** Große Säle (Palas-Erdgeschoss, Gesindehaus, Schmiede) haben noch viel freie Bodenfläche. Brot, Säcke, Kräuter und
  Kleider sind einfache Formen ohne Scan-Oberfläche.

### Welt Drachenstein, Schritt 10: Bergfried und Turmplattformen (23.12.2026)

![Kammer im Bergfried](bilder/unreal-2026-12-23-bergfried-kammer.jpg)
![Plattform des Bergfrieds](bilder/unreal-2026-12-23-bergfried-plattform.jpg)
![Blick auf die Stadt](bilder/unreal-2026-12-23-bergfried-blick.jpg)

- **Bergfried** (`Scripts/blender/teil_turm.py`): 3 m dicke Mauern, zehn Geschosse vom Keller bis zur Türmerstube, darüber die
  Plattform mit Feuerkorb und Schutzdach. Zwei Hocheingänge führen vom Wehrgang der Kernburg hinein, ebenerdig gibt es
  keinen. Jedes Geschoss ist nach seiner Nutzung eingerichtet (Wache, Waffen, Vorrat, Schlafboden, Stube, Archiv, Kammer …).
- **Turmplattformen:** Kragtreppen an der Innenwand führen in 18 Wehrtürmen aus der Stube auf die Plattform. Laufbreite 95 cm,
  in kleinen Türmen 85 cm.
- **Turmtüren:** Streift eine Mauer den Turm nur schräg, lief die Türöffnung bisher an der Stube vorbei; acht solche Türen haben
  jetzt einen Durchgang. Der Sturz richtet sich nach dem Wehrgang davor, Brüstungen ragen nicht mehr in die Stuben. Dadurch sind
  auch alle Wehrgänge der Oberburg und der Durchgang Süd erreichbar.
- **Boolesche Schnitte:** Körper einer Gruppe dürfen sich nicht überlappen, sonst bleiben Flächen stehen. `ab_loch` teilt die
  Gruppen deshalb nach einer Überlappungsprüfung ein.
- **Prüfung:** Türtest 144 von 144; Begehung 371 von 385 Zielen (vorher 334 von 355), Plattformen jetzt auf 40 cm genau
  geprüft; Leistung 14,1–15,0 ms (66–71 fps), unverändert.
- **Offen:** Der Turm bei 57 −228 hat eine Treppe, sein Wehrgang (Ring 27/28) aber keinen Zugang. Im Torturm bei 29 −43 nehmen die
  Türen den Platz für die Treppe. Der Palas-Eckbau und zwei Palastürme ohne Wehrgang sind weiter massiv. Die Geschosse des
  Bergfrieds haben noch viel freie Bodenfläche.

### Welt Drachenstein, Schritt 11: Treppenturm und restliche Wehrgänge (23.12.2026)

![Treppenturm der Vorburg](bilder/unreal-2026-12-23-treppenturm-hof.jpg)
![Burg von oben](bilder/unreal-2026-12-23-burg-oben.jpg)

- **Treppenturm der Vorburg** an der Stelle der Godot-Fassung (19,6 / 133,1; Radius 5 m): Beide Mauern enden in seiner Wand. Innen
  führt eine Wendeltreppe an der Wand 12,4 m vom unteren zum oberen Wehrgang, darüber liegt eine Plattform mit Zinnen.
  Abweichend von Godot ist er rund statt achteckig und hat keine Tür zum Hof. Dieselbe Treppe steckt im Rundturm zwischen Vorburg
  und Mittelburg (`treppenschacht` in `teil_turm.py`). Der Bau in der Ecke (Schmiede) ist wie in Godot gekürzt.
- **Zwei Rundtürme der Oberburg** standen neben der Mauer; `auf_mauer` rückt sie auf die Achse. Der Wehrgang führt hindurch.
- **Mauerstöße:** Endet eine Mauer an einer anderen auf gleicher Höhe, wird deren Brüstung dort geöffnet (`mauerstoesse`).
  Liegt ein Wehrgang höher als die Turmstube, führen Stufen hinter der Tür hinunter (`schwellenstufen`).
- **Vortor** setzt zwei Meter weiter nördlich an, weil es genau die Ecke des Torturms traf; Stufen führen vom Wehrgang der Oberburg hinunter.
- **Haus über dem Wassertor** ist hohl; der Wehrgang der Ringmauer läuft durch beide Türme und das Haus.
- **Prüfung:** Begehung 391 von 391 Zielen (vorher 371 von 385), Türtest 144 von 144, Leistung 14,2–15,1 ms (66–70 fps). Das
  Hafentor ist kein Ziel mehr, weil es ein Wassertor ist und zu Fuß nicht erreichbar sein soll.
- **Offen:** Das Haus über dem Wassertor ist noch leer. Palas-Eckbau und zwei Palastürme ohne Wehrgang sind weiter massiv.

### Welt Drachenstein, Schritt 12: Hofeingang, Mauerstöße, Felsen (23.12.2026)

![Eingang des Treppenturms](bilder/unreal-2026-12-23-treppenturm-tuer.jpg)
![Felsen zwischen Vorburg und Mittelburg](bilder/unreal-2026-12-23-schlucht.jpg)

- **Treppenturm der Vorburg** hat eine Tür zum Hof. Die Treppe beginnt am Hofboden, hat ein Podest am unteren Wehrgang und
  endet am oberen. Die Freitreppe neben dem Tor entfällt, ebenso die Stufen auf der Mauer zur Mittelburg (Krone jetzt eben).
- **Keine Freitreppen in den Zwingern** und an der Ringmauer (`OHNE_AUFGANG`). Diese Wehrgänge erreicht man nur über Türme und
  andere Mauern.
- **Mauerstöße:** Eine Mauer, die an eine andere stößt, endet knapp in deren Außenfläche (`mauerstreifen`, Beiwert `an`). Knicke
  sind auf Gehrung geschnitten. Die doppelte Mauer zwischen Vorburg und Mittelburg ist entfernt.
- **Zwei Zwingertürme am Palas** stehen jetzt auf der Mauer statt daneben.
- **Schmiede:** Der Kamin lag nach dem Kürzen außerhalb der Wand und steht jetzt gegenüber dem Eingang.
- **Felsen:** `felsen_verteilen.py` prüft jeden Fels mit seiner echten Form gegen das Gelände: Der Rand muss im Boden stecken,
  Mauern, Türme und Häuser bleiben frei. Was nirgends passt, entfällt (611 statt 756 Felsen). Reihenfolge nach Änderungen am
  Gelände oder an der Burg: erst `burg_planen.py`, dann `felsen_verteilen.py`, dann `welt_felsen` (Phase „setzen“).
- **Prüfung:** Begehung 376 von 376 Zielen (weniger Ziele, weil Freitreppen entfallen sind), Türtest 148 von 148, Leistung
  14,2–15,1 ms (66–71 fps). Türtest und Leistung liefen vor dem letzten Aussortieren von 18 Felsen.
- **Offen:** Zwischen den Felsscans ist an der Ringmauer viel glatte Felswand zu sehen.

### Welt Drachenstein, Schritt 13: Felswand des Burgfelsens (23.12.2026)

![Nordspitze vom Wasser](bilder/unreal-2026-12-23-felswand-nord.jpg)
![Ringmauer im Osten](bilder/unreal-2026-12-23-felswand-ost.jpg)

- **Ursache der glatten Wand:** Die Landschaft hat je Meter nur einen Höhenwert, eine Steilwand bleibt damit immer glatt.
  Einzelne Felsscans davor wirkten wie Flecken.
- **Felsmantel** (`felsmantel_bauen.py`): Das Gelände wird an allen Hängen ab etwa 45 Grad als Abstandsfeld mit 20 cm Raster
  nach außen verschoben: Pfeiler und Rinnen, geneigte Schichten, Kluftblöcke in zwei Größen und die Höhenkarte der
  Felstextur. Wo es flacher wird, taucht er in den Boden ein; er kann daher nicht schweben. 97 Kacheln, 2,4 Mio.
  Flächen, Nanite. Unter Mauern, Türmen und Häusern sowie in der Fahrrinne zum Wassertor bleibt er weg.
- **Material** (`welt_material.py`): Landschaft und Felsmantel benutzen dasselbe Felsgestein und gehen ohne Farbkante ineinander
  über. Dazu kommen dunkle Fugen, Erde und Gras auf Absätzen und ein nasser Streifen über dem Wasser.
- **Felsscans:** Die Wandscans entfallen, 173 Blöcke bleiben und sind auf das Graubraun des Burgfelsens getönt.
- **Reihenfolge** nach Änderungen an Gelände oder Burg: `burg_planen.py`, `felsmantel_bauen.py` (7 min), `felsen_verteilen.py`,
  dann `welt_felsmantel` und `welt_felsen` (Phase „setzen“).
- **Prüfung:** Begehung 376 von 376, Türtest 148 von 148, Leistung 14,2–15,1 ms (66–70 fps), unverändert.
- **Offen:** Aus wenigen Metern Abstand wirken die Kanten im Schatten noch etwas weich.

### Welt Drachenstein, Schritt 14: Haus über dem Wassertor (23.12.2026)

![Zoll- und Wachstube](bilder/unreal-2026-12-23-wassertorhaus-innen.jpg)
![Kettenwinde](bilder/unreal-2026-12-23-wassertorhaus-winde.jpg)

- **Nutzung** (`teil_wassertorhaus.py`): Zoll- und Wachstube. Zum Becken hin die Kettenwinde und verwahrte Waren, gegenüber der
  Zolltisch mit Waage, Zollbuch und Kasse, am anderen Ende Tisch, Pritsche und Waffen der Wache.
- **Sperrkette:** Das Haus kragt über die Mauer vor. Die Kette läuft von der Welle durch den Boden des Überstands an der Seite des
  Torbogens bis unter Wasser. Winde und Kette stehen fest, sie lassen sich noch nicht bedienen.
- **Kohlenbecken statt Kamin**, damit kein Schlot durch den Fachwerkbau über dem Tor muss.
- **Fenster:** Außen aufgesetzte Fenster und echte Öffnungen lagen gegeneinander versetzt. Jetzt liefert das Fachwerk die Lage
  aller 16 Öffnungen, mit Bleiglas und Fensterbrett.
- **Papiere** auf allen Schreibtischen fehlten, weil Teile unter 1 cm Dicke beim Bauen wegfallen; sie liegen jetzt als Stapel da.
- **Prüfung:** Begehung 379 von 379 (drei neue Ziele im Haus), Türtest 148 von 148, Leistung 14,1–15,0 ms (67–71 fps).

### Welt Drachenstein, Schritt 15: Häuser für Figuren und Aufgaben (23.12.2026)

![Bauhütte](bilder/unreal-2026-12-23-burghaus-bauhuette.jpg)
![Schreibstube](bilder/unreal-2026-12-23-burghaus-schreibstube.jpg)

**Entscheidung:** Von den 30 Fachwerkhäusern der Burg sind nur die begehbar, in denen eine Figur oder Aufgabe wohnt. Die anderen 24
bleiben Kulisse.

| Haus | Ort | Wofür |
|---|---|---|
| Kammerhüter | Vorburg, nahe dem Tor | Aufnahme, Namensbuch, Kleiderkammer |
| Bauhütte | Vorburg | Hedda Brunn, Knappenprüfung Handwerk (Eckstein) |
| Anwärterhaus | Vorburg | Maren Sell, Fenn, erstes Bett des Spielers |
| Wachstube | Mittelburg | Wachführer Ivo Grend |
| Schreibstube | Mittelburg | Odo Hesse, Knappenprüfung Lesen |
| Krankenstube | Mittelburg | Heilung; noch ohne Figur |

- **Weitere Häuser öffnen:** Eintrag in `BURGHAEUSER` (`burg_planen.py`), mindestens 7 x 8,7 m. Steht ein Turm oder eine Mauer im
  Raum, bricht der Plan mit einer Meldung ab.
- **Aufbau:** Stadt und Burg benutzen denselben Hausbau (`haus_hohl` in `teil_haeuser.py`): Stube, Treppe, Kammer, Tür mit Flügel.
- **Noch offen:** Die Figuren selbst stehen noch nicht in der Unreal-Welt. In der Vorburg ragt ein Rundturm in ein geschlossenes Haus
  (45, 183); von außen ist das nur ein Anschluss.
- **Prüfung:** Begehung 391 von 391, Türtest 172 von 172, Leistung 14,1–15,0 ms (67–71 fps).

### Welt Drachenstein, Schritt 16: Mauerwerk und Werkstein (23.12.2026)

![Vorher](bilder/unreal-2026-12-23-mauerwerk-vorher.jpg)
![Nachher](bilder/unreal-2026-12-23-mauerwerk-nachher.jpg)

**Entscheidung:** Figuren kommen erst später in die Welt; zuerst wird weiter gebaut und verbessert.

- **Wiederholung:** `M_Stein` (`testlevel_bauen.py`) mischt zwei Ausschnitte derselben Textur. Die Grenze folgt der Höhenkarte, also den
  Fugen. Bei Ziegeln, Schiefer und Pflaster trifft der Versatz das Raster, damit die Reihen gerade durchlaufen.
- **Alterung:** große helle und dunkle Flecken und Regenspuren an senkrechten Wänden. Das Rauschen liegt in Weltkoordinaten, gleiche
  Bauteile sehen deshalb verschieden aus. Regler je Oberfläche: Tabelle `ABWECHSLUNG`.
- **Rauschtextur:** selbst erzeugt mit `Scripts/blender/rauschen_bauen.py`.
- **Werkstein:** Gewände von Türen, Fenstern und Scharten sowie Hausecken bestehen aus einzelnen behauenen Steinen im Verband.
- **Fachwerk:** Schwellbalken verdecken die Dielenstirnen der offenen Häuser.
- **Noch offen:** Große Torbögen und Kamine nutzen weiter das Quadermuster. Die Regenspuren laufen auch über Innenwände; das Material
  unterscheidet innen und außen nicht. Die Schlammflecken im Hofpflaster haben harte Ränder.
- **Prüfung:** Begehung 391 von 391, Türtest 172 von 172, Leistung 14,3–15,1 ms (66–70 fps; vorher 14,1–15,0 ms).

### Welt Drachenstein, Schritt 17: Burghöfe (23.12.2026)

![Vorher](bilder/unreal-2026-12-23-burghof-vorher.jpg)
![Nachher](bilder/unreal-2026-12-23-burghof-nachher.jpg)
![Vorburg von oben](bilder/unreal-2026-12-23-burghof-oben.jpg)

- **Hofboden:** Der Plan schreibt eine Hofkarte (`Saved/Burg/hofkarte.png`, 0,2 m je Bildpunkt: Schmutz, Stroh, Nässe). Schmutz liegt
  dort, wo er entsteht: auf Fahrwegen, Trampelpfaden zwischen Türen und Brunnen, am Mauerfuß, an Tränke und Mist. `M_Landschaft` franst
  die Ränder mit Rauschen und den Pflasterfugen aus. In den Radspuren steht Wasser. Die Grasmaske blieb unverändert.
- **Ausstattung:** `Scripts/blender/teil_hof.py` stellt 192 Stücke auf vier Höfe, die Plätze stammen aus der Godot-Welt: Ziehbrunnen,
  Karren, Leiterwagen, Holzstapel, Heu, Mist, Tränken, Werkplätze, Waffenständer, Zielscheiben, Beete, Wäsche, Fässer und Kisten.
  Jedes Stück wird gegen Bauten, Türen, Wege und Treppen geprüft und rückt sonst an die nächste freie Stelle.
- **Heutextur:** selbst erzeugt mit `Scripts/blender/heu_bauen.py`.
- **Tore:** Gewände aus Werkstein im Verband, außen ein Segmentbogen aus Keilsteinen, innen Eichenbalken als Sturz. Die Durchfahrt ist
  gleich breit, am Bogenansatz aber niedriger.
- **Noch offen:** Die Radspuren sind nur gemalt, der Boden bleibt flach. Tiere fehlen. Kamine nutzen weiter das Quadermuster.
- **Prüfung:** Begehung 391 von 391, Türtest 172 von 172, Leistung 14,2–15,1 ms (66–70 fps; vorher 14,3–15,1 ms).

### Welt Drachenstein, Schritt 18: Dächer (24.12.2026)

![Giebel vorher, älterer Stand](bilder/unreal-2026-12-24-dach-giebel-vorher.jpg)
![Giebel nachher](bilder/unreal-2026-12-24-dach-giebel-nachher.jpg)
![Vorburg vorher](bilder/unreal-2026-12-24-dach-vorburg-vorher.jpg)
![Vorburg nachher](bilder/unreal-2026-12-24-dach-vorburg-nachher.jpg)
![Schornstein](bilder/unreal-2026-12-24-dach-schornstein.jpg)
![Dachreiter der Burgkapelle](bilder/unreal-2026-12-24-dach-dachreiter.jpg)
![Stadt](bilder/unreal-2026-12-24-dach-stadt.jpg)

- **Deckung:** Jeder Schiefer und jeder Ziegel ist ein eigenes Stück mit Dicke, Überdeckung und kleinen Fehlern. Schiefer liegt in
  altdeutscher Deckung, unten große und oben kleine Steine; Biberschwänze gibt es in vier Schnitten. Dazu Firstziegel im Mörtel,
  Bleirollen auf den Graten, Schalung und Sparren unter dem Überstand (`Scripts/blender/dachform.py`).
- **Umfang:** 295 Dächer, davon 218 verschiedene, 17,5 Millionen Dreiecke in Nanite. Gleiche Dächer teilen sich ein Netz.
- **Form:** flacher Fuß an der Traufe, leicht durchhängende Firste, 63 Krüppelwalme, 418 Gauben, 232 Schornsteine, Wetterfahnen und
  ein Dachreiter mit Glocke auf der Burgkapelle. Der Überstand richtet sich nach den Nachbarhäusern
  (`Scripts/blender/teil_dach.py`).
- **Giebel:** Fachwerk mit Fenster oder Ladeluke statt leerer Putzflächen.
- **Schornsteine:** Backstein (Poly Haven, CC0), verputzt oder aus kleinen Bruchsteinen, mit Gesims und Bleikragen.
- **Material:** `M_Deckung` (`Scripts/welt_daecher.py`) färbt jedes Stück einzeln und legt Moos auf die Nordseite, dazu Flechten und Ruß.
  In der Ferne mischen sich die Farben, damit nichts griselt.
- **Weg nach Unreal:** Der Plan schreibt Netzdateien, die C++-Funktion `Netzdatei.einlesen` legt daraus die Netze an. Unveränderte
  Dächer erkennt sie an der Prüfsumme und überspringt sie.
- **Marktstände:** gespannte Planen oder Bretterdach statt flacher Platten.
- **Schatten:** `r.Shadow.Virtual.SMRT.TexelDitherScaleDirectional=4` beseitigt die Sägezähne an Fachwerk und Traufen.
- **Noch offen:** Die vorstehende Firstreihe der Schieferdächer wirkt von der Rückseite fast schwarz. Rauch und Waren auf den
  Marktständen kamen in Schritt 19 dazu.
- **Prüfung:** Begehung 391 von 391, Türtest 172 von 172, Leistung 14,0–14,8 ms (67–72 fps; vorher 14,2–15,1 ms).

### Welt Drachenstein, Schritt 19: Rauch und Marktwaren (24.12.2026)

![Rauch über den Dächern](bilder/unreal-2026-12-24-rauch-daecher.jpg)
![Burg und Stadt mit Rauchfahnen](bilder/unreal-2026-12-24-rauch-burg.jpg)
![Marktplatz](bilder/unreal-2026-12-24-markt-platz.jpg)
![Obst und Gemüse](bilder/unreal-2026-12-24-markt-obst.jpg)
![Käse, Butter, Eier und Honig](bilder/unreal-2026-12-24-markt-kaese.jpg)
![Bäcker](bilder/unreal-2026-12-24-markt-baecker.jpg)
![Töpfer](bilder/unreal-2026-12-24-markt-toepfer.jpg)
![Kessler](bilder/unreal-2026-12-24-markt-kessler.jpg)

- **Rauch:** 118 Fahnen über Burg und Stadt: über den 20 Schloten mit brennendem Kamin, über gut einem Drittel der übrigen
  Schornsteine und zart über den Feuerkörben. Der Rauch ist selbst simuliert und mit Licht aus sechs Richtungen gerendert
  (`Scripts/blender/rauch_bauen.py`), deshalb scheint die Sonne richtig hinein.
- **Wind:** `M_Rauch` (`Scripts/welt_feuer.py`) legt die Fahnen in den Westwind, mit Böen, zum Ende breiter und dünner. Jede Fahne ist
  eine Kette aus knapp 30 überlappenden Ballen, die sich einzeln zur Kamera drehen. Ein durchgehender Streifen faltete sich zu
  Nadeln, sobald die Fahne auf das Auge zeigte.
- **Marktwaren:** acht Stände mit Obst und Gemüse, Käse, Fisch, Körben und Seilen, Tuch, Töpfen, Brot und Metallwaren, zusammen
  1470 Stücke aus 132 Netzen.
- **Weg der Waren:** Nach einer Änderung laufen die Skripte in dieser Reihenfolge:
  1. `Scripts/waren_laden.py` holt die freien Modelle (Liste in `waren_quellen.json`).
  2. `Scripts/blender/waren_bauen.py` räumt sie auf: Unterlage weg, echte Größe, weniger Dreiecke. `waren_formen.py` baut dazu, was es
     frei nicht passend gibt, etwa Käse, Butter, Würste, Brezeln, Tuchrollen, Seile, Besen und Sackfüllungen.
  3. `Scripts/blender/waren_legen.py -- <Stand>` belegt einen Stand (0 bis 7). Schüttgut fällt mit Physik in Körbe und Kisten.
  4. `Scripts/blender/burg_planen.py`, dann `welt_waren` (`PHASE=alle`) und `welt_burg` (`PHASE=setzen`) in Unreal.
- **Lizenzen:** 40 Modelle stehen unter CC BY 4.0, 39 Modelle und Texturen unter CC0. Titel, Autor und Quelle stehen im Testprojekt in
  `Quellen/Waren/QUELLEN.md`. Die CC-BY-Modelle müssen im Abspann des Spiels genannt werden.
- **Werkzeuge:** `welt_fotos.ps1` nimmt alle Kameras in einem Spielstart auf; dieselbe Kamera mehrmals genannt ergibt eine Bildfolge im
  Abstand `-Takt`. `spieltest.ps1 -Kameras 'Markt Burg'` misst an Fotokameras, je mit und ohne Rauch und Waren.
- **Leistung:** An den gemessenen Kameras kostet der Rauch höchstens 0,2 ms, die Waren etwa 0,1 ms.
- **Noch offen:** Die Waren sind nur Kulisse, man kann sie weder kaufen noch nehmen. In den Innenräumen sind Brot, Säcke und Kräuter
  weiter einfache Formen; die neuen Modelle können sie ersetzen.
- **Prüfung:** Begehung 391 von 391, Türtest 172 von 172, Leistung 14,0–15,1 ms (66–71 fps; vorher 14,0–14,8 ms).

### Welt Drachenstein, Schritt 20: Alle Gebäude (25.12.2026)

![Marktplatz vorher und nachher](bilder/unreal-2026-12-25-markt-vergleich.jpg)
![Hof des Palas vorher und nachher](bilder/unreal-2026-12-25-palas-vergleich.jpg)
![Burg und Hafen](bilder/unreal-2026-12-25-burg.jpg)
![St. Marien](bilder/unreal-2026-12-25-kirche.jpg)
![Speicher am Hafen](bilder/unreal-2026-12-25-speicher.jpg)
![Saal im Palas](bilder/unreal-2026-12-25-palas-saal.jpg)
![Wohnstube in der Stadt](bilder/unreal-2026-12-25-wohnstube.jpg)
![Burgküche](bilder/unreal-2026-12-25-kueche.jpg)
![Schlafsaal der Ritter](bilder/unreal-2026-12-25-schlafsaal.jpg)
![Turmstube mit Treppe](bilder/unreal-2026-12-25-turmstube.jpg)
![Schlafkammer im Turm](bilder/unreal-2026-12-25-turmkammer.jpg)
![Treppenturm der Mittelburg](bilder/unreal-2026-12-25-treppenturm.jpg)

Bisher waren die Bauten glatte Körper mit aufgemalten Einzelheiten. Jetzt besteht jedes Gebäude außen und innen aus einzelnen
Bauteilen, die Blender aus dem Bauplan formt.

- **Fachwerkhäuser:** 245 Häuser mit gebeilten Balken, Holznägeln, Vorkragungen, Fenstern, Läden und Türen. Die Gefache sind
  verputzt, aus Ziegeln oder aus Lehm, die Erdgeschosse gemauert. Balkenbild, Farben und Schäden wechseln von Haus zu Haus
  (`teil_fassade.py`, `hausform.py`, `fassaden_bauen.py`).
- **Steinbauten, Türme und Mauern:** Gewände, Gesimse, Rundbogenfriese, Eckquader, Zinnen, Schießscharten, Strebepfeiler, Säulen
  und Treppen aus einzelnen Steinen. St. Marien und der Marktbrunnen sind neu gebaut (`teil_steinwerk.py`, `steinform.py`,
  `steinwerk_bauen.py`).
- **Hafen:** sechs Speicher mit Ladeluken und Seilzug, zwei Kaihäuser, zwei Tretradkräne, Kaimauern mit Deckplatten, vier Stege,
  40 Poller, dazu das Torhaus über dem Wassertor.
- **Innenräume:** Dielen, Balkendecken, Treppen, Fachwerkwände, Kalkputz und Kamine aus Werkstein (`teil_innen.py`,
  `zimmerwerk.py`). Neuer Hausrat aus `moebel_formen.py`: 91 Betten mit Bettzeug, 77 Tische, 85 Bänke und 70 Regale, dazu Kleider,
  Teppiche, Wandteppiche, Leuchter, Bücher, Kräuter und Gefäße. Die Muster der Teppiche und Decken stammen von gemeinfreien
  Museumsfotos (CC0, `Quellen/Waren/QUELLEN.md`).
- **Türme innen:** 53 Turmstuben und zwei Treppentürme sind ausgebaut: Balkendecken auf Stützen mit Kopfbändern, Rad- und
  Wandleuchter, Korbbögen über den Türen und durchlaufende Geländer. Dazu kommen 385 Stücke Ausrüstung, von Betten und Truhen bis
  zu Fässern, Schilden und Brennholz. 105 Schießscharten sitzen jetzt in Nischen, die sich nach innen weiten, die meisten mit einem
  Sturz aus Eiche (`teil_turmstube.py`, `teil_turm.py`). Häuser, die in einen Turm hineinragten, enden nun an seiner Mauer.
- **Fels im Treppenturm:** Im Treppenturm der Mittelburg stand der gewachsene Fels bis 6,8 m hoch im Schacht. `gelaende_hoehen.py`
  hebt die Landschaft dort aus, nach der Liste `aushub` in `mauern.json`. Der Plan rechnet weiter mit dem Gelände davor. Auf der
  Hofseite deckt ein Ring aus Steinplatten den Rand ab.
- **Licht in den Räumen:** Fensternischen und Balkendecken waren am Tag schwarz. Lumen merkt sich das Licht je Netz auf wenigen
  Karten, und die Innenausbauten waren zu große Netze. Jetzt hat jeder Raum eigene Netze mit bis zu 32 Karten, und die 245 Nischen
  sind gekalkt. Der Import wartet, bis Unreal die Karten gerechnet hat (`Netzdatei::Fertigrechnen`). Fehlende Karten zeigt
  `welt_fotos.ps1` mit `FOTO_BEFEHLE='r.Lumen.Visualize 5'` rosa oder gelb, `lichtkarten_pruefen.py` listet sie auf.
- **Schwarze Wände in den Türmen:** Lumen verfolgt seine Strahlen an einem vereinfachten Ersatznetz. Ab Werk darf es um 2 % der
  Netzgröße abweichen, bei einem Turm fast ein Meter: Wände lagen quer im Raum und verdeckten die richtigen. Jetzt nutzen alle
  Grundkörper ihre vollen Dreiecke, Fassaden und Dachstühle weichen höchstens 0,15 % ab, der Innenausbau 8 mm
  (`Netzdatei::StrahlnetzGenau`). Der Speicher dafür (`r.RayTracing.ResidentGeometryMemoryPoolSizeInMB`) steht auf 1000 statt
  400 MB, gemessen wurden 260 bis 630 MB. Langsamer ist dadurch nichts geworden.
- **Mauerstein ohne Raster:** In `M_Stein` (`testlevel_bauen.py`) wandert der Ausschnitt der Textur alle zwei Meter weiter, die
  Grenze folgt den Fugen. Der helle Stein, der sich auf großen Mauern im Raster wiederholte, ist damit weg.
- **Fels an eckigen Türmen:** Der Felsmantel rechnete eckige Türme als Kreise, an den Ecken stachen Felsspitzen durch die Mauer.
  Er kennt jetzt ihren Grundriss.
- **Umfang:** 419 Netze der Grundkörper, 1223 Netze für Fassaden, Steinwerk und Innenausbau, 302 für die Dächer, 1871 Stücke
  Einrichtung und 401 Lichter.
- **Bauablauf nach Änderungen am Plan:** `burg_planen.py`, `fassaden_bauen.py`, `steinwerk_bauen.py`, dann in Unreal `welt_burg`
  (`netze`), `welt_daecher` (`netze`), `welt_fassaden` (`netze`) und `welt_burg` (`setzen`). Eingelesen wird nur, was sich geändert hat.
  Ändert sich der Aushub, zusätzlich `welt_fernberge` (`landschaft`).
- **Noch offen:** Palas-Eckbau und zwei Palastürme sind innen massiv. Kräne, Seilzüge und die Winde am Wassertor sind nicht
  bedienbar. Die großen Säle und einige Geschosse im Bergfried haben noch viel freie Fläche. Enge Winkel zwischen Turm und Haus
  sind am Nachmittag sehr dunkel.
- **Prüfung:** Begehung 442 von 442, Türtest 172 von 172. Leistung am Prüfpunkt mit Spielfigur 14,0–14,9 ms (67–71 fps; vor
  Schritt 20 14,0–15,1 ms), Markt 9,2 ms, Ansicht vom Meer 10,6 ms, Innenräume und Turmstuben 10,7–14,1 ms (71–93 fps).

### Welt Drachenstein, Schritt 21: Kapelle (25.12.2026)

![Kapelle vom Palashof](bilder/unreal-2026-12-25-kapelle-hof.jpg)
![Blick vom Eingang zum Altar](bilder/unreal-2026-12-25-kapelle-innen.jpg)

- **Eingang:** Das Portal lag in der Längsseite zur Burgküche. Jetzt sitzt es wie in der Godot-Fassung im Giebel zum Palashof,
  darüber eine Fensterrose und ein kleines Rundfenster.
- **Chor:** Am anderen Ende steht ein runder Altarraum mit drei Spitzbogenfenstern, Strebepfeilern und Schieferdach. Innen öffnet
  er sich mit einem Bogen aus Werkstein zum Kirchenraum und hat ein Rippengewölbe. Die Kapelle steht dafür 1,5 m weiter im Hof
  als in Godot, sonst wäre der Chor zu dicht an der Ringmauer.
- **Innenraum:** Mittelgang mit Läufer, fünf Bankreihen auf jeder Seite, Taufstein, steinerner Altar und ein Kreuz, das an einer
  Kette im Chorbogen hängt. Unter den Fenstern läuft ein Gesims.
- **Bauteile:** `teil_chor.py` plant Chor und Rose, `steinwerk_bauen.py` formt sie (`chor`, `chorbogen`, `rosenlaibung`, `altar`,
  `taufstein`, `dachanschluss`). Fensternischen können jetzt spitzbogig sein. `bogenzwickel` in `zimmerwerk.py` füllt den Putz
  daneben ohne sichtbare Naht.
- **Texturspeicher:** Unreal meldete im Bild in Rot, dass der Speicher für Texturen nicht reicht. `r.Streaming.PoolSize` steht jetzt
  auf 3000 statt 1000 MB, auf dem Markt sind davon 944 MB belegt.
- **Noch offen:** Der Abgang zur Gruft fehlt. Der Platz an der Südseite neben dem Portal ist dafür frei.
- **Prüfung:** Begehung 443 von 443 (neu dabei: der Chor), Türtest 172 von 172, Leistung 14,0–14,9 ms. Türtest und Leistung liefen
  vor dem Einbau des kleinen Rundfensters im Giebel.

### Welt Drachenstein, Schritt 22: Wald und Boden (25.12.2026)

![Links der Wald vor dem Umbau, rechts danach, von verschiedenen Standorten](bilder/unreal-2026-12-25-wald-vorher-nachher.jpg)
![Buchenwald mit Farn und Laub](bilder/unreal-2026-12-25-wald-buchen.jpg)
![Fichtenwald mit Moos, Farn und Zapfen](bilder/unreal-2026-12-25-wald-fichten.jpg)
![Saum zwischen Wiese und Wald](bilder/unreal-2026-12-25-wald-saum.jpg)
![Wiese bis zum Waldrand](bilder/unreal-2026-12-25-wald-wiese.jpg)

- **Bestände:** 21 564 Pflanzen statt einzelner Bäume auf kahlem Grund: Altbäume, mittlere Bäume, Jungwuchs, Unterholz und dichte
  Waldränder. Dazu kommen abgestorbene und umgestürzte Bäume, Stämme, Stümpfe, Wurzeln und bemooste Findlinge
  (`Scripts/blender/wald_verteilen.py`, Mischung der Arten in `wald_arten.json`).
- **Bäume:** 27 Pflanzen aus dem Pflanzengenerator der Unreal Engine (`Scripts/wald_pflanzen.py`): Fichte, Kiefer, Buche, Eiche, Ahorn,
  Hasel und Schlehe in mehreren Altersstufen. Die Laubzweige sind selbst gebaut (`zweige_bauen.py`), Nadeln und Rinden haben je Art
  eine eigene Färbung.
- **Waldboden:** 73 Kleinteile wachsen aus dem Gelände: Buchen- und Eichenlaub, Zapfen, Zweige, Rinde, Moos, Farn, Sauerklee,
  Scharbockskraut, Pilze und Steine. Am Waldrand stehen hohes Gras, Nesseln und Stauden (`waldboden_teile.py`, `welt_waldboden.py`).
- **Wiese:** Gräser, Klee, Löwenzahn, Ampfer und Königskerzen. Große, lockere Horste reichen bis 210 m, dahinter nimmt der Boden die
  Farbe der Grasdecke an. Die Kante, an der das Gras aufhörte, ist nicht mehr zu sehen.
- **Wind:** `AWindgeber` (`Source/CustodumTest/Umgebung/Windgeber.cpp`) lässt Böen kommen und gehen und dreht dabei leicht die
  Richtung. Bäume, Gras und Kräuter bekommen denselben Wind, die Stämme stehen still.
- **Feste Stämme:** Die Physikkörper des Pflanzengenerators deckten nur manche Stämme ab, durch die übrigen lief man hindurch. Jetzt
  folgt ein eigener Körper dem echten Stammverlauf (`welt_wald.py`, `PHASE=staemme`). Sträucher und kleiner Jungwuchs lassen einen durch.
- **Schatten:** Unreal rechnet die Schatten windbewegter Bäume in jedem Bild neu, im Waldinneren kostete das 18,5 ms. Jetzt wirft eine
  unsichtbare, ruhende Kopie den Schatten, das kostet 0,6 ms. Die Schatten auf dem Boden bewegen sich deshalb nicht mit.
- **Bewuchs nach Materialänderungen:** Jede Geländekachel speichert ihre eigene Liste der Gewächse. `welt_gelaende.py` erneuert sie jetzt
  nach jeder Änderung am Bodenmaterial (`PHASE=bewuchs`), sonst fehlen neue Arten im Spiel.
- **Rauch:** Die Fahnen über den Dächern sind dünner, am Rand weicher und kommen in Schüben.
- **Ablauf nach Änderungen:** `wald_laden.py` (freie Vorlagen), in Blender `waldboden_teile.py` und `zweige_bauen.py`, dann in Unreal
  `welt_waldboden`, `wald_pflanzen` (über `editor_skript.ps1`), `welt_waldboden` (`nadeln`), in Blender `wald_verteilen.py`, zuletzt
  `welt_gelaende` (`texturen`, `material`) und `welt_wald` (`staemme`, `setzen`). `wald_schau` stellt alle Pflanzen auf einer
  Musterkarte auf.
- **Werkzeuge:** `gpu_profil.py` zeigt, wofür die Grafikkarte in einem Bild Zeit braucht. `bildspitzen.py` vergleicht langsame mit normalen
  Bildern. `spieltest.ps1 -Kameras` misst jetzt auch in Bewegung (4 m/s, dabei umsehen).
- **Aufgeräumt:** Die 242 Dateien der ersten Einzelbäume (1,6 GB) und ihre Skripte sind entfernt.
- **Noch offen:** Schatten der Bäume stehen still. Büsche und Gras weichen der Figur nicht aus. Die Nadeln sind aus der Nähe etwas zu
  lang. Echte Lichtungen im Wald fehlen, das freie Land bis zur Burg folgt in Block 2.
- **Prüfung:** Begehung 443 von 443, Türtest 172 von 172, Stämme aller 20 festen Arten im laufenden Spiel mit Strahlen geprüft.
  Leistung stehend und in Bewegung: Waldinneres 9,9–12,3 ms, Waldrand 10,5–12,9 ms, Prüfpunkt 13,0–13,7 ms, Überblick 10,0–10,5 ms
  (73–101 fps; vor dem Umbau 13,6–15,8 ms). Einzelne Bilder am Waldrand dauern rund 20 ms. Prozessor und Grafikkarte rechnen darin
  nicht länger als sonst, die Verzögerung entsteht erst bei der Ausgabe auf den Bildschirm. Nach Begehung und Türtest haben sich nur noch
  Farben geändert.

### Welt Drachenstein, Schritt 23: Wald aus gescannten Pflanzen (26.12.2026)

![Buchenwald mit Farn und Laub am Boden](bilder/unreal-wald-innen.jpg)
![Alter Buchenbestand an der Straße](bilder/unreal-wald-strasse.jpg)
![Waldrand hinter einem Stoppelfeld](bilder/unreal-wald-feldrand.jpg)

- **Quelle:** Der Entwickler hat über Fab die Sammlung Quixel Megaplants in ein eigenes Projekt geladen. Daraus stammen 162 gescannte
  Pflanzen: Fichte, Kiefer, Buche, Eiche, Hainbuche, Ahorn, Esche, Birke, Erle, Weide, Eberesche, Espe, Hasel, Holunder und
  Spindelstrauch, dazu Adlerfarn, Heidelbeere, Heide, Buschwindröschen und Brennnesseln (`Scripts/fab_pflanzen.py`). Von den selbst
  erzeugten Pflanzen aus Schritt 22 sind noch eine Eiche und die Schlehe im Einsatz.
- **Frostscape geprüft, nicht verwendet:** Die Waldkarte hat nur einfache Blattkarten und Klippen, die von hinten hohl sind. Nichts
  davon ist besser als das Vorhandene.
- **Bestand:** 31 162 Pflanzen. Farben von Rinde und Nadeln sind an das Licht der Welt angepasst.
- **Fester Platz für jede Pflanze:** Der Zufall hängt jetzt am Ort. Wer an einer Stelle einen Hof oder Weg einfügt, ändert nur dort den
  Wald und nicht mehr in der ganzen Region (`wald_verteilen.py`, `eigener_zufall`).
- **Stämme:** Auch mehrstämmige Bäume haben feste Körper nach dem echten Stammverlauf.
- **Lizenz:** kostenlos, im fertigen Spiel erlaubt, aber nicht als Dateien weiterzugeben. Die Pflanzen liegen deshalb nur auf dem Rechner
  und nicht im Repository. Vor einer Veröffentlichung ist die Lizenz noch einmal zu prüfen (`Quellen/Laub/QUELLEN.md`).
- **Prüfung:** Waldinneres 12,3–12,6 ms, Waldrand 13,0–13,5 ms (74–81 Bilder pro Sekunde).

### Welt Drachenstein, Schritt 24: Land um die Burg (26.12.2026)

![Blick auf den Weiler mit Feldern, Heuwiese und Bucht](bilder/unreal-land-ueberblick.jpg)
![Hof des Südhofs mit Scheune, Brunnen und Heuwagen](bilder/unreal-land-suedhof.jpg)
![Geschnittenes und stehendes Korn vor der Burg](bilder/unreal-land-roggen.jpg)
![Bockwindmühle von vorn](bilder/unreal-land-muehle.jpg)
![Bockwindmühle von hinten mit Treppe und Steert](bilder/unreal-land-muehle-hinten.jpg)
![Heuernte mit Leiterwagen](bilder/unreal-land-fuder.jpg)
![Gepflügter Acker mit Räderpflug](bilder/unreal-land-pflug.jpg)
![Bauerngarten mit Bienenstand](bilder/unreal-land-garten.jpg)
![Dorfplatz mit Linde und Laufbrunnen](bilder/unreal-land-dorfplatz.jpg)
![Gefüllte Scheune von innen](bilder/unreal-land-scheune.jpg)
![Trockenmauer an der Bergweide](bilder/unreal-land-mauer.jpg)

- **Plan:** `land_plan.py` beschreibt Wege, Felder, Weiden, Höfe, Hecken und Zäune an einer Stelle. Gelände, Wald, Netze und Verteilung
  richten sich danach. Es ist August: Der eine Bauer hat schon geschnitten, beim Nachbarn steht das Korn noch.
- **Felder:** 86 Ackerstreifen in 15 Gewannen mit Roggen, Gerste, Stoppeln, gepflügtem Acker, Kraut und Rüben. Knapp 2000 Garben liegen
  auf den Stoppeln, 278 Puppen stehen zum Trocknen. Auf den Wiesen liegt das Heu in Schwaden und Haufen. Im Korn und am Feldrand blühen
  Mohn, Kornblumen und Kamille.
- **Wege:** 3,7 km Landstraßen und Feldwege mit echten Radspuren. Sie verbinden beide Stadttore, Vorwerk, Höfe, Weiler und Mühle.
- **Höfe:** drei große Höfe und ein Weiler aus zwei Dreiseithöfen, zwei Hakenhöfen und zwei Katen. Fachwerk, Strohdächer und
  Bretterscheunen sind Balken für Balken gebaut (`hof_bauen.py`, `zimmerwerk.py`, `dachform.py`). Scheunen und Remisen sind begehbar und
  gefüllt, die Wohnhäuser bleiben geschlossen.
- **Gerät und Gärten:** Brunnen, Leiterwagen, Pflug, Egge, Dungstatt, Taubenhaus, Bienenstand, Hackplatz und Wäsche, dazu Gärten mit
  Kohl, Zwiebeln, Stangenbohnen, Kräutern und Apfelbäumen. Aus den Schornsteinen kommt Rauch.
- **Zäune:** 2,7 km Stangen-, Flecht- und Staketenzäune sowie Trockenmauern, jeder nach seinem Zweck, mit Toren zu Weiden und Gärten.
- **Mühle:** Bockwindmühle mit Treppe, Balkon, Steert und Winde. Die Flügel drehen sich.
- **Schwebender Bewuchs behoben:** In 45 von 54 Geländekacheln stand das Gras auf falscher Höhe. Die Landschaft hatte sich beim Speichern
  mit der Größe eines Platzhalterbildes angemeldet. `Gelaendewart` wartet jetzt auf die echten Höhen, `Bewuchsprobe` prüft jede Kachel.
- **Große Netze:** `Netzdatei` (C++) liest die gebauten Netze samt Kollision direkt ein. Bestehende Netze werden erneuert und nicht
  gelöscht.
- **Ablauf nach Änderungen:** `land_planen.py`, `land_netze.py`, `feld_teile.py`, `zaun_teile.py`, `hof_bauen.py`, `geraet_teile.py`,
  `muehle_bauen.py`, dann in Blender `wald_verteilen.py`, danach `land_verteilen.py`; in Unreal `welt_fernberge` (`landschaft`, nur bei
  neuen Höhen), `welt_land` (`stoffe`, `netze`, `setzen`), `welt_wald` (`staemme`, `setzen`), `welt_gelaende` (`texturen`, `material`).
- **Noch offen:** Die Bergwände hinter den Höfen wirken aus der Nähe glatt. Auf Höfen und Weiden fehlt das Vieh, es kommt mit den
  Figuren. Der Weiler hat noch keinen Namen.
- **Prüfung:** siehe Schritt 25.

### Welt Drachenstein, Schritt 25: Ordensvorwerk (26.12.2026)

![Vorwerk von außen](bilder/unreal-vorwerk.jpg)
![Hof mit Linde, Ordenswand und Speisesaal](bilder/unreal-vorwerk-hof.jpg)
![Ordenswand mit Eidtafel, Wappen und Namenssteinen](bilder/unreal-vorwerk-ordenswand.jpg)
![Eidplatz vor der Ordenswand](bilder/unreal-vorwerk-eidplatz.jpg)
![Speisesaal mit Durchreiche zur Küche](bilder/unreal-vorwerk-speisesaal.jpg)
![Haus der Schwelle](bilder/unreal-vorwerk-schwelle.jpg)
![Bauhütte und Dreibein mit einem Namensstein](bilder/unreal-vorwerk-bauhof.jpg)

- **Zweck:** Hier beginnt Akt I. Die Lage und die Häuser folgen der Godot-Fassung (`teil_vorwerk.py`).
- **Anlage:** Ringmauer von 62 mal 62 m mit Wehrgang, Torbau mit zwei Türmen, begehbarer Wachturm und drei Ecktürme.
- **Häuser, alle begehbar:** Haus der Schwelle mit Schlafraum, Speisesaal mit Küche, Schreibhaus und Stall.
- **Ordenswand:** 123 eingemeißelte Namen, beginnend mit Jorin. Eine Kerbe steht für den Tod, ein herausgeschlagener Name für die
  Ausstoßung, eine Nische ist noch leer. In der Mitte die Eidtafel mit dem ganzen Eid und das Wappen (`vorwerk_teile.py`).
- **Eidplatz:** Steinkreis mit dem Eid als Ring und dem achtstrahligen Stern des Ordens, bündig im Pflaster.
- **Bauhütte:** Unterstand mit Werksteinen auf Böcken, Werkzeug und Steinsplittern, davor ein Dreibein mit Haspel, an dem ein Stein hängt.
- **Garten und Übungsplatz:** Flechtzaun mit Gemüse und Kräutern, Pfähle, Zielscheibe und Waffenständer.
- **Neuer Stein für Inschriften:** geschliffener Sandstein mit feinem Korn (`schriftstein_textur.py`), weil die Buchstaben auf dem groben
  Werkstein untergingen.
- **Steinkanten:** Die Textur läuft jetzt um die Kanten der Quader weiter. Vorher zeigten alle Fasen in Burg, Stadt und Land Streifen, die
  an Holz erinnerten.
- **Schnelleres Einlesen:** `parallel.ps1` verteilt viele Netze auf mehrere Unreal-Prozesse.
- **Prüfung:** Begehung Burg und Stadt 445 von 445, Land und Vorwerk 173 von 173 (neu: `burg_begehen.ps1 -Ort land`, Ziele aus
  `land_ziele.py`), Türtest 197 von 197. Leistung stehend und in Bewegung: Vorwerk 11,2–13,1 ms, Weiler 11,7–11,8 ms, Südhof
  10,3–10,4 ms, Markt 10,7–11,1 ms, Prüfpunkt 14,4–15,0 ms (67–97 Bilder pro Sekunde, Ziel 60).

### Welt Drachenstein, Schritt 26: Bergwände und Bergwald (26.12.2026)

![Links vorher, rechts nachher: Mühle und Südhof](bilder/unreal-bergwand-vorher-nachher.jpg)
![Südwand hinter Acker und Südhof](bilder/unreal-bergwand-sued.jpg)
![Mühle vor der Südwand](bilder/unreal-bergwand-muehle.jpg)
![Nordwand im Gegenlicht](bilder/unreal-bergwand-nord.jpg)
![Schutthang unter einer Bergwand](bilder/unreal-bergwand-schutt.jpg)
![Wald am Fuß der Südwand](bilder/unreal-bergwand-fuss.jpg)
![Burg und Hafen vor den Bergen](bilder/unreal-bergwand-burg.jpg)
![Überblick von Südwesten](bilder/unreal-bergwand-ueberblick.jpg)

- **Fels als echte Form:** Über den glatten Steilhängen liegt jetzt eine eigene Felsschicht, von oben gesehen 53 ha
  (`bergwand_bauen.py`). Sie ist aufgebaut wie im Kalkgebirge: waagerechte Bänke von 8 bis 20 m, dazwischen dünne Lagen, senkrechte
  Klüfte, daraus Blöcke, Absätze, Pfeiler und Überhänge.
- **Feinheit nach Entfernung:** Raster von 25 cm, wo die Figur hinkommt, bis 70 cm in mehr als 330 m Abstand. Zusammen 508 Kacheln mit
  46,7 Mio. Dreiecken; Nanite zeichnet davon nur, was im Bild auffällt.
- **Oberfläche** (`welt_felsmantel.py`): grauer Kalk mit Rissen, Flechten und Moos, auf der Nordseite mehr, und Gras auf den Absätzen.
- **Wandfuß:** Schutthänge und rund 12 000 Sturzblöcke und Brocken aus zehn Formen (`bergsturz_bauen.py`), alle fest.
- **Pflanzen:** Bäume und Sträucher stehen auf den Absätzen und an der Kante des neuen Felses (`wald_verteilen.py`).
- **Fernberge** (`fernberge_netz.py`): Relief auf 5 m verfeinert, mit unregelmäßigen Felsbänken und Rippen.
- **Bergwald** (`fernwald_baeume.py`): fünf einfache Baumformen mit 500 bis 950 Dreiecken. Berechnet sind 218 679 Standorte bis zur
  Baumgrenze, gesetzt nur die 33 369, die von begehbaren Orten aus zu sehen sind.
- **Reihenfolge nach neuen Höhen:** `bergwand_bauen.py` (plan, alle), `welt_felsmantel` (netze, setzen, material, bloecke),
  `wald_verteilen.py`, `welt_wald` (setzen), `fernberge_netz.py`, `welt_fernberge` (netz, material, baeume), `welt_gelaende` (texturen,
  material).
- **Gelernt:**
  - Folgt der Fels dem Gelände, bleibt dessen runde Form sichtbar und der Stein wirkt wie Wachs. Ebene Bruchflächen, eine je Block,
    beheben das.
  - Ein Kronenmuster im Material sah aus wie Schuppen. Echte einfache Bäume kosten kaum Zeit und wirken auch aus 200 m.
- **Prüfung:** Begehung Burg und Stadt 445 von 445, Land 173 von 173, Türtest 197 von 197. Leistung stehend und in Bewegung: Südwand
  10,8–11,5 ms, Nordwand 10,4–10,8 ms, Burg vom See 12,1–12,4 ms, Überblick 11,5–11,8 ms, Waldrand 13,1–13,4 ms, Prüfpunkt 14,4–15,0 ms
  (67–96 Bilder pro Sekunde). Das ist so schnell wie vor dem Umbau.
- **Offen:**
  - Am künftigen Bauplatz von Gravecrest läuft der Fels aus, dort schaut glattes Gelände hervor.
  - Welche Fernbäume zu sehen sind, gilt für die heute begehbare Fläche. Kommen Orte dazu, ist `fernberge_netz.py` neu zu rechnen.

### Welt Drachenstein, Schritt 27: Untergrund (27.12.2026)

![Gruftabgang neben der Kapelle](bilder/unreal-untergrund-gruft.jpg)
![Krypta der Großmeister](bilder/unreal-untergrund-krypta.jpg)
![Beinhaus](bilder/unreal-untergrund-beinhaus.jpg)
![Zisterne unter dem Hof der Oberburg](bilder/unreal-untergrund-zisterne.jpg)
![Untergrundhafen](bilder/unreal-untergrund-hafen.jpg)
![Burg Sorrow: Halle mit eingestürztem Gewölbe](bilder/unreal-untergrund-sorrow-halle.jpg)
![Burg Sorrow: Kapelle](bilder/unreal-untergrund-sorrow-kapelle.jpg)
![Stollen von Burg Sorrow zum Weinkeller](bilder/unreal-untergrund-kellerstollen.jpg)
![Weinkeller des Palas](bilder/unreal-untergrund-weinkeller.jpg)
![Stadtkeller am Platz der Vorburg](bilder/unreal-untergrund-stadtkeller.jpg)
![Höhlenmund in der Klippe](bilder/unreal-untergrund-hoehlenmund.jpg)
![Bootsgrotte der Schmuggler](bilder/unreal-untergrund-grotte.jpg)
![Lager der Schmuggler](bilder/unreal-untergrund-lager.jpg)
![Mit der Handlaterne im Fluchtgang](bilder/unreal-untergrund-laterne.jpg)

Unter Burg und Stadt liegen jetzt 20 Räume sowie 23 Gänge und Treppen, zusammen rund 270 m Weg. Lage und Höhen folgen der
Godot-Fassung, gebaut ist alles neu.

- **Gruft, Zisterne, Hafen:** Neben der Kapelle führt eine Treppe 7,4 m tief in die Krypta der Großmeister. Dort stehen fünf
  Hochgräber, auf den Grabplatten an den Wänden steht der Haupteid. Dahinter liegen das Beinhaus und, unter dem Hof der Oberburg, die
  Zisterne. Eine Wendeltreppe führt 22 m weiter hinab zum Untergrundhafen hinter dem Wassertor, mit Kai, Booten und Schwenkkran.
- **Burg Sorrow:** Hinter dem Sarg von Wulfric Dane öffnet sich eine Grabplatte zu einem alten Gang. Er endet in den Resten der um 940
  verbrannten Burg: Halle, Kapelle und Archiv. Hinter dem Altar steigt ein Stollen zum Weinkeller des Palas, dessen eigener Zugang seit
  1612 zugemauert ist.
- **Schmugglerhöhlen:** Aus der Halle fällt ein Felsgang 16 m ab zu Lager, Warenkammer und Bootsgrotte. Die Höhle öffnet sich in der
  Klippe zum Meer.
- **Stadtkeller:** Kellerhäuschen am Platz der Vorburg, darunter ein Ziegelgewölbe mit Nischen. Ein Regal ist die Tür zum alten
  Fluchtweg. Er endet unter dem Ziehbrunnen der Vorburg.
- **Mauerwerk** (`unterwelt_form.py`, `unterwelt_raum.py`, `unterwelt_ruine.py`): Pfeiler, Bögen, Stufen und Gesimse aus einzelnen
  Quadern. An Durchbrüchen und Einstürzen sind es gebrochene Steine statt glatter Schnittflächen.
- **Fels** (`hoehlenform.py`): Hafen und Höhlen sind durchgehende Felsformen mit Nischen, Absätzen und nassen Stellen.
- **Einrichtung:** 800 Stücke in 98 Arten, dazu Boote, Kran, Fässer, Schlafplätze, Pulver und Musketen.
- **Licht:** Fackeln und Kerzen brennen nur, wo jemand ein- und ausgeht. Sonst ist es dunkel, und das Spiel zeigt „[L] Laterne“ an: Die
  Taste L schaltet die Handlaterne am Gürtel ein und aus (`UHandlaterne`). Durch die beiden Brunnen fällt Tageslicht. Zusammen sind es
  91 Lichter.
- **Türen:** acht bewegliche Türen und Tore. Grabplatte und Regal sind versteckte Türen mit eigenem Hinweistext.
- **Öffnungen:** Das Gelände ist an Gruft, Wassertor, Kellerhäuschen und Höhlenmund ausgeschnitten, auch für die Kollision. Die Brunnen
  der Oberburg und der Vorburg sind offene Schächte. Ein unsichtbarer Deckel verhindert, dass die Figur hineinfällt.
- **Auch oben verbessert:**
  - Quader zeigen an den Kanten kein gestauchtes Steinbild mehr (`hausform.py`), neu eingelesen für alle Bauten.
  - Burgfelsen und Bergwände haben keine senkrechten Streifen aus Gras und Erde mehr (`welt_felsmantel.py`).
- **Bauablauf:** `unterwelt_plan.py` (prüft Überdeckung und Zusammenstöße), `hoehlen_bauen.py`, `unterwelt_bauen.py`,
  `unterwelt_dicht.py` (sucht Lücken), `welt_unterwelt` (stoffe, netze, setzen). Ändert sich eine Öffnung, folgen `welt_gelaende`
  (material), `welt_unterwelt` (oeffnen) und `welt_gelaende` (bewuchs).
- **Gelernt:**
  - Folgt das Gesteinsbild der glatten Grundform, zieht es sich auf dem aufgeworfenen Relief zu Schlieren. Es muss sich nach der
    wirklichen Neigung der Fläche richten, die sich im Material je Bildpunkt berechnen lässt.
  - Relief öffnet an freien Rändern Spalten. Fels und Mauerwerk müssen sich deshalb überlappen.
  - Eisen, Seile und Knochen verdunkeln sich selbst, wenn ihr Material mehr Relief zulässt, als sie brauchen.
  - Weiches Streulicht braucht keinen Schattenwurf. Mit Schatten kostete ein einziges Licht in der Zisterne 3 ms.
- **Prüfung:** Begehung Burg, Stadt und Untergrund 524 von 524, Land 173 von 173, Türtest 229 von 229, Handlaterne 17 von 17.
  Leistung im Untergrund 8,5 bis 14,9 ms (67–118 Bilder pro Sekunde), am langsamsten in der Krypta. Draußen: Burg vom See 11,5–12,0 ms,
  Südwand 11,0–11,8 ms, Prüfpunkt 14,3–14,9 ms.
- **Offen:**
  - Leitern und Steigeisen lassen sich nicht erklettern, Kran und Boote nicht bedienen.
  - Kleinigkeiten aus der Nähe: Windenseil kantig, Kettenhemd ohne Ringmuster, Wappen auf einigen Grabplatten ausgewaschen.

### Welt Drachenstein, Schritt 28: Orte zum Entdecken (28.12.2026)

![Signalturm am Nordkap](bilder/unreal-orte-signalturm.jpg)
![Stube im Signalturm](bilder/unreal-orte-turmstube.jpg)
![Blick von der Plattform des Signalturms auf Burg und Stadt](bilder/unreal-orte-turmblick.jpg)
![Aschenkirch: Kirchenruine, Friedhof und Gedenkstein](bilder/unreal-orte-aschenkirch.jpg)
![Aschenkirch: Blick durch das Schiff zum Altar](bilder/unreal-orte-kirchenschiff.jpg)
![Köhlerplatz mit rauchendem Meiler](bilder/unreal-orte-koehlerplatz.jpg)
![Steinbruch der Bauhütte: Dreibein und Werkdach](bilder/unreal-orte-steinbruch.jpg)
![Steinbruch: Namenssteine für die Ordenswand](bilder/unreal-orte-namenssteine.jpg)
![Klause über der Nordstraße](bilder/unreal-orte-klause.jpg)
![Klause: Grotte mit dem herausgeschlagenen Namensstein](bilder/unreal-orte-grotte.jpg)
![Klause: Zelle](bilder/unreal-orte-zelle.jpg)
![Wrack am Strand](bilder/unreal-orte-wrack.jpg)
![Wrack: aufgerissene Seite im flachen Wasser](bilder/unreal-orte-wrackheck.jpg)
![Wegweiser an der Nordstraße](bilder/unreal-orte-wegweiser.jpg)
![Sühnekreuz an der alten Straße](bilder/unreal-orte-suehnekreuz.jpg)
![Bildstock an der Klausenstiege](bilder/unreal-orte-bildstock.jpg)
![Vogelscheuche im Kohlfeld](bilder/unreal-orte-vogelscheuche.jpg)
![Meer am Stadthafen](bilder/unreal-orte-wasser.jpg)

Um Drachenstein liegen jetzt sechs Orte, die man zu Fuß entdeckt. Jeder hat einen Zweck und erzählt ein Stück der Geschichte aus
Spielkonzept und Lore-Bibel. Neue Pfade und die alte Straße durch den Wald verbinden sie mit Nordstraße und Küstenweg.

- **Signalturm am Nordkap:** Turm XVII von 32 des Signalrings. Über Lager, Stube und Wachstube liegt die Plattform mit Feuerkorb,
  Signalmast und Kranarm. Eine Tafel in der Stube erklärt die Zeichen: ein Korb heißt Segel, zwei heißen fremdes Schiff, Feuer heißt
  Gefahr, Rauch heißt, dass ein Bote kommt.
- **Aschenkirch:** Das Dorf verbrannte um 940 beim Fall von Burg Sorrow. Übrig sind die Kirchenruine mit Friedhof und ein Haus am Weg.
  Auf dem Gedenkstein bekennt Großmeister Wulfric Dane: „Dies Dorf brannte durch uns und wir haben es nicht gewarnt.“ Weiter
  westlich an der alten Straße steht das Sühnekreuz von Gerolt Marn.
- **Köhlerplatz:** Ein Meiler raucht, ein zweiter wird gerade gesetzt. Dazu Holzstöße, Kohlenlager und eine begehbare Hütte aus Stangen
  und Rinde.
- **Steinbruch der Bauhütte:** Bruchwand mit Abbaustufen, Dreibein mit Winde, Werkdach und Halde. 94 Namenssteine für die Ordenswand
  liegen bereit, noch ohne Namen. Wer sucht, findet ein Versteck.
- **Klause:** Kapelle, Zelle, Garten und Quelle hoch über der Nordstraße. In der Grotte steht ein herausgeschlagener Namensstein mit der
  Tafel „Er sprach, wo Schweigen Pflicht war. Wir leben.“
- **Wrack am Strand:** Der Kauffahrer „Guter Friede“ aus Velmund lief ohne Lotsen auf. Am Bergeplatz liegen Hering, Tuch und 64
  Musketenläufe, die nicht im Frachtbrief stehen, daneben drei Gräber.
- **Wegzeichen:** acht Wegweiser, zehn Meilensteine, zwei Bildstöcke, ein alter Meilenstein nach Sorrow und Reste des alten Pflasters, dazu
  zwei Vogelscheuchen in den Feldern. Alle Entfernungen hängen an einer Zahl (`MEILE` in `teil_ort_wege.py`), zurzeit im vorgeschlagenen
  Maßstab 1:40.
- **Meer** (`welt_gelaende.py`, M_Meer): Das Wasser ist durchsichtig, am Ufer sieht man den Grund, mit Schaumsaum und nassem Sand. In
  Höhlen leuchtet es nicht mehr vom Himmelslicht, und in den Booten steht kein Wasser mehr.
- **Außerdem verbessert:** neue Rinde an Zäunen, Stangen und Holzstößen, kräftigere Inschriften, 33 997 Bäume auf den Fernbergen, jetzt
  auch für den Blick von Klause und Signalturm gerechnet.
- **Umfang:** 95 Netze mit zusammen 3,8 Millionen Dreiecken, 318 Waren in 88 Arten, 27 Lichter, drei Türen, acht Rauchfahnen.
- **Bauablauf:** Pfade, Lichtungen und Grundflächen stehen in `land_plan.py`, die Orte in `teil_ort_*.py`, ihre Bausteine in
  `orte_form.py`, `orte_ruine.py` und `orte_fels.py`. Gebaut wird mit `ANLAGE=Orte`: erst `unterwelt_bauen.py`, dann `welt_unterwelt`
  (stoffe, netze, setzen). Ändert sich ein Pfad oder eine Lichtung, laufen vorher `land_planen.py`, `wald_verteilen.py`,
  `land_verteilen.py`, `land_ziele.py`, `welt_fernberge` (landschaft), `welt_gelaende` (meer, texturen, material) und `welt_wald`
  (setzen).
- **Gelernt:**
  - Unreal rechnet Streuung und Absorption von Wasser je Zentimeter. Werte je Meter machen es schwarz.
  - Wasser bekommt Himmelslicht auch unter der Erde. Dort muss das Material es selbst abschalten.
  - Linien unter 4 mm Breite verschwinden schon ab 2 m Abstand. Dünne Striche in Inschriften brauchen deshalb Verstärkung.
  - Relief reißt an losen Blöcken die harten Kanten auf. Sie haben jetzt einen eigenen Stoff mit wenig Relief.
  - An vier Messpunkten brauchen die langsamsten 5 % der Bilder 18 bis 23 ms, bei gleicher Last von Prozessor und Grafikkarte. Das ist der
    Takt der Fensteranzeige im Test, kein Ruckeln durch die Szene.
- **Prüfung:** Begehung der Orte 25 von 25 (`burg_begehen.ps1 -Ort orte`), Burg, Stadt und Untergrund 524 von 524, Land und Vorwerk 205
  von 205. Türtest 244 von 244 an 57 Türen (jetzt in zwei Hälften gleichzeitig, `-Teil 1/2`), Handlaterne 17 von 17. Leistung an den
  neuen Orten 9,4 bis 13,0 ms, an Burg, Hafen, Wald, Weiler und im Untergrund 10,4 bis 13,6 ms (73–106 Bilder pro Sekunde).
- **Offen:**
  - Feuerkorb, Signalmast, Winde und Boote lassen sich nicht bedienen, Leitern nicht erklettern.
  - Nach der Maßstabsprobe die Meilenangaben anpassen.

### Welt Drachenstein, Schritt 29: Leere Bereiche gefüllt (30.12.2026)

![Großer Saal im Palas](bilder/unreal-fuellen-saal.jpg)
![Ratssaal mit rundem Tisch](bilder/unreal-fuellen-ratssaal.jpg)
![Dürnitz, der Speisesaal der Burgleute](bilder/unreal-fuellen-duernitz.jpg)
![Palas und Eckbau: Halle, Hochtafel, Schreibstube, Arbeitszimmer des Komturs, Studierstube, Audienz](bilder/unreal-fuellen-palas.jpg)
![Bergfried: zehn Geschosse vom Keller bis zur Türmerstube](bilder/unreal-fuellen-bergfried.jpg)
![Zeughaus, Rüstkammer, Schmiede, Stall, Warenlager und Küche](bilder/unreal-fuellen-werk.jpg)
![Garten im Palashof](bilder/unreal-fuellen-garten.jpg)
![Bannerallee in der Oberburg](bilder/unreal-fuellen-oberburg.jpg)
![Burghöfe: Findling mit Leitspruch, Heilgarten, Fechtring, Schießbahn, Zimmerplatz und Koppel](bilder/unreal-fuellen-hoefe.jpg)
![Marktplatz](bilder/unreal-fuellen-markt.jpg)
![Stadt: vier Hinterhöfe, Brunnenplatz und Kirchhof](bilder/unreal-fuellen-stadt.jpg)
![Luftbild: Kirchhof, Hinterhöfe und Schmutz auf dem Pflaster](bilder/unreal-fuellen-luftbild.jpg)
![Krautgarten am Hafen](bilder/unreal-fuellen-hafen.jpg)
![Kai: Fischmarkt, Bootswerft, Umschlagplatz und Netze](bilder/unreal-fuellen-kai.jpg)

Säle, Turmgeschosse, Höfe, Gassen und Kais waren bisher leere Hüllen. Jetzt hat jeder Raum und jeder Platz eine Nutzung, die zu Burg
und Stadt passt. Figuren und Tiere fehlen weiterhin, sie kommen laut Fahrplan zuletzt.

- **Palas:** Im Erdgeschoss liegen Halle mit der Ordensregel, Wachstube, Zahlstube mit Schalter, Waffengang, Weinkeller und Dürnitz.
  Darüber folgen Ratssaal, Schreibstube, Galerie, Gästekammer sowie Arbeitszimmer und Schlafkammer des Komturs, unter dem Dach der
  Große Saal mit Hochtafel.
- **Eckbau:** Soldkammer hinter Gittern, Gerichtsstube, Audienzraum, Schlafgemach und Studierstube. Im Rundturm liegen Pförtner,
  Silberkammer und ein Raum der Stille.
- **Bergfried:** zehn Geschosse mit eigenem Zweck: Keller mit Brunnen und Verlies, Turmwache, Rüstkammer, Vorrat, Schlafboden, Stube,
  Archiv mit Galerie, Kammer, Wehrboden mit Wallbüchsen und Türmerstube mit Glocke.
- **Wohn- und Wirtschaftsbauten:** Ritterhaus, Kanzlei, Gesindehaus, Lager, Zeughaus, Stall und Schmiede sind eingerichtet.
- **Burghöfe:** in der Vorburg Baugerüst, Zimmerplatz und Koppel; in der Mittelburg Fechtring, Schießbahn, Geschütze, Waschplatz und
  Küchengarten; in der Oberburg Bannerallee, Findling mit dem Leitspruch „Drei Burgen, ein Stein, eine Feste“, Linde, Kegelbahn und
  Schießstand; im Palashof Ziergarten mit Springbrunnen und Rosenlaube, Heilgarten, Obstwiese, Sonnenuhr und Hochkreuz.
- **Markt und Kirchhof:** weitere Stände und Buden, Linden und Pranger. An St. Georg liegen ein ummauerter Kirchhof und ein Gräberfeld.
- **Stadt:** 102 Hinterhöfe mit Zaun und Hoftür, eingerichtet nach dem Gewerbe des Hauses oder als Küchengarten, Wasch-, Hühner-,
  Holz-, Obst- oder Ziergarten. Dazu 151 Stücke und 170 Blumenkästen vor den Häusern sowie 23 kleine Plätze mit Brunnen, Löschwachen,
  Holzlagern und Beeten.
- **Hafen:** Fischmarkt, Netze, Bootswerft, Seilerbahn, Umschlagplatz und Zollbude.
- **Bodenkarte der Stadt** (`stadtkarte.py`): Schmutz, Stroh und Nässe liegen dort, wo sie entstehen, etwa an Türen, Toren, Brunnen und
  auf viel begangenen Wegen.
- **Kerzen und Feuer mit MegaLights:** Unreal berechnet diese Lichter jetzt gemeinsam statt jedes mit eigener Schattenkarte. Der
  Ratssaal braucht damit 12,3 statt 17,8 ms, der Große Saal 11,7 statt 16,6 ms. Draußen kostet es höchstens 0,5 ms. Die Schatten der
  Kerzen sind eine Spur weicher.
- **Umfang:** Säle: 298 Netze, 435 Lichter, 2675 Waren in 219 Arten und 16 Türen. Höfe, Stadt und Hafen: 178 Netze, 2015 lose Stücke,
  5172 Waren in 307 Arten und 44 Lichter.
- **Bauablauf:** Die Säle stehen in `teil_saal_*.py`, Höfe, Markt, Stadt und Hafen in `teil_hof_*.py`, ihre Bausteine in `saal_form.py`,
  `platz_form.py`, `hofgeraet.py`, `stadtgeraet.py`, `hafengeraet.py` und `garten_form.py`. `stadthof.py` sucht die freien Flächen
  hinter den Häusern und plant Höfe, Zäune und Tore. Reihenfolge: `stadthof.py`, `burg_planen.py`, `unterwelt_bauen.py` mit
  `ANLAGE=Hoefe` (für die Räume `ANLAGE=Saele`), `stadtkarte.py`, `wald_verteilen.py`, `land_verteilen.py`; dann in Unreal
  `welt_gelaende` (texturen, material), `welt_wald` und `welt_land` (setzen) und `welt_unterwelt` (netze+setzen).
- **Gelernt:**
  - Freie Flächen lassen sich nicht blind füllen. Ein Hinterhof lag über der Kellertreppe der Stadt, und 18 weitere schnitten Haustüren
    von der Gasse ab. `stadthof.py` rechnet jetzt nach, ob jede Tür erreichbar bleibt, und lässt sonst den Hof weg.
  - PowerShell unterscheidet bei Variablen nicht zwischen groß und klein. Im Leistungstest überschrieb `$befehle` den Parameter
    `-Befehle`, Zusatzbefehle wirkten deshalb nie. Einstellungen lassen sich jetzt abwechselnd im selben Lauf vergleichen (`MESS_MIT`).
  - Lumen legt höchstens 32 Flächen je Netz an. Große Einbauten werden deshalb je Raum geteilt, sonst stimmt das zurückgeworfene Licht
    nicht.
  - Blätter mit zu viel Glanz werden im Gegenlicht weiß, zu sehen an den Bohnen am Hafen. Sie sind jetzt matter.
- **Prüfung:** Begehung von Burg, Stadt und Untergrund 667 von 667, Land und Vorwerk 205 von 205, Orte 25 von 25. Türtest 332 von 332 an
  79 Türen, Handlaterne 17 von 17. Leistung in den Sälen 10,1 bis 12,3 ms, in Höfen, Stadt und Hafen 10,0 bis 14,1 ms, im Untergrund 10,1
  bis 12,1 ms (71–100 Bilder pro Sekunde).
- **Offen:**
  - Acht von 216 Haustüren der Stadt liegen in so engen Winkeln, dass man sie zu Fuß nicht erreicht (Mangel U19).
  - Glocke, Winden, Geschütze und Schleifsteine lassen sich nicht bedienen.
  - Die Holzkisten am Kai wirken neu und zu rot.
