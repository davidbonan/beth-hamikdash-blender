"""Un figurant photographié dans son geste même, l'objet en main (beit_hamikdash_prendre_en_pose.py) : plis, prise et regard se tiennent.
Le squelette ne fait que le tenir en vie : le souffle, le poids d'une jambe à l'autre, la tête, la main qui pince ou les bras qui frappent."""
import json
import pathlib
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G

from .genere import armer
from .mise_en_scene import BATTEMENT, repere_vers, tenir
from .ustensiles import hatzotzra, mizrak, tziltzal

DOSSIER = pathlib.Path(__file__).resolve().parent / "poses"


class PrisEnPose(NamedTuple):
    nom: str
    rig: object
    squelette: object
    sol: float = 0.0
    # Ce que chaque avant-bras tourne, en radians, pour que les cymbales se touchent à plat.
    fermeture: dict = {}
    # Où se pose ce que la main ouverte porte.
    paume: Vector = None
    paume_gauche: Vector = None
    # Le poing fermé sur un manche, et vers où ce manche en sort.
    manche: tuple = None
    # Le bas du me'il, pan de devant puis pan de derrière.
    ourlet: tuple = ()


def _sommets(me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def _importer(pose):
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(DOSSIER / f"{pose}.glb"))
    nouveaux = [o for o in bpy.data.objects if o not in avant]
    maillages = [o for o in nouveaux if o.type == "MESH"]
    for o in maillages:
        _partager_les_cartes(o)
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in set(nouveaux) - set(maillages):
        bpy.data.objects.remove(o)
    return maillages


def _partager_les_cartes(objet):
    """Deux figurants d'une même pose lisent les mêmes cartes : la mémoire ne les porte qu'une fois."""
    for materiau in objet.data.materials:
        for noeud in materiau.node_tree.nodes:
            if noeud.type == "TEX_IMAGE" and noeud.image:
                noeud.image = bpy.data.images.get(noeud.image.name.partition(".")[0], noeud.image)


def _mettre_debout(corps, taille):
    """Du repère du volume à celui du figurant : à sa taille, l'entre-deux des pieds à l'origine."""
    co = _sommets(corps.data)
    bas, hauteur = co[:, 2].min(), np.ptp(co[:, 2])
    pieds = co[co[:, 2] < bas + 0.03 * hauteur]
    centre = (pieds.min(0) + pieds.max(0)) / 2
    echelle = taille / hauteur
    return Matrix.Scale(echelle, 4) @ Matrix.Translation((-centre[0], -centre[1], -bas)), echelle


# Les pieds ne portent rien : la visite y lit où poser l'ombre de contact, sous les mêmes noms que les autres figurants.
PARENT = {"buste": "racine", "tete": "buste", "main": "buste", "bras_l": "buste", "bras_r": "buste",
          "foot_l": "racine", "ball_l": "racine", "foot_r": "racine", "ball_r": "racine"}
# En mètres, autour de l'os de l'avant-bras : la manche suit jusqu'ici, et plus rien au-delà.
MANCHE, HORS_DE_LA_MANCHE = 0.07, 0.12
OUVERTURE_EN_PLUS = 0.25
GENOU_SOUS_LA_ROBE = 0.55
# De la cloche au bord, en mètres (ustensiles.tziltzal).
CREUX_DE_LA_CYMBALE = 0.022


def _suivre_la_pente(co, pente):
    """Sur le kevesh, un pied plus haut que l'autre : les jambes s'y font, sous la robe, et rien ne penche au-dessus du genou."""
    jambe = 1.0 - np.clip(co[:, 2] / GENOU_SOUS_LA_ROBE, 0.0, 1.0)
    vers_la_gauche, vers_l_avant = pente
    return co + np.outer(jambe * (co[:, 0] * vers_la_gauche - co[:, 1] * vers_l_avant), (0.0, 0.0, 1.0))


def _pieds(co):
    """Talon et avant de chaque pied, relevés sur ce que le corps pose au sol ; la poitrine regarde vers -y."""
    pose = co[co[:, 2] < 0.05]
    bouts = {}
    for cote, pied in (("l", pose[pose[:, 0] > 0]), ("r", pose[pose[:, 0] < 0])):
        for os_, part in (("foot", 85), ("ball", 25)):
            seuil = np.percentile(pied[:, 1], part)
            x = np.median(pied[np.abs(pied[:, 1] - seuil) < 0.02][:, 0])
            tete = Vector((x, seuil, 0.035))
            bouts[f"{os_}_{cote}"] = (tete, tete + Vector((0.0, 0.0, 0.03)))
    return bouts


