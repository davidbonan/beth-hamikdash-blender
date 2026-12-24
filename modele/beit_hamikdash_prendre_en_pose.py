"""$BLENDER -b --factory-startup -P modele/beit_hamikdash_prendre_en_pose.py -- <volume brut.glb> <pose> — écrit modele/figurants/poses/<pose>.glb.

Le volume généré garde bien la forme d'une photo et mal sa couleur : la peau s'y délave, la barbe s'y vernit. La photo elle-même,
de face et de dos, y est reprojetée par sa caméra (`cameras`, retrouvées par la silhouette) et par les accroches de
modele/figurants/poses/<pose>.reperes.json, l'éclairage du studio en est ôté ; ce qu'aucune ne voit garde la couleur du volume, accordée
à la leur. La maille passe de 500 000 triangles à TRIANGLES, sa finesse dans la carte de normales.
"""
import json
import math
import pathlib
import sys
import time
from collections import defaultdict
from typing import NamedTuple

import bmesh
import bpy
import numpy as np
from io_scene_gltf2.blender.com.material_helpers import create_settings_group, get_gltf_node_name
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import area_tri
from mathutils.kdtree import KDTree

POSES = pathlib.Path(__file__).resolve().parent / "figurants" / "poses"
# L'export de la troupe (gltfpack -si 0.5) en garde la moitié.
TRIANGLES = 64000
PREMIERE_PASSE = 100000
COTE = 2048
# Un point relevé sur trois suffit à retrouver la matière d'un texel égaré.
PAS_DES_VOISINS = 3
# Dans l'unité du volume : ce que la réduction de la maille déplace au plus.
ECART_DU_RELEVE = 0.006
# Ce que la visite charge de chaque carte, cuite à COTE : la rugosité ne dit que quatre matières.
COTE_DE = {"couleur": 1280, "normale": 1024, "orm": 512}
LUMA = np.array([0.2126, 0.7152, 0.0722])
RUGOSITE = {"lin": 0.90, "peau": 0.62, "poil": 0.82, "bois": 0.50, "etoffe": 0.90, "cuir": 0.55}
# Ni le fil ni le reflet d'une photo n'y tombent juste : le volume garde leur couleur.
DU_VOLUME = ("etoffe", "cuir")
# Les boucles de la barbe, sculptées une à une, se lisaient en vers luisants ; les rides, en balafres.
RELIEF = {"lin": 1.0, "peau": 0.6, "poil": 0.45, "bois": 1.0, "etoffe": 1.0, "cuir": 0.8}
# Le lin des Léviim et des cohanim (figurants/matieres.py), et ce que la photo garde de ses ombres larges : les plis fins et la trame restent entiers.
LIN = np.array([0.80, 0.78, 0.72])
OMBRE_LARGE = 0.2
CONTRASTE_DU_LIN = 0.75
# Au-delà, ce n'est plus un fil ni un pli : une tache que la photo a posée là.
FIL_DU_LIN = (0.84, 1.10)
# Sous les ombres du Temple, plus creusées que celles du studio, la chair et le bois de la photo viraient à l'orange.
SATURATION = {"peau": 0.78, "bois": 0.80, "poil": 0.9}
CORRECTION_MAX = 1.7
# Un reflet du studio sur l'arête du nez n'est pas de la peau claire.
REFLET_DE_LA_PEAU = 1.25
MECHES, MECHES_D_UN_IMBERBE = 1800, 300
# Le rayon d'une mèche le long d'elle-même : au double, la barbe se hérissait d'épines.
FINESSE_D_UNE_MECHE = (0.0006, 0.0005, 0.0003, 0.0001)
# Jusqu'où la main s'efface derrière le plan du disque, dans l'unité du volume : la vraie cymbale se creuse, un doigt la perçait.
EPAISSEUR_DU_DISQUE = 0.019
# Dans l'unité du volume, du bord de la manchette à la paume.
LONGUEUR_DU_POIGNET = 0.035
# Au-dessus de cette clarté linéaire, le poil sculpté ne porte que du duvet : c'est de la joue.
CLARTE_DU_POIL = 0.09
# En sRGB, dans la couleur du volume : le lin est plus clair que toute barbe grise, la peau plus chaude et plus pure, le bois plus pur encore.
CLARTE_DU_LIN, CHALEUR_DU_POIL_GRIS, PURETE_DU_POIL_GRIS, PURETE_DU_BOIS = 0.80, 0.14, 0.33, 0.47
# La joue sous le duvet, et l'écart de teinte qu'une même peau se permet.
PART_DU_DUVET, PART_DU_DUVET_GRIS = 0.38, 0.8
ECART_DE_TEINTE = 1.08
# À la tempe, le poil gris lisait la peau de la photo : une mèche orange.
ECART_DU_POIL_GRIS = 1.2
# En part de sa clarté médiane : plus sombre, une ombre de la photo y perçait un trou.
CREUX_DE_LA_BARBE = 0.55
GARDE_DU_VISAGE = 0.45
# Dans l'unité du volume, de l'axe à la tempe.
DEMI_VISAGE = 0.062
# En mètres : la lisière de la barbe, et la demi-largeur du nez, qu'elle épargne.
PAS_DU_DUVET, PORTEE_DU_DUVET, DEMI_NEZ = 0.004, 0.007, 0.02
GRAIN_DE_LA_JOUE = 0.4
FONDU_DU_MIROIR = 0.012
# En radians : en deçà, la photo de face montre les deux joues, et le miroir n'en dédoublerait que le nez.
DE_TROIS_QUARTS = 0.35
PORTEE_DU_CREUX = 0.20
# Chaque fond de pli, tracé net, veinait le lin comme un marbre : il ne reste que l'ombre large, dessous de manche et entre-jambes.
FLOU_DU_CREUX, FORCE_DU_CREUX = 9, 0.6
# Clarté médiane, linéaire, d'une peau mate de Méditerranée.
CLARTE_DE_LA_PEAU = 0.27
# Hors du visage, la part de cette clarté qu'un pli garde au moins : la lumière cuite l'assombrit déjà.
CREUX_DE_LA_PEAU = 0.85
# Un carré de jupe net, sans ombre, en pixels de la vue de face, et ce qu'il couvre du volume : le fil de ce qu'aucune photo ne voit.
CARRE_DE_LIN = (690, 1500, 260)
PIXELS_PAR_UNITE = 1180
ANGLES_DE_REPRISE = (45.0, 15.0)
PART_D_UNE_ECRASEE = 0.15
RAYON_DE_L_OMBRE, RAYON_DU_BORD = 45, 20


