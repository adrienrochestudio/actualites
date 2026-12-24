#!/usr/bin/env python3
"""Tests de la chaîne de publication : visuels, contrôles, construction du site, reprise de `pages`.

Usage : python3 outils/tests/test_publication.py [--exporter DOSSIER]
  --exporter DOSSIER : copie aussi le site complet construit (jour, semaine, IA) dans DOSSIER,
                       pour tester l'app web sur des données d'essai.
Aucun réseau : les images d'essai sont locales, le dépôt `pages` est un dépôt nu dans un dossier temporaire.

1. Visuels : chaque type des fixtures est dessiné en tel (1050 px) et large (1360 px) ; les contrôles de
   rendu détectent chevauchement, texte hors cadre, texte trop petit.
2. Contrôles de publier.py : les fixtures passent sans manque ; des fautes connues sont refusées.
3. Construction de _site sans pousser, src et src_large présents, profils.py (préparer, assembler).
4. Dépôt `pages` simulé : jour, semaine et IA publiés ; republier un contenu laisse les autres intacts.
"""
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
OUTILS = os.path.dirname(ICI)
RACINE = os.path.dirname(OUTILS)
FIXTURES = os.path.join(ICI, "fixtures")
sys.path.insert(0, OUTILS)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixtures  # noqa: E402

import publier  # noqa: E402
import visuels  # noqa: E402
from PIL import Image  # noqa: E402
from visuels.commun import CIBLES, LARGE, TEL, T_ETIQUETTE, Toile  # noqa: E402

ECHECS = []


def verifier(condition, message):
    print(("  ok      " if condition else "  ÉCHEC   ") + message)
    if not condition:
        ECHECS.append(message)


def charger(nom):
    return json.load(open(os.path.join(FIXTURES, nom), encoding="utf-8"))


def lancer(*args, attendu=0):
    r = subprocess.run([sys.executable, os.path.join(OUTILS, "publier.py"), *args], capture_output=True, text=True,
                       cwd=RACINE)
    if r.returncode != attendu:
        print(r.stdout[-2000:], r.stderr[-2000:])
    return r


def empreinte(dossier):
    """Empreinte de tous les fichiers d'un dossier (contenu et chemins)."""
    h = hashlib.sha1()
    for d, _, fichiers in sorted(os.walk(dossier)):
        for f in sorted(fichiers):
            chemin = os.path.join(d, f)
            h.update(os.path.relpath(chemin, dossier).encode())
            h.update(open(chemin, "rb").read())
    return h.hexdigest()


def tous_les_visuels():
    vus = {}
    for nom, genre in (("jour-fr.json", "jour"), ("jour-pt.json", "jour"), ("semaine-fr.json", "semaine"),
                       ("ia-fr.json", "ia")):
        ed = charger(nom)
        for b, _ in publier.visuels_de(ed, genre):
            vus.setdefault((b["type"], ed["langue"]), b)
    # L'édition du jour n'a plus que 3 graphiques : les autres types viennent des constructeurs des fixtures.
    for b, langue in fixtures.visuels_essai():
        vus.setdefault((b["type"], langue), b)
    return vus


# ---------------------------------------------------------------- 1. visuels

