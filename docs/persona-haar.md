# PERSONA – Haarsystem: Bestandsaufnahme und Umsetzungsplan (3.12.2026)

Auftrag: Haar optisch auf dem Stand moderner realistischer Spiele (Maßstab The Witcher 3) und physikalisch glaubwürdig,
mit EDEN als Quelle für Wind, PULSE für Bewegung und KINETIC für Kollisionsgrundlagen. Die Charaktergestaltung
(`figur.gd`, `persona_werte`) bleibt erhalten. Dieses Dokument ist Phase 1 (Analyse, Entscheidung, Architektur). Größere
Umbauten beginnen erst nach Freigabe.

## 1. Bestandsaufnahme

### 1.1 Wie Frisuren entstehen (offline, Python)

| Schritt | Ort | Verfahren |
|---|---|---|
| Form | MakeHuman-Haarproxies (CC0), 9 Frisuren: short01–04, bob01–02, braid01, long01, ponytail01 | Die geschlossene MH-Haarform dient als Hülle und gibt die Kämmrichtung vor (`flussfeld`) |
| Leithaare | `werkzeuge/haar_karten.py`, `wachse()` | ~380 (lang) bzw. ~420 (kurz) Wurzeln auf der Kopfhaut unter der Form; jedes Leithaar wächst knapp unter der Hülle in Kämmrichtung |
| Füllsträhnen | `fuellstraehnen()` | 760 (lang) bzw. 420 (kurz) weitere Wurzeln; jede folgt einem Leithaar, ohne eigene Physik |
| Karten | `karten_einer_frisur()` | Je Strähne ein Kartenstreifen (3 Lagen: dichte Büschel, Strähnen, lose Haare), leicht gewölbt, zufällig angehoben |
| Atlas | `werkzeuge/haar_atlas.py` | Selbst gezeichneter Strähnenatlas (CC0), 8 Kartenarten × 2 Längen, 4096 × 4096; Farbe und Daten (Richtung, Wurzel–Spitze, Zufall) |
| Bart, Brauen | wie oben, eigene Lagen, plus Bartschatten (Hautschicht) | Bart voll 3051 Leithaare / 6707 Karten |
| Ausgabe | `modelle/figuren/persona/haar.bin.gz` (27 MB) | Ecken, Normalen, UV, Dreiecke, Bindung an den Grundkörper, je Ecke Leithaar und Stelle |

Es ist also ein **Hair-Card-Verfahren mit Leitsträhnen** (Groom aus Leitkurven → Karten). Kein Strähnen-Rendering im
Spiel, keine Groom-Geometrie zur Laufzeit.

### 1.2 Anpassung an den Kopf und die Charaktergestaltung

- `PersonaBau.baue()` (GDScript) → Engine `PersonaKoerper` (`custodum-engine/src/persona/`): Die Karten sind an den
  neutralen Grundkörper gebunden (Bindung je Ecke an ein Dreieck) und folgen jeder Kopfform über dieselben Regler wie
  der Körper. Tangenten werden in der Engine aus den UV gerechnet.
- Gestaltung heute: Frisur (Name aus `PERSONA_FRISUREN_M/_W`), Haarfarbe (RGB, ab ~45 Jahren ergrauend), Bartart.
  Unter Hüten werden die Karten ausgeblendet (die Hülle bleibt).
- **Nicht** gestaltbar: Haaransatz, Dichte, Volumen, Welle/Locke, Scheitel, Länge. Alles ist je Frisur fest
  vorgebacken.

### 1.3 Darstellung (Shader)

| Schicht | Shader | Verfahren |
|---|---|---|
| Hülle (MH-Form) | `haar_unterlage.gdshader` | Glatte, abgedunkelte Unterlage, 5 mm von der Kamera weg, damit sie unter den Karten liegt |
| Karten | `haar_karten.gdshader` | **Alpha-Scissor bei 0,35** mit Alpha-to-Coverage; Licht nach Kajiya-Kay mit zwei verschobenen Glanzbändern; Farbvariation je Leithaar |
| Bartschatten | `haar_bartschatten.gdshader` | Halbtransparente Hautschicht |
| Brauen | `haar_brauen.gdshader` | Halbtransparente Textur |

Kantenglättung im Projekt: MSAA 2× (`project.godot`), kein TAA.

### 1.4 Bewegung (vorhanden und brauchbar)

- **Löser** `cloth::Haar` (`custodum-engine/src/cloth/haar.*`, reines C++17): Verlet mit Dämpfung, Schwerkraft und
  Luftwiderstand gegen den Wind; Formhaltung (Wurzel stark, Spitze schwach); Biegesteifigkeit; Längenerhalt nach
  *Follow the Leader* mit Geschwindigkeitsausgleich (Müller u. a. 2012); Kugel und Kapseln für Kopf, Hals, Schultern
  und Rücken; fester Takt von 120 Hz mit gemischter Kopfhaltung über die Teilschritte; Rücksetzen bei Sprüngen über
  0,5 m. Deterministisch.
