# Mängelliste Burgfeste Drachenstein

Grundlage: Foto-Rundgang vom 19.11.2026 (21 Blickpunkte, je einmal **Hoch** und **Episch**, 1280×720, Referenzrechner)
und die Messung `docs/messungen/messung_drachenstein_episch_2026-11-19T16-45-32.txt`. Bilder der Luftansichten:
`docs/bilder/rundgang-2026-11-19/`. Blickpunkte: `werkzeuge/rundgang/drachenstein.json`.

Stand: **behoben** (im Code geändert, im nächsten Rundgang zu bestätigen), **offen**, **prüfen** (Ursache unklar).

## Zuerst: Hoch und Episch sehen fast gleich aus

Episch läuft mit 89 fps (Grafikkarte 10,4 statt 5,0 ms, Draw Calls +77 %, Grafikspeicher +390 MB). Auf den Fotos ist
der Unterschied zu Hoch trotzdem kaum zu sehen: etwas weichere Schatten, sonst nichts. Der Engpass ist also nicht die
Einstellung, sondern der **Inhalt**: Modelle, Materialien, Gelände und Belebung. Daraus folgt die Reihenfolge unten:
erst Fehler, dann Welt und Fernsicht, dann Modelle und Materialien.

## A. Werkzeug und Blickpunkte

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M11 | alle | Entwickler-Einblendung („Ort … Blick …“) unten links in jedem Foto | Rundgang blendete nur das HUD aus | behoben: alle Bildschirmebenen aus |
| M32 | 10_suedtor, 20_ordensvorwerk | 10 im dritten Rundgang wieder dunkel, 20 nur Laub | 10: unter einem Vordach ohne Kollision (die Sonde sah es nicht); 20: Kamera in Augenhöhe im Gebüsch vor dem Vorwerk | behoben: 10 von außen vor dem Tor (der Torweg führt nach Osten zum Küstenweg), 20 aus 17 m Höhe über die Büsche |
| M27 | 10_suedtor, 11_nordtor | Bilder fast schwarz (auch im zweiten Rundgang) | Kameras standen unter dem Gelände bzw. 15–20 m neben der Gasse **in Häusern** | behoben: Standpunkte per Sonde gesucht (mitten in der Gasse, freie Sicht aufs Tor); das Werkzeug warnt jetzt bei Kamera unter dem Gelände und bei Blick, der nach weniger als 6 m verdeckt ist |
| M28 | 19_uebungsplatz | Übungspuppe füllt das Bild, riesiges Namensschild | Kamera 2 m vor der Puppe; Namensschilder der Gegner ohne Sichtweite | behoben: Kamera höher; Namensschilder der Gegner wie bei Personen nur bis 14 m |
| M29 | 07_bergfried_dach | Brüstung verdeckt den Blick auf die Burg | Kamera knapp über dem Feuerbecken | behoben: Kamera 2 m höher |
| M31 | 07_bergfried_dach | riesiges Schild „Schwarzer Bergfried“ über dem Kopf | Ortsschild 76 m hoch, sichtbar bis 70 m, also auch auf dem Dach | behoben: erst ab 35 m Abstand sichtbar |
| M25 | 06_luft_abendlicht | Bild ist schon Nacht statt Abendlicht | Die Sonne geht um 18 Uhr unter, der Blickpunkt stand auf 18:30 | behoben: 17 Uhr |
| M26 | 10_suedtor | Torweg und Fassaden tagsüber fast schwarz | nicht die Beleuchtung, sondern M27 (Kamera im Haus) | behoben mit M27 |

## B. Welt, Meer und Fernsicht

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M1 | 03, 04 | Weltrand: Das Meer endet, dahinter brauner Abgrund | Meeresfläche nur 2800×1800 m | bestätigt behoben: Fernmeer 16 km bis zum Horizont. Nachgebessert: gepunktete Naht (beide Flächen gleich hoch; das Fernmeer liegt jetzt 0,5 m tiefer und überlappt) und brauner Streifen am Horizont hinter der Sichtweite (Himmel unter dem Horizont jetzt meerfarben) |
| M2 | 01–05 | Meer mit regelmäßigen schrägen Streifen | Farbe aus einer einzigen Sinuswelle | behoben: Wellen aus vier Rauschlagen in verschiedenen Richtungen, große weiche Farbflecken statt Bänder |
| M9 | 04 | großer weißer Sonnenfleck auf glattem Wasser | glatte Fläche, Rauheit 0,12 | behoben: gekräuselte Oberfläche, die Sonne glitzert als Bahn |
| M3 | 01–05 | milchiger, beiger Dunst, flaue Farben (Hoch genauso wie Episch) | Tiefennebel 0,0006 und Höhennebel 0,0008, nicht der Lichtnebel von Episch | behoben: halbiert (0,00025 / 0,0004); im Rundgang bestätigen |
| M5 | 01–04 | Gebirgsrahmen wirkt wie senkrechte Kulissenwände mit Schneekante | Geländeerzeuger: gerades Band von 130–230 m, darin der Anstieg auf eine fast flache Hochfläche (120–210 m); am Kartenrand brach der Nordzug ab, dahinter leerer Himmel | behoben: Fuß unregelmäßig (springt bis 90 m zurück), Vorberge, dahinter Bergstöcke mit geschwungenen Graten und Tälern (Gratrauschen mit verzerrten Koordinaten), volle Höhe erst am Rand der Region, steile Hänge per Erosion abgetragen (über 45°); Sättel an beiden Pässen; der Nordzug taucht im Osten ins Meer ab. Neu: **Fernberge** (`szenen/welt/fernberge.gd`) bis 3,5 km hinter dem Rand, nach außen höher (bis 600 m), Kamera-Sichtweite 8 km; Schnee erst ab 190 m (Fernberge ab 380 m). Vorher/nachher (Probeszene nur mit Gelände, ohne SDFGI): `docs/bilder/gebirge-2026-11-19/` |
| M6 | 01–05 | Landschaft gleichförmig grün, wenige kegelförmige Bäume | einfache Baummodelle, kaum Wiesen-, Feld- und Bodenunterschiede | Bäume behoben (siehe M20). Felder behoben: Streifenflur an den Landstraßen und um das Ordensvorwerk (`werkzeuge/bau/teil_flur.py`, Flurkarte `daten/gelaende/flur.png`): 31 Blöcke mit 128 Streifen aus Acker (Furchen in Farbe und Normale), Getreide (goldene, hohe Halme), Weide (kurz) und Wiese (einzelne gelbe und weiße Blüten in Nestern, aus der Ferne nur als Schimmer); Getreide ungleich reif. Die Blöcke bleiben frei von Bäumen und Büschen (`baumfrei_vielecke`), Halme wachsen dort weiter. Bild: `docs/bilder/landschaft-2026-11-21/` |
| M8 | 01–04 | Küste als glatte Kante mit Sandstreifen | Ostküste fiel über 110 m flach zum Wasser ab, das Ufer der Bucht als 14 m breiter Abhang; Sand allein nach der Höhe | behoben: Ostküste fern vom Küstenweg als Klippe (Land 8–17 m über dem Wasser, ausgefranste Kante, kleine Strandbuchten), Ufer der Bucht steil und fern der Wege um 3–9 m angehoben; Sand nur noch auf flachem Ufer; die Fels-Haut aus Klippenscans steht jetzt auch an den Klippen der übrigen Küste. An den Landstraßen am Westufer der Bucht bleibt ein flaches Ufer. Bilder: `docs/bilder/kueste-2026-11-20/` |

## C. Stadt

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M4 | 01–04 | Dächer blass beige und gleichförmig | Die Ziegeltextur mittelt sich (helle Fugen und Flechten) aus der Ferne zu Beige; die Stadt baute nur Ziegel (`nur_ziegel`) | behoben: Ziegel kräftiger rotbraun in drei Tönungen je Hausvariante (rotbraun, dunkel gealtert, heller orange), die Stadt mit Schiefer im Wechsel (wie die Hausform es vorsieht, etwa ein Viertel); auch die Burgbauten (`material/dach.tres`) wärmer |
| M12 | 08, 21 | grauer Hügel mitten auf der Marktstraße | Geländebuckel von 1,5 m bei (143, 141): Der Erzeuger zog das feine Rauschen je Gasse erneut ab, an Kreuzungen mehrfach | behoben: in der Stadt nur einmal geglättet, Gelände neu erzeugt (Gassen bis 1,6 m tiefer bzw. 1,1 m höher); der Baucache prüft jetzt auch die Geländedaten |
| M13 | 09_st_marien | Haus und Kirche stehen auf Gras, Sockel ungleich hoch | Pflasterfläche reicht nicht bis St. Marien | behoben mit M37: zwischen Häusern und Kirche Pflaster bzw. festgetretene Erde; die Sockel stehen gleichmäßig auf (geprüft im Bild an St. Marien, `docs/bilder/stadt-2026-11-21/s2_st_marien_vorher_nachher.jpg`) |
| M14 | 08, 09 | große leere Fachwerkflächen, Giebelseiten ohne Fenster | Hausbau setzt Fenster nur an die Traufseiten; an den Schmalseiten nur Ständer und Rähm | behoben: Fachwerk rundum mit Riegeln, Streben, Kopfbändern, Andreaskreuze in jeder zweiten Brüstung; Fenster im Giebeldreieck (eines, bei breiten Giebeln zwei). `stadthaeuser.gd` baut die Seiten nach ±x mit denselben Funktionen, um 90° gedreht (`_quer`) |
| M15 | 08, 12 | Tauben und Möwen als flache Klötze | einfache Platzhaltermodelle | behoben: runde Formen (`szenen/figuren/vogelform.gd`): Körper und Kopf als Ellipsoid, Schnabel als Kegel, Flügel und Schwanz als Federflächen, Beine; Möwen mit schwarzen Flügelspitzen |
| M16 | 08 | dunkler Fleck auf dem Marktpflaster | eine Pfütze (Ausstattung Art 30): drei kreisrunde, fast schwarze, undurchsichtige Scheiben, die Schatten warfen | behoben (`ausstattung.gd`): unregelmäßige Flecken mit feuchtem Rand, halb durchsichtig (das Pflaster scheint durch), spiegelnd, ohne Schattenwurf |

## D. Burg

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M7 | 01–05 | Fels zwischen den Burgmauern wirkt wie grauer Kies | Felsmassiv: 1-m-Netz aus kantigen Felsbänken | behoben (10.12.2026): Brocken aus Fotoscans vor den Stufen, dazu aufgerichtete Felswand-Platten an den steilen Stufen und Hängen (siehe M18); aus der Luft Felsbänke statt Kies |
| M17 | 14, 15 | glatte, graue Felsflächen am Sockel unter den Hofmauern | Felssockel: erzeugte Wand mit großen flachen Dreiecken | behoben (10.12.2026): Fels-Haut neu aus drei aufgerichteten Felswand-Scans (die Scans liegen 30–45° gekippt; `werkzeuge/bau/fels_wandlage.py` misst die Drehung, deshalb standen sie früher wie Regalbretter ab). Die erzeugte Wand ist nur noch der glatte Grund dahinter; auch am Küstenfels |
| M18 | 14_fuss_der_rampe | Felsen grob facettiert, flächig | Felsmassiv: Stufen zwischen den Felsbänken als große Dreiecke | behoben (10.12.2026): Felswand-Platten (`felsmassiv.gd`) an steilen Stufen und auf steilen Hängen neben Rampe und Wegen; flache Kuppen bleiben glatt |
| M19 | 14_fuss_der_rampe | Stützmauer: Textur gestreckt und verwaschen | `stein.gdshader` projizierte entlang der Weltachsen: Auf schräg stehenden Mauern wurde der Stein gestreckt und doppelt überblendet | behoben: Wände werden entlang der Wand projiziert (waagrecht die Wandrichtung, senkrecht die Höhe), für alle Mauern der Burg |
| M20 | 15, 20 | Laubbäume als Low-Poly-Klumpen | einfache Baummodelle (Kegel und verbeulte Kugeln aus bewuchs.gd) | behoben: Bäume aus Fotoscans von Poly Haven (Tanne, junge Tanne, drei Laubbäume; `modelle/baeume/`), aufbereitet mit `werkzeuge/baum_laden.py`: Holz vereinfacht, Laub als Karten mit einem Atlas aus den echten Blättern; nah 3700–5500 Dreiecke, ab 160 m eine leichte Fassung (ein Material); Büsche aus der Krone eines Laubbaums. Wind: `szenen/welt/baum.gdshader` (der Baum wiegt sich mit der Höhe, das Laub flattert, gegen die Sonne scheint es durch). Bilder: `docs/bilder/baeume-2026-11-20/` |
| M21 | 16, 17, 18 | Höfe groß und leer | Belebung fehlt; alle Werkplätze standen am Hofrand, die Mitten waren leer | behoben (erste Runde): neun neue Stücke (`ausstattung.gd` 40–48: Werkbank, Sägebock mit Stamm, Zielscheibe, Gemüsebeet, Bank, Tisch mit Bänken, Hackklotz, Steinmetzplatz, Rüstungsständer). Vorburg: Hackplatz; Mittelburg: Zimmerplatz in der Hofmitte; Oberburg: Küchengarten, Steinmetz, zwei Marktstände in der Mitte; Palas: Übungsplatz der Knappen in der Mitte; in jedem Hof eine Bank und unter der Hoflinde ein Tisch. Dazu 15 Leute: Holzhacker, Zimmermann mit Lehrling, Gärtnerin, Steinmetz, Händlerin mit Kundin, zwei Knappen, sechs Leute bei der Rast (`teil_burgleben.py`). `werkplatz()` sucht jetzt auch frei im Hof (`mitte=True`: zuerst dort). Zweite Runde: Leiterwagen (Art 49) mit Zugpferd, Ladung und halb zurückgeschlagener Plane mitten in Vorburg, Mittelburg und Oberburg, je ein Fuhrmann dabei und Knechte, die vom Wagen zur nächsten Haustür tragen; Hühner picken am Wagen; im Palashof zwei Reitpferde am Anbindebalken mit Pferdeknecht und ein Wachtisch mit zwei würfelnden Wachen. Gruppen „frei im Hof“ suchen zuerst nahe der Hofmitte; die Blickpunkte des Foto-Rundgangs bleiben 8 × 8 m frei |

## E. Hafen

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M10 | 01–04 | Schiffe und Kräne aus der Luft nicht zu sehen | Ausstattung blendet nach 220 m aus, Zellen laden ab 240 m | behoben: Koggen bis 1400 m, Kräne und Prahme bis 900 m sichtbar, immer geladen |
| M22 | 12_drachenkai, 01–05 | Hafenwasser hell türkis wie ein Schwimmbecken, auch das offene Meer | Grundfarbe des Wassers ein helles Cyan, von der Sonne aufgehellt; keine Tiefe, keine Durchsicht, kein Ufersaum | behoben (`wasser.gdshader`): dunkles Blaugrün, Wassertiefe aus der Höhenkarte des Geländes (die Bildschirm-Tiefenkarte war im Fotoskript leer, deshalb nicht genutzt): flach durchsichtig und grünlich über dem Grund, tief fast schwarz, Gischt am Ufer; Hafenbecken, Kanal und Untergrundhafen trüb grünlich-grau und ruhiger. Bilder: `docs/bilder/hafen-2026-11-20/` |
| M23 | 12, 13 | Schiffe kastenförmig, Segel fehlen | einfache Modelle | behoben (`ausstattung.gd`): Rumpf mit geraden, schrägen Steven und Klinkerplanken (glatte Außenhaut), Barghölzer, Kiel, durchgesteckte Decksbalken; Kastelle als Plattformen mit Brüstung, Pfosten und Handlauf, Tür im Achterkastell; Heckruder mit Pinne; Mastkorb, Wanten mit Webeleinen, Stagen, Brassen, Schoten; gestreifte Segel (Leinen und Rotbraun): in der Bucht voll gebläht, im Hafen aufgetucht mit Zeisingen oder lose zum Trocknen gesetzt (neue Art 39). Auch Ruderboote und Prahme haben den neuen Rumpf |
| M24 | 12 | Kai sandfarben und glatt | Die Kaikante ist die 4 m breite Krone der Kaimauer, mit Bruchstein im 2-m-Raster, von oben wie Sand | behoben: `stein.gdshader` kann Oberseiten mit eigenen Steinen belegen (`mit_deckel`); die Kaikrone trägt große Steinplatten, weniger Moos (`material/kai.tres`, erzeugt von `werkzeuge/texturen_erzeugen.py`, `DECKEL`) |


## E2. Neu aus dem Rundgang vom 20.11.2026 (Hoch)

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M33 | 10_suedtor, 15, 17 | Rundtürme (am Südtor, an den Höfen) mit senkrecht gestreckter, verschmierter Textur | Folge der M19-Korrektur: Die Koordinate „entlang der Wand“ ist rund um einen Zylinder überall gleich, die Steine wurden zu senkrechten Streifen | behoben (`stein.gdshader`): gekrümmte Flächen (Änderung der Normale je Meter) bekommen wieder die Projektion entlang der Weltachsen, gerade Mauern behalten die Wandprojektion. Bild: `docs/bilder/hafen-2026-11-20/t1_suedtor_vorher_nachher.jpg` |
| M34 | 14_fuss_der_rampe, 16_mittelburg | graue Felsbrocken stoßen durch die Zwingermauer und ragen über die Mauerkrone | Das Felsmassiv (`felsmassiv.gd`) hebt den Felsgrund mit Blöcken bis 4,5 m über das Gelände und kannte die Mauern nicht; die Mauer an der Rampe ist eine Brüstung (Futtermauer), kein Mauerring | behoben: Das Bauskript sammelt alle Mauerzüge und Brüstungen (`MAUERLINIEN`, 218 Stücke im Burgbezirk) und gibt sie dem Felsmassiv; daneben bleibt der Fels ein flacher Sockel (0,4 m an der Mauer, volle Höhe erst ab 7 m), keine Brocken näher als 4 m. Nachgebessert (Rundgang 21.11.): Auch die Burgwege (110 Stücke) begrenzen den Fels, auf 14 m Breite; am Hang unter der Rampe standen sonst noch mannshohe, kantige Felszacken. Bild: `docs/bilder/hafen-2026-11-20/z1_rampe_vorher_nachher.jpg` |
| M35 | 01, 03, 05 | kleine flache Sandinseln im Meer vor der Mole | Die Felsufer der Bucht (M8) hoben einen 40 m breiten Streifen außerhalb des Bucht-Vielecks um 3–9 m an; das Vieleck endet im Osten aber im offenen Meer: ein Wall von Nord nach Süd knapp unter dem Wasser, stellenweise darüber | behoben (`gelaende_erzeuger.gd`): angehoben wird nur, was schon über dem Wasser liegt; der Meeresboden fällt jetzt gleichmäßig von −24 auf −32 m. Bild: `docs/bilder/hafen-2026-11-20/d1_draufsicht_vorher_nachher.jpg` |
| M36 | 12_drachenkai | Möwen liegen wie weiße Fische auf dem Kai | Sitzende Möwen ohne Beine, waagrecht und halb im Boden, Kopf in Linie mit dem Körper; die gefalteten Flügel zeigten nach vorn zum Kopf statt nach hinten | behoben (`moewen.gd`): Sie stehen auf Beinen, der Körper vorn leicht angehoben, Kopf auf dem Hals, die grauen Flügel an der Schulter angesetzt und über dem Rücken nach hinten gelegt, die schwarzen Spitzen über dem Schwanz; im Flug Beine eingezogen und Flügel wieder voll lang (vorher blieben sie nach dem ersten Landen halb so lang) |
| M38 | 13_untergrundhafen | Wasser im Untergrundhafen schwarz-weiß gefleckt (seit dem neuen Wasser) | Unter der Burg liegt das Gelände über dem Wasserspiegel; der Shader hielt das für Strand und malte Gischt | behoben: Liegt das Gelände mehr als 0,6 m über dem Wasser, gilt das Wasser als tief (Gang oder Halle im Fels) |
| M39 | 02–05 | Meeresgrund schimmert durch: helle Streifen, Sandbänke, Kante zum Fernmeer in der Draufsicht | Der Meeresboden ist eine flache Platte in 4 m Tiefe mit einer senkrechten Stufe auf 12 m; das Wasser war bis dahin durchsichtig | behoben: Sichttiefe 1,4 m, ab 3 m Tiefe ganz undurchsichtig; der Grund ist nur an Stränden zu sehen. Die helle Linie in der Draufsicht war der Wall aus M35 |
| M40 | 20_ordensvorwerk | Kamera steckt im Laub; im Hof des Vorwerks stehen Bäume, die Kronen ragen über die Mauern | Das Vorwerk fehlte in den baumfreien Flächen des Bewuchses; die Bäume sind seit M20 höher | behoben: Vorwerk (mit 2 m Rand) baumfrei; Blickpunkt 20 aus 32 m Höhe von Südosten über die Baumkronen (`werkzeuge/rundgang/drachenstein.json`) |
| M41 | 13_untergrundhafen | eine Platte ragt aus den Prahmen | Die rechteckige Ladefläche (3,8 × 10 m) war breiter als der neue, spitz zulaufende Rumpf (M23); der Staken stand 3,5 m schräg in die Luft | behoben (`ausstattung.gd`): Ladung steht auf dem Deck des Rumpfs, Staken längs abgelegt |
| M37 | 11_nordtor | Gasse endet an Häusern in Wiese (Gras zwischen den Häusern in der Stadt) | In der Stadt war nur die Wegemaske gepflastert; zwischen den Häusern lag Gras mit ein paar Erdflecken | behoben (`gelaende_material.gdshaderinc`): zwischen den Häusern festgetretene Erde, in Flecken gepflasterte Höfe, Gras nur noch in einzelnen Gärten. Bilder: `docs/bilder/stadt-2026-11-21/` |

## F. Figuren und Tiere

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M30 | 15, 16, 18 | Pferde einfarbig braun, Figuren aus der Nähe einfach | Modelle aus Detailstufe 3 | teilweise: Pferde realistisch (T1, CC BY), sechs Fellfarben je nach Platz (Brauner, Fuchs, Rappe, Falbe, Dunkelbrauner, Schecke; `tier.gd`); Figuren aus Persona. Ausstattung: erste Stücke aus Fotoscans (Fass, Kisten, Korb, Werkzeug, Schild, Laterne, neu Eimer, Waschzuber und Hocker; `werkzeuge/modell_laden.py`, `docs/grafik-richtung.md`) |

## G. Echtheit (Runde vom 26.11.2026: „wie eine echte Burg“, Maßstab Kingdom Come 2)

| Nr. | Foto | Befund | Ursache | Stand |
|---|---|---|---|---|
| M42 | 16, 17, 18 (Hofbilder vom 21.11.) | Höfe als große, völlig gleichmäßige Pflasterflächen | Geländeshader: Burghof = Pflaster überall | behoben (`gelaende_material.gdshaderinc`): am Hofrand (Maske ringsum in 2,5 m abgetastet) Erde, Feuchte und Unkraut in Büscheln; ausgetretene Bahnen, kleine Erdlücken zwischen den Steinen, Matschflecken mit Pfützen (glatt und spiegelnd), Strohhalme im Dreck (nur nah) |
| M43 | 14–18 | Mauern glatt und überall gleich | Steinshader ohne Spuren der Bauzeit | behoben (`stein.gdshader`): Rüstlöcher in Reihen (Gerüstlagen alle 1,32 m, etwa jede dritte Stelle, ganze Lagen ohne), darunter helle Laufspuren; Flickstellen (spätere Ausbesserungen in hellerem Stein). Nur Mauer, Bruchstein und Basalt, nicht die hellen Gewände |
| M44 | 16, 17, 18 | an den Hofmauern nur Häuser, keine einfachen Holzbauten | – | behoben (`ausstattung.gd`, Art 53/54): Mauerschuppen mit Schindeldach auf Mauerlatte und Kragsteinen, Pfosten auf Steinsockeln mit Kopfbändern, Bretterwände; darin Brennholz, Fässer, Wagenrad, Werkzeug. Fünf Stück in Oberburg und Palashof (an den übrigen Mauern stehen schon Häuser) |
| M45 | 16 | nichts zeigt, dass an der Burg gebaut wird | – | behoben (Art 55): Baugerüst vor der Hofmauer der Mittelburg (Standbäume, Streichstangen, Netzriegel in den Rüstlöchern, Flechtwerk, Streben, Leiter, oben frische Quader, am Fuß Quader, Mörteltrog, Eimer) |
| M46 | 12, 15–19 | Wachen barfuß, Kettenhemd endet mitten am Oberschenkel, Eisenhut wie Chrom-Plastik | Füße des Grundkörpers mit Zehen; Kettenhemd-Schoß kurz; Hut aus Kugel und Zylinder | behoben (`docs/grafik-richtung.md`, fünfte Runde): Wendeschuhe, Haubert bis zum Knie, Kesselhut mit Nieten und Polsterhaube |
| M47 | alle | kein Ton: kein Wind, keine Schritte, kein Hämmern, keine Glocken | Das Spiel hatte bisher keine Geräusche | behoben (erste Runde, `docs/technik-weg.md` „Geräusche“): Wind, Vögel, Brandung, Feuer, Amboss, Glocken, Schritte, Tore, Türen, Kampf. Ton-Regler im Menü. Offen: Tiere, Markt, Hall (der Esel hat noch keinen Ruf) |
| M48 | 18, 19 | Palashof und Übungsplatz: riesige leere Pflasterflächen | Werkplätze stehen am Rand, die Mitte bleibt frei | behoben (erste Runde): Misthaufen mit Forke und Jauchepfütze (Art 56) und Karren in Vorburg und Mittelburg, Kräutergärten im Flechtzaun aus Weidenruten (Art 57) mit zwei Beeten in Oberburg und Palashof (dort zwei), Fässerlager in Mittelburg, Oberburg und Palashof |
| M49 | – | Rundgang-Fotos im Container: Stücke und Leute fehlten auf den ersten Bildern | Die Ausstattung meldet ihre Zellen erst an, wenn alles auf dem Boden steht; die Körper der realistischen Menschen laden im Hintergrund | behoben (`rundgang.gd`): wartet auf die Ausstattung und auf die Körper der Figuren nahe der Kamera (bis 40 s je Blickpunkt) |

## H. Rückmeldung aus dem Spiel (26.11.2026, Bilder vom Referenzrechner)

| Nr. | Befund | Ursache | Stand |
|---|---|---|---|
| M50 | schwarze Quadrate auf den Mauern | Rüstlöcher (M43) zu dunkel und zu viele | behoben: abgeschaltet |
| M51 | Glockenton zu basslastig | Unterton so laut wie die Nominale, Glocke in G3 | behoben: Unterton leise, Nominale und obere Teiltöne tragen, D4/D5 |
| M52 | Schritte zu leise, passen nicht zur Bewegung | Schritte nach zurückgelegter Strecke | behoben: Schritte, wenn ein Fuß aufsetzt (Fußknochen der Animation), 3 dB lauter |
| M53 | Sprint hängt, die Figur gleitet | Tempo je Bild gemessen: bei mehr Bildern als Physikschritten sprang es zwischen 0 und dem Doppelten, die Animation wechselte ständig | behoben: Tempo nur bei Lageänderung, Spielraum an den Grenzen |
| M54 | Stoff zittert statt zu schwingen | Schrittweite des Stoffs mit der Bildzeit schwankend | behoben (Modul): feste Schrittweite, Ruck im Stand 0,11 statt 0,63 mm; Dämpfung verdoppelt |
| M55 | Füße verschwinden fast im Boden | Netz des Geländes liegt an Hängen höher als seine Kollision | behoben: Figuren 2,5 cm höher (im Spiel prüfen) |
| M56 | Bäume schweben teils | Stamm an einem Punkt auf den Hang gesetzt | behoben: so tief eingesunken wie der tiefste Punkt im Umkreis, dazu 10 cm |
| M57 | Menschen merkwürdig gebaut | Frauen 1,86 m (größer als Männer), aus der Skalierung aufs Becken der Animation | behoben: 1,62 / 1,74 m; weitere Proportionen offen |
| M58 | Männer mit grauen Bärten | Haarfarbe als sRGB in den linearen Farbfaktor | behoben: lineare Farbe |
| M59 | Hüte schweben oder stecken im Kopf | Hut 12 cm über dem Kopfknochen, die Köpfe sind aber verschieden hoch | behoben: auf dem Scheitel des Modells |
| M60 | Marktbrunnen zu einfach | drei Zylinder | behoben: Stockbrunnen (`marktbrunnen.gd`) mit Stufen, Becken, Säule, Röhren, Strahlen, Plätschern |
| M61 | Wasser wie ein blauer Boden | keine Spiegelung | behoben: Himmelsspiegelung nach Fresnel, feine Kräuselung nah |
| M62 | Holzfässer mit verbuggter Textur | grobe Vereinfachung (simplify_sloppy) zerriss die UV-Nähte | behoben: nahe Fassung ohne grobe Vereinfachung, 3475 statt 884 Dreiecke |
| M63 | Dach schwebt (von vorn) | Giebeldreieck endete 0,5 m unter dem Dach | behoben: Giebelwand bis an die Dachunterseite |
| M64 | Mauerstücke am Tor der Mittelburg | Brüstung der Rampe als waagrechte Stufenblöcke | behoben: Brüstung mit schräger Krone und Abdeckplatte |
| M65 | Platten statt Stoff an manchen Menschen | starre Schürzen, Wappenröcke und Talare für Berufe ohne eigenes Modell | behoben: nur noch Kleidung aus Stoff; neues Modell `wache_frau` |
| M66 | letzter Burghof: alles auf einem Haufen in der Mitte | Gruppen frei im Hof suchten alle die Mitte | behoben: Abstand zu den anderen Gruppen |
| M67 | KI der Leute zu einfach | – | erste Runde: Gruß je Tageszeit, Umschauen, Reaktion auf gezogene Waffen. Zweite Runde: Werkzeug in der Hand bei der Arbeit (Axt, Hammer, Hacke, Forke, Besen, Kochlöffel, Buch, Netz; nach Name und Beruf), Gespräche mit Inhalt (`szenen/figuren/gespraechsthemen.gd`: Wortwechsel nach Tageszeit, Alarmstufe, Beruf und Markt, als Zuruf über dem Sprecher bis 12 m, schleichend nah auch unten im Bild), Lärm (Schuss bis 60 m, Kampf bis 18 m): Bürger schreien und laufen fort, Wachen ziehen und eilen hin, danach geht jeder an seinen Platz zurück. Unterstellen bei Regen gibt es schon (ANIMA). Dritte Runde (10.12.2026): Tagesablauf für die Burgleute, Wasser holen, Holz tragen, Essen, Schlafen (siehe unten). Offen: ein Knecht ohne erreichbare Haustür (Lagerplatz in einer abgeschlossenen Ecke der Vorburg) |
| M68 | Grafik und Detail insgesamt | – | laufend; erste Runde 27.11.2026: siehe M69–M71 |
| M69 | Fels zwischen den Mauern kantig und zackig | 1-m-Netz mit flach schattierten Dreiecken, Zellenblöcke sprangen bis 2,6 m je Rasterpunkt | behoben (`felsmassiv.gd`): Höhen zweimal geglättet, weiche Normalen; gerundete, verwitterte Felsbänke |
| M70 | Mauern kahl | kein Bewuchs an den Wänden | behoben (`efeu.gd`): 82 Efeustöcke mit rund 55 000 Blättern (selbst gezeichneter Blattatlas, `werkzeuge/efeu_textur.py`), wachsen verzweigt vom Mauerfuß hinauf, meist auf der Hofseite; nicht an Toren und nicht hinter Häusern, Schuppen oder Treppen (Strahlen) |
| M71 | schwarze Quadrate auf den Mauern (trotz M50) | Rüstlöcher waren zusätzlich als schwarze Flächen in die Mauergeometrie gebaut (`burgbau.gd`) | behoben: entfernt |

