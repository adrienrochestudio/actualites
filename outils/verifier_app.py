#!/usr/bin/env python3
"""Cohérence des types de blocs entre le contrat et les deux apps.

Lit la liste des types de blocs dans FORMAT.md (sections « Blocs de texte », « Blocs d'image »,
ligne « Types : » des visuels de données), puis échoue si un type n'est pas :
- traité par un `case "..."` de rendu.js (app web) ;
- traité par un `case "..."` de natif/Sources/Vues.swift (app Mac) ;
- présent dans Bloc.typesAffiches (natif/Sources/Modele.swift), liste utilisée par le contrôle de la CI Mac.
Échoue aussi si un type de Bloc.typesAffiches n'a pas de `case` dans Vues.swift, et si les exemples
de natif/Controle/exemples/ ne couvrent pas tous les types du contrat.

Usage : python3 outils/verifier_app.py   (depuis n'importe quel dossier ; aucune dépendance)
"""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FORMAT = RACINE / "FORMAT.md"
RENDU = RACINE / "rendu.js"
VUES = RACINE / "natif" / "Sources" / "Vues.swift"
MODELE = RACINE / "natif" / "Sources" / "Modele.swift"
EXEMPLES = RACINE / "natif" / "Controle" / "exemples"

SECTIONS_BLOCS = ("blocs de texte", "blocs d'image")
SECTION_VISUELS = "visuels de données"


def types_du_contrat(texte: str) -> list[str]:
    """Types déclarés dans FORMAT.md, dans l'ordre du document."""
    types: list[str] = []
    section = ""
    for ligne in texte.splitlines():
        titre = re.match(r"^##\s+(.+?)\s*(\(.*\))?\s*$", ligne)
        if titre:
            section = titre.group(1).strip().lower()
            continue
        if section in SECTIONS_BLOCS:
            m = re.match(r"^-\s+`([a-z_]+)`\s*:", ligne)
            if m:
                types.append(m.group(1))
        elif section.startswith(SECTION_VISUELS) and ligne.startswith("Types :"):
            types += re.findall(r"`([a-z_]+)`", ligne)
    vus: set[str] = set()
    return [t for t in types if not (t in vus or vus.add(t))]


def types_des_case(texte: str) -> set[str]:
    """Chaînes citées dans les `case` d'un switch (JavaScript ou Swift) : `case "a":`, `case "a", "b" where ...:`,
    et les listes de Swift réparties sur plusieurs lignes."""
    trouves: set[str] = set()
    for m in re.finditer(r'\bcase\s+("[^:{};]*?):', texte):
        trouves.update(re.findall(r'"([a-z_]+)"', m.group(1)))
    return trouves


def liste_swift(texte: str, nom: str) -> set[str] | None:
    """Chaînes de la déclaration `static let {nom}: Set<String> = [ ... ]`."""
    m = re.search(r"static\s+let\s+" + nom + r"\s*:\s*Set<String>\s*=\s*\[(.*?)\]", texte, re.S)
    return set(re.findall(r'"([a-z_]+)"', m.group(1))) if m else None


def types_des_exemples() -> set[str]:
    def parcourir(blocs):
        for b in blocs or []:
            if isinstance(b, dict):
                yield b.get("type", "")
                yield from parcourir(b.get("blocs"))

    vus: set[str] = set()
    for f in sorted(EXEMPLES.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for a in d.get("rubriques", []) + d.get("sujets", []):
            vus.update(parcourir(a.get("blocs")))
    return vus


def main() -> int:
    erreurs: list[str] = []
    contrat = types_du_contrat(FORMAT.read_text(encoding="utf-8"))
    if len(contrat) < 5:
        print(f"FORMAT.md : seulement {len(contrat)} types lus ({', '.join(contrat)}), lecture du contrat à revoir.")
        return 1

    web = types_des_case(RENDU.read_text(encoding="utf-8"))
    mac = types_des_case(VUES.read_text(encoding="utf-8"))
    modele = MODELE.read_text(encoding="utf-8")
    affiches = liste_swift(modele, "typesAffiches")
    visuels = liste_swift(modele, "visuels")
    if affiches is None:
        erreurs.append("Modele.swift : déclaration Bloc.typesAffiches introuvable")
        affiches = set()

    for t in contrat:
        if t not in web:
            erreurs.append(f"rendu.js : type « {t} » sans case")
        if t not in mac:
            erreurs.append(f"Vues.swift : type « {t} » sans case")
        if t not in affiches:
            erreurs.append(f"Modele.swift : type « {t} » absent de Bloc.typesAffiches")
    for t in sorted(affiches - mac - set(contrat)):
        erreurs.append(f"Vues.swift : type « {t} » déclaré affiché (typesAffiches) mais sans case")
    for t in sorted((visuels or set()) - affiches):
        erreurs.append(f"Modele.swift : visuel « {t} » absent de Bloc.typesAffiches")

    exemples = types_des_exemples()
    for t in contrat:
        if t not in exemples:
            erreurs.append(f"natif/Controle/exemples : aucun bloc « {t} »")

    print(f"Contrat : {len(contrat)} types ({' '.join(contrat)})")
    if erreurs:
        print(f"ÉCHEC : {len(erreurs)} écart(s)")
        for e in erreurs:
            print(f"  - {e}")
        return 1
    print("OK : chaque type est traité par rendu.js, Vues.swift et Bloc.typesAffiches, et couvert par les exemples.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