def test_visuels(dossier):
    print("1. Visuels de données")
    vus = tous_les_visuels()
    types = {t for t, _ in vus}
    verifier(types == set(visuels.TYPES), f"les fixtures couvrent les {len(visuels.TYPES)} types "
                                          f"(manquants : {sorted(set(visuels.TYPES) - types)})")
    for (t, langue), b in sorted(vus.items()):
        try:
            rendus = visuels.dessiner(b, dossier, f"{t}-{langue}", langue)
        except visuels.VisuelIllisible as exc:
            verifier(False, f"{t} ({langue}) : {exc}")
            continue
        for cible in CIBLES:
            im = Image.open(os.path.join(dossier, rendus[cible.nom]["fichier"]))
            ratio = im.height / im.width
            verifier(im.width == cible.px and abs(ratio - rendus[cible.nom]["ratio"]) < 0.002,
                     f"{t} ({langue}) {cible.nom} : {im.width} x {im.height} px")

    # Les contrôles de rendu attrapent bien les défauts.
    t = Toile(TEL)
    t.texte(10, 10, "Premier texte", T_ETIQUETTE)
    t.texte(20, 14, "Second texte", T_ETIQUETTE)
    t.texte(300, 40, "Texte qui déborde du cadre", T_ETIQUETTE)
    t.texte(10, 60, "Trop petit", 10)
    t.terminer(90)
    problemes = " ; ".join(t.controler())
    t.fermer()
    verifier("se chevauchent" in problemes, "contrôle : chevauchement de deux textes détecté")
    verifier("hors du cadre" in problemes, "contrôle : texte hors du cadre détecté")
    verifier("10.0 pt" in problemes, "contrôle : texte sous 12 pt détecté")
    large_tableau = {"type": "tableau", "titre": "6 colonnes", "sources": [],
                     "colonnes": [{"nom": f"C{i}"} for i in range(6)],
                     "lignes": [{"nom": "A", "valeurs": [1] * 6}, {"nom": "B", "valeurs": [2] * 6}, {"nom": "C", "valeurs": [3] * 6}]}
    try:
        visuels.verifier(large_tableau)
        verifier(False, "tableau de 6 colonnes sans colonnes_tel refusé")
    except visuels.VisuelIllisible as exc:
        verifier("colonnes_tel" in str(exc), "tableau de 6 colonnes sans colonnes_tel refusé")
    rendus = visuels.dessiner(dict(large_tableau, colonnes_tel=[0, 1, 2, 3]), dossier, "tableau-6")
    verifier(rendus["tel"]["ratio"] > 0, "tableau de 6 colonnes dessiné avec 4 colonnes sur téléphone")
    deux_accents = {"type": "matrice", "titre": "x", "sources": [], "axes": {"x": {"nom": "X"}, "y": {"nom": "Y"}},
                    "points": [{"nom": "A", "x": 1, "y": 1, "accent": True}, {"nom": "B", "x": 2, "y": 2, "accent": True},
                               {"nom": "C", "x": 3, "y": 1}]}
    try:
        visuels.verifier(deux_accents)
        verifier(False, "matrice à deux accents refusée")
    except visuels.VisuelIllisible:
        verifier(True, "matrice à deux accents refusée")
    for cible in (TEL, LARGE):  # le pas affiché correspond à l'échelle de la cible
        t = Toile(cible)
        verifier(abs(t.mesure("Abc", 14)[1] - Toile(TEL).mesure("Abc", 14)[1]) < 0.5,
                 f"tailles en points affichés identiques en {cible.nom}")
        t.fermer()


# ---------------------------------------------------------------- 2. contrôles éditoriaux

def refuse(ed, genre, morceau):
    """verifier() doit arrêter la publication avec un message qui contient `morceau`."""
    try:
        publier.verifier(copy.deepcopy(ed), genre)
    except SystemExit as exc:
        return morceau in str(exc)
    return False


