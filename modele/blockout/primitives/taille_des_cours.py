"""Pierres jointives des cours. Les cotes sont en amot, comme dans le blockout."""
from .appareil import ASSISE, CREUX_DALLE, JOINT, JOINT_DALLE, PIERRE_LONG, ROVAD_DALLE
from .matieres import MAT_SOL, dalle_posee, pierre_posee
from .ouvrages import _retrancher, massif_evide
from .volumes import alea, mesh_from_pydata


def intervalles(debut, fin, pas, decalage=0):
    """Une coupe de moins d'une ama reste avec sa voisine, notamment aux retours."""
    borne = debut + (decalage or pas)
    if borne - debut < 1:
        borne += pas
    while borne <= fin - 1:
        yield debut, borne
        debut, borne = borne, borne + pas
    yield debut, fin


class Pierres:
    """Une maille fermée par pierre, un seul objet pour tout le pan.

    U distingue le fond du joint du champ poli, V identifie la pierre.
    La cuisson a sa propre couche UV, indépendante de cette coupe.
    """
    def __init__(self, nom, axes):
        self.nom = nom
        self.axes = axes
        self.sommets, self.faces, self.uv = [], [], []

    def dalle(self, bornes, profil):
        bas, haut = bornes[-2:]
        # CHOIX : le fond des deux chanfreins se rejoint. Pas de jour entre
        # les blocs ni de déplacement du niveau de marche.
        self._bloc(bornes, profil[0], ((bas, 0), (haut - profil[1], 0), (haut, 1)))

    def assise(self, bornes, profil):
        """Un mur se voit de la cour et du dehors : la pierre est taillée sur ses deux faces."""
        bas, haut = bornes[-2:]
        creux = profil[1]
        self._bloc(bornes, profil[0], ((bas, 1), (bas + creux, 0), (haut - creux, 0), (haut, 1)))

    def _bloc(self, bornes, largeur, niveaux):
        """`niveaux` : du dos à la face, la profondeur et le champ, 1 au nu de la pierre, 0 au fond du joint."""
        u0, u1, v0, v1 = bornes[:4]
        graine = alea(self.nom, len(self.faces))
        rive = min(largeur * (0.65 + 0.35 * graine), (u1 - u0) / 4, (v1 - v0) / 4)
        depart = len(self.sommets)
        for z, champ in niveaux:
            retrait = rive * champ
            for u, v in ((u0 + retrait, v0 + retrait), (u1 - retrait, v0 + retrait),
                         (u1 - retrait, v1 - retrait), (u0 + retrait, v1 - retrait)):
                point = (u, v, z)
                self.sommets.append(tuple(point[abs(i)-1] * (1 if i > 0 else -1) for i in self.axes))
                self.uv.append((champ, graine))
        dernier = depart + 4 * (len(niveaux) - 1)
        self.faces.append(tuple(depart + i for i in (3, 2, 1, 0)))
        self.faces.append(tuple(dernier + i for i in range(4)))
        for base in range(depart, dernier, 4):
            for i in range(4):
                a, b = base + i, base + (i + 1) % 4
                self.faces.append((a, b, b + 4, a + 4))

    def poser(self, col, mat):
        objet = mesh_from_pydata(self.nom, self.sommets, self.faces, col, mat, self.uv)
        objet["sans_biseau"] = True


def parement(nom, pan, col):
    """Mur taillé sur ses deux faces, portes réservées dans le même appareil."""
    (x0, x1, y0, y1, z0, z1), cote, baie = pan
    # Repères directs (longueur, verticale, normale sortante).
    axes, debut, fin, dos, face = {
        "N": ((-1, 3, 2), -x1, -x0, y0, y1),
        "S": ((1, -3, 2), x0, x1, -y1, -y0),
        "E": ((3, 1, 2), y0, y1, x0, x1),
        "O": ((-3, -1, 2), -y1, -y0, -x1, -x0),
    }[cote]
    mur = Pierres(nom, axes)
    porte = None
    if baie:
        largeur, hauteur = baie
        milieu = (debut + fin) / 2
        porte = (milieu - largeur / 2, milieu + largeur / 2, z0, z0 + hauteur, dos, face)
    for rang, (zb, zh) in enumerate(intervalles(z0, z1, ASSISE)):
        pas = PIERRE_LONG[rang % 2]
        for a, b in intervalles(debut, fin, pas, (rang % 2) * pas / 2):
            bloc = (a, b, zb, zh, dos, face)
            for morceau in (_retrancher(bloc, porte) if porte else [bloc]):
                mur.assise(morceau, (JOINT, 0.028))
    mur.poser(col, pierre_posee())


def daller(nom, terrasse, col):
    """Entailler la seule peau du massif, en gardant les réservations du sous-sol."""
    bornes, surface, vides = terrasse
    z1 = bornes[-1]
    a, b, c, d = surface
    lit = z1 - 0.12
    massif_evide(nom, *bornes, [*vides, (*surface, lit, z1)], col, MAT_SOL())
    sol = Pierres(nom + "_dalles", (1, 2, 3))
    for rang, (xa, xb) in enumerate(intervalles(a, b, ROVAD_DALLE, (-a) % ROVAD_DALLE)):
        longueur = PIERRE_LONG[int(alea(nom, rang) > 0.5)]
        decalage = (0.5 * (rang % 2) + 0.31 * alea(nom, rang + 100)) * longueur
        for ya, yb in intervalles(c, d, longueur, decalage):
            blocs = [(xa, xb, ya, yb, lit, z1)]
            for vide in vides:
                blocs = [reste for bloc in blocs for reste in _retrancher(bloc, vide)]
            for bloc in blocs:
                sol.dalle(bloc, (JOINT_DALLE, CREUX_DALLE))
    sol.poser(col, dalle_posee())
