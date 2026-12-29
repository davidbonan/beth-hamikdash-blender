"""L'agneau du tamid, vivant : il suit qui le mène, ses pattes vont, il boit, on le couche. Un corps et quatre pattes, rigides chacun."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from .betes import DEMI_EPAISSEUR_DU_SEH, GORGE_DU_SEH, LAINE_DU_SEH, SEH_BLEND
from .matieres import poil, teinter_maillage
from .mise_en_scene import IMAGES
from .partition import fondre

# Dans le repère de l'agneau (`beit_hamikdash_seh.py`) : où chaque patte tourne, et d'où elle part dans le pas, la diagonale ensemble.
PATTES = {"av_g": (Vector((0.64, 0.065, 0.36)), 0.0), "av_d": (Vector((0.64, -0.065, 0.36)), 0.5),
          "ar_g": (Vector((0.10, 0.065, 0.36)), 0.5), "ar_d": (Vector((0.10, -0.065, 0.36)), 0.0)}
COUPE, DANS_LE_CORPS = 0.27, 0.34
FOULEE_DU_SEH, OUVERTURE = 0.62, 0.42


def _maille_du_seh(garder, nom, origine=Vector()):
    with bpy.data.libraries.load(str(SEH_BLEND)) as (_, charge):
        charge.meshes = ["Seh"]
    me = charge.meshes[0]
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not garder(v.co)], context="VERTS")
    bmesh.ops.translate(bm, verts=bm.verts, vec=-origine)
    bm.to_mesh(me)
    bm.free()
    teinter_maillage(me, LAINE_DU_SEH)
    me.materials.append(poil())
    return bpy.data.objects.new(nom, me)


def _corps_du_seh():
    return _maille_du_seh(lambda p: p.z > COUPE or p.x > 0.74, "corps")


def _patte(cle):
    """Elle monte dans le corps : la laine cache l'articulation."""
    pivot, _ = PATTES[cle]
    sienne = lambda p: p.z < DANS_LE_CORPS and (p.x > 0.4) == (pivot.x > 0.4) and (p.y > 0) == (pivot.y > 0) and p.x < 0.74
    return lambda: _maille_du_seh(sienne, cle, pivot)


class SehEnMarche:
    """`place(t)` : le sol sous la pointe de ses fesses, son x vers le museau."""

    def __init__(self, avoda, depart):
        self.avoda, self.parcours, self.pli = avoda, [0.0], []
        self.corps = avoda.chose("seh", _corps_du_seh, depart)
        self.pattes = [self._une_patte(cle) for cle in PATTES]

    def _une_patte(self, cle):
        pivot, phase = PATTES[cle]
        patte = self.avoda.chose(f"seh_{cle}", _patte(cle), self.corps.matrice_a(0.0))

        def matrice(t):
            pas = self._marche(t)
            angle = OUVERTURE * pas * math.sin(2.0 * math.pi * (self._parcouru(t) / FOULEE_DU_SEH + phase)) + self._pli(t) * (1.0 if pivot.x > 0.4 else -1.0)
            return self.corps.matrice_a(t) @ Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, "Y")
        patte.prises[0], patte.contenant = patte.prises[0]._replace(matrice=matrice), self.corps
        return patte

    def _parcouru(self, t):
        trame = max(round(t * IMAGES), 0)
        while len(self.parcours) <= trame:
            f = len(self.parcours)
            ici, avant = (self.corps.matrice_a(k / IMAGES).translation for k in (f, f - 1))
            self.parcours.append(self.parcours[-1] + (ici - avant).to_2d().length)
        return self.parcours[trame]

    def _marche(self, t):
        """0 à l'arrêt, 1 à l'allure."""
        return min((self._parcouru(t + 0.15) - self._parcouru(max(t - 0.15, 0.0))) / 0.24, 1.0) if not self._pli(t) else 0.0

    def _pli(self, t):
        return max((min(max((t - debut) / duree, 0.0), 1.0) * 0.35 for debut, duree in self.pli), default=0.0)

    def suit(self, meneur, des=None):
        """« מוֹשְׁכוֹ וְהוֹלֵךְ » (Tamid 3:5) : à sa gauche, l'encolure sous sa main."""
        a_sa_gauche = lambda j, t, poses: Matrix.Translation((0.40, 0.52, j.h.sol)) @ Matrix.Rotation(-math.pi / 2.0, 4, "Z")
        self.corps.tenu(meneur, a_sa_gauche, des=des)
        return self

    def s_arrete(self, des):
        ici = self.corps.matrice_a(des)
        self.corps.prises.append(self.corps.prises[-1]._replace(debut=des, matrice=lambda t: ici, fondu=0.0, joueur=None))
        return ici

    def se_couche(self, gorge, des, duree):
        """« רֹאשׁוֹ לַדָּרוֹם וּפָנָיו לַמַּעֲרָב » (Tamid 4:1) : le museau au sud, les pattes à l'ouest ; `gorge` au sol, dans le monde."""
        debout, tourne = self.corps.matrice_a(des), Matrix(((0, 0, 1), (-1, 0, 0), (0, -1, 0)))
        couche = tourne.to_4x4()
        couche.translation = Vector(gorge) + Vector((0.0, 0.0, DEMI_EPAISSEUR_DU_SEH)) - tourne @ GORGE_DU_SEH

        def matrice(t):
            u = min(max((t - des) / duree, 0.0), 1.0)
            part = u * u * (3.0 - 2.0 * u)
            m = fondre(debout, couche, part)
            m.translation.z += 0.10 * math.sin(math.pi * part)
            return m
        self.corps.prises.append(self.corps.prises[-1]._replace(debut=des, matrice=matrice, ecart=0.10, joueur=None))
        self.pli.append((des, duree))
        return matrice


def main_sur_l_encolure(j, regles, t):
    """La gauche sur la laine, la droite libre."""
    from .gestes_de_service import une_main
    return une_main(j, regles, "l", Vector((0.36, -0.10, j.h.sol + 0.74)))