def test_controles():
    print("2. Contrôles de publier.py")
    jour, pt, semaine, ia = charger("jour-fr.json"), charger("jour-pt.json"), charger("semaine-fr.json"), \
        charger("ia-fr.json")
    for ed, genre, nom in ((jour, "jour", "jour fr"), (pt, "jour", "jour pt"), (semaine, "semaine", "semaine"),
                           (ia, "ia", "IA")):
        m = publier.controler(copy.deepcopy(ed), genre)
        verifier(not m, f"fixture {nom} sans manque" + (f" ({m[:3]})" if m else ""))

    ed = copy.deepcopy(jour)
    ed["quiz"] = ed["quiz"][:4]
    verifier(any("quiz : 4" in x for x in publier.controler(ed, "jour")), "quiz de 4 questions refusé")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["a_retenir"] = "Deux phrases."
    verifier(refuse(ed, "jour", "a_retenir"), "a_retenir refusé")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["blocs"][0]["texte"] += " **gras**"
    verifier(refuse(ed, "jour", "**"), "texte avec ** refusé")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["sources"].append({"titre": "Sans lien"})
    verifier(refuse(ed, "jour", "URL https"), "source sans URL https refusée")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["blocs"].append({"type": "duo", "elements": [{"type": "carte", "ville": "Lagos", "lat": 6.5,
                                                                      "lon": 3.4}, {"url": "https://x.org/a.jpg"}]})
    verifier(refuse(ed, "jour", "duo"), "carte dans un duo refusée")

    def manques_avec(bloc, genre="jour", base=jour):
        ed = copy.deepcopy(base)
        ed["rubriques"][1]["blocs"].append(bloc)
        return " ; ".join(publier.controler(ed, genre))

    courbe = {"type": "courbe", "titre": "Le taux a pris 2 points en 3 mois", "sources": jour["rubriques"][0]["sources"],
              "series": [{"nom": "Taux", "points": [["2026-01", 1], ["2026-02", 2], ["2026-03", 3]]}]}
    verifier("5 points" in manques_avec(courbe), "courbe de 3 points refusée")
    sans_chiffre = dict(courbe, titre="Le taux monte", series=[{"nom": "Taux", "points": [[f"2026-0{i}", i * 1.5]
                                                                                       for i in range(1, 8)]}])
    verifier("chiffre" in manques_avec(sans_chiffre), "titre de visuel sans chiffre refusé")
    long_titre = dict(sans_chiffre, titre="En 2026 " + "le taux monte encore " * 6)
    verifier("caractères" in manques_avec(long_titre), "titre de visuel au-delà de 90 caractères refusé")
    paris = {"type": "carte", "titre": "Paris, à 2 km du lieu", "sources": courbe["sources"],
             "lieux": [{"nom": "Paris", "lat": 48.86, "lon": 2.35}]}
    verifier("capitale" in manques_avec(paris), "carte d'une capitale seule refusée")
    deux_barres = {"type": "barres", "titre": "A fait 2 fois B", "sources": courbe["sources"],
                   "items": [{"nom": "A", "valeur": 2}, {"nom": "B", "valeur": 1}]}
    verifier("référence" in manques_avec(deux_barres), "barres de 2 items sans référence refusées")
    ancien_schema = {"type": "schema", "titre": "D'où viennent les 1,6 %", "sources": courbe["sources"],
                     "noeuds": [{"id": "a", "texte": "A"}, {"id": "b", "texte": "B"}],
                     "liens": [{"de": "a", "vers": "b", "valeur": "1 %"}]}
    ed = copy.deepcopy(jour)
    ed["rubriques"][1]["blocs"].append(ancien_schema)
    verifier(refuse(ed, "jour", "cascade"), "type schema refusé, avec renvoi vers cascade, empile, tableau, matrice")
    # Édition du jour (déc. 2026) : 3 graphiques au plus, de types différents ; une image par rubrique d'actualité ;
    # longueurs plafonnées et paragraphes de 50 mots au plus.
    ed = copy.deepcopy(jour)  # 3 graphiques dans la fixture : 3 de plus en font 6
    ed["rubriques"][4]["blocs"].append(fixtures.v_points())
    ed["rubriques"][6]["blocs"].append(fixtures.v_ecart())
    ed["rubriques"][7]["blocs"].append(fixtures.v_echelle())
    verifier(any("5 au plus" in x for x in publier.controler(ed, "jour")), "6 graphiques dans l'édition du jour refusés")
    ed = copy.deepcopy(jour)
    ed["rubriques"][4]["blocs"] += [fixtures.v_points(), fixtures.v_ecart(), fixtures.v_echelle()]
    verifier(any("par rubrique" in x for x in publier.controler(ed, "jour")), "3 graphiques dans une rubrique refusés")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0].pop("pourquoi")
    ed["rubriques"][0].pop("limites")
    m = publier.controler(ed, "jour")
    verifier(any("pourquoi obligatoire" in x for x in m) and any("limites obligatoire" in x for x in m),
             "rubrique d'actualité sans « Pourquoi ça compte » ni « Oui, mais » refusée")
    # Lisibilité : titre court avec un nombre au plus, pas de liste de chiffres ; image en rapport avec sa légende.
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["titre"] = "Taïwan croît de 13,28 % en 2026, son rythme le plus rapide depuis 1978, porté par l'IA et ses usines"
    m = publier.controler(ed, "jour")
    verifier(any("caractères" in x for x in m) and any("nombres dans le titre" in x for x in m),
             "titre trop long et chargé de nombres refusé")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["blocs"][0]["texte"] = " ".join(f"{i},5 % en {2000 + i}," for i in range(12))
    verifier(any("nombres pour" in x for x in publier.controler(ed, "jour")), "article saturé de chiffres refusé")
    connues = publier.images_connues
    publier.images_connues = lambda: {"img/batiment.jpg": {"fichier": "img/batiment.jpg", "requete": "Walt Disney Studios",
                                                           "titre": "File:Walt Disney Studios Burbank.jpg",
                                                           "description": "Entrance gate", "auteur": "X", "licence": "CC BY 4.0",
                                                           "page": "https://commons.wikimedia.org/wiki/File:X.jpg"}}
    ed = copy.deepcopy(jour)
    verifier(any("sans rapport apparent" in x for x in publier.controler(ed, "jour")),
             "photo dont la légende parle d'autre chose refusée")
    publier.images_connues = connues

    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["note_sources"] = "Le total est un calcul de la rédaction."
    verifier(any("calcul de la rédaction" in x for x in publier.controler(ed, "jour")),
             "mention « calcul de la rédaction » refusée")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["blocs"].append({"type": "chiffre", "valeur": "24 %", "texte": " ".join(["mot"] * 14)})
    verifier(refuse(ed, "jour", "chiffre en exergue"), "chiffre en exergue trop long refusé")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["blocs"] = [b for b in ed["rubriques"][0]["blocs"] if b["type"] != "image"]
    verifier(any("Monde : duo ou image obligatoire" in x for x in publier.controler(ed, "jour")),
             "rubrique d'actualité sans image refusée")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["blocs"] += fixtures.court("fr", 200)
    verifier(any("Monde" in x and "couper" in x for x in publier.controler(ed, "jour")), "rubrique trop longue refusée")
    ed = copy.deepcopy(jour)
    ed["rubriques"][0]["blocs"].append(fixtures.p(" ".join(["mot"] * 60)))
    verifier(any("plus de 50 mots" in x for x in publier.controler(ed, "jour")), "paragraphe de 60 mots refusé")
    p_voisin = {"type": "p", "texte": "Alexandrie s'enfonce de 6,4 mm par an, Lagos de 5,1 et Luanda de 4,2."}
    voisin = {"type": "barres", "titre": "Lagos et Luanda suivent Alexandrie à 5,1 et 4,2 mm",
              "sources": courbe["sources"], "items": [{"nom": "Alexandrie", "valeur": 6.4},
                                                      {"nom": "Lagos", "valeur": 5.1}, {"nom": "Luanda", "valeur": 4.2}]}
    ed = copy.deepcopy(jour)
    ed["rubriques"][1]["blocs"] += [p_voisin, voisin]
    verifier(any("déjà écrites" in x for x in publier.controler(ed, "jour")),
             "visuel qui recopie les valeurs du paragraphe voisin refusé")
    ed = copy.deepcopy(ia)
    ed["rubriques"] = ed["rubriques"][::-1]
    verifier(any("attendu dans cet ordre" in x for x in publier.controler(ed, "ia")), "IA : ordre des rubriques contrôlé")
    ed = copy.deepcopy(ia)
    ed["rubriques"][2]["minutes"] = 12
    verifier(any("minutes" in x for x in publier.controler(ed, "ia")), "IA : minutes incohérentes refusées")
    ed = copy.deepcopy(ia)
    ed["rubriques"][0]["blocs"] = ed["rubriques"][0]["blocs"][:6]
    verifier(any("environnement :" in x and "mots" in x for x in publier.controler(ed, "ia")),
             "IA : rubrique trop courte refusée")
    verifier(refuse(dict(ia, langue="pt"), "ia", "impossible"), "IA : profil pt refusé")
    ancien = {"type": "carte", "ville": "Cubatão", "lat": -23.89, "lon": -46.42}
    verifier(publier.convertir_carte(dict(ancien))["lieux"][0]["nom"] == "Cubatão", "ancien bloc carte converti")


