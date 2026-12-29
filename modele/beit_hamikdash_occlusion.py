"""Cuit dans Cycles, par concept de la visite, l'occlusion du ciel (visite/occlusion/) ou la lumière indirecte (visite/lumiere/), sur la couche UV « Occlusion »."""
import contextlib
import ctypes
import math
import pathlib
import subprocess
import tempfile
import time

import bpy
import numpy as np
from mathutils import Vector

from beit_hamikdash_depliage import COUCHE, LARGEUR_ILE_MIN, deplier
from sources_de_lumiere import CIEL, HALO_DU_SOLEIL, LUEURS_DE, SOLEIL_COULEUR, SOLEIL_FORCE, SOUFFLE_DES_BRAISES
from sources_de_lumiere import LAMPES as SOURCES, SOLEIL as VERS_LE_SOLEIL

VISITE = pathlib.Path(__file__).resolve().parents[1] / "visite"

# Plus fin qu'un texel (barreaux, treillis du soreg), un objet prend l'ombre de ses faces cachées et vire au noir.
AIRE_MIN = 50.0
TEXELS_PAR_FACE_MIN = 10
TEXEL = 0.2
# Une masse de chaux blanche sans joint ne cache aucun texel : à 20 cm, le Mizbea'h se lisait en pixels.
# Une salle se voit à un mètre : à 20 cm, les gradins de la Lishkat HaGazit n'avaient que deux texels par marche.
SALLES_CLOSES = ("lishkat_hagazit", "lishkat_hagola", "beit_hahalifot", "lishkat_hamedichin", "lishkat_haparva",
                 "lishkat_hamelach", "lishkat_haetz", "beit_hatevila")
# Le rebord d'une keren fait un quart d'ama : à moins de quatre texels, l'ombre de son puits bave dessus.
# Le kevesh se voit de loin : à 20 cm sa carte montait à 2048², 16 Mo de GPU pour 2 % de la scène.
TEXEL_DE = {"mizbeach": 0.03, "yessod": 0.03, "keranot": 0.012, "kevesh_hapara": 0.4} | dict.fromkeys(SALLES_CLOSES, 0.08)
# Sous AIRE_MIN, mais de la chaux du Mizbea'h : sans carte, il tranche en gris sur le corps qui en a une.
# Les éléments du Beit HaMoked, fiche à part : sans carte, le ciel les éclairerait dans la salle close comme au-dehors.
# La dalle de l'Arche aussi : sans carte, elle se détachait en blanc sur le pavage cuit de la Lishkat HaEtzim ; et la niche de Bilga, la tablette de la sota, les tables et les dons de l'Oulam.
MALGRE_AIRE = {"makom_hadeshen", "melach_kevesh", "melach_rosh", "yessod", "keranot", "revouva", "kippa_beit_hamoked", "shaarei_beit_hamoked", "medurat_beit_hamoked", "lishkat_hatlaim",
               "lishkat_lechem_hapanim", "lishkat_hachotamot", "lishkat_beit_hamoked", "rovadim_beit_hamoked",
               "rashei_pispasin", "tavla_hamaftechot", "kesatot_beit_hamoked", "ritzpa_meshuna",
               "niche_bilga", "tavla_hasota", "tables_oulam", "tavla_helene", "couronne_helene"}
TAILLE = (128, 2048)
# Les douze bœufs du Yam font 140 000 faces lisses : la règle des faces le porterait au plafond, quand 512 ne se distingue pas de 2048.
TAILLE_DE = {"yam": 512}
ECHANTILLONS = 256
# Le premier moment du ciel et des rebonds oriente le relief de la pierre des cours.
CIEL_ORIENTE = {"azara", "ezrat_nashim", "lishkat_haetzim", "lishkat_hametzoraim",
                "lishkat_hanezirim", "lishkat_beit_shemanya", "gezuztra", "portes_azara", "shaar_nikanor"}
PRISES_DIRECTION = 64
PRISES_RETOUR = 128
PORTEE = 8.0
# La sonde de visite/sonde.js écarte déjà le ciel du Heikhal : une portée longue y éteindrait la Menora.
PORTEE_SOUS_SONDE = 3.0
SOUS_SONDE = {"heikhal", "parokhet"}
# Sa pénombre (matieres.js) suffit ; cuites, ses parois s'assombriraient et pas les plaques de sculptures_murs.
# Celles-ci sont à cheval sur le Heikhal et le KhK : une seule carte pour les deux les mettrait en désaccord.
EXCLUS = {"kodesh_hakodashim", "sculptures_murs"}

