"""Rend dans Cycles les cadrages `cycles` de modele/cadrages.json : la référence du banc de réalisme.

    /Applications/Blender.app/Contents/MacOS/Blender -b modele/beit_hamikdash.blend \
        -P modele/beit_hamikdash_reference.py -- <dossier du banc> [--seulement kiyor,menora] [--echantillons 512]
        -P modele/beit_hamikdash_reference.py -- <dossier du banc> --depuis <dossier déjà rendu>
        -P modele/beit_hamikdash_reference.py -- <dossier du banc> --soleil 25[,110]
        -P modele/beit_hamikdash_reference.py -- <dossier du banc> --ciel render/realisme/ciels/<panorama>.hdr [--soleil ,110]

Même caméra que la visite, mêmes sources que la cuisson (`beit_hamikdash_occlusion.py` : ciel, soleil,
lampes de reperes.json), mais les matières entières du blockout, métal et relief compris. Écrit
`<id>_cycles.exr`, la radiance linéaire, et `<id>_cycles.png` passé par la courbe de la visite (PBR
Neutral) à l'exposition que la visite a prise dans ce cadrage, lue dans `<dossier>/mesures.json` du
banc (.claude/skills/realisme/banc.mjs). `--depuis` ne rend rien : il reprend les EXR d'un autre dossier à
l'exposition de celui-ci, pour mesurer une retouche de la visite seule en quelques secondes. `--soleil` pose
le soleil, et le halo du ciel avec lui, à cette hauteur et à cet azimut (degrés depuis le nord, vers l'est),
pour essayer une autre heure : la visite n'en sait rien. `--ciel` remplace le ciel procédural par un panorama HDR :
son soleil, ôté de l'image, devient la lampe Soleil, à sa hauteur et à l'azimut de `--soleil` (110° sinon). Le
panorama est mis à l'échelle pour poser au sol, soleil et ciel ensemble, ce que pose le ciel procédural à cette
hauteur ; le rapport ciel / soleil reste celui de la photographie. Lit le .blend sans jamais le réécrire.
"""
import json
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Vector

MODELE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(MODELE))
import beit_hamikdash_occlusion as cuisson  # noqa: E402
from beit_hamikdash_occlusion import DIFFUS, LAMPES_DE_SALLE, SOLEIL_FORCE, poser_ciel, poser_lampes, poser_soleil, preparer_cycles  # noqa: E402
from beit_hamikdash_visite import COLLECTIONS, DOSSIER, PAYS  # noqa: E402

ECHANTILLONS = 512
SEUIL_DE_BRUIT = 0.01
# La visite, à ciel ouvert et sans adaptation : EXPOSITION_DEHORS de matieres.js au profil haute.
EXPOSITION_PAR_DEFAUT = 0.68


def option(nom, defaut=None):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else defaut


def vers_le_soleil(hauteur, azimut):
    h, a = math.radians(hauteur), math.radians(azimut)
    return Vector((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)))


def poser_l_heure(reglage):
    """`hauteur[,azimut]` : l'azimut par défaut est celui du soleil de la cuisson."""
    hauteur, *azimut = (float(v) for v in reglage.split(","))
    azimut = azimut[0] if azimut else math.degrees(math.atan2(cuisson.SOLEIL.x, cuisson.SOLEIL.y))
    cuisson.SOLEIL = vers_le_soleil(hauteur, azimut)
    print(f"  soleil à {hauteur:g}° de hauteur, azimut {azimut:.0f}°", flush=True)


# Le disque du soleil et sa couronne la plus vive : 3° autour du pixel le plus clair, ce qui dépasse le dixième de son éclat.
RAYON_DU_DISQUE, PART_DU_DISQUE = math.radians(3.0), 0.1


