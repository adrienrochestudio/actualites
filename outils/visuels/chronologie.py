"""Chronologie à pas régulier : les événements sont espacés également, dans l'ordre ; les dates écrites
donnent les intervalles. (L'échelle du temps réel laissait de grands vides et entassait les dates récentes.)

Grand écran : axe horizontal, étiquettes au-dessus et au-dessous ; axe vertical si les dates sont trop serrées.
Téléphone : axe vertical au-delà de trois événements, dates à gauche, textes à droite.
"""
from .commun import (ACCENT, CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, TEL, date_texte, exiger,
                     lire_date, precision_date, un_seul_accent)

MAX_EVENEMENTS = 8
MAX_MOTS = 8


def verifier(b):
    ev = b.get("evenements") or []
    exiger(2 <= len(ev) <= MAX_EVENEMENTS, f"chronologie : de 2 à {MAX_EVENEMENTS} événements")
    for e in ev:
        lire_date(e.get("date"))
        exiger(e.get("texte"), "chronologie : événement sans texte")
        exiger(len(e["texte"].split()) <= MAX_MOTS, f"chronologie : {MAX_MOTS} mots au plus par événement "
                                                    f"(« {e['texte'][:40]} »)")
    un_seul_accent(ev, "chronologie")
    for p in b.get("periodes") or []:
        exiger(lire_date(p.get("de")) <= lire_date(p.get("a")), "chronologie : période dont la fin précède le début")


def _evenements(b, langue):
    sortie = []
    for e in b["evenements"]:
        d = lire_date(e["date"])
        sortie.append({"d": d, "date": date_texte(d, langue, precision_date(e["date"])), "texte": e["texte"],
                       "fort": bool(e.get("accent"))})
    return sorted(sortie, key=lambda e: e["d"])


def _fraction(evs):
    """Position d'une date entre 0 et 1 : chaque événement à intervalle égal du suivant, une date intermédiaire
    (début ou fin de période) placée au prorata entre les deux événements qui l'encadrent."""
    ds = sorted({e["d"] for e in evs})
    n = len(ds)

    def f(d):
        if n == 1:
            return 0.5
        if d <= ds[0]:
            return 0.0
        if d >= ds[-1]:
            return 1.0
        for i in range(n - 1):
            if ds[i] <= d <= ds[i + 1]:
                ecart = (ds[i + 1] - ds[i]).days or 1
                return (i + (d - ds[i]).days / ecart) / (n - 1)
        return 1.0
    return f


def repartir(cibles, hauteurs, haut, ecart):
    """Positions (haut de chaque bloc) aussi proches que possible des cibles, sans chevauchement."""
    pos = list(cibles)
    for _ in range(50):
        bouge = False
        for i in range(1, len(pos)):
            mini = pos[i - 1] + hauteurs[i - 1] + ecart
            if pos[i] < mini:
                pos[i] = mini
                bouge = True
        for i in range(len(pos) - 2, -1, -1):
            maxi = pos[i + 1] - hauteurs[i] - ecart
            if pos[i] > maxi and maxi >= cibles[i] - 40:
                pos[i] = max(maxi, haut)
                bouge = True
        pos[0] = max(pos[0], haut)
        if not bouge:
            break
    return pos


def verticale(b, t, evs):
    periodes = b.get("periodes") or []
    frac = _fraction(evs)
    l_dates = max(t.largeur(e["date"], T_AXE, "gras") for e in evs)
    x_axe = MARGE_X + l_dates + 14
    x_texte = x_axe + 16
    largeur = t.L - MARGE_X - x_texte
    y0 = MARGE_Y + 8
    hauteur_axe = max(120, 58 * (len(evs) - 1))
    y1 = y0 + hauteur_axe

    def Y(d):
        return y0 + frac(d) * (y1 - y0)

    blocs = []
    for e in evs:
        lignes = "\n".join(t.couper(e["texte"], T_ETIQUETTE, "gras" if e["fort"] else "texte", largeur))
        h = t.mesure(lignes, T_ETIQUETTE)[1]
        blocs.append({"e": e, "lignes": lignes, "h": h, "cible": Y(e["d"]) - h / 2, "periode": False})
    for p in periodes:
        lignes = "\n".join(t.couper(p["texte"], T_AXE, "italique", largeur))
        h = t.mesure(lignes, T_AXE, "italique")[1]
        milieu = (Y(lire_date(p["de"])) + Y(lire_date(p["a"]))) / 2
        blocs.append({"p": p, "lignes": lignes, "h": h, "cible": milieu - h / 2, "periode": True})
        t.ligne([(x_axe, Y(lire_date(p["de"]))), (x_axe, Y(lire_date(p["a"])))], "#e4e4e4", 9, z=1)
    blocs.sort(key=lambda bl: bl["cible"])
    positions = repartir([bl["cible"] for bl in blocs], [bl["h"] for bl in blocs], MARGE_Y, 8)
    bas = y1
    t.ligne([(x_axe, y0), (x_axe, y1)], ENCRE, 1.0, z=2)
    for bl, haut in zip(blocs, positions):
        if bl["periode"]:
            r = t.texte(x_texte, haut, bl["lignes"], T_AXE, "italique", NOTE)
        else:
            e = bl["e"]
            yd = Y(e["d"])
            coul = ACCENT if e["fort"] else ENCRE
            r = t.texte(x_texte, haut, bl["lignes"], T_ETIQUETTE, "gras" if e["fort"] else "texte", ENCRE)
            premiere = haut + t.metrique(T_ETIQUETTE, "texte")[0] * 0.6
            t.texte(x_axe - 14, premiere, e["date"], T_AXE, "gras", coul, ha="right", va="center")
            if abs(premiere - yd) > 2:  # étiquette décalée : un trait relie le point à sa ligne
                t.ligne([(x_axe + 5, yd), (x_texte - 4, premiere)], NOTE, 0.7, z=1)
            t.point(x_axe, yd, 10 if e["fort"] else 7, coul, bord="#ffffff", z=6 if e["fort"] else 5)
        bas = max(bas, r.y1)
    return bas + MARGE_Y


