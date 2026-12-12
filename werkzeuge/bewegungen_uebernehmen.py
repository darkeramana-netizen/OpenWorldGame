#!/usr/bin/env python3
"""Überträgt Motion-Capture-Aufnahmen (BVH, ASF/AMC) auf das Skelett der Figuren und schreibt sie als
modelle/figuren/bewegungen.glb (dazu bewegungen.json mit Tempo und Dauer je Bewegung).

Die Figuren (MakeHuman-Körper und die alten Quaternius-Figuren) teilen ein Skelett mit 65 Knochen in T-Haltung
(modelle/figuren/animationen.glb). Die Bewegungen hier ersetzen gleichnamige Animationen dieser Bibliothek
(szenen/figuren/figur.gd lädt beide, die neuen haben Vorrang).

Quellen (Herkunft und Lizenz: modelle/figuren/QUELLEN.md):
  * 100STYLE (Mason, Starke, Komura 2022), CC BY 4.0, https://zenodo.org/records/8127870
    Gang- und Ruheaufnahmen in 100 Stilen (BVH, 60 Bilder/s, Zentimeter). Die Dateien werden einzeln aus der Zip im
    Netz geholt (Range-Anfragen, nicht die ganzen 1,5 GB).
  * CMU Graphics Lab Motion Capture Database, http://mocap.cs.cmu.edu (frei kopier-, änder- und weitergebbar):
    Skelett je Proband (.asf) und Versuch (.amc, 120 Bilder/s). Lange gerade Wege für Gehen und Laufen.
Beide werden im Lager zwischengespeichert (Umgebungsvariable BEWEGUNGEN_LAGER, sonst ~/.cache/ordo_bewegungen).

Übertragung je Bild:
  1. Vorwärtsrechnung der Aufnahme: Weltdrehung S und Lage jedes Gelenks.
  2. Auf der Stelle: Bei Gangarten wird ein ganzer Doppelschritt (linker Fuß setzt auf bis linker Fuß setzt wieder
     auf, sonst zwei möglichst gleiche Haltungen) auf gerader Strecke gesucht und geprüft (jeder Fuß hebt sich genau
     einmal); dessen lineare Fortbewegung wird abgezogen und die Laufrichtung auf +Z gedreht. Bei Ruhe wird ein
     Fenster mit möglichst gleichem Anfang und Ende gesucht und mittig gesetzt.
  3. Knochen des Ziels: Weltdrehung G = S · A · R, R die Ruhedrehung des Zielknochens, A die kleinste Drehung, die
     die Richtung des Zielknochens in Ruhe auf die des Quellknochens in Ruhe legt (beide T-Haltung). So zeigt jeder
     Zielknochen dorthin, wohin der Quellknochen zeigt, auch wenn die Ruhehaltungen leicht abweichen.
  4. Becken: Lage der Hüftmitte mit dem Verhältnis der Beinlängen skaliert; die Höhe so, dass die Füße über den
     ganzen Zyklus den Boden berühren und nicht eindringen.
  5. Finger (die Aufnahme hat keine): entspannte, leicht gekrümmte Hand (zwischen gestreckter T-Haltung und der
     Faust der Quaternius-Ruhe; mit der Faust standen die Leute wie zum Kampf bereit).
  5a. Haltungsausgleich: Schlüsselbeine und Hals haben in Aufnahme und Figur verschiedene Formen; ihre mittlere
     Richtung je Bewegung wird auf eine natürliche Haltung gelegt (HALTUNG), die Bewegung um sie bleibt. Sonst hingen
     die Schultern im Stand nach vorn, beim Gehen saßen sie am Ohr, der Hals verschwand (Rückmeldung 12.12.2026).
  6. Schleife: Der Unterschied zwischen letztem und erstem Bild wird gleichmäßig über den Zyklus verteilt.

Aufruf:
  werkzeuge/bewegungen_uebernehmen.py            (alle Bewegungen aus BEWEGUNGEN, rund eine Minute)
"""
import argparse
import csv
import io
import json
import os
import struct
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

PROJEKT = Path(__file__).resolve().parent.parent
FIGUREN = PROJEKT / "modelle" / "figuren"
SKELETT_GLB = FIGUREN / "animationen.glb"
ZIEL_GLB = FIGUREN / "bewegungen.glb"
ZIEL_JSON = FIGUREN / "bewegungen.json"
LAGER = Path(os.environ.get("BEWEGUNGEN_LAGER", Path.home() / ".cache" / "ordo_bewegungen"))
STYLE_ZIP = "https://zenodo.org/records/8127870/files/100STYLE.zip"

CMU = "http://mocap.cs.cmu.edu/subjects/"

# Name in Godot, Quelle („100style:<Datei in der Zip>“ oder „cmu:<Versuch>“, dahinter wahlweise „@<von>-<bis>“ in
# Sekunden: nur dieser Teil der Aufnahme), Art („gang“: ein Doppelschritt auf der Stelle; „ruhe“: eine Schleife mit
# einem Fenster von … bis … Sekunden; „einmal“: der ganze Teil einmal, ohne Schleife, auf der Stelle)
BEWEGUNGEN = [
    ("Idle", "100style:Neutral/Neutral_ID.bvh", "ruhe", (6.0, 9.0)),
    # Stehhaltungen (PERSONA Phase 1, 12.12.2026): Nicht alle Leute stehen gleich. figur.gd wählt je Figur eine davon
    # (STEHEN), nach Beruf, Alter und Name.
    ("Idle_Ruecken", "100style:ArmsBehindBack/ArmsBehindBack_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Verschraenkt", "100style:ArmsFolded/ArmsFolded_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Hueften", "100style:Akimbo/Akimbo_ID.bvh", "ruhe", (6.0, 9.0)),
    # Gewicht auf einem Bein (STANDBEIN_SCHICHT): aus den ruhigen Aufnahmen oben, mit Becken, Beinen, Rumpf, Kopf
    # und Armen zusammen umgelegt. Die Aufnahmen LeanLeft/LeanRight neigten den Oberkörper stilisiert 30° zur Seite.
    ("Idle_Links", "100style:Neutral/Neutral_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Rechts", "100style:Neutral/Neutral_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Links_Seit", "100style:Neutral/Neutral_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Rechts_Seit", "100style:Neutral/Neutral_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Ruecken_Links", "100style:ArmsBehindBack/ArmsBehindBack_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Ruecken_Rechts", "100style:ArmsBehindBack/ArmsBehindBack_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Verschraenkt_Links", "100style:ArmsFolded/ArmsFolded_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Verschraenkt_Rechts", "100style:ArmsFolded/ArmsFolded_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Hueften_Links", "100style:Akimbo/Akimbo_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Hueften_Rechts", "100style:Akimbo/Akimbo_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Alt", "100style:Old/Old_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Muede", "100style:Depressed/Depressed_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Moench", "100style:Monk/Monk_ID.bvh", "ruhe", (6.0, 9.0)),
    ("Idle_Talking", "cmu:18_08", "ruhe", (6.0, 10.0)),
    ("Walk", "cmu:35_03", "gang", None),
    ("Jog_Fwd", "cmu:35_25", "gang", None),
    ("Sprint", "cmu:16_46", "gang", None),
    # Stufe 2 (10.12.2026): Sitzen auf einem Schemel (Hände im Schoß), Sitzen mit Gesten, Knien, vom Boden Aufheben.
    # Nicht übernommen: Schwerthieb (CMU 02_07 ist ein langsamer beidhändiger Hieb mit 0,75 s Ausholen, das Spiel
    # trifft beim Säbel nach 0,25 s, beim Gegner nach 0,8 s; die Quaternius-Bewegung ist darauf abgestimmt), Treffer
    # und Tod (keine freie Aufnahme; Bandai Namco und Mixamo sind nicht frei).
    ("Sitting_Idle", "cmu:13_04@32.6-38.4", "ruhe", (3.5, 5.6)),
    ("Sitting_Talking", "cmu:18_12", "ruhe", (6.0, 10.0)),
    ("Crouch_Idle", "cmu:23_03@1.9-4.1", "ruhe", (1.5, 2.2)),
    ("PickUp_Table", "cmu:26_09@0.6-4.0", "einmal", None),
]