## Leben in den Höfen, dritte Runde (27.11.2026)

51 Leute und 8 Tiere mehr (`teil_burgleben.py`, Ende): je Hof Plaudergruppen zu zweit und zu dritt, zwei Wäscherinnen
am Brunnen (knien, mittags zum Aufhängen), kehrende Mägde mit Besen, Boten (eilig von Tür zu Tür), zwei Ordensritter auf
gemeinsamer Runde, spielende Kinder (Vorburg, Mittelburg, Palashof), je ein Hund und eine Katze; im Palashof knien
mittags Ordensleute zur Andacht vor dem Portal der Drachenkapelle. Abends gehen alle heim. Sie halten 3 m vor den
Haustüren, damit die Türen nicht ständig aufgehen.

## Details in den Höfen (27.11.2026)

45 Stücke mehr (`teil_hofdetails.py`, neue Ausstattung 67–76): vor den Hofhäusern Regentonnen an den Ecken, Kräuterkübel,
Bänke und an die Wand gelehntes Werkzeug neben den Türen, über manchen Türen Hängeschilder (Schenke, Schuster, Bäcker);
an den Hofmauern Ecken mit Hausrat (Werkzeug, Regentonne, Eimer), ein Bienenstand, Steinlager; ein Pranger in der Vorburg,
Hundehütten, Pflastersteine bei den Steinmetzen. Der Platz vor dem Kapellenportal bleibt frei (Mittagsandacht). Die
Leute des Hoflebens halten 8 m Abstand zu den Toren (die Wachen öffnen sonst jedem, der vorbeigeht).

## Untergrund (27.11.2026)

Erste Ausbaustufe des Untergrunds (`szenen/welt/unterwelt.gd`, Lage in `werkzeuge/bau/teil_unterwelt.py`):

- **Krypta der Großmeister** unter der Drachenkapelle: Halle mit Kreuzgewölben auf sechs achteckigen Pfeilern, Rippen
  und Gurtbögen, Grabnischen in drei Reihen (Gebeine, Leichentücher, Verschlussplatten), fünf Sarkophage mit
  Liegefiguren und Inschriften (Wulfric Dane, Osmund Rhee, Hartwin Brand, Mechthild Arn und der schon bereitstehende
  des lebenden Großmeisters Ansgar Vale), Altar mit dem Totenbuch, Kerzen. Zugang über den Gruftabgang (Steinhäuschen
  mit Satteldach an der Westseite der Kapelle) und einen Vorraum.
- **Rundkammer und Beinhaus**: Kuppel mit Rippen; Gebeinstapel aus Schädeln und Röhrenknochen, Totenspruch.
- **Stufengang** hinab unter die Oberburg, **Rundkammer**, **Zisterne**: Säulenhalle mit Laufsteg, Becken mit Wasser
  und Stufen hinein, Bauinschrift; genau unter dem Ziehbrunnen der Oberburg, dessen Schacht durch das Gewölbe herabkommt
  (Seil, Eimer, Tageslicht). Eigener Zugang aus dem Hof der Oberburg (Zisternenabgang).
- **Wendeltreppe** (110 Stufen, 22 m) hinab zu einer Rundkammer und dem Stollen zum **Untergrundhafen**: Die Tür dort
  ist von der Burgseite verriegelt (Abkürzung: einmal von oben geöffnet, kommt man vom Hafen herauf).
- **Ruinen von Burg Sorrow** (um 940 verbrannt): Hinter dem Sarkophag des Wulfric Dane eine Geheimtür (erst nach seiner
  Inschrift auffindbar), ein alter Stufengang 10 m hinab, eine Halle mit eingestürzten Jochen, Schutt und geborstenen
  Pfeilern, Ruß an den Wänden, eine Kapelle mit dem alten Wappen („Ordo Sorrow“), ein Toter mit dem Schlüssel zum
  verbrannten Archiv (Truhe, der Befehl des Komturs Gerolt Marn). Ein verschütteter Gang nach Osten wartet auf die
  Schmugglerhöhlen.
- **Alter Weinkeller** unter dem Palas (Tonnengewölbe, Lagernischen, Lagerfässer, Kellerbuch: seit 1612 vom Palas her
  zugemauert): nur über einen Felsdurchbruch neben dem Altar der alten Kapelle von Sorrow zu erreichen; darin ein Fass
  „für den Großmeister“.
- **Schmugglerhöhlen** hinter der nördlichen Meereshöhle der Ostklippe: Die Klippe ist um die Öffnung genau auf dem
  Gelände nachgebaut (`felsmuender`), ein Felsgang auf Meereshöhe führt in eine Bootsgrotte (Boot, Ware, Netze), darüber
  das Lager (Lagerfeuer, Schlafplätze, Tisch, zwei bewaffnete Schmuggler, die Losung der Rufer an der Wand, eine Kiste mit
  Lieferliste und Schlüssel), dahinter die verschlossene Warenkammer (Pulver, Musketen aus Valdrenn). Ein Felsstieg
  (16 m hinauf, mit Fackeln) führt zu einer Einsturzhöhle am Ende des verschütteten Gangs der Ruinen von Sorrow: Die
  Schmuggler haben sich durchgegraben (frische Hackspuren). Höhlen als eigene Raumart (natürliche Felswände und Kuppel).
- **Ausgang der Schmuggler**: ein Steinhäuschen in einer Felsnische am äußeren Weg um den Palas (der Fels des
  Burgbezirks weicht um den Geländeschnitt zurück), Tür von innen verriegelt (Abkürzung); Treppe in eine Rundkammer, von
  dort ein langer Stollen mit Fackeln hinab ins Lager.
- **Stadtkeller am Vorburgplatz** (obere Stadt): gewölbter Keller eines Hehlers unter einem Bürgerhaus, Zugang über ein
  verschlossenes Kellerhäuschen auf dem Platz (den Schlüssel haben die Schmuggler in ihrer Warenkammer), darin Ware ohne
  Zollsiegel, das Rechnungsbuch („vom Wasser“) und eine Geldkiste. Hinter einem Regal (erst nach dem Buch zu finden) ein
  alter Fluchtweg der Vorburg bis in eine Rundkammer unter ihrem Ziehbrunnen (Schacht, Tageslicht).
- Unter Tage: Fackeln (flackernd), dunkles Umgebungslicht (Reflexionssonden als Innenraum), Hall, Tropfen, Grollen; das
  Gelände wird an den Abgängen genau ausgeschnitten (`gelaende.gd`, `schnitte`).

Offen: Fotos mit der
vollen Grafik (die Software-Grafik dieser Umgebung braucht dafür zu viel Speicher).

## Rückmeldung 27.11.2026: Fehlerliste und Gebäude

- Zisternenabgang und Häuschen am Zwinger (Ausgang der Schmuggler) entfernt; die Gruft liegt jetzt an der Kapelle.
- Felsmund der Schmugglerhöhle im Geländematerial, ohne Stufen, ohne Lücken; der Gang ist breiter.
- Palashof: dunkle Flecken kamen vom SDFGI der Unterwelt (Geometrie ohne GI).
- Mauern: An einem Abzweig öffnete die durchgehende Mauer Brustwehr und Zinnen auf beiden Seiten (Loch in der Feldseite,
  ein Stück Hofmauer stand frei auf dem Wehrgang); jetzt nur noch auf der Seite des Abzweigs.
- Regentonnen aus dem Fass-Scan, Säcke rund und zugebunden (statt Kisten).
- Hüte, Hauben und Kopftücher sitzen auf dem Kopf; Stoffe stärker gedämpft (flattern weniger).
- Schritte und Hund neu erzeugt, Schritte fremder Leute nur bis 14 m und leiser; Marktgeräusch ohne synthetische
  Stimmen (tonloses Gemurmel), keine Marktschreier mehr.
- Baumkronen mit Kugelnormalen und Farbvarianz; Gras aus schmalen, gebogenen, verschieden getönten Halmen, am Fuß
  dunkler, gegen das Licht durchscheinend.
- Gebäude innen: Kruzifixe, Tellerborde mit Geschirr (Zinn, Holz, Ton), eiserne Wandleuchter mit Kerzen.
- Blumenkästen unter Fenstern der Stadthäuser.
- Realistische Menschen: Die Arme standen seitlich ab und die Beine breit (Animationen für kräftigere Figuren); ein
  Skelett-Modifikator (`szenen/figuren/haltung.gd`) zieht hängende Arme an den Körper und schließt die Beine etwas.
- Blattkarten der Bäume ohne dunkle Säume (höher abgeschnitten, Saum auf Blattfarbe).

Offen: Haare der realistischen Menschen (wirken wie Kappen; bessere Haarkarten nötig), Rinde der Baumstämme,
Mauerstöße mit großem Höhenunterschied (Zwinger des Palas).

## Rückmeldung 28.11.2026

- **Hund**: Stand man näher als 6 m, wurde der Ruf-Zähler jedes Bild auf null gesetzt, der Hund bellte jedes Bild
  (schmerzhaftes Knattern). Jetzt schlägt er beim Herankommen einmal an, höchstens alle 8 s; wieder die Aufnahmen
  (CC0) statt der Synthese.
- **Schritte** aus echten Aufnahmen (Fantozzi, CC0): Stein, Gras (Sand gefiltert), Erde (tiefer, dumpfer), Holz.
- **Bäume**: Detailfassung bis 30 m (`werkzeuge/baum_laden.py`, `_detail.gltf`): jedes Blatt des Fotoscans als eigene
  kleine Karte in seiner Lage (24 000 Blätter, Atlas aus 16 echten Blättern), Holz mit 24 000 Dreiecken (Äste bleiben
  dick genug); `bewuchs.gd` tauscht die nächsten Bäume aus. Nahfassung mit doppelt so viel Holz. Ferne Stämme nicht
  mehr durchsichtig (Rindenfeld im Atlas immer deckend).
- **Gras**: nicht mehr auf Pflaster (Maske Blau) und am Wegrand; schmale, kurze, gebogene Halme, dichter.
- **Stoff**: Die Beinkapseln schoben Stoffpunkte hinaus, deren Platz am Körper schon in der Kapsel lag; Haftung und
  Kapsel zogen gegeneinander (Zittern beim Gehen). Jetzt höchstens bis zum Platz am Körper (Modul).
- **Drachenkapelle** neu: schmal und lang (16 × 9 m), Portal zum offenen Palashof, Chor mit Apsis nach Osten,
  Strebepfeiler, Fensterrose, Dachreiter mit Glocke und Kreuz. Der **Gruftabgang** ist ein Anbau an ihrer Südseite
  neben dem Portal; die Treppe führt an der Kapelle entlang hinab und von der Seite in die Krypta.
- **Schmugglerhöhle**: In der Bootsgrotte fehlte die Wand um den Gang zum Meer in ganzen Stücken; die Einfassung war
  schmaler als die Lücke, man sah den Himmel unter dem Gelände. Die Einfassung steht jetzt hinter der Wand und deckt
  die ganze Lücke.
- **Gras** auch nicht in den gepflasterten Stadtflächen (Vielecke des Geländematerials) und auf dem Weg vor dem
  Vorwerk (Pflasterband aus der Hofszene ohne Kollision).
- **Schweben**: Messung aller Bäume und Büsche (`tests/_schweben_probe.gd`): am Fuß auf dem Boden, am Hang talseitig
  höchstens 0,5 m frei bei 0,9 m Abstand, in der Mitte eingesunken. Schwebende Gegenstände bitte mit Ort melden.

## Rückmeldung 28.11.2026 (zweite Runde)

- **Titel**: *Ordo Custodum: Der zweite Eid*; die Zeit bleibt 1750 („mittelalterlich“ als Stilmittel der Burgenwelt).
- **Stämme durchsichtig**: Das Holzbudget eines Baums wurde nach Dreiecken des Scans verteilt, der Hauptstamm bekam
  nur 6 % und zerfiel in der Fernfassung in Splitter. Jetzt sechsfach gewichtet, nie grob vereinfacht, die
  Fernfassung mit doppelt so viel Holz.
- **Mauerstummel**: Blieb nach der Öffnung an einem Abzweig nur ein kurzes Stück Brustwehr bis zur nächsten Ecke, stand
  es wie ein loser Block; jetzt bleiben mindestens 1,8 m bis an die Ecke.
- **Tests**: Warten und Laufen nach simulierter Zeit (Physikschritte) statt Wanduhrzeit; unter Last wackelten
  Prüfungen wie „Mit W durch das Tor gelaufen“.

Offen: Äste der Detailbäume sind aus der Nähe flache Bänder (ohne grobes Vereinfachen bleiben sie bei 57 000
Dreiecken je Baum, zu teuer); Haare der realistischen Menschen.

## Rückmeldung 28.11.2026 (dritte Runde): Stämme unsichtbar

- Der Baumshader setzte Alpha-Schwelle und Kantenglättung nur für das Laub; fürs Holz blieben Godots Vorgaben, und mit
  Forward+ wurde das Holz nahezu durchsichtig (die einfache Grafik dieser Umgebung zeigte die Stämme). Jetzt werden
  alle Alpha-Ausgaben in beiden Zweigen gesetzt (Holz: deckend, Schwelle 0, keine Kantenglättung).
- Die Detailmodelle der Bäume hatten Godots automatische Detailstufen an; die schmolzen dünne Stämme und Äste schon nach
  wenigen Metern weg. Abgeschaltet; `baum_laden.py` setzt das künftig selbst.

## Fernsicht 28.11.2026

Fernaufnahmen aus fünf Richtungen (Meer, Landstraße, Luft, Berge, Vorwerk). Gut: Burgstadt, Hafen, Höhenstaffelung,
Dächer. Geändert:
- **Küstenfels** unter der Burg (felssockel.gd, Maßstab über 1): fast senkrecht (Böschung 10 %), aus der Ferne ein
  grauer Kasten. Jetzt ein Schuttfuß, der unten bis 3,5 m weiter vortritt, und große Felsrippen und Buchten entlang
  der Wand (unter der Hofkante beginnend).
- **Ordensvorwerk**: Der Wachturm war aus schwarzem Basalt (ein dunkler Block); jetzt aus Mauerstein. Die Holzrampe
  zum Turm hat Handläufe und Pfosten (sie stand ohne Geländer wie ein loser Balken über der Brustwehr).
- **Mauerfarbe**: weniger aufgehellt (Ton 1,24 statt 1,38), stärkere großflächige Schwankung und Regenspuren.

Offen: ~~Die Rampe des Vorwerks ragt weiter über die Brustwehr~~ (behoben 10.12.2026, siehe unten);
der Felssockel unter den Hofmauern (Maßstab 1) ist aus der Ferne noch recht senkrecht.

## EDEN Stufe 1 (28.11.2026)

Neues Engine-Modul EDEN (`docs/07-eden.md`), Rechenkern in C++ im Repository `custodum-engine` (`src/eden/`),
GDScript-Referenz als Rückfall, `tests/test_eden.gd` vergleicht beide.
- **Zeit**: Tag 5–21 Uhr 45 Minuten, Nacht 15 Minuten; Kalender 12 Monate zu 7 Tagen (84 Tage), Beginn
  1. Ostermond 1750. Der Sold kommt am Ersten jedes Monats. Zur Prüfung im Spiel: Ist der Maßstab angenehm?
- **Wetter**: Lagen klar, heiter, bewölkt, Schauer, Landregen, Sturm, Nebel nach Jahreszeit, ziehen als Front übers
  Land; Regen oder Schnee nach Temperatur, Bodennässe, Schneedecke.
- **Folgen**: Bäume und Gras im Wind; Boden dunkel und glänzend bei Nässe, Schnee auf flachem Gelände; Sonne und
  Schatten gedämpft bei Wolken; Regen- und Schneeteilchen (nicht unter Dächern); Nebeldichte; Regengeräusch, Wind
  nach Stärke, Vögel schweigen bei schlechtem Wetter; Musketen versagen bei Regen unter freiem Himmel; Wachen sehen
  bei Nebel, Regen und Nacht weniger weit; Wetter und Temperatur in der Uhrzeile.
- Offen (Stufe 2): Schlamm bremst auf Erdwegen, Menschen stellen sich unter, Jahreszeitfarben der Pflanzen, Felder.
  Schnee liegt nur auf dem Gelände, nicht auf Mauern und Dächern (die teilen das Material mit den Innenräumen).

## EDEN Stufe 2 (28.11.2026)

Nach dem Architekturdokument der Engine (`custodum-engine/docs/architektur.md`); Einzelheiten in `docs/07-eden.md`.
- **Vegetation über das Jahr**: Laubbäume treiben im Ostermond hellgrün aus, färben sich im Gilbhart gelb, orange und
  rotbraun (Büschel einzeln) und verlieren im Nebelung das Laub; Nadelbäume bleiben grün. Gras wird im Winter und in
  dürren Sommern strohfarben und versinkt im Schnee. In der Höhe treibt alles später aus.
- **Schnee und Nässe nur unter freiem Himmel** (Dachkarte): Mauerkronen, Zinnen, Höfe, Wehrgänge und Dächer werden
  weiß oder nass, Innenräume, Gewölbe und überdachte Gänge nicht. Dächer haben dafür einen eigenen Shader
  (`dach.gdshader`, gleiches Aussehen wie vorher); auf steilen Dächern hält der Schnee nur in Flecken.
- **Schlamm**: Erdwege werden bei anhaltendem Regen dunkel und speckig und bremsen (bis 22 %), tiefer Schnee bremst
  auf Wegen und Wiesen.
- Bilder (Winter mit Schneefall, Herbst): Ansicht vom Meer und von Westen geprüft.

Offen: Menschen und Tiere reagieren aufs Wetter (gehört zu ANIMA), Felder, Fußspuren, Pfützen, gefrorene Gewässer.

## CLOTH Stufe 1 (28.11.2026)

Das Stoffmodul ist jetzt das eigenständige Engine-Modul CLOTH (Rechenkern ohne Godot, gleiche Ergebnisse wie vorher,
eigener Test). Neu im Spiel: Röcke, Schürzen und Wappenröcke wehen im Wind aus EDEN (je Figur eigene Böen), und die
Luft bremst den Stoff beim Gehen etwas. Zur Prüfung im Spiel: Wirkt der Stoff im Wind glaubwürdig (Brise, Sturm)?
Einzelheiten in `docs/technik-weg.md`.

## CLOTH Stufe 2 (29.11.2026)

- Fahnen und Banner sind aus der Nähe (bis 90 m) echter Stoff und wehen im Wind aus EDEN; Banner liegen bei Wind an
  der Mauer an. Weiter weg bleibt das bisherige Shader-Tuch. Zur Prüfung im Spiel: Bewegung und Übergang bei 90 m.
- Figurenstoff rechnet ab 6 m oder außer Sicht mit halber Rate (spart etwa 40 %).
- Umhang als Probe gebaut (Bilder im Bericht); für das Spiel fehlt der Bau im Figurenvorrat.

## Umhänge (29.11.2026)

- Wachen tragen einen Wollumhang (Waidblau), nah als echter Stoff im Wind, fern mit Federknochen. Zur Prüfung im
  Spiel: Farbe, Länge, Sitz an den Schultern, Bewegung beim Gehen und im Wind.
- Lagen im Stoffmodul: Die Seite wird jetzt fest bestimmt; das könnte auch das Durchstechen des Rocks am Saum der
  Schürze beheben (bitte darauf achten).

## Rückmeldung 29.11.2026: Menschen und Kleidung grundlegend überarbeiten

- Körperbau wirkt unnatürlich.
- Kleidung wirkt wie übereinandergelegte Texturen (keine Stoffdicke, keine Nähte, kein Schnitt).
- Umhänge kleben am Rücken, mit vielen offenen Stellen.
- Haare wirken wie Plastik; Bärte sind nur dunkler gemalte Hautstellen.
- Entscheidung offen: jetzt angehen oder erst die Engine-Module (ORBIT, ANIMA, PATHFINDER, PULSE …) und danach als
  eigenes Vorhaben „Figuren-Neubau“ (Körper, Kleidung mit Schnitt und Dicke, Haar- und Bartkarten, Umhänge).

## ANIMA und PATHFINDER (1.12.2026)

- Leute fliehen, eilen zum Lärm und gehen zurück an ihre Arbeit auf echten Wegen (nicht mehr durch Mauern).
- Neu: Bürger stellen sich bei Regen unter (Vordächer, Torbögen, Lauben), Wachen bleiben auf dem Posten.
- Zur Prüfung im Spiel: Schuss im Markt (wer flieht wohin, wer kommt nachsehen), Regen in Stadt und Hof.
- Der erste Besuch einer Gegend vermisst die Laufkarte im Hintergrund (1 ms je Bild); bis dahin gehen die Leute
  dort wie bisher gerade.

## PULSE (1.12.2026)

- Füße der Leute stehen auf Stufen, Treppen und Hängen auf dem Boden (nicht mehr in der Luft oder im Boden); das
  Becken senkt sich, stehende Füße liegen auf der Neigung. Leichte Körperneigung beim Anfahren und Bremsen.
- Zur Prüfung im Spiel: Leute auf den Mauertreppen, an Bordsteinen und am Burgberg; Wachen auf Stufen.
- Bekannt: Lange Röcke sind gehäutet, nicht Stoff; steht ein Bein tiefer, sieht man darunter das Bein (gehört zum
  Figuren-Neubau).

## KINETIC (1.12.2026)

- Die Musketenkugel fliegt: Auf weite Entfernung muss man höher halten (100 m: knapp 40 cm), Wind versetzt die
  Kugel, der Treffer kommt nach der Flugzeit. Fernschüsse wirken schwächer.
- Gesetzlose mit Muskete treffen nur, wenn ihre Kugel wirklich trifft (Deckung hilft); ihr Schuss ist zu hören.
- Zur Prüfung im Spiel: Schuss auf die Übungspuppe aus 10 und 50 m, Gesetzlose an den Landwegen.

## NEXUS (1.12.2026)

- Ansprechen (E): Es zählt, was man anschaut; durch Wände kann man nichts mehr ansprechen.
- Bei Regen stellen sich die Leute nebeneinander unter (vorher standen alle auf demselben Punkt).
- Zur Prüfung im Spiel: Ansprechen in Gedränge (Markt, Wachstube), an Türen; Regen am Markt und im Hof.

## ATLAS (1.12.2026)

- Gelände lädt schneller (die Kacheln entstehen in C++), weit hinten werden ebene Flächen gröber gezeichnet, ohne dass
  es auf dem Bild zu sehen ist (Fehler unter einem Pixel, kein Spalt zwischen Kacheln).
- Zur Prüfung im Spiel: Blick über das Land vom Bergfried und vom Pass, auf Spalten oder springende Hügel achten.

## FORGE (2.12.2026)

- Erster Start nach einem Update (Baucache wird neu gebaut) deutlich kürzer: Drachenstein im Container 16,8 s → 11,7 s.
  Das Aussehen ist unverändert (Vergleich aller Burgbauten Punkt für Punkt).

## CIVITAS (2.12.2026)

- Preise ändern sich mit Wetter, Jahreszeit und Alarm, und die Leute reden darüber: Händler am Markt über ihre Ware,
  Bürger über das, was auffällt, Fischer über den Fang.
- Zur Prüfung im Spiel: nach einem Sturm die Fischhändlerin am Markt fragen („Wie läuft der Handel?“), im Winter nach
  Torf, Grete Lohm nach dem Brotpreis.

## CHRONOS (2.12.2026)

- Alle zehn Tage legt ein Schiff aus Velmund an (bei offenem Handel); im Sturm kann ein Boot verloren gehen. Die Leute
  erzählen davon („Was hört man in der Stadt?“).
- Sold und die Fristen der Prüfer kommen jetzt aus `daten/ereignisse.json`, mit gleichem Verhalten.

## ARCHIVE (2.12.2026)

- Spielstände sind jetzt gegen Abstürze beim Speichern gesichert, haben eine Prüfsumme und drei Sicherungen je Platz;
  ein beschädigter Stand wird erkannt und die letzte heile Sicherung geladen (mit Hinweis).
- Neue Dateien heißen `platz_<n>.spiel`; alte `.json`-Stände werden weiter gelesen.

## SONORA (2.12.2026)

- Hall je nach Raum (Säle, Gewölbe, Kammern, Höfe, Gänge, freies Feld), Geräusche hinter Mauern und Türen leiser und
  dumpfer, ferne Schüsse und Glocken mit Verzögerung.
- Zur Prüfung im Spiel (mit Kopfhörern): Palas-Saal, Wachstube, Hof, Gassen, Untergrund; Schmied oder Feuer hinter einer
  Mauer; Schuss vom Wehrgang aus der Ferne.

## SCOPE (2.12.2026)

- F8 zeigt eine Messanzeige (Bildrate, Bildzeit, die teuersten Engine-Module). Bitte bei Rucklern einschalten und ein
  Bildschirmfoto schicken.
- Messungen lassen sich jetzt vergleichen: `werkzeuge/messen/vergleich.gd -- alt.json neu.json`.

## LUMEN (2.12.2026)

- Alle Kerzen, Lampen, Kohlebecken und Fackeln flackern jetzt (bisher nur die Unterwelt), mit wandernder Farbe.
- Lampen nahe der Kamera werfen Schatten (Hoch: 4, Episch: 8, Mittel: 2, Niedrig: keine).
- Zur Prüfung bei Nacht: Palas-Saal (Kronleuchter), Turmkammern, Wachstube, Markt, Unterwelt; achten auf Flackern,
  das zu unruhig wirkt, und auf Schatten, die beim Gehen auffällig umspringen.

## Gras beim Gehen (2.12.2026)

- Kein Ruckler mehr alle 12 m: das Gras am Rand entsteht über mehrere Bilder verteilt (vorher bis etwa 60 ms in einem
  Bild). Bitte beim Gehen über Wiesen und durch den Wald darauf achten, ob noch etwas hakt.

## Figuren-Neubau, Stufe 1: Haare und Bärte (2.12.2026)

- Haare aus Strähnenkarten statt einer glatten Haube: schmale Streifen mit selbst gezeichneten Strähnen
  (`modelle/figuren/menschen/stoffe/haarstraehnen.png`), die auf der Haarform von MakeHuman wurzeln, vom Wirbel aus
  wachsen und mit der Länge nach unten fallen; kurzes Haar liegt an, langes fällt in Strähnen. Nur nah (bis 20 m),
  unter Hüten, Hauben und Kopftüchern verborgen.
- Bärte aus kurzen Büscheln (am Kinn am längsten, an den Rändern dünner) statt einer dunkel gemalten Hautschicht.
- Keine hellen Säume und Flecken mehr in Haaren und Brauen (die Farbe der Texturen ist in die durchsichtigen Bereiche
  ausgeblutet); Hals und Kehle haben dieselbe Bräune wie das Gesicht (vorher eine helle Stelle unter dem Kinn).
