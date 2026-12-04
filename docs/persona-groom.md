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
        │     ausgabe.py    Anhänge im bestehenden Format (PRSA, Fassung 2) und Kopfhautkarten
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
