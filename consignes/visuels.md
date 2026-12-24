# Visuels : règles d'usage (jour, semaine, IA)

Les types et leurs champs sont dans `FORMAT.md` (Blocs d'image, Visuels de données) ; le détail des specs est dans `outils/visuels/`, à consulter seulement pour le type qu'on écrit. Ce fichier dit quand et comment s'en servir.

## Principe

Deux familles, deux règles.
- Photos, portraits, logos : une par rubrique d'actualité de l'édition du jour, en `couverture` (voir Photos). Elle montre le lieu, l'objet ou la personne dont parle l'article. Une personne ou une organisation qui revient dans l'article a son portrait ou son logo, dans le corps (`image` ou `duo`).
- Graphiques : un graphique prouve quelque chose que le texte ne montre pas (une série, une référence, une comparaison). Sinon, pas de graphique. Édition du jour : 2 au plus par rubrique, 5 au plus par édition.
- Plutôt que d'écrire une suite de chiffres (« en juin l'inflation était de…, en juillet… »), les mettre dans un graphique et commenter le mouvement en une phrase.
- Chiffre en exergue (bloc `chiffre`) : un par article au plus, le chiffre central (« 24 % du cuivre mondial »). Pas un chiffre déjà en grand dans le titre (Chiffre du jour).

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

- Édition du jour : 2 graphiques au plus par rubrique, 5 au plus par édition, 2 du même type au plus (cartes de lieux exceptées).
- Semaine et IA : au moins 4 types différents parmi les visuels dessinés, 2 du même type au plus (cartes exceptées).
- Une même rubrique ne reprend pas le type de visuel de la veille quand un autre convient.

## Les deux types de rapport de conseil

- `tableau` : quand le lecteur doit comparer plusieurs lignes sur plusieurs mesures. 3 à 10 lignes, 4 colonnes de valeurs au plus pour le téléphone (`colonnes_tel` au-delà). Une seule ligne ou colonne en avant, celle dont parle l'article. `echelle` sur une colonne seulement si l'ordre des valeurs compte. Pas de tableau pour une seule mesure : c'est un `barres`.
- `matrice` : quand la position sur deux critères chiffrés dit quelque chose (forte croissance et petite part, gros et lent). 3 à 12 points, un seul en accent, `seuil` de chaque axe placé à une valeur qui a un sens (moyenne, zéro, objectif). Noms de quadrants de deux ou trois mots, ou aucun.

## Type adapté à chaque rubrique

Jour
- Une : une image seulement si elle nomme une personne ou une organisation peu connue (portrait, logo).
- Monde, France, Brésil, Politique du Brésil : `carte` des lieux peu connus, `courbe` ou `barres` avec référence pour un indicateur, `chronologie` de 4 à 8 étapes datées quand leur ordre compte (dessinée à pas régulier, les dates écrites donnent les intervalles), portrait d'une personne importante peu médiatisée.
- Le chiffre du jour : deux graphiques possibles, le chiffre dans sa série (`courbe` sur 10 ans ou plus, par exemple l'inflation mois par mois comparée aux années précédentes) et sa comparaison (`barres` d'autres pays, `ecart`, `echelle`, `points`).
- L'événement : un graphique qui donne le recul (la série longue, le résultat comparé aux élections précédentes, la chute replacée dans l'historique).
- Patrimoine : `courbe` (taux, rendements sur longue période), `cascade` (ce que coûte un achat immobilier, ce que rapporte un placement après frais et impôts), `tableau` (comparer des placements sur rendement, risque, fiscalité, disponibilité).
- C'était mieux avant ? : une `courbe` longue obligatoire, une seconde (`barres`, `ecart`) si elle apporte une comparaison.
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
- La tâche n'atteint pas Wikimedia Commons : les images passent par GitHub Actions. `python3 outils/veille.py images "requête" ...` (12 requêtes au plus par demande, deux demandes au plus par édition) cherche l'image principale de la page Wikipédia du sujet puis Commons, ne garde que les licences libres et télécharge jusqu'à 3 candidats par requête dans `lectures/images/`, avec auteur, licence et page dans `lectures/images.json`. Requêtes : le nom propre exact (personne, bâtiment, site, organisation), ou `File:<nom exact>` quand on le connaît. Regarder le candidat (Read) avant de le prendre. Dans le JSON : `"fichier": "lectures/images/gabriel-galipolo-3fa2c1.jpg"`, `credit` = `{"titre": "<auteur>, <licence>", "url": "<page>"}`.
