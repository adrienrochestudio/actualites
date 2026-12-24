#!/usr/bin/env python3
"""Publie un contenu d'Actualités dans l'app (branche `pages`, servie par GitHub Pages).

Usage :
  python3 outils/publier.py [jour|semaine|ia] a.json [b.json]             construit _site/ et contrôle
  python3 outils/publier.py [jour|semaine|ia] a.json [b.json] --pousser   idem puis publie sur `pages`
  python3 outils/publier.py [jour|semaine|ia] a.json --texte              écrit le .txt (audit sans-trace-ia)
  Sans genre : "jour". Le profil de chaque JSON vient de son champ "langue" ("fr" par défaut) ; "ia" : fr seul.
  Publier les deux profils en une commande : un seul envoi sur `pages`.
  --site DIR : dossier de construction (défaut _site/) ; --distant URL : dépôt cible (défaut origin, pour les tests).

Format des contenus : FORMAT.md à la racine du dépôt (source de vérité). Specs des visuels de données :
outils/visuels/__init__.py. En bref :
- jour    : {langue, date_texte, une {texte, image?, sources}, rubriques [{etiquette, titre, blocs, sources,
             note_sources?}], breves [{rubrique, items, sources}], quiz [5 questions]}
- semaine : {langue, date_texte, date_texte_semaine, sujets [{etiquette, titre, chapo, couverture, blocs, sources}]}
- ia      : {langue "fr", date_texte, semaine_texte, une {titre, texte, sources}, rubriques [{id, etiquette, titre,
             chapo, minutes, blocs, sources}] (environnement, prospective, finance, fonctionnement, voix), quiz [5]}
Blocs : p, sous_titre, liste, etapes, suite (conteneur replié), image, duo, et les visuels de données
(courbe, barres, ecart, cascade, points, echelle, surfaces, empile, chronologie, carte, choroplethe, matrice,
tableau).
Refusés : `**` dans un texte, une source sans URL https, `a_retenir`, le type `schema` (supprimé).

Le dépôt garde ses branches :
- main       : le code de l'app et ces outils.
- pages      : le site publié = l'app + pour chaque profil (fr : Adrien, pt : Ana) l'édition du jour
               ({profil}/edition/), celle de la semaine ({profil}/hebdo/), et la veille IA (fr/ia/).
               Un unique commit, réécrit à chaque publication : l'historique ne grossit pas.
               Publier un contenu reprend les autres tels qu'ils sont en ligne ; si pages change pendant
               la construction, la publication recommence (trois essais).
- historique : sujets déjà traités.

Ajoutés par ce script : "date" (AAAA-MM-JJ), "publie" (horodatage), "genre" ; "src" sur les images copiées ;
"src", "src_large", "ratio", "ratio_tel" sur les visuels de données dessinés.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

from PIL import Image

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "outils"))
import visuels  # noqa: E402
from visuels import geo  # noqa: E402

FICHIERS_APP = [
    "index.html", "styles.css", "app.js", "edition.js", "rendu.js", "sw.js", "manifest.webmanifest", "manifest-pt.webmanifest",
    "icons/logo-96.png", "icons/icon-180.png", "icons/icon-192.png", "icons/icon-512.png",
    "icons/icon-512-maskable.png", "textes.js", "globe.js", "suivi.js", "geo/terre.json",
    "fonts/source-serif-4-var.woff2", "fonts/source-serif-4-var-italic.woff2", "fonts/LICENSE-OFL.txt",
]
BLOCS_TEXTE = {"p", "sous_titre", "liste", "etapes", "suite", "chiffre"}
BLOCS_IMAGE = {"image", "duo"}
VISUELS = set(visuels.TYPES)
TYPES = BLOCS_TEXTE | BLOCS_IMAGE | VISUELS
SCHEMA_SUPPRIME = ("type schema supprimé (rectangles et flèches) : une décomposition s'écrit en cascade (de A vers B, "
                   "contributions positives et négatives) ou en empile (parts d'un total), une comparaison en tableau, "
                   "un positionnement sur deux axes en matrice, un déroulé en etapes (texte)")
MOIS = {
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
           "septembre", "octobre", "novembre", "décembre"],
    "pt": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
           "setembro", "outubro", "novembro", "dezembro"],
}
PROFILS = ("fr", "pt")
LIMITE_SITE = 12 * 1024 * 1024  # deux profils et la veille IA, chacun avec ses images
MOTS_DOSSIER = 1200
MAX_IMAGE = 4 * 1024 * 1024
LARGEUR_MAX = 1100
AGENT = "ActualitesApp/1.0 (+https://github.com/adrienrochestudio/actualites)"
AUTEUR_PAGES = os.environ.get("ACTUALITES_AUTEUR", "actualites@users.noreply.github.com")
QUESTIONS_QUIZ = 5

# Les contenus publiés. Chaque publication remplace le sien et reprend les autres tels qu'ils sont en ligne.
GENRES = {
    "jour": {"dossier": "edition", "fichier": "edition.json", "liste": "rubriques", "profils": PROFILS,
             "nom": "Édition"},
    "semaine": {"dossier": "hebdo", "fichier": "hebdo.json", "liste": "sujets", "profils": PROFILS,
                "nom": "Semaine"},
    "ia": {"dossier": "ia", "fichier": "ia.json", "liste": "rubriques", "profils": ("fr",), "nom": "IA"},
}


def erreur(msg):
    sys.exit(f"ERREUR : {msg}")


JOURS = {
    "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    "pt": ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"],
}


def date_iso(date_texte, langue="fr"):
    m = re.fullmatch(r"\s*([\w-]+),?\s+(\d{1,2})(?:er|º)?\s+(?:de\s+)?(\w+)\s+(?:de\s+)?(\d{4})\s*", date_texte.lower())
    if not m or m.group(3) not in MOIS[langue]:
        erreur(f"date_texte illisible : {date_texte!r} (attendu : 'Lundi 19 octobre 2026' "
               f"ou 'Segunda-feira, 19 de outubro de 2026')")
    d = dt.date(int(m.group(4)), MOIS[langue].index(m.group(3)) + 1, int(m.group(2)))
    if m.group(1) != JOURS[langue][d.weekday()]:
        erreur(f"date_texte : le {d.isoformat()} est un {JOURS[langue][d.weekday()]}, pas un {m.group(1)} ({date_texte!r})")
    return d.isoformat()


def articles(ed, genre):
    return ed.get(GENRES[genre]["liste"]) or []


def tous_blocs(blocs):
    """Les blocs d'une liste, y compris ceux des conteneurs `suite`, dans l'ordre de lecture."""
    for b in blocs or []:
        yield b
        if b.get("type") == "suite":
            yield from tous_blocs(b.get("blocs"))


def listes_de_blocs(blocs):
    """La liste de blocs et celles de ses conteneurs : pour les contrôles de voisinage."""
    yield blocs or []
    for b in blocs or []:
        if b.get("type") == "suite":
            yield from listes_de_blocs(b.get("blocs"))


# Espaces insécables : un nombre ne se sépare jamais de son unité, ni un signe de ponctuation de son mot
# (« 22 h » ne doit pas être coupé en fin de ligne).
NBSP, NNBSP = " ", " "
UNITES = (r"h|min|s|%|‰|€|\$|£|¥|°C|°|km|km²|m|m²|m³|cm|mm|kg|g|t|Mt|Gt|kt|Md|Mds|Md\$|Md€|M\$|M€|GW|MW|kW|GWh|MWh|"
          r"kWh|TWh|W|ha|Go|Mo|To|ko|Gbit/s|ans?|mois|jours?|heures?|minutes?|secondes?|semaines?|milliards?|millions?|"
          r"milliers|sièges|hectares|tonnes|barils|habitants|personnes|euros?|dollars?|députés|voix|"
          r"bilhões|bilhão|milhões|milhão|mil|anos?|meses|dias?|horas?|reais|toneladas|pessoas|assentos")
TYPO = [
    (re.compile(r"(?<=\d) (?=\d{3}(?!\d))"), NBSP),                       # 12 500
    (re.compile(r"(?<=\d) (?=(?:" + UNITES + r")(?![\w]))"), NBSP),        # 22 h, 4,1 milliards, 37 %
    (re.compile(r"(?<=\b[hH]) (?=\d)"), NBSP),                             # 14 h 30
    (re.compile(r"\b(R\$|US\$|n°|p\.|M\.|Mme|Dr) (?=\S)"), r"\1" + NBSP),    # R$ 210, n° 3, M. Dupont
]
TYPO_FR = [
    (re.compile(r" (?=[;!?])"), NNBSP),
    (re.compile(r" (?=:)"), NBSP),
    (re.compile(r"« "), "«" + NBSP),
    (re.compile(r" »"), NBSP + "»"),
]
CHAMPS_TEXTE = {"texte", "titre", "legende", "chapo", "detail", "valeur", "nom", "colonnes", "note_sources",
                "pourquoi", "faits", "limites",
                "items", "date_texte", "date_texte_semaine", "semaine_texte", "question", "choix", "explication"}


def typographie(ed):
    regles = TYPO + (TYPO_FR if ed.get("langue", "fr") == "fr" else [])

    def corriger(t):
        for motif, rempl in regles:
            t = motif.sub(rempl, t)
        return t

    def visiter(o, cle=None):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("sources", "credit", "valeurs"):  # noms de médias et de pays : laissés tels quels
                    continue
                if isinstance(v, str) and k in CHAMPS_TEXTE:
                    o[k] = corriger(v)
                else:
                    visiter(v, k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, str) and cle in CHAMPS_TEXTE:
                    o[i] = corriger(v)
                else:
                    visiter(v, cle)
    visiter(ed)


# ---------------------------------------------------------------- vérification du schéma (bloquante)

def chaines(o, chemin=""):
    """Toutes les chaînes d'un objet JSON, avec leur chemin (pour les messages d'erreur)."""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from chaines(v, f"{chemin}.{k}" if chemin else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from chaines(v, f"{chemin}[{i}]")
    elif isinstance(o, str):
        yield chemin, o


def verifier_sources(sources, ou):
    if not isinstance(sources, list) or not sources:
        erreur(f"{ou} : sources manquantes")
    for s in sources:
        if not isinstance(s, dict) or not s.get("titre") or not str(s.get("url", "")).startswith("https://"):
            erreur(f"{ou} : chaque source a un titre et une URL https ({s!r:.80})")


def convertir_carte(b):
    """Ancien bloc carte {ville, lat, lon, pays?} : une carte à un lieu."""
    lieu = {"nom": b.pop("ville"), "lat": b.pop("lat"), "lon": b.pop("lon")}
    b.pop("pays", None)
    b["lieux"] = [lieu]
    b["type"] = "carte"
    return b


def verifier_bloc(b, ou, dans_suite=False):
    t = b.get("type")
    if t == "schema":
        erreur(f"{ou} : {SCHEMA_SUPPRIME}")
    if t not in TYPES:
        erreur(f"type de bloc inconnu : {t} ({ou})")
    if t == "suite":
        if dans_suite:
            erreur(f"{ou} : un bloc suite ne contient pas d'autre suite")
        if not b.get("blocs"):
            erreur(f"{ou} : bloc suite vide")
        for x in b["blocs"]:
            verifier_bloc(x, ou, dans_suite=True)
    elif t == "chiffre":
        if not str(b.get("valeur", "")).strip() or not str(b.get("texte", "")).strip():
            erreur(f"{ou} : chiffre = {{\"valeur\": \"24 %\", \"texte\": \"du cuivre mondial\"}}")
        if len(str(b["valeur"])) > CHIFFRE_MAX or mots(b["texte"]) > CHIFFRE_TEXTE_MAX:
            erreur(f"{ou} : chiffre en exergue : valeur de {CHIFFRE_MAX} caractères et texte de "
                   f"{CHIFFRE_TEXTE_MAX} mots au plus (« {b['valeur']} {b['texte'][:40]} »)")
    elif t == "etapes":
        pas = b.get("pas") or []
        if len(pas) < 2 or not all(isinstance(p, dict) and p.get("titre") and p.get("detail") for p in pas):
            erreur(f"{ou} : etapes = {{\"pas\": [{{\"titre\", \"detail\"}}, ...]}}, deux pas au moins")
    elif t == "duo":
        elements = b.get("elements") or []
        if len(elements) != 2:
            erreur(f"{ou} : un duo a exactement deux éléments")
        for e in elements:
            if e.get("type", "image") != "image" or "ville" in e or "lieux" in e:
                erreur(f"{ou} : un duo ne contient que deux images (pas de carte)")
    elif t in VISUELS:
        if t == "carte" and "ville" in b:
            convertir_carte(b)
        verifier_sources(b.get("sources"), f"{ou}, visuel {t}")
        try:
            visuels.verifier(b)
        except visuels.VisuelIllisible as exc:
            erreur(f"{ou} : {exc}")


def verifier(ed, genre):
    if ed.setdefault("langue", "fr") not in GENRES[genre]["profils"]:
        erreur(f"langue {ed['langue']} impossible pour {genre} (attendu : {', '.join(GENRES[genre]['profils'])})")
    liste = GENRES[genre]["liste"]
    for cle in ("date_texte", liste):
        if cle not in ed:
            erreur(f"champ manquant : {cle}")
    for chemin, s in chaines(ed):
        if "**" in s:
            erreur(f"gras interdit (**) dans {chemin} : texte brut seulement")
    if ed.get("une"):
        verifier_sources(ed["une"].get("sources"), "une")
    if genre == "ia":
        for cle in ("semaine_texte", "une"):
            if not ed.get(cle):
                erreur(f"champ manquant : {cle}")
        if not ed["une"].get("titre") or not ed["une"].get("texte"):
            erreur("une : titre et texte obligatoires")
    for r in ed[liste]:
        ou = r.get("etiquette") or r.get("titre") or "?"
        for cle in ("etiquette", "titre", "blocs"):
            if cle not in r:
                erreur(f"{liste[:-1]} sans {cle} : {ou}")
        if "a_retenir" in r:
            erreur(f"{ou} : « À retenir » n'existe plus (champ a_retenir à retirer)")
        for cle in ("pourquoi", "limites"):
            if cle in r and not (isinstance(r[cle], str) and r[cle].strip()):
                erreur(f"{ou} : {cle} est une phrase (texte non vide)")
        if "faits" in r and not (isinstance(r["faits"], list) and all(isinstance(x, str) and x.strip()
                                                                       for x in r["faits"])):
            erreur(f"{ou} : faits = [\"une ligne\", ...]")
        couv = r.get("couverture")
        if genre != "semaine" and couv and (couv.get("type", "image") != "image" or not (couv.get("url") or couv.get("fichier"))):
            erreur(f"{ou} : couverture = bloc image (photo, portrait ou logo) avec url ou fichier")
        verifier_sources(r.get("sources"), ou)
        if genre == "semaine":
            couv = r.get("couverture")
            if not couv:
                erreur(f"sujet sans couverture : {r['titre']}")
            if "ville" in couv:
                convertir_carte(couv)
            if couv.get("type") in VISUELS or couv.get("type") == "schema":
                verifier_bloc(couv, f"{ou} (couverture)")
            n = mots_corps(r)
            if n < MOTS_DOSSIER:
                erreur(f"dossier trop court ({n} mots, minimum {MOTS_DOSSIER}) : {r['titre']}")
        if genre == "ia":
            for cle in ("id", "chapo", "minutes"):
                if not r.get(cle):
                    erreur(f"{ou} : champ {cle} obligatoire")
        for b in r["blocs"]:
            verifier_bloc(b, ou)
    for br in ed.get("breves", []):
        verifier_sources(br.get("sources"), f"brèves {br.get('rubrique', '')}")
    for url in re.findall(r'"(?:url|lien)":\s*"([^"]+)"', json.dumps(ed)):
        if not url.startswith("https://"):
            erreur(f"URL non https : {url}")


# ---------------------------------------------------------------- images et visuels

def images(ed, genre):
    """Blocs et éléments qui portent une image à copier (photo, portrait, logo), couvertures comprises."""
    if (ed.get("une") or {}).get("image"):
        yield ed["une"]["image"]
    for r in articles(ed, genre):
        couv = r.get("couverture")
        if couv and couv.get("type") not in VISUELS and "ville" not in couv:
            yield couv
        for b in tous_blocs(r["blocs"]):
            if b["type"] == "image":
                yield b
            elif b["type"] == "duo":
                yield from b.get("elements", [])


def visuels_de(ed, genre):
    """Visuels de données à dessiner : (bloc, article), couvertures comprises."""
    for r in articles(ed, genre):
        couv = r.get("couverture")
        if couv and "ville" in couv:
            convertir_carte(couv)
        if couv and couv.get("type") in VISUELS:
            yield couv, r
        for b in tous_blocs(r["blocs"]):
            if b["type"] in VISUELS:
                yield b, r


def preparer(ed, genre, dossier_json, site):
    rel = f"{ed['langue']}/{GENRES[genre]['dossier']}/img"
    dossier_img = os.path.join(site, rel)
    os.makedirs(dossier_img, exist_ok=True)
    # Visuels de données : dessinés ici en deux largeurs, publiés comme des images.
    for b, r in visuels_de(ed, genre):
        for cle in ("src", "src_large", "ratio", "ratio_tel"):
            b.pop(cle, None)
        empreinte = hashlib.sha1(json.dumps([b, ed["langue"]], sort_keys=True, ensure_ascii=False).encode())
        nom = f"v-{b['type']}-{empreinte.hexdigest()[:10]}"
        try:
            rendus = visuels.dessiner(b, dossier_img, nom, ed["langue"])
        except visuels.VisuelIllisible as exc:
            erreur(f"{b['type']} illisible dans {r.get('etiquette', '')} : {exc}")
        b["src"] = f"{rel}/{rendus['tel']['fichier']}"
        b["src_large"] = f"{rel}/{rendus['large']['fichier']}"
        b["ratio"] = rendus["large"]["ratio"]
        b["ratio_tel"] = rendus["tel"]["ratio"]
    for el in images(ed, genre):
        if el.get("fichier"):
            source = os.path.join(dossier_json, el["fichier"])
            info = images_connues().get(el["fichier"])
            if info:  # crédit repris de la demande d'images, jamais retapé
                el["credit"] = credit_de(info)
            # Nom tiré du contenu : une image différente a toujours une adresse différente. Un nom réutilisé d'un
            # jour à l'autre (q1-1.jpg) faisait afficher par les apps la photo de la veille gardée en cache.
            with open(source, "rb") as f:
                empreinte = hashlib.sha1(f.read()).hexdigest()[:12]
            nom = f"img-{empreinte}{os.path.splitext(el['fichier'])[1].lower()}"
            shutil.copyfile(source, os.path.join(dossier_img, nom))
            el["src"] = f"{rel}/{nom}"
            el.pop("fichier")
        elif el.get("url"):
            nom = telecharger(el["url"], dossier_img)
            if nom:
                el["src"] = f"{rel}/{nom}"
        else:
            erreur(f"image sans url ni fichier : {(el.get('legende') or '')[:60]}")


def telecharger(url, dossier):
    """Copie locale d'une image libre. En cas d'échec, l'app la chargera elle-même sur l'appareil."""
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=20) as rep:
            donnees = rep.read(MAX_IMAGE + 1)
        if len(donnees) > MAX_IMAGE:
            raise ValueError("image trop lourde")
        im = Image.open(io.BytesIO(donnees))
        im.load()
    except Exception as exc:  # réseau, statut HTTP, format : l'image reste distante
        print(f"  image laissée distante ({exc.__class__.__name__}) : {url[:90]}")
        return None
    if im.width > LARGEUR_MAX:
        im = im.resize((LARGEUR_MAX, round(im.height * LARGEUR_MAX / im.width)), Image.LANCZOS)
    nom = f"img-{hashlib.sha1(url.encode()).hexdigest()[:10]}"
    if im.mode in ("RGBA", "LA", "P"):
        nom += ".png"
        im.save(os.path.join(dossier, nom), optimize=True)
    else:
        nom += ".jpg"
        im.convert("RGB").save(os.path.join(dossier, nom), quality=82, optimize=True, progressive=True)
    return nom


# ---------------------------------------------------------------- construction et publication

def distant(depot=None):
    if depot:
        return depot
    return subprocess.run(["git", "remote", "get-url", "origin"], cwd=RACINE, check=True,
                          capture_output=True, text=True).stdout.strip()


def reprendre_en_ligne(site, publies, depot=None):
    """Copie dans le site les contenus en ligne sur pages qui ne sont pas republiés maintenant (tous genres et
    profils de GENRES). `publies` : ensemble de chemins "{profil}/{dossier}". Renvoie le commit lu
    (None si pages n'existe pas encore)."""
    tmp = tempfile.mkdtemp(prefix="actualites-pages-")
    try:
        r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "pages", distant(depot), tmp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            return None  # branche pages absente : premier déploiement
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp, capture_output=True, text=True).stdout.strip()
        for g in GENRES.values():
            for profil in g["profils"]:
                chemin = f"{profil}/{g['dossier']}"
                source = os.path.join(tmp, chemin)
                if chemin not in publies and os.path.isfile(os.path.join(source, g["fichier"])):
                    shutil.copytree(source, os.path.join(site, chemin))
        return sha
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def construire(chemins_json, genre, reprendre=True, site=None, depot=None):
    g = GENRES[genre]
    eds = []
    for chemin in chemins_json:
        ed = json.load(open(chemin, encoding="utf-8"))
        verifier(ed, genre)
        ed["date"] = date_iso(ed["date_texte"], ed["langue"])
        typographie(ed)
        ed["publie"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        ed["genre"] = genre
        eds.append((chemin, ed))
    publies = {f"{ed['langue']}/{g['dossier']}" for _, ed in eds}
    if len(publies) != len(eds):
        erreur("deux éditions du même profil dans une seule publication")

    site = site or os.path.join(RACINE, "_site")
    shutil.rmtree(site, ignore_errors=True)
    for f in FICHIERS_APP:
        cible = os.path.join(site, f)
        os.makedirs(os.path.dirname(cible), exist_ok=True)
        shutil.copyfile(os.path.join(RACINE, f), cible)
    open(os.path.join(site, ".nojekyll"), "w").close()

    base = reprendre_en_ligne(site, publies, depot) if reprendre else None
    resume = []
    for chemin, ed in eds:
        preparer(ed, genre, os.path.dirname(os.path.abspath(chemin)), site)
        with open(os.path.join(site, ed["langue"], g["dossier"], g["fichier"]), "w", encoding="utf-8") as f:
            json.dump(ed, f, ensure_ascii=False, separators=(",", ":"))
        nb_visuels = sum(1 for _ in visuels_de(ed, genre))
        resume.append(f"{ed['langue']} {ed['date']} : {len(articles(ed, genre))} articles, {nb_visuels} visuel(s)")

    total = sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(site) for x in fs)
    if total > LIMITE_SITE:
        erreur(f"site trop lourd : {total // 1024} Ko (limite {LIMITE_SITE // 1024} Ko)")
    print(f"{g['nom']} : {' ; '.join(resume)} ; site {total // 1024} Ko")
    return site, max(ed["date"] for _, ed in eds), base


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def pousser(site, date, genre, base, depot=None):
    """Un commit unique sur pages. Refusé si pages a bougé depuis la lecture (autre publication en cours)."""
    git("init", "-q", "-b", "pages", cwd=site)
    git("add", "-A", cwd=site)
    git("-c", "user.name=Actualités", "-c", f"user.email={AUTEUR_PAGES}",
        "commit", "-q", "-m", f"{GENRES[genre]['nom']} du {date}", cwd=site)
    bail = f"--force-with-lease=pages:{base}" if base else "--force"
    r = subprocess.run(["git", "push", "-q", bail, distant(depot), "pages:pages"], cwd=site, capture_output=True,
                       text=True)
    shutil.rmtree(os.path.join(site, ".git"), ignore_errors=True)
    return r.returncode == 0


