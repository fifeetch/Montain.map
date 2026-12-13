# Projet Savoie – consignes pour Claude

## Contexte

- L'utilisateur s'appelle Fi. Il n'est pas développeur : explique chaque étape simplement, en français.
- Le projet est une carte interactive du ski en Savoie (73), Haute-Savoie (74) et Isère (38), avec les stations, les villes de plus de 5 000 habitants, les grands axes routiers, les lacs, des points personnels et une vue 3D.
- Il s'agit d'une page statique en HTML, CSS et JavaScript, sans build ni framework. Elle doit continuer à fonctionner par un simple double-clic sur `index.html`.

## Structure

- `index.html` contient le style, la carte SVG (2D), la vue Three.js r128 (3D, chargée à la demande depuis `lib/`, avec cdnjs en secours), les calques et l'ajout de points (stockés en localStorage sous `savoie-points`).
- Interface (chantier 1, déc. 2026) : en-tête titre + recherche avec suggestions ; sous 900 px, barre d'onglets en bas (Carte / Stations / Mes points) et le panneau `#side` passe en plein écran ; au-dessus de 900 px, `#side` est une colonne à gauche. Bouton « Calques » (interrupteurs, clés `st pi vi au ro la mi re`, sauvegardés sous `savoie-lays`), bouton 2D/3D, fiche en panneau bas (`openSheet`, glisser pour fermer), aide en 3 bulles (`savoie-aide-vue`).
- Les calques `pi` (pistes) et `re` (relief) sont grisés tant que `window.DOMAINES` / `window.RELIEF` n'existent pas.
- `window.APP` expose quelques fonctions (projection, `openSheet`, `tapHandlers`, `onSet`…) pour les modules ajoutés ensuite.
- `data.js` contient toutes les données. La projection est équirectangulaire (`PROJ`) : x = (lon − lon0)·cos(45,5°)·SX et y = (lat0 − lat)·SX, avec une largeur de 1000 unités.
- La page est aussi publiée comme artefact sur claude.ai. Celui-ci bloque les images et requêtes vers d'autres sites : toute donnée doit donc être embarquée dans les fichiers du projet (pas de tuiles distantes).

## Prochaine étape demandée : le vrai relief en 3D

Fi veut voir les montagnes et les vallées en 3D, pas des colonnes.

1. Télécharger un modèle numérique de terrain couvrant lon 4,65–7,30 et lat 44,62–46,52, par exemple les tuiles AWS Terrain Tiles au format terrarium (`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`, zoom 9 ou 10).
2. Le rééchantillonner en une grille d'environ 512×512, puis l'enregistrer dans `relief.js` (Uint16 en base64) pour qu'il reste embarqué.
3. Dans `init3d()`, remplacer la base extrudée par un `PlaneGeometry` déplacé par l'altitude (avec une exagération verticale d'environ ×1,5), coloré selon l'altitude (vert, puis roche, puis neige au-dessus de 2 500 m), et découpé ou assombri hors des 3 départements.
4. Poser stations, villes, routes et points sur la surface en lisant l'altitude dans la grille, et remplacer les colonnes des stations par des pastilles avec leur nom.
5. Garder la vue 2D intacte.

## Vérifications

- Les chiffres des stations (altitudes, km) sont approximatifs : les marquer comme tels ou les vérifier sur les sites officiels.
- Les tracés routiers sont simplifiés et placés à la main : ils peuvent être remplacés par des tracés OpenStreetMap simplifiés.
