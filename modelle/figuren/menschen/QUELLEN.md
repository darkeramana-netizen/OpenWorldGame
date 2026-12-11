# Realistische Menschen (Prototyp)

Gebaut mit `werkzeuge/mensch_bauen.py` aus:

- **MakeHuman 1.x** (https://github.com/makehumancommunity/makehuman, Ordner `makehuman/data`): Grundkörper
  `3dobjs/base.obj`, Makro-Ziele `targets/macrodetails` (Geschlecht, Alter, Muskeln, Gewicht, Größe, Herkunft),
  Skelett `rigs/default.mhskel` mit Gewichten `rigs/default_weights.mhw`. Lizenz CC0.
- **MakeHuman-Systemassets** (`makehuman_system_assets_cc0.zip`, https://files.makehumancommunity.org/asset_packs/
  makehuman_system_assets/): Haut, Haare, Augen, Augenbrauen, Wimpern. Lizenz CC0.
- **Stoffe** von [Poly Haven](https://polyhaven.com), CC0, 1K, in `stoffe/` (Farbe, Normalen, Rauheit im Grünkanal;
  Farbe entsättigt mit Mindestkontrast, die Figur färbt; seit 10.12.2026):
  [rough_linen](https://polyhaven.com/a/rough_linen) (Kittel, Kleid, Schürze, Wappenrock; `kittel_*`),
  [poly_wool_herringbone](https://polyhaven.com/a/poly_wool_herringbone) (Beinlinge, Flicken; `beinlinge_*`),
  [caban](https://polyhaven.com/a/caban) (Umhang, Walkwolle; `umhang_*`),
  [brown_leather](https://polyhaven.com/a/brown_leather) (Gürtel, Schuhe, Lederschürze; `leder_*`).
  Vorher (bis 9.12.2026) cotton_jersey für die Kittel: fast ohne Kontrast, die Kleidung wirkte nah wie glatter Kunststoff.

Kleidung: aus der Hilfsgeometrie des Grundkörpers geschnitten (`helper-tights`: Kittel mit Ärmeln, Beinlinge, Gürtel
als Ring; `helper-skirt`: Rock bis zum Knie bzw. Kleid bis zum Knöchel; Schuhe aus der Fußhaut). Haut unter der
Kleidung entfällt.

Skelett: das der Quaternius-Figuren (65 Knochen, `../Superhero_Male_FullBody.gltf`), damit die Animationen
(`../animationen.glb`, Bewegungen aus Motion Capture in `../bewegungen.glb`, siehe `../QUELLEN.md`) laufen. Die Animationen werden ohne Positionsspuren (außer Wurzel und Becken) abgespielt, damit
die Proportionen des MakeHuman-Körpers bleiben.

Umhang der Wachen (`umhang=1`, seit 29.11.2026): Wollbahn aus dem Bauskript, Stoff
[caban](https://polyhaven.com/a/caban) (CC0) in Waidblau.

Hüte (seit 10.12.2026, `figur.gd`, Drehkörper um den gemessenen Kopf): `stoffe/geflecht_*.jpg` Strohgeflecht aus
[Wicker013](https://ambientcg.com/view?id=Wicker013) (Farbe am 11.12.2026 auf ausgeblichenes Stroh umgefärbt: Helligkeitsmuster des Geflechts, mittlerer Ton 158/143/112 statt 176/125/63), `stoffe/filz_*.jpg` Filz aus
[Fabric034](https://ambientcg.com/view?id=Fabric034) (Farbe entsättigt), beide ambientCG (Lennart Demes), CC0;
Rauheit im Grünkanal von `*_rau.jpg`.

Der Vorrat wird mit `werkzeuge/menschen_vorrat.py` gebaut (alle Angaben je Name dort): mann_1 bis mann_6, frau_1
bis frau_5, schmied, koch, magd, wache_1, wache_2, moench. Selbst gezeichnet (CC0, dieses Projekt): `stoffe/barthaar.png`
(Barthaar), `stoffe/kette_farbe.png` und `kette_normal.png` (Kettengeflecht).

Jede Figur enthält eine ferne Fassung jedes größeren Teils (`<Teil>_fern`, etwa ein Fünftel der Dreiecke), die
`figur.gd` ab 20 m zeigt.
