"""$BLENDER -b modele/beit_hamikdash.blend --python-exit-code 1 -P modele/beit_hamikdash_sondes_du_sol.py — écrit visite/lumiere_du_sol.json.

La lumière que reçoit le cohen qu'on accompagne, partout où il peut aller : une sonde (beit_hamikdash_sondes.py) par cellule de
visite/visibilite.json, sur le Har HaBayit. À refaire quand la lumière cuite du décor l'est.
"""
import base64
import json
import pathlib
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import beit_hamikdash_occlusion as cuisson  # noqa: E402
from beit_hamikdash_recuisson import verrou  # noqa: E402
from beit_hamikdash_reference import garder_la_visite, lampes_de_la_visite  # noqa: E402
from beit_hamikdash_sondes import irradiances  # noqa: E402
from beit_hamikdash_visite import DOSSIER  # noqa: E402

# Les mêmes que CELLULE dans visite/visibilite.js, et OEIL dans visite/marche.js.
COTE, OEIL = 3.84, 1.55
SONDES_PAR_IMAGE = 1000
# Un octet par canal, sur une racine : l'œil lit les ombres plus finement que les clairs.
PLAFOND = 6.0


def cellules_du_har_habayit():
    cellules = json.loads((DOSSIER / "visibilite.json").read_text())["cellules"]
    enceinte = json.loads((DOSSIER / "reperes.json").read_text())["emprises"]["mur_har_habayit"]
    (x0, _, z0), (x1, _, z1) = enceinte["min"], enceinte["max"]
    retenues = {}
    for cle, (bas, *_reste) in cellules.items():
        i, _, k = map(int, cle.split(","))
        x, z = (i + 0.5) * COTE, (k + 0.5) * COTE
        if x0 < x < x1 and z0 < z < z1:
            retenues[cle] = (x, -z, bas - OEIL)
    return retenues


def main():
    debut = time.time()
    scene = bpy.context.scene
    garder_la_visite(scene)
    cuisson.preparer_cycles()
    sources = cuisson.eclairer(scene, lampes_de_la_visite())
    cellules = cellules_du_har_habayit()
    points = list(cellules.values())
    recu = np.concatenate([irradiances(points[k:k + SONDES_PAR_IMAGE], sources) for k in range(0, len(points), SONDES_PAR_IMAGE)])
    # Au milieu d'un mur la sonde est noire : ses voisines parlent pour elle.
    vives = recu.max(axis=(1, 2)) > 0.01
    octets = np.round(255 * np.sqrt(np.clip(recu[vives] / PLAFOND, 0.0, 1.0))).astype(np.uint8)
    chemin = DOSSIER / "lumiere_du_sol.json"
    chemin.write_text(json.dumps({
        "cote": COTE, "plafond": PLAFOND, "cellules": " ".join(cle for cle, vive in zip(cellules, vives) if vive),
        "recu": base64.b64encode(octets.tobytes()).decode(),
    }), encoding="utf-8")
    print(f"{int(vives.sum())} sondes sur {len(points)}, plus claire {recu.max():.2f}, {chemin.stat().st_size / 1e3:.0f} Ko, {time.time() - debut:.0f} s")


if __name__ == "__main__":
    with verrou():
        main()
