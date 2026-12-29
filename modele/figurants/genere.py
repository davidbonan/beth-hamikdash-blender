import heapq
import itertools
import json
import math
import pathlib

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

import beit_hamikdash_gestes as G

from .etoffes import _normaliser, poids_de

# Les figurants que fal.ai a modelés d'après un portrait (beit_hamikdash_generer_figurant.py) : <sorte>_<k>.glb, et son âge au .json.
DOSSIER = pathlib.Path(__file__).resolve().parent / "generes"
# Les variantes d'une sorte à moins de cet écart de l'âge le plus proche alternent entre voisins.
ECART_D_AGE = 0.12
# Du bout des doigts tendus au poignet.
MAIN = 0.17
# Bras écartés, la manche ample qui pend suit le bras dont elle est plus près que du tronc ; entre les deux, sur cette bande, elle se partage.
BANDE = 0.04
PONT = 0.006
# Au-dessus de la cheville, une coupe plus large que ce rayon est une robe longue, non une jambe nue.
RAYON_DU_MOLLET = 0.06
# Jusqu'à cette distance de l'axe du mollet, la robe le suit : il la pousse au lieu de la percer.
ROBE_POUSSEE = 0.19
COTE_DES_TEXTURES = 1024
DU_BRAS = ("clavicle", "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")


def _importer(glb):
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    nouveaux = [o for o in bpy.data.objects if o not in avant]
    maillage = next(o for o in nouveaux if o.type == "MESH")
    graphe = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(maillage.evaluated_get(graphe))
    me.transform(maillage.matrix_world)
    for o in nouveaux:
        bpy.data.objects.remove(o)
    return me


# Pieds au sol, la coiffe à la hauteur de celle que le corps porte, les hanches sur les siennes.
def _caler(h, co):
    haut = max(float(h.points_objet(o)[:, 2].max()) for o in h.rig.children if o.type == "MESH" and o is not h.corps)
    echelle = (max(haut, h.z_tete) - h.sol) / np.ptp(co[:, 2])
    co = (co - [0.0, 0.0, co[:, 2].min()]) * echelle + [0.0, 0.0, h.sol]
    hanche = h.co[h.visible & (np.abs(h.co[:, 2] - h.z_hanche) < 0.03)]
    co[:, :2] += hanche[:, :2].mean(0) - co[np.abs(co[:, 2] - h.z_hanche) < 0.03][:, :2].mean(0)
    return co