# ---------------------------------------------------------------- contrôles éditoriaux (MANQUES)

# Édition du jour : longueurs cibles (mots du corps, consignes/quotidien.md), étiquettes des deux langues.
# Déc. 2026 : cibles divisées par deux ; ce sont des plafonds (au-delà de 15 % : manque), plancher à 75 %.
CIBLES = {
    "Monde": 320, "Mundo": 320, "France": 230, "França": 230, "Brésil": 230, "Brasil": 230,
    "Politique du Brésil": 230, "Política brasileira": 230, "Le chiffre du jour": 150, "O número do dia": 150,
    "Comprendre": 400, "Entender": 400, "Finance": 250, "Finanças": 250, "Cinéma": 200, "Cinema": 200,
    "Environnement": 250, "Meio ambiente": 250, "Architecture": 200, "Arquitetura": 200,
    "Carte expliquée": 200, "Mapa explicado": 200,
    "L'événement": 350, "O acontecimento": 350, "Patrimoine": 250, "C'était mieux avant ?": 200,
}
TAUX_LONGUEUR = 0.75
TAUX_LONGUEUR_MAX = 1.15
MOTS_PARAGRAPHE_JOUR = 50
# Une image (photo, portrait ou logo, bloc image ou duo) par rubrique d'actualité ; carte expliquée : sa carte.
_AVEC_IMAGE = ["L'événement", "O acontecimento", "Patrimoine", "Monde", "Mundo", "France", "França", "Brésil", "Brasil", "Politique du Brésil", "Política brasileira",
               "Comprendre", "Entender", "Finance", "Finanças", "Cinéma", "Cinema", "Environnement", "Meio ambiente",
               "Architecture", "Arquitetura"]
