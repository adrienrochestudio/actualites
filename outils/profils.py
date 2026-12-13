#!/usr/bin/env python3
"""Deux profils à partir d'une seule rédaction en français.

La tâche écrit une édition de base en français (base.json, même schéma que edition.json ou hebdo.json,
voir FORMAT.md), qui contient toutes les rubriques des deux profils. Ce script :
1. `preparer base.json` : écrit edition-fr.json (profil Adrien, rubriques fr dans l'ordre fr)
   et a-traduire.json : {"1": "texte", "2": "texte", ...}, uniquement les textes du profil pt.
   Les URL, crédits, sources et la structure n'y sont pas : seuls les textes sont traduits, textes des
   visuels de données compris (titres, légendes, noms, étiquettes).
2. Claude traduit a-traduire.json en pt-BR dans traduit.json, mêmes clés, mêmes nombres d'entrées.
3. `assembler base.json traduit.json` : écrit edition-pt.json (profil Ana, ordre pt, dates en portugais).

Pour l'édition de la semaine, mêmes commandes avec --semaine (fichiers hebdo-fr.json et hebdo-pt.json).
La veille IA (ia.json) est en français seul : elle ne passe pas par ce script.

Rubriques du jour : le profil se déduit de l'étiquette (listes ORDRE ci-dessous). Une rubrique ou un
dossier peut le préciser avec "profils": ["fr"], ["pt"] ou ["fr", "pt"] ; sans précision et pour une
étiquette inconnue, il va aux deux profils.
"""
import argparse
import datetime as dt
import json
import os
import sys

ORDRE = {
    "fr": ["L'événement", "Monde", "France", "Brésil", "Le chiffre du jour", "Comprendre", "Finance", "Patrimoine",
           "Cinéma", "Environnement", "C'était mieux avant ?", "Carte expliquée"],
    "pt": ["L'événement", "Monde", "Brésil", "France", "Politique du Brésil", "Le chiffre du jour", "Architecture",
           "Cinéma", "Environnement", "Carte expliquée"],
}
# Étiquettes et noms de brèves connus : traduits ici, sans passer par la traduction.
NOMS_PT = {
    "L'événement": "O acontecimento", "Monde": "Mundo", "France": "França", "Brésil": "Brasil", "Politique du Brésil": "Política brasileira",
    "Le chiffre du jour": "O número do dia", "Le chiffre": "O número", "Comprendre": "Entender", "Finance": "Finanças",
    "Cinéma": "Cinema",
    "Environnement": "Meio ambiente", "Architecture": "Arquitetura", "Carte expliquée": "Mapa explicado",
    "Géopolitique": "Geopolítica", "Géoéconomie": "Geoeconomia", "Économie": "Economia",
    "Énergie": "Energia", "Climat": "Clima", "Société": "Sociedade", "Science": "Ciência", "Culture": "Cultura",
    "Portugal": "Portugal", "Europe": "Europa", "Afrique": "África", "Amériques": "Américas",
    "Asie": "Ásia", "Océanie": "Oceania", "Moyen-Orient": "Oriente Médio",
}
JOURS_PT = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]
MOIS_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
           "setembro", "outubro", "novembro", "dezembro"]

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from publier import VISUELS as TYPES_VISUELS, date_iso  # noqa: E402


def profils_de(r, liste):
    if r.get("profils"):
        return set(r["profils"])
    if liste == "rubriques":
        dans = {p for p, ordre in ORDRE.items() if r["etiquette"] in ordre}
        return dans or {"fr", "pt"}
    return {"fr", "pt"}


def selection(base, profil):
    """Copie de la base réduite au profil, rubriques dans l'ordre du profil."""
    liste = "rubriques" if "rubriques" in base else "sujets"
    ed = json.loads(json.dumps(base))
    gardees = [r for r in ed[liste] if profil in profils_de(r, liste)]
    if liste == "rubriques":
        rang = {e: i for i, e in enumerate(ORDRE[profil])}
        gardees.sort(key=lambda r: rang.get(r["etiquette"], len(rang)))
    for r in gardees:
        r.pop("profils", None)
    ed[liste] = gardees
    ed["langue"] = profil
    return ed, liste


# Dans un visuel de données, textes affichés dans l'image (les noms de pays d'une choroplèthe viennent de
# geo/pays-noms.json, déjà traduits) ; l'unité n'est traduite que si c'est un mot (« yens pour 1 $ », pas « MW »).
CLES_VISUEL = ("titre", "legende", "nom", "texte", "detail", "valeur", "reste", "entete")
HORS_TRADUCTION = ("sources", "credit", "type", "id", "de", "vers", "date", "lien", "valeurs", "src", "src_large")


