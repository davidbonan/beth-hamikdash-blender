"""La jupe d'un figurant généré, rendue au tissu : ses jambes retrouvent leurs os, sa doublure s'ouvre, et des colonnes d'os la portent, que visite/jupe.js laisse tomber sur les jambes."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import beit_hamikdash_gestes as G

from .drape import _couleurs_des_sommets, _du_bras, _est_lin, _est_peau, eclaircir_la_peau, passer_la_teinture, plisser_la_robe
from .genere import DU_BRAS

COLONNES, RANGS = 16, 3
RAYON_DE_LA_JAMBE = 0.082    # m
NU = "jambe_nue_"
ECART_DE_TEINTE = (0.10, 0.14)   # vert et bleu, rapportés au rouge
REPLI, PLAFOND = 0.022, 0.20 # m au-dessus de l'ourlet : la doublure gardée, et où elle rejoignait les jambes
# (part du mollet depuis la cheville, rayon, recul du muscle), puis (part de la cuisse depuis le genou, rayon, recul), en mètres.
MOLLET = ((0.62, 0.055, 0.010), (0.74, 0.056, 0.012), (0.87, 0.051, 0.006), (1.0, 0.052, -0.004))
CUISSE = ((0.12, 0.052, -0.002), (0.32, 0.052, 0.0))
SOUS_LE_LIN = 0.008          # m
SOUS_LE_GENOU = 0.05         # m : où s'arrêtent les mikhnasayim


def _sommets(me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def trier_le_lin(objet, _sol):
    """(peau, étoffe) par sommet, pour une ketonet : les pans de l'avnet ne sont ni l'une ni l'autre."""
    couleurs = _couleurs_des_sommets(objet)
    return _est_peau(couleurs), _est_lin(couleurs)


def trier_une_teinture(objet, sol):
    """(peau, étoffe) par sommet, pour une laine de n'importe quelle couleur : la peau est ce qui a la teinte des pieds."""
    couleurs, z = _couleurs_des_sommets(objet), _sommets(objet.data)[:, 2]
    teintes = couleurs[:, 1:] / np.maximum(couleurs[:, :1], 1e-3)
    peau = (np.abs(teintes - np.median(teintes[z < sol + 0.10], axis=0)) < ECART_DE_TEINTE).all(axis=1)
    return peau, ~peau


def _milieu(points):
    """Le milieu de l'étendue, non la médiane : des sommets serrés devant la tiraient sur le tissu."""
    return (np.percentile(points, 1, axis=0) + np.percentile(points, 99, axis=0)) / 2.0


def _axe_de_la_jambe(jambe, z):
    """Le milieu de la coupe à la hauteur `z`."""
    coupe = jambe[np.abs(jambe[:, 2] - z) < 0.012][:, :2]
    return (coupe.min(0) + coupe.max(0)) / 2.0


class Jambe:
    """Ce que la maille montre d'une jambe nue : sa cheville, sa plante et ses orteils."""

    def __init__(self, co, peau, cote, sol, ourlet):
        s = 1.0 if cote == "l" else -1.0
        siens = co[peau & (co[:, 0] * s > 0.0) & (co[:, 2] < ourlet + 0.02)]
        self.cote, self.s = cote, s
        self.haut = ourlet - 0.015
        self.axes = [(z, _axe_de_la_jambe(siens, z)) for z in np.linspace(sol + 0.10, self.haut, 6)]
        pied = siens[siens[:, 2] < sol + 0.045]
        bout, talon = pied[:, 1].min(), pied[:, 1].max()
        milieu = lambda y: float(np.mean([pied[np.abs(pied[:, 1] - y) < 0.015][:, 0].min(), pied[np.abs(pied[:, 1] - y) < 0.015][:, 0].max()]))
        longueur = talon - bout
        x, y = _axe_de_la_jambe(siens, sol + 0.10)
        self.cheville = Vector((x, y, sol + 0.071))
        self.balle = Vector((milieu(bout + 0.30 * longueur), bout + 0.30 * longueur, sol + 0.016))
        self.pointe = Vector((milieu(bout + 0.10 * longueur), bout + 0.01, sol + 0.014))

    def axe(self, z):
        hauteurs = [h for h, _ in self.axes]
        return np.array([np.interp(z, hauteurs, [a[k] for _, a in self.axes]) for k in range(2)])


