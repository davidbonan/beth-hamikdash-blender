"""Blender -b -P modele/beit_hamikdash_perifa.py — écrit modele/perifa.blend : chaque parokhet entière, son coin replié.

« פְּרוּפָה — רֹאשָׁהּ כְּפוּלָה לְצַד הַחוּץ וְנֶאֱחֶזֶת בְּקֶרֶס שֶׁל זָהָב לִהְיוֹת פְּתוּחָה וְעוֹמֶדֶת »
(Rashi Yoma 52b) : le coin est relevé par-dessus l'étoffe, vers l'extérieur, et accroché. Le
rideau entier est simulé en tissu : il pend à ses attaches, une par ama le long du haut, et
s'affaisse un peu entre elles ; le coin est tiré jusqu'au keres ; la pesanteur et la raideur
d'une étoffe d'un tefa'h font le pli, le creux du rabat et les plis de tension. La couche UV
`UVMap` est la nappe au repos (u le long du rideau depuis le mur du repli, v vers le haut) :
le motif tissé la suit dans les plis.

Repère du coin, en mètres : x depuis le mur le long du rideau, y vers le côté où le coin se
rabat (l'est), z depuis le sol. Le maillage est déjà épaissi d'un tefa'h, centré sur y = 0.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P modele/beit_hamikdash_perifa.py
"""
import math
import pathlib
import sys

import bpy
from mathutils import Matrix, Vector

MODELE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(MODELE))
from unites import AMA  # noqa: E402

SORTIE = MODELE / "perifa.blend"
EPAISSEUR = AMA / 6                     # עָבְיָהּ טֶפַח (Shekalim 8:5)
LARGEUR, HAUTEUR = 20 * AMA, 40 * AMA   # אָרְכָּהּ אַרְבָּעִים אַמָּה וְרָחְבָּהּ עֶשְׂרִים אַמָּה (Shekalim 8:5)
PAS = 0.12
ATTACHE = AMA                           # une attache par ama le long du haut : CHOIX
PLI_SOL, PLI_MUR = 3.5, 14.0            # amot : le pli va du sol, à 3,5 amot du mur, au mur à 14 de haut — CHOIX
_PIED = Vector((1 / PLI_SOL, 1 / PLI_MUR)) / (1 / PLI_SOL ** 2 + 1 / PLI_MUR ** 2)
KERES = tuple(2 * AMA * c for c in _PIED)   # le coin retourné par-dessus le pli : un repli sans mou
TIRAGE, REPOS = 80, 100                 # images : le coin monte au keres, puis l'étoffe se pose


def nappe():
    """Grille à plat dans le plan du rideau ; le groupe `epingle` tient les bords côté
    rideau et le coin, que le crochet emporte."""
    nx, nz = round(LARGEUR / PAS), round(HAUTEUR / PAS)
    sommets = [(i * LARGEUR / nx, 0.0, k * HAUTEUR / nz) for k in range(nz + 1) for i in range(nx + 1)]
    faces = [(k * (nx + 1) + i, k * (nx + 1) + i + 1, (k + 1) * (nx + 1) + i + 1, (k + 1) * (nx + 1) + i)
             for k in range(nz) for i in range(nx)]
    me = bpy.data.meshes.new("Perifa_nappe")
    me.from_pydata(sommets, [], faces)
    couche = me.uv_layers.new(name="UVMap")
    couche.data.foreach_set("uv", [c for boucle in me.loops
                                   for c in (sommets[boucle.vertex_index][0] / LARGEUR, sommets[boucle.vertex_index][2] / HAUTEUR)])
    o = bpy.data.objects.new("Perifa_nappe", me)
    bpy.context.scene.collection.objects.link(o)
    epingle = o.vertex_groups.new(name="epingle")
    # tiennent : les attaches du haut, le mur d'en face, et l'ourlet posé au sol — sauf sous le
    # repli, où le rideau doit pouvoir se relever. Entre deux attaches, l'étoffe pend.
    attache = lambda x: min(x % ATTACHE, ATTACHE - x % ATTACHE) < PAS / 2
    bord = [v.index for v in me.vertices
            if v.co.x > LARGEUR - 1.5 * PAS or (v.co.z > HAUTEUR - PAS / 2 and attache(v.co.x))
            or (v.co.z < 1.5 * PAS and v.co.x > PLI_SOL * AMA)]
    epingle.add(bord, 1.0, 'REPLACE')
    coin = o.vertex_groups.new(name="coin")
    coin.add([0], 1.0, 'REPLACE')
    epingle.add([0], 1.0, 'REPLACE')
    return o