- Zur Prüfung: Gesichter nah ansehen (Gespräch), Frauen mit langem Haar, Zopf, Pferdeschwanz; Männer mit Vollbart.
  Achten auf abstehende Karten und darauf, ob der Bart noch zu dunkel und blockig wirkt.
- Weiter im Figuren-Neubau: Kleidung mit Dicke, Säumen und Gürtel; Umhänge; Körperbau.

## Figurenbaukasten (3.12.2026)

- Haar- und Bartkarten vom 2.12. zurückgenommen (wirkten wie Teer); vorerst wieder die bisherigen Haare und Bärte.
- Neuer Weg (abgestimmt): eigener Figurenbaukasten PERSONA mit Charaktererstellung, Maßstab *The Witcher 3*.
  Schritt 1 (Grundkörper mit Reglern, natürliche Größe) ist fertig, noch nicht für die Leute im Spiel verwendet.
  Nächste Schritte: Anhänge, die jeder Form folgen; Haar und Bart aus gebackenen Karten; Haut; Kleidung; Editor.

## Leute aus dem Figurenbaukasten (3.12.2026)

- Alle Leute kommen jetzt aus dem Baukasten: jede Person mit eigenem Körper und Gesicht (aus ihrem Namen), natürlicher
  Größe (Frauen kleiner, Kinder klein), passender Haut, eigener Frisur, Brauen und Augenfarbe; Kleidung nach Beruf wie
  bisher. Haare und Bärte sind vorerst die bisherigen (neue folgen in Stufe 3).
- Zur Prüfung: Markt, Burghof, Wachen; achten auf Kleidung, die durch den Körper sticht (besonders bei dicken oder
  sehr großen Leuten), Röcke und Umhänge im Gehen, Hüte. Grafikspeicher und Bildrate mit F8 (Messanzeige) im Blick
  behalten (Speicher etwa 270 MB mehr).
- Zum Vergleich mit den bisherigen festen Körpern: Umgebungsvariable `PERSONA_AUS=1`.

## Haar und Bart aus Strähnenkarten (3.12.2026)

- Alle Leute tragen jetzt Haar- und Bartkarten (Figurenbaukasten Stufe 3) statt der bisherigen Haarformen; Brauen in
  der Haarfarbe, ältere Leute ergrauen. Nah (unter 10 m) bewegt sich das Haar mit Kopf und Wind.
- Behoben dabei: Bart unsichtbar (Knoten auf „_voll“ wurden als Stoffquelle ausgeblendet), Bart weiß (Färben der
  Tracht erfasste den Bartschatten), schwarzer Saum am Haaransatz, Haarkarten unter Hüten (Namen in Kleinschrift).
- Nachgebessert: Die Haarform unter den Karten bewegt sich jetzt mit (der Pferdeschwanz weht als Ganzes); der
  Schnurrbart beim Vollbart ist dichter und über der Lippe getönt, beim kurzen Bart dezent.
- Bart überarbeitet: schmalere, zur Spitze auslaufende Bartkarten; Schnurrbart viermal so dicht bewurzelt (beim kurzen
  Bart doppelt); der Bartschatten hat einen eigenen Shader (zur Kamera versetzt, sonst verdeckte ihn die Haut
  stellenweise), seine Deckung ist über die Nachbarn geglättet und läuft zum Rand der Schicht auf null aus (vorher
  harte, gezackte Kanten an den Wangen); über der Oberlippe deckt er voll (vorher nur etwa ein Drittel).
- Brauen weich überblendet und kräftiger (vorher in Pünktchen zerfallen, dann zu blass); Wimpern weich überblendet.
- Die Strähnenspitze in der Stirn (short02) ist weg (Karten enden über den Brauen).
- Haar weniger „gepinselt“ (Maßstab Witcher 3): eigenes Haarlicht (Kajiya-Kay) mit zwei Glanzbändern, hell und in
  der Haarfarbe, je Haar verschoben und gesprenkelt, Faserrichtung aus den Tangenten der Engine; weniger
  Umgebungsspiegelung (die gab einen grauen Schleier); Strähnen im Großen je Leithaar heller oder dunkler; Karten mit
  gewölbtem Querschnitt und je Karte verschieden hoch (Volumen, Schatten zwischen den Strähnen); im Atlas liegen
  hintere Haare dunkler (Tiefe), die Haare bilden mehr und schmalere Büschel.
- Füllsträhnen: Zwischen den Leithaaren liegen gleichmäßig verteilte Füllsträhnen (langes Haar doppelt so viele, kurzes
  gleich viele), die ihrem Leithaar folgen und zur Spitze zu ihm zusammenlaufen; keine zusätzliche Physik.
- Langes Haar behoben: Oberkopf und eine Kopfseite zeigten nur die glatte Haarform. Ursachen: (1) die Gesichtssperre
  beendete Strähnen neben dem Gesicht schon auf Augenhöhe (jetzt nur so breit wie die Brauen); (2) die Haarform lag
  stellenweise über den Karten (wird jetzt 5 mm zurückversetzt gezeichnet); (3) am Scheitel begannen die Karten erst
  dort, wo die Haarform ist (bis 4 cm über der Kopfhaut), jetzt an der Wurzel; (4) die gestaffelten Haaransätze des
  Atlas waren bei 65 cm langen Karten bis 9 cm lang und fast durchsichtig (jetzt etwa 1,5 cm); (5) das Flussfeld hatte
  am Scheitel Stützstellen über 2 cm auseinander (jetzt höchstens etwa 8 mm). Lange Karten haben ihre Glieder zur
  Wurzel hin dichter (schneiden die Haarform nicht mehr).
- Die Probe für Köpfe baut die Frisur jetzt wie das Spiel (Haarform und Karten statt der Haare von MakeHuman) und mit
  Schatten.
- Mehr Ecken: langes Haar etwa 69 000, kurzes etwa 47 000 je Frisur (vorher 24 000 bzw. 17 000), Haardaten 27 MB.
- Bekannt: Das kurze Haar zeigt oben zwischen den Strähnen stellenweise die dunklere Haarform; bei short02 hängen die
  Stirnkarten links der Mitte weniger tief (kleine Kerbe im Pony); Schnurrbartwurzeln unter der Nase noch etwas
  kammartig; schwarzes Haar wirkt aus mittlerer Entfernung leicht grau gesprenkelt.
- Zur Prüfung: Gesichter nah (Markt, Burghof), Bärte, Haar im Wind (Sturm in EDEN), Leute mit Hut/Haube.
- Neues Haarsystem: Bestandsaufnahme und Plan in `docs/persona-haar.md`.
- Behoben (Phase 2.1): Die Karten trugen ihr Leithaar in der Eckfarbe (G = Nummer/1000), Godot speichert Eckfarben aber
  nur mit 8 Bit; bei rund 380 Leithaaren folgte nur etwa jedes vierte eigenen Karten. Jetzt in CUSTOM0 (Float, Engine:
  Farbkennung 2). Dazu: Gekürzte Füllsträhnen hatten ihre Stelle 0–1 auf der eigenen Länge statt auf dem Leithaar (ihr
  Ende folgte in der Bewegung der Spitze des Leithaars). Ecken liegen jetzt im Mittel 8,6 mm bei ihrem Leithaar
  (vorher 58 mm); im Wind 9 m/s weichen die Spitzen 5,0 statt 3,0 cm aus. Test in `test_persona`.
- Phase 2.2: weicher Saum der Haarkarten als zweiter Durchgang (Vergleich in `docs/persona-haar.md`).
- Phase 2.3, Haaransatz: Die Dichte läuft an einer unregelmäßigen Haargrenze weich aus; dort liegen Flaumhaare,
  schmalere Karten ohne Vorlauf und gestaffelte Spitzen. Die Kopfhaut unter dem Haar ist getönt. Die Haarform steht
  nicht mehr als flacher Block über der Stirn (Pony short02), und es gibt keine Strähneninseln auf der Stirn mehr.
  Haardaten 30,5 MB (vorher 27,5). Offen: Haaransatz als Gestaltungswert; flache Stellen am Oberkopf.
- Phase 2.4, Strähnenatlas: drei Reihen (lang, kurz, kraus) mit neuen Kartenarten, Verschattung im Büschel,
  Farbton je Haar. Behoben: Der Atlas hatte keine Mipmaps (Flimmern in der Ferne, 128 MB Grafikspeicher), und die
  Alpha-Randkorrektur des Imports verfälschte den Datenatlas (Wuchsrichtung). Jetzt mit BPTC-Kompression und
  Mipmaps. Offen (2.5): Wirbel, Schläfen, Treppenkanten, Bartkarten.
- Phase 2.5, Groom: Die kahle Stelle am Wirbel und am Scheitel ist geschlossen (Lückensträhnen über der Haarform).
  Füllsträhnen sind aus bis zu drei Leithaaren gemischt (weniger Treppen). Die dunklen Reststücke am Pony und auf dem
  Ohr sind weg. Dazu kommen Richtungsrauschen und einzelne abstehende Strähnen. Offen: Bart, einzelne breite
  Ponykarten.
- Bart (nach 2.5): Bartkarten an der Wurzel schmal, Wuchsrichtung gestreut und gekrümmt. Behoben: Hinter dem Kiefer
  stand bei geneigtem Kopf eine graue Fläche vom Hals ab, und der Bart unter dem Kinn steckte im Hals. Ursache: Kopfhaut
  und Bart hingen starr am Kopfknochen, die Haut am Hals aber anteilig am Halsknochen. Jetzt tragen sie die
  Gewichte der Haut. Offen: Schnurrbart etwas blockig, harte Oberkante an der Wange.
- Phase 2.6, Haarlicht: Marschner-Näherung (R, TT, TRT) mit Absorption aus der Haarfarbe; Gegenlicht scheint farbig
  durch das Haar. Dazu Selbstverschattung aus einer vorgebackenen Tiefe je Ecke. Offen: Schatten je Lichtrichtung
  (Phase 5).
- Neues Groom-Haar (ab 4.12.2026, `docs/persona-groom.md`): K1 Referenzmaße der kurzen Männerfrisur
  (`groom/kurz_natur.json`). K2 Felder auf der Kopfhaut aus den Merkmalen des Kopfes, ohne die MakeHuman-Haube:
  Haaransatz mit Schläfenspitze und Kotelette, Dichte, Länge, Wuchsrichtung mit Wirbel, Wuchswinkel, Volumen.
  Prüfung `werkzeuge/groom/pruefe_felder.py` (20 Werte). Unterwegs behoben: kahler Streifen in der hinteren Mitte,
  Ohr 1 cm zu hoch erkannt. K3 Strähnen: 43 181 Haarkurven mit Follikeleinheiten, Vorläufern, Büscheln
  zum Leithaar, Kollision mit Haut und Ohr, Länge gehalten; gerastertes Deckungsmaß (das erste überschätzte).
  Prüfung `werkzeuge/groom/pruefe_straehnen.py`. Pony nach der Sichtprüfung verworfen: Stirn jetzt
  hochgestrichen zur Seite, keine Spitzen über der Stirn. K5: Kopfhaut ungetönt lassen (höchstens dezent). K4 Karten:
  6 568 Büschelkarten aus den Strähnen, Atlas aus echten Einzelhaaren gebacken (`werkzeuge/groom/karten.py`);
  Haarshader mit `mip_ausgleich` (alte Frisuren unverändert); gestrichenes Haar hält die Stirnlinie beim Wachsen.
  K5 Kopfhaut im Hautmaterial: Maske im Haut-UV (Wurzelschäfte der echten Haare, Vorläufer, 10 % Schatten),
  Detail des Hautmaterials in der Haarfarbe; keine Schicht, keine Versätze (`werkzeuge/groom/kopfhaut.py`).
  K6 Shader: Kartennormale nach außen (`normale_fest`). Dunkle Keile am Ansatz behoben; Ursache war doppelte
  Abdunklung in Atlas und Lage, dazu gerade Kartenkanten (jetzt gestaffelter Haarbeginn). Alpha bleibt Schnitt mit
  Saum. R-Glanz schwächer und breiter, gegen grauen Schleier im Gegenlicht. Lichtsatz und fünf Haarfarben geprüft.
  Nach der Sichtprüfung: Haar hängt nicht mehr über Einbuchtungen der Stirnlinie (angehobenes Haar weiter hinter der
  Linie), Schläfenecken frei, Flaum vor der Linie fein statt grauer Striche.
  K7 Einbindung: Groom-Frisur `haare/kurz_natur` im Spiel neben den alten (`werkzeuge/groom/frisur_bauen.py` →
  `groom.bin.gz`, `groom.json`, Atlas und Kopfhautmaske); Material mit den K6-Werten, Kopfhaut als Detail der Haut,
  Bewegung über die Büschel; Test `_pruefe_groom` in `tests/test_persona.gd`.
  Bart B1 (4.12.): eigener Groom `bart_voll` mit Bartlinie (Wange, Hals, Lippenrand aus dem Lippenrot), Regionen
  und Wuchsfeldern (`werkzeuge/groom/bart_felder.py`, Prüfung `pruefe_bart_felder.py` grün). Noch nicht im Spiel.
  Bart B2 (4.12.): Stoppeln und Kurzbart als Maske im Hautmaterial. Jedes echte Haar wird gezeichnet, mit Schaft
  über und unter der Haut und Schatten, kein Farbschleier (`bart_haut.py`, Prüfung `pruefe_bart_haut.py` grün).
  Neuer Hautshader `haut_groom.gdshader` mit zwei Masken (Kopfhaut und Bart); er gleicht der bisherigen Haut im
  Pixelvergleich, und unter Haar ist das SSS gemindert. Im Spiel: Viele Männer tragen Stoppeln (auch 30 % der
  Bartlosen), ein Teil der Bartträger einen Kurzbart. Die alten Bartkarten bleiben. Offen: Silhouette des
  Kurzbarts (Karten, B3), Abstand des Schnurrbarts zur Nase prüfen.
  Bart B3 (5.12.): Vollbart aus Strähnen und Karten (`bartkarten/bart_voll`, eigener Atlas, etwa 1400 Karten), die
  Wurzeln in der Haut. Der Schnurrbart endet kurz unter der Oberlippenkante, und das Kinn ist rund. Im Spiel trägt
  ihn der größte Teil der Bartträger; die alten Bartkarten bleiben für den Vergleich. Offen: Kante unter dem Kinn,
  aufstehende Karten am Schnurrbart, Bewegung des Barts.
  Ladevorhang (4.12.): `test_ladevorhang` schlug zeitweise fehl. Die Groom-Frisur kostet nur etwa 0,8 s mehr. Die
  Ursache lag älter: Hinter dem Vorhang baute die Warteschlange nur eine Figur je Bild (Budget 4 ms, ein Bau 20–150
  ms). In Drachenstein sind 198 Figuren zu bauen, das sind etwa 9,5 s reine Bauzeit, und die 15 s von MAX_S reichten
  nicht (danach fehlten bis zu 39 Figuren). Jetzt gelten hinter dem Vorhang 250 ms je Bild, die Wartephase dauert so
  12–14 s, und MAX_S ist als Notbremse auf 30 s angehoben. Offen: den Bau einer Figur (im Mittel 49 ms) verbilligen.
  Offen: Abnahme durch den Entwickler (Ansatz hoch mit Geheimratsecken, wie in K1 beschrieben), Flimmern abstehender
  Haare in 3 m, wenig Glanz bei Schwarz; Abnahme der Bärte B2 und B3.

## Stil: ein Bild aus einem Guss (5.12.2026)

Rückmeldung: Beim Spielen wirkt alles „zusammengewürfelt“, Teile passen nicht zueinander. Entscheidung: Bildsprache nach
Witcher 3, Inhalt weiter nach der Vision. Vorgabe in `stil-vorgabe.md`, Bestand und Reihenfolge in `stil-inventur.md`
(Messwerkzeug `werkzeuge/stil_messen.py`). Hauptbefunde: Licht warm in warm ohne kühle Schatten und blaue Ferne, flacher
Himmel, Sättigung der Texturen uneinheitlich (Bauten grau, Pflanzen knallig), Gras-Boden glänzt (Rauheit 0,26),
Klotz-Ausstattung neben Scans, Tiere, Kinder und Animationen stilisiert (Quaternius). Offen: Rundgangbilder vom
Referenzrechner (im Container zu wenig Speicher), dann Stufe L1 (Licht und Atmosphäre).

**L1 Licht und Atmosphäre (5.12.2026)**: Stimmung je Region (`daten/stimmung.json`, `szenen/welt/stimmung.gd`),
warme Sonne gegen kühle Schatten, blaue Luftperspektive, Wetter steuert Sonne, Glanz und Dunst (Regen kühl-grau statt
sandfarben, kein Glitzern auf dem Wasser), Wolken im Licht der Tageszeit, Nacht lesbarer, Farbkurven. Die dunklen
Flecken auf den Höfen bei Regen waren harte Sonnenschatten trotz Bewölkung, mit L1 behoben. Test
`tests/test_stimmung.gd`. Offen: Rundgang klar und Regen auf dem Referenzrechner, Lichtball im Palas-Vorhof.

**Rundgang nach L1 (klar und Regen, Referenzrechner, 8.12.2026)**: Licht, Himmel und Regenstimmung wirken wie
vorgesehen. Behoben: Das Meer glitzerte im Regen noch (das Wasser raut unter Regenwolken auf, globaler Parameter
`himmel_bedeckt`); Dächer und Pflaster glänzten nachts im Mondlicht wie Metall (Mondglanz 0,3, im Regen keiner);
Regenstriche waren ungetönte weiße Balken direkt vor der Kamera (`szenen/eden/regen.gdshader`: Farbe des Himmels,
weiche Enden, nah ausgeblendet). Offen:
- Dunkle, eckige Flecken in Mittelburg, Oberburg, Palas-Vorhof und auf dem Übungsplatz, bei klarem Wetter und im Regen.
  Zerlegung (`rundgang.gd --zerlegen ja`): die Flecken bleiben ohne Sonnenschatten, Schattenhüllen, SSAO, SDFGI, SSIL,
  Nässe und ohne jede Objektgruppe; im Container gar keine, auch nicht vom selben Standpunkt mit Bauten und Personen.
  Die Flecken sind braun, von der Sonne beschienen, aber ohne das blaue Himmelslicht (echte Schatten sind blau).
  Widerlegt: Import der Geländemaske (eine absichtlich S3TC-komprimierte Maske ergibt nur eine weiche Verdunkelung;
  die Importe bleiben trotzdem verlustfrei, `test_grafik.gd` prüft das), Reflexionssonden der Unterwelt (ohne
  Baucache und mit allen Zellen reichen 2 von 41 an den Boden, keine in die Höfe), SSR (nur Episch), Höhentextur
  (liest das Gelände nicht). Nächste Prüfung auf dem Referenzrechner: `--zerlegen ja` zeichnet jetzt auch das Gelände
  grau, unbeleuchtet, als Normalen und mit vollen Detailstufen. **Mit G1 (9.12.2026) ist das Gelände ganz
  erneuert** (Terrain3D, 1 m, Lagen aus ATLAS, neuer Shader; eigene Kacheln und ihr Material sind weg): Bleiben die
  Flecken, liegt es nicht am Gelände. Die Zerlegung zeigt jetzt die Ansichten von Terrain3D (`gelaende_grau`,
  `gelaende_lagen`, `gelaende_mischung`, `gelaende_farbkarte`, `gelaende_normalen`).
- Schwarzer Bergfried auf der Schattenseite fast schwarz (Basalt, gehört zu M1), Draufsicht aus 650 m fast weiß,
  Lichtball im Palas-Vorhof, weiße Lampenquadrate im Untergrundhafen.

**G1 Gelände neu (9.12.2026, `docs/g1-gelaende.md`)**: Terrain3D zeichnet als einzige Darstellung, ATLAS verfeinert
die Höhen auf 1 m und legt 17 Lagen (CC0-Fotoscans mit Höhenkarte) nach Regeln aus `daten/gelaende_regeln.json` (Hang,
Höhe, Ufer, Krümmung, Wege, Höfe, Felder, Stadt, Rauschen); Farbkarte mit feuchten Senken und ausgeblichenen Kuppen;
EDEN am Boden (Nässe, Pfützen in Fugen und Senken, Schnee auf Erhebungen, Jahreszeit). Klang und Bewuchs fragen den
Untergrund bei ATLAS (kein Gras mehr auf gezeichnetem Fels, Weg oder Pflaster). Test `tests/test_terrain3d.gd`.
Prüfen auf dem Referenzrechner (im Container stürzt Terrain3D beim Zeichnen mit dem Software-Renderer ab, Bilder
gibt es also nur dort):
- Gesamteindruck, Übergänge der Lagen, Kachelmuster in der Ferne, Farbe der Lagen gegen die Stilvorgabe.
- Abgänge in die Unterwelt (genaue Schnitte): Terrain3D kennt Löcher nur je Rasterpunkt (1 m); um die Treppenhäuser
  kann ein schmaler Spalt bis 1 m sichtbar sein (die Kollision ist weiter genau).
- Regen: Pfützen in Hof, Wegen und Senken; Schnee.
- Bildzeit gegen die Messung vor G1 (Ladezeit der Region im Test etwa 9 s im Container).

**L2 Himmel (9.12.2026)**: Eigener Himmelsshader `szenen/welt/himmel.gdshader` statt des prozeduralen Himmels und der
Wolkentextur (`texturen/wolken.png` entfernt). Verlauf mit gerichteter Dämmerung (warm zur Sonne, Erdschatten und
violetter Gürtel gegenüber), Sonnenhof nach Henyey-Greenstein, Wolkenschicht in 1800 m aus Rauschen mit Eigenschatten
zur Sonne (Silberrand, dunkle Unterseiten), Menge aus der EDEN-Bewölkung, Zug mit dem Höhenwind, geschlossene Decke bei
Bedeckung, Sterne und Mond nachts. Gesteuert von `tageslicht.gd`; der Himmel rechnet schrittweise (`process_mode`
inkrementell), damit die Umgebungsspiegelung nicht jedes Bild neu entsteht. Test in `tests/test_stimmung.gd`.
Probebilder im Container (ohne Gelände) sehen plausibel aus. Prüfen auf dem Referenzrechner:
- Wolken mittags, nachmittags, im Regen; Ziehen der Wolken (ruckfrei?).
- Dämmerung: warmer Himmel zur Sonne, violetter Gürtel gegenüber; Nacht mit Sternen und Mond.
- Übergang Himmel zu Dunst und Meer am Horizont.
- Bildzeit (Himmel inkrementell; falls Wolken springen, auf Echtzeit stellen und messen).

**M1 Materialien (9.12.2026)**: Alle Farbtexturen in die Bereiche der Stilvorgabe (Helligkeit, Sättigung,
Rauheit), Materialtest `tests/test_material.gd`, Werkzeug `werkzeuge/angleichen.py` (Einzelheiten in
`docs/stil-inventur.md`, M1). Prüfen auf dem Referenzrechner:
- Schwarzer Bergfried im Schatten: dunkler Stein mit Zeichnung statt fast schwarz.
- Mauerstein unter grauem Himmel nicht mehr gelb; Dächer gedeckter (rotbraun statt orange).
- Pflanzen, Laub und Gras weniger grell, aber noch satt; Kisten und Fässer nicht mehr orange.
- Mauern und Felsen glänzen nicht mehr im Gegenlicht (Rauheit).
- Bekannt: `werkzeuge/texturen_erzeugen.py material` überschreibt die Materialdateien mit altem Stand (Dachshader,
  Regen und Flicken der Mauer) und darf erst nach Nachziehen laufen.

**F1 Bauten handgemacht (9.12.2026)**: Mauern, Türme und Häuser leicht verformt (FORGE), Dächer hängen durch, Zinnen
ungleich, Erde und Geröll am Mauerfuß, Hauswände je Haus anders gealtert mit Spritzwasserschmutz, Putz in drei Tönen
(Einzelheiten in `docs/stil-inventur.md`, F1). Prüfen auf dem Referenzrechner:
- Bauchungen der Mauern und Türme: sichtbar, aber nicht wackelig; Kanten im Streiflicht.
- Durchhängende Dachfirste der Stadthäuser; Zinnen ungleich breit.
- Erd- und Geröllstreifen am Mauerfuß, Übergang zum Gras.
- Häuserzeilen: Unterschiede von Haus zu Haus, Schmutz am Sockel, Putztöne (Ocker, Rosé) nicht zu bunt.
- Spalten an Türen und Toren: Durch die Verformung können eingesetzte Teile bis etwa 8 cm von der Wand abweichen.
- Bildzeit und Ladezeit (die Verformung läuft beim Bauen; Baucache neu gefüllt).

**Rückmeldung nach F1 (9.12.2026)**: Die eckigen Flecken in den Höfen sind weg (G1). Behoben:
- **Verzogene Steintexturen** an Mauern und Burggebäuden (lange Schlieren und Streifen): Der Steinshader legt die
  Textur entlang der Wand und nahm die Richtung aus der Normale jedes Bildpunkts. Seit der Verformung kippt die
  Normale um Bruchteile eines Grades; bei Weltkoordinaten um 170 m wanderte die Textur dadurch um Meter, auf geraden
  Wänden sprang außerdem die Rundturm-Projektion an. Jetzt legt die Verformung die unverformte Normale in UV2 ab, und
  der Shader richtet seine Projektionen danach (das Licht nimmt weiter die verformte Normale).
- **Eingang der Schmugglerhöhle**: Die nachgebaute Klippe um die Öffnung trug noch das Material des alten Geländes
  und lag auch dort, wo Terrain3D selbst zeichnet. Jetzt deckt sie genau die Rasterzellen, die Terrain3D am Schnitt
  weglässt (fein geteilt, nicht verformt, im neuen Material `material/klippe.tres` aus der Klippenlage von Terrain3D;
  Prüfung in `tests/test_unterwelt.gd`). Der Felsrand steht nicht mehr als 1,6 m tiefe Haube vor der Wand, und statt
  des einseitigen Bruchsteinpodests liegt eine Felsbank so breit wie die Öffnung vor dem Mund.
- **Klippen braun wie Erde**: Die Klippenlage (rock_face_03) war orangebraun neben den grauen Küstenfelsen; sie ist
  jetzt entsättigt (40 % Farbe) und dunkler (`werkzeuge/gelaende_lagen.py`, GRAU).
Prüfen auf dem Referenzrechner: Mauern und Burggebäude ohne Schlieren; Höhlenmund von See und von innen (Übergang
Klippe zu Terrain3D, Felsrand, Felsbank); Farbe der Steilwände neben den Felsbrocken.

**A1 Ausstattung (9.12.2026)**: Die gebauten Arten tragen Fotoscan-Materialien statt Einzelfarben, Heu aus einem
Strohscan, kleine Dächer aus Ziegeln, Brunnen und Esse aus Bruchstein; am Marktstand Weidenkörbe mit gescannten
Äpfeln und Zwiebeln, auf dem Tisch Holzschalen (Einzelheiten in `docs/stil-inventur.md`, A1). Prüfen auf dem
Referenzrechner:
- Karren, Boote, Koggen, Säcke, Segel, Markisen, Heuhaufen: Struktur sichtbar, Farben wie vorher, nicht zu dunkel.
- Brunnen, Tränke und Esse im Bruchstein der Häuser; Dächer von Brunnen und Unterstand.
- Marktstände: Körbe, Äpfel und Zwiebeln; Übergang bei 30 m zur vereinfachten Fassung.
- Bildzeit auf dem Markt (je Stand rund 12 000 Dreiecke in der Nähe).

**T1 Kinder und Tiere (9.12.2026)**: Kinder (9 bis 13 Jahre) entstehen aus Persona mit Kinderkörper in natürlicher
Größe (um 1,3 m) statt als verkleinerte Erwachsene. Die stilisierten Tiere von Quaternius sind durch realistische,
frei lizenzierte Modelle ersetzt (CC BY 4.0, `modelle/tiere/QUELLEN.md`): Pferd, Esel (statt Lama), Kuh, Schaf,
Schwein, Hund, Katze, Wolf. Pferd und Esel gehen, traben oder galoppieren und grasen mit eigenen Animationen; die
übrigen gehen und traben mit Gangarten aus PULSE (Engine, `PulseGang`: Schrittfolge, schlupffreier Fußweg,
Gelenkbeugung, Rumpf, Hals, Schwanz), das Schwein atmet im Stehen. Pferde je nach Platz in sechs Fellfarben getönt,
die Kuh rotbraun-bunt statt schwarzbunt, das Schwein rotbraun. Westernsättel entfernt. `tests/test_tiere.gd`.
Prüfen auf dem Referenzrechner:
- Tiere in Burghof, Pferch und Stall: Größe, Farbe, Füße auf dem Boden, Pferde im Stall mit dem Kopf zur Krippe.
- Gehen der Kühe, Schafe, Schweine, Hunde, Katzen: Beine schwingen, Füße rutschen nicht; Trab beim Weglaufen.
- Bildzeit mit vielen Tieren (Pferd rund 30 000 Dreiecke, je Art eine Animation geteilt).

