"""Proportion en points : une grille de 10 à 200 points, les groupes nommés remplis dans l'ordre."""
import math

from matplotlib.patches import Wedge

from .commun import (ACCENT, CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_ETIQUETTE, T_FORT, TEL, exiger,
                     nombre, nombre_valide, un_seul_accent)

MIN_TOTAL, MAX_TOTAL = 10, 200
TEXTES_RESTE = {"fr": "autres", "pt": "outros"}


def verifier(b):
    total = nombre_valide(b.get("total"), "points, total")
    exiger(MIN_TOTAL <= total <= MAX_TOTAL and total == int(total), f"points : total entier de {MIN_TOTAL} à {MAX_TOTAL}")
    groupes = b.get("groupes") or []
    exiger(1 <= len(groupes) <= 3, "points : de 1 à 3 groupes")
    for g in groupes:
        exiger(g.get("nom"), "points : groupe sans nom")
        nombre_valide(g.get("nombre"), f"points, {g.get('nom')}")
    exiger(sum(float(g["nombre"]) for g in groupes) <= total, "points : les groupes dépassent le total")
    un_seul_accent(groupes, "points")


def dessiner(b, t):
    tel = t.cible is TEL
    langue = t.langue
    total = int(b["total"])
    groupes = b["groupes"]
    accent_present = any(g.get("accent") for g in groupes)
    couleurs = []
    for i, g in enumerate(groupes):
        if g.get("accent") or (not accent_present and i == 0):
            couleurs.append(ACCENT if g.get("accent") else ENCRE)
        else:
            couleurs.append(ENCRE if accent_present and i == 0 else "#8a8a8a")
    colonnes = int(b.get("colonnes") or (10 if total <= 100 else 20))
    rangees = math.ceil(total / colonnes)
    pas = 22 if colonnes == 10 else 16
    if not tel:
        pas += 2
    diametre = pas * 0.72
    largeur_grille = colonnes * pas
    exiger(largeur_grille <= t.L - 2 * MARGE_X, "points : grille trop large pour l'écran")

    y = MARGE_Y + 2
    gx = MARGE_X + diametre / 2
    # Remplissage ligne par ligne, de gauche à droite ; une fraction de point se dessine en part de disque.
    bornes, cumul = [], 0.0
    for g in groupes:
        bornes.append((cumul, cumul + float(g["nombre"])))
        cumul += float(g["nombre"])
    for k in range(rangees * colonnes):
        if k >= total:
            break
        cx = gx + (k % colonnes) * pas
        cy = y + diametre / 2 + (k // colonnes) * pas
        t.point(cx, cy, diametre, CONTEXTE, z=2)
        for (de, a), coul in zip(bornes, couleurs):
            part = min(a, k + 1) - max(de, k)
            if part <= 0:
                continue
            if part >= 0.999:
                t.point(cx, cy, diametre, coul, z=3)
            else:
                debut = 90 - 360 * (max(de, k) - k)
                t.ax.add_patch(Wedge((cx, cy), diametre / 2, debut - 360 * part, debut, facecolor=coul,
                                     edgecolor="none", zorder=3))
    bas_grille = y + rangees * pas - (pas - diametre)

    # Légende directe : à droite de la grille sur grand écran, dessous sur téléphone.
    a_droite = not tel and t.L - (gx + largeur_grille) > 220
    lx = gx - diametre / 2 + largeur_grille + 18 if a_droite else MARGE_X
    ly = y if a_droite else bas_grille + 16
    largeur_texte = t.L - MARGE_X - lx - diametre - 10
    elements = [(g["nom"], float(g["nombre"]), c, bool(g.get("accent")) or (not accent_present and i == 0))
                for i, (g, c) in enumerate(zip(groupes, couleurs))]
    reste = total - cumul
    if reste > 0 and b.get("reste"):
        elements.append((b["reste"], reste, CONTEXTE, False))
    for nom, n, coul, fort in elements:
        chiffre = nombre(n, langue)
        rc = t.texte(lx + diametre + 8, ly, chiffre, T_FORT if fort else T_ETIQUETTE, "gras",
                     ACCENT if coul == ACCENT else ENCRE)
        t.point(lx + diametre / 2, rc.cy, diametre, coul, z=3)
        texte = "\n".join(t.couper(nom, T_ETIQUETTE, "texte", largeur_texte))
        rn = t.texte(lx + diametre + 8, rc.y1 + 1, texte, T_ETIQUETTE, "texte", ENCRE if fort else NOTE)
        ly = rn.y1 + 12
    sur = {"fr": f"sur {nombre(total, langue)}", "pt": f"em {nombre(total, langue)}"}[langue]
    rt = t.texte(lx, ly, sur, T_ETIQUETTE, "italique", NOTE)
    bas = max(bas_grille, rt.y1)
    return bas + MARGE_Y
