#!/usr/bin/env python3
"""Veille : lit les flux de consignes/veille.txt, garde les articles récents non traités, récupère leur texte
intégral et sort une liste compacte groupée par rubrique.

Le shell des tâches planifiées n'atteint que GitHub : la veille tourne dans GitHub Actions
(.github/workflows/veille.yml) juste avant chaque tâche, et sa sortie est publiée sur la branche `veille` :
- veille.txt + liens.json                tous les jours (30 dernières heures, section [jour] des flux)
- ia.txt + liens-ia.json                 le samedi (7 jours, section [ia] des flux)
- semaine.txt + liens-semaine.json       le dimanche (7 jours, section [jour])
- textes/<id>.txt                        texte intégral de chaque article listé (robots.txt respecté)
La tâche récupère la branche dans le dossier veille/ et lit tout avec les commandes ci-dessous, sans WebFetch.

Commandes de la tâche (genre : rien pour le jour, --ia, --semaine) :
  veille.py lien [--ia|--semaine] 12 31        adresse et fichier texte des articles 12 et 31
  veille.py texte [--ia|--semaine] 12 31       début des articles 12 et 31 (800 mots ; --complet pour tout,
                                               --mots N pour une autre limite) : économise les jetons
  veille.py extrait FICHIER [--mots N]         début d'un texte lu (lectures/…, 1 500 mots par défaut) ;
                                               --cherche "mot" pour les seuls paragraphes qui le contiennent
  veille.py demander URL [URL...]              lecture par GitHub Actions d'une page que WebFetch n'atteint pas
                                               (source primaire, PDF, CSV) : textes dans lectures/, 2 à 5 min
  veille.py images "requête" ["requête"...]    images libres de Wikimedia Commons cherchées et téléchargées par
                                               GitHub Actions : fichiers dans lectures/images/, crédits dans
                                               lectures/images.json, 2 à 5 min (une requête : « Morowali nickel »
                                               ou un nom de fichier exact « File:Banco Central do Brasil.jpg »)
  veille.py relancer                           relance la veille par GitHub Actions et attend la nouvelle
                                               branche veille (10 min au plus) : quand elle a plus de 20 heures
Commandes de GitHub Actions :
  veille.py [--ia] [--heures 30] [--max 5] [--textes DOSSIER] [--liens F]   liste (et textes) sur la sortie
  veille.py lire demandes.txt --sortie DOSSIER                                textes et images demandés
Ligne de liste : "[n] titre | source | JJ/MM HHhMM | 1 240 mots" (ou la raison de l'absence de texte).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import email.utils
import hashlib
import html
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "outils"))
from historique import deja_traite, mots, sujets_recents  # noqa: E402

VEILLE = os.path.join(RACINE, "veille")
LECTURES = os.path.join(RACINE, "lectures")
AGENT_NOM = "ActualitesVeille"
AGENT = f"Mozilla/5.0 (compatible; {AGENT_NOM}/2.0; +https://github.com/adrienrochestudio/actualites)"
PARIS = ZoneInfo("Europe/Paris")
DELAI = 2.0            # secondes entre deux pages d'un même site (plus si robots.txt demande davantage)
DELAI_MAX = 10.0
MAX_TEXTE = 20_000     # caractères gardés par article de veille
MAX_LECTURE = 150_000  # caractères gardés par page demandée (rapports, PDF)
MAX_OCTETS = 30_000_000
# Sites dont les conditions interdisent la lecture automatique, même quand robots.txt la laisse passer.
NE_PAS_LIRE = {"www.lemonde.fr": "lecture automatique interdite par le site"}
FICHIERS = {"jour": ("liens.json", "veille.txt"), "ia": ("liens-ia.json", "ia.txt"),
            "semaine": ("liens-semaine.json", "semaine.txt")}

FILTRES = {
    "ia": re.compile(r"\b(ia|ai|a\.i\.|intelligence artificielle|artificial intelligence|machine learning|llms?|gpt|"
                     r"chatgpt|openai|anthropic|claude|gemini|mistral|deepseek|qwen|llama|copilot|nvidia|gpus?|puces?|"
                     r"chips?|semiconduct\w*|data ?cent(?:er|re)s?|centres? de données|datacenters?|tsmc|hbm|neural|"
                     r"genai|générati\w+|generative|agents?|robot\w*|automati\w+|algorithm\w*|deepfakes?|synthetic)\b",
                     re.I),
    "energie": re.compile(r"\b(energy|energie|énergie|power consumption|electricity|électricité|carbon|carbone|"
                          r"emissions?|émissions?|water|eau|footprint|empreinte|sustainab\w*|durab\w*|climate|climat|"
                          r"life.?cycle|lca|e-?waste|cooling|data ?cent(?:er|re)s?|watts?|joules?)\b", re.I),
    "travail": re.compile(r"\b(labou?r|jobs?|employment|emploi|workers?|travail|wages?|salaires?|productivity|"
                          r"productivité|occupations?|métiers?|automation|unions?|syndicats?|contracts?|contrats?)\b",
                          re.I),
}


# ---------- flux ----------

def sources(liste="jour", rubrique=None):
    """(rubrique, nom, url, options) de la section [liste] de consignes/veille.txt."""
    section = None
    for l in open(os.path.join(RACINE, "consignes", "veille.txt"), encoding="utf-8"):
        l = l.strip()
        if not l or l.startswith("#"):
            continue
        m = re.fullmatch(r"\[(\w+)\]", l)
        if m:
            section = m.group(1)
            continue
        if section != liste:
            continue
        rub, nom, url, *opt = [c.strip() for c in l.split("|")]
        if rubrique is None or rub.lower() == rubrique.lower():
            yield rub, nom, url, set(",".join(opt).replace("filtre:", "").replace(" ", "").split(",")) - {""}


def lire_date(texte):
    if not texte:
        return None
    texte = texte.strip()
    try:
        d = email.utils.parsedate_to_datetime(texte)
    except (TypeError, ValueError, IndexError):
        try:
            d = dt.datetime.fromisoformat(texte.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def nettoyer_url(url):
    url = url.strip()
    if "*https://" in url:  # redirection de flux (Folha : redir.folha.com.br/...*https://www1...)
        url = url.split("*", 1)[1]
    p = urllib.parse.urlsplit(url)
    garder = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.startswith(("utm_", "xtor", "at_"))]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(garder), ""))


def articles_xml(brut):
    """(titre, lien, date) pour RSS 2.0, RSS 1.0 (RDF) et Atom, sans dépendre des espaces de noms."""
    racine = ET.fromstring(brut)
    for el in racine.iter():
        if el.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        champs = {}
        for c in el:
            nom = c.tag.rsplit("}", 1)[-1]
            if nom == "link" and c.get("href") and c.get("rel", "alternate") == "alternate":
                champs.setdefault("link", c.get("href"))
            elif c.text and nom not in champs:
                champs[nom] = c.text
        titre = html.unescape(re.sub(r"<[^>]+>", "", champs.get("title", ""))).strip()
        date = lire_date(champs.get("pubDate") or champs.get("published") or champs.get("updated") or champs.get("date"))
        if titre and champs.get("link"):
            yield titre, champs["link"].strip(), date


def articles_tolerant(brut):
    """Flux mal formé : lecture des <item> et <entry> à l'expression régulière."""
    t = brut.decode("utf-8", "replace")
    for bloc in re.findall(r"<(?:item|entry)\b.*?</(?:item|entry)>", t, re.S):
        def champ(nom):
            m = re.search(rf"<{nom}\b[^>]*>(.*?)</{nom}>", bloc, re.S)
            return html.unescape(re.sub(r"<!\[CDATA\[|\]\]>|<[^>]+>", "", m.group(1))).strip() if m else ""
        lien = champ("link") or (re.search(r'<link[^>]+href="([^"]+)"', bloc) or [None, ""])[1]
        titre = champ("title")
        if titre and lien:
            yield titre, lien, lire_date(champ("pubDate") or champ("published") or champ("updated") or champ("dc:date"))