- **Godot-Knoten** `HaarStraenge` (`src/stoff/haar_straenge.*`): leitet die Leithaare aus den Karten ab
  (`leithaare_aus_karten`, 8 Punkte je Leithaar), rechnet je Bild im `_process` des Knotens und schreibt den Versatz
  gegen die Ruhelage in eine Float-Textur. Der Karten- und der Hüllenshader verschieben jede Ecke damit
  (`haar_versatz.gdshaderinc`).
- **Abstufung** (`figur.gd`): Rechnung nur unter 10 m (Hysterese 2 m), höchstens zwei Einrichtungen je Bild; fern
  stehen die Karten still. Bärte werden nicht gerechnet.
- **Wind**: `figur.gd::_stoff_luft()` liest `Eden.wind(ort)` und legt eine **eigene Böe je Figur** darüber (Sinus).
- **Test**: `tests/test_persona.gd` prüft Wind 9 m/s (Spitzen im Mittel 3,7 cm mit dem Wind, Längenfehler 0,0 mm);
  `tests/test_haar.gd` prüft den Löser.
- Daneben gibt es einen älteren **Strähnen-Renderer** (`HaarStraenge.haare_erzeugen`, `haar_straenge.gdshader`,
  9000–12 000 Linienhaare je Kopf). Er ist nicht freigegeben und nur mit `HAAR_AN=1` aktiv.

### 1.5 Nachbarmodule

| Modul | Was es heute liefert | Bedeutung für Haar |
|---|---|---|
| EDEN | `zustand_bei(ort, minuten)`: Wind (m/s, Richtung), `boe` 0..1, Wetterlage | Einzige Quelle für Luftbewegung. Die Böe ist zeitlich, aber **nicht räumlich** aufgelöst |
| PULSE | Bewegungsrechnung des Körpers (Geschwindigkeit, Boden) | Die Kopfbewegung kommt über das Skelett nach der Animation. Das reicht für die Trägheit |
| KINETIC | nur Außenballistik (Geschoss) | **Keine** Körperkollision vorhanden. Kollisionskörper für Haar kommen derzeit aus dem Skelett |
| CLOTH/Stoff | `StoffTakt`: rechnet alle Stoffe eines Bildes gemeinsam auf dem WorkerThreadPool | Das Haar nutzt ihn **nicht** (eigener `_process` je Figur, Hauptthread) |
| SCOPE | Messzonen, z. B. `cloth.haar` | Grundlage für die Messung in Phase 5 |

## 2. Schwachstellen (belegt)

Optik:

1. **Harter Alpha-Schnitt.** Scissor 0,35 mit nur 2× MSAA ergibt zwei Deckungsstufen je Pixel. Feine Haare an den
   Kartenrändern und in den Mipmaps fallen weg oder werden zu Klumpen. Das ist der Hauptgrund für den Eindruck
   „gepinselt“ bzw. „Masse“: Es fehlen die halbdurchsichtigen Ränder, die echtes Haar ausmachen.
2. **Haaransatz.** Die Karten beginnen gleich dicht an der Haargrenze, und darunter liegt die glatte Hülle. Es gibt
   weder einen Dichteverlauf noch feine Flaumhaare. Die Kopfhaut ist keine eigene Schicht, sondern die dunkle Hülle.
3. **Silhouette.** Alle Karten liegen in festen Abständen über der Hülle (3 Lagen). Es gibt kaum abstehende Haare, und
   die Umrisslinie folgt der MH-Form.
4. **Strähnenstruktur.** Der Atlas kennt nur 8 Kartenarten. Jede Strähne folgt genau einem Leithaar. Es fehlen
   Clumping, also Büschel unterschiedlicher Breite, die sich teilen und wieder zusammenlaufen, und Variation der
   Richtung im Kleinen.
5. **Licht.** Kajiya-Kay mit zwei Bändern ist ein Näherungsmodell. Es fehlen das Durchscheinen bei Gegenlicht (TT),
   die Selbstverschattung im Haarvolumen (die inneren Lagen sind nur über die Atlas-Tiefe dunkler) und Farbe aus
   Melanin. Die RGB-Farbe wirkt bei Schwarz grau gesprenkelt.
6. **Frisurentypen.** Es gibt kein welliges oder lockiges Haar und keine echten Zöpfe oder Dutts. braid01 und
   ponytail01 sind MH-Formen mit Karten darüber.

Physik und Technik:

7. **Fehler: Leithaar-Zuordnung über 8-Bit-Eckfarbe.** Die Karten tragen ihr Leithaar als `COLOR.g = h/1000`. Godot
   speichert Eckfarben aber mit 8 Bit (geprüft: 0,4567 → 0,4549). Damit sind nur 256 Stufen möglich, und jede Stufe
   umfasst rund 4 Leithaare. Bei ~380 Leithaaren der langen Frisur rechnet die Physik so effektiv nur etwa 96 gemittelte
   Leithaare, und Karten folgen dem Mittel ihrer Nachbarn statt ihrem eigenen Leithaar. Über 1000 Leithaare (Bart)
   wäre die Zuordnung ganz falsch. Auch die Stelle auf der Strähne (`COLOR.r`) ist nur 8-bittig.