def crochet(o):
    """Le coin suit un vide qui l'emporte en arc par-dessus l'étoffe jusqu'au keres."""
    vide = bpy.data.objects.new("Keres", None)
    bpy.context.scene.collection.objects.link(vide)
    for f in range(1, TIRAGE + 1):
        t = (f - 1) / (TIRAGE - 1)
        s = 0.5 - 0.5 * math.cos(math.pi * t)
        vide.location = (KERES[0] * s, 0.15 * math.sin(math.pi * s) + EPAISSEUR * s,
                         KERES[1] * s + 1.5 * math.sin(math.pi * s))
        vide.keyframe_insert("location", frame=f)
    h = o.modifiers.new("Crochet", 'HOOK')
    h.object = vide
    h.vertex_group = "coin"
    h.center = (0, 0, 0)


ECART = 0.32     # m : de la nappe au rideau voisin, l'ama de Traksin moins les deux demi-tefa'him
ENTRAXE = AMA - EPAISSEUR   # m : d'une nappe à l'autre, l'ama de Traksin entre les deux étoffes d'un tefa'h
JEU = 0.01       # m : entre deux étoffes qui se touchent, ce que la collision garde en plus de leurs demi-épaisseurs


def obstacles(voisin, rideau_voisin):
    """Le sol, le mur où le rideau finit, et le rideau voisin — à l'ouest pour l'extérieure,
    à l'est pour l'intérieure : l'étoffe qui ballonne vers l'ama de Traksin s'y appuie.
    `rideau_voisin` : ses maillages déjà simulés et épaissis, ou None pour un plan à ECART."""
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.01))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.51, 0, HAUTEUR / 2), scale=(1, 20, HAUTEUR + 2))
    if rideau_voisin is None:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(LARGEUR / 2, voisin * (ECART + 0.5), HAUTEUR / 2),
                                        scale=(4 * LARGEUR, 1.0, 2 * HAUTEUR))
    for me in rideau_voisin or ():
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(f"Voisin_{me.name}", me))
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and o.name != "Perifa_nappe":
            o.modifiers.new("Collision", 'COLLISION')
            o.collision.thickness_outer = 0.01


def etoffe(o):
    c = o.modifiers.new("Tissu", 'CLOTH').settings
    c.quality = 12
    c.mass = 2.5
    c.air_damping = 1.0
    # Raide en tension : sur quarante amot, une étoffe qui s'allonge sous son poids ferait glisser le motif tissé.
    c.tension_stiffness = c.compression_stiffness = 300
    c.shear_stiffness = 40
    c.bending_stiffness = 60.0
    c.tension_damping = c.compression_damping = 10
    c.bending_damping = 2.0
    c.vertex_group_mass = "epingle"
    co = o.modifiers["Tissu"].collision_settings
    co.use_collision = True
    co.distance_min = EPAISSEUR / 2 + JEU
    co.use_self_collision = True
    co.self_distance_min = EPAISSEUR / 2
    co.self_friction = 5
    o.modifiers["Tissu"].point_cache.frame_start = 1
    o.modifiers["Tissu"].point_cache.frame_end = TIRAGE + REPOS


