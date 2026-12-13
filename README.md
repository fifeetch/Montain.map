# Savoie – carte interactive du ski

Carte interactive de la Savoie, de la Haute-Savoie et de l'Isère : stations de ski, villes de plus de 5 000 habitants, grands axes routiers, lacs et points personnels, en vue 2D ou 3D.

## Ouvrir la carte

Double-clique sur `index.html` : la carte s'ouvre dans ton navigateur. Il n'y a rien à installer.

## Utiliser la carte

- **Rechercher** : tape le nom d'une station ou d'une ville dans la barre du haut, puis choisis un résultat : la carte zoome dessus et ouvre sa fiche.
- **Sur téléphone**, la barre du bas a trois onglets : *Carte*, *Stations* (la liste avec les filtres de taille, département et secteur) et *Mes points*.
- **Calques** (bouton en haut à droite) : interrupteurs pour afficher ou masquer stations, pistes, villes, autoroutes, routes, lacs, tes points et le relief.
- **3D / 2D** : le gros bouton sous « Calques » change de vue.
- **Fiches** : elles montent du bas de l'écran ; glisse-les vers le bas (ou touche ×) pour les fermer.
- La première visite affiche une aide en 3 bulles, qui ne revient plus ensuite.

## Les fichiers

| Fichier | Rôle |
|---|---|
| `index.html` | La page : mise en page, carte 2D, vue 3D, calques, ajout de points |
| `lib/` | three.js r128 (licence MIT), copié ici pour que la 3D marche sans Internet |
| `data.js` | Toutes les données : contours des départements, stations, villes, routes, lacs |
| `CLAUDE.md` | Les consignes pour Claude Code (contexte et prochaines étapes) |

## Modifier les données

Tout se passe dans `data.js` :

- **Stations** (`const S`) : `[nom, latitude, longitude, secteur, taille p/m/g, altitudes, km de pistes, domaine, département]`
- **Villes** (`const V`) : `[nom, latitude, longitude, population, département]`
- **Routes** (`const AU` pour les autoroutes, `const RO` pour les routes principales) : `[nom, [[longitude, latitude], ...]]`

## Sources

- Contours des départements et des communes : projet open source *france-geojson* (gregoiredavid), d'après l'IGN
- Population : recensement INSEE, via le paquet `@etalab/decoupage-administratif`
- Stations et routes : saisies à la main, chiffres approximatifs à vérifier