IMAGE_OBLIGATOIRE = {e: {"image", "duo"} for e in _AVEC_IMAGE}
IMAGE_OBLIGATOIRE.update({"Carte expliquée": {"image", "choroplethe"}, "Mapa explicado": {"image", "choroplethe"}})
# Modèle Axios (déc. 2026) : « Pourquoi ça compte », faits en tirets, « Oui, mais » (limites, critiques).
AXIOS = set(_AVEC_IMAGE)
IDEES_RECUES = {"C'était mieux avant ?"}  # faits = arguments chiffrés, limites = ce qui est vrai, une courbe longue
POURQUOI_MAX, FAIT_MAX, LIMITES_MAX = 30, 25, 70
FAITS_MIN, FAITS_MAX = 3, 5
CHIFFRE_MAX, CHIFFRE_TEXTE_MAX = 12, 10
GRAPHIQUES_PAR_RUBRIQUE = 2
# Lisibilité (déc. 2026) : les articles étaient devenus des listes de chiffres aux titres à rallonge.
TITRE_ARTICLE_MAX = 80
NOMBRES_POUR_100_MOTS = 6
SANS_STYLE = {"Le chiffre du jour", "O número do dia", "Carte expliquée", "Mapa explicado"}
MENTIONS_INTERDITES = ("calcul de la rédaction", "calculs de la rédaction", "cálculo da redação",
                       "cálculos da redação", "selon nos calculs", "segundo nossos cálculos")
