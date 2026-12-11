# Technikweg: eigene Engine Schritt für Schritt auf Godot

Beschlossen am 22.11.2026.

## Grundsatz

Godot 4.7.2 bleibt die Grundlage (Renderer, Physik, Editor, Plattformen). Darauf entsteht nach und nach eine eigene
Technikschicht aus GDExtension-Modulen in C++. Über die Zeit wird diese Schicht unsere Engine, wiederverwendbar für
andere Projekte, so wie Studios eine fremde Engine nehmen und Teil für Teil durch eigene ersetzen.

## Regeln

1. **Erst messen, dann ersetzen.** Ein Teil wird nur dann ein C++-Modul, wenn eine Messung (Messwerkzeug,
   `docs/03-messgrundlage.md`) eine echte Grenze in GDScript zeigt: zu langsam, zu viel Speicher, nicht machbar.
2. **GDExtension, kein eigener Godot-Build.** Module sind Bibliotheken, die das unveränderte Godot lädt (wie Terrain3D).
   Ein eigener Build von Godot (z. B. für Eingriffe in den Renderer) bleibt ausgeschlossen, bis eine Messung zeigt,
   dass es ohne nicht geht; das entscheidet der Projektinhaber.
3. **Eigenes Repository.** Module, die für andere Projekte taugen, kommen in ein eigenes Repository mit eigenen
   Tests; dieses Spiel bindet sie als fertige Bibliotheken ein (mindestens Windows und Linux).
4. **Gleiche Schnittstelle.** Ein Modul ersetzt eine bestehende GDScript-Lösung mit derselben Schnittstelle, damit
   Bauskripte, Szenen und Tests weiterlaufen; die GDScript-Fassung bleibt als Rückfall, bis das Modul geprüft ist.
5. **Lizenz.** Nur eigener Code oder freie Bibliotheken mit passender Lizenz (CC0, MIT, BSD, zlib).

**Nachtrag 28.11.2026 (Entscheidung des Projektinhabers):** Die **Hauptmodule der Engine** (zuerst EDEN, siehe
`docs/07-eden.md`) werden von Anfang an in C++ als eigenständige Teile entwickelt, auch ohne vorherige Messung: Das Spiel
wird größer und komplexer, und diese Module sollen in anderen Spielen wiederverwendbar sein. Regel 1 gilt weiter für
kleinere Teile. Regel 4 bleibt: Zu jedem Modul gibt es eine GDScript-Fassung mit derselben Schnittstelle als Referenz
und Rückfall; ein Test vergleicht beide. Der Rechenkern eines Moduls kennt Godot nicht (reines C++), eine schmale
Anbindung (GDExtension-Klasse) übersetzt.

## Kandidaten (in der Reihenfolge, in der sie wahrscheinlich an Grenzen stoßen)

| Bereich | heute | wann ein Modul |
|---|---|---|
| Menschenmengen: KI, Tagesablauf, Animation in der Ferne | GDScript je Figur (`figur.gd`, `person.gd`) | wenn viele Menschen die Bildrate drücken |
| Stoff | Federknochen (`SpringBoneSimulator3D`) | wenn Hauptfiguren echte Tuchsimulation brauchen |
| Weltstreaming und Gelände | Zellwelt in GDScript, eigenes Gelände | bei größeren Regionen oder Hängern beim Nachladen |
| Menschen-Baukasten | Python (`werkzeuge/mensch_bauen.py`) | wenn Menschen zur Laufzeit erzeugt werden sollen |
| Prozedurales Bauen (Burgen, Städte, Flur) | Python-Bauskripte | wenn Orte zur Laufzeit entstehen sollen |
| Wegfindung für viele | Godot-Navigation | bei großen Mengen gleichzeitiger Wege |

## Stand

- **Messung 22.11.2026** (Ryzen 7 9800X3D, RTX 5060 Ti, Drachenstein): realistische Menschen kosten bei der Bildrate
  kaum etwas (Hoch 110 statt 103 fps, Episch 56,8 statt 58,7 fps); die Hänger beim Anlauf lagen am synchronen Laden und
  sind in GDScript behoben (Laden im Hintergrund). Menschenmengen brauchen vorerst kein Modul.
- **Nachmessung 22.11.2026, 12:25** (Stand mit Laden im Hintergrund und geladenem Modul, DLL lädt auf Windows):
  | | Hoch alt | Hoch neu | Episch alt | Episch neu |
  |---|---|---|---|---|
  | Messfahrt fps | 112,0 | 109,9 | 46,5 | 56,8 |
  | Bild p99 ms | 15,1 | 15,5 | 25,2 | 24,0 |
  | Hänger > 50 ms (Fahrt) | 0 | 0 | 0 | 0 |
  | Hänger > 50 ms (Anlauf) | 3 | 4 | 3 | 4 |
  | spielbar nach ms | 9511 | 10398 | 9337 | 10289 |
  | Grafikspeicher MB | 1634 | 1786 | 2057 | 2230 |
  | größter Zellbau ms | 29,7 | 134,0 | 28,1 | 60,7 |

  Anlauf-Hänger von 18 auf 4 (alte Figuren 3), alle hinter dem Ladevorhang (größtes Bild danach 14 ms Hoch, 19 ms
  Episch). Der Rest liegt an neuen Shader-Pipelines (Haut, Haar) in den Bildern 2 bis 4 und kostet knapp 0,9 s bis
  spielbar. Episch alt ist in diesem Lauf ausgerissen (vorher 58,7 fps), also Streuung. Offen: der größte Zellbau
  (134 ms) mit Menschen, später Pipelines vorwärmen und Zellbau mit Menschen stückeln.
- **Erstes Modul: Stoff** (beschlossen am 22.11.2026). Echte Tuchsimulation (Positionsdynamik: jede Stoffecke einzeln,
  mehrere Durchgänge je Bild, Kollision mit Beinen, Hüfte und Armen, Wind) ist in GDScript nicht machbar. Plan:
  1. C++-Modul als GDExtension, eigenes Repository, Linux und Windows.
  2. Echter Stoff nur nah (etwa bis 15 m), weiter weg die heutigen Federknochen als Rückfall.
  3. Prototyp mit einem Kittel und einem Kleid, Bildfolgen im Gang, Messung, wie viele Figuren gleichzeitig gehen.
- **Repository** `darkeramana-netizen/custodum-engine` (bis 28.11.2026 `sorrowland-module`; eine Bibliothek `sorrowland` für alle Module, godot-cpp 4.5,
  Linux und Windows aus diesem Container gebaut). Im Spiel unter `addons/sorrowland_module/`.
- **Stand Stoff (22.11.2026)**: Klasse `Stoff` läuft im Spiel (Probe `tests/_stoff_foto.gd`): Kleid 625 Punkte,
  Kittel 396 Punkte, etwa 0,5 ms je Figur und Bild (Debug, ein Kern). Bild:
  `docs/bilder/figuren-2026-11-21/stoff_federknochen_gegen_echt.jpg` (Zeilen 1 und 3 Federknochen, 2 und 4 Stoff).
  Noch nicht in `figur.gd` eingebunden.
- **Stoff im Spiel (22.11.2026, Zweig `stoff-2`)**:
  - Feinschliff: Der Stoff wird beidseitig gezeichnet (Falten zeigen die Innenseite, vorher Löcher). Er haftet oben
    bis über die Hüfte (12 cm fest, 12 cm Übergang). Ruhigere Standardwerte: Biegung 0,0003, Dämpfung 0,05,
    Mitnahme 0,97, vier Durchgänge.
  - Heller Streifen an der Taille des Kleids: Die Ursache lag im Bauskript, nicht in der Physik. Die oberste
    Rockreihe folgte zu gut der Hälfte den Beinen und riss beim Gehen unter dem Gürtel auf, und unter dem Kleid
    fehlten Hüfte und Gesäß. Behoben: Der Anteil der Beine wächst erst zur Hüfte hin, und das Oberteil reicht beim
    Kleid über die Hüfte.
  - Eingebunden in `figur.gd` (`stoff_echt_einrichten`, `_stoff_umschalten`):
    - Bis 12 m echter Stoff (zurück erst ab 14 m), die Federknochen sind dann aus.
    - Weiter weg wie bisher Federknochen, ab 20 m die vereinfachte Fassung.
    - Ohne Bibliothek (`ClassDB.class_exists("Stoff")`) und bei Überkleidung (Schürzen, Wappenrock) bleibt alles
      bei den Federknochen.
  - Rechenzeit: 6 Figuren nah zusammen 3,3 ms je Bild (Debug-Bibliothek, ein Kern, Container).
  - Bilder: `docs/bilder/figuren-2026-11-22/stoff_vorher_nachher.jpg` und `stoff_nah_fern_umschalten.jpg`.
  - Probe: `tests/_figur_stoff.gd`.
  - Nächste Schritte: Schürzen und Wappenröcke als echter Stoff, Rechnung auf mehrere Kerne, Messung mit vielen
    Figuren.
- **Überkleidung als Stoff (22.11.2026, Zweig `stoff-3`)**:
  - Teile: Schürze, Lederschürze, Wappenrock (vorn und hinten) und der Kettenhemd-Schoß laufen nah ebenfalls als
    Stoff (`STOFF_TEILE` in `figur.gd`).
  - Werte je Teil: Biegung, Dämpfung, Beinkapseln und Bewegungsraum. Bahnen bekommen dickere Kapseln, weil der Rock
    dazwischen liegt, und nur 6 bis 7 cm Bewegungsraum, weil sie flach sind. Leder und Kettengeflecht sind steifer.
  - Modul:
    - Ein Punkt im Bein wird zu der Seite geschoben, auf der sein Platz am Körper liegt, nicht einfach von der
      Achse weg. Sonst rutschte die Schürze beim Schritt hinter den Oberschenkel.
    - Die Beine werden am Ende jedes Unterschritts noch einmal geprüft und haben Vorrang vor dem Bewegungsraum.
  - Bauskript: Unter Bahnen hat der Rock für die Federknochen eine Aussparung. Mit echtem Stoff klaffte sie auf.
    Deshalb gibt es zusätzlich `Kittelrock_voll` ohne Aussparung, unsichtbar und nur Quelle des Stoffs.
  - Rock-Flicken hängen an den Rockknochen und werden nah ausgeblendet.
  - Bilder: `docs/bilder/figuren-2026-11-22/ueberkleidung_stoff_seite.jpg` (Koch, Schmied, Magd, Wache) und
    `ueberkleidung_aussparung_gegen_voll.jpg` (oben mit Aussparung, unten voller Rock).
  - Offen:
    - Der graue Kittelstreifen unter dem Kettenhemd legt sich wie ein Schlauch um den Oberschenkel (auch mit
      Federknochen).
    - Am Saum der Schürze sticht der Rock stellenweise durch; dagegen hilft Kollision Stoff gegen Stoff.
    - Flicken in den Stoff übernehmen.
