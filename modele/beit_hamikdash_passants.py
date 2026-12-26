"""Blender -b --python-exit-code 1 -P modele/beit_hamikdash_passants.py — écrit visite/passants.glb : ceux qui marchent dans les rues de la vieille ville."""
import pathlib
import sys

import bpy

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from beit_hamikdash_marcheur import DUREE_DU_PAS, enregistrer, exporter, pas  # noqa: E402
from beit_hamikdash_visite import DOSSIER  # noqa: E402
from figurants.corps import Gabarit  # noqa: E402
from figurants.drape import eclaircir_la_peau, passer_la_teinture  # noqa: E402
from figurants.genere import passer_son_tour  # noqa: E402
from figurants.mise_en_scene import IMAGES  # noqa: E402
from figurants.tenues import fidele  # noqa: E402
from figurants.troupes.figures_hakhel import femme  # noqa: E402

AGE_MUR = 0.62


# Tous juifs, et reconnaissables de loin : la kippa, le talith et ses tzitzit, la femme mariée sous son voile (Ketoubot 7:6).
def passants():
    # israelite_kippa_2 marche en tunique courte : ses jambes nues se liraient de trop près.
    passer_son_tour("israelite_kippa", AGE_MUR)
    yield fidele("passant_1", "costume", Gabarit(1.76, age=AGE_MUR))
    yield fidele("passant_2", "costume", Gabarit(1.71, age=AGE_MUR))
    yield fidele("passant_3", "costume", Gabarit(1.73, age=0.68), tete="talith")
    yield femme("passant_4", Gabarit(1.62, age=0.66))


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = IMAGES, 1.0
    tous = list(passants())
    for h in tous:
        corps = next(o for o in h.rig.children if o.name.endswith("_genere"))
        passer_la_teinture(corps)
        eclaircir_la_peau(corps)
        enregistrer(h, h.nom, DUREE_DU_PAS, pas)
    exporter(tous, DOSSIER / "passants.glb")


if __name__ == "__main__":
    main()
