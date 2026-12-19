# Arbeitsregeln für dieses Projekt

- **Vision**: `docs/00-vision.md` ist der langfristige Maßstab (realistisch, historisch plausibel, funktional; keine
  Fantasy-Übertreibung, keine Abkürzungen mit technischen Schulden, Optik nicht ohne Not verschlechtern). Vor größeren
  Entscheidungen lesen.
- **Sprache**: Antworten, Kommentare, Bezeichner und Dokumentation auf Deutsch.
- **Ablauf**: Arbeit auf dem Zweig `spiel-ausbau`, in Blöcken (z. B. Kleidung, Tiere, Karte und Burgen). Während
  eines Blocks nur die betroffenen Testreihen und Probebilder; Zwischenstände auf `spiel-ausbau` committen und pushen.
  Am Ende eines Blocks alle Testreihen (`tests/test_*.gd`, headless, parallel erlaubt) laufen lassen, Fehler
  untersuchen und beheben; erst wenn alles grün ist, per Fast-forward nach `main` und pushen. Danach visuelle Prüfung
  durch den Entwickler.
- **Bauskripte**: Regionen entstehen aus `werkzeuge/bau/region_*.py` (nicht die `.tscn` von Hand ändern). Nach
  Codeänderungen an Bauten den Baucache füllen (`werkzeuge/baucache_fuellen.gd`).
- **Assets**: nur kostenlose Inhalte, deren Lizenz die Nutzung im Spiel erlaubt (auch bei Verkauf): CC0, freie
  Lizenzen, kostenlose Epic-/Fab-Inhalte (z. B. MetaHuman, Fab-Standardlizenz). Quelle und Lizenz in der jeweiligen
  `QUELLEN.md`. Nicht weitergebbare Inhalte nie ins Repository.
- **C++-Module**: Repository `custodum-engine` (GDExtension, früher `sorrowland-module`), modular und nicht fest an dieses Spiel gebunden;
  gebaut mit `werkzeuge/bauen.sh <Spielordner>`.
- **Mängel und Stand**: `docs/maengel-drachenstein.md` fortschreiben.
