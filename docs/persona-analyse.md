# PERSONA: Bestandsaufnahme, Ursachen, Plan (12.12.2026)

Antwort auf den Entwicklungsauftrag "PERSONA – Realistische menschliche Charaktere". Erst die Analyse, dann der Plan.
Größere Änderungen beginnen erst nach Freigabe. Was hier steht, ist am Code und an Probebildern geprüft. Vermutungen
sind als solche gekennzeichnet.

## 1. Wie Figuren heute entstehen

| Bereich | Umsetzung | Ort |
|---|---|---|
| Grundkörper | MakeHuman-Grundnetz (CC0) mit Formzielen. Makro-Regler (Geschlecht, Alter, Muskeln, Gewicht, Größe, Proportionen, Herkunft, Brust) und Einzelregler. Gerechnet in C++ | `custodum-engine/src/persona/koerper.*`, Daten aus `werkzeuge/persona_daten.py` |
| Skelett | Das Animationsskelett von Quaternius: 67 Knoten, davon 22 Körperknochen und 30 Fingerknochen. Ruhelage T-Haltung, gebunden in der A-Haltung des Körpers. Gelenkorte aus MakeHuman-Eckengruppen | `koerper.cpp`; Zuordnung in `werkzeuge/mensch_bauen.py` (`mh_ort`, `mh_zu_q`) |
| Häutung | MakeHuman-Gewichte, auf die Quaternius-Knochen zusammengelegt. Godot häutet linear (ohne Dual-Quaternion) | `mh_zu_q` |
| Bewegungen | Motion Capture (100STYLE, CMU), auf das Skelett übertragen und nachkorrigiert (Rumpf, Hals, Arme, Finger). Darüber im Spiel: PULSE (Füße, Becken, Neigung), Blick (LookAtModifier3D), Haltungsmodul | `werkzeuge/bewegungen_uebernehmen.py`, `figur.gd`, `src/pulse` |
| Standardhaltung | Es gibt keine eigene Präsentationshaltung. Stehen ist die übertragene Aufnahme "Idle". Ein Charaktereditor existiert noch nicht; `PersonaBau.regler()` liefert nur die Regler dafür | `persona_bau.gd` |
| Kleidung | Eigenständige Netze aus dem MakeHuman-Community-Bestand (Hemd, Weste, Hose, Rock, Mieder, Schürze, Schuhe). Eigenes Leinen, eigene Wolle und eigenes Leder werden in die Textur gebacken. Gebaut auf einem neutralen Körper; jede Ecke hängt an drei Hautpunkten und folgt so jeder Körperform. Lagen werden auseinandergeschoben | `werkzeuge/persona_kleidung.py`, `mensch_bauen.py` (`mhkleid`, `lege_lagen`) |
| Material | Kleidungsshader mit Gebrauchsspuren (Saumdreck, Flecken, Ausbleichen, Leder abgeschabt) und Faserglanz am Umriss. Verdeckung (Ambient Occlusion) in den Eckfarben. Haut mit eigenem Shader (Ton, Wetter, Falten) | `kleidung.gdshader`, `haut_groom.gdshader` |
| Stoffsimulation | CLOTH: XPBD in C++ mit Biegung, Haftung, Bewegungsraum, Trägheit, Luftdruck nach EDEN-Wind, Beinkapseln, Lagen, Abstufung (voll, halb, ruhend). Läuft auf allen Kernen | `src/cloth/tuch.*`, `src/stoff/*`, `figur.gd` (`stoff_echt_einrichten`) |
| Wind | EDEN liefert den Wind am Ort, je Figur mit eigenen Böen. Er geht an Stoff und Haar | `figur.gd` (`_stoff_luft`) |
| Abstufung | Je Kleidungsstück eine ferne Fassung (`_fern`). Stoff nah echt, mittel über Federknochen, fern ruhend | `persona_kleidung.py`, `figur.gd` |

Gut und erhaltenswert: der Körperbaukasten mit Reglern, das Anhängen an die Haut, CLOTH als Modul samt EDEN-Wind und
Abstufung, die Haar- und Bartkarten und die Gebrauchsspuren. Die Architektur ist schon so getrennt, wie der Auftrag es
verlangt (PERSONA baut, CLOTH simuliert, EDEN liefert Wind, PULSE bewegt).