# ---------------------------------------------------------------- 3. construction et profils

def srcs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("src", "src_large"):
                yield v
            else:
                yield from srcs(v)
    elif isinstance(o, list):
        for v in o:
            yield from srcs(v)


def test_construction(tmp):
    print("3. Construction du site et profils")
    site = os.path.join(tmp, "site")
    r = lancer("jour", os.path.join(FIXTURES, "jour-fr.json"), os.path.join(FIXTURES, "jour-pt.json"), "--site", site)
    verifier(r.returncode == 0, "publier.py jour fr et pt construit le site sans pousser")
    for profil in ("fr", "pt"):
        chemin = os.path.join(site, profil, "edition", "edition.json")
        ed = json.load(open(chemin, encoding="utf-8"))
        manquants = [s for s in srcs(ed) if not os.path.isfile(os.path.join(site, s))]
        verifier(not manquants, f"{profil} : chaque src existe ({len(list(srcs(ed)))} fichiers)")
        vis = [b for b, _ in publier.visuels_de(ed, "jour")]
        verifier(all(b.get("src_large") and b.get("ratio") and b.get("ratio_tel") for b in vis),
                 f"{profil} : src, src_large, ratio et ratio_tel sur les {len(vis)} visuels")
        verifier(ed.get("genre") == "jour" and ed.get("date") == "2026-12-02", f"{profil} : genre et date ajoutés")
        photos = [s for s in srcs(ed) if "/img/" in s and "/v-" not in s]
        verifier(photos and all(os.path.basename(s).startswith("img-") for s in photos),
                 f"{profil} : photos publiées sous un nom tiré de leur contenu ({len(photos)})")
    verifier(not os.path.exists(os.path.join(site, "edition")), "plus de copie racine edition/ (copies_anciennes retiré)")

    # profils.py : préparer puis assembler avec une traduction identité (même nombre de textes).
    travail = os.path.join(tmp, "profils")
    os.makedirs(travail)
    base = os.path.join(travail, "base.json")
    shutil.copyfile(os.path.join(FIXTURES, "jour-fr.json"), base)
    r = subprocess.run([sys.executable, os.path.join(OUTILS, "profils.py"), "preparer", base], capture_output=True,
                       text=True)
    verifier(r.returncode == 0, "profils.py preparer")
    textes = json.load(open(os.path.join(travail, "a-traduire.json"), encoding="utf-8"))
    titres = [b["titre"] for r_ in charger("jour-fr.json")["rubriques"] for b in publier.tous_blocs(r_["blocs"])
              if b["type"] in publier.VISUELS and r_["etiquette"] in ("Monde", "France", "Brésil")]
    verifier(all(t in textes.values() for t in titres), "les titres des visuels sont à traduire")
    json.dump(textes, open(os.path.join(travail, "traduit.json"), "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, os.path.join(OUTILS, "profils.py"), "assembler", base,
                        os.path.join(travail, "traduit.json")], capture_output=True, text=True)
    verifier(r.returncode == 0, "profils.py assembler")
    pt = json.load(open(os.path.join(travail, "edition-pt.json"), encoding="utf-8"))
    fr = json.load(open(os.path.join(travail, "edition-fr.json"), encoding="utf-8"))
    verifier([r_["etiquette"] for r_ in fr["rubriques"]] == ["Monde", "France", "Brésil", "Le chiffre du jour",
                                                            "Comprendre", "Finance", "Cinéma", "Environnement",
                                                            "Carte expliquée"], "ordre des rubriques fr")
    verifier([r_["etiquette"] for r_ in pt["rubriques"]][:3] == ["Mundo", "Brasil", "França"]
             and pt["date_texte"].startswith("Quarta-feira"), "ordre des rubriques et date pt")


