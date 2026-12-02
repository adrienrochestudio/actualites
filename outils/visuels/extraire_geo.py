#!/usr/bin/env python3
"""Régénère les données géographiques légères des cartes à partir de Natural Earth (domaine public).

Usage :
  python3 -I outils/visuels/extraire_geo.py ne_10m_populated_places.geojson ne_50m_admin_0_countries.geojson

Les deux fichiers source se téléchargent sur GitHub (nvkelso/natural-earth-vector, dossier geojson/).
Écrit :
- geo/villes.json : villes de repère (nom en français, nom_pt s'il diffère, pays, lat, lon, population,
  capitale). Gardées : capitales nationales, villes de 200 000 habitants ou plus, capitales régionales
  de 100 000 ou plus.
- geo/pays-noms.json : par pays (clé ADMIN de geo/pays.geojson) nom français, nom portugais,
  point d'étiquette et continent.
"""
import json
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEUIL_VILLE = 200_000
SEUIL_CAPITALE_REGIONALE = 100_000


def villes(chemin):
    sortie = []
    for f in json.load(open(chemin, encoding="utf-8"))["features"]:
        p = f["properties"]
        capitale = p["ADM0CAP"] == 1 or p["FEATURECLA"] == "Admin-0 capital"
        regionale = p["FEATURECLA"].startswith("Admin-1") and p["POP_MAX"] >= SEUIL_CAPITALE_REGIONALE
        if not (capitale or regionale or p["POP_MAX"] >= SEUIL_VILLE):
            continue
        nom = p.get("NAME_FR") or p["NAME"]
        ville = {"nom": nom, "pays": p["ADM0NAME"], "lat": round(p["LATITUDE"], 2), "lon": round(p["LONGITUDE"], 2),
                 "population": int(p["POP_MAX"]), "capitale": capitale}
        if (p.get("NAME_PT") or nom) != nom:
            ville["nom_pt"] = p["NAME_PT"]
        sortie.append(ville)
    sortie.sort(key=lambda v: -v["population"])
    return sortie


def pays(chemin):
    sortie = {}
    for f in json.load(open(chemin, encoding="utf-8"))["features"]:
        p = f["properties"]
        sortie[p["ADMIN"]] = {
            "fr": p.get("NAME_FR") or p["NAME"], "pt": p.get("NAME_PT") or p["NAME"],
            "label": [round(p["LABEL_X"], 2), round(p["LABEL_Y"], 2)], "continent": p["CONTINENT"],
        }
    return sortie


def ecrire_lignes(chemin, elements):
    """Une entrée par ligne : fichier lisible dans un diff."""
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in elements) + "\n]\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    v = villes(sys.argv[1])
    ecrire_lignes(os.path.join(RACINE, "geo", "villes.json"), v)
    noms = pays(sys.argv[2])
    with open(os.path.join(RACINE, "geo", "pays-noms.json"), "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(k, ensure_ascii=False)}: {json.dumps(x, ensure_ascii=False)}"
                                   for k, x in sorted(noms.items())) + "\n}\n")
    print(f"{len(v)} villes, {len(noms)} pays")
