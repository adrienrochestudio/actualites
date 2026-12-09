# Visuels : règles d'usage (jour, semaine, IA)

Les types et leurs champs sont dans `FORMAT.md` (Blocs d'image, Visuels de données) ; le détail des specs est dans `outils/visuels/`, à consulter seulement pour le type qu'on écrit. Ce fichier dit quand et comment s'en servir.

## Principe

Deux familles, deux règles.
- Photos, portraits, logos : une par rubrique d'actualité de l'édition du jour (voir Photos). Elle montre le lieu, l'objet ou la personne dont parle l'article.
- Graphiques : un graphique prouve quelque chose que le texte ne montre pas (une série, une référence, une comparaison). Sinon, pas de graphique. Édition du jour : 3 au plus.

## Quand ne pas en mettre

- Le visuel n'a que des noms, sans quantité.
- Toutes ses valeurs sont déjà dans les deux paragraphes voisins et il n'ajoute ni référence ni historique.
- Moins de 3 valeurs comparables et aucune référence extérieure ; une courbe de moins de 5 points.
- Le mécanisme est une suite linéaire : bloc `etapes` en texte, pas d'image.
- Jamais de cases reliées par des flèches : le type `schema` n'existe plus et `publier.py` le refuse. Une décomposition (« d'où viennent les 1,6 % ») se dessine en `cascade` (du montant de départ au montant d'arrivée, chaque contribution signée) ou en `empile` (parts d'un total).
- Carte d'une capitale seule, d'un pays connu ou d'un quartier (pour un site précis : une photo, ou rien).
- Logo d'une organisation connue, ou logo qui n'apprend rien (FMI, AWS, ESA).

## Ne jamais redire le texte

- Le visuel apporte au moins une donnée absente du texte : une référence (moyenne, France, seuil, objectif), une série dans le temps, d'autres pays ou entreprises.
- Le texte ne recopie pas les valeurs du visuel : il les commente (« deux fois la moyenne européenne »).
- `titre` : une phrase affirmative qui contient le chiffre ou la comparaison que le visuel prouve, 90 caractères au plus. Ce n'est ni le titre de la rubrique ni sa première phrase.
- `legende` : ce qu'il faut regarder (l'écart, la rupture, le point isolé), pas une redite du titre. Les `sources` donnent la date de la donnée.
- Valeurs exactes des sources, mêmes unités et même nature de mesure dans un visuel (pas de nominal à côté du réel).

## Variété

- Édition du jour : 3 graphiques au plus, tous de types différents (cartes de lieux exceptées).
- Semaine et IA : au moins 4 types différents parmi les visuels dessinés, 2 du même type au plus (cartes exceptées).
- Une même rubrique ne reprend pas le type de visuel de la veille quand un autre convient.

## Les deux types de rapport de conseil

- `tableau` : quand le lecteur doit comparer plusieurs lignes sur plusieurs mesures. 3 à 10 lignes, 4 colonnes de valeurs au plus pour le téléphone (`colonnes_tel` au-delà). Une seule ligne ou colonne en avant, celle dont parle l'article. `echelle` sur une colonne seulement si l'ordre des valeurs compte. Pas de tableau pour une seule mesure : c'est un `barres`.
- `matrice` : quand la position sur deux critères chiffrés dit quelque chose (forte croissance et petite part, gros et lent). 3 à 12 points, un seul en accent, `seuil` de chaque axe placé à une valeur qui a un sens (moyenne, zéro, objectif). Noms de quadrants de deux ou trois mots, ou aucun.

## Type adapté à chaque rubrique