FINANCE = {"Finance", "Finanças"}
NATURES = {"portrait", "logo", "donnees", "photo"}

# Veille IA : rubriques dans l'ordre, étiquettes exactes, longueurs (mots, suites comprises, consignes/ia.md).
RUBRIQUES_IA = [
    ("environnement", "Environnement", 1500, 1800),
    ("prospective", "Prospective", 1100, 1400),
    ("finance", "Finance", 350, 450),
    ("fonctionnement", "Fonctionnement", 1100, 1300),
    ("voix", "La voix de la semaine", 400, 600),
]
UNE_IA = (100, 150)
MOTS_MINUTE = 200
TOLERANCE_LONGUEUR = 0.9  # sous 90 % du bas de la fourchette : manque

# Visuels (audit C, 7.4).
TITRE_MAX = 90
MIN_TYPES_JOUR = 4  # semaine et IA (conseil)
MAX_GRAPHIQUES_JOUR = 5  # édition du jour : graphiques dessinés, cartes de lieux exceptées ; 2 par rubrique au plus
MAX_MEME_TYPE = 2
TAUX_RECOUVREMENT = 0.6
MIN_POINTS_COURBE = 5
MIN_BARRES_SANS_REFERENCE = 3
RAYON_CAPITALE_KM = 15


def mots(texte):
    return len(str(texte).split())