## 2. Ursachen der sichtbaren Probleme

Nach Wirkung geordnet.

### U1 Rock und Schürzen der neuen Kleidung haben keine Stoffphysik (Kleidung, Stoff)

CLOTH rechnet nur Stücke mit den Namen aus `Figur.STOFF_TEILE` (Kittelrock, Schuerze, Umhang …). Diese Namen stammen
aus der älteren, selbst gebauten Kleidung. Die MakeHuman-Stücke vom 11.12. heißen `Kleid_skirt_full_long`,
`Kleid_elvs_lady_apron1` usw. Sie fallen deshalb aus der Simulation. Sie haben auch keine Federketten:
`mensch_bauen.proxy(…, rock=True)` hängt jede Rockecke fest an Ober- und Unterschenkel, links und rechts gemischt.
Folgen:

- Der Rock ist eine starre Hülle, die den Beinen folgt, ohne Schwerkraft und ohne Trägheit.
- Beim Sitzen und Knien wird er zwischen den Beinen gedehnt oder geknüllt; die Beine stechen durch (Mangel X2).
- Wind erreicht ihn nicht.

Das ist ein Rückschritt durch den Wechsel der Kleidung, kein Mangel von CLOTH.

### U2 Dem Skelett fehlen Dreh- und Hilfsknochen (Anatomie, Gelenke)

MakeHuman teilt Ober- und Unterarm in je zwei Knochen (`upperarm01/02`, `lowerarm01/02`) und hat einen Schulterknochen
(`shoulder01`). Beim Übertragen auf das Quaternius-Skelett fällt das zusammen. Folgen:

- Dreht sich der Unterarm, dreht sich die ganze Haut bis zum Ellbogen gleich mit. Das Handgelenk verdreht sich wie
  ein Bonbonpapier.
- Senkt sich der Arm aus der A-Haltung, fällt der Deltamuskel ein, und die Schulter wird kantig oder aufgebläht. Das
  ist die "aufgeblasene Schulterpartie".
- Arme wirken wie Zylinder, weil kein Gewicht die Muskeln verschiebt.

Eine lineare Häutung kann das ohne zusätzliche Knochen nicht ausgleichen.

### U3 Haltung kommt ungefiltert aus Aufnahmen (Körperhaltung)

Die Bewegungsdaten stammen von anderen Körpern mit anderer Wirbelsäule. Jede Abweichung landet direkt im Bild. Am
12.12. waren das Hohlkreuz, gestreckte Arme, einwärts gedrehte Unterarme und Krallenhände (behoben, Commits 36a1b47
und c5440bf). Grundsätzlich bleiben drei Lücken:

- Es gibt nur eine Stehhaltung für alle.
- Es gibt keine Gewichtsverlagerung auf ein Standbein.
- Es gibt keine eigene Präsentationshaltung für die Charaktervorschau.

Die leichte Asymmetrie kommt bisher nur zufällig aus der Aufnahme.

### U4 Kleidung ist eine dünne Fläche ohne Kanten (Konstruktion)

Die MakeHuman-Stücke sind meist eine einzige Fläche. Sie wird beidseitig gezeichnet und hat keine Stoffdicke. Säume,
Nähte, Knöpfe und Bänder liegen nur in der Normalkarte. An Ärmel, Saum und Kragen sieht man deshalb eine Papierkante.
Nur Hemd und Frauenschürze haben zwei Schalen.

### U5 Einzelne Schnitte sind modern (historische Glaubwürdigkeit)

Die Vision legt 1750 fest; der Auftrag spricht von "mittelalterlich". Ich halte mich an die Vision (siehe Frage unten).
Einige Stücke stammen aus dem modernen Bestand von MakeHuman:

- Slipper (loafers) und Riemchenschuhe (Mary Jane);
- eine Weste mit aufgesetzten Brusttaschen;
- lange Hosen statt Kniehosen mit Strümpfen.

Das widerspricht dem Satz "nicht wie moderne Kleidung".

### U6 Material: Grundlage da, Feinheiten fehlen (Material)

Leinen, Wolle und Leder tragen Fotoscans in wahrer Größe (Poly Haven, CC0), Stoffe mit Faserglanz, Leder mit
Abschabung im Shader. Es fehlen:

- Kantenabrieb an Säumen, Nähten und Knopflöchern;
- Webrichtung, weil die Textur über die UV der Community-Stücke läuft, nicht über Schnittbahnen;
- Unterschiede der Stoffgüte zwischen den Ständen.

Leder und Wolle sind auf Abstand schwerer zu unterscheiden, als sie sein sollten. Die Rauheit liegt mit 0,7 gegen 0,95
nahe beieinander.

### U7 Hände und Füße (Anatomie)

Das Netz der Hand ist anatomisch brauchbar (MakeHuman). Die Krallenhände kamen aus den Bewegungsdaten und sind
behoben. Füße stecken immer in Schuhen; deren Form ist modern (U5). Bodenkontakt und Gewichtsverteilung regelt PULSE.

## 3. Plan

Die Phasen folgen dem Auftrag. Jede Phase endet mit:

- Vergleichsbildern von vorn, von der Seite und von hinten (Probe `tests/_x4_haltung.gd`, nackt und bekleidet, Mann
  und Frau);
- grünem Gesamttestlauf;
- einem Eintrag in `docs/maengel-drachenstein.md`.

Danach folgt deine Sichtprüfung.

### Phase 1: Anatomie und Haltung

1. **Dreh- und Hilfsknochen in PERSONA (U2):**
   - Zusätzliche Knochen: `upperarm_twist`, `lowerarm_twist` und ein Schulterhelfer je Seite, dazu Kniescheibe und
     Gesäß als Hilfen.
   - Gelegt nach den MakeHuman-Gelenken, die Gewichte nicht mehr zusammengelegt.
   - Die Animationen bleiben auf den 22 Hauptknochen. Ein kleiner `SkeletonModifier3D` in PULSE (C++) leitet die
     Zusatzknochen je Bild ab: Anteil der Unterarmdrehung, halbe Schulterhebung.
   - Kosten: wenige Matrizen je Figur, nur bei naher Abstufung.
2. **Natürliche Grundhaltungen:**
   - Mehrere Stehhaltungen: locker, Standbein links, Standbein rechts, Hände verschränkt, Daumen im Gürtel.
   - Entstehen aus der Aufnahme plus Korrekturen, je Figur gewählt und leicht variiert (Kopf, Schultern, Ellbogen ±
     wenige Grad, aus dem Namen fest).
   - Eine eigene ruhige Präsentationshaltung für Vorschau und Editor, getrennt von der Rig-Haltung.
3. **Proportionsprüfung:** Messprobe für Kopf zu Körpergröße, Schulterbreite, Armlänge, Hand- und Fußlänge gegen
   anthropometrische Tabellen, für Mann und Frau sowie jung und alt. Abweichende Regelbereiche werden eingegrenzt.
4. **Hände und Füße:** Fingerhaltung je Haltung (locker, greifend, aufgestützt) und ein Fußgelenk-Ausgleich im Stand
   über PULSE.

### Phase 2: Kleidungskonstruktion

1. **Rock und Schürzen an CLOTH (U1):** Rollen statt fester Namen. Jedes Stück bekommt in `kleidung.json` eine Stoffart
   und Haftung (Bund fest, Saum frei). `figur.gd` richtet CLOTH nach Rolle ein, nicht nach Teilnamen. Mittlere
   Entfernung: Federketten aus dem Bauskript wie bei der alten Kleidung.
2. **Stoffdicke und Kanten (U4):**
   - Beim Bauen wird jede einschalige Fläche zu einer Schale mit Innenseite. Ein Randstreifen von 2 bis 4 mm je nach
     Stoff bildet Saum, Ärmelende und Kragen.
   - Säume und Nähte als eigene Geometrie mit Steppstich in der Normalkarte. Knöpfe und Bänder als kleine angehängte
     Netze (CLOTH-Anhänge gibt es schon für Flicken).
3. **Historische Schnitte um 1750 (U5):**
   - Mann: Hemd, Weste mit Pattentaschen tief unten, Kniehose, Strümpfe, Schnallenschuhe.
   - Frau: Hemd, Schnürmieder, Unterrock und Rock, Schürze, Halstuch, Haube.
   - Erst im freien Bestand suchen (MakeHuman-Community, CC0 oder CC BY). Fehlendes wird im Bauskript nach
     Schnittmustern der Zeit aus Bahnen gebaut. Die alte Bauweise mit Schnitt (Kittelrock) gibt es dafür schon.