# Le soleil, le ciel et les lampes de sources_de_lumiere.py, en repère Blender : (x, y, z) three = (x, -z, y) Blender.
SOLEIL = Vector((VERS_LE_SOLEIL[0], -VERS_LE_SOLEIL[2], VERS_LE_SOLEIL[1])).normalized()
DIAMETRE_SOLEIL = 0.0093
# Ciel clair, soleil à 45° : le ciel pose au sol de l'ordre du quart de ce qu'y pose le soleil. Le dôme vu, lui, est réglé pour l'écran.
DIFFUS = 0.25
# Le bleu du dôme vu, entier, virait les ombres des cours au bleu franc.
SATURATION_CIEL = 0.27


def lampe_cuite(source, **reglage):
    """Une source de la visite, posée `hauteur` au-dessus de ses points de reperes.json."""
    return {"couleur": source["couleur"], "intensite": source["intensite"], "hauteur": 0.0} | reglage


# Les braises cuisent à leur souffle moyen. `une_par_point` : la visite y allume une lampe par position, et non une seule à leur centre.
LAMPES = {"flammes": lampe_cuite(SOURCES["menora"], hauteur=SOURCES["menora"]["hauteur"]),
          "arche": lampe_cuite(SOURCES["arche"]),
          "braises": lampe_cuite(SOURCES["braise"], intensite=SOURCES["braise"]["intensite"] * SOUFFLE_DES_BRAISES),
          "lueurs": lampe_cuite(LUEURS_DE["lishkat_hagazit"], une_par_point=True)}
# Les lampes d'une salle, sous le concept dont elles signent la carte : les régler ne recuit que lui et ses voisins.
LAMPES_DE_SALLE = {salle: lampe_cuite(LUEURS_DE[salle], une_par_point=True) for salle in ("arche_wilson", "beit_hamoked")}
# Albédo de la visite rapporté à celui de Cycles, mesuré en rendant les deux depuis la même caméra ; les autres matières sont à 3 % près.
ALBEDO_VISITE = {"Marbre_Herode": (1.07, 1.07, 1.07), "Marbre_vagues": (1.08, 1.07, 1.06), "Sol": (1.11, 1.10, 1.09)}
ECHANTILLONS_REBONDS = 1024
# L'adaptatif s'arrête au bruit, pas au plafond : à 0.02 l'Ezrat Nashim cuit deux fois plus vite pour 1,7 niveau sRGB d'écart.
SEUIL_REBONDS = 0.02
# Une salle qui ne voit le jour que par ses portes garde à 0.02 un grain que le débruitage étale en rouille sur le cèdre.
SEUIL_DE = dict.fromkeys(SALLES_CLOSES, 0.005)
TOUS = "tout"
# Un rayon réfléchi par l'or vers la pierre tombe rarement, et fort : sans borne il laisse des étincelles dans la carte.
BORNE_INDIRECTE = 4.0
# oidn.h : OIDN_DEVICE_TYPE_CPU et OIDN_FORMAT_FLOAT3.
OIDN_CPU = 1
OIDN_FLOAT3 = 3


def aire(obj):
    echelle = obj.matrix_world.to_scale()
    return sum(p.area for p in obj.data.polygons) * abs(echelle.x * echelle.y * echelle.z) ** (2 / 3)


# Le texel de 20 cm dit la taille ; un concept fin la relève jusqu'à tenir ses TEXELS_PAR_FACE_MIN, et n'est écarté que si le plafond n'y suffit plus.
def taille_de(surface, faces, texel):
    pour_faces = math.sqrt(faces * TEXELS_PAR_FACE_MIN)
    voulue = 2 ** math.ceil(math.log2(max(math.sqrt(surface) / texel, pour_faces, 1)))
    return min(max(voulue, TAILLE[0]), TAILLE[1])


def retenus(fusionnes):
    for ident, obj in sorted(fusionnes.items()):
        surface = aire(obj)
        if ident in EXCLUS or (surface < AIRE_MIN and ident not in MALGRE_AIRE):
            continue
        if ident in TAILLE_DE:
            yield ident, obj, TAILLE_DE[ident]
            continue
        taille = taille_de(surface, obj["faces_sans_chanfrein"], TEXEL_DE.get(ident, TEXEL))
        # Compté sans chanfrein : il multiplie les faces sans rendre l'objet plus fin.
        if taille * taille / obj["faces_sans_chanfrein"] < TEXELS_PAR_FACE_MIN:
            print(f"  écarté    {ident:26s} {obj['faces_sans_chanfrein']} faces pour {taille} px", flush=True)
            continue
        yield ident, obj, taille



