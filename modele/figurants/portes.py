"""Les portes que les avodot ouvrent : un vantail tourne sur son gond, et le cohen qui le mène ne lâche pas l'anneau."""
import math
from typing import NamedTuple

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA

from .du_decor import PieceDuDecor
from .gestes_de_service import aller_retour, une_main
from .matieres import OR
from .appuis import ecart_d_angle
from .partition import Prise

# À un pas du vantail, le bras à demi tendu.
A_UN_PAS = 0.50
HAUTEUR_DE_L_ANNEAU = 1.12
DE_BIAIS = math.radians(70.0)
LANCEE = 0.2            # part du tour où le vantail prend sa vitesse, et où il la perd


def a_vitesse_egale(u):
    """Un vantail lourd se lance, tourne d'un même pas, puis s'arrête : qui le mène n'a jamais à courir."""
    u = min(max(u, 0.0), 1.0)
    if u > 0.5:
        return 1.0 - a_vitesse_egale(1.0 - u)
    return (u * u / (2.0 * LANCEE) if u < LANCEE else u - LANCEE / 2.0) / (1.0 - LANCEE)


class Battant(NamedTuple):
    """`piece` : le vantail du Temple ; `gond` : où il tourne ; `anneau` : du gond à la main, comme le décor le montre, ouvert ; en amot. `ferme` : de combien il tourne pour fermer la baie, en degrés."""
    piece: object
    gond: tuple
    anneau: tuple
    ferme: float


class Vantail:
    def __init__(self, avoda, nom, battant):
        self.gond, self.anneau, self.ferme = Vector(battant.gond) * AMA, Vector((*battant.anneau, 0.0)) * AMA, math.radians(battant.ferme)
        self.tours = []
        self.chose = avoda.emprunte(nom, battant.piece.se_ferme(self.gond, self.ferme), Matrix.Identity(4))
        self.chose.prises = [Prise(0.0, self.matrice)]

    def part_de_tour(self, t):
        """1 : la baie est fermée ; 0 : il est où le décor le montre."""
        reste = 1.0
        for debut, duree, vers in self.tours:
            if t < debut:
                break
            reste += (vers - reste) * a_vitesse_egale((t - debut) / duree)
        return reste

    def matrice(self, t):
        return Matrix.Translation(self.gond) @ Matrix.Rotation(self.ferme * self.part_de_tour(t), 4, "Z")

    def tourne(self, debut, duree, vers):
        self.tours.append((debut, duree, vers))
        return self

    def anneau_a(self, t, sol=0.0):
        au_sol = self.matrice(t) @ self.anneau
        return Vector((au_sol.x, au_sol.y, sol + HAUTEUR_DE_L_ANNEAU))

    def _normale(self, part, cote):
        """Du vantail vers celui qui le mène, à cette part de tour ; `cote` : 1 ou -1, de quel côté il se tient."""
        plan = Matrix.Rotation(self.ferme * part, 3, "Z") @ self.anneau
        return Vector((-plan.y, plan.x)).normalized() * cote

    def _vient_vers(self, cote):
        a_mi_tour = Matrix.Rotation(self.ferme / 2.0, 3, "Z") @ self.anneau
        return self._normale(1.0, cote).dot(a_mi_tour.xy) > 0.0

    def aupres(self, t, cote):
        """Où l'on se tient pour le mener, en mètres, et le cap vers lui. Qui le pousse reste contre lui ; qui le tire recule devant lui, et le vantail passe à côté."""
        normale = self._normale(1.0 if self._vient_vers(cote) else self.part_de_tour(t), cote)
        return self.anneau_a(t).xy + normale * A_UN_PAS, math.atan2(-normale.y, -normale.x)

    def mene_par(self, joueur, duree, vers, cote, main="r"):
        """Il le tire ou le pousse, selon le côté où il est, et marche avec lui."""
        debut, pris = joueur.t, 0.8
        self.tourne(debut + pris, duree - pris - 0.6, vers)
        ici = joueur.ici.copy()

        def lieu(u):
            t = debut + u * duree
            la, cap = self.aupres(t, cote)
            va = self.aupres(t + 0.1, cote)[0] - self.aupres(t - 0.1, cote)[0]
            # Il ne marche pas de côté : il se tourne à demi vers où le vantail l'emmène ; à reculons, il reste face à lui.
            tourne = DE_BIAIS * math.sin(ecart_d_angle(cap, math.atan2(va.y, va.x))) if va.length > 1e-6 else 0.0
            return ici.lerp(la, G.lisse(u * duree / pris)), cap + tourne * G.lisse(va.length / 0.2 / 0.9)

        def regles(j, u, t):
            prise = j.dans_son_repere(self.anneau_a(t, j.pieds_a(t)), t)
            return une_main(j, j.corps_debout(t), main, prise, aller_retour(u, pris / duree, 1.0 - 0.6 / duree))
        return joueur.accompagne(duree, lieu, regles)


def vantail_d_or(prefixes, gond, forme=Matrix.Identity(3)):
    return PieceDuDecor(prefixes, gond, forme).teinte(OR)
