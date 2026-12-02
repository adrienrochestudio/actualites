"""Cascade horizontale (pont de A vers B) : un montant de départ, des contributions signées, le montant d'arrivée.

Mise en page de rapport de conseil : noms alignés à gauche sur une même verticale, valeurs alignées à droite
dans une colonne à part, totaux en barres pleines (départ en encre, arrivée en bordeaux sauf accent ailleurs),
contributions en gris (plus foncé pour une hausse, plus clair pour une baisse), raccords fins et continus d'une
marche à l'autre, trait de somme au-dessus de l'arrivée, ligne de base nette au zéro.
"""
from .commun import (ACCENT, CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL, Rect,
                     exiger, nombre_valide, un_seul_accent, valeur)

MAX_ETAPES = 6
TEXTES_EXEMPLE = {"fr": "Exemple chiffré", "pt": "Exemplo numérico"}
HAUSSE = "#8a8a8a"   # contribution positive
BAISSE = CONTEXTE    # contribution négative


def verifier(b):
    exiger(isinstance(b.get("depart"), dict) and b["depart"].get("nom"), "cascade : depart = {nom, valeur}")
    nombre_valide(b["depart"].get("valeur"), "cascade, départ")
    etapes = b.get("etapes") or []
    exiger(1 <= len(etapes) <= MAX_ETAPES, f"cascade : de 1 à {MAX_ETAPES} étapes")
    for e in etapes:
        exiger(e.get("nom"), "cascade : étape sans nom")
        nombre_valide(e.get("valeur"), f"cascade, {e.get('nom')}")
    exiger(isinstance(b.get("arrivee"), dict) and b["arrivee"].get("nom"), "cascade : arrivee = {nom}")
    un_seul_accent(etapes + [b["arrivee"], b["depart"]], "cascade")


def dessiner(b, t):
    tel = t.cible is TEL
    langue, unite = t.langue, b.get("unite", "")
    courte = len(unite) <= 4
    u = unite if courte else ""
    accent_ailleurs = any(x.get("accent") for x in b["etapes"] + [b["depart"]])
    lignes = [{"nom": b["depart"]["nom"], "de": 0.0, "a": float(b["depart"]["valeur"]), "type": "total",
               "accent": bool(b["depart"].get("accent"))}]
    cumul = float(b["depart"]["valeur"])
    for e in b["etapes"]:
        v = float(e["valeur"])
        lignes.append({"nom": e["nom"], "de": cumul, "a": cumul + v, "type": "etape", "accent": bool(e.get("accent")),
                       "v": v})
        cumul += v
    lignes.append({"nom": b["arrivee"]["nom"], "de": 0.0, "a": cumul, "type": "arrivee",
                   "accent": bool(b["arrivee"].get("accent")) or not accent_ailleurs})

    y = MARGE_Y
    entete = [x for x in (TEXTES_EXEMPLE[langue] if b.get("exemple") else "", "" if courte else unite) if x]
    if entete:
        r = t.texte(MARGE_X, y, " ; ".join(entete), T_AXE, "italique", NOTE)
        y = r.y1 + 10

    # Textes des valeurs : totaux sans signe, contributions signées ; l'arrivée en grand.
    for l in lignes:
        l["etiq"] = valeur(l["a"], u, langue) if l["type"] != "etape" else valeur(l["v"], u, langue, signe=True)
        l["taille"] = T_FORT if l["type"] == "arrivee" or (l["accent"] and l["type"] == "total") else T_ETIQUETTE
        l["coupe"] = "gras" if l["type"] != "etape" or l["accent"] else "texte"
    l_val = max(t.largeur(l["etiq"], l["taille"], "gras") for l in lignes)
    x_val = t.L - MARGE_X                      # colonne des valeurs, alignée à droite
    x_fin = x_val - l_val - (14 if tel else 20)

    # Noms à gauche sur une même verticale si la colonne tient en 38 % (tel) ou 32 % (large) de la largeur.
    limite = t.L * (0.38 if tel else 0.32)
    noms = {id(l): "\n".join(t.couper(l["nom"], T_ETIQUETTE, l["coupe"], limite)) for l in lignes}
    l_noms = max(t.largeur(s, T_ETIQUETTE, l["coupe"]) for l, s in zip(lignes, noms.values()))
    nb_lignes = max(s.count("\n") + 1 for s in noms.values())
    a_gauche = nb_lignes <= 2
    x0 = MARGE_X + (l_noms + 12 if a_gauche else 0)

    bornes = [0.0] + [l["a"] for l in lignes] + [l["de"] for l in lignes]
    vmin, vmax = min(bornes), max(bornes)

    def X(v):
        return x0 + (v - vmin) / ((vmax - vmin) or 1) * (x_fin - x0)

    epaisseur = 18 if tel else 20
    ecart = 12 if tel else 14
    # Pas régulier : chaque ligne prend la hauteur de la plus haute (nom sur deux lignes compris).
    h_nom = max(t.mesure(s, T_ETIQUETTE, l["coupe"])[1] for l, s in zip(lignes, noms.values())) if a_gauche else 0
    pas = max(epaisseur, h_nom) + ecart
    precedent = None
    haut_barres, bas_barres = None, None
    for i, l in enumerate(lignes):
        if l["type"] == "arrivee":
            y += 4  # trait de somme, comme sous une addition posée
            t.ligne([(MARGE_X if a_gauche else x0, y), (x_val, y)], ENCRE, 0.8, z=2)
            y += 8
        if l["accent"]:
            couleur = ACCENT
        elif l["type"] != "etape":
            couleur = ENCRE
        else:
            couleur = HAUSSE if l["v"] > 0 else BAISSE
        if a_gauche:
            s = noms[id(l)]
            yb = y + max(0.0, (h_nom - epaisseur) / 2)
            t.texte(MARGE_X, yb + epaisseur / 2, s, T_ETIQUETTE, l["coupe"], ACCENT if l["accent"] else ENCRE,
                    va="center")
        else:
            s = "\n".join(t.couper(l["nom"], T_ETIQUETTE, l["coupe"], x_fin - MARGE_X))
            r = t.texte(MARGE_X, y, s, T_ETIQUETTE, l["coupe"], ACCENT if l["accent"] else ENCRE)
            yb = r.y1 + 4
        g, d = sorted((X(l["de"]), X(l["a"])))
        d = max(d, g + 1.5)
        t.rect(Rect(g, yb, d, yb + epaisseur), couleur, proprietaire=f"c{i}", obstacle=True, nom="une marche")
        haut_barres = yb if haut_barres is None else haut_barres
        bas_barres = yb + epaisseur
        if precedent is not None:  # raccord continu : du bout de la marche précédente au début de celle-ci
            xr, yh = precedent
            t.ligne([(xr, yh), (xr, yb)], NOTE, 0.7, z=1)
        precedent = (X(l["a"]), yb + epaisseur)
        t.texte(x_val, yb + epaisseur / 2, l["etiq"], l["taille"], "gras" if l["type"] != "etape" else "texte",
                ACCENT if l["accent"] else ENCRE, ha="right", va="center", proprietaire=f"c{i}")
        y = (y + pas) if a_gauche else (yb + epaisseur + ecart)
    # Ligne de base au zéro, sur toute la hauteur des marches.
    t.ligne([(X(0), haut_barres - 4), (X(0), bas_barres + 4)], ENCRE, 1.0, z=3)
    return bas_barres + 4 + MARGE_Y
