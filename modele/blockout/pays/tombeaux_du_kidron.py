"""Les tombeaux taillés dans le roc au pied du mont des Oliviers, d'époque du Second Temple : Yad Avshalom, Zekharia, Bnei 'Hezir.

Pur Python, en volumes de bati.py. OSM n'en donne que l'emprise ; sans ce module ils étaient des maisons à fenêtres. Hauteurs et
ordonnance d'après les monuments debout — cube à colonnes ioniques, tambour et cône creusé de vingt mètres ; cube et
pyramide ; loggia à deux colonnes doriques — ; le détail des moulures : CHOIX.
"""
import math

from .bati import REMPART, TOIT, Fut, Pan, _code, _en, boite
from .geometrie import centre


class _Chantier:
    """Un repère posé au centre de l'emprise : u le long de la façade, v vers le Temple, z depuis le pied."""

    def __init__(self, maison):
        self.c, self.pied = centre(maison.anneau), max(maison.sols) - 1.0
        (x0, y0), (x1, y1) = max(zip(maison.anneau, maison.anneau[1:]), key=lambda cote: abs(cote[1][1] - cote[0][1]))
        longueur = math.dist((x0, y0), (x1, y1))
        signe = 1 if y1 > y0 else -1
        self.u = (signe * (x1 - x0) / longueur, signe * (y1 - y0) / longueur)
        self.v = (-self.u[1], self.u[0])
        # La pierre nue d'un toit de muraille : ni baies, ni joints d'appareil — tout est d'un bloc.
        self.code = _en(TOIT, _code(maison.cle, REMPART))
        self.volumes = []

    def point(self, a, b):
        return (self.c[0] + self.u[0] * a + self.v[0] * b, self.c[1] + self.u[1] * a + self.v[1] * b)

    def pave(self, a, b, bas, haut):
        """De −a à a et de −b à b, ou d'un couple de bornes à l'autre."""
        (a0, a1), (b0, b1) = (borne if isinstance(borne, tuple) else (-borne, borne) for borne in (a, b))
        cote = lambda axe, longueur: (axe[0] * longueur, axe[1] * longueur)
        boite(self.volumes, self.point(a0, b0), cote(self.u, a1 - a0), cote(self.v, b1 - b0), self.pied + bas, self.pied + haut, self.code, False)
        # Son dessous : sans lui le ciel passait sous les corniches, qu'on regarde d'en bas.
        self.volumes.append(Pan(self.code, False, [(*self.point(a, b), self.pied + bas) for a, b in ((a0, b0), (a0, b1), (a1, b1), (a1, b0))]))

    def fut(self, a, b, bas, rayon, hauteur):
        self.volumes.append(Fut(self.code, False, self.point(a, b), self.pied + bas, rayon, hauteur))

    def tronc(self, profil, cotes, biais=0.0):
        """Une surface de révolution par pans : `profil`, des (rayon, z) de bas en haut."""
        cercle = lambda rayon, z: [(*self.point(rayon * math.cos(t), rayon * math.sin(t)), self.pied + z)
                                   for t in (biais + 2 * math.pi * k / cotes for k in range(cotes))]
        for (r0, z0), (r1, z1) in zip(profil, profil[1:]):
            bas, haut = cercle(r0, z0), cercle(r1, z1)
            for k in range(cotes):
                pan = [bas[k], bas[(k + 1) % cotes], haut[(k + 1) % cotes], haut[k]]
                self.volumes.append(Pan(self.code, False, pan[:3] if r1 == 0 else pan))


def _colonnes_engagees(chantier, demi, bas, haut, rayon):
    """Deux demi-colonnes par face entre deux piliers d'angle."""
    for s in (-1, 1):
        for t in (-1, 1):
            chantier.pave(tuple(sorted((s * demi, s * (demi - 0.62)))), tuple(sorted((t * (demi + 0.12), t * (demi - 0.62)))), bas, haut)
            chantier.pave(tuple(sorted((s * (demi + 0.12), s * (demi - 0.62)))), tuple(sorted((t * demi, t * (demi - 0.62)))), bas, haut)
        for t in (-0.33, 0.33):
            for a, b in ((t * demi * 2 * 0.62, s * demi), (s * demi, t * demi * 2 * 0.62)):
                chantier.fut(a, b, bas, rayon, haut - bas - 0.45)
                chantier.pave((a - rayon * 1.35, a + rayon * 1.35), (b - rayon * 1.35, b + rayon * 1.35), haut - 0.45, haut)