def horizontale(b, t, evs):
    periodes = b.get("periodes") or []
    frac = _fraction(evs)
    largeur_etiquette = 130 if t.cible is TEL else 150
    x0, x1 = MARGE_X + 10, t.L - MARGE_X - 10

    def X(d):
        return x0 + frac(d) * (x1 - x0)

    blocs = []
    for e in evs:
        coupe = "gras" if e["fort"] else "texte"
        lignes = "\n".join(t.couper(e["texte"], T_ETIQUETTE, coupe, largeur_etiquette))
        l_t, h_t = t.mesure(lignes, T_ETIQUETTE, coupe)
        l_d, h_d = t.mesure(e["date"], T_AXE, "gras")
        blocs.append({"e": e, "lignes": lignes, "l": max(l_t, l_d), "h": h_t + h_d, "h_d": h_d, "x": X(e["d"])})
    poses = []
    for bl in sorted(blocs, key=lambda bl: not bl["e"]["fort"]):
        xc = bl["x"]
        ha, g = "center", xc - bl["l"] / 2
        if g < MARGE_X:
            ha, g = "left", max(MARGE_X, xc - 6)
        elif xc + bl["l"] / 2 > t.L - MARGE_X:
            ha, g = "right", min(t.L - MARGE_X, xc + 6) - bl["l"]
        d = g + bl["l"]

        def libre(n):
            for n2, g2, d2, x2 in poses:
                if (n2 >= 0) != (n >= 0):
                    continue
                if n2 == n and g < d2 + 12 and g2 < d + 12:
                    return False
                if abs(n2) < abs(n) and g2 - 4 <= xc <= d2 + 4:
                    return False
                if abs(n2) > abs(n) and g - 4 <= x2 <= d + 4:
                    return False
            return True

        niveau = next((n for n in (0, -1, 1, -2, 2) if libre(n)), None)
        if niveau is None:
            return None  # dates trop serrées pour un axe horizontal : l'appelant passe à la verticale
        poses.append((niveau, g, d, xc))
        bl.update(niveau=niveau, g=g, ha=ha)
    h_niveau = max(bl["h"] for bl in blocs) + 12
    dessus = max([bl["niveau"] for bl in blocs if bl["niveau"] >= 0], default=-1) + 1
    dessous = max([-bl["niveau"] for bl in blocs if bl["niveau"] < 0], default=0)
    y_axe = MARGE_Y + dessus * h_niveau + 10
    for p in periodes:
        xa, xb = X(lire_date(p["de"])), X(lire_date(p["a"]))
        t.ligne([(xa, y_axe), (xb, y_axe)], "#e4e4e4", 9, z=1)
    t.ligne([(x0, y_axe), (x1, y_axe)], ENCRE, 1.0, z=2)
    for bl in blocs:
        e = bl["e"]
        if bl["niveau"] >= 0:
            haut = y_axe - 10 - (bl["niveau"] + 1) * h_niveau + 12
        else:
            haut = y_axe + 12 + (-bl["niveau"] - 1) * h_niveau
        xt = {"center": bl["g"] + bl["l"] / 2, "left": bl["g"], "right": bl["g"] + bl["l"]}[bl["ha"]]
        coul = ACCENT if e["fort"] else ENCRE
        rd = t.texte(xt, haut, e["date"], T_AXE, "gras", coul, ha=bl["ha"], proprietaire=id(bl))
        rt = t.texte(xt, rd.y1, bl["lignes"], T_ETIQUETTE, "gras" if e["fort"] else "texte", ENCRE, ha=bl["ha"],
                     proprietaire=id(bl))
        trait = [(bl["x"], rt.y1 + 3), (bl["x"], y_axe - 6)] if bl["niveau"] >= 0 else \
            [(bl["x"], y_axe + 6), (bl["x"], rd.y0 - 3)]
        t.ligne(trait, CONTEXTE if not e["fort"] else ACCENT, 0.9, z=2, proprietaire=id(bl), evite=True)
        t.point(bl["x"], y_axe, 10 if e["fort"] else 7, coul, bord="#ffffff", z=6 if e["fort"] else 5)
    bas = y_axe + 8
    if dessous:
        bas = y_axe + 12 + dessous * h_niveau - 12
    # Libellés des périodes, sous l'axe, là où la place le permet.
    for p in periodes:
        xm = (X(lire_date(p["de"])) + X(lire_date(p["a"]))) / 2
        r = t.essayer("\n".join(t.couper(p["texte"], T_AXE, "italique", 140)),
                      [(xm, bas + 4, "center", "top"), (xm, bas + 4, "left", "top"), (xm, bas + 4, "right", "top")],
                      T_AXE, "italique", NOTE)
        if r:
            bas = max(bas, r.y1)
    return bas + MARGE_Y


def dessiner(b, t):
    evs = _evenements(b, t.langue)
    if t.cible is TEL and len(evs) > 3:
        return verticale(b, t, evs)
    return horizontale(b, t, evs) or verticale(b, t, evs)
