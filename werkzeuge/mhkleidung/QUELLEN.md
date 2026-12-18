# MakeHuman-Kleidungsstücke (Community-Bestand)

Schnitte (.mhclo, .obj, .mhmat) und Normalkarten aus dem Bestand der MakeHuman-Community
(https://www.makehumancommunity.org/clothes.html). Lizenz laut Eintrag auf der Seite (die Kopfzeile "AGPL3" in den
.mhclo-Dateien setzt das Werkzeug MakeClothes von selbst). Seit 18.12.2026 tragen die meisten Stücke ihre eigenen
Farbbilder (werkzeuge/persona_kleidung.py, Stoff leer); nur wo die Vorlage ein unpassendes Druckmuster hat (Rock,
Schürzen, Hemd) backt werkzeuge/mensch_bauen.py Leinen, Wolle und Leder aus modelle/figuren/menschen/stoffe/ hinein.
Bilder auf höchstens 2048 Pixel verkleinert. tunika_kette/TUNIC_Orden.png ist TUNIC_Viking.png mit dem Ordenswappen
statt des Adlers (werkzeuge/wappen_tunika.py). kleid_lang/medievaldress.obj ohne die herabhängenden Ärmelzipfel
(werkzeuge/zipfel_schneiden.py; Original als medievaldress.obj.orig). Umgefärbt mit werkzeuge/umfaerben.py:
kleid_lang/kleid_braun.png (6e5644) und kleid_blau.png (4f5a68) aus medievaldress.png; in ihnen und in
kleid_lang/kleid_rot.png (aus medievaldress.png) ist der weiße Keil im Rock im Ton des Kleides eingefärbt
(werkzeuge/keil_faerben.py, Rechteck 0.33,0.44,0.43,1.0; er leuchtete beim Sitzen und Knien aus der Falte); pullover/pullover_wolle.png
(8a7f6c) aus shirt-knit.png, tunika_hell/tunika_borte.png (schwarze Streifen braun, 6a4e36, Modus dunkel); für die gehobenen Männer
(18.12.2026) mantel_lang/mantel_blau.png (2e3a4e) und mantel_braun.png (4a3626) aus coat.png sowie
mantel_offen/mantel_schwarz.png (26231f, Strick weichgezeichnet) aus F_Cardigan_Long_Open_Front.png (Modus alle);
Bilder auf 2048 verkleinert, Glanz- und Normalenbild der Jacke entfernt.

| Ordner | Stück | Urheber | Lizenz | Quelle |
|---|---|---|---|---|
| hemd |  19th century rural people shirt | javherre | CC0 | https://www.makehumancommunity.org/node/1774 |
| hose | Wool Pants | MargaretToigo | CC0 | https://www.makehumancommunity.org/node/1194 |
| schuhe_m | Men's Loafers | MargaretToigo | CC0 | https://www.makehumancommunity.org/node/1732 |
| rock | Long Full Skirt | MargaretToigo | CC0 | https://www.makehumancommunity.org/node/1727 |
| schuerze_w | Ladies Apron1 by Elv | Elvaerwyn | CC-BY | https://www.makehumancommunity.org/node/1446 |
| schuerze_m | Elvs Mens Apron1 | Elvaerwyn | CC-BY | https://www.makehumancommunity.org/node/2542 |
| kutte | Monk's robe | Donitz | CC0 | https://www.makehumancommunity.org/node/3238 |
| kapuze | Monk's robe hood | Donitz | CC0 | https://www.makehumancommunity.org/node/3235 |
| tunika_kette | Viking Tunic | rehmanpolanski | CC0 | asset_packs/suits02 (files2.makehumancommunity.org) |
| hose_wickel | Viking Pants | rehmanpolanski | CC0 | asset_packs/suits02 (files2.makehumancommunity.org) |
| stiefel_wickel | Viking Boots | rehmanpolanski | CC0 | asset_packs/suits02 (files2.makehumancommunity.org) |
| kittel_stick | Elvs Male Boho Top1 | Elvaerwyn | CC-BY | asset_packs/shirts02 (files2.makehumancommunity.org) |
| stiefel_kurz_m | Ankle Boots Male | MargaretToigo | CC0 | asset_packs/shoes01 (files2.makehumancommunity.org) |
| stiefel_stulpe | Male Boots | culturalibre | CC0 | asset_packs/shoes01 (files2.makehumancommunity.org) |
| kleid_lang | Medieval Dress | punkduck | CC-BY | asset_packs/dress03 (files2.makehumancommunity.org) |
| stiefel_w | Medieval Boots | punkduck | CC-BY | asset_packs/shoes03 (files2.makehumancommunity.org) |
| tunika_hell | Mycenaean Tunic | wdg | CC0 | asset_packs/dress01 (files2.makehumancommunity.org) |
| pullover | Fisherman Sweater | MargaretToigo | CC0 | asset_packs/shirts01 (files2.makehumancommunity.org) |
| mantel_lang | Winter Coat | punkduck | CC BY 3.0 | asset_packs/dress03 (files2.makehumancommunity.org) |
| mantel_offen | Cardigan Long Open Front | mindfront | CC BY 4.0 | asset_packs/shirts02 (files2.makehumancommunity.org) |
