"""Données et projections des cartes : frontières Natural Earth 1:50m, noms des pays, villes de repère."""
import functools
import json
import math
import os

from .commun import RACINE, VisuelIllisible

GEO = os.path.join(RACINE, "geo")
RAYON = 6371.0  # km


@functools.lru_cache(maxsize=1)
def pays():
    """[(clé ADMIN, [anneaux], (lon_min, lat_min, lon_max, lat_max))] ; anneaux extérieurs seulement."""
    sortie = []
    for f in json.load(open(os.path.join(GEO, "pays.geojson"), encoding="utf-8"))["features"]:
        g = f["geometry"]
        if not g:
            continue
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        anneaux = [p[0] for p in polys]
        lons = [x for a in anneaux for x, _ in a]
        lats = [y for a in anneaux for _, y in a]
        sortie.append((f["properties"]["ADMIN"], anneaux, (min(lons), min(lats), max(lons), max(lats))))
    return sortie


@functools.lru_cache(maxsize=1)
def noms_pays():
    return json.load(open(os.path.join(GEO, "pays-noms.json"), encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def villes():
    return json.load(open(os.path.join(GEO, "villes.json"), encoding="utf-8"))


def nom_pays(admin, langue):
    return noms_pays().get(admin, {}).get(langue, admin)


def nom_ville(v, langue):
    return v.get("nom_pt", v["nom"]) if langue == "pt" else v["nom"]


@functools.lru_cache(maxsize=1)
def _index_noms():
    """Nom en minuscules vers clé ADMIN : ADMIN, NAME (court) de Natural Earth, noms français et portugais."""
    index = {}
    for f in json.load(open(os.path.join(GEO, "pays.geojson"), encoding="utf-8"))["features"]:
        admin = f["properties"]["ADMIN"]
        index[admin.lower()] = admin
        index.setdefault(f["properties"]["NAME"].lower(), admin)
    for admin, x in noms_pays().items():
        for n in (x["fr"], x["pt"]):
            index.setdefault(n.lower(), admin)
    return index


def trouver_pays(nom):
    """Clé ADMIN d'un pays désigné par son nom anglais (Natural Earth), français ou portugais."""
    admin = _index_noms().get(str(nom).strip().lower())
    if not admin:
        raise VisuelIllisible(f"pays inconnu : {nom!r} (nom de geo/pays.geojson, en anglais, ou nom français)")
    return admin


def distance_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * RAYON * math.asin(math.sqrt(a))


def contient(anneau, lon, lat):
    dedans = False
    n = len(anneau)
    for i in range(n):
        x1, y1 = anneau[i]
        x2, y2 = anneau[(i + 1) % n]
        if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
            dedans = not dedans
    return dedans


def pays_du_point(lat, lon):
    for admin, anneaux, (x0, y0, x1, y1) in pays():
        if x0 <= lon <= x1 and y0 <= lat <= y1 and any(contient(a, lon, lat) for a in anneaux):
            return admin
    return None


class Locale:
    """Équirectangulaire centrée, en km : juste à l'échelle d'un pays ou d'une région."""

    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = math.cos(math.radians(lat0)) * math.pi * RAYON / 180
        self.ky = math.pi * RAYON / 180

    def __call__(self, lon, lat):
        d = (lon - self.lon0 + 180) % 360 - 180
        return d * self.kx, (lat - self.lat0) * self.ky


class EgaleTerre:
    """Projection Equal Earth (Šavrič, Patterson, Jenny 2018), en km : cartes du monde."""
    A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
    M = math.sqrt(3) / 2

    def __call__(self, lon, lat):
        t = math.asin(self.M * math.sin(math.radians(lat)))
        t2 = t * t
        t6 = t2 * t2 * t2
        x = RAYON * 2 * math.sqrt(3) * math.radians(lon) * math.cos(t) / (
            3 * (9 * self.A4 * t6 * t2 + 7 * self.A3 * t6 + 3 * self.A2 * t2 + self.A1))
        y = RAYON * t * (self.A4 * t6 * t2 * t + self.A3 * t6 * t + self.A2 * t2 * t + self.A1)
        return x, y


class Cadre:
    """Passage des km projetés aux points affichés dans le rectangle de la carte (y vers le bas)."""

    def __init__(self, proj, centre_km, echelle, rect):
        self.proj, self.cx, self.cy, self.s, self.rect = proj, centre_km[0], centre_km[1], echelle, rect

    def __call__(self, lon, lat):
        x, y = self.proj(lon, lat)
        return self.rect.cx + (x - self.cx) * self.s, self.rect.cy - (y - self.cy) * self.s

    def km_par_point(self):
        return 1 / self.s


def emprise_lonlat(cadre, marge=0.2):
    """Emprise approximative en lon/lat du rectangle de la carte (pour écarter les pays hors champ)."""
    r = cadre.rect
    pts = []
    for fx in (0, 0.5, 1):
        for fy in (0, 0.5, 1):
            x_km = cadre.cx + (r.x0 + fx * r.l - r.cx) / cadre.s
            y_km = cadre.cy - (r.y0 + fy * r.h - r.cy) / cadre.s
            if isinstance(cadre.proj, Locale):
                pts.append((cadre.proj.lon0 + x_km / cadre.proj.kx, cadre.proj.lat0 + y_km / cadre.proj.ky))
    if not pts:
        return (-180, -90, 180, 90)
    lons, lats = [p[0] for p in pts], [p[1] for p in pts]
    dl, dp = (max(lons) - min(lons)) * marge, (max(lats) - min(lats)) * marge
    return (min(lons) - dl, max(-90, min(lats) - dp), max(lons) + dl, min(90, max(lats) + dp))


def anneaux_visibles(cadre, emprise):
    """Pays qui touchent l'emprise : (admin, [anneaux en points affichés]), anneaux hors champ écartés."""
    x0, y0, x1, y1 = emprise
    for admin, anneaux, (a0, b0, a1, b1) in pays():
        if a1 < x0 or a0 > x1 or b1 < y0 or b0 > y1:
            continue
        gardes = []
        for a in anneaux:
            lons = [lon for lon, _ in a]
            lats = [lat for _, lat in a]
            if max(lons) < x0 or min(lons) > x1 or max(lats) < y0 or min(lats) > y1:
                continue
            gardes.append([cadre(lon, lat) for lon, lat in a])
        if gardes:
            yield admin, gardes
