# Figurenbaukasten (PERSONA): Daten

Erzeugt mit `werkzeuge/persona_daten.py` aus **MakeHuman 1.x** (https://github.com/makehumancommunity/makehuman,
Ordner `makehuman/data`): Grundkörper `3dobjs/base.obj`, Ziele `targets/` (ohne Gesichtsausdrücke, Maße, Asymmetrie),
Skelett und Gewichte `rigs/default.mhskel`, `rigs/default_weights.mhw`, Reglerdefinitionen
`modifiers/modeling_modifiers.json`. Lizenz der Daten: CC0 (`LICENSE.ASSETS.md` im MakeHuman-Repository). Der Code von
MakeHuman (AGPL) ist nicht übernommen; die Mischung der Ziele ist in `custodum-engine/src/persona` eigenständig umgesetzt.

- `koerper.bin.gz`: Grundkörper (Ecken, Körperflächen mit UV, Knochengewichte auf das Animationsskelett), Gelenke
- `ziele.bin.gz`: 1108 Ziele (seit M1 mit Maßzielen und Genitalien), dünn besetzt (Körper- und Gelenkecken, 16 Bit mit Maßstab)
- `regler.json`: 258 Einzelregler und 11 Makro-Regler
- `probe.json`, `probe.txt`: Vergleichswerte aus `werkzeuge/mensch_bauen.py` für den Test des Engine-Moduls

## Groom-Frisuren (docs/persona-groom.md)

Erzeugt mit `werkzeuge/groom/frisur_bauen.py` aus den Beschreibungen `groom/<name>.json` (eigene Arbeit des Projekts)
auf dem Grundkörper von MakeHuman (CC0, siehe oben; die Brauen `eyebrow001` aus den MakeHuman-System-Assets, CC0,
nur zur Lage der Stirn). Keine fremden Texturen: Strähnen, Karten, Atlas und Kopfhautmaske sind berechnet.

- `groom.bin.gz`: Anhänge `haarkarten/<name>` (Karten, an die Haut gebunden)
- `groom.json`: je Frisur Atlas, Kopfhautmaske und Werte des Haarshaders (aus `darstellung` der Beschreibung)
- `groom/<name>_farbe.png`, `groom/<name>_daten.png`: Atlas aus echten Einzelhaaren (4096²)
- `groom/<name>_kopfhaut.png`: Maske der Kopfhaut im UV der Haut (Wurzeln, Flaum, Schatten; 4096²)

## Muskelrelief (Menschenmodell M2)

- `haut_muskeln.png`: Höhenkarte im UV der Haut (R Mann, G Frau; 2048²), erzeugt mit `werkzeuge/persona_muskeln.py`.
  Eigene Arbeit des Projekts (CC0): Muskeln als Formen in Lage und Segmentkoordinaten des MakeHuman-Grundkörpers
  (CC0) beschrieben und ins UV gerastert; keine fremden Bilder.

## Körperbehaarung (Menschenmodell M3)

- `haut_koerperhaar.png`: Maske im UV der Haut (4096², RGBA: R Deckung Mann, G Rang Mann, B Deckung Frau, A Rang
  Frau), erzeugt mit `werkzeuge/persona_koerperhaar.py`. Eigene Arbeit des Projekts (CC0): Haarwurzeln auf dem
  MakeHuman-Grundkörper (CC0) gezogen, je Gegend Dichte, Länge, Richtung und Krause, jedes Haar als Strich ins UV
  gezeichnet; keine fremden Bilder.

## Genitalien (Menschenmodell M4)

- `genital.bin.gz` (Anhang `genital/mann`), `genital_haut.png`, `vulva_haut.png`, `genital.json`: erzeugt mit
  `werkzeuge/persona_genitalien.py`. Eigene Arbeit des Projekts (CC0): Form als Abstandsfeld nach mittleren Maßen
  Erwachsener, am MakeHuman-Grundkörper (CC0) gebunden, Details prozedural; keine fremden Modelle oder Bilder
  (die Genitalmodelle für MakeHuman stammen von Dritten und werden nicht verwendet). scikit-image (BSD) dient nur
  im Werkzeug für Marching Cubes.
