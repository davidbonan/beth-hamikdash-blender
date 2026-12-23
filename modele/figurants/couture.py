"""Un vêtement cousu : patron à plat, coutures et tombée simulées hors ligne sur le corps immobile bras écartés, puis lié au squelette.

Le patron est taillé dans le plan du corps : deux panneaux, devant et dos, chacun un T dont les manches suivent le bras.
Les bords qui se correspondent sont reliés par des arêtes libres, que les ressorts de couture de Blender referment.
Le corps arrête l'étoffe ; ce qu'il tient ne la rejoint qu'après la couture ; la ceinture la resserre par rétrécissement d'un groupe de sommets.
"""
import math
from typing import NamedTuple

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G

from .genere import armer, matrices_de_pose, peau_posee, ramener_au_repos
from .habillage import appliquer_visibilite
from .matieres import TUILE

PAS = 0.012
# Ce que l'étoffe perd en hauteur à passer l'épaule et la poitrine une fois cousue : mesuré au bas de la tunique.
AISANCE = 0.20
# Bras écartés de 50° pour coudre ; la pesanteur pleine à l'image 15, pendant que les coutures se ferment ; tombée finie à 60.
ANGLE_DE_COUTURE = math.radians(50.0)
PESANTEUR, TOMBE = 15, 60


class Etoffe(NamedTuple):
    masse: float
    tension: float
    compression: float
    cisaillement: float
    flexion: float
    amortissement: float = 2.0


# Un lin moyen, raide en flexion comme le lin, plus lourd que le coton du préréglage de Blender.
LIN = Etoffe(masse=0.35, tension=25.0, compression=25.0, cisaillement=10.0, flexion=8.0)


class Patron(NamedTuple):
    demi_largeur: float
    ourlet: float
    haut: float
    angle: float
    epaule: tuple
    manche: float
    emmanchure: float
    poignet: float
    encolure: tuple
    ceinture: float


def patron_de_kutonet(h, angle):
    """Tunique droite de l'épaule au-dessus du talon, manches jusqu'au poignet : « עַד לְמַעְלָה מִן הֶעָקֵב », « עַד פַּס יָדוֹ »
    (Rambam, Klei HaMikdash 8:17, pour la kutonet des cohanim ; celle des Léviim, « בּוּץ », n'a pas de cote : CHOIX)."""
    sq = h.squelette
    bras = sq.longueur["upperarm_l"] + sq.longueur["lowerarm_l"]
    epaule = sq.tete("upperarm_l")
    return Patron(demi_largeur=0.29, ourlet=h.sol + 0.05 - AISANCE, haut=h.z_epaule + 0.07, angle=angle,
                  epaule=(epaule.x, epaule.z), manche=0.98 * bras + 0.02, emmanchure=0.26, poignet=0.13, encolure=(0.095, 0.115, 0.035), ceinture=h.z_hanche + 0.12)


# La manche est un tronc de cône à plat, centré sur l'axe du bras écarté : partie du bord du panneau, le poignet passait sous elle.
def _repere_de_manche(p, cote):
    s = 1.0 if cote == "l" else -1.0
    epaule = np.array([s * p.epaule[0], p.epaule[1]])
    le_long = np.array([s * math.sin(p.angle), -math.cos(p.angle)])
    dessous = np.array([-s * math.cos(p.angle), -math.sin(p.angle)])
    return epaule, le_long, dessous


def _dans_la_manche(p, x, z, cote):
    epaule, le_long, dessous = _repere_de_manche(p, cote)
    d = np.array([x, z]) - epaule
    s, u = d @ le_long, d @ dessous
    demi_largeur = (p.emmanchure + (p.poignet - p.emmanchure) * s / p.manche) / 2.0
    return -1e-6 <= s <= p.manche + 1e-6 and abs(u) <= demi_largeur + 1e-6, s


