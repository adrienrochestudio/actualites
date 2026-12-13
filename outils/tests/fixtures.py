#!/usr/bin/env python3
"""Fabrique les contenus d'essai de outils/tests/fixtures/ : jour fr et pt, semaine fr, veille IA fr.

Les visuels portent des données plausibles, arrondies, non vérifiées : elles servent aux tests et à l'agent
web, pas à la lecture. Les paragraphes sont complétés par des phrases de remplissage jusqu'aux longueurs que
demande publier.py ; aucune de ces phrases ne contient de chiffre, pour ne pas fausser le contrôle de
recouvrement entre un visuel et ses paragraphes voisins.

Usage : python3 outils/tests/fixtures.py   (réécrit les JSON et les deux images d'essai)
"""
import itertools
import json
import os

from PIL import Image, ImageDraw

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.join(ICI, "fixtures")


def src(titre, url):
    return {"titre": titre, "url": url}


S_BCE = src("BCE", "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/")
S_INSEE = src("Insee", "https://www.insee.fr/fr/statistiques")
S_AIE = src("AIE", "https://www.iea.org/reports/energy-and-ai")
S_CNC = src("CNC", "https://www.cnc.fr/professionnels/etudes-et-rapports")
S_NATURE = src("Nature", "https://www.nature.com/articles/s41586-024-07219-0")
S_OWID = src("Our World in Data, CC BY", "https://ourworldindata.org/grapher/share-electricity-wind")
S_REUTERS = src("Reuters", "https://www.reuters.com/markets/")
S_IBGE = src("IBGE", "https://www.ibge.gov.br/estatisticas.html")
S_EPOCH = src("Epoch AI", "https://epoch.ai/data")
S_OIT = src("OIT", "https://www.ilo.org/publications")

REMPLISSAGE = {
    "fr": [
        "Les auteurs détaillent leur méthode dans une annexe publiée le même jour, avec le jeu de données complet.",
        "Les services statistiques nationaux publient la même série avec quelques semaines de décalage.",
        "Plusieurs économistes interrogés jugent l'estimation prudente, faute de mesures directes sur le terrain.",
        "Le ministère concerné a annoncé une réponse écrite avant la fin du mois, sans en préciser le contenu.",
        "Les entreprises du secteur contestent une partie du calcul, sans publier leurs propres données.",
        "La comparaison avec les pays voisins éclaire l'écart, mais les définitions ne sont pas toujours les mêmes.",
        "Les collectivités locales attendent les décrets d'application pour savoir qui paiera quoi.",
        "Le texte prévoit une clause de revoyure, qui permettra de corriger le dispositif s'il manque sa cible.",
        "Les syndicats demandent un suivi public, trimestre par trimestre, des effets sur l'emploi.",
        "La prochaine publication de la série permettra de vérifier si la tendance se confirme.",
    ],
    "pt": [
        "Os autores detalham o método num anexo publicado no mesmo dia, com o conjunto de dados completo.",
        "Os institutos de estatística publicam a mesma série com algumas semanas de atraso.",
        "Vários economistas ouvidos consideram a estimativa prudente, por falta de medições diretas em campo.",
        "O ministério anunciou uma resposta por escrito até o fim do mês, sem dar detalhes.",
        "As empresas do setor contestam parte do cálculo, sem publicar dados próprios.",
        "A comparação com os países vizinhos ajuda a entender a diferença, mas as definições nem sempre coincidem.",
        "Os governos locais aguardam a regulamentação para saber quem paga o quê.",
        "O texto prevê uma revisão, que permitirá corrigir o mecanismo se ele não atingir a meta.",
        "Os sindicatos pedem um acompanhamento público, trimestre a trimestre, dos efeitos sobre o emprego.",
        "A próxima divulgação da série permitirá verificar se a tendência se confirma.",
    ],
}
_rotation = {"fr": itertools.cycle(range(10)), "pt": itertools.cycle(range(10))}


def p(texte):
    return {"type": "p", "texte": texte}


def remplir(langue, mots, par_paragraphe=4):
    """Paragraphes sans chiffre, jusqu'à `mots` mots."""
    blocs, total = [], 0
    while total < mots:
        phrases = [REMPLISSAGE[langue][next(_rotation[langue])] for _ in range(par_paragraphe)]
        texte = " ".join(phrases)
        blocs.append(p(texte))
        total += len(texte.split())
    return blocs


def quiz(langue, sujets):
    q = []
    for i, (question, choix, bonne, explication) in enumerate(sujets):
        q.append({"question": question, "choix": choix, "reponse": bonne, "explication": explication})
    assert len(q) == 5
    return q


# ---------------------------------------------------------------- visuels communs

def v_carte_indonesie(langue="fr"):
    return {"type": "carte", "titre": {"fr": "Les deux fonderies sont à 700 km l'une de l'autre, sur deux îles",
                                       "pt": "As duas fundições ficam a 700 km uma da outra, em duas ilhas"}[langue],
            "lieux": [{"nom": "Morowali", "lat": -2.82, "lon": 122.15, "accent": True},
                      {"nom": "Weda Bay", "lat": 0.45, "lon": 127.95}],
            "sources": [src("Natural Earth", "https://www.naturalearthdata.com/")]}


def v_chronologie(langue="fr"):
    t = {"fr": ["Première interdiction d'exporter", "Première fonderie à Morowali", "Interdiction définitive",
                "Accord avec l'Europe", "Entrée en vigueur prévue", "Dix ans de négociations"],
         "pt": ["Primeira proibição de exportar", "Primeira fundição em Morowali", "Proibição definitiva",
                "Acordo com a Europa", "Entrada em vigor prevista", "Dez anos de negociação"]}[langue]
    return {"type": "chronologie",
            "titre": {"fr": "6 ans entre l'interdiction d'exporter et l'accord avec l'Union européenne",
                      "pt": "6 anos entre a proibição de exportar e o acordo com a União Europeia"}[langue],
            "evenements": [{"date": "2014-01", "texte": t[0]}, {"date": "2015-05", "texte": t[1]},
                           {"date": "2020-01", "texte": t[2]}, {"date": "2026-11-21", "texte": t[3], "accent": True},
                           {"date": "2027-07", "texte": t[4]}],
            "periodes": [{"de": "2016-07", "a": "2026-11", "texte": t[5]}],
            "sources": [S_REUTERS]}


