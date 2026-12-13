#!/usr/bin/env python3
"""Historique des sujets traités, sans relire les fichiers en entier.

Fichiers (branche `historique`, récupérée dans le dossier historique/ du dépôt) :
- quotidien.txt : AAAA-MM-JJ | rubrique | sujet | lieux | entités | chiffres          (60 jours)
- hebdo.txt     : AAAA-MM-JJ | étiquette | sujet | entités | chiffres                (6 mois)
- ia.txt        : AAAA-MM-JJ | rubrique | sujet | entités | chiffres | personne      (12 semaines)
- pistes.txt    : AAAA-MM-JJ | thème | piste | url                                   (14 jours)
- echeances.txt : AAAA-MM-JJ | genre | ce qui doit arriver | url     (gardées 30 jours après la date)
- journal.txt   : AAAA-MM-JJ HH:MM | tâche | étape | état                            (30 jours)
Les anciennes lignes, plus courtes, restent lisibles. Dates et heures : Europe/Paris.

Usage (genre : rien pour le jour, --semaine, --ia) :
  historique.py notions [--semaine|--ia]       ce qu'il ne faut pas refaire (voir la sortie)
  historique.py proche "sujet envisagé"        sujets récents proches, avant de choisir
  historique.py verifier f.json [--semaine|--ia]   sujets, acteurs et chiffres déjà donnés ; doublons internes
  historique.py ajouter f.json [--semaine|--ia]
  historique.py piste "thème" "piste" [url]    sujet de fond repéré pour le dimanche
  historique.py pistes                         pistes des 7 derniers jours
  historique.py echeance AAAA-MM-JJ "ce qui doit arriver" [url] [--ia]   suite à reprendre
  historique.py echeances [--ia]               échéances passées depuis 14 jours et à venir
  historique.py journal TÂCHE "étape" "état ou cause"   TÂCHE : jour, semaine ou ia ; poussé aussitôt
  historique.py envoyer                        commit et push de la branche historique
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from zoneinfo import ZoneInfo

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(RACINE, "historique")
PARIS = ZoneInfo("Europe/Paris")
DUREES = {"quotidien.txt": 60, "hebdo.txt": 183, "ia.txt": 84, "pistes.txt": 14, "journal.txt": 30,
          "echeances.txt": None}
COLONNES = {
    "quotidien.txt": ["date", "rubrique", "sujet", "lieux", "entites", "chiffres"],
    "hebdo.txt": ["date", "rubrique", "sujet", "entites", "chiffres"],
    "ia.txt": ["date", "rubrique", "sujet", "entites", "chiffres", "personne"],
}
ENTETES = {
    "quotidien.txt": "# Sujets du jour (60 jours). Format : AAAA-MM-JJ | rubrique | sujet | lieux | entités | chiffres",
    "hebdo.txt": "# Dossiers de la semaine (6 mois). Format : AAAA-MM-JJ | étiquette | sujet | entités | chiffres",
    "ia.txt": "# Édition IA du samedi (12 semaines). Format : AAAA-MM-JJ | rubrique | sujet | entités | chiffres | personne",
    "pistes.txt": "# Sujets de fond repérés pour le dimanche (14 jours). Format : AAAA-MM-JJ | thème | piste | url",
    "echeances.txt": "# Suites à reprendre. Format : AAAA-MM-JJ (date de l'échéance) | genre | ce qui doit arriver | url",
    "journal.txt": "# Journal d'exécution des tâches (30 jours). Format : AAAA-MM-JJ HH:MM (Paris) | tâche | étape | état",
}
A_NOTION = {"Comprendre", "Carte expliquée", "Architecture", "Le chiffre du jour", "Patrimoine", "C'était mieux avant ?"}
ANCIENNES_IA = {"Intelligence artificielle", "IA, technique", "IA et technologie"}
TACHES = {"jour", "semaine", "ia"}
VIDES = set("""avec dans pour sans sous entre leur leurs mais plus moins comme apres avant depuis contre
vers chez dont elle elles ils sont etre avoir fait faire cette celle ceux tout tous toute toutes
the and for with from that this into over under after their about para pela pelo como mais entre""".split())
# Mots capitalisés en milieu de phrase qui ne sont pas des acteurs.
PAS_ENTITE = set("""les des une aux son ses sur par pas que qui quand selon chaque cette leur ceux
the this that these those and for with""".split())


def maintenant():
    return dt.datetime.now(PARIS)


def aujourdhui():
    return maintenant().date().isoformat()


def sans_accents(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def mots(texte):
    """Mots significatifs d'un texte, sans accents ni majuscules."""
    return {m for m in re.findall(r"[a-z0-9]{4,}", sans_accents(texte)) if m not in VIDES and not m.isdigit()}


