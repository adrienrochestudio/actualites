"""Socle commun des visuels : charte, polices, cibles d'affichage, toile en points affichés, contrôles.

Toutes les coordonnées sont en points affichés (pt), l'axe des y vers le bas, origine en haut à gauche.
La figure est créée à 72 x échelle dpi : une police de 14 pt fait 14 pt à l'écran, quelle que soit la cible.
"""
import datetime as dt
import functools
import math
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import patheffects as effets  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
POLICES = os.path.join(RACINE, "natif", "Fonts")

# Charte : encre pour les données, gris clair pour le contexte, bordeaux pour le sujet de l'article.
FOND = "#ffffff"
ENCRE = "#1a1a1a"
CONTEXTE = "#c8c8c8"
NOTE = "#666666"
ACCENT = "#6b1d2a"
FILET = "#e2e2e2"     # graduations horizontales, discrètes
TERRE = "#ececec"
TERRE_SUJET = "#d6d6d6"

# Tailles en points affichés.
T_AXE = 13        # graduations et notes en gris (le gris #666 reste lisible à partir de 13 pt)
T_ETIQUETTE = 14  # étiquettes directes, noms
T_FORT = 17       # valeur mise en avant
T_MIN = 12        # en dessous : refus
TRAIT = 1.0       # épaisseur des traits de données fins
MARGE_X = 2       # l'image s'aligne sur la colonne de texte de l'app
MARGE_Y = 8


class Cible:
    def __init__(self, nom, largeur, echelle):
        self.nom, self.largeur, self.echelle = nom, largeur, echelle

    @property
    def px(self):
        return self.largeur * self.echelle

    def __repr__(self):
        return f"Cible({self.nom}, {self.largeur} pt, x{self.echelle})"


TEL = Cible("tel", 350, 3)      # iPhone : colonne de 350 pt, PNG de 1050 px
LARGE = Cible("large", 680, 2)  # Mac et tablette : 680 pt au plus, PNG de 1360 px
CIBLES = (TEL, LARGE)


class VisuelIllisible(ValueError):
    """Bloc mal formé ou rendu refusé par les contrôles. Le message est en français, pour la tâche."""


COUPES = {
    "texte": "ActualitesTexte-Regular.ttf",
    "italique": "ActualitesTexte-Italic.ttf",
    "gras": "ActualitesTexte-Semibold.ttf",
    "titre": "ActualitesTitre-Medium.ttf",
}


@functools.lru_cache(maxsize=None)
def police(coupe, taille):
    return FontProperties(fname=os.path.join(POLICES, COUPES[coupe]), size=taille)


def propre(s):
    """Texte prêt à dessiner : l'espace fine insécable (absente de la police) devient une espace insécable."""
    return str(s).replace("\u202f", "\u00a0")


# ---------------------------------------------------------------- géométrie

class Rect:
    __slots__ = ("x0", "y0", "x1", "y1")

    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    @classmethod
    def ancre(cls, x, y, l, h, ha="left", va="top"):
        x0 = x - {"left": 0, "center": l / 2, "right": l}[ha]
        y0 = y - {"top": 0, "center": h / 2, "bottom": h}[va]
        return cls(x0, y0, x0 + l, y0 + h)

    @property
    def l(self):
        return self.x1 - self.x0

    @property
    def h(self):
        return self.y1 - self.y0

    @property
    def cx(self):
        return (self.x0 + self.x1) / 2

    @property
    def cy(self):
        return (self.y0 + self.y1) / 2

    def elargi(self, m):
        return Rect(self.x0 - m, self.y0 - m, self.x1 + m, self.y1 + m)

    def croise(self, autre, tolerance=0.0):
        return (min(self.x1, autre.x1) - max(self.x0, autre.x0) > tolerance
                and min(self.y1, autre.y1) - max(self.y0, autre.y0) > tolerance)

    def dans(self, autre, tolerance=0.5):
        return (self.x0 >= autre.x0 - tolerance and self.x1 <= autre.x1 + tolerance
                and self.y0 >= autre.y0 - tolerance and self.y1 <= autre.y1 + tolerance)

    def __repr__(self):
        return f"Rect({self.x0:.1f}, {self.y0:.1f}, {self.x1:.1f}, {self.y1:.1f})"


