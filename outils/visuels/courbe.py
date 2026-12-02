"""Courbe annotée : une ou deux séries datées, repères d'événements, valeur de référence."""
from .commun import (ACCENT, CONTEXTE, ENCRE, FILET, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL,
                     exiger, graduations, graduations_dates, lire_date, nombre, nombre_valide, un_seul_accent,
                     valeur)

MAX_SERIES = 2
MAX_REPERES = 3


def verifier(b):
    series = b.get("series") or []
    exiger(1 <= len(series) <= MAX_SERIES, f"courbe : 1 ou {MAX_SERIES} séries")
    for s in series:
        pts = s.get("points") or []
        exiger(len(pts) >= 2, f"courbe : série « {s.get('nom', '')} » de moins de 2 points")
        for p in pts:
            exiger(isinstance(p, (list, tuple)) and len(p) == 2, "courbe : un point s'écrit [date, valeur]")
            lire_date(p[0])
            nombre_valide(p[1], "courbe")
    un_seul_accent(series, "courbe")
    exiger(len(b.get("reperes") or []) <= MAX_REPERES, f"courbe : {MAX_REPERES} repères au plus")
    for r in b.get("reperes") or []:
        lire_date(r.get("date"))
        exiger(r.get("texte"), "courbe : repère sans texte")
    if b.get("reference"):
        nombre_valide(b["reference"].get("valeur"), "courbe, référence")


def _series(b):
    sortie = []
    accent_present = any(s.get("accent") for s in b["series"])
    for i, s in enumerate(b["series"]):
        pts = sorted((lire_date(d), float(v)) for d, v in s["points"])
        if s.get("accent") or (not accent_present and i == 0):
            couleur, epaisseur = (ACCENT if s.get("accent") else ENCRE), 2.2
        else:
            couleur, epaisseur = CONTEXTE, 2.0
        sortie.append({"nom": s.get("nom", ""), "pts": pts, "couleur": couleur, "epaisseur": epaisseur,
                       "accent": bool(s.get("accent")) or (not accent_present and i == 0), "id": f"serie{i}"})
    return sortie


def valeur_a(pts, d):
    """Valeur de la série à la date d, par interpolation linéaire entre les deux points qui l'encadrent."""
    if d <= pts[0][0]:
        return pts[0][1]
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d0 <= d <= d1:
            return v0 + (v1 - v0) * ((d - d0).days / max(1, (d1 - d0).days))
    return pts[-1][1]


