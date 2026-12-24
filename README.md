# Rekentrein

Een 3D-rekenspel voor groep 5. Als machinist rijd je met een NS-trein over het echte Nederlandse spoornet. Kies een les, een vertrek- en eindstation en Intercity of Sprinter. Elk sein gaat op groen met een goede som. De sommen volgen de onderwerpen van blok 1 van groep 5: tientallen, aanvullen, rijgen, keersommen, klokkijken, getallen tot 1000 en rekenpuzzels.

Er zijn twee manieren van spelen. **Met sommen**: een sein gaat op groen na een goede som. **Als machinist**: geen sommen, wel het echte werk: wachten op het vertreksein, deuren, snelheidsborden (geel = straks langzamer, wit = vanaf hier), gele en rode seinen, toeteren voor de overweg, op de stopplaats stoppen en op tijd binnenkomen. Drie niveaus en een rang die groeit met je sterren. Borden en seinen zijn vereenvoudigd.

Spelen: https://hakdalton.github.io/rekentrein/ (voeg `?naam=Jouwnaam` toe aan de link, dan noemt het spel je bij je naam).

## Hoe het werkt
- Alles staat in `index.html` (Three.js 0.160 via jsDelivr). Voortgang blijft in de browser.
- Spoornet: `data/netwerk.json`, gemaakt met `python3 tools/haal_spoor.py` en `python3 tools/bouw_netwerk.py`, daarna als `<script id="netwerk">` in `index.html` gezet.
- Routes: kortste pad over de sporen, zonder scherpe bochten op wissels; kopmaken alleen op een station. Test: `node tests/routes.mjs`.
- Beeld: fototexturen en omgevingslicht uit `beeld/` (telefoon: `beeld/klein/`), gemaakt met `tools/beeld_*.py`. Bomen, gras, ballast, mensen en dieren zijn eigen renders uit Blender. Lukt het laden niet, dan valt het spel terug op de getekende versie (`?foto=uit`). `?licht=laag` toont de telefoonversie op een computer.
- Grote stations: `extraKanten()` kijkt in het spoornet aan welke kant meer sporen liggen, `bouwExtraSporen()` legt daar sporen, een perron en stilstaande treinen neer. Gebouwen die flink door het spoor lopen, vallen weg.
- Licht: volgt de klok (helder of bewolkt overdag, avondlicht vanaf 17 uur, nacht vanaf 21 uur). Zelf kiezen kan met `?weer=helder`, `bewolkt`, `avond` of `nacht`.
- Uit- en instappen: bij deuren open lopen reizigers de trein uit en in (`reizWacht`, `reizOpen`, `reizUpdate`), de camera gaat dan naar het perron. In de machinistenrit doe je daarna zelf de deuren dicht, na het vertreksein.
- Niveau Echt (machinistenrit, vierde niveau): de hendel geeft kracht in procenten (trekken, uitrollen, remmen, snelrem) in plaats van een snelheid. ATB zoals echt: lamp geel, 6, 8, 13 of groen, gongslag bij een wissel, bel bij te hard, binnen 2,5 s remmen (R30 of meer), anders snelremming tot stilstand en daarna ATB ontgrendelen. Code: `echt()`, `zetKracht`, `atbEcht`. Achtergrond in `onderzoek-cabine.md`.
- Startscherm: een tik past de reis meteen aan, de 3D-wereld wordt 0,2 s later in een keer opgebouwd (`wereldLater`, `bouwWereld`). Een aangetikte suggestie bij Van of Naar werkt direct.
- Geluid: alles komt uit code (Web Audio), geen geluidsbestanden. `geluidUpdate()` volgt elke beeldstap de snelheid, trein, camera en omgeving. Proefopname zonder luidspreker: `tests/geluid.js`.
- Pauze houdt de rit vast (knop of Escape): verder rijden of stoppen.
- Machinistenrit: `maakDienst()` verzint per rit borden, een rood sein en een overweg en rekent de rijtijd uit. Proefrijder: `tests/machinist.js`; schermbeelden: `tests/kijk.js`.
- Gebouwen rond de stations worden tijdens het rijden opgehaald uit de 3DBAG.

## Bronnen
- Spoor: © OpenStreetMap-bijdragers, ODbL
- Stations: Rijden de Treinen, CC BY 4.0
- Gebouwen: 3DBAG door 3DGI, CC BY 4.0
- Texturen en lucht: Poly Haven, CC0
- Mensfiguren: eigen renders met MPFB/MakeHuman, CC0

## Omgeving rond stations
Rond acht stations in en bij Den Haag en Zoetermeer staan de echte wegen, viaducten, trambanen en het water uit OpenStreetMap (© OpenStreetMap-bijdragers, ODbL), met rijdend verkeer. Ophalen: `python3 tools/haal_omgeving.py`, inbakken: `python3 tools/bak_omgeving.py`. Zoetermeer heeft de Nelson Mandelabrug, Den Haag Centraal de glazen hal. Voor de andere stations haalt het spel de omgeving per station op uit `data/omgeving/<CODE>.json` (`python3 tools/haal_omgeving.py --alle`). Haarlem heeft de boogkap, de wachtkamers en het stationsgebouw met torens, Haarlem Spaarnwoude de voetbrug met tuimasten.