def _accorder_les_os(h, jambes):
    """Le générateur ne met pas les jambes sur les os : à neuf centimètres de la sienne, chaque pied tournait autour d'un point du vide."""
    bpy.context.view_layer.objects.active = h.rig
    bpy.ops.object.mode_set(mode="EDIT")
    os_ = h.rig.data.edit_bones
    for jambe in jambes:
        c = jambe.cote
        for nom in (f"calf_{c}", f"foot_{c}", f"ball_{c}"):
            os_[nom].use_connect = False
        hanche = os_[f"thigh_{c}"].head.copy()
        genou = hanche.lerp(jambe.cheville, 0.485) + Vector((0.0, -0.022, 0.0))
        for nom, tete, queue in (("thigh", hanche, genou), ("calf", genou, jambe.cheville),
                                 ("foot", jambe.cheville, jambe.balle), ("ball", jambe.balle, jambe.pointe)):
            os_[f"{nom}_{c}"].head, os_[f"{nom}_{c}"].tail = tete, queue
    bpy.ops.object.mode_set(mode="OBJECT")
    h.squelette = G.Squelette(h.rig)


def _couverture(bm, unie):
    """Rend `couvert(p, vers)` : la jupe passe-t-elle devant ce point ? Un pan de l'avnet n'est pas elle."""
    arbre, du_tissu = BVHTree.FromBMesh(bm), [sum(v[unie] for v in face.verts) >= 2 for face in bm.faces]

    def couvert(p, vers):
        touchee = arbre.ray_cast(p, vers, 0.6)[2]
        return touchee is not None and du_tissu[touchee]
    return couvert


def _est_doublure(face, couvert, axe_y, ourlet, unie):
    """Une face tournée vers les jambes, ou le plafond qui les joint : la jupe est entre elle et le dehors. Les pans de l'avnet n'en ont pas, ni n'en sont."""
    p = face.calc_center_median()
    if not ourlet + REPLI < p.z < ourlet + PLAFOND or sum(v[unie] for v in face.verts) < 2:
        return False
    dehors = Vector((p.x, p.y - axe_y, 0.0)).normalized()
    if face.normal.dot(dehors) > 0.2:
        return False
    return couvert(p + dehors * 0.002 + face.normal * 0.001, dehors)


def _boucles(aretes):
    """Les bords ouverts d'une coupe, chacun en suite de sommets."""
    voisins = {}
    for a in aretes:
        for v in a.verts:
            voisins.setdefault(v, []).append(a.other_vert(v))
    boucles, vus = [], set()
    for depart in voisins:
        if depart in vus:
            continue
        suite, v = [], depart
        while v is not None:
            suite.append(v)
            vus.add(v)
            v = next((w for w in voisins[v] if w not in vus), None)
        boucles.append(suite)
    return boucles


