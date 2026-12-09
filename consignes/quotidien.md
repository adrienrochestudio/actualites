# Édition du jour : consignes

Tâche « Actualités », chaque jour à 5h53, heure de Paris : d'abord l'édition du jour des deux profils (ce fichier). Puis, une fois l'édition du jour en ligne et l'historique envoyé :
- le samedi, l'édition IA selon `consignes/ia.md` ;
- le dimanche, l'édition de la semaine selon `consignes/hebdo.md`.
Ces deux éditions restent séparées : un échec de l'une ne remet pas en cause l'édition du jour déjà publiée.

Fichiers à lire : celui-ci, `consignes/ecriture.md`, `consignes/visuels.md`. Ne charger aucun skill. Format du JSON : `FORMAT.md`.

## Deux profils, une seule rédaction

- `fr` : Adrien, en français. `pt` : Ana, en portugais du Brésil.
- On écrit une seule fois, en français, une édition de base (`base.json`) avec les rubriques des deux profils. La version d'Ana est la traduction de ses rubriques, faite à la fin.

| Adrien (fr) | Ana (pt) |
|---|---|
| Une | Une |
| Monde | Monde |
| France | Brésil |
| Brésil | France |
| Le chiffre du jour | Politique du Brésil |
| Comprendre | Le chiffre du jour |
| Finance | Architecture |
| Cinéma | Cinéma |
| Environnement | Environnement |
| Carte expliquée | Carte expliquée |
| brèves | brèves |

Dans `base.json`, l'ordre n'a pas d'importance : `outils/profils.py` répartit et ordonne selon l'étiquette, qui doit être exactement celle du tableau.

## Ligne éditoriale

