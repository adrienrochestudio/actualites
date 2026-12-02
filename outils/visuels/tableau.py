"""Tableau de comparaison chiffré, façon rapport de conseil.

Une colonne de noms à gauche, des colonnes de valeurs alignées à droite, un filet fort sous l'en-tête, des filets
fins entre les lignes, ni cadre ni grille verticale. Une ligne ou une colonne en avant (fond teinté, gras).
Échelle de couleur discrète facultative par colonne : quatre teintes de bordeaux très claires, selon le rang.
Téléphone : quatre colonnes de valeurs au plus (`colonnes_tel` choisit lesquelles au-delà).
"""
from .commun import (ACCENT, ENCRE, FILET, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, TEL, Rect, VisuelIllisible,
                     exiger, nombre_valide, valeur)

MIN_LIGNES, MAX_LIGNES = 2, 10
MAX_COLONNES, MAX_COLONNES_TEL = 6, 4
TEINTE_AVANT = "#f5edef"                                  # fond de la ligne ou de la colonne en avant
TEINTES = ["#ffffff", "#f3e6e9", "#e5cbd1", "#d3a9b2"]    # échelle discrète, du plus faible au plus fort
NON_DISPONIBLE = {"fr": "n.d.", "pt": "n.d."}
UNITE_DANS_VALEUR = ("%",)  # unités répétées après chaque valeur ; les autres vont dans l'en-tête


def verifier(b):
    cols = b.get("colonnes") or []
    exiger(1 <= len(cols) <= MAX_COLONNES, f"tableau : de 1 à {MAX_COLONNES} colonnes de valeurs")
    for c in cols:
        exiger(isinstance(c, dict) and c.get("nom"), "tableau : colonne = {nom, unite?, accent?, echelle?, sens?}")
        exiger(c.get("sens", "haut") in ("haut", "bas"), "tableau : sens vaut haut ou bas")
    lignes = b.get("lignes") or []
    exiger(MIN_LIGNES <= len(lignes) <= MAX_LIGNES, f"tableau : de {MIN_LIGNES} à {MAX_LIGNES} lignes")
    for li in lignes:
        exiger(li.get("nom"), "tableau : ligne sans nom")
        vals = li.get("valeurs")
        exiger(isinstance(vals, list) and len(vals) == len(cols),
               f"tableau : la ligne « {li.get('nom')} » doit avoir {len(cols)} valeurs")
        for v in vals:
            if v is not None and not isinstance(v, str):
                nombre_valide(v, f"tableau, {li.get('nom')}")
            exiger(not isinstance(v, str) or len(v) <= 12, "tableau : texte de cellule de 12 caractères au plus")
    n_accent = sum(1 for x in cols + lignes if x.get("accent"))
    exiger(n_accent <= 1, "tableau : une seule ligne ou colonne en avant")
    for c in cols:
        if c.get("echelle"):
            nums = [li["valeurs"][cols.index(c)] for li in lignes]
            exiger(sum(1 for v in nums if isinstance(v, (int, float))) >= 3,
                   f"tableau : échelle de couleur sur « {c['nom']} » avec 3 valeurs chiffrées au moins")
    if len(cols) > MAX_COLONNES_TEL:
        tel = b.get("colonnes_tel")
        exiger(isinstance(tel, list) and 1 <= len(tel) <= MAX_COLONNES_TEL
               and all(isinstance(i, int) and 0 <= i < len(cols) for i in tel),
               f"tableau : au-delà de {MAX_COLONNES_TEL} colonnes, colonnes_tel = indices des "
               f"{MAX_COLONNES_TEL} colonnes gardées sur téléphone")


def _texte_cellule(v, col, langue):
    if v is None:
        return NON_DISPONIBLE[langue]
    if isinstance(v, str):
        return v
    u = col.get("unite", "")
    return valeur(v, u if u in UNITE_DANS_VALEUR else "", langue, col.get("decimales"))


def _classes(vals, sens):
    """Rang de chaque valeur chiffrée en quatre classes (0 à 3) ; None pour une cellule sans nombre."""
    nums = sorted(v for v in vals if isinstance(v, (int, float)))
    if not nums or nums[0] == nums[-1]:
        return [None] * len(vals)
    sortie = []
    for v in vals:
        if not isinstance(v, (int, float)):
            sortie.append(None)
            continue
        k = (v - nums[0]) / (nums[-1] - nums[0])
        k = k if sens == "haut" else 1 - k
        sortie.append(min(3, int(k * 4)))
    return sortie


