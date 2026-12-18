# Geräusche: Quellen und Lizenzen

Alle Dateien hier erzeugt `werkzeuge/klaenge_erzeugen.py`. Alles ist frei verwendbar (CC0).

## Eigene Synthese (CC0, in diesem Projekt erzeugt)

`wind_sanft`, `wind_stark`, `feuer`, `brandung`, `markt`, `brunnen` (Schleifen), `vogel_*` (Amsel, Spatz, Meise, Fink,
Schwalbe, Krähe), Tiere (`pferd_*`, `huf_*`, `katze_*`), `ausruf_*`,
`amboss_*`, `glocke_gross`, `glocke_klein`, `schuss`; unter Tage `tropfen_*`, `hoehle` (Schleife) und
`stein_schleifen` (Geheimtür), `regen` (Schleife, EDEN, `--regen`), erzeugt mit `python3 werkzeuge/klaenge_erzeugen.py --untergrund`. Die Schritte stammen aus Aufnahmen (siehe Fantozzi unten).

## Hoftiere: Secretlondon, Aufnahmen von der Mudchute City Farm (CC-BY-SA 3.0)

- https://opengameart.org/content/farm-animals (Datei `mudchuteanimals.7z`), ursprünglich
  https://commons.wikimedia.org/wiki/Category:Mudchute_Park_and_Farm
- Lizenz: Creative Commons Namensnennung – Weitergabe unter gleichen Bedingungen 3.0 oder später
  (https://creativecommons.org/licenses/by-sa/3.0/), wahlweise GFDL 1.2. Urheber: Secretlondon.
- Verwendet: `kuh_*` (eine Aufnahme, zwei leicht verstimmte Kopien), `schaf_*` (Schaf,
  Lamm, verstimmtes Schaf); Rumpeln unter 90 Hz entfernt, ein- und ausgeblendet, Pegel angeglichen
  (`python3 werkzeuge/klaenge_erzeugen.py --hof MUDCHUTE_ORDNER`). Ersetzen die früheren synthetischen Laute.
- Namensnennung im Spiel nötig (Abspann); die geänderten Dateien stehen unter derselben Lizenz.
- Die drei Schweinegrunzer von hier (0,2 bis 0,36 s, knackend) sind seit 18.12.2026 ersetzt (siehe unten).

## Schwein: felix.blume, „A pig grunting, grumbling and falling asleep“ (CC0)

- https://freesound.org/people/felix.blume/sounds/158746/ (öffentliche Hörfassung in hoher Qualität, OGG), Mai 2012
- Lizenz: Creative Commons Zero 1.0 (https://creativecommons.org/publicdomain/zero/1.0/), keine Namensnennung nötig
- Verwendet: `schwein_1` bis `schwein_7`, Grunzfolgen von 1 bis 3 s aus den ersten 36 s; Tiefpass 3,2 kHz (gegen ein
  Ticken bei 6 kHz und Strohknistern), Rumpeln unter 80 Hz weg, Knackser begrenzt, ein- und ausgeblendet
  (`python3 werkzeuge/klaenge_erzeugen.py --schwein AUFNAHME`).

## Kenney, „50 RPG sound effects“ (CC0)

- https://opengameart.org/content/50-rpg-sound-effects (Datei `RPGsounds_Kenney.zip`), www.kenney.nl
- Lizenz: CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/)
- Verwendet: `tuer_auf_*`, `tuer_zu_*`, `knarren_*`, `riegel`, `hacken`, `leder`,
  `stoff_*`, `muenzen`, `messer_ziehen`, `buch_auf`, `buch_zu`, `topf`; `tor_auf_*` und `tor_zu` sind daraus tiefer und
  dumpfer gemacht.

## artisticdude, „RPG Sound Pack“ (CC0)

- https://opengameart.org/content/rpg-sound-pack (Datei `rpg_sound_pack.zip`)
- Lizenz: CC0 (laut OpenGameArt)
- Verwendet: `kettenhemd_*`, `schwert_ziehen_*`, `schwung_*`, `holz_klein`, `metall_klingt`, `metall_*`, `ruestung`,
  `stoff_schwer`.

## Hunde: „Dog sounds“ (CC0)

- https://opengameart.org/content/dog-sounds (Datei `dog.7z`)
- Lizenz: CC0
- Verwendet: `hund_*` (die vier „Dog Bark“-Aufnahmen), über 3,5 kHz gedämpft.

## Hühner: IMadeIt, „Chicken Sound Effect“ (CC-BY 3.0)

- https://opengameart.org/content/chicken-sound-effect (Datei `chicken_sound_effect.zip`)
- Lizenz: Creative Commons Namensnennung 3.0 (https://creativecommons.org/licenses/by/3.0/). Urheber: IMadeIt.
- Geändert: in einzelne Laute zerlegt (`huhn_*`), Tiefen unter 120 Hz entfernt, Pegel angeglichen.
- Die einzige Datei hier, die nicht CC0 ist: Im Spiel muss der Urheber genannt werden (Abspann).

## Fantozzi, „Fantozzi's Footsteps (Grass/Sand & Stone)“ (CC0)

- https://opengameart.org/content/fantozzis-footsteps-grasssand-stone (Datei `Fantozzi-footsteps.7z`)
- Lizenz: CC0
- Verwendet: alle Schritte. `schritt_stein_*` aus Stone (4 davon etwas tiefer), `schritt_gras_*` aus Sand (gefiltert),
  `schritt_erde_*` aus Sand (tiefer und dumpfer), `schritt_holz_*` aus Stone (tiefer, dumpf, mit kurzem Nachhall der
  Dielen). Bearbeitet mit ffmpeg (Filter, Tonhöhe, Lautheit -18 LUFS).