8. **Füllsträhnen hängen an genau einem Leithaar.** Sie bewegen sich deshalb blockweise statt fließend, weil zwischen
   den Leithaaren nicht gemischt wird.
9. **Bärte, Zöpfe und Pferdeschwanz** haben kein eigenes Bewegungsprofil, nur „lang/kurz“. Ein Pferdeschwanz sollte
   als Pendel um das Haarband schwingen.
10. **Kollisionskörper** haben feste Dicken (Hals 5,5 cm, Schultern 6,5 cm) und berücksichtigen nicht die Körperform
    aus PERSONA. Dünne oder kräftige Figuren werden so falsch behandelt.
11. **Doppelte Windrechnung.** Die Böe je Figur in `figur.gd` ist eine kleine eigene Windsimulation außerhalb von EDEN.
    Benachbarte Figuren, Fahnen und Bäume erleben deshalb nicht dieselbe Böenfront.
12. **Threading.** Jede Figur rechnet ihr Haar im eigenen `_process` auf dem Hauptthread. `StoffTakt` würde das parallel
    erledigen.
13. **Abstufung mit Sprung.** Bei 10 m schaltet die Physik hart ein und aus (Rücksetzen auf die Ruhelage). Fern gibt es
    gar keine Bewegung.

## 3. Untersuchte Verfahren und Entscheidung

| Verfahren | Für | Gegen | Urteil |
|---|---|---|---|
| Strähnen-Rendering (Linien je Haar, z. B. 50–100 k je Kopf) | Echte Einzelhaare, beste Nahwirkung | In Godot ohne eigene Rasterung von Linien unter einem Pixel Breite: starkes Flimmern ohne TAA/Supersampling, viel Überzeichnung, teuer für NPC-Mengen. Der vorhandene Versuch (`HAAR_AN`) ist deshalb nicht freigegeben | Nicht als Hauptverfahren. Später möglich als Zusatz für den Spieler aus nächster Nähe (Abstehhaare) |
| Hair Cards (heute) | Günstig, skaliert auf viele NPCs, Industriestandard (auch Witcher 3 bei NPCs) | Qualität steht und fällt mit Alpha-Behandlung, Atlas, Groom und Licht | **Hauptverfahren**, aber stark verbessert (Phase 2) |
| Hybrid Karten + Hülle + Flaum | Volumen aus Karten, Haaransatz aus feinen Flaumkarten, Hülle nur als Kopfhaut-Ton | Mehr Schichten zu pflegen | **Ja**: Die Hülle wird zur Kopfhaut-Tönung, nicht mehr zur sichtbaren Kappe |
| Volumetrisch (Dichtegitter, Raymarching) | Weiche Silhouette | Teuer, passt nicht zu Godots Forward-Renderer | Nein |
| Leitsträhnen + vereinfachte Simulation (heute) | Bewährt (TressFX, Frostbite, eigene Tests grün) | Zuordnung fehlerhaft (Punkt 7) | **Beibehalten**, Fehler beheben, erweitern |
| Masse-Feder | Einfach | Dehnung, Steifigkeit nur mit kleinen Schritten | Nein: FTL/PBD ist stabiler |
| GPU-Simulation (Compute) | Viele Stränge | ~400 Leithaare je Kopf sind auf der CPU billig; GPU-Rückweg und Abstimmung mit dem Skelett kosten mehr als sie sparen | Nein, solange die Messung (Phase 5) nichts anderes zeigt |

Die Entscheidung für die Alpha-Behandlung wird nicht am Schreibtisch getroffen. Zu Beginn von Phase 2 messen und
vergleichen wir drei Varianten am selben Kopf, mit Bild und GPU-Zeit:

- **A**: heutiger Scissor mit MSAA 2×;
- **B**: zwei Durchgänge (Kern mit Scissor und Tiefenschreiben, danach ein überblendeter Saum ohne Tiefenschreiben,
  geprüft gegen den Kern; so arbeiten Witcher 3 und viele andere);
- **C**: gestreutes Alpha (Dither) mit TAA bzw. FSR2.

## 4. Architektur

```
                 EDEN (Umwelt)                     PULSE / Skelett (Bewegung)
                    │ Luftzustand am Ort                │ Kopf-/Körperhaltung, Teleport
                    ▼                                   ▼
  PERSONA ── Haarbeschreibung ──► CLOTH: cloth::Haar (Löser, C++17) ◄── Kollisionskörper
  (Frisurprofil, Groom,             │  Leithaare, 120/60/30 Hz        (aus PERSONA-Körper;
   Karten, Gestaltung)              │  Takt über StoffTakt (Kerne)     später KINETIC)
        │                           ▼
        └──► Karten (Mesh) ◄── Versatztextur ── Shader (Darstellung)
```

