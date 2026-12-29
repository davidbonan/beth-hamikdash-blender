"""Les plis de la robe d'un figurant généré, et le teint de sa peau : le générateur rend une jupe lisse comme un cône et une peau orangée."""
import math

import bmesh
import numpy as np

import beit_hamikdash_gestes as G

# (plis dans le tour, part, dérive en tours par mètre de hauteur, phase) : trois trains de plis qui ne tombent jamais ensemble.
PLIS = ((13, 0.55, 0.05, 0.0), (21, 0.30, -0.08, 1.7), (34, 0.15, 0.12, 4.1))
# m : la profondeur d'un pli à l'ourlet, sous la ceinture, et dans la blouse qu'elle serre.
A_L_OURLET, SOUS_LA_CEINTURE, DANS_LA_BLOUSE = 0.042, 0.012, 0.012
HAUTEUR_DE_LA_BLOUSE = 0.28
# m : une arête plus longue qu'un demi-pli l'effacerait.
ARETE = 0.022
# m : sous elle, la jambe nue garde sa maille.
PIED_NU = 0.2
CHROMA_D_UNE_LAINE_PASSEE = 0.5
PART_DE_LA_CHROMA, CLARTE_DE_LA_PEAU = 0.60, 1.15


def _pixels(image):
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(image.size[1], image.size[0], -1)


def _est_peau(rvb):
    r, v, b = np.moveaxis(rvb[..., :3], -1, 0)
    return (r > v) & (v > b * 0.98) & (r - b > 0.16 * np.maximum(r, 1e-3))


def _est_lin(rvb):
    clair, sombre = rvb[..., :3].max(-1), rvb[..., :3].min(-1)
    return (clair > 0.55) & (clair - sombre < 0.12)


def image_de_couleur(objet):
    noeuds = objet.data.materials[0].node_tree.nodes
    return next(n for n in noeuds if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Base Color"].links[0].from_node.image


def eclaircir_la_peau(objet):
    _attenuer(objet, _est_peau, PART_DE_LA_CHROMA, CLARTE_DE_LA_PEAU)


# Une laine teinte à la garance ou à l'indigo passe au soleil : le générateur la rend neuve.
def passer_la_teinture(objet):
    _attenuer(objet, lambda pixels: ~_est_peau(pixels), CHROMA_D_UNE_LAINE_PASSEE, 1.0)


def _attenuer(objet, choisir, chroma, eclat):
    image = image_de_couleur(objet)
    pixels = _pixels(image)
    choisis = choisir(pixels)
    rvb = pixels[..., :3][choisis]
    clarte = (rvb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32))[:, None]
    pixels[..., :3][choisis] = np.clip((clarte + (rvb - clarte) * chroma) * eclat, 0.0, 1.0)
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()


def _couleurs_des_sommets(objet):
    me, pixels = objet.data, _pixels(image_de_couleur(objet))
    uv, sommets = np.empty(len(me.loops) * 2), np.empty(len(me.loops), dtype=np.int64)
    me.uv_layers.active.data.foreach_get("uv", uv)
    me.loops.foreach_get("vertex_index", sommets)
    uv = uv.reshape(-1, 2) % 1.0
    couleurs = np.zeros((len(me.vertices), 3))
    couleurs[sommets] = pixels[(uv[:, 1] * (pixels.shape[0] - 1)).astype(int), (uv[:, 0] * (pixels.shape[1] - 1)).astype(int), :3]
    return couleurs


def _du_bras(objet):
    noms = {g.index: g.name for g in objet.vertex_groups}
    membres = ("clavicle", "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
    return np.array([sum(g.weight for g in v.groups if noms[g.group].startswith(membres)) for v in objet.data.vertices])


# Un pli de lin tombe rond et se creuse étroit : la valeur absolue d'un cosinus, pas une vague.
def _pli(tour, hauteur):
    return sum(part * (abs(np.cos(n * (tour + 2 * math.pi * derive * hauteur) / 2 + phase)) - 2 / math.pi)
               for n, part, derive, phase in PLIS)


def _profondeur(z, ourlet, taille):
    lisse = np.vectorize(G.lisse)
    jupe = SOUS_LA_CEINTURE + (A_L_OURLET - SOUS_LA_CEINTURE) * lisse((taille - z) / (taille - ourlet))
    blouse = DANS_LA_BLOUSE * (1.0 - lisse((z - taille) / HAUTEUR_DE_LA_BLOUSE))
    return np.where(z < taille, jupe, blouse)


def _normales_soudees(co, faces):
    _, soudure = np.unique(co.round(5), axis=0, return_inverse=True)
    soudure = soudure.ravel()
    a, b, c = (co[faces[:, k]] for k in range(3))
    normales = np.zeros((soudure.max() + 1, 3))
    for k in range(3):
        np.add.at(normales, soudure[faces[:, k]], np.cross(b - a, c - a))
    normales /= np.maximum(np.linalg.norm(normales, axis=1), 1e-9)[:, None]
    return normales[soudure]


def _affiner(objet, bas, haut):
    """Le générateur ne donne que de grands triangles à une jupe unie ; la peau n'a pas de plis."""
    maille = bmesh.new()
    maille.from_mesh(objet.data)
    nue = maille.verts.layers.int.new("nue")
    for v, peau in zip(maille.verts, _est_peau(_couleurs_des_sommets(objet))):
        v[nue] = int(peau)
    for _ in range(3):
        longues = [e for e in maille.edges if e.calc_length() > ARETE and all(bas < v.co.z < haut for v in e.verts) and not all(v[nue] for v in e.verts)]
        if not longues:
            break
        bmesh.ops.subdivide_edges(maille, edges=longues, cuts=1)
        bmesh.ops.triangulate(maille, faces=[f for f in maille.faces if len(f.verts) > 3])
    maille.verts.layers.int.remove(nue)
    maille.to_mesh(objet.data)
    maille.free()
    objet.data.update()


def plisser_la_robe(h, objet):
    """À appeler au repos, une fois les poids posés : les sommets de lin de la jupe et de la blouse s'écartent de l'axe du corps."""
    taille = h.squelette.tete("lowerarm_l").z
    _affiner(objet, h.sol + PIED_NU, taille + HAUTEUR_DE_LA_BLOUSE)
    me = objet.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lin = _est_lin(_couleurs_des_sommets(objet)) & (_du_bras(objet) < 0.05)
    jupe = lin & (co[:, 2] < taille)
    ourlet = float(np.percentile(co[jupe][:, 2], 0.5))
    robe = lin & (co[:, 2] < taille + HAUTEUR_DE_LA_BLOUSE)
    axe = co[jupe][:, :2].mean(0)
    rayon = co[robe][:, :2] - axe
    tour = np.arctan2(rayon[:, 0], rayon[:, 1])
    creux = _pli(tour, co[robe][:, 2]) * _profondeur(co[robe][:, 2], ourlet, taille)
    co[robe, :2] += rayon / np.maximum(np.linalg.norm(rayon, axis=1), 1e-6)[:, None] * creux[:, None]

    normales = np.empty(len(me.loops) * 3)
    me.corner_normals.foreach_get("vector", normales)
    normales = normales.reshape(-1, 3)
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    me.calc_loop_triangles()
    faces = np.array([t.vertices[:] for t in me.loop_triangles])
    sommets = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", sommets)
    refaites = robe[sommets]
    normales[refaites] = _normales_soudees(co, faces)[sommets][refaites]
    me.normals_split_custom_set(normales.tolist())
    print(f"  {objet.name} : {int(robe.sum())} sommets plissés, ourlet {ourlet:.2f} m, taille {taille:.2f} m")