def lineaire(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def lire(image):
    px = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(px)
    return px.reshape(image.size[1], image.size[0], -1)


def sommets(me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def importer(chemin):
    bpy.ops.import_scene.gltf(filepath=str(chemin))
    objet = next(o for o in bpy.data.objects if o.type == "MESH")
    objet.data.transform(objet.matrix_world)
    objet.parent = None
    objet.matrix_world = Matrix.Identity(4)
    return objet


def tube(bm, uv, chemin, rayons, texel, n=10):
    points = [Vector(p) for p in chemin]
    anneaux = []
    for i, (p, r) in enumerate(zip(points, rayons)):
        axe = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        u = axe.orthogonal().normalized() if not anneaux else (u - axe * u.dot(axe)).normalized()
        v = axe.cross(u)
        anneaux.append([bm.verts.new(p + r * (math.cos(a) * u + math.sin(a) * v)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    faces = [bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])) for a, b in zip(anneaux, anneaux[1:]) for k in range(n)]
    faces += [bm.faces.new(anneaux[0][::-1]), bm.faces.new(anneaux[-1])]
    for f in faces:
        f.smooth = True
        for boucle in f.loops:
            boucle[uv].uv = texel


def repere_d_une_cymbale(cymbale):
    """Son centre, et les trois axes de son disque, le premier vers la main."""
    normale = np.array(cymbale["normale"]) / np.linalg.norm(cymbale["normale"])
    u = np.cross(normale, [0.0, 0.0, 1.0])
    u /= np.linalg.norm(u)
    return np.array(cymbale["centre"]), np.stack([normale, u, np.cross(normale, u)])


def oter_les_cymbales(fin, cymbales):
    """Le générateur les soude l'une à l'autre : tout ce qui tient entre leurs deux faces externes s'en va, la main s'arrête au disque."""
    bm = bmesh.new()
    bm.from_mesh(fin.data)
    centres = np.array([f.calc_center_median()[:] for f in bm.faces])
    entre, dans_un_disque = np.ones(len(centres), dtype=bool), np.zeros(len(centres), dtype=bool)
    for cote in "lr":
        centre, axes = repere_d_une_cymbale(cymbales[cote])
        avance, u, v = axes @ (centres - centre).T
        entre &= avance < EPAISSEUR_DU_DISQUE
        dans_un_disque |= np.hypot(u, v) < cymbales["rayon"]
    bmesh.ops.delete(bm, geom=[f for f, dedans in zip(bm.faces, entre & dans_un_disque) if dedans], context="FACES")
    bm.to_mesh(fin.data)
    bm.free()


def ecrans_des_cymbales(cymbales):
    """Les disques de la photo cachent la robe derrière eux, même ôtés du volume."""
    pas = np.arange(-1.0, 1.0, 0.01) * cymbales["rayon"]
    u, v = (g.ravel() for g in np.meshgrid(pas, pas))
    dedans = np.hypot(u, v) < cymbales["rayon"]
    reperes = [repere_d_une_cymbale(cymbales[cote]) for cote in "lr"]
    return np.vstack([centre + np.outer(u[dedans], axes[1]) + np.outer(v[dedans], axes[2]) for centre, axes in reperes])


def oter_la_coupe(fin, coupe):
    """Le générateur la colle au bout des doigts, sans la toucher : la pièce entière s'en va. Rend ce qu'elle cachait à la photo."""
    bm = bmesh.new()
    bm.from_mesh(fin.data)
    jumeaux = defaultdict(list)
    for v in bm.verts:
        jumeaux[v.co.to_tuple(6)].append(v)
    # Les coutures de l'atlas dédoublent les sommets : la pièce se suit d'un jumeau à l'autre.
    a_suivre = [min(bm.verts, key=lambda v: (v.co - Vector(coupe)).length)]
    piece = set(a_suivre)
    while a_suivre:
        v = a_suivre.pop()
        voisins = {w for e in v.link_edges for w in e.verts} | set(jumeaux[v.co.to_tuple(6)])
        a_suivre += voisins - piece
        piece |= voisins
    cachait = np.array([v.co[:] for v in piece])
    bmesh.ops.delete(bm, geom=list(piece), context="VERTS")
    bm.to_mesh(fin.data)
    bm.free()
    return cachait


def tourner_la_main(fin, main):
    """La paume penchait, rien n'y tenait : elle se relève et se tourne vers le haut, au poignet, sous la manchette."""
    poignet = Vector(main["poignet"])
    axe = (Vector(main["doigts"]) - poignet).normalized()
    en_travers = axe.cross(Vector((0.0, 0.0, 1.0))).normalized()
    relever, rouler = (math.radians(main[r]) for r in ("relever", "rouler"))
    co = sommets(fin.data)
    le_long = (co - np.array(poignet)) @ np.array(axe)
    for i in np.nonzero((le_long > 0.0) & (np.linalg.norm(co - np.array(poignet), axis=1) < main["portee"]))[0]:
        part = min(1.0, le_long[i] / LONGUEUR_DU_POIGNET)
        part *= part * (3.0 - 2.0 * part)
        tour = Matrix.Rotation(relever * part, 3, en_travers) @ Matrix.Rotation(rouler * part, 3, axe)
        co[i] = poignet + tour @ (Vector(co[i]) - poignet)
    fin.data.vertices.foreach_set("co", co.ravel())
    fin.data.update()


def reparer_l_instrument(fin, reperes):
    """Le bras que la main cachait à la photo s'arrêtait en l'air ; `bois` le prolonge jusqu'à la caisse."""
    bm = bmesh.new()
    bm.from_mesh(fin.data)
    uv = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    arbre = BVHTree.FromBMesh(bm)
    for piece in reperes["bois"]:
        face = arbre.find_nearest(Vector(piece["chemin"][0]))[2]
        tube(bm, uv, piece["chemin"], piece["rayons"], bm.faces[face].loops[0][uv].uv.copy())
    bm.to_mesh(fin.data)
    bm.free()


class Inscription:
    """Des lettres sans langue que le générateur a gravées dans le bois : la face y redevient plane, et prend le fil du bois voisin."""

    def __init__(self, reperes):
        self.depart, bout = (np.array(p) for p in reperes["axe"])
        self.longueur = np.linalg.norm(bout - self.depart)
        self.axe = (bout - self.depart) / self.longueur
        face = np.array(reperes["face"]) - self.axe * np.dot(reperes["face"], self.axe)
        self.face = face / np.linalg.norm(face)
        self.travers = np.cross(self.face, self.axe)
        self.de, self.a, self.propre, self.demi_hauteur = (reperes[r] for r in ("de", "a", "propre", "demi_hauteur"))

    def situer(self, points):
        """Le long du bois (de 0 à 1), en travers, et en avant de l'axe."""
        ecart = points - self.depart
        return ecart @ self.axe / self.longueur, ecart @ self.travers, ecart @ self.face

    def _sur_la_face(self, travers, avant):
        return (avant > 0.002) & (avant < 0.03) & (np.abs(travers) < self.demi_hauteur + 0.003)

    def aplanir(self, points):
        long_, travers, avant = self.situer(points)
        face = self._sur_la_face(travers, avant)
        bords = [np.percentile(avant[face & (np.abs(travers) < 0.008) & (np.abs(long_ - u) < 0.03)], 70) for u in (self.de - 0.03, self.a + 0.05)]
        plan = np.interp(long_, (self.de, self.a), bords)
        part = np.clip((self.demi_hauteur - np.abs(travers)) / 0.002, 0.0, 1.0) * np.clip((long_ - self.de) / 0.02, 0.0, 1.0)
        part *= np.clip((self.a - long_) / 0.02, 0.0, 1.0) * face
        return points + ((plan - avant) * part)[:, None] * self.face

    def lire_a_cote(self, points):
        """Le même point, replié en va-et-vient sur la longueur de bois propre."""
        long_, travers, avant = self.situer(points)
        dedans = self._sur_la_face(travers, avant) & (long_ > self.de) & (long_ < self.a)
        debut, fin = self.propre
        pas = np.abs((self.a - long_) % (2 * (fin - debut)) - (fin - debut))
        replie = fin - pas
        return points + ((replie - long_) * self.longueur * dedans)[:, None] * self.axe


def reduire(objet, triangles, groupe=""):
    reduction = objet.modifiers.new("reduction", "DECIMATE")
    reduction.ratio = min(1.0, triangles / len(objet.data.polygons))
    reduction.vertex_group = groupe
    reduit = bpy.data.meshes.new_from_object(objet.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True,
                                             depsgraph=bpy.context.evaluated_depsgraph_get())
    objet.modifiers.clear()
    objet.data = reduit


def alleger(fin, grossis):
    """Tout le corps d'abord, puis le drap seul : le visage et les mains gardent la finesse de la première passe."""
    leger = fin.copy()
    leger.data = fin.data.copy()
    leger.name = leger.data.name = "pose"
    bpy.context.scene.collection.objects.link(leger)
    bm = bmesh.new()
    bm.from_mesh(leger.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(leger.data)
    bm.free()
    reduire(leger, PREMIERE_PASSE)
    co = sommets(leger.data)
    pres = np.any([np.linalg.norm(co - g[:3], axis=1) < g[3] for g in grossis], axis=0)
    drap = leger.vertex_groups.new(name="drap")
    drap.add([int(i) for i in np.nonzero(~pres)[0]], 1.0, "REPLACE")
    print(f"  visage et mains : {100 * pres.mean():.0f} % des {len(co)} sommets", flush=True)
    reduire(leger, TRIANGLES, drap.name)
    leger.vertex_groups.clear()
    leger.data.shade_smooth()
    return leger


def choisir_les_ecrasees(me):
    """Projetée sur la tranche, une face n'a plus de texels à elle : elle étirait en triangle la couleur d'un bord."""
    bm = bmesh.from_edit_mesh(me)
    uv = bm.loops.layers.uv.active
    parts = np.array([area_tri(*(b[uv].uv for b in f.loops)) / max(f.calc_area(), 1e-12) for f in bm.faces])
    for face, part in zip(bm.faces, parts / np.median(parts)):
        if part < PART_D_UNE_ECRASEE:
            face.select_set(True)
    bmesh.update_edit_mesh(me)


def separer_les_chevauchements(me):
    """Une mèche projetée sur le cou en partageait les texels, et en prenait la couleur : ses faces se déplient à part."""
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    for angle in ANGLES_DE_REPRISE:
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_overlap()
        choisir_les_ecrasees(me)
        if not any(f.select for f in bmesh.from_edit_mesh(me).faces):
            return
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0)
        # Redépliées, elles se posent sur les autres îlots : le tour suivant les prendrait tous.
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin=0.0005, rotate=False)


def deplier(objet, grossis):
    """Un atlas neuf, où le visage et les mains, qui se regardent de près, prennent plus que leur part."""
    me = objet.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    objet.select_set(True)
    bpy.context.view_layer.objects.active = objet
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(89.0), island_margin=0.0)
    separer_les_chevauchements(me)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    centres = np.array([p.center[:] for p in me.polygons])
    echelle = np.ones(len(centres))
    for x, y, z, rayon, facteur in grossis:
        echelle[np.linalg.norm(centres - [x, y, z], axis=1) < rayon] = facteur
    for p, facteur in zip(me.polygons, echelle):
        for boucle in p.loop_indices:
            uv[boucle] *= facteur
    me.uv_layers[0].data.foreach_set("uv", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.0015, rotate=True, shape_method="CONCAVE", margin_method="FRACTION")
    bpy.ops.object.mode_set(mode="OBJECT")