def v_choroplethe(langue="fr"):
    return {"type": "choroplethe",
            "titre": {"fr": "Le Danemark tire 57 % de son électricité du vent, l'Afrique moins de 2 %",
                      "pt": "A Dinamarca tira 57 % da eletricidade do vento, a África menos de 2 %"}[langue],
            "unite": {"fr": "% de l'électricité produite par le vent, 2024",
                      "pt": "% da eletricidade gerada pelo vento, 2024"}[langue],
            "valeurs": {"Denmark": 57, "Uruguay": 35, "Ireland": 34, "Portugal": 28, "United Kingdom": 29,
                        "Germany": 27, "Sweden": 25, "Finland": 24, "Spain": 23, "Netherlands": 23, "Greece": 22,
                        "Lithuania": 30, "Kenya": 15, "Morocco": 15, "Poland": 15, "Brazil": 14, "Belgium": 13,
                        "Australia": 12, "Austria": 12, "Romania": 12, "Turkey": 11, "United States of America": 10,
                        "China": 10, "Norway": 10, "France": 9, "Argentina": 9, "Chile": 9, "Italy": 8,
                        "Canada": 7, "South Africa": 6, "India": 5, "Mexico": 5, "Kazakhstan": 4, "Egypt": 3,
                        "Vietnam": 3, "Peru": 3, "Russia": 0.4, "Japan": 1, "Saudi Arabia": 0.2, "Iran": 0.2,
                        "Algeria": 0.1, "Nigeria": 0, "Indonesia": 0.1, "Colombia": 0.1, "Ethiopia": 1.5,
                        "Senegal": 1.8, "Tanzania": 0.5, "Pakistan": 1.9, "Thailand": 1.2, "Philippines": 1.0},
            "classes": [2, 10, 20, 40], "cadrage": "monde",
            "annotations": [{"pays": "Denmark", "texte": "57 %"}, {"pays": "Uruguay", "texte": "35 %"}],
            "lien": "https://ourworldindata.org/grapher/share-electricity-wind?tab=map",
            "sources": [S_OWID]}


def v_empile(langue="fr"):
    n = {"fr": ["Films américains", "Films français", "Autres films", "Entrées en salle, 2025", "Entrées en salle, 2019"],
         "pt": ["Filmes americanos", "Filmes franceses", "Outros filmes", "Ingressos, 2025", "Ingressos, 2019"]}[langue]
    return {"type": "empile",
            "titre": {"fr": "Les films français ont fait 44 % des entrées en 2025, six points au-dessus de 2019",
                      "pt": "Os filmes franceses fizeram 44 % dos ingressos em 2025, seis pontos a mais que em 2019"}[langue],
            "unite": "%",
            "barres": [{"nom": n[3], "parts": [{"nom": n[1], "valeur": 44, "accent": True},
                                               {"nom": n[0], "valeur": 40}, {"nom": n[2], "valeur": 16}]},
                       {"nom": n[4], "parts": [{"nom": n[1], "valeur": 38, "accent": True},
                                               {"nom": n[0], "valeur": 52}, {"nom": n[2], "valeur": 10}]}],
            "sources": [S_CNC]}


def v_ecart(langue="fr"):
    return {"type": "ecart",
            "titre": {"fr": "Le GIEC sous-estime de 6 mm par an l'affaissement d'Alexandrie",
                      "pt": "O IPCC subestima em 6 mm por ano o afundamento de Alexandria"}[langue],
            "unite": {"fr": "mm/an", "pt": "mm/ano"}[langue],
            "colonnes": {"fr": ["Projection du GIEC", "Mesure satellite"],
                         "pt": ["Projeção do IPCC", "Medição por satélite"]}[langue],
            "items": [{"nom": {"fr": "Alexandrie", "pt": "Alexandria"}[langue], "de": 0.3, "a": 6.4, "accent": True},
                      {"nom": "Lagos", "de": 0.5, "a": 5.1}, {"nom": "Luanda", "de": 0.4, "a": 4.2},
                      {"nom": {"fr": "Jakarta", "pt": "Jacarta"}[langue], "de": 0.6, "a": 3.3}],
            "sources": [S_NATURE]}


def v_echelle(langue="fr"):
    n = {"fr": ["Plus gros data center d'Amsterdam", "Un réacteur nucléaire", "Consommation moyenne de Paris",
                "Campus prévu à Cochise"],
         "pt": ["Maior data center de Amsterdã", "Um reator nuclear", "Consumo médio de Paris",
                "Campus previsto em Cochise"]}[langue]
    return {"type": "echelle",
            "titre": {"fr": "Le campus de Cochise demanderait autant que 6 réacteurs nucléaires",
                      "pt": "O campus de Cochise exigiria tanto quanto 6 reatores nucleares"}[langue],
            "unite": "MW",
            "items": [{"nom": n[0], "valeur": 78}, {"nom": n[1], "valeur": 1000, "repere": True},
                      {"nom": n[2], "valeur": 2400, "repere": True}, {"nom": n[3], "valeur": 6000, "accent": True}],
            "sources": [S_AIE]}


def v_carte_bresil(langue="fr"):
    return {"type": "carte",
            "titre": {"fr": "Cubatão est à 15 km de Santos, au pied d'un plateau de 700 m",
                      "pt": "Cubatão fica a 15 km de Santos, ao pé de um planalto de 700 m"}[langue],
            "lieux": [{"nom": "Cubatão", "lat": -23.89, "lon": -46.42, "accent": True}],
            "sources": [src("Natural Earth", "https://www.naturalearthdata.com/")]}


def v_cascade(langue="fr"):
    n = {"fr": ["Prix payé en rayon", "Marge du distributeur", "Transformation et emballage", "Transport et logistique",
                "Part de l'éleveur"],
         "pt": ["Preço pago na prateleira", "Margem do varejista", "Transformação e embalagem", "Transporte e logística",
                "Parte do produtor"]}[langue]
    return {"type": "cascade",
            "titre": {"fr": "Sur un litre de lait à 1,15 €, l'éleveur touche moins de 50 centimes",
                      "pt": "De um litro de leite a 1,15 €, o produtor recebe menos de 50 centavos"}[langue],
            "unite": "€",
            "depart": {"nom": n[0], "valeur": 1.15},
            "etapes": [{"nom": n[1], "valeur": -0.21}, {"nom": n[2], "valeur": -0.33},
                       {"nom": n[3], "valeur": -0.13}],
            "arrivee": {"nom": n[4], "accent": True}, "exemple": True, "sources": [S_INSEE]}


