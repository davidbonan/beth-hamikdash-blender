"""Ce que le Temple bâtit et qu'une avoda met en mouvement : un vantail, le Kiyor, la dalle des clefs. La visite les découpe dans son propre décor, où ils gardent leur lumière cuite ; ici une seule teinte suffit."""
import functools
import pathlib

import bmesh
import bpy
from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA, concept_de
from beit_hamikdash_visite import concepts as concepts_du_json

from .matieres import metal, teinter_maillage

TEMPLE = pathlib.Path(__file__).resolve().parent.parent / "beit_hamikdash.blend"
JEU = 0.002   # m
# De Blender à la visite : y vers le haut.
VERS_LA_VISITE = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


concepts = functools.lru_cache(maxsize=None)(concepts_du_json)


@functools.lru_cache(maxsize=None)
def _maillages(prefixes):
    """{nom: maillage posé dans le Temple}."""
    with bpy.data.libraries.load(str(TEMPLE)) as (source, charge):
        charge.objects = [nom for nom in source.objects if nom.startswith(prefixes)]
    objets = [o for o in charge.objects if o is not None and o.type == "MESH"]
    if not objets:
        raise ValueError(f"rien dans le Temple ne commence par {prefixes}")
    poses = {}
    for objet in objets:
        me = objet.data.copy()
        me.transform(objet.matrix_basis)
        me.use_fake_user = True
        poses[objet.name] = me
        bpy.data.objects.remove(objet)
    return poses


def _en_colonnes(matrice):
    """Dans le repère de la visite, comme une Matrix4 de three les range."""
    la = VERS_LA_VISITE @ matrice @ VERS_LA_VISITE.inverted()
    return [round(la[ligne][colonne], 6) for colonne in range(4) for ligne in range(4)]


def _bornes(points):
    return tuple(tuple(f(p[k] for p in points) for k in range(3)) for f in (min, max))


def _contient(grande, petite):
    return all(grande[0][k] <= petite[0][k] + 1e-6 and grande[1][k] >= petite[1][k] - 1e-6 for k in range(3))


class PieceDuDecor:
    """Les objets dont le nom commence par `prefixes`, `pivot`, en amot, à l'origine, puis `forme` : étirés, retournés ou en miroir."""

    def __init__(self, prefixes, pivot, forme=Matrix.Identity(3)):
        self.prefixes, self.couleur, self.matiere, self.reste_en_place = tuple(prefixes), (0.8, 0.8, 0.8), metal, False
        self.pose = forme.to_4x4() @ Matrix.Translation(-Vector(pivot) * AMA)
        self.fermeture = None

    def teinte(self, couleur, matiere=metal):
        self.couleur, self.matiere = couleur, matiere
        return self

    def en_double(self):
        """Le décor garde la sienne : ce n'est que son modèle."""
        self.reste_en_place = True
        return self

    def se_ferme(self, gond, tour):
        """Un vantail : `tour`, en radians, l'amène sur sa baie, où il a sa propre lumière cuite (beit_hamikdash_portes_fermees.py)."""
        self.fermeture = tour, Matrix.Translation(gond) @ Matrix.Rotation(tour, 4, "Z")
        return self

    def bornes(self):
        """Dans le Temple, en mètres."""
        return _bornes([v.co for me in _maillages(self.prefixes).values() for v in me.vertices])

    def _boites(self, concept):
        """Celles de ses objets, en repère de la visite ; une boîte tenue dans une autre n'y ajoute rien."""
        siennes = []
        for nom, me in _maillages(self.prefixes).items():
            if concept_de(nom, concepts()) == concept:
                (x0, y0, z0), (x1, y1, z1) = _bornes([v.co for v in me.vertices])
                siennes.append(((x0 - JEU, z0 - JEU, -y1 - JEU), (x1 + JEU, z1 + JEU, -y0 + JEU)))
        return [b for k, b in enumerate(siennes) if not any(_contient(autre, b) and (k > n or not _contient(b, autre)) for n, autre in enumerate(siennes) if n != k)]

    def _voisins_pris(self, concept, boites):
        """Les coins des faces d'un voisin qu'une boîte prendrait : l'encadrement contre le vantail, la corde sur le tambour."""
        coins = set()
        for nom, me in _maillages(tuple(p for p, ident in concepts() if ident == concept)).items():
            if nom.startswith(self.prefixes) or concept_de(nom, concepts()) != concept:
                continue
            points = [(v.co.x, v.co.z, -v.co.y) for v in me.vertices]
            for face in me.polygons:
                siens = [points[i] for i in face.vertices]
                if any(all(_contient(b, (p, p)) for p in siens) for b in boites):
                    coins.update(tuple(round(c, 4) for c in p) for p in siens)
        return sorted(coins)

    def fiche(self):
        prises = {concept: self._boites(concept) for concept in sorted({concept_de(nom, concepts()) for nom in _maillages(self.prefixes)})}
        laisses = {concept: self._voisins_pris(concept, boites) for concept, boites in prises.items()}
        tour, sur_la_baie = self.fermeture or (0.0, None)
        return {"boites": {concept: [[[round(c, 4) for c in coin] for coin in b] for b in boites] for concept, boites in prises.items()},
                "laisse": {concept: coins for concept, coins in laisses.items() if coins},
                "pose": _en_colonnes(self.pose), **({"reste_en_place": True} if self.reste_en_place else {}),
                **({"ferme": {"tour": round(abs(tour), 6), "place": _en_colonnes(sur_la_baie @ self.pose)}} if tour else {})}

    def __call__(self):
        bm = bmesh.new()
        for modele in _maillages(self.prefixes).values():
            me = modele.copy()
            me.transform(self.pose)
            if self.pose.is_negative:
                me.flip_normals()
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        for calque in list(bm.loops.layers.uv):
            bm.loops.layers.uv.remove(calque)
        for calque in [*bm.loops.layers.color, *bm.loops.layers.float_color]:
            (bm.loops.layers.color if calque in list(bm.loops.layers.color) else bm.loops.layers.float_color).remove(calque)
        me = bpy.data.meshes.new(self.prefixes[0])
        bm.to_mesh(me)
        bm.free()
        for face in me.polygons:
            face.material_index = 0
        teinter_maillage(me, self.couleur)
        me.materials.append(self.matiere())
        return bpy.data.objects.new(self.prefixes[0], me)


def repere_de_la_piece(nom):
    """Ce que le clip fait bouger à sa place dans le fichier de l'avoda : un grain, que la visite ne trace pas."""
    me = bpy.data.meshes.new(nom)
    me.from_pydata([(0.0, 0.0, 0.0), (0.001, 0.0, 0.0), (0.0, 0.001, 0.0)], [], [(0, 1, 2)])
    teinter_maillage(me, (0.0, 0.0, 0.0))
    me.materials.append(metal())
    return bpy.data.objects.new(nom, me)
