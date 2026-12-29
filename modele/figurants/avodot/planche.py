"""La planche de contrôle d'une avoda : ses gestes photographiés sur le sol relevé, image après image, pour juger ce qu'aucune mesure ne dit."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..maillage import Maillage

COTE = 360
RECUL = 3.4


def _sol_en_scene(sommets, triangles):
    me = bpy.data.meshes.new("sol")
    me.from_pydata(sommets.tolist(), [], triangles.tolist())
    objet = bpy.data.objects.new("sol", me)
    bpy.context.scene.collection.objects.link(objet)
    pierre = bpy.data.materials.new("sol")
    pierre.diffuse_color = (0.72, 0.66, 0.56, 1.0)
    me.materials.append(pierre)


def _studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light, scene.display.shading.color_type = "STUDIO", "TEXTURE"
    scene.display.shading.show_cavity = scene.display.shading.show_shadows = True
    scene.render.resolution_x = scene.render.resolution_y = COTE
    scene.render.image_settings.file_format = "PNG"
    camera = bpy.data.objects.new("oeil", bpy.data.cameras.new("oeil"))
    camera.data.lens = 40.0
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def _viser(camera, cible, cap, recul):
    oeil = cible + Vector((math.cos(cap) * recul, math.sin(cap) * recul, 0.6 * recul / RECUL))
    camera.matrix_world = Matrix.Translation(oeil) @ (cible - oeil).to_track_quat("-Z", "Y").to_matrix().to_4x4()


def _corps_de(avoda):
    """Un corps par joueur : tous partagent l'ossature, et la scène n'en porte qu'un."""
    premier = avoda.joueurs[0].h.rig
    corps = [premier]
    for joueur in avoda.joueurs[1:]:
        rig = premier.copy()
        rig.name = f"planche_{joueur.nom}"
        bpy.context.scene.collection.objects.link(rig)
        for peau in premier.children:
            copie = peau.copy()
            copie.parent = rig
            next(m for m in copie.modifiers if m.type == "ARMATURE").object = rig
            bpy.context.scene.collection.objects.link(copie)
        corps.append(rig)
    for k, rig in enumerate(corps):
        for peau in rig.children:
            peau.hide_render = int(peau.name.partition("visage_")[2][0]) != k % 3
    return corps


def _poser(joueur, rig, t):
    place, _, bases = joueur.en_scene(min(t, joueur.t))
    rig.matrix_world = place
    for nom, base in bases.items():
        rig.pose.bones[nom].matrix_basis = base


def _objets_de(avoda):
    objets = {}
    for chose in avoda.choses:
        mm = chose.construire()
        objets[chose.nom] = _maille(chose.nom, mm) if isinstance(mm, Maillage) else mm
        bpy.context.scene.collection.objects.link(objets[chose.nom])
    return objets


def _maille(nom, mm):
    from ..habillage import materiau_de, objet_du_maillage
    return objet_du_maillage(mm, nom, materiau_de(mm))


def photographier(avoda, instants, sol, chemin, angle=math.radians(55.0)):
    """Une vignette par (rang du joueur, instant), de trois quarts devant lui ; `chemin` reçoit la planche."""
    _sol_en_scene(*sol)
    camera, objets, corps, vignettes = _studio(), _objets_de(avoda), _corps_de(avoda), []
    for rang, t in instants:
        for joueur, rig in zip(avoda.joueurs, corps):
            _poser(joueur, rig, t)
        for chose in avoda.choses:
            objets[chose.nom].matrix_world = chose.matrice_a(t)
            objets[chose.nom].hide_render = not chose.est_visible(t)
        place = corps[rang].matrix_world
        devant = place.to_3x3() @ Vector((0.0, -1.0, 0.0))
        _viser(camera, place.translation + Vector((0.0, 0.0, 0.9)), math.atan2(devant.y, devant.x) + angle, avoda.recul)
        bpy.context.scene.render.filepath = f"{chemin}.vignette.png"
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(bpy.context.scene.render.filepath)
        vignettes.append(np.array(image.pixels[:]).reshape(COTE, COTE, 4))
        bpy.data.images.remove(image)
    _assembler(vignettes, chemin)


def _assembler(vignettes, chemin, colonnes=6):
    rangs = math.ceil(len(vignettes) / colonnes)
    planche = np.ones((rangs * COTE, colonnes * COTE, 4))
    for k, vignette in enumerate(vignettes):
        haut, gauche = (rangs - 1 - k // colonnes) * COTE, (k % colonnes) * COTE
        planche[haut:haut + COTE, gauche:gauche + COTE] = vignette
    image = bpy.data.images.new("planche", colonnes * COTE, rangs * COTE)
    image.pixels = planche.ravel()
    image.filepath_raw, image.file_format = str(chemin), "PNG"
    image.save()
