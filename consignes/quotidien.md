# Édition du jour : consignes

Tâche « Actualités », chaque jour à 5h53, heure de Paris : l'édition du jour des deux profils (ce fichier), et rien d'autre. L'édition IA (samedi, `consignes/ia.md`) et l'édition de la semaine (dimanche, `consignes/hebdo.md`) ont chacune leur tâche planifiée, à 7h52, dans une session neuve : ne pas les enchaîner ici.

Fichiers à lire : celui-ci, `consignes/ecriture.md`, `consignes/visuels.md`. Ne charger aucun skill. Format du JSON : `FORMAT.md`.

## Deux profils, une seule rédaction

- `fr` : Adrien, en français. `pt` : Ana, en portugais du Brésil.
- On écrit une seule fois, en français, une édition de base (`base.json`) avec les rubriques des deux profils. La version d'Ana est la traduction de ses rubriques, faite à la fin.

| Adrien (fr) | Ana (pt) |
|---|---|
| Une | Une |
| L'événement | L'événement |
| Monde | Monde |
| France | Brésil |
| Brésil | France |
| Le chiffre du jour | Politique du Brésil |
| Comprendre | Le chiffre du jour |
| Finance | Architecture |
| Patrimoine | Cinéma |
| Cinéma | Environnement |
| Environnement | Carte expliquée |
| C'était mieux avant ? | |
| Carte expliquée | |
| brèves | brèves |

Dans `base.json`, l'ordre n'a pas d'importance : `outils/profils.py` répartit et ordonne selon l'étiquette, qui doit être exactement celle du tableau.

## Le lecteur et le choix des sujets

Adrien vit à Paris, travaille sur l'écologie du cinéma et de l'audiovisuel et sur l'impact de l'IA, et s'intéresse à la culture (littérature, cinéma, jazz, peinture, architecture), à la géopolitique, à la technologie et à l'économie. Il veut apprendre à investir et à gérer son argent. Il lit sur son téléphone, le matin. Ana lit l'édition en portugais du Brésil, avec le Brésil et l'architecture en plus.

Un sujet entre dans l'édition s'il passe au moins un de ces tests, sinon on en prend un autre ou la rubrique est omise :
- Il en parlerait le soir à un dîner (« tu savais que… »).
- Il change une décision qu'il peut prendre : argent, travail, vote, voyage, achat.
- Il explique quelque chose qu'il voit partout sans le comprendre.
- Il fera date : on en reparlera dans six mois.
Ne passent pas : un résultat technique sans conséquence pour lui (élections professionnelles d'une administration, résultat trimestriel d'une entreprise sans histoire), une statistique pour elle-même, un fait divers, un décompte de victimes sans explication.
Une rubrique n'est jamais remplie pour être remplie : huit bons articles valent mieux que douze. À l'inverse, L'événement, Patrimoine et C'était mieux avant ? sont dans chaque édition d'Adrien (voir plus bas).

## Ligne éditoriale