def preparer_cycles():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for appareil in prefs.devices:
        appareil.use = appareil.type == "METAL"
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = ECHANTILLONS
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Occlusion")


def lineaire(hexa):
    srgb = np.array([(hexa >> decalage & 0xFF) / 255 for decalage in (16, 8, 0)])
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def radiance_du_ciel(directions):
    hauteur = directions[:, 2:3]
    haut, bas, sol = (lineaire(CIEL[teinte]) for teinte in ("haut", "bas", "sol"))
    dessus = bas + (haut - bas) * np.clip(hauteur, 0.0, 1.0) ** 0.55
    dessous = bas + (sol - bas) * np.minimum(-hauteur * CIEL["horizon"], 1.0)
    vers_soleil = np.maximum(directions @ np.array(SOLEIL), 0.0)[:, None]
    halo = np.array(HALO_DU_SOLEIL) * (0.10 * vers_soleil ** 4 + 0.45 * vers_soleil ** 160)
    radiance = np.where(hauteur > 0.0, dessus, dessous) + halo
    gris = (radiance @ [0.2126, 0.7152, 0.0722])[:, None]
    return gris + (radiance - gris) * SATURATION_CIEL


def poser_ciel(scene, largeur=1024, polarite=0):
    """Le ciel en image équirectangulaire, ramené à DIFFUS."""
    hauteur = largeur // 2
    azimut = (0.5 - (np.arange(largeur) + 0.5) / largeur) * 2 * np.pi
    elevation = ((np.arange(hauteur) + 0.5) / hauteur - 0.5) * np.pi
    az, el = np.meshgrid(azimut, elevation)
    directions = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], axis=-1).reshape(-1, 3)
    radiance = radiance_du_ciel(directions)
    angle_solide = (np.cos(el).ravel() * (2 * np.pi / largeur) * (np.pi / hauteur))[:, None]
    au_sol = (radiance * np.maximum(directions[:, 2:3], 0.0) * angle_solide).sum(axis=0) @ [0.2126, 0.7152, 0.0722]
    force = DIFFUS * SOLEIL_FORCE * SOLEIL.z / au_sol
    if polarite:
        # Les trois canaux portent chacun un axe de la visite. La différence
        # des deux ciels donne ∫ L(ω) ω cos θ dω, occultations comprises.
        luma = radiance @ [0.2126, 0.7152, 0.0722]
        axes = directions[:, [0, 2, 1]] * [1, 1, -1]
        radiance = luma[:, None] * (1 + polarite * axes) * 0.5

    image = bpy.data.images.new("Ciel", largeur, hauteur, float_buffer=True, is_data=True)
    image.pixels.foreach_set(np.concatenate([radiance, np.ones((len(radiance), 1))], axis=1).astype(np.float32).ravel())
    monde = bpy.data.worlds.new("Ciel")
    monde.use_nodes = True
    arbre = monde.node_tree
    texture = arbre.nodes.new("ShaderNodeTexEnvironment")
    texture.image = image
    fond = arbre.nodes["Background"]
    fond.inputs["Strength"].default_value = force
    arbre.links.new(texture.outputs["Color"], fond.inputs["Color"])
    scene.world = monde
    print(f"  ciel à {force:.2f} fois le dôme vu : {au_sol * force:.2f} au sol contre {SOLEIL_FORCE * SOLEIL.z:.2f} de soleil")


def poser_soleil(scene):
    lampe = bpy.data.lights.new("Soleil", "SUN")
    lampe.energy = SOLEIL_FORCE
    lampe.color = tuple(lineaire(SOLEIL_COULEUR))
    lampe.angle = DIAMETRE_SOLEIL
    soleil = bpy.data.objects.new("Soleil", lampe)
    soleil.rotation_euler = SOLEIL.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(soleil)
    return soleil