Jour
- Une : une image seulement si elle nomme une personne ou une organisation peu connue (portrait, logo).
- Monde, France, Brésil, Politique du Brésil : `carte` des lieux peu connus, `courbe` ou `barres` avec référence pour un indicateur, `chronologie` de 4 à 8 étapes datées quand leur ordre compte (dessinée à pas régulier, les dates écrites donnent les intervalles), portrait d'une personne importante peu médiatisée.
- Le chiffre du jour : `echelle`, `points` ou `ecart` ; `barres` seulement avec une référence.
- Comprendre : `cascade` pour un montant qui se décompose, `courbe` pour un prix ou un taux, `tableau` pour comparer plusieurs pays ou acteurs sur deux à quatre mesures (taux, inflation, change pour un carry trade), `matrice` pour situer des acteurs sur deux critères chiffrés.
- Finance : toujours une `courbe` (au moins 5 points, annotation sur l'événement du jour).
- Cinéma : `courbe` (fréquentation, production), `cascade` (plan de financement d'un film), `empile` (parts de marché).
- Environnement : `courbe`, `ecart` (prévu contre mesuré), `echelle`, `carte`.
- Carte expliquée : une `choroplethe` pleine largeur, valeurs exactes tirées des données (CSV d'Our World in Data, voir plus bas), 4 pays annotés au plus, cadrage sur la région du propos, `lien` vers la carte interactive.
- Architecture : une photo Wikimedia Commons du bâtiment, architecte et année dans la légende.

Semaine
- `couverture` : une photo du lieu ou de l'objet du dossier, ou un visuel de données qui montre le sujet. Jamais une image d'illustration générique.
- Dans le corps : au moins deux visuels de données de types différents, plus une `carte` si des lieux peu connus sont cités.

IA
- Environnement : `echelle` (un campus en MW contre un réacteur ou une ville), `courbe` (consommation des data centers, prix de l'électricité), `ecart` (déclaré contre estimé, prévu contre mesuré), `barres` avec référence, `carte` des sites.
- Prospective : `barres` avec référence (offres d'emploi, salaires, postes), `ecart` (avant et après un accord), `points` (« 1 sur 41 »), `cascade` (un devis).
- Finance : `courbe` (dépenses d'investissement, prix par million de jetons), `empile` (parts de marché), `matrice` (valorisation contre croissance des revenus).
- Fonctionnement : `etapes` en texte pour un déroulé ; `echelle` (mémoire, watts, jetons) ; `surfaces` pour un rapport de 10 ou plus ; `cascade` pour ce qui reste d'un volume après filtres (« sur 2 millions de réponses, 1,6 million gardées ») ; `tableau` pour comparer des modèles sur plusieurs mesures.
- La voix de la semaine : portrait de la personne.

## Cartes

- Une `carte` par article, avec tous ses lieux dans `lieux` et au moins une ville de repère connue. Ville proche d'une frontière : préciser le pays (nom Natural Earth).
- Pas de carte dans un `duo`.

## Données d'Our World in Data

- Our World in Data sert de source de données, pas d'image : récupérer les valeurs dans le CSV filtré (`https://ourworldindata.org/grapher/<graphique>.csv?csvType=filtered&time=2015..latest`, le CSV complet est tronqué) par WebFetch ou `python3 outils/veille.py demander`, puis dessiner `choroplethe` ou `courbe`. Chercher le graphique sur `https://ourworldindata.org/search?q=<sujet>`. Crédit « Our World in Data, CC BY » et `lien` vers la version interactive.

## Photos, portraits, logos

- Édition du jour, quoi montrer : Monde, France, Brésil, Politique du Brésil : le lieu, le bâtiment de l'institution qui décide, ou le portrait de la personne qui décide. Finance : le siège de la banque centrale ou de l'entreprise, la place boursière, le port, la mine, l'usine. Comprendre : l'institution ou l'objet du mécanisme. Cinéma : le lieu de tournage, la salle, le studio (jamais d'affiche). Environnement : le site, l'espèce, l'installation mesurée. Architecture : le bâtiment.
- Licences libres uniquement (Wikimedia Commons), chargées par `"url"`. Jamais une image de presse, une affiche de film, la capture d'un produit commercial ni la photo d'une célébrité.
- Portrait (`"largeur": 360`) : une personne importante pour le sujet et peu médiatisée (un ministre des Finances africain, un juge, une chercheuse). Jamais Trump, Bolsonaro, Lula, Macron ni une figure vue partout. Légende : nom, fonction, pourquoi elle compte aujourd'hui.
- Logo (`"largeur": 240`) : seulement pour une organisation peu connue dont le nom revient dans tout l'article.
- Photo pleine largeur (`"largeur": 1100`) : un lieu, un bâtiment, un objet technique (data center, puce, port, mine).
- Recherche sur Commons avec WebFetch (pas curl) : `https://commons.wikimedia.org/w/api.php?action=query&list=search&srsearch=NOM&srnamespace=6&srlimit=5&format=json`, puis `https://commons.wikimedia.org/w/api.php?action=query&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=1100&format=json&titles=File:...` ; utiliser `thumburl` (`iiurlwidth=500` pour un portrait ou un logo), auteur et licence dans `credit`. Si Commons ne répond pas, la page Wikipédia du sujet (WebFetch) donne le nom du fichier de son illustration. `veille.py demander` ne marche pas sur l'API Commons (robots.txt). Pas plus de deux tentatives par image.
