"""$BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_sondes.py -- [figures figures_tamid:leviim …] — écrit `lumiere` et `cartes` dans visite/<troupe>.json.
`<troupe>:<concept>` ne cuit que les figurants de ce concept, et laisse aux autres ce qu'ils avaient.

Ce que le ciel et les murs envoient là où chaque figurant se tient, ses mêmes sources et sa même passe que la lumière cuite du
décor : l'irradiance reçue par les six faces d'un cube à hauteur de poitrine, +x -x +y -y +z -z en repère de la visite. Le
soleil et les lampes n'y sont que par leurs rebonds. Un figurant qui marche prend la moyenne de son trajet.

Un figurant pris en pose (figurants/pris_en_pose.py) ne quitte guère la sienne : la même lumière se cuit sur sa maille, avec les
ombres qu'il se fait, la coiffe sur le front et la barbe sur le cou, dans visite/lumiere_des_figurants/<nom>.webp. À refaire dès
que beit_hamikdash_prendre_en_pose.py a refait son atlas.
"""
import json
import pathlib
import sys
import tempfile
import time

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import beit_hamikdash_occlusion as cuisson  # noqa: E402
from beit_hamikdash_figures import TROUPES  # noqa: E402
from beit_hamikdash_recuisson import verrou  # noqa: E402
from beit_hamikdash_reference import garder_la_visite, lampes_de_la_visite  # noqa: E402
from beit_hamikdash_prendre_en_pose import RUGOSITE, etaler  # noqa: E402
from beit_hamikdash_visite import AMA, DOSSIER  # noqa: E402
from figurants.animation import place_en_pose  # noqa: E402
from figurants.danse import Hora  # noqa: E402
from figurants.mise_en_scene import _rayon_sol  # noqa: E402
from figurants.role import EN_POSE, Objet  # noqa: E402

POITRINE = 1.2
ECHANTILLONS_D_UNE_POSE = 256
DEMI_COTE = 0.10
POINTS_D_UN_TRAJET = 8
TEXELS_PAR_FACE = 4
CARTES = DOSSIER / "lumiere_des_figurants"
# Cuite au double, ecrire_lumiere la réduit.
COTE_CUIT = 1536
# Ce que la chair laisse passer, en mètres : le rouge loin, le bleu à peine.
LUMA = np.array([0.2126, 0.7152, 0.0722])
RAYON_DANS_LA_PEAU = (0.0037, 0.0014, 0.0007)
ECART_DE_RUGOSITE = 0.06
# Repère Blender des six directions de la visite : (x, y, z) three = (x, -z, y) Blender.
DIRECTIONS = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0))


def places_de(role):
    """Les points du sol, en mètres, où le figurant se tient."""
    if role.trajet is None:
        x, y, z = (c * AMA for c in role.ou)
        return [(x, y, z if role.sol_porte else _rayon_sol(x, y, z))]
    haut = role.sol_haut * AMA
    if isinstance(role.trajet, Hora):
        points = [role.trajet.centre]
    else:
        points = [role.trajet.en(role.trajet.longueur * k / POINTS_D_UN_TRAJET) for k in range(POINTS_D_UN_TRAJET)]
    return [(p.x, p.y, _rayon_sol(p.x, p.y, haut)) for p in points]


def cubes_en(points):
    sommets, faces, uvs = [], [], []
    colonnes = len(points)
    for k, (x, y, z) in enumerate(points):
        centre = np.array([x, y, z + POITRINE])
        for f, direction in enumerate(np.array(DIRECTIONS, dtype=float)):
            u = np.roll(np.abs(direction), 1)
            v = np.cross(direction, u)
            base = len(sommets)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                sommets.append(tuple(centre + DEMI_COTE * (direction + a * u + b * v)))
                uvs.append(((k + (a + 1) / 2) / colonnes, (f + (b + 1) / 2) / 6))
            faces.append((base, base + 1, base + 2, base + 3))
    me = bpy.data.meshes.new("sondes")
    me.from_pydata(sommets, [], faces)
    couche = me.uv_layers.new(name=cuisson.COUCHE)
    couche.data.foreach_set("uv", [c for p in me.polygons for s in p.vertices for c in uvs[s]])
    mat = bpy.data.materials.new("sonde")
    mat.use_nodes = True
    me.materials.append(mat)
    objet = bpy.data.objects.new("sondes", me)
    bpy.context.scene.collection.objects.link(objet)
    bpy.ops.object.select_all(action="DESELECT")
    objet.select_set(True)
    bpy.context.view_layer.objects.active = objet
    return objet


