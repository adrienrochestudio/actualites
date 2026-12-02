"""Surfaces proportionnelles : deux ou trois carrés dont l'aire suit la valeur (rapport de 10 ou plus)."""
import math

from .commun import (ACCENT, CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_ETIQUETTE, T_FORT, TEL, Rect, exiger,
                     nombre_valide, un_seul_accent, valeur)

MIN_COTE = 10        # pt affichés : en dessous, le petit carré disparaît


def verifier(b):
    items = b.get("items") or []
    exiger(2 <= len(items) <= 3, "surfaces : 2 ou 3 items")
    for it in items:
        exiger(it.get("nom"), "surfaces : item sans nom")
        exiger(nombre_valide(it.get("valeur"), f"surfaces, {it.get('nom')}") > 0, "surfaces : valeurs positives")
    un_seul_accent(items, "surfaces")


def dessiner(b, t):
    tel = t.cible is TEL
    langue, unite = t.langue, b.get("unite", "")
    items = sorted(b["items"], key=lambda it: -float(it["valeur"]))
    accent_present = any(it.get("accent") for it in items)
    vmax = float(items[0]["valeur"])
    ecart = 16
    largeur_min_texte = 92 if tel else 120

    # Carrés alignés sur le bas, étiquettes dessous ; on réduit le plus grand carré jusqu'à ce que tout tienne.
    cote_max = 200 if tel else 240
    while True:
        cotes = [cote_max * math.sqrt(float(it["valeur"]) / vmax) for it in items]
        colonnes = [max(c, largeur_min_texte) for c in cotes]
        if sum(colonnes) + ecart * (len(items) - 1) <= t.L - 2 * MARGE_X or cote_max <= 100:
            break
        cote_max -= 5
    exiger(cotes[-1] >= MIN_COTE,
           f"surfaces : rapport trop grand, le plus petit carré ferait moins de {MIN_COTE} pt (utiliser echelle)")
    exiger(sum(colonnes) + ecart * (len(items) - 1) <= t.L - 2 * MARGE_X,
           "surfaces : les carrés ne tiennent pas dans la largeur")

    y_bas = MARGE_Y + cote_max
    x = MARGE_X
    bas = y_bas
    for i, (it, cote, col) in enumerate(zip(items, cotes, colonnes)):
        fort = bool(it.get("accent"))
        couleur = ACCENT if fort else (CONTEXTE if accent_present or i > 0 else ENCRE)
        t.rect(Rect(x, y_bas - cote, x + cote, y_bas), couleur, proprietaire=f"s{i}", obstacle=True, nom="un carré")
        rv = t.texte(x, y_bas + 7, valeur(it["valeur"], unite, langue), T_FORT if fort else T_ETIQUETTE, "gras",
                     ACCENT if fort else ENCRE)
        if i == len(items) - 1:  # la dernière colonne peut prendre la place qui reste
            col = max(col, min(220, t.L - MARGE_X - x))
        lignes = "\n".join(t.couper(it["nom"], T_ETIQUETTE, "texte", col))
        r = t.texte(x, rv.y1, lignes, T_ETIQUETTE, "texte", ENCRE if fort else NOTE)
        if it.get("texte"):
            r = t.texte(x, r.y1 + 2, "\n".join(t.couper(it["texte"], T_ETIQUETTE, "italique", col)), T_ETIQUETTE,
                        "italique", NOTE)
        bas = max(bas, r.y1)
        x += col + ecart
    return bas + MARGE_Y
