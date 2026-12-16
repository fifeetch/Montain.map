# Projet Savoie – consignes pour Claude

## Contexte

- L'utilisateur s'appelle Fi. Il n'est pas développeur : explique chaque étape simplement, en français, sans montrer de code sauf s'il le demande.
- Le projet est une carte interactive du ski en Savoie (73), Haute-Savoie (74) et Isère (38) : stations, plans des pistes, villes de plus de 5 000 habitants, grands axes routiers, lacs, points personnels, relief réel en 2D (estompage) et en 3D.
- Page statique HTML/CSS/JavaScript, sans build ni framework. Elle doit continuer à s'ouvrir par un simple double-clic sur `index.html`, sans Internet (tout est embarqué, three.js compris).

## Structure

- `index.html` : style, interface, carte SVG (2D), vue three.js r128 (3D), calques, recherche, fiches, ajout de points (localStorage `savoie-points`, à ne jamais perdre).
- `data.js` : départements, stations `S`, villes `V`, routes `AU`/`RO`, lacs `LK`, régions voisines `RG`, sommets `SOM`. Projection équirectangulaire `PROJ` : x = (lon − lon0)·cos(45,5°)·SX, y = (lat0 − lat)·SX, largeur 1000 unités (1 unité ≈ 207 m).
- `relief.js` : `RELIEF` (grille 512×524 sur toute la zone, AWS Terrain Tiles zoom 10) et `RELIEF_FINE` (grilles fines par domaine, ici 3 Vallées 320×394 au zoom 12). Altitudes en mètres, Uint16 little-endian en base64. Régénérer avec `outils/telecharger_relief.py` puis `outils/relief.py`.
- `pistes-<domaine>.js` : un fichier par domaine skiable, qui ajoute un objet à `window.DOMAINES` (nom, stations reliées, bbox, pistes, remontées). Format décrit en tête de `pistes-3vallees.js`. Généré depuis un export OpenSkiMap avec `outils/pistes.py`.
- `lib/` : three.js r128 et OrbitControls (licence MIT), chargés à la demande quand on passe en 3D (cdnjs en secours).

## Style « Nuit alpine » (validé par Fi)

- Accent bleu glacier `--acc` (clair #2563c9 / sombre #6aa8ff, texte `--acc-ink`), plus de jaune. Bandeau #102a43 / #07111b. Palette complète dans les variables CSS de `:root` (mode clair et sombre via `light-dark()`).
- Couleurs des stations : petite `--p`, moyenne `--m`, grande `--g`. Titres Barlow Condensed 700, texte Barlow. Rayons de 14 px, boutons flottants en pilule.

## Interface (chantier 1)

- En-tête : titre + recherche (stations, villes, mes points, domaines) avec suggestions.
- (V1.1) L'ancienne barre Carte / Stations / Mes points et le panneau `#side` (liste « 73 stations ») sont masqués : une seule barre `nav.hbar` (Accueil · Favoris · Explorer · Carte) partout, « Mes points » est dans l'écran Favoris.
- Bouton « Calques » : interrupteurs `st pi vi au ro la mi re` (sauvegardés sous `savoie-lays`). Bouton 2D/3D. Fiches en panneau bas (`openSheet`), fermées en glissant. Aide en 3 bulles à la première visite (`savoie-aide-vue`).

## Plans des pistes (chantier 2)

- Couleurs françaises (vert, bleu, rouge, noir), pointillé orange pour hors-piste/itinéraire, pointillé gris pour les liaisons ; remontées en trait fin noir avec badge TS/TC/TP/TK visible en zoom fort.
- Toucher une piste ou une remontée ouvre sa fiche. Bouton « Plan des pistes » sur la fiche des stations listées dans `stations` du domaine. Légende repliée par défaut (petit bouton « Légende »), se referme en touchant ailleurs. Mention « © contributeurs OpenStreetMap, OpenSkiMap ».
- Ajouter un domaine : exporter runs/lifts d'OpenSkiMap sur la zone (un fichier GeoJSON avec `properties._layer`), lancer `outils/pistes.py` avec l'identifiant OpenSkiMap du domaine, ajouter une ligne `<script src="pistes-xxx.js">` dans `index.html`. Pour que les pistes collent au relief en 3D, ajouter aussi une grille fine dans `RELIEF_FINE`.
- Domaines intégrés : 3 Vallées, Les 7 Laux, Les Sybelles, Paradiski, Tignes – Val d'Isère (id `tignes`) (14 déc. 2026). Grille de relief fine d'un nouveau domaine : `python3 outils/domaine_relief.py "<nom>" lon0 lon1 lat0 lat1`, puis `outils/plan.py <id>`. `--skiarea` de pistes.py accepte plusieurs identifiants séparés par des virgules.
- Remontées : pictogrammes par type (`LICO`, symboles `ic-l-*` : ts, tc, tp, tk, tapis, fn), trait différent par type (`.lv-<type>`), terminus en points, nom à côté du picto en zoom fort ; en 3D, sprites pictogrammes. Pistes : liseré clair sous les tracés (un seul chemin `.pcase` par domaine).
- Points utiles (`poi` dans pistes-<id>.js, option `--poi` de pistes.py, catégories `PCAT` : restaurant, bar, toilettes, secours, parking, forfaits, école de ski, location, informations, points de vue, abris) : calque `sv` + filtres par catégorie dans Calques (`savoie-poi`), fiche avec horaires/téléphone/site. Données du 7 Laux et Sybelles seulement pour l'instant.
- Bouton « Me localiser » (`#bLoc`) : GPS du navigateur (watchPosition), point bleu + cercle de précision en 2D, sprite en 3D. Ne marche qu'en https (ou localhost) : message clair sinon.
- Ne jamais utiliser les plans officiels dessinés par les stations (protégés).
- Réseau : depuis l'environnement cloud, Overpass bannit nos adresses ; OpenSkiMap (tiles.openskimap.org) fonctionne s'il est autorisé.

## Saisons, noms des pistes et sommets (déc. 2026)

- Choix Hiver / Été dans le panneau Calques (`savoie-saison` ; avant : bouton en haut à gauche de la carte). `SEASON` lie des calques à une saison : hiver = pistes + remontées (`pi`) et noms des pistes (`pn`) ; été = randonnée (`ra`) et refuges (`rf`). `LV(k)` dit si un calque est visible. Neige : dès ~1 500 m en hiver, ~2 950 m en été (glaciers).
- Noms des pistes : un par nom et couleur (le plus long tronçon), visibles en 2D en zoom fort, en 3D de près. Sommets (`so`) : `SOM` dans data.js, affichés selon le zoom.
- Fi veut les randos, sommets OSM et refuges sur la Savoie (73) seulement pour commencer.
- `rando-savoie.js` (`window.RANDO`) : itinéraires balisés `it` (rando/VTT, GR/GRP/PR), sentiers `ch` (difficulté T1–T6 d'après sac_scale), sommets `som`, refuges `ref`. Généré par `outils/rando.py` depuis les GeoJSON OSM de /mnt/project-files/osm/ (extrait Geofabrik).
- Sentiers en 2D : découpés en cases de 20 unités, créés seulement quand la case est à l'écran et que l'on zoome (itinéraires dès u<0,35, sentiers dès u<0,12). Traits en `vector-effect:non-scaling-stroke` (pas de réécriture CSS au zoom, pour la fluidité). Toucher un sentier : recherche tolérante autour du doigt. En 3D : un seul objet de lignes par couleur.
- Sommets : `PEAKS` = `SOM` (grands, toujours en avant) + sommets OSM (les doublons à moins de 600 m sont retirés), affichés selon altitude et zoom.

## Routes et cols (déc. 2026)

- `routes-osm.js` (`window.ROUTES`) : `au` autoroutes, `rn` nationales et grands axes (trunk/primary), `ro` départementales (secondary), `cols` = cols routiers (à moins de 150 m d'une de ces routes). Généré par `outils/routes.py`. Si le fichier manque, la carte reprend les tracés simplifiés `AU`/`RO` de data.js.
- Calques : `au` Autoroutes, `rn` Routes nationales, `ro` Départementales (masquées en vue très large), `co` Cols. Traits en `non-scaling-stroke`, cartouches de numéros mis à l'échelle seulement quand le zoom change.

## Mode « Plan des pistes » d'un domaine (déc. 2026)

- `index.html?plan=<id>` ou fichier autonome `plan-<id>.html` (variable `window.PLAN_MODE`) : en-tête « Plan des pistes », sans panneau latéral ni bouton saison, déplacement limité au domaine, recherche des pistes et remontées, stations du domaine seulement. En 3D (`PLAN3`) : seulement les grilles fines du domaine, rien d'autre autour, caméra bornée.
- `outils/plan.py <id>` fabrique `plan-<id>.html` (un seul fichier, tout embarqué : données, relief, routes, three.js), `plan-<id>.webmanifest`, et utilise `icone-plan.png` + `sw.js` (copie hors ligne quand le site est servi en https, ex. GitHub Pages). **À relancer après chaque changement d'index.html ou des données.**
- Fiche station : bouton « Plan seul, à garder sur le téléphone » qui ouvre `plan-<id>.html`.

## Relief haute définition (déc. 2026)

- `relief-hd.js` (`RELIEF_HD` toute la zone 2048×2096 ≈ 100 m, `RELIEF_HD_FINE` 3 Vallées ≈ 26 m) : estompage multidirectionnel (JPEG), altitude (PNG, ×20 m) et pente (JPEG). Généré par `outils/relief_hd.py` (tuiles AWS zoom 11 et 13).
- `hdCanvas` colore chaque pixel avec une table (altitude × pente, selon la saison : prés, forêt, alpages, roche, neige/glaciers ; roche sur les pentes raides), multipliée par l'estompage. En 2D : image sous le masque des départements (assombrie en mode sombre). En 3D : texture plaquée (MeshBasicMaterial, ombre « cuite »), masque des départements intégré. Sans relief-hd.js, retour à l'ancien estompage et aux couleurs par sommet.
- La grille fine 3 Vallées de relief.js couvre maintenant 6,42–6,76 / 45,49–45,18 (Orelle compris).

## Relief 3D (chantier 3)

- Maillage construit depuis la grille (la grille fine des 3 Vallées remplace la grande grille dans sa zone, bords fondus sur 12 cellules), exagération ×1,5, couleurs selon l'altitude et la pente (vert, roche, neige au-dessus d'environ 2 400–2 700 m), lumière du nord-ouest. Hors des 3 départements, le terrain est estompé (masque dessiné depuis les contours).
- Stations, villes, sommets et mes points : étiquettes (sprites) posées à l'altitude lue dans la grille (`elevAt`), noms affichés selon la distance. Routes en rubans posés sur le relief, pistes et remontées en traits.
- Rendu seulement quand la vue bouge (économie de batterie). Navigation façon carte : un doigt ou clic gauche = se déplacer ; deux doigts = zoom + rotation ; clic droit = tourner ; molette = zoom. Petit rappel des gestes affiché aux 3 premiers passages en 3D (`savoie-aide-3d`).

## Vérifications

- Les chiffres des stations (altitudes, km) sont approximatifs et marqués « ≈ ».
- Les tracés routiers viennent d'OpenStreetMap (routes-osm.js), simplifiés à ~20 m.
- Tester en 390×780 et 1366×820, en clair et en sombre, sans erreur console, avant de livrer.

## Version 1.1 (déc. 2026) : choix validés par Fi

- Périmètre : ski uniquement (été / randonnée mis de côté, juste chargés à la demande).
- Chantiers : 1) chargement progressif des calques + cache ; 2) écran d'accueil ; 3) vue station « plan des pistes » (vue de face depuis la vallée, esprit plans papier Courchevel / 3 Vallées, sans les copier) + noms des sommets ; 4) état des pistes en direct.
- **Accueil : variante D « L'aube sur tes stations »** (maquettes : artifact « Montain.map – Accueil, 3 variantes », page Série 2). Fi a rejeté le style appli standard : ambiance immersive.
  - Haut : panorama des crêtes de Savoie à l'aube, calculé depuis le relief réel (couches de crêtes, de la nuit au rose), sommets nommés comme une table d'orientation (MAJUSCULES étroites + altitude, trait vertical).
  - Titre « Où skies-tu aujourd'hui ? », puis « Mes stations » (cartes avec le panorama propre à chaque station), puis carte « La carte » (relief aux couleurs de l'aube) qui ouvre la carte.
  - Palette accueil : nuit #171d33, nuit 2 #222a48, mauve texte #c9b3c4, rose #f0c9c0, neige #fbf7f4, or #ffc46b (texte #171d33 dessus). Police Archivo (axe largeur : 112–115 % titres, 75 % étiquettes de sommets).
