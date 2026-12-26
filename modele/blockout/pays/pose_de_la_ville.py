"""Les volumes de bati.py maillés dans Blender : un maillage par tuile, une matière par surface."""
import math

import bpy
from mathutils import Vector, geometry

from .bati import SURFACES, Coupole, Couronne, Dalle, Enceinte, Fut, Pan


def _remplir(anneaux, z):
    """Les triangles d'un contour troué, tournés vers le haut."""
    points = [Vector((*p, z)) for anneau in anneaux for p in anneau]
    for a, b, c in geometry.tessellate_polygon([[Vector((*p, z)) for p in anneau] for anneau in anneaux]):
        vers_le_haut = (points[b] - points[a]).cross(points[c] - points[a]).z >= 0
        yield [tuple(points[k]) for k in ((a, b, c) if vers_le_haut else (a, c, b))]


def _bandes(bas, haut):
    n = len(bas)
    return [[bas[i], bas[(i + 1) % n], haut[(i + 1) % n], haut[i]] for i in range(n)]


def _cercle(c, rayon, z, segments=12):
    return [(c[0] + rayon * math.cos(2 * math.pi * k / segments), c[1] + rayon * math.sin(2 * math.pi * k / segments), z)
            for k in range(segments)]


def _faces(volume):
    match volume:
        case Enceinte():
            return _bandes([(*p, volume.bas) for p in volume.anneau], [(*p, volume.haut) for p in volume.anneau])
        case Dalle():
            return list(_remplir(volume.anneaux, volume.z))
        case Couronne():
            return _bandes([(*p, volume.z) for p in volume.dehors], [(*p, volume.z) for p in volume.dedans])
        case Pan():
            return [volume.points]
        case Fut():
            haut = _cercle(volume.centre, volume.rayon, volume.bas + volume.hauteur, 8)
            return _bandes(_cercle(volume.centre, volume.rayon, volume.bas, 8), haut) + [haut]
        case Coupole():
            rangs = [_cercle(volume.centre, volume.rayon * math.cos(a), volume.base + volume.fleche * math.sin(a))
                     for a in (0, math.pi / 8, math.pi / 4, 3 * math.pi / 8)]
            sommet = (*volume.centre, volume.base + volume.fleche)
            pointe = [[p, q, sommet] for p, q in zip(rangs[-1], rangs[-1][1:] + rangs[-1][:1])]
            return [f for bas, haut in zip(rangs, rangs[1:]) for f in _bandes(bas, haut)] + pointe


def poser(nom, volumes, matieres, collection):
    """`matieres` : une par surface de bati.py, dans leur ordre."""
    # Deux faces voisines partagent leurs sommets : chacune avec les siens, la ville pesait dix mégaoctets de plus dans le .blend.
    rangs, faces, emplacements = {}, [], []
    for volume in volumes:
        for points in _faces(volume):
            faces.append([rangs.setdefault(tuple(point), len(rangs)) for point in points])
            emplacements.append(volume.code // SURFACES % 8)
    maillage = bpy.data.meshes.new(nom)
    maillage.from_pydata(list(rangs), [], faces)
    for matiere in matieres:
        maillage.materials.append(matiere)
    maillage.polygons.foreach_set("material_index", emplacements)
    maillage.update()
    objet = bpy.data.objects.new(nom, maillage)
    bpy.data.collections[collection].objects.link(objet)
    return objet