def lire_le_panorama(chemin):
    """(radiance h×l×3, directions h×l×3, angles solides h×l) d'un panorama équirectangulaire, rangées de bas en haut."""
    image = bpy.data.images.load(str(chemin))
    largeur, hauteur = image.size
    pixels = np.empty(largeur * hauteur * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    azimut = (0.5 - (np.arange(largeur) + 0.5) / largeur) * 2 * np.pi
    elevation = ((np.arange(hauteur) + 0.5) / hauteur - 0.5) * np.pi
    az, el = np.meshgrid(azimut, elevation)
    directions = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], axis=-1)
    angles = np.cos(el) * (2 * np.pi / largeur) * (np.pi / hauteur)
    return pixels.reshape(hauteur, largeur, 4)[..., :3].copy(), directions, angles


def oter_le_soleil(radiance, directions, angles):
    """(radiance sans le disque, direction du soleil, irradiance qu'il pose face à lui) : le disque est remplacé par sa couronne."""
    luminance = radiance @ np.array([0.2126, 0.7152, 0.0722])
    soleil = directions[np.unravel_index(np.argmax(luminance), luminance.shape)]
    ecart = np.arccos(np.clip(directions @ soleil, -1.0, 1.0))
    disque = (ecart < RAYON_DU_DISQUE) & (luminance > PART_DU_DISQUE * luminance.max())
    irradiance = float((luminance * angles)[disque].sum())
    couronne = (ecart >= RAYON_DU_DISQUE) & (ecart < 1.5 * RAYON_DU_DISQUE)
    sans_soleil = radiance.copy()
    sans_soleil[disque] = radiance[couronne].mean(axis=0)
    return sans_soleil, Vector(soleil.tolist()), irradiance