**N1 Bewegungen aus Motion Capture (9.12.2026)**: Stehen, Reden im Stehen, Gehen, Joggen und Rennen der Menschen
kommen jetzt aus echten Aufnahmen (100STYLE, CC BY 4.0; CMU-Datenbank, frei) statt aus den übertriebenen
Quaternius-Bewegungen; übertragen mit `werkzeuge/bewegungen_uebernehmen.py` nach `modelle/figuren/bewegungen.glb`
(Herkunft `modelle/figuren/QUELLEN.md`). Eigentempo je Gangart aus `bewegungen.json` (Gehen 1,20 m/s, Joggen
3,22 m/s, Rennen 4,09 m/s). Schrittgeräusche: neue Regel unabhängig vom Tempo (die alte erkannte die weich
aufsetzenden Füße der Aufnahmen nicht). `tests/test_bewegungen.gd`.
Prüfen auf dem Referenzrechner:
- Leute auf Gassen und Markt: Gehen ruhig und natürlich, Füße rutschen kaum, Kleidung reißt weniger auf als vorher.
- Spieler: Laufen (4 m/s, Joggen) und Rennen (7 m/s, Rennen mit 1,7-fachem Takt; schnellere freie Aufnahmen fehlen).
- Schritte hörbar bei jedem Aufsetzen, nicht doppelt.
- Reden im Stehen: Gesten, Figuren drehen sich nicht weg.

**Kleidung nah (10.12.2026)**: Rückmeldung zu N1: Haut sticht durch die Kleider, Hüte schweben, die Kleidung sieht
nah aus wie übereinandergelegte Texturen. Ursachen und Abhilfe:
- *Haut durch den Stoff*: Der Figurenbaukasten zeichnete den ganzen Körper unter der Kleidung (das alte Bauskript ließ
  die verdeckte Haut weg). Jetzt bringt jedes Kleidungsstück die Ecken mit, die es verdeckt (`kleidung.bin` Fassung 3,
  aus der Regel von `mensch_bauen.py`), und der Kern (PERSONA, `custodum-engine`) lässt diese Dreiecke weg: rund
  26 800 → 15 300 Dreiecke je Körper.
- *Eckige Schattierungsfelder und Zacken*: Der Kern rechnet die Normalen je Ecke eines Anhangs; die Kleidung kam mit
  an jeder Naht der Kastenprojektion doppelten Ecken an, also knickte die Schattierung dort. `persona_kleidung.py`
  fasst Ecken an gleicher Stelle zusammen (Render-Ecken bleiben getrennt).
- *Wie aufgemalt*: messerscharfe Kanten ohne Dicke (jetzt ein 4 mm starker Rand an jeder offenen Kante,
  `saum_rand`), der Kittel lag wie Haut an (jetzt spannt er sich über Senken, `lose`), die Leinentextur hatte kaum
  Kontrast (cotton_jersey, Abweichung 3,6 Grauwerte). Neu: rough_linen, caban (Umhang), mit Rauheitskarten, Mindest-
  kontrast, Faserglanz am Umriss, Texturen in wahrer Größe.
- *Weißer Umhang der Wachen*: `_faerbe_modell` kannte das Material nicht und färbte ihn weiß; jetzt Waidblau.
- *Hüte*: Der Strohhut lag wie ein Teller auf dem Scheitel (Krempe 2 cm unter dem Scheitel), alle Kopfbedeckungen
  saßen 5–10 cm zu weit hinten (fester Versatz der alten Köpfe). Jetzt wird die Kopfform je Figur gemessen
  (`_kopf_form`), Strohhut, Filzhut und Kochmütze sind Drehkörper mit Glocke um den Kopf (`_drehkoerper`), mit
  Geflecht- und Filztextur (ambientCG, CC0).
- *Zubehör 9 cm neben dem Kopf*: `_anhaengen` setzte Hüte, Taschen und Werkzeug nach der Ruhelage des Knochens; die
  Haut des Figurenbaukastens ist aber in einer anderen Lage gebunden (Kopfknochen rund 9 cm versetzt). Jetzt nach der
  Bindung der Haut (`_knochen_bindung`).
- *Kopftuch wie ein Fes, Haube*: Beide sind jetzt eine eng anliegende Hülle aus der gemessenen Kopfhaut
  (`_kopfhuelle`: größter Hautabstand je Richtung, geglättet, Tuch fällt unter den Ohren gerade), vorn am Haaransatz,
  hinten bis in den Nacken, mit Umschlag; das Kopftuch hat einen Knoten im Nacken. Die Hülle trägt die Knochen-
  gewichte der Haut darunter: starr am Kopfknochen tauchte sie beim Nicken hinten in den Hals. Unter Mütze, Kopftuch,
  Haube und Eisenhut bleibt das Haar aus.
- *Ausschnitt hinten zackig*: Die Halsöffnung wurde nur nach unten geklemmt und stach dabei in den schrägen
  Nacken; jetzt zusätzlich um die Eindringtiefe nach außen und am Rand in der Höhe geglättet. Leichte Zacken bleiben
  an manchen Körpern sichtbar (offen).
Prüfen auf dem Referenzrechner:
- Nah an Knecht, Magd, Wache, Schmied, Koch: keine Haut im Stoff beim Gehen, keine Löcher an Hals, Hüfte, Knöchel.
- Hüte sitzen auf der Stirn, nichts schwebt; Kopftuch und Haube umschließen den Hinterkopf.
- Stoff nah: Leinengewebe sichtbar, Säume mit Dicke, keine eckigen Felder.
- *Rock steif an manchen Leuten*: Zwei Federketten des Rocks (`rock_5`, `rock_6`) hatten Glieder ohne Elternknochen
  („End bone must be … a child of the root bone“), weil die Kettenknochen je Kleidungsstück kommen und ein Glied vor
  seinem Elternglied stand. `persona_bau.gd` legt sie jetzt erst alle an und setzt dann Eltern und Ruhelage (wie im
  Kern aus Bindung und Elternknochen).

**N1 Stufe 2 (10.12.2026)**: Sitzen (Hände im Schoß; mit Gesten), Knien auf einem Knie und Aufheben vom Boden aus
der CMU-Datenbank (`modelle/figuren/QUELLEN.md`). Das Werkzeug kann jetzt Ausschnitte einer Aufnahme (`@von-bis`),
einmalige Bewegungen ohne Schleife und hebt beim Sitzen das Becken auf die Sitzhöhe der Bänke (die auf das
Quaternius-Sitzen gebaut sind; die Knie werden über zwei Glieder nachgeführt, die Füße bleiben stehen).
`tests/test_bewegungen.gd` prüft Höhe, Füße und Schleifen auch dieser Bewegungen.
Nicht übernommen: der Schwerthieb (die freie Aufnahme ist ein langsamer beidhändiger Hieb mit 0,75 s Ausholen; das
Spiel trifft beim Säbel nach 0,25 s), Treffer und Tod (keine freie Aufnahme gefunden; Bandai Namco und Mixamo sind
nicht frei). Arbeiten bleibt vorerst Quaternius (die CMU-Aufnahmen sind Fegen und Fensterputzen, passen nicht zu
Schmied oder Knecht).
Prüfen auf dem Referenzrechner:
- Sitzende Leute auf Bänken: sitzen auf der Bank, nicht darin oder darüber; Füße am Boden.
- Knien: ein Knie am Boden, nicht im Boden.

**Burgfelsen (10.12.2026)**: Mängel M7, M17, M18. Die Felswand-Scans (Poly Haven, CC0) liegen nicht aufrecht: Ihre
Front zeigt 30–45° nach oben. Die Fels-Haut setzte sie aufrecht, ihr Fuß ragte als Brett heraus (abgeschaltet am
26.11.). `werkzeuge/bau/fels_wandlage.py` misst jetzt die Drehung, die einen Scan aufrichtet, dazu Breite, Höhe und
Front. `felssockel.gd` stellt daraus überlappende Platten vor den glatten Grund der Wand (versetzte Stapel, 2,6–6 m,
an hohen Wänden der große Wandscan mit 9–14 m), unter den Hofmauern und am Küstenfels. `felsmassiv.gd` setzt die
kleinen Platten an steile Stufen und auf steile Hänge im Burgbezirk (Rampe), 581 Stück. Scans: rock_face_01
(entsättigt), graue Kopien von rock_face_02 und namaqualand_cliff_02 (`modelle/felsen/QUELLEN.md`). Kosten in den
Prüfbildern: aus der Luft +0,4 % Dreiecke, nah am Felsmassiv etwa +12 %.
Offen: flache Kuppen am Rand der Rampe bleiben glatte Felsflächen; das Gelände projiziert die Textur erst ab 45°
seitlich (Terrain3D), darunter ist sie leicht gestreckt. Bild: `docs/bilder/burgfels-2026-12-10/vorher_nachher.jpg`
Prüfen auf dem Referenzrechner:
- Unter den Hofmauern und am Küstenfels: gebrochene Felswand ohne Raster, keine abstehenden Platten, keine Lücken.
- Rampe und Felsmassiv: Felsbänke aus Scans an den Stufen; keine Platten in Wegen oder Mauern.
- Farbe des Felsens passt zum Felsgrund und zu den Mauern.

**Wachturm des Vorwerks (10.12.2026)**: Die Holzrampe vom Westwehrgang auf den eckigen, massiven Wachturm ragte über
die Brustwehr wie ein loser Steg. Jetzt steht in der Nordwestecke des Ordensvorwerks ein hohler Rundturm aus dem
Baukasten der Burg (`burgbau.gd`, Radius 5 m, Plattform auf 14 m): Beide Wehrgänge enden an einer Tür in die
Wachstube, innen führt eine Holzrampe an der Wand entlang durch eine Luke auf die Zinnenplattform. Die Rampe über die
Brustwehr, der Vollturm und seine unsichtbare Kollision sind entfernt; Turmwache (Akt I) und Schild sitzen auf der
neuen Plattform, Maren Sell beschreibt den Weg neu. `burgbau.gd`: die Lage der Plattformrampe ist eine eigene Funktion
(`_plattform_rampe`), damit die Tests sie ablaufen können. `tests/test_region.gd` geht den Westwehrgang entlang durch die
Tür und die Rampe hinauf auf die Plattform; der Durchgangstest der hohlen Rundtürme rechnet jetzt in Weltkoordinaten
(der Vorwerkshof ist gedreht).
Prüfen auf dem Referenzrechner:
- Vorwerk von außen und vom Hof: runder Eckturm mit Zinnen, keine Rampe über der Brustwehr.
- Vom Westwehrgang durch die Tür, die Rampe hinauf, durch die Luke auf die Plattform; Turmwache dort beginnen.
Bild: `docs/bilder/vorwerk-2026-12-10/wachturm.jpg` (von außen, aus dem Hof)

**Leute im Alltag (10.12.2026)**: Mangel M67, dritte Runde. Rund 45 Burgleute hatten keinen Tagesablauf: Der
Burgschmied hämmerte um Mitternacht, an den Tischen saß man rund um die Uhr. `werkzeuge/bau/teil_burgleben.py`:
- Arbeit im Freien (Lager-, Heu- und Ladeplätze, Schmied, Zimmerleute, Steinmetz, Gärtnerin, Markt, Knappen,
  Pferdeknecht, Fuhrleute, Stallknecht): im Morgengrauen aus der nächsten Haustür an den Platz, zur Stille-Stunde
  wieder hinein. Jeder Zweite isst mittags im Haus.
- Die Tische unter den Hoflinden und der Wachtisch sind nur zu den Mahlzeiten besetzt (Mittag, Stille-Stunde).
- In den Gebäuden (Küche, Zeughaus, Rittersaal, Gesindehäuser) geht man nachts schlafen.
- Neu: an jedem der vier Hofbrunnen eine Magd, die Eimer um Eimer ins nächste Haus trägt; ein Knecht trägt Scheite
  vom Hackplatz zur nächsten Tür.
- Die Wege führen um Häuser, Ausstattung und Treppen herum: Wegsuche auf einem 0,5-m-Raster je Hof, mit Schulterabstand;
  Torbereiche (die Tore öffnen sich) und enge Gänge nur, wenn es nicht anders geht. Prüfung `tests/_m67_wege.gd`:
  180 Strecken, keine durch eine Kollision in 1,2 m Höhe. `tests/_m67_zeiten.gd`: tagsüber 37 von 45 da, mittags
  13 an den Tischen, nachts einer (der Knecht ohne Tür).
Prüfen auf dem Referenzrechner:
- Morgengrauen und Stille-Stunde: Leute kommen aus den Türen und gehen hinein, nicht durch Wände oder Wagen.
- Mittag: Tische unter den Linden besetzt; Wasserträgerinnen mit Eimer am Brunnen.
- Nacht: die Höfe leer bis auf Wachen.

**Schwebende Felsen und Pflanzen (10.12.2026)**: Messung aller Stücke in Drachenstein (`tests/_schweben_alles.gd`,
von oben gemessen, ohne die eigenen Kollisionen): 92 Felsen und Klippenstücke schwebten, an Steilküsten bis 5 m.
Ursache: Die Bauskripte setzen Felsen und Pflanzen nach dem groben Höhenraster (2,5 m), das Gelände im Spiel ist von
ATLAS verfeinert und liegt dort tiefer. `felsen.gd` senkt jetzt nach dem Laden jedes Fels-, Pflanzen- und Naturstück
auf den Boden darunter (tiefster Punkt gegen den höchsten Boden unter Mitte und Grundfläche; 94 Stücke). Baumschwamm
bleibt am Stamm. Bäume, Büsche und Gras (`bewuchs.gd`) rechnen schon mit den verfeinerten Höhen; in allen Regionen
schweben höchstens 0,5 m talseitig an steilen Hängen. Andere Regionen haben keine vorab gesetzten Felsen.
Prüfen auf dem Referenzrechner:
- Steilküste und Klippen um Drachenstein: keine Felsen mit Luft darunter, keine Farne in der Luft.

**Musterecke Oberburg-Hof: übermalt statt fotografiert (10.12.2026)**: Rückmeldung des Entwicklers: Die Grafik wirkt
wie Kingdom Come 2, nicht wie Witcher 3; die Farbe ist nur ein kleiner Teil, das Bild ist zu fotorealistisch und leer
(Texturen ohne Ausdruck, kaum Details, Menschen und Tiere glatt). Vision und Stilvorgabe präzisiert (`00-vision.md`,
`stil-vorgabe.md` Abschnitt 1a): glaubwürdig in Form und Funktion, künstlerisch in der Darstellung. Erste Stufe an der
Musterecke (Oberburg-Hof), Mauern und Flächen:
- Hofboden: Feldsteinpflaster (Poly Haven `cobblestone_floor_07`, CC0) statt kleiner, gleichmäßiger Würfel; 2-m-Kachel
  statt 1 m; beim Packen übermalt (`werkzeuge/gelaende_lagen.py`, `UEBERMALEN`): jeder Stein eigene Helligkeit und
  Wärme, Kanten heller, dunkle, erdige Fugen; Albedo-Mittel 90 statt 132 (Bereich 75–115).
- Höfe und Gassen nicht mehr überall sauber: Erde in Flecken zwischen den Steinen. Die Mauerfuß-Regeln (Erde, Schutt;
  Stufe F1) standen vor den Pflasterregeln und wurden in Höfen und Gassen ganz zugedeckt; jetzt danach
  (`daten/gelaende_regeln.json`).
- Mauern und Steinböden (`mauer`, `bruchstein`, `pflaster`, `boden`): Merkmalskarte je Textur
  (`werkzeuge/stein_merkmale.py`, `texturen/<name>_merkmale.png`), im `stein.gdshader` (`mit_merkmalen`): Stein für
  Stein heller/dunkler und wärmer/kühler, Kanten aufgehellt, Vertiefungen dunkel, Fotokorn gedämpft (`glaettung`).
  Hofmauer: Steine größer (Kachel 4,2 statt 2,5 m), Ton 0,98 statt 1,18 (war fast weiß).
- Prüfung: `tests/test_material.gd` (Merkmalskarte vorhanden, unterscheidet Steine, hat Kanten).
- Bild: `docs/bilder/musterecke-2026-12-10/oberburg_hof.jpg` (Kompatibilitätsrenderer, nicht repräsentativ für Licht).
- Höfe bleiben überwiegend gepflastert (`tests/test_terrain3d.gd`: 71 % reines Pflaster, der Rest Pflaster mit Erde
  darüber); der Mauerfuß aus F1 (Erde, Schutt) gilt weiter nur außerhalb des Pflasters, auf dem Pflaster liegt ein
  leichter Schmutzsaum an Wänden. Auf Pflaster wächst nichts, auch unter Erde (`bewuchs.gd`).
- Prüfen (Absturz, zuletzt wieder am 15.12.2026 im vollen Testlauf, einzeln grün): Im zweiten vollen Testlauf stürzte `test_landwege` einmal beim Einhängen von Terrain3D ab
  (Signal 11 in `gelaende_terrain3d.gd`, `add_child`); zwei Wiederholungen fehlerfrei, Ursache im Addon vermutet.
  Am 18.12.2026 erneut, diesmal in `test_akt2` (Zeile 246, `texture_2d_get` im Dummy-Renderer liefert null, dann Absturz
  in `libterrain`); einzeln wiederholt grün (36 OK, Fehler: 0).
Zweite Stufe der Musterecke (11.12.2026): Leben auf dem Boden.
- Unkraut in den Burghöfen (`teil_natur.py`, Abschnitt „Unkraut in den Burghöfen“): am Fuß der Hofmauern (innere
  Mauerflucht aus `MAUERSTUECKE`) und an den Wänden der Hofhäuser Grasbüschel (Poly Haven `grass_medium_01`), Moospolster
  dicht an der Wand und Brennnesseln, gehäuft in Flecken (Rauschen), dazu einzelne kleine Büschel in den Fugen abseits
  der Wege. Frei bleiben Wege, Tore, Treppen, Türen, Vorplätze und Stücke. Rund 1 300 am Mauerfuß, 1 300 an
  Hauswänden, 350 in Fugen. `bewuchs.gd` (Grasfelder) bleibt auf Pflaster gesperrt; das hier sind einzeln gesetzte
  Büschel. Eigener Knoten `Hofbewuchs` (Sichtweite 90 m) ohne „heben“: Das Anheben vergrabener Stücke im Knoten
  `Natur` sucht von 3 m darüber nach unten und hätte die Büschel auf Mauervorsprünge und auskragende Obergeschosse
  gesetzt. Das Grasmodell ist nur 15–30 cm groß und licht, darum 1,6- bis 2,6-fach und zu zweit oder dritt.
- Stroh (Art 29) neu: statt neun flacher Klötze (gelbe Matten) Halme in mehreren Lagen, Textur selbst erzeugt
  (`werkzeuge/stroh_halme.py`, `texturen/stroh_halme_dicht.png`, `_locker.png`; 1 m je Kachel, jeder Halm mit eigenem
  Alphawert). Die Flecken fransen zum Rand aus (Eckenfarbe, `_fleck_weich` in `ausstattung.gd`), Alpha-Schwelle mit
  MSAA-Glättung, die oberen Lagen werfen Schatten auf die unteren.
- An den Arbeitsplätzen (`teil_hofdetails.py`): Stroh bei Heuplatz, Reitpferden, Fuhrwerk, Unterstand, Tränke, Ladeplatz
  und Holzplatz (18 Flecken, ohne Sperrfläche: man geht darüber), Kleinkram, der dort gebraucht wird (Eimer an Tränke und
  Heuplatz, Säcke und Kiste am Unterstand, Fass und Kiste an Schmiede und Markt, Kräuterkübel am Garten; 14 Stücke).
  Am Fuhrwerk kein Kleinkram: dort picken die Hühner (sonst fiel eine Schar weg).
- Fotowerkzeug (`tests/_foto.gd`): baut nach jedem Kamerasprung die nahen Zellen sofort (mit `ORBIT_GDSCRIPT=1`);
  vorher fehlten auf den Bildern Hofdetails und Natur, weil die Zellen erst nach und nach laden.
- Bilder: `docs/bilder/musterecke-2026-12-11/` (Stroh bei den Reitpferden, Mauerfuß der Oberburg, Hof gesamt;
  Kompatibilitätsrenderer).
Offen in der Musterecke: Tiere (Fellzeichnung). Das Unkraut wirkt noch licht (der Grasscan hat wenige, dünne Halme); ein dichteres freies Unkrautmodell (Löwenzahn,
Wegerich, Gänsefingerkraut) wäre der nächste Schritt, wenn es auf dem Referenzrechner zu karg aussieht.
Prüfen auf dem Referenzrechner:
- Oberburg-Hof bei Sonne: Pflaster wirkt wie Novigrad (einzelne Steine, dunkle Fugen), nicht wie ein heller Teppich;
  Erdflecken nicht zu gleichmäßig; Mauerfuß an Häusern und Mauern dunkler.
- Hofmauern: Steine lesbar, kein Rauschen, nicht zu dunkel; Stadtgassen mit dem neuen Pflaster.
- Stroh bei den Reitpferden des Palas und am Heuplatz: liest sich als lose Halme, nicht als gelbe Fläche; in 15–20 m
  Entfernung noch sichtbar (Alpha-Schwelle, Mipmaps); kein Flimmern.
- Unkraut am Mauerfuß: nicht zu gleichmäßig, keine Büschel auf Wegen oder vor Türen; Brennnesseln nicht zu groß.

Dritte Stufe der Musterecke (11.12.2026): Menschen mit Gebrauchsspuren, Wetter im Gesicht, zweite Lage.
Vorher (Probe mit sechs Burgleuten): saubere, einfarbige Kleidung, ein leuchtend roter Wappenrock, glatte, blasse
Gesichter, alle nur Kittel und Gürtel (Schürze bei Magd und Koch).
- Kleidung (`szenen/figuren/kleidung_kern.gdshaderinc`, `kleidung.gdshader`, `kleidung_beidseitig.gdshader`): Die Stoffe
  des Figurenbaukastens bekommen ein eigenes Material, das das bisherige nachbildet (Textur, Normal-, Rauheitskarte,
  Faserglanz, Eckfarben) und darüber legt: Staubschleier und runde Schlammspritzer vom Saum hinauf, ganz unten ein
  Rand aus Erde; große weiche Flecken; ungleich angenommene Farbe; ausgeblichen, wo die Sonne hinkommt; Leder
  abgescheuert. Wie stark, folgt aus dem Beruf (`PersonaBau.gebrauch_fuer`: Knechte, Bauern, Fuhrleute viel Dreck;
  Koch, Schmied, Magd Flecken; Wachen und Geistliche sauberer), fest je Name; Werte auf Zehntel gerundet, damit
  ähnliche Figuren ein Material teilen (`kleidung_gebraucht`).
- Saumhöhe im Alpha der Eckfarben (`mensch_bauen.py`, `verschleiss`; `kleidung.bin` neu): Das Stoffmodul CLOTH rechnet
  Rock, Schürze, Wappenrock und Umhang nah in Weltkoordinaten; die Lage im Modell taugt dort nicht, die Eckfarben reisen
  aber mit. Beim Kettengeflecht (Alpha-Schwelle) bleibt das Alpha 1: Im ersten Versuch schnitt die Saumhöhe das
  Kettenhemd über dem Knie weg (`tests/test_persona.gd` prüft es jetzt).
- Gesichter (`haut_groom.gdshader`, jetzt die Haut aller Menschen aus dem Baukasten): Zonenkarte im UV des Körpers
  (`werkzeuge/persona_haut.py` → `modelle/figuren/persona/haut_zonen.png`: Sonne an Gesicht, Hals, Händen und
  Unterarmen; Röte an Nase, Wangen, Ohren; Glanz an Stirn, Nase, Lippen; Hände), die Masken stammen aus der alten
  Hautbearbeitung (`mensch_bauen.py`, jetzt `haut_zonen`). Je Figur Bräune, Röte, Schmutz an den Händen und Falten
  (`PersonaBau.wetter_fuer`: aus Alter und Beruf; wer draußen arbeitet, ist braun und wettergegerbt, Schmied und Koch
  rot vom Feuer). Falten als Relief aus dem Hochpass der Hauttextur über Bildschirmableitungen (keine Tangenten, keine
  weitere Karte), bei Alten stärker, in der Ferne ausgeblendet.
- Zweite Lage: Gugel (Schulterkragen aus Wolle mit dem Halsteil der zurückgeschlagenen Kapuze, vorn und hinten in
  einem flachen Zipfel länger) über dem Kittel, bei etwa jedem zweiten Mann, der draußen arbeitet (`figur.gd`,
  `traegt_gugel`), in Braun, Graubraun, verblasstem Krapprot, Waldgrün oder Ocker. Gebaut wie der Kittel aus der
  Hilfsgeometrie (`mensch_bauen.py`, `gugel=1`, neue glatte Unterkante `unterkante`), im Baukasten der Satz `gugel`.
- Farben gedeckter: Wappenrock Krapprot (0,56/0,17/0,12) statt Leuchtrot; Strohhut aus ausgeblichenem Stroh statt
  Orange (Geflechttextur umgefärbt, `modelle/figuren/menschen/QUELLEN.md`).
- Prüfung: `tests/test_persona.gd` (Wetterwerte, Zonenkarte und Werte im Hautshader, Saumhöhe im Alpha, Gugel auf den
  Schultern, Kleidungsshader mit den Werten, Kettenhemd ganz).
- Bilder: `docs/bilder/musterecke-2026-12-11/menschen_vorher_nachher.jpg`, `menschen_koepfe.jpg`,
  `menschen_saum.jpg` (Kompatibilitätsrenderer: Das Haar erscheint dort weiß, weil der Haarshader
  `textureQueryLod` braucht; im Spiel mit Forward+ nicht).
Offen: weitere Lagen (Weste, Wickelgamaschen, Gürteltaschen und Messer aus Stoff und Leder statt Kästchen), Flicken je
Figur (die Flicken des Bauskripts sind im Baukasten noch aus), Frauen ohne zweite Lage (Umschlagtuch wäre das
Gegenstück zur Gugel).
Prüfen auf dem Referenzrechner:
- Burgleute nah (Gespräch): Gesichter wettergegerbt, aber keine Schminke; Falten nicht körnig; Hände der Knechte
  schmutzig.
- Kleidung: Dreck am Saum als Spritzer und Rand, nicht als Muster; kein Flimmern der Tupfen in 5–15 m; Flecken nicht
  zu groß; Wappenrock gedeckt rot.
- Knechte mit Gugel beim Gehen und Arbeiten: kein Durchstechen an Schultern und Hals, Kragen folgt den Armen.
- Wachen: Kettenhemd an Armen und Rock sichtbar.

**Stoff und Haar ruhig, Kleidung weiter geschnitten (11.12.2026)**: Rückmeldung des Entwicklers: Kleidung und Haare
flattern unnatürlich oft hin und her, die Kleidung sieht nicht nach Kleidung aus.
- Ursachen gemessen (`tests/_stoff_unruhe.gd`, vier gehende Figuren): Die Dämpfung bremste gegen die Welt statt gegen
  den Körper, also hing der Stoff beim Gehen etwa 8 cm hinter seinem Platz und schlug am harten Spielraum an (10–30
  Richtungswechsel je Sekunde). Lagen stießen gegen ein veraltetes Bild der Unterlage hart weg (Schürze, Umhang).
- Behoben im Kern (`custodum-engine`, `tuch.cpp`): Dämpfung relativ zur Körperbewegung, weicher Spielraum (Feder ab
  der Hälfte, hart erst beim 2,5fachen), Beinkapseln zwischen den Teilschritten mitgeführt, Lagen weich mit tiefer
  harter Grenze (`lage_nachgeben`). `StoffTakt` rechnet in Wellen: Ein Stoff wartet, bis seine Unterlage fertig ist.
  Lagen umgedreht: Der Kittelrock wird hinter Schürze und Wappenrock geschoben (nicht umgekehrt). Haar
  (`haar.cpp`) ebenso relativ zum Kopf gedämpft, Dämpfung der Karten 0,35 (kurz) und 0,2 (lang).
- Ergebnis (Richtungswechsel je Sekunde beim Gehen, vorher → nachher): Kittelrock 11,6 → 6,1, Schürze 28,6 → 13,
  Wappenrock hinten 30 → 7,7, Umhang 18 → 5–8, Haar Ruck 8,5–15 → 3,3 m/s².
- Kleidung weiter (`mensch_bauen.py`): Kittel und Gugel nicht mehr knapp um die Haut gezogen, sondern geglättet und
  mit Mindestabstand (Kittel 1,8 cm am Rumpf, 1,4 cm an den Armen, Gugel 3,4 cm); Ärmel enden 4,5 cm vor dem
  Handgelenk gerade; der Kittel endet 6 cm unter der Taille und bauscht über dem Gürtel. Färbung und Flecken aus den
  Eckfarben statt UV-Rauschen (keine hellen Vierecke mehr an den Nähten der Kastenprojektion).
- Prüfung: Kern `tests/cloth` (neu: „Am schwingenden Körper“), `tests/haar`; Spiel `test_cloth`, `test_haar`,
  `test_persona`.
Offen: Die Brust zeichnet sich durch den Kittel noch ab; die Ränder der Gugel sind etwas zackig.

