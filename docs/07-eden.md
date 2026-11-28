# EDEN – Environmental Dynamics & Ecosystem Network

Beschlossen am 28.11.2026. Ziel: Die Welt soll nicht nur besser aussehen, sondern lebendiger und glaubwürdiger
werden – Wetter, Umwelt, Pflanzen und Tiere hängen an **einem gemeinsamen Weltzustand** und wirken aufeinander und auf
das Spiel (siehe `docs/00-vision.md`, Abschnitte 8 und 9).

## Teile

| Teil | Aufgabe | Stufe |
|---|---|---|
| **EDEN Kern** | Kalender und Jahreszeit, Weltzustand auf einem groben Raster, Zeittakt, Schnittstelle | 1 |
| **EDEN Environment** | Ortsklima: Temperatur, Feuchte, Bodennässe, Schnee; abhängig von Jahreszeit, Tageszeit, Höhe, Küstennähe | 1 |
| **EDEN Weather** | Wetterlagen (klar, wolkig, Regen, Sturm, Nebel, Schnee), die übers Land ziehen; Wind, Bewölkung, Niederschlag, Nebel | 1 |
| **EDEN Vegetation** | Pflanzen reagieren: Wind je Ort, Nässe, Schnee, Jahreszeitfarben; später Felder (Saat, Reife, Ernte) | 2 |
| **EDEN Ecology** | Biome aus Gelände, Boden, Feuchte und Klima; daraus die natürliche Verteilung von Pflanzen und Lebensräumen | 3 |
| **EDEN Wildlife** | Lebensräume, Bestände je Gebiet, natürliche Verteilung; das Verhalten einzelner Tiere übernimmt ANIMA Wildlife | 4 |
| **EDEN Simulation** | Kopplungen: Regen → Boden → Pflanzen → Tiere; Wetterfolgen für Menschen und Spiel | laufend |

Einordnung in die Engine: `custodum-engine/docs/architektur.md` (Abschnitt 7). EDEN liefert die natürlichen
Rahmenbedingungen; was Menschen und Tiere daraus machen (Unterstellen, Flucht vor dem Sturm, Futtersuche), entscheidet
ANIMA. Bis ANIMA steht, reagieren die Figuren im Spiel selbst auf EDEN.

## Grundsätze

1. **Nur was man sieht oder spürt.** Simuliert wird, was im Spiel sichtbar oder spielerisch wirksam wird. Pflanzen
   „wachsen“ nicht über Jahre, sie haben sichtbare Zustände (nass, verschneit, dürr, Herbstlaub, gemäht, reif).
2. **Abgestufte Genauigkeit.** Wetter und Umwelt auf einem groben Raster (Standard 160 m), für die Umgebung des
   Spielers fein interpoliert. Tiere: nah echte Tiere mit Verhalten, fern nur Bestände je Gebiet.
3. **Deterministisch.** Das Wetter folgt aus Saat und Weltzeit (absolute Minuten): gleicher Spielstand, gleiches
   Wetter; Spielstände speichern nur die Saat und Ausnahmen (z. B. ein erzwungenes Gewitter einer Quest).
4. **Eine Quelle.** Alle Verbraucher lesen EDEN: Shader (globale Parameter), Klang, Licht, Figuren, Kampf,
   Wachen. Kein System hat mehr eigene Wind- oder Wetterwerte.
5. **Eigenständiges Engine-Modul in C++** (Entscheidung 28.11.2026, `docs/technik-weg.md`): Rechenkern ohne Godot
   (`custodum-engine/src/eden/kern.*`, Namensraum `eden`), Anbindung als GDExtension-Klasse `EdenKern`. Im Spiel
   wählt der Autoload `Eden` die C++-Fassung, wenn die Bibliothek geladen ist, sonst die GDScript-Referenz
   (`szenen/eden/eden_kern.gd`) mit derselben Schnittstelle. `tests/test_eden.gd` vergleicht beide. Zufall über eine
   festgelegte 32-Bit-Mischfunktion (nicht Godots `hash`), damit beide Fassungen dieselbe Wetterfolge erzeugen.