def relever(fin, leger, type_, **reglages):
    """Ce que le volume fin porte sous chaque texel de la maille légère."""
    image = bpy.data.images.new(type_, COTE, COTE, float_buffer=True, is_data=True)
    arbre = leger.data.materials[0].node_tree
    noeud = arbre.nodes.new("ShaderNodeTexImage")
    noeud.image = image
    arbre.nodes.active = noeud
    bpy.ops.object.select_all(action="DESELECT")
    fin.select_set(True)
    leger.select_set(True)
    bpy.context.view_layer.objects.active = leger
    bpy.ops.object.bake(type=type_, margin=0, use_selected_to_active=True, cage_extrusion=0.008, max_ray_distance=0.025, **reglages)
    arbre.nodes.remove(noeud)
    return lire(image)


def texels_egares(leger, plein, points):
    """Sur une mèche fine, le rayon parti de la maille légère touchait la joue derrière elle : ces texels, et le rang du point
    bien relevé le plus proche."""
    image = bpy.data.images.new("lieu", COTE, COTE, float_buffer=True, is_data=True)
    arbre = leger.data.materials[0].node_tree
    noeud = arbre.nodes.new("ShaderNodeTexImage")
    noeud.image = image
    arbre.nodes.active = noeud
    bpy.ops.object.select_all(action="DESELECT")
    leger.select_set(True)
    bpy.context.view_layer.objects.active = leger
    # La passe additionne les échantillons sans les moyenner.
    bpy.context.scene.cycles.samples = 1
    bpy.ops.object.bake(type="POSITION", margin=0, use_selected_to_active=False)
    arbre.nodes.remove(noeud)
    lieux = lire(image)[..., :3]
    juste = np.linalg.norm(lieux[plein] - points, axis=1) < ECART_DU_RELEVE
    egares = np.any(lieux != 0.0, axis=-1)
    egares[plein] &= ~juste
    releves = np.nonzero(juste)[0][::PAS_DES_VOISINS]
    voisins = KDTree(len(releves))
    for rang in releves:
        voisins.insert(points[rang], int(rang))
    voisins.balance()
    return egares, np.array([voisins.find(lieu)[1] for lieu in lieux[egares]], dtype=int)


def relever_le_creux(leger, plein):
    """Ce que le corps se cache à lui-même, dessous de manche et plis : l'ombre que la lumière du lieu, sans direction, ne fait pas."""
    scene = bpy.context.scene
    scene.world = scene.world or bpy.data.worlds.new("creux")
    scene.world.light_settings.distance = PORTEE_DU_CREUX
    scene.cycles.samples = 48
    image = bpy.data.images.new("creux", COTE, COTE, float_buffer=True, is_data=True)
    arbre = leger.data.materials[0].node_tree
    noeud = arbre.nodes.new("ShaderNodeTexImage")
    noeud.image = image
    arbre.nodes.active = noeud
    for objet in bpy.context.scene.objects:
        objet.hide_render = objet is not leger
    bpy.ops.object.select_all(action="DESELECT")
    leger.select_set(True)
    bpy.context.view_layer.objects.active = leger
    bpy.ops.object.bake(type="AO", margin=0)
    for objet in bpy.context.scene.objects:
        objet.hide_render = False
    arbre.nodes.remove(noeud)
    creux = flou(lire(image)[..., 0] * plein, FLOU_DU_CREUX) / np.maximum(flou(plein.astype(float), FLOU_DU_CREUX), 1e-3)
    return 1.0 - FORCE_DU_CREUX * (1.0 - creux)


class Camera:
    def __init__(self, reglages, largeur):
        self.reglages, self.largeur = reglages, largeur

    def __call__(self, points):
        """x, y en pixels de la photo, y vers le bas, et la profondeur."""
        lacet, tangage, roulis, perspective, echelle, tx, ty = self.reglages
        x, y, z = points.T
        x, y = math.cos(lacet) * x + math.sin(lacet) * y, -math.sin(lacet) * x + math.cos(lacet) * y
        y, z = math.cos(tangage) * y - math.sin(tangage) * z, math.sin(tangage) * y + math.cos(tangage) * z
        x, z = math.cos(roulis) * x - math.sin(roulis) * z, math.sin(roulis) * x + math.cos(roulis) * z
        q = echelle / (1 + y * perspective)
        return np.stack([x * q + tx, ty - z * q], axis=1) * self.largeur, y

    def vers_l_oeil(self):
        lacet, tangage = self.reglages[:2]
        return np.array([math.sin(lacet) * math.cos(tangage), -math.cos(lacet) * math.cos(tangage), math.sin(tangage)])


