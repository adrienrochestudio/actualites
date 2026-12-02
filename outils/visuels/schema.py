"""Schéma de mécanisme chiffré : six nœuds au plus, des liens qui portent une quantité.

Trois dispositions :
- boucle  : circuit fermé, nœuds sur le pourtour d'une grille (2 colonnes sur téléphone, 2 rangées sinon) ;
- etoile  : un nœud central relié à tous les autres, placés autour ;
- ligne   : graphe orienté rangé par étapes (de gauche à droite sur grand écran, de haut en bas sur téléphone).
Sans `forme`, elle se déduit des liens : un cycle donne une boucle, un nœud relié à tous une étoile.
"""
import math

from .commun import (ACCENT, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL, Rect, bord_rect,
                     exiger, un_seul_accent)

MAX_NOEUDS = 6
FORMES = ("boucle", "etoile", "ligne")


def verifier(b):
    noeuds = b.get("noeuds") or []
    exiger(2 <= len(noeuds) <= MAX_NOEUDS, f"schema : de 2 à {MAX_NOEUDS} nœuds")
    ids = [n.get("id") for n in noeuds]
    exiger(all(ids) and len(set(ids)) == len(ids), "schema : chaque nœud a un id unique")
    for n in noeuds:
        exiger(n.get("texte"), f"schema : nœud {n.get('id')} sans texte")
    liens = b.get("liens") or []
    exiger(liens, "schema : au moins un lien")
    for l in liens:
        exiger(l.get("de") in ids and l.get("vers") in ids and l["de"] != l["vers"],
               f"schema : lien {l.get('de')} vers {l.get('vers')} invalide")
    un_seul_accent(noeuds, "schema")
    exiger(b.get("forme", "auto") in FORMES + ("auto",), f"schema : forme = {', '.join(FORMES)}")


# ---------------------------------------------------------------- structure du graphe

def cycle(ids, liens):
    """Plus long circuit simple (6 nœuds au plus : recherche exhaustive)."""
    suivants = {i: [l["vers"] for l in liens if l["de"] == i] for i in ids}
    meilleur = []

    def explorer(chemin):
        nonlocal meilleur
        for j in suivants[chemin[-1]]:
            if j == chemin[0] and len(chemin) > len(meilleur):
                meilleur = list(chemin)
            elif j not in chemin:
                explorer(chemin + [j])

    for i in ids:
        explorer([i])
    return meilleur


def forme_de(b):
    if b.get("forme") in FORMES:
        return b["forme"]
    ids = [n["id"] for n in b["noeuds"]]
    if len(cycle(ids, b["liens"])) >= 3:
        return "boucle"
    degre = {i: sum(1 for l in b["liens"] if i in (l["de"], l["vers"])) for i in ids}
    if len(ids) >= 4 and max(degre.values()) >= len(ids) - 1:
        return "etoile"
    return "ligne"


def etapes(ids, liens):
    """Étape de chaque nœud : plus long chemin depuis une source, liens retour ignorés."""
    suivants = {i: [l["vers"] for l in liens if l["de"] == i] for i in ids}
    ordre, etat, retour = [], {}, set()

    def visiter(i):
        etat[i] = 1
        for j in suivants[i]:
            if etat.get(j) == 1:
                retour.add((i, j))
            elif j not in etat:
                visiter(j)
        etat[i] = 2
        ordre.append(i)

    for i in ids:
        if i not in etat:
            visiter(i)
    niveau = {i: 0 for i in ids}
    for i in reversed(ordre):
        for j in suivants[i]:
            if (i, j) not in retour:
                niveau[j] = max(niveau[j], niveau[i] + 1)
    return niveau


