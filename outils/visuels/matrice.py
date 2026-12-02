"""Matrice de positionnement : un nuage de points sur deux axes chiffrés, partagé en quatre quadrants nommés.

Lecture façon rapport de conseil : axes nommés aux extrémités, graduations discrètes, deux traits de partage
fins, noms des quadrants en gris dans les coins, points gris étiquetés directement, un seul point en accent.
Taille de bulle facultative (aire proportionnelle à `taille`).
"""
import math

from .commun import (ACCENT, ENCRE, FOND, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL,
                     Rect, VisuelIllisible, exiger, segment_coupe_rect, graduations, nombre, nombre_valide, un_seul_accent, valeur)

MIN_POINTS, MAX_POINTS = 3, 12
GRIS_POINT = "#9a9a9a"
EN = {"fr": "en", "pt": "em"}


def verifier(b):
    axes = b.get("axes") or {}
    for k in ("x", "y"):
        exiger(isinstance(axes.get(k), dict) and axes[k].get("nom"), f"matrice : axes.{k} = {{nom, unite?}}")
        if axes[k].get("seuil") is not None:
            nombre_valide(axes[k]["seuil"], f"matrice, seuil de l'axe {k}")
    pts = b.get("points") or []
    exiger(MIN_POINTS <= len(pts) <= MAX_POINTS, f"matrice : de {MIN_POINTS} à {MAX_POINTS} points")
    for p in pts:
        exiger(p.get("nom"), "matrice : point sans nom")
        nombre_valide(p.get("x"), f"matrice, {p.get('nom')} (x)")
        nombre_valide(p.get("y"), f"matrice, {p.get('nom')} (y)")
        if "taille" in p:
            exiger(nombre_valide(p["taille"], f"matrice, {p.get('nom')} (taille)") > 0, "matrice : tailles positives")
    tailles = [p for p in pts if "taille" in p]
    exiger(not tailles or len(tailles) == len(pts), "matrice : taille sur tous les points ou sur aucun")
    un_seul_accent(pts, "matrice")
    q = b.get("quadrants")
    exiger(q is None or (isinstance(q, list) and len(q) == 4 and all(isinstance(x, str) for x in q)),
           "matrice : quadrants = [haut gauche, haut droite, bas gauche, bas droite]")


def _bornes(vals, seuil, axe):
    vmin, vmax = min(vals), max(vals)
    if axe.get("min") is not None:
        vmin = min(vmin, float(axe["min"]))
    if axe.get("max") is not None:
        vmax = max(vmax, float(axe["max"]))
    if seuil is not None:
        vmin, vmax = min(vmin, seuil), max(vmax, seuil)
    marge = (vmax - vmin) * 0.04 or 1
    bas = vmin if axe.get("min") is not None else vmin - marge
    haut = vmax if axe.get("max") is not None else vmax + marge
    return graduations(bas, haut, 6)