def articles_page(brut, url):
    """Page sans flux (option page) : liens vers les articles de la rubrique, dans l'ordre de la page."""
    t = brut.decode("utf-8", "replace")
    base = urllib.parse.urlsplit(url)
    prefixe = base.path.rstrip("/") + "/"
    vus = {}
    for href, contenu in re.findall(r'<a[^>]+href="([^"#?]+)"[^>]*>(.*?)</a>', t, re.S):
        absolu = urllib.parse.urljoin(url, href)
        p = urllib.parse.urlsplit(absolu)
        if p.netloc != base.netloc or not p.path.startswith(prefixe) or "/" in p.path[len(prefixe):].strip("/"):
            continue
        titre = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", contenu))).strip()
        if len(titre) >= 25 and len(titre) > len(vus.get(absolu, "")):
            vus[absolu] = titre
    for lien, titre in vus.items():
        yield titre[:160], lien, None


def telecharger(url, limite=MAX_OCTETS, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Language": "fr,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as rep:
        return rep.read(limite + 1)[:limite], rep.headers.get("Content-Type", ""), rep.geturl()


def lire_flux(source):
    rub, nom, url, opts = source
    try:
        brut, _, _ = telecharger(url, limite=8_000_000, timeout=20)
        if "page" in opts:
            arts = list(articles_page(brut, url))
        else:
            try:
                arts = list(articles_xml(brut))
            except ET.ParseError:
                try:
                    arts = list(articles_xml(re.sub(rb"&(?!#?\w+;)", b"&amp;", brut)))
                except ET.ParseError:
                    arts = list(articles_tolerant(brut))
        filtres = [FILTRES[o] for o in opts if o in FILTRES]
        if filtres:
            arts = [a for a in arts if any(f.search(a[0]) for f in filtres)]
        return source, arts, None if arts or "page" not in opts else "aucun lien"
    except Exception as exc:  # réseau, statut, XML invalide : le flux est signalé, la veille continue
        return source, [], exc.__class__.__name__ + (f" {exc.code}" if hasattr(exc, "code") else "")


# ---------- texte intégral ----------

def ident(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def extraire(brut, ctype, url):
    """(titre, date AAAA-MM-JJ, texte) d'une page HTML, d'un PDF ou d'un fichier texte."""
    if "pdf" in ctype or brut[:5] == b"%PDF-":
        from pypdf import PdfReader
        lecteur = PdfReader(io.BytesIO(brut))
        pages = [p.extract_text() or "" for p in lecteur.pages[:80]]
        meta = lecteur.metadata or {}
        return (meta.get("/Title") or "").strip(), "", "\n\n".join(pages)
    if not re.search(r"html|xml", ctype) and ctype:
        return "", "", brut.decode("utf-8", "replace")
    page = brut.decode("utf-8", "replace")
    try:
        import trafilatura
        d = trafilatura.bare_extraction(page, url=url, with_metadata=True, include_comments=False,
                                        include_tables=True, favor_precision=True, as_dict=True) or {}
        return d.get("title") or "", (d.get("date") or "")[:10], d.get("text") or ""
    except ImportError:  # repli sans trafilatura : les paragraphes
        titre = re.search(r"<title[^>]*>(.*?)</title>", page, re.S)
        paras = [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in re.findall(r"<p\b[^>]*>(.*?)</p>", page, re.S)]
        return (html.unescape(titre.group(1)).strip() if titre else ""), "", "\n\n".join(p for p in paras if len(p) > 40)


class Lecteur:
    """Lit des pages en respectant robots.txt et un délai par site ; s'arrête à la fin du budget."""

    def __init__(self, dossier, budget, max_texte=MAX_TEXTE):
        self.dossier, self.max_texte = dossier, max_texte
        self.fin = time.monotonic() + budget
        self.robots, self.verrou = {}, threading.Lock()
        os.makedirs(os.path.join(dossier, "textes"), exist_ok=True)

    def regles(self, url):
        p = urllib.parse.urlsplit(url)
        hote = f"{p.scheme}://{p.netloc}"
        with self.verrou:
            if hote in self.robots:
                return self.robots[hote]
        rp = urllib.robotparser.RobotFileParser()
        try:
            brut, _, _ = telecharger(hote + "/robots.txt", limite=500_000, timeout=10)
            rp.parse(brut.decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError as e:
            rp.parse([] if e.code >= 404 or e.code < 400 else ["User-agent: *", "Disallow: /"])
        except Exception:
            rp.parse([])  # robots.txt injoignable : pas de règle connue
        with self.verrou:
            self.robots[hote] = rp
        return rp

    def lire(self, url, titre="", source=""):
        """Écrit textes/<id>.txt ; renvoie {"fichier", "mots", "date", "titre"} ou {"raison"}."""
        chemin = os.path.join(self.dossier, "textes", ident(url) + ".txt")
        if os.path.isfile(chemin):
            entete = open(chemin, encoding="utf-8").read(2000)
            m = re.search(r"^Mots : (\d+)", entete, re.M)
            return {"fichier": "textes/" + os.path.basename(chemin), "mots": int(m.group(1)) if m else 0}
        if time.monotonic() > self.fin:
            return {"raison": "budget de temps épuisé"}
        if urllib.parse.urlsplit(url).netloc in NE_PAS_LIRE:
            return {"raison": NE_PAS_LIRE[urllib.parse.urlsplit(url).netloc]}
        rp = self.regles(url)
        if not rp.can_fetch(AGENT_NOM, url):
            return {"raison": "robots.txt"}
        try:
            brut, ctype, finale = telecharger(url)
            t_titre, t_date, texte = extraire(brut, ctype.lower(), finale)
        except Exception as exc:
            return {"raison": exc.__class__.__name__ + (f" {exc.code}" if hasattr(exc, "code") else "")}
        texte = re.sub(r"\n{3,}", "\n\n", texte or "").strip()
        n = len(texte.split())
        if n < 40:
            return {"raison": "pas de texte lisible"}
        if len(texte) > self.max_texte:
            texte = texte[:self.max_texte].rsplit(" ", 1)[0] + "\n[texte coupé]"
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(f"Titre : {titre or t_titre}\nSource : {source}\nAdresse : {url}\nDate : {t_date}\n"
                    f"Mots : {n}\n---\n{texte}\n")
        return {"fichier": "textes/" + os.path.basename(chemin), "mots": n, "date": t_date, "titre": t_titre}

    def delai(self, url):
        rp = self.regles(url)
        d = rp.crawl_delay(AGENT_NOM) if hasattr(rp, "crawl_delay") else None
        return min(DELAI_MAX, max(DELAI, float(d or 0)))

    def lire_tout(self, demandes):
        """demandes : [(cle, url, titre, source)]. Un fil par site, un délai entre deux pages d'un même site."""
        par_site, res = {}, {}
        for d in demandes:
            par_site.setdefault(urllib.parse.urlsplit(d[1]).netloc, []).append(d)

        def site(liste):
            for i, (cle, url, titre, source) in enumerate(liste):
                if i:
                    time.sleep(self.delai(url))
                res[cle] = self.lire(url, titre, source)

        with cf.ThreadPoolExecutor(8) as pool:
            list(pool.map(site, par_site.values()))
        return res


# ---------- liste ----------

def veille(x):
    genre = "ia" if x.ia else "jour"
    depuis = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=x.heures)
    sujets = sujets_recents(("ia.txt",) if x.ia else ("quotidien.txt", "hebdo.txt"))
    with cf.ThreadPoolExecutor(12) as pool:
        resultats = list(pool.map(lire_flux, list(sources(genre, x.rubrique))))
    retenus, echecs, ecartes, vus = [], [], 0, []
    for (rub, nom, _, opts), arts, err in resultats:
        if err:
            echecs.append(f"{nom} ({err})")
            continue
        n = 0
        for titre, lien, date in sorted(arts, key=lambda t: t[2] or depuis, reverse=True):
            if n >= (12 if "page" in opts else x.max) or (date and date < depuis):
                continue
            m = mots(titre)
            if any(len(m & v) >= max(3, len(m) * 0.7) for v in vus):  # même info dans un autre flux
                continue
            if deja_traite(titre, sujets, seuil=0.6):
                ecartes += 1
                continue
            vus.append(m)
            retenus.append({"rub": rub, "source": nom, "titre": titre, "url": nettoyer_url(lien), "date": date,
                            "page": "page" in opts})
            n += 1
    textes = {}
    if x.textes:
        lecteur = Lecteur(x.textes, x.budget)
        textes = lecteur.lire_tout([(i, a["url"], "" if a["page"] else a["titre"], a["source"])
                                    for i, a in enumerate(retenus)])
    liens, par_rubrique = {}, {}
    for i, a in enumerate(retenus):
        t = textes.get(i, {})
        if a["page"]:  # date connue seulement par la page elle-même
            d = lire_date(t.get("date") or "")
            if not d or d < depuis - dt.timedelta(days=1):  # date de page au jour près
                continue
            a["date"], a["titre"] = d, t.get("titre") or a["titre"]
        num = str(len(liens) + 1)
        liens[num] = {"url": a["url"], "texte": t.get("fichier", ""), "mots": t.get("mots", 0)}
        quand = a["date"].astimezone(PARIS).strftime("%d/%m %Hh%M") if a["date"] else "?"
        etat = (f"{t['mots']:,} mots".replace(",", " ") if t.get("fichier")
                else f"sans texte ({t['raison']})" if t.get("raison") else "")
        par_rubrique.setdefault(a["rub"], []).append(
            f"[{num}] {a['titre'][:140]} | {a['source']} | {quand}" + (f" | {etat}" if etat else ""))
    json.dump(liens, open(x.liens, "w", encoding="utf-8"), ensure_ascii=False)
    avec = sum(1 for v in liens.values() if v["texte"])
    print(f"Veille {'IA ' if x.ia else ''}du {dt.datetime.now(PARIS).strftime('%d/%m/%Y %Hh%M')} (heure de Paris), "
          f"{x.heures} dernières heures")
    for rub, lignes in par_rubrique.items():
        print(f"\n## {rub}")
        print("\n".join(lignes))
    print(f"\n{len(liens)} articles, {avec} avec texte intégral, {ecartes} écarté(s) car déjà traités"
          + (f" ; flux en échec : {', '.join(echecs)}" if echecs else ""))


# ---------- commandes de la tâche ----------

def genre_et_nums(args):
    genre = "ia" if "--ia" in args else "semaine" if "--semaine" in args else "jour"
    return genre, [a for a in args if not a.startswith("--")]


def charger_liens(genre):
    chemin = os.path.join(VEILLE, FICHIERS[genre][0])
    if not os.path.isfile(chemin):
        sys.exit(f"{chemin} absent : récupérer d'abord la branche veille dans le dossier veille/")
    return json.load(open(chemin, encoding="utf-8"))


def lien(args):
    genre, nums = genre_et_nums(args)
    liens = charger_liens(genre)
    for n in nums:
        v = liens.get(n)
        if v is None:
            print(f"[{n}] numéro inconnu")
        elif isinstance(v, str):
            print(f"[{n}] {v}")
        else:
            print(f"[{n}] {v['url']}" + (f"  texte : veille/{v['texte']} ({v['mots']} mots)" if v.get("texte") else
                                         "  pas de texte intégral"))


def limite_mots(args, defaut):
    """--complet : pas de limite ; --mots N : N mots ; sinon `defaut`. Rend (limite, arguments restants)."""
    if "--complet" in args:
        return None, [a for a in args if a != "--complet"]
    if "--mots" in args:
        i = args.index("--mots")
        return int(args[i + 1]), args[:i] + args[i + 2:]
    return defaut, args


def couper(contenu, limite):
    mots_ = contenu.split()
    if limite is None or len(mots_) <= limite:
        return contenu
    # Coupe au mot près mais garde les retours à la ligne du début.
    garde, n = [], 0
    for ligne in contenu.splitlines():
        m = len(ligne.split())
        if n + m > limite:
            garde.append(" ".join(ligne.split()[: max(0, limite - n)]))
            break
        garde.append(ligne)
        n += m
    return "\n".join(garde) + f"\n[… {len(mots_) - limite} mots de plus : --complet, ou extrait --cherche]"


def texte(args):
    limite, args = limite_mots(args, 800)
    genre, nums = genre_et_nums(args)
    liens = charger_liens(genre)
    for n in nums:
        v = liens.get(n)
        if isinstance(v, dict) and v.get("texte"):
            print(f"===== [{n}] =====")
            print(couper(open(os.path.join(VEILLE, v["texte"]), encoding="utf-8").read(), limite))
        else:
            print(f"===== [{n}] pas de texte intégral : {v['url'] if isinstance(v, dict) else v} =====")


def extrait(args):
    """Début d'un texte lu par `demander` (rapports, PDF de 50 000 mots) ou paragraphes qui contiennent un mot."""
    limite, args = limite_mots(args, 1500)
    cherche = None
    if "--cherche" in args:
        i = args.index("--cherche")
        cherche, args = args[i + 1].lower(), args[:i] + args[i + 2:]
    for chemin in args:
        contenu = open(chemin if os.path.isabs(chemin) else os.path.join(RACINE, chemin), encoding="utf-8").read()
        print(f"===== {chemin} ({len(contenu.split())} mots) =====")
        if cherche:
            paras = [p for p in re.split(r"\n\s*\n", contenu) if cherche in p.lower()]
            print(couper("\n\n".join(paras) or "(aucun paragraphe)", limite))
        else:
            print(couper(contenu, limite))


def git(*a, check=True, entree=None):
    return subprocess.run(["git", *a], cwd=RACINE, check=check, capture_output=True, text=True, input=entree)


def pousser_demande(branche, lignes, message):
    """Commit au-dessus de main (pour que le workflow existe) avec demandes.txt, poussé sur `branche`.
    Rend le numéro de la demande, recopié en tête de la réponse."""
    num = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S") + "-" + ident(" ".join(lignes))[:6]
    git("fetch", "-q", "origin", "main")
    base = git("rev-parse", "FETCH_HEAD").stdout.strip()
    blob = git("hash-object", "-w", "--stdin", entree=f"# {num}\n" + "\n".join(lignes) + "\n").stdout.strip()
    index = os.path.join(RACINE, ".git-index-demande")
    env = dict(os.environ, GIT_INDEX_FILE=index)
    try:
        subprocess.run(["git", "read-tree", base], cwd=RACINE, env=env, check=True)
        subprocess.run(["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},demandes.txt"],
                       cwd=RACINE, env=env, check=True)
        arbre = subprocess.run(["git", "write-tree"], cwd=RACINE, env=env, check=True,
                               capture_output=True, text=True).stdout.strip()
    finally:
        if os.path.exists(index):
            os.remove(index)
    commit = git("-c", "user.name=Actualités", "-c", "user.email=actualites@users.noreply.github.com",
                 "commit-tree", arbre, "-p", base, "-m", f"{message} {num}").stdout.strip()
    git("push", "-q", "-f", "origin", f"{commit}:refs/heads/{branche}")
    return num


def demander(urls, images=()):
    """Pousse une demande sur la branche lecture-demande, attend la réponse de GitHub Actions sur la branche
    lectures et l'écrit dans lectures/ (textes, images/ et images.json)."""
    urls = [u for u in urls if u.startswith("https://")][:10]
    images = [q.strip() for q in images if q.strip()][:MAX_REQUETES_IMAGES]
    if not urls and not images:
        sys.exit("aucune adresse https ni requête d'image")
    num = pousser_demande("lecture-demande", urls + [f"image: {q}" for q in images], "Lecture demandée")
    print(f"demande {num} envoyée ({len(urls)} adresse(s), {len(images)} image(s)), attente de GitHub Actions…",
          flush=True)
    for _ in range(26):  # environ 6 minutes
        time.sleep(15)
        if git("fetch", "-q", "origin", "lectures", check=False).returncode:
            continue
        if git("show", "FETCH_HEAD:demande.txt", check=False).stdout.split("\n", 1)[0] != f"# {num}":
            continue
        os.makedirs(LECTURES, exist_ok=True)
        # images.json des demandes précédentes : gardé et fusionné (publier.py y lit les crédits).
        chemin_images = os.path.join(LECTURES, "images.json")
        avant = json.load(open(chemin_images, encoding="utf-8")) if os.path.isfile(chemin_images) else []
        archive = subprocess.run(["git", "archive", "FETCH_HEAD"], cwd=RACINE, check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", LECTURES], input=archive, check=True)
        if avant:
            nouvelles = json.load(open(chemin_images, encoding="utf-8")) if os.path.isfile(chemin_images) else []
            vus = {x["fichier"] for x in nouvelles}
            with open(chemin_images, "w", encoding="utf-8") as f:
                json.dump(nouvelles + [x for x in avant if x["fichier"] not in vus], f, ensure_ascii=False, indent=1)
        print(open(os.path.join(LECTURES, "index.txt"), encoding="utf-8").read())
        return
    sys.exit("pas de réponse de GitHub Actions après 6 minutes : continuer sans ces pages")


def relancer():
    """Relance la veille du jour par GitHub Actions (branche veille-demande) et attend la nouvelle branche veille."""
    git("fetch", "-q", "origin", "veille", check=False)
    avant = git("rev-parse", "FETCH_HEAD", check=False).stdout.strip()
    num = pousser_demande("veille-demande", ["veille"], "Veille demandée")
    print(f"veille {num} demandée, attente de GitHub Actions (10 min au plus)…", flush=True)
    for _ in range(44):  # environ 11 minutes : la lecture des textes prend jusqu'à 8 min
        time.sleep(15)
        if git("fetch", "-q", "origin", "veille", check=False).returncode:
            continue
        if git("rev-parse", "FETCH_HEAD").stdout.strip() != avant:
            print("nouvelle veille publiée : la récupérer (git fetch origin veille, worktree veille/)")
            return
    sys.exit("pas de nouvelle veille après 11 minutes : continuer avec la recherche web")


# ---------- images libres (Wikimedia Commons), côté GitHub Actions ----------

MAX_REQUETES_IMAGES = 12
CANDIDATS_IMAGE = 3
COMMONS = "https://commons.wikimedia.org/w/api.php"
LICENCES_LIBRES = re.compile(r"^(cc[ -]?by|cc[ -]?zero|cc0|public domain|pd|gfdl|attribution|free art|ogl)", re.I)


def _commons(params):
    url = COMMONS + "?" + urllib.parse.urlencode(dict(params, format="json", formatversion=2))
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _image_de_page(requete):
    """Image principale de la page Wikipédia la plus proche de la requête (fr, puis en, puis pt) : le portrait
    d'une personne, le logo d'une organisation, la photo d'un lieu. Rend (« File:… », titre de la page) ou None."""
    for langue in ("fr", "en", "pt"):
        url = f"https://{langue}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "generator": "search", "gsrsearch": requete, "gsrlimit": 1, "prop": "pageimages",
             "piprop": "name", "format": "json", "formatversion": 2})
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=30) as r:
                pages = json.load(r).get("query", {}).get("pages", [])
        except Exception:
            continue
        for p in pages:
            if p.get("pageimage"):
                return "File:" + p["pageimage"].replace("_", " "), f"{langue}.wikipedia : {p.get('title')}"
    return None


