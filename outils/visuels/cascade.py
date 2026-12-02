"""Cascade horizontale : un montant de départ, des étapes signées, le montant qui reste à l'arrivée."""
from .commun import (ACCENT, CONTEXTE, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL, Rect,
                     exiger, nombre_valide, un_seul_accent, valeur)

MAX_ETAPES = 6
TEXTES_EXEMPLE = {"fr": "Exemple chiffré", "pt": "Exemplo numérico"}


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
    lignes = [{"nom": b["depart"]["nom"], "de": 0.0, "a": float(b["depart"]["valeur"]), "type": "total",
               "accent": bool(b["depart"].get("accent"))}]
    cumul = float(b["depart"]["valeur"])
    for e in b["etapes"]:
        v = float(e["valeur"])
        lignes.append({"nom": e["nom"], "de": cumul, "a": cumul + v, "type": "etape", "accent": bool(e.get("accent")),
                       "v": v})
        cumul += v
    lignes.append({"nom": b["arrivee"]["nom"], "de": 0.0, "a": cumul, "type": "total",
                   "accent": bool(b["arrivee"].get("accent"))})

    y = MARGE_Y
    entete = [x for x in (TEXTES_EXEMPLE[langue] if b.get("exemple") else "", "" if courte else unite) if x]
    if entete:
        r = t.texte(MARGE_X, y, " ; ".join(entete) if len(entete) > 1 else entete[0], T_AXE, "italique", NOTE)
        y = r.y1 + 10

    bornes = [0.0] + [l["a"] for l in lignes] + [l["de"] for l in lignes]
    vmin, vmax = min(bornes), max(bornes)
    etiquettes = []
    for l in lignes:
        if l["type"] == "total":
            etiquettes.append(valeur(l["a"], u, langue))
        else:
            etiquettes.append(valeur(l["v"], u, langue, signe=True))
    tailles = [T_FORT if (l["accent"] or (i == len(lignes) - 1 and not any(x["accent"] for x in lignes)))
               else T_ETIQUETTE for i, l in enumerate(lignes)]
    l_val = max(t.largeur(e, s, "gras") for e, s in zip(etiquettes, tailles)) + 8
    noms = max(t.largeur(l["nom"], T_ETIQUETTE) for l in lignes)
    a_gauche = noms <= t.L * (0.32 if tel else 0.3)
    x0 = MARGE_X + (noms + 10 if a_gauche else 0)
    x1 = t.L - MARGE_X - l_val
    if vmin < 0:
        x0 += l_val

    def X(v):
        return x0 + (v - vmin) / ((vmax - vmin) or 1) * (x1 - x0)

    epaisseur = 16 if tel else 18
    precedent = None
    for i, (l, etiq, taille) in enumerate(zip(lignes, etiquettes, tailles)):
        if l["accent"]:
            couleur = ACCENT
        elif l["type"] == "total":
            couleur = ENCRE
        else:
            couleur = CONTEXTE
        gras = l["type"] == "total" or l["accent"]
        if a_gauche:
            yb = y
            t.texte(x0 - 10 - (l_val if vmin < 0 else 0), yb + epaisseur / 2, l["nom"], T_ETIQUETTE,
                    "gras" if gras else "texte", ENCRE, ha="right", va="center")
        else:
            nom = "\n".join(t.couper(l["nom"], T_ETIQUETTE, "texte", t.L - 2 * MARGE_X))
            r = t.texte(MARGE_X, y, nom, T_ETIQUETTE, "gras" if gras else "texte", ENCRE)
            yb = r.y1 + 3
        g, d = sorted((X(l["de"]), X(l["a"])))
        d = max(d, g + 1.5)
        t.rect(Rect(g, yb, d, yb + epaisseur), couleur, proprietaire=f"c{i}", obstacle=True, nom="une marche")
        if precedent is not None:  # raccord vertical entre deux marches
            xr, yh = precedent
            t.ligne([(xr, yh), (xr, yb)], NOTE, 0.8, tirets=(2, 2), z=1)
        precedent = (X(l["a"]), yb + epaisseur)
        coul_val = ACCENT if l["accent"] else ENCRE
        t.placer(etiq, [(d + 5, yb + epaisseur / 2, "left", "center"), (g - 5, yb + epaisseur / 2, "right", "center")],
                 taille, "gras", coul_val, proprietaire=f"c{i}")
        y = yb + epaisseur + (10 if a_gauche else 12)
    if vmin < 0:
        t.ligne([(X(0), MARGE_Y), (X(0), y - 6)], ENCRE, 0.8, z=1)
    return y - 6 + MARGE_Y