## Zeitmaßstab (Vorschlag, einstellbar in `autoload/spielzeit.gd`)

| | bisher | neu | Begründung |
|---|---|---|---|
| Tag (5–21 Uhr) | 40 min für 24 h | **45 min** | genug Zeit für Wege, Arbeit, Gespräche bei Licht |
| Nacht (21–5 Uhr) | (im Tag enthalten) | **15 min** | Nächte sind dunkel und gefährlich, aber nicht langatmig |
| Spieltag | 40 min | **60 min** | |
| Monat | 30 Tage | **7 Tage** | sonst sähe man in einem Spieldurchgang nie eine andere Jahreszeit |
| Jahr | 360 Tage | **12 Monate = 84 Tage ≈ 84 Spielstunden** | ein Durchgang erlebt alle Jahreszeiten |

Monate (alte deutsche Namen): Hartung, Hornung, Lenzing, Ostermond, Wonnemond, Brachet, Heuet, Ernting, Scheiding,
Gilbhart, Nebelung, Julmond. Jahreszeiten: Winter (Julmond–Hornung), Frühling (Lenzing–Wonnemond), Sommer
(Brachet–Ernting), Herbst (Scheiding–Nebelung). Spielbeginn: 1. Ostermond 1750. Reisezeiten (Nordstraße 9 Tage)
bleiben in Tagen gleich; sie verschieben damit spürbar die Jahreszeit – gewollt.

## Weltzustand (Stufe 1)

Je Ort (x, z) und Zeit: **Temperatur** (°C), **Luftfeuchte**, **Wind** (Richtung, Stärke m/s, Böen),
**Bewölkung** (0–1), **Niederschlag** (0–1, als Regen oder Schnee nach Temperatur), **Nebel** (0–1),
**Bodennässe** (0–1, steigt mit Regen, trocknet mit Sonne und Wind), **Schneedecke** (0–1).

- Temperatur: Jahresgang (Mitte Winter −2 °C, Mitte Sommer 22 °C an der Küste), Tagesgang (±5 °C), Höhe
  (−0,65 °C je 100 m), Küste dämpft die Ausschläge, Wolken dämpfen den Tagesgang, Niederschlag kühlt.
- Wetterlagen: eine Folge aus Abschnitten von 6–30 Spielstunden (klar, heiter, bewölkt, Regen, Gewitter/Sturm, Nebel),
  Wahrscheinlichkeiten nach Jahreszeit (Herbst Nebel und Sturm, Sommer Gewitter, Winter Schnee). Eine Lage zieht als
  Front mit dem Wind übers Land: Wer im Westen steht, sieht den Regen früher.
- Nebel morgens in Senken und am Wasser bei hoher Feuchte und wenig Wind.

## Verbraucher und Folgen (Stufe 1)

| Verbraucher | Wirkung |
|---|---|
| Shader (`eden_wind`, `eden_naesse`, `eden_schnee`) | Bäume und Gras wiegen mit dem Wind; Stein und Boden dunkeln nass |
| Licht und Himmel (`tageslicht.gd`) | Bewölkung dämpft Sonne und Schatten, der Himmel wird grau |
| Nebel (Umgebung) | Dichte nach Nebel und Regen |
| Regen und Schnee | Teilchen um die Kamera |
| Klang | Regen, Wind nach Stärke |
| Kampf | Muskete: Regen macht das Pulver feucht – Zündversager |
| Wachen und Gegner | Sichtweite sinkt bei Nebel, Regen und Nacht (Schleichen lohnt sich) |
| Bewegung | Schlamm auf Erdwegen bei Bodennässe: langsamer (Stufe 2) |
| Menschen | Unterstellen bei Regen, Mäntel bei Kälte (Stufe 2) |

## Schnittstelle (Autoload `Eden`)