- **PERSONA** besitzt die Beschreibung: das *Frisurprofil* (siehe unten), die Leithaare, die Karten und die
  Gestaltungswerte. Neu in C++ (`src/persona/haar_*`) kommt der Teil der Kartenerzeugung, der von Gestaltungswerten
  abhängt (Haaransatz, Dichte, Welle). Die teure Vorarbeit (MH-Form → Flussfeld → Leithaare) bleibt offline in
  Python.
- **CLOTH** bleibt der einzige Löser. `cloth::Haar` wird nicht dupliziert, sondern erweitert. Ausgeführt wird er über
  `StoffTakt`, also parallel für alle Figuren.
- **EDEN-Schnittstelle** (C++, engineunabhängig): `eden::Luft luft_bei(Vek3 ort, double zeit)` mit `wind` (m/s),
  `boe` (0..1) und `turbulenz` (0..1). Die Böen kommen aus einem räumlich zusammenhängenden Feld, das mit dem Wind
  wandert, sodass benachbarte Figuren, Fahnen und Bäume dieselbe Böenfront spüren. Die Sinus-Böe in `figur.gd`
  entfällt. PERSONA fragt je Figur einmal je Takt ab, ohne GDScript-Aufruf je Bild.
- **PULSE/Skelett**: Das Haar liest die Kopfhaltung nach der Animation, wie heute. Trägheit entsteht von selbst aus der
  Weltbewegung. Von PULSE kommt zusätzlich nur ein *Teleport*-Signal (statt der 0,5-m-Schätzung) und die
  Rumpfgeschwindigkeit für die Abstufung.
- **Kollision**: Eine Schnittstelle `HaarKoerper` mit Kugeln und Kapseln je Knochen liefert die Körper. Gefüllt wird
  sie aus dem PERSONA-Körper (gemessene Dicken je Figur). KINETIC kann sie später ergänzen, etwa um Kapuze, Helm oder
  Mantelkragen, ohne dass sich der Löser ändert.

**Frisurprofil** (je Frisur, in `mensch.json`/`haar.bin` und durch die Gestaltung überschreibbar): Länge, Dichte,
Abstand über der Kopfhaut (Volumen), Welle (Amplitude, Frequenz), Locke (Radius, Windungen), Clumping, Anteil an
Abstehhaaren, Scheitel, Haaransatz (Verlauf, Geheimratsecken, Spitze), Bewegungswerte (Formhaltung Wurzel/Spitze,
Biegung, Dämpfung, Luftwiderstand) und Art (frei, Pferdeschwanz, Zopf, Dutt) mit eigenem Ankerpunkt.

## 5. Umsetzungsplan

Jede Phase endet mit grünen Tests und Vergleichsbildern. Bilder entstehen mit derselben Probe wie im Spiel
(`tests/_persona_koepfe.gd`, Haarform und Karten): vorn, seitlich, hinten, Haaransatz nah, Sonne und bedeckt.

### Phase 2 – Optik

| # | Arbeit | Prüfung |
|---|---|---|
| 2.1 | **Erledigt 3.12.**: **Leithaar-Zuordnung reparieren**: Leithaar, Stelle, Lage und Zufall nach `CUSTOM0` (Float) statt 8-Bit-Farbe; Engine (`koerper.cpp`) reicht `CUSTOM0` durch | Neuer Test: Jede Ecke liegt nach dem Bau höchstens 1 mm neben ihrem Leithaar; alle Leithaare werden angesprochen |
| 2.2 | **Erledigt 3.12.**: **Alpha-Vergleich A/B/C** (siehe 3.), dann das gewählte Verfahren einbauen | Bildvergleich, GPU-Zeit je Kopf (Ziel < 0,5 ms bei 1080p nah) |
| 2.3 | **Erledigt 3.12. (ohne Gestaltungswert)**: **Haaransatz**: Dichtemaske je Frisur auf der Kopfhaut, 1–1,5 cm Verlauf an der Haargrenze, feine kurze Flaumkarten, Kopfhaut-Tönung im Hautshader statt sichtbarer Hülle; Haaransatz als Gestaltungswert | Nahbilder Stirn und Schläfe; keine Kante zwischen Haut und Haar |
| 2.4 | **Erledigt 3.12.**: **Atlas neu**: mehr Kartenarten (feine Strähnen, Büschel verschiedener Breite, Abstehhaare, wellig, lockig), Tiefe und Verschattung je Haar, Farbe je Haar leicht verschieden | Atlasbild, Nahbild |
| 2.5 | **Erledigt 4.12. (Bart in 2.5b)**: **Groom**: Clumping, Richtungsrauschen, Abstehhaare an der Silhouette, Füllsträhnen zwischen 2–3 Leithaaren gemischt | Silhouette von vorn, seitlich und hinten |
| 2.6 | **Erledigt 4.12.**: **Licht**: Marschner-Näherung (R, TT, TRT) statt Kajiya-Kay, Gegenlicht-Durchscheinen, Selbstverschattung je Ecke (Tiefe im Volumen, vorgebacken), Farbe aus Eu-/Phäomelanin (Gestaltung bleibt RGB und wird umgerechnet) | Sonne, Gegenlicht, bedeckt, Nacht mit Fackel; schwarz, braun, blond, rot, grau |
| 2.7 | **Frisurtypen**: wellig, lockig, Zopf (drei verflochtene Stränge entlang einer Leitkurve), Pferdeschwanz und Dutt mit Haarband, Scheitel wählbar | Je Typ ein Bildsatz |