# Une lampe ponctuelle de Cycles de P watts a l'intensité P / 4π : c'est ainsi qu'elle rend les candela de la visite.
def poser_lampes(scene, points):
    sources = []
    for nature, positions in points.items():
        if not positions:
            continue
        reglage = (LAMPES | LAMPES_DE_SALLE)[nature]
        for x, y, z in positions if reglage.get("une_par_point") else [np.mean(positions, axis=0)]:
            lampe = bpy.data.lights.new(nature, "POINT")
            lampe.energy = 4 * math.pi * reglage["intensite"]
            lampe.color = tuple(lineaire(reglage["couleur"]))
            lampe.shadow_soft_size = 0.0
            lampe.use_soft_falloff = False
            source = bpy.data.objects.new(nature, lampe)
            source.location = (x, -z, y + reglage["hauteur"])
            scene.collection.objects.link(source)
            sources.append(source)
    return sources


def accorder_matieres():
    """L'albédo de la visite, aucune émission, aucun métal, aucun relief : les lampes de la visite sont posées à part, en lampes."""
    for mat in bpy.data.materials:
        if mat.node_tree is None:
            continue
        for noeud in list(mat.node_tree.nodes):
            if noeud.bl_idname == "ShaderNodeBsdfPrincipled":
                noeud.inputs["Emission Strength"].default_value = 0.0
                # Diffuse pèse (1 - metallic), l'or cuisait noir ; un lien, car l'export relit la valeur par défaut.
                sans_metal = mat.node_tree.nodes.new("ShaderNodeValue")
                sans_metal.outputs[0].default_value = 0.0
                mat.node_tree.links.new(sans_metal.outputs[0], noeud.inputs["Metallic"])
                # Le relief est à matieres.js, qui le pose sur la carte : cuit, les joints de la grille de Blender restaient en ombres là où la visite n'en trace pas.
                for lien in list(noeud.inputs["Normal"].links):
                    mat.node_tree.links.remove(lien)
            elif noeud.bl_idname == "ShaderNodeEmission":
                noeud.inputs["Strength"].default_value = 0.0
        facteur = ALBEDO_VISITE.get(mat.name)
        bsdf = next((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
        if facteur is None or bsdf is None:
            continue
        entree = bsdf.inputs["Base Color"]
        produit = mat.node_tree.nodes.new("ShaderNodeMixRGB")
        produit.blend_type = "MULTIPLY"
        produit.inputs["Factor"].default_value = 1.0
        produit.inputs["Color2"].default_value = (*facteur, 1.0)
        if entree.links:
            mat.node_tree.links.new(entree.links[0].from_socket, produit.inputs["Color1"])
        else:
            produit.inputs["Color1"].default_value = entree.default_value
        mat.node_tree.links.new(produit.outputs["Color"], entree)


def eclairer(scene, points):
    """Ciel, soleil, lampes et matières de la cuisson de lumière ; renvoie les sources, éteintes."""
    poser_ciel(scene)
    sources = [poser_soleil(scene), *poser_lampes(scene, points)]
    for source in sources:
        source.hide_render = True
    accorder_matieres()
    scene.cycles.sample_clamp_indirect = BORNE_INDIRECTE
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    return sources


def cuire(obj, image, **passe):
    noeuds = []
    for fente in obj.material_slots:
        if fente.material is None or fente.material.node_tree is None:
            continue
        arbre = fente.material.node_tree
        noeud = arbre.nodes.new("ShaderNodeTexImage")
        noeud.image = image
        arbre.nodes.active = noeud
        noeuds.append((arbre, noeud))
    bpy.ops.object.bake(margin=4, margin_type="EXTEND", use_clear=True, uv_layer=COUCHE, **passe)
    for arbre, noeud in noeuds:
        arbre.nodes.remove(noeud)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(image.size[1], image.size[0], 4)


def cuire_occlusion_de(obj, taille, portee):
    bpy.context.scene.world.light_settings.distance = portee
    image = bpy.data.images.new(obj.name, taille, taille, float_buffer=True, is_data=True)
    pixels = cuire(obj, image, type="AO")
    bpy.data.images.remove(image)
    return pixels


def ciels_opposes(scene):
    naturel = scene.world
    ciels = []
    for sens in (1, -1):
        poser_ciel(scene, polarite=sens)
        ciels.append(scene.world)
    scene.world = naturel
    return ciels


def direction_du_ciel(obj, taille, ciels):
    """Les lampes restent éteintes après cuire_lumiere_de. Même dépliage que la lumière."""
    scene = bpy.context.scene
    naturel, prises = scene.world, scene.cycles.samples
    image = bpy.data.images.new("Direction", taille, taille, float_buffer=True, is_data=True)
    try:
        scene.cycles.samples = PRISES_DIRECTION
        scene.world = ciels[0]
        positif = cuire(obj, image, type="DIFFUSE", pass_filter={"DIRECT"})[..., :3]
        scene.world = ciels[1]
        negatif = cuire(obj, image, type="DIFFUSE", pass_filter={"DIRECT"})[..., :3]
        # Le diffus de Cycles est divisé par π. Sur un plan dégagé sous
        # un ciel uniforme, la moyenne de cos θ vaut 2/3.
        return (positif - negatif) * (1.5 * math.pi / (DIFFUS * SOLEIL_FORCE * SOLEIL.z))
    finally:
        scene.world, scene.cycles.samples = naturel, prises
        bpy.data.images.remove(image)


@contextlib.contextmanager
def ponderer_le_premier_rebond(sens):
    """Au premier impact seulement, pondérer le flux par (1 ± ω) / 2.

    Incoming pointe vers la surface à éclairer : le retour vient du sens opposé.
    Conserver la matière initiale à tous les impacts suivants et hors de la passe.
    """
    retraits = []
    try:
        for mat in bpy.data.materials:
            arbre = mat.node_tree
            if arbre is None:
                continue
            for bsdf in [n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED"]:
                retraits.append(ponderer_albedo(arbre, bsdf.inputs["Base Color"], sens))
        yield
    finally:
        for retirer in reversed(retraits):
            retirer()


def ponderer_albedo(arbre, entree, sens):
    origine = entree.links[0].from_socket if entree.links else None
    chemin, test, geo, axe, poids, produit = noeuds = [
        arbre.nodes.new("ShaderNode" + type_noeud) for type_noeud in
        ("LightPath", "Math", "NewGeometry", "VectorMath", "VectorMath", "MixRGB")]
    test.operation = "COMPARE"
    arbre.links.new(chemin.outputs["Ray Depth"], test.inputs[0])
    test.inputs[1].default_value = 1
    test.inputs[2].default_value = 0.1
    axe.operation = "SCALE"
    arbre.links.new(geo.outputs["Incoming"], axe.inputs[0])
    axe.inputs["Scale"].default_value = -0.5 * sens
    poids.operation = "ADD"
    arbre.links.new(axe.outputs[0], poids.inputs[0])
    poids.inputs[1].default_value = (0.5, 0.5, 0.5)
    produit.blend_type = "MULTIPLY"
    arbre.links.new(test.outputs[0], produit.inputs[0])
    if origine is None:
        produit.inputs[1].default_value = entree.default_value
    else:
        arbre.links.new(origine, produit.inputs[1])
    arbre.links.new(poids.outputs[0], produit.inputs[2])
    arbre.links.new(produit.outputs[0], entree)

    def retirer():
        for noeud in noeuds:
            arbre.nodes.remove(noeud)
        if origine is not None:
            arbre.links.new(origine, entree)

    return retirer


def retour_directionnel(obj, image, sources):
    """Moment indirect par canal, ramené à la luminance pour éviter une direction teintée."""
    cycles = bpy.context.scene.cycles
    prises = cycles.samples
    try:
        cycles.samples = PRISES_RETOUR
        for source in sources:
            source.hide_render = False
        with ponderer_le_premier_rebond(1):
            plus = cuire(obj, image, type="DIFFUSE", pass_filter={"INDIRECT"})[..., :3]
        with ponderer_le_premier_rebond(-1):
            moins = cuire(obj, image, type="DIFFUSE", pass_filter={"INDIRECT"})[..., :3]
        energie = plus + moins
        luma = energie @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        moment = (plus - moins) * luma[..., None] / np.maximum(energie, 1e-4)
        return moment[..., [0, 2, 1]] * np.array([1, 1, -1], dtype=np.float32) * (
            1.5 * math.pi / (DIFFUS * SOLEIL_FORCE * SOLEIL.z))
    finally:
        cycles.samples = prises
        for source in sources:
            source.hide_render = True


def ecrire_direction(direction, chemin, brut):
    # Même réduction 2×2 que l'irradiance, zéro codé à mi-échelle. Préserver
    # les trois composantes : la sous-sélection de chroma mélange les îles UV.
    h, l = direction.shape[:2]
    moyenne = direction.reshape(h // 2, 2, l // 2, 2, 3).mean(axis=(1, 3))
    pixels = np.ones((*moyenne.shape[:2], 4), dtype=np.float32)
    pixels[..., :3] = np.round(np.clip(moyenne, -1, 1) * 63 + 64) / 128
    png = brut / f"{chemin.stem}.png"
    ecrire_png(pixels, png)
    subprocess.run(["cwebp", "-quiet", "-noalpha", "-lossless", str(png), "-o", str(chemin)], check=True)


# La passe Diffuse sans couleur rend E/π, et la lightMap de three attend l'irradiance E.
def cuire_lumiere_de(obj, taille, eclairage):
    """Le ciel qui arrive sans rebond, et tout ce qui rebondit, sources comprises ; leur lumière directe reste à la visite."""
    scene = bpy.context.scene
    sources, seuil, ciels = eclairage
    seuil_scene = scene.cycles.adaptive_threshold
    scene.cycles.samples = ECHANTILLONS_REBONDS
    scene.cycles.adaptive_threshold = seuil
    image = bpy.data.images.new(obj.name, taille, taille, float_buffer=True, is_data=True)
    for source in sources:
        source.hide_render = False
    rebonds = cuire(obj, image, type="DIFFUSE", pass_filter={"INDIRECT"})[..., :3].copy()
    for source in sources:
        source.hide_render = True
    # Le ciel direct, échantillonné par importance, ne bouge plus au-delà de 256.
    scene.cycles.samples = ECHANTILLONS
    scene.cycles.adaptive_threshold = seuil_scene
    ciel = cuire(obj, image, type="DIFFUSE", pass_filter={"DIRECT"})[..., :3]
    normales = cuire(obj, image, type="NORMAL", normal_space="OBJECT")[..., :3] * 2.0 - 1.0
    direction = None
    if ciels:
        direction = direction_du_ciel(obj, taille, ciels) + retour_directionnel(obj, image, sources)
        direction /= np.maximum(np.linalg.norm(direction, axis=-1, keepdims=True), 1.0)
    bpy.data.images.remove(image)
    return debruiter(math.pi * (rebonds + ciel), normales), direction


# Dans une salle qui ne voit le jour que par sa porte, le bruit de Cycles reste dans la carte et l'interpolation l'étale en nuages sur la pierre.
def debruiter(irradiance, normales):
    """L'irradiance débruitée par l'OIDN de Blender ; les normales cuites empêchent une île de l'atlas de baver sur sa voisine."""
    oidn = ctypes.CDLL(str(pathlib.Path(bpy.app.binary_path).parents[1] / "Resources" / "lib" / "libOpenImageDenoise.dylib"))
    oidn.oidnNewDevice.restype = ctypes.c_void_p
    oidn.oidnNewFilter.restype = ctypes.c_void_p
    oidn.oidnNewFilter.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    oidn.oidnSetSharedFilterImage.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int,
                                              *[ctypes.c_size_t] * 5]
    oidn.oidnSetFilterBool.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool]
    for fonction in ("oidnCommitDevice", "oidnReleaseDevice", "oidnCommitFilter", "oidnExecuteFilter", "oidnReleaseFilter"):
        getattr(oidn, fonction).argtypes = [ctypes.c_void_p]
    oidn.oidnGetDeviceError.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p)]

    hauteur, largeur = irradiance.shape[:2]
    # L'irradiance n'a pas d'albédo : un albédo blanc laisse les normales seules guider le filtre.
    images = {"color": np.ascontiguousarray(irradiance, dtype=np.float32),
              "albedo": np.ones((hauteur, largeur, 3), dtype=np.float32),
              "normal": np.ascontiguousarray(normales, dtype=np.float32),
              "output": np.empty((hauteur, largeur, 3), dtype=np.float32)}
    appareil = oidn.oidnNewDevice(OIDN_CPU)
    oidn.oidnCommitDevice(appareil)
    filtre = oidn.oidnNewFilter(appareil, b"RT")
    for nom, image in images.items():
        oidn.oidnSetSharedFilterImage(filtre, nom.encode(), image.ctypes.data, OIDN_FLOAT3, largeur, hauteur, 0, 0, 0)
    oidn.oidnSetFilterBool(filtre, b"hdr", True)
    oidn.oidnSetFilterBool(filtre, b"cleanAux", True)
    oidn.oidnCommitFilter(filtre)
    oidn.oidnExecuteFilter(filtre)
    message = ctypes.c_char_p()
    erreur = oidn.oidnGetDeviceError(appareil, ctypes.byref(message))
    oidn.oidnReleaseFilter(filtre)
    oidn.oidnReleaseDevice(appareil)
    if erreur:
        raise RuntimeError(f"OIDN : {message.value.decode()}")
    return np.maximum(images["output"], 0.0)