def _squelette(nom, bouts):
    donnees = bpy.data.armatures.new(nom)
    rig = bpy.data.objects.new(nom, donnees)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for os_, (tete, queue) in bouts.items():
        os_edite = donnees.edit_bones.new(os_)
        os_edite.head, os_edite.tail = tete, queue
        if os_ in PARENT:
            os_edite.parent = donnees.edit_bones[PARENT[os_]]
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def _part_de_la_main(p, poignet, doigts):
    """Le bout des doigts, soudé au kinnor et à l'autre main, reste avec eux."""
    return 1.0 - G.lisse((p - (poignet + doigts) / 2).length / ((doigts - poignet).length / 2))


def _part_du_bras(p, coude, poignet):
    axe = poignet - coude
    le_long = (p - coude).dot(axe) / axe.length_squared
    if p.x * coude.x < 0.0:
        return 0.0
    a_cote = (p - coude - axe * min(max(le_long, 0.0), 1.0)).length
    dans_la_manche = 1.0 if le_long > 1.0 else 1.0 - G.lisse((a_cote - MANCHE) / (HORS_DE_LA_MANCHE - MANCHE))
    return G.lisse((le_long - 0.1) / 0.8) * dans_la_manche


# Les pieds et l'ourlet ne bougent pas : la robe se partage du genou à la hanche.
def _poids(co, taille, bouts, boule_de_la_tete):
    genou, hanche = 0.28 * taille, bouts["buste"][0]
    tete, rayon = boule_de_la_tete
    gestes = [(os_, _part_de_la_main if os_ == "main" else _part_du_bras) for os_ in bouts if os_ in ("main", "bras_l", "bras_r")]
    poids = []
    for p in map(Vector, co):
        buste = G.lisse((p.z - genou) / (hanche.z + 0.10 - genou))
        dans_la_tete = G.lisse((rayon + 0.03 - (p - tete).length) / 0.06)
        partage = {"racine": 1.0 - buste, "tete": buste * dans_la_tete}
        for os_, part in gestes:
            partage[os_] = buste * (1.0 - dans_la_tete) * part(p, *bouts[os_])
        partage["buste"] = 1.0 - sum(partage.values())
        poids.append({os_: w for os_, w in partage.items() if w > 1e-3})
    return poids


def _tenir_les_cymbales(h, cymbales, debout):
    """Chacune son bord à la place de celle que le générateur avait moulée, sa cloche dans la main ; rend ce que chaque
    avant-bras tourne pour qu'elles se touchent."""
    fermeture, centres, avance = {}, [], 0.0
    for cote, vers_l_autre in (("l", -1.0), ("r", 1.0)):
        normale = (debout.to_3x3() @ Vector(cymbales[cote]["normale"])).normalized()
        centre = debout @ Vector(cymbales[cote]["centre"])
        tenir(h, f"tziltzal_{cote}", tziltzal, f"bras_{cote}",
              repere_vers(centre + normale * CREUX_DE_LA_CYMBALE, G.HAUT.cross(normale), G.HAUT))
        angle = abs(normale.y / normale.x)
        fermeture[f"bras_{cote}"] = vers_l_autre * angle
        centres.append(centre)
        avance += angle * abs(centre.y - h.rig.data.bones[f"bras_{cote}"].head_local.y)
    part = min(1.0, (centres[0].x - centres[1].x) / avance)
    return {os_: part * angle for os_, angle in fermeture.items()}