def dessiner(b, t):
    tel = t.cible is TEL
    langue = t.langue
    ax, ay = b["axes"]["x"], b["axes"]["y"]
    pts = b["points"]
    accent_present = any(p.get("accent") for p in pts)
    sx = float(ax["seuil"]) if ax.get("seuil") is not None else None
    sy = float(ay["seuil"]) if ay.get("seuil") is not None else None
    tx, px = _bornes([float(p["x"]) for p in pts], sx, ax)
    ty, py = _bornes([float(p["y"]) for p in pts], sy, ay)
    decx = 0 if px >= 1 else (1 if px * 10 == int(px * 10) else 2)
    decy = 0 if py >= 1 else (1 if py * 10 == int(py * 10) else 2)
    if sx is None:
        sx = (tx[0] + tx[-1]) / 2
    if sy is None:
        sy = (ty[0] + ty[-1]) / 2

    # Titre de l'axe vertical au-dessus du tracé, à gauche (comme l'unité d'une courbe).
    y = MARGE_Y
    titre_y = ay["nom"] + (f", {EN[langue]} {ay['unite']}" if ay.get("unite") else "")
    r = t.texte(MARGE_X, y, "\n".join(t.couper(titre_y, T_AXE, "gras", t.L * 0.8)), T_AXE, "gras", ENCRE)
    y = r.y1 + 10

    etiq_y = [nombre(v, langue, decy) for v in ty]
    g_gauche = max(t.largeur(s, T_AXE) for s in etiq_y) + 8
    x0, x1 = MARGE_X + g_gauche, t.L - MARGE_X - 4
    cote = x1 - x0
    hauteur = min(cote * (0.92 if tel else 0.5), 300 if tel else 320)
    y0, y1 = y, y + hauteur

    def X(v):
        return x0 + (v - tx[0]) / (tx[-1] - tx[0]) * (x1 - x0)

    def Y(v):
        return y1 - (v - ty[0]) / (ty[-1] - ty[0]) * (y1 - y0)

    # Graduations : valeurs en gris hors du tracé, filets très clairs, axes nets en bas et à gauche.
    for v, s in zip(ty, etiq_y):
        t.ligne([(x0 - 4, Y(v)), (x0, Y(v))], ENCRE, 0.8, z=2)
        t.texte(x0 - 8, Y(v), s, T_AXE, "texte", NOTE, ha="right", va="center")
    dernier = -1e9
    for v in tx:
        s = nombre(v, langue, decx)
        l = t.largeur(s, T_AXE)
        ha = "left" if v == tx[0] else ("right" if v == tx[-1] else "center")
        g = {"left": X(v), "center": X(v) - l / 2, "right": X(v) - l}[ha]
        if g < dernier + 8:
            continue
        t.ligne([(X(v), y1), (X(v), y1 + 4)], ENCRE, 0.8, z=2)
        dernier = t.texte(X(v), y1 + 6, s, T_AXE, "texte", NOTE, ha=ha).x1
    t.ligne([(x0, y1), (x1, y1)], ENCRE, 1.0, z=2)
    t.ligne([(x0, y0), (x0, y1)], ENCRE, 1.0, z=2)
    # Partage en quadrants : deux traits fins en tirets.
    t.ligne([(X(sx), y0), (X(sx), y1)], NOTE, 0.8, tirets=(3, 2.5), z=2)
    t.ligne([(x0, Y(sy)), (x1, Y(sy))], NOTE, 0.8, tirets=(3, 2.5), z=2)

    # Titre de l'axe horizontal sous les graduations, aligné à droite.
    titre_x = ax["nom"] + (f", {EN[langue]} {ax['unite']}" if ax.get("unite") else "")
    h_ticks = t.mesure("0", T_AXE)[1]
    rx = t.texte(x1, y1 + 6 + h_ticks + 6, "\n".join(t.couper(titre_x, T_AXE, "gras", t.L * 0.75)),
                 T_AXE, "gras", ENCRE, ha="right")
    bas = rx.y1

    # Bulles : aire proportionnelle ; sans taille, point de 9 pt (12 pt pour l'accent).
    tailles = [float(p["taille"]) for p in pts if "taille" in p]
    d_max = 30 if tel else 40
    ordre = sorted(range(len(pts)), key=lambda i: -float(pts[i].get("taille", 0)))
    disques = {}
    for i in ordre:
        p = pts[i]
        fort = bool(p.get("accent"))
        if tailles:
            d = max(8.0, d_max * math.sqrt(float(p["taille"]) / max(tailles)))
        else:
            d = 12.0 if fort else 9.0
        cx, cy = X(float(p["x"])), Y(float(p["y"]))
        couleur = ACCENT if fort else (GRIS_POINT if accent_present else ENCRE)
        t.point(cx, cy, d, couleur, bord=FOND, z=6 if fort else 5)
        disques[i] = (cx, cy, d)
        t.obstacles.append((Rect(cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2), f"m{i}", "un point"))

    # Noms des quadrants en gris dans les coins, posés avant les étiquettes des points ; si un point occupe le coin, le nom glisse
    # le long du bord sans sortir de son quadrant.
    if b.get("quadrants"):
        hg, hd, bg, bd = b["quadrants"]
        xs, ys = X(sx), Y(sy)
        zones = [Rect(x0 + 2, y0, xs - 2, ys - 2), Rect(xs + 2, y0, x1, ys - 2),
                 Rect(x0 + 2, ys + 2, xs - 2, y1 - 2), Rect(xs + 2, ys + 2, x1, y1 - 2)]
        coins = [(hg, "left", "top", 1, 1), (hd, "right", "top", -1, 1), (bg, "left", "bottom", 1, -1),
                 (bd, "right", "bottom", -1, -1)]
        for (s_, ha, va, sx_, sy_), z in zip(coins, zones):
            r = None
            for largeur in (z.l - 8, z.l * 0.6, 70):  # sur une ligne si possible, sinon plus étroit
                lignes = "\n".join(t.couper(s_, T_AXE, "italique", max(60, largeur)))
                l_, h_ = t.mesure(lignes, T_AXE, "italique")
                xq = z.x0 + 4 if ha == "left" else z.x1 - 4
                yq = z.y0 + 2 if va == "top" else z.y1 - 2
                essais = [(xq + sx_ * dx, yq + sy_ * k * 8, ha, va) for k in range(16) for dx in (0, 30, 60, 90, 120)]
                essais = [e for e in essais if Rect.ancre(e[0], e[1], l_, h_, ha, va).dans(z)]
                r = t.essayer(lignes, essais, T_AXE, "italique", NOTE, marge=3)
                if r is not None:
                    break
            if r is None:
                raise VisuelIllisible(f"matrice : pas de place pour le nom de quadrant « {s_} » ({t.cible.nom}) : "
                                      f"nom plus court, autre seuil, ou sans quadrants")
            t.halo(r, 5)

    # Étiquettes directes : l'accent d'abord, puis à chaque tour le point qui a le moins de places libres.
    # Collées au point (droite, gauche, dessus, dessous) de préférence, sinon plus loin avec un trait de rappel
    # qui ne traverse ni texte ni autre point. Toutes restent dans le cadre du tracé.
    angles = (0, 180, 90, 270, 30, 150, 330, 210, 60, 120, 300, 240)
    zone = Rect(x0 + 2, y0, x1, y1 - 2)
    etiquettes = {}
    for i, p in enumerate(pts):
        fort = bool(p.get("accent"))
        cx, cy, d = disques[i]
        coupe = "gras" if fort else "texte"
        taille = T_FORT if fort and len(p["nom"]) < 16 else T_ETIQUETTE
        nom = "\n".join(t.couper(p["nom"], T_ETIQUETTE, coupe, 110 if tel else 160))
        l_, h_ = t.mesure(nom, taille, coupe)
        candidats = []
        for dist in (d / 2 + 4, d / 2 + 14, d / 2 + 26, d / 2 + 40):
            for ang in angles:
                a_ = math.radians(ang)
                c_, s_ = math.cos(a_), math.sin(a_)
                xe, ye = cx + dist * c_, cy - dist * s_
                ha = "left" if c_ > 0.3 else ("right" if c_ < -0.3 else "center")
                va = "bottom" if s_ > 0.3 else ("top" if s_ < -0.3 else "center")
                rr = Rect.ancre(xe, ye, l_, h_, ha, va)
                if not rr.dans(zone):
                    continue
                trait = None
                if dist > d / 2 + 5:
                    an = math.atan2(ye - cy, xe - cx)
                    trait = [(cx + (d / 2 + 1) * math.cos(an), cy + (d / 2 + 1) * math.sin(an)),
                             (xe - 2 * math.cos(an), ye - 2 * math.sin(an))]
                candidats.append((xe, ye, ha, va, rr, trait))
        etiquettes[i] = dict(nom=nom, taille=taille, coupe=coupe, fort=fort, candidats=candidats)

    def valables(i, m=4):
        sortie = []
        for c in etiquettes[i]["candidats"]:
            if not t.libre(c[4], f"m{i}", 5):  # 5 pt d'air : deux noms voisins ne se lisent pas d'un seul tenant
                continue
            trait = c[5]
            if trait and (any(segment_coupe_rect(*trait, o.elargi(1)) for o, _ in t.places)
                          or any(po != f"m{i}" and segment_coupe_rect(*trait, o.elargi(m)) for o, po, _ in t.obstacles)):
                continue
            sortie.append(c)
        return sortie

    reste = set(etiquettes)
    while reste:
        forts = [i for i in reste if etiquettes[i]["fort"]]
        options = {i: valables(i) or valables(i, 0) for i in (forts or reste)}
        i = min(options, key=lambda k: len(options[k]))
        reste.discard(i)
        e = etiquettes[i]
        c = options[i][0] if options[i] else (e["candidats"] or [(disques[i][0] + 8, disques[i][1], "left",
                                                                   "center", None, None)])[0]
        xe, ye, ha, va, _, trait = c
        if trait and options[i]:
            t.ligne(trait, NOTE, 0.7, z=4, proprietaire=f"m{i}", evite=True)
        r = t.texte(xe, ye, e["nom"], e["taille"], e["coupe"], ACCENT if e["fort"] else ENCRE, ha=ha, va=va,
                    proprietaire=f"m{i}")
        t.halo(r, 5)  # les traits de partage s'interrompent sous l'étiquette
        bas = max(bas, r.y1)

    # Légende de taille, sous le titre d'axe : une bulle de référence et sa valeur.
    if tailles and b.get("taille"):
        leg = b["taille"]
        ref = max(tailles)
        texte = f"{leg.get('nom', '')} : {valeur(ref, leg.get('unite', ''), langue)}".strip(" :")
        yl = bas + 10
        t.point(x0 + d_max / 2, yl + d_max / 2, d_max, "none", bord=NOTE, z=3)
        r = t.texte(x0 + d_max + 8, yl + d_max / 2, texte, T_AXE, "texte", NOTE, va="center")
        bas = max(yl + d_max, r.y1)
    return bas + MARGE_Y