- Le but : qu'Adrien monte en compétence et comprenne le monde au point d'en parler avec recul. Après lecture, il doit pouvoir dire ce qui s'est passé, ce que ça change, pour qui, et si c'est une bonne ou une mauvaise nouvelle.
- Pertinence avant originalité : un fait qui change des choses (une élection, un krach, une loi, une publication de données attendue) passe avant une curiosité. Le sujet que tout le monde suivra la semaine prochaine doit être dans l'édition.
- S'informer sans le flux des médias qui parlent sans cesse des mêmes figures et des mêmes guerres. Pas Trump, Bolsonaro, Ukraine, Iran, sauf événement exceptionnel, qui va alors dans L'événement, avec du recul.
- Privilégier ce qui a un impact réel et reste peu traité : décisions, budgets, technologies, matières premières, infrastructures, sciences, régions peu couvertes.
- Pas d'alarmisme. Une information grave se traite par les faits et par ce qui est fait pour y répondre. Les avancées réelles ont leur place, sans tomber dans le tout positif : l'utile d'abord.
- À la pointe sur la technologie et la finance : nouveautés de la veille ou de la semaine, expliquées jusqu'au mécanisme.
- L'IA n'a plus de rubrique au quotidien : ses sujets vont dans l'édition IA du samedi (les noter en piste, étape 4). Une actualité IA peut faire la Une si elle domine le matin, et un mouvement de marché lié à l'IA peut entrer dans Finance.
- Équilibre : Monde change de région d'un jour à l'autre sur la semaine (voir `notions`). L'Europe, le Moyen-Orient, l'Asie et l'Amérique latine hors Brésil comptent autant que l'Afrique. Au plus un sujet de mines ou de métaux par semaine.
- Hiérarchie : un événement majeur (élection nationale, chute d'un gouvernement, krach ou chute de plus de 15 % d'un grand actif comme le Bitcoin, plus de 1 000 morts, séisme dans une grande ville) va en Une et en L'événement, jamais en brève seule.
- Regard critique partout (`ecriture.md`, Regard critique) : une annonce n'est pas une bonne nouvelle tant qu'on ne sait pas si elle marche.
- Une actualité ne fait qu'une rubrique : pas deux rubriques sur le même sujet, la même entreprise ou le même événement, ni deux sujets voisins le même jour (deux pays et le FMI, par exemple).

## Rubriques (longueurs en mots)

Modèle d'article (`FORMAT.md`, inspiré d'Axios), pour toutes les rubriques d'actualité (L'événement, Monde, France, Brésil, Politique du Brésil, Comprendre, Finance, Patrimoine, Cinéma, Environnement, Architecture) :
- `couverture` : la photo, le portrait ou le logo en tête (voir Images).
- `pourquoi` : une phrase de 30 mots au plus, ce qui fait que le lecteur doit le savoir. Pas une redite du titre.
- `faits` : 3 à 5 lignes de 25 mots au plus, chacune avec un chiffre, une date ou un nom. Le lecteur pressé s'arrête là et sait l'essentiel.
- Corps : 2 à 4 paragraphes courts sous des intertitres rédigés (ce qui change, pourquoi, qui décide), un bloc `chiffre` pour le chiffre central quand il y en a un, un ou deux graphiques s'ils prouvent quelque chose.
- `limites` (« Oui, mais ») : 70 mots au plus. Est-ce efficace, quel impact réel, qui critique et avec quel argument chiffré, ce qui pourrait décevoir. Jamais vide de fait.
Rien ne se répète : un fait des `faits` n'est pas redit dans le corps, le `pourquoi` ne redit pas le titre.

Les longueurs (corps, `pourquoi`, `faits` et `limites` compris) sont des plafonds : 15 % de plus au maximum, 75 % au moins (`publier.py` le contrôle). Écrire court :
- Paragraphes de 50 mots au plus, une idée et un fait chacun.
- Couper toute phrase sans chiffre, sans nom ni cause, et le contexte que le lecteur connaît déjà.
- Une rubrique trop longue se coupe ; on ne garde que ce qui répond à la question du plan.

Images : chaque rubrique d'actualité porte en `couverture` une photo, un portrait ou un logo sous licence libre, obtenus par `veille.py images` (`visuels.md`, Photos). Une personne citée qui compte (un élu, un dirigeant, une chercheuse) a son portrait ; une organisation peu connue, son logo (`duo` pour mettre les deux). Le Chiffre du jour (encart), C'était mieux avant ? et la Carte expliquée n'en ont pas. Graphiques : 2 au plus par rubrique, 5 au plus par édition, cartes de lieux exceptées.

