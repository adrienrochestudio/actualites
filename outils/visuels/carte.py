"""Carte de localisation : tous les lieux d'un article sur une seule carte, avec villes de repère,
barre d'échelle en km et, pour un cadre de moins de 1 000 km, un encart de situation."""
import math

from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle

from . import geo
from .commun import (ACCENT, CONTEXTE, ENCRE, FOND, MARGE_X, MARGE_Y, NOTE, T_AXE, T_ETIQUETTE, TEL, TERRE,
                     TERRE_SUJET, Rect, VisuelIllisible, exiger, nombre, nombre_valide, un_seul_accent)

MAX_LIEUX = 8
CADRE_MIN_KM = 300
CADRE_MAX_KM = 6000      # au-delà : plus d'un continent
SEUIL_ENCART_KM = 1000
ENCART_KM = 4200         # largeur couverte par l'encart de situation
MAX_REPERES = 2


def verifier(b):
    lieux = b.get("lieux") or []
    exiger(1 <= len(lieux) <= MAX_LIEUX, f"carte : de 1 à {MAX_LIEUX} lieux")
    for l in lieux:
        exiger(l.get("nom"), "carte : lieu sans nom")
        lat = nombre_valide(l.get("lat"), f"carte, {l.get('nom')}")
        lon = nombre_valide(l.get("lon"), f"carte, {l.get('nom')}")
        exiger(-85 <= lat <= 85 and -180 <= lon <= 180, f"carte : coordonnées hors limites pour {l['nom']}")
    un_seul_accent(lieux, "carte")
    exiger(len(b.get("reperes") or []) <= MAX_REPERES, f"carte : {MAX_REPERES} villes de repère au plus")


def fond(t, cadre, couleur_de, bord="#ffffff", epaisseur=0.6, z=1, emprise=None):
    """Pays du champ, découpés au rectangle de la carte. couleur_de(admin) donne le remplissage (None : hachures) ;
    emprise (lon/lat) écarte les pays hors champ, calculée depuis le cadre si absente."""
    clip = Rectangle((cadre.rect.x0, cadre.rect.y0), cadre.rect.l, cadre.rect.h, transform=t.ax.transData,
                     facecolor="none", edgecolor="none")
    polygones, couleurs, sans = [], [], []
    for admin, anneaux in geo.anneaux_visibles(cadre, emprise or geo.emprise_lonlat(cadre)):
        couleur = couleur_de(admin)
        for a in anneaux:
            if couleur is None:
                sans.append(a)
            else:
                polygones.append(a)
                couleurs.append(couleur)
    t.ax.add_patch(clip)  # le patch doit appartenir aux axes pour servir de découpe
    coll = PolyCollection(polygones, facecolors=couleurs, edgecolors=bord, linewidths=epaisseur, zorder=z,
                          joinstyle="miter")
    t.ax.add_collection(coll)
    coll.set_clip_path(clip)
    if sans:  # pays sans donnée : hachures fines grises
        hach = PolyCollection(sans, facecolors=FOND, edgecolors=CONTEXTE, linewidths=0.3, hatch="//////",
                              zorder=z, joinstyle="miter")
        t.ax.add_collection(hach)
        hach.set_clip_path(clip)


def cadre_km(points_km, ratio, minimum):
    """Rectangle (cx, cy, largeur, hauteur) en km qui contient les points avec une marge, au ratio voulu."""
    xs, ys = [p[0] for p in points_km], [p[1] for p in points_km]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    l = max((max(xs) - min(xs)) * 1.5, minimum)
    h = max((max(ys) - min(ys)) * 1.5, minimum * ratio)
    if h / l > ratio:
        l = h / ratio
    else:
        h = l * ratio
    return cx, cy, l, h


