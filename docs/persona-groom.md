# PERSONA – Groom-Haar: Entwicklung der Referenzfrisur (ab 4.12.2026)

Freigegeben am 4.12.2026 nach der Analyse in `docs/persona-haar-analyse.md`:

- **Hauptverfahren**: Karten aus einem eigenständigen Groom.
- **Referenzfrisur**: kurz und natürlich; Oberkopf 4–5 cm, Seiten 2–3 cm, Nacken 1–2 cm, Wirbel am Hinterkopf.
- **Reihenfolge**: erst Kopfhaar (K1–K7), dann der Bart (B1–B3). Der Bart beginnt erst, wenn das Kopfhaar die
  Abnahmekriterien erfüllt.

Vorgaben des Entwicklers:

- Die MakeHuman-Haarhaube bestimmt die neue Frisur nicht mehr geometrisch. Haaransatz, Wuchsrichtung, Dichte,
  Volumen und Kämmrichtung entstehen aus dem Groom.
- Die alte Frisur bleibt für A/B-Vergleiche erhalten.
- Die Kopfhaut gehört in die Hautdarstellung: keine Überlagerungsschichten, keine geometrischen Versätze.
- Groom-Entwicklung (Python) und Laufzeit (C++) sind sauber getrennt.
- Bei der ersten Referenz hat die Bildqualität Vorrang. Die Leistung wird danach gemessen.

## Architektur

```
modelle/figuren/persona/groom/<name>.json     Groom-Beschreibung (Vertrag; Werte, keine Geometrie)
        │
        ├── werkzeuge/groom/  (Entwicklung, offline, Python)
        │     kopf.py       Merkmale des Grundkörpers (Brauen, Ohren, Nacken, Scheitelpunkt), Kopfhaut
        │     felder.py     Felder auf der Kopfhaut: Dichte, Länge, Richtung, Wuchswinkel (K2)
        │     straehnen.py  Strähnen wachsen aus den Feldern (K3)
        │     karten.py     Büschelkarten aus den Strähnen, gebackene Texturen (K4)
        │     ausgabe.py    Anhänge im bestehenden Format (PRSA, Fassung 2) und Karten im UV-Raum der Haut
        │     felder_bild.py, felder_probe.gd, pruefe_felder.py   Sichtprüfung und Prüfung der Felder (K2)
        │     bauen.py      Aufruf: python3 werkzeuge/groom/bauen.py MH_DATA SYSTEM_ASSETS <name>
        │
        ├── modelle/figuren/persona/groom/        Ergebnisse
        │     groom.bin.gz   Anhänge (Karten), eigene Datei neben haar.bin.gz (alte Frisuren unverändert)
        │     groom.json     Stücke und Kennzahlen
        │     <name>_kopfhaut.png   Dichte und Wurzeln im UV-Raum der Haut (K5, für den Hautshader)
        │     <name>_*.png   gebackene Büscheltexturen (K4)
        │
        └── Laufzeit (C++/GDScript)
              PersonaKoerper.lade_anhaenge (custodum-engine, unverändert): bindet und verformt die Karten
              persona_bau.gd: lädt groom.bin.gz zusätzlich; Hautmaterial liest die Kopfhautkarte
              später: persona/groom (C++) erzeugt Karten zur Laufzeit aus derselben Beschreibung
```

Grundsätze der Trennung:

- **Der Vertrag ist die Beschreibung**: Python liest sie nur, die spätere C++-Fassung liest dieselbe Datei. Werte, die
  nur das Python-Werkzeug kennt, gehören nicht hinein.
- **Kein Python zur Laufzeit**: Das Spiel liest nur fertige Daten (Anhänge im bestehenden Format, Texturen).
- **Das Werkzeug ist eigenständig**: `werkzeuge/groom` nutzt aus dem alten Bauskript nur den Grundkörper und die
  Bindung (`mensch_bauen`, `persona_kleidung.Flaeche`). Haarhaube, Flussfeld und Haargrenze der alten Frisuren
  benutzt es nicht.

## K1 Referenz (4.12.2026)

### Maße der Referenzfrisur

Beschreibung: `modelle/figuren/persona/groom/kurz_natur.json`.

| Größe | Wert | Begründung |
|---|---|---|
| Länge Oberkopf, Stirn | 4–5 cm | Vorgabe |
| Länge Wirbel | 3,5–4,5 cm | am Wirbel etwas kürzer geschnitten, sonst steht er ab |
| Länge Seiten | 2–3 cm, über dem Ohr 1,5–2,2 cm | Vorgabe; über dem Ohr natürlich ausgedünnt |
| Länge Nacken | 1–2 cm | Vorgabe |
| Streuung der Länge | ±12 % je Haar | ungleich nachgewachsen, kein Schnitt mit dem Lineal |
| Haardichte | 200 je cm² (real), 75 je cm² dargestellt | Kopfhaar: 150–250 je cm². Dargestellt wird ein Teil; die Karten zeigen mehrere Haare je Strähne. |
| Follikeleinheiten | 1, 2, 3 und 4 Haare: 55 / 32 / 11 / 2 % | Haare wachsen in Gruppen von 1–4; am Haaransatz fast nur Einzelhaare |
| Durchmesser | 0,07 mm | mittelbraunes europäisches Haar 0,05–0,09 mm |
| Haaransatz Stirn | Mitte 6 cm über den Brauen, Geheimratsecken leicht (0,25) | erwachsener Mann; die Schläfenbucht greift 1,2 cm zurück |
| Verlauf am Ansatz | 5–12 mm, davon 85 % Einzelhaare | am echten Ansatz nimmt die Dichte über einige Millimeter zu, die ersten Haare sind fein und kurz |
| Koteletten | bis zur Mitte des Ohrs | kurzer Männerschnitt |
| Nacken | Haargrenze 1 cm unter dem Ohransatz | natürliche Nackenlinie, nicht ausrasiert |
| Wirbel | Hinterkopf oben, 1,2 cm rechts der Mitte, im Uhrzeigersinn | rund 70 % der Menschen haben einen Wirbel im Uhrzeigersinn |
| Kämmrichtung | Stirn nach vorn und leicht zur Seite, Seiten nach unten-hinten, Nacken nach unten | ungekämmt-natürlich: Die Haare folgen der Wuchsrichtung |
| Wuchswinkel zur Haut | Stirn 30°, Oberkopf 20°, Wirbel 15°, Seiten 12°, Nacken 10° | flacher Austritt an Seiten und Nacken, steiler an der Stirn; daraus entsteht das Volumen |
| Volumen | Oberkopf 1,5–3 cm, Seiten 0,8–1,5 cm, Nacken unter 1 cm | Abstand der äußeren Haare von der Haut (Abnahmekriterium) |
| Büschel | 3–7 mm breit, Zug zur Spitze 0,55 ± 0,35 | kurzes Haar bildet kleine Büschel, die zur Spitze zusammenlaufen; die Stärke wechselt |
| Abstehende Haare | 2 % | einzelne Haare über dem Umriss |
| Welle | Krause 0,04 auf 6 cm Wellenlänge | glattes europäisches Haar ist nie ganz gerade |

### Vorlagen

Gesucht wurden freie Fotos (CC0, Wikimedia Commons) eines kurzen, natürlichen Männerschnitts von vorn, seitlich und
hinten (Wirbel, Nackenlinie). Die sieben gefundenen CC0-Kandidaten passen nicht: Flechtfrisuren, Locken, eine Glatze
und ein Damen-Bob. Sie wurden nicht übernommen. Maßstab der Abnahme sind deshalb die Maße oben (aus Fachangaben zu
Haardichte, Follikeln, Wuchswinkel und Haaransatz) und die Abnahmekriterien in `docs/persona-haar-analyse.md`.
Kommt später eine passende freie Vorlage hinzu, gehört sie mit Quelle nach `docs/referenz/haar/QUELLEN.md`. Sie dient
dann nur dem Bildvergleich und wird nicht im Spiel verwendet.