def placements(b, tel):
    """Case (rangée, colonne) de chaque nœud ; les valeurs fractionnaires centrent un nœud entre deux cases."""
    ids = [n["id"] for n in b["noeuds"]]
    liens = b["liens"]
    forme = forme_de(b)
    if forme == "boucle":
        ordre = cycle(ids, liens) or ids
        ordre += [i for i in ids if i not in ordre]
        n = len(ordre)
        k = math.ceil(n / 2)
        if tel:  # deux colonnes : en haut à gauche, on descend à droite, on remonte à gauche
            tour = [(0, 0)] + [(r, 1) for r in range(k)] + [(r, 0) for r in range(k - 1, 0, -1)]
        else:  # deux rangées : la rangée du haut de gauche à droite, celle du bas de droite à gauche
            tour = [(0, c) for c in range(k)] + [(1, c) for c in range(k - 1, -1, -1)]
        return {i: tour[j] for j, i in enumerate(ordre)}
    if forme == "etoile":
        degre = {i: sum(1 for l in liens if i in (l["de"], l["vers"])) for i in ids}
        centre = max(ids, key=lambda i: degre[i])
        autres = [i for i in ids if i != centre]
        moitie = math.ceil(len(autres) / 2)
        premiers, seconds = autres[:moitie], autres[moitie:]
        largeur = max(len(premiers), len(seconds))
        pos = {}
        if tel:  # rangée du haut, centre, rangée du bas
            for j, i in enumerate(premiers):
                pos[i] = (0, j + (largeur - len(premiers)) / 2)
            pos[centre] = (1, (largeur - 1) / 2)
            for j, i in enumerate(seconds):
                pos[i] = (2, j + (largeur - len(seconds)) / 2)
        else:  # colonne de gauche, centre, colonne de droite
            for j, i in enumerate(premiers):
                pos[i] = (j + (largeur - len(premiers)) / 2, 0)
            pos[centre] = ((largeur - 1) / 2, 1)
            for j, i in enumerate(seconds):
                pos[i] = (j + (largeur - len(seconds)) / 2, 2)
        return pos
    niveau = etapes(ids, liens)
    groupes = {}
    for i in ids:
        groupes.setdefault(niveau[i], []).append(i)
    # Ordre dans chaque étape : barycentre des prédécesseurs, pour limiter les croisements.
    rang = {}
    largeur = max(len(g) for g in groupes.values())
    pos = {}
    for n in sorted(groupes):
        g = groupes[n]
        if n > 0:
            def bary(i):
                preds = [rang[l["de"]] for l in liens if l["vers"] == i and l["de"] in rang]
                return sum(preds) / len(preds) if preds else 0
            g.sort(key=bary)
        for j, i in enumerate(g):
            rang[i] = j + (largeur - len(g)) / 2
            pos[i] = (n, rang[i]) if tel else (rang[i], n)
    return pos


# ---------------------------------------------------------------- dessin

def insecable(v):
    """Une valeur courte (« 1 000 Md$ ») ne se coupe jamais."""
    v = str(v)
    return v.replace(" ", "\u00a0") if len(v) <= 16 else v


def contenu_noeud(t, n, largeur):
    fort = bool(n.get("accent"))
    blocs = [("\n".join(t.couper(n["texte"], T_ETIQUETTE, "gras", largeur)), T_ETIQUETTE, "gras", ENCRE)]
    if n.get("valeur"):
        blocs.append(("\n".join(t.couper(insecable(n["valeur"]), T_FORT, "gras", largeur)), T_FORT, "gras",
                      ACCENT if fort else ENCRE))
    if n.get("detail"):
        blocs.append(("\n".join(t.couper(n["detail"], T_AXE, "texte", largeur)), T_AXE, "texte", NOTE))
    hauteurs = [t.mesure(s, taille, coupe)[1] for s, taille, coupe, _ in blocs]
    return blocs, hauteurs