- **Stoff auf mehreren Kernen (22.11.2026, Zweig `stoff-4`)**:
  - Aufbau:
    - Jeder Stoffschritt ist dreigeteilt: `vorbereiten` (Hauptstrang, liest Knochen), `rechnen` (beliebiger Strang,
      nur eigene Daten) und `hochladen` (Hauptstrang).
    - Die Figuren melden ihre Stoffe mit `vormerken(delta)` an. Der Knoten `StoffTakt` (unter der Wurzel, von
      `figur.gd` angelegt) rechnet am Ende des Bildes alle gemeinsam, verteilt über Godots `WorkerThreadPool`.
    - Hochladen schreibt nur noch den Eckpuffer (Ort, Normale), statt das Mesh jedes Bild neu aufzubauen. Beim
      ersten Mal wird das eigene Format gegen Godots Puffer geprüft; passt es nicht, gibt es eine Warnung und den
      alten Weg.
  - Statt 6 Unterschritten mit 4 Durchgängen jetzt 8 Unterschritte mit 1 Durchgang. Das Rechnen kostet die Hälfte,
    und im Bild ist kaum ein Unterschied zu sehen. Die Beine werden nur noch am Ende jedes Unterschritts geprüft.
  - Messung im Container (4 Kerne, Software-Renderer, `tests/_stoff_last.gd`), alle Menschen gehen nah mit
    echtem Stoff:

    | Menschen | Stoffe | Punkte | ein Kern | mehrere Kerne |
    |---|---|---|---|---|
    | 10 | 16 | 5 267 | 5,7 ms | 3,2 ms |
    | 20 | 28 | 10 153 | 10,6 ms | 5,6 ms |
    | 40 | 58 | 20 787 | 21,6 ms | 10,5 ms |

    Vorher (6×4, ein Kern, ganzes Mesh neu) kosteten 40 Menschen 44,8 ms. Bei mehreren Kernen entfallen gut 40 %
    aufs Hochladen (Hauptstrang). Auf einem Ryzen 7 9800X3D mit 16 Strängen ist deutlich weniger zu erwarten;
    nachmessen mit `tests/_stoff_last.gd`.