def v_barres(langue="fr"):
    return {"type": "barres",
            "titre": {"fr": "Le Nordeste perd 2,4 points de chômage en un an, deux fois la moyenne",
                      "pt": "O Nordeste perde 2,4 pontos de desemprego em um ano, o dobro da média"}[langue],
            "unite": {"fr": "points", "pt": "pontos"}[langue],
            "items": [{"nom": "Nordeste", "valeur": -2.4, "accent": True}, {"nom": "Norte", "valeur": -1.6},
                      {"nom": "Sudeste", "valeur": -1.1}, {"nom": "Sul", "valeur": -0.7},
                      {"nom": "Centro-Oeste", "valeur": -0.9}],
            "reference": {"nom": {"fr": "Moyenne nationale", "pt": "Média nacional"}[langue], "valeur": -1.2},
            "sources": [S_IBGE]}


def v_courbe_yen():
    pts = [["2026-06-01", 142.1], ["2026-06-15", 142.8], ["2026-07-01", 143.0], ["2026-07-15", 144.2],
           ["2026-08-01", 146.5], ["2026-08-15", 147.1], ["2026-09-01", 148.9], ["2026-09-15", 147.6],
           ["2026-10-01", 149.8], ["2026-10-15", 151.2], ["2026-10-30", 152.4], ["2026-11-15", 154.9],
           ["2026-12-01", 156.2]]
    return {"type": "courbe", "titre": "Le yen a perdu 9 % face au dollar depuis juin",
            "unite": "yens pour 1 $", "series": [{"nom": "USD/JPY", "points": pts, "accent": True}],
            "reperes": [{"date": "2026-10-30", "texte": "La Banque du Japon maintient son taux"}],
            "reference": {"valeur": 150, "texte": "seuil d'intervention supposé"},
            "legende": "Regarder le passage du seuil, début octobre, sans réaction de Tokyo.", "sources": [S_BCE]}


def v_points(langue="fr"):
    return {"type": "points",
            "titre": {"fr": "3,5 % des ménages possèdent la moitié des logements loués par des particuliers",
                      "pt": "3,5 % das famílias possuem metade dos imóveis alugados por particulares"}[langue],
            "total": 100,
            "groupes": [{"nom": {"fr": "ménages qui possèdent cinq logements ou plus",
                                 "pt": "famílias com cinco imóveis ou mais"}[langue], "nombre": 3.5, "accent": True}],
            "sources": [S_INSEE]}


def v_tableau_taux():
    return {"type": "tableau", "titre": "Emprunter en yens coûte 4 points de moins qu'en dollars",
            "entete": "Fin novembre 2026",
            "colonnes": [{"nom": "Taux directeur", "unite": "%", "accent": True},
                         {"nom": "Taux à 10 ans", "unite": "%"},
                         {"nom": "Inflation sur un an", "unite": "%", "echelle": True},
                         {"nom": "Monnaie face au dollar", "unite": "%"}],
            "lignes": [{"nom": "Japon", "valeurs": [0.5, 1.1, 2.9, -9.0]},
                       {"nom": "États-Unis", "valeurs": [4.5, 4.3, 3.1, None]},
                       {"nom": "Zone euro", "valeurs": [2.0, 2.6, 2.2, 1.8]},
                       {"nom": "Suisse", "valeurs": [0.25, 0.7, 0.6, 3.4]},
                       {"nom": "Royaume-Uni", "valeurs": [4.0, 4.4, 3.8, 0.9]}],
            "sources": [S_BCE]}


# ---------------------------------------------------------------- jour fr

def court(langue, mots):
    """Remplissage de l'édition du jour : paragraphes de deux phrases, sous 50 mots."""
    return remplir(langue, mots, par_paragraphe=2)


AXIOS = {
    "fr": {"pourquoi": "Le sujet touche un marché que suivent les industriels européens.",
           "faits": ["Premier fait, une ligne courte.", "Deuxième fait, une ligne courte.",
                     "Troisième fait, une ligne courte."],
           "limites": "L'effet réel dépendra de la mise en œuvre, que rien ne garantit encore."},
    "pt": {"pourquoi": "O assunto toca um mercado acompanhado pela indústria europeia.",
           "faits": ["Primeiro fato, uma linha curta.", "Segundo fato, uma linha curta.",
                     "Terceiro fato, uma linha curta."],
           "limites": "O efeito real dependerá da aplicação, que nada garante ainda."},
}


def modele(rubriques, langue):
    """Champs du modèle d'article (pourquoi, faits, limites) sur les rubriques d'actualité."""
    import publier  # noqa: E402  (import tardif, comme dans ia_fr)
    for r in rubriques:
        if r["etiquette"] in publier.AXIOS:
            r.update(json.loads(json.dumps(AXIOS[langue])))
    return rubriques


def photo(legende, nature="photo"):
    """Image d'essai locale (img/batiment.jpg ou img/portrait.jpg) ; une par rubrique d'actualité du jour."""
    portrait = nature == "portrait"
    return {"type": "image", "nature": nature, "fichier": "img/portrait.jpg" if portrait else "img/batiment.jpg",
            "largeur": 360 if portrait else 1100, "legende": legende,
            "credit": {"titre": "Image de test", "url": "https://commons.wikimedia.org/"}}


# Édition du jour : 3 graphiques au plus, de types différents (cartes de lieux exceptées), une image par rubrique
# d'actualité, longueurs plafonnées (publier.CIBLES). Les autres types sont dessinés par test_visuels depuis
# tous_les_visuels().