def mots_corps(r):
    """Mots du corps d'un article, conteneurs `suite` et `etapes` compris."""
    n = mots(r.get("pourquoi", "")) + mots(r.get("limites", "")) + sum(mots(x) for x in r.get("faits") or [])
    for b in tous_blocs(r["blocs"]):
        if b["type"] in ("p", "sous_titre"):
            n += mots(b.get("texte", ""))
        elif b["type"] == "liste":
            n += sum(mots(i) for i in b.get("items", []) if isinstance(i, str))
        elif b["type"] == "etapes":
            n += mots(b.get("titre", "")) + sum(mots(p.get("titre", "")) + mots(p.get("detail", ""))
                                                for p in b.get("pas", []))
    return n


NOMBRE = re.compile(r"(?<![\w,])\d+(?:[   ]\d{3})*(?:,\d+)?")


def nombres_texte(texte):
    sortie = set()
    for m in NOMBRE.finditer(str(texte)):
        brut = re.sub(r"[   ]", "", m.group()).replace(",", ".")
        sortie.add(round(float(brut), 3))
    return sortie


CLES_SANS_NOMBRE = {"lat", "lon", "total", "colonnes", "ratio", "ratio_tel", "min", "max", "seuil", "decimales",
                    "colonnes_tel"}
DATE = re.compile(r"\d{4}(-\d{2})?(-\d{2})?")


def nombres_visuel(b):
    """Valeurs portées par un visuel (pas les coordonnées ni les dates)."""
    sortie = set()

    def visiter(o, cle=None):
        if isinstance(o, bool):
            return
        if isinstance(o, (int, float)):
            if cle not in CLES_SANS_NOMBRE:
                sortie.add(round(abs(float(o)), 3))
        elif isinstance(o, dict):
            for k, v in o.items():
                if k not in ("sources", "titre", "legende", "type", "date", "id", "de", "a") or b["type"] == "ecart":
                    visiter(v, k)
        elif isinstance(o, list):
            for v in o:
                if not (isinstance(v, str) and DATE.fullmatch(v)):  # date d'un point de courbe
                    visiter(v, cle)
        elif isinstance(o, str) and cle in ("valeur", "texte"):
            sortie.update(nombres_texte(o))
    visiter(b)
    return sortie