# Une plaque mince posée sur les accroches : elles se rejoignent, et tout ce qui est entre elles suit sans rupture.
class Plaque:
    LISSAGE = 1e-3

    def __init__(self, accroches, largeur):
        a = np.array(accroches) / largeur
        self.largeur, self.centres = largeur, a[:, :2]
        n = len(a)
        systeme = np.zeros((n + 3, n + 3))
        systeme[:n, :n] = self._noyau(self.centres) + self.LISSAGE * np.eye(n)
        systeme[:n, n:] = np.c_[np.ones(n), self.centres]
        systeme[n:, :n] = systeme[:n, n:].T
        self.poids = np.linalg.solve(systeme, np.r_[a[:, 2:] - a[:, :2], np.zeros((3, 2))])

    def _noyau(self, p):
        r2 = ((p[:, None] - self.centres[None]) ** 2).sum(-1)
        return 0.5 * r2 * np.log(np.maximum(r2, 1e-12))

    def __call__(self, pixels):
        sortie = pixels.copy()
        for k in range(0, len(pixels), 200000):
            p = pixels[k:k + 200000] / self.largeur
            sortie[k:k + 200000] += self.largeur * (np.c_[self._noyau(p), np.ones(len(p)), p] @ self.poids)
        return sortie


def echantillonner(photo, pixels):
    h, l = photo.shape[:2]
    x, y = np.clip(pixels[:, 0] - 0.5, 0, l - 1.001), np.clip(pixels[:, 1] - 0.5, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[:, None], (y - j)[:, None]
    return ((photo[j, i] * (1 - fx) + photo[j, i + 1] * fx) * (1 - fy)
            + (photo[j + 1, i] * (1 - fx) + photo[j + 1, i + 1] * fx) * fy)


def vus(pixels, profondeur, forme, pas=3, marge=0.012):
    """Ce que rien ne cache à la caméra : la profondeur la plus proche de chaque case de `pas` pixels, à `marge` près."""
    h, l = forme[0] // pas + 1, forme[1] // pas + 1
    i, j = (np.clip((pixels[:, k] / pas).astype(int), 0, n - 1) for k, n in ((0, l), (1, h)))
    tampon = np.full(h * l, np.inf)
    np.minimum.at(tampon, j * l + i, profondeur)
    tampon = tampon.reshape(h, l)
    bord = np.pad(tampon, 1, constant_values=np.inf)
    proche = np.min([bord[1 + a:h + 1 + a, 1 + b:l + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
    return profondeur < proche[j, i] + marge


def flou(carte, rayon, passes=3):
    """Moyenne glissante sur les deux axes, répétée : une gaussienne à peu de frais."""
    for _ in range(passes):
        for axe in (0, 1):
            cumul = np.cumsum(np.pad(carte, [(rayon + 1, rayon) if a == axe else (0, 0) for a in range(carte.ndim)], mode="edge"), axis=axe)
            n = carte.shape[axe]
            carte = (np.take(cumul, np.arange(n) + 2 * rayon + 1, axis=axe) - np.take(cumul, np.arange(n), axis=axe)) / (2 * rayon + 1)
    return carte


def lin_sans_ombre(photo, lin):
    """Le lin de la photo, ramené à LIN : ses ombres larges et sa dominante s'effacent, le pli et le fil restent."""
    plein = lin.astype(float)
    part = np.maximum(flou(plein, RAYON_DE_L_OMBRE), 1e-3)
    large = flou(photo * plein[..., None], RAYON_DE_L_OMBRE) / part[..., None]
    clarte = large @ LUMA
    garde = (clarte / np.median(clarte[lin])) ** OMBRE_LARGE
    fil = np.clip((photo @ LUMA / np.maximum(clarte, 1e-3)) ** CONTRASTE_DU_LIN * garde, *FIL_DU_LIN)
    return fil[..., None] * LIN


def est_du_lin(couleur_srgb):
    return (couleur_srgb @ LUMA > 0.42) & (couleur_srgb[..., 0] - couleur_srgb[..., 2] < 0.17)


def dans(points, lieux):
    return np.any([np.linalg.norm(points - lieu[:3], axis=1) < lieu[3] for lieu in lieux], axis=0)


def les_mains(points, chair):
    """La couture des doigts et du disque a gardé la blancheur du disque ; au-delà de la manchette, tout est de la peau."""
    return dans(points, chair["lieux"]) & (points[:, 1] < chair["avant"])


def sous_la_coiffe(points, reperes):
    (y_avant, z_avant), (y_arriere, z_arriere) = reperes["coiffe"]
    return points[:, 2] < z_avant + (points[:, 1] - y_avant) * (z_arriere - z_avant) / (y_arriere - y_avant)


def poil_sombre(clarte, points, reperes):
    tete, rayon = np.array(reperes["tete"]), reperes["rayon_de_la_tete"]
    loin = np.linalg.norm(points - tete, axis=1)
    pea = (np.abs(points[:, 0] - tete[0]) > 0.085) & (points[:, 1] < tete[1] - 0.005) & (points[:, 2] < tete[2] - 0.04) & (loin < rayon + 0.08)
    return (loin < rayon + 0.03) & (clarte < 0.33) | pea & ("peot" not in reperes)


def poil_gris(brute_srgb, points, reperes):
    """Ni sa clarté ni sa teinte ne le séparent du lin : il est ce qui, sous le bord de la coiffe, n'est pas de la peau."""
    clarte, chaleur = brute_srgb @ LUMA, brute_srgb[:, 0] - brute_srgb[:, 2]
    zone = dans(points, reperes["barbe_grise"]) & sous_la_coiffe(points, reperes)
    sous_le_menton = (points[:, 2] < reperes["tete"][2] - 0.13) & (points[:, 1] < reperes["tete"][1] - 0.03)
    return zone & (clarte < CLARTE_DU_LIN) & ((chaleur < CHALEUR_DU_POIL_GRIS) | (clarte < 0.33) | sous_le_menton)


def purete(brute_srgb):
    return (brute_srgb[:, 0] - brute_srgb[:, 2]) / np.maximum(brute_srgb[:, 0], 1e-3)


def etoffe_teinte(brute_srgb, points, avnet):
    """L'avnet : ses fils de couleur, et les blancs qu'ils encadrent."""
    bas, haut = np.array(avnet)
    dedans = np.all((points[:, [0, 2]] > bas) & (points[:, [0, 2]] < haut), axis=1)
    teinte = dedans & (np.ptp(brute_srgb, axis=1) > 0.13)
    entre = np.zeros(len(points), dtype=bool)
    entre[dedans] = moyenne_autour(points[dedans], teinte[dedans].astype(float)) > 0.4
    return teinte | entre


def matieres_de(brute_srgb, points, reperes):
    """Chaque texel à sa matière, par la couleur franche que le volume généré lui donne."""
    clarte, chaleur = brute_srgb @ LUMA, brute_srgb[:, 0] - brute_srgb[:, 2]
    lin = est_du_lin(brute_srgb) & (chaleur < 0.12)
    tete = np.linalg.norm(points - reperes["tete"], axis=1) < reperes["rayon_de_la_tete"] + 0.03
    en_main = points[:, 2] > reperes["hanche"][2] - 0.25
    aucun = np.zeros(len(points), dtype=bool)
    mains = les_mains(points, reperes["chair"]) if "chair" in reperes else aucun
    # Le blanc de l'œil, ou un éclat que le volume a laissé près de l'oreille.
    egare = lin & tete & (points[:, 2] > reperes["tete"][2] - 0.13) & sous_la_coiffe(points - [0.0, 0.0, -0.012], reperes) if "coiffe" in reperes else aucun
    egare &= ~mains
    lin &= ~egare
    a_cote = np.abs(points[:, 0] - reperes["tete"][0]) > DEMI_VISAGE
    candidats = {
        "etoffe": etoffe_teinte(brute_srgb, points, reperes["avnet"]) if "avnet" in reperes else aucun,
        "poil": (poil_gris(brute_srgb, points, reperes) & ~mains if "barbe_grise" in reperes else ~lin & poil_sombre(clarte, points, reperes))
        | (dans(points, reperes["peot"]) if "peot" in reperes else aucun) | egare & a_cote,
        "cuir": dans(points, reperes["cuir"]) & (clarte > 0.6) & (chaleur > 0.12) & (chaleur < 0.33) & ~mains if "cuir" in reperes else aucun,
        "lin": lin & ~mains,
        "bois": ~tete & ((chaleur > 0.33) | en_main & (purete(brute_srgb) > PURETE_DU_BOIS)) & ("bois" in reperes),
        "peau": ~aucun}
    libre, matieres = ~aucun, {}
    for nom, masque in candidats.items():
        matieres[nom] = masque & libre
        libre &= ~masque
    return matieres


# Le studio éclairait d'en haut : ce que la clarté doit à l'orientation de la surface s'ôte, ce qu'elle doit à la matière et aux creux reste.
def oter_le_studio(couleur, normales, creux, masque):
    clarte = np.log(np.maximum(couleur[masque] @ LUMA, 1e-3))
    base = np.c_[np.ones(masque.sum()), normales[masque], normales[masque][:, 2] ** 2, np.log(np.maximum(creux[masque], 0.05))]
    pente = np.linalg.lstsq(base, clarte, rcond=None)[0]
    correction = np.exp(-(base[:, 1:] - base[:, 1:].mean(0)) @ pente[1:])
    couleur[masque] *= np.clip(correction, 1 / CORRECTION_MAX, CORRECTION_MAX)[:, None]
    eteindre_les_reflets(couleur, masque)


def eteindre_les_reflets(couleur, masque):
    peau = couleur[masque]
    mediane = np.median(peau, axis=0)
    clarte = peau @ LUMA / (mediane @ LUMA)
    part = np.clip((clarte - REFLET_DE_LA_PEAU) / 0.4, 0.0, 1.0)[:, None]
    couleur[masque] = (1 - part) * peau + part * mediane * REFLET_DE_LA_PEAU


def egaliser(couleur, pixels, masque, forme, garde=0.35, pas=4, rayon=9):
    """Les taches d'ombre larges d'une matière, sous l'ourlet ou contre la manche, ramenées vers sa clarté médiane."""
    h, l = forme[0] // pas + 1, forme[1] // pas + 1
    i, j = (np.clip((pixels[masque][:, k] / pas).astype(int), 0, n - 1) for k, n in ((0, l), (1, h)))
    clarte = np.maximum(couleur[masque] @ LUMA, 1e-3)
    somme, compte = (np.bincount(j * l + i, minlength=h * l, weights=w).reshape(h, l) for w in (clarte, np.ones(len(clarte))))
    large = flou(somme, rayon)[j, i] / np.maximum(flou(compte, rayon)[j, i], 1e-6)
    couleur[masque] *= (np.clip(np.median(clarte) / np.maximum(large, 1e-3), 0.4, 3.0) ** (1 - garde))[:, None]


def fil_du_lin(etoffe, points, normales):
    """Le carré de lin répété en miroir, u en travers et v le long du drap."""
    x0, y0, cote = CARRE_DE_LIN
    carre = etoffe[y0:y0 + cote, x0:x0 + cote]
    carre = carre / carre.mean((0, 1)) * LIN
    en_travers = np.where(np.abs(normales[:, 0]) > np.abs(normales[:, 1]), points[:, 1], points[:, 0])
    pixels = np.stack([en_travers, points[:, 2]], axis=1) * PIXELS_PAR_UNITE % (2 * cote)
    return echantillonner(carre, np.where(pixels > cote, 2 * cote - pixels, pixels))


def desaturer(couleur, part):
    gris = (couleur @ LUMA)[:, None]
    return gris + (couleur - gris) * part


def loin_du_bord(visible, accord, pixels, forme, pas=4):
    """De 0 à 1 en s'éloignant de ce que la photo cache ou montre d'une autre matière : l'ombre et la frange d'un bord n'entrent pas."""
    h, l = forme[0] // pas + 1, forme[1] // pas + 1
    i, j = (np.clip((pixels[:, k] / pas).astype(int), 0, n - 1) for k, n in ((0, l), (1, h)))
    bons, tous = (np.bincount(j * l + i, minlength=h * l, weights=w).reshape(h, l) for w in ((visible & accord).astype(float), visible.astype(float)))
    carte = flou((bons > 0.5 * tous).astype(float), max(1, RAYON_DU_BORD // pas))
    return np.clip((carte[j, i] - 0.55) / 0.4, 0.0, 1.0)


def fondre_les_bords(poids, plein, rayon=10):
    """Dans l'atlas, le poids d'une photo tombe à zéro avant la limite de ce qu'elle voit : une manche y coupait le buste net."""
    carte = np.zeros(plein.shape)
    carte[plein] = poids > 0.02
    dedans = flou(carte, rayon) / np.maximum(flou(plein.astype(float), rayon), 1e-3)
    return poids * np.clip((dedans[plein] - 0.55) / 0.4, 0.0, 1.0)


class Prise(NamedTuple):
    couleur: np.ndarray
    poids: np.ndarray


class Vue:
    """Une photo, sa caméra et ses accroches : ce qu'elle montre du volume, et avec quel crédit."""

    def __init__(self, pose, nom, reperes, corps):
        self.photo = lire(bpy.data.images.load(str(POSES / f"{pose}.{nom}.jpg")))[::-1, :, :3]
        self.camera = Camera(reperes["cameras"][nom], self.photo.shape[1])
        accroches = reperes["accroches"].get(nom)
        self.accrocher = Plaque(accroches, self.photo.shape[1]) if accroches else lambda pixels: pixels
        etoffe = est_du_lin(self.photo) & (self.photo[..., 0] - self.photo[..., 2] > 0.02)
        self.lin = lin_sans_ombre(lineaire(self.photo), etoffe)
        self.corps = corps
        self.de_trois_quarts = abs(self.camera.reglages[0]) > DE_TROIS_QUARTS

    def prendre(self, points, normales):
        corps = self.corps
        pixels, profondeur = self.camera(points)
        visible = self._vus(pixels, profondeur)
        sur_la_photo = self.accrocher(pixels)
        prise = echantillonner(self.photo, sur_la_photo)
        accord = corps.accord(prise)
        lin = corps.matieres["lin"]
        poids = np.clip((normales @ self.camera.vers_l_oeil() - 0.12) / 0.5, 0.0, 1.0) ** 2 * visible * accord
        poids[lin] *= loin_du_bord(visible[lin], accord[lin], pixels[lin], self.photo.shape)
        poids[lin] = fondre_les_bords(poids, corps.plein)[lin]
        prise = lineaire(prise)
        prise[lin] = echantillonner(self.lin, sur_la_photo[lin])
        for masque in (corps.matieres["bois"], corps.matieres["peau"] & ~corps.visage):
            masque = masque & (poids > 0.05)
            if masque.sum() > 1000:
                egaliser(prise, sur_la_photo, masque, self.photo.shape)
        chair = corps.matieres["peau"] & corps.visage & (poids > 0.05)
        if chair.sum() > 1000:
            egaliser(prise, sur_la_photo, chair, self.photo.shape, garde=GARDE_DU_VISAGE)
        for lieu in (corps.visage, ~corps.visage):
            peau = corps.matieres["peau"] & lieu & (poids > 0.05)
            if peau.sum() > 1000:
                oter_le_studio(prise, normales, corps.creux, peau)
        return Prise(prise, poids)

    def _vus(self, pixels, profondeur):
        pixels_du_corps, profondeur_du_corps = self.camera(np.vstack([self.corps.points, self.corps.ecrans]))
        return vus(np.r_[pixels_du_corps, pixels], np.r_[profondeur_du_corps, profondeur], self.photo.shape)[len(pixels_du_corps):]


class Corps:
    """Les texels de la maille : leur lieu, leur orientation, leur matière."""

    def __init__(self, reperes, plein, releves):
        self.plein, self.points = plein, releves["points"]
        self.normales, self.brute, self.creux = releves["normales"], releves["brute"], releves["creux"]
        points, brute = self.points, self.brute
        self.axe, self.menton = reperes["tete"][0], reperes["tete"][2] - 0.13
        self.pommettes = reperes["tete"][2] - 0.025
        self.matieres = matieres_de(srgb(brute), points, reperes)
        # La lanière de la photo traverse la main, et le volume n'en a pas : la main garde la couleur du volume.
        self.mains = les_mains(points, reperes["chair"]) if "chair" in reperes else np.zeros(len(points), dtype=bool)
        # Ce que la photo montre et que la maille n'a plus à cette place.
        self.ecrans = releves["ecrans"]
        self.visage = np.linalg.norm(points - reperes["tete"], axis=1) < reperes["rayon_de_la_tete"]
        self.peot = dans(points, reperes["peot"]) if "peot" in reperes else np.zeros(len(points), dtype=bool)
        self.gris, self.imberbe = "barbe_grise" in reperes, "imberbe" in reperes

    def accord(self, prise):
        """Une étoffe qui lirait la peau, le bois ou le fond, un cou qui lirait la barbe : c'est l'accroche qui a glissé."""
        lin, clarte = self.matieres["lin"], prise @ LUMA
        accord = (lin == est_du_lin(prise)) & (~lin | (prise[:, 0] - prise[:, 2] > 0.012))
        accord |= self.gris & self.matieres["poil"] & (prise[:, 0] - prise[:, 2] < CHALEUR_DU_POIL_GRIS + 0.06)
        accord &= ~(self.gris & self.matieres["poil"]) | (purete(prise) < PURETE_DU_POIL_GRIS)
        accord &= (~self.matieres["bois"] | (clarte < 0.52)) & ~self.mains
        accord &= ~np.any([self.matieres[nom] for nom in DU_VOLUME], axis=0)
        return accord & (~self.matieres["peau"] | (self.points[:, 2] > self.menton) | (clarte > 0.32))


def completer_par_symetrie(vue, corps, directe):
    """Le visage est pris de trois quarts : au-delà de l'arête du nez, son côté caché se fond dans le miroir de l'autre."""
    points, normales = corps.points * [-1, 1, 1] + [2 * corps.axe, 0, 0], corps.normales * [-1, 1, 1]
    reflet = vue.prendre(points, normales)
    au_dela = np.clip((corps.points[:, 0] - corps.axe + 0.001) / FONDU_DU_MIROIR, 0.0, 1.0) * vue.de_trois_quarts
    manque = np.clip(1.0 - directe.poids / 0.3, 0.0, 1.0) * (corps.points[:, 0] > corps.axe - 0.001)
    part = np.maximum(au_dela, manque) * (corps.visage & ~corps.matieres["lin"]) * (reflet.poids > 0.05)
    poids = directe.poids * (1 - part) + reflet.poids * part
    couleur = (directe.couleur * (directe.poids * (1 - part))[:, None] + reflet.couleur * (reflet.poids * part)[:, None])
    return Prise(couleur / np.maximum(poids, 1e-6)[:, None], poids)


def peindre(pose, reperes, corps):
    somme, poids = np.zeros_like(corps.brute), np.zeros(len(corps.brute))
    for nom in reperes["cameras"]:
        vue = Vue(pose, nom, reperes, corps)
        prise = vue.prendre(corps.points, corps.normales)
        if nom == "face":
            prise = completer_par_symetrie(vue, corps, prise)
            lin = corps.matieres["lin"]
            fil = fil_du_lin(vue.lin, corps.points[lin], corps.normales[lin])
        somme += prise.poids[:, None] * prise.couleur
        poids += prise.poids
        print(f"  {nom} : {100 * (prise.poids > 0.05).mean():.0f} % des texels", flush=True)
    fond = corps.brute.copy()
    for nom, masque in corps.matieres.items():
        if not masque.any():
            continue
        if nom in DU_VOLUME:
            print(f"  {nom:5s} {100 * masque.mean():4.1f} %, du volume", flush=True)
            continue
        connu = masque & (poids > 0.3)
        if nom == "bois" and "inscription" in reperes:
            fond[masque] = (fond[masque] @ LUMA)[:, None] ** 0.3
        fond[masque] *= np.median(somme[connu] / poids[connu, None], axis=0) / np.maximum(np.median(fond[masque], axis=0), 1e-3)
        print(f"  {nom:5s} {100 * masque.mean():4.1f} %, dont {100 * (masque & (poids > 0.05)).sum() / masque.sum():.0f} % lus sur photo", flush=True)
    fond[corps.matieres["lin"]] = fil
    part = np.clip(poids / 0.25, 0.0, 1.0)[:, None]
    return accorder_au_lieu(part * somme / np.maximum(poids, 1e-6)[:, None] + (1 - part) * fond, corps)


def moyenne_autour(points, valeurs):
    """La moyenne d'une valeur dans l'espace, à PORTEE_DU_DUVET près, quel que soit l'îlot de l'atlas."""
    lieu = (points - points.min(axis=0)) / PAS_DU_DUVET + 4
    forme = tuple(lieu.max(axis=0).astype(int) + 6)
    case, reste = lieu.astype(int), lieu % 1.0
    somme, compte = (np.bincount(np.ravel_multi_index(case.T, forme), weights=w, minlength=np.prod(forme)).reshape(forme)
                     for w in (valeurs, np.ones(len(valeurs))))
    noyau = np.exp(-0.5 * (np.arange(-3, 4) * PAS_DU_DUVET / PORTEE_DU_DUVET) ** 2)
    for axe in range(3):
        somme, compte = (np.apply_along_axis(np.convolve, axe, c, noyau, "same") for c in (somme, compte))
    moyenne, total = np.zeros(len(points)), np.zeros(len(points))
    for coin in np.ndindex(2, 2, 2):
        part = np.prod(np.where(coin, reste, 1.0 - reste), axis=1)
        voisine = tuple((case + coin).T)
        moyenne += part * somme[voisine]
        total += part * compte[voisine]
    return moyenne / np.maximum(total, 1e-6)


def fondre_la_barbe(clarte, corps):
    """La joue s'assombrit à mesure que la barbe s'épaissit : lue sur photo, sa lisière alternait plaques claires et sombres."""
    points, peau, poil = corps.points, corps.matieres["peau"], corps.matieres["poil"]
    bas = corps.visage & (peau | poil) & (points[:, 2] < corps.pommettes) & (np.abs(points[:, 0] - corps.axe) > DEMI_NEZ)
    barbe = moyenne_autour(points[bas], poil[bas].astype(float))
    duvet = PART_DU_DUVET_GRIS if corps.gris else PART_DU_DUVET
    voulue = CLARTE_DE_LA_PEAU * (1.0 - (1.0 - duvet) * np.clip(barbe / 0.7, 0.0, 1.0))
    lisse = voulue * (clarte[bas] / np.maximum(moyenne_autour(points[bas], clarte[bas]), 1e-3)) ** GRAIN_DE_LA_JOUE
    bord = np.clip((corps.pommettes - points[bas][:, 2]) / 0.02, 0.0, 1.0) * np.clip((np.abs(points[bas][:, 0] - corps.axe) - DEMI_NEZ) / 0.012, 0.0, 1.0)
    clarte[bas] = np.where(peau[bas], (1.0 - bord) * clarte[bas] + bord * lisse, clarte[bas])


def egaliser_les_plaques(clarte, corps):
    """Rend les texels repris, et de combien. Là où une photo cède à l'autre, à son miroir ou au volume, chacune laissait sa plaque : à la tempe, au cou, aux mains et aux pieds."""
    points, ecart = corps.points, np.abs(corps.points[:, 0] - corps.axe)
    lieu = corps.matieres["peau"] & ((ecart > DEMI_VISAGE) | (points[:, 2] < corps.menton))
    force = np.maximum(np.clip((ecart[lieu] - DEMI_VISAGE) / 0.015, 0.0, 1.0), np.clip((corps.menton - points[lieu][:, 2]) / 0.02, 0.0, 1.0))
    large = moyenne_autour(points[lieu], clarte[lieu])
    clarte[lieu] *= (CLARTE_DE_LA_PEAU / np.maximum(large, 1e-3)) ** force
    # Le bord d'une photo laisse un liseré plus fin que cette moyenne : au poignet et à la cheville, il se lisait en cicatrice.
    creux = CREUX_DE_LA_PEAU * CLARTE_DE_LA_PEAU * force * (points[lieu][:, 2] < corps.menton)
    clarte[lieu] = np.maximum(clarte[lieu], creux)
    return lieu, force


def sans_ecart(teinte, masque, ecart):
    mediane = np.median(teinte[masque], axis=0)
    return np.clip(teinte, mediane / ecart, mediane * ecart)


def accorder_au_lieu(couleur, corps):
    matieres = corps.matieres
    clair = matieres["poil"] & (couleur @ LUMA > CLARTE_DU_POIL) & (not corps.gris)
    pointe_du_pea = clair & (corps.points[:, 2] < corps.pommettes - 0.045) & (np.abs(corps.points[:, 0] - corps.axe) > 0.045)
    neutre = np.ptp(couleur, axis=1) < 0.12 * couleur.max(axis=1)
    pointe_du_pea |= clair & (corps.peot | neutre)
    couleur[pointe_du_pea] = np.median(couleur[matieres["poil"] & ~clair], axis=0)
    joue = clair & ~pointe_du_pea
    matieres["poil"] &= ~joue
    matieres["peau"] |= joue
    for nom, saturation in SATURATION.items():
        couleur[matieres[nom]] = desaturer(couleur[matieres[nom]], saturation)
    peau = matieres["peau"]
    couleur[peau] *= CLARTE_DE_LA_PEAU / np.median(couleur[peau] @ LUMA)
    clarte = np.maximum(couleur @ LUMA, 1e-4)[:, None]
    teinte = sans_ecart(couleur / clarte, peau, ECART_DE_TEINTE)
    if corps.gris:
        poil = matieres["poil"]
        barbe = poil & (corps.points[:, 2] < corps.pommettes - 0.03) & (np.abs(corps.points[:, 0] - corps.axe) < 0.1)
        clarte[barbe] = np.maximum(clarte[barbe], CREUX_DE_LA_BARBE * np.median(clarte[barbe]))
        # Une boucle tombée sur la tunique en avait pris la blancheur dans le volume.
        boucle = poil & corps.peot
        clarte[boucle] = np.minimum(clarte[boucle], np.median(clarte[barbe]))
        couleur[poil] = (sans_ecart(couleur / clarte, poil, ECART_DU_POIL_GRIS) * clarte)[poil]
    par_texel = clarte[:, 0]
    if not corps.imberbe:
        fondre_la_barbe(par_texel, corps)
    bord, force = egaliser_les_plaques(par_texel, corps)
    reflet = np.full(len(clarte), REFLET_DE_LA_PEAU)
    reflet[bord] += (1.03 - REFLET_DE_LA_PEAU) * force
    teinte[bord] += (np.median(teinte[peau], axis=0) - teinte[bord]) * force[:, None]
    couleur[peau] = (teinte * np.minimum(clarte, CLARTE_DE_LA_PEAU * reflet[:, None]))[peau]
    return couleur


SANS_RELIEF = (0.5, 0.5, 1.0)


def etaler(carte, plein, tours=16):
    """Prolonge les îlots de l'atlas dans leur marge, que la réduction des textures irait lire."""
    carte, plein = carte.copy(), plein.copy()
    for _ in range(tours):
        somme, compte = np.zeros_like(carte), np.zeros(plein.shape)
        for axe, sens in ((0, 1), (0, -1), (1, 1), (1, -1)):
            voisin = np.roll(plein, sens, axe)
            somme += np.roll(carte, sens, axe) * voisin[..., None]
            compte += voisin
        gagne = ~plein & (compte > 0)
        carte[gagne] = somme[gagne] / compte[gagne, None]
        plein |= gagne
    return carte


def ecrire(nom, rgb, donnees, cote):
    image = bpy.data.images.new(nom, COTE, COTE, alpha=False, is_data=donnees)
    image.pixels.foreach_set(np.dstack([rgb, np.ones(rgb.shape[:2])]).astype(np.float32).ravel())
    image.scale(cote, cote)
    image.pack()
    return image


def matiere(nom, couleur, normale, orm):
    mat = bpy.data.materials.new(nom)
    mat.use_nodes = True
    arbre = mat.node_tree
    bsdf = arbre.nodes["Principled BSDF"]

    def carte(image):
        noeud = arbre.nodes.new("ShaderNodeTexImage")
        noeud.image = image
        return noeud.outputs["Color"]
    arbre.links.new(carte(couleur), bsdf.inputs["Base Color"])
    separe = arbre.nodes.new("ShaderNodeSeparateColor")
    arbre.links.new(carte(orm), separe.inputs["Color"])
    arbre.links.new(separe.outputs["Green"], bsdf.inputs["Roughness"])
    sortie = arbre.nodes.new("ShaderNodeGroup")
    sortie.node_tree = create_settings_group(get_gltf_node_name())
    arbre.links.new(separe.outputs["Red"], sortie.inputs["Occlusion"])
    arbre.links.new(separe.outputs["Blue"], bsdf.inputs["Metallic"])
    relief = arbre.nodes.new("ShaderNodeNormalMap")
    arbre.links.new(carte(normale), relief.inputs["Color"])
    arbre.links.new(relief.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def friser(leger, corps, bas):
    """La barbe et les péot sculptées finissaient net, en carton découpé : des mèches en sortent, qui prennent la couleur
    et la lumière du texel où elles naissent. `bas` : sous cette hauteur le poil est de la barbe, au-dessus il ne frise qu'à peine."""
    alea = np.random.default_rng(6)
    # Ni les cils ni les sourcils : une mèche y pend sous l'œil.
    regard = (corps.imberbe | (corps.points[:, 2] > corps.pommettes - 0.01)) & (np.abs(corps.points[:, 0] - corps.axe) < 0.07)
    # La moustache tombait sur les lèvres en dents de peigne.
    levres = (np.abs(corps.points[:, 0] - corps.axe) < 0.04) & (np.abs(corps.points[:, 2] - corps.pommettes + 0.065) < 0.03)
    poil = np.nonzero(corps.matieres["poil"] & ~regard & ~levres & (corps.creux > 0.55))[0]
    rangees, colonnes = np.nonzero(corps.plein)
    bm = bmesh.new()
    bm.from_mesh(leger.data)
    uv = bm.loops.layers.uv.active
    for i in alea.choice(poil, MECHES_D_UN_IMBERBE if corps.imberbe else MECHES, replace=False):
        racine, normale = Vector(corps.points[i]), Vector(corps.normales[i])
        longueur = alea.uniform(0.010, 0.022) * (1.0 if racine.z < bas else 0.6)
        le_long = Vector((0.0, 0.0, -1.0)) + normale * normale.z
        elan = (le_long.normalized() + normale * alea.uniform(0.08, 0.28) + Vector(alea.normal(0.0, 0.10, 3))).normalized()
        courbe = (elan.cross(normale) * alea.uniform(-0.12, 0.12) - normale * 0.06) * longueur
        chemin = [racine - normale * 0.001 + elan * longueur * t + courbe * 4.0 * t * (1.0 - t) for t in (0.0, 0.4, 0.75, 1.0)]
        tube(bm, uv, chemin, FINESSE_D_UNE_MECHE, ((colonnes[i] + 0.5) / COTE, (rangees[i] + 0.5) / COTE), n=3)
    bm.to_mesh(leger.data)
    bm.free()


def tendre_les_cordes(cordes):
    """Aucun volume généré ne sait faire une corde : chacune se tend de la face de la caisse au joug."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for t in np.linspace(0.0, 1.0, cordes["nombre"]):
        bas, haut = (Vector(gauche).lerp(Vector(droite), t) for gauche, droite in (cordes["caisse"], cordes["joug"]))
        tube(bm, uv, [bas, haut], [cordes["rayon"]] * 2, (0.5, 0.5), n=5)
    me = bpy.data.meshes.new("cordes")
    bm.to_mesh(me)
    bm.free()
    mat = bpy.data.materials.new("Boyau")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.52, 0.36, 1.0)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
    me.materials.append(mat)
    objet = bpy.data.objects.new("cordes", me)
    bpy.context.scene.collection.objects.link(objet)
    return objet


def main():
    debut = time.time()
    brut, pose = sys.argv[sys.argv.index("--") + 1:][:2]
    reperes = json.loads((POSES / f"{pose}.reperes.json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fin = importer(brut)
    if "bois" in reperes:
        reparer_l_instrument(fin, reperes)
    ecrans = np.empty((0, 3))
    if "coupe" in reperes:
        ecrans = np.vstack([oter_la_coupe(fin, reperes["coupe"]), sommets(fin.data)])
        tourner_la_main(fin, reperes["main_tournee"])
    if "cymbales" in reperes:
        oter_les_cymbales(fin, reperes["cymbales"])
        ecrans = ecrans_des_cymbales(reperes["cymbales"])
    inscription = Inscription(reperes["inscription"]) if "inscription" in reperes else None
    if inscription:
        fin.data.vertices.foreach_set("co", inscription.aplanir(sommets(fin.data)).ravel())
        fin.data.update()
    leger = alleger(fin, reperes["grossis"])
    deplier(leger, reperes["grossis"])
    leger.data.materials.clear()
    leger.data.materials.append(bpy.data.materials.new("cuisson"))
    leger.data.materials[0].use_nodes = True
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 1
    for noeud in fin.data.materials[0].node_tree.nodes:
        if noeud.type == "BSDF_PRINCIPLED":
            for lien in list(noeud.inputs["Metallic"].links):
                fin.data.materials[0].node_tree.links.remove(lien)
            noeud.inputs["Metallic"].default_value = 0.0
    couleur = relever(fin, leger, "DIFFUSE", pass_filter={"COLOR"})
    position = relever(fin, leger, "POSITION")
    orientee = relever(fin, leger, "NORMAL", normal_space="OBJECT")
    tangente = relever(fin, leger, "NORMAL", normal_space="TANGENT")[..., :3] * 2.0 - 1.0
    # Hors des îlots, la cuisson laisse du noir, qu'aucune normale encodée n'est jamais.
    plein = orientee[..., :3].sum(axis=-1) > 0.05
    creux = relever_le_creux(leger, plein)
    print(f"  relevé en {time.time() - debut:.0f} s, atlas plein à {100 * plein.mean():.0f} %", flush=True)
    normales = orientee[plein][:, :3] * 2.0 - 1.0
    normales /= np.maximum(np.linalg.norm(normales, axis=1, keepdims=True), 1e-6)
    points = position[plein][:, :3].astype(float)
    egares, voisins = texels_egares(leger, plein, points)
    print(f"  {100 * egares.sum() / plein.sum():.1f} % des texels égarés, repris au plus proche", flush=True)
    corps = Corps(reperes, plein, {"points": inscription.lire_a_cote(points) if inscription else points, "normales": normales,
                                   "brute": couleur[plein][:, :3], "creux": creux[plein], "ecrans": ecrans})
    peinte, matieres = peindre(pose, reperes, corps), corps.matieres

    rugosite = np.select([matieres[n] for n in RUGOSITE], list(RUGOSITE.values()), 0.8)
    relief = tangente[plein]
    for nom, part in RELIEF.items():
        relief[matieres[nom], :2] *= part
    relief /= np.maximum(np.linalg.norm(relief, axis=1, keepdims=True), 1e-6)
    cartes = {}
    for nom, valeurs, donnees in (("couleur", srgb(peinte), False), ("normale", relief * 0.5 + 0.5, True),
                                  ("orm", np.stack([creux[plein], rugosite, np.zeros(len(rugosite))], 1), True)):
        carte = np.zeros((COTE, COTE, 3))
        carte[plein] = valeurs
        carte[egares] = SANS_RELIEF if nom == "normale" else valeurs[voisins]
        cartes[nom] = ecrire(f"{pose}_{nom}", etaler(carte, plein | egares), donnees, COTE_DE[nom])
    friser(leger, corps, reperes["tete"][2])
    leger.data.materials[0] = matiere(pose, **cartes)
    cordes = tendre_les_cordes(reperes["cordes"]) if "cordes" in reperes else None
    bpy.data.objects.remove(fin)
    bpy.ops.object.select_all(action="DESELECT")
    for objet in filter(None, (leger, cordes)):
        objet.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(POSES / f"{pose}.glb"), export_format="GLB", use_selection=True, export_image_format="WEBP",
                              export_image_quality=90, export_animations=False)
    print(f"{pose} : {len(leger.data.polygons)} triangles en {time.time() - debut:.0f} s")


if __name__ == "__main__":
    main()
