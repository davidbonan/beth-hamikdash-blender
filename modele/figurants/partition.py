"""La partition d'une avoda : ce que chaque cohen fait d'un bout à l'autre, acte après acte, et où va chaque ustensile, sur l'horloge du service."""
import math
from copy import copy
from functools import cached_property
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA

from .appuis import Traceur, Trajet, ecart_d_angle, flexion, manque_de_hauteur, poser_les_jambes, souhait, vers
from .demarche import Demarche, allure_de_course, allure_de_marche, bras, tronc
from .maillage import Maillage
from .mise_en_scene import IMAGES, placement

ALLURE, COURSE = 1.25, 3.0   # m/s
ELAN = 0.6              # s pour prendre ou perdre l'allure
FONDU, FONDU_AU_PLUS = 0.4, 1.2    # s d'un acte au suivant
TETE_AU_PLUS_VITE = 1.3            # m/s, quand on se relève
PRISE = 0.3             # s où l'objet rejoint la main, ou la quitte
TOUR_PAR_SECONDE = math.radians(150.0)
LA_TETE_TOURNE = math.radians(60.0)
PAS_DU_SOL = 0.1        # m
DEVANT_ET_DERRIERE = 0.32    # m : sur des degrés, le corps monte comme la pente qui les joint
MARCHE_LA_PLUS_HAUTE = 0.45  # m : plus haut c'est une table, plus bas c'est un vide
BAS = Vector((0.0, 0.0, -1.0))
# Lâché, un objet tombe un peu ; piqué au bout d'une fourche, il n'est pas dans la main.
ECART_A_LA_PRISE, ECART_AU_LACHER = 0.08, 0.12
# Ce qui tombe sur un tas de branches s'y cale : la plus haute ne le porte pas à elle seule.
PART_QUI_S_ENFONCE = 0.05
LES_BRAS = [f"{os_}_{cote}" for cote in "lr" for os_ in ("clavicle", "upperarm", "lowerarm", "hand")]
A_COUP = math.radians(20.0)               # d'une image à la suivante
ELAN_DU_BRAS = (8.0, 6.0, 3.0, 1.0)       # le poids de l'image, puis de ses voisines
PENTE_LA_PLUS_RAIDE = math.tan(math.radians(28.0))


RIEN_DE_SOLIDE = "77_Fumee"


def faces_ou_l_on_marche(bas, haut):
    """Les sommets et les triangles du Temple ouvert tournés vers le haut, dans cette boîte en mètres."""
    graphe, sommets, triangles, depart = bpy.context.evaluated_depsgraph_get(), [], [], 0
    fumee = set(bpy.data.collections[RIEN_DE_SOLIDE].all_objects)
    for objet in set(bpy.context.scene.objects) - fumee:
        coins = np.array([objet.matrix_world @ Vector(c) for c in objet.bound_box])
        if objet.type != "MESH" or objet.hide_render or (coins.max(0) < bas).any() or (coins.min(0) > haut).any():
            continue
        evalue = objet.evaluated_get(graphe)
        me = evalue.to_mesh()
        me.calc_loop_triangles()
        co, tri = np.empty(len(me.vertices) * 3), np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
        me.vertices.foreach_get("co", co)
        me.loop_triangles.foreach_get("vertices", tri)
        evalue.to_mesh_clear()
        monde = np.array(objet.matrix_world)
        co, tri = co.reshape(-1, 3) @ monde[:3, :3].T + monde[:3, 3], tri.reshape(-1, 3)
        a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
        normale = np.cross(b - a, c - a)
        porte = np.abs(normale[:, 2]) > 0.5 * np.linalg.norm(normale, axis=1).clip(1e-12)
        dedans = ((np.maximum(np.maximum(a, b), c) > bas) & (np.minimum(np.minimum(a, b), c) < haut)).all(1)
        utiles, rangs = np.unique(tri[porte & dedans], return_inverse=True)
        sommets.append(co[utiles])
        triangles.append(rangs.reshape(-1, 3) + depart)
        depart += len(utiles)
    return np.vstack(sommets).astype(np.float32), np.vstack(triangles).astype(np.int32)