def _dans_le_patron(p, x, z, devant):
    demi, profondeur_devant, profondeur_dos = p.encolure
    profondeur = profondeur_devant if devant else profondeur_dos
    if (x / demi) ** 2 + ((z - p.haut) / profondeur) ** 2 < 1.0:
        return False, False
    if abs(x) <= p.demi_largeur + 1e-6 and p.ourlet - 1e-6 <= z <= p.haut + 1e-6:
        return True, False
    dedans, s = _dans_la_manche(p, x, z, "l" if x > 0 else "r")
    return dedans, dedans and s >= p.manche - 0.75 * PAS


def _vers_le_bras(p, x):
    t = min(1.0, max(0.0, (abs(x) - p.demi_largeur + 0.02) / 0.12))
    return t * t * (3.0 - 2.0 * t)


def _autour_du_bras(p, x, z, devant, y_axe):
    """Le point (x, z) de la manche à plat, enroulé en demi-cylindre autour de l'axe du bras, devant ou derrière lui."""
    epaule, le_long, dessous = _repere_de_manche(p, "l" if x > 0 else "r")
    d = np.array([x, z]) - epaule
    s, u = d @ le_long, d @ dessous
    demi = (p.emmanchure + (p.poignet - p.emmanchure) * min(max(s, 0.0), p.manche) / p.manche) / 2.0
    phi = math.pi / 2.0 * max(-1.0, min(1.0, u / demi))
    rayon = 2.0 * demi / math.pi
    xz = epaule + s * le_long + rayon * math.sin(phi) * dessous
    return np.array([xz[0], y_axe + (-1.0 if devant else 1.0) * rayon * math.cos(phi), xz[1]])


def kutonet(p, plans, y_axe):
    """Sommets, faces, arêtes de couture, UV et poids de ceinture des deux panneaux ; `plans` : le y du torse, devant puis dos.
    La manche part enroulée autour du bras, ses coutures fermées : à plat, deux plans à refermer autour de lui, elle tombait sous le bras."""
    etendue_x = p.demi_largeur + math.sin(p.angle) * p.manche + p.emmanchure
    nx = int(math.ceil(2 * etendue_x / PAS)) + 1
    nz = int(math.ceil((p.haut - p.ourlet) / PAS)) + 1
    sommets, uvs, ceinture, poignets = [], [], [], set()
    indices = []
    for devant, y_torse in zip((True, False), plans):
        index = {}
        for i in range(nx):
            x = -etendue_x + i * PAS
            for k in range(nz):
                z = p.ourlet + k * PAS
                dedans, poignet = _dans_le_patron(p, x, z, devant)
                if not dedans:
                    continue
                index[i, k] = len(sommets)
                if poignet:
                    poignets.add(len(sommets))
                t = _vers_le_bras(p, x)
                a_plat = np.array([x, y_torse, z])
                sommets.append(tuple(a_plat if t == 0.0 else (1.0 - t) * a_plat + t * _autour_du_bras(p, x, z, devant, y_axe)))
                uvs.append((x / TUILE, z / TUILE))
                ceinture.append(max(0.0, 1.0 - abs(z - p.ceinture) / 0.035) if abs(x) <= p.demi_largeur else 0.0)
        indices.append(index)
    faces, nombre_de_faces = [], [{}, {}]
    for panneau, index in enumerate(indices):
        for i, k in index:
            coins = [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]
            if all(c in index for c in coins):
                faces.append(tuple(index[c] for c in coins) if panneau == 0 else tuple(index[c] for c in reversed(coins)))
                for c in coins:
                    nombre_de_faces[panneau][c] = nombre_de_faces[panneau].get(c, 0) + 1
    bord = [{c for c, n in compte.items() if n < 4} for compte in nombre_de_faces]
    coutures = [(indices[0][c], indices[1][c]) for c in bord[0] & bord[1]
                if c[1] > 0 and indices[0][c] not in poignets and indices[1][c] not in poignets]
    return sommets, faces, coutures, uvs, ceinture