def segment_coupe_rect(p, q, r, marge=0.0):
    """Vrai si le segment pq traverse l'intérieur du rectangle r (Liang-Barsky)."""
    r = r.elargi(-marge) if marge else r
    if r.l <= 0 or r.h <= 0:
        return False
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, x0 - r.x0), (dx, r.x1 - x0), (-dy, y0 - r.y0), (dy, r.y1 - y0)):
        if pk == 0:
            if qk < 0:
                return False
            continue
        t = qk / pk
        if pk < 0:
            if t > t1:
                return False
            t0 = max(t0, t)
        else:
            if t < t0:
                return False
            t1 = min(t1, t)
    return t1 - t0 > 1e-9


def bord_rect(r, cible):
    """Point du bord de r sur la droite qui va de son centre vers `cible`."""
    cx, cy = r.cx, r.cy
    dx, dy = cible[0] - cx, cible[1] - cy
    if dx == 0 and dy == 0:
        return cx, cy
    tx = (r.l / 2) / abs(dx) if dx else math.inf
    ty = (r.h / 2) / abs(dy) if dy else math.inf
    t = min(tx, ty)
    return cx + dx * t, cy + dy * t


# ---------------------------------------------------------------- nombres, unités, dates

def decimales_de(v):
    if v == int(v):
        return 0
    texte = f"{abs(v):.6f}".rstrip("0")
    return min(2, len(texte.split(".")[1]))


def nombre(v, langue="fr", decimales=None, signe=False):
    """fr : 12 500 et 4,1 ; pt : 12.500 et 4,1. Moins typographique, signe + sur demande."""
    if decimales is None:
        decimales = decimales_de(float(v))
    v = float(v)
    brut = f"{abs(v):,.{decimales}f}"
    entier, _, frac = brut.partition(".")
    entier = entier.replace(",", "." if langue == "pt" else " ")
    texte = entier + ("," + frac if frac else "")
    if v < 0 and float(f"{abs(v):.{decimales}f}") != 0:
        return "−" + texte
    return ("+" if signe and v > 0 else "") + texte


def avec_unite(texte, unite, langue="fr"):
    if not unite:
        return texte
    if unite == "%":
        return texte + (" %" if langue == "fr" else "%")
    if unite in ("$", "US$", "R$") and langue == "pt":
        return f"{unite} {texte}"
    return f"{texte} {unite}"


def valeur(v, unite, langue="fr", decimales=None, signe=False):
    return avec_unite(nombre(v, langue, decimales, signe), unite, langue)


MOIS_COURTS = {
    "fr": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
    "pt": ["jan.", "fev.", "mar.", "abr.", "maio", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."],
}


def lire_date(d):
    """'2026', '2026-11', '2026-11-30' ou un entier (année) vers datetime.date."""
    if isinstance(d, (int, float)) and not isinstance(d, bool):
        return dt.date(int(d), 1, 1)
    m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", str(d).strip())
    if not m:
        raise VisuelIllisible(f"date illisible : {d!r} (attendu AAAA, AAAA-MM ou AAAA-MM-JJ)")
    return dt.date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1))


def precision_date(d):
    """Nombre de parties écrites : 1 (année), 2 (mois), 3 (jour)."""
    if isinstance(d, (int, float)):
        return 1
    return len(str(d).strip().split("-"))


def date_texte(d, langue="fr", precision=3):
    mois = MOIS_COURTS[langue][d.month - 1]
    if precision == 1:
        return str(d.year)
    if precision == 2:
        return f"{mois} {d.year}"
    jour = "1er" if d.day == 1 and langue == "fr" else str(d.day)
    return f"{jour} {mois} {d.year}"