- Panoramas : `outils/panorama.py` (tuiles terrarium z11, rendu « voxel », lignes de crête par tranche de distance) puis `outils/panorama_affiche.py` (SVG en couches, palettes `aube` et `jour`, ~20 Ko). Vues : savoie, 3vallees, 7laux, sybelles.
- État des pistes : API SkiRadar (https://api.skiradar.fr/api/v1/geo-feed?niche=montagne, gratuite, CORS ouvert, 30 req/min, attribution « skiradar.fr »). Donne des COMPTEURS par station (`neige.pistesOuvertes/pistesTotal`, `remonteesOuvertes/Total`, par couleur, `releveLe`), pas l'état piste par piste. Le détail par piste vient des bulletins Lumiplan (non ouverts).

## Chargement progressif (V1.1, chantier 1 fait)

- Au démarrage, seuls `data.js` et les `pistes-*.js` (≈ 230 Ko) sont chargés : la carte s'affiche tout de suite. Ensuite, un par un : `relief.js`, `sommets-savoie.js`, `routes-osm.js`, `relief-hd.js` ; `rando-savoie.js` seulement en été (`setSaison`).
- Code : `LAZY` (fichier, variable globale, nom affiché), `need(k)` (promesse, une seule fois), `lazyDone[k]` (redessine les calques concernés). Pastille `#prog` en bas à gauche pendant le chargement ; interrupteurs de calques « chargement… » (`swState`). La 3D attend `relief` + `hd`.
- `DV` (version des données) est ajouté aux adresses (`relief.js?v=1.1`) : **l'augmenter quand un gros fichier de données change**.
- `sommets-savoie.js` (`window.SOMMETS_OSM`) : sommets OSM sortis de rando-savoie.js (écrit par `outils/rando.py`).
- `sw.js` (site en https) : gros fichiers versionnés et `lib/` servis depuis la copie gardée puis mis à jour en arrière-plan ; le reste réseau d'abord. Changer `C` pour vider les anciennes copies.
- `outils/plan.py` embarque les fichiers de `LAZY` juste après data.js dans `plan-<id>.html`.
- Mesure (téléphone simulé, 4G 10 Mb/s, processeur ×4) : carte visible en 1,8 s (V1 : 12 s), relief 3,8 s, relief détaillé 10 s (surtout du calcul : piste d'amélioration).

## Écran d'accueil (V1.1, chantier 2 fait : variante D)

- `#home` (plein écran, au-dessus de tout) s'ouvre au lancement, sauf en mode plan (`PLAN`). Images dans `accueil/` : `savoie-aube.svg` (panorama du haut), `<id>-aube.svg` par domaine (cartes), `carte-nuit.jpg` (carte « La carte »).
- Étiquettes de sommets placées en % sur le panorama (positions tirées du JSON de `outils/panorama.py`).
- « Mes favoris » (`montain-favoris`, noms de stations ; anciennement « Mes stations ») : bouton « ☆ Garder dans mes favoris » sur la fiche station (ajouté à `stationActs`), « Gérer » pour retirer (×), carte « Ajouter une station » (ouvre la liste). Sans favori : « À découvrir » = les 3 domaines (ouvre le menu du domaine).
- Bouton maison dans l'en-tête (`#bHome`) ; bouton retour du téléphone = retour à l'accueil (`history.pushState` en quittant l'accueil). L'aide de première visite démarre seulement une fois l'accueil fermé (`startHelp`).
- Sur grand écran : colonne de 520 px, panorama flouté en fond.

## Navigation et état des pistes (V1.1, déc. 2026)

- Fi a gardé l'accueil D et voulu une barre en bas : **Accueil · Favoris · Explorer · Carte** (`nav.hbar`, boutons `data-go`). Maquettes : artifact « Montain.map – Accueil », page Série 3.
- Écrans dans `#home` (`.hv`) : `hvHome`, `hvFav` (favoris + état du jour), `hvExp` (recherche, filtres 73/74/38, domaines avec plan, liste par massif), `hvDom` (menu d'un domaine : « Voir le plan » 2D / 3D / « Plan illustré · Bientôt », stations du domaine triées par taille), `hvSta` (fiche : boutons « Plan centré ici » / « En 3D », bloc « Aujourd'hui » avec barres par couleur, neige, heure du relevé, forfait).
- Toucher une station ou un domaine ouvre son menu, plus la carte. Routeur `showV({v:home|fav|exp|dom|sta|carte})`, historique du navigateur (`pushState`, bouton retour du téléphone).
- SkiRadar : `srLoad()` lit `SR_URL&limit=1000` (sinon l'API ne renvoie que 200 stations sur 315), cache `montain-etat` (15 min). Correspondance par nom normalisé (`norm`) + `SR_ALIAS` (« Les 7 Laux » → « Prapoutel »). Sans chiffre : « pas de relevé », jamais de chiffre inventé. Mention « skiradar.fr » obligatoire.

## 3D par zone et interface unique (V1.1, déc. 2026)

- Fi : la 3D ouverte depuis une station ou un domaine ne doit charger que cette zone, pas toutes les Alpes.
- `zones/<id>.js` (`window.ZONES[id]` = `{nom, grid, hd}`) : grille ~80 m + relief détaillé ~30 m. Un fichier par domaine avec plan (repris de relief.js / relief-hd.js) et par station hors domaine (carré de rayon 4 à 9 km selon les km de pistes). Fabriqués par `TUILES=<cache> python3 outils/zones.py [noms…]` ; nom de fichier = `slug()` du nom de station (même règle en Python et en JS).
- `go3d(on, zid)` : avec une zone, charge seulement three.js + `zones/<id>.js` (7 Laux 2,3 s, Aussois 1,8 s en 4G simulée), `ZONE`, `PLAN3` (avec `tex` et `bbox`). Sans zone : toutes les Alpes comme avant. `kill3d()` remplace la scène quand on change de zone. Depuis la carte 2D, `autoZone()` choisit la station sélectionnée ou la plus proche si on est zoomé (vb.w ≤ 160).
- Les gros fichiers (relief, routes, relief-hd) ne se chargent plus au lancement : `startLazy()` quand la carte 2D s'ouvre (pas pendant les menus ni la 3D d'une zone). En mode plan : tout de suite.
- Routeur des menus renommé `nav()` (il entrait en conflit avec `showV(i)`, la fiche d'une ville). `goTo(k,i,1)` : depuis un menu, pas d'ancienne fiche et zoom serré.
- Habillage nuit / or (palette de l'accueil, titres Archivo) sur l'en-tête « Montain.map », les boutons de la carte, les fiches et les menus (variables CSS redéfinies sur ces éléments).

## Plan illustré (V1.1, chantier 3, déc. 2026)

- Fi a validé la maquette des 7 Laux : montagne vue de face « d'avion », esprit plans papier (sans copier les plans officiels). Fi a demandé que rien ne soit caché derrière la crête : vue plongeante (`plongee=33`, `cap=170`), 100 % des pistes visibles.
- `outils/plan_illustre.py <id> <osm.json>` (tuiles terrarium z11/z13/z14 dans `TUILES`, extrait OSM : lieux, sommets, eau, forêts, routes, bâtiments) écrit `plans/<id>-illustre.jpg`, `.json` et `.js` (`window.ILLU_DATA[id]`, lu par l'appli même ouverte par double-clic). Affiche la part de pistes visibles : viser 100 %.
- `illustre.js` (chargé à la demande) : `Illu.open(id,{nom,sous,etat,onBack,on2d,on3d})`, déplacement / zoom / pincement, pistes et remontées en SVG, étiquettes sans chevauchement (villages hors écran épinglés au bord avec une flèche), fiche d'une piste ou remontée. Classes préfixées (`ichip`, `isheet`, `ikv`…) pour ne pas hériter des styles de l'appli.
- Appli : `ILLU=["7laux"]` ; routeur `nav({v:"illu",d})` ; bouton or « Plan des pistes » dans le menu du domaine et sur la fiche station, puis « Vue du dessus » (ancienne 2D) et « En 3D ». Le sélecteur Illustré / 2D / 3D du plan mène aux autres vues ; retour = menu précédent.
- Ajouter un domaine : extraire l'OSM de la zone, ajouter sa vue dans `VUES` de plan_illustre.py, lancer l'outil, ajouter l'id dans `ILLU`.
- (14 déc. soir) Lien « Plan interactif » des 7 Laux retiré : la page skipass.les7laux.com/fr/plan-interactif renvoie une erreur (constaté par Fi).
- Rubrique « Plan officiel de la station » (`PLAN_OFF`, `offBlock`) sur la fiche station et le menu du domaine : liens vers la page du plan sur le site de la station (nouvel onglet). Fi voulait afficher les plans officiels téléchargeables : on ne les copie pas (droits des stations), on y renvoie. Pour les intégrer un jour, il faudra l'accord écrit de la station.
- Plan officiel de toutes les stations (`offLinks`) : `PLAN_OFF` (7 Laux, Sybelles, 3 Vallées) + PDF SkiRadar de la station ; sinon `planPistes` SkiRadar de la station (page + PDF avec son poids), sinon celui d'une autre station du même domaine SkiRadar (`SR.dp`, « Plan du domaine … »), sinon le site officiel (`siteOfficiel`). Cache SkiRadar versionné (`SR.v=2`).

## 2D par zone et points utiles des 3 Vallées (déc. 2026)

- Fi : depuis une station, la 2D chargeait toutes les Alpes (lent). Maintenant « Vue du dessus » / « Plan centré ici » ouvre `nav({v:"carte",z:<id>})` → `zone2d(id)` : seulement `zones/<id>.js` (relief de la zone, `HDS=[z.hd]`), `sommets` et `routes`. Dézoom limité à la zone (`Z2.bbox`, ×1,15). Bouton « Voir toute la carte » (`#bAll`, ou ⤢) → `leaveZ2()` charge la carte complète. La barre « Carte » ouvre toujours la carte complète. Revenir de la 3D d'une zone en 2D reste dans la zone.
- `avail("re")` vrai dès que `hdOK` (relief de zone sans relief.js).
- Points utiles des 3 Vallées : `outils/poi_osm.py <savoie.osm.pbf> lon0,lat0,lon1,lat1 <sortie.json>` (extrait download.openstreetmap.fr), puis gardés à moins de 200 m des pistes/remontées (400 m pour les services). 509 points dont 225 restaurants. Avant, le filtre « Restos & bars » ne montrait rien sur les 3 Vallées faute de données.

## Enneigement, météo et webcams sur la fiche station (déc. 2026)

- Fi veut des données venues d'API, comme SkiRadar. Blocs `meteoBlocks(i)` + `fillMeteo(i)` dans `hvSta` :
  - **Enneigement** : hauteurs bas / haut déclarées par la station (SkiRadar `neige.basCm/hautCm`, source ANMSM). Sinon, estimation Open-Meteo (`snow_depth`) marquée « ≈ » et « estimation, pas une mesure ».
  - **Météo** : API Open-Meteo (gratuite, sans clé, CORS), deux points (altitude basse et haute de la station, `altsOf`), conditions actuelles + 4 jours (temps, min/max, neige fraîche). Cache `montain-meteo` 30 min. Inaccessible depuis l'environnement cloud : testée avec une réponse simulée.
  - **Bulletin d'avalanche** : lien Météo-France. L'API officielle (DonneesPubliquesBRA, portail-api.meteofrance.fr) demande une clé.
  - **Webcams** : images en direct via l'API Windy Webcams v3 (`WINDY_KEY`, clé gratuite de Fi limitée au domaine github.io ; `fillWebcams(i)` : webcams à moins de 8 km, 6 max ; liens d'image valables 10 min, cache 8 min ; chaque image renvoie vers windy.com, obligatoire). Hors github.io (page d'essai Claude, double-clic), seulement le lien vers la page webcams officielle (`WEBCAMS`). Test : `window.WC_FORCE=1`.
- data.gouv.fr était inaccessible depuis l'environnement (tunnel coupé) le 14/12.

## Ski de fond (V1.1, déc. 2026)

- Fi a demandé les domaines de ski de fond, séparés de l'alpin dans le menu : Explorer a un sélecteur **Ski alpin | Ski de fond** (`expK`), la liste fond est classée par département puis par km.
- `outils/fond.py <ski_areas.geojson> <extraits .osm.pbf 73, 74, 38>` : domaines OpenSkiMap avec l'activité « nordic » (lieux FR-73/74/38), tracés OSM `piste:type=nordic` (noms des relations `route=piste`), rattachés au domaine qui les contient ou au plus proche (< 7 km). Couleurs comme pistes.py (novice verte, easy bleue, intermediate rouge, advanced noire). Écrit `fond-sites.js` (`FOND_SITES`, 59 domaines ≥ 3 km, chargé au démarrage, 20 Ko) et `fond.js` (`FOND_RUNS`, 2 557 tracés, 290 Ko, `LAZY.fond`, chargé en hiver avec la carte). Domaines sans nom : « Ski de fond de <commune> ».
- `zones/fond-<id>.js` : relief 2D/3D de chaque domaine (`TUILES=… python3 outils/zones.py --fond`).
- Appli : calque `fd` « Ski de fond » (hiver) : tracés en tirets couleur de difficulté (bleu-vert #0e7490 si inconnue), pastilles « F » des domaines ; toucher un tracé = fiche (couleur, longueur, technique) ; en 3D, traits en tirets et noms des domaines. Écran `hvFond` (`nav({v:"fond",f:id})`) : km par couleur, plus longs itinéraires, enneigement / météo / webcams (`fsS(f)` = fausse station pour `fillMeteo`/`fillWebcams`), site du domaine, station alpine voisine. Boutons « Voir les pistes » (2D de la zone) et « En 3D ». Fiche station alpine : bloc « Ski de fond à proximité » (`fondNear`, domaines dont `st` = la station).
- Pas d'état d'ouverture des pistes de fond (pas de données ouvertes). En mode plan (`plan-<id>.html`), le calque fond est masqué.

## Appli installable (PWA, déc. 2026)

- Fi veut installer l'appli sur son téléphone avec une icône. `manifest.webmanifest` (nom « Montain.map », plein écran, nuit #171d33) + `icones/` (icône dessinée par script : nuit, soleil or, crêtes mauve et nuit, piste or ; versions « masquées » avec marge pour Android, `apple-touch-icon.png` 180 px, `favicon-32.png`).
- Carte « Installer Montain.map » sur l'accueil (`#inst`) : Android / ordinateur = fenêtre d'installation du navigateur (`beforeinstallprompt`) ; iPhone = marche à suivre Safari (Partager → Sur l'écran d'accueil). Masquée si déjà installée, hors https ou « plus tard » (7 jours, `montain-install-plus-tard`).
- `sw.js` (cache `montain-map-v1.1b`) garde dès l'installation les fichiers de base (`BASE`) : l'appli s'ouvre sans réseau.
- APK : sur Android, Chrome fabrique lui-même une vraie appli (WebAPK) quand on installe. Un fichier .apk à part se fait avec PWABuilder (pwabuilder.com, à partir de l'adresse du site) ; non faisable depuis l'environnement cloud (outils Android non accessibles).
- `outils/plan.py` retire le manifeste et l'icône de l'appli dans les plans seuls (ils ont les leurs).
- Captures d'écran du manifeste (`icones/captures/`, 780×1688) : accueil, plan illustré, fiche fond. PWABuilder : 0 erreur.

## Fluidité de la carte 2D (déc. 2026, priorité de Fi)

- Mesure de départ (téléphone simulé, processeur ×4) : 37 000 éléments dans la page, gestes à ~9 images/s, blocages jusqu'à 1,3 s, bascule d'un calque 0,4–0,5 s.
- Gestes : pendant un glisser, un pincement, la molette ou une animation (`flyTo`), on déplace l'image déjà dessinée (`fast()` : transformation CSS sur `#map`) ; le vrai dessin (`set()`) se fait une fois à la fin. `rect()` est mis en cache (ResizeObserver) : plus de recalcul de mise en page à chaque mouvement.
- Un calque masqué ou hors écran ne doit PAS rester dans la page (même en `display:none` il coûte) : `cullKids(L,test)` garde tous les éléments en mémoire (`L._all`) et n'attache que ceux qui passent le test (à l'écran + zoom). Utilisé pour pistes (par domaine), ski de fond (par domaine nordique, `.fsite` + `data-bb`), sommets, points utiles, noms de pistes, cols, refuges. Un calque coupé dans « Calques » sort de la page (`L._off`). Tout constructeur qui refait `innerHTML` doit remettre `L._all=null`.
- Routes : un seul tracé par catégorie (au, rn, ro) au lieu d'un tracé par tronçon.
- Relief : masque des départements appliqué dans l'image (`bakeMask`) au lieu d'un masque SVG ; calcul des couleurs (`hdCanvasA`) et lecture des images (`prepHD`) découpés en petits morceaux avec des pauses.
- Résultat : ~3 500 éléments en vue d'ensemble, gestes à 60 images/s, redessin 50 ms, bascule de calque < 120 ms, plus long blocage au chargement ~0,37 s.

## Stabilité carte / 3D sur téléphone (déc. 2026)
- Zoom vers une station : pas d'agrandissement d'image > ×3 pendant un geste (fast() redessine), pas d'animation pour un saut de zoom > ×4, zoom menu 85 unités.
- 3D : autoZone() prend la zone 2D en cours (Z2), sinon sur téléphone (COARSE) la station la plus proche du centre (jamais tout le relief des Alpes, trop lourd) avec un message. Échec ou perte du contexte WebGL : message et retour propre en 2D.
- Erreurs JS affichées en toast « Erreur : … » pour que Fi puisse les signaler.
- Zone 2D seule : pas de fondu des bords (l'image est en JPEG, le fondu devenait un cadre noir) ; vue limitée à la zone (largeur gardée, marge haut/bas tolérée).
- Ski de fond : cadrage 2D/3D sur « cb » (cœur des pistes, 8–92 % de la longueur) calculé par outils/fond_cadrage.py à relancer après outils/fond.py ; caméra 3D reculée sur écran en hauteur.
- Sommets : noms qui se chevauchent masqués (on garde le plus haut).
- Barre du bas : réagit au doigt levé (tolérance 45 px de glissé), touch-action:none, retour visuel .prs.

## Correctif « Plan centré ici » / « En 3D » (14 déc. 2026, soir)
- Cause des pastilles géantes, de la vue « toute la Savoie » et du message « Cannot read properties of undefined (reading 'setAttribute') » : `set()` cherchait `.st,.mi` dans toute la page ; les icônes météo de la fiche station (`<span class="mi">`) étaient prises pour « Mes points » et faisaient planter le redessin (dès que la météo Open-Meteo répondait). Tous les sélecteurs de `set()` sont maintenant limités à la carte (`svg.querySelectorAll`). **Règle : dans le code de la carte, ne jamais chercher des éléments avec `document.querySelectorAll` par un nom de classe court** (les écrans de l'accueil réutilisent des noms).
- Filet : `fast()` programme un `set()` 400 ms après le dernier mouvement (l'image agrandie ne peut plus rester bloquée).
- 3D d'une zone : seules les pistes et remontées dont le milieu est dans la zone sont dessinées (avant, celles des Sybelles flottaient dans le vide au-dessus de Valloire).
- Test : simuler la réponse Open-Meteo (`context.route(/open-meteo/…)`), sinon le bug n'apparaît pas depuis l'environnement cloud.
- 3D d'une zone : seules les pistes / remontées dont le milieu est dans la zone sont dessinées ; le ski de fond est filtré avec `ZONE` (au premier dessin `three.zone` n'est pas encore posé : tous les tracés de fond des Alpes flottaient dans le vide).
- (14 déc. soir) Plan officiel en PDF refusé par le site (CORS, ex. les3vallees.com) : la fiche propose « 1. Télécharger le plan ↗ » puis « 2. Choisir le plan téléchargé » (`poPick` → `<input type=file>` → `poImport` : pdf.js → image gardée dans `montain-plans`, `fic:1`, puis visionneuse). Les adresses refusées sont retenues (`montain-plans-nocors`) pour afficher la marche à suivre tout de suite. Rien n'est copié sur Montain.map. Fi : le PDF téléchargé seul ne s'ouvrait pas sur son téléphone.
- (14 déc. soir) 3D plus rapide (Fi : 4–5 s pour ouvrir puis 4–5 s de gel). Mesure (téléphone simulé, processeur ×4, 3 Vallées) : `mkSprite` = 3,7 s (un canevas par étiquette, refait à chaque `build3d`, y compris hors zone) et deux gels de 2,2 s et 4,3 s après l'ouverture (`build3d` relancé à l'arrivée de sommets / fond). Corrigé : textures d'étiquettes gardées (`SPC`, `mkSpriteTex`, marque `_keep` non libérée), `out3(x,z)` saute les étiquettes hors zone avant de les dessiner, `build3d()` regroupé (80 ms, `build3dNow()` pour l'ouverture). Résultat : ouverture 3,9 → 3,0 s, plus aucun gel > 0,3 s ensuite. `pref3d(id)` précharge (link prefetch) three.js et `zones/<id>.js` à l'ouverture d'une fiche station / domaine.
- (14 déc. nuit) Plans officiels, suite :
  - Stations sans fichier de plan chez SkiRadar (Sybelles…) : la fiche propose « Ouvrir le site de la station ↗ » puis « Choisir le plan téléchargé ». Le plan est gardé sous la clé `local:<id du domaine>` (`locKey`), partagé par toutes les stations du domaine (`planOf` → `loc:1`).
  - Lien cassé chez la station (ex. image flaine.com) : `imgOk` vérifie qu'une image se charge avant de la garder (une réponse « opaque » d'un autre site peut être une page 404) ; erreur `dead` → mêmes 2 gestes via la page du site. La visionneuse supprime une copie opaque illisible.
  - Correspondance des noms avec SkiRadar : `srOf` ignore l'article (« L'Alpe d'Huez » = « Alpe d'Huez ») + `SR_ALIAS` complété (Chamonix, Samoëns, Saint-Gervais, Villard-de-Lans…). Restent sans données : Les Habère, Saint-Pierre-de-Chartreuse.
  - Audit : ouvrir l'appli avec `#audit-plans` à la fin de l'adresse (`auditPlans`) → teste depuis le téléphone chaque fichier de plan (lu directement / bloqué par le site / lien cassé / page seule / rien), bouton « Copier le résultat ». Le test n'a de sens que depuis l'adresse réelle de l'appli (l'environnement cloud n'atteint pas les sites des stations).
- (14 déc. nuit) Écran de démarrage figé avec un réseau faible : sw.js attendait le réseau sans limite pour index.html, data.js, pistes. Maintenant réseau d'abord mais 2,5 s au plus quand une copie existe (copie servie, mise à jour en arrière-plan). Mesuré (réseau simulé de 40 s) : 40 s → 2,7 s. Cache `montain-map-v1.1e`.

## Paradiski (14 déc. 2026, nuit) — premier domaine de la « 2e étape » (plans dessinés)
- Fi a choisi, après l'audit des plans officiels, de commencer les plans dessinés par Paradiski (Les Arcs n'a qu'une page web), en insistant : « il faut que ça soit simple d'utilisation ».
- Données : exports OpenSkiMap complets (tiles.openskimap.org/geojson/runs|lifts|ski_areas.geojson, ~1 Go, une entité par ligne) filtrés sur le domaine 91c44085267ba327e1007afebcef144f436d686d → `pistes-paradiski.js` (838 pistes, 163 remontées, 442 points utiles à moins de 200/400 m des pistes ; extrait savoie-latest.osm.pbf de download.openstreetmap.fr). Relief fin `domaine_relief.py "Paradiski" 6.62 6.885 45.625 45.445`, zone `zones/paradiski.js`, `plan-paradiski.html`.
- `outils/illu_osm.py <pbf> lon0,lat0,lon1,lat1 <osm.json>` : nouvel outil, fabrique l'extrait OSM du plan illustré (forêts, eau, routes, bâtiments, sommets, lieux).
- `plan_illustre.py` : nouveaux réglages de vue `brume` (début du voile, défaut 6000 m), `flou_foret`, `pas` (< 1 : pas de profondeur plus fin au-delà de 8 km, sinon bords en escalier quand le domaine est vu de loin), `lieux` (liste des noms affichés : sans elle, 240 hameaux masquaient le plan). Paradiski : cap 155, dist 24 km, plongée 38°, 99 % des pistes visibles, image 3600×2400.
- Appli : `ILLU=["7laux","paradiski"]` ; depuis une fiche station d'un grand domaine, le plan illustré s'ouvre cadré sur les pistes de cette station (`illuVers` → option `vers` de `Illu.open`) et la pastille montre ses chiffres (`etatTxt(d,i)`). Recherche Explorer : le nom exact passe avant les autres résultats (« Les Arcs » listait d'abord La Plagne).
- Tignes – Val d'Isère (même soirée, demandé par Fi) : domaine OpenSkiMap a6e33a705cdc20bfc2dfa1e690f066bd8e1caa5b, 369 pistes, 84 remontées, 212 points utiles. Relief fin 6.85–7.08 / 45.52–45.40. Plan illustré : cap 220 (vue du nord-est), dist 20 km, plongée 45°, 98 % des pistes visibles. Réglage de vue `lieux_plus` : lieux ajoutés à la main quand OSM ne les a pas en « place » (Val Claret ; « Tignes » renommé Tignes le Lac).
- Recette pour un nouveau domaine (≈ 20 min) : filtrer runs/lifts OpenSkiMap sur l'id → `pistes.py` → `poi_osm.py` + filtre 200/400 m → `domaine_relief.py` → `zones.py "<nom>"` → `<script>` dans index.html + `BASE` de sw.js (changer `C`) → `illu_osm.py` → vue dans `VUES` (essais rapides : `SS=1 VUE='{"cap":…}' SORTIE=… plan_illustre.py <id> <osm> 1200`) → `ILLU` → `plan.py` pour tous les domaines.

## Plans officiels plus simples + étiquettes du plan illustré (14 déc. 2026, nuit)
- Fi : « il faut faciliter le téléchargement des plans des stations et la mise hors ligne » (La Plagne n'y arrivait pas : PDF 8,7 Mo refusé par le site).
- Assistant « 2 gestes » (`pmGuide(i)`, fenêtre `#pmod`) : ① gros bouton « Télécharger le plan » (lien du PDF, poids affiché, lien de secours vers la page du plan) ② « Choisir le plan téléchargé ». Ouvert par « Mettre le plan hors ligne · 2 gestes » sur la carte du plan (remplace l'ancienne marche à suivre en petit texte) ou par l'interrupteur « Garder hors ligne » quand le site bloque.
- `poPre(p)` : requête HEAD en CORS à l'affichage de la carte → si refus, l'assistant est proposé tout de suite (plus besoin d'un premier échec).
- `poFichier(i,f)` : fenêtre d'attente (rond qui tourne, « jusqu'à une minute » pour un gros plan) pendant la conversion pdf.js, puis visionneuse ; message clair si le fichier n'est pas lisible. Conversion plus légère sur téléphone (3200 px, 9 Mpx) et arrêt au bout de 150 s.
- « Partager → Montain.map » : `share_target` dans manifest.webmanifest (POST ./partage-plan, champ `plan`) ; sw.js range le fichier dans le cache `montain-partage` puis ouvre `?partage=plan` ; `poPartage()` le garde pour la station de l'assistant en cours (`montain-plan-attente`, 6 h) ou demande la station (liste, favoris d'abord). Android, appli installée seulement ; Chrome met à jour le manifeste de l'appli installée tout seul (peut prendre un jour).
- Plan illustré (Fi, capture La Plagne) : les noms de villages en grosses pastilles jaunes épinglées au bord prenaient trop de place. Maintenant petite étiquette (10,5 px, sans altitude) avec une pointe posée au-dessus du lieu, plus d'épinglage au bord, lieux cachés par le relief non affichés.

## Grand Massif et Portes du Soleil (14 déc. 2026)
- `pistes-grandmassif.js` (id grandmassif, Flaine/Samoëns/Les Carroz, skiarea OpenSkiMap efaa82d7…) et `pistes-portesdusoleil.js` (id portesdusoleil, Avoriaz/Morzine/Les Gets/Châtel, skiarea 70b5c16a…, côté suisse inclus).
- Relief fin : `outils/domaine_relief.py "Le Grand Massif" 6.62 6.795 46.095 45.965` et `"Les Portes du Soleil" 6.55 6.89 46.325 46.115` ; zones : `outils/zones.py "Le Grand Massif" "Les Portes du Soleil"`.
- `outils/pistes.py --poi` accepte aussi la liste de `outils/poi_osm.py` (garde les points à moins de 400 m d'une piste ou remontée).
- Pas encore de plan illustré pour ces deux domaines.

## Domaines chargés à la demande (14 déc. 2026, nuit) — demande de Fi
- Fi : « la carte ne doit ouvrir aucun domaine de base ; les domaines s'ouvrent quand on accède à la carte via les stations ».
- Au démarrage : seulement `domaines.js` (index : id, nom, stations, bbox, `lite:1`, ~3 Ko), écrit par `outils/domaines_index.py` (à relancer après tout ajout de pistes-<id>.js). Plus aucun `<script src="pistes-…">` dans index.html.
- `needDom(id)` charge `pistes-<id>.js`, `mergeDoms()` remplace l'entrée lite (mêmes indices dans `DOMS`), `domLoaded()` redessine pistes, noms, points utiles, 3D. Déclencheurs : `needZone()` (2D/3D d'une station ou d'un domaine → domaines qui touchent la zone), `openIllu`, `planDom`, préchargement dans `pref3d`, et carte complète zoomée (vb.w ≤ 170) sur un domaine.
- sw.js : `pistes-*.js` et `zones/*.js` dans la réserve `montain-dom` (gardée d'une version à l'autre, servie hors ligne, rafraîchie en arrière-plan). Plus de pistes dans `BASE`.
- Nouveaux domaines SANS grille fine dans relief.js (sinon la carte complète grossit) : `zones.py` calcule le relief directement pour la zone (`zone_domaine`, rectangle des pistes + 1,5 km, résolution réduite pour les très grands). Pas de plan autonome (plan-<id>.html) pour eux. `plan.py` embarque domaines.js + pistes-<id>.js.
- 3D d'une zone : pistes et ski de fond coupés au bord de la zone (`clipC`), remontées gardées si les deux gares sont dans la zone.
- Domaines ajoutés (par taille OpenSkiMap) : evasion (Megève, Saint-Gervais, Combloux), hautemaurienne (Val Cenis, Aussois, Bonneval-sur-Arc), diamant (Les Saisies, Crest-Voland, Notre-Dame-de-Bellecombe), alpedhuez (+ Vaujany), galibier (Valloire, Valmeinier), granddomaine (Valmorel, Saint-François-Longchamp), deuxalpes, clusaz (+ Manigod). Extraction groupée : scratchpad bin/filtre_multi.py. Suite par taille : Portes du Mont-Blanc, Espace San Bernardo (La Rosière), Villard-Corrençon, Grand-Bornand, Contamines, Chamrousse, Karellis, Arêches-Beaufort, Chamonix…

## Fiche station : plan sur une ligne, webcams dans l'appli, 3 tuiles d'infos (15 déc. 2026)
- Maquettes validées par Fi : artifact « Montain.map – Fiche station, maquettes (plan, webcams, infos) » (plan variante A, infos variante B « trois tuiles »).
- Plan officiel (`pcard`) : une seule ligne « Plan officiel » + état (● Sur le téléphone / format et poids) + bouton or « Ouvrir » + à droite : « Garder » (`plkeep`, ou `plguide` = assistant 2 gestes si le site bloque) ou ⋮ (`plopts` → `pmOpts(i)` : détails, « Retirer du téléphone » `data-pm="drop"`, page du plan, « Tous mes plans gardés »). Titre « Autres vues » retiré.
- Webcams : la grille ouvre une visionneuse plein écran dans l'appli (`#wcv`, `wvOpen/wvShow/wvGo/wvClose`, état `WV`, bouton retour du téléphone géré dans popstate). Raison : un lien windy.com était repris par l'appli Windy, qui montrait sa carte météo. Requête Windy avec `include=images,urls,player` ; bouton « Journée » = lecteur Windy (`player.day`, `wvPl`) en iframe, masqué s'il n'existe pas. Conditions Windy : image jamais agrandie au-delà de sa taille (`max-width:100%`, pas d'étirement) et lien « Image Windy.com ↗ » vers le lecteur ou la page de la webcam. Doc Windy non lisible depuis l'environnement cloud (api.windy.com bloqué) : forme exacte de `player` à confirmer sur le téléphone de Fi.
- Infos pratiques (`infoBlocks(s,e,d)`, classes `fo-*`) à la place de l'ancienne liste `.kv` : tuiles **Forfaits** (journée / 6 jours / saison adulte, saison, nom du forfait, date du relevé, lien `forfaits.sourceUrl` ou site officiel ; sans tarif : message « on n'invente pas de prix » + lien site), **La station** (altitudes, km, remontées, nombre de pistes par couleur seulement si « Aujourd'hui » ne montre pas déjà les barres par couleur, domaine relié, snowpark, jours skiables moyens Météo-France), **Sur place** (ESF + moniteurs, ski de fond, activités DATAtourisme `ACT`, site officiel). Une ligne sans donnée n'apparaît pas.
- SkiRadar : nouveaux champs gardés dans `SR.d` (`f6 fsa fsu fr al pk sp esf ac ar nk js`), cache `SR.v=3`. Couverture (315 stations) : forfait jour 177, 6 jours 136, ESF 233, activités 293, snowpark 73.
- Fi se demande si « La station » fait doublon avec « Aujourd'hui » : à revoir avec lui après essai.

## Tuiles « Manger » et « Bons plans » (15 déc. 2026)
- Maquettes validées par Fi (même artifact que la fiche station, cadres Manger et Bons plans). Fi veut ces tuiles pour toutes les stations ; La Clusaz a servi de test.
- **Bons plans** (`bonsBlock`, juste après Forfaits, classes `bp-*`) : calme ou monde selon les vacances scolaires (API officielle data.education.gouv.fr, jeu `fr-en-calendrier-scolaire`, `vacLoad`/`vacHTML`/`vacFill`, cache `montain-vac` 24 h, dates en heure de Paris) ; prix comparé aux stations de même taille (jauge, ≥ 8 stations) ; « Moins cher tout près » (≤ 30 km, une par domaine, même domaine de l'appli = « forfait X seul ») ; lien « souvent moins cher en ligne ». Tout calculé dans l'appli depuis SkiRadar (cache `SR.v=4`, champs `nm g pm` en plus) : rien à préparer par station.
- **Manger** (`#mgSec`, `mgList`/`mgHTML`/`mgFiche`/`mgMap`, classes `mg-*`, après « Sur place ») : onglets « Sur les pistes » / « Au village », ouverts d'abord (`ohParse`/`ohNow` lisent `opening_hours` OSM), 5 adresses puis « Toute la liste », fiche avec Appeler / Site / Sur le plan / remontée la plus proche. Pas de notes ni d'avis (aucune donnée ouverte). « Sur les pistes » = à plus de 700 m de la station et à moins de 130 m d'une piste ou remontée.
  - Stations d'un domaine : points `poi` de pistes-<id>.js (« Voir sur le plan » allume le filtre Restos & bars).
  - 32 stations sans domaine : `restos.js` (`window.RESTOS`, 614 adresses, 79 Ko, chargé à l'ouverture d'une fiche par `needRestos`), écrit par `python3 outils/restos.py savoie.osm.pbf haute_savoie.osm.pbf isere.osm.pbf` (extraits download.openstreetmap.fr, ~2 min). Pour elles, pas de « Voir sur le plan » (pas de marqueur sur la carte) : la fiche propose « Sur la carte ↗ » (openstreetmap.org). **Relancer l'outil quand on ajoute une station ou qu'un domaine reprend une station** (sinon elle passe par son domaine, ce qui est voulu).
- Cache `montain-map-v1.1l`.

## Tuile « Venir » (15 déc. 2026)
- Maquette validée par Fi (cadre 6 du même artifact). Tuile `#vnSec` entre « Sur place » et « Manger » (`vnHTML`/`fillVenir`, classes `vn-*`) : bouton or « Itinéraire » (Google Maps, destination = coordonnées de la station, ouvre l'appli GPS du téléphone) ; **En train** (gare à moins de 2,1 km) ou **En train + car** (gare d'où part un car qui dessert la station, lignes, réseau, arrêt le plus proche) ; **En voiture** : équipements obligatoires 1/11–31/3 (loi Montagne) + état des routes du département (`ROUTES_DEP` : savoie-route.fr, inforoute74.fr, itinisere.fr) ; **Se garer** (3 plus grands parkings publics < 1,5 km, places, payant/gratuit) ; **Navettes sur place** (lignes locales). Sans car connu : texte + lien vers le site de la station.
- `venir.js` (`window.VENIR`, 69 stations, 14 Ko, chargé à l'ouverture d'une fiche par `needVenir`), écrit par `python3 outils/venir.py savoie.osm.pbf haute_savoie.osm.pbf isere.osm.pbf` (~1 min 30). Réglages à la main dans l'outil : `EXTRA` (Les Arcs : funiculaire depuis Bourg-Saint-Maurice), `PAS_GARE` (Les Carroz : Magland proche à vol d'oiseau mais 1 000 m plus bas). Gares du tramway du Mont-Blanc exclues ; navettes : lignes « été », réseaux régionaux (Cars Région, M réso…) et noms d'une ou deux lettres retirés ; parkings pour cars / camping-cars retirés.
- Pas d'horaires ni de temps de trajet (il faudrait un calculateur d'itinéraire). Horaires des navettes en données ouvertes seulement pour quelques stations (Transaltitude, Val d'Isère, Courchevel, 2 Alpes, Saisies) : piste pour plus tard.
- Cache `montain-map-v1.1m`.

## Plan officiel : choisir son propre fichier (15 déc. 2026)
- Fi (Flaine, Grand Massif) : « Garder » enregistrait tout seul un plan qui n'était pas le bon, sans pouvoir choisir son PDF.
- « Garder » (`plkeep`) ouvre maintenant `pmKeep(i)` : « Le plan proposé » (format, poids, éditeur, date) avec « Le voir d'abord » (`data-pm="see"` → `poOpen`) / « Garder celui-ci » (`data-pm="keep"` → `keepAuto`, ancien comportement), puis « Ou ton propre fichier » → « Choisir mon fichier » (`poPick`).
- ⋮ (`pmOpts`) : « Remplacer par mon fichier » (ou « Choisir mon fichier » si rien n'est gardé), puis « Retirer du téléphone ».
- Un fichier choisi est marqué `fic:1`, `ed:"ton fichier"`, et `poAuto` ne le remplace plus jamais par la version du site.
- Cache `montain-map-v1.1n`.

## Raquettes (15 déc. 2026) — première activité « plein air » hors ski
- Maquettes validées par Fi : artifact « Montain.map – Raquettes et ski de rando » (Explorer à 4 activités, fiche secteur, fiche itinéraire, carte une activité à la fois, ski de rando en 2 familles). Raquettes codées ; **ski de rando pas encore** (à séparer des raquettes comme fond / alpin).
- Source : export OpenSkiMap `runs.geojson` (pistes `uses` = `hike` = itinéraires raquettes/piétons balisés, lieux FR-73/74/38). Les traces IGN / FFRandonnée « randonnée hivernale » (Géoportail) n'ont pas de licence de réutilisation : on n'y renvoie que par lien. PDESI Isère (Licence Ouverte) sur opendata.isere.fr, bloqué depuis l'environnement cloud : piste pour plus tard.
- `python3 outils/raquettes.py <runs.geojson>` écrit `raquettes-sites.js` (`RQ_SITES`, 74 secteurs, ~29 Ko : id, nom, dépt, km, its = itinéraires `[nom, km, D+, alt min, alt max, niveau v/b/r/n/?, trace d/h, boucle 1/0]`, `z` zone, `st` station alpine voisine, `bb`, `cb`) et `raquettes.js` (`RQ_RUNS`, 543 tracés, ~99 Ko). Secteur = domaine OpenSkiMap, sinon commune ; secteurs < 2 km rattachés à un voisin à moins de 6 km.
- Zones : le secteur reprend la plus petite zone existante qui couvre son cœur ; sinon `TUILES=… python3 outils/zones.py --raquettes` fabrique `zones/raq-<id>.js` (4 aujourd'hui) puis relancer raquettes.py.
- « Boucle » n'est affiché que si c'est sûr (détection par les extrémités peu fiable : tracés en T) ; jamais « Aller simple ». Durée estimée par l'appli (3 km/h + 300 m/h), marquée ≈. D+ seulement pour les itinéraires ≥ 1 km.
- **Chargement** : rien au démarrage. `raquettes-sites.js` à l'ouverture de l'onglet Raquettes d'Explorer ou d'une fiche station (bloc « Raquettes à proximité », `fillRqNear`). `raquettes.js` seulement quand on ouvre un itinéraire / la carte d'un secteur ou qu'on allume le calque. Calque `rq` « Raquettes » (hiver) **éteint par défaut** ; `rqOn()` l'allume et charge.
- Appli : Explorer `expK="raq"` (`drawExpRaq`, par département puis km), écran `hvRaq` (`nav({v:"raq",q:id})`, `drawRaqV` : itinéraires, avertissement, météo / webcams via `qsS`), fiche itinéraire sur la carte (`rqSheet`, cadrage au-dessus de la fiche sur téléphone, à droite du panneau sur grand écran), 2D `q2d` / 3D `q3d` (zone `raq-` cadrée sur `cb`). Traits pointillés mauves `#7b3fb5`, pastilles « R ».
- Couverture OSM inégale (Les Ménuires, Autrans, Valloire bien couverts) ; 2 itinéraires sur 3 sans niveau.
- Cache `montain-map-v1.1o`.

## Plan officiel partagé par tout le domaine (15 déc. 2026)
- Fi : un plan gardé pour Flaine doit servir à tout le Grand Massif ; aux Menuires, à toutes les 3 Vallées.
- `domNs(n)` = stations du domaine de l'appli (domaines.js) ; `poShare(n,u)` (appelé par `poKeep` et `poImport`) met toutes ces stations dans `PO[u].ns`, note la station d'origine `n0`, et les retire des autres plans gardés (un plan qui n'a plus de station est supprimé ; les plans `local:<domaine>` ne sont pas touchés).
- `planOf(n)` : le plan gardé le plus récent qui contient la station (`poBest`) passe d'abord ; sinon `planSrc(n)` (ancienne logique : SkiRadar, plan du domaine SkiRadar, site). `poAuto` ne vérifie les mises à jour que depuis `n0` avec `planSrc`.
- Au chargement, les plans gardés avant ce changement sont étendus à leur domaine.
- ⋮ : « Il sert pour les N stations du domaine X (ajouté depuis Y) », « Retirer du téléphone (tout le domaine) ». Messages « Plan gardé pour les N stations du domaine X ». Petits fichiers affichés en Ko (`moS`).
- Cache `montain-map-v1.1p` (v1.1o était déjà pris par la session Raquettes).

## Ski de rando, courbes de niveau, GPX, pistes masquées hors ski alpin (15 déc. 2026)
- Fi : sur la carte des raquettes (et du ski de rando, du fond), **pas les pistes de ski alpin** (on s'y perd), mais garder les remontées pour se situer. `mapAct(k)` (`nav({v:"carte",…,act:"rq"|"sk"|"fd"})`) met `vf.pi=0` (ancienne valeur gardée dans `vf._pi`) et `body[data-mact]` masque les noms de pistes ; ouvrir la carte depuis une station ou la barre remet le ski alpin. La puce « Pistes » reste disponible pour les rallumer.
- **Courbes de niveau** (calque `cn`, allumé par défaut, toutes saisons, aussi pour le ski alpin) : calculées dans l'appli depuis la grille de relief (zone ouverte `ZONES[Z2.id].grid` ~80 m, sinon `RELIEF` ~200 m), lissage 3×3, marching squares par cases de 24 cellules créées seulement à l'écran (`cnFill`, `cullKids`). Tous les 50 m ; maîtresses tous les 200 m avec altitude. Selon le zoom : 200 m (u<0,24), +100 m (u<0,12), +50 m (u<0,075). Traits fins brun clair, peu opaques (Fi : « pas trop foncé »).
- **GPX** (`gpxDl(nom, segments, type)`) : bouton or « Télécharger le GPX » sur la fiche d'un itinéraire raquettes, ski de rando, piste de fond (tronçons de même nom). Altitudes lues dans le relief chargé (`eleOf`). Fichier `<nom>.gpx` dans les téléchargements.
- **Ski de rando** (Fi : pas des pistes ni des stations → **par massif**) : `python3 outils/skirando.py <runs.geojson>` (usage OpenSkiMap « skitour », tracés hors des 3 départements retirés par test sur les contours `DEPS` de data.js) écrit `skirando-sites.js` (`SKR_MASSIFS`, 15 massifs, 102 itinéraires, ~22 Ko) et `skirando.js` (`SKR_RUNS`, ~42 Ko). Massifs = point repère le plus proche (liste `MASSIFS` dans l'outil, à corriger à la main) ; découpage officiel Météo-France (data.gouv « Massifs alpins ») inaccessible depuis l'environnement cloud. Itinéraire `st:1` = montée balisée en station, sinon course en montagne ; « Haute montagne » au-dessus de 3 000 m. Zones : `TUILES=… python3 outils/zones.py --skirando` (`zones/rdo-<massif>-<n>.js`, carré décalé vers le sud pour cadrer au-dessus de la fiche sur téléphone, 13 zones, 4,2 Mo au total, chargées à la demande), puis relancer skirando.py.
- Appli : Explorer à 4 choix **Alpin · Fond · Raquettes · Ski rando** (`expK="rdo"`, `drawExpSk`), écran massif `hvSkr` (`nav({v:"skr",m:id})`, bulletin d'avalanche en tête, « Voir les itinéraires » = carte complète cadrée sur le massif, courses / montées en station, avertissement DVA-pelle-sonde, météo), fiche itinéraire sur la carte (`goKit`, `skSheet`), calque `sk` (hiver, éteint par défaut, tirets magenta #c2255c, pointillés pour les montées en station), 3D. Lignes Explorer : attribut `data-km` (pas `data-m`, déjà pris ailleurs).
- Chargement : rien au démarrage ; `skirando-sites.js` à l'ouverture de l'onglet, `skirando.js` seulement sur la carte ou calque allumé. Cache `montain-map-v1.1q`.

## Carte épurée et Explorer Hiver / Été (15 déc. 2026)
- Maquettes validées par Fi : artifact « Montain.map – Raquettes et ski de rando », Série 2 (cadres 7 à 11).
- Carte : en haut, seulement **Calques**, **Me localiser** (cible) et **3D** (`.fab`). Le bas ne change pas (+, −, ⤢, Légende, Voir toute la carte). Fi : « trop de boutons », un bouton à moitié coupé.
- Panneau Calques (`#layp`) : titre + × (`#layx`), choix **Hiver / Été** (`.season`, même `setSaison`), puis groupes `LGRP` : « Domaine skiable » (« Stations » en été) avec les puces `#vfbar` (Pistes, Remontées, Noms, Restos & bars, Services, Parkings ; visibles dès que `LV("pi")`) et les interrupteurs Stations, Tout le domaine skiable (`pi`), Services ; « Autres activités » (fond, raquettes, ski de rando, sentiers, refuges) ; « Fond de carte » (courbes, relief, sommets, villes, lacs, routes, cols, mes points). Un groupe sans interrupteur visible est masqué ; l'interrupteur « Noms des pistes » est masqué quand la puce « Noms » est là.
- Explorer : au-dessus des activités, choix **Hiver | Été** (`expS`, `data-xs`), puis tuiles à icône (`XACT`, `.xact`, `data-xk`). Été = structure seule : Rando, VTT, Trail, Via ferrata en « Bientôt » (désactivées), carte « L'été arrive bientôt » avec « Revenir à l'hiver ». Rien n'est chargé pour l'été. Les tests qui cliquaient `.xseg [data-xk=…]` doivent viser `.xact [data-xk=…]`.
- Cache `montain-map-v1.1r`.

## Icône épingle et accueil « prochaine aventure » (15 déc. 2026)
- Maquettes validées par Fi : artifact « Montain.map – Icône et panorama Mont Blanc (propositions) » (icône C « l'épingle », ambiance 2 « Alpenglow », accueil v3 « favoris et plans hors ligne »).
- **Icône** : épingle or sur la nuit avec le vrai profil du Mont Blanc dedans. Sources `icones/icone.svg` et `icones/icone-masque.svg` (épingle à 86 % pour la zone sûre Android) ; PNG (512, 192, 180, 32, masquées 512/192) rendus avec Playwright. L'écran d'ouverture Android = cette icône sur `background_color` #171d33 du manifeste.
- **Panorama** : `accueil/montblanc-or.svg` = massif du Mont Blanc vu de Combloux (vue `montblanc` de `outils/panorama.py`, tuiles z12), affiche faite par `outils/panorama_or.py` (brume entre les crêtes, étoiles, halo du soleil en haut à droite, liseré clair). `savoie-aube.svg` reste pour les vignettes des stations sans panorama propre.
- **Accueil** (`#hvHome`) : la question « Quelle sera ta prochaine aventure ? » est un grand bouton (`#hmQ`, `data-act="search"`) qui ouvre Explorer avec la recherche active. Le soleil en haut à droite (`#hmSun`, `data-act="sun"`) remplace la loupe : ses rayons tournent et la feuille **Réglages** monte (`hshOpen("set")`) : favoris sur l'accueil, plans sur le téléphone (`pmGere`), mes points, installer l'appli, à propos et sources. Pas de réglage factice. Carte « La carte » retirée (elle est dans la barre du bas). Activités et « idées du moment » retirées à la demande de Fi.
- **Favoris sur l'accueil** : liste (`#hmList`) de 4 favoris au plus (`ACC_MAX`), choisis et ordonnés dans l'écran **Gérer** (`nav({v:"acc"})`, `#hvAcc`, `drawAcc` : interrupteur par favori, ▲ ▼ pour l'ordre, état hors ligne et « Garder hors ligne »). Choix gardé sous `montain-accueil` (sans choix : les 4 premiers favoris ; un nouveau favori y entre s'il reste de la place). Bouton « Plan » de chaque ligne = plan officiel (or plein si gardé sur le téléphone, `plopen` ; sinon `plkeep`). Toucher la ligne ouvre la feuille du favori (`hshOpen("fav",i)`) : plan officiel, plan illustré ou vue du dessus, 3D, fiche complète. Lien « Tous mes favoris · N » vers l'onglet Favoris.
- Feuille du bas `#hsh` (hors de `#home`, au-dessus de la barre) : bouton retour du téléphone = fermer (`history.pushState` à l'ouverture). Une action lancée depuis la feuille attend la fin du retour d'historique (`hshClose(0, suite)` + `hshBack` dans popstate), sinon le retour annulait la navigation.
- Plans autonomes régénérés. Cache `montain-map-v1.1s`.
- (15 déc.) Fi : ordre de la fiche station = 1. Aujourd'hui, 2. Enneigement, 3. Météo (+ bulletin d'avalanche), 4. Webcams, puis le reste (ski de fond / raquettes à proximité, Forfaits…). Fi signalait « météo et webcams ne s'ouvrent plus » : non reproduit (réponses simulées, tous les chemins) ; filet ajouté dans `hshClose` (la suite part après 700 ms si le retour d'historique n'arrive pas). Cache `montain-map-v1.1t`.
- (15 déc.) Favoris de l'accueil : plus de mention « plan hors ligne / en ligne » sous le nom ; le bouton « Plan » est une grande tuile (84 px, hauteur de la ligne, icône 28 px), or plein si le plan est gardé. Cache `montain-map-v1.1u`.
- (15 déc.) Icône pas mise à jour chez Fi sur l'appli installée : les PNG de l'icône portent maintenant de nouveaux noms (`icones/epingle-*.png`, manifeste, index.html, sw.js, plan.py) pour que le téléphone voie une nouvelle icône. Android met à jour l'appli installée tout seul (jusqu'à ~1 jour, parfois avec une demande de confirmation) ; iPhone : il faut supprimer l'icône de l'écran d'accueil et réinstaller. Les anciens fichiers `icone-*.png` restent (même dessin). Cache `montain-map-v1.1v`.
- (15 déc.) Fi : bouton « Plan » retiré des favoris de l'accueil (ligne seule ; le plan s'ouvre depuis la feuille du favori). Cache `montain-map-v1.1w`.

## Retours de Fi du 16 déc. 2026 (navigation, menu station, carte 3D hors ligne)
- **Bouton Retour généralisé** : `goBack()` = ferme d'abord la fiche ouverte sur la carte, sinon `history.back()` (comme le bouton retour du téléphone), sinon accueil. Sur la carte, la maison de l'en-tête (`#bHome`) est devenue une pilule « ‹ Retour » (masquée en mode plan). Flèche retour aussi en tête d'Explorer et de Favoris (`.hvb`). Tous les `data-act="back"` passent par `goBack()`.
- **Barre « Carte » = toujours toute la carte** (Fi : après la 2D/3D d'une station, Accueil puis Carte ne montrait que le carré de la station). `goBar("carte")` → `nav({v:"carte",all:1})` (ou `mapAll()` si on est déjà sur la carte) : quitte la zone (`Z2`), repasse en 2D, ski alpin, vue `home()`. Depuis une station, « Vue du dessus » / « En 3D » restent limités à la zone (voulu).
- **Menu « hamburger » de la fiche station** (☰ à côté de l'étoile, `smToggle`/`smGo`, `#smn`) : liste construite à l'ouverture depuis les titres `h2` visibles (Aujourd'hui, Enneigement, Météo, Webcams, Forfaits, Bons plans, La station, Sur place, Venir, Manger…), + « Plans et 3D » (haut). Barre Retour / ☰ / ☆ collante en haut (`#hvSta .dfix`, sticky de hauteur 0, `pointer-events:none` sauf sur les boutons).
- Accueil : la question « Quelle sera ta prochaine aventure ? » ouvre Explorer **sans** activer le clavier. Toucher un favori de l'accueil ouvre directement la **fiche complète** (plus la petite feuille `hshFav`, gardée dans le code mais plus appelée).
- **Carte 3D hors ligne** (`hlSave(zid,nom)`, `hlDrop`, `hlCard`, liste `montain-hl` en localStorage) : carte « Garder la carte 3D hors ligne » sous Vue du dessus / En 3D (fiche station, zone `zoneOfSta(i)`) et dans le menu d'un domaine. Garde `zones/<id>.js` + `pistes-<id>.js` des domaines qui touchent la zone (cache `montain-dom`, clé sans ?v), et dans le cache `montain-hl` (jamais vidé par une nouvelle version) : index, data, three.js, sommets, routes, fond, raquettes, ski de rando, restos, venir, plan illustré du domaine s'il existe. ≈ 3 Mo pour les 7 Laux. `navigator.storage.persist()`. Réglages (soleil) : liste « Cartes 3D hors ligne » avec Retirer. Seulement en https (`poOK`).
- sw.js : sans réseau, un fichier `?v=` absent est cherché sans tenir compte du `?v` (copie d'une autre version) ; une ouverture de page sans réseau sert `index.html` gardé. 3D d'une station non gardée sans réseau : message clair, retour en 2D. Testé : enregistrement, rechargement hors ligne, 3D et 2D des 7 Laux sans réseau. Cache `montain-map-v1.1x`.

## Mes traces (16 déc. 2026) — import GPX / KML / KMZ personnel
- Fi : importer ses propres traces (créées ou téléchargées par lui), les « référencer » et les retrouver dans Explorer ; participatif plus tard (pas maintenant).
- explore-savoie.com (CDT Savoie) : 314 itinéraires raquettes issus d'Apidae, tracés en KMZ sur static.apidae-tourisme.com. Mentions légales : réutilisation **seulement pour un usage personnel et privé** → on ne les intègre pas dans l'appli ; Fi peut télécharger un tracé et l'importer pour lui. Pour une intégration publique : demander l'accord écrit (web@cdtsavoie.fr) DATAtourisme vérifié le 16/12 (data.gouv, `datatourisme-tour.csv`, Licence Ouverte) : 1 047 itinéraires en 73/74/38 mais seulement 29 de raquettes (22 en 74, surtout Chamonix ; 6 en 73 ; 1 en 38), point de départ seulement (pas de tracé dans le CSV) ; les 314 d'explore-savoie n'y sont pas (ex. Tour du Mollard absent). Reste : accord écrit du CDT Savoie.
- Code : `TR` (localStorage `montain-traces`), `trPick` (sélecteur de fichiers, plusieurs à la fois ; sur Android, Google Drive y apparaît), `trRead` → `trParse` (GPX trk/rte, KML LineString / gx:Track) ; KMZ lu par `unzipFirst` (répertoire central du zip + `DecompressionStream("deflate-raw")`). `trSimp` (Douglas-Peucker 6 m), `trStats` (km, D+ avec seuil 5 m, altitudes du fichier sinon `eleOf`), `trNear` (station < 15 km = lieu proposé). Doublon (même nom, même km) refusé.
- Fenêtre `trForm` (dans `#pmBody`, boutons `data-ta` activité / `data-tl` niveau / `data-tr` ok-annuler) : nom, activité (`TRA` : raq, rdo, fond, alpin, e-ra, e-vtt, e-tr, avec couleur), niveau, lieu, note ; plusieurs fichiers = une seule activité pour tous.
- Explorer : bloc `#xtr` « Mes traces » au-dessus de la recherche, filtré sur l'activité choisie (`trDefA`, été = toutes les activités d'été) ; Favoris : toutes les traces. Carte : calque `L-tr` (toujours visible, `.tk`/`.tv`), fiche `trSheet` (GPX, Modifier, Supprimer), cadrage `trGo` au-dessus de la fiche, pistes alpines masquées pour raquettes / rando / fond (`mapAct`). 3D : `hooks3d` (une ligne par couleur).
- « Sauvegarder toutes mes traces » (`trGpx(TR,…,1)`) : un seul GPX, infos dans `<extensions><montain:meta>` (JSON) ; partage (`navigator.share`, ex. vers Drive) sinon téléchargement. Réimporter ce fichier restaure les traces avec leurs infos.
- Liaison Google Drive automatique : pas faite, il faut un identifiant OAuth Google Cloud créé par Fi (origine github.io). En attendant : sélecteur de fichiers (Drive) + sauvegarde partagée.

## Courbes en 3D, raquettes par massif, fiche itinéraire, pictogrammes (16 déc. 2026)
- Fi : les lignes d'altitude n'apparaissaient qu'en 2D. 3D : `cn3Seg(g)` (marching squares sur la grille de la 3D : `ZONE.g`, sinon `REL`), 100 m (maîtresses 500 m) sur une zone, 200 m (1 000 m) sur toutes les Alpes ; segments gardés par grille (`CN3`) et hauteurs refaites seulement si `ZS` change. Toujours brun (le relief 3D est clair même en mode sombre). `avail("cn")` vrai aussi en 3D d'une zone.
- Maquette Série 3 rangée en pages (une par écran) dans l'artifact « Montain.map – Raquettes et ski de rando (maquettes) ». Fi : trop de texte dans mes réponses, faire court.
- Raquettes (Explorer) : bloc d'introduction (`actIntro`, conseils `RQ_TIPS`), choix **Par massif / Par domaine** (`rqBy`, `montain-rqby`), lignes `gRow` avec météo du jour (`mtChips` : un seul appel Open-Meteo pour toute la liste, cache `montain-mtchip` 30 min). Une recherche tapée garde l'ancienne liste de secteurs (`drawExpRaqS`).
- Massifs = massif de la station voisine (`S[i][3]`), renommés par `RQM_FIX` (« Les 3 Vallées » → « Vanoise – 3 Vallées », Portes du Soleil → Chablais…). Domaines = domaine de l'appli qui contient la station (`DOMS`), sinon « Hors des grands domaines ».
- Écran massif / domaine `hvRqm` (`nav({v:"rqm",k})`, `drawRqm`) : texte écrit par l'appli (`gTxt`), Voir sur la carte (`rqmap`), En 3D, secteurs, enneigement / météo / bulletin / webcams (`gS(g)`), « Mes traces dans ce massif » (`trInG`).
- Fiche itinéraire `hvIti` (`nav({v:"iti",t:"q",q,n})` raquettes, `{t:"k",k}` ski de rando ; `itiOf`, `drawIti`, `fillIti`) : 4 chiffres, « En bref » (`itiTxt`), profil d'altitude (tronçons enchaînés par `chainSegs`, altitudes de `zones/<z>.js`), Ouvrir sur la carte (`rqGoIt` / `goKit`), GPX, **KMZ** (`kmzDl`, zip sans compression `zipOne` + `crc32`), carte 3D hors ligne, météo et webcams du point de départ.
- Ski de rando : même introduction (`SK_TIPS`), massifs avec météo, fiche massif avec texte (`skTxt`), En 3D (`k3d`), webcams.
- Mes traces : « Exporter toutes mes traces · KMZ » (`trkmz`) et bouton KMZ sur la fiche d'une trace.
- Pictogrammes refaits (Fi les trouvait laids) : `XACT` (alpin, fond = skieur en pas alternatif, raquettes = deux raquettes, ski rando = sommet + drapeau + trace en lacets), `.xi .f` = remplissage léger. Repris partout : `actIc(k)`, pastilles `dIc(k)` dans les listes et fiches, symboles `#ic-a-<k>` sur les marqueurs de la carte (à la place des lettres F, R, K).
- Cache `montain-map-v1.1y`.

## Ski de fond : pistes communes, itinéraire, plan officiel, zoom précis (16 déc. 2026)
- Fi (plan du Revard à l'appui) : un même chemin sert à 3 ou 4 pistes, puis elles se séparent ; les pointillés étaient illisibles et faux. Cause : un chemin OSM appartient à plusieurs relations `route=piste`, l'ancien `fond.py` n'en gardait qu'une.
- `outils/fond.py` (refait, ~15 s) : chemins `piste:type=nordic` coupés à chaque croisement (bouts libres raccordés à moins de 12 m, grille spatiale), simplifiés à 4 m, sens canonique ouest→est / sud→nord. `FOND_RUNS` = tronçons `[domaine, nom, niveau, damage, km, coords, [pistes], nœud a, nœud b]` ; `FOND_PISTES` = `[domaine, nom, couleur officielle (tag colour → teinte de l'appli), niveau, km, damage, numéro, boucle, distance annoncée]`. Une relation = une seule piste même à cheval sur deux domaines (rangée où elle a le plus de km). Les identifiants de `fond-sites.js` et leur `cb` sont gardés (zones de relief). Sources : extraits download.openstreetmap.fr + ski_areas.geojson d'OpenSkiMap.
- Carte : lignes de couleur **côte à côte** sur les tronçons communs (`offD` = tracé décalé, recalculé par `fondOff(u)` quand le zoom change, écart `FGAP` 3,4 px), liserés blancs dessinés sous tout (`.fcsg`), traits pleins (plus de pointillés). Toucher : une piste → `fpSheet` (piste entière en valeur `fondHi`, « tracé commun avec ») ; tronçon commun → `fondSegSheet` (« N pistes passent ici »). 3D : lignes décalées de ≈ 7 m.
- Fiche domaine (`drawFondV`) : bouton « Faire un itinéraire », carte « Plan officiel », liste des pistes avec leur couleur (`fondList`, toucher = carte + piste en valeur via `fondMap`).
- **Itinéraire** (`IT`, `itStart/itTap/itRoute/itEnd`, panneau `#itp`, couche `#L-it`) : on touche la carte (départ D, étapes, arrivée A), aimantation au réseau (~30 px), plus court chemin (Dijkstra sur les nœuds de `FOND_RUNS`, `fondGraph`), « Boucle » = retour au départ, ↶, Effacer ; km, montée/descente (relief chargé), durée ≈ 8 km/h + 1 h par 500 m, pistes suivies (on garde la piste en cours sur les tronçons communs), GPX / KMZ. Retour ou passage à une autre activité ferme l'itinéraire.
- **Plan officiel d'un domaine de fond** (`fpoCard`, `fpoAdd` = 2 gestes, `fpoPick` → `poImport` avec la clé `local:fond-<id>`, `fpoOpen` → `pvOpen(n,-1,p,id)` ; « Notre carte » / « En 3D » de la visionneuse ouvrent la carte du domaine). Pas de fichier connu chez SkiRadar pour le fond : lien vers le site du domaine (ou recherche).
- **Zoom** (demande de Fi pour toutes les activités) : largeur mini `ZMIN` = 1,5 unité ≈ 300 m (≈ 1 m par pixel sur téléphone, avant 25 unités ≈ 5 km), tracés écrits à 0,01 unité (≈ 2 m, `pth`, `qp`). Échelle graphique `#sbar` (5 m … 50 km). 3D : `minDistance` 1,2, plan proche adapté à la distance, caméra jusqu'à ≈ 70 m au-dessus du sol. Le relief reste à sa résolution (≈ 30 m en zone) : flou au zoom maxi, les tracés restent nets ; courbes de niveau toujours tous les 50 m au plus fin.
- `DV` = 1.2 (nouveau fond.js), cache `montain-map-v1.1z`, plans seuls régénérés.

## Fond de carte IGN en 2D et en 3D (16 déc. 2026)
- Fi a comparé 3 pistes (artifact « Montain.map – Fond de carte, 3 pistes (IGN, OSM, mélange) ») et choisi **A : les cartes IGN** (Géoplateforme data.geopf.fr, WMTS PM, sans clé, Licence Ouverte, mention « Fond de carte © IGN » dans `#attr` via `attrTxt()`). Le SCAN 25 (topo 1:25 000) n'est pas libre : écarté.
- Choix dans Calques, sous Hiver / Été : **Plan IGN · Photo · Relief** (`.fdcs`, `setFdc`, `FDC` dans localStorage `montain-fdc`, défaut plan). Couches `IGNL` : PLANIGNV2 (png) et HR.ORTHOIMAGERY.ORTHOPHOTOS (jpeg), zoom 6 à 19.
- 2D : couche `#L-ign` au-dessus du relief (`ignUpd(u)` dans `onSet` : tuiles Mercator posées à leurs coins projetés, niveau choisi selon m/pixel × densité d'écran, anciennes tuiles gardées tant que les nouvelles chargent, `ignPrune`). Voile `.iveil` hors des 3 départements. Le relief reste dessous (tuile manquante / pas de réseau = relief). Avec le Plan IGN, nos courbes, routes et lacs sont masqués (`body.ign-plan`, l'IGN les a déjà).
- 3D d'une zone (`ign3d`, après `init3d` et `mkTerr`) : texture faite de tuiles IGN (`ignCanvas` : passe rapide 2 niveaux plus bas puis détaillée, mise à jour au fil de l'eau, 4096 px ordinateur / 2048 téléphone, ombrage du relief en « multiply » par-dessus). Pas pour la 3D de toutes les Alpes. Nos courbes 3D masquées avec le Plan IGN.
- Hors ligne : sw.js range les tuiles dans `montain-ign` (8 000 au plus, jamais vidé par une nouvelle version). « Garder la carte 3D hors ligne » télécharge aussi les tuiles de la zone (`ignWarm`, zooms 11 au zoom de la 3D, fond choisi). Cache `montain-map-v1.2a`.
- (16 déc.) Fi : depuis la barre « Carte », la 3D doit montrer **toute la carte** (depuis une station : la 3D de la station, inchangé). Avec un fond IGN, `autoZone()` ne choisit plus de station (sauf zone 2D ouverte `Z2`) : 3D « légère » `LIGHT3` = relief.js (~200 m, un point sur deux sur téléphone), sans relief-hd ni grilles fines, texture IGN de toute la zone (passe rapide puis détaillée, ombrage `shadeCv(REL)` en multiply). En s'approchant (distance < 260 unités), un morceau détaillé est posé sous la caméra (`ignPatch` : sous-grille de REL + carte IGN nette 2048/4096 px, refait à la fin d'un geste ou d'une animation). Ouverture ≈ 1 s. Fond « Relief » : ancien comportement (toutes les Alpes sur ordinateur, station la plus proche sur téléphone). Changer de fond dans la 3D de toute la carte la rouvre.
- Avec le Plan IGN, `LV()` cache aussi en 3D nos routes, lacs et courbes (`IGNDUP`, classe `body.ign-plan`).

## Bulletin neige (16 déc. 2026)
- Maquette validée par Fi : artifact « Montain.map – Bulletin neige (maquettes) », version C (tuile + bulletin ouvert, sans graphique). Fi : « au premier regard on n'a pas tout, on ouvre pour le détail ».
- Tuile « Bulletin neige » (`#bnBox`, dans `meteoBlocks`, **après Météo**, avant Webcams) : tombée 3 jours / prévue 3 jours en haut des pistes (`bnTile`), bouton « Voir le bulletin neige » → fenêtre `#pmod` (`bnOpen`, `pmMode="bn"`) : grand chiffre (prévu d'ici J+2), tableaux « Neige déjà tombée » (hier, 3, 5, 7 derniers jours) et « Neige prévue » (aujourd'hui, 3, 5, 7 prochains jours), en bas et en haut.
- Données : la même requête Open-Meteo que la météo, avec `past_days=7&forecast_days=8` (`snowfall_sum` par jour ; `mtToday` = indice d'aujourd'hui, heure de Paris ; `bnSum`, `bnData`). Cache `montain-meteo2`. Estimation de modèle, jamais présentée comme une mesure. Aussi sur les fiches fond, raquettes, massifs (même `meteoBlocks`). Cache `montain-map-v1.2b`.

## Fond IGN seul (16 déc. 2026)
- Fi : garder uniquement le fond IGN et retirer ce qu'on avait « peint » (noms des villes, routes, lacs). Choix « Relief » retiré du panneau : il reste **Plan IGN · Photo IGN** (un ancien choix `relief` gardé devient `plan`). Notre relief reste dessous comme secours (tuile manquante, pas de réseau).
- Avec le Plan IGN : villes (`vi`), routes, lacs (et le Léman), courbes masqués (`IGNDUP`, `body.ign-plan`) et leurs interrupteurs cachés dans Calques ; l'interrupteur « Relief » est toujours caché. Avec Photo IGN, ces calques restent proposés (la photo n'a pas de noms). Pistes, remontées, stations, sommets, cols, points utiles, mes points : inchangés.
- `setFdc` relance `applyLays()` (avant, passer de Plan à Photo ne réaffichait pas les calques). Cache `montain-map-v1.2c`.

## Recherche des villages et lieux-dits (IGN, 16 déc. 2026)
- Fi : taper un village (pas seulement les 73 stations et 107 villes de data.js) doit le trouver. Service de recherche de l'IGN (Géoplateforme, `data.geopf.fr/geocodage/completion`, sans clé, `type=PositionOfInterest&terr=73,74,38`) : communes, villages, lieux-dits, sommets, cols…
- `geoFetch(raw,loc,done)` (attente 280 ms, requête précédente annulée, cache `GEO.c` en mémoire), seulement les lieux dont le nom contient les mots tapés (sinon 4 premiers), doublons commune / lieu-dit retirés, communes d'abord. Rien sans réseau ni en mode plan (`geoCan`).
- Barre de la carte : nos résultats d'abord, puis « Villes, villages et lieux-dits (IGN) » (`sugDraw`, `k:"g"`). Explorer (alpin) : section sous les stations (`#xgeo`, `EXG`, boutons `.xgp`). Toucher = `goPlace(o)` : carte complète (quitte la zone `Z2`), zoom sur le lieu, repère rose avec le nom (`#L-gq`, `drawGeoPin`, effacé par ×).
- sw.js ne garde plus que les tuiles (`/wmts`) dans `montain-ign`, pas les réponses de recherche. Cache `montain-map-v1.2d`.

## Calques du fond de carte masqués (16 déc. 2026)
- Fi : « cache ces filtres et désélectionne-les par défaut pour le moment, pour alléger la carte et fluidifier ». `FDOFF` = courbes, sommets, villes, lacs, autoroutes, nationales, départementales, cols : forcés à 0 à chaque ouverture (même si `savoie-lays` les avait allumés) et interrupteurs cachés. Le groupe s'appelle « Sur la carte » (reste : Mes points ; Noms des pistes quand la puce Noms n'est pas là). Relief gardé allumé mais caché (secours sous l'IGN sans réseau).
- `sommets-savoie.js` et `routes-osm.js` ne sont plus chargés tant que ces calques sont éteints (startLazy, zone2d). Choisir une ville dans la recherche n'allume plus le calque Villes. Pour les remettre : retirer la clé de `FDOFF`. Cache `montain-map-v1.2e`.

## Épaisseur des pistes au zoom (16 déc. 2026)
- Fi : pistes trop fines en zoom fort. Largeur des pistes `.pv` = 0,5/u px, entre 1,8 et **8 px** (avant plafonnée à 3,6) ; liseré `.pcase` = largeur + max(2,6 ; 55 %). Remontées (`.lv-*`) et tirets (hors-piste, liaisons) grossis du même facteur `f` (×1 à ×1,9). Vue d'ensemble inchangée. Ski de fond non touché (lignes côte à côte, `FGAP`). Cache `montain-map-v1.2f`.
- (16 déc., suite) Fi : « toujours trop petit ». Pistes : 0,7/u px, de 1,8 à **14 px** ; remontées ×1 à ×2,4. Ski de fond : facteur `fondZ(u)` (×1 à ×2,6, variable CSS `--fz` sur `#L-fd`) sur l'épaisseur des lignes, des liserés et l'écart entre lignes parallèles.
- Numéro de version `APPV` (« À propos et sources » dans Réglages, soleil de l'accueil) pour vérifier sur le téléphone que la nouvelle version est arrivée : **l'augmenter avec le cache de sw.js**. À l'ouverture, l'appli demande une mise à jour de sw.js ; si une nouvelle version prend la main dans les 15 premières secondes, la page se recharge, sinon message « Nouvelle version prête ». Cache `montain-map-v1.2g`, `APPV` 1.2g.

## Carte plus fluide sous l'IGN (16 déc. 2026)
- Fi : carte floue et pastille « Itinéraires raquettes… » en bas à gauche, 3D pas fluide. Cause 2D : à l'ouverture de la carte, `relief.js` (1,9 Mo) + `relief-hd.js` (3,2 Mo) se téléchargeaient alors qu'ils sont invisibles sous l'IGN, et prenaient la connexion aux images IGN.
- `startLazy` : relief détaillé (`hd`) seulement en mode plan ou sans réseau (événement `offline` → relief + hd en secours) ; `relief.js` chargé 5 s après le reste (altitudes, 3D, GPX). `zone2d` ne dessine plus le relief de la zone en 2D quand le réseau est là.
- 3D de toute la carte : les deux passes de `ignCanvas` tombaient au même zoom (10) → 64 images téléchargées deux fois, texture renvoyée toutes les 0,7 s (gels de 0,2–0,4 s sur téléphone). `ignZ()` : une seule passe si les zooms sont égaux ; rafraîchissements espacés (`every` : 0,9 s passe rapide, 1,5 s / 2,5–3 s téléphone pour la passe détaillée et le morceau détaillé). Mesure (téléphone simulé ×4) : 10 gels → 6 à l'ouverture.
- Cache `montain-map-v1.2h`, `APPV` 1.2h.
- (16 déc., soir) 3D de près sur téléphone : plaques mélangées net / flou (captures de Fi). Cause : relief de base de toute la carte construit avec 1 point sur 2 sur téléphone (`terrainGeo(REL,2)`), morceau détaillé `ignPatch` avec tous les points → deux surfaces différentes qui se croisent. Le morceau suit maintenant les mêmes points (`st`, indices alignés sur 2) et un décalage de profondeur plus fort. Reproduit puis corrigé en téléphone simulé. Cache `montain-map-v1.2i`, `APPV` 1.2i.
- (16 déc., soir) Fiche sur la carte (captures de Fi) : « Val d&#39;Arly » (sous-titre `#csub` écrit en texte brut alors que `show()` passe `esc()` : `openSheet` décode maintenant les entités) ; boutons du bas cachés par la barre : l'espace réservé faisait 62 px fixes, la barre est plus haute sur son téléphone (texte agrandi). Hauteur réelle mesurée (ResizeObserver sur `nav.hbar` → `--barh`). Cache `montain-map-v1.2j`, `APPV` 1.2j.
- (16 déc., soir) Fi : boutons du bas de la fiche toujours cachés en 1.2j. `sheetFit()` (à l'ouverture de `#sheet` / `#itp`, au redimensionnement, quand la barre change de taille) : calcule le bas de la fiche depuis son cadre (sans l'animation) et la remonte au-dessus du haut réel de `nav.hbar` (`style.bottom` + `maxHeight`). Couvre aussi une page plus haute que l'écran visible. Attention : `offsetParent` vaut toujours null pour un élément `position:fixed` (ne pas s'en servir pour tester la barre). Cache `montain-map-v1.2k`, `APPV` 1.2k.
- (16 déc., soir) Fi : pistes trop fines en 3D. Les `THREE.Line` font toujours 1 pixel (WebGL ignore `linewidth`). Pistes et remontées dessinées en rubans « largeur écran » : `fatMat(couleur, tirets, échelle)` (ShaderMaterial, largeur = clamp(34/distance, 2,4, 13) px, ×0,55 pour les remontées, tirets par `ld`, `side:DoubleSide` obligatoire) + `fatLines(lignes, mat)` (un seul maillage par couleur et par domaine). Les `THREE.Line` restent, invisibles (`colorWrite:false`), pour toucher une piste. `FSZ` créé à la demande (three.js n'est pas chargé au démarrage). Cache `montain-map-v1.2l`, `APPV` 1.2l.

## Météo / webcams sur réseau faible (16 déc. 2026, soir)
- Fi : météo, bulletin neige et webcams restaient parfois sur « Chargement… ». Cause : `fetch` sans limite de temps (réseau de montagne). `fetchT(u,o,ms)` : coupe à 12 s, réessaie une fois. Météo : sans réponse, la dernière météo gardée (< 12 h) est affichée avec sa date ; sinon message + bouton « Réessayer » (`.mretry`). Webcams : « Chargement des webcams… », puis même bouton.
- Version 1.2m.
- (16 déc. soir) Bulletin neige : Fi ne comprenait pas les cumuls. Ajout d'un tableau **Jour par jour** (`bnDays`, 7 jours passés grisés, aujourd'hui surligné, 7 jours de prévision) : neige en bas, neige en haut, pluie en bas (`rain_sum` ajouté à l'appel Open-Meteo). Les cumuls restent dessous, titrés « Total déjà tombé / Total prévu ». Version 1.2n.
- (16 déc. soir) Météo détaillée (Fi : « comme le bulletin neige ») : bouton « Voir la météo détaillée » (`.mtgo`) → `mtOpen(nom,o)` : prochaines heures en haut (toutes les 3 h : temps, température, neige / pluie, vent), limite du gel (`freezing_level_height`), 7 jours (min / max en haut et en bas, neige, pluie, rafales), lien bulletin d'avalanche. Appel Open-Meteo : `hourly=…&past_hours=1&forecast_hours=30` ajouté.
