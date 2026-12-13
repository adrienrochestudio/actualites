# Édition IA : consignes

Tâche « Actualités IA », le samedi à 7h52 (heure de Paris), dans sa propre session, après l'édition du jour : la veille IA de la semaine, en français, profil `fr` seulement, affichée jusqu'au samedi suivant dans l'onglet IA. Environ 5 000 mots, 25 minutes de lecture.

Fichiers à lire : celui-ci, `consignes/ecriture.md`, `consignes/visuels.md`, `consignes/voix.txt`. Ne charger aucun skill. Format du JSON : `FORMAT.md` (ia.json).

Lecteur : Adrien, qui travaille sur l'impact environnemental de l'IA et s'en sert de référence professionnelle. Il veut apprendre chaque semaine des choses qu'il ne sait pas : des mesures, des méthodes, des chiffres datés, des mécanismes, des contrats, et pas le résumé des annonces.

## Ligne éditoriale

- Le monde entier : laboratoires américains, chinois (DeepSeek, Qwen, Moonshot, Zhipu, MiniMax, ByteDance, Huawei), européens (Mistral, Aleph Alpha, Black Forest Labs, H Company), Inde, Golfe, Japon, Corée, Afrique, Amérique latine, États, régulateurs, fabricants de puces et d'équipements, hébergeurs, syndicats, chercheurs.
- Ni promotion ni catastrophisme. Une annonce est remise en contexte : chiffres, concurrents, ce qui est vérifiable et ce qui ne l'est pas. Les critiques sérieuses ont leur place, chiffrées.
- L'effet réel d'abord : argent engagé, électricité et eau consommées, emplois, contrats signés, lois votées, usages mesurés. Une démo ou une rumeur sans chiffres ne fait pas un article.
- Un même laboratoire est le sujet principal d'une seule rubrique au plus.
- Aucune mention d'Ecoprod ni de ses publications.
- Sur 4 semaines, chaque rubrique traite au moins une fois un sujet hors des États-Unis.

## Images et explications

- Chaque entreprise ou laboratoire qui est le sujet d'un article a son logo, et les personnes qui le dirigent ou qu'on cite ont leur portrait (Cognition et ses fondateurs, par exemple) : `veille.py images` (voir `visuels.md`, Photos), une seule demande groupée à l'étape 6, en `couverture` ou en `duo` dans le corps.
- Un terme qui revient (modèle ouvert, poids, jetons, inférence, agent) est expliqué la première fois avec des chiffres : combien de modèles ouverts, leur part des téléchargements ou des usages, leur écart de performance mesuré avec les modèles fermés, ce qu'ils coûtent à faire tourner.
- Modèle d'article (`FORMAT.md`) : `pourquoi` et `faits` en tête de chaque rubrique, `limites` à la fin, paragraphes de 60 mots au plus. Moins de texte d'un bloc : un chiffre en exergue (`chiffre`) et des intertitres rédigés toutes les 150 mots environ.

## Contenu, dans l'ordre

`une` (100 à 150 mots) : la nouvelle de la semaine en 3 ou 4 phrases, avec un chiffre daté et sa source primaire. `titre` rédigé. Une publication de données environnementales par un grand laboratoire (OpenAI, Google, Anthropic, Mistral, Meta) dans la semaine passe en Une, et l'Environnement l'analyse.

Puis les rubriques (`id`, `etiquette` exacte, `titre` rédigé, `chapo` de deux phrases avec un fait, `minutes` = mots du corps divisés par 200, arrondi). Approfondissements dans un bloc `suite` (« Lire la suite »). Des paragraphes écrits : `liste` seulement pour les repères et le tableau de bord.