def jour_fr():
    r = []
    r.append({"etiquette": "Monde", "titre": "L'Europe signe avec l'Indonésie, qui garde son nickel brut",
              "blocs": [p("L'Union européenne et l'Indonésie ont signé le 21 novembre un accord de libre-échange "
                          "négocié pendant une décennie. Jakarta y garde le droit d'interdire l'export de minerai brut."),
                        photo("La fonderie de nickel de Morowali, sur l'île de Sulawesi."),
                        p("Les fonderies tournent au charbon, ce qui pose un problème aux règles carbone européennes."),
                        v_carte_indonesie()]
              + court("fr", 200)
              + [p("La ratification par le Parlement européen est attendue au printemps.")],
              "sources": [S_REUTERS, src("Commission européenne", "https://policy.trade.ec.europa.eu/")]})
    r.append({"etiquette": "France", "titre": "Prix du lait : la part de l'éleveur ne bouge pas malgré Egalim",
              "blocs": [p("Les négociations commerciales annuelles s'ouvrent avec une date avancée pour les petits "
                          "fournisseurs. Les éleveurs demandent que la loi Egalim soit enfin appliquée."),
                        photo("Une salle de traite dans le Cantal."),
                        v_cascade(),
                        p("La marge des industriels reste la plus difficile à mesurer, faute de comptes détaillés.")]
              + court("fr", 120),
              "sources": [S_INSEE, src("Observatoire des prix et des marges", "https://observatoire-prixmarges.franceagrimer.fr/")]})
    r.append({"etiquette": "Brésil", "titre": "À Cubatão, la route de la Serra do Mar passe au péage sans barrière",
              "blocs": [p("Entre São Paulo et la côte, la concession remplace les cabines par des portiques. "
                          "Les camions du port de Santos sont les premiers concernés."),
                        photo("La route Anchieta dans la Serra do Mar."), v_carte_bresil()]
              + court("fr", 170),
              "sources": [S_IBGE, src("Folha de S.Paulo", "https://www1.folha.uol.com.br/")]})
    r.append({"etiquette": "Le chiffre du jour", "titre": "6 000 MW",
              "blocs": [p("C'est la puissance demandée par un campus de calcul prévu en Arizona, selon le dossier "
                          "déposé auprès du régulateur local."),
                        p("Le réseau régional n'a pas aujourd'hui de capacité disponible de cet ordre.")]
              + court("fr", 90),
              "sources": [S_AIE, src("Arizona Corporation Commission", "https://azcc.gov/")]})
    r.append({"etiquette": "Comprendre", "titre": "Le carry trade, ou comment le yen finance les marchés",
              "couverture": photo("Le siège de la Banque du Japon, à Tokyo."),
              "blocs": [p("Emprunter là où l'argent est bon marché et placer là où il rapporte : le principe tient en "
                          "une phrase, le risque en une autre."),
                        {"type": "chiffre", "valeur": "4 points", "texte": "d'écart de taux entre le dollar et le yen"},
                        p("Tant que le yen reste faible, l'opération rapporte la différence de taux.")]
              + court("fr", 290),
              "sources": [S_BCE, src("Banque des règlements internationaux", "https://www.bis.org/publ/qtrpdf/")]})
    r.append({"etiquette": "Finance", "titre": "Le yen au plus bas, Tokyo laisse filer",
              "blocs": [{"type": "liste", "items": ["Nikkei : clôture en hausse, porté par les exportateurs.",
                                                    "Rendement japonais à dix ans : stable.",
                                                    "Pétrole : en légère baisse.",
                                                    "Or : nouveau record en séance."]},
                        p("Le yen a franchi un seuil que les marchés croyaient défendu par Tokyo."), v_courbe_yen(),
                        photo("Katayama Satsuki, ministre des Finances du Japon.", "portrait"),
                        p("Le ministère des Finances n'a fait aucun commentaire depuis la réunion de la banque centrale.")]
              + court("fr", 140),
              "sources": [S_BCE, S_REUTERS]})
    r.append({"etiquette": "Cinéma", "titre": "Les films français reprennent la tête des entrées",
              "blocs": [p("Le CNC publie son bilan provisoire de l'année : la part des films français progresse "
                          "pour la troisième année."), photo("Une salle du cinéma Le Grand Rex, à Paris."),
                        p("La comédie porte la plus grande part de la hausse, loin devant le film d'auteur.")]
              + court("fr", 130),
              "sources": [S_CNC, src("Le Film français", "https://www.lefilmfrancais.com/")]})
    r.append({"etiquette": "Environnement", "titre": "Les villes côtières s'enfoncent plus vite que prévu",
              "blocs": [p("Une équipe a mesuré par satellite l'affaissement du sol de vingt grandes villes côtières."),
                        photo("Le front de mer de Jakarta, l'une des villes mesurées."),
                        p("L'écart vient surtout du pompage des nappes, absent des projections globales.")]
              + court("fr", 180),
              "sources": [S_NATURE, src("NASA Earth Observatory", "https://earthobservatory.nasa.gov/")]})
    r.append({"etiquette": "Carte expliquée", "titre": "Où le vent fait l'électricité",
              "blocs": [p("La carte montre la part du vent dans la production d'électricité de chaque pays."),
                        v_choroplethe(), p("Le nord de l'Europe se détache, comme l'Uruguay en Amérique du Sud.")]
              + court("fr", 130),
              "sources": [S_OWID]})
    return {
        "langue": "fr", "date_texte": "Mercredi 2 décembre 2026",
        "une": {"texte": "Le Japon laisse filer le yen : la monnaie a franchi mardi le seuil de 156 yens pour un "
                         "dollar, sans intervention de Tokyo.", "sources": [S_REUTERS]},
        "rubriques": modele(r, "fr"),
        "breves": [{"rubrique": "Europe", "items": ["Lisbonne, mardi : le métro annonce une ligne circulaire.",
                                                     "Varsovie, lundi : le budget de la défense atteint un record."],
                    "sources": [S_REUTERS]},
                   {"rubrique": "Afrique", "items": ["Accra, mardi : la banque centrale relève ses taux.",
                                                      "Nairobi, lundi : le port de Mombasa bat son record."],
                    "sources": [S_REUTERS]}],
        "quiz": quiz("fr", [
            ("Quel métal l'Indonésie refuse-t-elle d'exporter brut ?", ["Le nickel", "Le cuivre", "L'étain"], 0,
             "Jakarta interdit l'export du minerai de nickel brut."),
            ("Que finance le carry trade ?", ["Des placements en dollars", "Des achats d'or", "Des prêts immobiliers"],
             0, "On emprunte en yens pour placer en dollars."),
            ("Quelle part des entrées font les films français ?", ["Moins d'un tiers", "Plus de 40 %", "Plus de 60 %"],
             1, "Bilan provisoire du CNC."),
            ("Pourquoi les villes côtières s'enfoncent-elles ?", ["Le pompage des nappes", "Les marées", "Le vent"], 0,
             "Le pompage des nappes souterraines tasse le sol."),
            ("Quelle ville a relevé ses taux mardi ?", ["Accra", "Nairobi", "Dakar"], 0,
             "La banque centrale du Ghana siège à Accra."),
        ]),
    }