- S'informer sans le flux des médias qui parlent sans cesse des mêmes figures et des mêmes guerres. Pas Trump, Bolsonaro, Ukraine, Iran, sauf événement exceptionnel.
- Privilégier ce qui a un impact réel et reste peu traité : décisions, budgets, technologies, matières premières, infrastructures, sciences, régions peu couvertes.
- Pas d'alarmisme. Une information grave se traite par les faits et par ce qui est fait pour y répondre. Les avancées réelles ont leur place, sans tomber dans le tout positif : l'utile d'abord.
- À la pointe sur la technologie et la finance : nouveautés de la veille ou de la semaine, expliquées jusqu'au mécanisme.
- L'IA n'a plus de rubrique au quotidien : ses sujets vont dans l'édition IA du samedi (les noter en piste, étape 4). Une actualité IA peut faire la Une si elle domine le matin, et un mouvement de marché lié à l'IA peut entrer dans Finance.
- Équilibre : Monde change de région d'un jour à l'autre sur la semaine (voir `notions`). L'Europe, le Moyen-Orient, l'Asie et l'Amérique latine hors Brésil comptent autant que l'Afrique. Au plus un sujet de mines ou de métaux par semaine.
- Hiérarchie : un événement majeur (plus de 1 000 morts, séisme dans une grande ville, chute d'un gouvernement) va en Une ou en rubrique, jamais en brève seule.
- Une actualité ne fait qu'une rubrique : pas deux rubriques sur le même sujet, la même entreprise ou le même événement, ni deux sujets voisins le même jour (deux pays et le FMI, par exemple).

## Rubriques (longueurs en mots)

Les longueurs sont des plafonds : 15 % de plus au maximum, 75 % au moins (`publier.py` le contrôle). Écrire court :
- Paragraphes de 50 mots au plus, une idée et un fait chacun.
- Couper toute phrase sans chiffre, sans nom ni cause, et le contexte que le lecteur connaît déjà.
- Une rubrique trop longue se coupe ; on ne garde que ce qui répond à la question du plan.

Images : chaque rubrique d'actualité (Monde, France, Brésil, Politique du Brésil, Comprendre, Finance, Cinéma, Environnement, Architecture) porte une photo, un portrait ou un logo sous licence libre (`visuels.md`, Photos). Le Chiffre du jour (encart) et la Carte expliquée (sa carte) n'en ont pas. Graphiques : 3 au plus par édition, tous de types différents, cartes de lieux exceptées.

- **Une** (`une`, 80) : l'actualité brûlante du matin avec date, lieu et un chiffre. Pas un résumé de l'édition.
- **Monde** (320) : géopolitique ou géoéconomie hors du flux habituel : une décision, un accord, un budget, une élection, un marché de matières premières, expliqués jusqu'aux acteurs et à leurs intérêts.
- **France** (230) : politique, économie, société, sciences ou régions ; une décision ou un fait à impact réel, hors polémiques du jour.
- **Brésil** (230) : société, économie, culture, sciences, environnement. Pas la politique nationale.
- **Politique du Brésil** (230, Ana) : institutions, lois, budget, décisions des ministères, des États et des villes. Les figures nationales seulement quand une décision en découle. Pas de petites phrases ni de sondages.
- **Le chiffre du jour** (150, affiché en encart) : une statistique tirée de la publication d'origine (AIE, Eurostat, INSEE, FMI, OCDE, Banque mondiale, BRI, instituts nationaux, Our World in Data). Le titre est le chiffre avec son unité ; la première phrase dit ce qu'il mesure, où, quand et selon qui. Expliquer l'ordre de grandeur, le comparer, dire ce qui l'explique.
- **Comprendre** (400) : une notion de finance ou de géoéconomie expliquée à partir d'une actualité de la semaine, jusqu'au mécanisme, avec des intertitres rédigés. Sujet différent de Finance le même jour : aucun chiffre en commun.
- **Finance** (250) : d'abord les niveaux de clôture de la veille en `liste` (4 à 6 lignes : niveau exact, variation, source), puis une seule histoire expliquée jusqu'au mécanisme : une décision de banque centrale, une émission de dette, un résultat, un marché peu suivi (crédit, devises émergentes, matières premières, assurance). Pas deux jours de suite le même marché pour l'histoire.
- **Cinéma** (200) : l'industrie du cinéma et de l'audiovisuel, plutôt en France : financement, fréquentation, tournages, métiers, exploitation, distribution, plateformes. La fréquentation mensuelle du CNC se traite une fois par mois. Un prix ou un festival seulement avec des chiffres (budget, entrées, effet mesuré). Pas de classement du box-office.
- **Environnement** (250) : climat, énergie, biodiversité, pollution : un fait mesuré, l'étude ou les données d'origine (auteurs, méthode, résultat d'ensemble), ce qu'il change. Les solutions qui fonctionnent ont leur place.
- **Architecture** (200, Ana) : un projet, un bâtiment, un concours, un prix, l'urbanisme ou les matériaux, au Brésil ou ailleurs. Photo Wikimedia Commons obligatoire : choisir un sujet qui en a une. Une nouveauté sans photo libre passe en mention, et la rubrique porte sur un bâtiment ou un architecte lié qui en a une.
- **Carte expliquée** (200) : une seule carte (voir `visuels.md`), lue en détail : ce qu'elle représente, comment la lire, ce qu'on y voit d'étonnant, ce qui l'explique. Valeurs exactes tirées des données, jamais lues à l'œil. Sans lien obligatoire avec l'actualité.
- **Brèves** (`breves`), dans cet ordre : Portugal, Europe, Afrique, Amériques, Asie, Océanie. 2 ou 3 items par zone, une zone sans information notable est omise. Chaque brève donne la date, le lieu, un chiffre et le contexte pour être comprise seule (qui est qui, ce qui change). Une brève ne reprend pas un sujet des rubriques ni de la Une.
- **Quiz** (`quiz`) : 5 questions sur l'édition du jour, une sur les brèves, les autres sur des rubriques présentes dans les deux profils (Une, Monde, France, Brésil, Le chiffre du jour, Cinéma, Environnement, Carte expliquée), pour que le quiz traduit corresponde à l'édition d'Ana. Chaque question porte sur un fait ou un mécanisme expliqué (un chiffre, un acteur, une cause), pas sur un détail. 3 ou 4 choix plausibles, un seul juste (`reponse` : index à partir de 0, varié d'une question à l'autre), `explication` en une ou deux phrases.

## Déroulé

Dépendances : Pillow et matplotlib (`pip install pillow matplotlib` si l'import échoue). Au plus 15 recherches web et 20 lectures de page (WebFetch ou adresses demandées) ; les textes de la veille et les appels à Wikimedia Commons pour les images (deux tentatives par image) ne comptent pas.

0. Journal d'exécution : à chaque étape numérotée terminée, et à tout arrêt, `python3 outils/historique.py journal jour "<étape>" "<ok, ou cause exacte>"` (il pousse aussitôt). Ne jamais s'arrêter sans une ligne de journal qui donne la cause.
1. Historique : `git fetch origin +historique:refs/remotes/origin/historique`, `git worktree add -B historique historique origin/historique`, puis `python3 outils/historique.py notions` (notions, régions et sujets récents à ne pas refaire). Ne pas lire les fichiers de l'historique.
2. Veille : `git fetch origin veille && git worktree add veille FETCH_HEAD`, puis lire `veille/veille.txt` (sa première ligne donne l'heure). Si la branche manque ou a plus de 20 heures : WebSearch en mode extended, une requête par rubrique, jusqu'à 18 recherches au lieu de 15, et le noter au journal.
3. Choix et plan : un sujet par rubrique, de préférence parmi les articles qui ont un texte intégral et, à intérêt égal, celui qui a une image libre (lieu, bâtiment, personne). En cas de doute, `python3 outils/historique.py proche "sujet envisagé"`. Écrire `plan.txt` : rubrique, question, information centrale, source primaire, numéros de veille. Lire les textes : `python3 outils/veille.py texte <numéros>`. Les sources primaires hors veille : WebFetch, et si elle échoue, une seule `python3 outils/veille.py demander URL...` lancée maintenant.
4. Pistes : pour 1 à 3 sujets de fond repérés et non traités, `python3 outils/historique.py piste "thème" "sujet en une ligne" "url"`. Thèmes : Géopolitique, Environnement, Société, Finance, Technologie, Architecture, Politique du Brésil, IA (le thème IA nourrit l'édition du samedi).
5. Rédaction de `base.json` en français, toutes les rubriques des deux profils, les brèves et le quiz. Puis `python3 outils/historique.py verifier base.json` : changer tout sujet signalé PROCHE sans fait nouveau, retirer tout DOUBLON INTERNE.
6. Contrôle FR : `python3 outils/publier.py jour base.json --texte`. Traiter ce qu'il liste en MANQUES selon `ecriture.md` (trop long : couper des phrases ; trop court : faits ajoutés dans le corps, jamais un paragraphe de fin ; image manquante : la chercher) et relancer jusqu'à zéro. Puis l'audit sur `base.txt` (`--lang fr`) et la correction des alertes rouges dans le JSON. Les alertes « de plus » dans une comparaison chiffrée sont acceptées.
7. Relecture des faits : chaque chiffre, date et nom contre la source lue ; chaque fait de contexte durable contre une source récente ; chaque bonne réponse du quiz. Retirer ce qui n'est pas vérifiable.
8. `python3 outils/profils.py preparer base.json` : écrit `edition-fr.json` et `a-traduire.json` (les seuls textes d'Ana). Traduction selon `ecriture.md` dans `traduit.json` : mêmes clés, même nombre d'entrées, rien d'ajouté ni de retiré. Puis `python3 outils/profils.py assembler base.json traduit.json` (écrit `edition-pt.json`), `python3 outils/publier.py jour edition-pt.json --texte` et l'audit sur `edition-pt.txt` (`--lang pt`). Corriger les alertes rouges dans `traduit.json` et réassembler.
9. Publication des deux profils en un envoi : `python3 outils/publier.py jour edition-fr.json edition-pt.json --pousser`. Une image « laissée distante » n'est pas une erreur. S'il refuse pour des MANQUES, compléter et relancer ; `--forcer` seulement après 7h40, heure de Paris, pour ne pas manquer 8h. Si l'édition pt a échoué, publier `edition-fr.json` seul.
10. Historique : `python3 outils/historique.py ajouter base.json`, puis `python3 outils/historique.py envoyer`.

Relance : une exécution lancée alors que l'édition du jour est déjà en ligne est une relance voulue par Adrien, pour obtenir une meilleure édition. Refaire tout le déroulé et remplacer l'édition en ligne, sans exception. Les sujets de l'édition remplacée peuvent être repris, en mieux ; `historique.py` ignore déjà les lignes du jour et `ajouter` les remplace.

## En cas d'échec

Aucun mail ni message, jamais : tout passe par l'app et par la notification de fin de tâche.
- Accès git refusé : ne rien publier ; finir par une phrase qui donne le message d'erreur git exact.
- Aucune édition possible, après la veille puis au moins 6 recherches en mode extended : finir par une phrase qui donne la cause. L'édition de la veille reste en ligne.
- Une rubrique sans matière sourcée est omise. Une image introuvable après deux tentatives : prendre celle du lieu, de l'institution ou de la personne liée au sujet ; à défaut, la rubrique part sans image (`--forcer` après 7h40).
