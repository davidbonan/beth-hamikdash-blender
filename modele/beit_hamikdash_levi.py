"""Le Lévi de référence (execution_photorealisme.md, chantier 6) : un des Léviim du Doukhan, kinor en main, rendu dans Cycles
à côté du figurant de la visite, au soleil, à l'ombre et dans une salle.

    $BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_levi.py -- <dossier> [--echantillons n] [--seulement soleil,ombre,salle]
    $BLENDER -b -P modele/beit_hamikdash_levi.py -- --enregistrer <levi.blend>   # le nouveau seul, en jeu, pour le contrôle d'intersections

Les deux sont le leviim_6 de la visite, à son gabarit : le nouveau porte une kutonet taillée, cousue et tombée sur lui
(tenues.levi_cousu), l'ancien la coque générée que la visite montre (tenues.levi). Même gabarit, même geste, même instant, même lumière que la référence du banc.
"""
import math
import pathlib
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
for _module in [nom for nom in sys.modules if nom.split(".")[0] == "figurants"]:
    del sys.modules[_module]

import beit_hamikdash_gestes as G  # noqa: E402
import beit_hamikdash_reference as R  # noqa: E402
from beit_hamikdash_visite import AMA, Z_AZ  # noqa: E402
from figurants import couture as C  # noqa: E402
from figurants.mise_en_scene import _rayon_sol, placement, repere_kinor, tenir  # noqa: E402
from figurants.role import gabarit_de_musicien  # noqa: E402
from figurants.tenues import levi, levi_cousu  # noqa: E402
from figurants.troupes.figures_tamid import roles_du_tamid  # noqa: E402
from figurants.ustensiles import kinor  # noqa: E402

NOM, FIN = "leviim_6", 130
ROLE = next(r for r in roles_du_tamid() if r.nom == NOM)
# La place du Lévi (repère Blender), l'œil qui le regarde (repère de la visite) et l'exposition que la visite y prend (banc p1_F).
PLACES = {
    "soleil": dict(ou=(ROLE.ou[0] * AMA, ROLE.ou[1] * AMA), oeil=(-8.3, 1.55, 4.6), cap=ROLE.cap, exposition=0.68),
    "ombre": dict(ou=(-58.25, 26.7), oeil=(-55.0, 1.55, -28.0), vers_l_oeil=True, exposition=0.738),
    "salle": dict(ou=(-70.99, 31.5), oeil=(-70.99, 1.55, -28.32), vers_l_oeil=True, exposition=3.33),
}


def jouer(h):
    a = G.Acteur(h.squelette, h.sol)
    C.cle_de_pose(h.rig, a.sq.resoudre(ROLE.geste(h, a, G.Horloge(ROLE.duree), 0.0))[1], FIN)
    return h


def tenir_le_kinor(h):
    return tenir(h, "kinor", lambda mm, r: kinor(mm, r, 1.0), "spine_03", repere_kinor(h, 1.0))


def batir_le_nouveau():
    debut = time.time()
    gabarit = gabarit_de_musicien(NOM)
    h = levi_cousu(NOM, gabarit, gris=gabarit.age > 0.72, tenir=tenir_le_kinor)
    print(f"  {NOM} cousu en {time.time() - debut:.0f} s", flush=True)
    return jouer(h)


def batir_l_ancien():
    gabarit = gabarit_de_musicien(NOM)
    h = levi(f"{NOM}_ancien", gabarit, gris=gabarit.age > 0.72)
    tenir_le_kinor(h)
    return jouer(h)


def poser(h, place, sol):
    x, y = place["ou"]
    oeil = R.en_repere_blender(place["oeil"])
    direction = (oeil.to_2d() - Vector((x, y))).normalized() if place.get("vers_l_oeil") else Vector(
        (math.cos(math.radians(place["cap"])), math.sin(math.radians(place["cap"]))))
    h.rig.matrix_world = placement(x, y, sol, direction, h.sol)
    return Vector((x, y, sol))


def visible(h, montre):
    for o in [h.rig, *h.rig.children_recursive]:
        o.hide_render = not montre


def enregistrer(chemin):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    batir_le_nouveau()
    bpy.context.scene.frame_set(FIN)
    bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path(chemin).resolve()))


def main():
    if R.option("--enregistrer"):
        return enregistrer(R.option("--enregistrer"))
    arguments = sys.argv[sys.argv.index("--") + 1:]
    dossier = pathlib.Path(arguments[0]).resolve()
    dossier.mkdir(parents=True, exist_ok=True)
    lieux = (R.option("--seulement") or ",".join(PLACES)).split(",")
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.timeline_markers.clear()
    R.preparer_le_rendu(scene, (1280, 800))
    nouveau = batir_le_nouveau()
    ancien = batir_l_ancien()
    scene.frame_set(FIN)
    for lieu in lieux:
        place = PLACES[lieu]
        for h in (ancien, nouveau):
            h.rig.location = (0.0, 0.0, -500.0)
        bpy.context.view_layer.update()
        sol = _rayon_sol(*place["ou"], Z_AZ * AMA + 2.0)
        for qui, h in (("ancien", ancien), ("nouveau", nouveau)):
            pied = poser(h, place, sol)
            visible(nouveau, h is nouveau)
            visible(ancien, h is ancien)
            poitrine = pied + Vector((0.0, 0.0, 1.25))
            oeil = R.en_repere_blender(place["oeil"])
            for vue, (recul, focale) in {"visite": (None, 35), "2m": (2.2, 50)}.items():
                depart = oeil if recul is None else poitrine + (oeil - poitrine).normalized() * recul + Vector((0, 0, 0.3))
                cadrage = {"id": f"{lieu}_{vue}_{qui}", "focale": focale,
                           "position": [depart.x, depart.z, -depart.y], "cible": [poitrine.x, poitrine.z, -poitrine.y]}
                R.rendre(scene, cadrage, dossier, place["exposition"])
                print(f"  {cadrage['id']} rendu", flush=True)


main()