Vierte Stufe der Musterecke (11.12.2026): Tiere mit Fellzeichnung.
- Eigener Fellshader `szenen/figuren/tier_fell.gdshader` statt getönter Standardmaterialien (die Vorlagen waren zum
  Teil metallisch und wirkten wie Plastik): Tönung der Art, dann gedeckter; jedes Tier etwas heller oder dunkler;
  Rücken dunkler, Bauch heller (Wolle umgekehrt); dunkle Beine bei Pferd und Esel; weiße Fesseln bei manchen Pferden
  (je Bein); Relief des Haarstrichs aus der Textur (in 3–12 m ausgeblendet); Schlamm an Hufen und Klauen, Spritzer,
  Staub auf dem Rücken (Vieh schmutziger als Hund und Katze); nie glänzend (Rauheit ≥ 0,62), Schimmer am Umriss.
- Werte je Art in `tier.gd` (`FELL`), Raum des Tiers und Abweichungen als Instanzwerte je Netz.
- Farben: Kuh gedeckt rotbraun-bunt, Schwein rotbraun ohne Glanz, Schaf wollweiß, Wolf grau.
- Prüfung: `tests/test_tiere.gd` (liest die Tönung jetzt aus dem Fellshader).
- Bild: `docs/bilder/musterecke-2026-12-11/tiere_vorher_nachher.jpg` (links vorher, rechts nachher).
Prüfen auf dem Referenzrechner: Fell nicht speckig im Gegenlicht; Schlamm an den Beinen glaubhaft, nicht wie Socken;
kein Flimmern des Reliefs in mittlerer Entfernung.

**Rückmeldung 11.12.2026 (abends), Tiere**: Schafe mit komischer Textur, Laufanimation der Tiere passt nicht,
Schweine mit verbuggtem Laut.
- Schaf: Das Relief des Fellshaders las die Farbtextur fest in Stufe 0 (ohne Mip) und die Spritzer hatten eine harte
  Schwelle in feinem Muster: Beides flimmerte in der Entfernung als weißes Rauschen. Jetzt mit der Mip-Stufe des
  Bildpunkts, Spritzer mit weicher Kante und fern ausgeblendet; beim Schaf Relief und Schimmer schwächer.
- Gang (PULSE, `custodum-engine/src/pulse`): Das Bein drehte starr um die Hüfte. Beim Hund (Oberschenkel in der Ruhe
  fast waagrecht) hob sich so das Knie über die Hüfte, der Unterschenkel pendelte nach hinten, die Hinterbeine
  verknoteten sich. Jetzt folgt der Fuß einer Bahn (Stütze gerade am Boden, Schwung im Bogen gehoben), Hüfte und
  Knie folgen über zwei Glieder; das unterste Glied neigt sich mit. Der Takt wird schneller, bevor der Schwung über
  etwa 26° geht (vorher fest ±34° bei 1,4 m/s). Bodenhöhe misst das Tier am gestellten Modell (`_boden_im_skelett`).
  Gehtempo von Hund 1,0, Katze 0,8, Wolf 1,1 m/s (schneller traben sie). Beugung bei Hund, Wolf, Schaf 0,45.
- Laute: Schwein, Kuh und Schaf waren synthetisch und klangen nach Maschine; jetzt echte Aufnahmen vom Hof
  (Mudchute City Farm, CC-BY-SA 3.0, Namensnennung im Abspann; `klaenge/QUELLEN.md`).
- Prüfung: `tests/test_tiere.gd`, Kern `tests/pulse` (neu: Hund im Schritt, natürlicher Schwung, schlupffrei).
Offen: Die dünnen Beine des Schafs kreuzen sich im Schritt noch leicht.

**Tiere-Block X1 (18.12.2026)**: Laufanimationen kaputt, Modelle veraltet, Schaffell, Schweinelaut.
- Gummibeine bei Hund, Wolf und Schaf: Die Modelle von kenchoo haben IK-Zielknochen (IKBackLeg, IKFrontLeg) an der
  Wurzel. An ihnen hängen die Pfoten fast ganz, und sie bewegten sich nicht mit, als PULSE die Beine lief: Die
  Beine dehnten sich wie Gummi, die Pfoten blieben stehen. tier.gd (`_fuesse_anhaengen`) hängt sie an den
  Unterschenkel. Die Vorderbeinkette beginnt am Oberarm (die Schulter lag im Gangbild fast im selben Punkt). Beim
  Hund hängen zwei lose Teilchen neben den Hinterpfoten allein am neutral_bone; sie blieben als Flecken am Boden und
  sind jetzt ausgeblendet. Die Beinkette des Schweins beginnt an der Hüfte statt am Knie (das Hinterbein schlug nach
  hinten aus). Hinterbeine des Schafs kreuzen sich nicht mehr. Test: Pfote folgt dem Bein.
- Kuh rotbunt statt schwarzbunt, Schwein dunkel graubraun statt rosig: Die Tönung vervielfachte nur (Schwarz blieb
  schwarz, Rosa wurde dunkles Rosa). Jetzt umgefärbte Farbtexturen (`werkzeuge/tiere_umfaerben.py`) mit Haarstrich;
  Augen, Hörner, Nase und Klauen bleiben. Ein besseres Schweinemodell gibt es frei lizenziert nicht: Die
  geriggten Schweine auf Sketchfab sind Comicfiguren, die realistischen haben weder Skelett noch Textur.
- Schafwolle: Die harten dunklen Rillen zwischen den Locken wirkten wie zerknittertes Papier. Der Fellshader hat
  neu je Art Kontrast (Schaf 0,45 zum örtlichen Mittel), Stärke der Normalkarte (0,45) und Durchlicht (0,35).
- Schweinelaut: Die drei Mudchute-Grunzer waren 0,2 bis 0,36 s kurz und knackten. Jetzt sieben Grunzfolgen von 1 bis
  3 s aus einer CC0-Aufnahme (felix.blume, Freesound), Tiefpass 3,2 kHz gegen Ticken und Strohknistern
  (`klaenge_erzeugen.py --schwein`).
- Pferd neu (Freigabe des Entwicklers: bessere Modelle direkt einbauen): „Akhal-Teke Stallion“ von Animal Animator
  (CC BY 4.0) statt des groben Schecken. Anatomisches Gerüst, Muskeln, Mähne und Schweif als Haarkarten. Eigenes
  Stehen (Kauen), Trab und Galopp; der Schritt kommt aus PULSE. Dafür übernimmt tier.gd vorher die Haltung aus dem
  ersten Bild des Stehens als Ruhehaltung (sonst steiler Hals, waagrecht abstehender Schweif). Sechs Fellfarben als
  Tönung des goldbraunen Modells. Grasen entfällt (keine Animation im Modell). Rund 162 000 Dreiecke (vorher 20 000),
  davon 48 000 in den Augen; Godot erzeugt beim Import Detailstufen, kleine Teile fallen früh auf wenige Dreiecke.
  Verworfen: MAXDESIGN „Horse“ (nur Schritt, Ruhehaltung im Galoppsprung), Kaltblut von honved444 (im Geschirr).
Offen: Das Schwein bleibt in der Form plump (Modell). Das Pferd ist eine schlanke Rasse; ein stämmigeres freies
Modell mit Gerüst gab es nicht. Im Spiel prüfen, ob viele Pferde nah (Stall) die Bildrate drücken.

**Rückmeldung 11.12.2026 (abends), Menschen**: Kleidung sieht nicht aus wie Kleidung, Stoffphysik verbuggt (Rock
beim Knien zerknüllt, Beine kommen durch; Umhang steht ab), Haare passen bei vielen nicht.
- Kleidung um 1750 aus modellierten Schnitten des MakeHuman-Bestands (`werkzeuge/mhkleidung/QUELLEN.md`, CC0 und
  CC-BY): Hemd, Weste, lange Wollhose, Schuhe (Knecht, Koch mit Leinenschürze, Schmied mit Lederschürze), Hemd,
  Mieder, weiter Rock (Frau; Magd dazu Schürze und Haube), Kutte mit Kapuze und Hose (Mönch). Ersetzt die im
  Bauskript erzeugten Kittel und Kleider, die wie Gummi wirkten. Die Drucke der Stücke (Blumen, Tarnmuster) sind
  nicht übernommen: `mensch_bauen.py backe_stoff` backt Leinen, Wolle, Leder in wahrer Größe in ihre Texturen, die
  Faltennormalen der Schnitte bleiben. Option `mhkleid=pfad|stoff|farbe|rolle`; die Rolle wählt im Spiel Farbe je
  Figur und Faserglanz wie bisher.
- Lagen (`lege_lagen`): Reihenfolge von innen nach außen; was unter einem äußeren Stück über derselben Haut liegt,
  wird darunter geschoben, sicher Verdecktes weggelassen (Hemd stieß durch Weste, Hose, Mieder und Rock).
- Röcke, Kutten, Schürzen hängen an beiden Beinen, nach der Seite gewichtet, nicht am Fuß; kein Federstoff mehr bei
  diesen Sätzen. Sitzen sauber, Knien ohne durchstoßende Beine.
- Gugel abgeschaltet (Spätmittelalter, saß kastig über den neuen Schnitten); unter der Kapuze kein Haar.
Offen: Beim Knien bauscht sich der Rock am Boden. Wache und Ritter noch mit Wappenrock, Kettenhemd und Umhang
(Umhang steht ab).

**Körperbau, Lagen und Haare (X3, 11.12.2026)**:
- Körperbau: Der Körper unter der Kleidung war schlank; massig wirkten die Ballonärmel des Leinenhemds (bei Männern
  und Frauen dasselbe Stück). `lege_lagen` staucht den Abstand über Arm- und Schulterhaut über 1.2 cm auf ein
  Drittel, zum Rumpf hin weich auslaufend.
- Lagen nach Hautnormalen statt nach nächster Hautecke (die Hose lag sonst stellenweise unter der Haut, Haut an der
  Taille); jede Lage mindestens 6 mm plus 5 mm je Lage darunter über der Haut, auf der ganzen Fläche abgetastet.
- Lagen gemeinsam gebunden (`persona_kleidung.py`): eine innere Ecke bis 2 cm unter einem äußeren Stück hängt an
  denselben Hautpunkten wie dieses und übernimmt weich dessen Knochengewichte. Hemd und Weste liefen sonst auf
  anderen Körpern und mit gesenkten Armen auseinander, das Hemd stach in Fetzen durch.
- Das Hemd steckt im Rock (unterhalb des Rockbunds entfällt es); unter der Schürze liegt der Rock hinter deren
  innersten Faltentälern (der Rock war zwischen den Rüschen zu sehen); Rockgewichte räumlich geglättet.
- Lose Schürzen schieben das Hemd darunter, lassen aber nichts weg (neben den Trägern fehlte sonst Stoff am Hals).
- Haare um 1750: Männer kurz oder mit Zopf, Glatze nur bei älteren Männern; Frauen mit zurückgebundenem Haar, meist
  unter Leinenhaube (60 %) oder Kopftuch (20 %). Bob, offenes langes Haar und Pony entfallen; die Magd trägt die
  Haube aus `figur.gd` statt des Bestandsstücks.
Offen: Die Haube wirkt wie eine enge Kappe (zu glatt, zu wenig Volumen). Gesichter Älterer wirken rau und zu orange.
Am Westensaum blitzen kleine Hemdflecken.

**Haltung, Hals, Haut, Haube und Kleidung (X4, 12.12.2026)**:
- Haltung (`bewegungen_uebernehmen.py`, Schritt 5a): Die übertragenen Aufnahmen zogen die Schlüsselbeine etwa 41°
  zu weit nach vorn (hängende Schultern), beim Gehen 12–19° hoch (der Hals verschwand), der Hals war 23° statt 11°
  vorgeneigt. Schlüsselbeine und Hals werden im Mittel auf eine aufrechte Haltung gedreht, die Bewegung um das
  Mittel bleibt. Die Finger sind leicht gekrümmt statt zur Faust geballt.
- Reden: Die Gesten der CMU-Aufnahme (Arme weit ausgebreitet, auffällig bei den Mägden) sind auf die Hälfte
  gedämpft, beim Sitzen auf 60 %.
- Schürze: Die Frauenschürze ist eine geschlossene, knapp 1 mm dicke Doppelschale (auch das Hemd hat zwei Schalen);
  beidseitig gezeichnet flimmerten die Schalen auf Abstand gegeneinander. Solche Stücke werden einseitig gezeichnet
  (`geschlossene_schale`). Röcke und Kittel liegen unter einer Schürze hinter deren Faltentälern.
- Haut (`haut_groom.gdshader`): Bräune und Röte ziehen weniger nach Gelb-Rot, die Sättigung ist gedeckelt (alte und
  verwitterte Gesichter waren orange); das Faltenrelief nimmt nur noch gröbere Stufen der Vorlage (das Porenrauschen
  machte die Haut körnig wie Leder) und ist schwächer.
- Haube und Kopftuch (`figur.gd`): Die Rauheitskarte des Leinens steht im Grünkanal, gelesen wurde Rot (≈ 0,02):
  Haube, Kopftuch und Mütze glänzten wie Gummi, daher die „Schwimmhaube“. Die Haube ist nun eine Leinenhaube um
  1750: Kopfteil am Hinterkopf gebauscht und eingereiht, vorn anliegend, eine gekräuselte Rüsche ums Gesicht, die
  nach hinten ausläuft; das Kopftuch sitzt locker mit Falten.
- Kleidung: Umgebungsverdeckung in den Eckfarben (`verdeckung` in `mensch_bauen.py`, Strahlen durch ein Gitter aus
  Körper und allen Lagen): Faltentäler, Stoff unter der Schürze und unter Rüschen, Kragen und Achseln sind dunkler.
  Die Kleidung wirkt dadurch weniger wie eine flache Textur.
Offen: Nähte, Knöpfe und Säume als eigene Einzelheiten fehlen noch. Die Gesten bei der Arbeit sind noch steif. X2
(Rock beim Knien, abstehender Umhang, Aussehen der Wache) und X1 (Tiere) sind noch nicht bearbeitet.

**Haltung, Kragen und Frisuren (X5, 12.12.2026)**:
- Blick: Die Aufnahmen senkten den Kopf um 15–20°, die Leute schauten zu Boden. Die mittlere Neigung des Gesichts
  liegt nun 3° (Stehen) bis 9° (Rennen) unter der Waagerechte (`KOPF_NEIGUNG`). Hocken und Aufheben bleiben, wie sie
  sind.
- Rumpf (zweite Rückmeldung, "so steht doch kein Mensch"): Die Wirbel des Ziels liegen anatomisch anders als die
  der Aufnahme. Das unterste Glied zeigt in Ruhe 14,5° nach vorn, in der Aufnahme 7° zurück. Die Übertragung nach
  Richtungen bog den Rücken darum ins Hohlkreuz: Brust heraus, Gesäß hinaus. Becken und Wirbel nehmen jetzt im
  Mittel die Ruhelage des Körpers ein, als Ganzes leicht nach vorn geneigt (1° im Stehen, 4° beim Gehen, 12° beim
  Rennen; `RUMPF_NEIGUNG`). Atmen, Wiegen und Drehen bleiben.
- Arme im Stehen: Vorher hingen sie durchgestreckt und eng am Körper (Ellbogen 4°, wie beim Strammstehen), die
  Unterarme einwärts gedreht (von vorn sah man die Handrücken). Jetzt sind sie 6° abgespreizt, der Ellbogen ist 9°
  gebeugt, und der Unterarm ist so gedreht, dass die Handfläche zum Oberschenkel zeigt (`ARM_HALTUNG`). Mit und ohne
  PULSE ist die Haltung gleich; das Modul verbiegt nichts.
- Hände (Nahaufnahme): Die Finger waren als fester Anteil der Quaternius-Faust gebeugt. Das waren 39° an jedem Glied,
  zusammen über 110° je Finger, also Krallenhände, die von der Seite wie ein abgeknicktes Handgelenk aussahen. Jetzt
  beugt sich jedes Glied einzeln, wie bei einer locker hängenden Hand: Zeigefinger 10/14/8°, zum kleinen Finger hin
  zunehmend bis 20/26/14° (`FINGER_BEUGUNG`). Der Daumen der T-Haltung stand weit ab und liegt nun 22° näher am
  Zeigefinger (`DAUMEN_ANLEGEN`). Das gilt für alle Bewegungen.
- Kragen: Die Kleidung erbte von der Halshaut Gewichte am Kopfknochen, und der Blick (dreht den Kopf bis 140°) nahm
  den Kragen mit. In `persona_kleidung.py` gehen diese Gewichte auf den Hals über; nur die Kapuze bleibt am Kopf.
- Frisuren: `ponytail01` entfällt. Es war ein hoch angesetzter, abstehender Damenzopf unserer Zeit, starr am Kopf,
  der beim Neigen nach hinten abstand. Frauen tragen nun stets Haube (70 %) oder Kopftuch. Unter Kopfbedeckungen ist
  auch die getönte Kopfhaut der Frisur aus (sie stand als dunkler Block unter dem Haubenrand).
- Gesicht orange: Mit dem Licht des Spiels (Sonne 2,0, Sättigung ×1,12) war das in der Probe nicht nachzustellen. Die
  echte Szene stürzt in der Prüfumgebung beim Aufbau des Geländes (Terrain3D) ab. Bitte im Spiel nachsehen.
Offen: Männer mit Zopf im Nacken (um 1750 üblich) als eigene, bewegliche Frisur. Ein gelegentlicher Absturz beim
Aufbau von Terrain3D (`gelaende_terrain3d.gd:246`, auch in `test_akt2`).

## PERSONA Phase 1: Anatomie und Haltung (12.12.2026)

Plan und Ursachen in `docs/persona-analyse.md`.
- Teilknochen (U2): Neben Ober- und Unterarm liegen je Seite drei Hilfsknochen (`clavicle_schulter`, `upperarm_oben`,
  `lowerarm_oben`) mit den Gewichten der MakeHuman-Knochen shoulder01, upperarm01 und lowerarm01, die vorher mit
  Schlüsselbein, Ober- und Unterarm verschmolzen waren. Der Modifikator `PulseTeilknochen` (Engine, PULSE, C++)
  zerlegt je Bild die Bewegung des Hauptknochens in Schwenk und Drehung um die Knochenachse, bezogen auf die Bindung,
  und gibt den Hilfsknochen einen Anteil: Schulter halber Schwenk, oberer Oberarm halbe Drehung, oberer Unterarm
  35 % der Drehung. Vorher brach der Arm beim Drehen am Ellbogen wie ein Bonbonpapier ein; jetzt verläuft die Drehung
  über den ganzen Arm. Die Animationen bleiben unverändert auf den Hauptknochen.
- Beim Zusammenlegen auf vier Knochen je Ecke kamen am Trapez bis zu sieben Knochen zusammen; das Abschneiden ließ
  eine Wulst hinter dem Hals stehen. `mensch_bauen.zusammenlegen` legt dort die Hilfsknochen wieder in ihren alten
  Knochen, schlimmstenfalls genau wie vorher (Gegenprobe: gleiche Bilder bis auf Rauschen).
- Kosten: sechs Knochen je Figur, ein Modifikator ohne Speicher je Bild, derzeit bei allen Figuren (nicht nur nah).
- Stehhaltungen (U3): Statt einer einzigen Ruhe stehen die Leute in einer von neun Haltungen aus 100STYLE: locker,
  Gewicht auf dem linken oder rechten Bein, Hände auf dem Rücken, Arme verschränkt, Hände in den Hüften, alt gebeugt,
  müde, Hände gefaltet. Die Wahl ist fest aus dem Namen und nach Beruf und Alter gewichtet (`Figur.stehhaltung`):
  Wachen oft mit den Händen auf dem Rücken, Geistliche mit gefalteten Händen, über 58 Jahre oft gebeugt; Kinder, die
  Spielerfigur und wer etwas trägt stehen locker. Die Standbein-Aufnahmen neigten den ganzen Oberkörper stilisiert
  rund 30° zur Seite; übernommen wird nur das gekippte Becken, Rumpf, Hals und Kopf stehen aufrecht darüber
  (`BECKEN_SEITE`, `HALS_SEITE` in `bewegungen_uebernehmen.py`).
- Präsentationshaltung: `PersonaBau.praesentieren(modell)` stellt ein gebautes Modell in die lockere Ruhe statt der
  A-Haltung der Bindung (für Vorschau, Editor, Bilder), ohne Skelett oder Bindung zu ändern.
- Körpergröße: Der Regler streute bis 0,65; das gab Männer bis 196 und Frauen bis 182 cm. Jetzt zur Mitte gehäuft
  zwischen 0,30 und 0,56: Männer etwa 160 bis 183 cm (Mittel 170), Frauen 146 bis 170 cm (Mittel 156), wie um 1750
  belegt. Eigener Zufall, die übrigen Regler jeder Person bleiben wie sie waren.
- Proportionsprobe (`tests/_p1_masse.gd`, gegen Drillis und Contini): Kopfhöhe 0,122–0,138 der Körpergröße, Hand
  0,105–0,117, Unterarm, Ober- und Unterschenkel, Hüft- und Knöchelhöhe im Soll; Schulterbreite (Gelenk zu Gelenk)
  plausibel unter dem Akromionmaß. Abweichung: Der Oberarm (Schultergelenk bis Ellbogen) misst 0,141–0,154 statt
  0,186; der hängende Ellbogen sitzt so etwa 4 cm zu hoch, die Fingerspitze wegen längerer Unterarme und Hände nur
  etwa 2 cm. MakeHuman hat dafür `measure-upperarm-length`; das wird mit Bildern geprüft, bevor es für alle gilt.
- Vorgekippter Stand ("springen die grad Ski?", Rückmeldung 12.12.2026): Gemessen mit dem Lot (`tests/_p1_lot.gd`,
  Lage der Gelenke vor der Mitte der Sprunggelenke) standen alle Figuren in allen Stehhaltungen, Mann wie Frau, als
  Ganzes nach vorn gekippt: Unterschenkel 5–13° vor der Senkrechten, Kopf 9–11 cm vor dem Knöchel, Knie 6–23°
  gebeugt (Idle_Talking). Ursache war die Übertragung der Aufnahmen, nicht PULSE (ohne PULSE gleiche Werte). Jetzt
  in `bewegungen_uebernehmen.py` für alle Standaufnahmen: `knie_strecken` bringt die mittlere Kniebeugung auf 3°
  (alt 8°, müde 5°; beim Standbein nur das Standbein, das Spielbein darf bis 12° locker bleiben), `ins_lot` dreht
  alles oberhalb der Füße um die Sprunggelenke zurück, bis der Kopf im Mittel über dem Knöchel steht; die Füße
  bleiben flach. Im Spiel gemessen danach: Kopf 2–4 cm vor dem Knöchel (alt 5 cm), Unterschenkel 1–3,5°, Knie fast
  gestreckt, Gesamtneigung 0,4–1,6° (vorher 3,4°). Die Körper im Spiel tragen den Kopf bei gleichen Drehungen rund
  3 cm weiter vorn als das Quaternius-Skelett; `LOT_KOPF` berücksichtigt das.
- Gewichtsverteilung ("zu statisch und symmetrisch", Rückmeldung 12.12.2026): Neue Schicht `STANDBEIN_SCHICHT` in
  `bewegungen_uebernehmen.py` legt eine ruhige Aufnahme als Ganzes auf ein Standbein um, Glied für Glied abhängig
  statt einzeln verschoben: Becken über den Standfuß und auf der Spielbeinseite 5,5–7° abgekippt, Hüfte des
  Spielbeins etwas vor; Standbein fast gestreckt, Fuß etwas zur Mitte; Spielbein mit eigenem Fuß vor oder zur Seite
  und auswärts gedreht, Knie 8–27° einwärts gebeugt (zwei Glieder, die Füße bleiben flach); Lendenwirbel biegen
  zurück, die Schulterlinie kippt gegenläufig (2–4°), der Brustkorb dreht etwas zurück; Hals zum Teil, Kopf ganz
  aufgerichtet; Arme hängen danach lotrecht und je Seite verschieden (über dem Standbein gerader und etwas zurück,
  auf der anderen Seite vor und mehr gebeugt), die Finger je Hand ungleich gebeugt. Zehn Haltungen: locker mit
  Spielbein vor oder zur Seite, Hände auf dem Rücken, Arme verschränkt, Hände in den Hüften, jeweils links und
  rechts; dazu die bisherigen auf beiden Beinen. Die alten Standbein-Aufnahmen (LeanLeft/LeanRight, Oberkörper 30°
  zur Seite) entfallen.
- Figuren (`figur.gd`): Jede hat eine Familie von Stehhaltungen (`STEHFAMILIEN`, nach Beruf und Alter, fest aus dem
  Namen) und verlagert darin alle 12 bis 40 Sekunden das Gewicht, meist aufs andere Bein, selten kurz auf beide;
  der Übergang dauert 1,4 s. Kinder, Spielerfigur und wer etwas trägt stehen weiter fest locker.
- Präsentationshaltung: `PersonaBau.praesentieren` nimmt jetzt `PRAESENTATION` = `Idle_Rechts` (Gewicht rechts);
  Skelett und Bindung bleiben unberührt.
- Tests: `test_bewegungen` prüft das Lot aller Stehhaltungen (Kopf über den Sprunggelenken, gestrecktes Knie) und
  jede Standbein-Haltung (Hüfte über dem Standbein höher, Schulter gegenläufig, Knie, Becken und Kopf über dem
  Standfuß) sowie den Gewichtswechsel; `test_persona` die Präsentationshaltung mit Standbein.
- Offen: Beim Gewichtswechsel gleiten die Füße während des Übergangs an ihren neuen Platz (kein eigener Schritt);
  Alte, Müde und Mönch stehen weiter auf beiden Beinen. (Behoben in Stufe 2, siehe unten.)
- Offen aus den Bildern: Bei verschränkten Armen und Händen in den Hüften dringen die Hände etwas in Weste oder
  Mieder ein (Phase 2, Kleidung mit Dicke).

## PERSONA Stufe 1 und 2: Bewegungsprofil je Person, Standbein zur Laufzeit (12.12.2026)

Wunsch: Die Figuren sollen ihre Haltung selbst bestimmen und dynamisch anpassen, jede Person einzigartig.

- Die gebackenen Standbein-Aufnahmen (`STANDBEIN_SCHICHT`, zehn Clips `*_Links`/`*_Rechts`) sind entfernt. Die
  Aufnahmen stehen auf beiden Beinen; das Gewicht legt jetzt das Engine-Modul PULSE zur Laufzeit auf ein Bein
  (`PulseStand`, custodum-engine `src/pulse/stand.h`), mit denselben anatomischen Zusammenhängen wie vorher
  (Becken, Knie, Spielbein, Lendenwirbel, Schulterlinie, Hals und Kopf, Arme, Finger), aber stufenlos und je Person
  verschieden.
- Echter Schritt beim Wechsel: Der Fuß gleitet nicht mehr. Erst wandert das Gewicht aufs andere Bein (kritisch
  gedämpft, ohne Nachschwingen), dann hebt sich der entlastete Fuß, setzt um und auf. Ein Fuß bewegt sich nur, wenn
  das andere Bein mindestens 70 % trägt.
- Bewegungsprofil (`szenen/figuren/bewegungsprofil.gd`): fest aus Name, Alter, Geschlecht, Gewicht, Beruf.
  Beckenkippen 0,05–0,16 rad (Frauen etwas mehr, Alte weniger), Gegenbewegung des Rumpfs, Knie (Alte gebeugter),
  Armzugaben, Fingerlockerheit, Dauer und Höhe des Umsetzens (Alte langsamer und flacher), wie lange jemand auf
  einem Bein bleibt (Kinder zappeln, Wachen halten aus), Lieblingsbein, Anteil kurz auf beiden Beinen, wohin der
  Spielbeinfuß gestellt wird (vor oder zur Seite, Zehen auswärts).
- Figuren (`figur.gd`, `_stand_steuern`): PulseStand sitzt gleich nach der Haltung, vor den Füßen auf dem Boden.
  Im Stehen (auch beim Reden, mit Fackel oder Schwert) entscheidet die Figur nach ihrem Profil; beim Gehen,
  Sitzen, Knien, Arbeiten und einmaligen Aktionen blendet die Schicht in 0,25 s aus, nach dem Anhalten steht sie
  kurz auf beiden Beinen und verlagert dann. Familien mit gehaltenen Armen (Rücken, verschränkt, Hüften, Mönch),
  Fackel, Schwert und Tragen lassen die Arme, wie die Aufnahme sie hält. Ab 50 m ist die Schicht aus.
- Alte, Müde und Mönch stehen jetzt ebenfalls mit Standbein (vorher nur auf beiden Beinen).
- Präsentationshaltung: `PersonaBau.praesentieren` nimmt `Idle` und stellt das Modell über PulseStand auf das
  rechte Bein, Spielfuß 11 cm vor, auch außerhalb des Szenenbaums.
- Tests: `stand_test.cpp` (Engine, 20 Prüfungen: neutral gleich der Animation, Hüfte und Schulter, Becken über dem
  Standfuß, Knie, Füße flach, Kopf, Arme, Finger, Spiegelbild, Wechsel mit zwei Schritten ohne gleitenden
  belasteten Fuß); `test_bewegungen` prüft im Spiel Standbein, Wechsel auf beide Seiten mit Umsetzen, Profile je
  Person und das Ausblenden beim Gehen; `test_persona` die Präsentationshaltung mit vorgestelltem Spielfuß.