### Grundkörper (werkzeuge/groom/kopf.py)

Merkmale des neutralen Grundkörpers, aus Haut und Brauen bestimmt. Die Haarhaube wird nicht benutzt.

| Merkmal | Wert (m) |
|---|---|
| Oberkante Brauen | y 1,686 |
| Scheitelpunkt | y 1,783 |
| Stirn vorn / Hinterkopf | z 0,161 / −0,046 |
| Ohr (rechts) | Mitte (−0,081; 1,660; 0,043), Höhe 1,625–1,695 |
| Kopfgelenk | (0; 1,633; 0,048) |

Kopfhaut zum Abtasten: 2636 Hautdreiecke oberhalb der Ohrläppchen ohne Gesicht. Bei 75 Haaren je cm² ergibt die
Abtastung 72 300 Wurzeln (1 s). Die genaue Grenze setzt das Dichtefeld (K2).

## K2 Felder auf der Kopfhaut (4.12.2026)

`werkzeuge/groom/felder.py` berechnet alle Felder als Funktionen beliebiger Hautorte, nicht als Werte je Ecke. Nur
die Beschreibung und die Merkmale des Kopfes gehen ein; Haube, Flussfeld und Haargrenze des alten Bauskripts werden
nicht benutzt.

**Haaransatz.** Stützpunkte aus den Merkmalen und den Werten der Beschreibung, für links gespiegelt:

- Stirnmitte 6 cm über den Brauen;
- Geheimratsecke (Rücksprung 0,25 × 4 cm);
- Schläfenbucht, dann die Schläfenspitze, die um `schlaefen_tiefe` nach vorn vorspringt;
- Kotelette: Vorderkante fast senkrecht unter der Schläfenspitze, bis zur Ohrmitte, etwa 2 cm breit;
- 5 mm Rand um die Ohrmuschel;
- hinter dem Ohr hinab zur Nackenlinie 1 cm unter dem Ohransatz.

Die Linie wird auf der Haut fein abgetastet (0,5 mm) und geglättet (Gauß 2,5 mm). Das Feld ist der Abstand zur
Linie mit Vorzeichen. Die Haarseite bestimmt ein geschlossenes Vieleck in Azimut und Höhe um die Kopfmitte. Eine
Funktion θ(φ) reicht nicht, denn die Schläfenspitze springt nach vorn vor, und die Linie wird dort zweimal senkrecht
gekreuzt.

Die Unregelmäßigkeit stammt aus glattem Rauschen über 1–3 cm, im Mittel 1,5 mm. Die feine Unregelmäßigkeit (einzelne
Haare vor der Linie) entsteht beim Streuen der Wurzeln in K3. Im Dichtefeld erzeugt sie 5 mm große Flecken statt
einzelner Haare.

**Dichte.** Sie nimmt über den Verlauf zu: an Stirn und Schläfen 5–12 mm breit, an Kotelette, Ohr und Nacken halb so
breit, weil der Übergang dort schärfer ist.

**Regionen.** Stirn, Oberkopf, Wirbel, Seiten, über dem Ohr, Hinterkopf und Nacken sind weiche Gewichte. Daraus
mischen sich Länge, Wuchswinkel und Volumen. Die Länge wechselt innerhalb einer Region langsam (Rauschen über
4 cm). Im Verlauf am Ansatz sind die Haare bis zu 45 % kürzer.

**Wuchsrichtung.** Tangentiale Einheitsvektoren:

- Am Wirbel strahlen die Haare aus und drehen sich im Uhrzeigersinn, bis zu 75°, nach 5 cm ausklingend. Der
  Wirbel liegt hinten oben, 1,2 cm rechts der Mitte.
- Oberkopf: vom Wirbel weg nach vorn.
- Stirn: nach vorn und leicht zur linken Seite der Figur.
- Seiten: nach unten-hinten.
- Hinterkopf: nach unten; Nacken: nach unten und leicht zur Mitte.
- Dazu 8° glatte Streuung.

**Wuchswinkel.** Zwischen 10° (Nacken) und 30° (Stirn).

![K2 Felder](bilder/groom-2026-12-04/k2_felder.png)

Erzeugen und ansehen:
`python3 werkzeuge/groom/felder_bild.py MH_DATA SYSTEM_ASSETS kurz_natur <ziel>`, dann
`FELD=dichte|regionen|laenge NADELN=1 godot --path . --script res://werkzeuge/groom/felder_probe.gd -- <ziel> <bilder>`.

Prüfung: `python3 werkzeuge/groom/pruefe_felder.py MH_DATA SYSTEM_ASSETS`. Sie prüft 20 Werte: behaarte Fläche
584 cm², Stirnansatz 5,6 cm über den Brauen, Haar ab 2,8 mm über der Muschel, Kotelette bis zur Ohrmitte,
Nackenlinie 12 mm unter dem Ohransatz, Seitengleichheit, Drehsinn und Ort des Wirbels, Längen je Region,
Richtungen und Winkel.

Fehler, die dabei gefunden und behoben wurden:

| Befund | Ursache | Behebung |
|---|---|---|
| Kahler Strich in der hinteren Mitte | Die Ecken der UV-Naht liegen genau bei x = 0, also φ = ±180°, und damit auf der senkrechten Kante des Vielecks; die Gerade-ungerade-Regel zählte sie als außen. | Vieleck über ±180° hinaus bis ±190° fortgesetzt; Prüfung „volle Dichte in der hinteren Mitte“ |
| Haarlinie 1,5 cm über dem Ohr | Die Ohrmuschel wurde über die Kopfbreite erkannt (alles 1,8 cm innerhalb der breitesten Stelle); das erfasste den Schädel über dem Ohr, die Muschel lag 1 cm zu hoch. | Muschel aus dem MakeHuman-Ziel „Ohren abstehend“ (bewegt nur die Muschel); Prüfung der Ohrhöhe |
| Harte Dreieckskanten am Haaransatz | Die Vorauswahl der Kopfhautdreiecke schnitt Schläfe und Kotelette ab. | Vorauswahl großzügig; die Grenze setzt allein das Dichtefeld (`Felder.dreiecke`, 2 cm Rand) |
| Gezackte Linie mit Flecken | Unregelmäßigkeit bis 6 mm, fein (6 mm Wellenlänge) | im Mittel 1,5 mm über 1–3 cm; Feines kommt in K3 aus den Einzelhaaren |
| Lichter Strich an der UV-Naht | Inseln ohne Rand in der Karte | Ränder 64 Pixel mit dem nächsten Wert gefüllt (`ausgabe.raender_fuellen`, auch für K5) |


## K3 Strähnen aus dem Groom (4.12.2026)

`werkzeuge/groom/straehnen.py` erzeugt aus den Feldern 43 181 Haarkurven mit je 12 Punkten. Jede Kurve steht für
200 / 75 ≈ 2,7 echte Haare. Die Strähnen sind die Quelle für die gebackenen Karten (K4); im Spiel erscheinen sie
nicht.

