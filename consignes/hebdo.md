# Édition de la semaine : consignes

Session de la tâche « Actualités » (édition du jour, 5h53) : ne rien faire de ce fichier, même si le texte de la tâche le demande encore. L'édition de la semaine a sa propre tâche, « Actualités semaine », le dimanche à 7h52, dans une session neuve. Noter seulement au journal : `python3 outils/historique.py journal jour "semaine" "laissée à la tâche Actualités semaine"`.

Tâche « Actualités semaine », le dimanche à 7h52 (heure de Paris), dans sa propre session, après l'édition du jour : sept dossiers de fond pour Adrien et cinq pour Ana, affichés jusqu'au dimanche suivant dans l'onglet Hebdomadaire. Le lecteur les ouvre quand il a le temps : ce sont des articles longs, qui expliquent un sujet complexe jusqu'au bout.

Fichiers à lire : celui-ci, `consignes/ecriture.md`, `consignes/visuels.md`. Ne charger aucun skill. Format du JSON : `FORMAT.md` (hebdo.json).

Une seule rédaction en français (`hebdo-base.json`), les dossiers d'Ana traduits à la fin.

## Ligne éditoriale

- Hors du flux habituel (pas Trump, Bolsonaro, Ukraine, Iran sauf événement exceptionnel), pas d'alarmisme, l'impact réel d'abord : décisions, budgets, technologies, matières premières, infrastructures, sciences, régions peu couvertes.
- Chaque dossier part d'un fait des 7 derniers jours et traite la question de fond qui est derrière. Patrimoine et Présidentielle 2027 peuvent partir d'une question (« Comment commencer en bourse avec 200 euros par mois ? ») quand la semaine n'apporte pas de fait.
- Un dossier ne refait pas un sujet de l'édition du jour de la semaine avec les mêmes faits : il va plus loin (source primaire lue en entier, histoire, chiffres que le jour n'a pas donnés) ou choisit un autre sujet.
- L'IA a son édition du samedi : pas de dossier IA ici.

## Neuf dossiers, un par thème (`"profils"` obligatoire)

- Géopolitique ou géoéconomie : `["fr", "pt"]`
- Énergie, climat ou environnement : `["fr", "pt"]`
- Société, science ou culture (dont cinéma et audiovisuel, plutôt France) : `["fr", "pt"]`
- Finance ou économie, un mécanisme (dette, monnaie, marchés, fiscalité, assurance, commerce) : `["fr"]`
- Technologie et industrie hors IA (énergie, espace, santé, matériaux, télécoms, transports, puces hors IA) : `["fr"]`
- Patrimoine (Adrien) : une question d'argent personnel traitée à fond, en France : se lancer en bourse (PEA, ETF, frais, fiscalité, combien et comment commencer), acheter ou investir dans l'immobilier (budget, crédit, frais, rendement réel après impôts), gérer son épargne, se préparer à une crise. Chiffres en vigueur, exemples chiffrés, risques et frais. Sources : AMF, Banque de France, service-public.fr, impots.gouv.fr, notaires de France. Pas de conseil sur un produit commercial nommé : `["fr"]`
- Présidentielle 2027 (Adrien) : pas les promesses de campagne. Un candidat déclaré ou probable, ou un thème (fiscalité des entreprises, retraites, énergie, dette), traité par les données : ce que la personne ou son parti a voté (scrutins publics de l'Assemblée nationale, du Sénat, du Parlement européen), ce qu'elle a fait au pouvoir quand elle y a été, le coût et l'effet chiffrés de ses propositions par des organismes indépendants (Institut Montaigne, OFCE, Cour des comptes, Conseil d'orientation des retraites, Institut des politiques publiques), ce que ça changerait pour les entreprises et les ménages. Même exigence pour tous les candidats, sans prendre parti ; un candidat différent chaque semaine. Sources primaires : nosdeputes.fr, assemblee-nationale.fr, senat.fr, publications des organismes cités : `["fr"]`
- Architecture ou urbanisme : `["pt"]`
- Politique du Brésil (institutions, lois, budget, réformes ; pas de petites phrases) : `["pt"]`

## Chaque dossier