- **Une** (`une`, 80) : un seul fait, le plus marquant du matin, avec date, lieu et un chiffre. Pas un résumé de l'édition ni une addition de plusieurs catastrophes ; un bilan de victimes n'y va que pour un événement majeur. Une publication que le monde de l'IA et de l'environnement attendait (données environnementales d'OpenAI, de Google) y a sa place.
- **L'événement** (350, les deux profils) : le fait majeur des dernières 24 heures, même s'il est partout dans les médias, traité avec du recul. Qui est la personne ou l'acteur au centre (parcours, ce qu'il a déjà fait, avec des chiffres) ; ce qu'il peut vraiment faire (majorité, budget, institutions) ; ce qui change, pour qui (gagnants et perdants chiffrés) ; bonne ou mauvaise nouvelle, et pour qui, en `limites`. Photo ou portrait, un graphique. Exemples : une présidentielle (le nouvel élu et sa politique probable), le Bitcoin qui perd 20 % (pourquoi, qui perd, ce que ça dit du marché). Pas le même sujet que la Une le même jour si un autre fait majeur existe ; sinon la Une le résume en 80 mots et L'événement l'explique.
- **Monde** (320) : géopolitique ou géoéconomie hors du flux habituel : une décision, un accord, un budget, une élection, un marché de matières premières, expliqués jusqu'aux acteurs et à leurs intérêts.
- **France** (230) : politique, économie, société, sciences ou régions ; une décision ou un fait à impact réel, hors polémiques du jour.
- **Brésil** (230) : société, économie, culture, sciences, environnement. Pas la politique nationale.
- **Politique du Brésil** (230, Ana) : institutions, lois, budget, décisions des ministères, des États et des villes. Les figures nationales seulement quand une décision en découle. Pas de petites phrases ni de sondages.
- **Le chiffre du jour** (150, affiché en encart) : une statistique tirée de la publication d'origine (AIE, Eurostat, INSEE, FMI, OCDE, Banque mondiale, BRI, instituts nationaux, Our World in Data). Le titre est le chiffre avec son unité ; la première phrase dit ce qu'il mesure, où, quand et selon qui. Expliquer l'ordre de grandeur, le comparer, dire ce qui l'explique.
- **Comprendre** (400) : une notion de finance ou de géoéconomie expliquée à partir d'une actualité de la semaine, jusqu'au mécanisme, avec des intertitres rédigés. Niveau : un lecteur cultivé qui n'est pas économiste. Une notion de base à la fois (ce qu'est un taux directeur, une obligation, un déficit), un exemple concret avec des chiffres simples (« si vous empruntez 100 000 euros… »), chaque terme technique défini dans la phrase où il apparaît, pas de chaîne de trois mécanismes. Un sujet qui exige plus de trois notions nouvelles se simplifie ou change. Sujet différent de Finance le même jour : aucun chiffre en commun.
- **Finance** (250) : d'abord les niveaux de clôture de la veille en `liste` (4 à 6 lignes : niveau exact, variation, source), puis une seule histoire expliquée jusqu'au mécanisme : une décision de banque centrale, une émission de dette, un résultat, un marché peu suivi (crédit, devises émergentes, matières premières, assurance). Pas deux jours de suite le même marché pour l'histoire.
- **Patrimoine** (250, Adrien, chaque jour, jamais omise) : la question suivante du programme `consignes/patrimoine.txt` (la première qui n'est pas dans `notions`), ou une question d'actualité quand il y en a une (taux, loi de finances, krach). Sources stables, toujours lisibles par `veille.py demander` : service-public.fr, impots.gouv.fr, AMF, Banque de France ; une seule source primaire suffit. Une question concrète d'argent personnel, en France, avec les chiffres en vigueur : investir en bourse (PEA, compte-titres, ETF, frais, fiscalité), immobilier (acheter sa résidence, investir pour louer, crédit, taux, frais de notaire), épargne de précaution, assurance-vie, se préparer à une crise (inflation, krach, chômage). Une question par jour, en progression : du plus simple au plus avancé, sans refaire une notion des 30 derniers jours (`notions`). Partir d'une actualité quand il y en a une (taux du livret A, taux de crédit du mois, krach). Sources : AMF, Banque de France, service-public.fr, impots.gouv.fr, INSEE, notaires de France, Observatoire Crédit Logement. Toujours les chiffres du jour (taux, plafonds, frais) et un exemple chiffré (« 200 euros par mois pendant 20 ans… »). Pas de conseil sur un titre ou un produit commercial nommé ; les risques et les frais en `limites`. Photo d'un lieu ou d'une institution (Bourse, Banque de France) en couverture.
- **Cinéma** (200) : l'industrie du cinéma et de l'audiovisuel, plutôt en France : financement, fréquentation, tournages, métiers, exploitation, distribution, plateformes. La fréquentation mensuelle du CNC se traite une fois par mois. Un prix ou un festival seulement avec des chiffres (budget, entrées, effet mesuré). Pas de classement du box-office.
- **Environnement** (250) : climat, énergie, biodiversité, pollution : un fait mesuré, l'étude ou les données d'origine (auteurs, méthode, résultat d'ensemble), ce qu'il change. Les solutions qui fonctionnent ont leur place.
- **Architecture** (200, Ana) : un projet, un bâtiment, un concours, un prix, l'urbanisme ou les matériaux, au Brésil ou ailleurs. Photo Wikimedia Commons obligatoire : choisir un sujet qui en a une. Une nouveauté sans photo libre passe en mention, et la rubrique porte sur un bâtiment ou un architecte lié qui en a une.
- **C'était mieux avant ?** (200, Adrien, chaque jour, jamais omise) : l'idée reçue suivante du programme `consignes/idees-recues.txt` (la première qui n'est pas dans `notions`), avec le jeu de données indiqué (CSV d'Our World in Data par `veille.py demander`). Une idée reçue du « c'était mieux avant », du retour à la tradition ou d'une thèse complotiste qui circule, démontée par les données. `titre` : l'idée reçue entre guillemets (« Avant, les familles restaient unies »). Le corps dit en deux phrases d'où vient l'idée et ce qu'elle oublie. Un graphique obligatoire : une courbe longue (au moins 50 ans quand la donnée existe, Our World in Data, INSEE, INED). `faits` : 3 arguments chiffrés à ressortir dans une discussion. `limites` : ce qui est vrai dans l'idée reçue, en une ou deux phrases, pour ne pas caricaturer. Ton calme, jamais méprisant envers ceux qui y croient. Thèmes : santé, violence, pauvreté, famille et place des femmes, travail, éducation, environnement, alimentation, vaccins, immigration (chiffres officiels seulement). Pas le même thème deux fois en 30 jours (`notions`).
- **Carte expliquée** (200) : une seule carte (voir `visuels.md`), lue en détail : ce qu'elle représente, comment la lire, ce qu'on y voit d'étonnant, ce qui l'explique. Valeurs exactes tirées des données, jamais lues à l'œil. Sans lien obligatoire avec l'actualité.
- **Brèves** (`breves`), dans cet ordre : Portugal, Europe, Afrique, Amériques, Asie, Océanie. 2 ou 3 items par zone, une zone sans information notable est omise. Chaque brève donne la date, le lieu, un chiffre et le contexte pour être comprise seule (qui est qui, ce qui change). Une brève ne reprend pas un sujet des rubriques ni de la Une.
- **Quiz** (`quiz`) : 5 questions sur l'édition du jour, une sur les brèves, les autres sur des rubriques présentes dans les deux profils (Une, Monde, France, Brésil, Le chiffre du jour, Cinéma, Environnement, Carte expliquée), pour que le quiz traduit corresponde à l'édition d'Ana. Chaque question porte sur un fait ou un mécanisme expliqué (un chiffre, un acteur, une cause), pas sur un détail. 3 ou 4 choix plausibles, un seul juste (`reponse` : index à partir de 0, varié d'une question à l'autre), `explication` en une ou deux phrases.

## Économie de jetons

Le coût d'une exécution vient surtout de la relecture du contexte à chaque étape : moins d'étapes et un contexte plus court.
- Lire peu : `veille.py texte` rend les 800 premiers mots (`--complet` seulement pour l'article principal d'une rubrique) ; une page lue par `demander` se lit par `veille.py extrait lectures/<fichier> [--cherche "mot"]`, jamais en entier. Pas de `cat` sur un texte long.
- Grouper : plusieurs commandes indépendantes dans un même appel, une seule demande `demander`, une seule demande `images`.
- Corriger sur place : après la première écriture du JSON, chaque correction (MANQUES, audit, relecture) se fait par Edit ciblé sur le passage concerné, jamais en réécrivant le fichier entier.
- Sous-agents (outil Agent, `model: "sonnet"`), qui partent d'un contexte vide : la traduction portugaise et le choix des images (voir le déroulé). Leur donner les fichiers et la consigne exacte, pas l'historique de la session.

## Déroulé

Dépendances : Pillow et matplotlib (`pip install pillow matplotlib` si l'import échoue). Au plus 8 recherches web (18 si la veille a échoué) et 20 lectures de page (WebFetch ou adresses demandées) ; les textes de la veille et les demandes d'images (`veille.py images`, deux au plus) ne comptent pas. WebFetch n'atteint souvent pas les sites : passer directement par `veille.py demander` pour les sources primaires.

0. Journal d'exécution : à chaque étape numérotée terminée, et à tout arrêt, `python3 outils/historique.py journal jour "<étape>" "<ok, ou cause exacte>"` (il pousse aussitôt). Ne jamais s'arrêter sans une ligne de journal qui donne la cause.
1. Historique : `git fetch origin +historique:refs/remotes/origin/historique`, `git worktree add -B historique historique origin/historique`, puis `python3 outils/historique.py notions` (notions, régions et sujets récents à ne pas refaire). Ne pas lire les fichiers de l'historique.
2. Veille : `git fetch origin veille && git worktree add veille FETCH_HEAD`, puis lire `veille/veille.txt` (sa première ligne donne l'heure). Si la branche manque ou a plus de 20 heures : `python3 outils/veille.py relancer` (GitHub Actions refait la veille, 10 min au plus), puis `git worktree remove --force veille`, `git fetch origin veille && git worktree add veille FETCH_HEAD` et relire. Seulement si la relance échoue : WebSearch en mode extended, une requête par rubrique, jusqu'à 18 recherches au lieu de 15, et le noter au journal. Dans tous les cas, une recherche web « actualité du jour » pour vérifier qu'aucun fait majeur (élection, krach, catastrophe, publication attendue) ne manque à L'événement.
3. Choix et plan : un sujet par rubrique, de préférence parmi les articles qui ont un texte intégral et, à intérêt égal, celui qui a une image libre (lieu, bâtiment, personne). En cas de doute, `python3 outils/historique.py proche "sujet envisagé"`. Écrire `plan.txt` : rubrique, question, information centrale, source primaire, numéros de veille. Lire les textes : `python3 outils/veille.py texte <numéros>`. Les sources primaires hors veille : WebFetch, et si elle échoue, une seule `python3 outils/veille.py demander URL...` lancée maintenant.
4. Pistes : pour 1 à 3 sujets de fond repérés et non traités, `python3 outils/historique.py piste "thème" "sujet en une ligne" "url"`. Thèmes : Géopolitique, Environnement, Société, Finance, Technologie, Architecture, Politique du Brésil, IA (le thème IA nourrit l'édition du samedi).
5. Images, par un sous-agent (Agent, `model: "sonnet"`) lancé dès que le plan est fait et pendant que la rédaction avance : lui donner la liste des rubriques avec le sujet de l'image voulue et cette consigne. Il fait une seule demande `python3 outils/veille.py images "requête 1" "requête 2" ...` (12 au plus : le lieu, le bâtiment ou la personne de chaque rubrique, un logo par organisation peu connue ; nom propre précis, « Gabriel Galípolo », « Morowali Industrial Park », ou nom de fichier exact « File:… »). Réponse en 2 à 5 minutes dans `lectures/index.txt` et `lectures/images.json` : jusqu'à 3 candidats par requête, le premier venant de la page Wikipédia du sujet. Regarder chaque candidat retenu (Read sur le fichier) et vérifier qu'il montre bien le sujet ; sinon le candidat suivant, ou une seconde demande avec une requête plus précise. Dans le JSON : `"couverture": {"nature": "photo" | "portrait" | "logo", "fichier": "lectures/images/gabriel-galipolo-3fa2c1.jpg", "largeur": 1100 (360 pour un portrait, 240 pour un logo), "legende": "...", "credit": {"titre": "<auteur>, <licence>", "url": "<page>"}}`. Le sous-agent rend, par rubrique, ce bloc `couverture` en JSON (ou « aucune » et la raison), rien d'autre ; la session principale ne regarde pas les images elle-même.
5 bis. Rédaction de `base.json` en français, toutes les rubriques des deux profils, les brèves et le quiz. Puis `python3 outils/historique.py verifier base.json` : changer tout sujet signalé PROCHE sans fait nouveau, retirer tout DOUBLON INTERNE.
6. Contrôle FR : `python3 outils/publier.py jour base.json --texte`. Traiter ce qu'il liste en MANQUES selon `ecriture.md` (trop long : couper des phrases ; trop court : faits ajoutés dans le corps, jamais un paragraphe de fin ; image manquante : la chercher) et relancer jusqu'à zéro. Puis l'audit sur `base.txt` (`--lang fr`) et la correction des alertes rouges dans le JSON. Les alertes « de plus » dans une comparaison chiffrée sont acceptées.
7. Relecture des faits : chaque chiffre, date et nom contre la source lue ; chaque fait de contexte durable contre une source récente ; chaque bonne réponse du quiz. Retirer ce qui n'est pas vérifiable.
8. `python3 outils/profils.py preparer base.json` : écrit `edition-fr.json` et `a-traduire.json` (les seuls textes d'Ana). Traduction par un sous-agent (Agent, `model: "sonnet"`) : il lit `a-traduire.json`, la partie traduction de `ecriture.md` et `.claude/skills/sans-trace-ia/references/lexique-pt.md`, et écrit `traduit.json` : mêmes clés, même nombre d'entrées, rien d'ajouté ni de retiré. Il ne rend qu'une ligne (fait, ou l'erreur). Puis `python3 outils/profils.py assembler base.json traduit.json` (écrit `edition-pt.json`), `python3 outils/publier.py jour edition-pt.json --texte` et l'audit sur `edition-pt.txt` (`--lang pt`). Corriger les alertes rouges par Edit ciblé dans `traduit.json` et réassembler.
9. Publication des deux profils en un envoi : `python3 outils/publier.py jour edition-fr.json edition-pt.json --pousser`. Une image « laissée distante » n'est pas une erreur. S'il refuse pour des MANQUES, les corriger une fois (texte : toujours corrigeable ; image : une seconde demande au plus) puis publier aussitôt avec `--forcer` ce qui reste. Ne jamais attendre : l'édition doit être en ligne avant 6h30, Adrien l'ouvre vers 7h. En décembre 2026, l'attente de 7h40 lui a fait trouver l'édition de la veille trois matins sur neuf. Si l'édition pt a échoué, publier `edition-fr.json` seul.
10. Historique : `python3 outils/historique.py ajouter base.json`, puis `python3 outils/historique.py envoyer`.

Relance : une exécution lancée alors que l'édition du jour est déjà en ligne est une relance voulue par Adrien, pour obtenir une meilleure édition. Refaire tout le déroulé et remplacer l'édition en ligne, sans exception. Les sujets de l'édition remplacée peuvent être repris, en mieux ; `historique.py` ignore déjà les lignes du jour et `ajouter` les remplace.

## En cas d'échec

Aucun mail ni message, jamais : tout passe par l'app et par la notification de fin de tâche.
- Accès git refusé : ne rien publier ; finir par une phrase qui donne le message d'erreur git exact.
- Aucune édition possible, après la veille puis au moins 6 recherches en mode extended : finir par une phrase qui donne la cause. L'édition de la veille reste en ligne.
- Une rubrique sans matière sourcée est omise. Une image introuvable après deux demandes : prendre celle du lieu, de l'institution ou de la personne liée au sujet ; à défaut, la rubrique part sans image (`--forcer`, sans attendre) et le journal dit pourquoi.