# Nombre, décimales éventuelles, unité éventuelle. Les espaces fines et insécables séparent les milliers.
NOMBRE = re.compile(
    r"(?<![\w,.])(\d{1,3}(?:[   ]\d{3})+|\d+)(?:[,.](\d+))?[   ]?"
    r"(%|pour ?cent|millions?|milliards?|md\$|mds?|k?wh|[mgt]wh|[kmg]w|tonnes?|km|euros?|€|dollars?|\$|"
    r"reais|r\$|yens?|yuans?|takas?|mm|habitants|morts|emplois|postes|entrees|spectateurs)?(?!\w)", re.I)
UNITES = {"pour cent": "%", "pourcent": "%", "million": "M", "millions": "M", "milliard": "Md", "milliards": "Md",
          "md$": "Md$", "md": "Md", "mds": "Md", "euro": "€", "euros": "€", "dollar": "$", "dollars": "$",
          "tonne": "t", "tonnes": "t", "yen": "yen", "yens": "yen", "yuan": "yuan", "yuans": "yuan",
          "taka": "taka", "takas": "taka"}


def fort(c):
    """Chiffre qui signe un sujet : décimal, montant ou quantité avec unité, ou nombre de 1 000 et plus."""
    return "," in c or not re.fullmatch(r"\d+%?", c) or int(re.sub(r"\D", "", c)) >= 1000


def chiffres(texte):
    """Chiffres distinctifs d'un texte : décimaux, nombres avec unité, nombres de 1 000 et plus hors années."""
    out = set()
    for m in NOMBRE.finditer(sans_accents(texte)):
        entier = re.sub(r"\D", "", m.group(1))
        dec, unite = m.group(2), (m.group(3) or "").lower()
        unite = UNITES.get(unite, unite)
        if not dec and not unite:
            if len(entier) < 4 or (len(entier) == 4 and 1900 <= int(entier) <= 2100):
                continue
        if not dec and unite in ("%", "M", "Md", "€", "$") and int(entier or 0) < 10:
            continue  # « 3 % », « 2 milliards » : trop courants pour signer un sujet
        out.add(f"{int(entier)}{',' + dec if dec else ''}{unite}")
    return out


def entites(texte, n=10):
    """Noms propres et sigles en milieu de phrase (mots capitalisés qui se suivent réunis : « wall street »),
    les plus fréquents d'abord."""
    compte = Counter()
    for phrase in re.split(r"(?<=[.!?:;»])\s+|\n+", texte):
        jetons = re.findall(r"[\w'’&-]+|[^\w\s]", phrase)[1:]  # la ponctuation coupe les groupes
        groupe = []
        for j in jetons + [""]:
            j = j.split("’")[-1].split("'")[-1]
            if j[:1].isupper() and len(j) >= 2 and sans_accents(j) not in PAS_ENTITE \
                    and not re.fullmatch(r"[KMGT]?W[hH]?|[KMGT]?o", j):  # unités (TWh, GW, Go)
                groupe.append(sans_accents(j))
                continue
            if groupe and len(" ".join(groupe)) >= 3:
                compte[" ".join(groupe)] += 1
            groupe = []
    return [e for e, _ in compte.most_common(n)]


def lire(nom):
    chemin = os.path.join(DOSSIER, nom)
    if not os.path.isfile(chemin):
        return [], []
    entete, lignes = [], []
    for l in open(chemin, encoding="utf-8").read().splitlines():
        (entete if l.startswith("#") or not l.strip() else lignes).append(l)
    return entete, lignes