def graduations(vmin, vmax, n=5, inclure_zero=False):
    """Graduations rondes qui couvrent [vmin, vmax], n au plus (pas de 1, 2, 2,5 ou 5 x 10^k)."""
    if inclure_zero:
        vmin, vmax = min(vmin, 0), max(vmax, 0)
    if vmax == vmin:
        vmax = vmin + (abs(vmin) or 1)
    for nb in range(n - 1, 0, -1):
        brut = (vmax - vmin) / nb
        exp = math.floor(math.log10(brut))
        for f in (1, 2, 2.5, 5, 10):
            pas = f * 10 ** exp
            if pas >= brut:
                break
        debut = math.floor(vmin / pas + 1e-9) * pas
        fin = math.ceil(vmax / pas - 1e-9) * pas
        ticks = [round(debut + i * pas, 10) for i in range(int(round((fin - debut) / pas)) + 1)]
        if len(ticks) <= n:
            return ticks, pas
    return [vmin, vmax], vmax - vmin


def graduations_dates(dmin, dmax, langue="fr", maxi=6):
    """Graduations de dates rondes entre dmin et dmax : [(date, libellé)], années, mois ou jours."""
    jours = (dmax - dmin).days
    if jours > 3 * 365:
        for pas in (1, 2, 5, 10, 20, 25, 50, 100):
            annees = [a for a in range(dmin.year, dmax.year + 1) if a % pas == 0 and dt.date(a, 1, 1) >= dmin]
            if len(annees) <= maxi:
                return [(dt.date(a, 1, 1), str(a)) for a in annees]
    if jours > 45:
        for pas in (1, 2, 3, 6, 12):
            dates, a, m = [], dmin.year, dmin.month
            if dmin.day > 1:
                a, m = (a + 1, 1) if m == 12 else (a, m + 1)
            while dt.date(a, m, 1) <= dmax:
                if (m - 1) % pas == 0:
                    dates.append(dt.date(a, m, 1))
                a, m = (a + 1, 1) if m == 12 else (a, m + 1)
            if len(dates) <= maxi:
                sortie = []
                for i, d in enumerate(dates):
                    mois = MOIS_COURTS[langue][d.month - 1]
                    sortie.append((d, f"{mois}\n{d.year}" if i == 0 or d.month == 1 else mois))
                return sortie
    for pas in (1, 2, 7, 14):
        dates = [dmin + dt.timedelta(days=k) for k in range(0, jours + 1, pas)]
        if len(dates) <= maxi:
            return [(d, f"{d.day} {MOIS_COURTS[langue][d.month - 1]}") for d in dates]
    return [(dmin, date_texte(dmin, langue)), (dmax, date_texte(dmax, langue))]


def un_seul_accent(elements, quoi):
    if sum(1 for e in elements if e.get("accent")) > 1:
        raise VisuelIllisible(f"{quoi} : un seul élément en accent par visuel")


def exiger(condition, message):
    if not condition:
        raise VisuelIllisible(message)


