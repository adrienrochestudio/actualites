"""Barres horizontales comparées, avec valeur de référence facultative.

Noms alignés à gauche sur une même verticale, valeur au bout de chaque barre, ligne de base nette au zéro,
référence en trait fin continu sur toute la hauteur, libellé au-dessus.
"""
from .commun import (ACCENT, CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL, Rect,
                     exiger, nombre_valide, un_seul_accent, valeur)

MIN_ITEMS, MAX_ITEMS = 2, 10
UNITE_COURTE = 4  # au-delà, l'unité est écrite une fois en tête au lieu de suivre chaque valeur


def items_de(b):
    return [{"nom": it.get("nom", it.get("texte", "")), "valeur": float(it["valeur"]), "accent": bool(it.get("accent"))}
            for it in b.get("items") or []]


def verifier(b):
    items = b.get("items") or []
    exiger(MIN_ITEMS <= len(items) <= MAX_ITEMS, f"barres : de {MIN_ITEMS} à {MAX_ITEMS} items")
    for it in items:
        exiger(it.get("nom") or it.get("texte"), "barres : item sans nom")
        nombre_valide(it.get("valeur"), f"barres, {it.get('nom', '')}")
    un_seul_accent(items, "barres")
    unites = {it.get("unite") for it in items if it.get("unite")}
    exiger(len(unites) <= 1 and (not unites or unites == {b.get("unite")} or not b.get("unite")),
           "barres : toutes les barres doivent avoir la même unité")
    if b.get("reference"):
        nombre_valide(b["reference"].get("valeur"), "barres, référence")
    exiger(b.get("tri", "decroissant") in ("decroissant", "croissant", "aucun"),
           "barres : tri vaut decroissant, croissant ou aucun")


def dessiner(b, t):
    tel = t.cible is TEL
    langue = t.langue
    unite = b.get("unite") or next((it.get("unite") for it in b["items"] if it.get("unite")), "")
    items = items_de(b)
    tri = b.get("tri", "decroissant")
    if tri != "aucun":
        items.sort(key=lambda it: it["valeur"], reverse=(tri == "decroissant"))
    accent = any(it["accent"] for it in items)
    courte = len(unite) <= UNITE_COURTE
    ref = b.get("reference")

    y = MARGE_Y
    if unite and not courte:
        r = t.texte(MARGE_X, y, unite, T_AXE, "texte", NOTE)
        y = r.y1 + 8

    vals = [it["valeur"] for it in items] + ([float(ref["valeur"])] if ref else [])
    vmin, vmax = min(0.0, min(vals)), max(0.0, max(vals))
    negatif = vmin < 0
    etiquettes = [valeur(it["valeur"], unite if courte else "", langue, signe=negatif) for it in items]
    tailles = [T_FORT if it["accent"] else T_ETIQUETTE for it in items]
    l_val = max(t.largeur(e, s, "gras") for e, s in zip(etiquettes, tailles)) + 8

    noms_largeur = max(t.largeur(it["nom"], T_ETIQUETTE) for it in items)
    a_gauche = noms_largeur <= t.L * (0.32 if tel else 0.34)
    x_barres = MARGE_X + (noms_largeur + 12 if a_gauche else 0)
    x_fin = t.L - MARGE_X
    utile = x_fin - x_barres - l_val * (2 if negatif else 1)
    echelle = utile / ((vmax - vmin) or 1)
    zero = x_barres + (l_val if negatif else 0) + (-vmin) * echelle

    def X(v):
        return zero + v * echelle

    epaisseur = 15 if tel else 17
    if ref:
        libelle = f"{ref.get('nom') or ref.get('texte', '')} : {valeur(ref['valeur'], unite if courte else '', langue)}"
        largeur_max = t.L - 2 * MARGE_X
        xr = X(float(ref["valeur"]))
        lignes = "\n".join(t.couper(libelle, T_AXE, "texte", min(largeur_max, 220 if tel else 320)))
        l, h = t.mesure(lignes, T_AXE)
        ha = "left" if xr + l <= x_fin else ("right" if xr - l >= MARGE_X else "center")
        xt = xr - 4 if ha == "right" else (xr + 4 if ha == "left" else min(max(xr, MARGE_X + l / 2), x_fin - l / 2))
        r = t.texte(xt, y, lignes, T_AXE, "texte", NOTE, ha=ha)
        y = r.y1 + 10
    debut_lignes = y
    if ref:  # la ligne de référence est tracée à la fin, mais les valeurs l'évitent déjà
        t.traits.append(([(X(float(ref["valeur"])), -1e4), (X(float(ref["valeur"])), 1e4)], "reference"))

    for i, (it, etiq, taille) in enumerate(zip(items, etiquettes, tailles)):
        couleur = ACCENT if it["accent"] else (CONTEXTE if accent else ENCRE)
        if a_gauche:
            yb = y
            t.texte(MARGE_X, yb + epaisseur / 2, it["nom"], T_ETIQUETTE, "gras" if it["accent"] else "texte",
                    ACCENT if it["accent"] else ENCRE, va="center")
        else:
            lignes = "\n".join(t.couper(it["nom"], T_ETIQUETTE, "texte", t.L - 2 * MARGE_X))
            r = t.texte(MARGE_X, y, lignes, T_ETIQUETTE, "gras" if it["accent"] else "texte", ENCRE)
            yb = r.y1 + 3
        v = it["valeur"]
        x0, x1 = sorted((zero, X(v)))
        x1 = max(x1, x0 + 1.5)
        barre = Rect(x0, yb, x1, yb + epaisseur)
        t.rect(barre, couleur, proprietaire=f"b{i}", obstacle=True, nom="une barre")
        coul_val = ACCENT if it["accent"] else ENCRE
        yc = yb + epaisseur / 2
        if v >= 0:
            dehors, dedans = (x1 + 5, yc, "left", "center"), (x1 - 5, yc, "right", "center")
        else:
            dehors, dedans = (x0 - 5, yc, "right", "center"), (x0 + 5, yc, "left", "center")
        r, choix = t.placer(etiq, [dehors], taille, "gras", coul_val, proprietaire=f"b{i}", marge=4)
        if choix is None and abs(x1 - x0) > t.largeur(etiq, taille, "gras") + 12:
            t.annuler_dernier()
            t.texte(*dedans[:2], etiq, taille, "gras", "#ffffff" if couleur != CONTEXTE else ENCRE,
                    ha=dedans[2], va="center", proprietaire=f"b{i}")
        y = yb + epaisseur + (10 if a_gauche else 12)
    fin_lignes = y - (10 if a_gauche else 12)

    t.ligne([(zero, debut_lignes - 4), (zero, fin_lignes + 4)], ENCRE, 1.0, z=3)  # ligne de base
    if ref:
        xr = X(float(ref["valeur"]))
        t.ligne([(xr, debut_lignes - 4), (xr, fin_lignes + 4)], NOTE, 1.0, z=4)
    return fin_lignes + 4 + MARGE_Y