1. **Wurzeln.** Follikeleinheiten werden als Blaues Rauschen gestreut und mit der Dichte angenommen; jede Einheit
   trägt 1–4 Haare (56 / 32 / 11 / 2 %). Im Verlauf am Ansatz stehen fast nur Einzelhaare, bis 4 mm vor der Linie
   vereinzelte feine Vorläufer (108). In der Ohrmuschel wächst nichts.
2. **Wachsen.** Jedes Haar tritt im Wuchswinkel aus und dreht sich mit seiner Steifigkeit in den Fluss unter ihm.
   Die Höhe wird vorausschauend auf ein Ziel gezogen (Volumen der Region, nur die äußeren Haare erreichen es). Die
   Schwere zieht an senkrechten Flächen stärker nach unten. Kein Punkt liegt in der Haut (mindestens 0,5 mm
   darüber) oder in der Ohrmuschel (Ellipsoid aus den Merkmalen, 2 mm Rand). Am Wirbel liegen die Haare flacher und
   folgen der Spirale.
3. **Büschel und Welle.** Die Wurzeln werden zu Büscheln von 3–7 mm gruppiert. Jedes Haar läuft zum Leithaar seines
   Büschels hin, und zwar an gleicher Bogenlänge, damit seitlicher Zug die Länge nicht ändert. Die Welle hat Phase
   und Stärke je Büschel, sonst würde sie das Zusammenlaufen wieder aufheben.
4. **Länge halten.** Sechs Durchgänge im Wechsel: Haut- und Ohrkollision, dann Längenprojektion von der Wurzel zur
   Spitze („follow the leader“). Danach weichen 99,9 % der Kurven um weniger als 0,1 % von der Feldlänge ab.

Abstehende Haare (0,8 %) sind einzelne echte Haare und deshalb dünner als die übrigen Bänder.

### Deckung

Das erste Deckungsmaß, 1 − exp(−Länge × Breite je Fläche), setzt unabhängig verteilte Haare voraus. Haare einer
Follikeleinheit und eines Büschels liegen aber übereinander. Das Maß ergab 0,99, die Lückenprobe (Haut grün,
`LUECKEN=1`) zeigte deutlich mehr Haut.

Jetzt rastert `Straehnen.deckung` je Fleck von 6 mm alle Bänder in ihrer echten Breite auf die Hautebene (Pixel
0,05 mm); Überdeckung zählt dabei nur einmal. Mit `blick` wird längs einer Blickrichtung gelegt.

Ergebnis (Median je Region, senkrecht zur Haut):

| Region | gesamt | Stirn | Oberkopf | Wirbel | Seiten | über dem Ohr | Hinterkopf | Nacken |
|---|---|---|---|---|---|---|---|---|
| Deckung | 0,966 | 0,987 | 0,970 | 0,79 | 0,961 | 0,915 | 0,965 | 0,972 |

Kurzes Haar deckt weniger, denn die Deckung wächst mit Länge × Dichte × Breite. Über dem Ohr (1,5–2,2 cm) zeigt sich
deshalb wie beim echten Haar etwas Kopfhaut; am Wirbel ist die Mitte offen. Je Blickrichtung liegt der Median bei
0,96 (vorn) bzw. 0,99 (oben, hinten); im ersten Zentimeter hinter dem Ansatz sind es von vorn 0,83, das ist der
gewollte Verlauf. Die Restlücken deckt die Tönung der Kopfhaut (K5). Eine vorläufige Tönung nach der Dichtekarte
(nur in der Probe, unterste Zeile im Bild) zeigt das schon.

### Stirn: Pony verworfen, hochgestrichen zur Seite

Im ersten Stand liefen die Stirnhaare laut K1 „nach vorn, leicht zur Seite“, und 77 % ihrer Spitzen lagen vor der
Ansatzlinie, im Median 10 mm. Der dünne Pony über der hellen Stirn sah in der Übersicht licht und merkwürdig aus. Die
Sichtprüfung (4.12.) hat ihn verworfen.

Neuer Stil `"stirn": "hoch_zur_seite"`: Am Ansatz steigt das Haar an und läuft quer zur Seite und leicht zurück; der
Oberkopf biegt vorn schon zur Seite. Ohne weitere Regel fielen noch 4,2 % aller Spitzen vom Oberkopf in die
Geheimratsecken. `Felder._vom_stirnansatz_weg` entfernt deshalb bis 3,5 cm hinter dem Ansatz an Stirn und Ecken den
Anteil der Wuchsrichtung, der zur Linie hin zeigt; an Seiten und Nacken fällt das Haar weiter über die Linie
(Kotelette, Nacken). Jetzt liegen 0,75 % der Spitzen mehr als 3 mm vor dem Ansatz, alle in der Spitze der Ecken
(Prüfung „kein Pony“, Grenze 1 %). Der Pony bleibt als Stil `"vorn_leicht_zur_seite"` für andere Frisuren
erhalten.

**Kopfhaut.** In der Sichtprüfung wirkte die ungetönte Kopfhaut besser als die vorläufige Tönung nach der
Dichtekarte. K5 darf die Kopfhaut deshalb höchstens dezent abdunkeln (Haarwurzeln, Schatten unter dem Haar) und muss
den Hautton erhalten; eine flächige Haarfarbe auf der Haut entfällt.

![K3 Strähnen](bilder/groom-2026-12-04/k3_straehnen.png)

![K3 Stirn](bilder/groom-2026-12-04/k3_stirn.png)

**Vorschau, nicht endgültig.** Die Farbe der Vorschau (Wurzel dunkler, Spitze heller, ohne Glanz) und die Breite der
Bänder sind nicht endgültig: Farbe, Haarlicht und Selbstverschattung kommen mit den Karten (K4, K6). Ohne Glanz
deshalb, weil die flachen Bänder sonst streifend den Himmel spiegeln und grau wie Kopfhaut wirken.

Erzeugen und ansehen:
`python3 werkzeuge/groom/straehnen_bild.py MH_DATA SYSTEM_ASSETS kurz_natur <ziel>`, dann
`STRAEHNEN=1 [ALT=short02] [LUECKEN=1] godot --path . --script res://werkzeuge/groom/felder_probe.gd -- <ziel> <bilder>`.

Prüfung: `python3 werkzeuge/groom/pruefe_straehnen.py MH_DATA SYSTEM_ASSETS` (etwa 2 Minuten). Sie prüft:

- Zahl der Haare gegen die Sollzahl aus Fläche und Dichte
- Follikeleinheiten und Vorläufer
- Haut und Ohr: höchstens 0,1 % der Punkte mehr als 1 mm unter der abgetasteten Haut
- Kurvenlänge
- Höhe je Region
- gerasterte Deckung je Region
- Zusammenlaufen der Büschel: Streuung quer an der Spitze gegenüber der Wurzel 0,95, ohne Zug etwa 2

Fehler, die dabei gefunden und behoben wurden:

| Befund | Ursache | Behebung |
|---|---|---|
| Vorderkopf wirkte kahl, grau | streifender Glanz der flachen Bänder; Schirm über der Stirn | Vorschau ohne Glanz; Schwere, eigener Abstand an der Stirn, vorausschauende Höhenregelung |
| Wirbel zu offen | Haare liefen geradeaus aus der Spirale | stärkere Drehung (80°), flachere Lage und engere Krümmung am Wirbel |
| Längen bis 30 % falsch | Büschelzug, Kollision und Ohr dehnten oder stauchten | Zug an gleicher Bogenlänge, Welle je Büschel, Längenprojektion im Wechsel mit der Kollision, keine Wurzeln in der Muschel |
| Deckung überschätzt (0,99) | Maß setzte unabhängige Haare voraus | gerastertes Maß mit Überdeckung; Grenzwerte je Region nach Länge |
| Pony über der Stirn wirkte licht (Sichtprüfung) | Stirnhaare nach vorn, Spitzen bis 27 mm vor der Linie | Stil „hoch_zur_seite“, Anteil zur Linie hin entfernt; Prüfung „kein Pony“ |
| Steife „Antennen“ an der Silhouette | 2 % abstehende Haare in voller Bandbreite | 0,8 %, als Einzelhaare dünn, etwas biegsamer |

