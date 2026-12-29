"""Le grand portail du Heikhal, deux vantaux au-dedans et deux au-dehors (Middot 4:1), et le guichet du nord par où l'on vient les ouvrir (4:2 ; Tamid 3:7)."""
import math

from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA, Z_BAT

from ..partition import Prise
from ..portes import Battant, Vantail, vantail_d_or

# heikhal.py : les vantaux rabattus ; un vantail de 4,8 ne ferme sa moitié de dix amot qu'étiré jusqu'au milieu.
DEHORS, DEDANS, DEMI_BAIE = -92.3, -98.15, (4.85, 5.05)
# heikhal.py : GOND_DU_PISHPASH, BATTANT_DU_PISHPASH, et l'anneau.
GUICHET, DEMI_EPAISSEUR = (-92.3, 6.02, Z_BAT), 0.1
MILIEU_DU_GUICHET = 7.05


def grand_portail(avoda):
    """Fermé : ({côté: vantail du dedans}, {côté: vantail du dehors}), 1 au nord et -1 au sud."""
    dedans, dehors = {}, {}
    for cote, nom in ((1.0, "N"), (-1.0, "S")):
        gond = (DEDANS, DEMI_BAIE[1] * cote, Z_BAT)
        vantail = vantail_d_or((f"Heikhal_porte_int_{nom}",), gond, Matrix.Diagonal((1.0, DEMI_BAIE[1] / 4.8, 1.0)))
        dedans[cote] = Vantail(avoda, f"vantail_int_{nom.lower()}", Battant(vantail, gond, (-0.1, 4.2 * cote), 180.0 * cote))
        gond = (DEHORS, DEMI_BAIE[0] * cote, Z_BAT)
        vantail = vantail_d_or((f"Heikhal_porte_{nom}",), gond, Matrix.Diagonal((DEMI_BAIE[0] / 4.7, 1.0, 1.0)))
        dehors[cote] = Vantail(avoda, f"vantail_ext_{nom.lower()}", Battant(vantail, gond, (-4.0, 0.0), 90.0 * cote))
    return dedans, dehors


def guichet_du_nord(avoda):
    return Vantail(avoda, "guichet", Battant(vantail_d_or(("Heikhal_pishpash",), GUICHET), GUICHET, (-1.6, DEMI_EPAISSEUR), -90.0))


def laisser_dans_la_serrure(clef, vantail, des):
    """Elle y reste, et tourne avec le battant."""
    en_place = vantail.matrice(des).inverted() @ clef.matrice_a(des)
    clef.prises.append(Prise(des, lambda t: vantail.matrice(t) @ en_place, fondu=0.0))


def serrure_du_guichet(vantail, t, hauteur):
    """À `hauteur` amot du seuil, au bord qui s'ouvre."""
    return vantail.matrice(t) @ (Vector((-1.62, DEMI_EPAISSEUR, hauteur)) * AMA)