# Cuite au double puis réduite : la réduction efface le bruit de Cycles, qui doublait le poids du WebP.
def ecrire_png(pixels, png):
    hauteur, largeur = pixels.shape[:2]
    sortie = bpy.data.images.new(png.stem, largeur, hauteur, is_data=True)
    sortie.pixels.foreach_set(np.clip(pixels, 0.0, 1.0).astype(np.float32).ravel())
    sortie.filepath_raw = str(png)
    sortie.file_format = "PNG"
    sortie.save()
    bpy.data.images.remove(sortie)


def ecrire(pixels, chemin, taille, brut):
    pixels = pixels.copy()
    pixels[..., 1:3] = pixels[..., :1]
    pixels[..., 3] = 1.0
    png = brut / f"{chemin.stem}.png"
    ecrire_png(pixels, png)
    subprocess.run(["cwebp", "-quiet", "-noalpha", "-resize", str(taille), str(taille), "-q", "85",
                    str(png), "-o", str(chemin)], check=True)


# Le WebP à perte partage sa couleur entre texels voisins : dans le sombre il fausse la teinte d'un quart, et l'œil, ouvert dans une salle, y voyait des taches d'arc-en-ciel. Dehors, à perte suffit.
PREFIXES_DES_SALLES = ("lishkat_", "beit_", "mesiba")
# Des salles aussi, ou les cartes de cour et d'esplanade qui portent les murs des chambres.
SALLES_ET_LEURS_MURS = {"azara", "ezrat_nashim", "sol_har_habayit", "heikhal", "portes_heikhal", "taim", "aliyah", "kippa_beit_hamoked", "shaarei_beit_hamoked",
                        "medurat_beit_hamoked", "rovadim_beit_hamoked", "kesatot_beit_hamoked", "rashei_pispasin", "tavla_hamaftechot"}