## K4 Karten aus den Strähnen (4.12.2026)

`werkzeuge/groom/karten.py` macht aus den 43 181 Strähnen 6 568 Karten mit 102 000 Ecken und 89 000 Dreiecken (Plan:
5–8 k Karten, 80–130 k Dreiecke). Der Bau dauert etwa 25 s nach den Strähnen; ein Atlas aus 128 Kacheln
(4096², je Kachel 128 × 1024) wird aus echten Haaren gebacken.

1. **Bündeln.** Die Haare jedes Büschels aus K3 werden per k-Means über Wurzel und Mitte in Gruppen von etwa 7
   dargestellten Haaren geteilt; Karten überspannen so nie zwei Büschel. Vorläufer und abstehende Haare bekommen je
   eine eigene schmale Karte. Ergebnis: 2 / 7 / 11 Haare je Karte (10 / 50 / 90 %), 1,1 / 3,2 / 5,0 mm breit.
2. **Form.** Mittelkurve = Mittel der Haare an gleicher Stelle. Die Karte liegt flach zur Haut (quer = Faser ×
   Hautnormale, wie die Bänder in K3). Breite = 95. Perzentil der seitlichen Streuung plus Haarbreite, geglättet; zur
   Spitze wird sie so schmal, wie die Haare zusammenlaufen. 4–9 Glieder nach Länge (5 mm je Glied).
3. **Kacheln.** Die Karten werden nach Länge, Haarzahl, Breite und Zusammenlauf in 128 Gruppen geteilt. Je Gruppe
   wird die Karte nahe der Mitte als Vorbild gebacken: Jedes ihrer dargestellten Haare wird zu 200 / 75 echten Haaren
   von 0,07 mm (zur Spitze verjüngt), in der Lage, die sie in der Karte haben. Die echten Haare eines Bandes laufen
   leicht auseinander, sonst entstehen parallele Doppellinien. Tiefer liegende Haare werden zuerst und dunkler
   gezeichnet, die Wurzeln sind dunkler. Kurven als kubischer Spline (linear verbunden hatten sie Knicke).
4. **Format.** Atlas und Eckdaten folgen dem bestehenden Haarshader (`haar_karten.gdshader`): R Helligkeit und A
   Deckung; Neigung der Faser, Stelle, Zufall je Haar; je Ecke Stelle, Büschel (Ton je Strähne), Lage über der Haut
   und Tiefe im Haar (Selbstverschattung). Jede Karte nimmt die Kachel ihrer Gruppe, die Hälfte gespiegelt.

### Deckung in den Mipmaps

Echte Haare von 0,07 mm sind schon in der Nahansicht schmaler als ein Pixel. In den Mipmaps sinkt ihre Deckung unter
die Schwelle des Kerns (0,35), und der Saum zeigt sie nur blass. Hinter dem Stirnansatz fehlte deshalb zunächst
fast alles Haar, obwohl dort Karten lagen.

Die Ursache wurde in Schritten eingegrenzt: Kartenflächen flächig (`KARTEN_FORM=1`), Atlas ohne Haarshader (`=2`),
Richtung über den Stellenkanal (`=3`). Karten, Textur und Richtung stimmten; es lag am Alpha.

Der Haarshader hat jetzt den Parameter `mip_ausgleich` (Golus, „Anti-aliased Alpha Test“): Alpha wird je
Mipmap-Stufe angehoben. Standard 0, so bleiben die alten Frisuren für den A/B-Vergleich unverändert. Die Probe nutzt
für die Groom-Karten 0,5 und die Schwelle 0,15. Das endgültige Alpha-Verfahren (Schnitt mit Saum gegen gestreutes
Alpha mit TAA) wird in K6 gewählt.

### Stirnlinie beim Wachsen

In der Kartenansicht fielen die 0,75 % Spitzen vor der Stirnlinie (K3) als dunkle, waagerechte Strähnchen in der
Geheimratsecke auf. Gestrichenes Haar hält jetzt die Linie wie gekämmt: Punkte, die an Stirn oder Ecke davor
geraten, werden beim Wachsen und in der Längenprojektion bis 1 mm dahinter geschoben (`Straehnen._hinter_der_stirn`;
Vorläufer bleiben). Jetzt sind es 0,09 %; die Grenze der Prüfung liegt bei 0,3 %.

### Ergebnis

Lückenprobe (Anteil grüner Hautpixel im ganzen Bild, vorn / rechts / hinten / oben): Strähnen 0,326 / 0,255 / 0,161
/ 0,189, Karten 0,319 / 0,241 / 0,143 / 0,169. Die Karten decken also mindestens so gut wie die Strähnen. Aus 3 m
dünnt das Haar nicht aus. Am Umriss stehen einzelne Pixel der Abstehhaare (K6: Alpha-Verfahren).

![K4 Karten](bilder/groom-2026-12-04/k4_karten.png)

![K4 nah und fern](bilder/groom-2026-12-04/k4_nah_fern.png)

Offen für die Sichtprüfung:

- Die Schläfe wirkt in der Nähe dunkel und etwas blockig: Das Haar der Seiten (2–3 cm, 8–15 mm Abstand) steht als
  geschlossene Fläche über der Kotelette.
- Die Farbe kommt aus dem Material der alten Karten (Haarfarbe 0,16 / 0,10 / 0,06) und wirkt fast schwarz;
  Haarlicht, Farbe und Alpha werden in K6 abgestimmt.

Erzeugen und ansehen:
`python3 werkzeuge/groom/karten_bild.py MH_DATA SYSTEM_ASSETS kurz_natur <ziel>`, dann
`KARTEN=1 [MIP=0.5] [SCHWELLE=0.15] [KARTEN_FORM=1|2|3] godot --path . --script res://werkzeuge/groom/felder_probe.gd -- <ziel> <bilder>`
(acht Ansichten, dazu `fern` aus 3 m).

## K5 Kopfhaut im Hautmaterial (4.12.2026)

Die Kopfhaut ist keine eigene Schicht mehr: `werkzeuge/groom/kopfhaut.py` zeichnet eine Maske in den UV-Raum der Haut
(4096², an der Kopfhaut 0,2 mm je Pixel). Das Hautmaterial mischt nach ihr die Haarfarbe der Figur (× 0,6, Wurzeln
dunkler als das Haar) in die Haut; in Godot über das Detail des `StandardMaterial3D` (Mischen, Maske = Kopfhaut,
Detailfarbe = Haarfarbe). Die Maske gilt für alle Haarfarben, die Farbe setzt das Material je Figur. Keine
Zusatzgeometrie, keine Versätze.

Inhalt der Maske:

- **Wurzeln:** Jedes echte Haar (114 896, 200 / 75 je Strähne, 0,25 mm um ihre Wurzel gestreut) tritt flach aus. Das
  Stück zwischen Austritt und Karte (0,6–1,5 mm in Wuchsrichtung, ± 8°) wird als Schaft von 0,07 mm gezeichnet.
  Physikalisch deckt es ein Pixel von 0,2 mm zu etwa 35 %. Am Ansatz und am Wirbel sprenkelt das die Haut fein,
  statt sie flächig zu tönen.