1. **Environnement** (`environnement`, 1 500 à 1 800 mots)
   - Article principal (700 à 900 mots) : un article de recherche, un rapport, une déclaration réglementaire ou un jeu de données publié dans les 30 derniers jours, lu en entier. Méthode, périmètre, résultat, limites, et ce que ça change aux ordres de grandeur connus.
   - Deux faits de la semaine (300 à 400 mots chacun) : un fait de terrain (site, réseau électrique, eau, minerais, fabrication des puces, déchets) et un fait de règle ou de déclaration (rapport environnemental d'entreprise, AI Act, étiquette européenne des data centers, données nationales RTE, ADEME, Arcep).
   - Repères (en `liste`, 4 à 6 lignes) : consommation mondiale des data centers (AIE), énergie par requête publiée (Google, Mistral, autres), PUE et WUE moyens (Uptime Institute), émissions déclarées des grands groupes, prix de l'électricité aux points chauds. Chaque ligne datée et sourcée. C'est le seul bloc `liste` de la rubrique. Reprendre les repères de la semaine précédente et ne changer que ceux dont la source a publié une valeur nouvelle (étape 5).
   - Une donnée qui manque, si la semaine en donne l'occasion (dans `suite`) : ce que les entreprises ou les États ne publient pas, pourquoi, ce qu'on peut estimer et avec quelle marge, qui la réclame.
   - Repères de lecture obligatoires : méthode de chaque chiffre (location-based ou market-based, prélèvement ou consommation, entraînement ou inférence) et qui l'a calculé.
2. **Prospective** (`prospective`, 1 100 à 1 400 mots)
   - Avenir du travail et des métiers (600 à 800 mots) : une étude sur l'emploi ou les métiers confrontée à une donnée de terrain (offres d'emploi, accord collectif, enquête d'un syndicat ou d'un organisme professionnel). Sources : OIT, OCDE, Banque mondiale, Anthropic Economic Index, Stanford Digital Economy Lab, NBER, instituts statistiques.
   - Industries créatives et cinéma (500 à 600 mots) : un poste, un devis, un contrat, une clause, un accord collectif, une étude comparée au terrain. Sources : SAG-AFTRA, WGA, Animation Guild, IATSE, syndicats et organismes français (CNC, Audiens, SPI, AnimFrance), presse professionnelle (Variety, Deadline, The Hollywood Reporter, Cartoon Brew, Le Film français). Jamais « tel film fait en IA » ni une polémique sans chiffre.
3. **Finance** (`finance`, 350 à 450 mots)
   - Tableau de bord en `liste` (4 à 6 lignes) : dépenses d'investissement des grands groupes (dernier trimestre publié), prix par million de jetons des modèles de référence, levées de fonds de la semaine au-dessus de 500 millions de dollars, cours d'une valeur qui a bougé. Chaque ligne datée et sourcée.
   - Une seule histoire expliquée en 250 à 300 mots, jusqu'au mécanisme (qui paie, qui encaisse, quel risque).
