# Ausstattung

Fotoscans von [Poly Haven](https://polyhaven.com), Lizenz CC0, mit 1K-Texturen. `werkzeuge/modell_laden.py` lädt sie,
stellt sie mittig auf y = 0 (Maßstab und Ausrichtung wie im Scan, Meter) und schreibt zwei Fassungen: `*_nah.gltf`
(mit meshoptimizer auf 2500 Dreiecke je Meter Größe vereinfacht, höchstens 3000 bzw. `--dreiecke`) und `*_fern.gltf`
(etwa ein Sechstel). `modell.json` nennt Ausdehnung, Dreiecke und Quelle. Verwendet von `szenen/welt/ausstattung.gd`
(Tabelle `SCANS`: welche Art aus welchen Scans besteht, mit Ort, Drehung und Maßstab; bis 30 m die nahe Fassung).

| Modell | Verwendung | Autoren | Dreiecke nah / fern | Aufruf |
|---|---|---|---|---|
| [wine_barrel_01](https://polyhaven.com/a/wine_barrel_01) | Fass (Art 0) | James Ray Cock | 884 / 104 | `--dreiecke 1200` |
| [wooden_crate_01](https://polyhaven.com/a/wooden_crate_01) | Kistenstapel (Art 1, dreimal) | James Ray Cock | 1200 / 172 | `--dreiecke 1200` |
| [wicker_basket_02](https://polyhaven.com/a/wicker_basket_02) | Fischkorb (Art 38, mit Fischen) | Kuutti Siitonen | 865 / 108 | Vorgabe |
| [wooden_axe_03](https://polyhaven.com/a/wooden_axe_03) | Axt im Hackklotz (Art 46) | Ulan Cabanilla | 1579 / 262 | Vorgabe |
| [wooden_hammer_01](https://polyhaven.com/a/wooden_hammer_01) | Hammer auf der Werkbank (Art 40) | James Ray Cock | 696 / 173 | Vorgabe |
| [handsaw_wood](https://polyhaven.com/a/handsaw_wood) | Säge auf der Werkbank (Art 40) | Konrad Szałankiewicz | 1582 / 244 | Vorgabe |
| [kite_shield](https://polyhaven.com/a/kite_shield) | Normannenschild am Rüstungsständer (Art 48) | Ulan Cabanilla | 2998 / 574 | Vorgabe |
| [wooden_lantern_01](https://polyhaven.com/a/wooden_lantern_01) | Wandlaterne (Art 20) | James Ray Cock | 1339 / 166 | Vorgabe |
| [wooden_bucket_01](https://polyhaven.com/a/wooden_bucket_01) | Eimer (Art 50) | James Ray Cock | 1373 / 192 | Vorgabe |
| [wooden_bucket_02](https://polyhaven.com/a/wooden_bucket_02) | Waschzuber (Art 51) | James Ray Cock | 1538 / 195 | Vorgabe |
| [wooden_stool_01](https://polyhaven.com/a/wooden_stool_01) | Hocker (Art 52) | Kuutti Siitonen | 1105 / 91 | Vorgabe |
| [wicker_basket_01](https://polyhaven.com/a/wicker_basket_01) | Flache Körbe am Marktstand (Art 3, zweimal) | Kuutti Siitonen | 2250 / 114 | `--dreiecke 1000` |
| [food_apple_01](https://polyhaven.com/a/food_apple_01) | Äpfel im Marktkorb und in der Schale (Arten 3, 45) | Oliver Harries | 399 / 89 | `--dreiecke 400` |
| [yellow_onion](https://polyhaven.com/a/yellow_onion) | Zwiebeln im Marktkorb (Art 3) | Kuutti Siitonen | 400 / 94 | `--dreiecke 400` |
| [wooden_bowl_01](https://polyhaven.com/a/wooden_bowl_01) | Schale mit Äpfeln auf dem Tisch (Art 45) | Oliver Harries | 1000 / 184 | `--dreiecke 1000` |
| [wooden_bowl_02](https://polyhaven.com/a/wooden_bowl_02) | Kleine gedrechselte Schalen auf dem Tisch (Art 45) | Kuutti Siitonen | 400 / 87 | `--dreiecke 400` |

Geprüft und nicht genommen (A1): `jug_01` (modernes Porzellan mit Tulpenmuster), `tree_stump_02` als Hackklotz (Scan
mit Wurzeln und Erdhügel, gestaucht ein Haufen), `treasure_chest` (verzierte Schatztruhe, 100 000 Dreiecke).
Speisen haben eine eigene Materialart (`speise` in `daten/materialarten.json`), sonst nähme das Angleichen dem Apfel
das Rot.
