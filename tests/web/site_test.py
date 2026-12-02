"""Construit un site de test pour l'app web et le sert en local.

Code de l'app : copié depuis la racine du dépôt (toujours la version de travail).
Contenus : ceux d'un site déjà construit par outils/publier.py (option --contenus, dossiers fr/ et pt/),
sinon les exemples de natif/Controle/exemples/ (jour, semaine, IA ; sans_ia : sans fr/ia/ia.json, comme avant
la première édition IA, et avec un bloc "schema" retiré du contrat dans l'édition du jour, qui doit être ignoré).

Pour que le test ne dépende pas d'internet :
- chaque PNG cité (src, src_large) absent du disque est remplacé par une image factice aux bonnes dimensions ;
- chaque image externe sans copie locale (url https seule) est remplacée par une image factice locale.
"""

from __future__ import annotations

import copy
import functools
import http.server
import json
import shutil
import threading
from pathlib import Path

from PIL import Image, ImageDraw

DEPOT = Path(__file__).resolve().parents[2]
EXEMPLES = DEPOT / "natif" / "Controle" / "exemples"
FICHIERS_APP = [
    "index.html", "app.js", "edition.js", "rendu.js", "suivi.js", "textes.js", "globe.js", "sw.js",
    "styles.css", "manifest.webmanifest", "manifest-pt.webmanifest",
]
DOSSIERS_APP = ["fonts", "icons", "geo"]
CHEMINS = {"jour": ("edition", "edition.json"), "semaine": ("hebdo", "hebdo.json"), "ia": ("ia", "ia.json")}


def chemin_contenu(profil: str, vue: str) -> str:
    dossier, fichier = CHEMINS[vue]
    return f"{profil}/{dossier}/{fichier}"


def _png(chemin: Path, largeur: int, hauteur: int) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (largeur, hauteur), (243, 242, 239))
    d = ImageDraw.Draw(img)
    d.rectangle([largeur // 10, hauteur // 3, largeur * 7 // 10, hauteur * 2 // 3], fill=(107, 29, 42))
    img.save(chemin, "PNG" if chemin.suffix.lower() == ".png" else "JPEG")


def _completer_images(site: Path, donnees: dict, profil: str) -> dict:
    """Crée les images manquantes et rend locales les images externes. Renvoie les données modifiées."""
    donnees = copy.deepcopy(donnees)
    compteur = [0]

    def visiter(n):
        if isinstance(n, list):
            for x in n:
                visiter(x)
            return
        if not isinstance(n, dict):
            return
        for cle, largeur, ratio in (("src", 1050, n.get("ratio_tel") or n.get("ratio") or 0.6),
                                    ("src_large", 1360, n.get("ratio") or 0.6)):
            src = n.get(cle)
            if isinstance(src, str) and not src.startswith("http") and not (site / src).exists():
                _png(site / src, largeur, round(largeur * ratio))
        url = n.get("url")
        if isinstance(url, str) and url.startswith("http") and not n.get("src"):
            compteur[0] += 1
            local = f"{profil}/externe/image-{compteur[0]}.png"
            _png(site / local, 800, 500)
            n["url"] = local
        for cle, x in n.items():
            if cle not in ("sources", "credit"):
                visiter(x)

    visiter(donnees)
    return donnees


def construire(dest: Path, contenus: Path | None = None, sans_ia: bool = False) -> dict:
    """Construit le site dans dest. Renvoie {chemin relatif du JSON: données publiées}."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for f in FICHIERS_APP:
        shutil.copy2(DEPOT / f, dest / f)
    for d in DOSSIERS_APP:
        shutil.copytree(DEPOT / d, dest / d)

    brut: dict[str, dict] = {}
    if contenus:
        for profil in ("fr", "pt"):
            if (contenus / profil).is_dir():
                shutil.copytree(contenus / profil, dest / profil)
        for profil in ("fr", "pt"):
            for vue in CHEMINS:
                p = dest / chemin_contenu(profil, vue)
                if p.exists():
                    brut[chemin_contenu(profil, vue)] = json.loads(p.read_text(encoding="utf-8"))
    else:
        jour = json.loads((EXEMPLES / "jour-fr.json").read_text(encoding="utf-8"))
        semaine = json.loads((EXEMPLES / "semaine-fr.json").read_text(encoding="utf-8"))
        ia = json.loads((EXEMPLES / "ia-fr.json").read_text(encoding="utf-8"))
        # Même date que l'édition du jour : vérifie que quiz et lectures ne se mélangent pas.
        ia["date"] = jour["date"]
        brut[chemin_contenu("fr", "jour")] = jour
        brut[chemin_contenu("fr", "semaine")] = semaine
        if sans_ia:
            jour = copy.deepcopy(jour)
            jour["rubriques"][0]["blocs"].append({"type": "schema", "titre": "Ancien schéma", "src": "fr/visuels/schema.png",
                                                  "ratio": 0.6, "etapes": [{"boite": "A"}, {"fleche": "vers"}]})
            brut[chemin_contenu("fr", "jour")] = jour
        else:
            brut[chemin_contenu("fr", "ia")] = ia
        brut[chemin_contenu("pt", "jour")] = {**jour, "langue": "pt"}
        brut[chemin_contenu("pt", "semaine")] = {**semaine, "langue": "pt"}

    publies = {}
    for rel, d in brut.items():
        profil = rel.split("/")[0]
        d = _completer_images(dest, d, profil)
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        (dest / rel).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        publies[rel] = d
    return publies


class _Silencieux(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


class _Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # requêtes abandonnées par le navigateur (images différées, rechargements) : sans intérêt


def servir(dossier: Path):
    """Sert le dossier sur 127.0.0.1, port libre. Renvoie (serveur, adresse de base)."""
    gestionnaire = functools.partial(_Silencieux, directory=str(dossier))
    serveur = _Serveur(("127.0.0.1", 0), gestionnaire)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    return serveur, f"http://127.0.0.1:{serveur.server_address[1]}/"