def _sans_accents(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _sans_html(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t or ""))).strip()


def chercher_images(requete, dossier, prefixe):
    """Jusqu'à 3 images libres pour une requête (ou un nom de fichier exact), téléchargées en 1100 px de large."""
    origine = {}
    if requete.lower().startswith(("file:", "fichier:")):
        titres = ["File:" + requete.split(":", 1)[1].strip()]
    else:
        titres = []
        page = _image_de_page(requete)
        if page:
            titres.append(page[0])
            origine[page[0]] = page[1]
        res = _commons({"action": "query", "list": "search", "srsearch": requete, "srnamespace": 6, "srlimit": 10})
        titres += [h["title"] for h in res.get("query", {}).get("search", [])
                   if h["title"].lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".svg"))
                   and h["title"] not in titres]
    if not titres:
        return [], "aucun résultat"
    info = _commons({"action": "query", "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1100,
                     "titles": "|".join(titres[:10])})
    pages = {p["title"]: p for p in info.get("query", {}).get("pages", [])}
    sortie = []
    for titre in titres[:10]:
        ii = (pages.get(titre) or {}).get("imageinfo") or []
        if not ii:
            continue
        ii = ii[0]
        meta = ii.get("extmetadata") or {}
        licence = _sans_html((meta.get("LicenseShortName") or {}).get("value"))
        if not LICENCES_LIBRES.match(licence):
            continue
        url = ii.get("thumburl") or ii.get("url")
        ext = os.path.splitext(urllib.parse.urlsplit(url).path)[1].lower()
        ext = ".png" if ext == ".png" else ".jpg"  # les SVG (logos) sont servis en PNG par thumburl
        # Nom unique d'une demande à l'autre (sujet + empreinte du fichier Commons) : deux demandes ne s'écrasent plus.
        sujet = re.sub(r"[^a-z0-9]+", "-", _sans_accents(requete).lower()).strip("-")[:40] or prefixe
        nom = f"{sujet}-{hashlib.sha1(titre.encode()).hexdigest()[:6]}{ext}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                donnees = r.read(MAX_OCTETS)
        except Exception:
            continue
        with open(os.path.join(dossier, nom), "wb") as f:
            f.write(donnees)
        sortie.append({"requete": requete, "fichier": f"lectures/images/{nom}", "titre": titre,
                       "trouvee": origine.get(titre, "recherche Commons"),
                       "page": ii.get("descriptionurl", ""), "auteur": _sans_html((meta.get("Artist") or {}).get("value"))[:120],
                       "licence": licence, "description": _sans_html((meta.get("ImageDescription") or {}).get("value"))[:300],
                       "largeur": ii.get("thumbwidth") or ii.get("width"), "hauteur": ii.get("thumbheight") or ii.get("height")})
        if len(sortie) >= CANDIDATS_IMAGE:
            break
        time.sleep(0.5)
    return sortie, "" if sortie else "aucune image sous licence libre"