# Zielknochen → Quellgelenk, je Quelle. Ein Gelenk dreht den Abschnitt zu seinem Kind.
ZUORDNUNG = {
    "100style": {
        "pelvis": "Hips", "spine_01": "Chest", "spine_02": "Chest2", "spine_03": "Chest4", "neck_01": "Neck",
        "Head": "Head",
        "clavicle_l": "LeftCollar", "upperarm_l": "LeftShoulder", "lowerarm_l": "LeftElbow", "hand_l": "LeftWrist",
        "clavicle_r": "RightCollar", "upperarm_r": "RightShoulder", "lowerarm_r": "RightElbow",
        "hand_r": "RightWrist",
        "thigh_l": "LeftHip", "calf_l": "LeftKnee", "foot_l": "LeftAnkle", "ball_l": "LeftToe",
        "thigh_r": "RightHip", "calf_r": "RightKnee", "foot_r": "RightAnkle", "ball_r": "RightToe",
    },
    "cmu": {
        "pelvis": "root", "spine_01": "lowerback", "spine_02": "upperback", "spine_03": "thorax",
        "neck_01": "lowerneck", "Head": "head",
        "clavicle_l": "lclavicle", "upperarm_l": "lhumerus", "lowerarm_l": "lradius", "hand_l": "lhand",
        "clavicle_r": "rclavicle", "upperarm_r": "rhumerus", "lowerarm_r": "rradius", "hand_r": "rhand",
        "thigh_l": "lfemur", "calf_l": "ltibia", "foot_l": "lfoot", "ball_l": "ltoes",
        "thigh_r": "rfemur", "calf_r": "rtibia", "foot_r": "rfoot", "ball_r": "rtoes",
    },
}
# Richtung eines Zielknochens: zu diesem Kind (Ziel) bzw. zu diesem Gelenk der Quelle; ohne Eintrag A = 1
RICHTUNG_ZIEL = {
    "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "Head",
    "clavicle_l": "upperarm_l", "upperarm_l": "lowerarm_l", "lowerarm_l": "hand_l", "hand_l": "middle_01_l",
    "clavicle_r": "upperarm_r", "upperarm_r": "lowerarm_r", "lowerarm_r": "hand_r", "hand_r": "middle_01_r",
    "thigh_l": "calf_l", "calf_l": "foot_l", "foot_l": "ball_l", "ball_l": "ball_leaf_l",
    "thigh_r": "calf_r", "calf_r": "foot_r", "foot_r": "ball_r", "ball_r": "ball_leaf_r",
}
RICHTUNG_QUELLE = {
    "100style": {
        "spine_01": "Chest2", "spine_02": "Chest3", "spine_03": "Neck", "neck_01": "Head",
        "clavicle_l": "LeftShoulder", "upperarm_l": "LeftElbow", "lowerarm_l": "LeftWrist",
        "hand_l": "LeftWrist_Ende",
        "clavicle_r": "RightShoulder", "upperarm_r": "RightElbow", "lowerarm_r": "RightWrist",
        "hand_r": "RightWrist_Ende",
        "thigh_l": "LeftKnee", "calf_l": "LeftAnkle", "foot_l": "LeftToe", "ball_l": "LeftToe_Ende",
        "thigh_r": "RightKnee", "calf_r": "RightAnkle", "foot_r": "RightToe", "ball_r": "RightToe_Ende",
    },
    "cmu": {
        "spine_01": "upperback", "spine_02": "thorax", "spine_03": "lowerneck", "neck_01": "head",
        "clavicle_l": "lhumerus", "upperarm_l": "lradius", "lowerarm_l": "lwrist", "hand_l": "lfingers",
        "clavicle_r": "rhumerus", "upperarm_r": "rradius", "lowerarm_r": "rwrist", "hand_r": "rfingers",
        "thigh_l": "ltibia", "calf_l": "lfoot", "foot_l": "ltoes", "ball_l": "ltoes_Ende",
        "thigh_r": "rtibia", "calf_r": "rfoot", "foot_r": "rtoes", "ball_r": "rtoes_Ende",
    },
}
# Haltungsausgleich (5a): Zielrichtung je Knochen in der Welt der Figur (+Z vorn), als Hebung und Neigung nach vorn in
# Grad. Schlüsselbein: leicht gesenkt und etwas zurück (T-Ruhe der Figur: -4°, -38°; im übertragenen Stand waren es
# +3° vor, beim Gehen 12-19° gehoben). Hals: 12° nach vorn (T-Ruhe 11°, im Stand waren es 23°).
HALTUNG = {"clavicle_l": (-6.0, -28.0), "clavicle_r": (-6.0, -28.0), "neck_01": (None, 12.0)}
# Armgesten gedämpft (Anteil der Abweichung vom Mittel, der bleibt): CMU 18_08 erklärt mit weit ausladenden Gesten,
# im Spiel standen redende Mägde mit ausgebreiteten Armen da (Rückmeldung 12.12.2026)
DAEMPFUNG = {"Idle_Talking": 0.5, "Sitting_Talking": 0.6}
# Blick (Rückmeldung 12.12.2026, "komische Haltung"): Die Aufnahmen senkten den Kopf um 15–20° (Blick auf den Boden);
# die mittlere Neigung des Gesichts wird auf diese Grad unter die Waagerechte gelegt. Hocken und Aufheben schauen auf
# die Arbeit und bleiben.
KOPF_NEIGUNG = {"Idle": 3.0, "Idle_Ruecken": 3.0, "Idle_Verschraenkt": 3.0, "Idle_Hueften": 3.0, "Idle_Alt": 10.0, "Idle_Muede": 14.0, "Idle_Moench": 12.0, "Idle_Talking": 3.0, "Sitting_Idle": 4.0, "Sitting_Talking": 3.0, "Walk": 7.0,
                "Jog_Fwd": 8.0, "Sprint": 9.0}
# Arme im Stehen: In der Aufnahme hingen sie durchgestreckt und eng am Körper (Ellbogen 4°, Strammstehen); locker
# hängen sie etwas abgespreizt mit leicht gebeugtem Ellbogen. (Abspreizen, nach vorn, Ellbogen) in Grad, im Mittel.
# Mit Standbein je Seite verschieden (ARM_STANDBEIN).
ARM_HALTUNG = {"Idle": (6.0, -1.0, 9.0), "Idle_Muede": (4.0, 3.0, 8.0)}
# Rumpf (Rückmeldung 12.12.2026, "so steht doch kein Mensch"): Die Wirbel des Ziels liegen anatomisch anders als die
# der Aufnahme (das unterste Glied zeigt in Ruhe 14,5° nach vorn, in der Aufnahme 7° zurück); die Übertragung nach
# Richtungen bog den Rücken darum ins Hohlkreuz, Brust heraus, Gesäß hinaus. Becken und Wirbel bekommen im Mittel
# die Ruhelage des Körpers (aufrecht), nur um diese Grad als Ganzes nach vorn geneigt; die Bewegung um das Mittel
# (Atmen, Wiegen, Drehen beim Gehen) bleibt. Sitzen, Hocken und Aufheben behalten ihren Rumpf.
RUMPF_NEIGUNG = {"Idle": 1.0, "Idle_Ruecken": 0.0, "Idle_Verschraenkt": 0.0, "Idle_Hueften": 0.0, "Idle_Alt": 7.0, "Idle_Muede": 4.0, "Idle_Moench": 3.0,
                 "Idle_Talking": 2.0, "Walk": 4.0, "Jog_Fwd": 8.0, "Sprint": 12.0}
# Anteil der mittleren seitlichen Neigung von Becken und Wirbeln aus der Aufnahme, der bleibt (0: aufrecht wie die
# Ruhelage). Mit Standbein (STANDBEIN_SCHICHT) 0: die Schicht legt Becken und Rumpf selbst.
RUMPF_SEITE = {"Idle_Ruecken": 1.0, "Idle_Verschraenkt": 1.0,
               "Idle_Hueften": 1.0, "Idle_Alt": 1.0, "Idle_Muede": 1.0, "Idle_Moench": 1.0}
# Lot im Stehen (Rückmeldung 12.12.2026, "springen die grad Ski?"): In allen Standaufnahmen stand der Körper als Ganzes
# nach vorn gekippt (Unterschienbein 5–13° vor der Senkrechten, Kopf 9–11 cm vor dem Sprunggelenk). Beim entspannten
# Stehen fällt das Lot vom Ohr wenige Zentimeter vor den Knöchel. Alles oberhalb der Füße wird darum um die Mitte der
# Sprunggelenke zurückgedreht, bis der Kopf im Mittel so viele Meter vor ihr steht; die Füße bleiben flach am Boden.
# Gemessen am Quaternius-Skelett: Die Körper im Spiel (MakeHuman-Wirbel und -Hals) tragen den Kopf bei gleichen
# Drehungen rund 3 cm weiter vorn (tests/_p1_lot.gd), dort landet er also bei etwa 3 cm.
LOT_KOPF = {"Idle": 0.0, "Idle_Ruecken": 0.0, "Idle_Verschraenkt": 0.0, "Idle_Hueften": 0.0, "Idle_Alt": 0.03, "Idle_Muede": 0.02, "Idle_Moench": 0.01, "Idle_Talking": 0.02}
# Knie im Stehen: Die Aufnahmen standen mit gebeugten Knien (Unterschenkel bis 15° vor, Knie 6–22° gebeugt), das sah
# mit dem vorgekippten Körper nach Skispringer aus. Entspannt sind die Knie fast gestreckt; die mittlere Beugung beider
# Knie wird auf höchstens diese Grad gebracht (die Bewegung um das Mittel bleibt). Mit Standbein legt die Schicht die
# Beine (STANDBEIN_SCHICHT).
KNIE_STEHEN = {"Idle": 3.0, "Idle_Ruecken": 3.0, "Idle_Verschraenkt": 3.0, "Idle_Hueften": 3.0, "Idle_Alt": 8.0,
               "Idle_Muede": 5.0, "Idle_Moench": 3.0, "Idle_Talking": 3.0}
# Gewicht auf einem Bein (Rückmeldung 12.12.2026: "zu statisch und symmetrisch"). Niemand steht lange gleich auf
# beiden Beinen. Eine Schicht über einer ruhigen Aufnahme legt die Haltung als Ganzes um, Glied für Glied abhängig:
#  - das Becken rückt seitlich über den Fuß des Standbeins (Anteil `verlagern` des Fußabstands) und kippt auf der
#    Spielbeinseite ab (`kipp` Grad), die Hüfte des Spielbeins dreht etwas vor (`dreh`);
#  - das Standbein steht fast gestreckt (Knie `knie` Grad), sein Fuß um `ein` Meter zur Mitte unter den Körper gerückt;
#    das Becken senkt sich, bis es passt;
#    das Spielbein setzt den Fuß um `vor`/`aus` Meter nach vorn und außen, um `fuss` Grad auswärts gedreht, und beugt
#    das Knie, so weit es dann muss (Knie etwas einwärts);
#  - die Lendenwirbel biegen gegen das Becken zurück: der Brustkorb kippt um den Anteil `gegen` der Beckenneigung zur
#    anderen Seite (Schulter über dem Standbein tiefer), dreht um `gegen_dreh` der Beckendrehung zurück;
#  - Hals zum Teil (`hals`), Kopf ganz aufgerichtet (der Blick bleibt waagerecht);
#  - die Arme hängen danach lotrecht (ARM_HALTUNG je Seite), verschränkte und auf dem Rücken gehaltene folgen dem
#    Brustkorb; die Finger je Hand etwas anders gebeugt (FINGER_FAKTOR).
# "Links"/"Rechts": Standbein der Figur. basis: Name der Aufnahme, deren übrige Einstellungen gelten.
# Gemessen beim entspannten Stehen: Becken 4–8° gekippt, Schulterlinie 2–5° gegenläufig, Spielbeinknie 10–25°.
_LOCKER = dict(kipp=7.0, dreh=5.0, verlagern=0.9, ein=0.035, knie=2.0, vor=0.10, aus=0.0, fuss=12.0, gegen=0.6,
               gegen_dreh=0.5, hals=0.4)
_SEIT = dict(kipp=5.5, dreh=2.0, verlagern=0.9, ein=0.03, knie=2.0, vor=0.03, aus=0.08, fuss=16.0, gegen=0.5,
             gegen_dreh=0.3, hals=0.4)
_RUECKEN = dict(kipp=6.0, dreh=4.0, verlagern=0.85, ein=0.03, knie=2.0, vor=0.08, aus=0.01, fuss=12.0, gegen=0.6,
                gegen_dreh=0.5, hals=0.4)
_VERSCHR = dict(kipp=6.0, dreh=3.0, verlagern=0.85, ein=0.03, knie=2.0, vor=0.06, aus=0.03, fuss=14.0, gegen=0.6,
                gegen_dreh=0.4, hals=0.4)
