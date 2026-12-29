import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA

from .appuis import Ronde, flexion, manque_de_hauteur, poser_les_jambes, vers
from .corps import _alea
from .demarche import Demarche, allure_de_marche, bras, tronc
from .maillage import Maillage
from .habillage import porter
from .mise_en_scene import IMAGES, cap_vers, placement
from .danse import danse
from .role import EN_POSE


ABORD = 4.0             # m de chemin avant et après le tour


def _acteur(h):
    return G.Acteur(h.squelette, h.sol, humeur=_alea(h.nom, 5))


def animer_sur_place(h, role, sol):
    a = _acteur(h)
    horloge = G.Horloge(role.duree)
    x, y = role.ou[0] * AMA, role.ou[1] * AMA
    place = placement(x, y, sol, cap_vers(role.cap), h.sol)
    h.rig.matrix_world = place
    rec = G.Enregistreur(h.rig, a.sq, h.rig.name)
    tenus = [[] for _ in role.accessoires]
    images = round(role.duree * IMAGES)
    for f in range(images + 1):
        t = f / IMAGES
        poses, bases = a.sq.resoudre(role.geste(h, a, horloge, t))
        rec.image(f, bases)
        tenir_image(h, a, role, horloge, t, poses, tenus)
    rec.ecrire()
    ecrire_accessoires(h, role, tenus)
    return [place]


def place_en_pose(role, sol):
    taille, miroir = EN_POSE[role.nom].taille, EN_POSE[role.nom].miroir
    return placement(role.ou[0] * AMA, role.ou[1] * AMA, sol, cap_vers(role.cap), 0.0) @ Matrix.Diagonal((-taille if miroir else taille, taille, taille, 1.0))


# Le repère de la visite : (x, y, z) three = (x, z, -y) Blender.
VERS_LA_VISITE = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def double_de(original, role, sol):
    """Ce que visite/doubles.js lit pour poser le figurant déjà exporté une fois de plus, ailleurs."""
    deplacement = VERS_LA_VISITE @ place_en_pose(role, sol) @ original.rig.matrix_world.inverted() @ VERS_LA_VISITE.inverted()
    return {"de": original.nom, "deplacement": [round(c, 6) for colonne in deplacement.transposed() for c in colonne],
            "avance": round(EN_POSE[role.nom].avance, 3)}


def animer_en_pose(h, role, sol):
    horloge = G.Horloge(role.duree)
    place = h.rig.matrix_world = place_en_pose(role, sol)
    rec = G.Enregistreur(h.rig, h.squelette, h.rig.name)
    for f in range(round(role.duree * IMAGES) + 1):
        rec.image(f, role.geste(h, horloge, f / IMAGES)[1])
    rec.ecrire()
    return [place]


def tenir_image(h, a, role, horloge, t, poses, tenus):
    for accessoire, suite in zip(role.accessoires, tenus):
        suite.append(accessoire.matrice(h, a, horloge, t, poses))


def ecrire_accessoires(h, role, tenus):
    for accessoire, suite in zip(role.accessoires, tenus):
        mm = Maillage()
        accessoire.construire(mm, Matrix.Identity(4))
        G.Enregistreur.objet(porter(h, mm, f"{h.nom}_{accessoire.nom}"), suite)


def animer_en_marche(h, role, terrain):
    a = _acteur(h)
    boucle, demarche = role.trajet, Demarche(a, allure_de_marche(role.vitesse))
    images = round(boucle.longueur / role.vitesse * IMAGES)
    chemin = boucle.deroule(ABORD, terrain.sous, role.sol_haut * AMA)
    ronde = Ronde(chemin, ABORD, images / IMAGES, demarche)
    traces, horloge = ronde.traces(terrain.sous), G.Horloge(images / IMAGES)
    corps, manques = [], []
    for f in range(images):
        t = f / IMAGES
        s, phase = ronde.parcouru(t - ronde.debut), ronde.phase(t)
        ici, pieds = chemin.en(s), {c: traces.pied(c, t) for c in "lr"}
        place = placement(ici.x, ici.y, chemin.hauteur(s), vers(chemin.cap(s)), h.sol)
        regles = G.composer(tronc(demarche, phase), role.geste(h, a, horloge, t) if role.geste else bras(demarche, phase))
        poses, bases = a.sq.resoudre(regles)
        manques.append(max((manque_de_hauteur(a, place, poses, pied) for pied in pieds.values() if pied.porte), default=0.0))
        corps.append((place, poses, bases, pieds))
    rec, tenus = G.Enregistreur(h.rig, a.sq, h.rig.name), [[] for _ in role.accessoires]
    descentes = flexion(manques, lambda k: k % images)
    for f in range(images + 1):
        place, poses, bases, pieds = corps[f % images]
        place = Matrix.Translation((0.0, 0.0, -descentes[f % images])) @ place
        poses, jambes, _ = poser_les_jambes(a, place, poses, pieds)
        rec.image(f, {**bases, **jambes}, place)
        tenir_image(h, a, role, horloge, f / IMAGES, poses, tenus)
    h.rig.matrix_world = corps[0][0]
    rec.ecrire()
    ecrire_accessoires(h, role, tenus)
    return [place for place, *_ in corps[::IMAGES]]


