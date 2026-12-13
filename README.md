# Actualités

App de lecture installable sur iPhone et Mac, lisible hors ligne, en trois onglets : le jour, la semaine et l'IA. Deux profils : `fr` (Adrien) et `pt` (Ana, sans onglet IA).

## Branches

- `main` : code de l'app, outils de publication, consignes des tâches.
- `pages` : site publié par GitHub Pages, réécrit à chaque publication : l'app et, pour chaque profil, `{profil}/edition/` (jour), `{profil}/hebdo/` (semaine) et `fr/ia/` (IA). Format des contenus : `FORMAT.md`.
- `historique` : sujets, chiffres et voix déjà traités, pistes, échéances, journal d'exécution (`outils/historique.py`).
- `veille` : flux du jour, de la semaine et de l'IA avec le texte intégral des articles, produits par GitHub Actions juste avant chaque tâche (`.github/workflows/veille.yml`, `outils/veille.py`, flux dans `consignes/veille.txt`).
- `lecture-demande` et `lectures` : lecture à la demande d'une page que la tâche n'atteint pas (`outils/veille.py demander`).

## Trois tâches planifiées Claude Code, chacune dans une session neuve (heure de Paris)

- « Actualités », tous les jours à 5h53 : édition du jour fr et pt (`consignes/quotidien.md`) ;
- « Actualités IA », le samedi à 7h52 : édition IA en français, environ 5 000 mots (`consignes/ia.md`) ;
- « Actualités semaine », le dimanche à 7h52 : 7 dossiers pour fr, 5 pour pt (`consignes/hebdo.md`).
Sessions séparées pour ne pas relire le contexte de l'édition du jour à chaque étape (déc. 2026 : coût en jetons).
Traduction pt et choix des images par des sous-agents Sonnet ; lecture plafonnée (`veille.py texte`, `extrait`).

Règles communes : `consignes/ecriture.md` (écriture, sources, accès au web, traduction) et `consignes/visuels.md`. Personnes suivies pour La voix de la semaine : `consignes/voix.txt`. Les tâches ne chargent aucun skill ; le dépôt fournit l'audit `.claude/skills/sans-trace-ia` (fr, en, pt-BR). Aucune tâche n'envoie de mail.

## Outils

- Publier : `python3 outils/publier.py [jour|semaine|ia] a.json [b.json] --pousser` (`--texte` pour le contrôle et l'audit).
- Deux profils, une rédaction : `outils/profils.py` répartit une édition de base en français et prépare la traduction pt-BR.
- Visuels de données dessinés à la publication : `outils/visuels/`.
- Globe animé du logo : `globe.js`, contours dans `geo/terre.json` (régénérés par `outils/terre.py`).
- Modifier l'app : changer `VERSION` dans `sw.js`, sinon les appareils gardent l'ancienne version.

## App Mac

App native dans `natif/` (SwiftUI), construite par GitHub Actions, publiée dans la release `mac` (zip + `mac-version.txt`).
Au lancement, l'app compare sa version (`ActualitesBuild` dans Info.plist, le commit) à `mac-version.txt` et se remplace si elle diffère.
La compilation décode les contenus en ligne avec le modèle de l'app (`natif/Controle`) et ne publie rien si un bloc est perdu.
Sur les branches autres que `main`, la compilation lance aussi l'app avec `--diagnostic` : quatre changements de langue, délai d'affichage et plus long blocage de l'app (cible : moins de 200 ms).