def lire_demandes(fichier, sortie):
    """Côté GitHub Actions : lit les adresses de demandes.txt et écrit sortie/textes/ et sortie/index.txt."""
    lignes = open(fichier, encoding="utf-8").read().splitlines()
    entete = lignes[0] if lignes and lignes[0].startswith("#") else "# ?"
    urls = [l.strip() for l in lignes if l.strip().startswith("https://")][:10]
    requetes = [l.split(":", 1)[1].strip() for l in lignes if l.startswith("image:")][:MAX_REQUETES_IMAGES]
    lecteur = Lecteur(sortie, budget=240, max_texte=MAX_LECTURE)
    res = lecteur.lire_tout([(u, u, "", urllib.parse.urlsplit(u).netloc) for u in urls]) if urls else {}
    with open(os.path.join(sortie, "demande.txt"), "w", encoding="utf-8") as f:
        f.write(entete + "\n" + "\n".join(urls) + "\n")
    with open(os.path.join(sortie, "index.txt"), "w", encoding="utf-8") as f:
        for u in urls:
            r = res.get(u, {})
            f.write(f"{u}\n   " + (f"lectures/{r['fichier']} ({r['mots']} mots)" if r.get("fichier")
                                    else f"échec : {r.get('raison', '?')}") + "\n")
        if requetes:
            dossier = os.path.join(sortie, "images")
            os.makedirs(dossier, exist_ok=True)
            toutes = []
            for i, q in enumerate(requetes, 1):
                try:
                    trouvees, raison = chercher_images(q, dossier, f"q{i}")
                except Exception as exc:  # API indisponible : la requête suivante est tentée
                    trouvees, raison = [], f"Commons : {exc.__class__.__name__}"
                toutes += trouvees
                f.write(f"image: {q}\n" + ("".join(f"   {t['fichier']}  {t['largeur']}x{t['hauteur']}  {t['titre']}"
                                                    f"  ({t['licence']}, {t['auteur'][:40]} ; {t['trouvee']})\n"
                                                    for t in trouvees)
                                           or f"   échec : {raison}\n"))
            with open(os.path.join(sortie, "images.json"), "w", encoding="utf-8") as fj:
                json.dump(toutes, fj, ensure_ascii=False, indent=1)
    print(open(os.path.join(sortie, "index.txt"), encoding="utf-8").read())