- Als Nächstes: Stufe 3, Gang und Lauf je Person (Stile aus 100STYLE gemischt, Schrittlänge, Armschwung, Tempo nach
  Profil); Stufe 4, Zustände aus ANIMA (Müdigkeit, Kälte, Last, Gegenüber) ins Profil.

## PERSONA Stufe 3: Gang je Person (12.12.2026)

- Gangarten (`figur.gd`, `gangart()`): Wer im Stehen die Hände hält (Rücken, verschränkt, Mönch), hält sie auch beim
  Gehen; diese Gänge setzt `bewegungen_uebernehmen.py` zusammen (`ZUSAMMEN`: Beine, Becken und Rumpf vom
  gewöhnlichen Gang, die Arme aus der Stehhaltung), denn die passenden 100STYLE-Gänge waren mit 0,6–0,8 m/s zu langsam.
  Dazu aus 100STYLE ein schwerer Gang (Heavyset, für schwere Leute) und ein aufrechter (Proud, für Ritter und Wachen
  unter 50), je nach Name. "Old", "Depressed" und "Monk" aus 100STYLE (0,2–0,6 m/s, überzeichnet) sind nicht
  übernommen: Alte und Müde gehen den gewöhnlichen Gang, von PULSE umgeformt.
- Gangbild (Engine-Modul PULSE, `PulseGangbild`, vor allen anderen Schichten): formt jede Gangaufnahme je Person um,
  ohne den Takt zu ändern. Armschwung je Seite (die meisten schwingen einen Arm mehr), Drehen des Rumpfs,
  Beckenbewegung (Frauen etwas mehr), Schrittlänge, Rumpf vor (Alte bis rund 9°, der Kopf richtet sich wieder auf),
  Kopfneigung, Schultern, Arme ab (Schwere), Ellbogen, Spurbreite, Füße auswärts. Längere Schritte spielen die
  Aufnahme entsprechend langsamer ab (kein Rutschen der Füße). Beim Joggen, Rennen und Stehen blendet es aus.
- Eigenes Gehtempo (`Bewegungsprofil`, `person.gd`): Faktor 0,72–1,15 auf das Tempo des Tagesablaufs; Alte und Müde
  langsamer, Kinder etwas schneller.
- Tests: `gangbild_test.cpp` (Engine, 15 Prüfungen: neutral unverändert, Armschwung je Seite, Mitte des Schwungs
  bleibt, Schrittlänge, Rumpf vor mit aufgerichtetem Kopf, Spur und Füße flach, Füße auswärts, Schultern, Arme,
  Ellbogen, Spiegelbild, Stärke); `test_bewegungen` prüft die neuen Gänge (Schleife, Füße, Becken, Aufsetzer, Tempo),
  das Gangbild im Spiel (Stärke, Abspieltempo mit Schrittlänge, Armschwung zweier Profile) und die Unterschiede
  über 60 Leute (Gangarten, Tempo, ungleiche Arme, Alte vorgeneigt, kürzer, langsamer).

## PERSONA Stufe 4: Zustände aus ANIMA (12.12.2026)

- ANIMA führt je Person den Leib (Engine, `geist.h`): Erschöpfung aus Gehen, Last und Arbeit; Müdigkeit aus
  Tageszeit (ab etwa 20 Uhr steigend, nachts hoch, nach dem Aufstehen abklingend) und Erschöpfung; Kälte aus der
  gefühlten Temperatur (EDEN-Temperatur und Wind, Regen, drinnen oder draußen, Wärme der Kleidung: Kittel und
  Kleid wenig, Wache und Mönch mehr, Gugel dazu); Eile aus der Handlung; Gegenüber, wenn der Spieler nah davor steht.
  `autoload/anima.gd` meldet alle 2 s, `figur.gd` (`leib()`) gibt Kleidung, Last (was sie trägt) und Tempo.
- Die Figur liest die Zustände alle 0,25 s und glättet sie (Eile und Angst in einer halben Sekunde, die übrigen in
  anderthalb). `Bewegungsprofil` setzt sie um:
  - müde: Kopf und Schultern sinken, Rumpf vor, kürzere Schritte, wenig Armschwung, langsamer; im Stehen mehr in
    der Hüfte, weichere Knie, öfter umgetreten;
  - kalt: Schultern hoch, Arme an den Leib, Ellbogen gebeugt, kleine Schritte, steifer Rumpf, etwas schneller; im
    Stehen straffer und unruhig;
  - Last: vorgeneigt, breitere Spur, kürzer, langsamer; Eile: vorgeneigt, lange Schritte, mehr Armschwung;
  - Angst: Schultern hoch, öfter auf beiden Beinen; Gegenüber: aufrecht, Kopf hoch, kaum Hüfte, auf beiden Beinen.
- Das Gangbild wirkt jetzt auch im Stehen, dort nur mit der Haltung aus den Zuständen (die Bewegung bleibt, wie sie
  ist). Alle Werte gleiten, damit Anhalten, Losgehen und Zustandswechsel nicht springen; das Gehtempo der Person
  wird jede Sekunde neu bestimmt.
- Tests: `geist_test.cpp` (Engine, 31 Prüfungen, davon 10 neu: Kälte mit Wind, Mantel, Sommer, langsames Auskühlen,
  drinnen warm, Erschöpfung durch Tragen, Erholung, Abendmüdigkeit, Eile beim Fliehen, Gegenüber);
  `test_anima` (Leib im Spiel, Frost, Tageszeit, Eile auf der Flucht); `test_bewegungen` (Abbildung der Zustände,
  Gangbild im Stehen, frierend Schultern hoch, müde Kopf gesenkt).
- Offen: Im Stehen sind die Unterschiede bewusst fein; ob sie im Spiel zu schwach wirken, zeigt die Sichtprüfung.
  Hitze (Schwitzen, langsamer) und Hunger fehlen noch, Rang des Gegenübers kennt ANIMA noch nicht (gilt für alle
  als Herr).

## Rückmeldung 13.12.2026: Oberkörper vorgelehnt, Arme angepresst, starres Stehen

- Ursache Oberkörper: Die Aufnahmen sind auf das Quaternius-Skelett übertragen, die Leute haben MakeHuman-Skelette
  mit anderen Ruhelagen (Brustkorb 14°, Hals 17° anders). Gleiche lokale Drehungen beugten den Brustkorb rund 10°
  vor. Neu: `PulseUebertragung` (Engine) gleicht das je Knochen aus (Rumpf gegen die eigene Ruhelage, Beine,
  Schlüsselbeine in Weltlage).
- Der erste Versuch stellte den Rumpf in die MakeHuman-Ruhelage; die hat aber selbst ein Hohlkreuz (Lende 18° vor,
  Brustkorb 14° zurück, Hals 18° vor): Brust vorgestreckt, Hals vorgereckt (Rückmeldung „kein gerader Oberkörper,
  was ist mit dem Hals“, Vorlagen: Menschen von der Seite). Darum zusätzlich eine Aufrichtung je Knochen
  (`Figur.UEBERTRAGUNG_AUFRICHTEN`): jetzt Lende +6…9°, Brustkorb −1…−5° gegen das Lot; Ohr, Schulter, Hüfte und
  Knöchel übereinander. Gilt auch im Gehen. Den Hals zuerst senkrecht gestellt (+6°): Kopf saß hinter den
  Schultern, Nacken eingeknickt („der Hals passt noch nicht“); jetzt steigt er rund 20° vor aus den Schultern wie in
  den Vorlagen, der Kopf bleibt waagerecht.
- Arme: `haltung.gd` zog die Oberarme bis auf 1° an den Leib; jetzt wird nur zurückgenommen, was über ein freies
  Abspreizen (10°) hinausgeht. Arme hängen 6–8° ab, Ellbogen leicht gebeugt.
- Starr: neue Schicht `PulseRegung` (Engine) mit Atmen, Blickwechseln, Lot und Schwanken, wandernden Armen; Werte je
  Person aus `Bewegungsprofil` (`regung`), verändert durch Müdigkeit, Kälte, Eile, Angst, Gegenüber.
- Tests: `test_bewegungen` prüft Reihenfolge der Schichten, geraden Rücken (Lende, Brustkorb, Hals gegen das Lot),
  Abstand der Arme, Kopf im Lot und Bewegung im Stehen; Engine `uebertragung_test` (11), `regung_test` (13).
- Offen: Gesäß und Brust der Körperform selbst wirken im Profil noch kräftig (Form, nicht Haltung).

## Rückmeldung 13.12.2026 (2): Hals weiter verbuggt, Rücken mit Beule nach innen — Menschenmodell M1

- Ursache gefunden: nicht die Haltung und nicht das Netz. Das rohe MakeHuman-Netz steht im Profil gerade. Das
  Skelett von PERSONA legte die Rumpfknochen in der Ruhelage aber auf die Richtungen der Quaternius-Figur, während
  sie an die MakeHuman-Lage gebunden sind. Das Skinning verschob damit ganze Körperteile gegeneinander (Hals rund
  11 cm gegen die Brust, Schlüsselbeine 4 cm): Kerbe im Nacken, eingedellter Rücken, vorgereckter Hals. Die
  Aufrichtwinkel aus der ersten Rückmeldung hatten das nur verdeckt.
- Behoben in PERSONA (Engine, `koerper.cpp`) und gleich im Bauskript (`mensch_bauen.py`, `persona_daten.py`): Jeder
  Knochen sitzt in der Ruhelage gegenüber seinem Elternknochen wie in der Bindung. `Figur.UEBERTRAGUNG_AUFRICHTEN`
  ist jetzt leer; die Wirbelsäule hat ihre natürliche Form (Lende −13°, Brustkorb +7°, Hals +18° gegen das Lot, die
  Gelenke der Wirbelkörper), `test_bewegungen` prüft diese Bereiche.
- Körperdaten: Maßziele (Hals-, Oberarm-, Wadenumfang, Schulterabstand …) und Genitalien von MakeHuman (CC0) sind
  jetzt im Datenpaket (1108 Ziele, 258 Regler); Grundlage für M2–M4.
- Neues Werkzeug `werkzeuge/messen/umriss_vergleich.py`: misst Umrisse (vorn, seitlich) einer Probe gegen die
  Vorlagen des Entwicklers (Breiten und Tiefen je Höhe, Überlagerung).
- Offen (M5): Ärmel stoßen an den Schultern durch die Weste; die Kleidungsproben im Engine-Test (`persona`,
  2 Fehler: neutraler Körper 0,29 mm, Kittel des dicken Mannes) schlagen schon im vorigen Stand fehl.
- Nächste Schritte M2–M6: Muskeln (Form und Normalenkarte), Körperbehaarung, Genitalien, Kleidung anpassen, Abschluss
  mit Vergleichsbildern.

### M2 Muskeln (13.12.2026)

- Der Grundkörper (rund 13 000 Ecken) trägt die großen Formen; Furchen zwischen den Muskeln sind dafür zu fein. Neu:
  Muskelrelief `haut_muskeln.png` aus `werkzeuge/persona_muskeln.py`: Brustmuskel mit unterem Rand, Brustbein,
  gerader Bauchmuskel mit Linea alba, seitlicher Rinne und drei Zwischensehnen, Leistenband („V“), schräge
  Bauchmuskeln, Sägemuskel, Schlüsselbein, Kopfwender; hinten Wirbelrinne mit Rückenstreckern, Schulterblatt, großer
  Rückenmuskel, Grübchen am Kreuz; Deltamuskel, Bizeps, Trizeps, Unterarm; Oberschenkel (Träne über dem Knie,
  Iliotibialband, Schneidermuskel), Kniescheibe, Wade, Schienbein, Achillessehne. Frau eigener Kanal, weicher, ohne
  Brust- und Bauchfelder.
- Hautshader legt es als Höhe auf die Normale (wie die Falten, ohne Tangenten), bis 25 m sichtbar. Stärke je Figur
  `PersonaBau.muskelrelief`: mit Muskeln mehr, unter Fett weniger, Kinder keins, Alte weniger. Test in `test_persona`.
- Achselhöhle bleibt frei (harte Kanten zwischen Rumpf und Arm).

### M3 Körperbehaarung (15.12.2026)

- Wie Stoppeln und Kurzbart (B2) als Maske im Hautmaterial, jedes Haar einzeln gezeichnet, keine Zusatzgeometrie:
  `haut_koerperhaar.png` aus `werkzeuge/persona_koerperhaar.py` (Mann rund 130 000, Frau rund 45 000 Haare). Je
  Gegend Dichte, Länge, Wuchsrichtung und Krause: Unterschenkel (zum Fuß, am Knöchel auslaufend), Oberschenkel vorn
  und außen, Unterarm Streckseite (zur Hand), Oberarm wenig, Handrücken und Zehen kurz, Brust um Brustbein und
  Warzen, Bauchstreifen Nabel–Scham, Scham (Dreieck, beim Mann breiter) und Achseln dicht und gekräuselt, Rücken,
  Schultern und Gesäß spät. Frau: Flaum an Armen und Beinen, Achseln, Scham (im 17. Jahrhundert unrasiert).
- Jedes Haar hat einen Rang; der Hautshader zeigt nur Haare mit Rang unter der Behaarung der Figur. Ränge je Gegend
  verschoben: Scham, Achseln, Unterschenkel und Unterarme früh, Brust und Bauch mittel, Rücken zuletzt.
  Deckungen überlappender Haare addieren sich (dichte Gegenden decken die Haut ganz). Der Rang ist zwischen den Haaren
  aufgefüllt, damit die Mipmaps die Haare in der Ferne nicht verlieren.
- Behaarung je Figur `PersonaBau.koerperhaar`: Anlage `behaarung` in den Makro-Werten (je Name fest, eigener Zufall
  in `figur.gd`, das Aussehen der Leute bleibt sonst gleich), Kinder keine, in der Pubertät wachsend, Frauen höchstens
  0,6. Farbe Haarfarbe × 0,85. Test in `test_persona`.
- Offen: am Rücken eine waagrechte Naht des UV, an der Haare enden (nur bei sehr behaarten Männern sichtbar).

### M4 Genitalien (15.12.2026)

- Mann: eigenes Netz `genital/mann` (eigene Arbeit, `werkzeuge/persona_genitalien.py`), Detailtextur im Hautshader,
  Schamhaar läuft auf Wurzel und Sack weiter; nur bei unbekleideten Figuren (`PersonaBau.genitalien`), nie bei
  Frauen oder Kindern. Frau: Vulva als Textur in der Haut ab 12 Jahren. Einzelheiten in `docs/persona-groom.md`.
- Behoben auf dem Weg: verkehrter Drehsinn der Dreiecke (Inneres sichtbar), Aufreißen an der Mittellinie durch die
  Bindung an den nächsten Hautpunkt, Sprünge im UV des Penis.
- Offen: Oberkante der Penis-Wurzel noch leicht als Kante zu sehen; Sack etwas zu glatt und rund; Schamhaar aus
  großer Nähe (unter 30 cm) blockig, weil die Maske dort nur rund 2 mm je Bildpunkt auflöst (schon seit M3).

### M5 Kleidung an den neuen Körper (15.12.2026)

- Alle Kleidungssätze (`werkzeuge/persona_kleidung.py`) neu auf dem Körper aus M1–M4 gebunden; Bindungen und
  `kleidung_probe.txt` neu gebaut, Engine-Test PERSONA 20 OK.
- Hemdkragen: der Stehkragen des MakeHuman-Hemds ragte bei Frauen als Spitzen über den Hals. Kragenschnitt am Hals
  (`mensch_bauen.py`, Rolle Hemd) samt Nachbarring, danach kleine Reste entfernt (`inseln_weg`).
- Schnittkanten: unter anderen Lagen weggeschnittene Flächen ließen Treppenkanten stehen (Ausschnitt Schmied, Saum
  Weste). Neu `glatte_schnittkante` (Taubin-Glättung nur entlang der Schnittkante, höchstens 1,5 cm Verschiebung).
- Rock unter geschlossenem Mieder: Bund stach durch das Mieder (Satz Kleid, schon in den alten Daten). Rockteile
  zwischen Miedersaum und Miederoberkante gelten jetzt als bedeckt; offene Westen sind ausgenommen.
- Hautbindung bevorzugt: die Weste hing an Hilfsnetzen (Rock, Strumpfhose) und blieb beim dicken Mann zurück. Ein
  Hautdreieck gewinnt, solange es höchstens 3 cm weiter weg liegt (`Flaeche` in `persona_kleidung.py`).
- Verdeckte Haut: die geometrische Regel zählt nur noch Flächen, die nach dem Schnitt stehen bleiben (vorher Löcher
  neben dem Hals der Magd).
- Maßstab mit voller Genauigkeit in `mensch.json` (vorher 4 Stellen; Fehler wuchs mit der Körperhöhe, Probe jetzt
  0,007 mm statt 0,33 mm).
- Mönchskutte: Spitzen an den Schultern, weil das Anheben großer Dreiecke über die Achselnormalen Ecken bis 18 cm
  verschob. Anheben je Ecke jetzt höchstens 3 cm.
- Offen: Ausschnitt der Kutte unter der Gugel unruhig, dunkle Flecken durch die doppelte Hülle der Kutte, einzelne
  Splitterkanten an den Schultern; Halsband der Schürze steht vom Hals ab; kleine weiße Hemdreste an der oberen
  Hinterkante des Mieders; Frauenärmel etwas weit; Umhang der Wache (X2) und flacher Wappenrock.

### M6 Abschluss: Tests und Vergleichsbilder (16.12.2026)

- Bilder in `docs/bilder/menschenmodell-2026-12-16/`: Mann und Frau vorher (13.12.) und nachher, je vorn, rechts,
  hinten, links (`*_vorher_nachher.jpg`); Oberkörper mit Seitenlicht, damit Muskelrelief und Behaarung zu sehen
  sind (`*_nah_seitenlicht.jpg`); alle Kleidungssätze vorn und hinten (`kleidungssaetze.jpg`). Die Vorlagen des
  Entwicklers liegen nicht im Repository (Lizenz unbekannt).
- Umrissvergleich gegen die Vorlagen (`werkzeuge/messen/umriss_vergleich.py`, Mann): Halstiefe seitlich vorher
  −32 %, jetzt −2 %; Hals vorn, Schultern und Brust innerhalb von 8 %. Die Zeilen „Taille“ und „Hüfte“ vorn
  messen in den Vorlagen die Unterhose bzw. die Lücke zwischen Arm und Rumpf und taugen nicht zum Vergleich.
- Neuer Test in `test_persona` (`_pruefe_kleidung_passung`): jeder Kleidungssatz auf einer schlanken und einer
  dicken Figur seines Geschlechts, alle Stücke gebaut, keines reicht über 45 cm über den Körper hinaus, längste
  Dreieckskante unter 16 cm (Kutte 22 cm). Er schlägt auf den alten Spitzen der Kutte (69 cm) an und hat beim
  ersten Lauf einen Fehler aus M5 gefunden:
- Behoben: Der Rocksaum (Kleid, Magd) lief in Zacken zu den Füßen (Kanten bis 20 cm). Ursache war die neue
  Aufliegeregel aus M5: auch die Haut der Fußrücken zeigt nach oben, der Saum darüber wurde auf sie gezogen. Die
  Regel gilt jetzt nur am Oberkörper (ab 60–70 % der Körperhöhe); Saum wieder 9 cm wie vor M5.
- Engine-Test PERSONA 20 OK; `test_persona` 96 OK.
- Abstand zu den Vorlagen, offen: Die Vorlagen zeigen trainierte, gebräunte Körper; die Probefigur hat mittlere
  Werte (Muskeln 0,7) und helle Haut, das Muskelrelief ist im flachen Licht kaum, im Seitenlicht deutlich zu sehen.
  Gesäß seitlich rund 12 % flacher, Knöchel seitlich deutlich dicker als in den Vorlagen; die Frau hat eine
  kleinere Brust. Kopfhaar fehlt in den Proben absichtlich (Haar kommt aus dem eigenen Strähnenbau).

### Rückmeldung 16.12.2026: Mönchshals, Umhang, Genitalien

- Mönch, Haut am Hals: Die Kapuze reicht mit ihrem Halsteil nur knapp unter das Kinn, die Lagenregel schnitt den
  Stehkragen der Kutte darunter als „verdeckt“ weg. Die Kapuze zählt jetzt wie die Schürzen als lose Lage
  (`mensch_bauen.py`, `lege_lagen`); zusätzlich deckt ein äußeres Stück an seinem Rand (zwei Ringe) nichts mehr ab.
  Hals geschlossen.
- Umhang der Wache (stand hinten wie ein Brett ab, unten schräg vom Körper weg):
  - Der hängende Teil fällt wie ein Vorhang: jede Spalte in festem Winkel um die Körperachse, unten bis 75° um die
    Mitte; er legt sich über Gesäß, Kettenhemd und Waffenrock, weiter als Rumpf plus 5 cm wird er nicht. Weiche,
    nach unten tiefere Falten nur nach außen.
  - Die Arme (A-Haltung der Bindung) und der in der Bindung abstehende Kettenhemdsaum drückten die Seiten auf über
    60 cm Breite; beide zählen für die Form nicht mehr.
  - Oben nur bis zur Schulterecke und 4 cm statt 5 cm über dem Körper; gebunden an Rumpf und Schlüsselbein, nicht an
    die Oberarme (die Bahn knitterte beim Senken der Arme und stand als Zipfel ab). Unter dem haftenden Teil gibt der
    Körper über fünf Reihen an die Ketten ab (vorher eine Kante in Ellbogenhöhe).
  - `PersonaBau.umhang_lotrecht`: In der Präsentationshaltung drehten die Ketten jede Rumpfneigung mit, bei der Frau
    stand der Umhang unten 20–30 cm nach hinten ab. Die Kettenwurzeln hängen jetzt lotrecht wie in der Bindung; im
    Spiel übernimmt das die Stoffrechnung.
- Zweite Rückmeldung „Wache sieht schrecklich aus“: Waffenrock und Umhang waren geometrisch gesetzte Bahnen
  (Platte bzw. Kasten). Neu: `drapiere()` in `mensch_bauen.py`, eine kleine Stoffrechnung (Position Based Dynamics)
  beim Bau: Schnittmuster, Schwerkraft, Kollision je Schicht von innen nach außen (Körper ohne Arme, Waffenrock,
  Säulen für die im Stand hängenden Arme), Dehnungsgrenze, zum Schluss jede Spalte genau auf ihre Länge.
  - Waffenrock: feineres Gitter (15 × 26), unten 40 % weiter als der Körper, am Gürtel auf seiner Höhe gerafft;
    der Gürtel liegt jetzt darüber (6,2 cm statt 3 cm über dem Körper).
  - Umhang: 29 × 28, oben an den Schultern angeheftet, nach unten 40 % weiter geschnitten, fällt über Rücken und
    Waffenrock; der in der Bindung abstehende Kettenhemdschoß zählt für ihn nicht.
- Genitalien (`persona_genitalien.py`): Hodensack als ein Beutel (Hals am Damm, zwei Hoden darin, links tiefer),
  Penis davor mit Kranzfurche, Eichel und Vorhaut, Falte zwischen Penis und Sack; Färbung bräunlich-dunkler mit
  weichem Übergang (1 cm) zur Haut. Danach Körperhaar neu gebacken.
- Gefunden: Nach geänderten PNG-Texturen muss Godot neu importieren (`--headless --import`), sonst zeigen
  Probebilder ohne Editor die alte `.ctex` aus `.godot/imported`. Frühere Genital-Proben waren dadurch irreführend.
- Prüfung: `test_persona` 96 OK, Engine-Test PERSONA 20 OK.
- Offen: Unter dem Gürtel fallen beim Waffenrock nur flache Falten; der Umhang der Frau steht seitlich gesehen
  unten noch etwas nach hinten ab; die Genitalform ist ohne
  Fotovorlage nach anatomischem Wissen gebaut (Wikimedia war von hier aus gesperrt).

### Dritte Rückmeldung 16.12.2026: Kleidung der Wache seitlich „schlecht und verbuggt“

Die beiden Durchgänge oben waren nach kleinen Bildern beurteilt und nicht gut: Der Umhang stand hinten ab, Kittel und
Kettenhemd stachen am Trapezmuskel durch den Umhang, an Hals und Nacken standen Zacken, an den Armen kantige Stufen
und Lappen. Jetzt wird gemessen, nicht nur angesehen.

- Messung im Stand: `werkzeuge/stand_ausgabe.gd` schreibt Knochen und geskinnte Flächen der Präsentationshaltung aus
  Godot (jede Fläche mit ihrer eigenen Haut), dazu den nackten Körper; `werkzeuge/stand_messen.py` misst je Stück den
  Abstand zur Lage darunter (nach Höhenband) und Durchstiche zwischen den Lagen. Die Standhaltungen für den Bau liegen
  in `werkzeuge/persona_stand/stand_m.json` und `stand_w.json` (Satz „-“: nur Knochen).
- Waffenrock und Umhang fallen im Stand (`mensch_bauen.py`, Option `stand=`): Körper und Lagen werden in die
  Standhaltung gebracht, dort wird drapiert und das Ergebnis über die Gewichte in die Bindung zurückgerechnet
  (`posieren`/`entposieren`). Godot gibt den Bau auf 4 mm genau wieder.
- Umhang (`umhang_im_stand`): Kragen um den Hals, über Schultern und Arme auf der Kugelhülle mit Abstand je Punkt
  (4,5 cm am Oberkörper), ab der Schulterkante wie eine Schnur von Anlage zu Anlage. Die Außenhülle
  (`huelle_radial`) ist je Spalte hängend und je Höhe quer gespannt (konvexe Hülle über der Mulde zwischen Arm und
  Rücken). Steht dort etwas höher, rückt der Kragen nach außen statt nach oben (vorher Zacken an Hals und Nacken).
  49 Spalten, Falten von gut 15 cm Breite; die kürzere Faltenwelle lag am Spaltenabstand und gab Zickzack.
- Die Stufen und Lappen an den Armen waren Lichtkanten: Umhang-Ecken trugen Oberarm- und Teilknochengewichte von
  Rumpfecken neben der Achsel. Mit dem im Stand gesenkten Arm zurückgerechnet knitterte der Umhang in der Bindung,
  und die Normalen, die der Kern dort berechnet, waren nach dem Skinnen falsch. Der Umhang hängt jetzt nur an
  Schultern, Rücken, Becken, Beinen und den Ketten. In `persona_kleidung.py` wird er auch nur an Rumpf und Beine
  gebunden, nicht an die Arme. Dasselbe beim Waffenrock (`ohne_armknochen`): Der hintere war in der Bindung bis auf
  40 cm lange Kanten zerrissen (`test_persona`, Prüfung der längsten Kante).
- Vorderkante des Umhangs: Die vorderste Spalte endete schon am Schlüsselbein, die Reihe darunter sprang 11 cm hinaus
  vor den Oberarm (Kanten bis 16 cm, ein Zipfel vorn an der Schulter). Die Schulterauflage reicht jetzt mindestens bis
  an die Hülle und bis zur Kante der Nachbarspalten (weniger 3 cm je Spalte); über die steil abfallende Brust wird
  gespannt. Längste Kante im Stand jetzt 12 cm.
- Kettenhemd: liegt 7 mm über dem Kittel, der nicht mehr durchscheint (Kittel durch Kettenhemd 10 % → unter 1 %);
  der Schoß ist geschlossen (kein Ausschnitt hinten), mit mehr Abstand oben.
- Fallstrick beim Untersuchen: `persona_kleidung.py` baut mit `PERSONA_TEILKNOCHEN=1`; ein Bau ohne diese Umgebung
  liegt im Stand bis 9 cm anders und taugt nicht zum Vergleich.
- Gemessen (neutraler Körper, Mann/Frau): Durchstiche durch den Umhang unter 0,5 %; Luft unter dem Umhang am Rücken
  im Mittel 5,6/6,0 cm. Bilder vorn, seitlich, hinten für den Bildkörper, den neutralen und einen schweren Körper
  (Gewicht 0,95): keine Stufen, Zacken oder Durchstiche am Umhang.
- Nachtrag (Mängelliste abgearbeitet, 16.12.2026):
  - Standhaltung falsch ausgelesen: `stand_ausgabe.gd` las die Knochen in `_process`, also ohne die Modifikatoren.
    Die Teilknochen an Schulter und Oberarm (`clavicle_schulter_*`, `upperarm_oben_*`) standen in den Daten noch in
    der Bindung, mit Abweichungen bis 1,9 in den Matrixeinträgen. Körper, Kittel und Kettenhemd lagen an den Schultern
    bis 8,6 cm anders als im Bild, und Waffenrock und Umhang wurden gegen diese falsche Lage gefallen. Daher stach das
    Kettenhemd im Nahbild an der Brust durch den Waffenrock, während die Messung nichts fand. Gelesen wird jetzt im
    Signal `skeleton_updated` beider Skelette (mit und ohne Kleidung); `persona_stand/stand_m.json` und `stand_w.json`
    sind neu geschrieben.
  - Waffenrock mit Schnitt: Halsloch (Ellipse 10 × 9 cm um den Hals) und daneben die Schulternaht auf dem First der
    Schulter, wo vorderes und hinteres Teil gleich liegen (`waffenrock_schnitt`). Vorher lag die Oberkante waagrecht
    auf der Brust, sackte mit den Schultern an den Ecken ab, und in den Kerben sah das Kettenhemd hervor. Die Zeilen
    bis zum Gürtel werden je Spalte zwischen Naht und Gürtel neu verteilt und gefallen (Längen je Spalte, bis zum
    Gürtel um 4 % gespannt, sonst sammelte sich der Überschuss über dem Gürtel).
  - Nach dem Bau des Kettenhemds wird der Waffenrock im Stand mindestens 1,2 cm über dessen wirkliche Fläche gehoben
    (`ueber_kettenhemd`); gefallen wird er nur gegen die Haut mit 4 cm Abstand.
  - Gemessen (neutraler Körper, Mann/Frau): Kettenhemd durch Waffenrock 0,27/0,00 % → 0,02/0,10 %; Luft unter dem
    Waffenrock an der Brust beim Mann 2,5 → 2,9 cm im Mittel (jetzt über den Schultern liegend, 90 %: 5,0 → 5,4).
