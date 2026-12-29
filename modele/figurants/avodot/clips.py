"""Les avodot en clips : une ossature, un clip par cohen et par avoda, et chaque objet animé dans le monde."""
import math

import bpy

import beit_hamikdash_gestes as G

from ..du_decor import PieceDuDecor, repere_de_la_piece
from ..habillage import materiau_de, objet_du_maillage
from ..maillage import Maillage
from ..mise_en_scene import IMAGES

INVISIBLE = 1e-4
MEME_ARRET, VAUT_LE_DETOUR, UNE_MARCHE = 1.2, 2.5, 14.0   # m ; s de gestes ; s de marche vues d'un même point
SCENE_VIDE, EN_CHEMIN, EN_AVANCE = 1.5, 8.0, 1.5   # s
AUTOUR_DE_LUI = 5.0   # m
# Qui sert d'une avoda à l'autre garde son visage. « וְהַשֵּׁנִי… מְקַבֵּל אֶת דַּם הַתָּמִיד וְהוּא זוֹרְקוֹ », et celui du premier payis
# « מַכְנִיס מַחְתָּה מְלֵאָה אֵשׁ » (Rambam Temidin 4:5-6) ; l'après-midi, chacun reprend son avoda du matin (4:8).
VISAGES = 3
VISAGE_DE = {"toreme": 0, "zokhe_bamachta": 0, "shochet": 1, "mekabel": 2, "zorek": 2, "medashen_hamizbeach": 0, "medashen_hamenora": 1, "maktir": 2, "ohev": 1, "memouneh": 1}


def _en_piste(objet, nom, action):
    piste = objet.animation_data.nla_tracks.new()
    piste.name = nom
    piste.strips.new(nom, 0, action)
    objet.animation_data.action = None


def _clip_du_joueur(avoda, joueur, images):
    nom = f"{avoda.nom}/{joueur.nom}"
    rec = G.Enregistreur(joueur.h.rig, joueur.a.sq, nom)
    for f in range(images + 1):
        place, _, bases = joueur.en_scene(f / IMAGES)
        rec.image(f, bases, place)
    _en_piste(joueur.h.rig, nom, rec.ecrire())


def _echelles(chose, images):
    """Sa taille le long de x, y et z, image par image."""
    presente = [1.0 if chose.est_visible(f / IMAGES) else INVISIBLE for f in range(images + 1)]
    return presente, presente, [p * chose.allongement(f / IMAGES) for f, p in enumerate(presente)]


def _clip_de_la_chose(avoda, chose, images):
    nom = _nom_de(avoda, chose)
    mm = repere_de_la_piece(nom) if isinstance(chose.construire, PieceDuDecor) else chose.construire()
    objet = objet_du_maillage(mm, nom, materiau_de(mm)) if isinstance(mm, Maillage) else mm
    objet.name = nom
    bpy.context.scene.collection.objects.link(objet)
    G.Enregistreur.objet(objet, [chose.matrice_a(f / IMAGES) for f in range(images + 1)])
    action, echelles = objet.animation_data.action, _echelles(chose, images)
    if any(e != 1.0 for axe in echelles for e in axe):
        sac = action.layers[0].strips[0].channelbag(objet.animation_data.action_slot)
        for k in range(3):
            courbe = sac.fcurves.new("scale", index=k, group_name="Objet")
            courbe.keyframe_points.add(images + 1)
            courbe.keyframe_points.foreach_set("co", [v for f, e in enumerate(echelles[k]) for v in (f, e)])
            courbe.keyframe_points.foreach_set("interpolation", [0] * (images + 1))
            courbe.update()
    _en_piste(objet, avoda.nom, action)
    return objet


def _part_de(acte, debut, fin):
    return max(min(fin, acte.debut + acte.duree) - max(debut, acte.debut), 0.0)


def _arrets(joueur, debut, fin):
    """Là où il sert pendant l'étape, l'un après l'autre : [début, fin, place, durée des gestes, milieu du plus long]."""
    arrets = []
    for acte in joueur.actes:
        part = _part_de(acte, debut, fin)
        if not acte.est_un_geste or part <= 0.0:
            continue
        milieu = (max(debut, acte.debut) + min(fin, acte.debut + acte.duree)) / 2.0
        place = joueur.image(milieu)[0].translation
        if arrets and (arrets[-1]["place"] - place).length < MEME_ARRET:
            arret = arrets[-1]
            arret["fin"], arret["gestes"] = acte.debut + acte.duree, arret["gestes"] + part
            if part > arret["part"]:
                arret["part"], arret["milieu"] = part, milieu
        else:
            arrets.append({"place": place, "debut": max(debut, acte.debut), "fin": acte.debut + acte.duree, "gestes": part, "part": part, "milieu": milieu})
    return arrets


