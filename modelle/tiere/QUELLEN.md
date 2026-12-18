# Tiere: Herkunft und Lizenz

Alle Tiermodelle stehen unter **Creative Commons Namensnennung 4.0** (CC BY 4.0,
http://creativecommons.org/licenses/by/4.0/). Die Namensnennung unten ist Pflicht und gehört auch in die
Danksagung des Spiels. Geändert wurden: Texturen verkleinert und als JPEG gespeichert, nicht gebrauchte Netze
(Sättel) und Animationen entfernt, Animationen umbenannt; die Farbtexturen von Kuh und Schwein umgefärbt (`kuh_rotbunt.jpg`, `schwein_landschwein.jpg`,
werkzeuge/tiere_umfaerben.py: rotbunt statt schwarzbunt, dunkel graubraun statt rosig); im Spiel werden Fellfarben getönt und Gangarten aus dem
Skelett erzeugt (szenen/figuren/tier.gd, PULSE).

| Datei | Werk | Urheber | Quelle |
|---|---|---|---|
| pferd.glb | „Akhal-Teke Stallion — Rigged & Animated 3D Model“ | Animal Animator (https://animalanimator.com/) | https://sketchfab.com/3d-models/akhal-teke-stallion-rigged-animated-3d-model-3d6e93ffd4154c308ee2e35cfde3bc42 |
| esel.glb | „Realistic Animated Donkey 3D Model“ | WildMesh 3D | https://sketchfab.com/3d-models/realistic-animated-donkey-3d-model-2b4086035df94d9e88fd0f18d34b3872 |
| kuh.glb | „Cow“ | kenchoo | https://sketchfab.com/3d-models/cow-4fe2c9d43532498081a30f1794758954 |
| schaf.glb | „Sheep“ | kenchoo | https://sketchfab.com/3d-models/sheep-08b05ae799d947f1a68c49b2d661eb53 |
| schwein.glb | „Pig“ | landout | https://sketchfab.com/3d-models/pig-2922028216814af78d7ca619ea0a4ae3 |
| hund.glb | „Labrador Dog“ | kenchoo | https://sketchfab.com/3d-models/labrador-dog-1f56cfbab07e4fe49b5d9e521c82073a |
| katze.glb | „Bicolor Cat“ | kenchoo | https://sketchfab.com/3d-models/bicolor-cat-e623a618ca344a8393d7ba4d63ec23cf |
| wolf.glb | „Grey Wolf Rebuilt“ | kenchoo | https://sketchfab.com/3d-models/grey-wolf-rebuilt-c0fd1738fa31413b906e2914f5a332b9 |

Nennung im Wortlaut der Urheber, z. B.: This work is based on "Akhal-Teke Stallion — Rigged & Animated 3D Model"
(https://sketchfab.com/3d-models/akhal-teke-stallion-rigged-animated-3d-model-3d6e93ffd4154c308ee2e35cfde3bc42) by
Animal Animator (https://sketchfab.com/animalanimator, https://animalanimator.com/) licensed under CC-BY-4.0. Der
Urheber verlangt ausdrücklich eine deutliche Nennung von animalanimator.com.

Bis 18.12.2026 war pferd.glb „Horse“ von henrysteve973 (gescheckt, grob; ersetzt).

## Auswahl

Gesucht wurde über die Sketchfab-Schnittstelle nach herunterladbaren, geriggten Modellen unter CC BY oder CC0.
Ausgeschlossen: NC/ND-Lizenzen (WildMesh-Pferd, -Wolf, -Wildschwein; kenchoos „Black Pig“) und Modelle, die
erkennbar aus kommerziellen Spielen oder Paketen stammen und nur neu hochgeladen wurden (z. B. Wildschweine mit 70
bis 80 Animationen ohne Herkunftsangabe, eines mit „cotw“ im Dateinamen). Pferd und Esel bringen eigene
Animationen mit (dem Pferd fehlt der Schritt, er kommt aus PULSE); die übrigen haben höchstens ein Stehen, ihr Gang kommt aus PULSE (PulseGang).

## Übernahme

    werkzeuge/tiere_uebernehmen.py <Download> modelle/tiere/<name>.glb [--textur N] [--anim neu=alt ...] [--ohne Muster]

| Datei | Aufruf (Download = entpacktes glTF-Archiv von Sketchfab) |
|---|---|
| pferd.glb | `--textur 2048 --anim stehen=Chewing --anim traben=Trot --anim laufen=Run_Gallop` (Schritt aus PULSE) |
| esel.glb | `--textur 2048 --anim stehen=H_Idle_01 --anim gehen=H_Walk --anim traben=H_Trot --anim grasen=H_Eat --ohne Saddle` |
| kuh, schaf, hund, wolf, katze | `--anim stehen=Animation` |
| schwein.glb | (keine Animation: die mitgelieferte ist ein Wutanfall) |