# Les pieds posés restent où ils sont sur la dalle : la racine suit leur milieu, face au centre.
def animer_en_danse(h, role, terrain):
    a = _acteur(h)
    hora = role.trajet
    images = round(hora.duree * IMAGES)
    rec = G.Enregistreur(h.rig, a.sq, h.rig.name)
    horloge = G.Horloge(images / IMAGES)
    tenus = [[] for _ in role.accessoires]
    places = []
    for f in range(images + 1):
        b = hora.pas.temps * f / images
        traces = {c: hora.pas.pied(c, b) for c in "lr"}
        racine = hora.monde(sum(p[0] for p in traces.values()) / 2, sum(p[1] for p in traces.values()) / 2)
        g = terrain(racine.x, racine.y, role.sol_haut * AMA)
        place = placement(racine.x, racine.y, g, hora.centre - racine, h.sol)
        inverse = place.inverted()
        pieds = {}
        for c, (x, y, hauteur, envol) in traces.items():
            dalle = hora.monde(x, y)
            local = inverse @ Vector((dalle.x, dalle.y, 0.0))
            pieds[c] = (Vector((local.x - a.cheville[c].x, local.y - a.cheville[c].y,
                                hauteur + terrain(dalle.x, dalle.y, g) - g)), envol)
        poses, bases = a.sq.resoudre(danse(h, a, hora, b, pieds))
        rec.image(f, bases, place)
        tenir_image(h, a, role, horloge, f / IMAGES, poses, tenus)
        if f % IMAGES == 0:
            places.append(place)
    h.rig.matrix_world = places[0]
    rec.ecrire()
    ecrire_accessoires(h, role, tenus)
    return places


# Mesurée sur la pose de la première image, avec ce que la figure porte : couché, un corps sort de sa boîte debout.
def points_poses(h):
    bpy.context.scene.frame_set(0)
    graphe = bpy.context.evaluated_depsgraph_get()
    points = []
    for objet in (o for o in h.rig.children if o.type == "MESH"):
        evalue = objet.evaluated_get(graphe)
        me = evalue.to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        evalue.to_mesh_clear()
        passage = np.array(objet.matrix_local)
        co = co.reshape(-1, 3) @ passage[:3, :3].T + passage[:3, 3]
        points.append(co)
    return np.vstack(points)


def emprise(h, places):
    poses = points_poses(h)
    bas, haut = poses.min(axis=0) - 0.15, poses.max(axis=0) + 0.15
    coins = [Vector((x, y, z)) for x in (bas[0], haut[0]) for y in (bas[1], haut[1]) for z in (bas[2], haut[2])]
    points = [place @ c for place in places for c in coins]
    return ([min(p.x for p in points), min(p.z for p in points), -max(p.y for p in points)],
            [max(p.x for p in points), max(p.z for p in points), -min(p.y for p in points)])


def poser_objet(objet):
    pose = objet.batir()
    bpy.context.scene.collection.objects.link(pose)
    pose.matrix_world = Matrix.Translation(Vector(objet.ou) * AMA) @ Matrix.Rotation(math.radians(objet.cap), 4, "Z")
    bpy.context.view_layer.update()
    return pose


def emprise_posee(pose):
    points = [pose.matrix_world @ Vector(c) for c in pose.bound_box]
    return ([min(p.x for p in points), min(p.z for p in points), -max(p.y for p in points)],
            [max(p.x for p in points), max(p.z for p in points), -min(p.y for p in points)])


def unir(boites):
    return {"min": [min(b[0][k] for b in boites) for k in range(3)], "max": [max(b[1][k] for b in boites) for k in range(3)]}