def prendre_en_pose(nom, pose, pente=(0.0, 0.0)):
    reperes = json.loads((DOSSIER / f"{pose}.reperes.json").read_text())
    maillages = sorted(_importer(pose), key=lambda o: -len(o.data.vertices))
    debout, echelle = _mettre_debout(maillages[0], reperes["taille"])
    hanche, cou = (debout @ Vector(reperes[r]) for r in ("hanche", "cou"))
    bouts = {"racine": (Vector(), hanche), "buste": (hanche, cou), "tete": (cou, cou + Vector((0.0, 0.0, 0.22)))}
    if "poignet" in reperes:
        bouts["main"] = (debout @ Vector(reperes["poignet"]), debout @ Vector(reperes["doigts"]))
    for cote, (coude, poignet) in reperes.get("bras", {}).items():
        bouts[f"bras_{cote}"] = (debout @ Vector(coude), debout @ Vector(poignet))
    pieds = _pieds(_sommets(maillages[0].data) @ np.array(debout.to_3x3()).T + np.array(debout.translation))
    rig = _squelette(nom, bouts | pieds)
    h = PrisEnPose(nom, rig, G.Squelette(rig))
    centre_de_la_tete = debout @ Vector(reperes["tete"])
    for objet, partie in zip(maillages, ("corps", "cordes")):
        objet.data.transform(debout)
        objet.data.vertices.foreach_set("co", _suivre_la_pente(_sommets(objet.data), pente).ravel())
        objet.name = objet.data.name = f"{nom}_{partie}"
        for materiau in objet.data.materials:
            materiau.name = f"Figure_Pose_{objet.name}"
        co = _sommets(objet.data)
        armer(h, objet, [{"buste": 1.0}] * len(co) if partie == "cordes"
              else _poids(co, reperes["taille"], bouts, (centre_de_la_tete, reperes["rayon_de_la_tete"] * echelle)))
    if "mizrak" in reperes:
        tenir(h, "mizrak", mizrak, "buste", repere_vers(debout @ Vector(reperes["mizrak"]), G.HAUT, G.GAUCHE))
    if "hatzotzra" in reperes:
        levres, vers = (debout @ Vector(reperes["hatzotzra"][r]) for r in ("levres", "vers"))
        tenir(h, "hatzotzra", hatzotzra, "buste", repere_vers(levres, vers - levres, G.HAUT))
    if "paume" in reperes:
        h = h._replace(paume=debout @ Vector(reperes["paume"]))
    if "paume_gauche" in reperes:
        h = h._replace(paume_gauche=debout @ Vector(reperes["paume_gauche"]))
    if "manche" in reperes:
        prise, vers = (debout @ Vector(reperes["manche"][r]) for r in ("prise", "vers"))
        h = h._replace(manche=(prise, vers - prise))
    if "bas_du_meil" in reperes:
        h = h._replace(ourlet=tuple([debout @ Vector(p) for p in pan] for pan in reperes["bas_du_meil"]))
    if "cymbales" in reperes:
        h = h._replace(fermeture=_tenir_les_cymbales(h, reperes["cymbales"], debout))
    return h


def _tenir_en_vie(horloge, t):
    souffle = horloge.onde(t, 4.2)
    appui = horloge.onde(t, 6.7, 0.2)
    return {
        "buste": lambda m, poses: G.tourner(G.tourner(m, G.GAUCHE, 0.006 * souffle), G.DEVANT, 0.010 * appui),
        "tete": lambda m, poses: G.tourner(G.tourner(m, G.GAUCHE, 0.022 * horloge.onde(t, 2 * BATTEMENT) + 0.012 * souffle),
                                           G.HAUT, 0.035 * horloge.onde(t, 6.7)),
    }


def porter_en_pose(h, horloge, t):
    return h.squelette.resoudre(_tenir_en_vie(horloge, t))


# Les lèvres ne quittent pas l'embouchure : la tête et la trompette ne vont qu'avec le buste.
def sonner_en_pose(h, horloge, t):
    souffle = horloge.onde(t, 3.0)
    return h.squelette.resoudre({"buste": lambda m, poses: G.tourner(m, G.GAUCHE, 0.012 * souffle)})


# L'avant-bras va et vient de deux doigts devant la lampe.
def preparer_la_meche(h, horloge, t):
    va, monte = 0.05 * horloge.onde(t, 2.5), 0.035 * horloge.onde(t, 5.0, 0.3)
    return h.squelette.resoudre(_tenir_en_vie(horloge, t) | {
        "bras_r": lambda m, poses: G.tourner(G.tourner(m, G.HAUT, va), G.GAUCHE, monte)})