# ---------------------------------------------------------------- jour pt

def jour_pt():
    r = []
    r.append({"etiquette": "Mundo", "titre": "A Europa assina com a Indonésia, que mantém o níquel bruto",
              "blocs": [p("A União Europeia e a Indonésia assinaram em 21 de novembro um acordo de livre comércio."),
                        photo("A fundição de níquel de Morowali, na ilha de Sulawesi."),
                        v_carte_indonesie("pt"), p("As fundições funcionam a carvão.")]
              + court("pt", 230) + [p("A ratificação é esperada na primavera europeia.")],
              "sources": [S_REUTERS, src("Comissão Europeia", "https://policy.trade.ec.europa.eu/")]})
    r.append({"etiquette": "Brasil", "titre": "Em Cubatão, a estrada da Serra do Mar adota o pedágio sem cancela",
              "blocs": [p("Entre São Paulo e o litoral, a concessionária troca as cabines por pórticos."),
                        photo("A rodovia Anchieta na Serra do Mar."), v_carte_bresil("pt")] + court("pt", 180),
              "sources": [S_IBGE, src("Folha de S.Paulo", "https://www1.folha.uol.com.br/")]})
    r.append({"etiquette": "França", "titre": "Preço do leite: a parte do produtor não muda",
              "blocs": [p("As negociações comerciais anuais começam com data antecipada para pequenos fornecedores."),
                        photo("Uma sala de ordenha no Cantal."),
                        v_cascade("pt"), p("A margem da indústria é a mais difícil de medir.")] + court("pt", 150),
              "sources": [S_INSEE, src("Le Monde", "https://www.lemonde.fr/economie/")]})
    r.append({"etiquette": "Política brasileira", "titre": "O desemprego cai mais rápido no Nordeste",
              "blocs": [p("O IBGE divulgou a pesquisa trimestral por região."),
                        photo("A sede do IBGE, no Rio de Janeiro."), v_barres("pt"),
                        p("O aumento do salário mínimo explica parte da diferença.")] + court("pt", 170),
              "sources": [S_IBGE, src("Agência Brasil", "https://agenciabrasil.ebc.com.br/")]})
    r.append({"etiquette": "O número do dia", "titre": "6 000 MW",
              "blocs": [p("É a potência pedida por um campus de computação previsto no Arizona.")]
              + court("pt", 110),
              "sources": [S_AIE, src("Arizona Corporation Commission", "https://azcc.gov/")]})
    r.append({"etiquette": "Arquitetura", "titre": "Uma biblioteca de taipa no sertão",
              "blocs": [p("O edifício usa terra do próprio terreno e ventilação cruzada."),
                        photo("A biblioteca vista do pátio, em novembro.")]
              + court("pt", 150),
              "sources": [src("ArchDaily Brasil", "https://www.archdaily.com.br/"), S_IBGE]})
    r.append({"etiquette": "Cinema", "titre": "Os filmes franceses voltam à frente",
              "blocs": [p("O CNC publicou o balanço provisório do ano."), photo("Uma sala do cinema Le Grand Rex, em Paris."),
                        p("A comédia responde pela maior parte do aumento.")] + court("pt", 150),
              "sources": [S_CNC, src("Le Film français", "https://www.lefilmfrancais.com/")]})
    r.append({"etiquette": "Meio ambiente", "titre": "Cidades costeiras afundam mais rápido que o previsto",
              "blocs": [p("Uma equipe mediu por satélite o afundamento do solo de vinte cidades costeiras."),
                        photo("A orla de Jacarta, uma das cidades medidas."),
                        p("A diferença vem sobretudo do bombeamento dos lençóis freáticos.")]
              + court("pt", 190),
              "sources": [S_NATURE, src("NASA Earth Observatory", "https://earthobservatory.nasa.gov/")]})
    r.append({"etiquette": "Mapa explicado", "titre": "Onde o vento faz a eletricidade",
              "blocs": [p("O mapa mostra a participação do vento na geração de eletricidade de cada país."),
                        v_choroplethe("pt"), p("O norte da Europa se destaca, assim como o Uruguai.")]
              + court("pt", 140),
              "sources": [S_OWID]})
    return {
        "langue": "pt", "date_texte": "Quarta-feira, 2 de dezembro de 2026",
        "une": {"texte": "O Japão deixa o iene cair: a moeda passou na terça-feira de 156 ienes por dólar.",
                "sources": [S_REUTERS]},
        "rubriques": modele(r, "pt"),
        "breves": [{"rubrique": "Europa", "items": ["Lisboa, terça-feira: o metrô anuncia uma linha circular.",
                                                     "Varsóvia, segunda-feira: o orçamento de defesa bate recorde."],
                    "sources": [S_REUTERS]}],
        "quiz": quiz("pt", [
            ("Que metal a Indonésia se recusa a exportar bruto?", ["Níquel", "Cobre", "Estanho"], 0,
             "Jacarta proíbe a exportação de minério de níquel bruto."),
            ("Onde fica Cubatão?", ["Perto de Santos", "Perto de Recife", "Perto de Manaus"], 0,
             "Cubatão fica ao pé da Serra do Mar."),
            ("Qual região teve a maior queda do desemprego?", ["Nordeste", "Sul", "Sudeste"], 0, "Dados do IBGE."),
            ("De onde vem o afundamento das cidades costeiras?", ["Bombeamento de água", "Marés", "Vento"], 0,
             "O bombeamento compacta o solo."),
            ("Qual país tira mais eletricidade do vento?", ["Dinamarca", "Brasil", "Japão"], 0,
             "Mais da metade da eletricidade dinamarquesa vem do vento."),
        ]),
    }