def _couper(bm, jambes, ourlet, axe_y):
    """Ouvre la doublure et coupe chaque jambe net, sous l'ourlet."""
    de_la_jambe = bm.faces.layers.int.new("jambe")
    peau, unie = bm.verts.layers.int["peau"], bm.verts.layers.int["unie"]
    couvert = _couverture(bm, unie)

    def jambe_de(face):
        p = face.calc_center_median()
        # Sous l'ourlet il n'y a que des jambes, si sombre que soit leur creux.
        if p.z < ourlet - 0.01:
            return 1 if p.x * jambes[0].s > 0.0 else 2
        if p.z > ourlet + 0.10 or sum(v[peau] for v in face.verts) < 2:
            return 0
        for k, jambe in enumerate(jambes):
            if p.x * jambe.s > 0.0 and np.linalg.norm(np.array(p[:2]) - jambe.axe(p.z)) < RAYON_DE_LA_JAMBE:
                return k + 1
        return 0
    for face in bm.faces:
        face[de_la_jambe] = jambe_de(face)
    a_cheval = [f for f in bm.faces if f.calc_center_median().z < ourlet and min(v.co.x for v in f.verts) < 0.0 < max(v.co.x for v in f.verts)]
    bmesh.ops.delete(bm, geom=a_cheval, context="FACES")
    condamnees = [f for f in bm.faces if not f[de_la_jambe] and _est_doublure(f, couvert, axe_y, ourlet, unie)]
    bmesh.ops.delete(bm, geom=condamnees, context="FACES")
    for jambe in jambes:
        siennes = [f for f in bm.faces if f[de_la_jambe] == jambes.index(jambe) + 1]
        geometrie = {e for f in siennes for e in (f, *f.edges, *f.verts)}
        bmesh.ops.bisect_plane(bm, geom=list(geometrie), plane_co=(0.0, 0.0, jambe.haut), plane_no=(0.0, 0.0, 1.0), clear_outer=True)
    return de_la_jambe


def _anneaux(h, jambe):
    """Du bord coupé à mi-cuisse : (hauteur, centre, rayon)."""
    os_ = h.squelette
    hanche, genou, cheville = os_.tete(f"thigh_{jambe.cote}"), os_.tete(f"calf_{jambe.cote}"), os_.tete(f"foot_{jambe.cote}")
    for de, vers, profil in ((cheville, genou, MOLLET), (genou, hanche, CUISSE)):
        for part, rayon, recul in profil:
            centre = de.lerp(vers, part)
            if centre.z > jambe.haut + 0.02:
                yield Vector((centre.x, centre.y + recul, centre.z)), rayon


def _sous_le_lin(arbre, milieu, vers, rayon):
    """Le point de la peau dans cette direction, retenu là où la robe serre."""
    tissu = arbre.ray_cast(milieu, vers, rayon + SOUS_LE_LIN)[3]
    return milieu + vers * (rayon if tissu is None else max(tissu - SOUS_LE_LIN, 0.0))


def _prolonger(bm, h, jambe, rang, de_la_jambe):
    """La jambe reprise au-dessus de la coupe : sans elle, un genou qui se lève découvrait un moignon."""
    uv = bm.loops.layers.uv.active
    bord = [e for e in bm.edges if len(e.link_faces) == 1 and e.link_faces[0][de_la_jambe] == rang and all(abs(v.co.z - jambe.haut) < 1e-4 for v in e.verts)]
    centre = Vector((*jambe.axe(jambe.haut), jambe.haut))
    anneaux, arbre = list(_anneaux(h, jambe)), BVHTree.FromBMesh(bm)
    for arete in bord:
        face = arete.link_faces[0]
        coins = {l.vert: l[uv].uv.copy() for l in face.loops}
        tiers = next(l for l in face.loops if l.vert not in arete.verts)
        a, b = sorted(arete.verts, key=lambda v: math.atan2(v.co.y - centre.y, v.co.x - centre.x))
        if math.atan2(b.co.y - centre.y, b.co.x - centre.x) - math.atan2(a.co.y - centre.y, a.co.x - centre.x) > math.pi:
            a, b = b, a
        vers_le_bas = (tiers[uv].uv - (coins[a] + coins[b]) / 2.0).normalized() * 0.004
        dessous = (a, b)
        for k, (milieu, rayon) in enumerate(anneaux):
            dessus = tuple(bm.verts.new(_sous_le_lin(arbre, milieu, Vector((v.co.x - centre.x, v.co.y - centre.y, 0.0)).normalized(), rayon)) for v in (a, b))
            neuve = bm.faces.new((dessous[0], dessous[1], dessus[1], dessus[0]))
            neuve.smooth, neuve[de_la_jambe] = True, rang
            for coin, sommet in zip(neuve.loops, (a, b, b, a)):
                en_haut = coin.vert in dessus
                coin[uv].uv = coins[sommet] + vers_le_bas * ((k + en_haut) % 2)
            dessous = dessus


