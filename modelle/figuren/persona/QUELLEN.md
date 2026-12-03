# Figurenbaukasten (PERSONA): Daten

Erzeugt mit `werkzeuge/persona_daten.py` aus **MakeHuman 1.x** (https://github.com/makehumancommunity/makehuman,
Ordner `makehuman/data`): Grundkörper `3dobjs/base.obj`, Ziele `targets/` (ohne Gesichtsausdrücke, Maße, Asymmetrie),
Skelett und Gewichte `rigs/default.mhskel`, `rigs/default_weights.mhw`, Reglerdefinitionen
`modifiers/modeling_modifiers.json`. Lizenz der Daten: CC0 (`LICENSE.ASSETS.md` im MakeHuman-Repository). Der Code von
MakeHuman (AGPL) ist nicht übernommen; die Mischung der Ziele ist in `custodum-engine/src/persona` eigenständig umgesetzt.

- `koerper.bin.gz`: Grundkörper (Ecken, Körperflächen mit UV, Knochengewichte auf das Animationsskelett), Gelenke
- `ziele.bin.gz`: 1062 Ziele, dünn besetzt (Körper- und Gelenkecken, 16 Bit mit Maßstab)
- `regler.json`: 235 Einzelregler und 11 Makro-Regler
- `probe.json`, `probe.txt`: Vergleichswerte aus `werkzeuge/mensch_bauen.py` für den Test des Engine-Moduls