def ecrire(nom, entete, lignes):
    if not entete:
        entete = [ENTETES[nom]]
    if nom == "echeances.txt":
        limite = (maintenant().date() - dt.timedelta(days=30)).isoformat()
    else:
        limite = (maintenant().date() - dt.timedelta(days=DUREES[nom])).isoformat()
    gardees = [l for l in lignes if l[:10] >= limite]
    os.makedirs(DOSSIER, exist_ok=True)
    with open(os.path.join(DOSSIER, nom), "w", encoding="utf-8") as f:
        f.write("\n".join(entete + gardees) + "\n")
    return len(lignes) - len(gardees)


def champs(ligne):
    return [c.strip() for c in ligne.split("|")]


def enregistrement(nom, ligne):
    c = champs(ligne)
    e = dict(zip(COLONNES[nom], c))
    if len(c) < 3:
        return None
    ents = set(filter(None, (x.strip() for x in e.get("entites", "").split(","))))
    ents |= set(entites(". " + e["sujet"]))  # anciennes lignes : les noms du titre
    return {"fichier": nom, "date": e["date"], "rubrique": e["rubrique"], "sujet": e["sujet"],
            "mots": mots(e["sujet"] + " " + e.get("lieux", "")), "entites": ents,
            "chiffres": set(filter(None, (x.strip() for x in e.get("chiffres", "").split(";")))),
            "personne": e.get("personne", "")}


def sujets_recents(fichiers=("quotidien.txt", "hebdo.txt", "ia.txt"), sauf_date=None):
    """Enregistrements des fichiers d'historique. Les lignes de `sauf_date` (par défaut aujourd'hui) sont ignorées :
    une relance refait l'édition du jour, elle ne doit pas s'interdire ses sujets."""
    sauf_date = sauf_date or aujourdhui()
    out = []
    for nom in fichiers:
        for l in lire(nom)[1]:
            if not l.startswith(sauf_date):
                e = enregistrement(nom, l)
                if e:
                    out.append(e)
    return out


def deja_traite(texte, sujets=None, seuil=0.5):
    """Sujet récent le plus proche par les mots du titre : (taux, rubrique, sujet) ou None. Sert à la veille."""
    m = mots(texte)
    if len(m) < 2:
        return None
    meilleur = None
    for s in sujets if sujets is not None else sujets_recents():
        if not s["mots"]:
            continue
        r = len(m & s["mots"]) / min(len(m), len(s["mots"]))
        if r >= seuil and (meilleur is None or r > meilleur[0]):
            meilleur = (r, s["rubrique"], s["sujet"])
    return meilleur