### Phase 3 – Physik

| # | Arbeit | Prüfung (headless, deterministisch) |
|---|---|---|
| 3.1 | Bewegungsprofil je Frisur statt lang/kurz; Pferdeschwanz und Zopf als Pendel um den Anker | Kopfdrehung 90° in 0,3 s: Spitze hängt nach (Winkel im Sollbereich) und kommt ohne Aufschaukeln zur Ruhe (< 1,5 s) |
| 3.2 | Kollisionskörper aus dem PERSONA-Körper je Figur | Eindringtiefe < 2 mm bei Laufen, Kopfneigen, Schulterzucken |
| 3.3 | Stabilität: Begrenzung des Versatzes je Schritt, Teleport-Signal aus PULSE, weiches Überblenden statt Rücksetzen | Sprint, Sprung, Wendung, Teleport: keine NaN, kein Zucken, Längenfehler < 1 mm |
| 3.4 | Bärte leicht mitschwingen lassen (steif, kurz) | Kopfnicken |

Testaufnahmen sind Bildfolgen als Video bzw. GIF aus der Probe: Kopfdrehung, Laufen, Springen.

### Phase 4 – EDEN

| # | Arbeit | Prüfung |
|---|---|---|
| 4.1 | `luft_bei()` in EDEN (C++ und GDScript-Referenz, wie bisher von `test_eden` verglichen) mit wanderndem Böenfeld | Zwei Figuren in Windrichtung hintereinander spüren dieselbe Böe zeitversetzt |
| 4.2 | Haar, Stoff, Fahnen und Bäume lesen dieselbe Quelle; Sinus-Böe in `figur.gd` entfernen | Kein Wind → Spitzen ruhen (< 2 mm Bewegung); leicht (3 m/s), stark (12 m/s mit Böen), Richtungswechsel |
| 4.3 | Windschatten durch Kopf und Körper, Flattern je Leithaar (Phase aus dem Leithaar) | Bildfolgen bei Windstille, leichtem Wind und Sturm |

### Phase 5 – Leistung und Abstufung

| Stufe | Für | Rechnung | Darstellung |
|---|---|---|---|
| Q0 | Spieler | alle Leithaare, 120 Hz, volle Kollision | alle Karten, Abstehhaare |
| Q1 | NPC < 10 m | alle Leithaare, 60 Hz | alle Karten |
| Q2 | NPC 10–25 m | jedes 2.–4. Leithaar (Karten folgen dem nächsten gerechneten), 30 Hz | Karten ohne äußere Lage |
| Q3 | > 25 m | keine Rechnung; Wiegen im Shader aus EDEN-Wind (wie bei Bäumen) | Hülle, mittlere Lage |

Übergänge werden über 0,5 s überblendet (Uniform `physik` 0→1, Versatz weich), ohne Rücksetzen. Die Rechnung läuft in
`StoffTakt` auf allen Kernen. Gemessen wird mit SCOPE: CPU je Figur und Stufe, GPU je Kopf, Speicher (heute 27 MB
Haardaten, je Figur eine kleine Versatztextur), Szene mit 1 Spieler, 20 nahen und 60 fernen NPCs. Vorläufiges Ziel:
Haar aller Figuren < 1,5 ms CPU je Bild auf 4 Kernen. Bauzeit heute: lange Frisur 15,8 ms, Bartsatz 34 ms.

## Ergebnisse

### 2.2 Kartenränder (3.12.2026)

Bild: `docs/bilder/haar-2026-12-03/alpha_vergleich.png`, Probe `tests/_persona_koepfe.gd` mit `VARIANTE=a|a4|b|c|ohne`.
Zeiten aus Lavapipe (Software-Rasterung auf der CPU): Sie taugen nur als Verhältnis. Die echte GPU-Zeit muss auf dem
Rechner des Entwicklers gemessen werden. Angegeben ist der Anteil der Karten an der Bildzeit (Bild minus Bild ohne
Karten, 3 Köpfe nah).

| Variante | Anteil Karten | Eindruck |
|---|---|---|
| A Schnitt bei 0,35, MSAA 2× (bisher) | 738 ms | harte Ränder, feine Haare fallen weg |
| A mit MSAA 4× | 698 ms | etwas feiner, sonst wie A |
| B Kern wie A und weicher Saum als zweiter Durchgang | 1000 ms (+35 %) | weichere Umrisse, feine Randhaare sichtbar |
| C gestreutes Alpha mit TAA | 888 ms | am weichsten, aber TAA macht das ganze Bild weicher (auch die Haut) und zieht bei Bewegung Schlieren |

