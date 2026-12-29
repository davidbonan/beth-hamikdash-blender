"""Blender -b --python-exit-code 1 -P modele/beit_hamikdash_marcheur.py — écrit visite/marcheur.glb : le cohen que le visiteur accompagne, qui marche, qui court et qui se tient."""
import pathlib
import sys

import bpy

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import beit_hamikdash_gestes as G  # noqa: E402
from beit_hamikdash_visite import DOSSIER, comprimer  # noqa: E402
from figurants.bigdei_kehouna import cohen  # noqa: E402
from figurants.corps import Gabarit  # noqa: E402
from figurants.demarche import COURSE, FLANERIE, PAS, TROT, Demarche, avancer  # noqa: E402
from figurants.genere import passer_son_tour  # noqa: E402
from figurants.jupe import tailler_la_jupe  # noqa: E402
from figurants.mise_en_scene import IMAGES  # noqa: E402

COHEN = Gabarit(1.72, age=0.58)
# La visite cale le cycle sur la distance parcourue : cette durée ne compte que les poses, assez serrées pour qu'une course ne saccade pas.
DUREE_D_UN_CYCLE = 3.2
DUREE_DE_L_ATTENTE = 12.0


def enregistrer(h, nom, duree, regles_a):
    acteur = G.Acteur(h.squelette, h.sol)
    horloge = G.Horloge(duree)
    rec = G.Enregistreur(h.rig, acteur.sq, nom)
    images = round(duree * IMAGES)
    for f in range(images + 1):
        rec.image(f, acteur.sq.resoudre(regles_a(acteur, horloge, f / IMAGES))[1])
    action = rec.ecrire()
    piste = h.rig.animation_data.nla_tracks.new()
    piste.name = nom
    piste.strips.new(nom, 0, action)
    h.rig.animation_data.action = None


def au_pas_de(allure):
    demarches = {}

    def regles(acteur, horloge, t):
        demarche = demarches.setdefault(acteur, Demarche(acteur, allure))
        return avancer(demarche, t / horloge.duree % 1.0)
    return regles


def attente(acteur, horloge, t):
    return G.composer(G.debout(acteur, horloge, t), *(regle for cote in "lr" for regle in (
        G.bras_ballant(acteur, cote, ecart=0.025), G.doigts(acteur, cote))))


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = IMAGES, 1.0
    # Le visage suivant de cet âge, cohen_4 : ses pieds sont écartés, et ceux de cohen_2 sont soudés dans la maille.
    passer_son_tour("cohen", COHEN.age)
    h = tailler_la_jupe(cohen("marcheur", COHEN))
    for nom, allure in (("flanerie", FLANERIE), ("pas", PAS), ("trot", TROT), ("course", COURSE)):
        enregistrer(h, nom, DUREE_D_UN_CYCLE, au_pas_de(allure))
    enregistrer(h, "attente", DUREE_DE_L_ATTENTE, attente)
    exporter([h], DOSSIER / "marcheur.glb")


def exporter(marcheurs, glb):
    bpy.ops.object.select_all(action="DESELECT")
    for h in marcheurs:
        # Les pieds à l'origine : la visite pose chacun là où il marche.
        h.rig.location.z = -h.sol
        for objet in (h.rig, *h.rig.children):
            objet.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(glb), export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
        export_cameras=False, export_lights=False, export_extras=False, export_image_format="WEBP", export_image_quality=82,
        export_skins=True, export_influence_nb=4, export_animations=True, export_animation_mode="NLA_TRACKS",
        export_force_sampling=True, export_optimize_animation_size=True, export_def_bones=False)
    comprimer(glb, ("-af", str(IMAGES)))
    print(f"\n{glb.name} {glb.stat().st_size / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
