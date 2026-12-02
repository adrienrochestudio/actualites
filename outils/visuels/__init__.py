"""Visuels de données d'Actualités, dessinés en PNG à la publication par `outils/publier.py`.

Contrat général : FORMAT.md à la racine du dépôt. Ce module ne dessine que les marques, les axes et les
étiquettes directes ; le titre, la légende et les sources sont du texte natif de l'app (hors image).

Chaque visuel est dessiné deux fois :
- `tel`   : affiché à 350 pt de large, PNG de 1050 px (échelle 3) ;
- `large` : affiché à 680 pt de large au plus, PNG de 1360 px (échelle 2).
Les tailles sont fixées en points affichés : graduations et notes 13 pt, étiquettes 14 pt, valeur mise en
avant 17 pt, rien sous 12 pt. Après dessin, le rendu est refusé (VisuelIllisible) si deux textes se
chevauchent, si un texte sort du cadre ou passe sous 12 pt, si un trait de donnée coupe un texte, si un
texte est posé sur une marque étrangère ou si un lien de schéma traverse une boîte.

Charte : fond blanc, encre #1a1a1a pour les données, gris #c8c8c8 pour le contexte, gris #666 pour les
notes, bordeaux #6b1d2a pour l'élément dont parle l'article. Un seul accent par visuel. Ni dégradé, ni
ombre, ni arrondi. Police : Source Serif 4 (natif/Fonts, coupes renommées « Actualites… »).

Champs communs à tous les types (rédigés par la tâche) :
  "type", "titre" (phrase avec le chiffre prouvé, 90 caractères au plus), "legende"?, "sources" (obligatoires),
  "unite"? (ajoutée aux valeurs si elle fait 4 caractères au plus, sinon écrite une fois en tête).
Ajoutés par publier.py : "src", "src_large", "ratio" (hauteur / largeur de src_large), "ratio_tel".

Types et champs propres :

courbe : un prix, un taux, une production qui évolue. 5 points réels au moins (contrôle de publier.py).
  {"series": [{"nom", "points": [["AAAA-MM-JJ" | "AAAA-MM" | "AAAA", valeur], ...], "accent"?}] (1 ou 2),
   "reperes"?: [{"date", "texte"}] (3 au plus), "reference"?: {"valeur", "texte"}, "zero"?: true | false}
  Valeur finale de chaque série écrite en bout de ligne ; axe des y coupé autorisé, zéro inclus d'office
  si la plus petite valeur est sous 35 % de la plus grande.

barres : classer de 2 à 10 éléments mesurés dans la même unité.
  {"items": [{"nom", "valeur", "accent"?}], "reference"?: {"nom", "valeur"},
   "tri"?: "decroissant" (défaut) | "croissant" | "aucun"}
  Ancien champ "texte" accepté pour "nom". Valeurs négatives : barres vers la gauche, signe explicite.

ecart : deux valeurs par ligne (avant et après, prévu et observé), 8 lignes au plus.
  {"colonnes": ["libellé de la première valeur", "libellé de la seconde"],
   "items": [{"nom", "de", "a", "accent"?}]}

cascade : un montant qui se décompose par étapes, 6 étapes au plus.
  {"depart": {"nom", "valeur"}, "etapes": [{"nom", "valeur" (signée), "accent"?}], "arrivee": {"nom", "accent"?},
   "exemple"?: true}  (exemple : affiche « Exemple chiffré » quand les chiffres sont illustratifs)

points : une proportion en grille de points (10 à 200), groupes remplis dans l'ordre.
  {"total": 100, "groupes": [{"nom", "nombre" (fraction permise), "accent"?}] (1 à 3), "colonnes"?: 10 | 20,
   "reste"?: "nom du reste, pour l'écrire aussi"}

echelle : un nombre hors de portée comparé à des repères connus, 6 éléments au plus, un seul axe.
  {"items": [{"nom", "valeur", "accent"?, "repere"?: true}], "log"?: true | false}
  Échelle logarithmique d'office au-delà d'un rapport de 30, signalée en clair.

surfaces : deux ou trois quantités dans un rapport de 10 ou plus, en carrés d'aire proportionnelle.
  {"items": [{"nom", "valeur", "texte"?, "accent"?}]}

empile : répartition d'un total, 1 à 4 barres de 2 à 6 parts ; une part garde sa couleur d'une barre à l'autre.
  {"barres": [{"nom"?, "parts": [{"nom", "valeur", "accent"?}], "total"?}]}

chronologie : dates placées à l'échelle réelle, 8 événements au plus, 8 mots au plus par événement.
  {"evenements": [{"date", "texte", "accent"?}], "periodes"?: [{"de", "a", "texte"}]}
  Horizontale sur grand écran (verticale si les dates sont trop serrées), verticale sur téléphone
  au-delà de trois événements.

carte : localiser un à huit lieux peu connus d'un même article.
  {"lieux": [{"nom", "lat", "lon", "accent"?}], "reperes"?: ["nom de ville de geo/villes.json", ...] (2 au plus)}
  Cadrage automatique sur l'emprise des lieux (cadre de 300 km au moins, un continent au plus), encart de
  situation si le cadre fait moins de 1 000 km, une ou deux villes de repère (geo/villes.json, Natural Earth,
  capitale du pays puis plus grande ville du cadre), noms des grands pays, barre d'échelle en km.
  Ancien format {"ville", "lat", "lon"} : converti par publier.py.

choroplethe : une donnée par pays, données en ligne (le shell de la tâche n'atteint pas Our World in Data).
  {"valeurs": {"France": 12.3, "Denmark": 57, ...}, "classes"?: [seuils croissants, 4 au plus],
   "cadrage"?: "monde" | "europe" | "afrique" | "asie" | "moyen_orient" | "amerique_nord" | "amerique_sud"
               | "amerique_latine" | "oceanie" | [lon_min, lat_min, lon_max, lat_max],
   "annotations"?: [{"pays", "texte"}] (4 au plus), "lien"?: "https://ourworldindata.org/..."}
  Noms de pays : nom anglais de geo/pays.geojson (ADMIN ou NAME) ou nom français. Cinq paliers d'une seule
  teinte, du gris au bordeaux ; pays sans donnée hachurés.

schema : réservé à un circuit fermé ou un rapport de force chiffré, 6 nœuds au plus.
  {"forme"?: "boucle" | "etoile" | "ligne", "noeuds": [{"id", "texte", "valeur"?, "detail"?, "accent"?}],
   "liens": [{"de", "vers", "valeur"?, "texte"?}]}
  Une quantité sur la moitié des liens au moins, pas de chaîne linéaire (bloc `etapes` en texte à la
  place) : contrôles de publier.py.

Usage en ligne de commande (mise au point) :
  python3 outils/visuels bloc.json dossier/ [--langue pt]
VISUELS_BROUILLON=1 garde aussi l'image d'un rendu refusé (suffixe -refuse) pour la regarder.
"""
import importlib
import os