def capitale_proche(lat, lon):
    for v in geo.villes():
        if v["capitale"] and geo.distance_km(lat, lon, v["lat"], v["lon"]) <= RAYON_CAPITALE_KM:
            return v["nom"]
    return None


def controler_visuel(b, ou, titre_article, voisins):
    """Manques d'un visuel de données (titre, sources, recouvrement, règles du type)."""
    m = []
    t = b["type"]
    titre = b.get("titre") or ""
    nom = f"{ou}, {t}"
    if not titre:
        m.append(f"{nom} : titre obligatoire (phrase qui dit le chiffre ou la comparaison prouvés)")
    else:
        if not re.search(r"\d", titre):
            m.append(f"{nom} : le titre doit contenir le chiffre ou la comparaison prouvés (« {titre[:50]} »)")
        if len(titre) > TITRE_MAX:
            m.append(f"{nom} : titre de {len(titre)} caractères, {TITRE_MAX} au plus")
        if titre.strip().rstrip(".") == (titre_article or "").strip().rstrip("."):
            m.append(f"{nom} : le titre du visuel reprend le titre de l'article")
    if not b.get("sources"):
        m.append(f"{nom} : sources obligatoires")
    valeurs = nombres_visuel(b)
    if len(valeurs) >= 2 and t not in ("carte", "choroplethe"):
        communs = valeurs & nombres_texte(" ".join(v.get("texte", "") for v in voisins))
        if len(communs) > TAUX_RECOUVREMENT * len(valeurs):
            m.append(f"{nom} : {len(communs)} valeurs sur {len(valeurs)} déjà écrites dans les paragraphes voisins ; "
                     f"le visuel doit apporter une référence, une série ou une comparaison absente du texte")
    if t == "courbe" and max(len(s.get("points", [])) for s in b.get("series") or [{}]) < MIN_POINTS_COURBE:
        m.append(f"{nom} : {MIN_POINTS_COURBE} points réels au moins")
    if t == "barres" and len(b.get("items", [])) < MIN_BARRES_SANS_REFERENCE and not b.get("reference"):
        m.append(f"{nom} : {MIN_BARRES_SANS_REFERENCE} barres au moins, ou une référence")
    if t == "carte" and len(b.get("lieux", [])) == 1:
        lieu = b["lieux"][0]
        capitale = capitale_proche(float(lieu["lat"]), float(lieu["lon"]))
        if capitale:
            m.append(f"{nom} : carte d'une capitale seule ({capitale}) : pas de carte, ou une photo du lieu précis")
    return m


def controler_visuels(ed, genre):
    """Manques des visuels de tout un contenu, et règles de variété."""
    m = []
    types = []
    for r in articles(ed, genre):
        ou = r.get("etiquette", "")
        couv = r.get("couverture")
        if couv and couv.get("type") in VISUELS:
            m += controler_visuel(couv, f"{ou} (couverture)", r.get("titre"), [])
            types.append(couv["type"])
        for liste in listes_de_blocs(r["blocs"]):
            for i, b in enumerate(liste):
                if b.get("type") not in VISUELS:
                    continue
                avant = next((x for x in reversed(liste[:i]) if x.get("type") == "p"), None)
                apres = next((x for x in liste[i + 1:] if x.get("type") == "p"), None)
                m += controler_visuel(b, ou, r.get("titre"), [x for x in (avant, apres) if x])
                types.append(b["type"])
    for t in sorted(set(types) - {"carte"}):
        if types.count(t) > MAX_MEME_TYPE:
            m.append(f"visuels : {types.count(t)} visuels {t}, {MAX_MEME_TYPE} du même type au plus (cartes exceptées)")
    graphiques = [t for t in types if t != "carte"]
    if genre == "jour" and len(graphiques) > MAX_GRAPHIQUES_JOUR:
        m.append(f"visuels : {len(graphiques)} graphiques ({', '.join(graphiques)}), "
                 f"{MAX_GRAPHIQUES_JOUR} au plus par édition du jour")
    return m


def controler_quiz(ed):
    m = []
    q = ed.get("quiz") or []
    if len(q) != QUESTIONS_QUIZ:
        m.append(f"quiz : {len(q)} question(s), il en faut {QUESTIONS_QUIZ}")
    for i, x in enumerate(q):
        if not (3 <= len(x.get("choix", [])) <= 4) or not 0 <= x.get("reponse", -1) < len(x.get("choix", [])) \
                or not x.get("question") or not x.get("explication"):
            m.append(f"quiz, question {i + 1} : question, 3 ou 4 choix, index de réponse valide et explication")
    return m


