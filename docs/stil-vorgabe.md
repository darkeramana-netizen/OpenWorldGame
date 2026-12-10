# Stilvorgabe: ein Bild aus einem Guss

Stand 5.12.2026. Entscheidung des Entwicklers: Die **Bildsprache** richtet sich nach *The Witcher 3*, nicht nach der
nüchternen Fotooptik von *Kingdom Come 2*. Der **Inhalt** bleibt bei der Vision (`00-vision.md`): Bauten, Landschaft,
Kleidung und Technik historisch plausibel und funktional, keine Fantasy-Bauten, keine Magieeffekte. Witcher 3 ist dafür
ein guter Bezug, weil seine Dörfer, Städte und Landschaften selbst geerdet sind; das Besondere ist, *wie* sie gezeigt
werden.

Anlass: Beim Spielen wirkt die Welt wie aus Teilen zusammengewürfelt, die nicht zusammenpassen. Die Ursache ist weniger
die Qualität einzelner Teile als das Fehlen eines gemeinsamen Maßstabs (Quellen mit eigenen Annahmen über Farbe,
Helligkeit, Detail und Form; siehe Stil-Inventur unten). Diese Vorgabe ist dieser Maßstab. Jedes Asset, jedes
Bauskript und jede Lichteinstellung wird daran gemessen; was messbar ist, prüfen Tests.

Bezugsbilder aus Witcher 3 dienen nur dem Vergleich und kommen nicht ins Repository und nicht ins Spiel.

## 1. Grundsatz: malerischer Realismus

Realistische Formen und Materialien, aber gezeigt wie von einem Maler, der weiß, was er betonen will:

- **Lesbarkeit vor Rauschen.** Große, klare Tonwertflächen (Himmel, Dach, Mauer, Wiese) tragen das Bild; feine Details
  sitzen darin und zerfasern es nicht. Fotoscans mit viel Hochfrequenz werden beruhigt, wo sie flimmern oder fleckig
  wirken.
- **Farbe mit Absicht.** Kräftiger als Fotos, aber nie bunt: satte Grüntöne, tiefer Himmel, warmes Licht. Jede Region
  hat eine eigene Grundstimmung (Abschnitt 3).
- **Licht erzählt.** Warmes Sonnenlicht gegen kühle Schatten, goldene Stunden, Dunst und Lichtstrahlen. Das Licht ist der
  wichtigste Teil des Stils, nicht die Auflösung der Texturen.
- **Alles ist von Hand gemacht und benutzt.** Keine perfekten Geraden, keine sauberen Flächen: Firste hängen durch,
  Balken sind krumm, Steine ungleich, Kanten abgestoßen, Sockel verschmutzt, Holz vergraut.
- **Eine Hand.** Nichts darf so aussehen, als käme es aus einem anderen Spiel. Fremde Assets gehen immer durch unsere
  Werkzeuge (Farbe, Rauheit, Maßstab, Detail angleichen), nie roh ins Spiel.

### 1a. Übermalt statt fotografiert (Präzisierung vom 10.12.2026)

Rückmeldung des Entwicklers: Die Farbe ist nur ein kleiner Teil. Das Bild wirkt zu fotorealistisch und zugleich leer:
Texturen ohne Ausdruck, Flächen ohne Details, Menschen und Tiere glatt. Ziel ist der künstlerische Witcher-3-Look
(Bezug: Novigrader Markt, Velener Landschaft, Toussaint), nicht mehr Fotorealismus. Daraus:

- **Jeder Stein eigen.** Mauern und Pflaster bekommen Stein für Stein eigene Helligkeit und Wärme, aufgehellte Kanten,
  dunkle, erdige Fugen und Vertiefungen – wie einzeln angelegt. Werkzeug: `werkzeuge/stein_merkmale.py` findet die Steine
  in der Höhenkarte (Merkmalskarte `texturen/<name>_merkmale.png`, im `stein.gdshader` mit `mit_merkmalen`); die
  Geländelagen werden beim Packen übermalt (`werkzeuge/gelaende_lagen.py`, `UEBERMALEN`).
- **Große, lesbare Formen.** Steine eher groß als klein (Mauerquader um 20–40 cm, Feldsteinpflaster), das feine
  Fotokorn gedämpft (`glaettung`), damit nicht Rauschen, sondern Form das Bild trägt.
- **Benutzt und verschmutzt.** Höfe und Gassen sind nie überall sauber: Erde und Mist in Flecken zwischen den Steinen,
  Schmutz und Schutt am Mauerfuß, Laufwege. Wände mit Feuchte am Fuß, Laufspuren, Moos auf Kronen.
- **Dicht ausgestattet.** Kleinkram, wo gearbeitet und gelebt wird (Stroh, Säcke, Werkzeug, Töpfe, Unkraut in Fugen).
- **Charakter statt glatt.** Figuren in Lagen mit Gebrauchsspuren, Gesichter mit Alter und Wetter; Tiere mit Fellzeichnung
  und Unterschieden.