# ---------------------------------------------------------------- 4. dépôt pages simulé

def test_pages(tmp, exporter=None):
    print("4. Branche pages simulée")
    depot = os.path.join(tmp, "origine.git")
    subprocess.run(["git", "init", "-q", "--bare", depot], check=True)
    site = os.path.join(tmp, "site-pages")

    def publier_(genre, *fichiers):
        r = lancer(genre, *[os.path.join(FIXTURES, f) for f in fichiers], "--pousser", "--distant", depot,
                   "--site", site)
        verifier(r.returncode == 0 and "Publié" in r.stdout, f"publication {genre} ({', '.join(fichiers)})")

    def extraire():
        cible = tempfile.mkdtemp(dir=tmp)
        subprocess.run(["git", "clone", "-q", "--branch", "pages", depot, cible], check=True)
        shutil.rmtree(os.path.join(cible, ".git"))
        return cible

    publier_("jour", "jour-fr.json", "jour-pt.json")
    publier_("semaine", "semaine-fr.json")
    publier_("ia", "ia-fr.json")
    avant = extraire()
    for chemin in ("fr/edition/edition.json", "pt/edition/edition.json", "fr/hebdo/hebdo.json", "fr/ia/ia.json"):
        verifier(os.path.isfile(os.path.join(avant, chemin)), f"pages contient {chemin}")
    verifier(not os.path.exists(os.path.join(avant, "pt", "ia")), "pas d'onglet IA pour pt")
    for chemin in ("fr/edition/edition.json", "pt/edition/edition.json", "fr/hebdo/hebdo.json", "fr/ia/ia.json"):
        ed = json.load(open(os.path.join(avant, chemin), encoding="utf-8"))
        manquants = [s for s in srcs(ed) if not os.path.isfile(os.path.join(avant, s))]
        verifier(not manquants, f"{chemin} : chaque src existe sur pages")

    publier_("jour", "jour-fr.json", "jour-pt.json")
    apres_jour = extraire()
    verifier(empreinte(os.path.join(avant, "fr", "ia")) == empreinte(os.path.join(apres_jour, "fr", "ia")),
             "publier jour laisse fr/ia/ identique (ia.json et images)")
    verifier(empreinte(os.path.join(avant, "fr", "hebdo")) == empreinte(os.path.join(apres_jour, "fr", "hebdo")),
             "publier jour laisse fr/hebdo/ identique")

    publier_("ia", "ia-fr.json")
    apres_ia = extraire()
    for dossier in ("fr/edition", "pt/edition", "fr/hebdo"):
        verifier(empreinte(os.path.join(apres_jour, dossier)) == empreinte(os.path.join(apres_ia, dossier)),
                 f"publier ia laisse {dossier}/ identique")
    nb_commits = subprocess.run(["git", "rev-list", "--count", "pages"], cwd=depot, capture_output=True,
                                text=True).stdout.strip()
    verifier(nb_commits == "1", "pages garde un commit unique")
    if exporter:
        shutil.rmtree(exporter, ignore_errors=True)
        shutil.copytree(apres_ia, exporter)
        print(f"  site d'essai complet copié dans {exporter}")


if __name__ == "__main__":
    exporter = None
    if "--exporter" in sys.argv:
        exporter = os.path.abspath(sys.argv[sys.argv.index("--exporter") + 1])
    with tempfile.TemporaryDirectory(prefix="actualites-tests-") as tmp:
        dossier_visuels = os.path.join(tmp, "visuels")
        os.makedirs(dossier_visuels)
        test_visuels(dossier_visuels)
        test_controles()
        test_construction(tmp)
        test_pages(tmp, exporter)
    if ECHECS:
        sys.exit(f"\n{len(ECHECS)} échec(s) :\n" + "\n".join(f"- {e}" for e in ECHECS))
    print("\nTous les tests passent.")