- **Lagen und Flicken (22.11.2026, Zweig `stoff-5`)**:
  - Stoff gegen Stoff:
    - Mit `unterlage_setzen` bleibt eine Schürze, ein Wappenrock oder der Kettenhemd-Schoß vor dem Stoff darunter
      (`STOFF_LAGEN` in `figur.gd`).
    - Bei der Einrichtung bekommt jeder freie Punkt den nächsten Punkt der Unterlage als Partner (höchstens 10 cm).
      In jedem Unterschritt hält er 1,2 cm Abstand vor ihm, entlang der Normalen der Unterlage, auf der Seite wie
      am Körper.
    - Die Unterlage wird mit ihrem Stand aus dem letzten Bild im Hauptstrang gelesen, damit beide gleichzeitig auf
      verschiedenen Kernen rechnen können.
  - Flicken: `anhaengen` hängt kleine Meshes an den Stoff. Jede Ecke merkt sich ihr nächstes Dreieck, ihre Lage
    darin und ihre Höhe über der Fläche. Die Flicken auf dem Rock gehen so mit dem echten Stoff mit.
  - Bilder: `docs/bilder/figuren-2026-11-22/stoff_lagen_vorher_nachher.jpg` (oben vorher, unten mit Lagen) und
    `stoff_flicken.jpg`.
  - Nachmessung 22.11.2026, 17:08 (Windows, mit echtem Stoff):
    - Messfahrt: Hoch 112,5 / 109,2 fps (alt/neu), Episch 58,1 / 57,4 fps, Bild p99 15,1 / 15,5 und
      22,9 / 23,7 ms, keine Hänger über 50 ms.
    - Anlauf: Die ersten Bilder nach dem Laden kosteten 8 bis 16 ms mehr. Das größte Bild nach dem Vorhang war
      20,6 statt 11,9 ms (Hoch) und 30,7 statt 20,4 ms (Episch).
    - Grafikspeicher: rund 280 MB mehr als mit alten Figuren (vorher 150 MB).
    - Ursache: Der Stoff wurde für alle 138 Figuren schon beim Bau eingerichtet, auch für ferne. Eine Einrichtung
      dauerte im Container 6 bis 14 ms, und der größte Teil davon steckte in der Haftung, die GDScript für jede
      Ecke einzeln ausrechnete.
    - Behoben:
      - Der Stoff wird erst eingerichtet, wenn eine Figur zum ersten Mal nah kommt, höchstens 2 Figuren je Bild.
      - Haftung nach Höhe im Modul (`einrichten_huefte`), mit Zwischenspeicher je Quelle: Ist das Modell schon
        bekannt, kostet die Einrichtung 0,6 ms (höchstens 1,1).
      - Die erste Figur je Modell richtet den Stoff schon beim Bau ein, meist noch hinter dem Ladevorhang.
      - Die beidseitige Materialkopie gibt es nur einmal je Ausgangsmaterial (`material_setzen`); vorher
        überschrieb `figur.gd` sie beim Umschalten mit dem einseitigen Material.
  - Nachmessung 22.11.2026, 18:05 (nach „erst nah einrichten"):
    - Anlauf unverändert: Ab Bild 5 kostete jedes Bild 8 ms (Hoch) bis 16 ms (Episch) mehr.
    - Grafikspeicher: rund 400 MB mehr als mit alten Figuren.
    - Eigentliche Ursache: Das schnelle Hochladen griff nie. Godot legt die Ecken in Blöcken ab: erst alle Orte
      (12 Byte je Ecke), dann alle Normalen mit Tangenten (8 Byte je Ecke). Die Prüfung erwartete eine verschachtelte
      Anordnung und brach stumm ab. Dadurch baute jeder nahe Stoff sein Mesh jedes Bild neu, mit Arbeit im
      Hauptstrang und neuem Grafikspeicher, den Godot erst verzögert freigibt.
    - Behoben:
      - Beide Anordnungen werden unterstützt: Schrittweite der Orte und der Normalen getrennt, vom RenderingServer
        erfragt.
      - Die Flicken nehmen denselben Weg.
      - Jeder Abbruch meldet sich jetzt mit einer Warnung, und `schnell_aktiv()` zeigt den Stand je Stoff.
    - Container mit 40 Menschen, mehrere Kerne: Hochladen 0,9 statt 4,4 ms, insgesamt 7,2 statt 10,5 ms je Bild.
  - Nachmessung 22.11.2026, 18:52 (mit schnellem Hochladen): Der Anlauf ist auf Windows weiter 8 ms (Hoch) bzw.
    16 ms (Episch) teurer, im Wechsel mit Bildern ohne Mehrkosten. Der Grafikspeicher liegt weiter 400 MB höher.
    - Messung ohne Grafik im Container: Im Anlauf rechnet der Stoff 1 bis 3 nahe Stoffe in etwa 0,5 ms je Bild.
      Läuft der Stoff, wird aber nie nah, kostet der Anlauf so viel wie ganz ohne Stoff. Die Mehrkosten entstehen
      also erst, wenn Figuren nah umschalten. Wiederholungen streuen im Container allerdings um bis zu 5 ms, daher
      ist das kein Beweis.
    - Verdacht: Der Takt hat auf Godots Thread-Pool gewartet. Der ist im Anlauf mit Shadern und Hintergrund-Laden
      voll, und der Hauptstrang wartete, bis der Pool überhaupt zum Stoff kam.
    - Geändert:
      - Der Hauptstrang rechnet selbst mit und nimmt sich jeden Stoff, den noch kein Helfer angefangen hat. Er
        wartet nur auf Stoffe, die gerade in Arbeit sind.
      - Helfer, die später drankommen, finden nichts mehr vor. Ihre Gruppen werden im nächsten Bild aufgeräumt.
    - Zum Gegenprüfen misst `werkzeuge\messung_figuren.bat` jetzt zusätzlich `hoch_figuren_neu_ohne_stoff`
      (`STOFF_AUS=1`). `STOFF_STATISTIK=1` gibt alle 60 Bilder Anzahl und Zeit des Stoffs aus.
  - Der Kittelstreifen unter dem Kettenhemd, der sich wie ein Schlauch um den Oberschenkel legte, ist behoben
    (26.11.2026): Das Kettenhemd reicht jetzt bis zum Knie, der Streifen entfällt (`docs/grafik-richtung.md`).

## Verdeckungsprüfung (Occlusion Culling), 23.11.2026

Was hinter Mauern und Häusern liegt, wird nicht mehr gezeichnet. Godot bringt das mit (`project.godot`:
`rendering/occlusion_culling/use_occlusion_culling`), dafür ist kein Modul nötig. Die Verdecker baut
`szenen/welt/verdecker.gd`:

- **Mauern** (`burgbau.gd`): Jedes Mauerstück wird ein Quader vom Fuß bis knapp unter den Wehrgang, ohne Zinnen.
  Frei bleibt er an Toren und Nachbartoren, Tortürmen und Türmen, denn dort kann man hindurch- oder hineinsehen.
- **Häuser** (`stadthaeuser.gd`): je Haus ein Quader innerhalb der Mauern, vom Erdgeschoss bis unter die Traufe.
  Begehbare Häuser bekommen keinen, damit man von innen durch die Fenster hinaussieht.
- Grundsatz: Ein Verdecker ist immer etwas kleiner als der Bau. Er darf nie mehr verdecken als der Bau selbst.
- `VERDECKUNG_AUS=1` schaltet die Verdeckung zum Vergleich ab (`autoload/grafik.gd`).

Probe `tests/_verdeckung_probe.gd`: 10 feste Blickpunkte in Drachenstein, je mit und ohne Verdeckung.

| Blickpunkt | Objekte | Draw Calls | Dreiecke |
|---|---|---|---|
| Markt | 2836 → 2643 | 2110 → 1917 | 9,07 → 8,16 Mio. |
| Nordtor | 2397 → 1814 | 1793 → 1210 | 7,78 → 6,78 Mio. |
| Südtor | 5235 → 4066 | 4583 → 3444 | 11,29 → 9,98 Mio. |
| Vorburg | 5277 → 4405 | 4494 → 3702 | 9,56 → 9,06 Mio. |
| Mittelburg | 3972 → 2451 | 3370 → 1855 | 5,74 → 4,20 Mio. |
| Oberburg | 2803 → 2535 | 2162 → 1918 | 4,51 → 4,11 Mio. |
| Stadt aus der Luft | 5192 → 5184 | 4588 → 4580 | 11,41 → 11,41 Mio. |
| Summe (10 Punkte) | −15 % | −17 % | −8 % |

Die Bildpaare unterscheiden sich nur durch bewegte Menschen, Tiere, Bäume, Namensschilder und Schattenkanten.
Es fehlt nichts, was man sehen müsste. Aus der Luft verdeckt erwartungsgemäß nichts.

Noch nicht verdeckt und als Nächstes lohnend:
- das Gelände (Burgberg und Hügel verdecken ganze Stadtteile);
- die massiven unteren Teile von Türmen und Burggebäuden;
- Bewuchs als Ganzes: Ein MultiMesh wird nur als Ganzes verdeckt, nicht je Baum.

## Stoff: Warten auf die Grafikkarte (24.11.2026)

Messung 24.11.2026, 16:31 (Windows, mit Verdeckung), Anlauf auf Hoch, Bild 6 bis 12:

| | Bildzeit | davon nach dem Zeichnen |
|---|---|---|
| alte Figuren | 10 bis 12 ms | 5 ms |
| neue Figuren mit Stoff | 19 bis 21 ms | 12 bis 13 ms |
| neue Figuren ohne Stoff (`STOFF_AUS=1`) | 11 bis 13 ms | 5 ms |

- Der teurere Anlauf kommt vom Stoff. Er kostet etwa eine Bildzeit der Grafikkarte (Hoch etwa 9 ms, Episch etwa
  17 ms): Der Prozessor wartet auf die Grafikkarte.
- Im Anlauf wird gar kein Stoff gerechnet. Die Messung weist jetzt `stoff_ms` mit `stoffe_max` je Abschnitt aus.
  Ursache ist das Einrichten: `surface_get_arrays` und `mesh_get_surface` lesen die Mesh-Daten von der Grafikkarte
  zurück. Godot 4 hält sie nicht im Arbeitsspeicher und wartet dafür, bis die Grafikkarte alles Bisherige fertig hat.
  Das Vorwärmen je Modell beim Bau tat das mehrfach je Figur, ebenso jede Figur, die nah kam, und jeder Flicken.
  Im Software-Renderer des Containers kostet das nichts, deshalb war es dort nicht zu sehen.
- Behoben:
  - Mesh-Daten und Anordnung des Eckpuffers werden je Quelle nur einmal gelesen und zwischengespeichert. Neue
    Meshes entstehen aus den eigenen Daten statt aus Rücklesungen.
  - Dreifache Pufferung: Je Stoff und Flicken gibt es drei Meshes. Beschrieben wird immer das, das die Grafikkarte
    seit zwei Bildern nicht mehr liest.
  - Einrichten mit bekanntem Modell: 0,3 ms je Mensch.
- Grafikspeicher: Mit und ohne Stoff gleich (2017 MB gegen 1633 MB mit alten Figuren). Die rund 380 MB kommen von
  den neuen Figuren selbst, nicht vom Stoff. Die Modelldateien sind seit der Messung vom 22.11. (+150 MB) gleich
  groß; der Zuwachs ist noch offen.
- Verdeckungsprüfung auf der Messfahrt Hoch: Draw Calls 2410 → 1608 (−33 %), Grafikkarte 8,2 → 7,7 ms.

## Grafikspeicher der neuen Figuren (24.11.2026)

Die rund 380 MB mehr Grafikspeicher mit realistischen Menschen kamen nicht vom Stoff (Messung mit `STOFF_AUS=1`:
gleich viel). Ursache waren die Texturen. Alle 130 Bilder der Menschen und 39 der Ausstattung waren verlustfrei
ohne Mipmaps importiert (`compress/mode=0`, `mipmaps/generate=false`). Godot stellt Bilder neben einem glTF erst im
geöffneten Editor auf komprimiert um (`detect_3d`). Ohne Editor blieben sie unkomprimiert, und ohne Mipmaps
flimmerten feine Muster in der Ferne.

- Behoben:
  - Alle diese Importe sind jetzt VRAM-komprimiert mit Mipmaps, Normalmaps als Normalmap.
  - `werkzeuge/textur_import.py` setzt das nach jedem Bau (`menschen_vorrat.py`, `modell_laden.py`).
  - Gelände-Daten (Höhen) bleiben bewusst verlustfrei.
- Probe `tests/_grafikspeicher_modelle.gd` (alle 17 Menschenmodelle je einmal): 415 → 126 MB.
- Je Exemplar (`tests/_grafikspeicher.gd`) kostet ein Mensch nur etwa 0,6 MB; davon gehen 0,13 MB auf die
  Fern-Fassungen.
- Bildvergleich: Gesichter, Haare und Leder sehen gleich aus, Stoffe flimmern nicht mehr (kein Moiré).
- Die Messskripte (`messung_figuren.bat`, `rundgang_und_messung.bat`) importieren nach dem Holen geänderte Dateien
  (`--import`). Sonst greifen neue Importeinstellungen erst beim nächsten Öffnen des Editors; die Messung von 18 Uhr
  zeigte deshalb noch die alten 2021 MB.

## Stoff: kein Zurücklesen mehr (24.11.2026, Messung 18 Uhr)

Nachmessung nach dem Zwischenspeicher (Windows, Hoch, Anlauf Bild 6 bis 12):

| | Bildzeit | nach dem Zeichnen | Grafikkarte |
|---|---|---|---|
| alte Figuren | 10 bis 17 ms | 5 bis 11 ms | 9,7 ms |
| neue Figuren mit Stoff | 18 bis 21 ms | 12 bis 14 ms | 10 ms |
| neue Figuren ohne Stoff | 11 bis 13 ms | 4 bis 6 ms | 8,8 ms |

Auf Episch dasselbe Bild: mit Stoff 27 bis 32 ms (nach dem Zeichnen 20 bis 22 ms, Grafikkarte 18 ms), alte Figuren
15 bis 19 ms. Der Mehraufwand ist weiter fast genau eine Bildzeit der Grafikkarte; auf der Messfahrt und im übrigen
Anlauf (Mittelwert 9,9 gegen 9,8 ms) ist er weg. Die Zählung im Modul (`STOFF_STATISTIK=1` meldet jedes
Zurücklesen mit Bildnummer) zeigt den Grund: Der Zwischenspeicher hilft erst beim zweiten Mal. Die Körper laden im
Hintergrund und kommen über viele Bilder verteilt an. Jedes Modell liest beim ersten Stoff seine Quellen und die
Anordnung des Eckpuffers einmal zurück, und jedes solche Bild wartet auf die Grafikkarte.

- Behoben, ohne jedes Zurücklesen:
  - Anordnung des Eckpuffers: Schrittweiten und Versätze sagt der RenderingServer aus dem Format, das das ArrayMesh
    im Arbeitsspeicher kennt. Ort, Normale und Tangente schreibt der Stoff selbst. Die Tangente kodiert er wie Godot
    ohne Tangenten-Array (beliebig senkrecht zur Normale) und schreibt sie jetzt jedes Bild mit; vorher blieb sie
    auf dem Stand des ersten Bildes.
  - Quellen: `werkzeuge/stoff_daten.gd` schreibt je Modell die Daten der Stoffquellen nach
    `modelle/figuren/menschen/<name>/stoff_daten.res` (alle 17 zusammen 472 KB). `figur.gd` lädt sie mit dem
    Körper im Hintergrund und gibt sie dem Modul vor (`Stoff.quelle_vorgeben`), bevor es den ersten Stoff
    einrichtet. Passen sie nicht mehr zum Modell (andere Ecken- oder Indexzahl), nimmt das Modul sie nicht an und
    liest wie früher zurück. `menschen_vorrat.py` ruft das Werkzeug nach dem Bau auf (mit `GODOT=<pfad>`).
  - `STOFF_PRUEFEN=1` vergleicht einmal je Anordnung den selbst gefüllten Puffer mit Godots eigenem (liest dafür
    zurück, nur für Tests).
- Probe `tests/_stoff_ruecklesen.gd` (alle 17 Modelle mit Stoff, Vulkan im Container): ohne Stoffdaten 35
  Rücklesungen, mit Stoffdaten keine. Alle 12 geprüften Anordnungen sind genau gleich mit Godots Puffer, alle
  25 Stoffe laden schnell hoch. Bild vorher/nachher: höchstens 2 von 255 Unterschied je Bildpunkt.

## Gelände als Verdecker (24.11.2026)

`gelaende.gd` baut aus den Höhen ein grobes Gitter (20 m, `VERDECKER_SCHRITT`). Jeder Gitterpunkt liegt auf der
tiefsten Höhe der angrenzenden Zellen, 0,3 m darunter. So bleibt jedes Dreieck überall unter der Geländefläche und
verdeckt nie mehr als das Gelände selbst. Zellen mit Loch (Tunnel) bleiben frei, je Kachel gibt es einen
Verdecker. `GELAENDE_VERDECKER_AUS=1` schaltet ihn zum Vergleich ab.

Probe `tests/_verdeckung_probe.gd` (Container, 10 Punkte der Strecke stadt_palas und 4 Blicke von außen):

| | Objekte | Draw Calls | Dreiecke |
|---|---|---|---|
| Summe ohne → mit | 47 122 → 44 973 (−5 %) | 35 512 → 33 357 (−6 %) | 112,2 → 108,3 Mio. (−3 %) |
| bester Punkt (Strecke 35, Zwinger) | 2797 → 2389 | 2033 → 1625 (−20 %) | 5,68 → 4,83 Mio. |
| Nordhang | 4917 → 4545 | 3961 → 3589 (−9 %) | 10,44 → 9,56 Mio. |
| Feld Ost | 4881 → 4517 | 3997 → 3633 (−9 %) | 10,95 → 10,66 Mio. |

- Bilder: Es fehlt nichts. Ein scheinbar fehlender Fels bei Strecke 56 kam von einer noch laufenden Überblendung
  (nur 8 Bilder Wartezeit). Mit 60 Bildern sind beide Bilder gleich.
- Bauzeit: 80 bis 115 ms im Container (140 Verdecker, 8000 Zellen), einmal beim Laden der Region. Kandidat fürs
  Modul, falls es auf Windows spürbar ist.
- Der Gewinn ist kleiner als bei Mauern und Häusern: Drachenstein liegt meist offen am Hang, und das grobe Gitter
  liegt in Senken deutlich unter der Fläche.

## Verdecker für massive Türme und Gebäude (25.11.2026)

Neu sind Quader nur dort, wo man sicher nicht hineinsieht:
- **Volle Rundtürme** (`burgbau.gd`, Typ ≠ 2 und ohne Zugang): Quader mit halber Kante r·0,7 − 0,15 bis unter das Gesims.
- **Nicht begehbare Gebäude**: der Mauerkörper bis unter die Traufe, je Seite 0,15 m nach innen.
- **Wandseiten eigenständiger Türme** (`turm.gd`): je Ebene, nur Seiten ohne Tür.

Hohle Türme, begehbare Gebäude und Tortürme bleiben frei. `MASSIV_VERDECKER_AUS=1` schaltet die neuen Verdecker
zum Vergleich ab.

Probe wie oben, 20 Bilder je Punkt (deshalb andere Ausgangswerte als im Abschnitt davor):

| | Objekte | Draw Calls | Dreiecke |
|---|---|---|---|
| Summe ohne → mit | 42 568 → 42 551 | 31 496 → 31 458 (−0,1 %) | 105,96 → 105,89 Mio. |
| Strecke 0 | 2303 → 2291 | 1429 → 1407 (−1,5 %) | 7,45 → 7,40 Mio. |
| Feld Ost | 4517 → 4506 | 3633 → 3622 | 10,66 → 10,64 Mio. |

- Bilder: Es fehlt nichts. Die Unterschiede kommen nur von der Spielerfigur (Bewegung) und dem eingeblendeten Ortsnamen.
- Gewinn: fast keiner. Die Blickpunkte liegen in der Stadt und auf offenem Feld. Dort verdecken Mauern, Häuser und
  Gelände schon, was die massiven Teile verdecken würden. Die Verdecker bleiben trotzdem drin, weil sie wenig kosten:
  wenige Quader, einmal beim Laden gebaut. Bei Blicken über eine Burg hinweg (Türme vor Stadtteilen) können sie helfen.
- Folgerung für die Reihenfolge: Mehr Verdecker an Bauten bringen kaum noch etwas. Der nächste Hebel liegt bei dem,
  was hinter den Verdeckern trotzdem gezählt wird. Pflanzen im MultiMesh werden nur als ganzer Block verworfen, also
  kommt als Nächstes die Blockgröße der Vegetation.

## Stadthäuser, Felsen und Ersatzbäume in Kacheln (25.11.2026)

Ein MultiMesh hat **einen** Begrenzungsquader über alle Exemplare. Ein Häuser-MultiMesh über die ganze Stadt
(oder Felsen über die ganze Region) ist deshalb fast immer irgendwo im Bild und wird nie weggeschnitten –
weder vom Sichtkegel noch von den Verdeckern. Jetzt:

- `stadthaeuser.gd`: Häuser je Form, Variante **und Kachel** (`KACHEL` = 128 m) in einem MultiMesh.
- `bewuchs.gd` (`_zeige`): Felsen und die Ersatz-Bäume/Büsche je `BAUM_KACHEL` (128 m), unter einem Gruppenknoten.

Probe Drachenstein, 14 Blickpunkte (Objekte | Draw Calls | Mio. Dreiecke | Schatten-Draw-Calls | Mio. Schattendreiecke):

| Stand | Draw Calls | Dreiecke | Schatten-DC | Schattendreiecke |
|---|---|---|---|---|
| vorher (ein MultiMesh je Form) | 31 454 | 105,9 | 10 123 | 59,2 |
| Kacheln, Häuser 64 m | 34 810 | 86,5 | 10 701 | 47,2 |
| Kacheln, Häuser 128 m (genommen) | ≈ 33 700 | ≈ 88 | – | ≈ 48 |

Auf der Strecke durch die Stadt (Strecke 0–42) fallen die Dreiecke um rund 30 %. An den Feldpunkten mit Blick
auf die Stadt bleiben die Dreiecke gleich, die Draw Calls steigen (128-m-Häuser: +1000 statt +1400 je Punkt).
Weil auf dem Messrechner die GPU der Engpass ist (Hoch: GPU p50 7,8 ms, Render-CPU 2,5–3,5 ms), ist weniger
Dreiecke den kleinen Draw-Call-Aufschlag wert. Bilder alt/neu sind gleich (Unterschiede nur in Einblendtexten).

Damit ist die Optimierungsrunde abgeschlossen; weiter geht es mit dem Ausbau des Spiels.

## Geräusche (26.11.2026)

Bis hierher war das Spiel stumm. Jetzt (`autoload/klang.gd`, Dateien in `klaenge/`, Quellen in `klaenge/QUELLEN.md`):

- **Quellen**, alles CC0:
  - Eigene Synthese mit numpy (`werkzeuge/klaenge_erzeugen.py`): Wind (sanft, stark mit Pfeifen), Feuer, Brandung,
    sechs Vogelarten, Amboss, zwei Kirchenglocken nach der Teiltonreihe, Musketenschuss, Schritte auf Gras, Erde und
    Holz (aus Kenneys Schritten abgeleitet).
  - Kenney „50 RPG sound effects“ und artisticdude „RPG Sound Pack“ von OpenGameArt: Schritte auf Stein, Türen,
    Knarren, Riegel, Kettenhemd, Schwert, Metall, Leder, Stoff.
  - 91 Dateien, 1,6 MB (OGG).
- **Umgebung**: sanfter Wind überall draußen, starker Wind mit Pfeifen ab etwa 6 m über dem Boden (Wehrgang, Turm);
  drinnen (Decke über dem Kopf, Strahl nach oben alle 0,5 s) gedämpft. Vogelrufe bei Tag um den Hörer, morgens und
  abends vor allem Amseln. Brandung nahe der Meereshöhe.
- **Orte**: Feuer knistert in Feuerkörben, Essen und der Schmiede. In der Schmiede hämmert tagsüber jemand auf den
  Amboss (drei bis sechs Schläge, dann eine Pause). Zur vollen Stunde schlagen die Glocken von St. Marien, im
  Bergfried und in Gravemarch die Stunde.
- **Bewegung**: eigene Schritte je nach Untergrund (Bau: Stein, Steg und Ausstattung: Holz, Gelände nach der Maske:
  Burghof Stein, Weg Erde, sonst Gras), leiser beim Schleichen, ein Aufsetzen nach Sprung oder Fall. Die Leute bis
  12 m um die Kamera sind ebenfalls zu hören.
- **Tore und Türen** (`fluegel.gd`): Tore knarren schwer beim Öffnen, schlagen dumpf zu, danach fällt der Riegel.
  Türen öffnen und schließen leichter.
- **Kampf** (`kampf.gd`): Schwert ziehen, Schwung, Treffer auf Metall, Parade, Musketenschuss (bis 300 m zu hören).
- Jedes Geräusch hat Varianten oder eine leicht schwankende Tonhöhe und Lautstärke, damit nichts maschinell klingt.
  Ein Pool aus 24 Klangquellen spielt die einzelnen Geräusche. Die Busse „Umgebung“ und „Geraeusche“ liegen unter
  Master. Im Haupt- und Pausemenü schaltet „Ton“ die Gesamtlautstärke in fünf Stufen (100, 75, 50, 25 %, aus),
  gespeichert in `user://einstellungen.cfg`.
- Test: `tests/test_klang.gd`.
- Offen: getrennte Regler für Umgebung und Geräusche, Hall in Innenräumen und Gewölben, Tiere (Hühner, Pferde, Hunde), Stimmengewirr auf dem
  Markt, Regen.

## CLOTH Stufe 1: eigenständiger Rechenkern (28.11.2026)

Nach dem Architekturdokument der Engine (`custodum-engine/docs/architektur.md`, Abschnitt 4) ist das Stoffmodul jetzt
das Engine-Modul **CLOTH**:
- **Rechenkern ohne Godot** (`custodum-engine/src/cloth/tuch.*`, Klasse `cloth::Tuch`): Aufbau aus Ecken, Dreiecken,
  Knochengewichten und Haftung; je Bild Knochen, Körperursprung, Kapseln und der Stand der Unterlage. Alles, was vorher
  in `Stoff` gerechnet wurde (Häutung, XPBD, Bewegungsraum, Weitbindungen, Kollision, Lagen, Anhänge, Normalen), liegt
  im Kern. `Stoff` liest nur noch die Szene, gibt sie dem Kern und zeichnet; Schnittstelle in GDScript unverändert.
- **Gleich wie vorher**: `werkzeuge/stoff_vergleich.gd` rechnet alle Menschenmodelle (27 Stoffteile, 9184 Punkte) nach
  festem Muster 150 Bilder lang und vergleicht Punkt für Punkt. Alter und neuer Kern: Abweichung 0 (bitgenau), Zeit
  gleich (241 µs gegen 247–272 µs je Stoffteil und Bild, ein Kern).
- **Eigener Test ohne Godot** (`custodum-engine/tests/cloth/`): hängendes Tuch, Dehnung unter 1 %, Determinismus,
  Wind, Kapsel, Trägheit, Lagen, Anhänge, Stoffarten (12 Prüfungen).
- **Neu: Wind** (`luft`, `luft_druck`): Staudruck auf jedes Dreieck nach seiner Lage und der Geschwindigkeit des
  Stoffs, einmal je Bild. Die Figuren geben den Wind aus EDEN am eigenen Ort mit Böen je Figur weiter
  (`figur.gd`, `_stoff_luft`), der Körper schirmt 40 % ab. Messung (Probe mit festem Muster): bei 4 m/s bewegt sich der
  Saum bis 12 cm, im Sturm (12 m/s) bis 15 cm (dann begrenzt der Bewegungsraum). Auch ohne Wind bremst die Luft jetzt
  die Bewegung (bis 5 cm Unterschied zum alten Stand beim Gehen).
- **Neu: Stoffarten** (`stoffart_setzen`): Leinen, Wolle, Leder, Kettengeflecht, Fahnentuch mit Biegung, Dämpfung,
  Bewegungsraum und Luftdruck aus dem Flächengewicht. Die Figuren nehmen den Luftdruck ihrer Stoffart
  (`STOFF_TEILE`), Biegung und Dämpfung bleiben je Teil abgestimmt.

Nächste Schritte für CLOTH: Fahnen, Banner und Vorhänge als echter Stoff (ungehäutete Flächen mit fester Kante, nah
statt des Shaders `fahne.gdshader`), Umhänge und Mäntel, Abstufung nach Entfernung und Sichtbarkeit im Kern.

## CLOTH Stufe 2: Fahnen, Ebenen, Abstufung, Flächen am Knochen (29.11.2026)

- **Fahnen und Banner als echter Stoff** (`szenen/welt/fahnen_stoff.gd`): Der Burgbau baut je Fahne ein Shader-Tuch
  (`Fahne_<i>`, für die Ferne). Bis 90 m ersetzt es ein feines Netz (etwa 30 cm Maschen, bis 33 × 13 Punkte) als
  Stoff der Art Fahnentuch im Wind aus EDEN, mit Böen je Fahne; am Mast bzw. an der Stange haftet es. Banner bleiben
  vor ihrer Mauer (Ebene). Beim Wechsel nach nah rechnet der Stoff eine Sekunde vor. Nicht im Baucache (entsteht nach
  Bau oder Laden). Drachenstein: 3 Fahnen, 7 Banner.
- **Banner** aus Wolle mit Saumstange: Masse je Punkt im Modul (die unterste Reihe trägt etwa so viel wie das ganze
  Tuch). Ohne Stange hob ein Sturm (20 m/s) die Banner waagerecht von der Mauer: physikalisch richtig für leichtes
  Tuch, aber echte Banner sind beschwert.
- **Modul**: `einrichten_flaeche` für Flächen ohne Haut (ein gedachter Knochen = Lage der Quelle), `ebene_hinzufuegen`,
  `skelett_setzen` (Kapseln für eine Fläche an einem Knochenanhang), Abstufung `stufe` 0 voll, 1 halb, 2 ruhend, auf
  Wunsch nach Entfernung und Sichtbarkeit (`abstufung`).
- **Figuren**: bis 6 m volle Schrittrate, weiter weg oder außer Sicht halbe. Messung (`werkzeuge/stoff_vergleich.gd`,
  ein Kern): voll 258 µs, halb 158 µs je Stoffteil und Bild; Unterschied im Mittel 5 mm, höchstens 5,6 cm.
- **Umhang** (Probe `tests/_umhang_probe.gd`, nicht im Spiel): Wollumhang an einer Wache, Fläche an `spine_03`, Kapseln
  an Rumpf, Armen und Beinen; hängt um Schultern und Beine und weht im Wind. Für das Spiel gehört der Umhang in den
  Figurenbau (`werkzeuge/mensch_bauen.py`), der die MakeHuman-Daten braucht (in dieser Umgebung nicht vorhanden).
- **Tests**: `tests/test_cloth.gd` (Fahne weht mit dem Wind, reißt nicht aus, Banner liegt an der Wand an und nicht
  dahinter, Abstufung, Stoffarten), Kerntest in der Engine 16 Prüfungen.

## CLOTH: Umhänge im Spiel (29.11.2026)

- **Figurenbau**: `werkzeuge/mensch_bauen.py` mit `umhang=1` baut einen Wollumhang (Waidblau) über dem Rücken: oben
  von Schulter zu Schulter auf Schultern und Rücken, darunter lotrecht bis zur Wadenmitte, unten 1,75-mal so breit.
  Für die Ferne Federknochen-Ketten `umhang_<Kette>_<Glied>` an `spine_03`. Die MakeHuman-Daten (CC0) lassen sich
  in dieser Umgebung selbst holen (Bezug im Kopf des Skripts); der neu gebaute Vorrat ist für alle Figuren ohne
  Umhang byte-gleich mit dem bisherigen. Wachen (`wache_1`, `wache_2`, `wache_frau`) tragen jetzt einen Umhang.
- **Nah echter Stoff** (`figur.gd`, `STOFF_TEILE["Umhang"]`): Wolle, haftet nur oben (7 cm unter dem Nacken, 16 cm
  Übergang), Kapseln an Rumpf (Gesäß samt Rock), Hals, Oberarmen und Beinen, liegt über dem Wappenrock (Lagen mit
  3 cm Abstand und 25 cm Reichweite).
- **Fehler im Modul behoben**: Die Seite einer Lage (vor oder hinter der Unterlage) wurde in jedem Bild aus der
  Lage am Körper bestimmt. Folgt die Unterlage den Beinen stärker als der Stoff darüber (Wappenrock 80 %, Umhang
  25 %), kippte sie beim Ausschreiten, und der Stoff wurde durch die Unterlage nach vorn geschoben. Jetzt wird die
  Seite einmal in der Ruhelage festgelegt. Über 10 cm hinaus bekommen nur Punkte einen Partner, die über der
  Unterlage liegen. Wirkung auf die übrigen Lagen (Schürze, Wappenrock, Kettenhemd-Schoß): im Mittel 0,4 mm,
  höchstens 6 cm (dort, wo die Seite vorher kippte; vermutlich die Ursache des alten Mangels „am Saum der Schürze
  sticht der Rock stellenweise durch").

## ORBIT Stufe 1: Planer für das Nachladen (1.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 5). Stufe 1 übernimmt die Entscheidungen der
Zellwelt (`autoload/zellwelt.gd`): was geladen sein soll, in welcher Reihenfolge, was vorgeladen und was frei wird.
Einzelheiten und Messung in `docs/05-phase2-zellen.md` (Schritt 3a). Tests: `custodum-engine/tests/orbit/` (19
Prüfungen ohne Godot), `tests/test_zellwelt.gd` (mit ORBIT und mit `ORBIT_GDSCRIPT=1`).

Nächste Stufen für ORBIT: Regionen ohne Ladebildschirm aneinanderhängen (zusammenhängende Welt), Fernmodelle (HLOD)
für Burg und Städte, Spielstand je Zelle, Speicherbudget mit echten Messwerten je Zelle (heute nur grob über den
statischen Speicher).

## ANIMA und PATHFINDER Stufe 1 (1.12.2026)

Engine-Module nach `custodum-engine/docs/architektur.md` (Abschnitte 6 und 12). Vorher gingen die Leute nur gerade
von Wegpunkt zu Wegpunkt; auch Flucht und Hineilen liefen gerade auf das Ziel zu (notfalls durch Mauern), und die
Reaktionen standen verstreut in `person.gd`.

- **PATHFINDER** (Knoten `Wegnetz`, Kern `src/pathfinder`): Laufkarte in Kacheln von 32 × 32 m (0,5 m Raster) mit
  bis zu vier Stockwerken je Stelle (Hof, Wehrgang, Turmzimmer), Kopfhöhe und Dach; hinauf höchstens eine Stufe
  (0,45 m), hinab bis 1 m. Vermessen mit Strahlen von oben um die Kamera (72 m), 1 ms je Bild, hinter dem
  Ladebildschirm 25 ms. A* mit geglätteten Wegen, Fluchtpunkt, nächster Unterstand.
  Drachenstein (Container): alle 11 Mauertreppen mit Weg auf den Wehrgang (Suche 1,4–3 ms), Unterstand für 11 von 12
  geprüften Leuten. Vermessen 150 ms je Kachel (gut 12 000 Strahlen); darum ein **Zwischenspeicher**
  (`user://wegnetz/<Region>_<Schlüssel>/`, Schlüssel wie im Baucache): beim zweiten Besuch 94 Kacheln in 23 ms.
- **ANIMA** (Klasse `AnimaLeiter`, Kern `src/anima`, Autoload `Anima`): je Person Wahrnehmung (Lärm mit Reichweite
  und Dämpfung hinter Wänden, gezogene Waffe in Sicht, Regen und Dach), Gedächtnis (Angst und Alarm verfliegen),
  Persönlichkeit (Mut, Pflicht, Neugier; fest aus dem Namen) und Rolle (Bürger, Wache). Daraus die Handlung:
  Tagesablauf, fliehen, zurückweichen, zum Lärm eilen, warnen, sich unterstellen. Nah am Beobachter denkt eine Person
  alle 0,2 s, fern alle 3 s.
- **Im Spiel** (`person.gd`): Flucht, Hineilen, Unterstellen und der Rückweg zum Tagesablauf laufen über echte Wege.
  Neu: Bürger stellen sich bei Regen (und Schnee) unter, wer arbeitet erst bei Landregen; Wachen bleiben auf dem
  Posten. Ohne Bibliothek oder mit `ANIMA_AUS=1` gilt das bisherige Verhalten.
- **Tests**: `tests/test_anima.gd` (gebaute Welt: Laufkarte, Wege um eine Mauer, Treppe auf eine Bühne, Unterstand,
  Speichern und Laden einer Kachel, Unterstellen bei Regen, Flucht auf echtem Weg), `tests/test_leute.gd` mit und ohne
  ANIMA; in der Engine `tests/anima` (19) und `tests/pathfinder` (13) ohne Godot. Probe in Drachenstein:
  `tests/_wegnetz_probe.gd` (lokal).

Nächste Stufen: Gegner und Tiere auf PATHFINDER (Verfolgen um Ecken, Herden), ANIMA Social (Gespräche, Gruppen),
Tagesabläufe mit Bedürfnissen statt fester Wegpunkte, Laufkarte vorab für die ganze Region (Baucache füllen).

## PULSE Stufe 1: Körper auf dem Boden (1.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 8). Vorher standen die Füße der Leute dort, wohin
die Animation sie setzte: auf Treppen und Stufen hing ein Fuß in der Luft oder steckte in der Stufe, am Hang im Boden.

- **Kern** (`src/pulse`): Zwei-Knochen-IK je Bein (Knie in der Beugeebene der Animation), das Becken sinkt um den
  tieferen Fuß, stehende Füße legen sich auf die Bodenneigung, das Schwungbein bleibt, wie die Animation es führt.
  Dazu eine leichte Körperneigung in Richtung der Beschleunigung (Anfahren, Bremsen, Kurven).
- **Im Spiel** (`szenen/figuren/figur.gd`): Modifikator `PulseKoerper` am Skelett der realistischen Menschen, nach
  der Haltung; aktiv nur bis 25 m vom Beobachter (je Figur und Bild zwei Strahlen und etwas Rechnung). Ohne
  Bibliothek oder mit `PULSE_AUS=1` wie bisher.
- **Test**: `tests/test_pulse.gd` (Person an einer Stufe von 20 cm: beide Knöchel 7–8 cm über ihrem Boden, ohne PULSE
  steckt der obere Fuß 13 cm tiefer; am Hang von 15° beide Füße auf dem Boden); in der Engine `tests/pulse` (14).
  Probebild lokal: `tests/_pulse_bild.gd`.

Nächste Stufen: Schritte auf Treppen planen (Fußziele auf Stufen statt nur Bodenhöhe), Hände an Geländer und Türen,
Blick zu Personen und Lärm, Gewicht beim Tragen, Tiere (Vierbeiner) mit derselben IK.

## KINETIC Stufe 1: Außenballistik (1.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 10). Eigene Technik nur, wo sie gegenüber der
Physik von Godot einen Mehrwert hat: Godot rechnet Körper und Kollisionen, aber keine Geschosse. Vorher war der Schuss
des Spielers ein gerader Strahl ohne Flugzeit (Treffer sofort, bis 80 m), der Schuss der Gesetzlosen ein Würfelwurf.

- **Kern** (`src/kinetic`): Rundkugel unter Schwerkraft und Luftwiderstand (Beiwert über der Machzahl), Luftdichte
  aus Temperatur und Höhe, Wind, Streuung des glatten Laufs. Musketenkugel um 1750 (Kaliber .75, Kugel 17,5 mm,
  31,8 g, 420 m/s, Streuung 4 mrad): auf 100 m 289 m/s, 1330 J, 37 cm Fall, 0,29 s Flugzeit; auf 200 m 1,9 m Fall.
- **Im Spiel** (Autoload `Kinetic`, `autoload/kinetic.gd`): Spieler und Gesetzlose schießen über KINETIC; Temperatur
  und Wind kommen von EDEN. Der Treffer kommt nach der Flugzeit, die Wirkung nach der Restenergie (volle Wirkung bis
  etwa 75 m). Die Gesetzlosen legen auf die Brust an; ihr Zielfehler (30 mrad, gegen ein laufendes Ziel mehr) ergibt
  auf 10 m etwa 60 %, auf 25 m gut 20 % Treffer. Ihr Schuss ist jetzt zu hören, und die Leute reagieren darauf.
  Ohne Bibliothek oder mit `KINETIC_AUS=1` ein gerader Strahl.
- **Test**: `tests/test_kinetic.gd` (Scheibe in 100 m: Flugzeit, Fall, Restenergie; Seitenwind; der Schütze trifft
  sich nicht; Trefferquote auf einen Mann); in der Engine `tests/kinetic` (18).

Nächste Stufen: Durchschlag (Stoff, Bretter, Laub) und Abpraller an Stein, Einschläge sichtbar (Staub, Splitter),
Pistolen und Flinten (Schrot), Pfeile und Wurfgeschosse; danach Körper (Fässer, Karren) und Trefferzonen am Körper.

## NEXUS Stufe 1: Grundlage der Interaktion (1.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 13). Gemessen in Drachenstein: 31 Türen und Tore,
193 Personen, 183 ansprechbare Dinge. Vorher fragte jede Tür alle 0,25 s alle Personen ab (alle Türen einmal: 2,9 ms),
das Ziel des Spielers war das Nächste in Reichweite (auch hinter ihm oder hinter einer Wand), und wer sich bei Regen
unterstellte, ging zum selben Punkt wie alle anderen (Abstand 0,00 m).

- **Kern** (`src/nexus`): Register im Raster, Zielwahl nach Blick, Nähe-Abfragen, Platzvergabe mit Mindestabstand.
- **Im Spiel** (Autoload `Nexus`, `autoload/nexus.gd`):
  - Ziel des Spielers: was er anschaut (Kegel von 70° um den Blick der Kamera, ganz nah auch seitlich) und sehen
    kann (Strahl von den Augen); schaut er auf nichts, das Nächste, das er sehen kann. Die Kandidaten sammelt
    `nexus.gd` frisch aus der Gruppe (sonst wären Personen, die gerade versetzt wurden, bis zu einer Sekunde am alten
    Ort), NEXUS wertet sie und prüft die Sicht (zusammen etwa 0,04 ms je Bild).
  - Türen (`fluegel.gd`): „Kommt jemand?“ über das Raster: alle 31 Türen einmal 0,16 ms statt 2,9 ms. Das Register
    kostet dafür etwa 1 ms je Sekunde für den Abgleich (einmal je Sekunde und sofort bei Änderungen der Gruppen oder
    der Szene) und 0,1 ms zehnmal je Sekunde für die Orte der Personen nahe der Kamera.
  - Unterstellen (`person.gd`): jeder bekommt einen eigenen Platz unter dem Dach (0,8 m Abstand, begehbar und
    gedeckt laut PATHFINDER); der Platz wird frei, sobald er weitergeht.
  - Ohne Bibliothek oder mit `NEXUS_AUS=1` wie bisher.
- **Test**: `tests/test_nexus.gd` (Ziel nach Blick, nicht durch die Wand, Ersatzziel; Tür mit gehender und stehender
  Person; sechs Leute bei Regen unter einem Dach, kleinster Abstand 0,7 m); in der Engine `tests/nexus` (15).

Nächste Stufen: Angebote der Dinge für Leute (Bank, Brunnen, Werkbank, Marktstand) mit Belegung und Ablauf
(hingehen, ausrichten, Handlung, Dauer), Zustände (offen, verschlossen, kaputt) mit Speicherung, Werkzeuge und
Gegenstände in der Hand, Tiere an Tränke und Futter.

## ATLAS Stufe 1: Geländekacheln mit Detailstufen (1.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 8). Terrain3D bleibt als Schalter (gemessen:
Gewinn 1 bis 2 %, siehe `docs/03-messgrundlage.md`); ATLAS verbessert das eigene Gelände dort, wo es kostet.

Vorher baute `gelaende.gd` die 140 Kacheln von Drachenstein (881 × 581 Punkte zu 2,5 m, gut 1 Mio. Dreiecke) in
GDScript: 1,6 s im Container bei jedem Laden der Region (auf dem Referenzrechner der größte Teil der 0,66 s des
Geländes). Und jede Kachel wurde in voller Auflösung gezeichnet, auch weit hinten.

- **Kern** (`src/atlas`): Höhenfeld und Kachelbau wie im Skript (gleiche Punkte, Normalen, Dreiecke, Löcher), dazu
  Detailstufen mit jedem 2., 4., 8. Punkt. Der Rand jeder Kachel bleibt voll, darum passen Nachbarn in jeder
  Kombination ohne Spalt. Je Stufe wird der größte Höhenfehler gemessen und als Schlüssel ins Mesh gelegt: Godot
  nimmt die Stufe erst, wenn dieser Fehler auf dem Bild unter einem Pixel liegt. Das Bild ändert sich also nicht;
  Kacheln mit Felswänden behalten ihre volle Auflösung bis weit hinaus, ebene Kacheln werden früh grob. Kacheln mit
  Loch (Tunnel) haben keine Stufen, Kacheln mit genauen Schnitten (Abgänge) baut weiter das Skript.
- **Im Spiel**: `gelaende.gd` baut die Kacheln über `AtlasGelaende`; Kollision, `hoehe_bei()` und alles, was auf den
  Boden gesetzt wird, bleiben unverändert (volle Auflösung). Ohne Bibliothek oder mit `ATLAS_AUS=1` wie bisher.
- **Gemessen** (Container): Kacheln bauen 1.603 ms → 99 ms. Vergleichsbild Drachenstein von oben (Software-Grafik):
  11,70 → 11,24 Mio. Dreiecke je Bild (−0,46 Mio., der Rest sind Bauten und Pflanzen); Bildvergleich ohne
  Unterschied am Gelände (Abweichungen nur bei Laub, Wasser und Ackerfurchen durch Wind und Zeitpunkt).
- **Test**: `tests/test_atlas.gd` (volle Auflösung gleich dem Skript in fünf Kacheln mit Loch und Rand, alle Stufen
  aller Kacheln dicht, Mesh mit drei Stufen, Höhenabfragen gleich, Bauzeit); in der Engine `tests/atlas` (17).

Nächste Stufen: Kollision und Verdecker ebenfalls in C++ (zusammen 170 ms), Gelände in Kacheln nachladen (mit ORBIT),
Felsen und Überhänge als eigene Formen, Übergänge zwischen Gelände und Bauten (Fundamente, Böschungen).

## FORGE Stufe 1: Flächenpuffer und Bausteine (2.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 9). Die Bauten entstehen beim Laden aus den Maßen
der Bauskripte in GDScript und liegen danach im Baucache. Nach jeder Codeänderung (also auch nach jedem Update für die
Spieler) passt der Schlüssel nicht mehr, und der erste Start baut alles neu (Referenzrechner: Laden 22 s statt 9 s).

Gemessen ohne Baucache in Drachenstein (Container): Bereitschaft der Region 16,8 s; davon Burgbauten 9,4 s,
Stadthäuser 3,4 s, Felsmassiv 2,1 s. In den Burgbauten 609 000 Vierecke, die meisten aus Bausteinen wie `_klotz`
(668 Aufrufstellen, vor allem die Einrichtung der Räume: 5,1 s), jeder Quader in GDScript gut 20 Lambda-Aufrufe und
36 einzelne Punkte.

- **Kern** (`src/forge`): Flächenpuffer und Bausteine (Viereck, Quader, Balken, Ring, Kegelstumpfmantel, Kegel,
  Bogenwand), Punkte in genau der Reihenfolge und Lage der GDScript-Fassung.
- **Im Spiel**: `burgbau.gd` (und `unterwelt.gd`) nehmen als Flächenpuffer eine `ForgeFlaeche` statt eines SurfaceTool;
  die Bausteine sind dort ein einzelner Aufruf. Aufrufstellen, Baucache und Schattenhülle bleiben unverändert. Ohne
  Bibliothek oder mit `FORGE_AUS=1` (Tests: `Burgbau.forge_an`) wie bisher.
- **Gemessen**: Neubau von Drachenstein ohne Baucache 16,8 s → 11,7 s (Container). Ergebnis gleich: alle 65 Burgbauten
  mit 213 Meshes, 1 405 Oberflächen und 6,7 Mio. Punkten stimmen mit der GDScript-Fassung überein (Punkte auf 0,1 mm,
  Normalen, UV, Tangenten, Materialien, Kollision).
- **Test**: `tests/test_forge.gd` (beide Fassungen bauen und vergleichen, Bauzeit); in der Engine `tests/forge` (13).

Nächste Stufen: Bausteine der Stadthäuser (UV aus der Lage, gedrehte Seiten; 3,4 s) und der Felsen (2,1 s), gleiche
Punkte zusammenlegen (heute je Viereck sechs Punkte; weniger Grafikspeicher), Detailstufen für Bauten (Zinnen,
Scharten und Einrichtung aus der Ferne weglassen), wiederkehrende Einrichtung als Exemplare statt einzeln.

## CIVITAS Stufe 1: Märkte und Preise (2.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 14). Vorher stand die Wirtschaft nur in festen
Sätzen (Brot ein Heller der Laib, „Seit Riverlock schwankt, sind die Preise für Salz gestiegen“), unabhängig von
Wetter, Jahreszeit und Lage.

- **Kern** (`src/civitas`): Marktwirtschaft je Siedlung, Waren und Betriebe als Daten (siehe Engine-README).
- **Daten** (`daten/wirtschaft.json`): neun Güter (Korn, Brot, Fisch, Torf, Holz, Salz, Eisen, Tuch, Töpferware) mit
  Preisen nach der Lore (Brot ein Heller, 1 Schilling = 12 Heller), drei Märkte: Drachenstein (20 000 Einwohner:
  Korn aus den Dörfern zur Ernte im Ernting, Bäcker, Fischer, Torfstich Lenzing bis Ernting, Salz, Eisen und Holz aus
  Valdrenn über Riverlock, Ausfuhr von Korn und Fisch), Riverlock (3 000, Salz- und Eisenhallen, Flussfischer), Dörfer
  (400, eigenes Korn und Torf, wenig Seefisch).
- **Im Spiel** (Autoload `Civitas`, `autoload/civitas.gd`): je Spieltag (steht für gut vier echte Tage) ein Schritt
  mit dem Wetter des Tages aus EDEN (Sturm: Fischer bleiben im Hafen; Regen: halber Fang), der Jahreszeit und dem
  Handel (ab Alarmstufe 2 kommt über Riverlock nichts mehr). Gespeichert mit dem Spielstand.
- **Dialoge**: Platzhalter `{ware}` (eigene Ware des Sprechers, Zuordnung über Wortteile im Namen), `{markt:gut}`,
  `{preis:gut}`, `{lage}` (die auffälligste Ware) und Bedingungen `lage_<gut>`, `preis_<gut>` (Prozent). Grete Lohm nennt
  den Brotpreis, die Händler am Markt, Bäcker und Schmied sprechen über ihre Ware, Bürger über das, was auffällt, die
  Fischer über den Fang, der Kaufmann aus Velmund über das Salz.
- **Beispiele** (Test): zwei Sturmtage: „Fisch ist kaum zu bekommen: das Pfund kostet sechs Heller statt zwei Heller.
  Seit dem Sturm bleiben die Boote im Hafen.“ Zehn Tage Alarm: Salz einen Schilling und acht Heller statt vier. Übers
  Jahr: Korn vor der Ernte gut 1,4-mal so teuer wie danach, Brot folgt; Torf im Spätwinter knapp.
- **Test**: `tests/test_civitas.gd` (17); in der Engine `tests/civitas` (13).

Nächste Stufen: Waren auf den Marktständen sichtbar nach Vorrat, Kaufen für Bürger (und was der Orden darf),
Wege der Waren zwischen den Märkten (Karren auf den Landwegen, Schiffe auf der Valn), Berufe und Arbeitsplätze der
Leute aus CIVITAS (ANIMA: wer wann wo arbeitet), Räumung und Handel der Zwölf (zerstörte Höfe und Märkte).

## CHRONOS Stufe 1: Ereignisse und Fristen (2.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 15). Vorher stand jede Frist einzeln im Code von
`autoload/ereignisse.gd` (Flag, gemerkter Tag, Konstante, eigene Prüfung): Sold zum Monatsanfang, Gold über dem Sold
(drei Tage), der Bürge (vier Tage), das Gold des Fälschers (fünf Tage). Ereignisse in der Welt gab es nicht.

- **Kern** (`src/chronos`): Zeitplan mit wiederkehrenden Ereignissen, Fristen, Zufall und festen Tagen, Weltzuständen,
  Chronik; Zeitsprünge werden Tag für Tag nachgeholt.
- **Daten** (`daten/ereignisse.json`): der Sold und die drei Fristen (Wirkungen im Format der Dialoge: setze, anzeige,
  verweis, meldung, ansehen), dazu neu: alle zehn Tage ein Schiff aus Velmund (nur bei offenem Handel; zwei Tage im
  Hafen, bringt 3 000 Pfund Salz, 400 Pfund Eisen und 1 500 Bündel Holz auf den Markt von Drachenstein, CIVITAS) und
  im Sturm mit 20 % je Tag ein Boot, das nicht zurückkommt.
- **Im Spiel** (Autoload `Chronos`, `autoload/chronos.gd`): an jeder Tagesgrenze; Bedingungen wie in den Dialogen
  und `sturm_heute` (EDEN); gespeichert mit dem Spielstand; beim Zeitsprung über Jahre (Ende des Probejahrs) wird
  nichts nachgeholt. `ereignisse.gd` bleibt als Rückfall ohne Bibliothek (oder mit `CHRONOS_AUS=1`).
- **Die Leute erzählen davon**: Platzhalter `{chronik}` (das Neueste der letzten fünf Tage, „Gestern hat der Sturm ein
  Boot genommen …“) in den Gerüchten der Bürger, Händler, Handwerker und Fischer; Bedingungen `chronik_neu`,
  `seit_<ereignis>`, `zustand_<ereignis>`.
- **Test**: `tests/test_chronos.gd` (15); die Fristen prüfen weiter `test_spaehwesen`, `test_akt2` und `test_stufe4`;
  in der Engine `tests/chronos` (14).

Nächste Stufen: Ereignisse mit Folgen über Wochen (Rufer-Umtriebe, Räumungen, Feuer), Weltzustände sichtbar (Schiff am
Kai, Trauer im Hafenviertel), Tagesabläufe der Leute nach Ereignissen (ANIMA), Erinnerung der Leute an den Spieler.

## ARCHIVE Stufe 1: sichere Spielstände (2.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 17). Vorher schrieb `speicher.gd` den Spielstand
als Text direkt über den alten: Ein Absturz oder Stromausfall beim Schreiben hätte den Platz zerstört, es gab keine
Prüfsumme und keine Sicherung, und für die Beschreibung im Menü wurde jeder Stand ganz gelesen.

- **Kern** (`src/archive`): Container mit Prüfsumme (CRC32), sicheres Schreiben (Zwischendatei, auf den Datenträger,
  zurückgelesen, dann umbenannt), Sicherungskette, Lesen des neuesten heilen Stands.
- **Im Spiel** (`autoload/speicher.gd`): Spielstände heißen `platz_<n>.spiel` (gepackt mit zstd, etwa ein Sechzehntel
  des Texts: 1,4 KB statt 22 KB), je Platz drei Sicherungen. Ist der Stand beschädigt, lädt das Spiel den neuesten
  heilen und sagt es nach dem Laden („Der Spielstand war beschädigt … Geladen wurde die Sicherung vom …“). Die
  Menüs lesen nur den Kopf. Alte Spielstände (`platz_<n>.json`) bleiben lesbar; der nächste Stand desselben Platzes
  löst sie ab. `Speicher.loesche(platz)` entfernt Stand und Sicherungen. Ohne Bibliothek oder mit `ARCHIVE_AUS=1`
  wie bisher.
- **Test**: `tests/test_archive.gd` (14: Ablage, Packen, Beschreibung, Sicherungen, beschädigter Stand, Absturz beim
  Umbenennen, alter Stand, Löschen); Speichern und Laden im Spiel prüfen weiter `test_akt1` und `test_region`; in der
  Engine `tests/archive` (15).

Nächste Stufen: Weltgedächtnis (Zustand einzelner Dinge, Türen, Leute je Region und Zelle, nur Änderungen),
Umzug alter Spielstände als Kette von Schritten je Version, Speichern im Hintergrund.

## SONORA Stufe 1: Raumklang, Verdeckung, Laufzeit (2.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 16). Vorher wurden Geräusche nur mit der Entfernung
leiser; Hall gab es nur unter Tage (ein fester Wert), und hinter Mauern klang alles wie im Freien.

- **Kern** (`src/sonora`): Raumschätzung aus Strahlen (Nachhall nach Sabine, Halleinstellungen), Verdeckung nach Stoff
  und Dicke, Beugung um Kanten (Maekawa), Laufzeit des Schalls.
- **Im Spiel** (`autoload/klang.gd`): Ein Hörer an der Kamera tastet die Umgebung ab (48 Richtungen, 8 Strahlen je
  Bild, 60 m) und stellt den Hall am Master-Bus ein: Saal und Gewölbe hallen, Kammern mit Holz kaum, der Hof ein wenig,
  das freie Feld nicht, Höhlen und Gänge lange. Stoffe über die Untergrund-Erkennung der Schritte (Bäume und Büsche als
  Laub). Alle Geräusche des Klangpools, Dauergeräusche (Feuer) und der Markt werden verfolgt: hinter einer Mauer leiser
  und dumpfer (Busse `Verdeckt_Leicht` um 3 kHz, `Verdeckt_Stark` um 700 Hz), über die Mauerkrone oder um die Ecke
  gebeugt noch zu hören; ein geschlossener Raum dämpft stärker. Geräusche ab 25 m kommen mit der Laufzeit des Schalls
  (Temperatur aus EDEN): ein Schuss in 300 m 0,9 s später. Ohne Bibliothek oder mit `SONORA_AUS=1` wie bisher.
- **Test**: `tests/test_sonora.gd` (10: Hall in Feld, Saal und Kammer, Mauer, geschlossene Kammer, Laufzeit); in der
  Engine `tests/sonora` (18).

Nächste Stufen: Klang je Frequenzband (tiefe Töne tragen weiter), Erstreflexionen von nahen Wänden, Hall auch für
Geräusche in anderen Räumen als dem des Hörers, Klanglandschaften je Ort (Stadt, Hafen, Wald, Moor) aus CIVITAS und EDEN.

## SCOPE Stufe 1: Messpunkte aller Module, Messanzeige, Vergleich (2.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 18). Das Messwerkzeug (`werkzeuge/messen/messung.gd`)
maß bisher die ganze Region (Laden, Bildzeiten, Draw Calls, Speicher, GPU-Aufschlüsselung); was die einzelnen Module
kosten, sah man nicht, und zwei Messungen musste man von Hand vergleichen.

- **Kern** (`src/scope`): Messpunkte (`SCOPE_ZONE`, etwa 60 ns), thread-sicher, je Bild, Statistik über 300 Bilder;
  alle Module messen ihre Hauptpfade (Liste im Engine-README).
- **Im Spiel** (Autoload `Scope`, `autoload/scope.gd`): schließt jedes Bild ab, misst die Bildzeit („bild“); eigene
  Messpunkte aus GDScript (`anima.gd`, `klang.gd`, `zellwelt.gd`). **F8** blendet die Messanzeige ein: Bildrate,
  Bildzeit (Mittel, p95, Spitze) und die teuersten Messpunkte.
- **Messwerkzeug**: schreibt die Messpunkte über die Messfahrt mit (Abschnitt „module“ in JSON und Text).
- **Vergleich** (`werkzeuge/messen/vergleich.gd -- alt.json neu.json [--ausgabe datei.txt]`): Laden, Bildzeiten,
  Hänger, Render-CPU, Grafikkarte, Draw Calls, Dreiecke, Speicher und jeder Messpunkt; Urteil ab 5 % und einem
  spürbaren Betrag.
- **Erste Messung** (Container, kurze Fahrt durch Drachenstein, ohne Grafik): Laufkarte vermessen 1,3 ms je Bild (nur,
  bis die Gegend vermessen ist; beim zweiten Besuch aus dem Zwischenspeicher: 0), SONORA 0,59 ms (p95 1,7 ms), Stoff
  0,31 ms im Hauptstrang (0,32 ms Rechenzeit über alle Stränge), Leute (`anima.gd`) 0,15 ms, PULSE 0,11 ms, Klang 0,04 ms,
  EDEN 0,02 ms, ANIMA 0,01 ms. Daraufhin SONORA verbessert (Umwege der Länge nach, beim ersten freien Schluss; 4 statt 6
  Quellen je Bild): Mittel −10 %, p95 −17 % (mit dem Vergleichswerkzeug gemessen).
- **Hinweis**: Im Container schwanken die Bildzeiten zwischen zwei Läufen um 10 bis 15 % (geteilte Rechenkerne); die
  Messpunkte der Module sind stabiler. Vergleiche der ganzen Bildzeit auf dem Referenzrechner.
- **Test**: `tests/test_scope.gd` (10), `tests/test_messung.gd` prüft die Messpunkte im Ergebnis; in der Engine
  `tests/scope` (7).

Nächste Stufen: Grafikkarte je Durchgang (Schatten, Gelände, Bauten), Speicher je Modul, Messfahrten als Teil des
Testlaufs mit Grenzwerten (Warnung, wenn ein Modul teurer wird), Verlauf über die Entwicklungsstände.


## LUMEN Stufe 1: Lichtregie für Lampen und Feuer (2.12.2026)

Engine-Modul nach `custodum-engine/docs/architektur.md` (Abschnitt 19, „nur bei konkretem Bedarf“). Bestand: 441
Lichter in Drachenstein, davon nur 16 mit Schatten (Unterwelt), 175 mit Ausblenden; geflackert hat nur die Unterwelt
(in GDScript). Nachtbilder (Palas-Vorhof, Oberburg, Markt um 23 Uhr) zeigen kein Licht, das durch Mauern dringt; eigene
Beleuchtungstechnik dafür ist also nicht nötig. Der Bedarf liegt bei der Führung der vielen kleinen Lichter.

- **Kern** (`src/lumen`): Flackern je Flammenart aus geglättetem Rauschen (Kerze, Fackel, Kamin, Laterne; dunkler wird
  röter), Auswahl der Schattenwerfer nach Wichtigkeit mit Spielraum.
- **Im Spiel** (Autoload `Lumen`, `autoload/lumen.gd`): meldet jedes OmniLight3D und SpotLight3D beim Eintritt in den
  Baum. Art über die Meta `lumen_art`, sonst aus der Farbe (warm → Kerze, sehr rot → Kamin/Kohlebecken, kalt → still),
  Unterwelt-Fackeln (Meta `flackern`) → Fackel, die Fackel in der Hand (`figur.gd`) → Fackel. Flackern nur bis 40 m
  um die Kamera; Ausblenden ab 40 m für Lichter ohne eigene Einstellung (die Fachwerkhäuser behalten 28 m).
- **Schatten-Budget** je Grafikstufe (`grafik.gd`, `licht_schatten`): Niedrig 0, Mittel 2, Hoch 4, Episch 8 Lichter
  mit Schatten, die wichtigsten innerhalb 30 m; was das Bauskript mit Schatten anlegt, geht vor. Damit werfen jetzt
  auch die Lampen in Burg und Häusern nahe der Kamera Schatten (Licht dringt nicht mehr durch Möbel und Zwischenwände),
  und ferne Unterwelt-Fackeln kosten keine Schatten mehr.
- Die Unterwelt flackert nicht mehr selbst, wenn LUMEN läuft. Ohne Bibliothek (oder `LUMEN_AUS=1`) bleibt alles wie
  gebaut.
- **Kosten**: 400 Lampen mit Schattenwahl 0,15 ms je Bild (Test im Container); Messpunkt `lumen` in der Messanzeige.
- **Test**: `tests/test_lumen.gd` (21); in der Engine `tests/lumen` (13).

Nächste Stufen nur bei Bedarf: Lichter nach Tageszeit an- und ausmachen (Kerzen nachts, Kamin im Winter, aus EDEN und
ANIMA), Fensterleuchten der Häuser von außen, Materialwerte (Rauheit nach Nässe aus EDEN).

## GROW geprüft: kein eigenes Modul, Gras über Bilder verteilt (2.12.2026)

Nach `custodum-engine/docs/architektur.md` (Abschnitt 20) ist GROW ausdrücklich freigestellt: nur, wenn Verteilung und
Darstellung des Bewuchses nicht sinnvoll in vorhandenen Systemen gehen. Messung in Drachenstein (`bewuchs.gd`):

- Bäume, Büsche, Felsen: 201 ms für 3500 Exemplare, aber nur nach einer Änderung (danach aus dem Baucache). Kein Bedarf.
- Gras: eine Zelle (12 × 12 m, rund 100 Büschel aus 576 Versuchen) kostet im Mittel 2,4 ms, bis 8,3 ms; bei jedem
  Zellwechsel (alle 12 m) entstanden sieben Zellen in einem Bild: 17 ms im Mittel, bis etwa 60 ms. Ein Ruckler.
- Aufteilung je Versuch: Strahl gegen Bauten 3,2 µs, Steilheit 2,9 µs, Freiflächen/Stadt/Flur 2,5 µs, Höhe 0,7 µs.
  In C++ blieben die Strahlen; eine Reihe von sieben Zellen bliebe bei mehreren Millisekunden in einem Bild.

Die Abhilfe gehört deshalb in `bewuchs.gd` selbst: fehlende Graszellen kommen in eine Warteschlange (die nächsten
zuerst) und entstehen mit höchstens 1 ms Rechenzeit je Bild (`GRAS_BUDGET_MS`); beim Ankommen in einer Region entstehen
die Zelle unter dem Spieler und ihre Nachbarn sofort. Ergebnis: Spitze 1,05 ms je Bild, ein Zellwechsel verteilt sich
auf etwa fünf Bilder; die neuen Zellen liegen am Rand, wo das Gras ohnehin ausgeblendet ist. Das Gras ist dasselbe wie
vorher (gleicher Zufall, gleiche Reihenfolge). Test: `tests/test_baucache.gd` (Abschnitt 5).

GROW bleibt damit offen für später, falls ein konkreter Bedarf entsteht (etwa natürliche Abstände der Bäume nach
Kronengröße, Waldmäntel aus Büschen am Waldrand, Arten nach Höhe und Feuchte).

## PERSONA Stufe 1: Figurenbaukasten, Grundkörper mit Reglern (3.12.2026)

Ziel (mit dem Entwickler abgestimmt): eigene, realistische Menschen und Charaktererstellung, Maßstab *The Witcher 3*
in der dritten Person; dieselben Regler bauen den Spieler und alle Leute der Welt. Engine-Modul PERSONA
(`custodum-engine/docs/architektur.md`, Abschnitt 20a). Vorher entstanden 18 feste Körper im Bauskript
(`werkzeuge/mensch_bauen.py`); für einen Charaktereditor muss der Mensch im Spiel verformbar sein.

- **Daten** (`werkzeuge/persona_daten.py` → `modelle/figuren/persona`): Grundkörper, 1062 Ziele und 235 Einzelregler
  aus MakeHuman (CC0), gepackt 24 MB.
- **Kern** (`src/persona`): mischt die Ziele nach Makro-Reglern (Geschlecht, Alter in Jahren, Muskeln, Gewicht, Größe,
  Proportionen, Herkunft anteilig, Brust) und Einzelreglern, bestimmt Gelenke, Maßstab und das Skelett wie das
  Bauskript (die Animationen laufen auf jedem Körper). Abgleich mit dem Bauskript: 0,003 mm. Neu: die **natürliche
  Größe** (vorher wurde jeder Körper auf dieselbe Beckenhöhe gebracht; ein Kind wäre so groß wie ein Erwachsener
  gewesen): Mann 1,75 m, Frau 1,60 m, Kind (8 Jahre) 1,10 m; die Figur wird als Ganzes skaliert.
- **Im Spiel** (`szenen/figuren/persona_bau.gd`, `PersonaBau.baue(makro, ziele)`): Modell mit Armature/Skeleton3D wie
  die bisherigen Menschen; Daten einmal laden 0,26 s, ein Mensch in 4 ms.
- **Test**: `tests/test_persona.gd` (9), in der Engine `tests/persona` (14).

Noch nicht im Spiel: Die Leute verwenden weiter die festen Körper, bis Anhänge (Haar, Bart, Kleidung) jeder Form
folgen (Stufe 2). Strähnenhaar (CLOTH, Stufe 3) ist gebaut und getestet (`tests/test_haar.gd`), aber noch nicht
freigegeben; im Spiel nur mit `HAAR_AN=1`.

## PERSONA Stufe 2: Anhänge und Kleidung folgen jeder Form; die Leute kommen aus dem Baukasten (3.12.2026)

- **Anhänge** (Augen, 12 Brauen, 4 Wimpern, 10 Frisuren aus den MakeHuman-Systemassets, CC0): je Ecke an drei
  Körperecken mit Gewichten und einem nach Körpermaßen skalierten Versatz, wie MakeHuman-Proxies; Abgleich mit dem
  Bauskript 0,009 mm. Dazu 22 Häute nach Alter, Geschlecht und Herkunft und 9 Augenfarben.
- **Kleidung** (`werkzeuge/persona_kleidung.py`): acht Sätze (Kittel, Kleid, Schmied, Koch, Magd, Wache, Wache als
  Frau, Mönch) und zwei Bärte, gebaut mit dem bisherigen Bauskript auf neutralen Körpern; jede Ecke und jeder
  Kettenknochen (Rock, Schürzen, Wappenrock, Umhang) ist am Körper befestigt und folgt jeder Form. Knochengewichte,
  Verschleißfarben und Materialnamen bleiben (die Tracht färbt wie bisher). Auf dem neutralen Körper wie gebaut
  (0,3 mm).
  Seit der Musterecke Menschen (11.12.2026) dazu die Gugel als zweite Lage (eigener Satz `gugel`, nur dieses
  Stück, ohne verdeckte Haut), die Saumhöhe im Alpha der Eckfarben (für den Saumdreck im Kleidungsshader, außer bei
  durchbrochenem Kettengeflecht) und die Hautzonen (`werkzeuge/persona_haut.py`, `haut_zonen.png`).
- **Leute im Spiel** (`figur.gd`): jede Person bekommt aus ihrem Namen feste Regler (Alter, Statur, Größe, etwa zehn
  Gesichtsregler, Frisur, Brauen, Wimpern, Augenfarbe, Bart) und die Kleidung nach dem Beruf. Vergleich mit den festen
  Körpern: `PERSONA_AUS=1`.
- **Kosten** (Container, ohne Grafik, kurze Messfahrt durch Drachenstein): Bildzeit im Rauschen (Bild p50 12,4 bis
  14,0 ms gegenüber 13,1 ms), Speicher etwa 270 MB mehr (jede Figur hat eigene Meshes, 5,2 statt 3,8 MB). Dafür: eine
  Bindung je Figur statt je Stück, Detailstufen für den Körper, verdichtete Eckdaten, Stoffdaten nur für die Stücke,
  die als Stoff gerechnet werden. Auf dem Referenzrechner nachmessen (Grafikspeicher).
- **Test**: `tests/test_persona.gd` (12), in der Engine `tests/persona` (20).

Noch offen: Haar und Bart aus gebackenen Karten (Stufe 3), Haut (Stufe 4), Kleidung mit Schnitt und Stoffdicke
(Stufe 5), Charaktereditor (Stufe 6).

## PERSONA Stufe 3: Haar und Bart aus gebackenen Strähnenkarten, Haar im Wind (3.12.2026)

- **Strähnenatlas** (`werkzeuge/haar_atlas.py`, selbst erzeugt, CC0): 8 × 2 Karten mit einzelnen gezeichneten Haaren
  (dichte Büschel, Strähnen mit Lücken, lose Haare; zweite Reihe kurz und fein für Bart und kurzes Haar). Wurzeln
  versetzt und Karten zu den Seiten ausgedünnt: keine geraden Kanten, die als Rechtecke auffallen.
- **Karten** (`werkzeuge/haar_karten.py` → `haar.bin.gz`): je Frisur Leithaare auf der Kopfhaut, gewachsen in der
  gekämmten Richtung der MakeHuman-Haarform (Ableitung der Textur), nur über deckenden Teilen der Haarform (lose
  Flächen, die nur durch ihre Textur wie Haar aussehen, zählen nicht); beim Zopf enden sie am Nacken (der Zopf selbst
  bleibt die Haarform). Drei Lagen Karten je Leithaar. Bart voll und kurz aus der Bartmaske der Haut, Schnurrbart
  dichter, kurz und zur Seite; dazu ein **Bartschatten** (dünne Schicht über der Haut, Deckung je Ecke aus der
  Bartmaske, Ton aus der Haarfarbe). Alles bindet wie die anderen Anhänge an die Form des Körpers.
- **Darstellung**: `haar_karten.gdshader` (Haarfarbe, innere Lagen dunkler, weiche Kanten, Glanz entlang der Fasern);
  die Haarform darunter als **Unterlage** (`haar_unterlage.gdshader`: matt in der Haarfarbe, ohne schwarzen Saum am
  weichen Rand); Brauen in der Haarfarbe. Ab etwa 45 Jahren ergraut das Haar allmählich.
- **Bewegung**: Jede Ecke einer Karte trägt ihr Leithaar und ihre Stelle darauf (Eckfarbe). Kommt eine Figur näher als
  10 m, leitet das Engine-Modul (`HaarStraenge.leithaare_aus_karten`) daraus die Leithaare ab und rechnet sie
  (Schwerkraft, Trägheit, Wind aus EDEN mit Böen je Figur, Zusammenstoß mit Kopf, Hals, Schultern und Rücken; die
  Körper sind so bemessen, dass in Ruhe kein Leithaar darin liegt). Je Bild bekommt das Material der Karten den
  Versatz jedes Leithaarpunkts (Textur `leit_versatz`, `haar_versatz.gdshaderinc`), der Shader verschiebt die Ecken;
  die Haarform darunter (`haarform/<Frisur>`, je Ecke das nächste Leithaar) folgt derselben Textur. Langes Haar weht (9 m/s:
  Spitzen im Mittel gut 5 cm), kurzes bewegt sich wenig, Bärte bleiben steif. Höchstens zwei Figuren je Bild werden
  eingerichtet; fern ruht die Rechnung.
- **Nachbesserung Haar (Maßstab Witcher 3)**: eigenes Haarlicht im Kartenshader (`light()`, Kajiya-Kay mit zwei
  verschobenen Glanzbändern, hell und in der Haarfarbe, je Haar gesprenkelt; Faser aus den Tangenten, die die Engine
  aus den UV rechnet); Karten mit gewölbtem Querschnitt (drei Ecken je Glied) und je Karte verschieden hoch;
  **Füllsträhnen** (nur Darstellung) mit eigenen, gleichmäßig verteilten Wurzeln folgen dem nächsten Leithaar und laufen
  zur Spitze zu ihm zusammen; lange Karten haben ihre Glieder zur Wurzel dichter. Die Haarform wird 5 mm von der
  Kamera weg gezeichnet (liegt so immer unter den Karten). Bart: schmale, zur Spitze auslaufende Karten; Bartschatten
  mit eigenem Shader (zur Kamera versetzt), weich zum Rand.
- **Test**: `tests/test_persona.gd` (21).

## CLOTH: Stoff relativ zum Körper gedämpft, Lagen in Wellen (11.12.2026)

- `Tuch`: Die Geschwindigkeit eines Punktes wird nur im Unterschied zur Bewegung seines Platzes gedämpft (vorher
  gegen die Welt: Stoff hing beim Gehen hinterher und schlug am Spielraum an). Spielraum weich (`RAUM_FREI` 0,5,
  Feder `RAUM_FEDER`, harte Grenze `RAUM_HART` 2,5). Kapseln zwischen den Teilschritten mitgeführt (`kapseln_vorher_`).
- Lagen: weich (`lage_nachgeben`, Vorgabe 0,03) mit tiefer harter Grenze (`LAGE_HART`); die Unterlage wird mit ihrem
  aktuellen Stand gelesen (`Lagenbild::aktuell`, `Stoff::unterlage_auffrischen`).
- `StoffTakt::takt` rechnet in Wellen: Stoffe, deren Unterlage noch nicht gerechnet ist, warten auf die nächste Welle;
  jede Welle läuft parallel im WorkerThreadPool. Ringe werden erkannt und aufgelöst.
- Haar (`HaarStraenge`): Dämpfung relativ zur Kopfbewegung.
- Spiel: Fellshader der Tiere (`tier_fell.gdshader`) mit Instanzwerten (Raum des Tiers, Höhe, Saat, Fesseln).