Vorgehen: zuerst eine **Musterecke** (Oberburg-Hof Drachenstein) so weit wie möglich auf dieses Niveau, dann auf
Drachenstein, die Welt und die anderen Burgen übertragen. Reihenfolge: Mauern und Flächen, Ausstattung, Menschen, Tiere.

## 2. Licht und Atmosphäre

| Thema | Regel |
|---|---|
| Sonne und Schatten | Sonne warm (etwa 5200–5800 K am Tag, tiefer zur goldenen Stunde), Himmelslicht in den Schatten kühl-bläulich. Schatten nie schwarz, aber deutlich dunkler als Licht (Kontrast der Szene gut sichtbar). |
| Tonemapping | Filmisch (AgX), Belichtung so, dass Mauern im Sonnenlicht Zeichnung behalten und Schatten nicht absaufen. Augenanpassung beim Wechsel innen/außen. |
| Farbabstimmung | Je Region und Tageszeit eine eigene Farbabstimmung (Gradierung über Kurven oder Nachschlagetabelle), nicht ein Wert für alles. |
| Luftperspektive | Ferne wird heller, blauer und weicher; gegen die Sonne golden. Burg auf 500 m klar als Silhouette, Berge auf 5 km fast Himmelsfarbe. |
| Himmel | Wolken mit Form und Licht (angestrahlte Ränder, dunkle Unterseiten), Sonnenauf- und -untergang farbig. Der Himmel nimmt oft ein Drittel des Bildes ein und muss tragen. |
| Lichtstrahlen und Nebel | Volumetrischer Dunst maßvoll: Strahlen durch Laub und Fenster, Bodennebel am Morgen, Rauch aus Kaminen. Nie als grauer Schleier über allem. |
| Nacht | Mondhell und blau, Umrisse lesbar; Fackeln und Fenster als warme Inseln. Nicht schwarz. |
| Nachbearbeitung | Leuchten (Glow) nur an hellen Lichtquellen und Himmel, leichte Vignette, keine chromatische Aberration, kein Körnchen. Kantenglättung so, dass Laub und Haare nicht flimmern. |

## 3. Regionale Stimmung

Jede Region bekommt eine Grundstimmung aus Klima und Lage (Lore-Bibel), umgesetzt über Licht, Nebel und
Farbabstimmung, nicht über andere Materialien allein. Erste Festlegung, im Spiel abzustimmen:

| Region | Stimmung |
|---|---|
| Drachenstein (Küste, Burgfeste) | klar und salzig: kräftiger Himmel, kühles Meer, warmer Stein im Sonnenlicht, Seedunst in der Ferne |
| Küstenweg, Hafen | wie Drachenstein, feuchter: mehr Dunst, nasse dunkle Steine am Wasser |
| Schwarzer Bergfried (Insel im Meer) | herb und windig: dunkler Stein gegen hellen Seehimmel, Gischt, kühles Licht |
| Riverlock (Schlucht und Fluss) | weich und grün: feuchter Dunst über dem Wasser, sattes Grün, Licht fällt schräg in die Schlucht |
| Ashenveil (Nebelmoor) | düster: gedämpfte Farben, schwerer Himmel, Nebel über dem Moor |
| Gravecrest (eisiger Felssporn) | kalt und klar: Schnee und graues Gestein, harte Schatten, dünne Luft, blaues Licht |
| Gravemarch (Tal mit Sümpfen) | feucht und trüb: braun-grünes Sumpfland, tiefer Dunst in den Gräben, gedämpfte Sonne |
| Straßen und Wälder | je nach Landschaft zwischen den Nachbarregionen; Wald mit grünem Dämmerlicht und Lichtflecken |

## 4. Material und Farbe (messbar)

Werte als sRGB-Helligkeit der Albedo (0–255), gemittelt über die Textur. Sie gelten für alle Quellen gleich und werden
geprüft (geplant: Test über alle Materialien, Abschnitt 8).

| Materialart | Albedo-Mittel | Rauheit | Anmerkung |
|---|---|---|---|
| Erde, Weg, Schlamm | 50–115 | 0,8–1,0 | nass dunkler und glatter (Wetter) |
| Gras, Laub | 45–110 | 0,6–0,9 | Farbe je Pflanze leicht streuen, nie einheitlich |
| Naturstein, Mauer | 80–170 | 0,7–0,95 | Sockel dunkler und grünlich (Spritzwasser, Moos) |
| Putz, Kalk | 150–210 | 0,8–0,95 | nie reinweiß; verschmutzt nach unten und unter Traufen |
| Holz, verwittert | 70–140 | 0,7–0,95 | außen vergraut, innen und geschützt warmbraun |
| Holz, neu oder geölt | 60–130 | 0,5–0,8 | |
| Dachziegel, Schiefer, Stroh | 50–140 | 0,7–0,95 | Moos und Flechten an der Nordseite |
| Stoff | 40–190 | 0,8–1,0 | Farben gedeckt (Pflanzenfarben), Akzente sparsam; Gebrauchsspuren |
| Eisen, Stahl | 90–160 | 0,3–0,7 | metallisch; nie chromglatt, Rost und Schmutz in Ecken |
| Haut | nach Hautton | 0,5–0,7 | |