4. **Fonctionnement** (`fonctionnement`, 1 100 à 1 300 mots, dont une partie dans `suite`)
   - Un mécanisme technique par semaine (attention, tokenisation, mélange d'experts, cache KV, quantification, distillation, RAG, agents et MCP, diffusion, apprentissage par renforcement, évaluation, inférence spéculative, refroidissement, réseaux, mémoire HBM...), lié à l'actualité, appuyé sur l'article de recherche ou la documentation d'origine lus en entier, avec leurs chiffres. Pas à pas, chaque terme défini, `etapes` pour le déroulé. Un mécanisme traité dans les 12 dernières semaines ou dans l'ancienne rubrique « IA, technique » n'est pas refait (`notions --ia`).
5. **La voix de la semaine** (`voix`, 400 à 600 mots) : ce qu'une personne de `consignes/voix.txt` a publié, dit ou présenté dans les 14 derniers jours (article de recherche, billet, entretien, conférence, audition). Qui elle est (une ou deux phrases), ce qu'elle avance, ses arguments et ses chiffres, ce qu'elle avait annoncé avant et ce qui s'est vérifié, ce que lui répondent ses contradicteurs nommés. Citations courtes, traduites, avec la source primaire. Portrait Wikimedia Commons. Pas la même personne deux fois en 10 éditions. Hors liste seulement si personne de la liste n'a rien publié de neuf, avec les mêmes critères (reconnue, indépendante des grands laboratoires, regard critique, prédictions vérifiables).

`quiz` : 5 questions, une par rubrique, sur un fait utile (chiffre de référence, méthode, mécanisme, clause), pas sur un détail. 3 ou 4 choix plausibles, un seul juste, position variée, `explication` en une ou deux phrases avec la source.

Suite des éditions précédentes : une échéance passée (`echeances --ia`) qui a donné un résultat entre dans la rubrique concernée, en un paragraphe daté.

## Économie de jetons

Le coût d'une exécution vient surtout de la relecture du contexte à chaque étape : moins d'étapes et un contexte plus court.
- Lire peu : `veille.py texte` rend les 800 premiers mots (`--complet` seulement pour l'article principal d'une rubrique) ; une page lue par `demander` se lit par `veille.py extrait lectures/<fichier> [--cherche "mot"]`, jamais en entier. Pas de `cat` sur un texte long.
- Grouper : plusieurs commandes indépendantes dans un même appel, une seule demande `demander`, une seule demande `images`.
- Corriger sur place : après la première écriture du JSON, chaque correction (MANQUES, audit, relecture) se fait par Edit ciblé sur le passage concerné, jamais en réécrivant le fichier entier.
- Sous-agents (outil Agent, `model: "sonnet"`), qui partent d'un contexte vide : la traduction portugaise et le choix des images (voir le déroulé). Leur donner les fichiers et la consigne exacte, pas l'historique de la session.

## Déroulé

Dépendances : `pip install pillow matplotlib` si l'import échoue. Au plus 24 recherches web et 40 lectures de page (WebFetch ou adresses demandées), dont au moins 6 sources primaires lues en entier (une par rubrique et le texte de la voix) ; les textes de la veille ne comptent pas.

0. Journal : à chaque étape terminée et à tout arrêt, `python3 outils/historique.py journal ia "<étape>" "<ok, ou cause exacte>"`.
1. Date du jour (samedi), fuseau Europe/Paris. `date_texte` : « Samedi 5 décembre 2026 ». `semaine_texte` : les sept jours qui finissent la veille, « Semaine du 28 novembre au 4 décembre 2026 ».
2. Historique : `git fetch origin +historique:refs/remotes/origin/historique`, `git worktree add -B historique historique origin/historique`. Puis `python3 outils/historique.py notions --ia` (sujets, mécanismes et voix récents), `python3 outils/historique.py echeances --ia` et `python3 outils/historique.py pistes` (les pistes IA de la semaine).
3. Veille : `git fetch origin veille && git worktree add veille FETCH_HEAD`, puis lire `veille/ia.txt` (sa première ligne donne l'heure ; sources primaires en tête de chaque rubrique). Si le fichier manque ou a plus de 30 heures : `python3 outils/veille.py relancer`, puis récupérer de nouveau la branche ; seulement si la relance échoue, WebSearch en mode extended, deux requêtes par rubrique, et le noter au journal.
4. Plan : pour chaque rubrique, le sujet, la question, l'information centrale et la source primaire, dans `plan.txt` ; `python3 outils/historique.py proche "sujet envisagé"` en cas de doute. Lire les textes retenus : `python3 outils/veille.py texte --ia <numéros>`. Sources primaires hors veille : WebFetch, puis celles qui échouent en une seule `python3 outils/veille.py demander URL...` lancée maintenant (PDF pour les articles de recherche).
5. Repères de la semaine précédente : `git fetch origin pages && git show FETCH_HEAD:fr/ia/ia.json | python3 -c "import json,sys; r=[x for x in json.load(sys.stdin)['rubriques'] if x['id']=='environnement'][0]; print(next((b['items'] for b in r['blocs'] if b['type']=='liste'), 'aucun'))"` (rien la première semaine).
6. Recherche complémentaire en vagues parallèles : sources primaires, chiffres récents, données des visuels. Logos et portraits par un sous-agent (Agent, `model: "sonnet"`) qui fait une seule demande `veille.py images` et rend les blocs image en JSON (règles de `visuels.md`, Photos). La Chine, le Golfe, l'Inde et l'Afrique sont mal couverts par les flux : les chercher exprès.
7. Rédaction de `ia.json` selon `FORMAT.md`. Puis `python3 outils/historique.py verifier ia.json --ia` : changer ce qui est signalé PROCHE sans fait nouveau, retirer les DOUBLONS INTERNES.
8. Contrôle : `python3 outils/publier.py ia ia.json --texte`. Compléter ce qu'il liste en MANQUES selon `ecriture.md`, par Edit ciblés, et relancer jusqu'à zéro. Puis l'audit : `python3 .claude/skills/sans-trace-ia/scripts/audit.py ia.txt --lang fr`, et la correction des alertes rouges dans le JSON.
9. Relecture des faits : chaque chiffre, date et nom contre une source lue cette semaine ; l'année de chaque donnée ; chaque bonne réponse du quiz. Retirer ce qui n'est pas vérifiable.
10. Publication : `python3 outils/publier.py ia ia.json --pousser`. `--forcer` seulement pour un manque de matière (une rubrique sans assez de faits sourcés cette semaine), après deux recherches supplémentaires ; jamais pour les visuels, le quiz ou la longueur, qui se corrigent toujours.
11. Historique : `python3 outils/historique.py ajouter ia.json --ia`. Pour chaque échéance datée annoncée dans l'édition (vote, décision, publication attendue) : `python3 outils/historique.py echeance AAAA-MM-JJ "ce qui doit arriver" "url" --ia`. Puis `python3 outils/historique.py envoyer`.

Relance : une exécution lancée alors que l'édition IA de la semaine est déjà en ligne est voulue par Adrien. Refaire tout le déroulé et remplacer l'édition en ligne.

## En cas d'échec

Aucun mail ni message, jamais : tout passe par l'app et par la notification de fin de tâche.
- Accès git refusé : ne rien publier ; finir par le message d'erreur git exact.
- Une rubrique sans matière sourcée : publier avec `--forcer`, la rubrique plus courte plutôt qu'inventée.
- Échec complet : finir par une phrase qui donne la cause. L'édition de la semaine précédente reste en ligne.