# « אַחַת לְמַעְלָה וְשֶׁבַע לְמַטָּה … כְּמַצְלִיף » (Yoma 5:3) : huit coups par boucle, le premier vers le haut.
def asperger_en_pose(h, horloge, t):
    periode = horloge.duree / 8
    coup, u = int(t // periode) % 8, (t % periode) / periode
    fouet = G.lisse((u - 0.40) / 0.15) * (1.0 - G.lisse((u - 0.70) / 0.25))
    return h.squelette.resoudre(_tenir_en_vie(horloge, t) | {
        "bras_r": lambda m, poses: G.tourner(m, G.GAUCHE, (-0.14 if coup == 0 else 0.10) * fouet)})


# « מִלְּמַטָּן לְמַעְלָן » (Rambam Avodat Yom HaKippourim 4:2) : le doigt monte le long de la corne.
def donner_sur_la_corne(h, horloge, t):
    return h.squelette.resoudre(_tenir_en_vie(horloge, t) | {
        "bras_r": lambda m, poses: G.tourner(m, G.GAUCHE, 0.06 + 0.06 * horloge.onde(t, 6.0))})


# Une mesure de la droite : (temps, force, corde de 0 en bas à 1 en haut). L'accent au premier, une croche au dernier.
NOTES = ((0.0, 1.0, 0.1), (1.0, 0.65, 0.6), (2.0, 0.85, 1.0), (3.0, 0.6, 0.6), (3.5, 0.75, 0.35))


# La main ouvre vite et revient lentement, et va d'une corde à l'autre en revenant. Ses doigts tiennent au kinnor : c'est le corps, qui l'emporte, qu'on voit jouer.
def pincer(h, horloge, t):
    b = t / BATTEMENT % 4.0
    k = max(i for i, (temps, _, _) in enumerate(NOTES) if temps <= b)
    (debut, force, corde), (_, _, suivante) = NOTES[k], NOTES[(k + 1) % len(NOTES)]
    u = (b - debut) / ((NOTES[k + 1][0] if k + 1 < len(NOTES) else 4.0) - debut)
    revient = G.lisse((u - 0.22) / 0.78)
    pince = force * (G.lisse(u / 0.22) - revient)
    hauteur = corde + (suivante - corde) * revient
    vivant, elan, mesure = _tenir_en_vie(horloge, t), 0.022 * horloge.onde(t, 4 * BATTEMENT), 0.035 * horloge.onde(t, 2 * BATTEMENT)
    return h.squelette.resoudre({
        "buste": lambda m, poses: G.tourner(vivant["buste"](m, poses), G.DEVANT, elan),
        "tete": lambda m, poses: G.tourner(vivant["tete"](m, poses), G.GAUCHE, mesure),
        "main": lambda m, poses: G.tourner(G.tourner(m, G.HAUT, 0.17 * pince - 0.05), G.DEVANT, 0.14 * (hauteur - 0.5))})


# Un des vingt et un postes des Léviim, aux portes de l'Azara (Middot 1:1) : le regard va d'un côté de la porte à l'autre.
def veiller(h, horloge, t):
    vivant = _tenir_en_vie(horloge, t)
    regard = 0.20 * horloge.onde(t, 12.0)
    return h.squelette.resoudre(vivant | {"tete": lambda m, poses: G.tourner(vivant["tete"](m, poses), G.HAUT, regard)})


# « וְרָאשֵׁיהֶן מִבֵּין רַגְלֵי הַלְוִיִּם » (Arakhin 2:6) : les enfants chantent à terre, sans instrument.
def chanter_en_pose(h, horloge, t):
    vivant = _tenir_en_vie(horloge, t)
    mesure, elan = 0.035 * horloge.onde(t, 2 * BATTEMENT), 0.02 * horloge.onde(t, 4 * BATTEMENT)
    return h.squelette.resoudre({
        "buste": lambda m, poses: G.tourner(vivant["buste"](m, poses), G.DEVANT, elan),
        "tete": lambda m, poses: G.tourner(vivant["tete"](m, poses), G.GAUCHE, mesure)})


# Le bras et la coupe ne font qu'un avec le buste, qui se penche vers l'autel et se relève, comme `incliner_la_coupe`.
def jeter_le_sang(h, horloge, t):
    vivant = _tenir_en_vie(horloge, t)
    incline = 0.5 - 0.5 * horloge.onde(t, 8.0, 0.25)
    return h.squelette.resoudre({
        "buste": lambda m, poses: G.tourner(vivant["buste"](m, poses), G.GAUCHE, 0.16 * incline),
        "tete": lambda m, poses: G.tourner(vivant["tete"](m, poses), G.GAUCHE, 0.08 * incline)})


# « וְהִקִּישׁ בֶּן אַרְזָא בַּצֶּלְצָל » (Tamid 7:3) : un coup toutes les quatre mesures, comme `frapper` ; au plus loin, un peu plus ouvert que la photo.
def frapper_en_pose(h, horloge, t):
    q = (t / BATTEMENT % 4.0) / 4.0
    ouvert = G.lisse(q / 0.25) if q < 0.8 else 1.0 - G.lisse((q - 0.8) / 0.2)
    ferme = 1.0 - (1.0 + OUVERTURE_EN_PLUS) * ouvert
    return h.squelette.resoudre(_tenir_en_vie(horloge, t) | {
        os_: (lambda m, poses, angle=angle: G.tourner(m, G.HAUT, angle * ferme)) for os_, angle in h.fermeture.items()})
