"""Les portes du Beit HaMoked, que la nuit tient fermées (Middot 1:7-9) : au nord sur le 'Heil, au sud sur l'Azara, son guichet dans le vantail ouest."""
from mathutils import Matrix

from ..portes import Battant, Vantail, vantail_d_or

CONCEPT = "shaarei_beit_hamoked"
# lishkot.py : VANTAUX_Y, VANTAIL_O, PISHPASH.
GOND_O, GOND_E, SEUIL_DU_GUICHET = (-22.0, 57.5, 0.0), (-12.0, 57.5, 0.0), 1.52
GUICHET = (-20.48, 57.5, 0.0)
MILIEU_DU_GUICHET = -19.5
SEUIL_DU_NORD = 82.9
JUSQU_AU_BORD = (0.0, 4.45)
EN_MIROIR = Matrix.Diagonal((-1.0, 1.0, 1.0))


def _aux_deux_bouts(x, y):
    """Les sommets d'un montant, à son pied et au linteau : de `x` et `y`, chacun de tant à tant."""
    return [((x[0] - 0.005, y[0] - 0.005, z0), (x[1] + 0.005, y[1] + 0.005, z1)) for z0, z1 in ((-0.01, 0.01), (19.89, 20.01))]


def portes_de_l_azara(avoda):
    """Fermées, chacune d'une pièce : l'ouest, son guichet clos, et l'est."""
    ouest = Battant(vantail_d_or(("Beit_HaMoked_S_vantail_O", "Beit_HaMoked_S_pishpash"), GOND_O), GOND_O, JUSQU_AU_BORD, -90.0)
    est = Battant(vantail_d_or(("Beit_HaMoked_S_vantail_E",), GOND_E), GOND_E, JUSQU_AU_BORD, 90.0)
    return Vantail(avoda, "vantail_o", ouest), Vantail(avoda, "vantail_e", est)


def guichet_de_l_azara(avoda):
    """« פֶּתַח קָטָן שֶׁבְּתוֹךְ גּוּפוֹ שֶׁל פֶּתַח גָּדוֹל » (Bartenura sur Tamid 1:3) : les vantaux restent clos, lui seul tourne."""
    Vantail(avoda, "vantail_o", Battant(vantail_d_or(("Beit_HaMoked_S_vantail_O",), GOND_O), GOND_O, JUSQU_AU_BORD, -90.0))
    Vantail(avoda, "vantail_e", Battant(vantail_d_or(("Beit_HaMoked_S_vantail_E",), GOND_E), GOND_E, JUSQU_AU_BORD, 90.0))
    pivot = (GOND_O[0], GOND_O[1] + SEUIL_DU_GUICHET, 0.0)
    return Vantail(avoda, "guichet", Battant(vantail_d_or(("Beit_HaMoked_S_pishpash",), pivot), GUICHET, (0.0, 1.6), -90.0))


def porte_du_heil(avoda):
    """Le vantail est, celui qu'on ouvre au memouneh ; l'ouest reste clos."""
    avoda.efface(CONCEPT, (-22.1, 82.4, -0.1), (-21.0, 85.3, 20.1), _aux_deux_bouts((-22.0, -22.0), (84.5, 85.02)))
    avoda.efface(CONCEPT, (-13.0, 82.4, -0.1), (-11.9, 85.3, 20.1), _aux_deux_bouts((-12.0, -12.0), (84.5, 85.02)))
    gond_e, gond_o = (-12.0, SEUIL_DU_NORD, 0.0), (-22.0, SEUIL_DU_NORD, 0.0)
    du_sud = ("Beit_HaMoked_S_vantail_E",)
    Vantail(avoda, "vantail_du_heil_o", Battant(vantail_d_or(du_sud, GOND_E, EN_MIROIR).en_double(), gond_o, JUSQU_AU_BORD, -90.0))
    return Vantail(avoda, "vantail_du_heil_e", Battant(vantail_d_or(du_sud, GOND_E).en_double(), gond_e, JUSQU_AU_BORD, 90.0))