- **Vorläufer:** Die feinen Haare vor dem Ansatz (K3) liegen flach auf und werden ganz in der Haut gezeichnet
  (3–7 mm). Als Karten (K4) waren sie dicke, waagerechte Striche auf der Stirn. Die Karten enthalten sie nicht mehr
  (6 460 Karten).
- **Schatten:** Eine Grundtönung nach der Dichte, nur 10 %. Nach der Sichtprüfung bleibt die Haut fast ungetönt.

Nähte: Schäfte, deren Enden auf verschiedenen UV-Inseln liegen, werden nicht gezeichnet (Maßstab mehr als dreimal
der mittlere). Die Ränder der Insel werden 32 Pixel gefüllt (Mipmaps).

![K5 Kopfhaut](bilder/groom-2026-12-04/k5_kopfhaut.png)

Offen:

- Ein Paar Karten am Stirnansatz endet als dunkler Keil. Das ist in K6 behoben; die Ursache war doppelte Abdunklung,
  nicht die Kachelwahl.
- Speicher: Die Maske ist 4096² mit einem Kanal (komprimiert etwa 8 MB je Frisur). Für die Ferne genügt eine
  kleinere Mipmap.
- Einbindung im Spiel (K7): Das Hautmaterial je Figur bekommt das Detail nur bei einer Groom-Frisur. Die alte
  „Kopfhaut“-Schicht und die Haarform entfallen dort.

Erzeugen und ansehen:
`python3 werkzeuge/groom/kopfhaut_bild.py MH_DATA SYSTEM_ASSETS kurz_natur <ziel>` (etwa 40 s nach den Strähnen),
dann `KARTEN=1 KOPFHAUT=1 godot --path . --script res://werkzeuge/groom/felder_probe.gd -- <ziel> <bilder>`.

## K6 Shader der neuen Karten (4.12.2026)

Die Karten nutzen den bestehenden Haarshader (`haar_karten_kern.gdshaderinc`, Marschner-Näherung nach Karis). Neue
Schalter gelten nur für die Groom-Karten, die alten Frisuren bleiben unverändert.

### Normale

Die Karten werden jetzt so gewickelt, dass die Normale nach außen zeigt (quer × Faser, von der Kopfhaut weg; 99,9 %
der Ecken). Mit `normale_fest` gilt diese Normale auch von hinten. Godot dreht sie bei beidseitigen Karten sonst zur
Kamera, und Licht von hinten zählt dann nicht als Gegenlicht. Im Bild ist der Unterschied klein, physikalisch ist es
aber richtig.

### Dunkle Keile am Ansatz

Ursache war doppelte Abdunklung. Der Atlas dunkelte tiefer liegende Haare und Wurzeln stark ab (Helligkeit bis
0,25). Der Shader dunkelte dieselben Karten noch einmal über die Lage ab, denn flach am Ansatz liegendes Haar galt als
„innen“. Dazu begann jedes Haar einer Karte auf derselben Linie. So endete jede Karte am Ansatz in einer geraden
Kante, und es entstanden Kämme aus parallelen, fast schwarzen Strichen. Die Kachelwahl war nicht die Ursache. Mit
einer Ansicht der Eckwerte (`KARTEN_FORM=4`: Lage rot, Tiefe grün) und dem unbeleuchteten Atlas wurde das getrennt.

- Die Lage ist jetzt das Größere aus Höhe/Zielhöhe und 1 − Tiefe. Haar, über dem kein anderes liegt, ist unverdeckt,
  auch wenn es flach aufliegt (Lage im Mittel 0,36 → 0,71).
- Der Atlas dunkelt nur noch innerhalb der Karte ab (Helligkeit 0,64–1,0, Wurzel ×0,8). Die Verschattung im Großen
  machen Lage und Tiefe im Shader.
- Die echten Haare beginnen gestaffelt (|N(0; 7 %)| der Kartenlänge, höchstens 20 %) und werden auf 4 % weich
  eingeblendet.

![K6 Ansatz](bilder/groom-2026-12-04/k6_ansatz.png)

### Alpha-Verfahren

Verglichen wurden (a) Schnitt mit Alpha zu Abdeckung, (b) dazu der weiche Saum als zweiter Durchgang und (c) gestreute
Deckung mit TAA. Gewählt ist b (wie die alten Frisuren): in der Nähe die schärfsten Einzelhaare, ohne Verlass auf TAA.
c gibt in 3 m die ruhigste Kontur, verwischt aber nah und braucht TAA im ganzen Bild. Dazu `mip_ausgleich` 0,5 und
`schwelle` 0,15.

![K6 Alpha](bilder/groom-2026-12-04/k6_alpha.png)

### Haarlicht

Im Gegenlicht lag ein grauer, körniger Schleier auf dem Oberkopf. Einzeln abgeschaltet zeigte sich: Er kommt von R,
der Spiegelung an der Oberfläche, die bei streifendem Licht nach Fresnel weiß wird. TT, das Licht durch das Haar, gibt
den warmen Schein an der Seite. R ist jetzt schwächer und breiter (`glanz_r` 2,5 → 0,6, `haar_rauheit` 0,32 → 0,42).
In der Sonne ändert sich dadurch kaum etwas, im Gegenlicht bleibt Braun braun und Grau wirkt weniger metallisch.

Lichtsatz wie Phase 2.6: Sonne, Gegenlicht, bedeckt und Fackel in Braun; Schwarz, Blond, Rot und Grau in der Sonne;
Blond, Grau und Rot im Gegenlicht.

![K6 Licht](bilder/groom-2026-12-04/k6_licht.png)

Werte für das Groom-Material (K7): `mip_ausgleich` 0,5, `schwelle` 0,15, `normale_fest`, `glanz_r` 0,6,
`haar_rauheit` 0,42, Saum (b).

Offen:

- In 3 m flimmern die abstehenden Haare als einzelne Pixel über der Kontur. Abhilfe in K7 prüfen: abstehende Karten
  in der Ferne ausblenden.
- Schwarz zeigt in der Sonne kaum Glanz; R zeigt erst bei anderem Lichtwinkel ein Band.
- Gegenlicht in Braun ist an der Seite recht hell (TT). Das ist plausibel, wird aber bei der Abnahme beurteilt.

Probe: `felder_probe.gd` mit `LICHT`, `HAARFARBE`, `VARIANTE`, `NORMALE_FEST`, `GLANZ_R`, `GLANZ_TT`, `GLANZ_TRT`,
`HAAR_RAUHEIT`, `STREUUNG`, `KARTEN_FORM=4`.

### Nachtrag: falsch platzierte Haare an der Stirn (Sichtprüfung 4.12.)

Über einer Einbuchtung der Stirnlinie hing ein Streifen Haar auf die Stirn. Darunter lagen graue Striche in der Haut.
Es waren drei Ursachen:

- **Überhang:** Die Fußpunkte des Haars lagen hinter der Linie. Angehoben (5–15 mm) und zur Seite gestrichen ragte das
  Haar aber von vorn gesehen über die tiefer liegende Stirnmitte. Beim Wachsen liegt gestrichenes Haar an der Stirn
  jetzt je mm Höhe 0,7 mm weiter hinter der Linie (`UEBERHANG`). Das lenkt die Richtung, ohne die Haare zu stauchen.
  Ein nachträgliches Schieben nach dem Längenausgleich staucht sie dagegen bis 18 % und wurde verworfen. Die Karten
  folgen derselben Regel, denn sie sind breiter als ihre Haare.
