import bpy
import json
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..primitives.parametres import AMA, Z_HAR, m
from ..primitives.matieres import MAT_BETON, MAT_CHAUX, MAT_FEUILLAGE, MAT_MAISON, MAT_TERRE_CUITE, MAT_TRONC, MAT_VITRE
from ..primitives.volumes import alea, cyl, plage, sphere
from ..para_adouma import sur_le_chemin_de_la_para
from .calage import (CUVETTE_KOTEL, ESCALIER_PLACE, HARAM, MAILLE_PAYS, PAYS, PAYS_DONNEES, PAYS_DOSSIER, PLACE_KOTEL, RELIEF,
                     _abscisses, _dans, _dans_le_carre, _direct, _distance_a_l_anneau, _point_a_l_abscisse, sol_naturel, vers_scene, volumes)
from .facades_du_kotel import AISH_HATORAH, ANCIENNE_RAMPE, AU_PIED_DE_LA_FALAISE, BEIT_HALIBA, FONDATION, GALERIE, aish_hatorah, beit_haliba
from .geometrie import centre
from .place_du_kotel import BAIE, ETAGE, PORAT_YOSEF, REZ, _coupole, _poser
from .plan_de_la_ville import TUILE, PlanDeLaVille, hauteur_batiment, volumes_par_tuile
from .pose_de_la_ville import poser
from .releve_de_la_ville import RELEVE, Relief, emballer
from .second_oeuvre import Percements


# Entre la place et le mur sud du Har HaBayit, OSM dessine en bâtiments les murs arasés des
# palais omeyyades du parc archéologique : des ruines à hauteur d'homme, pas des maisons.
FOUILLES = [vers_scene(*p) for p in ((-128, -178), (-80, -178), (-40, -300), (-118, -345))]
_AXE_ESCALIER = [_point_a_l_abscisse(ESCALIER_PLACE, s)[0]
                 for s in plage(0, _abscisses(ESCALIER_PLACE)[-1], 1)]


def _barre_l_escalier(anneau):
    return any(_dans(p, anneau) for p in _AXE_ESCALIER)


def _arbre_de_la_scene():
    """Tout ce qui est déjà bâti en un seul arbre : `scene.ray_cast` interrogeait chaque objet à chaque angle de maison, vingt minutes durant."""
    sommets, triangles, debut = [], [], 0
    for instance in bpy.context.evaluated_depsgraph_get().object_instances:
        if instance.object.type != "MESH":
            continue
        maillage = instance.object.data
        maillage.calc_loop_triangles()
        points = np.empty(3 * len(maillage.vertices), np.float32)
        maillage.vertices.foreach_get("co", points)
        coins = np.empty(3 * len(maillage.loop_triangles), np.int32)
        maillage.loop_triangles.foreach_get("vertices", coins)
        monde = np.array(instance.matrix_world)
        sommets.append(points.reshape(-1, 3) @ monde[:3, :3].T + monde[:3, 3])
        triangles.append(coins.reshape(-1, 3) + debut)
        debut += len(maillage.vertices)
    return BVHTree.FromPolygons(np.concatenate(sommets).tolist(), np.concatenate(triangles).tolist(), all_triangles=True)


def _sol_bati(x, y, arbre):
    """Le dessus de ce qui est déjà bâti sous (x, y) — le relief là où il est abaissé autour
    de la place, un soutènement, la voûte de Wilson —, sinon le relief réel."""
    z = sol_naturel(x, y)
    point, *_ = arbre.ray_cast(Vector((m(x), m(y), m(z + 1))), Vector((0, 0, -1)))
    return min(z, point.z / AMA) if point else z


def _en_metres(anneau):
    return [(m(x), m(y)) for x, y in anneau]


def _maisons(plan):
    """Les bâtiments d'OSM hors du Haram et de ce que la place bâtit elle-même. Le pied est au point bas de ce
    qui est bâti sous l'emprise, la hauteur comptée depuis le point haut : sur le relief réel,
    le pied d'une maison au bord de la place restait au-dessus du relief abaissé."""
    arbre = _arbre_de_la_scene()
    for b in json.loads((PAYS_DOSSIER / "batiments.json").read_text()):
        anneau = [vers_scene(*p) for p in b["anneau"]]
        c = centre(anneau)
        if (_dans(c, HARAM) or _dans_le_carre(*c, 2) or _dans(c, PLACE_KOTEL)
                or _barre_l_escalier(anneau) or sur_le_chemin_de_la_para(anneau)):
            continue
        if b["osm"] in (FONDATION, GALERIE, AU_PIED_DE_LA_FALAISE, ANCIENNE_RAMPE):
            continue
        trous = [[vers_scene(*p) for p in t] for t in b["trous"]]
        if b["osm"] == BEIT_HALIBA:
            beit_haliba(anneau)
            continue
        if b["osm"] == AISH_HATORAH:
            aish_hatorah(anneau)
            continue
        if b["osm"] == PORAT_YOSEF:
            porat_yosef(anneau, trous, min(sol_naturel(x, y) for x, y in anneau))
            continue
        sols = [m(_sol_bati(x, y, arbre)) for x, y in anneau]
        haut = None
        # Au bord de la cuvette, une maison a son pied sur la place et son dos contre la falaise :
        # comptée du haut, elle doublait de taille.
        if _distance_a_l_anneau(c, CUVETTE_KOTEL) < 2 * MAILLE_PAYS:
            haut = max(min(sols) + hauteur_batiment(b["etiquettes"], b["osm"]), max(sols) + 3)
        yield plan.maison(b["osm"], b["etiquettes"], _en_metres(anneau), [_en_metres(t) for t in trous], sols,
                          haut, ruine=_dans(c, FOUILLES))


