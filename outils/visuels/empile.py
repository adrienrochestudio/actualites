"""Part d'un tout : une à quatre barres horizontales empilées, de deux à six parts chacune."""
from .commun import (ACCENT, ENCRE, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, T_FORT, TEL, Rect, exiger,
                     nombre_valide, valeur)

MAX_BARRES, MIN_PARTS, MAX_PARTS = 4, 2, 6
# Gris des parts hors sujet, du plus foncé au plus clair (texte blanc sur les deux premiers).
GRIS = ["#555555", "#8a8a8a", "#b4b4b4", "#d2d2d2", "#e6e6e6", "#f0f0f0"]
SEUIL_DEDANS = 0.15  # part minimale pour écrire dans la barre


def verifier(b):
    barres = b.get("barres") or []
    exiger(1 <= len(barres) <= MAX_BARRES, f"empile : de 1 à {MAX_BARRES} barres")
    for br in barres:
        parts = br.get("parts") or []
        exiger(MIN_PARTS <= len(parts) <= MAX_PARTS, f"empile : de {MIN_PARTS} à {MAX_PARTS} parts par barre")
        for p in parts:
            exiger(p.get("nom"), "empile : part sans nom")
            exiger(nombre_valide(p.get("valeur"), f"empile, {p.get('nom')}") >= 0, "empile : parts positives")
    noms_accent = {p["nom"] for br in barres for p in br["parts"] if p.get("accent")}
    exiger(len(noms_accent) <= 1, "empile : un seul accent par visuel (la même part peut l'être dans chaque barre)")


def ranger(etiquettes, x0, rang_max=4):
    """Rang et position de chaque étiquette extérieure, sans chevauchement ni trait qui traverse une étiquette.
    Recherche en profondeur (6 étiquettes au plus) ; renvoie None si aucune disposition ne convient."""
    poses = []

    def possible(e, g, r):
        d = g + e["l"]
        for f in poses:
            if f["rang"] == r and g < f["g"] + f["l"] + 8 and f["g"] < d + 8:
                return False
            if f["rang"] < r and f["g"] - 3 <= e["xc"] <= f["g"] + f["l"] + 3:
                return False
            if f["rang"] > r and g - 3 <= f["xc"] <= d + 3:
                return False
        return g >= x0

    def chercher(k):
        if k == len(etiquettes):
            return True
        e = etiquettes[k]
        for r in range(rang_max):
            for g in e["departs"]:
                if possible(e, g, r):
                    e["g"], e["rang"] = g, r
                    poses.append(e)
                    if chercher(k + 1):
                        return True
                    poses.pop()
                    del e["g"], e["rang"]
        return False

    return etiquettes if chercher(0) else None


def dessiner(b, t):
    tel = t.cible is TEL
    langue, unite = t.langue, b.get("unite", "")
    barres = b["barres"]
    # Une couleur par nom de part, la même d'une barre à l'autre.
    couleurs, k = {}, 0
    for br in barres:
        for p in br["parts"]:
            if p["nom"] in couleurs:
                continue
            if p.get("accent"):
                couleurs[p["nom"]] = ACCENT
            else:
                couleurs[p["nom"]] = GRIS[min(k, len(GRIS) - 1)]
                k += 1
    epaisseur = 46
    x0, x1 = MARGE_X, t.L - MARGE_X
    y = MARGE_Y
    for i, br in enumerate(barres):
        if br.get("nom"):
            r = t.texte(x0, y, "\n".join(t.couper(br["nom"], T_ETIQUETTE, "gras", x1 - x0)), T_ETIQUETTE, "gras", ENCRE)
            y = r.y1 + 5
        total = float(br.get("total") or sum(float(p["valeur"]) for p in br["parts"]))
        dehors = []  # parts trop étroites : étiquette sous la barre, reliée par un trait
        x = x0
        for j, p in enumerate(br["parts"]):
            if float(p["valeur"]) <= 0:
                continue
            part = float(p["valeur"]) / total
            l = part * (x1 - x0)
            coul = couleurs[p["nom"]]
            t.rect(Rect(x, y, x + l, y + epaisseur), coul, bord="#ffffff", epaisseur=1.0, proprietaire=f"p{i}-{j}",
                   obstacle=True, nom="une part")
            texte_val = valeur(p["valeur"], unite, langue)
            fort = bool(p.get("accent"))
            couleur_texte = "#ffffff" if coul in (ACCENT, GRIS[0], GRIS[1]) else ENCRE
            taille = T_FORT if fort else T_ETIQUETTE
            lv, hv = t.mesure(texte_val, taille, "gras")
            ln, hn = t.mesure(p["nom"], T_AXE)
            if part >= SEUIL_DEDANS and max(lv, ln) + 12 <= l and hv + hn + 4 <= epaisseur:
                haut = y + (epaisseur - hv - hn) / 2
                rv = t.texte(x + 6, haut, texte_val, taille, "gras", couleur_texte, proprietaire=f"p{i}-{j}")
                t.texte(x + 6, rv.y1, p["nom"], T_AXE, "texte", couleur_texte, proprietaire=f"p{i}-{j}")
            elif part >= SEUIL_DEDANS and lv + 12 <= l:
                t.texte(x + 6, y + epaisseur / 2, texte_val, taille, "gras", couleur_texte, va="center",
                        proprietaire=f"p{i}-{j}")
                dehors.append({"xc": x + l / 2, "texte": p["nom"], "fort": fort, "id": f"p{i}-{j}"})
            else:
                dehors.append({"xc": x + l / 2, "texte": f"{p['nom']} : {texte_val}", "fort": fort, "id": f"p{i}-{j}"})
            x += l
        y_bas = y + epaisseur

        # Étiquettes extérieures : chacune part de son trait vers la droite. La plus à droite est la plus haute,
        # les suivantes descendent d'un rang si besoin : aucun trait ne traverse une étiquette.
        for e in dehors:
            coupe = "gras" if e["fort"] else "texte"
            e["lignes"] = "\n".join(t.couper(e["texte"], T_AXE, coupe, 150 if tel else 220))
            e["l"], e["h"] = t.mesure(e["lignes"], T_AXE, coupe)
            e["departs"] = [min(e["xc"] - 3, x1 - e["l"]), max(x0, e["xc"] + 3 - e["l"])]
        rangs = ranger(sorted(dehors, key=lambda e: -e["xc"]), x0) or []
        for e in dehors:
            if "rang" not in e:  # aucune disposition sans croisement : le contrôle refusera
                e["g"], e["rang"] = e["departs"][0], len(dehors)
        rangs = dehors
        h_rang = max([e["h"] for e in rangs], default=0) + 6
        for e in rangs:
            haut = y_bas + 8 + e["rang"] * h_rang
            t.ligne([(e["xc"], y_bas + 1), (e["xc"], haut - 2)], NOTE, 0.8, z=1, proprietaire=e["id"], evite=True)
            t.texte(e["g"], haut, e["lignes"], T_AXE, "gras" if e["fort"] else "texte",
                    ACCENT if e["fort"] else ENCRE, proprietaire=e["id"])
        n_rangs = max([e["rang"] for e in rangs], default=-1) + 1
        y = y_bas + (8 + n_rangs * h_rang if n_rangs else 0) + 18
    return y - 18 + MARGE_Y
