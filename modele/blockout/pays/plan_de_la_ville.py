"""Ce que chaque emprise d'OSM devient — maison de la vieille ville, immeuble, maison de village, ruine — et où
courent les murailles. En mètres dans les axes de la scène ; le calage et le relief sont donnés par l'appelant."""
import math

from .bati import MODERNE, RUINE, VIEILLE_VILLE, VILLAGE, Maison, batir, rempart
from .geometrie import centre, dans, distance_au_bord, tirage
from .tombeaux_du_kidron import TOMBEAUX

PORTEE_DU_DETAIL = 1100     # m depuis le rocher : au-delà, un parapet ne tient plus un pixel depuis l'esplanade
TUILE = 480                 # m : les maisons sont fondues par tuile
H_DES_RUINES = 2.5
EST_DE_LA_VILLE = 150       # m à l'est du rocher : le Kidron, Silwan et le mont des Oliviers
# OSM les donne basses ou sans hauteur : la coupole de la Hourva, rebâtie en 2010, culmine à vingt-quatre mètres.
MONUMENTS = {"Hurva Synagogue": 17.0}


def _metres(valeur):
    try:
        return float(str(valeur).replace("m", "").strip())
    except ValueError:
        return None


def hauteur_batiment(etiquettes, cle):
    """La hauteur OSM, sinon ses niveaux, sinon deux à trois niveaux (CHOIX)."""
    if etiquettes.get("name:en") in MONUMENTS:
        return MONUMENTS[etiquettes["name:en"]]
    hauteur = _metres(etiquettes.get("height", ""))
    if hauteur:
        return hauteur
    niveaux = _metres(etiquettes.get("building:levels", ""))
    return 3.2 * niveaux + 1 if niveaux else 6.5 + 4 * tirage(cle, 9)


class PlanDeLaVille:
    def __init__(self, donnees, vers_scene, sol):
        """`vers_scene(est, nord)` : mètres du relevé → mètres de la scène ; `sol(x, y)` : cote du relief."""
        self.sol = sol
        self.rocher = vers_scene(0, 0)
        self.est = vers_scene(EST_DE_LA_VILLE, 0)[0]
        self.haram = [vers_scene(*p) for p in donnees["haram"]]
        self.traces = [[vers_scene(*p) for p in trace] for trace in donnees["murailles"]]
        points = [p for trace in self.traces for p in trace]
        self.coeur = centre(points)
        # La ville close se voit entière de son milieu : ses points de muraille, pris en tournant, en font le contour.
        self.contour = sorted(points, key=lambda p: math.atan2(p[1] - self.coeur[1], p[0] - self.coeur[0]))

    def genre(self, c):
        if dans(c, self.contour):
            return VIEILLE_VILLE
        return VILLAGE if c[0] > self.est else MODERNE

    def maison(self, cle, etiquettes, anneau, trous, sols, haut=None, ruine=False):
        c = centre(anneau)
        if ruine:
            return Maison(cle, anneau, trous, sols, max(sols) + H_DES_RUINES, RUINE, False)
        if haut is None:
            haut = max(sols) + hauteur_batiment(etiquettes, cle)
        return Maison(cle, anneau, trous, sols, haut, self.genre(c), math.dist(c, self.rocher) < PORTEE_DU_DETAIL,
                      etiquettes.get("roof:shape", ""))

    def _suit_le_haram(self, trace):
        """Un tronçon de muraille qui longe le Haram est son mur, déjà bâti."""
        proches = sum(dans(p, self.haram) or distance_au_bord(p, self.haram) < 7 for p in trace)
        return proches > 0.6 * len(trace)

    def murailles(self):
        return [trace for trace in self.traces if not self._suit_le_haram(trace)]


def volumes_par_tuile(plan, maisons):
    """{(i, j): volumes}, maisons et murailles."""
    tuiles = {}
    ranger = lambda p, volumes: tuiles.setdefault((math.floor(p[0] / TUILE), math.floor(p[1] / TUILE)), []).extend(volumes)
    for maison in maisons:
        ranger(centre(maison.anneau), TOMBEAUX.get(maison.cle, batir)(maison))
    for k, trace in enumerate(plan.murailles()):
        for milieu, volumes in rempart(trace, plan.coeur, plan.sol, f"muraille{k}"):
            ranger(milieu, volumes)
    return dict(sorted(tuiles.items()))
