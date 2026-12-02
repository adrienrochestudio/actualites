"""Test de l'app web par mesure programmatique (Playwright, Chromium).

Lancer depuis la racine du dépôt :
    python3 tests/web/test_web.py                      # contenus d'exemple (natif/Controle/exemples)
    python3 tests/web/test_web.py --contenus DOSSIER   # site construit par outils/publier.py (fr/, pt/)
    python3 tests/web/test_web.py --captures DOSSIER   # en plus, 3 captures (390 et 1440 px) pour un contrôle à l'œil

Prérequis : pip install playwright pillow ; playwright install chromium (ou --chrome /usr/bin/google-chrome).
Sortie : une ligne par contrôle, code de retour 1 si un contrôle échoue.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_test  # noqa: E402

VISUELS = {"courbe", "barres", "ecart", "cascade", "points", "echelle", "surfaces",
           "empile", "chronologie", "carte", "choroplethe", "matrice", "tableau"}
TEXTE = {"p", "sous_titre", "liste", "etapes", "image", "duo"}
TAILLE_MIN = 15  # px, téléphone
PREMIERE_IA = "2026-12-05"  # edition.js : jusqu'à cette date, l'onglet IA vide annonce la première édition

resultats: list[tuple[bool, str, str]] = []


def controle(ok: bool, nom: str, detail: str = "") -> bool:
    resultats.append((bool(ok), nom, detail))
    return ok


# Blocs que l'app doit afficher, par type (visuel sans src : rien ; pas de suite dans une suite).
def attendus(donnees: dict, vue: str) -> Counter:
    c: Counter = Counter()

    def blocs(liste, dans_suite=False):
        for b in liste or []:
            t = b.get("type")
            if t in VISUELS:
                if b.get("src"):
                    c[t] += 1
            elif t == "suite":
                if not dans_suite:
                    c[t] += 1
                    blocs(b.get("blocs"), True)
            elif t in TEXTE:
                c[t] += 1

    if vue in ("jour", "ia") and (donnees.get("une") or {}).get("image"):
        c["image"] += 1
    for r in donnees.get("rubriques", []) + donnees.get("sujets", []):
        blocs(r.get("blocs"))
    return c


def tous_blocs(donnees: dict):
    def visiter(liste):
        for b in liste or []:
            yield b
            if b.get("type") == "suite":
                yield from visiter(b.get("blocs"))
    for r in donnees.get("rubriques", []) + donnees.get("sujets", []):
        yield from visiter(r.get("blocs"))


JS_COMPTE = """() => {
  const c = {};
  for (const n of document.querySelectorAll('#journal [data-bloc]')) c[n.dataset.bloc] = (c[n.dataset.bloc] || 0) + 1;
  return c;
}"""

JS_DEBORDE = """() => {
  const W = innerWidth, out = [];
  if (document.documentElement.scrollWidth > W) out.push('page ' + document.documentElement.scrollWidth);
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest('.barre ol') || e.closest('dialog:not([open])') || e.closest('details:not([open]) > :not(summary)')) continue;
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    if (r.right > W + 1 || r.left < -1) out.push(`${e.tagName}.${e.className} ${Math.round(r.left)}..${Math.round(r.right)}`);
  }
  return out.slice(0, 8);
}"""

JS_PETITS = """(min) => {
  const out = [];
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) {
    const n = tw.currentNode;
    if (!n.textContent.trim()) continue;
    const e = n.parentElement;
    if (e.closest('details:not([open]) > :not(summary)')) continue;
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const cs = getComputedStyle(e);
    if (cs.visibility === 'hidden') continue;
    const fs = parseFloat(cs.fontSize);
    if (fs < min) out.push(`${e.tagName}.${e.className} ${fs}px "${n.textContent.trim().slice(0, 30)}"`);
  }
  return [...new Set(out)].slice(0, 8);
}"""

JS_IMAGES = """() => [...document.querySelectorAll('#journal figure img')]
  .filter((i) => !i.closest('details:not([open])') && i.getBoundingClientRect().width > 0)
  .filter((i) => !(i.complete && i.naturalWidth > 0))
  .map((i) => i.currentSrc || i.src)"""

JS_VISUELS = """() => [...document.querySelectorAll('#journal figure.visuel')].map((f) => {
  const img = f.querySelector('img');
  return {
    titre: f.querySelector('.visuel-titre')?.textContent || '',
    source: f.querySelector('source')?.getAttribute('srcset') || '',
    courant: img.currentSrc,
    ratio: img.style.getPropertyValue('--ratio'),
    aspect: getComputedStyle(img).aspectRatio,
    visible: !img.closest('details:not([open])') && img.getBoundingClientRect().width > 0,
  };
})"""


def defiler_tout(page):
    """Descend toute la page par écrans pour déclencher le chargement des images différées."""
    hauteur = page.evaluate("document.documentElement.scrollHeight")
    y = 0
    while y < hauteur:
        page.evaluate(f"scrollTo(0, {y})")
        page.wait_for_timeout(60)
        y += 700
        hauteur = page.evaluate("document.documentElement.scrollHeight")
    page.wait_for_function("""() => [...document.querySelectorAll('#journal figure img')]
      .filter((i) => !i.closest('details:not([open])')).every((i) => i.complete)""", timeout=10000)
    page.evaluate("scrollTo(0, 0)")


def ouvrir_vue(page, vue):
    page.click(f'.onglets [data-vue="{vue}"]')
    page.wait_for_function("(v) => document.querySelector(`[data-vue='${v}']`)?.getAttribute('aria-pressed') === 'true'", arg=vue)
    page.wait_for_timeout(100)


def verifier_vue(page, vue, donnees, largeur, etiquette):
    ouvrir_vue(page, vue)
    defiler_tout(page)
    rendu = Counter(page.evaluate(JS_COMPTE))
    attendu = attendus(donnees, vue)
    controle(rendu == attendu, f"{etiquette} {vue} : blocs rendus = blocs publiés",
             f"rendu {dict(rendu)} ; attendu {dict(attendu)}" if rendu != attendu else f"{sum(attendu.values())} blocs")
    n = len(donnees.get("rubriques") or donnees.get("sujets") or [])
    sel = "#journal .dossier" if vue == "semaine" else "#journal article.rubrique"
    controle(page.locator(sel).count() == n, f"{etiquette} {vue} : {n} rubriques ou dossiers")
    if donnees.get("quiz"):
        q = page.locator("#journal .question").count()
        controle(q == len(donnees["quiz"]), f"{etiquette} {vue} : quiz de {len(donnees['quiz'])}", f"{q} affichées")
    controle(not page.evaluate(JS_IMAGES), f"{etiquette} {vue} : images chargées", str(page.evaluate(JS_IMAGES))[:200])

    # Visuels affichés (hors "Lire la suite" replié) : bonne taille d'image, place réservée, titre en texte.
    visuels = [v for v in page.evaluate(JS_VISUELS) if v["visible"]]
    attendu_grand = largeur >= 640
    mauvais = [v["courant"].rsplit("/", 1)[-1] for v in visuels
               if v["source"] and ("-large" in v["courant"]) != attendu_grand]
    controle(not mauvais, f"{etiquette} {vue} : image {'grand écran' if attendu_grand else 'téléphone'} choisie",
             ", ".join(mauvais) or f"{sum(1 for v in visuels if v['source'])} visuels à deux tailles")
    sans_place = [v["courant"].rsplit("/", 1)[-1] for v in visuels if v["ratio"] and v["aspect"] in ("auto", "")]
    controle(not sans_place, f"{etiquette} {vue} : place réservée avant chargement (aspect-ratio)", ", ".join(sans_place))
    titres = page.locator("#journal .visuel-titre").count()
    titres_attendus = sum(1 for b in tous_blocs(donnees) if b.get("type") in VISUELS and b.get("src")
                          and b.get("titre") and isinstance(b.get("ratio"), (int, float)))
    controle(titres == titres_attendus, f"{etiquette} {vue} : titres des visuels en texte", f"{titres} sur {titres_attendus}")

    # Tout déplié pour mesurer aussi le contenu des dossiers et des "Lire la suite".
    page.evaluate("document.querySelectorAll('#journal details').forEach((d) => d.open = true)")
    deborde = page.evaluate(JS_DEBORDE)
    controle(not deborde, f"{etiquette} {vue} : aucune largeur ne déborde à {largeur} px", "; ".join(deborde))
    if largeur <= 430:
        petits = page.evaluate(JS_PETITS, TAILLE_MIN)
        controle(not petits, f"{etiquette} {vue} : aucun texte sous {TAILLE_MIN} px", "; ".join(petits))
    page.evaluate("document.querySelectorAll('#journal details').forEach((d) => d.open = false)")
    page.evaluate("scrollTo(0, 0)")


def verifier_barre(page):
    ouvrir_vue(page, "jour")
    boutons = page.locator("#barre button")
    n = boutons.count()
    if not controle(n >= 4, "barre : rubriques présentes", f"{n} entrées"):
        return
    cible = boutons.nth(min(5, n - 2))
    ident = cible.get_attribute("data-cible")
    cible.click()
    page.wait_for_timeout(700)
    mesure = page.evaluate("""(id) => {
      const b = document.getElementById('barre').getBoundingClientRect();
      const t = document.getElementById(id).getBoundingClientRect();
      const btn = document.querySelector(`#barre [data-cible='${id}']`).getBoundingClientRect();
      return { ecart: t.top - b.bottom, colle: b.top, gauche: btn.left, droite: btn.right, W: innerWidth,
               courant: document.querySelector('#barre [aria-current]')?.dataset.cible };
    }""", ident)
    controle(0 <= mesure["ecart"] <= 30, "barre : un toucher fait défiler jusqu'à la rubrique", f"écart {mesure['ecart']:.0f} px")
    controle(mesure["colle"] <= 1, "barre : collée en haut pendant la lecture", f"haut {mesure['colle']:.0f} px")
    controle(mesure["courant"] == ident, "barre : rubrique touchée marquée en cours", str(mesure["courant"]))
    controle(mesure["gauche"] >= 0 and mesure["droite"] <= mesure["W"], "barre : rubrique en cours visible dans la barre",
             f"{mesure['gauche']:.0f}..{mesure['droite']:.0f}")

    # Défilement de la page à la main : la rubrique en cours suit.
    autre = boutons.nth(n - 3).get_attribute("data-cible")
    page.evaluate("""(id) => {
      const b = document.getElementById('barre').getBoundingClientRect().height;
      scrollTo(0, document.getElementById(id).getBoundingClientRect().top + scrollY - b - 4);
    }""", autre)
    page.wait_for_timeout(800)
    mesure = page.evaluate("""(id) => {
      const btn = document.querySelector(`#barre [data-cible='${id}']`).getBoundingClientRect();
      const barre = document.querySelector('#barre ol').getBoundingClientRect();
      return { courant: document.querySelector('#barre [aria-current]')?.dataset.cible,
               centre: btn.left + btn.width / 2 - (barre.left + barre.width / 2), gauche: btn.left, droite: btn.right, W: innerWidth };
    }""", autre)
    controle(mesure["courant"] == autre, "barre : la rubrique en cours change au défilement", f"{mesure['courant']} au lieu de {autre}")
    controle(mesure["gauche"] >= 0 and mesure["droite"] <= mesure["W"], "barre : centrée automatiquement sur la rubrique en cours",
             f"décalage au centre {mesure['centre']:.0f} px")
    defiler_tout(page)
    page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(400)
    lues = page.locator("#barre button.lu").count()
    controle(lues >= 3, "barre : rubriques lues atténuées", f"{lues} lues")
    page.evaluate("scrollTo(0, 0)")


def verifier_quiz(page, date_jour, date_ia):
    ouvrir_vue(page, "jour")
    page.locator("#journal .question").first.locator(".choix-bouton").nth(0).click()
    ouvrir_vue(page, "ia")
    libres = page.locator("#journal .question").first.locator(".choix-bouton:not([disabled])").count()
    controle(libres > 0, "quiz : réponse du jour absente du quiz IA", f"{libres} choix libres")
    page.locator("#journal .question").first.locator(".choix-bouton").nth(1).click()
    cles = page.evaluate("""() => Object.fromEntries(Object.keys(localStorage).filter((k) => k.startsWith('quiz.'))
      .map((k) => [k, JSON.parse(localStorage.getItem(k)).reponses[0]]))""")
    controle(cles.get(f"quiz.j.fr.{date_jour}") == 0 and cles.get(f"quiz.i.fr.{date_ia}") == 1,
             "quiz : quiz IA et quiz du jour séparés", json.dumps(cles))
    ouvrir_vue(page, "jour")
    premier = page.locator("#journal .question").first.locator(".choix-bouton").nth(0)
    controle(premier.is_disabled(), "quiz : réponse du jour retrouvée au retour")


def verifier_sans_ia(page, etiquette):
    """Site sans fr/ia/ia.json : onglet IA présent, une ligne sobre à la place de l'édition."""
    controle(page.locator('.onglets [data-vue="ia"]').is_visible(), f"{etiquette} : onglet IA visible sans ia.json")
    ouvrir_vue(page, "ia")
    attendu = ("La première édition IA paraît le samedi." if datetime.date.today().isoformat() <= PREMIERE_IA
               else "Pas d'édition IA disponible.")
    texte = page.locator("#journal .vide").inner_text() if page.locator("#journal .vide").count() == 1 else ""
    controle(texte == attendu and page.locator("#journal article.rubrique").count() == 0,
             f"{etiquette} : message sans édition IA", texte)
    controle(page.locator("#barre").is_hidden(), f"{etiquette} : pas de barre de rubriques sans édition IA")
    ouvrir_vue(page, "jour")
    controle(page.locator("#journal [data-bloc='schema']").count() == 0, f"{etiquette} : bloc schema (retiré) ignoré")