def courantes(sujets):
    """Entités trop fréquentes dans l'historique pour signer un sujet (Wall Street, FMI, Lula...)."""
    df = Counter(e for s in sujets for e in s["entites"])
    seuil = max(4, len(sujets) // 40)
    return {e for e, n in df.items() if n > seuil}


def raisons(nouveau, ancien, banales=frozenset()):
    """Pourquoi un sujet ressemble à un sujet déjà traité (liste vide sinon)."""
    out = []
    m, ma = nouveau["mots"], ancien["mots"]
    taux = len(m & ma) / min(len(m), len(ma)) if len(m) >= 2 and ma else 0
    if taux >= 0.5:
        out.append("titre proche")
    ce = (nouveau["entites"] & ancien["entites"]) - banales
    if len(ce) >= 3 or (len(ce) == 2 and taux >= 0.25):
        out.append("mêmes acteurs : " + ", ".join(sorted(ce)[:5]))
    cc = {c for c in nouveau["chiffres"] & ancien["chiffres"] if fort(c)}
    if len(cc) >= 2 or (cc and ce):
        out.append("chiffres déjà donnés : " + " ; ".join(sorted(cc)[:5]))
    return out


# ---------- lecture des contenus JSON ----------

def textes_bloc(b):
    for cle in ("valeur", "texte", "titre", "legende", "detail"):
        if isinstance(b.get(cle), str):
            yield b[cle]
    for i in b.get("items", []) or []:
        if isinstance(i, str):
            yield i
    for p in b.get("pas", []) or []:
        yield p.get("titre", "")
        yield p.get("detail", "")
    for sous in (b.get("blocs") or []) + (b.get("elements") or []):
        yield from textes_bloc(sous)


def corps(r):
    """Texte de la rubrique, sans les visuels de données (leurs valeurs sont dans le texte ou n'y sont pas)."""
    morceaux = [r.get("chapo", ""), r.get("pourquoi", ""), *(r.get("faits") or []), r.get("limites", "")]
    for b in r.get("blocs", []):
        if b.get("type") in ("p", "sous_titre", "liste", "etapes", "suite", "chiffre"):
            morceaux.extend(textes_bloc(b))
    return "\n".join(x for x in morceaux if x)


def liste_de(ed):
    return ed.get("rubriques") or ed.get("sujets") or []


def lieux(r):
    v = []
    def visiter(b):
        if b.get("type") == "carte":
            if b.get("ville"):
                v.append(b["ville"])
            v.extend(l.get("nom", "") for l in b.get("lieux", []) or [])
        for s in (b.get("blocs") or []) + (b.get("elements") or []):
            visiter(s)
    for b in r.get("blocs", []) + ([r["couverture"]] if isinstance(r.get("couverture"), dict) else []):
        visiter(b)
    return ", ".join(x for x in dict.fromkeys(v) if x)


def voix_connues():
    chemin = os.path.join(RACINE, "consignes", "voix.txt")
    if not os.path.isfile(chemin):
        return []
    return [l.split("|")[0].strip() for l in open(chemin, encoding="utf-8") if l.strip() and not l.startswith("#")]


def personne(r):
    if r.get("id") != "voix" and r.get("etiquette") != "La voix de la semaine":
        return ""
    t = sans_accents(r.get("titre", "") + " " + corps(r))
    trouves = [n for n in voix_connues() if sans_accents(n) in t]
    return trouves[0] if trouves else ""


def sujet_de(r):
    """Titre ; si le titre est un nombre seul (Le chiffre du jour), on y ajoute la première phrase."""
    titre = r.get("titre", "")
    if len(mots(titre)) < 3:
        premiere = re.split(r"(?<=[.!?])\s", corps(r).strip(), maxsplit=1)[0]
        titre = f"{titre} : {premiere}"
    return titre.replace("|", "/")[:200]


def nouveau(r, genre):
    t = r.get("titre", "") + ". " + corps(r)
    return {"rubrique": r.get("etiquette", r.get("id", "")), "sujet": sujet_de(r),
            "mots": mots(sujet_de(r) + " " + lieux(r)), "entites": set(entites(t)), "chiffres": chiffres(t)}


def date_de(ed):
    sys.path.insert(0, os.path.join(RACINE, "outils"))
    from publier import date_iso
    return date_iso(ed["date_texte"], ed.get("langue", "fr"))


def genre_de(args):
    return "ia" if "--ia" in args else "semaine" if "--semaine" in args else "jour"


FICHIER = {"jour": "quotidien.txt", "semaine": "hebdo.txt", "ia": "ia.txt"}


# ---------- commandes ----------

def notions(genre):
    if genre == "ia":
        _, lignes = lire("ia.txt")
        print("## Édition IA, 12 dernières semaines (ne pas refaire un sujet ni un mécanisme de Fonctionnement)")
        for l in lignes:
            c = champs(l)
            print(" | ".join(c[:3]))
        vues = [champs(l)[5] for l in lignes if len(champs(l)) > 5 and champs(l)[5]]
        dates = sorted({l[:10] for l in lignes}, reverse=True)[:10]
        recentes = [champs(l)[5] for l in lignes if l[:10] in dates and len(champs(l)) > 5 and champs(l)[5]]
        print("\n## Sujets IA des 60 derniers jours dans l'édition du jour et la semaine (ancienne formule)")
        for nom in ("quotidien.txt", "hebdo.txt"):
            for l in lire(nom)[1]:
                c = champs(l)
                if len(c) >= 3 and c[1] in ANCIENNES_IA:
                    print(" | ".join(c[:3]))
        print("\n## Voix des 10 dernières éditions (à ne pas reprendre) : " + (", ".join(dict.fromkeys(recentes)) or "aucune"))
        if vues and set(vues) != set(recentes):
            print("Voix plus anciennes : " + ", ".join(dict.fromkeys(v for v in vues if v not in recentes)))
        return
    if genre == "semaine":
        print("## Dossiers des 6 derniers mois")
        for l in lire("hebdo.txt")[1]:
            print(" | ".join(champs(l)[:3]))
        return
    _, lignes = lire("quotidien.txt")
    print("## Notions des 60 derniers jours (ne pas refaire)")
    for l in lignes:
        c = champs(l)
        if len(c) >= 3 and c[1] in A_NOTION and not l.startswith(aujourdhui()):
            print(f"{c[0]} | {c[1]} | {c[2]}")
    limite = (maintenant().date() - dt.timedelta(days=7)).isoformat()
    print("\n## Une, Monde, Cinéma et Environnement des 7 derniers jours (zones et sujets à ne pas répéter)")
    for l in lignes:
        c = champs(l)
        if len(c) >= 3 and l[:10] >= limite and c[1] in ("une", "Monde", "Cinéma", "Environnement") \
                and not l.startswith(aujourdhui()):
            print(f"{c[0]} | {c[1]} | {c[2][:110]}" + (f" | {c[3]}" if len(c) > 3 and c[3] else ""))
    print("\n## Dossiers de la semaine des 6 derniers mois")
    for l in lire("hebdo.txt")[1]:
        print(" | ".join(champs(l)[:3]))


def proche(texte):
    n = {"mots": mots(texte), "entites": set(entites(". " + texte)) | {sans_accents(w) for w in re.findall(r"\b[A-ZÉ][\w-]{2,}", texte)},
         "chiffres": chiffres(texte)}
    trouves = 0
    anciens = sujets_recents()
    banales = courantes(anciens)
    for s in anciens:
        r = raisons(n, s, banales)
        if r:
            trouves += 1
            print(f"{s['date']} [{s['rubrique']}] {s['sujet'][:120]}\n   {' ; '.join(r)}")
    if not trouves:
        print("rien de proche dans l'historique")


def verifier(chemin, genre):
    ed = json.load(open(chemin, encoding="utf-8"))
    anciens = sujets_recents(sauf_date=date_de(ed))
    banales = courantes(anciens)
    alertes = 0
    nouveaux = [nouveau(r, genre) for r in liste_de(ed)]
    for n in nouveaux:
        for s in anciens:
            r = raisons(n, s, banales)
            if r:
                alertes += 1
                print(f"PROCHE : [{n['rubrique']}] {n['sujet'][:100]}\n   déjà le {s['date']} [{s['rubrique']}] "
                      f"{s['sujet'][:100]}\n   {' ; '.join(r)}")
    # Doublons internes : un même chiffre dans deux rubriques du même contenu.
    vu = {}
    for n in nouveaux:
        for c in filter(fort, n["chiffres"]):
            vu.setdefault(c, []).append(n["rubrique"])
    for c, rubs in vu.items():
        if len(set(rubs)) > 1:
            alertes += 1
            print(f"DOUBLON INTERNE : {c} dans {', '.join(dict.fromkeys(rubs))}")
    print(f"{alertes} alerte(s)" if alertes else "aucun sujet ni chiffre déjà traité")


def ajouter(chemin, genre):
    ed = json.load(open(chemin, encoding="utf-8"))
    nom = FICHIER[genre]
    date = date_de(ed)
    entete, lignes = lire(nom)
    lignes = [l for l in lignes if not l.startswith(date)]  # relance le même jour : on remplace
    if genre == "jour" and ed.get("une"):
        t = ed["une"].get("texte", "")
        lignes.append(f"{date} | une | {t[:120].replace('|', '/')} |  | {', '.join(entites(t, 6))} | "
                      f"{';'.join(sorted(chiffres(t)))}")
    if genre == "ia" and ed.get("une"):
        t = ed["une"].get("titre", "") + ". " + ed["une"].get("texte", "")
        lignes.append(f"{date} | une | {ed['une'].get('titre', t)[:120].replace('|', '/')} | "
                      f"{', '.join(entites(t, 6))} | {';'.join(sorted(chiffres(t)))} | ")
    for r in liste_de(ed):
        n = nouveau(r, genre)
        ents = ", ".join(sorted(n["entites"])[:10])
        chif = ";".join(sorted(n["chiffres"], key=lambda c: (not fort(c), -len(c)))[:15])
        if genre == "jour":
            lignes.append(f"{date} | {n['rubrique']} | {n['sujet']} | {lieux(r)} | {ents} | {chif}")
        elif genre == "semaine":
            lignes.append(f"{date} | {n['rubrique']} | {n['sujet']} | {ents} | {chif}")
        else:
            lignes.append(f"{date} | {n['rubrique']} | {n['sujet']} | {ents} | {chif} | {personne(r)}")
    retirees = ecrire(nom, entete, lignes)
    print(f"{nom} : {len(liste_de(ed))} ligne(s) ajoutée(s), {retirees} ancienne(s) retirée(s)")


def git(*a, check=True):
    return subprocess.run(["git", *a], cwd=DOSSIER, check=check, capture_output=True, text=True)


def envoyer():
    git("add", "-A")
    if not git("status", "--porcelain").stdout.strip():
        return print("historique : rien à envoyer")
    git("-c", "user.name=Actualités", "-c", "user.email=actualites@users.noreply.github.com",
        "commit", "-q", "-m", f"Historique du {aujourdhui()}")
    for _ in range(3):
        if git("push", "-q", "origin", "HEAD:historique", check=False).returncode == 0:
            return print("historique envoyé")
        git("pull", "-q", "--rebase", "origin", "historique", check=False)
    sys.exit("ERREUR : push de l'historique refusé trois fois")


def main(args):
    if not args:
        sys.exit(__doc__)
    action, genre = args[0], genre_de(args)
    pos = [a for a in args[1:] if not a.startswith("--")]
    if action == "notions":
        notions(genre)
    elif action == "proche" and pos:
        proche(" ".join(pos))
    elif action == "verifier" and pos:
        verifier(pos[0], genre)
    elif action == "ajouter" and pos:
        ajouter(pos[0], genre)
    elif action == "piste" and len(pos) >= 2:
        entete, lignes = lire("pistes.txt")
        lignes.append(f"{aujourdhui()} | {pos[0]} | {pos[1]} | {pos[2] if len(pos) > 2 else ''}")
        ecrire("pistes.txt", entete, lignes)
    elif action == "pistes":
        limite = (maintenant().date() - dt.timedelta(days=7)).isoformat()
        for l in lire("pistes.txt")[1]:
            if l[:10] >= limite:
                print(l)
    elif action == "echeance" and len(pos) >= 2 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", pos[0]):
        entete, lignes = lire("echeances.txt")
        lignes.append(f"{pos[0]} | {genre} | {pos[1].replace('|', '/')} | {pos[2] if len(pos) > 2 else ''}")
        ecrire("echeances.txt", entete, sorted(lignes))
    elif action == "echeances":
        debut = (maintenant().date() - dt.timedelta(days=14)).isoformat()
        for l in lire("echeances.txt")[1]:
            c = champs(l)
            if l[:10] >= debut and (len(c) < 2 or "--ia" not in args or c[1] == "ia"):
                print(("PASSÉE  " if l[:10] < aujourdhui() else "À VENIR ") + l)
    elif action == "journal" and len(pos) >= 2:
        tache, reste = (pos[0], pos[1:]) if pos[0] in TACHES else ("?", pos)
        if len(reste) < 2:
            reste = reste + [""]
        entete, lignes = lire("journal.txt")
        lignes.append(f"{maintenant().strftime('%Y-%m-%d %H:%M')} | {tache} | {reste[0]} | {' '.join(reste[1:])[:300]}")
        ecrire("journal.txt", entete, lignes)
        envoyer()
    elif action == "envoyer":
        envoyer()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