def objet_kutonet(h, nom, materiau, couleur, angle):
    """Les deux panneaux devant et derrière le corps, déjà posé bras écartés de `angle` (poser_en_a)."""
    p = patron_de_kutonet(h, angle)
    bpy.context.view_layer.update()
    peau = peau_posee(h, matrices_de_pose(h))
    torse = peau[h.visible & ~h.bras & ~h.main & (peau[:, 2] > h.z_hanche - 0.3)]
    bras = peau[h.visible & h.bras]
    plans = (float(torse[:, 1].min()) - 0.07, float(torse[:, 1].max()) + 0.07)
    sommets, faces, coutures, uvs, ceinture = kutonet(p, plans, float(bras[:, 1].mean()))
    me = bpy.data.meshes.new(nom)
    me.from_pydata(sommets, coutures, faces)
    me.update()
    couche = me.uv_layers.new(name="UVMap")
    couche.data.foreach_set("uv", [c for poly in me.polygons for l in poly.loop_indices for c in uvs[me.loops[l].vertex_index]])
    me.materials.append(materiau)
    teinte = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    teinte.data.foreach_set("color", [*couleur, 1.0] * len(me.loops))
    objet = bpy.data.objects.new(nom, me)
    for c in h.rig.users_collection:
        c.objects.link(objet)
    objet.matrix_world = h.rig.matrix_world
    groupe = objet.vertex_groups.new(name="ceinture")
    for i, w in enumerate(ceinture):
        if w > 0:
            groupe.add([i], w, "REPLACE")
    print(f"  {nom} : {len(sommets)} sommets, {len(faces)} faces, {len(coutures)} points de couture")
    return objet


def _tissu(objet, obstacles, etoffe):
    m = objet.modifiers.new("tissu", "CLOTH")
    s = m.settings
    s.quality = 10
    s.mass = etoffe.masse
    s.tension_stiffness, s.compression_stiffness = etoffe.tension, etoffe.compression
    s.shear_stiffness, s.bending_stiffness = etoffe.cisaillement, etoffe.flexion
    s.air_damping = etoffe.amortissement
    c = m.collision_settings
    c.collection = obstacles
    c.distance_min = 0.006
    c.collision_quality = 8
    c.use_self_collision = True
    c.self_distance_min = 0.004
    c.self_friction = 5.0
    return m


def _derouler(m, images):
    m.point_cache.frame_start, m.point_cache.frame_end = 1, images
    scene = bpy.context.scene
    for image in range(1, images + 1):
        scene.frame_set(image)
        if image % 20 == 0:
            print(f"    image {image}/{images}", flush=True)


def _figer(objet, sans=()):
    """Remplace le maillage de `objet` par sa forme évaluée, et retire les modificateurs `sans`."""
    graphe = bpy.context.evaluated_depsgraph_get()
    final = bpy.data.meshes.new_from_object(objet.evaluated_get(graphe), preserve_all_data_layers=True, depsgraph=graphe)
    for m in sans:
        objet.modifiers.remove(m)
    ancien, objet.data = objet.data, final
    final.name = ancien.name
    bpy.data.meshes.remove(ancien)
    return final


def _lisser(bm):
    # Le pli qui tient dans une maille de 12 mm est le bruit du solveur, pas celui du lin.
    for _ in range(2):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)


def coudre(objet, obstacles, etoffe, images, pesanteur, resserrer=0.25):
    """Simule de l'image 1 à `images` ; la pesanteur monte jusqu'à `pesanteur`, pendant que les bords se rejoignent autour du corps :
    plus tard, le frottement du corps tenait l'étoffe là où la couture l'avait tirée, trente centimètres trop haut.
    Garde la forme finale, coutures soudées."""
    m = _tissu(objet, obstacles, etoffe)
    s = m.settings
    s.use_sewing_springs = True
    s.sewing_force_max = 25.0
    s.vertex_group_shrink = "ceinture"
    s.shrink_min, s.shrink_max = 0.0, resserrer
    for image, poids in ((1, 0.0), (pesanteur - 10, 0.0), (pesanteur, 1.0)):
        s.effector_weights.gravity = poids
        s.effector_weights.keyframe_insert("gravity", frame=image)
    _derouler(m, images)
    final = _figer(objet, [m])
    bm = bmesh.new()
    bm.from_mesh(final)
    # Une couture fermée devient un sommet commun : les deux bords se croisaient, et le côté se lisait en fente noire.
    fermees = [e for e in bm.edges if not e.link_faces and e.calc_length() < 2 * PAS]
    bmesh.ops.collapse(bm, edges=fermees, uvs=True)
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    _lisser(bm)
    bm.to_mesh(final)
    bm.free()
    return objet