def barre_echelle(t, cadre, coin):
    """Barre d'échelle en km, longueur ronde proche du quart de la carte."""
    cible = cadre.rect.l / 4 / cadre.s
    exp = 10 ** math.floor(math.log10(cible))
    km = max(f * exp for f in (1, 2, 5) if f * exp <= cible * 1.4)
    longueur = km * cadre.s
    texte = f"{nombre(km, t.langue)} km"
    l_txt, h_txt = t.mesure(texte, T_AXE)
    r = cadre.rect
    for (x, y) in coin:
        zone = Rect(x, y - h_txt - 9, x + max(longueur, l_txt), y)
        if zone.dans(r) and t.libre(zone, marge=3):
            t.ligne([(x, y - 3), (x, y), (x + longueur, y), (x + longueur, y - 3)], ENCRE, 1.0, z=8)
            t.texte(x, y - 6, texte, T_AXE, "texte", NOTE, va="bottom")
            return
    raise VisuelIllisible("carte : pas de place pour la barre d'échelle")


def encart(t, cadre_principal, centre, langue, candidats):
    """Petite carte de situation dans un coin libre ; le cadre principal y est tracé en encre."""
    cote = t.L * (0.3 if t.cible is TEL else 0.22)
    hauteur = cote * 0.8
    proj = geo.Locale(*centre)
    for x, y in candidats(cote, hauteur):
        zone = Rect(x, y, x + cote, y + hauteur)
        if not t.libre(zone, marge=4):
            continue
        cadre = geo.Cadre(proj, (0, 0), cote / ENCART_KM, zone)
        t.rect(zone, FOND, bord=CONTEXTE, epaisseur=0.8, obstacle=True, nom="l'encart", z=9)
        sujet = geo.pays_du_point(*centre)
        fond(t, cadre, lambda a: TERRE_SUJET if a == sujet else TERRE, z=10)
        # Rectangle du cadre principal, ramené dans l'encart.
        p = cadre_principal
        coins = []
        for fx, fy in ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0)):
            x_km = p.cx + (p.rect.x0 + fx * p.rect.l - p.rect.cx) / p.s
            y_km = p.cy - (p.rect.y0 + fy * p.rect.h - p.rect.cy) / p.s
            coins.append((zone.cx + x_km * cadre.s, zone.cy - y_km * cadre.s))
        t.ligne(coins, ENCRE, 1.0, z=11)
        t.rect(zone, None, bord=CONTEXTE, epaisseur=0.8, z=12)
        return zone
    return None