def _relief_de_la_scene():
    """Le relief tel que le pays l'a posé, abaissé sous la place et sous l'esplanade."""
    noeud = lambda i, j: tuple(m(v) for v in vers_scene(RELIEF.x0 + i * RELIEF.pas, RELIEF.y0 + j * RELIEF.pas))
    (x0, y0), (xe, ye), (xn, yn) = noeud(0, 0), noeud(1, 0), noeud(0, 1)
    cotes = [v.co.z for v in bpy.data.objects["Pays_relief"].data.vertices]
    return Relief(RELIEF.n, (x0, y0), (xe - x0, ye - y0), (xn - x0, yn - y0), cotes)


def ville():
    """Les maisons et les murailles, un maillage par tuile. Leur relevé pour la visite reste sur la collection,
    d'où `beit_hamikdash_visite.py -- --pays` l'écrit. Rend les emprises bâties, en amot."""
    plan = PlanDeLaVille(PAYS_DONNEES, lambda est, nord: tuple(m(v) for v in vers_scene(est, nord)),
                         lambda x, y: m(sol_naturel(x / AMA, y / AMA)))
    maisons = list(_maisons(plan))
    tuiles = volumes_par_tuile(plan, maisons)
    matieres = [MAT_MAISON(), MAT_BETON(), MAT_TERRE_CUITE(), MAT_CHAUX(), MAT_VITRE()]
    for (i, j), volumes_ in tuiles.items():
        poser(f"Ville_{i:+d}_{j:+d}", volumes_, matieres, PAYS)
    bpy.data.collections[PAYS][RELEVE] = emballer(tuiles, TUILE, m(Z_HAR), _relief_de_la_scene())
    return [[(x / AMA, y / AMA) for x, y in maison.anneau] for maison in maisons]


def jardin_archeologique():
    """Entre le pont et la muraille, le jardin des fouilles : quelques arbres entre les murs arasés. Leur place : CHOIX."""
    for k in range(26):
        nom = f"Kotel_jardin_arbre_{k}"
        x, y = vers_scene(-128 + 42 * alea(nom, 5), -185 - 110 * alea(nom, 6))
        if _dans((x, y), FOUILLES):
            olivier(nom, x, y, PAYS)


def porat_yosef(anneau, trous, pied, etages=10, pas_des_coupoles=4.5 / AMA):
    """La yeshiva Porat Yosef de Moshe Safdie, au-dessus de la place : dix étages qui montent
    d'est en ouest face au Kotel, des murs de pierre autour de salles cintrées, et des coupoles
    de béton préfabriqué en série (archives Safdie, McGill). Comptés depuis son pied ; les baies
    et le pas des coupoles : CHOIX."""
    haut = pied + REZ + (etages - 1) * ETAGE
    volumes("Porat_Yosef", [(anneau, trous, pied - 1, haut)], "00_HarHabayit", MAT_MAISON())
    baies = Percements()
    anneau = _direct(anneau)
    for p, q in zip(anneau, anneau[1:] + anneau[:1]):
        longueur = math.dist(p, q)
        bas = max(sol_naturel(*p), sol_naturel(*q))
        for i in range(int(longueur / BAIE)):
            s = (longueur - (int(longueur / BAIE) - 1) * BAIE) / 2 + i * BAIE
            for e in range(etages):
                seuil = pied + REZ + (e - 1) * ETAGE + 0.9 / AMA if e else pied + 1 / AMA
                if seuil > bas and seuil + 2.4 / AMA < haut:
                    baies.fenetre(q, p, longueur - s, seuil, 1.6 / AMA, 2.2 / AMA)
    baies.poser("Porat_Yosef", MAT_MAISON())
    xs, ys = [x for x, _ in anneau], [y for _, y in anneau]
    coupoles = [_coupole((x, y), haut, pas_des_coupoles * 0.4)
                for x in plage(min(xs), max(xs), pas_des_coupoles) for y in plage(min(ys), max(ys), pas_des_coupoles)
                if _dans((x, y), anneau) and _distance_a_l_anneau((x, y), anneau) > pas_des_coupoles * 0.5]
    _poser("Porat_Yosef_coupoles", coupoles, MAT_BETON())


def olivier(nom, x, y, col):
    z = sol_naturel(x, y)
    r = 1.6 + 1.4 * alea(nom, 1)
    cyl(f"{nom}_tronc", x, y, z - 0.5, z + 1.6, 0.25, col, MAT_TRONC(), verts=6)
    sphere(f"{nom}_houppier", x, y, z + 1.6 + r * 0.8, r, col, MAT_FEUILLAGE(), segs=8)


def cases_baties(emprises, pas=10):
    cases = set()
    for anneau in emprises:
        xs, ys = [x for x, _ in anneau], [y for _, y in anneau]
        for i in range(math.floor(min(xs) / pas), math.floor(max(xs) / pas) + 1):
            for j in range(math.floor(min(ys) / pas), math.floor(max(ys) / pas) + 1):
                cases.add((i, j))
    return cases