_HUEFTEN = dict(kipp=7.0, dreh=4.0, verlagern=0.9, ein=0.02, knie=2.0, vor=0.09, aus=0.05, fuss=16.0, gegen=0.6,
                gegen_dreh=0.5, hals=0.4)
STANDBEIN_SCHICHT = {}
for _name, _basis, _werte in (("Idle_%s", "Idle", _LOCKER), ("Idle_%s_Seit", "Idle", _SEIT),
                              ("Idle_Ruecken_%s", "Idle_Ruecken", _RUECKEN),
                              ("Idle_Verschraenkt_%s", "Idle_Verschraenkt", _VERSCHR),
                              ("Idle_Hueften_%s", "Idle_Hueften", _HUEFTEN)):
    for _seite, _wort in (("l", "Links"), ("r", "Rechts")):
        STANDBEIN_SCHICHT[_name % _wort] = dict(_werte, seite=_seite, basis=_basis)
# Arme beim Standbein: (Abspreizen, nach vorn, Ellbogen) je Seite "stand"/"spiel"; der Arm über dem Standbein hängt
# gerader und etwas zurück, der andere etwas vor und mehr gebeugt.
ARM_STANDBEIN = {"Idle": {"stand": (5.0, -3.0, 7.0), "spiel": (8.0, 4.0, 17.0)},
                 "Idle_Seit": {"stand": (6.0, -1.0, 9.0), "spiel": (9.0, 2.0, 13.0)}}
# Fingerbeugung je Hand (Faktor auf FINGER_BEUGUNG): "stand", "spiel"
FINGER_STANDBEIN = {"stand": 1.2, "spiel": 0.85}
RUMPF_KNOCHEN = ("pelvis", "spine_01", "spine_02", "spine_03")
ARM_KNOCHEN = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
# Finger einer locker hängenden Hand: Beugung je Glied (Grundgelenk, Mittelgelenk, Endgelenk) in Grad, vom
# Zeigefinger zum kleinen Finger zunehmend. Die Achse kommt aus der Quaternius-Faust (je Glied rund 78°; ein fester
# Anteil davon, wie bis 12.12.2026, krümmte jedes Glied gleich stark und gab Krallenhände).
FINGER_BEUGUNG = {"index": (10.0, 14.0, 8.0), "middle": (13.0, 18.0, 10.0), "ring": (16.0, 22.0, 12.0),
                  "pinky": (20.0, 26.0, 14.0), "thumb": (4.0, 8.0, 10.0)}
# Der Daumen der T-Haltung ist weit abgespreizt; locker liegt er näher am Zeigefinger (Grad zum Zeigefinger hin)
DAUMEN_ANLEGEN = 22.0
BILDRATE = 30.0


# ---------- Holen ----------