def irradiance_sur(objet, image, sources):
    """La passe Diffuse sans couleur rend E/π."""
    for source in sources:
        source.hide_render = False
    recu = cuisson.cuire(objet, image, type="DIFFUSE", pass_filter={"INDIRECT"})[..., :3].copy()
    for source in sources:
        source.hide_render = True
    recu += cuisson.cuire(objet, image, type="DIFFUSE", pass_filter={"DIRECT"})[..., :3]
    return np.pi * recu


def irradiances(points, sources):
    """(points, 6, 3), dans l'unité des cartes de visite/lumiere/."""
    objet = cubes_en(points)
    n = TEXELS_PAR_FACE
    image = bpy.data.images.new("sondes", n * len(points), n * 6, float_buffer=True, is_data=True)
    recu = irradiance_sur(objet, image, sources)
    bpy.data.objects.remove(objet)
    return recu.reshape(6, n, len(points), n, 3).mean(axis=(1, 3)).transpose(1, 0, 2)


def peau_de(materiau):
    """L'entrée du matériau qui dit combien il laisse passer, branchée sur la peau seule."""
    arbre = materiau.node_tree
    bsdf = next(n for n in arbre.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    est_peau = arbre.nodes.new("ShaderNodeMath")
    est_peau.operation = "COMPARE"
    est_peau.inputs[1].default_value, est_peau.inputs[2].default_value = RUGOSITE["peau"], ECART_DE_RUGOSITE
    arbre.links.new(bsdf.inputs["Roughness"].links[0].from_socket, est_peau.inputs[0])
    dose = arbre.nodes.new("ShaderNodeMath")
    dose.operation = "MULTIPLY"
    dose.inputs[1].default_value = 1.0
    arbre.links.new(est_peau.outputs[0], dose.inputs[0])
    arbre.links.new(dose.outputs[0], bsdf.inputs["Subsurface Weight"])
    bsdf.inputs["Subsurface Radius"].default_value = RAYON_DANS_LA_PEAU
    bsdf.inputs["Subsurface Scale"].default_value = 1.0
    return dose.inputs[1]


def sans_metal(materiau):
    """L'or ne diffuse rien : la passe Diffuse l'aurait cuit en noir."""
    metal = next(n for n in materiau.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Metallic"]
    for lien in list(metal.links):
        materiau.node_tree.links.remove(lien)
    metal.default_value = 0.0


def texels_de_peau(materiau):
    bsdf = next(n for n in materiau.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    carte = bsdf.inputs["Roughness"].links[0].from_node.inputs[0].links[0].from_node.image
    rugosite = np.empty(len(carte.pixels), dtype=np.float32)
    carte.pixels.foreach_get(rugosite)
    rangs = np.arange(COTE_CUIT) * carte.size[0] // COTE_CUIT
    return np.abs(rugosite.reshape(carte.size[1], carte.size[0], -1)[rangs][:, rangs, 1] - RUGOSITE["peau"]) < ECART_DE_RUGOSITE


def poser_la_pose(role):
    """Le figurant à sa place dans le Temple ; rend son corps."""
    h = role.batir()
    h.rig.matrix_world = place_en_pose(role, places_de(role)[0][2])
    bpy.context.view_layer.update()
    corps = next(o for o in h.rig.children if o.name.endswith("_corps"))
    corps.data.uv_layers[0].name = cuisson.COUCHE
    return corps


def cuire_la_pose(role, sources):
    """La lumière du lieu sur la maille même du figurant ; rend ce que la visite en lit."""
    scene = bpy.context.scene
    corps = poser_la_pose(role)
    bpy.ops.object.select_all(action="DESELECT")
    corps.select_set(True)
    bpy.context.view_layer.objects.active = corps
    scene.cycles.samples, scene.cycles.adaptive_threshold = ECHANTILLONS_D_UNE_POSE, cuisson.SEUIL_REBONDS
    image = bpy.data.images.new(role.nom, COTE_CUIT, COTE_CUIT, float_buffer=True, is_data=True)
    normales = cuisson.cuire(corps, image, type="NORMAL", normal_space="OBJECT")[..., :3].copy()
    plein = normales.sum(axis=-1) > 0.05
    # Hors des îlots, la carte de rugosité déborde : ces texels-là ne reçoivent rien.
    peau = texels_de_peau(corps.data.materials[0]) & plein
    sans_metal(corps.data.materials[0])
    transparence = peau_de(corps.data.materials[0])
    transparence.default_value = 0.0
    opaque = irradiance_sur(corps, image, sources)
    transparence.default_value = 1.0
    recu = irradiance_sur(corps, image, sources)
    # Sous la peau, l'ombre du nez se fond ; mais Cycles y rend aussi la couleur du sang, que l'albédo porte déjà : la clarté seule est gardée.
    print(f"  {role.nom} : peau opaque {np.median(opaque[peau], axis=0).round(3)}, transparente {np.median(recu[peau], axis=0).round(3)}", flush=True)
    dose = np.median(opaque[peau] @ LUMA) / np.median(recu[peau] @ LUMA)
    recu[peau] = (recu[peau] @ LUMA)[:, None] * dose * np.median(opaque[peau] / np.maximum(opaque[peau] @ LUMA, 1e-3)[:, None], axis=0)
    recu = etaler(cuisson.debruiter(recu, normales * 2.0 - 1.0), plein)
    CARTES.mkdir(exist_ok=True)
    chemin = CARTES / f"{role.nom}.webp"
    with tempfile.TemporaryDirectory() as brut:
        lecture = cuisson.ecrire_lumiere(recu, chemin, pathlib.Path(brut))
    print(f"  {role.nom} : médiane {np.median(recu[plein], axis=0).round(3)}, échelle {lecture['echelle']}, {chemin.stat().st_size / 1e3:.0f} Ko", flush=True)
    return {"carte": f"./{CARTES.name}/{chemin.name}", **lecture}


def roles_a_cuire(demandes):
    for demande in demandes:
        troupe, _, concept = demande.partition(":")
        retenus = [r for r in TROUPES[troupe].roles() if not isinstance(r, Objet) and concept in ("", r.concept)]
        if not retenus:
            raise SystemExit(f"aucun figurant pour {demande}")
        yield from ((troupe, role) for role in retenus)


def cartes_des_poses(roles, sources):
    """{troupe: {figurant: carte}}. Le même Lévi, à la même place d'une troupe à l'autre, n'a qu'un fichier : les troupes qu'on n'a pas demandées reçoivent sa carte aussi."""
    demandes = [(troupe, role) for troupe, role in roles if role.nom in EN_POSE]
    places = {role.nom: role.ou for _, role in demandes}
    partages = [(troupe, role) for troupe, role in roles_a_cuire(TROUPES) if role.nom in places]
    for troupe, role in partages:
        if role.ou != places[role.nom]:
            raise SystemExit(f"{role.nom} change de place dans {troupe} : sa carte ne vaut plus")
    cuites = {nom: cuire_la_pose(role, sources) for nom, role in {role.nom: role for _, role in demandes}.items()}
    cartes = {troupe: {} for troupe, _ in partages}
    for troupe, role in partages:
        cartes[troupe][role.nom] = cuites[role.nom]
    return cartes


def main():
    debut = time.time()
    demandes = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(TROUPES)
    noms = [demande.partition(":")[0] for demande in demandes]
    scene = bpy.context.scene
    garder_la_visite(scene)
    roles = list(roles_a_cuire(demandes))
    postes = [(troupe, role.nom, places_de(role)) for troupe, role in roles]
    points = [p for _, _, places in postes for p in places]
    cuisson.preparer_cycles()
    sources = cuisson.eclairer(scene, lampes_de_la_visite())
    recu = irradiances(points, sources)
    cartes = cartes_des_poses(roles, sources)
    lumieres, rang = {nom: {} for nom in (*noms, *cartes)}, 0
    for troupe, nom, places in postes:
        faces = recu[rang:rang + len(places)].mean(axis=0)
        rang += len(places)
        lumieres[troupe][nom] = [[round(float(c), 3) for c in face] for face in faces]
    for troupe, lumiere in lumieres.items():
        chemin = DOSSIER / f"{troupe}.json"
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        for cle, neuves in (("lumiere", lumiere), ("cartes", cartes.get(troupe, {}))):
            donnees[cle] = donnees.get(cle, {}) | neuves
        chemin.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")
        for nom, faces in lumiere.items():
            print(f"  {troupe:18s} {nom:22s} haut {faces[2]}  bas {faces[3]}")
    print(f"{len(points)} sondes en {time.time() - debut:.0f} s")


if __name__ == "__main__":
    # Deux Cycles à la fois saturent la mémoire de Metal, et la carte sort noire sans que rien n'échoue.
    with verrou():
        main()
