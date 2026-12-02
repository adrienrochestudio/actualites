"""Carte par pays : une valeur par pays, cinq classes au plus, d'un gris clair au bordeaux."""
import math

from matplotlib.patches import Rectangle

from . import geo
from .carte import fond
from .commun import (CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, TEL, Rect, decimales_de, exiger,
                     nombre, nombre_valide)

# Une seule teinte, du gris vers le bordeaux de la charte, en paliers nets.
PALIERS = ["#e9e4e5", "#d0b7bc", "#ae8590", "#8c5262", "#6b1d2a"]
TEXTES_SANS = {"fr": "pas de donnée", "pt": "sem dados"}
MAX_ANNOTATIONS = 4
CADRAGES = {  # lon min, lat min, lon max, lat max
    "europe": (-25, 34, 42, 71),
    "afrique": (-19, -36, 53, 38),
    "asie": (25, -11, 150, 56),
    "moyen_orient": (25, 12, 63, 42),
    "amerique_nord": (-168, 14, -52, 72),
    "amerique_sud": (-83, -56, -33, 13),
    "amerique_latine": (-118, -56, -33, 33),
    "oceanie": (110, -48, 180, -5),
}


def verifier(b):
    valeurs = b.get("valeurs")
    exiger(isinstance(valeurs, dict) and len(valeurs) >= 3, "choroplethe : valeurs = {\"France\": 12.3, ...}, 3 pays au moins")
    for nom, v in valeurs.items():
        geo.trouver_pays(nom)
        nombre_valide(v, f"choroplethe, {nom}")
    classes = b.get("classes")
    if classes is not None:
        exiger(isinstance(classes, list) and 1 <= len(classes) <= len(PALIERS) - 1,
               f"choroplethe : classes = liste de 1 à {len(PALIERS) - 1} seuils croissants")
        exiger(all(a < c for a, c in zip(classes, classes[1:])), "choroplethe : seuils croissants")
    cadrage = b.get("cadrage", "monde")
    exiger(cadrage == "monde" or cadrage in CADRAGES or (isinstance(cadrage, list) and len(cadrage) == 4),
           f"choroplethe : cadrage = monde, {', '.join(CADRAGES)} ou [lon_min, lat_min, lon_max, lat_max]")
    exiger(len(b.get("annotations") or []) <= MAX_ANNOTATIONS, f"choroplethe : {MAX_ANNOTATIONS} annotations au plus")
    for a in b.get("annotations") or []:
        geo.trouver_pays(a.get("pays", ""))


def seuils_auto(vals):
    """Quatre seuils arrondis aux quantiles 20, 40, 60, 80 %."""
    vals = sorted(vals)
    sortie = []
    for q in (0.2, 0.4, 0.6, 0.8):
        v = vals[min(len(vals) - 1, int(q * len(vals)))]
        if v:
            p = 10 ** (math.floor(math.log10(abs(v))) - 1)
            v = round(v / p) * p
        if not sortie or v > sortie[-1]:
            sortie.append(v)
    return sortie