def _cuire(o):
    """Joue la simulation image par image : en arrière-plan, rien ne l'avance tout seul."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, TIRAGE + REPOS
    for f in range(1, TIRAGE + REPOS + 1):
        scene.frame_set(f)
    return bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))


def keres(coin, normale):
    """L'anneau d'or qui prend les deux épaisseurs à la pointe du repli : son plan est celui
    de la normale et de la verticale, donc il traverse l'étoffe."""
    axe = normale.cross(Vector((0, 0, 1)))
    axe = axe.normalized() if axe.length > 1e-6 else Vector((1, 0, 0))
    bpy.ops.mesh.primitive_torus_add(major_radius=1.6 * EPAISSEUR, minor_radius=0.25 * EPAISSEUR,
                                     major_segments=24, minor_segments=8, location=coin,
                                     rotation=Vector((0, 0, 1)).rotation_difference(axe).to_euler())
    anneau = bpy.context.object
    me = bpy.data.meshes.new_from_object(anneau.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(anneau.matrix_world)
    me.name = "Perifa_keres"
    me.shade_smooth()
    bpy.data.objects.remove(anneau)
    return me


def epaissir(o):
    """L'étoffe posée reçoit son tefa'h d'épaisseur, de part et d'autre de la nappe simulée."""
    epais = o.modifiers.new("Tefah", 'SOLIDIFY')
    epais.thickness = EPAISSEUR
    epais.offset = 0.0
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = "Perifa"
    me.shade_smooth()
    return me


def allongement(me):
    """Écart de longueur des arêtes de la nappe simulée à leur longueur au repos, lue dans `UVMap` : p95 et maximum."""
    uv = me.uv_layers["UVMap"].data
    par_sommet = {me.loops[i].vertex_index: (uv[i].uv[0] * LARGEUR, uv[i].uv[1] * HAUTEUR) for i in range(len(me.loops))}
    ecarts = []
    for a in me.edges:
        i, j = a.vertices
        (ui, vi), (uj, vj) = par_sommet[i], par_sommet[j]
        repos = math.hypot(ui - uj, vi - vj)
        if repos > PAS / 2:
            ecarts.append(abs((me.vertices[i].co - me.vertices[j].co).length - repos) / repos)
    ecarts.sort()
    return ecarts[int(0.95 * len(ecarts))], ecarts[-1]


def dans_le_repere_voisin(me, voisin):
    """Copie de `me` dans le repère de l'autre parokhet : leurs coins se replient de murs opposés,
    x se retourne, et l'autre nappe est à ENTRAXE du côté `voisin`."""
    copie = me.copy()
    copie.transform(Matrix.Translation((LARGEUR, voisin * ENTRAXE, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0)))
    copie.flip_normals()
    return copie


def parokhet(nom, voisin, rideau_voisin=None):
    """Cuit une parokhet : `voisin` dit de quel côté l'autre barre l'ama de Traksin, `rideau_voisin`
    la donne déjà cuite, dans ce repère-ci."""
    o = nappe()
    crochet(o)
    etoffe(o)
    obstacles(voisin, rideau_voisin)
    pose = _cuire(o)
    coin, normale = pose.vertices[0].co.copy(), pose.vertices[0].normal.copy()
    anneau = keres(coin, normale)
    anneau.name = f"Perifa_{nom}_keres"
    bpy.data.meshes.remove(pose)
    me = epaissir(o)
    me.name = f"Perifa_{nom}"
    for reste in list(bpy.context.scene.objects):
        bpy.data.objects.remove(reste)
    for copie in rideau_voisin or ():
        bpy.data.meshes.remove(copie)
    bpy.context.scene.frame_set(1)
    ys = [v.co.y for v in me.vertices]
    print(f"Perifa {nom} : {len(me.polygons)} faces, débord de {min(ys):.2f} à {max(ys):.2f} m ; "
          f"keres à x = {coin.x / AMA:.2f}, z = {coin.z / AMA:.2f} amot ; allongement p95 %.1f %%, max %.1f %%" % tuple(100 * e for e in allongement(me)))
    return me, anneau


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # L'intérieure d'abord, contre un plan ; l'extérieure ensuite, contre l'intérieure telle qu'elle pend :
    # simulées chacune contre un plan, les deux ballonnaient dans l'ama de Traksin et s'y croisaient.
    interieure = parokhet("int", +1)
    exterieure = parokhet("ext", -1, [dans_le_repere_voisin(me, -1) for me in interieure])
    sorties = {*interieure, *exterieure}
    bpy.data.libraries.write(str(SORTIE), sorties, fake_user=True, compress=True)
    print(f"écrit {SORTIE}")


if __name__ == "__main__":
    main()