def _liberer_la_maille(h, objet, trier, jambes, ourlet, axe_y):
    me = objet.data
    bm = bmesh.new()
    bm.from_mesh(me)
    peau, etoffe = trier(objet, h.sol)
    for nom, choisis in (("peau", peau), ("unie", peau | etoffe)):
        couche = bm.verts.layers.int.new(nom)
        for v, choisi in zip(bm.verts, choisis):
            v[couche] = int(choisi)
    de_la_jambe = _couper(bm, jambes, ourlet, axe_y)
    for rang, jambe in enumerate(jambes, 1):
        _prolonger(bm, h, jambe, rang, de_la_jambe)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    appartient = np.array([max((f[de_la_jambe] for f in v.link_faces), default=0) for v in bm.verts])
    for nom in ("peau", "unie"):
        bm.verts.layers.int.remove(bm.verts.layers.int[nom])
    bm.faces.layers.int.remove(bm.faces.layers.int["jambe"])
    bm.to_mesh(me)
    bm.free()
    me.update()
    # Un groupe de sommets, non une liste : les plis affinent la maille ensuite.
    for rang, jambe in enumerate(jambes, 1):
        objet.vertex_groups.new(name=NU + jambe.cote).add(np.nonzero(appartient == rang)[0].tolist(), 1.0, "REPLACE")


class Forme:
    """La jupe au repos : à chaque hauteur, le rayon de son tissu dans chaque direction, plis non compris."""

    def __init__(self, tissu, haut, ourlet):
        self.haut, self.ourlet = haut, ourlet
        self.centre = _milieu(tissu[:, :2])
        self.aplati = float(np.ptp(tissu[:, 1]) / np.ptp(tissu[:, 0]))
        angles, ecarts = self._tour(tissu[:, :2].T), np.linalg.norm(tissu[:, :2] - self.centre, axis=1)
        self.rayons = np.array([[self._rayon(ecarts, np.abs(tissu[:, 2] - max(self._z(r), ourlet + 0.015)) < 0.035, angles, c) for c in range(COLONNES)]
                                for r in range(RANGS + 1)])

    def _z(self, rang):
        return self.haut + (self.ourlet - self.haut) * rang / RANGS

    def _tour(self, xy):
        """En colonnes, 0 devant et la gauche ensuite : serrées aux flancs comme sur un cercle qu'on aplatit."""
        return np.arctan2(xy[0] - self.centre[0], -(xy[1] - self.centre[1]) / self.aplati) % G.TOUR / G.TOUR * COLONNES

    @staticmethod
    def _rayon(ecarts, hauteur, angles, colonne):
        d = np.abs((angles - colonne + COLONNES / 2) % COLONNES - COLONNES / 2)
        return float(np.median(ecarts[hauteur & (d < 0.4)]))

    def noeud(self, colonne, rang):
        a = G.TOUR * colonne / COLONNES
        d = np.array([math.sin(a), -math.cos(a) * self.aplati])
        return Vector((*(self.centre + d / np.linalg.norm(d) * self.rayons[rang][colonne]), self._z(rang)))

    def place(self, p):
        """(colonne, rang) en réels."""
        return float(self._tour(p)), min(max((self.haut - p[2]) / (self.haut - self.ourlet), 0.0), 1.0) * RANGS


def nom_de_l_os(colonne, rang):
    return f"jupe_{colonne:02d}_{rang}"


