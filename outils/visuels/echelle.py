"""Échelle d'ordre de grandeur : un axe horizontal unique, des repères connus et le chiffre de l'article."""
import math

from .commun import (ACCENT, CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL,
                     exiger, graduations, nombre, nombre_valide, un_seul_accent, valeur)

MAX_ITEMS = 6
TEXTES_LOG = {"fr": "Échelle logarithmique : chaque graduation multiplie par 10",
              "pt": "Escala logarítmica: cada marca multiplica por 10"}


def verifier(b):
    items = b.get("items") or []
    exiger(2 <= len(items) <= MAX_ITEMS, f"echelle : de 2 à {MAX_ITEMS} items")
    for it in items:
        exiger(it.get("nom"), "echelle : item sans nom")
        v = nombre_valide(it.get("valeur"), f"echelle, {it.get('nom')}")
        exiger(v > 0 or not b.get("log", True), "echelle : valeurs positives en échelle logarithmique")
    un_seul_accent(items, "echelle")


def dessiner(b, t):
    tel = t.cible is TEL
    langue, unite = t.langue, b.get("unite", "")
    items = sorted(b["items"], key=lambda it: float(it["valeur"]))
    vals = [float(it["valeur"]) for it in items]
    log = b.get("log")
    if log is None:
        log = vals[0] > 0 and vals[-1] / vals[0] >= 30
    y = MARGE_Y
    if log:
        r = t.texte(MARGE_X, y, TEXTES_LOG[langue], T_AXE, "italique", NOTE)
        y = r.y1 + 6

    # Graduations : puissances de 10 en log, valeurs rondes sinon.
    if log:
        e0, e1 = math.floor(math.log10(vals[0])), math.ceil(math.log10(vals[-1]))
        ticks = [10 ** e for e in range(e0, e1 + 1)]
        tmin, tmax = math.log10(ticks[0]), math.log10(ticks[-1])
        f = math.log10
    else:
        ticks, _ = graduations(0, vals[-1], 5, inclure_zero=True)
        tmin, tmax = ticks[0], ticks[-1]
        f = float
    largeur_etiquette = 120 if tel else 170
    x0, x1 = MARGE_X + 10, t.L - MARGE_X - 10

    def X(v):
        return x0 + (f(v) - tmin) / ((tmax - tmin) or 1) * (x1 - x0)

    # Étiquettes sur des niveaux au-dessus de l'axe (n >= 0) ou au-dessous (n < 0), reliées au point par un
    # trait vertical. Le sujet de l'article choisit en premier : il prend le niveau le plus proche de l'axe.
    blocs = []
    for it in items:
        fort = bool(it.get("accent"))
        nom = "\n".join(t.couper(it["nom"], T_ETIQUETTE, "gras" if fort else "texte", largeur_etiquette))
        val = valeur(it["valeur"], unite, langue)
        l_nom, h_nom = t.mesure(nom, T_ETIQUETTE, "gras" if fort else "texte")
        l_val, h_val = t.mesure(val, T_FORT if fort else T_ETIQUETTE, "gras")
        blocs.append({"it": it, "nom": nom, "val": val, "fort": fort, "l": max(l_nom, l_val), "h": h_nom + h_val,
                      "h_nom": h_nom, "x": X(it["valeur"])})
    poses = []  # (niveau, gauche, droite, x du trait)
    ordre = sorted(blocs, key=lambda bl: (not bl["fort"], bool(bl["it"].get("repere"))))
    for bl in ordre:
        xc, l = bl["x"], bl["l"]
        # Positions possibles de l'étiquette : centrée sur son point, ou alignée à gauche, ou à droite.
        options = []
        for ha, g in (("center", xc - l / 2), ("left", xc - 6), ("right", xc + 6 - l)):
            g = min(max(g, MARGE_X), t.L - MARGE_X - l)
            options.append((ha if MARGE_X < g < t.L - MARGE_X - l else ("left" if g <= MARGE_X else "right"), g))

        def libre(n, g):
            d = g + l
            for n2, g2, d2, x2 in poses:
                if (n2 >= 0) != (n >= 0):
                    continue  # chaque côté de l'axe est indépendant
                if n2 == n and g < d2 + 10 and g2 < d + 10:
                    return False  # deux étiquettes côte à côte
                if abs(n2) < abs(n) and g2 - 4 <= xc <= d2 + 4:
                    return False  # mon trait traverserait une étiquette plus proche de l'axe
                if abs(n2) > abs(n) and g - 4 <= x2 <= d + 4:
                    return False  # le trait d'une étiquette plus éloignée me traverserait
            return True

        choix = next(((n, ha, g) for n in (0, 1, -1, 2, -2, 3, -3) for ha, g in options if libre(n, g)),
                     (4, *options[0]))
        niveau, ha, g = choix
        poses.append((niveau, g, g + l, xc))
        bl.update(niveau=niveau, g=g, ha=ha)
    hauteur_niveau = max(bl["h"] for bl in blocs) + 12
    dessus = max([bl["niveau"] for bl in blocs if bl["niveau"] >= 0], default=-1) + 1
    dessous = max([-bl["niveau"] for bl in blocs if bl["niveau"] < 0], default=0)
    y_axe = y + dessus * hauteur_niveau + 8
    h_ticks = t.mesure("0", T_AXE)[1] + 7

    for bl in blocs:
        if bl["niveau"] >= 0:
            haut = y_axe - 8 - (bl["niveau"] + 1) * hauteur_niveau + 12
        else:
            haut = y_axe + h_ticks + 10 + (-bl["niveau"] - 1) * hauteur_niveau
        xt = {"center": bl["g"] + bl["l"] / 2, "left": bl["g"], "right": bl["g"] + bl["l"]}[bl["ha"]]
        repere = bool(bl["it"].get("repere"))
        coul = ACCENT if bl["fort"] else (NOTE if repere else ENCRE)
        rn = t.texte(xt, haut, bl["nom"], T_ETIQUETTE, "gras" if bl["fort"] else "texte", NOTE if repere else ENCRE,
                     ha=bl["ha"], proprietaire=id(bl))
        rv = t.texte(xt, haut + bl["h_nom"], bl["val"], T_FORT if bl["fort"] else T_ETIQUETTE, "gras", coul,
                     ha=bl["ha"], proprietaire=id(bl))
        trait = [(bl["x"], rv.y1 + 3), (bl["x"], y_axe - 7)] if bl["niveau"] >= 0 else \
            [(bl["x"], y_axe + 7), (bl["x"], rn.y0 - 3)]
        t.ligne(trait, ACCENT if bl["fort"] else CONTEXTE, 0.9, z=2, proprietaire=id(bl), evite=True)

    t.ligne([(x0, y_axe), (x1, y_axe)], ENCRE, 1.0, z=2)
    dernier = -1e9
    for v in ticks:
        xt = X(v)
        t.ligne([(xt, y_axe), (xt, y_axe + 5)], ENCRE, 0.8)
        s = valeur(v, unite, langue) if v == ticks[-1] else nombre(v, langue)
        l = t.largeur(s, T_AXE)
        ha = "center"
        if xt - l / 2 < MARGE_X:
            ha = "left"
        elif xt + l / 2 > t.L - MARGE_X:
            ha = "right"
        gauche = {"center": xt - l / 2, "left": xt, "right": xt - l}[ha]
        if gauche < dernier + 8:
            continue
        r = t.essayer(s, [(xt, y_axe + 7, ha, "top")], T_AXE, "texte", NOTE)
        if r:
            dernier = r.x1
    for bl in blocs:
        couleur = ACCENT if bl["fort"] else (NOTE if bl["it"].get("repere") else ENCRE)
        t.point(bl["x"], y_axe, 12 if bl["fort"] else 9, couleur, bord="#ffffff", z=6)
    bas = y_axe + h_ticks + (10 + dessous * hauteur_niveau - 12 if dessous else 0)
    return bas + MARGE_Y