4. **Stände:** Bauer, Handwerker, Händler, Adel mit eigenen Stücken, Stoffgüte und Verschleiß.

### Phase 3: Material

- Leder: Kantenabrieb, dunklere und glattere Stellen, wo es aufliegt, deutlich anderer Glanz als Stoff.
- Webrichtung aus den Schnittbahnen.
- Wolle mit Flaum am Umriss, Leinen mit Knitterfalten.
- Prüfung unter Mittag, Dämmerung, Innenraum und Regen.

### Phase 4: CLOTH für alle Stücke

- Röcke, Schürzen, Mäntel und Umhänge als Stoff.
- Hemd und Weste nur mit leichter Zusatzbewegung (Haftung hoch), sonst zu teuer.
- Bewegungstests: Gehen, Laufen, Sitzen, Knien, Aufheben. Messung des Durchstechens (Ecken innerhalb des Körpers je
  Bild) als automatischer Test.

### Phase 5: EDEN

Die Anbindung besteht schon. Zu tun: Windschatten und Stoffart je Rolle statt je Teilname. Böentest mit leichtem und
starkem Wind, Leinen gegen Wolle.

### Phase 6: Gesamtqualität und Leistung

- Szene mit 50 und 150 Figuren.
- Messung über SCOPE: CPU (Stoff, Häutung), GPU, Zeichenaufrufe, Speicher.
- Abstufung prüfen: Spieler, nah, mittel, fern, unsichtbar.

## 4. Grenzen, offen gesagt

- Ohne bezahlte Assets und ohne Bildhauer erreicht der Baukasten die Handarbeit von The Witcher 3 nicht für jede
  Figur. Erreichbar ist eine glaubwürdige, zusammenhängende Bevölkerung auf Grundlage von MakeHuman (CC0) und freien
  Scans.
- Godot häutet nur linear. Dreh- und Hilfsknochen mildern das deutlich, Korrekturformen je Gelenkwinkel wären der
  nächste Schritt (aufwändig, später).
- Freie Bewegungsaufnahmen für Tragen, Heben und Arbeiten gibt es nur wenige. Haltungen dafür entstehen aus
  vorhandenen Aufnahmen plus Korrektur.

## 5. Entscheidung zur Zeit (12.12.2026)

Grundlage bleibt 1750. "Mittelalterlich" meint bei uns eine Stilrichtung. Mittelalterliche Stücke sind bewusst erlaubt,
wo sie passen: auf dem Land (Kittel, Gugel, Bundschuhe) und bei Rittern. Phase 1 ist freigegeben.

## 6. Stand Phase 1

- **1. Teilknochen: erledigt** (Schulter, oberer Ober- und Unterarm je Seite). Abweichung vom Plan: keine eigenen
  Knochen an Knie und Gesäß; die MakeHuman-Gewichte haben dort keine getrennten Knochen, die man zurückgewinnen
  könnte. Der Modifikator läuft bei allen Figuren; Abstufung nach Entfernung erst, wenn die Messung es verlangt.
- **2. Stehhaltungen: erledigt.** Neun Haltungen, je Figur fest gewählt, dazu die Präsentationshaltung
  (`PersonaBau.praesentieren`). Abweichung vom Plan: keine zusätzliche Streuung von Kopf, Schultern und Ellbogen je
  Figur; die neun Aufnahmen unterscheiden sich schon deutlich, und jede Figur beginnt ihre Schleife an anderer Stelle.
  „Daumen im Gürtel“ gibt es in den freien Aufnahmen nicht.
- **3. Proportionen: geprüft** (Werte in `docs/maengel-drachenstein.md`). Die Körpergröße ist auf Werte um 1750
  eingegrenzt. Offen ist der zu kurze Oberarm (Ellbogen etwa 4 cm zu hoch).
- 4. Hände und Füße: Die Finger hängen seit X5 locker. Aufgestützte und greifende Hände und ein Fußgelenk-Ausgleich
  sind noch offen.