def _poser_les_os(h, forme):
    bpy.context.view_layer.objects.active = h.rig
    bpy.ops.object.mode_set(mode="EDIT")
    edites = h.rig.data.edit_bones
    for colonne in range(COLONNES):
        parent = edites["pelvis"]
        for rang in range(RANGS):
            neuf = edites.new(nom_de_l_os(colonne, rang))
            neuf.head, neuf.tail, neuf.parent = forme.noeud(colonne, rang), forme.noeud(colonne, rang + 1), parent
            parent = neuf
    bpy.ops.object.mode_set(mode="OBJECT")
    # Relu : l'édition a refait les os. Ceux de la jupe n'y sont pas, aucun geste ne les mène.
    h.squelette = G.Squelette(h.rig)
    h.squelette.ordre = [os_ for os_ in h.squelette.ordre if not os_.name.startswith("jupe_")]


def _poids_de_la_jupe(forme, p):
    colonne, rang = forme.place(p)
    gauche, os_ = int(colonne) % COLONNES, min(int(rang), RANGS - 1)
    vers_la_droite, le_long = colonne - int(colonne), rang - os_
    # Entre deux os, le tissu se courbe ; au milieu de l'un, il le suit.
    voisin, part = (os_ - 1, 0.5 - le_long) if le_long < 0.5 else (os_ + 1, le_long - 0.5)
    voisin = min(voisin, RANGS - 1)
    poids = {}
    for c, w in ((gauche, 1.0 - vers_la_droite), ((gauche + 1) % COLONNES, vers_la_droite)):
        for r, v in ((os_, 1.0 - part), (voisin, part)):
            nom = nom_de_l_os(c, r) if r >= 0 else "pelvis"
            poids[nom] = poids.get(nom, 0.0) + w * v
    return poids


def _poids_de_la_jambe(squelette, cote, p):
    """Chacun son os ; il ne se plie qu'au genou, à la cheville et à la racine des orteils."""
    genou, cheville, balle, pointe = (*(squelette.tete(f"{nom}_{cote}") for nom in ("calf", "foot", "ball")), squelette.queue(f"ball_{cote}"))
    cuisse = G.lisse((p.z - genou.z) / 0.10 + 0.5)
    pied = 1.0 - G.lisse((p.z - cheville.z + 0.005) / 0.05)
    long_ = (pointe - balle).normalized()
    orteils = pied * G.lisse((p - balle).dot(long_) / 0.03 + 0.5)
    return {f"thigh_{cote}": cuisse, f"calf_{cote}": (1.0 - cuisse) * (1.0 - pied), f"foot_{cote}": pied - orteils, f"ball_{cote}": orteils}


def passer_les_mikhnasayim(h, objet):
    """« מִמָּתְנַיִם עַד … הָאַרְכֻּבָּה » (Rambam, Kelei haMikdash 8:18) : jusqu'au genou, la jambe prend le lin de la robe qui est devant elle."""
    me, uv = objet.data, objet.data.uv_layers.active.data
    des_jambes = {g.index: g.name[-1] for g in objet.vertex_groups if g.name.startswith(NU)}
    cote_de = [next((des_jambes[e.group] for e in v.groups if e.group in des_jambes), None) for v in me.vertices]
    peau, lin = trier_le_lin(objet, h.sol)
    robe = [f for f in me.polygons if all(lin[v] and not peau[v] and not cote_de[v] for v in f.vertices)]
    arbre = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(f.vertices) for f in robe])
    for face in me.polygons:
        cote = cote_de[face.vertices[0]]
        if not cote or face.center.z < h.squelette.tete(f"calf_{cote}").z - SOUS_LE_GENOU:
            continue
        modele = robe[arbre.find_nearest(face.center)[2]]
        for k, boucle in enumerate(face.loop_indices):
            uv[boucle].uv = uv[modele.loop_indices[k % modele.loop_total]].uv