from .commun import CIBLES, Toile, VisuelIllisible

TYPES = ("courbe", "barres", "ecart", "cascade", "points", "echelle", "surfaces", "empile", "chronologie",
         "carte", "choroplethe", "schema")

__all__ = ["TYPES", "VisuelIllisible", "dessiner", "verifier"]


def module(type_):
    if type_ not in TYPES:
        raise VisuelIllisible(f"type de visuel inconnu : {type_}")
    return importlib.import_module(f".{type_}", __name__)


def verifier(b):
    """Contrôle de forme du bloc (champs, nombres d'éléments), sans dessiner."""
    module(b.get("type")).verifier(b)


def dessiner(b, dossier, nom, langue="fr"):
    """Dessine le bloc pour chaque cible dans dossier/{nom}-{cible}.png.
    Renvoie {"tel": {"fichier", "ratio"}, "large": {"fichier", "ratio"}} ; lève VisuelIllisible si refusé."""
    m = module(b.get("type"))
    m.verifier(b)
    sortie = {}
    for cible in CIBLES:
        t = Toile(cible, langue)
        try:
            hauteur = m.dessiner(b, t)
            t.terminer(hauteur)
            problemes = t.controler()
        except Exception:
            t.fermer()
            raise
        if problemes:
            if os.environ.get("VISUELS_BROUILLON"):  # mise au point : on garde l'image refusée pour la regarder
                t.enregistrer(os.path.join(dossier, f"{nom}-{cible.nom}-refuse.png"))
            t.fermer()
            raise VisuelIllisible(f"rendu {cible.nom} refusé : " + " ; ".join(dict.fromkeys(problemes)))
        fichier = f"{nom}-{cible.nom}.png"
        largeur, hauteur_px = t.enregistrer(os.path.join(dossier, fichier))
        sortie[cible.nom] = {"fichier": fichier, "ratio": round(hauteur_px / largeur, 4)}
    return sortie
