Übernimmt freie Modelle (CC0) von Quaternius ins Projekt: Menschen, Kleidung, Haare und Animationen.

Quellen (alle CC0 1.0, https://quaternius.com):
  - Universal Base Characters [Standard]     https://quaternius.itch.io/universal-base-characters
  - Modular Character Outfits - Fantasy      https://quaternius.itch.io/modular-character-outfits-fantasy
  - Universal Animation Library [Standard]   https://quaternius.itch.io/universal-animation-library

Die Pakete werden von Hand (oder per Skript) heruntergeladen und entpackt; dieses Skript bekommt die Ordner:
    python3 werkzeuge/modelle_uebernehmen.py <entpackte Figurenpakete>
Es kopiert nur, was das Spiel braucht, nach modelle/figuren, verkleinert die 4K-Texturen auf 1024 Pixel (Farbe und
ORM als JPEG, Normalen als PNG) und schreibt die Verweise in den glTF-Dateien um.

Die Tiere (früher ebenfalls von Quaternius) sind seit T1 realistische Modelle unter CC BY 4.0: Herkunft und
Übernahme in modelle/tiere/QUELLEN.md (werkzeuge/tiere_uebernehmen.py).