Entscheidung: **B** ist Standard (`haar_karten_saum.gdshader` als `next_pass`; bei Physik bekommt jede Figur ihren
eigenen Saum, der denselben Leithaaren folgt). C bleibt als Shader liegen, falls das Spiel insgesamt auf TAA/FSR
umgestellt wird; das ist eine Entscheidung für das ganze Bild, nicht nur für das Haar. Erkenntnis aus dem Vergleich:
Die Ränder sind nicht die Hauptursache für den „gepinselten“ Eindruck. Die liegt in den flachen Stellen der Haarform
zwischen den Strähnen, der gleichförmigen Strichtextur des Atlas und den groben Bartkarten (2.3–2.6).

### 2.3 Haaransatz (3.12.2026)

Bild: `docs/bilder/haar-2026-12-03/haaransatz.png`, Probe mit Kamera `ansatz` und `ansatz2` (Haaransatz nah).

- **Haargrenze** (`haargrenze` in `werkzeuge/haar_karten.py`): Für jeden Kopfhautpunkt wird der Abstand zur Haargrenze
  berechnet. Bedeckt ist die Kopfhaut nur dort, wo die Textur der MakeHuman-Form wirklich deckt; vorher wuchsen auf
  durchsichtigen Teilen der Form einzelne Strähnen als Insel auf der Stirn. Ein festes Rauschen je Frisur verschiebt
  die Grenze um bis zu ±4 mm, damit sie keine gezeichnete Linie wird. Die Wurzeldichte steigt über 1,2 cm weich an.
- **Karten am Ansatz** sind bis zu 45 % schmaler und beginnen an der Wurzel ohne Vorlauf über die Stirn. Dort zeigen
  sie die gestaffelten Wurzeln des Atlas, also einen weichen Beginn. Strähnen, die an der Stirn- oder Gesichtssperre
  enden, werden zufällig 0,3–2,5 cm früher beendet; vorher schnitt die Reihe ihrer Spitzen eine gerade Kante.
- **Flaum**: bis zu 450 kurze, feine Haare je Frisur (lose Einzelhaare des Atlas, 1,6–2,8 mm breit) im Band, in dem
  die Dichte ausläuft. Jedes folgt in der Bewegung dem Leithaar mit der nächsten Wurzel.
- **Kopfhaut** (`kopfhaut/<frisur>`, neues Anhangstück; Material wie der Bartschatten, dunkler): Die Haut unter dem
  Haar ist in der Haarfarbe getönt und läuft über 2,5 cm zur Grenze aus. An Ohren und Wangen neben herabfallendem Haar
  bleibt sie frei.
- **Haarform**: Sie ist nur noch Unterlage. Je Ecke gibt es jetzt eine Deckung (Daten z); die Form läuft aus, wo keine
  Karte in der Nähe liegt und in den ersten rund 3 cm hinter der Haargrenze. Bei kurzem Haar gilt das auch für den
  Pony, der bis 4 cm absteht; bei langem Haar nur über der Stirn, an den Seiten bleibt sie. Dicht über der Haut sinkt
  sie zur Grenze hin auf die Haut. Vorher stand sie als flacher, gezackter Block über der Stirn.
- **Test** (`test_persona`): Jede Frisur mit Karten hat eine Kopfhaut-Schicht, und die Haarform läuft am Ansatz aus.
- **Offen**:
  - Der Haaransatz als Gestaltungswert (Geheimratsecken, Spitze, Höhe) braucht die Kartenerzeugung zur Laufzeit in
    C++ (Plan, Abschnitt 4); das ist noch nicht gebaut.
  - Am Oberkopf scheinen weiter flache Stellen der Haarform zwischen den Strähnen durch (2.5).
  - Über der Stirn liegt unter dem Pony etwas flache Tönung.

### 2.4 Strähnenatlas (3.12.2026)

Bild: `docs/bilder/haar-2026-12-03/atlas.png` (oben Atlas vorher und nachher, darunter Nahbilder vorher und nachher).

- **Aufteilung**: drei Reihen statt zwei: lang (2048 Pixel hoch), kurz (1024 Pixel, jetzt ganz genutzt; vorher waren
  38 % der kurzen Reihe leer) und kraus (1024 Pixel, für Bart und Locken). Je Reihe 8 Kartenarten in derselben
  Bedeutung für die Lagen (innen 0–2, Mitte 3–5, außen 6–7). Neue Arten: breite und schmale Büschel, gemischte
  Büschel, feine Strähnen, aufgespaltene Spitzen, wellige Strähnen, Abstehhaare (verlassen die Strähne in einem
  Bogen) und Locken (Spirale, vorn hell, hinten dunkel). Die Bartkarten nutzen die krause Reihe.
- **Tiefe und Verschattung**: Hintere Haare sind dunkler, Haare am Büschelrand ebenfalls, deshalb bleiben die
  Zwischenräume dunkel. Die Helligkeit schwankt längs des Haars, und jedes Büschel hat einen eigenen Ton. Der Shader
  verschiebt den Farbton je Haar leicht (Zufallswert des Atlas).