def main():
    cmd = sys.argv[1:2]
    if cmd == ["lien"]:
        return lien(sys.argv[2:])
    if cmd == ["texte"]:
        return texte(sys.argv[2:])
    if cmd == ["extrait"]:
        return extrait(sys.argv[2:])
    if cmd == ["demander"]:
        return demander(sys.argv[2:])
    if cmd == ["images"]:
        return demander([], sys.argv[2:])
    if cmd == ["relancer"]:
        return relancer()
    if cmd == ["lire"]:
        a = argparse.ArgumentParser()
        a.add_argument("fichier")
        a.add_argument("--sortie", required=True)
        x = a.parse_args(sys.argv[2:])
        return lire_demandes(x.fichier, x.sortie)
    a = argparse.ArgumentParser()
    a.add_argument("--ia", action="store_true", help="flux de la section [ia]")
    a.add_argument("--heures", type=int, default=30)
    a.add_argument("--max", type=int, default=5, help="articles au plus par flux")
    a.add_argument("--rubrique")
    a.add_argument("--liens", default=os.path.join(RACINE, "_veille.json"), help="fichier où écrire les adresses")
    a.add_argument("--textes", help="dossier où écrire textes/ (texte intégral des articles listés)")
    a.add_argument("--budget", type=int, default=480, help="secondes au plus pour lire les textes")
    veille(a.parse_args())


if __name__ == "__main__":
    main()
