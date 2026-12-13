# Savoie – carte interactive du ski

Carte interactive de la Savoie, de la Haute-Savoie et de l'Isère : stations de ski, plan des pistes des 3 Vallées, villes de plus de 5 000 habitants, grands axes routiers, lacs, grands sommets, points personnels et vrai relief, en 2D ou en 3D.

## Ouvrir la carte

Double-clique sur `index.html` : la carte s'ouvre dans ton navigateur. Il n'y a rien à installer et elle marche même sans Internet.

## Utiliser la carte

- **Rechercher** : tape le nom d'une station, d'une ville ou « 3 Vallées » dans la barre du haut, puis choisis un résultat : la carte zoome dessus et ouvre sa fiche.
- **Sur téléphone**, la barre du bas a trois onglets : *Carte*, *Stations* (la liste avec les filtres de taille, département et secteur) et *Mes points*.
- **Calques** (bouton en haut à droite) : interrupteurs pour afficher ou masquer stations, pistes, villes, autoroutes, routes, lacs, tes points et le relief.
- **3D / 2D** : le gros bouton sous « Calques ». En 3D, glisse pour te déplacer ; deux doigts (ou clic droit) pour tourner, pincer (ou molette) pour zoomer.
- **Fiches** : elles montent du bas de l'écran ; glisse-les vers le bas (ou touche ×) pour les fermer.
- **Plan des pistes** : sur la fiche d'une station des 3 Vallées, le bouton « Plan des pistes » zoome sur le domaine. Touche une piste ou une remontée pour voir sa fiche. La légende se replie d'un clic.
- La première visite affiche une aide en 3 bulles, qui ne revient plus ensuite.

## Les fichiers

| Fichier | Rôle |
|---|---|
| `index.html` | La page : interface, carte 2D, vue 3D, calques, recherche, ajout de points |
| `data.js` | Contours des départements, stations, villes, routes, lacs, sommets |
| `relief.js` | Les altitudes du terrain (toute la zone, plus une grille plus fine pour les 3 Vallées) |
| `pistes-3vallees.js` | Les pistes et remontées des 3 Vallées |
| `lib/` | three.js r128 (licence MIT), pour la 3D sans Internet |
| `outils/` | Petits programmes pour régénérer le relief et les plans des pistes |
| `CLAUDE.md` | Les consignes pour Claude Code |

## Modifier les données

Tout se passe dans `data.js` :

- **Stations** (`const S`) : `[nom, latitude, longitude, secteur, taille p/m/g, altitudes, km de pistes, domaine, département]`
- **Villes** (`const V`) : `[nom, latitude, longitude, population, département]`
- **Routes** (`const AU` pour les autoroutes, `const RO` pour les routes principales) : `[nom, [[longitude, latitude], ...]]`
- **Sommets** (`const SOM`) : `[nom, latitude, longitude, altitude]`

Pour ajouter un domaine skiable (Paradiski, Espace Killy…), voir la section « Plans des pistes » de `CLAUDE.md` : un fichier `pistes-xxx.js` par domaine.

## Sources

- Contours des départements et des communes : projet open source *france-geojson* (gregoiredavid), d'après l'IGN
- Population : recensement INSEE, via le paquet `@etalab/decoupage-administratif`
- Pistes et remontées : © contributeurs OpenStreetMap (licence ODbL), via OpenSkiMap
- Relief : AWS Terrain Tiles (Mapzen), d'après SRTM et d'autres sources ouvertes
- Stations, sommets et routes : saisis à la main, chiffres approximatifs à vérifier

## Vue Été (Savoie)

En vue Été, la carte montre les sentiers de randonnée et de VTT, les refuges et plus de 1 000 sommets de Savoie, issus d'OpenStreetMap (`rando-savoie.js`, régénéré avec `outils/rando.py`). Zoome pour voir apparaître les itinéraires, puis les sentiers (couleur selon la difficulté). Touche un sentier, un refuge ou un sommet pour ouvrir sa fiche.

## Routes et cols

Les routes viennent d'OpenStreetMap (`routes-osm.js`, régénéré avec `outils/routes.py`) : autoroutes, routes nationales, départementales et cols routiers, chacun avec son interrupteur dans « Calques ». Touche un col pour voir son altitude.

## Plan des pistes d'un domaine (hors ligne)

`plan-3vallees.html`, `plan-7laux.html` et `plan-sybelles.html` sont les plans de chaque domaine seul, en 2D et en 3D, dans un seul fichier qui marche sans Internet. Pour un autre domaine : ajouter son fichier `pistes-<id>.js` (et sa grille de relief fine), puis lancer `python3 outils/plan.py <id>`.

Sur téléphone, le plus simple est de publier le dépôt avec GitHub Pages, d'ouvrir `https://<compte>.github.io/montain.map/plan-3vallees.html` puis « Ajouter à l'écran d'accueil » : le plan reste ensuite disponible sans réseau.

## Sur les pistes

Les plans des 7 Laux et des Sybelles montrent les remontées avec un pictogramme par type, et les points utiles (restaurants, bars, toilettes, secours, parkings, forfaits, écoles et locations de ski…), filtrables dans « Calques ». Le bouton « Me localiser » affiche ta position GPS : il marche quand la carte est ouverte depuis son adresse https (GitHub Pages), pas depuis un fichier ouvert directement.