- **Import**: Der Atlas hatte keine Mipmaps und war unkomprimiert (Godot stellt 3D-Texturen nur im Editor um).
  Folgen waren Flimmern in der Ferne und 2 × 64 MB Grafikspeicher. Jetzt hat er Mipmaps und VRAM-Kompression (BPTC,
  2 × 22 MB). Gemessen gegen die Vorlage: Farbatlas 30 dB (Alpha 38 dB). Ein alter Fehler ist behoben: Beim
  Datenatlas überschrieb Godots Alpha-Randkorrektur die Wuchsrichtung, denn der Alphakanal enthält dort einen
  Zufallswert und keine Deckung (14–16 dB, jetzt 35–46 dB).
- **Prüfwerkzeug**: lavapipe (Software-Renderer der Probe) dekodiert BC7 bei jedem Zugriff auf der CPU und hängt
  dann. Die Probe lädt den Atlas deshalb roh mit Mipmaps; echte Grafikkarten lesen BC7 direkt.
- **Test** (`test_persona`): Atlas 4096 × 4096 mit allen 24 Karten belegt, Mipmaps im Import, Bartkarten aus der
  krausen Reihe.
- **Ergebnis**: Das Haar zerfällt sichtbar in Strähnen mit Glanz auf den Fasern statt gestrichener Flächen.
- **Offen**: Die großen Fehler kommen aus der Lage der Karten, nicht aus dem Atlas, und gehören zu 2.5:
  - kahle, flache Stelle am Wirbel;
  - dunkle Blöcke an den Schläfen;
  - Treppenkanten, wo Karten quer übereinander liegen;
  - der Bart aus kurzen, steifen Karten.

### 2.5 Groom (4.12.2026)

Bilder: `docs/bilder/haar-2026-12-03/groom.png` (vorher und nachher: vorn, schräg, oben, hinten, Haaransatz nah)
und `groom_seite_hinten.png` (Seite des Mannes, langes Haar von hinten).

- **Lücken** (`luecken_fuellen`): Leit- und Füllsträhnen wachsen von der Kopfhaut in Kämmrichtung. Wo die Haare
  auseinanderlaufen (Wirbel, Scheitel), kreuzte keine die Mitte, dort sah man die glatte Haarform. Jetzt wird die
  sichtbare Haarform abgetastet, und jede Stelle ohne Strähne näher als 6 mm bekommt eine Strähne. Sie beginnt auf
  der Haarform und folgt dem nächsten Leithaar. Je Frisur kommen 30–420 Strähnen dazu, beim Afro höchstens 900.
- **Füllsträhnen gemischt**: Der Verlauf ist aus den bis zu drei Leithaaren mit den nächsten Wurzeln gemischt, nach
  dem Abstand gewichtet. Zur Spitze läuft jede zum nächsten Leithaar zusammen (Büschel). Vorher folgte jede einem
  einzigen Leithaar, und Nachbarn mit verschiedenem Leithaar liefen schräg übereinander (Treppen). Gemischt wird nur
  der Teil auf der Haarform, denn die Wurzel liegt bei langen Frisuren bis 4 cm darunter.
- **Kurze Reste**: Strähnen, die an der Stirn- oder Gesichtssperre auf unter 2,5 cm gekürzt wurden, bekommen keine
  Karte mehr. Sie standen als dunkle Büschel am Pony und auf dem Ohr.
- **Richtungsrauschen**: Die gekämmte Richtung je Haar weicht langsam um bis zu 7° ab, mit Wellen von 5–25 cm.
- **Abstehsträhnen**: 12 % der äußeren Karten stehen zur Spitze 2,5- bis 4-mal weiter ab, damit die Silhouette nicht
  wie geschnitten wirkt.
- **Kämmen** ist jetzt eine Klasse (`Kamm`), die Leithaare, Flaum und Lückensträhnen gemeinsam nutzen.
- **Test** (`test_persona`): Die deckende Haarform von short02 wird im Abstand von 5 mm abgetastet; über jeder Stelle
  muss eine Karte liegen, und zwar über der Haarform, nicht darunter. Mit den Daten vor 2.5 waren 32 von 14 004
  Stellen frei, jetzt 0.
- **Offen**:
  - **Bart**: kurze, steife Karten, über der Lippe blockig (eigener Schritt, siehe 2.5b).
  - **Pony**: einzelne breite Karten an der Stirnkante.
  - **Physik**: Die gemischten Füllsträhnen bewegen sich mit dem nächsten Leithaar. Die Mischung auch in der
    Bewegung (zweites Leithaar je Ecke) gehört zu Phase 3.

### 2.5b Bart (4.12.2026)

Bild: `docs/bilder/haar-2026-12-03/bart.png` (vorher und nachher, vorn und seitlich).

- **Wurzel schmal**: Die Bartkarten sind an der Wurzel halb so breit und werden in den ersten 30 % ihrer Länge
  voll breit. Vorher endeten sie oben stumpf wie Streichhölzer.
- **Wuchsrichtung**: Jedes Barthaar weicht um die Hautnormale ab (Streuung 0,35 rad) und krümmt sich je Schritt um
  bis zu 0,12 rad. Ein Bart ist nicht gekämmt. Der Schnurrbart wächst flacher (z 0,15).