def _aretes(me):
    aretes = np.empty(len(me.edges) * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", aretes)
    return aretes


# Aux coutures d'UV un même point a plusieurs sommets : pesés à part, ils s'écartent et la robe se troue.
def _souder(co):
    _, uniques, soudure = np.unique(co.round(5), axis=0, return_index=True, return_inverse=True)
    return uniques, soudure.ravel()


def _morceaux(aretes, dedans):
    """Les sommets de `dedans`, réunis par les arêtes qui n'en sortent pas."""
    chef = {int(i): int(i) for i in np.nonzero(dedans)[0]}

    def remonter(i):
        while chef[i] != i:
            i = chef[i]
        return i
    for i, j in aretes:
        if i in chef and j in chef:
            chef[remonter(i)] = remonter(j)
    morceaux = {}
    for i in chef:
        morceaux.setdefault(remonter(i), []).append(i)
    return sorted(morceaux.values(), key=len, reverse=True)


# En dessous, le pied ; au-dessus, la jambe ou l'ourlet, plus bas chez un enfant.
def _cheville(h):
    return h.sol + min(0.16, 0.1 * h.gabarit.taille)


def _entre_les_pieds(h, co, me):
    """L'abscisse qui les sépare ; s'ils se touchent, elle passe par le jour entre les chevilles."""
    uniques, soudure = _souder(co)
    points = co[uniques]
    pieds = [points[m][:, 0] for m in _morceaux(soudure[_aretes(me)].reshape(-1, 2).tolist(), points[:, 2] < _cheville(h))[:2]]
    if len(pieds) < 2 or len(pieds[1]) < 0.5 * len(pieds[0]):
        coupe = np.sort(points[np.abs(points[:, 2] - _cheville(h)) < 0.015][:, 0])
        jour = int(np.diff(coupe).argmax())
        return (coupe[jour] + coupe[jour + 1]) / 2
    droit, gauche = sorted(pieds, key=np.mean)
    return (droit.max() + gauche.min()) / 2 if droit.max() < gauche.min() else 0.0


# Un modèle qui se tient de côté avait un pied à cheval sur l'axe : pesé moitié à gauche, moitié à droite, il s'étirait entre les deux jambes.
def _recentrer_les_pieds(h, co, me):
    genou = h.rig.data.bones["calf_l"].head_local.z
    part = np.array([G.lisse((genou - z) / (genou - _cheville(h))) for z in co[:, 2]])
    co[:, 0] -= part * _entre_les_pieds(h, co, me)
    return co


# Modelés talon contre talon, ils n'ont qu'une peau : elle s'étirait de l'un à l'autre à chaque pas.
def _separer_les_pieds(h, co, me):
    bm = bmesh.new()
    bm.from_mesh(me)
    communes = [f for f in bm.faces if all(co[v.index][2] < _cheville(h) for v in f.verts) and len({co[v.index][0] > 0.0 for v in f.verts}) == 2]
    bmesh.ops.delete(bm, geom=communes, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()


# Le modèle est bâti bras écartés : les bras du corps vont y chercher ses mains.
def _poser_en_a(h, co):
    sq = G.Squelette(h.rig)
    regles = {}
    for cote, s in (("l", 1.0), ("r", -1.0)):
        epaule = sq.tete(f"upperarm_{cote}")
        bout = co[np.argmax(co[:, 0] * s)]
        bout = Vector(co[np.linalg.norm(co - bout, axis=1) < 0.05].mean(0))
        poignet = bout - (bout - epaule).normalized() * MAIN
        regles.update(G.chaine(sq, f"upperarm_{cote}", f"lowerarm_{cote}", poignet, Vector((s * 0.2, 1.0, 0.0)), G.COUDE))
    poses, _ = sq.resoudre(regles)
    poses, _ = sq.resoudre(regles | {f"hand_{c}": _dans_sa_main(h, co, poses, c) for c in "lr"})
    return {nom: np.array(pose @ sq.repos[nom].inverted()) for nom, pose in poses.items()}


# Son bras est souvent plus long que l'os, et sa main tournée autrement : sans ce calage, tout ce qu'elle tient flotte à côté.
def _dans_sa_main(h, co, poses, cote):
    a = G.Acteur(G.Squelette(h.rig), h.sol)
    pose = poses[f"hand_{cote}"]
    tourne = (pose @ a.sq.repos[f"hand_{cote}"].inverted()).to_3x3()
    s = 1.0 if cote == "l" else -1.0
    bout = co[np.argmax(co[:, 0] * s)]
    main = co[np.linalg.norm(co - bout, axis=1) < MAIN]
    _, _, axes = np.linalg.svd(main - main.mean(0), full_matrices=False)
    doigts, paume = Vector(axes[0]), Vector(axes[2])
    doigts *= math.copysign(1.0, doigts.dot(tourne @ a.jointure[cote]))
    paume *= math.copysign(1.0, paume.dot(tourne @ a.paume[cote]))
    base = G.repere_de_la_main(doigts, paume)
    ici, au_repos = _reperes_de_la_main(main, base), _reperes_de_la_main(h.co[h.main & (h.co[:, 0] * s > 0.0)], G.repere_de_la_main(a.jointure[cote], a.paume[cote]))
    rotation = base @ G.repere_de_la_main(a.jointure[cote], a.paume[cote]).transposed()
    calee = (rotation @ a.sq.repos[f"hand_{cote}"].to_3x3()).to_4x4()
    calee.translation = Vector(ici) + rotation @ (a.poignet[cote] - Vector(au_repos))
    return lambda m, _: calee


# Un point commun aux deux mains : le bout des doigts, ramené au milieu de l'épaisseur et de la largeur de la paume.
def _reperes_de_la_main(points, base):
    q = points @ np.array(base)
    bout = np.percentile(q[:, 0], 99)
    paume = q[(q[:, 0] > bout - 0.13) & (q[:, 0] < bout - 0.08)]
    milieu = (np.percentile(paume[:, 1:], 5, axis=0) + np.percentile(paume[:, 1:], 95, axis=0)) / 2
    return np.array(base) @ [bout, *milieu]


def matrices_de_pose(h):
    return {b.name: np.array(h.rig.pose.bones[b.name].matrix @ b.matrix_local.inverted()) for b in h.rig.data.bones}


def _melange(matrices, poids):
    total = sum(poids.values())
    return sum(w * matrices[g] for g, w in poids.items()) / total if total > 0 else np.eye(4)


def _arbre(points, indices):
    arbre = KDTree(len(indices))
    for k, i in enumerate(indices):
        arbre.insert(points[i], k)
    arbre.balance()
    return arbre


def peau_posee(h, matrices):
    return np.array([(_melange(matrices, {g: w for g, w in pd.items() if g in matrices}) @ [*c, 1.0])[:3]
                     for c, pd in zip(h.co, h.poids)])


# La ceinture n'est souvent que posée sur la robe : sans ces ponts, le tissu serait en pièces.
def _voisins(co, aretes):
    arbre = _arbre(co, range(len(co)))
    voisins = [set() for _ in co]
    for i, j in aretes:
        if i != j:
            voisins[i].add(j)
            voisins[j].add(i)
    for i, p in enumerate(co):
        for _, j, _ in arbre.find_range(p, PONT):
            if j != i:
                voisins[i].add(j)
                voisins[j].add(i)
    return voisins


def _chemin_depuis(co, voisins, departs):
    chemin = np.full(len(co), np.inf)
    chemin[departs] = 0.0
    file = [(0.0, int(i)) for i in departs]
    while file:
        d, i = heapq.heappop(file)
        if d > chemin[i]:
            continue
        for j in voisins[i]:
            autre = d + float(np.linalg.norm(co[i] - co[j]))
            if autre < chemin[j]:
                chemin[j] = autre
                heapq.heappush(file, (autre, j))
    return chemin


# Compté le long du tissu depuis la main, le flanc est derrière l'épaule : à vol d'oiseau il touche la manche, et elle emportait la ceinture.
def _tissu_du_bras(co, voisins, matrices, h):
    part = np.zeros(len(co))
    for cote, s in (("l", 1.0), ("r", -1.0)):
        bout = co[np.argmax(co[:, 0] * s)]
        epaule = (matrices[f"upperarm_{cote}"] @ [*h.rig.data.bones[f"upperarm_{cote}"].head_local, 1.0])[:3]
        chemin = _chemin_depuis(co, voisins, np.nonzero(np.linalg.norm(co - bout, axis=1) < 0.03)[0])
        longueur = float(np.linalg.norm(epaule - bout))
        part = np.maximum(part, [G.lisse((longueur + 0.02 - d) / 0.14) if np.isfinite(d) else 0.0 for d in chemin])
    return part


def _adoucir(valeurs, voisins, passes):
    for _ in range(passes):
        valeurs = np.array([(v + sum(valeurs[j] for j in vs)) / (1 + len(vs)) for v, vs in zip(valeurs, voisins)])
    return valeurs


# Le générateur ne met pas les jambes sur les os : leur axe se lit dans la maille, à la cheville.
def _axes_des_mollets(h, co):
    axes = {}
    z = co[:, 2] - h.sol
    for cote, s in (("l", 1.0), ("r", -1.0)):
        coupe = co[(co[:, 0] * s > 0.0) & (z > 0.10) & (z < 0.16)][:, :2]
        if not len(coupe):
            return {}
        axe = (coupe.min(0) + coupe.max(0)) / 2
        if np.linalg.norm(coupe - axe, axis=1).max() > RAYON_DU_MOLLET:
            return {}
        axes[cote] = axe
    return axes


# Pesée comme la jupe, la jambe nue restait au bassin et se cassait à la cheville.
def _suivre_les_mollets(h, axes, p, jupe):
    genou = h.rig.data.bones["calf_l"].head_local.z
    if not axes or not h.sol + 0.12 <= p[2] < genou:
        return jupe
    ecart = min(float(np.linalg.norm(p[:2] - axe)) for axe in axes.values())
    suit = G.lisse((ROBE_POUSSEE - ecart) / (ROBE_POUSSEE - RAYON_DU_MOLLET)) * G.lisse((genou - p[2]) / 0.25)
    # La robe passe d'une jambe à l'autre en fondu ; une jambe n'est que d'un côté.
    gauche = float(p[0] > 0.0) if ecart < RAYON_DU_MOLLET else G.lisse((p[0] / 0.09 + 1.0) / 2.0)
    mollets = {"calf_l": suit * gauche, "calf_r": suit * (1.0 - gauche)}
    return _normaliser({g: (1.0 - suit) * jupe.get(g, 0.0) + mollets.get(g, 0.0) for g in set(jupe) | set(mollets)})


def _poids(h, co, aretes, matrices):
    os_deformants = {b.name for b in h.rig.data.bones if b.use_deform}
    pose = peau_posee(h, matrices)
    peaux = {"corps": h.visible, "bras": h.visible & (h.bras | h.main), "tronc": h.visible & ~h.bras & ~h.main}
    indices = {nom: np.nonzero(masque)[0] for nom, masque in peaux.items()}
    arbres = {nom: _arbre(pose, i) for nom, i in indices.items()}

    def proches(nom, p):
        somme = {}
        for _, k, d in arbres[nom].find_n(p, 4):
            for g, w in h.poids[indices[nom][k]].items():
                if g in os_deformants:
                    somme[g] = somme.get(g, 0.0) + w / max(d, 1e-3)
        return _normaliser(somme)

    voisins = _voisins(co, aretes)
    du_bras = [G.lisse((arbres["tronc"].find(p)[2] - arbres["bras"].find(p)[2]) / BANDE + 0.5) for p in co]
    du_bras = _adoucir(np.minimum(du_bras, _tissu_du_bras(co, voisins, matrices, h)), voisins, 4)
    axes = _axes_des_mollets(h, co)
    poids = []
    for p, bras in zip(co, du_bras):
        j = indices["corps"][arbres["corps"].find(p)[1]]
        if h.tete_[j] or h.cou[j] or p[2] < h.sol + 0.12:
            poids.append(proches("corps", p))
            continue
        buste = _suivre_les_mollets(h, axes, p, poids_de(h, "buste", Vector(p))) if bras < 1.0 else {}
        membre = proches("bras", p) if bras > 0.0 else {}
        poids.append(_normaliser({g: bras * membre.get(g, 0.0) + (1.0 - bras) * buste.get(g, 0.0)
                                  for g in set(membre) | set(buste)}))
    return poids


def ramener_au_repos(h, me, matrices):
    """Les poids de `me`, modelé sur le corps posé selon `matrices` (repère du squelette), et ses sommets ramenés au repos."""
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    uniques, soudure = _souder(co)
    poids_soudes = _poids(h, co[uniques], soudure[_aretes(me)].reshape(-1, 2).tolist(), matrices)
    poids = [poids_soudes[k] for k in soudure]
    repos = np.array([(np.linalg.inv(_melange(matrices, pd)) @ [*p, 1.0])[:3] for p, pd in zip(co, poids)])
    me.vertices.foreach_set("co", repos.ravel())
    me.update()
    return poids


def armer(h, objet, poids):
    objet.parent = h.rig
    groupes = {}
    for i, pd in enumerate(poids):
        for g, w in pd.items():
            if g not in groupes:
                groupes[g] = objet.vertex_groups.new(name=g)
            groupes[g].add([i], w, "REPLACE")
    objet.modifiers.new("Armature", "ARMATURE").object = h.rig


def _poids_de_jambe_pliee(h, p):
    os = h.rig.data.bones
    cuisse = G.lisse((os["thigh_l"].head_local.z + 0.06 - p.z) / 0.14)
    mollet = G.lisse((os["calf_l"].head_local.z - p.z) / 0.14 + 0.5)
    gauche = G.lisse((p.x / 0.09 + 1.0) / 2.0)
    poids = {"pelvis": 1.0 - cuisse}
    for cote, part in (("l", gauche), ("r", 1.0 - gauche)):
        poids[f"thigh_{cote}"] = cuisse * part * (1.0 - mollet)
        poids[f"calf_{cote}"] = cuisse * part * mollet
    return poids


# La jupe est pesée pour la marche, à demi retenue au bassin : assis ou accroupi, elle ne suivrait pas les genoux.
def plier_la_robe(h):
    robe = next((o for o in h.rig.children if o.name.endswith("_genere")), None)
    if robe is None:
        return h
    noms = {g.index: g.name for g in robe.vertex_groups}
    groupes = {nom: robe.vertex_groups.get(nom) or robe.vertex_groups.new(name=nom)
               for nom in ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r")}
    haut = h.rig.data.bones["thigh_l"].head_local.z + 0.06
    for v in robe.data.vertices:
        if not h.sol + 0.12 < v.co.z < haut:
            continue
        poids = {noms[g.group]: g.weight for g in v.groups}
        du_bras = {g: w for g, w in poids.items() if g.startswith(DU_BRAS)}
        for g in set(poids) - set(du_bras):
            robe.vertex_groups[g].remove([v.index])
        for g, w in _poids_de_jambe_pliee(h, v.co).items():
            groupes[g].add([v.index], w * (1.0 - sum(du_bras.values())), "REPLACE")
    return h


def _alleger(me):
    for mat in me.materials:
        for noeud in mat.node_tree.nodes:
            if noeud.bl_idname == "ShaderNodeTexImage" and noeud.image and noeud.image.size[0] > COTE_DES_TEXTURES:
                noeud.image.scale(COTE_DES_TEXTURES, COTE_DES_TEXTURES)


# Le corps MakeHuman et ses habits laissent la place ; le corps reste, hors scène, pour ce que les gestes en mesurent.
def _devetir(h):
    for objet in [o for o in h.rig.children if o.type == "MESH" and o is not h.corps]:
        bpy.data.objects.remove(objet)
    h.corps.parent = None
    for collection in h.corps.users_collection:
        collection.objects.unlink(h.corps)


_tours = {}


# Le chiffre après la sorte : `cohen_*` ramassait aussi `cohen_gadol_zahav_1`, et vêtait d'or des cohanim ordinaires.
def _variantes(sorte):
    return {chemin.with_suffix(".glb"): json.loads(chemin.read_text())["age"] for chemin in DOSSIER.glob(f"{sorte}_[0-9]*.json")
            if chemin.with_suffix(".glb").exists()}


def est_genere(sorte):
    return bool(_variantes(sorte))


def _variante(sorte, age):
    ages = _variantes(sorte)
    if not ages:
        return None
    proche = min(abs(a - age) for a in ages.values())
    voisines = sorted(glb for glb, a in ages.items() if abs(a - age) <= proche + ECART_D_AGE)
    tour = _tours.setdefault(sorte, itertools.count())
    return voisines[next(tour) % len(voisines)]


# Un figurant fait autrement laisse sa variante : sans cela, ses voisins changeraient tous de visage.
def passer_son_tour(sorte, age):
    _variante(sorte, age)


# `sorte` : la tenue, qui choisit parmi les variantes ; sans variante, l'habillage MakeHuman reste.
def revetir_du_genere(h, sorte):
    glb = _variante(sorte, h.gabarit.age)
    if glb is None:
        return h
    me = _importer(glb)
    me.transform(h.rig.matrix_world.inverted())
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = _recentrer_les_pieds(h, _caler(h, co.reshape(-1, 3)), me)
    _separer_les_pieds(h, co, me)
    me.vertices.foreach_set("co", co.ravel())
    poids = ramener_au_repos(h, me, _poser_en_a(h, co))
    _devetir(h)
    me.name = f"{h.nom}_genere"
    for mat in me.materials:
        mat.name = f"Figure_Genere_{h.nom}"
    _alleger(me)
    objet = bpy.data.objects.new(me.name, me)
    for collection in h.rig.users_collection:
        collection.objects.link(objet)
    armer(h, objet, poids)
    return h