- Zweiter Nachtrag (16.12.2026, weiter abgearbeitet):
  - Waffenrock der Frau ohne Ballon: Er stand über dem Gürtel bis 10 cm neben der Taille (x ±0,25 m bei einer Taille
    von ±0,16 m), breiter als die Schultern. Ursachen: (1) Die Gürtelreihe wurde erst beim Fallen auf die nächsten
    Hautpunkte gezogen und staute sich seitlich ungleich; jetzt liegt sie vorher mit ihrer Stoffbreite auf der
    geglätteten Taillenkontur 4,5 cm über der Haut (`guertel_reihe`). (2) Der Schnitt legte die Reihen zwischen Brust
    und Gürtel tief um die Seiten der Taille; jetzt überbrücken sie die Taille wie ein Zelt (Überblendung der Brust-
    bzw. Schulterblattreihe mit der Gürtelreihe, außen um die Haut), und was die gerade geschnittene Bahn weiter ist,
    geht in senkrechte Falten zum Gürtel (`waffenrock_raffen`). (3) Mit 10 Federiterationen dehnte sich die Bahn unter
    der harten Kollision um 12 % und stand seitlich ab; der Waffenrock fällt jetzt mit 30. Dazu 29 statt 15 Spalten
    (1,5 cm), fein genug für die Falten (auch unter dem Gürtel sichtbar feiner). Frau: Luft über Brust und Bauch im
    Mittel 5,5 → 3,6 cm.
  - Umhang über dem Waffenrock: Der Kragen rückte nach außen, wo darunter etwas höher stand (gegen Zacken); seit der
    Schulternaht am Hals lag er so 5 cm darunter, und die Schulterteile standen über dem Umhang. Jetzt bleibt er dicht
    am Hals, wird über das Darunterliegende gehoben und die Kragenhöhe über die Spalten geglättet. Nach dem Anheben
    des Waffenrocks über das Kettenhemd wird auch der Umhang über den gehobenen Waffenrock gehoben (`heben_ueber`,
    gemeinsam mit dem Anheben über das Kettenhemd). Waffenrock durch Umhang: Mann 1,7 → 0,8 %, Frau 27 → 0,5 %.
  - Messung berichtigt (`stand_messen.py`): Ärmel und Hände, die außen an Gürtel, Waffenrock und Kettenhemdschoß
    hängen, zählen dort nicht mehr als Durchstich („Kittel und Kettenhemd über dem Gürtel“ bei der Frau, 83–90 %, waren
    die Ärmel der hängenden Arme). Einlagige Bahnen (Waffenrock, Umhang) werden nach der Hautnormale ausgerichtet; die
    hintere Bahn ist umgekehrt gewickelt und zählte innen am Gürtel als Durchstich.
  - Prüfung: `test_persona.gd` schreibt die Wache (Mann und Frau) im Stand heraus und misst mit
    `stand_messen.py --grenzen` (Durchstiche zwischen Kleidungsstücken höchstens 5 %, Waffenrock über Brust und Bauch
    im Mittel höchstens 5 cm Luft). Jetzt höchstens 3 %.
- Dritter Nachtrag (16.12.2026, Hände, Stand, Gürtel):
  - Standhaltung in Bildern und Standdaten berichtigt: `PersonaBau.praesentieren` stellt die Figur mit PulseStand auf
    das Standbein, doch außerhalb des Szenenbaums (Bilder und `stand_ausgabe.gd` aus `_initialize`) rechnete Godot die
    globalen Posen nicht neu, sobald das Skelett sie einmal gerechnet hatte (PulseStand liest die globale Ruhe). Bilder
    und `persona_stand/stand_m.json`, `stand_w.json` zeigten so die Aufnahme ohne Standbein, ohne gekipptes Becken und
    ohne die Arme aus PULSE; im Spiel (PulseStand als Modifikator) stand die Figur anders. Jetzt markiert
    `praesentieren` am Ende die Wurzelknochen als geändert (`set_bone_rest`, wirkt auch außerhalb des Baums); die
    Standdaten sind neu geschrieben, Waffenrock und Umhang fallen in der Haltung, die das Spiel zeigt.
  - Hände nicht mehr im Kettenhemdschoß: Mit dickem Rock hängen die Arme leicht abgespreizt. `mensch_bauen.py`
    (`arme_abspreizen`) sucht den kleinsten Winkel, bei dem Unterarme und Hände außen um den Schoß samt Stoffdicke
    liegen, dreht damit im Stand den ganzen Arm um die Schulter und schreibt ihn nach `mensch.json`; er reist über
    `kleidung.json` (`arm_ab`, Zusatzstücke wie die Gugel ohne) an `PersonaBau.baue` (Meta `arm_ab`) und als Profilwert
    an PulseStand (`praesentieren`, `figur.gd` bei freien Armen). PULSE (Engine): neues Profilfeld `arm_ab`, der ganze
    Arm starr um die Schulter (Test in `tests/pulse/stand_test.cpp`). Wache 3,4°, Wache Frau 7,7°; die Hand liegt
    4–6 cm außerhalb des Schoßes.
  - Gürtel: Der Waffenrock wird unter den Gürtel gezogen (`unter_guertel`; mit gekippter Hüfte stand er bei der Frau
    an Seite und Rücken über den Gürtel, 7,6 und 9,3 %), der Umhang über Gürtel und Kettenhemd gehoben (am Rücken
    schimmerte der Gürtel durch, seitlich drückte der Ellbogen im Ärmel durch). Jetzt höchstens 2,7 %.
  - Schulterecken des Umhangs: In der Anfangslage spannte sich vorn eine Spalte waagrecht über den Arm, die nächste
    folgte ihm hinab (Vierecke bis 12 cm, bei der dicken Frau Kanten über 16 cm). Überlange Kanten werden vor dem
    Fallen zum Mittel der Nachbarn gezogen (`umhang_im_stand`); längste Kante jetzt 7,7 cm.
- Offen:
  - Unten steht der Waffenrock 12–13 cm ab (zwischen den Beinen gemessen); die Falten über dem Gürtel sind flach.
  - Am Hals sind neben dem Kragen des Umhangs noch schmale Ränder des Waffenrocks zu sehen; vorn an der Schulter
    läuft der Umhang noch in einen Zipfel aus.
  - Der Umhang ist recht glatt, die Falten sind schwach.
  - Probebilder und Messung nutzen verschiedene Körpermaße (Bild: kräftiger); auf kräftigen Armen hält der Umhang
    über dem Kettenhemd erst mit 2,5 cm Abstand. Alle Regler sollten im Stand mitgeprüft werden.
  - Messung: Haut durch Beinlinge (43–83 %) ist noch unerklärt (in den Bildern nicht zu sehen); ausgenommen.

### Rückmeldung 16.12.2026 (4): Umhang und Wappenrock „wie Abdeckplanen“, Schuhe „braun glänzende Masse“

Umhang und Wappenrock waren gerechnete und geglättete Bahnen; sie hingen steif wie Planen. Die Schuhe waren die
konvexe Hülle des Fußes, gerundet und glänzend, ohne Sohle und Spitze.

- Stoff fällt jetzt in Blender (frei, GPL; nur Werkzeug: `apt install blender python3-numpy`, für Prüfbilder auch
  `libegl1 libegl-mesa0 libgl1-mesa-dri`). `werkzeuge/stoff_schnitt.py` legt Schnittmuster an (Wappenrock: Vorder-
  und Rückbahn mit Schulternaht und Halsausschnitt, Gürtelreihe gerafft festgehalten; Umhang: Halbkreis, Kragen
  um den Hals gerafft, 2 × 140°, bis unter das Knie), `werkzeuge/stoff_blender.py` lässt sie fallen (Ruheform =
  flaches Muster, Anfangslage um den Körper; Wappenrock zuerst, danach ist er Kollider für den Umhang). Der Umhang
  ist ein Kreissegment mit 120° Öffnung (Kragen gleich lang wie beim Halbkreis, Saum nicht sechsfach so weit),
  am Hals über 2 × 120° gerafft und an beiden Schultern mit Fibeln festgehalten.
  `mensch_bauen.py` (`blender_wache`) nutzt das für die Wache im Stand; `PERSONA_BLENDER=0` nimmt den alten Weg.
- Gelernt beim Einbau:
  - Kollider als versetzte Flächen mit dünner Haut (5 mm), nicht der Körper mit dicker Haut (4 cm): An Hals und
    Achsel überlagerten sich die dicken Häute und schoben den Wappenrock vorn über das Kinn.
  - Blender 4.0 hat keine Geschwindigkeitsdämpfung, die Luftdämpfung ist gedeckelt: Der Umhang pendelte zur
    Seite und wickelte sich auf. Jetzt in Etappen zu 12 Bildern, nach jeder Etappe Geschwindigkeit null.
  - Biegung (Blender-Maß) Wappenrock 1, Umhang 6: mit 0,1/0,3 warf der Umhang viele dünne Grate wie Folie.
  - Anfangslage entspannen (`entspannen`): Wo der Umhang vorn an der Schulter hinter die Arme sprang, war das Gitter
    bis 8-fach gedehnt; Blender holte das nicht zurück, Kanten bis 17 cm (Test: längste Kante < 16 cm). Jetzt höchstens
    1,4-fach, Kanten nach dem Fall unter 8 cm.
  - Fertig gefallener Stoff als Kollider muss zweiseitig und ohne Innenhaut sein (`duenn`): Mit Blenders Vorgabe
    (einseitig, Innenhaut 0,2 m) drückte die offene Seitenkante des Wappenrocks den Umhang nach vorn über einen
    Arm – immer zur selben Seite, im gespiegelten Auftrag zur anderen.
  - Im Spiel hängen die Ketten des Umhangs lotrecht (`PersonaBau.umhang_lotrecht`), das Bauskript rechnete sie starr
    mit dem Rücken: Unten stand der Umhang im Spiel bis 4 cm anders, als er gegen den Wappenrock gefallen war
    (Durchstiche 7,6 %). `stand_matrizen` bildet das jetzt nach (nur verschoben, nicht gedreht): 0,4 %.
  - Gürtel: Oberhalb darf der geraffte Rock je cm Abstand 1 cm weiter hinaus (Kegel), sonst bauschte er über die
    Oberkante. `stand_messen.py` zählt beim Gürtel nur die Seitenflächen; Falten, die auf seiner 4 mm schmalen
    Oberkante liegen, galten als Durchstich.
  - `STOFF_CACHE=<Ordner>` hebt Blender-Ergebnisse nach Inhalt auf (Fehlersuche: Wache in 30 s statt 15 min).
- Schuhe (`wendeschuhe`): Wendeschuh über einem Leisten aus den Fußmaßen – Sohle 5 mm mit scharfer Kante und
  dunkler, Oberleder mit halbrunder Ferse, Spitze 1,5 cm über die Zehen leicht spitz, Einschlupf bis zum Rist
  (Kante dunkel eingefasst), Riemen über den Rist. Mattes Leder (Rauheit 1,0 × Rauheitsbild statt 0,62).
- Nachtrag 17.12.2026, Wulst unter dem Gürtel (`ss.wappenrock`):
  - Die Raffung war ein fester Winkel um die Taille (0,8 rad je Seite). Bei der schmaleren Taille der Frau schob das
    die 36 cm breite Bahn auf rund 25 cm zusammen; der Stoff knüllte zwischen den Brüsten, wurde schräg verzogen und
    stach hinten durch den Umhang. Jetzt wird die Gürtelreihe nach der Bogenlänge entlang des Gürtels verteilt
    (`raffung` = Stoffbreite je Bogenlänge, 1 = glatt); das passt für jeden Körperbau.
  - Der Gürtel klemmt ein Band, nicht eine Linie: die Reihe über und unter der Gürtelreihe liegen ebenfalls fest unter
    ihm (`band=1`, 4 cm bei 5 cm Gürtelbreite). Zuvor bauschte der Stoff von oben über die eine Reihe und hing bis
    6 cm unter den Gürtel; jetzt höchstens ein kleiner Überhang.
  - Die Anfangslage wird nur noch 10 cm über und unter dem Gürtel zum Gürtel hingezogen (zuvor 25 cm); die Reihen
    darunter starten nicht gestaucht.
  - Versucht und verworfen: Länge über dem Gürtel nach dem Weg der Anfangslage (half beim Mann kaum, bei der Frau
    zu viel Stoff an der Brust); höhere Kollisionsgüte in Blender (keine Änderung).
- Fibel-Ecken (`ss.umhang`): Die festgehaltenen Ecken lagen aus `entspannen` 2–3,5 cm über dem Körper, der Stoff
  daneben fiel auf ihn, die Ecken standen hoch. Sie werden jetzt auf 8 mm über den Körper gelegt (zum Rand hin weich
  auslaufend); nach der Simulation liegen sie beim Mann 0,8 cm statt 2–3 cm über der Schulter.
- Nachtrag 17.12.2026, Kragen des Umhangs (gezackte Kante über der Schulter):
  - Fehler in `stoff_blender.py`: Nach jeder Etappe (12 Bilder) wurde die erreichte Lage als neuer Start übernommen,
    auch für die gehaltenen Ecken. Blenders Pins sind Federn, die Kollision schob sie je Etappe ein wenig weg; über 20
    Etappen wanderte der Kragenring 3–6 cm nach oben. Gehaltene Ecken kommen jetzt nach jeder Etappe an ihren Platz
    zurück.
  - Der ganze Umhang hing senkrecht um 10–15 % gedehnt: `entspannen` ließ die Anfangslage bis 1,1-fach gestreckt,
    die Reibung an Rücken und Schultern hielt sie fest, dazu war der Zug (30) für das Gewicht zu weich. Jetzt
    Anfangslage ungestreckt (`zeilen_max=1.0`) und Zug/Druck 200, Scherung 30, Güte 12: Dehnung 0–1 %.
  - Ohne die Dehnung endete der Umhang an der Hüfte: Seine Länge war die bloße Höhe vom Ring bis zum Saum. Jetzt
    der Weg über das Rückenprofil (Schulterblätter, Gesäß, darunter lotrecht) plus 10 % für den Faltenwurf.
  - Der Kragen wurde 1,6-fach auf den rund 40 cm langen Ring gerafft; die dicht gelegten Lagen (4 mm je Spalte, so
    viel wie der Mindestabstand der Selbstkollision) drückten einander auseinander und stellten sich als Krause auf.
    Jetzt ist die Kragenkante so lang wie der Ring (`raffung=1.0`), und der Umhang hat einen eigenen Mindestabstand
    der Selbstkollision (1,5 mm, neuer Stoffwert 12 in `stoff_blender.py`).
  - Versucht und verworfen: 180° Öffnung (Umhang bauschig wie eine Glocke, Krause blieb); die obersten Reihen als
    Kragenband auf den Körper legen und halten (die Reihen rutschten an den Hals, schlechter).
- Wappenrock der Frau über der Brust: mit der Raffung nach Bogenlänge (oben) liegt er ordentlich; die freie
  Seitenkante zwischen Brust und Gürtel wellt sich (so fällt Stoff dort auch).
- Nachtrag 17.12.2026, Schulterkante des Umhangs (seitlich unruhig, zackig):
  - Der Ring unter dem Kragen kam stufig aus der Rumpfhülle (Kantenlängen 0,5–32 mm). Jetzt wird der Hüllradius
    über 21 Stützstellen geglättet (nie unter die Hülle), und die Spalten sind nach Bogenlänge gleich verteilt
    (Kanten gleichmäßig 3 mm).
  - Der Schnitt war ein Kegelausschnitt mit fester Öffnung (120°); die Reihen über der Schulterwölbung brauchen
    aber bis zu dreimal so viel Weite (Weg 28 cm am Kragen, 104 cm drei Reihen tiefer). Sie wurden auf das 1,3- bis
    2,2-fache gedehnt und warfen an der Schulter Zacken. Jetzt bekommt jede Reihe im flachen Schnitt mindestens die
    Weite ihres Wegs um Schultern und Rücken, und die Spalten folgen der Bogenlänge der Anfangslage (Maschen nicht
    unter 30 % des Mittels, damit keine Nullstücke entstehen). Der Schnitt bleibt eben, die Seitenkanten werden
    geschwungen wie bei einem Rundumhang. Unterhalb der Schultern, wo der Kegel weit genug ist, wird gleichmäßig
    geteilt (sonst erbte der Saum die Lücken der Anfangslage zwischen den Beinen: bei der Frau eine 13 cm breite
    Masche, test_persona schlug mit 16,4 cm längster Kante an). Weite und Teilung werden über die Reihen geglättet
    (von 193° auf 278° in einer Reihe liefen die Spalten bis 15 cm schräg); längste Kante jetzt 8,4 cm (Mann) und
    6,4 cm (Frau).
  - Ergebnis: Wappenrock_hinten durch Umhang 1,37 % → 0,31 % (Mann), 0,13 % (Frau); keine Grenze verletzt. Die
    Schulterkante liegt in den Seitenansichten ruhiger.
  - Rest: Die Reihen 1–4 unter dem Kragen dehnt die Simulation noch (Median 1,25–1,65), weil die weiten Reihen
    darunter sie auseinanderziehen; hinten an der Schulter bleibt die Kante dadurch leicht unruhig.
- Rückmeldung 17.12.2026 (Seitenansicht der Wache, drei Stellen markiert):
  - Umhang stand hinter dem Hals hoch und war oben ausgefranst: Die Kollisionshaut des Rumpfs (4 cm für Kittel und
    Kettenhemd) endete am Halsansatz mit offener Oberkante, der Hals hatte nur 1 cm. Die Kante stand 3 cm vor wie ein
    Sims, die zweite Reihe des Umhangs klappte darüber 3 cm über den Kragenring nach oben. Jetzt wird die Haut über
    die letzten 6 cm zum Hals von 4 auf 1 cm dünner; die Schulterhöhe (Lage von Wappenrock und Umhang) bleibt die der
    vollen Dicke (sonst sank der Wappenrock der Frau ab, Luft über der Brust 5,5 cm über der Grenze). Alle Reihen
    hängen jetzt unter dem Ring, der Kragen liegt auf den Schultern.
  - Zipfel am Wappenrock unter dem Gürtel: Die geklemmte Gürtelreihe folgt der Gürtelrundung weit nach hinten, die Bahn
    darunter fiel nach 10 cm schon wieder gerade; die Seitenkante knickte und stand ab. Unter dem Gürtel läuft der
    Übergang der Anfangslage jetzt über 20 cm aus. Verworfen: den Schnitt über dem Gürtel so lang wie den Weg der
    Anfangslage zu machen (das gab nur mehr Stoff, Luft über der Brust der Frau zu groß).
  - Ärmelende: Der Kettenärmel hatte keinen geraden Schnitt und stand als Trichter vom Handgelenk ab, darunter ragte
    der Kittelsaum als graue Lasche hervor. Jetzt endet der Kettenärmel gerade, 2 cm vor dem Handgelenk, und liegt dort
    enger an (Spiel über dem Unterarm auf den letzten 10 cm von 2 auf 1,2 cm); der Kittelärmel liegt am Handgelenk
    enger (1,4 auf 0,7 cm) und endet unter dem Kettenhemd 6 cm früher (dort verdeckt).
  - Frage des Entwicklers, ob nur sichtbare Kleidung simuliert werden sollte: Simuliert werden ohnehin nur Umhang und
    Wappenrock; Kittel, Kettenhemd, Beinlinge und Schuhe sind angepasste Formen. Verdeckte Teile weglassen hilft aber
    gegen Durchscheinen (so jetzt der Kittelärmel unter dem Kettenhemd).
  - Rest: Wappenrock_hinten durch Umhang beim Mann 4,2 % (Grenze 5 %), hinten in der Mitte auf Höhe der Oberschenkel
    an der senkrechten Falte des Umhangs; im Bild nicht zu sehen.
- Nachtrag (Bilder aus dem Spiel: „die Kleidung flattert extrem hin und her“): Die Blender-Drapierung ging im Spiel
  nach wenigen Schritten verloren, weil der Umhang nur bis 7 cm unter dem Nacken haftete und mit 30 cm Spielraum frei
  ausschlug; er knautschte, wurde wellig und stand seitlich ab. Behoben (Schritt 1, szenen/figuren/figur.gd): Der
  Umhang geht bis zur Hüfte fest mit dem Körper, darunter 30 cm Übergang (`UMHANG_HAFTUNG`); Spielraum am Saum 20 cm,
  Dämpfung 0,4. Damit der von den Beinen bewegte Wappenrock nicht durch den unten fester gehaltenen Umhang sticht,
  schiebt er ihn kräftiger hinaus (`UMHANG_NACHGEBEN` 0,1 statt 0,03). Verworfen: Haftung bis 15 cm unter die Hüfte
  und Wappenröcke fester (der Wappenrock stach beim Gehen durch den starren Umhang, test_cloth), nur weniger
  Spielraum bei alter Haftung (Umhang blieb wellig und knautschig). Geh-Probe (1,4 m/s, seitlich und schräg): der
  Umhang behält die Form aus Blender, nur der Saum schwingt nach.
- Vorlage untersucht (Rückmeldung: „gibt es da nicht Vorlagen … um daraus zu lernen“): Einar aus dem Film „Charge“
  (Blender Studio, CC-BY, studio.blender.org/characters/einar), die erste realistische Figur des Studios. Nur als
  Anschauung, nichts davon übernommen. Befunde zum Aufbau der Kleidung:
  - Keine Stoffsimulation, an keinem Teil. Jacke und Hose sind gehäutet (Armature) und haben Korrekturformen je Pose
    (Jacke 36, Hose 17), über Knochenwinkel gesteuert: Schritt vor/zurück je Bein, beide Oberschenkel vor, Knie 90°/135°,
    Ellbogen 90°/120°, Schulter heben/vor/zurück, Rumpf beugen/drehen, Atmen. Jede Form wirkt nur in ihrer Zone
    (Gewichtsgruppen „SK_legs_left“, „Mask_Crotch“ …).
  - Danach „Corrective Smooth“ gegen Dellen der Häutung (Jacke 0,5, Hose im Schritt 1,0) und Gitter (Lattice) vorn,
    hinten und seitlich für das Volumen; Falten zusätzlich als Verschiebungsbilder je Pose (disp_clothing_shapes_A–E),
    in Geometry Nodes nach Pose gemischt.
  - Anbauteile sind eigene Netze und kleben über „Surface Deform“ auf der Oberfläche des Kleidungsstücks darunter:
    Knöpfe, Schnalle, Gürtelschlaufen und Kragen auf der Jacke, der Gürtel zugleich auf Hose und Jacke. Der Kragen hat
    eigene Knochen (DEF-Collar…). Lagen: Pullover unter der Jacke, Riemen über der Jacke.
  - Für uns heißt das: (1) Wappenrock und Kettenhemdschoß bekommen in Blender gebackene Korrekturformen für Schritt,
    Knie und Sitzen statt freier Laufzeitsimulation; in Godot gesteuert über die Knochenwinkel wie dort über Treiber.
    Das trifft auch den Wulst unter dem Gürtel und das Durchstechen. (2) Fibel, Halsband, Gürtel und Schnalle werden
    eigene Teile, deren Häutung vom Kleidungsstück an ihrer Stelle übernommen wird (Gegenstück zu „Surface Deform“),
    so bewegen sie sich genau mit. (3) Der Umhang wird oben am Halsband und an der Fibel gehäutet wie ein Kragen;
    schwingen darf nur der untere Teil. Einar trägt keinen Umhang, dafür gibt es in der Bibliothek keine Vorlage.
- Umbau nach dieser Bauweise, erster Teil (17.12.2026):
  - Tasselmantel-Schließe (`mensch_bauen.py`, `mantelschliesse`): Ringfibel aus Bronze mit Nadel vorn auf dem
    Wappenrock, zwei Tasseln (gewölbte Scheiben) links und rechts auf den Vorderkanten des Umhangs, dazwischen eine
    Lederschnur, die über die Brust zur Fibel läuft. Alle Teile übernehmen die Häutung des Stoffs an ihrer Stelle
    (Fibel vom Wappenrock, Tasseln vom Umhang, Schnur stufenlos dazwischen) und sind eigene Teile („Fibel“,
    „Mantelschnur“). Die Tasseln werden als gespiegeltes Paar gewählt, nicht verdeckt und nicht im Stoff; die Schnur
    hält 11 mm Abstand zu Wappenrock, Kettenhemd und Hals.
  - Kragen weiter nach vorn: Der Ring reicht 145° statt 120° zu beiden Seiten der Rückenmitte und liegt vorn 6 cm
    tiefer (Halsgrube und Schlüsselbeine, `stoff_schnitt.umhang(senkung=…)`). Vorher lagen die Vorderkanten außen auf
    den Schultern, die Tasseln standen seitlich ab wie Nagelköpfe; mit dem Ring auf Schulterhöhe stand der Kragen
    vorn neben dem Hals hoch wie eine Flosse. Messung im Stand: Wappenrock hinten durch Umhang 0,26 % (vorher 4,2 %).
  - Ursache für „Kleidung flattert/verbuggt“ gefunden und im Modul behoben (custodum-engine, `stoff/endlage.h`): Godot 4
    rechnet die Modifikatoren des Skeletts (Stand, Gangbild, Regung, Blick) erst beim Aktualisieren des Skeletts und
    setzt die Knochen danach zurück. Der Laufzeitstoff las sie in `_process` und rechnete seine festen Punkte ohne die
    Modifikatoren: Hals, Schlüsselbein und Oberarm lagen 8–13 cm neben der gezeichneten Haut, der „fest“ gehaltene
    Umhang und Wappenrock hingen entsprechend daneben (Tasseln 12 cm neben dem Umhang, Fibel im Wappenrock). Jetzt
    merkt sich der Stoff im Signal `skeleton_updated` je Knochen die Korrektur und wendet sie im nächsten Bild an;
    ebenso das Strähnenhaar (Kopf und Kapseln). Geh-Probe von vorn: Stoff und gehäutete Kleidung liegen gleich.
- Umstellung auf fertige Kleidung (18.12.2026, Rückmeldung: „sieht halt immer noch komplett komisch aus … wir können
  nicht ewig daran rumsitzen“): Die Wache (Mann und Frau) trägt jetzt fertige Stücke der MakeHuman-Community mit ihren
  eigenen Bildern: Tunika mit Kettenbrust, Wickelhose und Stiefel (rehmanpolanski, CC0, werkzeuge/mhkleidung/QUELLEN.md),
  dazu wie bisher den Eisenhut. Nur gehäutet, kein Laufzeitstoff, kein Durchstechen. Wappenrock, Kettenhemd, Umhang
  und Tasselmantel-Schließe der Wache entfallen. Vision ergänzt: Kleidung darf in Richtung einer eigenen, leicht
  fantastischen Burgenwelt gehen. Gesichtet: rund 30 Pakete (files2.makehumancommunity.org/asset_packs), brauchbar u. a.
  Mönchskutte, mittelalterliches Kleid und Stiefel, Schnürbluse, langer Rock, Schürze, Lederhelm.