def dessiner(b, t):
    tel = t.cible is TEL
    langue = t.langue
    cols = list(enumerate(b["colonnes"]))
    if tel and len(cols) > MAX_COLONNES_TEL:
        garde = sorted(b["colonnes_tel"])
        cols = [(i, c) for i, c in cols if i in garde]
    lignes = b["lignes"]
    n = len(cols)
    x_fin = t.L - MARGE_X
    pad = 8   # retrait des valeurs dans leur colonne
    vpad = 7  # espace vertical au-dessus et au-dessous de chaque ligne

    textes = [[_texte_cellule(li["valeurs"][i], c, langue) for i, c in cols] for li in lignes]
    largeurs_val = [max(t.largeur(textes[k][j], T_ETIQUETTE, "gras") for k in range(len(lignes)))
                    for j in range(n)]
    noms_largeur = max(t.largeur(li["nom"], T_ETIQUETTE, "gras" if li.get("accent") else "texte") for li in lignes)
    # Colonnes de valeurs : même largeur pour toutes, au moins la valeur la plus large ; la colonne des noms
    # prend le reste, sans dépasser 45 % de la largeur.
    l_col_min = max(largeurs_val) + 2 * pad
    l_col = max(l_col_min, min(120.0, (t.L - 2 * MARGE_X - max(noms_largeur + 24, 90)) / n))
    l_noms = t.L - 2 * MARGE_X - n * l_col
    if l_noms < 70:
        raise VisuelIllisible(f"tableau : trop de colonnes pour la largeur {t.cible.nom} "
                              f"(choisir colonnes_tel ou des valeurs plus courtes)")
    x_cols = [MARGE_X + l_noms + j * l_col for j in range(n)]

    # En-tête : nom de colonne et unité, alignés à droite sur les valeurs, posés sur le filet fort.
    y = MARGE_Y
    entetes = []
    for j, (i, c) in enumerate(cols):
        fort = bool(c.get("accent"))
        nom = "\n".join(t.couper(c["nom"], T_AXE, "gras" if fort else "texte", l_col - pad - 2))
        u = c.get("unite", "")
        unite = "" if (not u or u in UNITE_DANS_VALEUR) else "\n".join(t.couper(u, T_AXE, "italique", l_col - pad - 2))
        h = t.mesure(nom, T_AXE)[1] + (t.mesure(unite, T_AXE, "italique")[1] + 1 if unite else 0)
        entetes.append((nom, unite, h, fort))
    entete_noms = b.get("entete", "")
    h_noms = t.mesure("\n".join(t.couper(entete_noms, T_AXE, "texte", l_noms - 8)), T_AXE)[1] if entete_noms else 0
    h_entete = max([e[2] for e in entetes] + [h_noms])
    bas_entete = y + h_entete
    if entete_noms:
        t.texte(MARGE_X, bas_entete, "\n".join(t.couper(entete_noms, T_AXE, "texte", l_noms - 8)), T_AXE, "texte",
                NOTE, va="bottom")
    for j, (nom, unite, h, fort) in enumerate(entetes):
        xd = x_cols[j] + l_col - pad
        haut = bas_entete - h
        r = t.texte(xd, haut, nom, T_AXE, "gras" if fort else "texte", ACCENT if fort else NOTE, ha="right")
        if unite:
            t.texte(xd, r.y1 + 1, unite, T_AXE, "italique", NOTE, ha="right")
    y_filet = bas_entete + 6
    debut_corps = y_filet

    # Lignes : hauteur selon le nom (coupé si besoin), valeurs centrées verticalement, filet fin dessous.
    classes = {}
    for j, (i, c) in enumerate(cols):
        if c.get("echelle"):
            classes[j] = _classes([li["valeurs"][i] for li in lignes], c.get("sens", "haut"))
    y = y_filet
    rangs = []
    for k, li in enumerate(lignes):
        fort = bool(li.get("accent"))
        coupe = "gras" if fort else "texte"
        nom = "\n".join(t.couper(li["nom"], T_ETIQUETTE, coupe, l_noms - 10))
        h = max(t.mesure(nom, T_ETIQUETTE, coupe)[1], t.mesure("0", T_ETIQUETTE, "gras")[1])
        haut, bas = y, y + h + 2 * vpad
        rangs.append((haut, bas))
        if fort:
            t.rect(Rect(MARGE_X, haut, x_fin, bas), TEINTE_AVANT, z=0)
        for j, (i, c) in enumerate(cols):
            cl = classes.get(j, [None] * len(lignes))[k]
            if cl:
                t.rect(Rect(x_cols[j] + 2, haut + 1.5, x_cols[j] + l_col - 1, bas - 1.5), TEINTES[cl], z=0.5)
        t.texte(MARGE_X + (6 if fort else 0), haut + vpad, nom, T_ETIQUETTE, coupe, ACCENT if fort else ENCRE)
        for j, (i, c) in enumerate(cols):
            col_fort = bool(c.get("accent"))
            v = li["valeurs"][i]
            gras = fort or col_fort
            coul = NOTE if v is None else ENCRE
            t.texte(x_cols[j] + l_col - pad, (haut + bas) / 2, textes[k][j], T_ETIQUETTE, "gras" if gras else "texte",
                    coul, ha="right", va="center")
        y = bas
        if k < len(lignes) - 1:
            t.ligne([(MARGE_X, y), (x_fin, y)], FILET, 0.6, z=1)
    fin_corps = y

    # Colonne en avant : fond teinté sur toute la hauteur, en-tête compris.
    for j, (i, c) in enumerate(cols):
        if c.get("accent"):
            t.rect(Rect(x_cols[j], MARGE_Y - 4, x_cols[j] + l_col, fin_corps), TEINTE_AVANT, z=0)
    t.ligne([(MARGE_X, debut_corps), (x_fin, debut_corps)], ENCRE, 1.2, z=2)
    t.ligne([(MARGE_X, fin_corps), (x_fin, fin_corps)], ENCRE, 0.8, z=2)
    bas = fin_corps

    # Légende de l'échelle de couleur, si une colonne en porte une.
    if classes:
        j0 = min(classes)
        sens = cols[j0][1].get("sens", "haut")
        textes_leg = {"fr": ("plus faible", "plus élevé"), "pt": ("menor", "maior")}[langue]
        if sens == "bas":
            textes_leg = {"fr": ("plus élevé", "plus faible"), "pt": ("maior", "menor")}[langue]
        yl = bas + 10
        r = t.texte(MARGE_X, yl, textes_leg[0], T_AXE, "texte", NOTE)
        x = r.x1 + 6
        for k in range(4):
            t.rect(Rect(x, r.cy - 5, x + 16, r.cy + 5), TEINTES[k], bord=FILET if k == 0 else None, epaisseur=0.6)
            x += 18
        r = t.texte(x + 4, yl, textes_leg[1], T_AXE, "texte", NOTE)
        bas = r.y1
    return bas + MARGE_Y