def dessiner(b, t):
    tel = t.cible is TEL
    langue, unite = t.langue, b.get("unite", "")
    series = _series(b)
    tous = [p for s in series for p in s["pts"]]
    dmin, dmax = min(d for d, _ in tous), max(d for d, _ in tous)
    vals = [v for _, v in tous] + ([float(b["reference"]["valeur"])] if b.get("reference") else [])
    vmin, vmax = min(vals), max(vals)
    zero = b.get("zero")
    if zero is None:
        zero = vmin >= 0 and vmin < 0.35 * vmax
    ticks, pas = graduations(vmin, vmax, 5, inclure_zero=bool(zero))
    dec = 0 if pas >= 1 else (1 if pas * 10 == int(pas * 10) else 2)

    y = MARGE_Y
    if unite:
        r = t.texte(MARGE_X, y, unite, T_AXE, "texte", NOTE)
        y = r.y1 + 6

    # Gouttière gauche : graduations ; droite : étiquettes de fin de série.
    etiq_ticks = [nombre(v, langue, dec) for v in ticks]
    g_gauche = max(t.largeur(s, T_AXE) for s in etiq_ticks) + 8
    largeur_fin = 96 if tel else 150
    fins = []
    for s in series:
        val = valeur(s["pts"][-1][1], "" if unite in ("", None) or len(unite) > 3 else unite, langue)
        nom = t.couper(s["nom"], T_AXE, "texte", largeur_fin) if len(series) > 1 and s["nom"] else []
        fins.append((s, nom, val))
    g_droite = 8 + max(max([t.largeur(l, T_AXE) for l in nom] + [t.largeur(val, T_FORT if s["accent"] else T_ETIQUETTE, "gras")])
                       for s, nom, val in fins)

    # Bande des repères au-dessus du tracé.
    reperes = b.get("reperes") or []
    largeur_repere = 150 if tel else 210
    textes_reperes = [(lire_date(r["date"]), "\n".join(t.couper(r["texte"], T_ETIQUETTE, "texte", largeur_repere)))
                      for r in reperes]
    bande, niveaux = 0, 1
    if textes_reperes:
        bande = max(t.mesure(s, T_ETIQUETTE)[1] for _, s in textes_reperes) + 10
    haut_trace = y + bande + 10
    h_trace = 190 if tel else 250
    x0, x1 = MARGE_X + g_gauche, t.L - MARGE_X - g_droite
    y0, y1 = haut_trace, haut_trace + h_trace
    tmin, tmax = ticks[0], ticks[-1]
    etendue_j = max(1, (dmax - dmin).days)

    def X(d):
        return x0 + (d - dmin).days / etendue_j * (x1 - x0)

    def Y(v):
        return y1 - (v - tmin) / (tmax - tmin) * (y1 - y0)

    def ancrage(d, s):
        xr = X(d)
        ha = "left" if xr < x0 + (x1 - x0) * 0.3 else ("right" if xr > x0 + (x1 - x0) * 0.7 else "center")
        l = t.largeur(s, T_ETIQUETTE)
        g = {"left": xr - 2, "right": xr + 2 - l, "center": xr - l / 2}[ha]
        return xr, ha, g, g + l

    # Deux niveaux de repères seulement si deux textes se touchent sur un seul.
    places = sorted(ancrage(d, s)[2:] for d, s in textes_reperes)
    if any(g2 < d1 + 10 for (_, d1), (g2, _) in zip(places, places[1:])):
        niveaux = 2
        decalage = bande
        y0 += decalage
        y1 += decalage
        haut_trace += decalage

    # Graduations horizontales.
    for v, s in zip(ticks, etiq_ticks):
        epais, coul = (0.9, ENCRE) if (v == 0 and zero) or v == tmin else (0.6, FILET)
        t.ligne([(x0, Y(v)), (x1, Y(v))], coul, epais, z=1)
        t.texte(x0 - 8, Y(v), s, T_AXE, "texte", NOTE, ha="right", va="center")

    # Séries : le contexte d'abord, l'accent par-dessus.
    for s in sorted(series, key=lambda s: s["accent"]):
        pts = [(X(d), Y(v)) for d, v in s["pts"]]
        t.ligne(pts, s["couleur"], s["epaisseur"], proprietaire=s["id"], evite=True, z=4 if s["accent"] else 3)
        t.point(*pts[-1], 6, s["couleur"], z=5)

    # Référence : ligne en tirets et libellé placé à l'écart des courbes.
    if b.get("reference"):
        ref = b["reference"]
        yr = Y(float(ref["valeur"]))
        t.ligne([(x0, yr), (x1, yr)], NOTE, 0.9, tirets=(4, 3), proprietaire="reference", evite=True, z=2)
        libelle = ref.get("texte", "")
        libelle = f"{libelle} : {valeur(ref['valeur'], unite if len(unite or '') <= 3 else '', langue)}" if libelle \
            else valeur(ref["valeur"], unite, langue)
        lignes = "\n".join(t.couper(libelle, T_AXE, "texte", (x1 - x0) * 0.6))
        t.placer(lignes, [(x0 + 4, yr - 4, "left", "bottom"), (x0 + 4, yr + 4, "left", "top"),
                          (x1 - 4, yr - 4, "right", "bottom"), (x1 - 4, yr + 4, "right", "top"),
                          ((x0 + x1) / 2, yr - 4, "center", "bottom"), ((x0 + x1) / 2, yr + 4, "center", "top")],
                 T_AXE, "texte", NOTE, proprietaire="reference")

    # Fin de série : nom en petit, valeur en gras ; repoussées verticalement si elles se touchent.
    blocs = []
    for s, nom, val in fins:
        taille = T_FORT if s["accent"] else T_ETIQUETTE
        h_nom = t.mesure("\n".join(nom), T_AXE)[1] if nom else 0
        h_val = t.mesure(val, taille, "gras")[1]
        yc = Y(s["pts"][-1][1])
        blocs.append({"s": s, "nom": nom, "val": val, "taille": taille, "h": h_nom + h_val, "h_nom": h_nom,
                      "y": yc - h_nom - h_val / 2})
    blocs.sort(key=lambda b_: b_["y"])
    for i in range(1, len(blocs)):
        bas = blocs[i - 1]["y"] + blocs[i - 1]["h"] + 4
        if blocs[i]["y"] < bas:
            blocs[i]["y"] = bas
    for bl in blocs:
        bl["y"] = min(max(bl["y"], y0 - 8), y1 + 20 - bl["h"])
        xf = X(bl["s"]["pts"][-1][0]) + 8
        if bl["nom"]:
            t.texte(xf, bl["y"], "\n".join(bl["nom"]), T_AXE, "texte", NOTE)
        t.texte(xf, bl["y"] + bl["h_nom"], bl["val"], bl["taille"], "gras",
                bl["s"]["couleur"] if bl["s"]["couleur"] != CONTEXTE else ENCRE)

    # Repères : trait vertical fin, point sur la courbe principale, texte dans la bande du haut.
    principale = next(s for s in series if s["accent"])
    for i, (d, s) in enumerate(textes_reperes):
        xr = X(d)
        yc = Y(valeur_a(principale["pts"], d))
        ha = "left" if xr < x0 + (x1 - x0) * 0.3 else ("right" if xr > x0 + (x1 - x0) * 0.7 else "center")
        dx = {"left": -2, "right": 2, "center": 0}[ha]
        niveaux_y = [haut_trace - 6 - k * bande for k in range(niveaux)]
        r, _ = t.placer(s, [(xr + dx, yv, ha, "bottom") for yv in niveaux_y], T_ETIQUETTE, "texte", ENCRE,
                        proprietaire=f"repere{i}")
        t.ligne([(xr, r.y1 + 3), (xr, yc - 5)], NOTE, 0.8, z=2, proprietaire=f"repere{i}", evite=True)
        t.point(xr, yc, 5, ENCRE, z=6)

    # Dates en bas.
    yd = y1 + 6
    dernier = None
    for d, s in graduations_dates(dmin, dmax, langue, 4 if tel else 7):
        xd = X(d)
        if xd < x0 - 0.5 or xd > x1 + 0.5:
            continue
        t.ligne([(xd, y1), (xd, y1 + 4)], ENCRE, 0.8, z=2)
        ha = "left" if xd - x0 < 14 else ("right" if x1 - xd < 14 else "center")
        l, h = t.mesure(s, T_AXE)
        gauche = {"left": xd, "center": xd - l / 2, "right": xd - l}[ha]
        if dernier is not None and gauche < dernier + 10:
            continue
        r = t.texte(xd, yd, s, T_AXE, "texte", NOTE, ha=ha, va="top", interligne=0.92)
        dernier = r.x1
    bas = max(y1 + 30, max(r.y1 for r, _ in t.places))
    return bas + MARGE_Y