def verifier_zoom(page):
    ouvrir_vue(page, "ia")
    img = page.locator("#journal figure.visuel img").first
    img.scroll_into_view_if_needed()
    img.click()
    ouvert = page.evaluate("document.getElementById('zoom').open && !!document.querySelector('#zoom img').src")
    controle(ouvert, "visuel agrandissable")
    page.click(".fermer-zoom")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--contenus", type=Path, help="site construit par publier.py (dossiers fr/ et pt/)")
    ap.add_argument("--captures", type=Path, help="dossier où écrire 3 captures")
    ap.add_argument("--chrome", default=None, help="exécutable Chromium ou Chrome à utiliser")
    args = ap.parse_args()

    dossier = Path(tempfile.mkdtemp(prefix="actualites-site-"))
    publies = site_test.construire(dossier, args.contenus)
    jour = publies[site_test.chemin_contenu("fr", "jour")]
    semaine = publies.get(site_test.chemin_contenu("fr", "semaine"), {})
    ia = publies.get(site_test.chemin_contenu("fr", "ia"))
    if not controle(ia is not None, "site de test : fr/ia/ia.json présent"):
        return fin()
    serveur, base = site_test.servir(dossier)

    erreurs: list[str] = []
    hors_ligne = [False]

    def suivre(page, nom, site=dossier):
        def console(m):
            if m.type != "error":
                return
            # Hors ligne, la requête réseau des contenus échoue avant la lecture du cache : attendu.
            if hors_ligne[0] and "ERR_INTERNET_DISCONNECTED" in m.text:
                return
            # Contenu absent du site de test (ex. fr/ia sans édition) : le navigateur signale le 404, c'est attendu.
            url = m.location.get("url", "")
            if "404" in m.text and url.endswith(".json") and not (site / url.split("/", 3)[-1]).exists():
                return
            erreurs.append(f"{nom} : {m.text} {m.location.get('url', '')}")
        page.on("console", console)
        page.on("pageerror", lambda e: erreurs.append(f"{nom} : {e}"))

    with sync_playwright() as p:
        navigateur = p.chromium.launch(executable_path=args.chrome) if args.chrome else p.chromium.launch()

        # Téléphone.
        tel = navigateur.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                                     is_mobile=True, has_touch=True, service_workers="allow")
        page = tel.new_page()
        suivre(page, "390")
        page.goto(base)
        page.wait_for_selector("#journal article.rubrique")
        page.evaluate("navigator.serviceWorker.ready")
        page.reload()
        page.wait_for_selector("#journal article.rubrique")
        page.wait_for_function("""async () => {
          const k = await caches.keys();
          return ['edition-fr-', 'hebdo-fr-', 'ia-fr-'].every((p) => k.some((n) => n.startsWith(p)));
        }""", timeout=15000)
        controle(page.evaluate("!!navigator.serviceWorker.controller"), "service worker actif")
        controle(page.evaluate("!document.querySelector('main[aria-live]')"), "pas d'aria-live sur main")
        controle(page.locator('.onglets [data-vue="ia"]').is_visible(), "fr : onglet IA visible")

        verifier_vue(page, "jour", jour, 390, "390")
        if semaine:
            verifier_vue(page, "semaine", semaine, 390, "390")
        verifier_vue(page, "ia", ia, 390, "390")
        verifier_barre(page)
        verifier_quiz(page, jour["date"], ia["date"])
        verifier_zoom(page)
        controle(page.locator("#voir-gardes, [data-garder], .action-garder").count() == 0, "aucun bouton Garder ni Gardés")
        ligne = page.evaluate("document.body.innerText")
        controle("·" not in ligne and "—" not in ligne, "interface : ni point médian ni tiret long")

        if args.captures:
            args.captures.mkdir(parents=True, exist_ok=True)
            ouvrir_vue(page, "jour")
            page.evaluate("document.getElementById('r2').scrollIntoView()")
            page.evaluate("scrollBy(0, -120)")
            page.wait_for_timeout(500)
            page.screenshot(path=str(args.captures / "390-jour.png"))
            ouvrir_vue(page, "ia")
            page.wait_for_timeout(300)
            page.screenshot(path=str(args.captures / "390-ia.png"))

        # Hors ligne : rechargement, puis lecture des trois onglets depuis les caches.
        hors_ligne[0] = True
        tel.set_offline(True)
        page.reload()
        page.wait_for_selector("#journal article.rubrique, #journal .dossier", timeout=15000)
        for vue, donnees in (("jour", jour), ("ia", ia)):
            ouvrir_vue(page, vue)
            defiler_tout(page)
            n = page.locator("#journal article.rubrique").count()
            controle(n == len(donnees["rubriques"]), f"hors ligne {vue} : édition relue après rechargement", f"{n} rubriques")
            controle(not page.evaluate(JS_IMAGES), f"hors ligne {vue} : images en cache", str(page.evaluate(JS_IMAGES))[:200])
        tel.set_offline(False)
        hors_ligne[0] = False

        # Profil pt : onglet IA absent, vue IA abandonnée.
        page.click('#langues button[lang="pt-BR"]')
        page.wait_for_function("document.documentElement.lang === 'pt-BR'")
        page.wait_for_selector("#journal article.rubrique")
        controle(page.locator('.onglets [data-vue="ia"]').is_hidden(), "pt : onglet IA absent")
        controle(page.get_attribute('.onglets [data-vue="jour"]', "aria-pressed") == "true", "pt : retour au Quotidien")
        tel.close()

        # Premier lancement en portugais (?langue=pt).
        ctx = navigateur.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        suivre(page, "pt")
        page.goto(base + "?langue=pt")
        page.wait_for_selector("#journal article.rubrique")
        controle(page.locator('.onglets [data-vue="ia"]').is_hidden(), "pt (premier lancement) : onglet IA absent")
        ctx.close()

        # Migration des données locales de la version précédente.
        ctx = navigateur.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        suivre(page, "migration")
        page.goto(base)
        page.wait_for_selector("#journal article.rubrique")
        d = jour["date"]
        article = jour["rubriques"][0]
        page.evaluate("""async ([d, a]) => {
          localStorage.clear();
          localStorage.setItem(`quiz.fr.${d}`, JSON.stringify({ reponses: [2, -1, -1, -1, -1], date_texte: 'x', total: 5, justes: 0 }));
          localStorage.setItem(`lus.fr.${d}`, JSON.stringify(['r1']));
          localStorage.setItem('gardes.fr', JSON.stringify([{ cle: `j|${d}|r1`, date: d, date_texte: 'Mercredi', article: a }]));
          localStorage.setItem('gardes.pt', '[]');
          await (await caches.open('gardes')).put('/garde-test.png', new Response('x'));
        }""", [d, article])
        page.goto(base)
        page.wait_for_selector("#journal article.rubrique")
        page.wait_for_function("async () => !(await caches.keys()).includes('gardes')", timeout=5000)
        etat = page.evaluate("""async (d) => ({
          quiz: JSON.parse(localStorage.getItem(`quiz.j.fr.${d}`) || 'null')?.reponses?.[0],
          ancien: localStorage.getItem(`quiz.fr.${d}`),
          lus: JSON.parse(localStorage.getItem(`lus.j.fr.${d}`) || '[]'),
          gardes: Object.keys(localStorage).filter((k) => k.startsWith('gardes.')),
          cache: (await caches.keys()).includes('gardes'),
          barreLue: document.querySelector("#barre [data-cible='r1']")?.classList.contains('lu'),
        })""", d)
        controle(etat["quiz"] == 2 and etat["ancien"] is None, "migration : réponses au quiz conservées", json.dumps(etat))
        controle("r1" in etat["lus"] and etat["barreLue"], "migration : rubriques lues conservées")
        controle(not etat["gardes"] and not etat["cache"], "migration : anciens articles gardés supprimés (stockage et cache)",
                 json.dumps(etat))
        ctx.close()

        # Avant la première édition IA : pas de fr/ia/ia.json sur le site.
        dossier_sans_ia = Path(tempfile.mkdtemp(prefix="actualites-sans-ia-"))
        site_test.construire(dossier_sans_ia, None, sans_ia=True)
        serveur_sans_ia, base_sans_ia = site_test.servir(dossier_sans_ia)
        ctx = navigateur.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        suivre(page, "sans IA", dossier_sans_ia)
        page.goto(base_sans_ia)
        page.wait_for_selector("#journal article.rubrique")
        verifier_sans_ia(page, "sans IA")
        ctx.close()
        serveur_sans_ia.shutdown()

        # Grand écran.
        ctx = navigateur.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        suivre(page, "1440")
        page.goto(base)
        page.wait_for_selector("#journal article.rubrique")
        verifier_vue(page, "jour", jour, 1440, "1440")
        verifier_vue(page, "ia", ia, 1440, "1440")
        if args.captures:
            ouvrir_vue(page, "jour")
            page.evaluate("document.querySelector('#journal figure.visuel')?.scrollIntoView()")
            page.evaluate("scrollBy(0, -260)")
            page.wait_for_timeout(500)
            page.screenshot(path=str(args.captures / "1440-jour.png"))
        ctx.close()
        navigateur.close()

    serveur.shutdown()
    controle(not erreurs, "zéro erreur console", "; ".join(erreurs[:6]))
    return fin()


def fin():
    echecs = [r for r in resultats if not r[0]]
    for ok, nom, detail in resultats:
        print(f"{'ok   ' if ok else 'ECHEC'} {nom}" + (f"  ({detail})" if detail else ""))
    print(f"\n{len(resultats) - len(echecs)} sur {len(resultats)} contrôles réussis.")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