def dessiner(b, t):
    tel = t.cible is TEL
    langue = t.langue
    lieux = b["lieux"]
    principal = next((l for l in lieux if l.get("accent")), lieux[0])
    lat0 = sum(float(l["lat"]) for l in lieux) / len(lieux)
    lon0 = sum(float(l["lon"]) for l in lieux) / len(lieux)
    proj = geo.Locale(lat0, lon0)
    pts_km = [proj(float(l["lon"]), float(l["lat"])) for l in lieux]
    ratio = 0.8 if tel else 0.58
    cx, cy, l_km, h_km = cadre_km(pts_km, ratio, CADRE_MIN_KM)
    exiger(l_km <= CADRE_MAX_KM, "carte : lieux trop éloignés (plus d'un continent), faire deux cartes ou une liste")
    rect = Rect(MARGE_X, MARGE_Y, t.L - MARGE_X, MARGE_Y + (t.L - 2 * MARGE_X) * ratio)
    cadre = geo.Cadre(proj, (cx, cy), rect.l / l_km, rect)

    sujet = geo.pays_du_point(float(principal["lat"]), float(principal["lon"]))
    fond(t, cadre, lambda a: TERRE_SUJET if a == sujet else TERRE)
    t.rect(rect, None, bord=CONTEXTE, epaisseur=0.8, z=7)

    # Points des lieux : posés d'abord, ils ne bougent pas ; leurs disques sont des obstacles pour les textes.
    positions = []
    for i, l in enumerate(lieux):
        x, y = cadre(float(l["lon"]), float(l["lat"]))
        fort = bool(l.get("accent"))
        d = 10 if fort else 8
        t.point(x, y, d, ACCENT if fort else ENCRE, bord="#ffffff", z=12)
        t.obstacles.append((Rect(x - d / 2, y - d / 2, x + d / 2, y + d / 2), f"lieu{i}", "un point"))
        positions.append((x, y, fort, l["nom"], f"lieu{i}"))

    # Encart de situation pour un petit cadre, dans un coin sans lieu.
    if l_km < SEUIL_ENCART_KM:
        def coins(cote, hauteur):
            m = 6
            yield rect.x1 - cote - m, rect.y0 + m
            yield rect.x0 + m, rect.y0 + m
            yield rect.x1 - cote - m, rect.y1 - hauteur - m
            yield rect.x0 + m, rect.y1 - hauteur - m
        encart(t, cadre, (lat0, lon0), langue, coins)

    # Noms des lieux, autour de leur point.
    for x, y, fort, nom, ident in positions:
        coupe = "gras" if fort else "gras"
        o = 8
        candidats = [(x + o, y, "left", "center"), (x - o, y, "right", "center"), (x, y - o, "center", "bottom"),
                     (x, y + o, "center", "top"), (x + o * 0.8, y - o * 0.8, "left", "bottom"),
                     (x - o * 0.8, y - o * 0.8, "right", "bottom"), (x + o * 0.8, y + o * 0.8, "left", "top"),
                     (x - o * 0.8, y + o * 0.8, "right", "top")]
        r = t.essayer(nom, candidats, T_ETIQUETTE, coupe, ACCENT if fort else ENCRE, proprietaire=ident, marge=2)
        if r is None:
            lignes = "\n".join(t.couper(nom, T_ETIQUETTE, coupe, 110))
            t.placer(lignes, candidats, T_ETIQUETTE, coupe, ACCENT if fort else ENCRE, proprietaire=ident, marge=2)

    # Villes de repère : celles demandées, sinon la capitale du pays principal puis la plus grande ville du cadre.
    noms_lieux = {l["nom"].lower() for l in lieux}
    dans = []
    for v in geo.villes():
        x, y = cadre(v["lon"], v["lat"])
        if not (rect.x0 + 12 < x < rect.x1 - 12 and rect.y0 + 12 < y < rect.y1 - 12):
            continue
        if v["nom"].lower() in noms_lieux or any(geo.distance_km(v["lat"], v["lon"], float(l["lat"]), float(l["lon"]))
                                                 < l_km * 0.05 for l in lieux):
            continue
        dans.append((v, x, y))
    demandes = [n.lower() for n in b.get("reperes") or []]
    if demandes:
        choix = [c for c in dans if c[0]["nom"].lower() in demandes or c[0].get("nom_pt", "").lower() in demandes]
    else:
        choix = []
        capitale = next((c for c in dans if c[0]["capitale"] and c[0]["pays"] == sujet), None)
        if capitale:
            choix.append(capitale)
        for c in sorted(dans, key=lambda c: -c[0]["population"]):
            if len(choix) >= MAX_REPERES:
                break
            if c not in choix:
                choix.append(c)
    poses = 0
    for v, x, y in choix:
        if poses >= MAX_REPERES:
            break
        o = 6
        cand = [(x + o, y, "left", "center"), (x - o, y, "right", "center"), (x, y - o, "center", "bottom"),
                (x, y + o, "center", "top")]
        zone_point = Rect(x - 3, y - 3, x + 3, y + 3)
        if not t.libre(zone_point, marge=2):
            continue
        r = t.essayer(geo.nom_ville(v, langue), cand, T_AXE, "texte", NOTE, proprietaire=f"ville{poses}", marge=2)
        if r:
            t.rect(zone_point.elargi(-0.5), NOTE, z=11, obstacle=True, proprietaire=f"ville{poses}", nom="une ville")
            poses += 1

    # Noms des pays les plus grands du champ, en petites capitales grises, s'il reste de la place.
    etiquettes_pays = []
    for admin, info in geo.noms_pays().items():
        x, y = cadre(*info["label"])
        if rect.x0 + 20 < x < rect.x1 - 20 and rect.y0 + 14 < y < rect.y1 - 14:
            etiquettes_pays.append((admin, x, y))
    etiquettes_pays.sort(key=lambda e: (e[0] != sujet,))
    for admin, x, y in etiquettes_pays[:6]:
        nom = geo.nom_pays(admin, langue).upper()
        t.essayer(nom, [(x, y, "center", "center")], T_AXE, "texte", NOTE, marge=4)

    coins_barre = [(rect.x0 + 8, rect.y1 - 8), (rect.x1 - 8 - rect.l / 3, rect.y1 - 8), (rect.x0 + 8, rect.y0 + 30)]
    barre_echelle(t, cadre, coins_barre)
    return rect.y1 + MARGE_Y
