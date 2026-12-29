"""Se baisser juste assez pour que les mains arrivent où il faut : s'accroupir, se pencher, avancer un pied."""
from typing import NamedTuple

import numpy as np
from mathutils import Vector

import beit_hamikdash_gestes as G

ACCROUPI, RECUL, BASCULE, COURBURE = 0.60, 0.20, 0.50, 0.55
PIED_EN_AVANT, BASSIN_EN_AVANT = 0.32, 0.28
CREUX_DE_LA_MAIN = 0.085
BRAS_TENDU = 0.94
ACCROUPI_OU_PENCHE = np.meshgrid(np.linspace(0.0, 1.0, 51), np.linspace(0.0, 1.0, 41), indexing="ij")
FENTES = np.linspace(0.0, 1.0, 9)[:, None, None]
CE_QUE_COUTE_UN_METRE, INDIFFERENCE = 100.0, 0.002   # d'effort : une main trop courte ; deux postures qui se valent


class Posture(NamedTuple):
    """Ce qu'il fait pour atteindre, de 0 à 1 : s'accroupir, le buste vers ce que les mains vont prendre à terre ; se pencher en plus ; avancer le pied gauche."""
    accroupi: float
    penche: float = 0.0
    fente: float = 0.0

    def a(self, part):
        return Posture(*(combien * part for combien in self))

    def vers(self, autre, part):
        return Posture(*(de + (a - de) * part for de, a in zip(self, autre)))


def se_mettre(a, posture):
    accroupi, penche, fente = posture
    return G.composer(G.pied(a, "l", G.GAUCHE * 0.07 * accroupi + G.DEVANT * PIED_EN_AVANT * fente), G.pied(a, "r", -G.GAUCHE * 0.07 * accroupi),
                      G.bassin(Vector((0.0, RECUL * accroupi - 0.10 * penche - BASSIN_EN_AVANT * fente, -ACCROUPI * accroupi)), tangage=BASCULE * accroupi + 0.35 * penche),
                      G.buste(flexion=COURBURE * accroupi + 0.30 * penche), G.tete(flexion=0.22 * accroupi - 0.20 * penche))


def _epaules_selon_la_posture(a):
    """Où va chaque épaule selon qu'il s'accroupit et se penche, sur la grille `ACCROUPI_OU_PENCHE`."""
    if not a.postures:
        noeuds = [np.linspace(0.0, 1.0, n) for n in (11, 9)]
        poses = [[a.sq.resoudre(se_mettre(a, Posture(accroupi, penche)))[0] for penche in noeuds[1]] for accroupi in noeuds[0]]
        for cote in "lr":
            lieux = np.array([[p[f"upperarm_{cote}"].translation[:] for p in rangee] for rangee in poses])
            for axe, (n, fins) in enumerate(zip(noeuds, (ACCROUPI_OU_PENCHE[0][:, 0], ACCROUPI_OU_PENCHE[1][0]))):
                lieux = np.apply_along_axis(lambda v: np.interp(fins, n, v), axe, lieux)
            a.postures[cote] = lieux[None] + FENTES[..., None] * np.array(G.DEVANT * BASSIN_EN_AVANT)
    return a.postures


def posture_pour(a, paumes):
    """Le moindre effort qui amène chaque paume, ou chaque poing, où il faut : des couples (côté, point), en repère d'armature."""
    epaules, (accroupi, penche) = _epaules_selon_la_posture(a), ACCROUPI_OU_PENCHE
    portee = BRAS_TENDU * (a.sq.longueur["upperarm_l"] + a.sq.longueur["lowerarm_l"]) + CREUX_DE_LA_MAIN
    manque = np.max([np.maximum(np.linalg.norm(epaules[c] - np.array(p), axis=-1) - portee, 0.0) for c, p in paumes], axis=0)
    trop_bas = accroupi - min(flexion_pour(a, p) for _, p in paumes)
    # Au carré, un peu de chaque coûte moins que tout l'un : la posture suit la main sans sauter de l'une à l'autre.
    effort = np.where(trop_bas < 0.0, 2.0 * trop_bas, trop_bas) ** 2 + (0.6 * penche) ** 2 + (0.45 * FENTES) ** 2 + CE_QUE_COUTE_UN_METRE * manque
    poids = np.exp((effort.min() - effort) / INDIFFERENCE)
    return Posture(*(float((combien * poids).sum() / poids.sum()) for combien in (accroupi, penche, FENTES)))


def flexion_pour(a, point):
    """Combien se baisser pour y mettre la main : rien à hauteur de taille, tout à terre."""
    return min(max((0.95 - (point.z - a.sol)) / 0.92, 0.0), 1.0)