- **Schläfenecke:** Der Stirnbereich, in dem Haar nicht über die Linie fällt, begann erst 15 mm über den Brauen. An
  den Schläfenecken fielen 194 Haare bis 14 mm über die Linie. Er beginnt jetzt auf Brauenhöhe, darunter liegt die
  Kotelette. Die Prüfung erfasst jetzt alle Punkte, nicht nur die Spitzen: 3 Haare mehr als 3 mm vor dem Ansatz
  (höchstens 10).
- **Flaum:** Die grauen Striche waren die Vorläufer in der Kopfhautmaske, jeweils etwa drei parallele Haare von
  3–7 mm. Jetzt ist es ein Haar je Vorläufer, 2–4 mm lang und mit halber Deckung.

![K6 Stirnlinie](bilder/groom-2026-12-04/k6_stirnlinie.png)

## K7 Einbindung ins Spiel (4.12.2026)

Die Groom-Frisur `haare/kurz_natur` steht im Spiel neben den alten Frisuren. Die alten bleiben unverändert und dienen
zum Vergleich.

- **Bauen:** `python3 werkzeuge/groom/frisur_bauen.py MH_DATA SYSTEM_ASSETS [name …]` (etwa 5 min je Frisur) baut aus
  jeder Beschreibung `modelle/figuren/persona/groom/<name>.json` Strähnen, Karten, Atlas und Kopfhautmaske. Es
  schreibt `groom.bin.gz` (Anhänge `haarkarten/<name>`, 3,5 MB), `groom.json` sowie
  `groom/<name>_farbe.png`, `_daten.png` und `_kopfhaut.png` (zusammen etwa 5 MB). Die Werte des Haarshaders stehen in
  der Beschreibung unter `darstellung` (K6). `geschlecht` bestimmt, wem die Frisur zugeteilt wird.
- **Laden:** `PersonaBau.bereit()` lädt `groom.bin.gz` zu den übrigen Anhängen. `PersonaBau.frisur_teile(frisur)`
  liefert für eine Groom-Frisur nur die Karten, für eine alte Haarform, Karten und Kopfhaut-Schicht.
  `PersonaBau.groom_frisuren("m")` listet die Groom-Frisuren. `Figur.persona_werte` wählt aus alten und Groom-Frisuren.
- **Material:** `haar_material(farbe, frisur)` nimmt den Atlas der Frisur und setzt die Werte aus `darstellung`, auch im
  weichen Saum.
- **Kopfhaut:** `haut_mit_kopfhaut` gibt der Haut ein Detail. Nach der Maske mischt es die Haarfarbe × 0,6 in die Haut.
  Eine Kopfhaut-Schicht oder Haarform gibt es dazu nicht.
- **Bewegung:** Die Karten tragen die Nummer ihres Büschels als Leithaar. `Figur.haar_karten_einrichten` baut daraus
  die Kartenphysik wie bei den alten Frisuren.
- **Prüfung:** `tests/test_persona.gd` (`_pruefe_groom`) prüft, dass die Frisur geladen wird und aus welchen Teilen sie
  besteht. Dazu prüft es Material und Werte, das Detail in der Haut, die unveränderten alten Frisuren und die
  Bewegung. Die Kopfprobe `tests/_persona_koepfe.gd` zeigt mit `FRISUR=haare/kurz_natur` die neue Frisur am ersten
  Mann.

![K7 im Spiel](bilder/groom-2026-12-04/k7_spiel.png)

Offen für die Abnahme:

- Der Ansatz liegt hoch mit Geheimratsecken (Beschreibung K1: 6 cm über den Brauen, Geheimratsecken 0,25). Für junge
  Männer wirkt das älter. Eine zweite Beschreibung mit tieferem Ansatz wäre ein kleiner Schritt.
- Flimmern abstehender Haare in der Ferne und wenig Glanz bei Schwarz (K6).
- Speicher: Zwei Atlanten und die Maske mit je 4096² je Frisur. Für viele Groom-Frisuren lohnt sich ein gemeinsamer
  Atlas.

## B1 Bart: Regionen und Wuchsfelder (4.12.2026)

Der Bart ist ein eigener Groom neben dem Kopfhaar: Beschreibung `modelle/figuren/persona/groom/bart_voll.json`
(`"art": "bart"`), Felder in `werkzeuge/groom/bart_felder.py` mit derselben Schnittstelle wie `felder.py` (Ansatz,
Dichte, Regionen, Länge, Richtung, Wuchswinkel). `frisur_bauen.py` lässt Bärte aus.

- **Merkmale** aus den Zielen von MakeHuman (wie das Ohr): Lippen, Philtrum (Unterkante der Nase), Kinn; der
  Kieferwinkel 3 cm unter dem Ohrläppchen.
- **Bartlinie** als glatte Linie auf der Haut, gespiegelt und geschlossen geglättet: unter der Nase, an der
  Nasolabialfalte hinab, als Wangenlinie schräg hinauf an die Kotelette (überlappt ihre Unterkante auf ganzer
  Breite um 1 cm), vor dem Ohr und dem Ohrläppchen hinab, hinter den Kieferwinkel und als Halslinie unter dem
  Kiefer zur Kehle, 3,5 cm unter dem Kinn. Die Lage (innen/außen) wird um einen Punkt im Unterkiefer gemessen; von
  dort ist das Untergesicht samt Unterseite des Kiefers sternförmig.
- **Lippenrand** aus dem Lippenrot der Hauttextur (alle Häute teilen das UV), in der Ansicht von vorn gemessen; in
  den Mundwinkeln 1,5 mm Rand. Die Ziele für das Lippenvolumen taugen dafür nicht: Sie bewegen auch Haut unter der
  Unterlippe, die Grenze wurde 3 mm zu groß und zackig.
- **Regionen** Schnurrbart, Kinn, Wangen, Hals (unter der Kante des Unterkiefers), Kotelette; je Region Dichte,
  Länge und Wuchswinkel. Dichte 120 je cm² im Kinn, auf den Wangen 60 % mit Flecken, dünner unter den Mundwinkeln
  und neben dem Kinnbart. Verlauf an der Wange 6–12 mm, am Hals 10–16 mm, unter der Nase 2–4 mm, an der Lippe
  0,6–1,2 mm.
- **Richtung:** Schnurrbart in der Mitte nach unten, außen zur Seite; Kinn nach unten; Wangen nach unten und
  leicht nach vorn; Kotelette nach unten; Hals nach oben zum Kinn (`"hals": "zum_kinn"`, umstellbar auf `unten`).

Fehler bei der Entwicklung und ihre Ursachen:

- Haar im Mund: Die Gruppe body enthält den Mundinnenraum als eigene UV-Insel (`Kopf.mund_innen`), jetzt
  ausgeschlossen. Ebenso die Ohrmuscheln.
- Bart auf den Schultern: Sie liegen im selben Winkel um die Mitte; die Lage gilt nur bis 11 cm um die Mitte.
- Zackige Linien: Die Projektion über Strahlen mittelte über Abtastpunkte. Jetzt nächster Punkt auf den
  Dreiecken.
- Hals bis an die Unterlippe: Die Region Hals hing an der Normale (auch die Unterseite der Unterlippe zeigt nach
  unten). Jetzt unter der Kante des Unterkiefers.

Prüfung: `python3 werkzeuge/groom/pruefe_bart_felder.py MH_DATA SYSTEM_ASSETS` (15 Prüfungen, alle grün): Fläche
254 cm², mittlere Dichte 82 je cm², kein Haar im Mund, auf den Schultern oder auf dem Lippenrot, glatte Linien, kein
Spalt zur Kotelette, Wuchsrichtungen. Bilder: `felder_bild.py … bart_voll <ziel>`, `felder_probe.gd` mit den
Ansichten `gesicht`, `wange`, `unten`, `mund`.