def compression_de(ident):
    est_une_salle = ident.startswith(PREFIXES_DES_SALLES) or ident in SALLES_ET_LEURS_MURS
    return ["-lossless"] if est_une_salle else ["-sharp_yuv", "-q", "80"]


# Réduite en linéaire, avant l'encodage : moyenné après, le bruit de Cycles assombrirait la carte. Renvoie ce que la visite doit savoir pour la relire.
def ecrire_lumiere(irradiance, chemin, brut):
    hauteur, largeur = irradiance.shape[:2]
    reduite = irradiance.reshape(hauteur // 2, 2, largeur // 2, 2, 3).mean(axis=(1, 3))
    echelle = max(math.ceil(np.percentile(reduite, 99.9) * 4) / 4, 0.25)
    racine = np.sqrt(np.clip(reduite / echelle, 0.0, 1.0))
    srgb = np.where(racine <= 0.0031308, racine * 12.92, 1.055 * racine ** (1 / 2.4) - 0.055)
    png = brut / f"{chemin.stem}.png"
    ecrire_png(np.concatenate([srgb, np.ones((*srgb.shape[:2], 1))], axis=-1), png)
    subprocess.run(["cwebp", "-quiet", "-noalpha", *compression_de(chemin.stem), str(png), "-o", str(chemin)], check=True)
    return {"echelle": echelle, "racine": True}


def reglages_de_la_lumiere(lampes):
    """Ce qui fait la lumière de toutes les cartes à la fois : le changer les invalide toutes."""
    return repr((TEXEL, TAILLE, LARGEUR_ILE_MIN, ECHANTILLONS, PORTEE, PORTEE_SOUS_SONDE, SOLEIL[:], SOLEIL_COULEUR, SOLEIL_FORCE,
                 DIAMETRE_SOLEIL, CIEL, DIFFUS, SATURATION_CIEL, LAMPES, ALBEDO_VISITE, ECHANTILLONS_REBONDS,
                 SEUIL_REBONDS, BORNE_INDIRECTE, {nature: lampes[nature] for nature in LAMPES}))


def reglages_du_concept(ident, reglages, lampes):
    """Les réglages de toutes les cartes, et ce que le concept a en propre : le changer ne recuit que lui."""
    if ident in CIEL_ORIENTE:
        reglages += f" ciel_oriente={PRISES_DIRECTION} retour_oriente={PRISES_RETOUR}"
    if ident in SEUIL_DE:
        reglages += f" seuil={SEUIL_DE[ident]}"
    if ident in LAMPES_DE_SALLE:
        reglages += f" lampes={LAMPES_DE_SALLE[ident]} {lampes[ident]}"
    return reglages


def cuire_occlusion(choisis, chantier, eclaires=frozenset(), lampes=None, gardees=None):
    """Cuit les concepts de `retenus`, faces collées séparées, dans `chantier`, en lumière indirecte ceux d'`eclaires` (TOUS pour tous) et en occlusion les autres.

    `gardees` ({"occlusion": {...}, "lumiere": {...}} d'un reperes.json) garde ces cartes-là au lieu de les recuire.
    `lampes` : {"flammes": [...], "arche": [...], "braises": [...], "lueurs": [...], "arche_wilson": [...]}, positions en repère three par nature de LAMPES et de LAMPES_DE_SALLE, dont le rebond se cuit aussi.
    Renvoie ({concept: {"carte", "canal", "secondes"}}, {concept: {"carte", "canal", "echelle", "racine", "secondes"}}) pour reperes.json."""
    if TOUS in eclaires:
        eclaires = {ident for ident, _, _ in choisis}
    inconnus = set(eclaires) - {ident for ident, _, _ in choisis}
    if inconnus:
        raise ValueError(f"lumière demandée sur des concepts qui ne se cuisent pas : {sorted(inconnus)}")
    gardees = gardees or {"occlusion": {}, "lumiere": {}}
    occlusions, lumieres = dict(gardees["occlusion"]), dict(gardees["lumiere"])
    sortie, sortie_lumiere = chantier / "occlusion", chantier / "lumiere"
    sortie.mkdir(parents=True, exist_ok=True)
    sortie_lumiere.mkdir(parents=True, exist_ok=True)
    preparer_cycles()
    sources = eclairer(bpy.context.scene, lampes or {}) if eclaires else []
    ciels = ciels_opposes(bpy.context.scene) if CIEL_ORIENTE.intersection(eclaires) else []
    debut = time.time()
    with tempfile.TemporaryDirectory() as brut:
        for ident, obj, taille in choisis:
            canal = deplier(obj, 2 * taille)
            depart = time.time()
            if ident in eclaires:
                chemin = sortie_lumiere / f"{ident}.webp"
                eclairage = sources, SEUIL_DE.get(ident, SEUIL_REBONDS), ciels if ident in CIEL_ORIENTE else ()
                energie, moment = cuire_lumiere_de(obj, 2 * taille, eclairage)
                lecture = ecrire_lumiere(energie, chemin, pathlib.Path(brut))
                if moment is not None:
                    direction = sortie_lumiere / f"{ident}_direction.webp"
                    ecrire_direction(moment, direction, pathlib.Path(brut))
                lumieres[ident] = {"carte": f"lumiere/{ident}.webp", "canal": canal, **lecture,
                                   "secondes": round(time.time() - depart)}
                if ident in CIEL_ORIENTE:
                    lumieres[ident]["direction"] = f"lumiere/{direction.name}"
                print(f"  lumière   {ident:26s} {taille:5d} px  ×{lecture['echelle']:.2f}  {chemin.stat().st_size / 1e3:5.0f} ko  {time.time() - depart:4.0f} s", flush=True)
            elif ident not in occlusions and ident not in lumieres:
                portee = PORTEE_SOUS_SONDE if ident in SOUS_SONDE else PORTEE
                chemin = sortie / f"{ident}.webp"
                ecrire(cuire_occlusion_de(obj, 2 * taille, portee), chemin, taille, pathlib.Path(brut))
                occlusions[ident] = {"carte": f"occlusion/{ident}.webp", "canal": canal,
                                     "secondes": round(time.time() - depart)}
                print(f"  occlusion {ident:26s} {taille:5d} px  {portee:.0f} m  {chemin.stat().st_size / 1e3:5.0f} ko  {time.time() - depart:4.0f} s", flush=True)
    poids = sum(f.stat().st_size for dossier in (sortie, sortie_lumiere) for f in dossier.glob("*.webp")) / 1e6
    print(f"  {len(occlusions) + len(lumieres)} cartes, dont {len(eclaires)} recuites en lumière, {poids:.1f} Mo cuits, {time.time() - debut:.0f} s")
    return occlusions, lumieres