Ergänzt mit M1 (Werte in `daten/materialarten.json`): Sand 95–180 / 0,8–1,0; Rinde 45–110 / 0,75–1,0; Schnee
180–240 / 0,6–0,9. Höchste mittlere Sättigung (HSV) je Art: Metall 0,3, Putz (Kalk mit Erdpigmenten) 0,32, Stein 0,35, Sand und Rinde 0,4, Erde,
Holz und Dach 0,45, Gras und Laub 0,55, Stoff 0,6.

Ergänzt mit A1 (Fotoscans der Waren): Speisen (Obst, Gemüse, Brot) 40–170 / 0,4–0,9, Sättigung bis 0,8 (ein Apfel ist
rot, das bleibt).

Allgemein: Kein Material unter 25 oder über 235 (außer Schnee, Kohle, Lichtquellen). Sättigung natürlicher Stoffe
mäßig; die Kraft der Farbe kommt aus Licht und Farbabstimmung, nicht aus übersättigten Texturen.

**Texeldichte**: Umgebung nah etwa 5 Pixel je cm (512 px/m), Ausstattung und Figuren in Greifnähe etwa 10 px/cm. Größere
Sprünge zwischen Nachbarn (Fels neben Mauer, Kiste neben Fass) fallen auf und werden vermieden.

**Maßstab**: Türen etwa 1,9–2,1 m, Stufen 15–20 cm, Fässer, Kisten und Möbel in echten Maßen. Nichts wird größer
gebaut, damit es aus der Ferne lesbar ist; Lesbarkeit kommt aus Kontrast und Silhouette.

## 5. Form und Verwitterung

- Bauskripte erzeugen nie exakte Geraden in sichtbaren Kanten: leichte Durchbiegung (First, Traufe, Balken), Versatz
  einzelner Steine, schiefe Pfosten, ungleiche Fugen. Stark genug, um handgemacht zu wirken, schwach genug, dass es
  baulich glaubwürdig bleibt.
- Verwitterung folgt Ursachen: Wasser läuft unter Simsen und Fenstern ab, Schmutz sammelt sich am Sockel und in Ecken,
  Moos an Nord- und Schattenseiten, Abrieb an Türen, Stufen und Griffen.
- Übergänge statt Nähte: Wo Mauer auf Boden, Weg auf Wiese, Dach auf Wand trifft, gibt es Übergänge (Schmutz, Gras,
  Geröll, Decals), keine harte Linie.

## 6. Vegetation

Dicht, bewegt und vielfältig: Gras mit Wind und Farbstreuung, Blumen und Kräuter in Gruppen, Unterwuchs unter Bäumen,
Büsche an Mauern und Wegrändern. Boden ist nie kahl, außer wo er benutzt wird (Wege, Plätze, Höfe). Bäume mit klarer,
lesbarer Krone und Lichtdurchlass.

## 7. Figuren und Tiere

Realistische Proportionen und Gesichter mit Charakter (Alter, Wetter, Arbeit sichtbar). Kleidung in gedeckten Farben
mit wenigen Akzenten (Wappenfarben, Festtagskleidung), immer getragen und benutzt. Bewegung schwer und geerdet: Gewicht
auf den Füßen, keine Spielzeugbewegungen. Tiere im selben Realismus wie Menschen.

Was diesen Stil heute am stärksten bricht (Inventur 5.12.2026, Abschnitt 9): stilisierte Low-Poly-Teile aus Quaternius
(Tiere, Kinder) und Animationen, die für stilisierte Figuren gemacht sind.

## 8. Prüfung

- **Blickpunkte**: der Foto-Rundgang (`werkzeuge/rundgang/`) ist die Bildgrundlage. Jede Stilarbeit wird an denselben
  Blickpunkten vorher und nachher verglichen.
- **Materialtest** (`tests/test_material.gd`, seit M1): ordnet jede Farbtextur der Umgebung und Ausstattung über
  `daten/materialarten.json` einer Materialart zu und prüft Helligkeit, Sättigung und Rauheit gegen Abschnitt 4, bei
  den Baumaterialien (`material/*.tres`) mit ihrem Farbton. Neue Assets ohne Zuordnung oder außerhalb der Bereiche
  fallen durch; `werkzeuge/angleichen.py` schiebt sie hinein (die Ladewerkzeuge rufen es selbst auf). Offen: Texeldichte,
  Farben, die Skripte zur Laufzeit setzen (Häuser, Ausstattung aus Klötzen), Figuren und Tiere (T1).
- **Sichtprüfung** durch den Entwickler im Spiel bleibt das letzte Wort; die Tests verhindern Rückfälle.

## 9. Stil-Inventur

Siehe `docs/stil-inventur.md` (Bestand, Stilbrüche, Reihenfolge der Arbeiten).
