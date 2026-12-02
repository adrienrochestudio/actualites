"""Avant et après (haltères) : deux valeurs par ligne, l'écart se lit à la longueur du trait."""
from .commun import (ACCENT, CONTEXTE, ENCRE, FILET, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL,
                     exiger, graduations, nombre, nombre_valide, segment_coupe_rect, un_seul_accent, valeur)

MAX_ITEMS = 8


def verifier(b):
    items = b.get("items") or []
    exiger(1 <= len(items) <= MAX_ITEMS, f"ecart : de 1 à {MAX_ITEMS} lignes")
    exiger(isinstance(b.get("colonnes"), list) and len(b["colonnes"]) == 2,
           "ecart : colonnes = [libellé de la première valeur, libellé de la seconde]")
    for it in items:
        exiger(it.get("nom"), "ecart : ligne sans nom")
        nombre_valide(it.get("de"), f"ecart, {it.get('nom')}")
        nombre_valide(it.get("a"), f"ecart, {it.get('nom')}")
    un_seul_accent(items, "ecart")


def dessiner(b, t):
    tel = t.cible is TEL
    langue, unite = t.langue, b.get("unite", "")
    courte = len(unite) <= 4
    items = b["items"]
    accent = any(it.get("accent") for it in items)
    vals = [float(it[k]) for it in items for k in ("de", "a")]
    vmin, vmax = min(vals), max(vals)
    ticks, pas = graduations(vmin, vmax, 5)
    ticks = [v for v in ticks if vmin - 1e-9 <= v <= vmax + 1e-9]

    y = MARGE_Y
    if unite and not courte:
        r = t.texte(MARGE_X, y, unite, T_AXE, "texte", NOTE)
        y = r.y1 + 8

    etiq = [(valeur(it["de"], unite if courte else "", langue), valeur(it["a"], unite if courte else "", langue))
            for it in items]
    l_de = max(t.largeur(d, T_AXE) for d, _ in etiq) + 10
    l_a = max(t.largeur(a, T_FORT if it.get("accent") else T_ETIQUETTE, "gras") for it, (_, a) in zip(items, etiq)) + 10
    noms = max(t.largeur(it["nom"], T_ETIQUETTE) for it in items)
    a_gauche = noms <= t.L * (0.28 if tel else 0.3)
    x_trace0 = MARGE_X + (noms + 12 if a_gauche else 0) + max(l_de, l_a)
    x_trace1 = t.L - MARGE_X - max(l_de, l_a)
    etendue = (vmax - vmin) or 1

    def X(v):
        return x_trace0 + (float(v) - vmin) / etendue * (x_trace1 - x_trace0)

    # Libellés des deux colonnes, au-dessus de la première ligne, alignés sur ses points.
    premier = items[0]
    xd, xa = X(premier["de"]), X(premier["a"])
    sens = 1 if xa >= xd else -1
    # Place disponible de chaque côté : le libellé de départ part vers l'extérieur, celui d'arrivée aussi.
    dispo_de = (xd - 4 - MARGE_X) if sens > 0 else (t.L - MARGE_X - xd - 4)
    dispo_a = (t.L - MARGE_X - xa - 4) if sens > 0 else (xa - 4 - MARGE_X)
    col_de = "\n".join(t.couper(b["colonnes"][0], T_AXE, "texte", max(60, min(dispo_de, 200))))
    col_a = "\n".join(t.couper(b["colonnes"][1], T_AXE, "gras", max(60, min(dispo_a, 200))))
    h_cols = max(t.mesure(col_de, T_AXE)[1], t.mesure(col_a, T_AXE, "gras")[1])
    bas_cols = y + h_cols
    l_cd, l_ca = t.largeur(col_de, T_AXE), t.largeur(col_a, T_AXE, "gras")
    if sens > 0:
        x_cd = max(xd + 4, MARGE_X + l_cd)
        x_ca = min(xa - 4, t.L - MARGE_X - l_ca)
    else:
        x_cd = min(xd - 4, t.L - MARGE_X - l_cd)
        x_ca = max(xa + 4, MARGE_X + l_ca)
    t.texte(x_cd, bas_cols, col_de, T_AXE, "texte", NOTE, ha="right" if sens > 0 else "left", va="bottom")
    t.texte(x_ca, bas_cols, col_a, T_AXE, "gras", ENCRE, ha="left" if sens > 0 else "right", va="bottom")
    t.ligne([(xd, bas_cols + 2), (xd, bas_cols + 9)], NOTE, 0.8)
    t.ligne([(xa, bas_cols + 2), (xa, bas_cols + 9)], ENCRE, 0.8)
    y = bas_cols + 14
    rangs = []  # (ordonnée du trait, rectangles des textes de la ligne)

    for i, (it, (e_de, e_a)) in enumerate(zip(items, etiq)):
        est_accent = bool(it.get("accent"))
        couleur = ACCENT if est_accent else (CONTEXTE if accent else ENCRE)
        if couleur == CONTEXTE:
            couleur = "#8a8a8a"  # point d'arrivée hors sujet : gris moyen, distinct du point de départ
        if a_gauche:
            yc = y + 10
            t.texte(MARGE_X, yc, it["nom"], T_ETIQUETTE, "gras" if est_accent else "texte", ENCRE, va="center")
        else:
            nom = "\n".join(t.couper(it["nom"], T_ETIQUETTE, "gras", t.L - 2 * MARGE_X))
            r = t.texte(MARGE_X, y, nom, T_ETIQUETTE, "gras" if est_accent else "texte", ENCRE)
            yc = r.y1 + 15
        x0, x1 = X(it["de"]), X(it["a"])
        s = 1 if x1 >= x0 else -1
        t.ligne([(x0, yc), (x1, yc)], CONTEXTE, 4, z=2)
        t.point(x0, yc, 9, "#ffffff", bord=NOTE, z=4)
        t.point(x1, yc, 11, couleur, z=5)
        r_de = t.texte(x0 - 9 * s, yc, e_de, T_AXE, "texte", NOTE, ha="right" if s > 0 else "left", va="center")
        r_a = t.texte(x1 + 9 * s, yc, e_a, T_FORT if est_accent else T_ETIQUETTE, "gras",
                      ACCENT if est_accent else ENCRE, ha="left" if s > 0 else "right", va="center")
        rangs.append((yc, [r_de, r_a]))
        y = yc + (18 if a_gauche else 16)
    # Graduations discrètes : un court trait à hauteur de chaque ligne, jamais sous un texte, et les valeurs en bas.
    fin = y - 4
    dec = 0 if pas >= 1 else (1 if pas * 10 == int(pas * 10) else 2)
    for v in ticks:
        coul, ep = (ENCRE, 0.8) if v == 0 else (FILET, 0.8)
        for yc, rects in rangs:
            seg = ((X(v), yc - 9), (X(v), yc + 9))
            if not any(segment_coupe_rect(*seg, r.elargi(2)) for r in rects):
                t.ligne(list(seg), coul, ep, z=1)
        t.texte(X(v), fin + 3, nombre(v, langue, dec), T_AXE, "texte", NOTE, ha="center")
    return fin + 3 + t.mesure("0", T_AXE)[1] + MARGE_Y