def _vue(joueur, debut, instant):
    """`rang` : celui que le regard accompagne, d'un arrêt à l'autre ; `voisins` : ceux qui se tiennent autour de lui, à ne pas regarder de dos."""
    place = joueur.image(instant)[0]
    face, ici = place.to_3x3() @ G.DEVANT, place.translation
    presents = [j.image(instant)[0].translation for j in joueur.avoda.joueurs if j is not joueur and j.parait_a <= instant and (j.se_retire_a is None or j.se_retire_a > instant)]
    voisins = [[round(la.x, 1), round(-la.y, 1)] for la in presents if (la - ici).length < AUTOUR_DE_LUI]
    return {"debut": round(debut, 2), "rang": joueur.avoda.joueurs.index(joueur), "place": [round(v, 2) for v in (ici.x, ici.z, -ici.y)], "cap": round(math.atan2(face.x, -face.y), 2),
            **({"voisins": voisins} if voisins else {})}


def _ou_l_on_regarde(joueurs, debut, fin):
    """Celui qui sert le plus pendant l'étape ; sorti avant qu'elle finisse, un de ceux qui restent prend sa suite."""
    qui = max(joueurs, key=lambda j: (sum(_part_de(a, debut, fin) for a in j.actes if a.est_un_geste), sum(_part_de(a, debut, fin) for a in j.actes)))
    sortie = fin if qui.se_retire_a is None else qui.se_retire_a
    if sortie > fin - SCENE_VIDE:
        return _vues_de(qui, debut, fin)
    restent = [j for j in qui.avoda.joueurs if j.parait_a < sortie + SCENE_VIDE and (j.se_retire_a is None or j.se_retire_a > sortie + SCENE_VIDE)]
    return _vues_de(qui, debut, sortie) + (_ou_l_on_regarde(restent, sortie, fin) if restent else [])


def _le_long_du_chemin(qui, debut, fin):
    combien = max(round((fin - debut) / UNE_MARCHE), 1)
    pas = (fin - debut) / combien
    return [_vue(qui, debut + k * pas, debut + (k + 0.5) * pas) for k in range(combien)]


def _vues_de(qui, debut, fin):
    """D'un arrêt à l'autre, et le long du chemin quand il est long."""
    arrets = _arrets(qui, debut, fin)
    if not arrets:
        return _le_long_du_chemin(qui, debut, fin)
    vues, depart = [], debut
    for arret in [a for a in arrets if a["gestes"] >= VAUT_LE_DETOUR] or [max(arrets, key=lambda a: a["gestes"])]:
        if arret["debut"] - max(depart, qui.parait_a) > EN_CHEMIN:
            vues += _le_long_du_chemin(qui, depart, arret["debut"] - EN_AVANCE)
            depart = arret["debut"] - EN_AVANCE
        vues.append(_vue(qui, depart, arret["milieu"]))
        depart = arret["fin"]
    return vues


def _visage_de(joueur, rang):
    return VISAGE_DE.get(joueur.nom, rang % VISAGES)


def _porteurs_de(avoda, chose):
    rangs = {joueur: rang for rang, joueur in enumerate(avoda.joueurs)}
    return [[round(debut, 2), rangs.get(joueur, -1)] for debut, joueur in chose.porteurs()]


def fiche_de(avoda):
    """Ce que la visite lit de cette avoda avant d'en faire descendre les clips."""
    etapes = sorted(avoda.etapes, key=lambda e: e.debut)
    return {"duree": round(round(avoda.duree * IMAGES) / IMAGES, 3), "joueurs": [j.nom for j in avoda.joueurs],
            "visages": [_visage_de(j, rang) for rang, j in enumerate(avoda.joueurs)],
            "presences": [[round(j.parait_a, 2), round(avoda.duree if j.se_retire_a is None else j.se_retire_a, 2)] for j in avoda.joueurs],
            "choses": [_nom_de(avoda, chose) for chose in avoda.choses], "porteurs": [_porteurs_de(avoda, chose) for chose in avoda.choses],
            "remplace": avoda.remplace, "pieces": {_nom_de(avoda, chose): chose.construire.fiche() for chose in avoda.choses if isinstance(chose.construire, PieceDuDecor)},
            **({"nerot": [[round(t, 2), rang, allumee] for t, rang, allumee in sorted(avoda.nerot)]} if avoda.nerot else {}),
            "etapes": [{"debut": round(e.debut, 2), **({"du_matin": True} if e.du_matin else {}), "source": dict(zip(("oeuvre", "ref"), e.source.rsplit(" ", 1))),
                        "texte": e.texte, "vues": _ou_l_on_regarde([e.acteur] if e.acteur else avoda.joueurs, e.debut, fin)}
                       for e, fin in zip(etapes, [*(e.debut for e in etapes[1:]), avoda.duree])]}


def _nom_de(avoda, chose):
    return f"{avoda.nom}_{chose.nom}"


def mettre_en_clips(avoda):
    """Les pistes de chaque cohen sur l'ossature commune ; rend les objets à exporter."""
    images = round(avoda.duree * IMAGES)
    for joueur in avoda.joueurs:
        _clip_du_joueur(avoda, joueur, images)
    return [_clip_de_la_chose(avoda, chose, images) for chose in avoda.choses]