def controler_jour(ed):
    m = []
    for r in ed.get("rubriques", []):
        cible = CIBLES.get(r["etiquette"])
        n = mots_corps(r)
        if cible and n < cible * TAUX_LONGUEUR:
            m.append(f"{r['etiquette']} : {n} mots, minimum {int(cible * TAUX_LONGUEUR)} (cible {cible})")
        if cible and n > cible * TAUX_LONGUEUR_MAX:
            m.append(f"{r['etiquette']} : {n} mots, maximum {int(cible * TAUX_LONGUEUR_MAX)} (cible {cible}) : couper")
        longs = [mots(b.get("texte", "")) for b in tous_blocs(r["blocs"])
                 if b["type"] == "p" and mots(b.get("texte", "")) > MOTS_PARAGRAPHE_JOUR]
        if longs:
            m.append(f"{r['etiquette']} : {len(longs)} paragraphe(s) de plus de {MOTS_PARAGRAPHE_JOUR} mots "
                     f"({', '.join(map(str, longs))})")
        types = {b["type"] for b in tous_blocs(r["blocs"])}
        if (r.get("couverture") or {}).get("url") or (r.get("couverture") or {}).get("fichier"):
            types.add("image")
        exige = IMAGE_OBLIGATOIRE.get(r["etiquette"])
        if exige and not types & exige:
            m.append(f"{r['etiquette']} : {' ou '.join(sorted(exige))} obligatoire (photo en tête : couverture)")
        e = r["etiquette"]
        graphiques = [b["type"] for b in tous_blocs(r["blocs"]) if b["type"] in VISUELS and b["type"] != "carte"]
        if len(graphiques) > GRAPHIQUES_PAR_RUBRIQUE:
            m.append(f"{e} : {len(graphiques)} graphiques, {GRAPHIQUES_PAR_RUBRIQUE} au plus par rubrique")
        if e in AXIOS or e in IDEES_RECUES:
            faits = r.get("faits") or []
            if e in AXIOS and not r.get("pourquoi"):
                m.append(f"{e} : pourquoi obligatoire (« Pourquoi ça compte », une phrase)")
            elif mots(r.get("pourquoi", "")) > POURQUOI_MAX:
                m.append(f"{e} : pourquoi de {mots(r['pourquoi'])} mots, {POURQUOI_MAX} au plus")
            if not FAITS_MIN <= len(faits) <= FAITS_MAX:
                m.append(f"{e} : faits : {len(faits)} ligne(s), de {FAITS_MIN} à {FAITS_MAX}")
            longs = [x for x in faits if mots(x) > FAIT_MAX]
            if longs:
                m.append(f"{e} : {len(longs)} fait(s) de plus de {FAIT_MAX} mots")
            if not r.get("limites"):
                m.append(f"{e} : limites obligatoire (« Oui, mais » : efficacité, critiques, ce qui peut décevoir)")
            elif mots(r["limites"]) > LIMITES_MAX:
                m.append(f"{e} : limites de {mots(r['limites'])} mots, {LIMITES_MAX} au plus")
        if e in IDEES_RECUES and not graphiques:
            m.append(f"{e} : une courbe longue (ou un autre graphique) obligatoire")
        if e not in SANS_STYLE:
            if len(r["titre"]) > TITRE_ARTICLE_MAX:
                m.append(f"{e} : titre de {len(r['titre'])} caractères, {TITRE_ARTICLE_MAX} au plus : le raccourcir")
            if len(NOMBRE.findall(r["titre"])) > 1:
                m.append(f"{e} : {len(NOMBRE.findall(r['titre']))} nombres dans le titre, un seul au plus")
            texte_ = " ".join([r.get("pourquoi", ""), *(r.get("faits") or []), r.get("limites", "")]
                              + [b.get("texte", "") for b in tous_blocs(r["blocs"]) if b["type"] in ("p", "sous_titre")])
            n_mots, n_nombres = mots(texte_), len(NOMBRE.findall(texte_))
            if n_mots >= 80 and n_nombres > n_mots * NOMBRES_POUR_100_MOTS / 100:
                m.append(f"{e} : {n_nombres} nombres pour {n_mots} mots, {int(n_mots * NOMBRES_POUR_100_MOTS / 100)} au plus : "
                         f"garder ceux qui expliquent, mettre une série dans un graphique, arrondir, couper le reste")
    for el in images(ed, "jour"):
        if el.get("nature") not in NATURES:
            m.append(f"image sans \"nature\" ({', '.join(sorted(NATURES))}) : "
                     f"{(el.get('legende') or el.get('url', ''))[:60]}")
    for br in ed.get("breves", []):
        if len(br.get("items", [])) < 2:
            m.append(f"brèves {br['rubrique']} : au moins 2 items, ou retirer la zone")
    return m


def controler_ia(ed):
    m = []
    rubriques = ed.get("rubriques", [])
    attendus = [r[0] for r in RUBRIQUES_IA]
    if [r.get("id") for r in rubriques] != attendus:
        m.append(f"rubriques : {', '.join(str(r.get('id')) for r in rubriques)} ; attendu dans cet ordre : "
                 f"{', '.join(attendus)}")
    une = ed.get("une") or {}
    n = mots(une.get("texte", ""))
    if not UNE_IA[0] * 0.8 <= n <= UNE_IA[1] * 1.2:
        m.append(f"une : {n} mots, attendu de {UNE_IA[0]} à {UNE_IA[1]}")
    if not une.get("titre"):
        m.append("une : titre rédigé obligatoire")
    par_id = {r.get("id"): r for r in rubriques}
    for ident, etiquette, mini, maxi in RUBRIQUES_IA:
        r = par_id.get(ident)
        if not r:
            continue
        if r.get("etiquette") != etiquette:
            m.append(f"{ident} : étiquette « {r.get('etiquette')} », attendu « {etiquette} »")
        if not r.get("titre"):
            m.append(f"{ident} : titre rédigé obligatoire")
        if not r.get("chapo"):
            m.append(f"{ident} : chapo obligatoire")
        n = mots_corps(r)
        if n < mini * TOLERANCE_LONGUEUR:
            m.append(f"{ident} : {n} mots, minimum {int(mini * TOLERANCE_LONGUEUR)} (cible {mini} à {maxi})")
        attendu = max(1, round(n / MOTS_MINUTE))
        minutes = r.get("minutes")
        if not isinstance(minutes, int) or isinstance(minutes, bool) or abs(minutes - attendu) > max(1, attendu * 0.3):
            m.append(f"{ident} : minutes = {minutes!r}, attendu {attendu} ({n} mots à {MOTS_MINUTE} par minute)")
        if len(r.get("sources", [])) < 2:
            m.append(f"{ident} : au moins deux sources")
    return m


def _racines(texte_):
    import unicodedata
    plat = "".join(c for c in unicodedata.normalize("NFD", str(texte_).lower()) if unicodedata.category(c) != "Mn")
    return {w[:5] for w in re.findall(r"[a-z]{4,}", plat)} - {"photo", "image", "file", "avec", "dans", "pour"}


def images_connues():
    """Images rendues par `veille.py images` (lectures/images.json), par chemin de fichier."""
    chemin = os.path.join(RACINE, "lectures", "images.json")
    if not os.path.isfile(chemin):
        return {}
    return {x["fichier"]: x for x in json.load(open(chemin, encoding="utf-8"))}


def credit_de(info):
    return {"titre": ", ".join(x for x in (info.get("auteur"), info.get("licence")) if x) or "Wikimedia Commons",
            "url": info.get("page") or "https://commons.wikimedia.org/"}