def champs_visuel(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in HORS_TRADUCTION:
                continue
            if isinstance(v, str) and (k in CLES_VISUEL or (k == "unite" and len(v) > 4)):
                yield o, k
            elif k in ("colonnes", "quadrants") and isinstance(v, list):  # listes de libellés (ecart, matrice)
                for i, x in enumerate(v):
                    if isinstance(x, str):
                        yield v, i
                    else:  # colonnes d'un tableau : {"nom", "unite"}
                        yield from champs_visuel(x)
            elif isinstance(v, (dict, list)):
                yield from champs_visuel(v)
    elif isinstance(o, list):
        for v in o:
            yield from champs_visuel(v)


def champs_blocs(blocs):
    for b in blocs:
        t = b["type"]
        if t in ("p", "sous_titre"):
            yield b, "texte"
        elif t == "liste":
            for i in range(len(b.get("items", []))):
                yield b["items"], i
        elif t == "etapes":
            if b.get("titre"):
                yield b, "titre"
            for p in b.get("pas", []):
                yield p, "titre"
                yield p, "detail"
        elif t == "suite":
            if b.get("titre"):
                yield b, "titre"
            yield from champs_blocs(b.get("blocs", []))
        elif t == "chiffre":
            yield b, "valeur"
            yield b, "texte"
        elif t == "image":
            if b.get("legende"):
                yield b, "legende"
        elif t == "duo":
            for e in b.get("elements", []):
                if e.get("legende"):
                    yield e, "legende"
        elif t in TYPES_VISUELS:
            yield from champs_visuel(b)


def champs(ed, liste):
    """Tous les textes à traduire, dans un ordre fixe : (objet, clé) ou (liste, index)."""
    if ed.get("une"):
        for cle in ("titre", "texte"):
            if ed["une"].get(cle):
                yield ed["une"], cle
        if (ed["une"].get("image") or {}).get("legende"):
            yield ed["une"]["image"], "legende"
    for r in ed[liste]:
        if r["etiquette"] not in NOMS_PT:
            yield r, "etiquette"
        for cle in ("titre", "chapo", "pourquoi"):
            if r.get(cle):
                yield r, cle
        for i in range(len(r.get("faits") or [])):
            yield r["faits"], i
        if r.get("limites"):
            yield r, "limites"
        couv = r.get("couverture")
        if couv:
            if couv.get("type") in TYPES_VISUELS:
                yield from champs_visuel(couv)
            elif couv.get("legende"):
                yield couv, "legende"
        yield from champs_blocs(r["blocs"])
        if r.get("note_sources"):
            yield r, "note_sources"
    for x in ed.get("quiz", []):
        for cle in ("question", "explication"):
            if x.get(cle):
                yield x, cle
        for i in range(len(x.get("choix", []))):
            yield x["choix"], i
    for br in ed.get("breves", []):
        if br["rubrique"] not in NOMS_PT:
            yield br, "rubrique"
        for i in range(len(br.get("items", []))):
            yield br["items"], i


def date_pt(date_texte):
    d = dt.date.fromisoformat(date_iso(date_texte, "fr"))
    return d, f"{JOURS_PT[d.weekday()]}, {d.day} de {MOIS_PT[d.month - 1]} de {d.year}"


def ecrire(chemin, donnees):
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
    print(chemin)


def preparer(base_chemin, semaine):
    base = json.load(open(base_chemin, encoding="utf-8"))
    dossier = os.path.dirname(os.path.abspath(base_chemin))
    fr, _ = selection(base, "fr")
    ecrire(os.path.join(dossier, "hebdo-fr.json" if semaine else "edition-fr.json"), fr)
    pt, liste = selection(base, "pt")
    textes = {str(i + 1): (o[c]) for i, (o, c) in enumerate(champs(pt, liste))}
    ecrire(os.path.join(dossier, "a-traduire.json"), textes)
    print(f"{len(textes)} textes à traduire, {sum(len(t.split()) for t in textes.values())} mots")


def assembler(base_chemin, traduit_chemin, semaine):
    base = json.load(open(base_chemin, encoding="utf-8"))
    traduit = json.load(open(traduit_chemin, encoding="utf-8"))
    pt, liste = selection(base, "pt")
    emplacements = list(champs(pt, liste))  # avant toute modification : mêmes clés que preparer
    manquants = [str(i + 1) for i in range(len(emplacements)) if not str(i + 1) in traduit]
    if manquants or len(traduit) != len(emplacements):
        sys.exit(f"ERREUR : traduction incomplète ({len(traduit)} textes pour {len(emplacements)} attendus ; "
                 f"manquants : {', '.join(manquants[:20])})")
    for i, (o, c) in enumerate(emplacements):
        o[c] = traduit[str(i + 1)]
    for r in pt[liste]:
        r["etiquette"] = NOMS_PT.get(r["etiquette"], r["etiquette"])
    for br in pt.get("breves", []):
        br["rubrique"] = NOMS_PT.get(br["rubrique"], br["rubrique"])
    d, pt["date_texte"] = date_pt(base["date_texte"])
    if semaine:
        lundi = d + dt.timedelta(days=1)
        pt["date_texte_semaine"] = f"Semana de {lundi.day} de {MOIS_PT[lundi.month - 1]} de {lundi.year}"
    dossier = os.path.dirname(os.path.abspath(base_chemin))
    ecrire(os.path.join(dossier, "hebdo-pt.json" if semaine else "edition-pt.json"), pt)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("action", choices=["preparer", "assembler"])
    a.add_argument("base")
    a.add_argument("traduit", nargs="?")
    a.add_argument("--semaine", action="store_true")
    x = a.parse_args()
    if x.action == "preparer":
        preparer(x.base, x.semaine)
    else:
        if not x.traduit:
            sys.exit("ERREUR : assembler base.json traduit.json")
        assembler(x.base, x.traduit, x.semaine)