def visuels_essai():
    """Tous les visuels des fixtures, dans les deux langues, pour test_visuels (indépendamment des éditions)."""
    sortie = []
    for langue in ("fr", "pt"):
        for f in (v_carte_indonesie, v_chronologie, v_choroplethe, v_empile, v_ecart, v_echelle, v_carte_bresil,
                  v_cascade, v_barres, v_points):
            sortie.append((f(langue), langue))
    return sortie + [(v_courbe_yen(), "fr"), (v_tableau_taux(), "fr")]


# ---------------------------------------------------------------- semaine fr

def semaine_fr():
    courbe_dram = {"type": "courbe",
                   "titre": "Le prix de la mémoire DRAM a doublé en un an, celui de la NAND a pris 40 %",
                   "unite": "indice 100 en novembre 2025",
                   "series": [{"nom": "DRAM", "accent": True,
                               "points": [["2025-11", 100], ["2026-01", 112], ["2026-03", 126], ["2026-05", 141],
                                          ["2026-07", 158], ["2026-09", 181], ["2026-11", 204]]},
                              {"nom": "Mémoire NAND",
                               "points": [["2025-11", 100], ["2026-01", 104], ["2026-03", 109], ["2026-05", 116],
                                          ["2026-07", 124], ["2026-09", 131], ["2026-11", 140]]}],
                   "reperes": [{"date": "2026-03", "texte": "Commandes géantes des centres de données"}],
                   "sources": [src("TrendForce", "https://www.trendforce.com/price")]}
    matrice_clients = {"type": "matrice",
                       "titre": "Les puces d'IA rapportent 70 % de marge aux fabricants de mémoire et croissent de 85 %",
                       "axes": {"x": {"nom": "Croissance de la demande en 2026", "unite": "%", "seuil": 10},
                                "y": {"nom": "Marge brute des fabricants", "unite": "%", "seuil": 30, "min": 0}},
                       "quadrants": ["Rentables et calmes", "Moteurs", "Marchés mûrs", "Volumes sans marge"],
                       "points": [{"nom": "Puces d'IA", "x": 85, "y": 70, "taille": 84, "accent": True},
                                  {"nom": "Ordinateurs", "x": 5, "y": 34, "taille": 14},
                                  {"nom": "Téléphones", "x": -4, "y": 21, "taille": 12},
                                  {"nom": "Automobile", "x": 18, "y": 12, "taille": 10},
                                  {"nom": "Serveurs classiques", "x": 34, "y": 46, "taille": 7},
                                  {"nom": "Consoles", "x": -12, "y": 8, "taille": 2.5}],
                       "taille": {"nom": "Ventes", "unite": "Md$"},
                       "sources": [src("TrendForce", "https://www.trendforce.com/price")]}
    surfaces = {"type": "surfaces", "titre": "Le méthane des vaches pèse 40 fois les émissions des vols intérieurs",
                "unite": "kt CO2e",
                "items": [{"nom": "Fermentation dans l'estomac du bétail", "valeur": 32000, "accent": True},
                          {"nom": "Vols intérieurs", "valeur": 800}],
                "sources": [src("Ministry for the Environment", "https://environment.govt.nz/")]}
    s1 = {"etiquette": "Géoéconomie", "titre": "La mémoire informatique, nouveau goulet de l'IA",
          "chapo": "Les centres de données achètent toute la mémoire disponible. Les fabricants d'ordinateurs paient la note.",
          "couverture": {"ville": "Icheon", "lat": 37.27, "lon": 127.44,
                         "titre": "Icheon, où se fabrique un tiers de la mémoire du monde"},
          "blocs": [p("Le marché de la mémoire vit une hausse sans précédent depuis un an."), courbe_dram,
                    p("Les contrats à long terme se négocient désormais à l'année.")]
          + remplir("fr", 600) + [matrice_clients, p("Les fabricants de téléphones réduisent la mémoire de leurs modèles.")]
          + remplir("fr", 600),
          "sources": [src("TrendForce", "https://www.trendforce.com/price"), S_REUTERS]}
    s1["couverture"]["sources"] = [src("Natural Earth", "https://www.naturalearthdata.com/")]
    s2 = {"etiquette": "Environnement", "titre": "La Nouvelle-Zélande renonce à taxer le méthane de ses vaches",
          "chapo": "Le gouvernement a abandonné la taxe sur les émissions agricoles. Il mise sur une pilule et un vaccin.",
          "couverture": {"type": "image", "nature": "photo", "fichier": "img/batiment.jpg",
                         "legende": "Pâturage de la région de Waikato.",
                         "credit": {"titre": "Photo d'essai", "url": "https://commons.wikimedia.org/"}},
          "blocs": [p("Dans le pays, l'élevage produit plus de la moitié des émissions brutes."), surfaces,
                    p("Le bolus testé a réduit le méthane d'un troupeau pendant plusieurs mois.")]
          + remplir("fr", 600)
          + [{"type": "etapes", "titre": "Comment agit le bolus",
              "pas": [{"titre": "Ingestion", "detail": "Le bolus reste dans le rumen et diffuse un inhibiteur."},
                      {"titre": "Blocage", "detail": "L'inhibiteur freine les microbes qui produisent le méthane."},
                      {"titre": "Mesure", "detail": "Des chambres respiratoires mesurent l'effet sur chaque animal."}]},
             p("Les éleveurs attendent un prix par animal avant de s'engager."), v_points()]
          + remplir("fr", 600),
          "sources": [src("Ministry for the Environment", "https://environment.govt.nz/"), S_NATURE]}
    return {"langue": "fr", "date_texte": "Dimanche 29 novembre 2026", "date_texte_semaine": "Semaine du 23 novembre 2026",
            "sujets": [s1, s2]}


# ---------------------------------------------------------------- veille IA