- `zustand(ort: Vector3) -> Dictionary` – alle Werte oben an diesem Ort, jetzt
- `wind(ort) -> Vector3`, `temperatur(ort)`, `regen(ort)`, `nebel(ort)`, `naesse(ort)`
- `sichtfaktor(ort) -> float` – 1 klar am Tag, kleiner bei Nebel, Regen, Nacht
- `jahreszeit() -> StringName`, `jahresanteil() -> float`
- `lage_name() -> String` – „Landregen“, „Sturm aus West“ …
- Signal `lage_gewechselt(name)`
- `erzwinge(lage, stunden)` – für Quests und Tests

## Stufe 2: Vegetation, Schlamm, Schnee unter freiem Himmel (28.11.2026)

**Vegetation** (`vegetation_bei(ort, minuten)` im Kern, C++ und GDScript gleich):

| Wert | Bedeutung | Verlauf (Tal) |
|---|---|---|
| `laub` | Laub sommergrüner Bäume und Büsche (0 kahl) | Austrieb Lenzing bis Ostermond, Laubfall Gilbhart bis Nebelung |
| `frisch` | junges, helles Frühlingsgrün | Ostermond bis Wonnemond |
| `faerbung` | Herbstfärbung | Scheiding bis Gilbhart |
| `gras` | 0 braun oder verdorrt, 1 saftig | Winter braun; im Hochsommer bei Trockenheit welk |
| `schnee` | Schnee auf Zweigen und Halmen | nach Schneedecke und Schneefall |

Austrieb und Herbst verschieben sich mit der Höhe (0,8 % des Jahres je 100 m: oben später grün, früher bunt) und von
Jahr zu Jahr um bis zu ±1,5 %. Spielbeginn (1. Ostermond): junges Laub zu knapp 90 %.

**Darstellung**: globale Shaderwerte `eden_pflanzen` (laub, frisch, faerbung, gras) und `eden_zweigschnee`.
- Bäume aus Modellen (`baum.gdshader`, Parameter `sommergruen` für Laubbäume und Büsche): Blattbüschel färben sich
  einzeln gelb, orange oder rotbraun und fallen einzeln ab; Nadelbäume behalten ihr Grün. Schnee auf den Oberseiten.
- Gras und einfache Bäume (`bewuchs.gdshader`, Parameter `art`): strohfarben im Winter und in der Dürre, versinkt in
  der Schneedecke. Geländegras (`gelaende_material.gdshaderinc`) ebenso.

**Dachkarte** (`szenen/eden/eden_dachkarte.gd`, Shaderteil `szenen/eden/eden_dach.gdshaderinc`): Für jeden halben
Meter im Umkreis von 40 m die Höhe der obersten festen Fläche (Strahl von oben, Figuren zählen nicht). Schnee und Nässe
nur, wo eine Fläche selbst die oberste ist: Innenräume, Gewölbe und überdachte Gänge bleiben trocken, obwohl Böden und
Mauern dasselbe Material haben wie draußen; am Fuß hoher Mauern bleibt ein schmaler Streifen frei. Ringspeicher: Beim
Gehen werden nur neue Streifen abgetastet (höchstens 200 Strahlen je Bild); die Karte arbeitet nur bei Nässe oder
Schnee. Verbraucher: Stein (`stein.gdshader`: Mauern, Pflaster, Böden), Dächer (`dach.gdshader`, neu, ersetzt das
Standardmaterial von `dach.tres` und `dach_schiefer.tres` bei gleichem Aussehen; Schnee bleibt auf steilen Dächern
nur in Flecken), Gelände.

**Schlamm**: Erdwege werden bei anhaltender Nässe dunkel und speckig; `Eden.boden_faktor(untergrund, ort)` bremst
auf Erde bis 22 %, auf Gras bis 7 %, tiefer Schnee zusätzlich bis 15–20 %. Der Spieler nutzt das (`spieler.gd`).

Offen für spätere Stufen: Felder (Saat, Reife, Ernte, mit CIVITAS), Menschen und Tiere reagieren aufs Wetter (ANIMA),
Fußspuren im Schnee, Pfützen, gefrorene Gewässer.

## Messpunkte

Rechenzeit je Bild (Ziel Stufe 1 unter 0,2 ms), Teilchen im Bild, Bildrate mit Regen gegen ohne (Episch und Hoch).