class Sol:
    """La hauteur du dallage sous un point, dans le relevé des surfaces où l'on marche (`faces_ou_l_on_marche`)."""

    def __init__(self, sommets, triangles):
        self.arbre, self.releve, self.effacees, self.tombes = BVHTree.FromPolygons(sommets, triangles), {}, [], []

    def d_une_avoda(self):
        """Le même relevé, où chaque avoda efface ce qu'elle remplace."""
        sien = copy(self)
        sien.releve, sien.effacees, sien.tombes = {}, [], []
        return sien

    def efface(self, bas, haut):
        self.effacees.append((bas, haut))
        self.releve.clear()

    def _dessous(self, depuis, portee):
        """Le premier dessus que rencontre une chute, ce qui est effacé ne comptant pas."""
        lieu, *_ = self.arbre.ray_cast(depuis, BAS, portee)
        while lieu and any(all(b[k] - 1e-3 <= lieu[k] <= h[k] + 1e-3 for k in range(3)) for b, h in self.effacees):
            plus_bas = lieu + BAS * 1e-3
            lieu, *_ = self.arbre.ray_cast(plus_bas, BAS, portee - (depuis.z - plus_bas.z))
        return lieu

    def __call__(self, x, y, depart):
        cle = (round(x / PAS_DU_SOL), round(y / PAS_DU_SOL), round(depart / MARCHE_LA_PLUS_HAUTE))
        if cle not in self.releve:
            lieu = self._dessous(Vector((x, y, depart + MARCHE_LA_PLUS_HAUTE)), 2.0 * MARCHE_LA_PLUS_HAUTE)
            self.releve[cle] = lieu.z if lieu else None
        # Entre le kevesh et l'autel « אֲוִיר מְעַט הָיָה מַפְסִיק » (Zeva'him 62b) : on l'enjambe, on n'y descend pas.
        return depart if self.releve[cle] is None else self.releve[cle]

    def sous(self, x, y, depart):
        """Le même, à l'endroit exact : un pied se pose au bord d'une marche."""
        lieu = self._dessous(Vector((x, y, depart + MARCHE_LA_PLUS_HAUTE)), 2.0 * MARCHE_LA_PLUS_HAUTE)
        return lieu.z if lieu else depart

    def dessus(self, point, hauteur=1.2):
        """Où tombe ce qu'on lâche au-dessus de `point` : sur le tas, la table ou la dalle."""
        return self._dessous(Vector(point) + Vector((0.0, 0.0, hauteur)), 3.0) or Vector(point)

    def _hauteurs(self, points):
        """Sous chacun, ce qui l'arrêterait : le tas, ou ce qui y est déjà tombé."""
        dessus = (self.dessus(p) for p in points)
        tombes = ([arbre.ray_cast(p + Vector((0.0, 0.0, 1.2)), BAS, 3.0)[0] for arbre in self.tombes] for p in points)
        return np.array([max([lieu.z, *(t.z for t in sur if t)]) for lieu, sur in zip(dessus, tombes)])

    def repos(self, matrice, points):
        """Où s'arrête ce qu'on lâche là, de sommets `points` : couché selon la pente du tas, calé dedans."""
        points = [Vector(p) for p in points[::max(1, len(points) // 250)]]
        poses = [matrice @ p for p in points]
        plan = np.linalg.lstsq(np.array([(p.x, p.y, 1.0) for p in poses]), self._hauteurs(poses), rcond=None)[0]
        pente = Vector(plan[:2])
        pente *= min(1.0, PENTE_LA_PLUS_RAIDE / max(pente.length, 1e-6))
        penche = (-BAS).rotation_difference(Vector((-pente.x, -pente.y, 1.0)))
        arrivee = Matrix.Translation(matrice.translation) @ (penche.to_matrix() @ matrice.to_3x3()).to_4x4()
        poses = [arrivee @ p for p in points]
        arrivee.translation.z += float(np.quantile(self._hauteurs(poses) - [p.z for p in poses], 1.0 - PART_QUI_S_ENFONCE))
        return arrivee

    def encombre(self, pieds):
        """Une table, un tas ou un ustensile là où il a le corps."""
        return self._dessous(Vector((pieds.x, pieds.y, pieds.z + 1.75)), 1.75 - MARCHE_LA_PLUS_HAUTE) is not None


class Chemin:
    """Une suite de points en amot, ses angles arrondis comme un homme les prend."""
    PAS_DU_RELEVE = 0.04    # m

    def __init__(self, points, sol, depart, arrondis=3):
        """`sol(x, y, depart)` : la dalle dessous, suivie de proche en proche depuis la hauteur `depart`."""
        points = [Vector(p[:2]) * AMA for p in points]
        for _ in range(arrondis):
            coupes = [q for a, b in zip(points, points[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))]
            points = [points[0], *coupes[1:-1], points[-1]] if len(points) > 2 else points
        self.points, self.cumul = points, [0.0]
        for a, b in zip(points, points[1:]):
            self.cumul.append(self.cumul[-1] + (b - a).length)
        self.longueur = self.cumul[-1]
        self.releve = [depart]
        for k in range(math.ceil(self.longueur / self.PAS_DU_RELEVE) + 1):
            ici = self.en(k * self.PAS_DU_RELEVE)
            self.releve.append(sol(ici.x, ici.y, self.releve[-1]))
        del self.releve[0]

    def dalle(self, s):
        return self.releve[min(max(round(s / self.PAS_DU_RELEVE), 0), len(self.releve) - 1)]

    def hauteur(self, s):
        """Celle du corps : la moyenne du sol devant et derrière lui."""
        portee = round(DEVANT_ET_DERRIERE / self.PAS_DU_RELEVE)
        k = min(max(s, 0.0), self.longueur) / self.PAS_DU_RELEVE
        rang = int(k)
        moyenne = lambda r: sum(self.releve[min(max(r + d, 0), len(self.releve) - 1)] for d in range(-portee, portee + 1)) / (2 * portee + 1)
        return moyenne(rang) + (moyenne(rang + 1) - moyenne(rang)) * (k - rang)

    def en(self, s):
        s = min(max(s, 0.0), self.longueur)
        k = next((i for i, c in enumerate(self.cumul[1:]) if s <= c), len(self.cumul) - 2)
        return self.points[k].lerp(self.points[k + 1], (s - self.cumul[k]) / max(self.cumul[k + 1] - self.cumul[k], 1e-9))

    def cap(self, s):
        d = self.en(s + 0.2) - self.en(s - 0.2)
        return math.atan2(d.y, d.x)


class Acte(NamedTuple):
    """`regles(joueur, u, t)` pose le corps à la part `u` de l'acte, `tenue` y ajoute ce qu'il porte ; `lieu(u)` rend où il se tient et son cap."""
    debut: float
    duree: float
    regles: object
    lieu: object
    tenue: object = None
    est_un_geste: bool = False
    trajet: object = None


class Prise(NamedTuple):
    """À partir de `debut`, `matrice(t)` donne la place de l'objet dans le monde. `ecart` : de combien il peut être loin de là où on le prend, en m."""
    debut: float
    matrice: object
    ecart: float = ECART_A_LA_PRISE
    fondu: float = PRISE
    joueur: object = None


def fondre(a, b, part):
    m = a.to_quaternion().slerp(b.to_quaternion(), part).to_matrix().to_4x4()
    m.translation = a.translation.lerp(b.translation, part)
    return m


def poses_des_bases(sq, bases):
    poses = {}
    for os_ in sq.ordre:
        parent = sq.parent[os_.name]
        poses[os_.name] = (poses[parent] @ sq.relatif[os_.name] if parent else sq.repos[os_.name]) @ bases[os_.name]
    return poses


def distance_parcourue(t, duree, longueur):
    """Il prend son allure, la tient, puis la perd : jamais d'à-coup au départ ni à l'arrivée."""
    elan = min(ELAN, duree / 2.0)
    pleine = longueur / (duree - elan)
    if t < elan:
        return pleine * t * t / (2.0 * elan)
    if t > duree - elan:
        return longueur - pleine * (duree - t) ** 2 / (2.0 * elan)
    return pleine * (t - elan / 2.0)


class Joueur:
    """Un cohen et la suite de ses actes. `ou` en amot, `cap` en degrés, l'est à 0 et le nord à 90."""

    def __init__(self, avoda, nom, corps, ou, cap):
        self.avoda, self.nom, self.h = avoda, nom, corps
        self.graine = len(avoda.joueurs)
        self.a = G.Acteur(corps.squelette, corps.sol, humeur=0.382 * self.graine)
        self.actes, self.t = [], 0.0
        self.ici, self.cap = Vector(ou[:2]) * AMA, math.radians(cap)
        self.depart = self.z = avoda.sol(self.ici.x, self.ici.y, ou[2] * AMA)
        self.hauteurs, self.cache, self.brutes, self.fondus, self.tenue = {}, {}, {}, {}, None
        self.traceur, self.traces_faites, self.posees = None, 0, {}
        self.parait_a, self.se_retire_a, self.attentes = 0.0, None, []

    def _acte(self, duree, regles, lieu=None, tenue=None, est_un_geste=False, trajet=None):
        fixe = (self.ici.copy(), self.cap)
        self.actes.append(Acte(self.t, duree, regles, lieu or (lambda u: fixe), tenue, est_un_geste, trajet))
        self.t += duree
        return self

    def corps_debout(self, t):
        return G.composer(G.debout(self.a, self.avoda.horloge, t, regard=0.04), G.bras_ballant(self.a, "l", ecart=0.025),
                          G.bras_ballant(self.a, "r", ecart=0.025), G.doigts(self.a, "l"), G.doigts(self.a, "r"))

    def parait(self):
        """Jusqu'ici il n'est pas là : nul n'attend debout, sans rien faire, que son tour vienne."""
        self.parait_a = self.t
        return self

    def se_retire(self):
        """Son service est fini : on ne le voit plus."""
        self.se_retire_a = self.t
        return self

    def est_la(self, t):
        return self.parait_a <= t and (self.se_retire_a is None or t <= self.se_retire_a)

    def tient(self, tenue):
        """Dès maintenant, tout ce qu'il fait d'autre se fait `tenue` en main ; None, les mains vides."""
        self.tenue = tenue
        return self

    def court(self, points):
        return self._marche(points, COURSE, allure_de_course(COURSE))

    def va(self, points, allure=ALLURE):
        return self._marche(points, allure, allure_de_marche(allure))

    def _marche(self, points, vitesse, allure):
        chemin = Chemin([(self.ici / AMA)[:], *points], self.avoda.sol.sous, self.z)
        duree = max(chemin.longueur / vitesse + ELAN, 2.0 * ELAN)
        self._tourne_vers(chemin.cap(0.0))
        demarche, rang = Demarche(self.a, allure), len(self.actes)
        trajet = Trajet(chemin, self.t, duree, demarche, distance_parcourue)

        def regles(j, u, t):
            j._tracer(rang)
            phase = trajet.phase(trajet.debut + u * duree)
            return G.composer(tronc(demarche, phase), bras(demarche, phase))

        def lieu(u):
            s = trajet.parcouru(u * duree)
            return chemin.en(s), chemin.cap(s)
        self._acte(duree, regles, lieu, self.tenue, trajet=trajet)
        self.ici, self.cap, self.z = chemin.en(chemin.longueur), chemin.cap(chemin.longueur), chemin.releve[-1]
        return self

    def _tourne_vers(self, voulu):
        de, tour = self.cap, ecart_d_angle(self.cap, voulu)
        if abs(tour) < math.radians(8.0):
            self.cap = voulu
            return self
        duree, ici = max(0.5, abs(tour) / TOUR_PAR_SECONDE), self.ici.copy()

        def regles(j, u, t):
            """La tête y est avant le corps."""
            reste = tour * (1.0 - G.lisse(u))
            return G.composer(j.corps_debout(t), G.tete(lacet=0.7 * min(max(reste, -LA_TETE_TOURNE), LA_TETE_TOURNE)))
        self._acte(duree, regles, lambda u: (ici, de + tour * G.lisse(u)), self.tenue)
        self.cap = de + tour
        return self

    def se_tourne(self, cap):
        return self._tourne_vers(math.radians(cap))

    def regarde(self, point):
        d = Vector(point[:2]) * AMA - self.ici
        return self._tourne_vers(math.atan2(d.y, d.x))

    def attend(self, jusqu_a=None, duree=None):
        duree = duree if duree is not None else jusqu_a - self.t
        if duree < -1e-6:
            raise ValueError(f"{self.avoda.nom}/{self.nom} : {-duree:.1f} s de retard, attendu à {jusqu_a:.1f} s")
        self.attentes.append((self.t, self.t + duree))
        return self._acte(duree, lambda j, u, t: j.corps_debout(t), tenue=self.tenue) if duree > 1e-6 else self

    def fait(self, duree, geste):
        """`geste(j, u, t)` rend les règles du corps entier."""
        return self._acte(duree, geste, est_un_geste=True)

    def fait_en_tenant(self, duree, geste):
        """Le même, sans lâcher ce qu'il porte."""
        return self._acte(duree, geste, tenue=self.tenue, est_un_geste=True)

    def fait_en_se_tournant(self, duree, cap, geste):
        """Il se tourne vers `cap`, en degrés, au premier tiers du geste."""
        ici, de, tour = self.ici.copy(), self.cap, ecart_d_angle(self.cap, math.radians(cap))
        self._acte(duree, geste, lambda u: (ici, de + tour * G.lisse(u / 0.35)), est_un_geste=True)
        self.cap = de + tour
        return self

    def accompagne(self, duree, lieu, geste):
        """Il va où va ce qu'il mène : `lieu(u)` rend sa place, en mètres, et son cap."""
        self._acte(duree, geste, lieu, self.tenue, est_un_geste=True)
        self.ici, self.cap = lieu(1.0)
        self.z = self.avoda.sol(self.ici.x, self.ici.y, self.z)
        return self

    def acte_a(self, t):
        rang = next((k for k in range(len(self.actes) - 1, -1, -1) if self.actes[k].debut <= t + 1e-6), 0)
        return rang, self.actes[rang]

    def _bases(self, acte, t):
        u = min(max((t - acte.debut) / max(acte.duree, 1e-6), 0.0), 1.0)
        regles = acte.regles(self, u, t)
        return self.a.sq.resoudre(acte.tenue(self, regles, t) if acte.tenue else regles)[1]

    def pieds_a(self, t):
        """La hauteur d'où chercher le sol : celle de l'image d'avant."""
        trame = round(t * IMAGES)
        return self._hauteur(trame - 1) if trame else self.depart

    def image(self, t):
        trame = round(t * IMAGES)
        if trame in self.cache:
            return self.cache[trame]
        for manquante in range(trame):
            if manquante not in self.cache:
                self.image(manquante / IMAGES)
        _, acte = self.acte_a(t)
        (ici, cap) = acte.lieu(min(max((t - acte.debut) / max(acte.duree, 1e-6), 0.0), 1.0))
        z, bases = self._hauteur(trame), self._sans_a_coup(trame)
        place = placement(ici.x, ici.y, z, vers(cap), self.h.sol)
        self.cache[trame] = (place, poses_des_bases(self.a.sq, bases), bases)
        return self.cache[trame]

    def _hauteur(self, trame):
        """Celle où il se tient, de proche en proche depuis le départ."""
        for k in range(len(self.hauteurs), trame + 1):
            t = k / IMAGES
            _, acte = self.acte_a(t)
            u = min(max((t - acte.debut) / max(acte.duree, 1e-6), 0.0), 1.0)
            avant, ici = self.hauteurs[k - 1] if k else self.depart, acte.lieu(u)[0]
            z = acte.trajet.chemin.hauteur(acte.trajet.parcouru(u * acte.duree)) if acte.trajet else self.avoda.sol(ici.x, ici.y, avant)
            self.hauteurs[k] = avant + (z - avant) * (0.8 if acte.trajet else 0.3)
        return self.hauteurs[trame]

    def _fondues(self, trame):
        """Les gestes tels qu'écrits, chacun fondu dans le suivant."""
        trame = min(max(trame, 0), math.ceil(self.t * IMAGES))
        t = trame / IMAGES
        rang, acte = self.acte_a(t)
        bases = self._du_geste(rang, trame)
        if rang and t - acte.debut < self._fondu(rang):
            precedent, part = self._du_geste(rang - 1, trame), G.lisse((t - acte.debut) / self._fondu(rang))
            bases = {nom: fondre(precedent[nom], base, part) for nom, base in bases.items()}
        return bases

    def _fondu(self, rang):
        """Le temps de passer du geste d'avant à l'acte `rang` : celui qu'il faut à la tête pour y aller."""
        if rang not in self.fondus:
            acte = self.actes[rang]
            avant, apres = (poses_des_bases(self.a.sq, self._du_geste(r, math.ceil(acte.debut * IMAGES)))["head"].translation for r in (rang - 1, rang))
            self.fondus[rang] = max(FONDU, min(1.5 * (apres - avant).length / TETE_AU_PLUS_VITE, FONDU_AU_PLUS, 0.8 * acte.duree))
        return self.fondus[rang]

    def _du_geste(self, rang, trame):
        """Ce que l'acte `rang` écrit à cette image, même avant qu'il commence ou après qu'il finit."""
        if (rang, trame) not in self.brutes:
            self.brutes[rang, trame] = self._bases(self.actes[rang], trame / IMAGES)
        return self.brutes[rang, trame]

    def _sans_a_coup(self, trame):
        """Un bras ne tourne pas d'un quart de tour en deux images : là où le geste l'écrit, l'élan le prend plus tôt et le rend plus tard."""
        voisines = [self._fondues(trame + d) for d in range(-len(ELAN_DU_BRAS) + 1, len(ELAN_DU_BRAS))]
        bases = dict(voisines[len(ELAN_DU_BRAS) - 1])
        for nom in LES_BRAS:
            suite = [v[nom].to_quaternion() for v in voisines]
            for k in range(1, len(suite)):
                if suite[k].dot(suite[k - 1]) < 0.0:
                    suite[k].negate()
            pire = max(2.0 * math.acos(min(abs(a.dot(b)), 1.0)) for a, b in zip(suite, suite[1:]))
            part = G.lisse((pire - A_COUP) / A_COUP)
            if part > 0.0:
                moyen = sum((np.array(q) * ELAN_DU_BRAS[abs(k - len(ELAN_DU_BRAS) + 1)] for k, q in enumerate(suite)), np.zeros(4))
                lisse_ = suite[len(ELAN_DU_BRAS) - 1].slerp(Quaternion(moyen).normalized(), part).to_matrix().to_4x4()
                lisse_.translation = bases[nom].translation
                bases[nom] = lisse_
        return bases

    def _souhait(self, cote, t):
        """Où le geste veut ce pied ; en marche, là où il se tiendra à l'arrivée ou se tenait au départ."""
        rang, acte = self.acte_a(t)
        if acte.trajet:
            u = 1.0 if t > acte.debut + 1e-4 else 0.0
            ici, cap = acte.lieu(u)
            z = acte.trajet.chemin.releve[-1 if u else 0]
            poses = self.debout
        else:
            trame = round(t * IMAGES)
            ici, cap = acte.lieu(min(max((t - acte.debut) / max(acte.duree, 1e-6), 0.0), 1.0))
            z = self._hauteur(trame)
            poses = poses_des_bases(self.a.sq, self._du_geste(rang, trame))
        return souhait(self.a, cote, placement(ici.x, ici.y, z, vers(cap), self.h.sol), poses)

    @cached_property
    def debout(self):
        return self.a.sq.resoudre(self.corps_debout(0.0))[0]

    def _cap(self, t):
        _, acte = self.acte_a(t)
        return acte.lieu(min(max((t - acte.debut) / max(acte.duree, 1e-6), 0.0), 1.0))[1]

    def dans_son_repere(self, point, t):
        """Un point du monde, en mètres, vu de l'armature à l'instant `t` : sa place seule, sans le geste qui en dépend."""
        _, acte = self.acte_a(t)
        ici, cap = acte.lieu(min(max((t - acte.debut) / max(acte.duree, 1e-6), 0.0), 1.0))
        return placement(ici.x, ici.y, self.pieds_a(t), vers(cap), self.h.sol).inverted() @ Vector(point)

    def _tracer(self, rang):
        """Ses appuis jusqu'à l'acte `rang`, qui commence : chacun dépend du suivant, et une marche de là où l'ont laissé ses pieds."""
        if not self.traceur:
            self.traceur = Traceur(self._souhait, self.avoda.sol.sous, self._cap)
            if self.actes[0].trajet:
                self.actes[0].trajet.premier = "lr"[self.graine % 2]
        while self.traces_faites < rang:
            acte, suivant = self.actes[self.traces_faites], self.actes[self.traces_faites + 1] if self.traces_faites + 1 < len(self.actes) else None
            fin = acte.debut + acte.duree
            # Un pas vise le geste qui vient, jamais le bout de la marche qui vient.
            self.traceur.horizon = fin if suivant is None or suivant.trajet else suivant.debut + suivant.duree
            if acte.trajet:
                self.traceur.marcher(acte.trajet)
            else:
                self.traceur.pietiner(acte.debut, fin)
            self.traces_faites += 1
            if suivant and suivant.trajet:
                suivant.trajet.premier = self.traceur.porteur(fin)

    def pieds(self, t):
        self._tracer(len(self.actes))
        return {c: self.traceur.traces.pied(c, t) for c in "lr"}

    @cached_property
    def _flechit(self):
        """De combien les hanches descendent, image par image, pour que chaque pied posé reste où il est."""
        manques = []
        for trame in range(round(self.t * IMAGES) + 1):
            place, poses, _ = self.image(trame / IMAGES)
            manques.append(max((manque_de_hauteur(self.a, place, poses, pied) for pied in self.pieds(trame / IMAGES).values() if pied.porte), default=0.0))
        return flexion(manques, lambda k: min(max(k, 0), len(manques) - 1))

    def en_scene(self, t):
        """Ce qu'on en verra ; tant que l'avoda s'écrit encore, ses pieds ne savent pas où ils vont."""
        return self.image_posee(t)[:3] if self.avoda.ecrite else self.image(t)

    def _a_l_ouvrage(self, t):
        """1 au milieu d'un geste, où ses mains ont affaire au monde ; 0 quand il marche, où elles vont avec lui."""
        _, acte = self.acte_a(t)
        return 0.0 if acte.trajet else G.lisse(min(t - acte.debut, acte.debut + acte.duree - t) / FONDU)

    def _garder_les_mains(self, poses, descend):
        """Ses hanches descendues pour ses pieds, ses mains restent à ce qu'elles tiennent : les bras se plient d'autant."""
        if descend < 1e-3:
            return poses, {}
        sq, poses, bases = self.a.sq, dict(poses), {}
        for cote in "lr":
            haut, bas, main = f"upperarm_{cote}", f"lowerarm_{cote}", f"hand_{cote}"
            epaule, coude, poignet = (poses[nom].translation.copy() for nom in (haut, bas, main))
            plie, la = G.deux_os(epaule, poignet + G.HAUT * descend, sq.longueur[haut], sq.longueur[bas], coude - (epaule + poignet) / 2.0)
            for nom, avant, apres, ici in ((haut, coude - epaule, plie - epaule, epaule), (bas, poignet - coude, la - plie, plie)):
                poses[nom] = Matrix.Translation(ici) @ (avant.rotation_difference(apres).to_matrix() @ poses[nom].to_3x3()).to_4x4()
            for os_ in sq.ordre:
                if os_.name == main or main in (p.name for p in os_.parent_recursive):
                    poses[os_.name] = Matrix.Translation(la - poignet) @ poses[os_.name]
            for nom in (haut, bas, main):
                bases[nom] = (poses[sq.parent[nom]] @ sq.relatif[nom]).inverted() @ poses[nom]
        return poses, bases

    def image_posee(self, t):
        """L'image, les pieds sur la dalle ; et de combien l'un d'eux n'a pu y rester."""
        trame = round(t * IMAGES)
        if trame not in self.posees:
            place, poses, bases = self.image(t)
            descend, pieds = self._flechit[min(trame, len(self._flechit) - 1)], self.pieds(t)
            place = Matrix.Translation((0.0, 0.0, -descend)) @ place
            poses, bras = self._garder_les_mains(poses, descend * self._a_l_ouvrage(t))
            poses, jambes, manques = poser_les_jambes(self.a, place, poses, pieds)
            self.posees[trame] = place, poses, {**bases, **bras, **jambes}, max((manques[c] for c in "lr" if pieds[c].porte), default=0.0)
        return self.posees[trame]


class Chose:
    """Un ustensile, un membre, une bûche : posé, tenu, jeté. Il ne saute jamais : chaque reprise fond avec la précédente."""

    def __init__(self, nom, construire, pose):
        self.nom, self.construire = nom, construire
        self.prises = [Prise(0.0, lambda t: pose)]
        self.presence, self.contenant = [(0.0, True)], None
        # De combien elle s'allonge le long de son z : la corde qui se dévide.
        self.allongement = lambda t: 1.0

    @cached_property
    def forme(self):
        """Ses sommets et ses faces, pour savoir par où elle touche."""
        bati = self.construire()
        if isinstance(bati, Maillage):
            return bati.sommets, bati.faces
        sommets, faces = [v.co.copy() for v in bati.data.vertices], [tuple(f.vertices) for f in bati.data.polygons]
        bpy.data.objects.remove(bati)
        return sommets, faces

    def s_arrete(self, matrice, sol):
        """Où elle finit de tomber ; ce qui tombera ensuite au même endroit se posera dessus."""
        sommets, faces = self.forme
        arrivee = sol.repos(matrice, sommets)
        sol.tombes.append(BVHTree.FromPolygons([arrivee @ Vector(s) for s in sommets], faces))
        return arrivee

    def deja_tombee(self, sol):
        """Elle est là depuis avant l'avoda."""
        pose = sol.repos(self.matrice_a(0.0), self.forme[0])
        self.prises = [Prise(0.0, lambda t: pose)]
        return self

    def visible(self, voulu, des=0.0):
        self.presence = [p for p in self.presence if p[0] < des] + [(des, voulu)]
        return self

    def est_visible(self, t):
        return next(voulu for des, voulu in reversed(self.presence) if des <= t + 1e-6)

    def tenu(self, joueur, repere, des=None, ecart=ECART_A_LA_PRISE):
        """`repere(j, t, poses)` : sa place dans l'armature de qui le tient."""
        def matrice(t):
            place, poses, _ = joueur.en_scene(t)
            return place @ repere(joueur, t, poses)
        self.prises.append(Prise(joueur.t if des is None else des, matrice, ecart, joueur=joueur))
        return self

    def dans(self, contenant):
        """Elle va où va `contenant` : la cendre dans le teni, le sang dans la coupe."""
        self.prises, self.contenant = [Prise(0.0, contenant.matrice_a)], contenant
        return self

    def porteurs(self):
        """Qui l'a en main, et depuis quand : (début, joueur), None quand elle est posée ou lancée."""
        siens = [(prise.debut, prise.joueur) for prise in self.prises]
        if not self.contenant:
            return siens
        sortie = siens[1][0] if len(siens) > 1 else math.inf
        return [p for p in self.contenant.porteurs() if p[0] < sortie] + siens[1:]

    def tombe_en(self, matrice, des, sol):
        """Lâché là, il descend sur ce qu'il y a dessous."""
        arrivee = self.s_arrete(matrice, sol)
        chute = max(matrice.translation.z - arrivee.translation.z, 0.0)
        duree = max(math.sqrt(2.0 * chute / 9.81), 1e-3)
        self.prises.append(Prise(des, lambda t: fondre(matrice, arrivee, min((t - des) / duree, 1.0) ** 2), ECART_AU_LACHER))
        return self

    def pose_en(self, matrice, des):
        self.prises.append(Prise(des, lambda t: matrice, ECART_AU_LACHER))
        return self

    def jete_en(self, matrice, des, vol=0.7, hauteur=0.5):
        """Il quitte la main et tombe où il doit tomber, en cloche."""
        depart = self.matrice_a(des)

        def en_vol(t):
            u = min((t - des) / vol, 1.0)
            m = fondre(depart, matrice, u)
            m.translation.z += 4.0 * hauteur * u * (1.0 - u)
            return m
        self.prises.append(Prise(des, en_vol, fondu=0.0))
        return self

    def matrice_a(self, t):
        rang = max(k for k, prise in enumerate(self.prises) if prise.debut <= t + 1e-6)
        prise = self.prises[rang]
        m = prise.matrice(t)
        if rang and t - prise.debut < prise.fondu:
            m = fondre(self.prises[rang - 1].matrice(t), m, G.lisse((t - prise.debut) / prise.fondu))
        return m


class Etape(NamedTuple):
    """Ce que le spectateur voit commencer à `debut`, et la source qui le demande ; `du_matin` : l'avoda se rejoue l'après-midi sans elle ; `acteur` : celui qu'on regarde."""
    debut: float
    texte: dict
    source: str
    du_matin: bool = False
    acteur: object = None


def _boite_de_la_visite(bas, haut):
    (x0, y0, z0), (x1, y1, z1) = (tuple(round(c * AMA, 4) for c in coin) for coin in (bas, haut))
    return [[x0, z0, -y1], [x1, z1, -y0]]


class Avoda:
    def __init__(self, nom, corps, sol):
        self.nom, self.sol, self.corps = nom, sol.d_une_avoda(), corps
        self.joueurs, self.choses, self.etapes = [], [], []
        # Les lampes de la Menora, du sud au nord : (instant, rang, allumée).
        self.nerot = []
        # Les concepts du Temple qu'on ne doit pas voir deux fois : l'objet posé dans le décor est celui qu'on prend ici.
        self.remplace = []
        # Le recul de la planche de contrôle, en mètres : une troupe se juge de plus loin qu'un homme.
        self.recul = 3.4
        self.horloge = G.Horloge(60.0)
        self.ecrite = False

    def joueur(self, nom, ou, cap):
        self.joueurs.append(Joueur(self, nom, self.corps, ou, cap))
        return self.joueurs[-1]

    def chose(self, nom, construire, pose):
        self.choses.append(Chose(nom, construire, pose))
        return self.choses[-1]

    def emprunte(self, nom, piece, pose):
        """Une pièce du décor qui se met en mouvement : elle n'y est plus."""
        if not piece.reste_en_place:
            self.sol.efface(*piece.bornes())
        return self.chose(nom, piece, pose)

    def chose_tenue(self, nom, construire, joueur, repere):
        """Il entre avec elle."""
        self.choses.append(Chose(nom, construire, Matrix.Identity(4)))
        self.choses[-1].prises.clear()
        return self.choses[-1].tenu(joueur, repere, des=0.0)

    def etape(self, debut, source, du_matin=False, acteur=None, **texte):
        self.etapes.append(Etape(debut, texte, source, du_matin, acteur))

    def efface(self, concept, bas, haut, sauf=()):
        """Le même ustensile, posé dans le décor mais fondu dans le maillage d'un autre concept : sa boîte, en amot ; `sauf` : celles des sommets du voisin qu'elle prendrait avec."""
        self.remplace.append({"concept": concept, "boite": _boite_de_la_visite(bas, haut), **({"sauf": [_boite_de_la_visite(*b) for b in sauf]} if sauf else {})})
        self.sol.efface(Vector(bas) * AMA, Vector(haut) * AMA)

    @property
    def duree(self):
        return max(j.t for j in self.joueurs)