def dessiner(b, t):
    tel = t.cible is TEL
    noeuds = {n["id"]: n for n in b["noeuds"]}
    pos = placements(b, tel)
    nb_col = math.ceil(max(c for _, c in pos.values()) - 1e-9) + 1
    ecart_h = (86 if tel else 100) if nb_col > 1 else 0
    largeur_case = (t.L - 2 * MARGE_X - ecart_h * (nb_col - 1)) / nb_col
    largeur_case = min(largeur_case, 220)
    total = largeur_case * nb_col + ecart_h * (nb_col - 1)
    x_debut = MARGE_X + (t.L - 2 * MARGE_X - total) / 2
    pad = 9

    # Hauteur de chaque boîte, puis des rangées.
    contenus = {}
    for i, n in noeuds.items():
        blocs, hauteurs = contenu_noeud(t, n, largeur_case - 2 * pad)
        contenus[i] = (blocs, hauteurs, sum(hauteurs) + 2 * pad + 2 * (len(hauteurs) - 1))
    rangees = sorted({r for r, _ in pos.values()})
    entieres = sorted({math.floor(r) for r in rangees} | {math.ceil(r) for r in rangees})
    haut_rangee = {r: max([contenus[i][2] for i, (ri, _) in pos.items() if abs(ri - r) < 0.26] + [40])
                   for r in entieres}

    # Écart vertical : de quoi poser les libellés des liens verticaux.
    libelles = {}
    for k, l in enumerate(b["liens"]):
        lignes = []
        if l.get("valeur"):
            lignes.append((insecable(l["valeur"]), T_ETIQUETTE, "gras", ENCRE))
        if l.get("texte"):
            lignes.append((l["texte"], T_AXE, "italique", NOTE))
        libelles[k] = lignes
    ecart_v = 58
    for k, l in enumerate(b["liens"]):
        (r1, _), (r2, _) = pos[l["de"]], pos[l["vers"]]
        if abs(r1 - r2) > 0.5:
            h = sum(t.mesure("\n".join(t.couper(s, taille, coupe, 120)), taille, coupe)[1]
                    for s, taille, coupe, _ in libelles[k])
            ecart_v = max(ecart_v, h + 22)
    centre_rangee, y = {}, MARGE_Y
    for r in entieres:
        centre_rangee[r] = y + haut_rangee[r] / 2
        y += haut_rangee[r] + ecart_v
    bas = y - ecart_v

    def centre(i):
        r, c = pos[i]
        r0, r1 = math.floor(r), math.ceil(r)
        cy = centre_rangee[r0] + (centre_rangee[r1] - centre_rangee[r0]) * (r - r0)
        cx = x_debut + c * (largeur_case + ecart_h) + largeur_case / 2
        return cx, cy

    boites = {}
    for i, n in noeuds.items():
        cx, cy = centre(i)
        h = contenus[i][2]
        r = Rect(cx - largeur_case / 2, cy - h / 2, cx + largeur_case / 2, cy + h / 2)
        boites[i] = r
        fort = bool(n.get("accent"))
        t.rect(r, "#ffffff", bord=ACCENT if fort else ENCRE, epaisseur=1.6 if fort else 1.0, proprietaire=i,
               obstacle=True, nom=f"la boîte « {n['texte'][:30]} »", z=3)
        y = r.y0 + pad
        for (s, taille, coupe, coul), hb in zip(*contenus[i][:2]):
            t.texte(r.x0 + pad, y, s, taille, coupe, coul, proprietaire=i)
            y += hb + 2

    # Liens : droites entre bords de boîtes ; deux liens opposés sont décalés de part et d'autre.
    paires = {(l["de"], l["vers"]) for l in b["liens"]}
    segments = []
    for k, l in enumerate(b["liens"]):
        a, c = boites[l["de"]], boites[l["vers"]]
        pa, pc = (a.cx, a.cy), (c.cx, c.cy)
        dx, dy = pc[0] - pa[0], pc[1] - pa[1]
        n_ = math.hypot(dx, dy) or 1
        decal = 7 if (l["vers"], l["de"]) in paires else 0
        ox, oy = -dy / n_ * decal, dx / n_ * decal
        p = bord_rect(a, (pc[0] + ox, pc[1] + oy))
        q = bord_rect(c, (pa[0] + ox, pa[1] + oy))
        p, q = (p[0] + ox, p[1] + oy), (q[0] + ox, q[1] + oy)
        # Écart de 4 pt avec les boîtes.
        p = (p[0] + dx / n_ * 4, p[1] + dy / n_ * 4)
        q = (q[0] - dx / n_ * 4, q[1] - dy / n_ * 4)
        t.fleche(p, q, ENCRE, 1.2, 7, z=4)
        t.liens.append((p, q, l["de"], l["vers"]))
        t.traits.append(([p, q], f"trait{k}"))  # même son propre libellé ne doit pas être coupé
        segments.append((k, l, p, q))

    # Libellés des liens, près du milieu. Lien horizontal : au-dessus ou au-dessous, dans l'écart entre les
    # boîtes. Lien vertical ou oblique : du côté qui a le plus de place, sans empiéter sur les liens voisins.
    milieux = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, min(p[1], q[1]), max(p[1], q[1])) for _, _, p, q in segments]
    for (k, l, p, q), (mx, my, ya, yb) in zip(segments, milieux):
        if not libelles[k]:
            continue
        dx, dy = q[0] - p[0], q[1] - p[1]
        horizontal = abs(dx) > abs(dy) * 1.5
        if horizontal:
            cotes = [("dessus", abs(dx) - 8), ("dessous", abs(dx) - 8)]
        else:
            voisins = [x for (x, _, a, b_), (k2, *_) in zip(milieux, segments) if k2 != k and a < yb and ya < b_]
            droite = min([t.L - MARGE_X] + [(x + mx) / 2 - 6 for x in voisins if x > mx + 1]) - (mx + 7)
            gauche = (mx - 7) - max([MARGE_X] + [(x + mx) / 2 + 6 for x in voisins if x < mx - 1])
            cotes = sorted([("droite", droite), ("gauche", gauche)], key=lambda c: -c[1])
            if abs(dx) > 1:  # lien oblique : au-dessus ou au-dessous en dernier recours
                cotes += [("dessus", max(droite, gauche)), ("dessous", max(droite, gauche))]
        def bloc_et_taille(place):
            largeur = min(max(place, 40), 150)
            bloc = [("\n".join(t.couper(s_, taille, coupe, largeur)), taille, coupe, coul)
                    for s_, taille, coupe, coul in libelles[k]]
            h = sum(t.mesure(s_, taille, coupe)[1] for s_, taille, coupe, _ in bloc)
            lmax = max(t.mesure(s_, taille, coupe)[0] for s_, taille, coupe, _ in bloc)
            return bloc, h, lmax

        def position(cote, h, lmax, ecart):
            return {"dessus": (mx - lmax / 2, my - ecart - h), "dessous": (mx - lmax / 2, my + ecart),
                    "droite": (mx + ecart, my - h / 2), "gauche": (mx - ecart - lmax, my - h / 2)}[cote]

        # Du côté le plus large d'abord, en s'écartant du trait jusqu'à ne plus le toucher.
        choix = None
        for cote, place in cotes:
            for ecart in (5, 9, 16, 26, 38, 52):
                bloc, h, lmax = bloc_et_taille(place - (ecart if cote in ("droite", "gauche") else 0))
                x0, y0 = position(cote, h, lmax, ecart)
                if t.libre(Rect(x0, y0, x0 + lmax, y0 + h), f"lien{k}", marge=2):
                    choix = (bloc, h, lmax, x0, y0)
                    break
            if choix:
                break
        if not choix:  # rien de libre : posé du premier côté, le contrôle dira ce qui gêne
            bloc, h, lmax = bloc_et_taille(cotes[0][1])
            choix = (bloc, h, lmax, *position(cotes[0][0], h, lmax, 7))
        bloc, h, lmax, x0, y0 = choix
        y = y0
        for s_, taille, coupe, coul in bloc:
            ha = "center" if horizontal else "left"
            rr = t.texte(x0 + (lmax / 2 if horizontal else 0), y, s_, taille, coupe, coul, ha=ha,
                         proprietaire=f"lien{k}")
            y = rr.y1
    return bas + MARGE_Y