- Offen:
  - Die selbst gebauten Teile (Wappenrock, Kettenhemd, Umhang, Schließe in mensch_bauen.py/stoff_schnitt.py) nutzt kein
    Satz mehr außer den alten festen Modellen (wache_1/2, test_cloth): entfernen, sobald diese ersetzt sind.
  - ~~Adler auf der Brust der Tunika~~ erledigt 18.12.2026: übermalt mit Kettengeflecht vom Rückenteil, darauf das
    Ordenswappen (Lore-Bibel Abschnitt 3: schwarzer Schild mit goldenem Rand, Turm mit erleuchtetem Fenster auf dem
    Berg, achtstrahliger Stern, Schlüssel im Schildfuß) als abgenutzte Messingplakette (werkzeuge/wappen_tunika.py,
    tunika_kette/TUNIC_Orden.png).
  - Frauen-Wache: Schließe sitzt; der Wappenrock hängt vorn schief und hat links eine ausgefranste Kante (schon
    vor dem Umbau).
  - Übrige Leute (18.12.2026, gleich danach): Knecht/Bauer, Schmied und Koch im dunklen Kittel mit gesticktem Kragen
    (Elvaerwyn, CC-BY), bräunlich getönter Wollhose mit eigenem Bild, Stulpen- bzw. Knöchelstiefeln (culturalibre,
    MargaretToigo, CC0); Bürgerin im roten mittelalterlichen Kleid mit Borten und Stiefeln (punkduck, CC-BY); Mönch in
    Kutte und Kapuze mit ihrem eigenen Bild (Donitz, CC0). Magd: langer Rock und Schürze als fertige Schnitte mit
    eigenem Wolle- und Leinenbild (die Vorlagen tragen Blümchendrucke), darunter das Leinenhemd. Verworfen: Schnürbluse
    (Schnürung und Rüschen stachen durch den Schürzenlatz) und Damenstiefelchen (für Absätze geformt, knickten am
    flachen Fuß ein). Gebrauchsspuren (Saumdreck, Flecken) jetzt auch auf Stücken mit eigenen Bildern; eine Farbe außer
    ffffff tönt das eigene Bild. Weste, Mieder, Damenschuhe und Haube aus werkzeuge/mhkleidung entfernt (kein Satz
    nutzt sie mehr).
    Das Kleid der Bürgerin hatte lang herabhängende Ärmelzipfel, die über Versätze bis 25 cm am Unterarm hingen und
    beim Senken der Arme bis auf Hüfthöhe gedehnt wurden (Dreieckskanten 21 cm, test_persona): werkzeuge/zipfel_schneiden.py
    entfernt die Flächen an armgebundenen Ecken mit mehr als 6 cm Versatz; danach höchstens 15 cm (am Unterarm, ein Knochen).
    Nachtrag (18.12.2026, Rückmeldung: „unterschiedliche Kittel klingt gut. Die rote Farbe ist schon krass“):
    Knecht/Bauer im Stickkittel, Schmied im Leinenhemd unter der Lederschürze, Koch in heller Leinentunika mit brauner
    Borte (wdg, CC0; die schwarzen Streifen wirkten wie ein Matrosenhemd), Fischer im ungefärbten Wollpullover
    (MargaretToigo, CC0), übrige Männer nach dem Namen im Stickkittel oder braunen Wollpullover. Frauen tragen das Kleid
    gedämpft in Braun oder Blau (nach dem Namen); das rote nur Frauen mit gehobenem Amt (Titel im Namen: Verwalterin,
    Hüterin, Werkmeisterin, Komturin …, figur.gd VORNEHME_TITEL). Umgefärbt mit werkzeuge/umfaerben.py; mhkleid nimmt
    dafür ein Ersatzbild als fünftes Feld. Das Leinenhemd allein ging nicht: seine Schnürung vorn hat Lücken (Haut).
    Offen: Der Orden kennt keinen Stand („Funktion vor Stand“); das rote Kleid steht daher für Amt, nicht für Adel.
    Gehobene Männer (18.12.2026, Rückmeldung „Gehobene Männerkleidung“): Männer mit Amt im Namen (Zollherr,
    Haushofmeister, Kaufmann, Ratsherr, Verwalter, Tuchhändler, Bürgermeister, Vogt; figur.gd VORNEHME_TITEL_M) tragen
    den langen Gürtelmantel (punkduck, CC BY 3.0) dunkelblau oder braun (nach dem Namen) über hellem Wollpullover,
    Hose und Stulpenstiefeln (Sätze amtsrock, amtsrock_braun). Der Komtur trägt die Kettenbrust mit Ordenswappen wie
    die Wache und darüber die lange offene Jacke (mindfront, CC BY 4.0) schwarz (Satz komtur). Beide Vorlagen waren
    weiß bzw. hellblau: umfaerben.py hat dafür den Modus „alle“ (ungesättigte Flächen, Helligkeit auf die Umgebung
    bezogen, sonst sahen die Stoffbahnen wie aufgenähte Streifen aus; „glatt“ zeichnet das Strickbild der Jacke weich,
    es flimmerte). Unter dem Mantel ging weder der Stickkittel (offener Ausschnitt, Brust zu sehen) noch das Leinenhemd
    (stach an den Schultern durch). Der Pullover stach an Achsel und Schulterblatt durch, weil lege_lagen nahe den
    Armen nichts wegschneidet (Armloch der Weste); unter einem Stück mit Ärmeln (über 15 % seiner Fußpunkte auf der
    Armhaut) gilt das jetzt nicht mehr. Dabei behoben: die Rolle eines mhkleid-Eintrags wurde als letztes Feld gelesen,
    mit dem Ersatzbild als fünftem Feld war das der Bildname (rolle_aus in mensch_bauen.py).
    Offen: Die Revers des Mantels zeigen an der Seite kleine dunkle Faltenreste; im Spiel nachprüfen.
  - X2 Sitzen und Knien (18.12.2026, Probe tests/_x2_kleid_pose.gd mit acht Leuten, ohne Bank, je vier Nahansichten):
    - Röcke, Kleider und Mäntel folgen hinter der Beinachse überwiegend dem Becken (vorn den Schenkeln): der hintere
      Rock drehte sich beim Sitzen mit den Schenkeln hoch und stand flach ab, beim Knien bauschte er sich über der Wade.
    - Kleid der Bürgerin: die Hängeärmel-Lappen hängen zum Teil an Rumpfecken und rissen im Sitzen hinter den
      Ellbogen auf; zipfel_schneiden.py nimmt dafür einen Armanteil (0,3 für das Kleid) und entfernt sie ganz.
    - Mönch: unter der Kutte jetzt eine dunkle Wollhose (beim Sitzen und Knien sah man nackte Schenkel). Sie war doppelt
      kaputt: lege_lagen schnitt sie unter der Kutte als verdeckt weg, und beim Packen (persona_kleidung, „Lagen
      gemeinsam binden“) übernahm sie die Rockgewichte der Kutte, die hinten zur Hälfte am Becken hängen; die Hose riss
      schon im Stand an Knie und Wade auf (Zacken, Löcher). Beinkleider unter Rock, Kleid, Kutte oder Mantel werden
      jetzt weder weggeschnitten noch daran gebunden (mensch_bauen.beine_unter_rock). Das betraf auch die Hose unter
      dem Amtsrock (kleine Hautstelle am Schienbein).
    - Leder der gebackenen Schuhe matt (Rauheit 0,85 statt 0,7).
    - Verworfen: „Umhang steht ab“ (kein Satz trägt mehr einen Umhang außer der Wache, deren Umhang in Blender gefallen
      ist) und der Kettenärmel der alten Wache (ersetzt).
    - Offen: Der Rock der Magd wölbt sich beim Knien als glatte Kuppel über das vordere Knie (keine Stoffrechnung für
      Community-Stücke); die Kutte hat in ihrem eigenen Bild Risse, durch die stellenweise die Hose zu sehen ist.
      Kleid der Bürgerin beim Knien: Der Rock öffnet sich vorn über dem aufgestellten Bein, man sieht seine helle
      Innenseite und Schienbein und Knie (Abschlussbild 18.12.2026); im Sitzen in Ordnung.
    - Kleid beim Knien (18.12.2026, Nachtrag):
      - Der weiße Streifen war kein Futter: Das Bild des Kleids hat einen weißen Keil im Rock, der in einer tiefen
        Falte liegt und sich im Sitzen und Knien öffnet. werkzeuge/keil_faerben.py füllt ihn mit der umgebenden
        Stofffarbe (braun und blau umgefärbt, dazu neu kleid_rot.png aus dem Originalbild). Die weißen Innenseiten der
        Hängeärmel bleiben (Futter, plausibel).
      - Wadenknochen für Röcke: Jede Figur mit Rock, Kleid, Kutte oder Mantel bekommt zwei Zusatzknochen
        wade_rock_l/_r (am Becken, Drehpunkt am Knie in Ruhe). Der Modifikator RockWade (szenen/figuren/rock_wade.gd)
        dreht sie wie die Unterschenkel. Der Rock hinter und neben dem Bein unterhalb des Knies hängt an ihnen
        (mensch_bauen.py, proxy). Beim Knien liegt der hintere Rock so über der Wade des hinteren Beins, statt am
        Becken hängen zu bleiben und das Bein freizugeben. Im Sitzen drehen sich die Unterschenkel kaum: dort keine
        Änderung, der hintere Rock bleibt hinten. Ein früherer Versuch (hinterer Rock vom Schenkel an die Wade
        umgehängt) zog im Sitzen den Saum unter die Knie.
      - Strümpfe: Frauen mit Rock oder Kleid tragen Wollstrümpfe (Teil „Struempfe“ aus der Hilfsfläche Strumpfhose,
        von der Stiefelkante bis 10 cm über das Knie, Haut darunter ausgeblendet; Farbe je Person aus vier gedeckten
        Wolltönen, figur.gd STRUEMPFE). Beim Knien fällt der Rock neben dem hinteren Unterschenkel flach auf den Boden,
        man sah dort das nackte Schienbein; nackte Beine wären um 1750 ohnehin unpassend.
      - Ein schärferer Übergang links/rechts an den Wadenknochen (±6 cm) gab dem gezackten Saum der Magd Risse und ist
        verworfen. Der Saum der Magd ist schon in der Vorlage unregelmäßig; beim Knien stehen die Zacken stärker ab.
      - Probe: tests/_x2_kleid_pose.gd mit NUR_FOKUS=1, HINTEN=1 und neu HALTUNG=gehen (Figur geht nach +x, die
        Kamera folgt). Gehen und Stand unverändert gut.
  - Schritt 3: Kettenärmel (grauer Saum am Handgelenk, Ärmel endet zu kurz) und Wulst unter dem Gürtel in Bewegung im
    Spiel nachprüfen.
  - Die Sätze mit MakeHuman-Schuhen (Kittel, Kleid, Mönch …) haben noch das alte glänzende Leder (Rauheit
    0,7 × Bild); sie folgen, wenn die Wache abgenommen ist (ebenso Blender-Stoff für Umhänge anderer Sätze).

## Karte und Burgen, Block K1 (19.12.2026): Riverlock und Ashenveil aus echten Bauteilen

- **Riverlock** (`werkzeuge/bau/region_riverlock.py`): Westburg und Ostburg nach dem Grundriss aus `mauerring()`
  (Anlauf, Wehrgang, Zinnen, Torbauten mit Fallgitter), Rundtürme mit Kegeldach, Bergfriede mit Zinnenkrone, Eckturm
  mit Zeltdach; Saal, Küche, Kapelle, Wache und Ställe als begehbare, eingerichtete Steinbauten; Treppen auf die
  Wehrgänge. Mittelbau mit Rundtürmen, Zinnen und Saaldach. Burghöfe in der Geländemaske als Hof (blau). Hofausstattung
  (Brunnen, Tränke, Pferde, Heu, Holz, Zielscheiben, Waffenständer, Karren, Feuerkörbe, Hund, Katze). Planschilder mit
  Nummern entfallen.
- **Ashenveil** (`werkzeuge/bau/region_ashenveil.py`): Ringmauer mit Wehrgang und Zinnen, Ecktürme mit Zinnenkranz,
  Nebeneingang als Torbau; alle Trakte als Steinbauten (Marstall, Kammern, Unterkünfte, Rüstkammern begehbar; Reithalle,
  Futterkammern, Heuboden geschlossen), Torhaus mit Kegeldach, Ziegeldach über dem Innenhof, Hofmaske, Ausstattung.
  Quader-Pferde durch das echte Pferd ersetzt (Marstall, Reiterin). Über dem Fluchttunnel reichen Fundamente nur bis zur
  Tunneldecke (`unten_min` in `mauerring`, `unten` in `steinbau`).
- Gemeinsame Helfer in `teil_mauern.py`: `rundtuerme`, `vierkant`, `mauertreppen`, `bau`.
- Probebilder im Container: Terrain3D stürzt unter llvmpipe ab; das Probeskript ersetzt es durch ein einfaches Netz.
- Offen: Pferd der Reiterin in Drachenstein ist noch ein Quader-Pferd; Leute im Alltag (Wachen auf den Mauern) in
  Riverlock und Ashenveil; Gravemarch, Gravecrest, Schwarzer Bergfried noch nicht umgebaut; Weltkarte unverändert.

## Unreal-Testlevel Hof (22.12.2026): Probespiel-Mängel

Die Einzelheiten stehen in `docs/unreal-testprojekt.md`, Abschnitt „Probespiel und Leistung“.

- Behoben: 19 Bilder/s. Jetzt 7,6 ms (~130 Bilder/s); Ursache war die Stoffsimulation des Kleids.
- Behoben: Kleid hinten offen. Das Simulationsnetz ist verschweißt.
- Behoben: Waden stoßen durch den Rock. Der Rock hängt jetzt am Becken statt an den Beinen.
- Behoben: Beine bewegen sich nicht. Die Fuß-IK nutzt jetzt `foot_l/foot_r`.
- Verbessert: harte Richtungswechsel. Ruhigere Drehrate und Beschleunigung.
- Offen: keine Neigung in Kurven, keine Start-, Stopp- und Wendeanimationen (Motion Matching prüfen).
- Offen: Laterne ohne Glasmaterial.

Zweites Probespiel (22.12.2026): Laufen passt.

- Behoben: Beine stoßen beim Sprung durch den Rock. Unter dem Bund hat der Stoff jetzt mehr Freiraum
  (Exponent 0,5 statt linear); die angezogenen Knie heben den Rock an.
- Behoben: Wulst an der Hüfte. Das Mieder lag als zweite Stofflage bis 84 cm unter dem Rock und schob sich ohne
  Eigenkollision durch ihn. Im Simulationsnetz endet es jetzt 4 cm unter dem Rockbund.
- Behoben: Beine wirken seitlich dicker als der Oberkörper. Die Kollisionsdicke ist 1,5 statt 4 cm; zusammen mit dem
  fehlenden Wulst liegt der Rock schlanker an.
- Verworfen: den oberen Rock an die Oberschenkel binden (bis 88 cm). Von hinten entstand wieder die Hosenform.
- Spieltest: zeigt jetzt Seiten- und Vorderansicht im Stand und im Sprung. `Scripts/uebersicht.ps1` legt die
  Aufnahmen nebeneinander. Leistung unverändert 7,7 ms.
- Behoben (vom Entwickler gemeldet, von mir übersehen): Ärmel enden mitten am Unterarm mit ausgefranster Kante.
  Ärmel und Mieder sind ein zusammenhängendes Teil. Die Mieder-Kürzung nach Höhe hatte die Ärmelenden mit abgetrennt,
  die in der Grundhaltung bis ~99 cm hängen. Jetzt wird nur am Rumpf gekürzt (seitlich bis 23 cm). Zusätzlich nimmt
  eine Rumpfmaske (nur auf Armhöhe) die Ärmel aus Freiraum- und Gewichtsmaske des Rocks, und die Gewichtsglättung ist
  wieder auf der Vorgabe. Leistung 7,6 ms.
- Lehre: Testbilder in voller Auflösung und vergrößert prüfen, nicht nur verkleinert in der Übersicht.
- Behoben (vom Entwickler erneut gemeldet): Stufe/Wulst rund um die Hüfte. Ursache war nicht nur die doppelte
  Stofflage: Der Freiraum begann bei 103 cm und wuchs dort steil (Exponent 0,5), der Stoff sackte direkt unter dem
  festen Teil nach außen. Jetzt bleibt der Rock bis 96 cm (über der Hüftrundung) fest, darunter wächst der Freiraum
  linear bis höchstens 70 cm.
- Behoben: Knie sticht im Sprung durch. Mit höchstens 40 cm Freiraum hob das Knie den Stoff über die Grenze; sie zog
  ihn gegen die Kollision zurück. Danach lagen die Beine auf der falschen Seite des Stoffs, auch im Stand. Mit 70 cm
  bleibt das Knie im Rock. Die Kollisionskapseln von Ober- und Unterschenkel decken das Knie lückenlos ab.
- Spieltest setzt den Stoff beim Versetzen der Figur zurück (`force_next_update_teleport_and_reset`).
  Leistung 7,6 ms.
- Drittes Probespiel: Rest passt. Behoben: Kante in der Taille. Der obere Rockrand stand ~6 mm über dem Mieder.
  `kleid_sim.py` zieht die obersten 4 cm des Rocks jetzt weich auf die Miederfläche (1,5 mm Abstand); es bleibt
  eine Nahtlinie wie bei einem genähten Kleid.
- Fab geprüft: Mittelalter-Kleider für MetaHuman gibt es nur gegen Geld (15–60 $). Kostenlos ist nur das
  „ROG Scout Base Set“ (Späher mit leichter Rüstung, CodeSpartan-Skelett, UE 5.1), also kein Kleid.
- Richtungswechsel (Rückmeldung „Körper dreht und bewegt sich nicht richtig mit“): Die Spielfigur läuft jetzt über
  Motion Matching aus Epics kostenlosem Game Animation Sample. Damit kommen Anlaufen, Anhalten, Wendeschritte und
  Neigung in der Kurve. Das Mannequin des Samples rechnet unsichtbar, und der Testfrau-Körper übernimmt die Pose zur
  Laufzeit (`spielfigur_mm_bauen.py`). Gesicht, Haare und Kleid sind unverändert.
  - Grundgangart ist Gehen. Der Laufschritt des Samples (5 m/s, Sprinterhaltung) passt nicht zum bodenlangen Kleid.
  - Die Figur blickt in Laufrichtung. Das Sample startet im Seitwärtsgang.
  - Leistung: 8,8 ms (vorher 7,6 ms).
  - Gehen, Anlaufen und beide Wenden sind im Testbild sauber.
- Offen: Im Sprung des Samples sticht das Bein durch den Rock und bleibt nach der Landung außen. Das Sample reißt das
  Knie in Sekundenbruchteilen hüfthoch.
  - 8 Unterschritte halten das Bein beim Absprung im Rock, die Landung aber nicht, und kosten 30 ms.
  - Längere Halteseile (Skala 1,4) helfen nicht und lassen die Beine schon beim Gehen durchstechen.
- Behoben (Entscheidung des Entwicklers, „erstmal eine Hose anziehen“): Die Testfrau trägt jetzt einen Kittel bis
  knapp unter das Knie und darunter Beinlinge mit Fuß. Die Beinlinge sind aus dem Körpernetz abgeleitet (4–6 mm
  Abstand, gleiche Gewichte) und folgen dem Körper ohne Simulation. Im Sprung bleibt alles sauber, Leistung 8,8 ms.
  Das bodenlange Kleid bleibt über `KITTEL_SAUM=0` erhalten.

## Unreal-Welt Drachenstein (22.12.2026)

Schritt 1 (Gelände, Wiese, Meer, Startpunkt) steht, Einzelheiten in `docs/unreal-testprojekt.md`. Offen:

- U1 Burgfelsen: ~~glatte Geländewand, gerade Oberkante, einzelne Brocken statt einer geschichteten Wand~~ behoben, zuerst mit
  Felsscans (`welt_felsen.py`), seit Schritt 13 mit einer geschichteten Wand aus eigener Geometrie (`felsmantel_bauen.py`).
- U5 ~~Berge am Rand der Region glatt, Streifen in der Felstextur, kein Geröll am Fuß, spitze Zacken auf fernen Kämmen~~ behoben in
  Schritt 5c (`nahberge_relief.py`) und Schritt 26 (`bergwand_bauen.py`, `fernberge_netz.py`). Offen: Flanke von Gravecrest. Der Fels
  läuft am künftigen Bauplatz aus, dort schaut glattes Gelände zwischen den Felsen hervor. Das erledigt der Bau dort.
- U2 ~~Gras endet in 40–80 m sichtbar; der Boden dahinter ist heller und flacher~~ behoben in Schritt 22 (weite Horste, Bodenfarbe
  der Grasdecke).
- U3 Kanten der Godot-Zonen (Stadt, Vorburg) als steile Stufen im Gelände; verschwinden unter Mauern und Häusern.
- U4 Ausstattung der Welt. Bereits erledigt:
  - ~~Bäume und Fernberge~~ stehen seit Schritt 5 (`welt_fernberge.py`), ~~Stammkollision, Wind~~ seit Schritt 22 (`welt_wald.py`).
  - ~~Burg~~ steht seit Schritt 3 (`welt_burg.py`).
  - ~~Wege~~ liegen als Erde aus der Wegekarte.
  - ~~Stadt und Hafen~~ stehen seit Schritt 4 (`teil_stadt.py`).

  Am Hafen stehen seit Schritt 4b auch ~~Wassertor-Torhaus, Schiffe, Stege, Kräne und Kram~~
  (`teil_schiffe.py`). ~~Untergrundhafen und Meereshöhlen~~ stehen seit Schritt 27.
  Es fehlen noch Karren und Fischernetze am Stadthafen.
- U6 Burg: ~~Fenster, Schießscharten, Sockel, Torflügel, Wehrgangtreppen, Fachwerk, Schiefer~~ erledigt in Schritt 3b,
  ~~Öffnungen nicht geschnitten, nicht begehbar, keine Innenräume~~ erledigt in Schritt 6 (`teil_begehbar.py`). Offen:
  - ~~Bergfried innen und Turmplattformen nicht zugänglich~~ erledigt in Schritt 10 (`teil_turm.py`), die letzten
    beiden Türme in Schritt 11; Palas-Eckbau und zwei Palastürme sind weiter massiv;
  - ~~Wehrgänge ohne Zugang, zwei Rundtürme neben der Mauer, Treppenturm der Vorburg fehlt~~ erledigt in Schritt 10 und 11;
    ~~das Haus über dem Wassertor ist begehbar, aber noch leer~~ (Schritt 14; Winde noch nicht bedienbar);
  - ~~Treppenturm ohne Hofeingang, Freitreppen in den Zwingern, überlappende Mauern, zwei Zwingertürme neben der Mauer,
    Kamin der Schmiede außerhalb der Wand~~ erledigt in Schritt 12;
  - ~~Fachwerkhäuser der Burg ohne Innenräume~~ Schritt 15: sechs für Figuren und Aufgaben offen, 24 bleiben Kulisse; in der Stadt sind 8 von 215 Häusern begehbar (Schritt 8), je zwei Geschosse;
  - ~~Mauern und Dächer mit sichtbarem Wiederholungsmuster, Gewände aus Bruchsteinmuster~~ erledigt in Schritt 16,
    ~~Kamine aus Bruchsteinmuster, Regenspuren auf Innenwänden~~ in Schritt 20;
  - ~~leere Burghöfe, harte Ränder der Schlammflecken, Torbögen im Quadermuster~~ erledigt in Schritt 17; offen:
    Radspuren ohne Tiefe, keine Tiere auf den Höfen;
  - ~~Dächer als glatte Platten mit wiederholtem Ziegelbild, leere Giebel, Marktstände mit flachen Platten, Sägezähne in den
    Schattenkanten~~ erledigt in Schritt 18 (`dachform.py`, `teil_dach.py`);
  - ~~kein Rauch aus den Schornsteinen, leere Marktstände~~ erledigt in Schritt 19 (`welt_feuer.py`, `waren_legen.py`); offen:
    Waren sind nur Kulisse, weder zu kaufen noch zu nehmen;
  - ~~Bruchstein: Ein heller Stein der Textur wiederholt sich in festem Raster, aus der Ferne sichtbar am Kirchturm und am Bergfried~~
    erledigt in Schritt 20 (`M_Stein`);
  - ~~Fachwerkhäuser, Steinbauten, Kirche und Hafen aus glatten Körpern mit aufgemalten Einzelheiten~~ erledigt in Schritt 20
    (`teil_fassade.py`, `teil_steinwerk.py`); offen: Kräne, Seilzüge und Winde nicht bedienbar;
  - ~~Fensternischen und Balkendecken am Tag schwarz~~ erledigt in Schritt 20 (kleine Netze, mehr Lumen-Karten);
  - ~~Turmstuben kahl und mit schwarzen Wänden, Hausteile in den Stuben, Fels im Treppenturm der Mittelburg~~ erledigt in Schritt 20
    (`teil_turmstube.py`, `StrahlnetzGenau`, `gelaende_hoehen.py`); offen: enge Winkel zwischen Turm und Haus sehr dunkel;
  - ~~Tür- und Torflügel fest~~, ~~Kamine und Kerzentische überstrahlt, keine sichtbaren Flammen~~ erledigt in Schritt 7;
  - ~~Kapelle: Portal in der Längsseite statt im Giebel zum Palashof, kein Altarraum~~ erledigt in Schritt 21 (`teil_chor.py`);
    ~~Abgang zur Gruft~~ in Schritt 27 (`teil_unter_gruft.py`);
  - ~~Fenster ohne Glas~~, ~~Rittersaal am unteren Ende dunkel~~ erledigt in Schritt 8;
  - ~~Innenräume karg, leere Regale~~, ~~Rückseite im Erdgeschoss des Palas dunkel~~ erledigt in Schritt 9
    (`teil_einrichtung.py`); ~~Brot, Säcke, Kräuter und Kleider sind einfache Formen~~ erledigt in Schritt 20; offen: große Säle und
    einige Geschosse im Bergfried haben noch viel freie Bodenfläche.
- U7 ~~Restgras im Raster in den Burghöfen, Gras in Innenräumen und auf dem Meer~~ ausgeblendet in Schritt 6 über die
  Wegekarte. Die Ursache im Graspass (falsche Höhen beim Start) ist nicht geklärt.
- U8 ~~Wassertor: Die Felsen beiderseits hängen klobig über, einzelne Steine schweben vor der Mauer~~, ~~schwebende Felsen an
  Ringmauer und Vorburg~~ behoben in Schritt 12. ~~Glatte Felswand zwischen den Felsscans~~ behoben in Schritt 13 (`felsmantel_bauen.py`).
  ~~Felsspitzen stechen an eckigen Türmen durch die Mauer~~ behoben in Schritt 20.
- U9 ~~Maßstab: Bäume zu klein, Türen zu groß, Räume und Mauern wirken zu klein~~ berichtigt in Schritt 7b (Kamera,
  Portale, Altbäume, Pflaster). Vom Entwickler im Spiel abgenommen.
  ~~Marktbrunnen mit dunklen Brettern statt Wasser~~ erledigt in Schritt 8.
- U10 ~~Wald und Boden (Meldung des Entwicklers, 25.12.2026): Die Bäume stehen einzeln auf kahlem Grund. Es fehlen Jungwuchs,
  Unterholz, Totholz, Farn und Laub, und dem Boden fehlen überall kleine Details~~ behoben in Schritt 22. Offen: Schatten der Bäume
  stehen still, Büsche und Gras weichen der Figur nicht aus, Nadeln aus der Nähe etwas zu lang, keine echten Lichtungen.
- U11 Umgebung (Meldung vom 25.12.2026): ~~keine Felder, keine Bauernhöfe~~ behoben in Schritt 24, dazu Weiler, Mühle und in Schritt 25
  das Ordensvorwerk. ~~Orte zum Entdecken fehlen~~ behoben in Schritt 28 (`teil_ort_*.py`): Signalturm, Aschenkirch, Köhlerplatz,
  Steinbruch, Klause, Wrack und Wegzeichen. Offen: Vieh auf Höfen und Weiden, Name des Weilers.
- U12 ~~Untergrund: fehlt in Unreal ganz~~ behoben in Schritt 27 (`unterwelt_bauen.py`, `hoehlen_bauen.py`): Krypta, Beinhaus, Zisterne,
  Untergrundhafen, Weinkeller, Stadtkeller mit Fluchtweg, Schmugglerhöhlen und die Ruinen von Burg Sorrow. Offen: Leitern und
  Steigeisen nicht zu erklettern, Kran und Boote nicht zu bedienen.
- U13 ~~Leere Bereiche innen und außen: große Säle, Geschosse im Bergfried, freie Flächen in Höfen, Vorburg und Stadt~~ behoben in
  Schritt 29 (`teil_saal_*.py`, `teil_hof_*.py`, `stadthof.py`).
- U14 ~~Speicher für Texturen zu klein, rote Meldung im Bild~~ behoben in Schritt 21 (`r.Streaming.PoolSize`).
- U15 ~~Grasbüschel schweben über der Wiese~~ behoben in Schritt 24 (`Gelaendewart`, `Bewuchsprobe`).
- U16 ~~Streifen wie Holzmaserung auf allen Steinkanten~~ behoben in Schritt 25 und, für gestauchte Kanten, in Schritt 27
  (`hausform.py`).
- U17 ~~Burgfelsen und Bergwände: senkrechte Streifen aus Gras und Erde an steilen Absätzen~~ behoben in Schritt 27
  (`welt_felsmantel.py`).
- U18 ~~Meer undurchsichtig mit harter Kante am Ufer, Wasser in den Booten~~ behoben in Schritt 28 (`welt_gelaende.py`, M_Meer).
- U19 Acht von 216 Haustüren der Stadt liegen in so engen Winkeln, dass man sie zu Fuß nicht erreicht. Die Häuser sind nicht begehbar;
  gemeldet von `stadthof.py`.

Die Reihenfolge, in der diese Lücken geschlossen werden, steht in `docs/08-unreal-fahrplan.md`.

## Nächste Schritte

1. Neuer Rundgang (Hoch und Episch) zur Bestätigung von M1–M3, M9, M11, M22, M25–M29.
2. Fehler im Bau: M12, M13, M17, M16.
3. Fernsicht: M10, M5, M8, M6/M20, M7, M4.
4. Modelle und Materialien: M18, M19, M14, M15, M23, M24, M30.
