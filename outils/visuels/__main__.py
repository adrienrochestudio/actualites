"""Dessin d'un bloc isolé, pour la mise au point : python3 outils/visuels bloc.json dossier/ [--langue pt]."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import visuels  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("bloc")
a.add_argument("dossier")
a.add_argument("--langue", default="fr", choices=["fr", "pt"])
x = a.parse_args()
os.makedirs(x.dossier, exist_ok=True)
blocs = json.load(open(x.bloc, encoding="utf-8"))
for i, b in enumerate(blocs if isinstance(blocs, list) else [blocs]):
    try:
        print(json.dumps(visuels.dessiner(b, x.dossier, f"{b.get('type')}-{i}", x.langue), ensure_ascii=False))
    except visuels.VisuelIllisible as exc:
        sys.exit(f"ERREUR : {b.get('type')} {i} : {exc}")
