"""La lumière des portes que les avodot ferment. Le décor les montre ouvertes, et le dos d'un vantail rabattu cuit noir contre son mur : c'est lui qu'on voit, la porte close.

$BLENDER -b modele/beit_hamikdash.blend --python-exit-code 1 -P modele/beit_hamikdash_portes_fermees.py
    écrit visite/lumiere_des_portes/<concept>.webp, la carte du décor puis une case par place des vantaux, et visite/lumiere_des_portes.json.
    À refaire après une recuisson de ces concepts, ou quand un vantail d'avodot.json change."""
import json
import math
import pathlib
import sys
import tempfile
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import beit_hamikdash_occlusion as cuisson  # noqa: E402
from beit_hamikdash_collees import separer_collees  # noqa: E402
from beit_hamikdash_depliage import deplier  # noqa: E402
from beit_hamikdash_prendre_en_pose import etaler  # noqa: E402
from beit_hamikdash_recuisson import empreinte, verrou  # noqa: E402
from beit_hamikdash_reference import lampes_de_la_visite  # noqa: E402
from beit_hamikdash_visite import DOSSIER, concepts, concepts_d_un_jour, rassembler  # noqa: E402

CARTES, FICHE = DOSSIER / "lumiere_des_portes", DOSSIER / "lumiere_des_portes.json"
# De la visite, y vers le haut, à Blender.
VERS_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
# Une salle close : comme SALLES_CLOSES, le grain y resterait.
SEUIL = 0.005
AU_MILLIMETRE = 1e-3


def places_des_vantaux():
    """{concept: {place fermée: [(nom, pièce)]}} : la même porte, d'une avoda à l'autre, ne se cuit qu'une fois."""
    places = {}
    for fiche in json.loads((DOSSIER / "avodot.json").read_text(encoding="utf-8")).values():
        for nom, piece in fiche["pieces"].items():
            if "ferme" in piece:
                (concept, _), = piece["boites"].items()
                places.setdefault(concept, {}).setdefault(tuple(piece["ferme"]["place"]), []).append((nom, piece))
    return places


def faces_de(obj, piece):
    """Celles que la visite détache (pieces_du_decor.js) : tenues par une boîte, sans être d'un voisin."""
    (boites,), (laisse,) = piece["boites"].values(), piece["laisse"].values() or ([],)
    monde = np.array(obj.matrix_world)
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ monde[:3, :3].T + monde[:3, 3]
    co = np.stack([co[:, 0], co[:, 2], -co[:, 1]], axis=1)
    au_voisin = np.zeros(len(co), dtype=bool)
    for coin in laisse:
        au_voisin |= np.linalg.norm(co - coin, axis=1) < AU_MILLIMETRE
    dedans = [((co >= bas) & (co <= haut)).all(axis=1) for bas, haut in boites]
    return {f.index for f in obj.data.polygons
            if any(d[list(f.vertices)].all() for d in dedans) and not au_voisin[list(f.vertices)].all()}


def en_cases(obj, places):
    """[[(place, faces, noms)]] : dans une case, aucune face n'est à deux places."""
    cases = []
    for place, pieces in places.items():
        faces = set().union(*(faces_de(obj, piece) for _, piece in pieces))
        libre = next((case for case in cases if not any(faces & prises for _, prises, _ in case)), None)
        if libre is None:
            cases.append(libre := [])
        libre.append((place, faces, [nom for nom, _ in pieces]))
    return cases


def fermer(obj, place, faces):
    """Le vantail seul, sur sa baie. Il reçoit ce que reçoivent les murs autour de lui, cuits porte ouverte, et n'y ajoute aucune ombre."""
    me = obj.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in faces], context="FACES")
    bm.to_mesh(me)
    bm.free()
    la = VERS_BLENDER @ Matrix([place[k::4] for k in range(4)]) @ VERS_BLENDER.inverted() @ obj.matrix_world
    me.transform(la)
    if la.is_negative:
        me.flip_normals()
    ferme = bpy.data.objects.new(f"{obj.name}_ferme", me)
    ferme.visible_diffuse = ferme.visible_glossy = ferme.visible_shadow = ferme.visible_transmission = False
    bpy.context.scene.collection.objects.link(ferme)
    return ferme


def cuire_le_vantail(ferme, taille, sources):
    """(irradiance, texels écrits)"""
    bpy.ops.object.select_all(action="DESELECT")
    ferme.select_set(True)
    bpy.context.view_layer.objects.active = ferme
    irradiance, _ = cuisson.cuire_lumiere_de(ferme, taille, (sources, SEUIL, ()))
    image = bpy.data.images.new("ecrits", taille, taille, float_buffer=True, is_data=True)
    ecrits = cuisson.cuire(ferme, image, type="NORMAL", normal_space="OBJECT")[..., :3].sum(axis=-1) > 0.05
    bpy.data.images.remove(image)
    return irradiance, ecrits