def yad_avshalom(maison):
    chantier, demi = _Chantier(maison), 3.4
    chantier.pave(4.6, 4.6, -4, 0.3)
    chantier.pave(3.9, 3.9, 0.3, 0.9)
    chantier.pave(demi - 0.12, demi - 0.12, 0.9, 6.6)
    _colonnes_engagees(chantier, demi - 0.12, 0.9, 6.0, 0.36)
    chantier.pave(demi, demi, 6.0, 6.9)
    for debord, bas, haut in ((0.10, 6.9, 7.1), (0.28, 7.1, 7.45), (0.42, 7.45, 7.8)):
        chantier.pave(demi + debord, demi + debord, bas, haut)
    chantier.pave(demi - 0.05, demi - 0.05, 7.8, 10.4)
    chantier.pave(demi + 0.15, demi + 0.15, 10.4, 10.8)
    # Le tambour, sa corde torsadée, puis le cône creusé et le lotus qui le termine.
    chantier.tronc([(2.95, 10.8), (2.95, 12.6), (3.2, 12.8), (3.2, 13.1), (2.75, 13.3), (1.95, 14.6), (1.3, 16.2), (0.82, 17.8),
                    (0.55, 18.9), (0.72, 19.2), (0.95, 20.0), (0.0, 20.1)], 16)
    return chantier.volumes


def zekharia(maison):
    chantier, demi = _Chantier(maison), 2.75
    for k, large in enumerate((4.1, 3.7, 3.3)):
        chantier.pave(large, large, -4 if k == 0 else 0.35 * k, 0.35 * (k + 1))
    chantier.pave(demi - 0.12, demi - 0.12, 1.05, 6.4)
    _colonnes_engagees(chantier, demi - 0.12, 1.05, 6.0, 0.32)
    for debord, bas, haut in ((0.0, 6.0, 6.5), (0.18, 6.5, 6.75), (0.40, 6.75, 7.2)):
        chantier.pave(demi + debord, demi + debord, bas, haut)
    chantier.tronc([((demi + 0.1) * math.sqrt(2), 7.2), (0.0, 10.8)], 4, math.pi / 4)
    return chantier.volumes


def bnei_hezir(maison):
    """Une loggia creusée dans la falaise : deux colonnes entre deux piliers, sous une frise dorique. La falaise rejoint la pente derrière elle."""
    chantier, large, fond, seuil = _Chantier(maison), 6.5, -16.0, 0.9
    chantier.pave((-large, large), (fond, 0.6), -4, seuil)
    chantier.pave((-large, large), (fond, -2.4), seuil, seuil + 4.6)
    for s in (-1, 1):
        chantier.pave(tuple(sorted((s * 2.6, s * large))), (-2.4, 0.6), seuil, seuil + 4.6)
        chantier.fut(s * 0.85, 0.0, seuil, 0.30, 2.5)
        chantier.pave((s * 0.85 - 0.42, s * 0.85 + 0.42), (-0.42, 0.42), seuil + 2.5, seuil + 2.75)
    chantier.pave((-2.6, 2.6), (-2.4, 0.45), seuil + 2.75, seuil + 3.7)
    chantier.pave((-2.6, 2.6), (-2.4, 0.75), seuil + 3.7, seuil + 4.0)
    chantier.pave((-2.6, 2.6), (-2.4, 0.6), seuil + 4.0, seuil + 4.6)
    return chantier.volumes


TOMBEAUX = {"w137729556": yad_avshalom, "w288284733": zekharia, "w288284732": bnei_hezir}
