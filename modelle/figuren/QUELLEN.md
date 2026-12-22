# Figuren: Herkunft

Körper, Kleidung, Haare und die Grundbibliothek der Animationen (`animationen.glb`) stammen von Quaternius (CC0,
`LIZENZ_*.txt`, Übernahme mit `werkzeuge/modelle_uebernehmen.py`). Die realistischen Menschen stehen in
`menschen/QUELLEN.md`.

## Bewegungen aus Motion Capture (N1, seit 9.12.2026)

`bewegungen.glb` ersetzt gleichnamige Animationen der Quaternius-Bibliothek (`szenen/figuren/figur.gd`,
`_animationen`). Gebaut mit `werkzeuge/bewegungen_uebernehmen.py`, das die Aufnahmen auf das Skelett der Figuren
überträgt (Doppelschritt auf der Stelle, Füße auf den Boden, Schleife geschlossen; seit 12.12.2026 Schlüsselbeine und
Hals im Mittel aufrecht, Finger je Glied locker gebeugt, Daumen angelegt, Redegesten gedämpft). Tempo und Dauer je Bewegung
stehen in `bewegungen.json` (die Figur spielt Gehen, Joggen und Rennen mit Tempo / Eigentempo).

| Bewegung | Quelle | Aufnahme | Tempo |
|---|---|---|---|
| Idle (Stehen) | 100STYLE | `Neutral/Neutral_ID.bvh`, Bilder 893–1252 | – |
| Idle_Talking (Reden im Stehen) | CMU | Proband 18, Versuch 8 („conversation – explain with hand gestures“) | – |
| Walk (Gehen) | CMU | Proband 35, Versuch 3 („walk“) | 1,20 m/s |
| Jog_Fwd (Joggen) | CMU | Proband 35, Versuch 25 („run/jog“) | 3,22 m/s |
| Sprint (Rennen) | CMU | Proband 16, Versuch 46 („run/jog“) | 4,09 m/s |
| Sitting_Idle (Sitzen, Stufe 2) | CMU | Proband 13, Versuch 4 („sit on stepstool, chin in hand“), Bilder 4122–4542, Becken auf Bankhöhe angehoben | – |
| Sitting_Talking (Sitzen und Reden) | CMU | Proband 18, Versuch 12 („friends meet, hang out; A sits“), Bilder 30–810, Becken angehoben | – |
| Crouch_Idle (Knien) | CMU | Proband 23, Versuch 3 („B kneels, comforts A“), Bilder 258–438 | – |
| PickUp_Table (Aufheben, einmalig) | CMU | Proband 26, Versuch 9 („bend, pick up“), Bilder 72–479 | – |

### 100STYLE

Ian Mason, Sebastian Starke, Taku Komura: *Real-Time Style Modelling of Human Locomotion via Feature-Wise
Transformations and Local Motion Phases*, Proc. ACM Comput. Graph. Interact. Tech. 5 (1), 2022.
Datensatz: https://zenodo.org/records/8127870 (doi:10.5281/zenodo.8127870), Lizenz
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Verändert: auf das Skelett der Figuren übertragen,
Ausschnitt gewählt und zur Schleife geschlossen.

### CMU Graphics Lab Motion Capture Database

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF
EIA-0196217. Nutzungsbedingungen (http://mocap.cs.cmu.edu/faqs.php): Die Daten dürfen ohne Erlaubnis kopiert,
verändert und weitergegeben werden. Verändert wie oben.

## Unreal-Testprojekt: Motion Matching (seit 22.12.2026)

Bewegung und Animation der Spielfigur im Unreal-Testprojekt (`CustodumTest`, BP_SpielfigurMM) stammen aus dem
**Game Animation Sample Project** von Epic Games (kostenlos über Fab/Epic Launcher, Stand der Bibliothek: Update vom
10.12.2026). Dazu gehören die Animationsdatenbanken für Motion Matching, das Mannequin als Taktgeber, die Retargeter
auf MetaHuman und die Eingabebelegung. Nutzung nach den Bedingungen von Epic (Unreal-Engine-EULA bzw.
Fab-Standardlizenz): im Spiel auch bei Verkauf erlaubt, nur mit Unreal Engine, nicht weitergebbar. Die Inhalte liegen
deshalb nur im lokalen Projektordner, nicht in diesem Repository. Übernommen mit `Scripts/gasp_einstellungen.ps1` und
`Scripts/spielfigur_mm_bauen.py` im Testprojekt.