def cuire_la_case(fermes, taille, sources):
    carte, ecrits = np.zeros((taille, taille, 3)), np.zeros((taille, taille), dtype=bool)
    for ferme, noms in fermes:
        irradiance, siens = cuire_le_vantail(ferme, taille, sources)
        bpy.data.objects.remove(ferme)
        carte[siens] = irradiance[siens]
        ecrits |= siens
        print(f"  {', '.join(noms)} : médiane {np.median(irradiance[siens].mean(axis=-1)):.2f}", flush=True)
    return etaler(carte, ecrits)


def lire_la_carte(lue, taille):
    """L'irradiance d'une carte du décor, à la taille où elle fut cuite."""
    image = bpy.data.images.load(str(DOSSIER / lue["carte"]))
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    srgb = pixels.reshape(image.size[1], image.size[0], -1)[..., :3]
    bpy.data.images.remove(image)
    racine = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    fois = taille // srgb.shape[0]
    return (racine ** 2 * lue["echelle"]).repeat(fois, axis=0).repeat(fois, axis=1)


def assembler(cartes):
    """Côte à côte, au plus carré : ([colonnes, rangées], l'image). La première est en haut à gauche, et Blender compte les lignes d'en bas."""
    colonnes = math.ceil(math.sqrt(len(cartes)))
    rangees = math.ceil(len(cartes) / colonnes)
    vides = [np.zeros_like(cartes[0])] * (colonnes * rangees - len(cartes))
    lignes = [np.concatenate([*cartes, *vides][r * colonnes:(r + 1) * colonnes], axis=1) for r in range(rangees)]
    return [colonnes, rangees], np.concatenate(lignes[::-1], axis=0)


def concepts_a_portes(places):
    """La scène de l'export, telle que l'éclairent les cartes servies : [(concept, objet, taille)] et les sources."""
    fusionnes, _, _ = rassembler(concepts())
    for ident in concepts_d_un_jour() & fusionnes.keys():
        fusionnes[ident].hide_render = True
    choisis = list(cuisson.retenus(fusionnes))
    separer_collees([obj for _, obj, _ in choisis])
    lampes = lampes_de_la_visite()
    reglages = cuisson.reglages_de_la_lumiere(lampes)
    empreintes = json.loads((DOSSIER / "reperes.json").read_text(encoding="utf-8"))["empreintes"]
    a_portes = [(ident, obj, taille) for ident, obj, taille in choisis if ident in places]
    for ident, obj, taille in a_portes:
        if empreinte(obj, taille, cuisson.reglages_du_concept(ident, reglages, lampes)) != empreintes[ident]:
            raise SystemExit(f"{ident} a changé depuis sa cuisson : le recuire d'abord")
    cuisson.preparer_cycles()
    return a_portes, cuisson.eclairer(bpy.context.scene, lampes)


def main():
    debut = time.time()
    places = places_des_vantaux()
    du_decor = json.loads((DOSSIER / "reperes.json").read_text(encoding="utf-8"))["lumiere"]
    a_portes, sources = concepts_a_portes(places)
    fiche = {}
    CARTES.mkdir(exist_ok=True)
    for ident, obj, taille in a_portes:
        deplier(obj, 2 * taille)
        cases = en_cases(obj, places[ident])
        fermes = [[(fermer(obj, place, faces), noms) for place, faces, noms in vantaux] for vantaux in cases]
        cartes = [lire_la_carte(du_decor[ident], 2 * taille), *(cuire_la_case(case, 2 * taille, sources) for case in fermes)]
        forme, atlas = assembler(cartes)
        with tempfile.TemporaryDirectory() as brut:
            lecture = cuisson.ecrire_lumiere(atlas, CARTES / f"{ident}.webp", pathlib.Path(brut))
        fiche[ident] = {"carte": f"{CARTES.name}/{ident}.webp", "canal": du_decor[ident]["canal"], **lecture,
                        "echelle_du_decor": du_decor[ident]["echelle"], "cases": forme,
                        "places": {nom: rang for rang, vantaux in enumerate(cases, 1) for _, _, noms in vantaux for nom in noms}}
    FICHE.write_text(json.dumps(fiche, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(fiche)} concepts, {sum(len(p) for p in places.values())} portes fermées en {time.time() - debut:.0f} s")


if __name__ == "__main__":
    # Deux Cycles à la fois saturent la mémoire de Metal, et la carte sort noire sans que rien n'échoue.
    with verrou():
        main()
