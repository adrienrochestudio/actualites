# Écriture et sources : règles communes (jour, semaine, IA)

Lues par les trois tâches. Condensé du skill `sans-trace-ia` : ne pas charger le skill ni ses lexiques, sauf `references/lexique-pt.md` pour traduire. L'audit contrôle le lexique et le rythme : `python3 .claude/skills/sans-trace-ia/scripts/audit.py fichier.txt --lang fr` (ou `--lang pt`). Il ne voit pas les défauts de fond ci-dessous : ils se corrigent en écrivant.

## Ce qu'un article apporte

- Avant d'écrire, une question par article, notée dans `plan.txt` avec l'information centrale qui y répond et la source primaire. Exemple : « Combien un Ghanéen peut-il retirer par jour, et pourquoi ce plafond ? ». Le titre répond à la question, le texte la traite jusqu'au bout.
- Expliquer, pas énumérer. L'article se lit comme l'explication qu'on donnerait à un ami curieux : ce qui s'est passé, pourquoi, ce que ça change, pour qui. En décembre 2026, les articles étaient devenus des relevés de chiffres (« 17,2 % contre 17,1 %, puis 16,7 %, 12,2 %, 11,8 %… ») que le lecteur a cessé de lire.
- L'information centrale est dite dans les deux premiers paragraphes, avec son chiffre principal. Ensuite, peu de chiffres : au plus 6 nombres pour 100 mots, dates comprises (`publier.py` le contrôle). Garder le chiffre qui fait comprendre, arrondi (« 13 % », pas « 13,28 % » ; « près de 850 milliards », pas « 851,02 milliards »), et mettre une série dans un graphique plutôt que dans une phrase. Une phrase porte un chiffre, rarement deux.
- Chaque paragraphe fait avancer l'explication : une cause, une conséquence, un acteur et son intérêt, un exemple concret. Un paragraphe qui n'est qu'une liste de valeurs est coupé ou devient un graphique.
- Au moins une comparaison qui parle (avec la France, avec l'an dernier, avec un objet du quotidien) et un ordre de grandeur rendu lisible.
- Dire ce que ça change pour le lecteur quand c'est le cas : son épargne, son travail, ses impôts, ses voyages, son vote, le prix de ce qu'il achète.
- Expliquer le pourquoi : la cause, le mécanisme, qui décide et dans quel intérêt. Des faits sans lien logique n'apprennent rien.
- Le dernier paragraphe apporte encore un fait : une échéance datée, un chiffre de contexte. Jamais de conclusion générale ni de morale (« l'enjeu dépasse… », « se joue à l'échelle… », « reste à savoir… »).
- Édition du jour : les longueurs sont des plafonds, couper plutôt qu'allonger (paragraphes de 50 mots au plus). Semaine et IA : la matière fixe la longueur ; pour atteindre une cible, ajouter des faits sourcés dans le corps du texte, jamais un paragraphe de remplissage à la fin.
- Pas de grande phrase sur l'importance du sujet (« un tournant », « un enjeu majeur ») : le `pourquoi` dit concrètement ce qui est en jeu.
- Pas de redite : un chiffre n'apparaît qu'une fois par édition (hors Une et quiz), une phrase ne redit pas le titre, le `pourquoi` ni un des `faits`. Un sujet récent n'est repris qu'avec un fait nouveau, dit dans le titre. `historique.py verifier` signale les deux.

## Regard critique

- Toute annonce (plan, loi, programme, accord, technologie, résultat d'entreprise) est jugée sur ses effets : est-ce que ça marche ailleurs ou avant, avec quels chiffres ; quel impact réel à l'échelle du problème (« 2 milliards, soit 3 % des besoins ») ; qui critique, nommé, et avec quel argument ; ce qui pourrait en faire une fausse bonne nouvelle (financement non voté, calendrier, effet d'annonce, précédent raté).
- Beaucoup de chiffres ne font pas une analyse : chaque chiffre sert à répondre à la question de l'article. Un chiffre qui ne compare rien ni n'explique rien est coupé.
- Dans l'édition du jour, ce regard va en priorité dans `limites` (« Oui, mais »).

## Sources

- Ordre de préférence : 1) source primaire (texte de loi ou d'accord, communiqué de banque centrale, publication statistique, rapport, article de recherche, document déposé, annonce de l'organisation concernée) ; 2) presse de référence (Reuters, AFP, FT, Bloomberg, Le Monde, Les Échos, Folha, Nikkei, Caixin, The Guardian) ; 3) presse spécialisée reconnue. La source primaire existe presque toujours : la trouver, la lire, la citer en premier.
- Interdits dans `sources` : agrégateurs et sites de reprise (Pollar, The Tech Hacker, Tech-ish, Investrade, Babypips, Poliwave, Political.org, Investing.com, Daily AI Brief, FourWeekMBA, Compsmag, Tech Insider, TeslaNorth, XenoSpectrum, papers.cool), blogs de référencement, pages d'accueil et pages de rubrique. Une source est l'adresse d'un article ou d'un document précis.
- Chaque chiffre porte l'année de la donnée et qui l'a établi (« 485 TWh en 2025 selon l'AIE »). Un chiffre publié il y a plus de 6 mois est contrôlé contre une version plus récente.
- Un fait de contexte durable (programme du FMI, gouvernement en place, part de marché, statut juridique) est vérifié sur une source de moins de 3 mois, jamais écrit de mémoire.
- Sources en désaccord : trancher par la source primaire ; à défaut, retenir la plus sûre et le dire dans `note_sources`. Jamais « les chiffres varient selon les sources » ni « ce chiffre n'est pas confirmé » dans le texte : un chiffre non confirmé ne paraît pas.
- Distinguer mesure, estimation et déclaration. Une estimation donne sa méthode ou sa fourchette.
- `sources` : `titre` est le nom court du média ou de l'institution (« FMI », « Reuters »), un média une fois par article. Un calcul fait à partir des sources s'écrit simplement dans le texte (« soit environ 108 milliards de dollars »), sans le signaler : jamais « calcul de la rédaction », « selon nos calculs » ni leur traduction (`publier.py` les refuse). Jamais un chiffre, une citation ou une source inventés.

## Accès au web

- Le shell de la tâche n'atteint que GitHub et les dépôts de paquets : c'est normal.
- La veille (branche `veille`) donne le texte intégral de la plupart des articles listés : `python3 outils/veille.py texte [--ia|--semaine] <numéros>` (800 premiers mots ; `--complet` pour l'article principal seulement). Lire ces textes avant d'écrire : c'est la matière principale. Un article marqué « sans texte » se lit avec WebFetch ou se remplace.
- Une page hors veille (source primaire, rapport ou article de recherche en PDF, données CSV d'Our World in Data) : WebFetch d'abord. S'il échoue, `python3 outils/veille.py demander URL...` : GitHub Actions lit jusqu'à 10 adresses et répond en 2 à 5 minutes dans `lectures/`. Regrouper les adresses en une seule demande, lancée avant la rédaction. Pour un article de recherche, demander le PDF.
- WebSearch : `mode: "extended"` pour l'actualité datée, requêtes précises, lancées en parallèle dans un seul tour. Elle sert à trouver l'adresse d'une source, qu'on lit ensuite.
- Une page refusée : passer à une autre source, ne pas insister.

## Phrases

- Chaque phrase a un sujet et un verbe conjugué. Pas de groupe nominal posé comme une phrase (« Trois jours, dix-neuf pays. »).
- Une idée par phrase, et des liens logiques entre les phrases (parce que, alors que, si bien que), portés par des faits.
- Gestes interdits : phrase d'ouverture sans fait (« Le précédent est connu. », « Reste la question du coût. », « Le mécanisme est simple. ») ; annonce de liste (« Trois facteurs jouent. ») ; antithèse en chute de paragraphe (« pas X, mais Y ») ; « Autrement dit », « Concrètement », « désormais » de remplissage ; groupes de trois par réflexe.
- « Est », « a » plutôt que « constitue », « se positionne comme », « offre ».
- Nommer le référent plutôt qu'une anaphore vague (« ici », « dans ce cadre »). Répéter un mot plutôt que chercher un synonyme.
- Une énumération se présente en `liste`. Le reste s'écrit en paragraphes.
- Titres : une phrase courte et affirmative, 80 caractères au plus, un seul nombre au plus, des mots simples. Le titre dit ce qui se passe et donne envie de lire : « Taïwan connaît sa plus forte croissance depuis 1978 grâce à l'IA », pas « Taïwan croît de 13,28 % en 2026, son rythme le plus rapide depuis 1978, porté par le matériel pour l'IA ». Jamais une question ni une étiquette (exceptions : Le chiffre du jour, dont le titre est le chiffre, et C'était mieux avant ?, dont le titre est l'idée reçue entre guillemets). Intertitres (`sous_titre`) : une phrase courte avec sujet et verbe, jamais « Ce que… », « Ce qui… », ni un groupe nominal de un à trois mots (« Les limites »).
- Ni alarmiste ni promotionnel, pas de superlatif sans chiffre.

## Notions techniques (IA, finance, sciences)

- Chaque notion est définie à sa première apparition, en une phrase concrète (« le cache KV garde en mémoire les calculs déjà faits sur le début du texte, pour ne pas les refaire à chaque mot »). Un sigle est développé à sa première apparition.
- Un ordre de grandeur se compare à quelque chose de connu, si la comparaison est juste et sourcée.
- Les termes anglais d'usage restent en anglais quand le métier ne les traduit pas (prompt, fine-tuning, benchmark), sans guillemets.
- Ne pas prêter d'intention ni de pensée aux modèles (« comprend », « veut ») : dire ce qu'ils calculent ou produisent.
- Distinguer puissance (MW, GW) et énergie (MWh, TWh), entraînement et inférence, prélèvement et consommation d'eau, émissions location-based et market-based, valeur nominale et valeur réelle.

## Typographie

- Jamais de tiret cadratin. Pas de gras, pas de `**`, pas de majuscules forcées.
- Français : espace avant : ; ? !, guillemets « », 12 500, 3,5 %, 1,5 milliard. Chiffres exacts, pas « vers 83 dollars » quand la source donne 82,7.
- Mots bannis : plonger, souligner, significatif, crucial, de plus (sauf comparaison chiffrée), clé (figuré), essentiel, méticuleux, paysage (figuré), structurer (figuré), façonner, enrichir, et les autres alertes rouges de l'audit.

## Traduction FR vers pt-BR (profil Ana, jour et semaine)

- Lire `.claude/skills/sans-trace-ia/references/lexique-pt.md` avant de traduire. Le texte doit se lire comme écrit par un journaliste de la Folha ou de Piauí.
- Traduire le sens, puis réécrire chaque phrase à la brésilienne : sujet et verbe tôt, actif quand l'agent est connu, pas de connecteurs imposés par le français (en effet, ainsi, or).
- À éviter : « é que » en cascade, « de fato », « o fato de que », « ao nível de », « se trata de » mal placé, article oublié devant un pays.
- Ne changent pas : chiffres, noms, titres d'œuvres, dates, sources. Aucun arrondi, aucune source ajoutée ou retirée.
- Institutions françaises : garder le nom ou le sigle et l'expliquer au premier emploi (« o CNC, o Centro Nacional do Cinema francês »). Équivalent évident traduit directement (Senado, Ministério da Cultura), avec « francês » si besoin. Partis et médias gardent leur nom, avec une glose courte.
- Formats : 12.500 ; 4,2% ; 1,5 bilhão, 2 bilhões (jamais « mil milhões ») ; « 26 de outubro », jours et mois en minuscule ; 14h30 ; guillemets “ ”. Un montant en euros reste en euros ; équivalent en reais seulement si la source le donne, jamais calculé.
- Brésil : « você », orthographe de l'Accord de 1990.