- **Lagen**: Die inneren Bartlagen sind schmaler (2,2 bzw. 3,6 mm) und nutzen die krause Reihe des Atlas mit
  verjüngter Wurzel.
- **An die Haut gebunden**: Kopfhaut, Bartschatten und Bartkarten hängen nur noch an den Dreiecken der Haut, nicht
  an den Hilfsflächen der Haarform.
- **Knochengewichte der Haut**: Alle Haarstücke hingen bisher starr am Kopfknochen. Die Haut am Hals und hinter dem
  Kiefer hängt aber anteilig am Halsknochen. Bei geneigtem Kopf stand die Kopfhaut deshalb hinter dem Kiefer als
  graue Fläche vom Hals ab. Der Bart unter dem Kinn steckte im Hals oder hing in der Luft. Jetzt bekommen die
  hautnahen Stücke (Kopfhaut, Bartschatten, Bartkarten) die Gewichte der Haut unter ihnen: die drei Ecken des
  Bindungsdreiecks, baryzentrisch gemischt, aus derselben Quelle wie der Körper (`default_weights.mhw`, auf die
  Quaternius-Knochen gelegt). Haar und Haarform bleiben starr am Kopf. Die Engine brauchte keine Änderung, denn das
  Dateiformat hat schon eine Knochentabelle je Stück.
- **Test** (`test_persona`): Der Kopfanteil der Gewichte jeder Kopfhaut-Ecke stimmt mit der Haut unter ihr überein
  (größte Abweichung 0,00; 177 Ecken hängen anteilig am Hals). Mit den alten Daten betrug die Abweichung 0,86, und
  keine Ecke hing am Hals.
- **Offen**: Der Schnurrbart wirkt noch etwas blockig. Die Oberkante des Barts an der Wange ist recht hart.

### 2.6 Licht (4.12.2026)

Bilder: `docs/bilder/haar-2026-12-03/licht.png` (je Zeile vorher und nachher: Sonne, Gegenlicht, bedeckt, Fackel bei
Nacht, dann schwarz/blond/rot in der Sonne und blond/grau/rot im Gegenlicht) und `licht_nah.png` (Mann nah: Sonne
oben, Gegenlicht unten).

- **Marschner-Näherung nach Karis** (2016) statt zweier Kajiya-Kay-Bänder (`haar_karten_kern.gdshaderinc`):
  - **R**, Spiegelung an der Oberfläche: weiß, zur Spitze verschoben.
  - **TT**, durch das Haar hindurch: Gegenlicht, in der Haarfarbe.
  - **TRT**, innen gespiegelt: getönt, breiter, zur Wurzel verschoben.
  - Längs der Faser liegt je eine Gauß-Keule mit der Schuppenneigung (0,06 rad, je Haar 75–125 %) und der Rauheit.
    Um die Faser herum gelten Karis' Verteilungen mit Fresnel (Brechzahl 1,55).
- **Farbe**: Die Absorption im Haar kommt aus der Haarfarbe der Gestaltung (RGB, je Haar leicht verschieden), als
  Durchlass `Farbe ^ Weg` für TT und TRT. Ein eigener Wert für Eu- und Phäomelanin ist nicht nötig, solange die
  Gestaltung RGB bleibt: Dunkles Haar lässt kaum Licht durch, blondes und graues leuchtet im Gegenlicht.
- **Selbstverschattung**: Je Ecke ist vorgebacken, wie viel Haar nach außen vor ihr liegt (`tiefe_im_volumen`:
  Haarecken in 8 Schritten zu 4 mm vom Kopf weg gezählt). Der Wert steht in `CUSTOM0.w − 1`; w ≥ 1 bleibt die
  Gültigkeitsmarke. Licht, das tief ins Haar muss, wird geschluckt und in der Haarfarbe getönt; von hinten ist der
  Weg doppelt so lang. Anteile: 20–27 % der Ecken außen, 28–47 % tief (Afro 65 %).
  - Ein erster Versuch mit einer Hülle über Kugelrichtungen versagte bei langem Haar: 96 % der Ecken galten als
    tief, denn der Abstand vom Kopf springt dort zwischen Nachbarrichtungen.
- **Streulicht**: weich umlaufend, zu einem Drittel nach Kajiya gemischt (quer zur Faser heller).
- **Test** (`test_persona`): Bei long01 liegen mehr als 10 % der Ecken außen und mehr als 5 % tief, alle haben gültige
  Marken, der Bart hat keine Tiefe. Mit der verworfenen Hülle schlug der Test fehl.
- **Offen**: Die Selbstverschattung kennt nur die Richtung vom Kopf weg, nicht die des Lichts; eine Tiefenkarte je
  Licht (Deep Opacity Map) gehört zu Phase 5. Der Bart nutzt dasselbe Licht ohne Tiefe.

## 6. Abnahme

Es gelten die zehn Kriterien des Auftrags. Eine Stufe gilt erst als erledigt, wenn ihr Test grün ist und die Bilder
oder Bildfolgen vorliegen. Behauptungen ohne Bild oder Messung zählen nicht.