![B1 Felder](bilder/groom-2026-12-04/b1_felder.png)

Anschluss an die Kotelette (Dichte von Kopfhaar und Bart zusammen; der gelbe Fleck auf dem Ohr ist eine Höhenlinie
des älteren K2-Probebilds, nicht im Feld):

![B1 Kotelette](bilder/groom-2026-12-04/b1_kotelette.png)

## B2 Stoppeln und Kurzbart (4.12.2026)

Stoppeln und kurzer Bart liegen nicht als Schicht über der Haut, sondern als Maske im Hautmaterial, wie die
Kopfhaut (K5). Jedes echte Haar wird gezeichnet, kein gleichmäßiger Farbschleier.

- **Beschreibungen** `bart_stoppeln.json` (2–4 Tage, 0,9–1,8 mm) und `bart_kurz.json` (etwa zwei Wochen, 3,5–7 mm)
  mit `"basis": "bart_voll"`: Bartlinie, Dichte und Wuchsrichtungen erben sie vom Vollbart (B1). `lade_beschreibung`
  vereint die Abschnitte; jede Beschreibung gibt nur Längen, Wuchswinkel und den Abschnitt `haut` an.
- **Maske** (`werkzeuge/groom/bart_haut.py`): Haare mit 120 je cm² × Dichte der Bartfelder (etwa 17 700), je Haar
  - der **Schaft über der Haut** in Wuchsrichtung, so lang, wie er flach gesehen erscheint (Länge × cos
    Wuchswinkel), 0,12 mm breit (Barthaar ist dicker als Kopfhaar);
  - der **Schaft unter der Haut**: 1–1,5 mm hinter der Wurzel, schwach (25 %) und weich. Das ergibt den bläulichen
    Schatten rasierter Haut.
  - der **Schatten** abstehender Haare weich um die Schäfte: Stoppeln 15 %, Kurzbart 90 %. Ein kurzer Bart deckt die
    Haut schräg gesehen weitgehend; flach gezeichnete Haare allein deckten nur 37 %, und der Bart wirkte
    hautfarben.

  Die Striche gehen über die Abbildung des Dreiecks der Wurzel ins UV (4096², 2-fach überabgetastet, etwa 0,12 mm je
  Pixel). Haare, die flach gezeichnet auf dem Lippenrot lägen, enden davor (geprüft auf der Haut und im UV).
- **Hautshader** `szenen/figuren/haut_groom.gdshader`: bildet das Hautmaterial genau nach (Albedo mit anisotroper
  Filterung, Rauheit 0,65, SSS im Hautmodus 0,35; im Pixelvergleich mit StandardMaterial3D gleich bis auf das
  Rauschen der Haare). Er mischt zwei Masken, `kopfhaut_maske` (K5, bisher das eine Detail von StandardMaterial3D)
  und `bart_maske`, je in ihrer Farbe (Haarfarbe × `kopfhaut_ton` bzw. × `bart_ton` 0,85). Wo die Masken Haar
  zeigen, sinkt die Lichtstreuung der Haut: Sonst verwischt das SSS im Bild das Licht der Haut über die feinen
  Haare, und ein dunkler Bart wird rötlich-braun. Ohne Groom-Frisur und Groom-Bart bleibt die Haut StandardMaterial3D.
- **Spiel:** `frisur_bauen.py` baut auch die Bärte mit Abschnitt `haut` (Eintrag `groombart/<name>` in
  `groom.json`, Maske `groom/<name>_haut.png`; mit Namen nur diese, die Frisuren bleiben). `PersonaBau.baue` nimmt
  `groombart/…` aus den Flächen und gibt es an `haut_mit_groom`. `Figur.persona_werte`: Von den Bartträgern trägt
  ein Viertel den Kurzbart, 15 % Stoppeln, die übrigen die alten Bartkarten (bleiben für den Vergleich). Von den
  Männern ohne Bart sind 30 % seit ein paar Tagen unrasiert.

Fehler bei der Entwicklung und ihre Ursachen:

- Striche quer über die Lippen: Das Ende eines Haars lief über den nächsten Hautpunkt, der in Falten an Lippe und
  Nase auf die andere Seite springt. Jetzt über das Dreieck der Wurzel.
- Kurzbart hautfarben bis rötlich: zu wenig Deckung (flache Haare), dazu verwischte das SSS die Haare. Behoben mit
  Haarschatten und weniger Streuung unter den Masken.

Prüfung: `python3 werkzeuge/groom/pruefe_bart_haut.py MH_DATA SYSTEM_ASSETS` (8 Prüfungen, alle grün): Deckung am
Kinn (Stoppeln 0,22, Kurzbart 0,71), außerhalb der Bartlinie nichts, Lippenrot frei, einzelne Haare statt Schleier.
Test `_pruefe_groom_bart` in `tests/test_persona.gd`.

Stoppeln (links) und Kurzbart (rechts, Sonne):

![B2 nah](bilder/groom-2026-12-04/b2_nah.png)

![B2 Stoppeln](bilder/groom-2026-12-04/b2_stoppeln_detail.png)

In 2 m Abstand:

![B2 mittel](bilder/groom-2026-12-04/b2_mittel.png)

Offen:

- Der Kurzbart hat keine Silhouette (er liegt in der Haut). Im Profil fehlt die Kante von einigen Millimetern;
  dafür braucht es Karten wie beim Vollbart (B3).
- Zwischen Nasenunterkante und Schnurrbart bleiben etwa 4 mm frei (`schnurrbart_unter_nase`, Verlauf). Bei
  Stoppeln reicht der Bart sonst näher an die Nase; zu prüfen bei der Abnahme.

## B3 Vollbart aus Strähnen und Karten (5.12.2026)

Der Vollbart entsteht wie die Kopffrisur (K3, K4) aus Strähnen und Karten. Die Felder sind die Bartfelder aus B1;
die Wurzeln zwischen den Karten liegen als Maske im Hautmaterial wie in B2.

- **Felder:** `BartFelder` hat dieselbe Schnittstelle wie `Felder`.
  - Neu ist das Volumen je Region (`volumen.abstand`): Kinn 12–22 mm, Wangen 6–12 mm, Schnurrbart 3–6 mm.
  - Neu ist `vorlaeufer_erlaubt`: keine Vorläufer am Lippenrot.
  - `straehnen.py` fragt den Wirbel über `wirbel_anteil` ab statt über Region 2, denn die ist im Bart die Wange.
- **Beschreibung** `bart_voll.json`:
  - Einheiten von 1–3 Haaren, Krause 0,15, steifigkeit 0,5, schwere 0,6.
  - Büschel 3–7 mm.
  - Darstellungswerte wie bei der Frisur.
  - `"karten": true`; Stoppeln und Kurzbart setzen `"karten": false`, da sie über `basis` erben.
- **Richtung und Länge:**
  - Das Kinn wächst außen etwas zur Seite. Sonst laufen die Haare unter dem Kinn zu einer Spitze zusammen.
  - Der Schnurrbart hängt höchstens `laengen.ueber_lippe` (3 mm) über den Lippenrand. Länger stieß er an die
    Unterlippe und knickte die Karten ab.