class _FernDatei(io.RawIOBase):
    """Datei im Netz, gelesen über Range-Anfragen (für zipfile)."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60)
        self.groesse = int(r.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, o, w=0):
        self.pos = o if w == 0 else (self.pos + o if w == 1 else self.groesse + o)
        return self.pos

    def tell(self):
        return self.pos

    def readinto(self, b):
        n = min(len(b), self.groesse - self.pos)
        if n <= 0:
            return 0
        anf = urllib.request.Request(self.url, headers={"Range": "bytes=%d-%d" % (self.pos, self.pos + n - 1)})
        d = urllib.request.urlopen(anf, timeout=120).read()
        b[:len(d)] = d
        self.pos += len(d)
        return len(d)


_zip = None


def hole_100style(name):
    """Datei aus der 100STYLE-Zip (aus dem Lager, sonst aus dem Netz)."""
    global _zip
    ziel = LAGER / "100STYLE" / name
    if not ziel.exists():
        if _zip is None:
            _zip = zipfile.ZipFile(io.BufferedReader(_FernDatei(STYLE_ZIP), 1 << 20))
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_bytes(_zip.read("100STYLE/" + name))
        print("  geholt:", name)
    return ziel


def hole_cmu(name):
    """Datei der CMU-Datenbank, z. B. „35/35.asf“ (aus dem Lager, sonst aus dem Netz)."""
    ziel = LAGER / "cmu" / name
    if not ziel.exists():
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_bytes(urllib.request.urlopen(CMU + name, timeout=120).read())
        print("  geholt:", name)
    return ziel


def schnitte():
    """Gültige Bildbereiche je Stil und Art (Frame_Cuts.csv): {(Stil, Kürzel): (Anfang, Ende)}."""
    erg = {}
    with open(hole_100style("Frame_Cuts.csv"), encoding="utf-8") as f:
        for z in csv.DictReader(f):
            for k in ("BR", "BW", "FR", "FW", "ID", "SR", "SW", "TR1", "TR2", "TR3"):
                a, e = z.get(k + "_START", "N/A"), z.get(k + "_STOP", "N/A")
                if a not in ("N/A", "", None):
                    erg[(z["STYLE_NAME"], k)] = (int(a), int(e))
    return erg


def lade(quelle):
    """Aufnahme und gültiger Bildbereich zu „100style:…“ oder „cmu:…“."""
    art, name = quelle.split(":", 1)
    teil = None
    if "@" in name:
        name, t = name.split("@")
        teil = tuple(float(x) for x in t.split("-"))
    if art == "100style":
        a = Bvh(hole_100style(name))
        stil, kurz = name.split("/")[0], name.rsplit("_", 1)[1][:-4]
        von, bis = schnitte().get((stil, kurz), (0, a.bilder))
    else:
        person = name.split("_")[0]
        a = AsfAmc(hole_cmu("%s/%s.asf" % (person, person)), hole_cmu("%s/%s.amc" % (person, name)))
        von, bis = 0, a.bilder
    a.art = art
    if teil is not None:
        von, bis = max(von, von + int(round(teil[0] / a.dt))), min(bis, von + int(round(teil[1] / a.dt)))
    return a, von, bis


# ---------- Aufnahmen ----------
# Gemeinsame Form: namen, eltern (Index, -1 für die Wurzel), ruhe (Lagen in T-Haltung, Meter), dt, bilder, und
# welt(von, bis) → Weltdrehungen (F, n, 3, 3) und Lagen (F, n, 3); in Ruhe sind alle Drehungen die Einheit, ein
# Gelenk dreht den Abschnitt zu seinen Kindern. Y oben, links +X, vorn +Z.

class Bvh:
    def __init__(self, pfad):
        self.namen, self.eltern, offset, self.kanaele = [], [], [], []
        stapel, kanal = [], 0
        zeilen = Path(pfad).read_text().split("\n")
        i = 0
        while i < len(zeilen):
            t = zeilen[i].split()
            i += 1
            if not t:
                continue
            if t[0] in ("ROOT", "JOINT") or (t[0] == "End" and t[1] == "Site"):
                name = t[1] if t[0] != "End" else self.namen[stapel[-1]] + "_Ende"
                self.namen.append(name)
                self.eltern.append(stapel[-1] if stapel else -1)
                offset.append(np.zeros(3))
                self.kanaele.append((kanal, []))
                stapel.append(len(self.namen) - 1)
            elif t[0] == "OFFSET":
                offset[stapel[-1]] = np.array([float(x) for x in t[1:4]]) * 0.01
            elif t[0] == "CHANNELS":
                self.kanaele[stapel[-1]] = (kanal, t[2:])
                kanal += int(t[1])
            elif t[0] == "}":
                stapel.pop()
            elif t[0] == "MOTION":
                break
        self.bilder = int(zeilen[i].split()[1])
        self.dt = float(zeilen[i + 1].split()[2])
        daten = np.loadtxt(zeilen[i + 2:i + 2 + self.bilder], dtype=np.float64)
        self.daten = daten.reshape(self.bilder, -1)
        self.offset = np.array(offset)
        self.index = {n: k for k, n in enumerate(self.namen)}
        self.ruhe = np.zeros((len(self.namen), 3))
        for j, p in enumerate(self.eltern):
            self.ruhe[j] = self.offset[j] + (self.ruhe[p] if p >= 0 else 0)

    def welt(self, von=0, bis=None):
        d = self.daten[von:bis]
        f, n = len(d), len(self.namen)
        dreh = np.zeros((f, n, 3, 3))
        lage = np.zeros((f, n, 3))
        for j in range(n):
            k0, art = self.kanaele[j]
            lokal = np.tile(np.eye(3), (f, 1, 1))
            versatz = np.tile(self.offset[j], (f, 1))
            winkel, achsen = [], ""
            for c, a in enumerate(art):
                if a.endswith("rotation"):
                    winkel.append(d[:, k0 + c])
                    achsen += a[0].upper()
                else:
                    versatz[:, "XYZ".index(a[0].upper())] = d[:, k0 + c] * 0.01
            if achsen:
                lokal = Rotation.from_euler(achsen, np.stack(winkel, 1), degrees=True).as_matrix()
            p = self.eltern[j]
            if p < 0:
                dreh[:, j], lage[:, j] = lokal, versatz
            else:
                dreh[:, j] = dreh[:, p] @ lokal
                lage[:, j] = lage[:, p] + np.einsum("fij,fj->fi", dreh[:, p], versatz)
        return dreh, lage


class AsfAmc:
    """CMU-Aufnahme: Skelett (.asf) und Bewegung (.amc, 120 Bilder/s). Ein Knochen der ASF wird hier zum Gelenk an
    seinem Anfang (Ende des Elternknochens); Blattknochen bekommen ein Gelenk „<name>_Ende“ an ihrem Ende."""

    def __init__(self, asf, amc):
        zeilen = Path(asf).read_text().split("\n")
        mass = 1.0
        knochen, glieder, abschnitt, b = {}, [], "", None
        for z in zeilen:
            t = z.split()
            if not t or t[0].startswith("#"):
                continue
            if t[0].startswith(":"):
                abschnitt = t[0]
                continue
            if abschnitt == ":units" and t[0] == "length":
                mass = 0.0254 / float(t[1])   # Längen in Zoll · Faktor
            elif abschnitt == ":bonedata":
                if t[0] == "begin":
                    b = {"dof": []}
                elif t[0] == "end":
                    knochen[b["name"]] = b
                elif t[0] == "name":
                    b["name"] = t[1]
                elif t[0] == "direction":
                    b["richtung"] = np.array([float(x) for x in t[1:4]])
                elif t[0] == "length":
                    b["laenge"] = float(t[1])
                elif t[0] == "axis":
                    b["achse"] = Rotation.from_euler("xyz", [float(x) for x in t[1:4]], degrees=True).as_matrix()
                elif t[0] == "dof":
                    b["dof"] = t[1:]
            elif abschnitt == ":hierarchy" and t[0] not in ("begin", "end"):
                for k in t[1:]:
                    glieder.append((t[0], k))
        self.mass = mass
        # Gelenke: Wurzel, dann jeder Knochen (an seinem Anfang), Blätter mit Endgelenk
        self.namen, self.eltern, self.ruhe = ["root"], [-1], [np.zeros(3)]
        self.knochen = knochen
        kinder = {}
        for e, k in glieder:
            kinder.setdefault(e, []).append(k)
        ende = {"root": np.zeros(3)}
        stapel = [("root", 0)]
        self.knochen_von = [None]   # Gelenk → Knochenname (dessen Drehung)
        self.vater_knochen = {}
        while stapel:
            e, ei = stapel.pop()
            for k in kinder.get(e, []):
                b = knochen[k]
                self.namen.append(k)
                self.eltern.append(ei)
                self.ruhe.append(ende[e].copy())
                self.knochen_von.append(k)
                self.vater_knochen[k] = e
                ende[k] = ende[e] + b["richtung"] * b["laenge"] * mass
                ki = len(self.namen) - 1
                if k in kinder:
                    stapel.append((k, ki))
                else:
                    self.namen.append(k + "_Ende")
                    self.eltern.append(ki)
                    self.ruhe.append(ende[k].copy())
                    self.knochen_von.append(None)
        self.ruhe = np.array(self.ruhe)
        self.index = {n: i for i, n in enumerate(self.namen)}
        # Bewegung
        bilder, akt = [], None
        for z in Path(amc).read_text().split("\n"):
            t = z.split()
            if not t or t[0].startswith(("#", ":")):
                continue
            if len(t) == 1 and t[0].isdigit():
                akt = {}
                bilder.append(akt)
            elif akt is not None:
                akt[t[0]] = [float(x) for x in t[1:]]
        self.amc = bilder
        self.bilder = len(bilder)
        self.dt = 1.0 / 120.0

    def welt(self, von=0, bis=None):
        bl = self.amc[von:bis]
        f = len(bl)
        n = len(self.namen)
        dreh = np.zeros((f, n, 3, 3))
        lage = np.zeros((f, n, 3))
        wurzel = np.array([b["root"] for b in bl])
        lage[:, 0] = wurzel[:, :3] * self.mass
        dreh[:, 0] = Rotation.from_euler("xyz", wurzel[:, 3:6], degrees=True).as_matrix()
        knochen_dreh = {"root": dreh[:, 0]}
        knochen_ende = {"root": lage[:, 0]}
        for j in range(1, n):
            k = self.knochen_von[j]
            p = self.eltern[j]
            if k is None:   # Endgelenk
                b = self.knochen[self.namen[p]]
                dreh[:, j] = dreh[:, p]
                lage[:, j] = lage[:, p] + np.einsum("fij,j->fi", dreh[:, p], b["richtung"] * b["laenge"] * self.mass)
                continue
            b = self.knochen[k]
            werte = np.zeros((f, 3))
            if b["dof"]:
                roh = np.array([bb.get(k, [0.0] * len(b["dof"])) for bb in bl])
                for c, d in enumerate(b["dof"]):
                    werte[:, "xyz".index(d[1])] = roh[:, c]
            m = Rotation.from_euler("xyz", werte, degrees=True).as_matrix()
            c = b["achse"]
            vater = self.vater_knochen[k]
            dreh[:, j] = knochen_dreh[vater] @ c @ m @ c.T
            lage[:, j] = knochen_ende[vater]
            knochen_dreh[k] = dreh[:, j]
            knochen_ende[k] = lage[:, j] + np.einsum("fij,j->fi", dreh[:, j], b["richtung"] * b["laenge"] * self.mass)
        return dreh, lage


# ---------- glb ----------

def lies_glb(pfad):
    roh = Path(pfad).read_bytes()
    lj = struct.unpack("<I", roh[12:16])[0]
    g = json.loads(roh[20:20 + lj])
    lb = struct.unpack("<I", roh[20 + lj:24 + lj])[0]
    return g, roh[28 + lj:28 + lj + lb]


def accessor(g, bin_, i):
    a = g["accessors"][i]
    bv = g["bufferViews"][a["bufferView"]]
    n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    return np.frombuffer(bin_, np.float32, a["count"] * n, off).reshape(a["count"], n)


class Ziel:
    """Das Skelett der Figuren aus animationen.glb: Knotenbaum, Ruhelagen, entspannte Finger aus Idle."""

    def __init__(self):
        self.g, self.bin = lies_glb(SKELETT_GLB)
        nodes = self.g["nodes"]
        self.gelenke = list(self.g["skins"][0]["joints"])
        self.name = {i: nodes[i]["name"] for i in range(len(nodes))}
        self.knoten = {nodes[i]["name"]: i for i in range(len(nodes))}
        self.eltern = {}
        for i, n in enumerate(nodes):
            for c in n.get("children", []):
                self.eltern[c] = i
        self.r_lokal, self.t_lokal = {}, {}
        for i, n in enumerate(nodes):
            self.r_lokal[i] = Rotation.from_quat(n.get("rotation", [0, 0, 0, 1])).as_matrix()
            self.t_lokal[i] = np.array(n.get("translation", [0, 0, 0]), dtype=np.float64)
        self.r_welt, self.t_welt = {}, {}
        for i in range(len(nodes)):
            self._welt(i)
        # Finger: T-Haltung (gestreckt), um FINGER_BEUGUNG gebeugt; Beugeachse aus dem ersten Bild der Quaternius-Ruhe
        # (Faust)
        self.finger = {}
        idle = next(a for a in self.g["animations"] if a["name"] == "Idle_Loop")
        for ch in idle["channels"]:
            if ch["target"]["path"] != "rotation":
                continue
            nm = self.name[ch["target"]["node"]]
            if any(nm.startswith(f) for f in ("thumb", "index", "middle", "ring", "pinky")):
                q = accessor(self.g, self.bin, idle["samplers"][ch["sampler"]]["output"])[0]
                j = ch["target"]["node"]
                glied = int(nm.split("_")[1]) - 1
                if glied > 2:
                    continue
                faust = (Rotation.from_matrix(self.r_lokal[j]).inv() * Rotation.from_quat(q)).as_rotvec()
                achse = faust / max(np.linalg.norm(faust), 1e-9)
                winkel = np.radians(FINGER_BEUGUNG[nm.split("_")[0]][glied])
                ruhe = self.r_lokal[j]
                if nm.startswith("thumb_01"):
                    s_ = nm[-1]
                    daumen = self.t_welt[self.knoten["thumb_02_" + s_]] - self.t_welt[j]
                    zeige = self.t_welt[self.knoten["index_02_" + s_]] - self.t_welt[self.knoten["index_01_" + s_]]
                    ach = np.cross(daumen, zeige)
                    ach /= np.linalg.norm(ach)
                    anlegen = Rotation.from_rotvec(ach * np.radians(DAUMEN_ANLEGEN)).as_matrix()
                    ruhe = self.r_welt[self.eltern[j]].T @ anlegen @ self.r_welt[j]
                self.finger[j] = ruhe @ Rotation.from_rotvec(achse * winkel).as_matrix()
        # Reihenfolge Eltern vor Kindern
        self.ordnung = sorted(self.gelenke, key=self._tiefe)

    def _welt(self, i):
        if i in self.r_welt:
            return
        p = self.eltern.get(i)
        if p is None:
            self.r_welt[i], self.t_welt[i] = self.r_lokal[i], self.t_lokal[i]
        else:
            self._welt(p)
            self.r_welt[i] = self.r_welt[p] @ self.r_lokal[i]
            self.t_welt[i] = self.t_welt[p] + self.r_welt[p] @ self.t_lokal[i]

    def _tiefe(self, i):
        t = 0
        while i in self.eltern:
            i = self.eltern[i]
            t += 1
        return t

    def lage(self, name):
        return self.t_welt[self.knoten[name]]


def kleinste_drehung(a, b):
    """Drehmatrix, die die Richtung a auf b legt."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3)
    return Rotation.from_rotvec(v / np.linalg.norm(v) * np.arctan2(np.linalg.norm(v), c)).as_matrix()


def dreh_y(winkel):
    return Rotation.from_euler("y", winkel).as_matrix()


# ---------- Ausschnitt suchen ----------

def q(auf, ziel_knochen):
    """Index des Quellgelenks zu einem Zielknochen."""
    return auf.index[ZUORDNUNG[auf.art][ziel_knochen]]


def blick(auf, dreh):
    """Blickrichtung (Gierwinkel) des Beckens je Bild."""
    z = dreh[:, q(auf, "pelvis")] @ np.array([0.0, 0.0, 1.0])
    return np.arctan2(z[:, 0], z[:, 2])


def huefmitte(auf, lage):
    return (lage[:, q(auf, "thigh_l")] + lage[:, q(auf, "thigh_r")]) / 2.0


def nahtfehler(auf, dreh, lage, a, e):
    """Wie verschieden zwei Bilder sind: Drehungen der zugeordneten Gelenke gegen ihr Elterngelenk (beim Becken nur
    Neigung, ohne Gier) und Beckenhöhe."""
    fehler = 0.0
    for zn, qn in ZUORDNUNG[auf.art].items():
        j = auf.index[qn]
        p = auf.eltern[j]
        if p < 0:
            ya = Rotation.from_matrix(dreh[a, j]).as_euler("YXZ")
            ye = Rotation.from_matrix(dreh[e, j]).as_euler("YXZ")
            fehler += float(np.abs(ya[1:] - ye[1:]).sum())
        else:
            ra = Rotation.from_matrix(dreh[a, p].T @ dreh[a, j])
            re = Rotation.from_matrix(dreh[e, p].T @ dreh[e, j])
            fehler += float((ra.inv() * re).magnitude())
    h = huefmitte(auf, lage)
    return fehler + 10.0 * abs(h[a, 1] - h[e, 1])


def aufsetzer(auf, lage):
    """Bilder, in denen der linke Fuß aufsetzt."""
    fuss = lage[:, q(auf, "foot_l")]
    h = fuss[:, 1] - np.percentile(fuss[:, 1], 2)
    erg, oben = [], False
    for f in range(len(h)):
        if h[f] > 0.06:
            oben = True
        elif oben and h[f] < 0.02:
            erg.append(f)
            oben = False
    return erg