def controler_images(ed, genre="jour"):
    """La légende doit avoir un rapport avec l'image demandée (requête, titre et description Commons)."""
    m = []
    connues = images_connues()
    for el in images(ed, genre):
        info = connues.get(el.get("fichier"))
        if not info:
            continue
        sujet = _racines(" ".join([info.get("requete", ""), info.get("titre", ""), info.get("description", "")]))
        if not _racines(el.get("legende", "")) & sujet:
            m.append(f"image sans rapport apparent avec sa légende : « {(el.get('legende') or '')[:60]} » sur "
                     f"{info.get('titre')} (demandée pour « {info.get('requete')} ») : vérifier le fichier, corriger la légende ou l'image")
    return m


def controler(ed, genre="jour"):
    """Liste des manques d'un contenu (vide si tout va bien)."""
    m = []
    brut = json.dumps(ed, ensure_ascii=False).lower()
    for mention in MENTIONS_INTERDITES:
        if mention in brut:
            m.append(f"mention « {mention} » interdite : écrire le calcul simplement (« soit environ… »)")
    if genre == "jour":
        m += controler_jour(ed) + controler_quiz(ed)
    elif genre == "ia":
        m += controler_ia(ed) + controler_quiz(ed)
    m += controler_images(ed, genre)
    m += controler_visuels(ed, genre)
    return m


def alertes(ed, genre):
    """Remarques non bloquantes."""
    a = []
    if genre == "jour":
        for r in ed.get("rubriques", []):
            if r["etiquette"] in FINANCE and "courbe" not in {b["type"] for b in tous_blocs(r["blocs"])}:
                a.append(f"{r['etiquette']} sans courbe")
    else:
        types = {b["type"] for b, _ in visuels_de(json.loads(json.dumps(ed)), genre)}
        if len(types) < MIN_TYPES_JOUR:
            a.append(f"visuels : {len(types)} type(s) différent(s), {MIN_TYPES_JOUR} conseillés")
    return a


# ---------------------------------------------------------------- texte brut pour l'audit

CHAMPS_VISUEL = {"titre", "legende", "nom", "texte", "detail", "valeur", "unite", "colonnes", "quadrants", "entete"}


def textes_visuel(o, cle=None):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ("sources", "type", "id", "de", "vers", "date", "src", "src_large", "lien", "valeurs"):
                yield from textes_visuel(v, k)
    elif isinstance(o, list):
        for v in o:
            yield from textes_visuel(v, cle)
    elif isinstance(o, str) and cle in CHAMPS_VISUEL:
        yield o


def texte(ed):
    """Texte brut d'un contenu (jour, semaine ou IA), pour l'audit sans-trace-ia."""
    lignes = []
    if ed.get("une"):
        lignes += [ed["une"].get("titre", ""), ed["une"].get("texte", ""),
                   (ed["une"].get("image") or {}).get("legende", "")]
    for r in ed.get("rubriques", []) + ed.get("sujets", []):
        couv = r.get("couverture") or {}
        lignes += [r["titre"], r.get("chapo", ""), r.get("pourquoi", "")] + list(r.get("faits") or [])
        lignes.append(r.get("limites", ""))
        lignes += list(textes_visuel(couv)) if couv.get("type") in VISUELS else [couv.get("legende", "")]
        for b in tous_blocs(r["blocs"]):
            t = b["type"]
            if t in ("p", "sous_titre"):
                lignes.append(b.get("texte", ""))
            elif t == "liste":
                lignes += [i for i in b.get("items", []) if isinstance(i, str)]
            elif t == "etapes":
                lignes += [b.get("titre", "")] + [f"{p.get('titre', '')}. {p.get('detail', '')}" for p in b.get("pas", [])]
            elif t == "suite":
                lignes.append(b.get("titre", ""))
            elif t == "chiffre":
                lignes.append(f"{b.get('valeur', '')} {b.get('texte', '')}")
            elif t == "image":
                lignes.append(b.get("legende", ""))
            elif t == "duo":
                lignes += [e.get("legende", "") for e in b.get("elements", [])]
            elif t in VISUELS:
                lignes += list(textes_visuel(b))
        lignes.append(r.get("note_sources", ""))
    for br in ed.get("breves", []):
        lignes += br["items"]
    for x in ed.get("quiz", []):
        lignes += [x.get("question", ""), x.get("explication", "")] + x.get("choix", [])
    return "\n\n".join(x for x in lignes if x)


# ---------------------------------------------------------------- ligne de commande

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("genre", nargs="?", choices=list(GENRES), default="jour")
    a.add_argument("editions", nargs="+")
    a.add_argument("--pousser", action="store_true")
    a.add_argument("--texte", action="store_true", help="écrit le .txt à côté du JSON, contrôle et s'arrête")
    a.add_argument("--forcer", action="store_true",
                   help="publie malgré les manques restants, sans attendre (image ou longueur après deux essais)")
    a.add_argument("--site", help="dossier de construction (défaut : _site/ à la racine du dépôt)")
    a.add_argument("--distant", help="dépôt git cible au lieu d'origin (tests)")
    x = a.parse_args()
    manques = {}
    for chemin in x.editions:
        ed = json.load(open(chemin, encoding="utf-8"))
        m = controler(ed, x.genre)
        if m:
            manques[chemin] = m
        for remarque in alertes(ed, x.genre):
            print(f"ALERTE ({os.path.basename(chemin)}) : {remarque}")
    for chemin, m in manques.items():
        print(f"MANQUES dans {os.path.basename(chemin)} :\n" + "\n".join(f"  - {l}" for l in m))
    if x.texte:
        for chemin in x.editions:
            sortie = os.path.splitext(chemin)[0] + ".txt"
            open(sortie, "w", encoding="utf-8").write(texte(json.load(open(chemin, encoding="utf-8"))))
            print(sortie)
        sys.exit()
    if manques and not x.forcer:
        erreur("édition incomplète : compléter le JSON (voir MANQUES ci-dessus) et relancer")
    for essai in range(3):
        site, date, base = construire(x.editions, x.genre, reprendre=x.pousser, site=x.site, depot=x.distant)
        if not x.pousser:
            break
        if pousser(site, date, x.genre, base, x.distant):
            print(f"Publié sur la branche pages : {x.genre} du {date}")
            break
        print("  la branche pages a changé pendant la construction, nouvel essai")
        time.sleep(5)
    else:
        erreur("publication refusée trois fois")