def peser_la_jupe(h, objet, forme):
    """Les plis faits : chaque sommet du tissu entre ses deux colonnes, chaque jambe sur ses os."""
    bras, groupes = _du_bras(objet), objet.vertex_groups
    noms = {g.index: g.name for g in groupes}
    for v, du_bras in zip(objet.data.vertices, bras):
        siens = [noms[e.group] for e in v.groups]
        cote = next((nom[-1] for nom in siens if nom.startswith(NU)), None)
        if not cote and (v.co.z > forme.haut or du_bras > 0.95):
            continue
        neufs = _poids_de_la_jambe(h.squelette, cote, v.co) if cote else _poids_de_la_jupe(forme, v.co)
        garde = 0.0 if cote else du_bras
        for nom in siens:
            if cote or not nom.startswith(DU_BRAS):
                groupes[nom].remove([v.index])
        for nom, w in neufs.items():
            if w * (1.0 - garde) > 1e-3:
                (groupes.get(nom) or groupes.new(name=nom)).add([v.index], w * (1.0 - garde), "REPLACE")
    for cote in "lr":
        groupes.remove(groupes[NU + cote])


def passer_sur(objet, ancien, commun):
    """La maille, prise au repos de son ossature, au repos d'une autre qui a les mêmes os : plusieurs corps se partagent les mêmes gestes."""
    me, passe = objet.data, {}
    for groupe in objet.vertex_groups:
        os_ = ancien.data.bones.get(groupe.name)
        if os_:
            passe[groupe.index] = np.array(commun.data.bones[groupe.name].matrix_local @ os_.matrix_local.inverted())
    co = np.c_[_sommets(me), np.ones(len(me.vertices))]
    poids = np.zeros((len(co), max(passe) + 1))
    for v in me.vertices:
        for e in v.groups:
            if e.group in passe:
                poids[v.index, e.group] = e.weight
    somme = np.maximum(poids.sum(1, keepdims=True), 1e-6)
    deplace = sum(poids[:, g:g + 1] * (co @ m.T)[:, :3] for g, m in passe.items()) / somme
    me.vertices.foreach_set("co", np.where(poids.sum(1, keepdims=True) > 1e-6, deplace, co[:, :3]).ravel())
    me.update()


def ouvrir_la_jupe(h, objet, trier=trier_le_lin):
    """À appeler au repos, avant les plis : rend la forme que `peser_la_jupe` attend."""
    co, (peau, etoffe) = _sommets(objet.data), trier(objet, h.sol)
    haut = h.squelette.tete("pelvis").z + 0.02
    tissu = co[etoffe & (_du_bras(objet) < 0.05) & (co[:, 2] < haut + 0.04) & (co[:, 2] > h.sol + 0.12)]
    ourlet = float(np.percentile(tissu[:, 2], 0.5))
    jambes = [Jambe(co, peau, cote, h.sol, ourlet) for cote in "lr"]
    _accorder_les_os(h, jambes)
    _liberer_la_maille(h, objet, trier, jambes, ourlet, float(_milieu(tissu[:, 1])))
    co, (_, etoffe) = _sommets(objet.data), trier(objet, h.sol)
    dehors = etoffe & (_du_bras(objet) < 0.05) & (co[:, 2] < haut + 0.04)
    forme = Forme(co[dehors], haut, ourlet)
    _poser_les_os(h, forme)
    # Sa doublure ouverte, on en voit l'envers.
    for matiere in objet.data.materials:
        matiere.use_backface_culling = False
    print(f"  {objet.name} : jupe libre de {haut:.2f} à {ourlet:.2f} m")
    return forme


def _corps_genere(h):
    return next(o for o in h.rig.children if o.name.endswith("_genere"))


def tailler_la_jupe(h):
    """La robe d'un cohen debout : fendue de ses jambes, plissée, elle pend à des os que visite/jupe.js balance."""
    peau = _corps_genere(h)
    forme = ouvrir_la_jupe(h, peau)
    plisser_la_robe(h, peau)
    passer_les_mikhnasayim(h, peau)
    peser_la_jupe(h, peau, forme)
    eclaircir_la_peau(peau)
    return h


def tailler_une_robe_teinte(h):
    """Celle d'un Israélite : de laine, sans les plis du lin."""
    peau = _corps_genere(h)
    forme = ouvrir_la_jupe(h, peau, trier_une_teinture)
    peser_la_jupe(h, peau, forme)
    passer_la_teinture(peau)
    eclaircir_la_peau(peau)
    return h