- **Ergebnis:** etwa 9000 Strähnen, 1378 Karten, 14 518 Ecken, Atlas mit 128 Kacheln, Bauzeit etwa 45 s.
- **Wurzeln in der Haut:**
  - Die Maske aus `bart_haut.py` zeigt nur die ersten 1,5 mm jedes Haars (`haut.sichtbar_max`).
  - Einen Haarschatten gibt es dort nicht, den werfen die Karten.
  - Stoppeln und Kurzbart setzen `sichtbar_max` ausdrücklich hoch. Ohne den Wert hätten sie die 1,5 mm geerbt und
    die Deckung des Kurzbarts halbiert; `pruefe_bart_haut.py` hat das gefunden.
- **Spiel:**
  - Anhang `bartkarten/bart_voll` (`PersonaBau.ist_groom_bart`), Knoten `Bartkarten_bart_vollbart`.
  - Haarshader mit eigenem Atlas (`haar_material` nimmt dafür den vollen Anhangsnamen); die Wurzeln gehen in
    `haut_mit_groom`.
  - Von den Bartträgern tragen 40 % den neuen Vollbart, 20 % weiter die alten Bartkarten (zum Vergleich).
  - Der Bart bewegt sich über die Hautgewichte mit Kopf und Kiefer, ohne eigene Physik.

Prüfung: `pruefe_bart_felder.py` und `pruefe_bart_haut.py` (jetzt mit Vollbart) grün. `_pruefe_groom_bart` in
`tests/test_persona.gd` prüft Karten, Atlas, beide Masken und die Verteilung im Spiel.

Vollbart nah (Sonne), heller und dunkler Bart:

![B3 nah](bilder/groom-2026-12-04/b3_nah.png)

Schnurrbart und Profil:

![B3 Schnurrbart und Profil](bilder/groom-2026-12-04/b3_schnurrbart_profil.png)

In 2 m Abstand:

![B3 mittel](bilder/groom-2026-12-04/b3_mittel.png)

Offen:

- Unter dem Kinn steht der Bart als Kante vom Hals ab. Die Halshaare (zum Kinn) liegen flach, die Kinnhaare hängen
  darüber. Das ist bei einem ungetrimmten Bart plausibel, bleibt aber zu prüfen.
- Am oberen Rand des Schnurrbarts stehen einzelne Karten etwas auf (Krause).
- Die Karten haben noch keine Bewegung (Kartenphysik wie beim Kopfhaar), etwa beim Sprechen.


## M3 Körperbehaarung (15.12.2026)

Gleiches Verfahren wie B2, aber für den ganzen Körper und mit Rang je Haar (`werkzeuge/persona_koerperhaar.py`,
Aufruf `python3 werkzeuge/persona_koerperhaar.py MH_DATA SYSASSETS [vorschau.png]`, rund 30 s; seit M4 mit den
Systemdateien, weil es das Genitalnetz mitbaut).

- Wurzeln: gleichmäßig auf den Körperdreiecken mit 70 je cm² gezogen und nach der Dichte der Gegend ausgedünnt.
  Gegenden in Segmentkoordinaten (`Segment` aus `persona_muskeln.py`: Lage längs des Glieds, Winkel um das Glied)
  und Rumpfmarken (Kehle, Schwertfortsatz, Nabel, Scham); rechts auf links gespiegelt.
- Haare: Wuchsrichtung in der Hautebene je Gegend, gestreut (14°), Länge log-normal, flach anliegend (22°),
  Krause als Drehung um die Normale längs des Haars (Scham und Achseln stark). Über die lineare Abbildung jedes
  Wurzeldreiecks ins UV gelegt; Haare über UV-Nähte hinweg (Strich viel länger als das Haar) fallen weg.
- Zeichnen: Punkte entlang jedes Strichs auf 8192², jeder deckt Durchmesser/Bildpunkt, Deckungen addieren sich
  (1 − e^−Summe), Rang = Minimum; auf 4096² gemittelt bzw. Minimum. Zwischen den Haaren wird der Rang aus der
  Umgebung aufgefüllt, sonst mitteln die Mipmaps ihn mit der 1 der kahlen Haut, und die Haare verschwinden in der Ferne.
- Maske `haut_koerperhaar.png` (R/G Mann, B/A Frau), BC7 mit Mipmaps.
- Shader: `koerperhaar` (Behaarung der Figur), `koerperhaar_geschlecht`, `koerperhaar_farbe`; Deckung × 1,2, nur
  Haare mit Rang unter `koerperhaar` (weicher Übergang ±0,04), weniger Subsurface Scattering unter Haar.

## M4 Genitalien (15.12.2026)

MakeHuman hat an dieser Stelle nur ein Hilfsgerüst; die Genitalmodelle dazu waren Beiträge Dritter und gehören nicht
zu den freien Systemdateien. Darum eigene Arbeit (CC0), `werkzeuge/persona_genitalien.py`, Aufruf
`python3 werkzeuge/persona_genitalien.py MH_DATA SYSASSETS`.

- Mann, eigenes Netz (Anhang `genital/mann`, rund 10 000 Ecken, 19 500 Dreiecke): Abstandsfeld aus einem gebogenen
  Schlauch (Penis im Ruhezustand, rund 9 cm, Wurzel verbreitert, Eichel unter der Vorhaut mit Kranz) und weich
  vereinigten Ellipsoiden (Hoden, der linke tiefer; Sack mit Mittelnaht), weich mit der Haut vereinigt; Marching
  Cubes (scikit-image, nur Werkzeug) auf 2,1 mm, Taubin-Glättung. Drehsinn der Dreiecke wie der Körper (vorher
  verkehrt herum: man sah das Innere, „durchsichtiger Sack“).
- UV in einem leeren, gleichfarbigen Feld der Hauttextur (`FELD`): Penis längs der Mittellinie abgewickelt (Lage
  nur aus der Projektion auf die Kurve, sonst springt sie), Sack zylindrisch; jedes Dreieck ganz in einer
  Abwicklung, an Nähten verdoppelte Ecken.
- Detailtextur `genital_haut.png` (RGB Tönung, A Höhe): unregelmäßige Querfalten, Rückenvene, Eichel und Öffnung,
  Raphe und Falten am Sack. Im Hautshader (`haut_groom.gdshader`) über `genital_tex`, `genital_feld`,
  `genital_hoehe`, Stärke je Ecke aus `COLOR.r` (zur Haut hin 0, so geht das Netz übergangslos in den Körper).
- Bindung: an einen Ankerfleck der Schamhaut (Beckengewicht ≥ 0,5) statt an den nächsten Hautpunkt, der an der
  Mittellinie zwischen den Oberschenkeln sprang und das Netz aufriss; nahe der Haut deren Gewichte, weiter außen
  das Becken, die Seiten des Sacks zum Teil am Oberschenkel.
- Schamhaar: `persona_koerperhaar.py` zieht Wurzeln auch auf dem Netz (Dichte zur Haut hin, dünn auf dem Sack) und
  zeichnet sie in das Feld der Maske; die Dichte richtet sich nach der Normale des Körpers, nicht des Netzes.
- Frau: kein eigenes Netz; `vulva_haut.png` legt Schamspalte und Schamlippen als Tönung und Höhe in das UV des
  Körpers (`VULVA_FELD`), gleicher Shaderzweig mit Prüfung, ob das UV im Feld liegt.
- Einbindung: `PersonaBau.genitalien(makro)` gibt bei erwachsenen Männern `["genital/mann"]`; nur für unbekleidete
  Figuren gedacht, die Leute im Spiel sind angezogen. `baue()` lässt das Netz bei Frauen und Kindern weg, die Vulva
  bekommen Frauen ab 12 Jahren in der Haut. Test in `test_persona`.