def poser_en_a(h, angle):
    """Les bases d'os qui écartent les deux bras de `angle` depuis la verticale, coudes tendus."""
    sq = h.squelette
    regles = {}
    for cote, s in (("l", 1.0), ("r", -1.0)):
        epaule = sq.tete(f"upperarm_{cote}")
        longueur = sq.longueur[f"upperarm_{cote}"] + sq.longueur[f"lowerarm_{cote}"]
        main = epaule + Vector((s * math.sin(angle), -0.02, -math.cos(angle))) * 0.98 * longueur
        regles.update(G.chaine(sq, f"upperarm_{cote}", f"lowerarm_{cote}", main, Vector((s * 0.2, 1.0, 0.0)), G.COUDE))
    return sq.resoudre(regles)[1]


def cle_de_pose(rig, bases, image):
    for nom, base in bases.items():
        os_ = rig.pose.bones[nom]
        os_.rotation_mode = "QUATERNION"
        os_.matrix_basis = base
        os_.keyframe_insert("rotation_quaternion", frame=image)
        os_.keyframe_insert("location", frame=image)


def lier_au_squelette(h, objet):
    """Lie la tunique, telle qu'elle tombe sur le corps dans sa pose présente, au squelette : elle suit ensuite tout geste."""
    objet.data.transform(h.rig.matrix_world.inverted() @ objet.matrix_world)
    objet.matrix_world = Matrix.Identity(4)
    armer(h, objet, ramener_au_repos(h, objet.data, matrices_de_pose(h)))
    return objet


def vetir_de_kutonet(h, nom, materiau, couleur, tenus=()):
    """Coud la kutonet sur le corps immobile bras écartés, puis la lie au squelette : simulé, le geste sortait l'avant-bras de sa manche.
    `tenus` : ce que le buste porte (le kinor, sur spine_03), qui reste en place en pose A ; il entre une fois les coutures fermées."""
    cle_de_pose(h.rig, poser_en_a(h, ANGLE_DE_COUTURE), 1)
    robe = objet_kutonet(h, nom, materiau, couleur, ANGLE_DE_COUTURE)
    bpy.context.view_layer.update()
    for objet in tenus:
        devant = objet.matrix_world.to_3x3().inverted() @ (h.rig.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0)))
        for image, recul in ((1, 1.0), (PESANTEUR + 10, 1.0), (TOMBE - 15, 0.0)):
            objet.location = devant * recul
            objet.keyframe_insert("location", frame=image)
    coudre(robe, h.obstacle("couture", h.visible, avec=list(tenus)), LIN, TOMBE, PESANTEUR)
    h.ranger()
    for objet in tenus:
        objet.animation_data_clear()
        objet.location = (0.0, 0.0, 0.0)
    bpy.context.scene.frame_set(TOMBE)
    lier_au_squelette(h, robe)
    h.rig.animation_data_clear()
    for os_ in h.rig.pose.bones:
        os_.matrix_basis.identity()
    bpy.context.scene.frame_set(1)
    # Sous la tunique, la peau ne se voit pas et la perce aux plis du geste : restent tête, cou, haut de l'encolure, mains et pieds.
    encolure = ~h.bras & (h.co[:, 2] > h.z_epaule - 0.12) & (np.abs(h.co[:, 0]) < 0.12)
    # Le poignet reste : la manche ouverte le laisse voir.
    poignets = np.array([sum(w for g, w in pd.items() if g.startswith("hand")) > 0.02 for pd in h.poids])
    appliquer_visibilite(h, h.visible & (h.tete_ | h.cou | h.main | poignets | encolure | (h.co[:, 2] < h.sol + 0.12)))
    return robe