def doppelschritte(auf, dreh, lage):
    """Alle Doppelschritte: (Anfang, Ende, Tempo, seitliche Abweichung der Mitte, Drehung des Blicks)."""
    huefte = huefmitte(auf, lage)
    gier = np.unwrap(blick(auf, dreh))
    erg = []
    au = aufsetzer(auf, lage)
    for a, e in zip(au, au[1:]):
        dauer = (e - a) * auf.dt
        weg = huefte[e, [0, 2]] - huefte[a, [0, 2]]
        if not 0.5 < dauer < 2.0 or np.linalg.norm(weg) < 0.3:
            continue
        mitte = huefte[(a + e) // 2, [0, 2]] - huefte[a, [0, 2]]
        r = weg / np.linalg.norm(weg)
        erg.append((a, e, np.linalg.norm(weg) / dauer, abs(r[0] * mitte[1] - r[1] * mitte[0]), abs(gier[e] - gier[a])))
    return erg


def suche_doppelschritt(auf, dreh, lage):
    """Bester gerader Doppelschritt: Tempo nahe dem Mittel der geraden, dann kleinster Nahtfehler. Gibt es keinen
    ganzen zwischen zwei Aufsetzern (kurze Aufnahmen, Rennen), dann das Paar möglichst gleicher Haltungen im Abstand
    eines Zyklus (0,45 bis 1,4 s) mit geradem Weg."""
    gerade = [k for k in doppelschritte(auf, dreh, lage) if k[3] < 0.05 and k[4] < np.radians(8)]
    if gerade:
        mittel = np.median([k[2] for k in gerade])
        passend = [k for k in gerade if abs(k[2] - mittel) < 0.12 * mittel]
        beste = min(passend, key=lambda k: nahtfehler(auf, dreh, lage, k[0], k[1]) + 3.0 * k[4])
        return beste[0], beste[1], len(passend)
    huefte = huefmitte(auf, lage)
    gier = np.unwrap(blick(auf, dreh))
    beste, wert = None, 1e9
    for a in range(0, len(huefte)):
        for e in range(a + int(0.45 / auf.dt), min(a + int(1.4 / auf.dt), len(huefte))):
            weg = huefte[e, [0, 2]] - huefte[a, [0, 2]]
            if np.linalg.norm(weg) < 0.3 or abs(gier[e] - gier[a]) > np.radians(8):
                continue
            w = nahtfehler(auf, dreh, lage, a, e)
            if w < wert:
                beste, wert = (a, e), w
    if beste is None:
        sys.exit("kein gerader Doppelschritt gefunden")
    print("  (Zyklus aus gleichen Haltungen, Nahtfehler %.2f)" % wert)
    return beste[0], beste[1], 1


def suche_ruhefenster(auf, dreh, lage, laenge):
    huefte = huefmitte(auf, lage)
    n_min, n_max = (int(x / auf.dt) for x in laenge)
    schritt = max(1, int(0.25 / auf.dt))
    beste, wert = None, 1e9
    for a in range(0, len(huefte) - n_min, schritt):
        for e in range(a + n_min, min(a + n_max, len(huefte) - 1), schritt):
            weg = np.ptp(huefte[a:e, [0, 2]], axis=0).max()
            if weg > 0.25:   # Schritte zur Seite: nicht als Ruhe
                continue
            w = nahtfehler(auf, dreh, lage, a, e) + 2.0 * weg
            if w < wert:
                beste, wert = (a, e), w
    if beste is None:
        sys.exit("kein Ruhefenster gefunden")
    return beste


def pruefe_zyklus(auf, lage, a, e):
    """Jeder Fuß hebt sich im Zyklus genau einmal (sonst sind es zwei Doppelschritte, etwa bei falscher Bildrate:
    Proband 141/143 der CMU-Liste ist mit 120 Bildern/s angegeben, läuft dann aber mit 5,7 Schritten/s)."""
    for s in ("foot_l", "foot_r"):
        h = lage[a:e + 1, q(auf, s), 1]
        h = h - h.min()
        oben = h > 0.5 * h.max()
        # Anstiege über die halbe Hubhöhe, über die Naht hinweg (zyklisch)
        anstiege = int(np.sum(oben & ~np.roll(oben, 1)))
        if anstiege != 1:
            sys.exit("Zyklus %d–%d: %s hebt sich %d-mal (erwartet einmal)" % (a, e, s, anstiege))


# ---------- Übertragen ----------

def uebertrage(ziel, auf, dreh, lage, a, e, art, sitz=False, daempfung=None, kopf_neigung=None, arm_haltung=None,
               rumpf_neigung=None, rumpf_seite=0.0, lot_kopf=None, knie=None, schicht=None, finger_faktor=None):
    """Lokale Drehungen aller Gelenke und Beckenlage je Bild (Bilder a..e des Ausschnitts, auf BILDRATE)."""
    zuo = ZUORDNUNG[auf.art]
    schritt = max(1, int(round(1.0 / (BILDRATE * auf.dt))))
    bilder = list(range(a, e, schritt)) + [e]
    zeiten = (np.array(bilder) - a) * auf.dt
    hm = huefmitte(auf, lage)
    if art == "gang":
        weg = hm[e] - hm[a]
        gier = np.arctan2(weg[0], weg[2])
        anteil = (zeiten / zeiten[-1])[:, None]
        bahn = hm[a] + anteil * np.array([weg[0], 0.0, weg[2]])
        tempo = float(np.linalg.norm(weg[[0, 2]]) / zeiten[-1])
    else:
        gier = float(np.angle(np.exp(1j * blick(auf, dreh[a:e])).mean()))
        m = hm[a:e].mean(0)
        bahn = np.tile([m[0], 0.0, m[2]], (len(bilder), 1))
        tempo = 0.0
    ausrichten = dreh_y(-gier)
    s_dreh = np.einsum("ij,fnjk->fnik", ausrichten, dreh[bilder])
    s_huefte = (hm[bilder] - bahn) @ ausrichten.T

    # Beinlängen: Verhältnis Ziel / Quelle
    rq = auf.ruhe
    lq = (np.linalg.norm(rq[q(auf, "calf_l")] - rq[q(auf, "thigh_l")])
          + np.linalg.norm(rq[q(auf, "foot_l")] - rq[q(auf, "calf_l")]))
    lz = (np.linalg.norm(ziel.lage("calf_l") - ziel.lage("thigh_l"))
          + np.linalg.norm(ziel.lage("foot_l") - ziel.lage("calf_l")))
    k = lz / lq

    # Ausgleichsdrehung A je Zielknochen
    ausgleich = {}
    for zn, kind_z in RICHTUNG_ZIEL.items():
        dz = ziel.lage(kind_z) - ziel.lage(zn)
        dq = rq[auf.index[RICHTUNG_QUELLE[auf.art][zn]]] - rq[q(auf, zn)]
        ausgleich[zn] = kleinste_drehung(dz, dq)

    pelvis = ziel.knoten["pelvis"]
    mitte_z = (ziel.lage("thigh_l") + ziel.lage("thigh_r")) / 2.0
    h_lokal = ziel.r_welt[pelvis].T @ (mitte_z - ziel.t_welt[pelvis])
    wurzel = ziel.eltern[pelvis]
    f = len(bilder)
    lokal = {}
    welt = {}
    arm_oben, arm_korr = {}, {}
    schicht_dreh, kumuliert, becken_alt = schicht_drehungen(ziel, schicht), {}, None
    for j in ziel.ordnung:
        nm = ziel.name[j]
        p = ziel.eltern.get(j)
        eltern_welt = welt[p] if p in welt else np.tile(ziel.r_welt[p], (f, 1, 1))
        if nm in zuo:
            g = s_dreh[:, auf.index[zuo[nm]]] @ ausgleich.get(nm, np.eye(3)) @ ziel.r_welt[j]
            if rumpf_neigung is not None and nm in RUMPF_KNOCHEN:
                mitte = Rotation.from_matrix(g).mean()
                ruhe = Rotation.from_matrix(ziel.r_welt[j])
                # die mittlere Drehung um die Senkrechte (Blickrichtung der Aufnahme) bleibt, sonst verdrehte sich der
                # Rumpf gegen die Beine
                v = (mitte * ruhe.inv()).apply([0.0, 0.0, 1.0])
                gier = np.arctan2(v[0], v[2])
                # seitliche Neigung im Mittel (um die Blickachse), davon bleibt der Anteil rumpf_seite
                o = (Rotation.from_rotvec([0.0, -gier, 0.0]) * mitte * ruhe.inv()).apply([0.0, 1.0, 0.0])
                seite = np.arctan2(-o[0], o[1]) * rumpf_seite
                soll = (Rotation.from_rotvec([0.0, gier, 0.0]) * Rotation.from_rotvec([0.0, 0.0, seite]) *
                        Rotation.from_rotvec([np.radians(rumpf_neigung), 0.0, 0.0]) * ruhe)
                g = np.einsum("ij,fjk->fik", (soll * mitte.inv()).as_matrix(), g)
            if nm in HALTUNG:
                g = haltung_ausgleichen(ziel, nm, g)
            if nm == "Head" and kopf_neigung is not None:
                g = kopf_ausgleichen(ziel, g, kopf_neigung)
            if schicht is not None:
                if nm == "pelvis":
                    becken_alt = g
                c = schicht_dreh.get(j, np.eye(3)) @ kumuliert.get(p, np.eye(3))
                if nm.startswith("thigh"):
                    c = np.eye(3)            # die Beine legt standbein_legen
                kumuliert[j] = c
                g = np.einsum("ij,fjk->fik", c, g)
                if nm == "neck_01":
                    g = seitlich_aufrichten(ziel.r_welt[j], g, schicht["hals"])
                elif nm == "Head":
                    g = seitlich_aufrichten(ziel.r_welt[j], g, 0.0)
            if arm_haltung is not None and nm in ARM_KNOCHEN:
                seite = nm[-1]
                ah = arm_haltung[seite] if isinstance(arm_haltung, dict) else arm_haltung
                if nm.startswith("upperarm"):
                    g, _ = arm_ausgleichen(ziel, nm, g, ah, None)
                    arm_oben[seite] = g
                elif nm.startswith("lowerarm"):
                    g, arm_korr[seite] = arm_ausgleichen(ziel, nm, g, ah, arm_oben[seite])
                else:
                    g = arm_korr[seite] @ g          # die Hand folgt der Elle
                    # Unterarm um seine Achse drehen, bis die Handfläche zum Oberschenkel zeigt (Daumen vorn); in der
                    # Aufnahme hing er einwärts gedreht, man sah von vorn auf die Handrücken
                    ja = ziel.knoten["lowerarm_" + seite]
                    achse = np.einsum("fij,j->fi", welt[ja], ziel.r_welt[ja].T @ (ziel.t_welt[j] - ziel.t_welt[ja])).mean(0)
                    achse /= np.linalg.norm(achse)
                    quer_r = ziel.r_welt[j].T @ (ziel.t_welt[ziel.knoten["index_01_" + seite]]
                                                 - ziel.t_welt[ziel.knoten["pinky_01_" + seite]])
                    quer_w = np.einsum("fij,j->fi", g, quer_r).mean(0)
                    quer_w -= achse * (quer_w @ achse)
                    soll = np.array([0.0, 0.0, 1.0]) - achse * achse[2]
                    winkel = np.arctan2(np.cross(quer_w, soll) @ achse, quer_w @ soll)
                    dreh_u = Rotation.from_rotvec(achse * winkel).as_matrix()
                    g = dreh_u @ g
                    welt[ja] = np.einsum("ij,fjk->fik", dreh_u, welt[ja])
                    lokal[ja] = np.einsum("fji,fjk->fik", welt[ziel.eltern[ja]], welt[ja])
            if daempfung is not None and nm in ARM_KNOCHEN:
                # relativ zum Elternknochen dämpfen, damit die Hand der gedämpften Elle folgt
                rel = Rotation.from_matrix(np.einsum("fji,fjk->fik", eltern_welt, g))
                mitte = rel.mean()
                abw = (mitte.inv() * rel).as_rotvec() * daempfung
                g = np.einsum("fij,fjk->fik", eltern_welt, (mitte * Rotation.from_rotvec(abw)).as_matrix())
        else:
            g = eltern_welt @ finger_lokal(ziel, j, finger_faktor)
            if schicht is not None and p in kumuliert:
                kumuliert[j] = kumuliert[p]
        welt[j] = g
        lokal[j] = np.einsum("fji,fjk->fik", eltern_welt, g)
    # Becken: Hüftmitte skaliert (Höhe relativ zur Ruhe des Ziels), dann Höhe nach den Füßen
    becken = k * s_huefte - np.einsum("fij,j->fi", welt[pelvis], h_lokal)
    becken[:, 1] += mitte_z[1] - k * float(np.median(s_huefte[:, 1]))
    if schicht is not None:
        becken = standbein_legen(ziel, welt, lokal, becken, schicht, becken_alt)
    if knie is not None:
        knie_strecken(ziel, welt, lokal, becken, knie)
    if lot_kopf is not None:
        becken = ins_lot(ziel, welt, lokal, becken, lot_kopf)
    becken[:, 1] += bodenausgleich(ziel, welt, becken)
    wr, wt = ziel.r_welt[wurzel], ziel.t_welt[wurzel]
    if sitz:
        # Sitzhöhe wie beim Quaternius-Sitzen (Bänke und Schemel im Spiel sind darauf gebaut): Becken anheben, die
        # Füße bleiben, wo sie waren (Knie über zwei Glieder nachgeführt)
        alt = next(x for x in ziel.g["animations"] if x["name"] == "Sitting_Idle_Loop")
        for ch in alt["channels"]:
            if ch["target"]["node"] == pelvis and ch["target"]["path"] == "translation":
                t_alt = accessor(ziel.g, ziel.bin, alt["samplers"][ch["sampler"]]["output"]).reshape(-1, 3)
                h_alt = float(np.median(t_alt @ wr.T + wt, axis=0)[1])
        d = h_alt - float(np.median(becken[:, 1]))
        print("  Sitzhöhe: Becken %+.3f m" % d)
        if d > 0.0:
            beine_nachfuehren(ziel, welt, lokal, becken, d)
            becken[:, 1] += d
    becken_lokal = (becken - wt) @ wr
    return zeiten, lokal, becken_lokal, tempo * k, k


def seitlich_aufrichten(r_ruhe, g, anteil):
    """Weltdrehungen eines Knochens um die Blickachse aufrichten: von der mittleren seitlichen Neigung bleibt der Anteil
    anteil; Drehung um die Senkrechte und Neigung nach vorn bleiben."""
    mitte = Rotation.from_matrix(g).mean()
    ruhe = Rotation.from_matrix(r_ruhe)
    v = (mitte * ruhe.inv()).apply([0.0, 0.0, 1.0])
    gier = np.arctan2(v[0], v[2])
    o = (Rotation.from_rotvec([0.0, -gier, 0.0]) * mitte * ruhe.inv()).apply([0.0, 1.0, 0.0])
    seite = np.arctan2(-o[0], o[1])
    r = (Rotation.from_rotvec([0.0, gier, 0.0]) * Rotation.from_rotvec([0.0, 0.0, -seite * (1.0 - anteil)]) *
         Rotation.from_rotvec([0.0, -gier, 0.0])).as_matrix()
    return np.einsum("ij,fjk->fik", r, g)


def kopf_ausgleichen(ziel, g, neigung):
    """Weltdrehungen des Kopfes so drehen, dass das Gesicht im Mittel neigung Grad unter die Waagerechte blickt (die
    Blickrichtung zur Seite bleibt)."""
    j = ziel.knoten["Head"]
    vor_ruhe = ziel.r_welt[j].T @ np.array([0.0, 0.0, 1.0])       # Gesicht in Ruhe nach +z
    d = np.einsum("fij,j->fi", g, vor_ruhe)
    m = d.mean(0)
    waag = np.array([m[0], 0.0, m[2]])
    waag /= max(np.linalg.norm(waag), 1e-9)
    n = np.radians(neigung)
    soll = waag * np.cos(n) + np.array([0.0, -np.sin(n), 0.0])
    return kleinste_drehung(m / np.linalg.norm(m), soll) @ g


def arm_ausgleichen(ziel, nm, g, haltung, oben):
    """Ober- oder Unterarm im Mittel auf eine lockere Haltung legen (ARM_HALTUNG). oben: Weltdrehungen des
    ausgeglichenen Oberarms (für den Unterarm). Gibt die Drehungen und die mittlere Ausgleichsdrehung zurück."""
    j = ziel.knoten[nm]
    kind = ziel.knoten[RICHTUNG_ZIEL[nm]]
    ruhe_dir = ziel.r_welt[j].T @ (ziel.t_welt[kind] - ziel.t_welt[j])
    d = np.einsum("fij,j->fi", g, ruhe_dir)
    m = d.mean(0)
    m /= np.linalg.norm(m)
    spreiz, vor, ellbogen = (np.radians(x) for x in haltung)
    seite = 1.0 if ziel.t_welt[j][0] > 0 else -1.0
    if oben is None:
        soll = np.array([seite * np.sin(spreiz), -np.cos(spreiz) * np.cos(vor), np.cos(spreiz) * np.sin(vor)])
    else:
        jo = ziel.knoten[nm.replace("lowerarm", "upperarm")]
        ko = ziel.knoten[RICHTUNG_ZIEL[ziel.name[jo]]]
        ro = ziel.r_welt[jo].T @ (ziel.t_welt[ko] - ziel.t_welt[jo])
        o = np.einsum("fij,j->fi", oben, ro).mean(0)
        o /= np.linalg.norm(o)
        quer = np.array([0.0, 0.0, 1.0]) - o * o[2]                 # nach vorn, senkrecht zum Oberarm
        quer /= np.linalg.norm(quer)
        soll = o * np.cos(ellbogen) + quer * np.sin(ellbogen)
    korr = kleinste_drehung(m, soll)
    return korr @ g, korr


def haltung_ausgleichen(ziel, nm, g):
    """Weltdrehungen g (je Bild) des Knochens nm so drehen, dass seine mittlere Richtung auf HALTUNG liegt."""
    j = ziel.knoten[nm]
    kind = ziel.knoten[RICHTUNG_ZIEL[nm]]
    ruhe_dir = ziel.r_welt[j].T @ (ziel.t_welt[kind] - ziel.t_welt[j])
    d = np.einsum("fij,j->fi", g, ruhe_dir)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    m = d.mean(0)
    m /= np.linalg.norm(m)
    hebung, vor = HALTUNG[nm]
    if hebung is None:      # Hals: nur die Neigung nach vorn, die Seite bleibt
        v = np.radians(vor)
        soll = np.array([m[0], np.cos(v) * np.sqrt(max(1.0 - m[0] ** 2, 0.0)), np.sin(v) * np.sqrt(max(1.0 - m[0] ** 2, 0.0))])
    else:
        h, v = np.radians(hebung), np.radians(vor)
        soll = np.array([np.sign(m[0]) * np.cos(h) * np.cos(v), np.sin(h), np.cos(h) * np.sin(v)])
    return kleinste_drehung(m, soll) @ g


def beine_nachfuehren(ziel, welt, lokal, becken, d):
    """Becken um d anheben, Fußgelenke an Ort und Stelle: Oberschenkel und Unterschenkel je Bild in ihrer
    Beugeebene neu legen (Knie wie vorher zur Seite der Beugung), Fuß behält seine Weltdrehung."""
    pelvis = ziel.knoten["pelvis"]
    oben = np.array([0.0, d, 0.0])
    for s in ("l", "r"):
        th, ca, fu = (ziel.knoten[n % s] for n in ("thigh_%s", "calf_%s", "foot_%s"))
        h0 = becken + np.einsum("fij,j->fi", welt[pelvis], ziel.t_lokal[th])
        k0 = h0 + np.einsum("fij,j->fi", welt[th], ziel.t_lokal[ca])
        a0 = k0 + np.einsum("fij,j->fi", welt[ca], ziel.t_lokal[fu])
        l1, l2 = np.linalg.norm(ziel.t_lokal[ca]), np.linalg.norm(ziel.t_lokal[fu])
        h1 = h0 + oben
        for f in range(len(becken)):
            ha = a0[f] - h1[f]
            dist = min(np.linalg.norm(ha), l1 + l2 - 1e-4)
            u = ha / np.linalg.norm(ha)
            b = (k0[f] - h1[f]) - u * ((k0[f] - h1[f]) @ u)
            b /= np.linalg.norm(b)
            x = (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
            k1 = h1[f] + u * x + b * np.sqrt(max(l1 * l1 - x * x, 0.0))
            ra = kleinste_drehung(k0[f] - h0[f], k1 - h1[f])
            welt[th][f] = ra @ welt[th][f]
            rb = kleinste_drehung(a0[f] - k0[f], a0[f] - k1)
            welt[ca][f] = rb @ welt[ca][f]
        for j in (th, ca, fu):
            lokal[j] = np.einsum("fji,fjk->fik", welt[ziel.eltern[j]], welt[j])


def orte(ziel, welt, becken):
    """Weltlagen aller Gelenke unterhalb des Beckens je Bild (Vorwärtskinematik)."""
    pelvis = ziel.knoten["pelvis"]
    ort = {pelvis: becken}
    for j in ziel.ordnung:
        p = ziel.eltern.get(j)
        if p in ort and j not in ort:
            ort[j] = ort[p] + np.einsum("fij,j->fi", welt[p], ziel.t_lokal[j])
    return ort


def finger_lokal(ziel, j, faktor):
    """Lokale Drehung eines Gelenks außerhalb der Zuordnung: Finger gebeugt (FINGER_BEUGUNG), je Hand mal faktor
    ({"l": .., "r": ..}; der Daumen bleibt)."""
    lok = ziel.finger.get(j, ziel.r_lokal[j])
    nm = ziel.name[j]
    if faktor is None or j not in ziel.finger or nm.startswith("thumb"):
        return lok
    rel = Rotation.from_matrix(ziel.r_lokal[j].T @ lok).as_rotvec()
    return ziel.r_lokal[j] @ Rotation.from_rotvec(rel * faktor[nm[-1]]).as_matrix()


def schicht_drehungen(ziel, schicht):
    """Drehungen (Welt) der Standbein-Schicht je Rumpfknochen; sie gelten für den Knochen und alles darunter."""
    if schicht is None:
        return {}
    s = 1.0 if schicht["seite"] == "l" else -1.0
    # um +z (vorn) positiv: die linke Hüfte (+x) hebt sich; um +y positiv: die rechte Hüfte kommt vor
    kipp, dreh = np.radians(schicht["kipp"]) * s, np.radians(schicht["dreh"]) * s
    d = {ziel.knoten["pelvis"]: Rotation.from_rotvec([0.0, dreh, 0.0]).as_matrix()
         @ Rotation.from_rotvec([0.0, 0.0, kipp]).as_matrix()}
    for nm, a in (("spine_01", 0.45), ("spine_02", 0.35), ("spine_03", 0.2)):
        d[ziel.knoten[nm]] = (Rotation.from_rotvec([0.0, -(1.0 + schicht["gegen_dreh"]) * dreh * a, 0.0]).as_matrix()
                              @ Rotation.from_rotvec([0.0, 0.0, -(1.0 + schicht["gegen"]) * kipp * a]).as_matrix())
    return d


def zwei_glieder(h, a, l1, l2, pol):
    """Knie je Bild für Hüfte h und Ziel a (je Bild) bei Gliedlängen l1, l2; das Knie zeigt zur Richtung pol. Gibt
    Knie und erreichten Knöchel zurück."""
    ha = a - h
    n = np.linalg.norm(ha, axis=1, keepdims=True)
    u = ha / n
    dist = np.clip(n, abs(l1 - l2) + 1e-4, l1 + l2 - 1e-4)
    b = pol[None, :] - u * (u @ pol)[:, None]
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
    k = h + u * x + b * np.sqrt(np.maximum(l1 * l1 - x * x, 0.0))
    return k, h + u * dist


def standbein_legen(ziel, welt, lokal, becken, p, becken_alt):
    """Becken über das Standbein, Beine neu legen (siehe STANDBEIN_SCHICHT). becken_alt: Weltdrehungen des Beckens
    vor der Schicht (für die Lage der Füße in der Aufnahme). Gibt das neue Becken zurück."""
    kn = ziel.knoten
    pelvis = kn["pelvis"]
    s = p["seite"]
    f = "r" if s == "l" else "l"
    neu = welt[pelvis]
    welt[pelvis] = becken_alt
    o = orte(ziel, welt, becken)
    welt[pelvis] = neu
    fuss = {x: o[kn["foot_" + x]].mean(0) for x in "lr"}
    aus = np.sign(fuss[f][0] - fuss[s][0])               # Richtung vom Standbein zum Spielbein (x)
    becken = becken.copy()
    becken[:, 0] += p["verlagern"] * (fuss[s][0] + aus * p["ein"] - (fuss["l"][0] + fuss["r"][0]) / 2.0)
    ziele = {s: fuss[s] + np.array([aus * p["ein"], 0.0, 0.0]),
             f: fuss[f] + np.array([aus * p["aus"], 0.0, p["vor"]])}
    laenge = {x: (np.linalg.norm(ziel.t_lokal[kn["calf_" + x]]), np.linalg.norm(ziel.t_lokal[kn["foot_" + x]]))
              for x in "lr"}
    # Höhe: das Standbein soll mit dem Knie um p["knie"] Grad gebeugt seinen Fuß erreichen
    l1, l2 = laenge[s]
    soll = np.sqrt(l1 * l1 + l2 * l2 + 2.0 * l1 * l2 * np.cos(np.radians(p["knie"])))
    h = orte(ziel, welt, becken)[kn["thigh_" + s]]
    waag = np.linalg.norm((h - ziele[s])[:, [0, 2]], axis=1)
    becken[:, 1] += float(np.mean(ziele[s][1] + np.sqrt(np.maximum(soll * soll - waag * waag, 0.0)) - h[:, 1]))
    o = orte(ziel, welt, becken)
    for x in "lr":
        th, ca, fu = kn["thigh_" + x], kn["calf_" + x], kn["foot_" + x]
        pol = np.array([0.0, 0.0, 1.0]) if x == s else np.array([-aus * 0.3, 0.0, 1.0])
        h = o[th]
        k, a = zwei_glieder(h, np.tile(ziele[x], (len(h), 1)), *laenge[x], pol)
        for b in range(len(h)):
            welt[th][b] = kleinste_drehung(welt[th][b] @ ziel.t_lokal[ca], k[b] - h[b]) @ welt[th][b]
            welt[ca][b] = kleinste_drehung(welt[ca][b] @ ziel.t_lokal[fu], a[b] - k[b]) @ welt[ca][b]
        if x == f:          # Spielbeinfuß auswärts gedreht, mit Zehen
            r = Rotation.from_rotvec([0.0, aus * np.radians(p["fuss"]), 0.0]).as_matrix()
            for j in ziel.ordnung:
                k_ = j
                while k_ is not None and k_ != fu:
                    k_ = ziel.eltern.get(k_)
                if k_ == fu and j in welt:
                    welt[j] = np.einsum("ij,fjk->fik", r, welt[j])
    for j in ziel.ordnung:
        e = ziel.eltern.get(j)
        if j in welt and e is not None:
            ew = welt[e] if e in welt else np.tile(ziel.r_welt[e], (len(becken), 1, 1))
            lokal[j] = np.einsum("fji,fjk->fik", ew, welt[j])
    o = orte(ziel, welt, becken)
    st, sp = o[kn["foot_" + s]], o[kn["foot_" + f]]
    def knie_winkel(x):
        hh, kk, aa = o[kn["thigh_" + x]], o[kn["calf_" + x]], o[kn["foot_" + x]]
        u, v = kk - hh, aa - kk
        c = np.einsum("fi,fi->f", u, v) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1)
        return float(np.degrees(np.arccos(np.clip(c, -1, 1))).mean())
    schulter = o[kn["upperarm_l"]] - o[kn["upperarm_r"]]
    huefte = o[kn["thigh_l"]] - o[kn["thigh_r"]]
    print("  Standbein %s: Knie %.1f° / Spielbein %.1f°, Kopf %+.1f cm, Becken %+.1f cm über dem Standfuß (seitlich), "
          "Hüftlinie %+.1f°, Schulterlinie %+.1f°, Spielfuß %.0f cm vor"
          % (s, knie_winkel(s), knie_winkel(f), 100 * (o[kn["Head"]][:, 0] - st[:, 0]).mean(),
             100 * (o[pelvis][:, 0] - st[:, 0]).mean(), np.degrees(np.arctan2(huefte[:, 1], huefte[:, 0])).mean(),
             np.degrees(np.arctan2(schulter[:, 1], schulter[:, 0])).mean(), 100 * (sp[:, 2] - st[:, 2]).mean()))
    return becken


def knie_strecken(ziel, welt, lokal, becken, hoechstens):
    """Mittlere Kniebeugung je Bein auf höchstens `hoechstens` Grad bringen: der Unterschenkel dreht in der
    Beugeebene zum Oberschenkel hin, der Fuß behält seine Weltdrehung (bleibt flach)."""
    o = orte(ziel, welt, becken)
    beuge, achsen = {}, {}
    for s in ("l", "r"):
        h, k, a = (o[ziel.knoten[n % s]] for n in ("thigh_%s", "calf_%s", "foot_%s"))
        oben = (k - h) / np.linalg.norm(k - h, axis=1, keepdims=True)
        unten = (a - k) / np.linalg.norm(a - k, axis=1, keepdims=True)
        achse = np.cross(unten, oben)
        achsen[s] = achse / np.maximum(np.linalg.norm(achse, axis=1, keepdims=True), 1e-9)
        beuge[s] = np.degrees(np.arccos(np.clip(np.einsum("fi,fi->f", oben, unten), -1.0, 1.0)))
    for s in ("l", "r"):
        weg = beuge[s].mean() - hoechstens
        if weg <= 0.0:
            continue
        ca, fu = ziel.knoten["calf_" + s], ziel.knoten["foot_" + s]
        # je Bild höchstens so weit, dass das Knie nicht überstreckt
        w = np.radians(np.minimum(weg, beuge[s]))
        r = Rotation.from_rotvec(achsen[s] * w[:, None]).as_matrix()
        welt[ca] = np.einsum("fij,fjk->fik", r, welt[ca])
        for j in (ca, fu):
            lokal[j] = np.einsum("fji,fjk->fik", welt[ziel.eltern[j]], welt[j])
        print("  Knie %s: %.1f° → %.1f°" % (s, beuge[s].mean(), beuge[s].mean() - np.degrees(w).mean()))


def ins_lot(ziel, welt, lokal, becken, kopf_vor):
    """Alles oberhalb der Füße um die Querachse durch die Mitte der Sprunggelenke drehen, bis der Kopf im Mittel
    kopf_vor Meter vor ihr steht (vorn ist +z). Die Füße behalten ihre Weltdrehung und bleiben flach. Gibt das neue
    Becken zurück."""
    pelvis = ziel.knoten["pelvis"]
    fuesse = {ziel.knoten["foot_l"], ziel.knoten["foot_r"]}
    drehen = []
    for j in ziel.ordnung:
        k, unter_fuss, unter_becken = j, False, False
        while k is not None:
            unter_fuss |= k in fuesse
            unter_becken |= k == pelvis
            k = ziel.eltern.get(k)
        if unter_becken and not unter_fuss:
            drehen.append(j)
    kopf = ziel.knoten["Head"]
    for _ in range(3):         # der Winkel hängt kaum von sich selbst ab; drei Schritte genügen
        o = orte(ziel, welt, becken)
        mitte = (o[ziel.knoten["foot_l"]] + o[ziel.knoten["foot_r"]]) / 2.0
        d = (o[kopf] - mitte).mean(0)
        winkel = np.arctan2(d[2], d[1]) - np.arcsin(np.clip(kopf_vor / np.hypot(d[1], d[2]), -1.0, 1.0))
        r = Rotation.from_rotvec([-winkel, 0.0, 0.0]).as_matrix()
        for j in drehen:
            welt[j] = np.einsum("ij,fjk->fik", r, welt[j])
        a = mitte.mean(0)
        becken = a + (becken - a) @ r.T
    for j in drehen + sorted(fuesse):
        lokal[j] = np.einsum("fji,fjk->fik", welt[ziel.eltern[j]], welt[j])
    o = orte(ziel, welt, becken)
    mitte = (o[ziel.knoten["foot_l"]] + o[ziel.knoten["foot_r"]]) / 2.0
    u = (o[ziel.knoten["calf_l"]] - o[ziel.knoten["foot_l"]]).mean(0)
    print("  Lot: Kopf %+.1f cm vor dem Sprunggelenk, Unterschenkel links %.1f°"
          % (100.0 * (o[kopf] - mitte).mean(0)[2], np.degrees(np.arctan2(u[2], u[1]))))
    return becken


def bodenausgleich(ziel, welt, becken):
    """Höhe, um die das Becken zu verschieben ist, damit das Standbein den Boden berührt und nicht eindringt."""
    pelvis = ziel.knoten["pelvis"]
    tiefst = []
    for s in ("l", "r"):
        kette = [ziel.knoten[n % s] for n in ("thigh_%s", "calf_%s", "foot_%s", "ball_%s", "ball_leaf_%s")]
        ort = becken.copy()
        dreh = welt[pelvis]
        hoehe = []
        for i, j in enumerate(kette):
            ort = ort + np.einsum("fij,j->fi", dreh, ziel.t_lokal[j])
            dreh = welt[j]
            if i >= 2:
                hoehe.append(ort[:, 1] - ziel.lage(ziel.name[j])[1])
        tiefst.append(np.min(hoehe, axis=0))
    stand = np.minimum(*tiefst)
    return -float(np.percentile(stand, 10))


def schliessen(lokal, becken):
    """Schleife: Unterschied zwischen letztem und erstem Bild gleichmäßig verteilen."""
    f = len(becken)
    t = np.linspace(0.0, 1.0, f)
    for j, m in lokal.items():
        r = Rotation.from_matrix(m)
        d = r[0] * r[-1].inv()
        teil = Rotation.from_rotvec(np.outer(t, d.as_rotvec()))
        lokal[j] = (teil * r).as_matrix()
        lokal[j][-1] = lokal[j][0]
    becken += np.outer(t, becken[0] - becken[-1])
    becken[-1] = becken[0]


# ---------- Schreiben ----------

def schreibe(ziel, ergebnisse):
    g = json.loads(json.dumps(ziel.g))
    alt_bin = ziel.bin
    # Puffer neu: alles außer den alten Animationen übernehmen
    benutzt = set()
    for m in g.get("meshes", []):
        for pr in m["primitives"]:
            benutzt.update(pr["attributes"].values())
            if "indices" in pr:
                benutzt.add(pr["indices"])
            for t in pr.get("targets", []):
                benutzt.update(t.values())
    for s in g.get("skins", []):
        if "inverseBindMatrices" in s:
            benutzt.add(s["inverseBindMatrices"])
    neue_acc, neue_bv, daten = [], [], bytearray()

    def anhaengen(roh, ziel_art=None):
        while len(daten) % 4:
            daten.append(0)
        bv = {"buffer": 0, "byteOffset": len(daten), "byteLength": len(roh)}
        if ziel_art:
            bv["target"] = ziel_art
        daten.extend(roh)
        neue_bv.append(bv)
        return len(neue_bv) - 1

    zuordnung = {}
    for i in sorted(benutzt):
        a = dict(g["accessors"][i])
        bv = g["bufferViews"][a["bufferView"]]
        roh = alt_bin[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        neu_bv = anhaengen(roh, bv.get("target"))
        if "byteStride" in bv:
            neue_bv[neu_bv]["byteStride"] = bv["byteStride"]
        a["bufferView"] = neu_bv
        neue_acc.append(a)
        zuordnung[i] = len(neue_acc) - 1
    for m in g.get("meshes", []):
        for pr in m["primitives"]:
            pr["attributes"] = {k: zuordnung[v] for k, v in pr["attributes"].items()}
            if "indices" in pr:
                pr["indices"] = zuordnung[pr["indices"]]
            if "targets" in pr:
                pr["targets"] = [{k: zuordnung[v] for k, v in t.items()} for t in pr["targets"]]
    for s in g.get("skins", []):
        if "inverseBindMatrices" in s:
            s["inverseBindMatrices"] = zuordnung[s["inverseBindMatrices"]]
    if g.get("images"):
        sys.exit("Bilder in animationen.glb werden nicht unterstützt")

    def acc(werte, typ):
        werte = np.ascontiguousarray(werte, dtype=np.float32)
        i = anhaengen(werte.tobytes())
        a = {"bufferView": i, "componentType": 5126, "count": len(werte), "type": typ}
        if typ == "SCALAR":
            a["min"], a["max"] = [float(werte.min())], [float(werte.max())]
        neue_acc.append(a)
        return len(neue_acc) - 1

    g["animations"] = []
    pelvis = ziel.knoten["pelvis"]
    for name, (zeiten, lokal, becken, schleife) in ergebnisse.items():
        ein = acc(zeiten, "SCALAR")
        kanaele, sampler = [], []
        for j in ziel.gelenke:
            q = Rotation.from_matrix(lokal[j]).as_quat()
            for i in range(1, len(q)):   # gleiche Hemisphäre, sonst dreht die Interpolation den langen Weg
                if np.dot(q[i], q[i - 1]) < 0:
                    q[i] = -q[i]
            sampler.append({"input": ein, "output": acc(q, "VEC4"), "interpolation": "LINEAR"})
            kanaele.append({"sampler": len(sampler) - 1, "target": {"node": j, "path": "rotation"}})
        sampler.append({"input": ein, "output": acc(becken, "VEC3"), "interpolation": "LINEAR"})
        kanaele.append({"sampler": len(sampler) - 1, "target": {"node": pelvis, "path": "translation"}})
        g["animations"].append({"name": name + ("_Loop" if schleife else ""), "channels": kanaele,
                                "samplers": sampler})
    g["accessors"], g["bufferViews"] = neue_acc, neue_bv
    while len(daten) % 4:
        daten.append(0)
    g["buffers"] = [{"byteLength": len(daten)}]
    g["asset"] = {"version": "2.0", "generator": "werkzeuge/bewegungen_uebernehmen.py"}
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    roh = (struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(daten))
           + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(daten), 0x004E4942) + bytes(daten))
    ZIEL_GLB.write_bytes(roh)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.parse_args()
    ziel = Ziel()
    ergebnisse, info = {}, {}
    for name, quelle, art, opt in BEWEGUNGEN:
        print(name, "←", quelle)
        auf, von, bis = lade(quelle)
        dreh, lage = auf.welt(von, bis)
        if art == "gang":
            a, e, n = suche_doppelschritt(auf, dreh, lage)
            pruefe_zyklus(auf, lage, a, e)
            print("  %d passende gerade Doppelschritte, gewählt Bild %d–%d" % (n, von + a, von + e))
        elif art == "einmal":
            a, e = 0, len(lage) - 1
            print("  einmal Bild %d–%d" % (von + a, von + e))
        else:
            a, e = suche_ruhefenster(auf, dreh, lage, opt)
            print("  Ruhefenster Bild %d–%d" % (von + a, von + e))
        schicht = STANDBEIN_SCHICHT.get(name)
        b = schicht["basis"] if schicht else name
        arme, finger = ARM_HALTUNG.get(b), None
        if schicht:
            st, sp = schicht["seite"], "r" if schicht["seite"] == "l" else "l"
            finger = {st: FINGER_STANDBEIN["stand"], sp: FINGER_STANDBEIN["spiel"]}
            ast = ARM_STANDBEIN.get("Idle_Seit" if name.endswith("_Seit") else b)
            if ast:
                arme = {st: ast["stand"], sp: ast["spiel"]}
        zeiten, lokal, becken, tempo, k = uebertrage(ziel, auf, dreh, lage, a, e, art, sitz=name.startswith("Sitting"),
                                                    daempfung=DAEMPFUNG.get(b), kopf_neigung=KOPF_NEIGUNG.get(b),
                                                    arm_haltung=arme,
                                                    rumpf_neigung=RUMPF_NEIGUNG.get(b),
                                                    rumpf_seite=0.0 if schicht else RUMPF_SEITE.get(b, 0.0),
                                                    lot_kopf=LOT_KOPF.get(b),
                                                    knie=None if schicht else KNIE_STEHEN.get(b),
                                                    schicht=schicht,
                                                    finger_faktor=finger)
        if art != "einmal":
            schliessen(lokal, becken)
        ergebnisse[name] = (zeiten, lokal, becken, art != "einmal")
        info[name] = {"quelle": quelle, "bilder": [von + a, von + e], "dauer": round(float(zeiten[-1]), 4),
                      "tempo": round(tempo, 4)}
        print("  Dauer %.2f s, Tempo %.2f m/s (Maßstab %.3f)" % (zeiten[-1], tempo, k))
    schreibe(ziel, ergebnisse)
    ZIEL_JSON.write_text(json.dumps(info, indent=1, ensure_ascii=False) + "\n")
    print("geschrieben:", ZIEL_GLB.relative_to(PROJEKT), "%.1f MB" % (ZIEL_GLB.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
