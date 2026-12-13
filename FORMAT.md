# Format des contenus publiés

Contrat commun à `outils/publier.py` (production), `rendu.js` (app web) et `natif/` (app Mac).
Tout nouveau type de bloc s'ajoute ici d'abord, puis des trois côtés. `outils/verifier_app.py` échoue si un type listé ici n'est pas traité dans `rendu.js` et `natif/Sources/Vues.swift`.

## Trois contenus par profil

Sur la branche `pages`, pour chaque profil (`fr` Adrien, `pt` Ana) :
- `{profil}/edition/edition.json` : édition du jour (onglet Quotidien).
- `{profil}/hebdo/hebdo.json` : dossiers de la semaine, 7 pour `fr` et 5 pour `pt` (onglet Hebdomadaire).
- `fr/ia/ia.json` : veille IA de la semaine (onglet IA), profil `fr` seulement. Absent pour `pt` : l'onglet IA n'apparaît pas.

Les images de chaque contenu sont dans `img/` à côté du JSON.

## edition.json (jour)

```
{
  "langue": "fr" | "pt",
  "date_texte": "Mercredi 2 décembre 2026",
  "une": {"texte", "image"?: bloc image, "sources"},
  "rubriques": [{"etiquette", "titre", "couverture"?: bloc image (photo en tête), "pourquoi"?, "faits"?, "limites"?,
                 "blocs": [...], "sources", "note_sources"?}],
  "breves": [{"rubrique", "items": ["..."], "sources"}],
  "quiz": [{"question", "choix": ["..."], "reponse": index, "explication"}]   5 questions
}
```
Plus de champ `a_retenir` (les apps l'affichent encore s'il est présent dans une ancienne édition).

## hebdo.json (semaine)

```
{"date_texte", "date_texte_semaine",
 "sujets": [{"etiquette", "titre", "chapo", "couverture"?: bloc image ou carte, "blocs", "sources", "note_sources"?}]}
```

## ia.json (veille IA, samedi)

```
{
  "langue": "fr",
  "date_texte": "Samedi 5 décembre 2026",
  "semaine_texte": "Semaine du 28 novembre au 4 décembre 2026",
  "une": {"titre", "texte", "sources"},
  "rubriques": [
    {"id": "environnement" | "prospective" | "finance" | "fonctionnement" | "voix",
     "etiquette": "Environnement" | "Prospective" | "Finance" | "Fonctionnement" | "La voix de la semaine",
     "titre", "chapo", "minutes", "blocs", "sources", "note_sources"?}
  ],
  "quiz": [5 questions, même format]
}
```
Ajoutés par `publier.py` à chaque contenu : `date` (AAAA-MM-JJ), `publie` (horodatage), `genre` (`jour`, `semaine`, `ia`).

## Champs communs

- `sources` : `[{"titre": "nom court du média", "url": "https://..."}]`. URL https obligatoire.
- Textes en texte brut, sans gras ni `**`.

## Modèle d'article (déc. 2026, inspiré d'Axios : court, aéré, lisible en diagonale)

Champs d'article facultatifs pour les trois contenus, obligatoires pour les rubriques d'actualité du jour (`publier.py`) :
- `couverture` : bloc image (photo, portrait ou logo) affiché en tête, au-dessus de l'étiquette. Semaine : peut aussi être un visuel de données.
- `pourquoi` : une phrase, 30 mots au plus. Affichée sous le titre, précédée de « Pourquoi ça compte » (pt : « Por que importa »).
- `faits` : 3 à 5 lignes de 25 mots au plus. Affichées en tirets sous « Les faits » (pt : « Os fatos »).
- `limites` : 70 mots au plus. Affiché après le corps, précédé de « Oui, mais » (pt : « Sim, mas ») : efficacité réelle, critiques, ce qui peut décevoir. Dans « C'était mieux avant ? » : ce qui est vrai dans l'idée reçue.
Ordre d'affichage : couverture, étiquette, titre, pourquoi, faits, blocs, limites, sources.

## Blocs de texte

- `p` : `{"texte"}`
- `sous_titre` : `{"texte"}` (titre rédigé, jamais une étiquette)
- `liste` : `{"items": ["..."]}`
- `chiffre` : `{"valeur": "24 %", "texte": "du cuivre mondial"}`. Chiffre en exergue, en grand : valeur de 12 caractères au plus, texte de 10 mots au plus.
- `etapes` : `{"titre"?, "pas": [{"titre", "detail"}]}`. Mécanisme linéaire en texte natif, liste numérotée. Jamais d'image.
- `suite` : `{"titre"?, "minutes"?, "blocs": [...]}`. Approfondissement replié derrière « Lire la suite » (web : `<details>`, Mac : bouton qui déplie). Ne contient pas d'autre `suite`.

## Blocs d'image

- `image` : `{"nature": "portrait|logo|photo|donnees", "url" | "fichier", "largeur", "legende", "lien"?, "credit"?}` (inchangé)
- `duo` : `{"elements": [deux blocs image]}` (inchangé ; plus de carte dans un duo)

## Visuels de données (dessinés à la publication)

Types : `courbe`, `barres`, `ecart`, `cascade`, `points`, `echelle`, `surfaces`, `empile`, `chronologie`, `carte`, `choroplethe`, `matrice`, `tableau`.

Le type `schema` (rectangles et flèches) n'existe plus : `publier.py` le refuse. Une décomposition (« d'où viennent les 1,6 % ») s'écrit en `cascade` (pont de A vers B, contributions positives et négatives) ou en `empile` (parts d'un total) ; une comparaison chiffrée en `tableau` ; un positionnement sur deux axes en `matrice` ; un déroulé en bloc `etapes` (texte). Les apps ignorent un ancien `schema` encore présent dans une édition publiée.

Rédigés par la tâche avec leurs données (specs détaillées dans `outils/visuels/__init__.py`). Communs à tous :
- `titre` : phrase affirmative qui contient le chiffre ou la comparaison que le visuel prouve. 90 caractères au plus.
- `legende`? : ce qu'il faut regarder, pas une redite du titre.
- `sources` : obligatoires.

Ajoutés par `publier.py` après dessin :
- `src` : PNG pour téléphone (affiché à 350 pt de large, 1050 px).
- `src_large` : PNG pour grand écran (affiché à 680 pt de large au plus, 1360 px).
- `ratio` : hauteur / largeur du PNG `src_large` (et `ratio_tel` pour `src`), pour réserver la place avant chargement.

Affichage dans les deux apps, pour tout visuel : `titre` en texte natif au-dessus (style sous-titre de figure), l'image (`src` sur téléphone, `src_large` au-delà de 600 pt de colonne ; web : `srcset`), puis `legende` et `sources` en note. L'image est agrandissable comme aujourd'hui. Un visuel sans `src` n'est pas affiché.

Deux types ajoutés :
- `matrice` : nuage de positionnement 2x2 (deux axes nommés et chiffrés, quadrants nommés, points étiquetés, un accent, taille de bulle facultative).
- `tableau` : tableau de comparaison chiffré (lignes, colonnes, une ligne ou une colonne en avant, échelle de couleur discrète facultative par colonne). 4 colonnes de valeurs au plus sur téléphone.
Pour les apps, ce sont des visuels comme les autres : `titre`, image `src` ou `src_large`, `legende`, `sources`.

Ancien `carte` (`ville`, `lat`, `lon`) : converti par `publier.py` en `carte` à un lieu.