def ia_fr():
    courbe_conso = {"type": "courbe",
                    "titre": "La consommation des data centers a doublé en six ans, à 415 TWh en 2024",
                    "unite": "TWh par an, monde",
                    "series": [{"nom": "Data centers", "accent": True,
                                "points": [["2018", 205], ["2019", 220], ["2020", 240], ["2021", 270], ["2022", 310],
                                           ["2023", 360], ["2024", 415]]}],
                    "reperes": [{"date": "2022-11", "texte": "Arrivée des assistants conversationnels"}],
                    "zero": True, "sources": [S_AIE]}
    carte_sites = {"type": "carte", "titre": "Trois campus prévus, à plus de 1 500 km les uns des autres",
                   "lieux": [{"nom": "Harwood", "lat": 46.88, "lon": -96.88},
                             {"nom": "Cochise", "lat": 32.0, "lon": -109.9, "accent": True},
                             {"nom": "Corpus Christi", "lat": 27.8, "lon": -97.4}],
                   "sources": [src("Natural Earth", "https://www.naturalearthdata.com/")]}
    barres_votes = {"type": "barres", "titre": "Le Texas a voté 14 encadrements locaux, trois fois plus que l'Ohio",
                    "unite": "votes",
                    "items": [{"nom": "Texas", "valeur": 14, "accent": True}, {"nom": "Virginie", "valeur": 9},
                              {"nom": "Géorgie", "valeur": 7}, {"nom": "Arizona", "valeur": 6},
                              {"nom": "Ohio", "valeur": 5}],
                    "sources": [src("Data Center Watch", "https://www.datacenterwatch.org/")]}
    points_votes = {"type": "points", "titre": "Sur 41 votes locaux, une seule commune a refusé d'encadrer",
                    "total": 41,
                    "groupes": [{"nom": "commune qui a refusé", "nombre": 1, "accent": True},
                                {"nom": "communes qui ont voté un encadrement", "nombre": 40}],
                    "sources": [src("Data Center Watch", "https://www.datacenterwatch.org/")]}
    ecart_emploi = {"type": "ecart", "titre": "Les offres d'emploi d'illustrateur ont baissé de 30 % en deux ans",
                    "unite": "offres pour 1 000",
                    "colonnes": ["2024", "2026"],
                    "items": [{"nom": "Illustration", "de": 4.1, "a": 2.9, "accent": True},
                              {"nom": "Montage", "de": 3.4, "a": 3.1}, {"nom": "Animation 3D", "de": 2.6, "a": 2.7},
                              {"nom": "Doublage", "de": 1.9, "a": 1.5}],
                    "sources": [S_OIT]}
    courbe_prix = {"type": "courbe", "titre": "Le prix d'un million de jetons a été divisé par 30 en trois ans",
                   "unite": "$ par million de jetons",
                   "series": [{"nom": "Modèle de référence", "accent": True,
                               "points": [["2023-03", 60], ["2023-11", 30], ["2024-05", 15], ["2024-11", 10],
                                          ["2025-06", 5], ["2026-01", 3], ["2026-11", 2]]}],
                   "zero": True, "sources": [S_EPOCH]}
    empile_cloud = {"type": "empile", "titre": "Trois groupes louent 63 % du calcul en nuage dans le monde",
                    "unite": "%",
                    "barres": [{"nom": "Marché du calcul en nuage, 2026",
                                "parts": [{"nom": "Amazon", "valeur": 30}, {"nom": "Microsoft", "valeur": 21},
                                          {"nom": "Google", "valeur": 12, "accent": True},
                                          {"nom": "Autres", "valeur": 37}]}],
                    "sources": [src("Synergy Research", "https://www.srgresearch.com/")]}
    surfaces_memoire = {"type": "surfaces", "titre": "Un modèle de 70 milliards de paramètres occupe 140 Go, 18 fois un téléphone",
                        "unite": "Go",
                        "items": [{"nom": "Modèle en 16 bits", "valeur": 140, "accent": True},
                                  {"nom": "Mémoire d'un téléphone récent", "valeur": 8}],
                        "sources": [S_EPOCH]}
    cascade_tri = {"type": "cascade", "titre": "Sur 2 millions de réponses du grand modèle, 1,6 million servent au petit",
                   "unite": "M",
                   "depart": {"nom": "Réponses du grand modèle", "valeur": 2.0},
                   "etapes": [{"nom": "Réponses fausses", "valeur": -0.22},
                              {"nom": "Hors sujet", "valeur": -0.11},
                              {"nom": "Doublons", "valeur": -0.07}],
                   "arrivee": {"nom": "Exemples gardés", "accent": True},
                   "sources": [src("arXiv", "https://arxiv.org/abs/2402.13116")]}
    r = [
        {"id": "environnement", "etiquette": "Environnement",
         "titre": "Aux États-Unis, les data centers se décident désormais dans les urnes",
         "chapo": "Quarante et un votes locaux, un campus de six gigawatts en Arizona. Le réseau électrique devient l'enjeu.",
         "blocs": [p("Les data centers ne s'installent plus sans débat local."), v_echelle(),
                   p("Le gestionnaire de réseau a demandé une étude d'impact complète.")]
         + remplir("fr", 500) + [carte_sites, p("Les trois projets visent des terrains déjà raccordés.")]
         + remplir("fr", 450) + [courbe_conso, p("La croissance ralentirait si les puces gagnaient en efficacité.")]
         + remplir("fr", 300)
         + [{"type": "suite", "titre": "Les votes locaux, État par État", "minutes": 2,
             "blocs": [p("La plupart des encadrements portent sur le bruit et l'eau."), barres_votes,
                       p("Les règles varient beaucoup d'un comté à l'autre.")] + remplir("fr", 280)}],
         "sources": [S_AIE, src("Data Center Watch", "https://www.datacenterwatch.org/")]},
        {"id": "prospective", "etiquette": "Prospective",
         "titre": "Les métiers de l'image reculent là où les outils génératifs arrivent en premier",
         "chapo": "Les offres d'illustration baissent, celles d'animation tiennent. Les syndicats négocient des clauses.",
         "blocs": [p("Une étude compare les offres d'emploi avant et après l'arrivée des générateurs d'images."),
                   ecart_emploi, p("Les postes qualifiés résistent mieux que les commandes ponctuelles.")]
         + remplir("fr", 550) + [points_votes, p("Le refus est venu d'une commune agricole du Midwest.")]
         + remplir("fr", 520),
         "sources": [S_OIT, src("Animation Guild", "https://animationguild.org/")]},
        {"id": "finance", "etiquette": "Finance", "titre": "Le prix des jetons s'effondre, la facture du calcul grimpe",
         "chapo": "Les modèles coûtent de moins en moins cher à l'usage. Les loueurs de calcul concentrent les marges.",
         "blocs": [{"type": "liste", "items": ["Dépenses d'investissement des grands groupes : en hausse.",
                                               "Levées de la semaine : deux tours au-dessus du seuil.",
                                               "Cours des fabricants de puces : en recul."]},
                   p("La baisse du prix à l'usage ne profite pas à tous."), courbe_prix,
                   p("Les marges se déplacent vers les loueurs de calcul."), empile_cloud]
         + remplir("fr", 310),
         "sources": [S_EPOCH, src("Synergy Research", "https://www.srgresearch.com/")]},
        {"id": "fonctionnement", "etiquette": "Fonctionnement",
         "titre": "La distillation, ou comment un petit modèle apprend d'un grand",
         "chapo": "Un grand modèle répond, un petit apprend ses réponses. Le procédé explique la baisse des coûts.",
         "blocs": [p("La distillation consiste à faire apprendre à un petit modèle les réponses d'un grand."),
                   cascade_tri, p("Le filtre écarte les réponses fausses avant l'apprentissage."),
                   {"type": "etapes", "titre": "Les quatre temps de l'apprentissage",
                    "pas": [{"titre": "Collecte", "detail": "On rassemble des questions variées."},
                            {"titre": "Réponses", "detail": "Le grand modèle répond à chacune."},
                            {"titre": "Tri", "detail": "Les réponses fausses sont écartées."},
                            {"titre": "Entraînement", "detail": "Le petit modèle apprend les réponses gardées."}]}]
         + remplir("fr", 480) + [surfaces_memoire, p("La mémoire disponible limite ce qui tourne sur un téléphone.")]
         + [{"type": "suite", "titre": "Pourquoi la quantification réduit encore la taille", "minutes": 2,
             "blocs": remplir("fr", 420)}],
         "sources": [S_EPOCH, src("arXiv", "https://arxiv.org/abs/2402.13116")]},
        {"id": "voix", "etiquette": "La voix de la semaine",
         "titre": "Kate Crawford : l'IA est d'abord une industrie extractive",
         "chapo": "La chercheuse publie une enquête sur les mines et l'eau des centres de calcul.",
         "blocs": [{"type": "image", "nature": "portrait", "fichier": "img/portrait.jpg", "largeur": 360,
                    "legende": "Kate Crawford, chercheuse, autrice d'Atlas of AI.",
                    "credit": {"titre": "Photo d'essai", "url": "https://commons.wikimedia.org/"}},
                   p("Kate Crawford défend depuis longtemps une lecture matérielle de l'IA.")]
         + remplir("fr", 300)
         + [{"type": "suite", "titre": "Ce que lui répondent ses contradicteurs", "minutes": 1,
             "blocs": remplir("fr", 160)}],
         "sources": [src("Crawford, Atlas of AI", "https://katecrawford.net/"), src("Nature", "https://www.nature.com/")]},
    ]
    for x in r:  # minutes = mots du corps / 200, arrondi
        import publier  # noqa: E402  (import tardif : ce module sert aussi sans publier.py)
        x["minutes"] = max(1, round(publier.mots_corps(x) / publier.MOTS_MINUTE))
    une = ("Un campus de six gigawatts en Arizona, quarante et un votes locaux sur les data centers, et un réseau "
           "électrique qui devient le vrai sujet de la course au calcul. Cette semaine, les décisions se prennent "
           "dans les comtés : le bruit, l'eau, le prix du raccordement. Les régulateurs locaux demandent des études "
           "d'impact complètes, les gestionnaires de réseau des garanties de paiement. Les promoteurs répondent par "
           "des contrats de long terme et des centrales à gaz installées sur place, que les associations contestent "
           "devant les tribunaux de plusieurs États.")
    return {
        "langue": "fr", "date_texte": "Samedi 5 décembre 2026",
        "semaine_texte": "Semaine du 28 novembre au 4 décembre 2026",
        "une": {"titre": "Les data centers se décident dans les comtés américains", "texte": une,
                "sources": [S_AIE, src("Data Center Watch", "https://www.datacenterwatch.org/")]},
        "rubriques": r,
        "quiz": quiz("fr", [
            ("Quelle puissance demande le campus de Cochise ?", ["600 MW", "6 000 MW", "60 000 MW"], 1,
             "Six gigawatts, autant que six réacteurs."),
            ("Quel métier voit ses offres baisser le plus ?", ["Illustration", "Animation 3D", "Montage"], 0,
             "Les offres d'illustration reculent le plus."),
            ("Qu'est-ce qui baisse le plus vite ?", ["Le prix des jetons", "Le prix des puces", "Le prix de l'électricité"],
             0, "Le prix par million de jetons a été divisé par trente."),
            ("Que fait la distillation ?", ["Un petit modèle apprend d'un grand", "On compresse les données",
                                            "On refroidit les serveurs"], 0, "Le petit modèle apprend les réponses du grand."),
            ("Comment Kate Crawford décrit-elle l'IA ?", ["Une industrie extractive", "Un service gratuit",
                                                         "Une mode passagère"], 0, "C'est la thèse d'Atlas of AI."),
        ]),
    }


def images_essai():
    """Deux images neutres (aplats) pour les blocs image d'essai, sans réseau."""
    os.makedirs(os.path.join(DOSSIER, "img"), exist_ok=True)
    im = Image.new("RGB", (1100, 700), "#d9d4cc")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 470, 1100, 700), fill="#8f8a80")
    d.rectangle((300, 220, 800, 470), fill="#b9b2a6")
    im.save(os.path.join(DOSSIER, "img", "batiment.jpg"), quality=80)
    im = Image.new("RGB", (500, 600), "#cfcac2")
    d = ImageDraw.Draw(im)
    d.ellipse((170, 110, 330, 290), fill="#8a8178")
    d.rectangle((110, 330, 390, 600), fill="#5f5a54")
    im.save(os.path.join(DOSSIER, "img", "portrait.jpg"), quality=80)


def ecrire(nom, contenu):
    with open(os.path.join(DOSSIER, nom), "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(os.path.join(DOSSIER, nom))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(ICI))
    os.makedirs(DOSSIER, exist_ok=True)
    images_essai()
    ecrire("jour-fr.json", jour_fr())
    ecrire("jour-pt.json", jour_pt())
    ecrire("semaine-fr.json", semaine_fr())
    ecrire("ia-fr.json", ia_fr())