def nombre_valide(v, quoi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or math.isnan(v):
        raise VisuelIllisible(f"{quoi} : valeur numérique attendue, reçu {v!r}")
    return float(v)


# ---------------------------------------------------------------- toile

class Toile:
    """Figure matplotlib en points affichés, avec registre des textes et obstacles pour les contrôles."""

    def __init__(self, cible, langue="fr"):
        self.cible, self.langue = cible, langue
        self.L = cible.largeur
        self.H = None
        self.fig = plt.figure(figsize=(self.L / 72, 4), dpi=72 * cible.echelle)
        self.fig.patch.set_facecolor(FOND)
        self.ax = self.fig.add_axes((0, 0, 1, 1))
        self.ax.axis("off")
        self.ax.set_xlim(0, self.L)
        self.rendu = self.fig.canvas.get_renderer()
        self.textes = []      # (artiste d'une ligne, propriétaire, bloc de texte)
        self._metriques = {}
        self.places = []      # rectangles des textes posés, pour le placement
        self.obstacles = []   # (Rect, propriétaire, nom) : boîtes et barres qu'aucun texte étranger ne touche
        self.traits = []      # (points, propriétaire) : lignes de données qu'aucun texte étranger ne coupe
        self.liens = []       # (p, q, de, vers) : liens de schéma, qui ne traversent aucune boîte étrangère

    # -- mesure

    # Chaque ligne est posée sur sa ligne de base : la hauteur d'une ligne ne dépend pas de ses lettres
    # (matplotlib, aligné par le haut, décale certains mots d'un ou deux points).
    def metrique(self, taille, coupe):
        cle = (taille, coupe)
        if cle not in self._metriques:
            _, h, d = self.rendu.get_text_width_height_descent("lpÉ", police(coupe, taille), ismath=False)
            e = self.cible.echelle
            self._metriques[cle] = ((h - d) / e, d / e)
        return self._metriques[cle]

    @staticmethod
    def pas_ligne(taille, interligne):
        return taille * (interligne + 0.33)

    def mesure(self, s, taille, coupe="texte", interligne=0.92):
        lignes = propre(s).split("\n")
        prop = police(coupe, taille)
        e = self.cible.echelle
        largeur = max(self.rendu.get_text_width_height_descent(l or " ", prop, ismath=False)[0] for l in lignes) / e
        montee, descente = self.metrique(taille, coupe)
        return largeur, montee + descente + (len(lignes) - 1) * self.pas_ligne(taille, interligne)

    def largeur(self, s, taille, coupe="texte"):
        return self.mesure(s, taille, coupe)[0]

    def couper(self, s, taille, coupe, largeur_max, equilibrer=True):
        """Coupe s en lignes mesurées qui tiennent dans largeur_max, puis équilibre les lignes."""
        mots = [m for m in re.split(r"[ \t\n]+", propre(s)) if m]  # l'espace insécable ne coupe pas
        if not mots:
            return []

        def glouton(limite):
            lignes, courante = [], ""
            for m in mots:
                essai = f"{courante} {m}".strip()
                if courante and self.largeur(essai, taille, coupe) > limite:
                    lignes.append(courante)
                    courante = m
                else:
                    courante = essai
            lignes.append(courante)
            return lignes

        lignes = glouton(largeur_max)
        if equilibrer and len(lignes) > 1:
            bas, haut = largeur_max * 0.4, largeur_max
            for _ in range(10):
                milieu = (bas + haut) / 2
                if len(glouton(milieu)) <= len(lignes):
                    haut = milieu
                else:
                    bas = milieu
            lignes = glouton(haut)
        return lignes

    # -- dessin

    def texte(self, x, y, s, taille=T_ETIQUETTE, coupe="texte", couleur=ENCRE, ha="left", va="top",
              proprietaire=None, interligne=0.92, z=5):
        l, h = self.mesure(s, taille, coupe, interligne)
        r = Rect.ancre(x, y, l, h, ha, va)
        montee, _ = self.metrique(taille, coupe)
        groupe = len(self.places)
        for k, ligne in enumerate(propre(s).split("\n")):
            art = self.ax.text(x, r.y0 + montee + k * self.pas_ligne(taille, interligne), ligne,
                               fontproperties=police(coupe, taille), color=couleur, ha=ha, va="baseline",
                               zorder=z, parse_math=False)
            art._coupe = coupe  # pour la mesure de contrôle
            self.textes.append((art, proprietaire, groupe))
        self.places.append((r, proprietaire))
        return r

    def halo(self, r, epaisseur=3.0):
        """Liseré blanc autour des lignes du bloc de texte r (cartes : le texte reste lisible sur un fond coloré)."""
        groupe = next(i for i, (p, _) in enumerate(self.places) if p is r)
        for art, _, g in self.textes:
            if g == groupe:
                art.set_path_effects([effets.withStroke(linewidth=epaisseur, foreground=FOND)])

    def annuler_dernier(self):
        """Retire le dernier bloc de texte posé (toutes ses lignes)."""
        groupe = len(self.places) - 1
        while self.textes and self.textes[-1][2] == groupe:
            self.textes.pop()[0].remove()
        self.places.pop()

    def libre(self, r, proprietaire=None, marge=1.5, cadre=True):
        """Le rectangle r ne touche aucun texte posé, aucun obstacle ni trait étranger, et reste dans la largeur."""
        if cadre and (r.x0 < 0 or r.x1 > self.L or r.y0 < 0 or (self.H and r.y1 > self.H)):
            return False
        large = r.elargi(marge)
        for autre, p in self.places:
            if large.croise(autre):
                return False
        for o, p, _ in self.obstacles:
            if (p is None or p != proprietaire) and large.croise(o):
                return False
        for pts, p in self.traits:
            if p is not None and p == proprietaire:
                continue
            if any(segment_coupe_rect(a, b, large) for a, b in zip(pts, pts[1:])):
                return False
        return True

    def placer(self, s, candidats, taille=T_ETIQUETTE, coupe="texte", couleur=ENCRE, proprietaire=None,
               interligne=0.92, marge=1.5, z=5):
        """Pose s au premier emplacement libre parmi candidats [(x, y, ha, va), ...].
        Renvoie (Rect, indice) ; indice None si aucun n'est libre (posé au premier, le contrôle refusera)."""
        l, h = self.mesure(s, taille, coupe, interligne)
        for i, (x, y, ha, va) in enumerate(candidats):
            r = Rect.ancre(x, y, l, h, ha, va)
            if self.libre(r, proprietaire, marge):
                return self.texte(x, y, s, taille, coupe, couleur, ha, va, proprietaire, interligne, z), i
        x, y, ha, va = candidats[0]
        return self.texte(x, y, s, taille, coupe, couleur, ha, va, proprietaire, interligne, z), None

    def essayer(self, s, candidats, taille=T_ETIQUETTE, coupe="texte", couleur=ENCRE, proprietaire=None,
                interligne=0.92, marge=1.5, z=5):
        """Comme placer, mais ne pose rien si aucun emplacement n'est libre (renvoie None)."""
        l, h = self.mesure(s, taille, coupe, interligne)
        for x, y, ha, va in candidats:
            if self.libre(Rect.ancre(x, y, l, h, ha, va), proprietaire, marge):
                return self.texte(x, y, s, taille, coupe, couleur, ha, va, proprietaire, interligne, z)
        return None

    def rect(self, r, couleur, bord=None, epaisseur=0, proprietaire=None, obstacle=False, nom="", z=2):
        self.ax.add_patch(Rectangle((r.x0, r.y0), r.l, r.h, facecolor=couleur or "none",
                                    edgecolor=bord or "none", linewidth=epaisseur, zorder=z,
                                    joinstyle="miter"))
        if obstacle:
            self.obstacles.append((r, proprietaire, nom))

    def ligne(self, pts, couleur=ENCRE, epaisseur=TRAIT, tirets=None, proprietaire=None, evite=False, z=3,
              bouts="butt"):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=couleur, linewidth=epaisseur, linestyle=(0, tirets) if tirets else "-",
                     zorder=z, solid_capstyle=bouts, dash_capstyle="butt", solid_joinstyle="miter")
        if evite:
            self.traits.append((list(pts), proprietaire))

    def point(self, x, y, diametre, couleur, bord=None, z=4):
        self.ax.scatter([x], [y], s=diametre ** 2, c=couleur, edgecolors=bord or "none",
                        linewidths=1.2 if bord else 0, zorder=z, marker="o")

    def fleche(self, p, q, couleur=ENCRE, epaisseur=1.2, tete=7.0, z=3):
        """Trait de p à q terminé par une pointe triangulaire pleine (sans arrondi)."""
        dx, dy = q[0] - p[0], q[1] - p[1]
        n = math.hypot(dx, dy) or 1
        ux, uy = dx / n, dy / n
        base = (q[0] - ux * tete, q[1] - uy * tete)
        demi = tete * 0.42
        self.ligne([p, base], couleur, epaisseur, z=z)
        self.ax.add_patch(Polygon([q, (base[0] - uy * demi, base[1] + ux * demi),
                                   (base[0] + uy * demi, base[1] - ux * demi)],
                                  closed=True, facecolor=couleur, edgecolor="none", zorder=z))

    # -- fin

    def terminer(self, hauteur):
        self.H = math.ceil(hauteur)
        self.fig.set_size_inches(self.L / 72, self.H / 72)
        self.ax.set_ylim(self.H, 0)
        self.ax.set_xlim(0, self.L)

    def boite_reelle(self, art):
        """Boîte d'une ligne posée : largeur mesurée par le moteur de rendu, hauteur = montée et descente de la
        police autour de la ligne de base réelle (sans l'interligne que matplotlib ajoute à sa boîte)."""
        bb = art.get_window_extent(self.rendu)
        e = self.cible.echelle
        _, base_px = self.ax.transData.transform(art.get_position())
        base = self.H - base_px / e
        montee, descente = self.metrique(art.get_fontsize(), art._coupe)
        return Rect(bb.x0 / e, base - montee, bb.x1 / e, base + descente)

    def controler(self):
        """Problèmes de lisibilité mesurés sur le dessin final (liste vide si tout va bien)."""
        if self.H is None:
            raise RuntimeError("terminer() doit précéder controler()")
        self.fig.canvas.draw()
        self.rendu = self.fig.canvas.get_renderer()
        cadre = Rect(0, 0, self.L, self.H)
        problemes = []
        mesures = []
        for art, prop, groupe in self.textes:
            if not art.get_text().strip():
                continue
            r = self.boite_reelle(art)
            nom = art.get_text()[:40]
            if art.get_fontsize() < T_MIN - 1e-6:
                problemes.append(f"texte de {art.get_fontsize():.1f} pt affichés (minimum {T_MIN}) : « {nom} »")
            if not r.dans(cadre):
                problemes.append(f"texte hors du cadre : « {nom} »")
            mesures.append((r, prop, nom, groupe))
        for i, (a, pa, na, ga) in enumerate(mesures):
            for b, pb, nb, gb in mesures[i + 1:]:
                if ga != gb and a.croise(b, tolerance=0.5):
                    problemes.append(f"textes qui se chevauchent : « {na} » et « {nb} »")
            for o, po, no in self.obstacles:
                if (po is None or po != pa) and a.croise(o, tolerance=0.5):
                    problemes.append(f"texte posé sur {no or 'une marque'} : « {na} »")
            for pts, pt in self.traits:
                if pt is not None and pt == pa:
                    continue
                if any(segment_coupe_rect(p, q, a, marge=0.5) for p, q in zip(pts, pts[1:])):
                    problemes.append(f"un trait coupe le texte « {na} »")
                    break
        for p, q, de, vers in self.liens:
            for o, po, no in self.obstacles:
                if po not in (de, vers) and segment_coupe_rect(p, q, o, marge=0.5):
                    problemes.append(f"le lien {de} vers {vers} traverse {no or 'une boîte'}")
        return problemes

    def enregistrer(self, chemin, couleurs=64):
        self.fig.savefig(chemin, dpi=72 * self.cible.echelle, facecolor=FOND)
        plt.close(self.fig)
        im = Image.open(chemin).convert("RGB")
        attendu = self.cible.px
        if im.width != attendu:  # arrondi de matplotlib : on recale au pixel près
            im = im.resize((attendu, round(im.height * attendu / im.width)), Image.LANCZOS)
        im.quantize(colors=couleurs, method=Image.Quantize.MEDIANCUT).save(chemin, optimize=True)
        return im.width, im.height

    def fermer(self):
        plt.close(self.fig)