def poser_le_panorama(scene, chemin, azimut):
    """Le panorama en ciel, tourné pour que son soleil soit à `azimut` ; pose cuisson.SOLEIL à sa hauteur, et renvoie la force de la lampe."""
    radiance, directions, angles = lire_le_panorama(chemin)
    sans_soleil, soleil, irradiance = oter_le_soleil(radiance, directions, angles)
    hauteur = math.degrees(math.asin(soleil.z))
    rotation = math.atan2(soleil.y, soleil.x) - math.radians(90 - azimut)
    au_sol_photo = float(((sans_soleil @ np.array([0.2126, 0.7152, 0.0722])) * np.maximum(directions[..., 2], 0) * angles).sum())
    force = (1 + DIFFUS) * SOLEIL_FORCE * soleil.z / (au_sol_photo + irradiance * soleil.z)
    hauteur_px, largeur_px = sans_soleil.shape[:2]
    image = bpy.data.images.new("Panorama", largeur_px, hauteur_px, float_buffer=True, is_data=True)
    image.pixels.foreach_set(np.concatenate([sans_soleil, np.ones((hauteur_px, largeur_px, 1))], axis=-1).astype(np.float32).ravel())
    monde = bpy.data.worlds.new("Panorama")
    monde.use_nodes = True
    arbre = monde.node_tree
    coordonnees, rotation_z, texture = (arbre.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexEnvironment"))
    rotation_z.inputs["Rotation"].default_value[2] = rotation
    texture.image = image
    arbre.links.new(coordonnees.outputs["Generated"], rotation_z.inputs["Vector"])
    arbre.links.new(rotation_z.outputs["Vector"], texture.inputs["Vector"])
    fond = arbre.nodes["Background"]
    fond.inputs["Strength"].default_value = force
    arbre.links.new(texture.outputs["Color"], fond.inputs["Color"])
    scene.world = monde
    cuisson.SOLEIL = vers_le_soleil(hauteur, azimut)
    print(f"  panorama {pathlib.Path(chemin).name} : soleil à {hauteur:.1f}°, tourné de {math.degrees(rotation):.0f}°, ×{force:.3g} ;"
          f" ciel {au_sol_photo * force:.2f} au sol contre {irradiance * force * soleil.z:.2f} de soleil", flush=True)
    return irradiance * force


def en_repere_blender(point):
    x, y, z = point
    return Vector((x, -z, y))


def garder_la_visite(scene):
    gardes = {o for nom in (*COLLECTIONS, PAYS) if (c := bpy.data.collections.get(nom)) for o in c.all_objects}
    for o in scene.objects:
        if o.type == "LIGHT" or (o.type == "MESH" and o not in gardes):
            o.hide_render = True


def lampes_de_la_visite():
    reperes = json.loads((DOSSIER / "reperes.json").read_text(encoding="utf-8"))
    lueurs = reperes["lueurs"]
    return {"flammes": reperes["flammes"], "arche": reperes["arche"], "braises": reperes["braises"],
            "lueurs": lueurs["lishkat_hagazit"]["points"], **{salle: lueurs[salle]["points"] for salle in LAMPES_DE_SALLE}}


def poser_camera(scene, cadrage):
    donnees = bpy.data.cameras.new(cadrage["id"])
    donnees.lens = cadrage["focale"]
    donnees.sensor_width = 36
    donnees.sensor_fit = "HORIZONTAL"
    donnees.clip_start = 0.05
    camera = bpy.data.objects.new(cadrage["id"], donnees)
    camera.location = en_repere_blender(cadrage["position"])
    camera.rotation_euler = (en_repere_blender(cadrage["cible"]) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def enregistrer(scene, image, dossier, ident, exposition):
    reglages = scene.render.image_settings
    reglages.file_format, reglages.color_depth = "OPEN_EXR", "32"
    image.save_render(str(dossier / f"{ident}_cycles.exr"), scene=scene)
    scene.view_settings.exposure = math.log2(exposition)
    reglages.file_format, reglages.color_depth = "PNG", "8"
    image.save_render(str(dossier / f"{ident}_cycles.png"), scene=scene)


def rendre(scene, cadrage, dossier, exposition):
    poser_camera(scene, cadrage)
    bpy.ops.render.render()
    enregistrer(scene, bpy.data.images["Render Result"], dossier, cadrage["id"], exposition)


def reexposer(scene, cadrage, source, dossier, exposition):
    """La radiance déjà rendue dans `source`, passée à l'exposition que la visite prend maintenant."""
    image = bpy.data.images.load(str(source / f"{cadrage['id']}_cycles.exr"))
    enregistrer(scene, image, dossier, cadrage["id"], exposition)
    bpy.data.images.remove(image)


def preparer_le_rendu(scene, format_):
    # Les plans du film lient leur caméra aux marqueurs de la timeline : ils reprendraient scene.camera au rendu.
    scene.timeline_markers.clear()
    garder_la_visite(scene)
    preparer_cycles()
    scene.cycles.samples = int(option("--echantillons", ECHANTILLONS))
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = SEUIL_DE_BRUIT
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = format_
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    panorama, force_du_soleil = option("--ciel"), SOLEIL_FORCE
    if panorama:
        _, *azimut = (option("--soleil") or "").split(",")
        force_du_soleil = poser_le_panorama(scene, panorama, float(azimut[0]) if azimut else 110.0)
    else:
        poser_ciel(scene)
    poser_soleil(scene).data.energy = force_du_soleil
    poser_lampes(scene, lampes_de_la_visite())


def lab_de(png, bloc=8):
    """Lab D65 de l'image, moyenné par bloc de `bloc` pixels : les deux moteurs ne crénellent pas les mêmes arêtes."""
    image = bpy.data.images.load(str(png))
    image.colorspace_settings.name = "Non-Color"
    largeur, hauteur = image.size
    srgb = np.empty(largeur * hauteur * 4, dtype=np.float32)
    image.pixels.foreach_get(srgb)
    bpy.data.images.remove(image)
    # Blender range les lignes depuis le bas, les cadrages depuis le haut.
    srgb = srgb.reshape(hauteur, largeur, 4)[::-1][: hauteur // bloc * bloc, : largeur // bloc * bloc, :3]
    lineaire = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    lineaire = lineaire.reshape(hauteur // bloc, bloc, largeur // bloc, bloc, 3).mean(axis=(1, 3))
    xyz = lineaire @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def moyenne_lab(lab):
    return [round(float(v), 1) for v in lab.reshape(-1, 3).mean(axis=0)]


def ecart(visite, cycles):
    return {"visite": moyenne_lab(visite), "cycles": moyenne_lab(cycles),
            "delta_e": round(float(np.linalg.norm(visite - cycles, axis=-1).mean()), 1)}


def comparer(dossier, cadrage):
    """L'écart sur toute l'image, et sur chaque zone du cadrage (fractions x0, y0, x1, y1 de l'image, y vers le bas) :
    une matière qui se rapproche ne doit pas en cacher une autre qui s'éloigne."""
    ident = cadrage["id"]
    visite, cycles = lab_de(dossier / f"{ident}.png"), lab_de(dossier / f"{ident}_cycles.png")
    h, l = visite.shape[:2]
    zones = {nom: (slice(round(y0 * h), round(y1 * h)), slice(round(x0 * l), round(x1 * l)))
             for nom, (x0, y0, x1, y1) in cadrage.get("zones", {}).items()}
    return ecart(visite, cycles) | ({"zones": {nom: ecart(visite[z], cycles[z]) for nom, z in zones.items()}} if zones else {})


def ecrire_la_planche(dossier, ecarts):
    lignes = "".join(
        f"<tr><th>{ident}<br><small>ΔE {e['delta_e']}<br>L a b visite {e['visite']}<br>L a b Cycles {e['cycles']}</small></th>"
        f"<td><img src='{ident}.png'></td><td><img src='{ident}_cycles.png'></td></tr>"
        for ident, e in ecarts.items())
    (dossier / "comparaison.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Visite ↔ Cycles</title><style>"
        "body{margin:0;padding:12px;background:#0d0c0b;color:#e8e0d0;font:13px Georgia,serif}"
        "table{border-spacing:8px}th{text-align:left;vertical-align:top;width:14em;font-weight:normal}img{width:100%;display:block}"
        "</style><table><tr><th></th><th>visite</th><th>Cycles</th></tr>" + lignes + "</table>", encoding="utf-8")


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not arguments or arguments[0].startswith("--"):
        raise SystemExit("usage : … -P modele/beit_hamikdash_reference.py -- <dossier du banc> [--seulement id,id] [--echantillons n | --depuis <dossier rendu>]")
    dossier = pathlib.Path(arguments[0]).resolve()
    dossier.mkdir(parents=True, exist_ok=True)
    seulement = option("--seulement")
    banc = json.loads((MODELE / "cadrages.json").read_text(encoding="utf-8"))
    choisis = [c for c in banc["cadrages"] if c.get("cycles") and (seulement is None or c["id"] in seulement.split(","))]
    if any(c.get("moment", "jour") != "jour" for c in choisis):
        raise SystemExit("la référence ne connaît que le jour : le ciel et le soleil de la cuisson")
    mesures = dossier / "mesures.json"
    expositions = {r["id"]: r["exposition"] for r in json.loads(mesures.read_text())["cadrages"]} if mesures.exists() else {}

    source = option("--depuis")
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.look = "None"
    if option("--soleil") and not option("--ciel"):
        poser_l_heure(option("--soleil"))
    if source is None:
        preparer_le_rendu(scene, banc["format"])
    for cadrage in choisis:
        exposition = expositions.get(cadrage["id"], EXPOSITION_PAR_DEFAUT)
        if source is None:
            rendre(scene, cadrage, dossier, exposition)
        else:
            reexposer(scene, cadrage, pathlib.Path(source).resolve(), dossier, exposition)
        print(f"  {cadrage['id']:20s} exposition {exposition}{'' if cadrage['id'] in expositions else ' (sans banc)'}", flush=True)
    ecarts = {c["id"]: comparer(dossier, c) for c in banc["cadrages"]
              if (dossier / f"{c['id']}.png").exists() and (dossier / f"{c['id']}_cycles.png").exists()}
    if ecarts:
        (dossier / "comparaison.json").write_text(json.dumps(ecarts, ensure_ascii=False, indent=2), encoding="utf-8")
        ecrire_la_planche(dossier, ecarts)
        for ident, e in ecarts.items():
            print(f"  {ident:20s} ΔE {e['delta_e']:5.1f}   L a b visite {e['visite']}   Cycles {e['cycles']}", flush=True)
            for nom, z in e.get("zones", {}).items():
                print(f"    {nom:18s} ΔE {z['delta_e']:5.1f}   L a b visite {z['visite']}   Cycles {z['cycles']}", flush=True)


if __name__ == "__main__":
    main()