def dessiner(b, t):
    tel = t.cible is TEL
    langue, unite = t.langue, b.get("unite", "")
    donnees = {geo.trouver_pays(n): float(v) for n, v in b["valeurs"].items()}
    seuils = b.get("classes") or seuils_auto(list(donnees.values()))
    couleurs = PALIERS[-(len(seuils) + 1):] if len(seuils) < 4 else PALIERS

    def classe(v):
        return sum(1 for s in seuils if v >= s)

    cadrage = b.get("cadrage", "monde")
    largeur = t.L - 2 * MARGE_X
    if cadrage == "monde":
        proj = geo.EgaleTerre()
        xs, ys = zip(*(proj(lon, lat) for lon, lat in ((-180, 0), (180, 0), (0, 84), (0, -58))))
        emprise_km = (min(xs), min(ys), max(xs), max(ys))
    else:
        lon0, lat0, lon1, lat1 = CADRAGES.get(cadrage, cadrage) if not isinstance(cadrage, list) else cadrage
        proj = geo.Locale((lat0 + lat1) / 2, (lon0 + lon1) / 2)
        coins = [proj(lon, lat) for lon in (lon0, (lon0 + lon1) / 2, lon1) for lat in (lat0, lat1)]
        emprise_km = (min(x for x, _ in coins), min(y for _, y in coins), max(x for x, _ in coins),
                      max(y for _, y in coins))
    l_km, h_km = emprise_km[2] - emprise_km[0], emprise_km[3] - emprise_km[1]
    ratio = min(max(h_km / l_km, 0.45), 0.95 if tel else 0.72)
    rect = Rect(MARGE_X, MARGE_Y, MARGE_X + largeur, MARGE_Y + largeur * ratio)
    s = min(rect.l / l_km, rect.h / h_km)
    cadre = geo.Cadre(proj, ((emprise_km[0] + emprise_km[2]) / 2, (emprise_km[1] + emprise_km[3]) / 2), s, rect)
    def couleur_de(admin):
        return couleurs[classe(donnees[admin])] if admin in donnees else None
    if cadrage == "monde":
        fond(t, cadre, couleur_de, bord="#ffffff", epaisseur=0.4, emprise=(-180, -58, 180, 84))
    else:
        fond(t, cadre, couleur_de, bord="#ffffff", epaisseur=0.5)
        t.rect(rect, None, bord=CONTEXTE, epaisseur=0.8, z=7)

    # Annotations : nom du pays et valeur, près de son point d'étiquette, reliés par un trait si décalés.
    for i, a in enumerate(b.get("annotations") or []):
        admin = geo.trouver_pays(a["pays"])
        x, y = cadre(*geo.noms_pays()[admin]["label"])
        texte = f"{geo.nom_pays(admin, langue)} : {a['texte']}" if a.get("texte") else geo.nom_pays(admin, langue)
        o = 16
        cand = [(x + o, y - o, "left", "bottom"), (x - o, y - o, "right", "bottom"), (x + o, y + o, "left", "top"),
                (x - o, y + o, "right", "top"), (x + o * 2, y, "left", "center"), (x - o * 2, y, "right", "center"),
                (x, y - o * 1.5, "center", "bottom"), (x, y + o * 1.5, "center", "top")]
        r, _ = t.placer(texte, cand, T_ETIQUETTE, "gras", ENCRE, proprietaire=f"a{i}", marge=2)
        t.halo(r)
        bord = (min(max(x, r.x0), r.x1), r.y1 if r.y1 <= y else (r.y0 if r.y0 >= y else r.cy))
        t.ligne([(x, y), bord], ENCRE, 0.8, z=9)
        t.point(x, y, 4, ENCRE, z=10)

    # Légende horizontale sous la carte : paliers contigus, seuils aux jonctions.
    y = rect.y1 + 12
    if unite:
        r = t.texte(MARGE_X, y, unite, T_AXE, "texte", NOTE)
        y = r.y1 + 4
    case = min(64 if not tel else 52, (largeur - 10) / (len(couleurs) + 1))
    for k, c in enumerate(couleurs):
        t.rect(Rect(MARGE_X + k * case, y, MARGE_X + (k + 1) * case - 1, y + 10), c, z=3)
    dec = max([decimales_de(s_) for s_ in seuils] + [0])
    for k, s_ in enumerate(seuils):
        xs = MARGE_X + (k + 1) * case - 0.5
        t.ligne([(xs, y - 2), (xs, y + 14)], ENCRE, 0.8, z=4)
        t.texte(xs, y + 15, nombre(s_, langue, dec), T_AXE, "texte", NOTE, ha="center")
    bas = y + 15 + t.mesure("0", T_AXE)[1]
    if any(a not in donnees for a, _, _ in geo.pays() if a != "Antarctica"):
        xn, yn = MARGE_X + len(couleurs) * case + 16, y
        if xn + 24 + t.largeur(TEXTES_SANS[langue], T_AXE) > t.L - MARGE_X:  # pas la place : ligne suivante
            xn, yn = MARGE_X, bas + 8
            bas = yn + 10
        t.ax.add_patch(Rectangle((xn, yn), 18, 10, facecolor="#ffffff", edgecolor=CONTEXTE, linewidth=0.3,
                                 hatch="//////", zorder=3))
        t.texte(xn + 24, yn + 5, TEXTES_SANS[langue], T_AXE, "texte", NOTE, va="center")
    return bas + MARGE_Y