- 1 400 à 2 000 mots, longueur fixée par la matière (`ecriture.md`). Des paragraphes écrits, des intertitres rédigés.
- Une question centrale, à laquelle le titre répond. Au moins une source primaire lue en entier (rapport, texte de l'accord ou de la loi, étude, données), citée en premier dans `sources`.
- `chapo` : deux phrases qui disent l'enjeu avec un fait. Pas de question.
- Pas de plan imposé : les parties suivent le sujet. Une partie sur la suite seulement s'il existe des échéances datées, dites avec leur date.
- `couverture` obligatoire et au moins deux visuels de données dans le corps (`visuels.md`). Photos, portraits et logos par un sous-agent (Agent, `model: "sonnet"`) qui fait une seule demande groupée `veille.py images` pour tous les dossiers, à l'étape 4, et rend les blocs image en JSON : un portrait pour chaque personne au centre d'un dossier, un logo pour chaque organisation peu connue.
- Modèle d'article (`FORMAT.md`) : `pourquoi` et 3 à 5 `faits` en tête, `limites` à la fin (regard critique, `ecriture.md`), un chiffre en exergue (`chiffre`), des intertitres toutes les 200 mots environ et des paragraphes de 70 mots au plus. Le lecteur doit pouvoir parcourir le dossier en diagonale.
- Pas de bloc « À retenir ».

## Économie de jetons

Le coût d'une exécution vient surtout de la relecture du contexte à chaque étape : moins d'étapes et un contexte plus court.
- Lire peu : `veille.py texte` rend les 800 premiers mots (`--complet` seulement pour l'article principal d'une rubrique) ; une page lue par `demander` se lit par `veille.py extrait lectures/<fichier> [--cherche "mot"]`, jamais en entier. Pas de `cat` sur un texte long.
- Grouper : plusieurs commandes indépendantes dans un même appel, une seule demande `demander`, une seule demande `images`.
- Corriger sur place : après la première écriture du JSON, chaque correction (MANQUES, audit, relecture) se fait par Edit ciblé sur le passage concerné, jamais en réécrivant le fichier entier.
- Sous-agents (outil Agent, `model: "sonnet"`), qui partent d'un contexte vide : la traduction portugaise et le choix des images (voir le déroulé). Leur donner les fichiers et la consigne exacte, pas l'historique de la session.

## Déroulé

Dépendances : `pip install pillow matplotlib` si l'import échoue. Au plus 30 recherches web et 32 lectures de page (WebFetch ou adresses demandées) ; les textes de la veille ne comptent pas.

0. Journal : à chaque étape terminée et à tout arrêt, `python3 outils/historique.py journal semaine "<étape>" "<ok, ou cause exacte>"`.
1. Historique et veille : `git fetch origin +historique:refs/remotes/origin/historique`, `git worktree add -B historique historique origin/historique` ; `git fetch origin veille && git worktree add veille FETCH_HEAD` (si `veille/semaine.txt` manque ou a plus de 30 heures : `python3 outils/veille.py relancer`, puis récupérer de nouveau la branche). Puis `python3 outils/historique.py pistes` (sujets repérés pendant la semaine) et `python3 outils/historique.py notions --semaine` (dossiers des 6 derniers mois, à ne pas refaire).
2. Date du jour (dimanche), fuseau Europe/Paris. `date_texte` : « Dimanche 6 décembre 2026 ». `date_texte_semaine` : la semaine qui commence le lendemain, « Semaine du 7 décembre 2026 ».
3. Choix des sept sujets à partir des pistes et de `veille/semaine.txt` (texte intégral : `python3 outils/veille.py texte --semaine <numéros>`). Pour chaque sujet, `python3 outils/historique.py proche "sujet envisagé"`, puis une ligne dans `plan.txt` : thème, question, information centrale, source primaire.
4. Recherche : sources primaires par WebFetch ; celles qui échouent, en une seule `python3 outils/veille.py demander URL...` lancée tôt. WebSearch en vagues parallèles pour le reste.
5. Rédaction de `hebdo-base.json` en français, avec le champ `profils` de chaque dossier. Puis `python3 outils/historique.py verifier hebdo-base.json --semaine` : changer ce qui est signalé PROCHE sans fait nouveau, retirer les DOUBLONS INTERNES.
6. Contrôle FR : `python3 outils/publier.py semaine hebdo-base.json --texte`, compléter les MANQUES selon `ecriture.md` par Edit ciblés, puis l'audit sur le .txt (`--lang fr`) et la correction des alertes rouges.
7. Relecture des faits : chaque chiffre, date et nom contre la source lue. Retirer ce qui n'est pas vérifiable.
8. `python3 outils/profils.py preparer hebdo-base.json --semaine` (écrit `hebdo-fr.json` et `a-traduire.json`), traduction dans `traduit.json` par un sous-agent (Agent, `model: "sonnet"`, mêmes règles que pour le jour : `quotidien.md`, étape 8), `python3 outils/profils.py assembler hebdo-base.json traduit.json --semaine` (écrit `hebdo-pt.json`). Contrôle `--texte` et audit `--lang pt` sur `hebdo-pt.json`.
9. Publication des deux profils en un envoi : `python3 outils/publier.py semaine hebdo-fr.json hebdo-pt.json --pousser`. Le script reprend les autres contenus déjà en ligne.
10. Historique : `python3 outils/historique.py ajouter hebdo-base.json --semaine`, puis `python3 outils/historique.py envoyer`.

Relance : une exécution lancée alors que l'édition de la semaine est déjà en ligne est voulue par Adrien. Refaire tout le déroulé et remplacer l'édition en ligne.

## En cas d'échec

Aucun mail ni message, jamais : tout passe par l'app et par la notification de fin de tâche.
- Accès git refusé : ne rien publier ; finir par le message d'erreur git exact.
- Un dossier sans matière sourcée : le profil concerné en publie un de moins.
- Échec complet : finir par une phrase qui donne la cause. L'édition de la semaine précédente reste en ligne.
