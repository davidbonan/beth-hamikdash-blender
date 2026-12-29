import math
from typing import NamedTuple

import bpy
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA
from blockout.primitives.parametres import Z_AZ, Z_MAARAKHA

from .maillage import Maillage
from .habillage import lier, materiau_de, porter
from .ustensiles import ECART_DES_ROULEAUX, PRISE_DU_SEFER, RAYON_DU_BOIS, sefer, tabouret


# `repere` : place au repos de l'objet, en repère d'armature.
def tenir(h, nom, construire, os_, repere):
    mm = Maillage()
    construire(mm, repere)
    return lier(h, mm, f"{h.nom}_{nom}", materiau_de(mm), os_)


def repere_vers(origine, z, x):
    z = z.normalized()
    x = (x - z * x.dot(z)).normalized()
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = origine
    return m


IMAGES = 15
BAS = Vector((0.0, 0.0, -1.0))


# `z_haut` : au-dessus du plus haut sol du trajet, sous tout toit.
def _rayon_sol(x, y, z_haut):
    scene = bpy.context.scene
    touche, lieu, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, z_haut + 1.5)), BAS,
                                      distance=8.0)
    return lieu.z if touche else z_haut


def placement(x, y, z, direction, sol_local):
    return Matrix.Translation((x, y, z - sol_local)) @ Matrix.Rotation(math.atan2(direction.x, -direction.y), 4, "Z")


def cap_vers(cap):
    return Vector((math.cos(math.radians(cap)), math.sin(math.radians(cap))))


BATTEMENT = 60.0 / 72.0
MESURES = 16


# Ce que touche une main, en repère d'armature : le point sous le creux de la paume, où elle regarde, où vont les doigts.
class Contact(NamedTuple):
    point: Vector
    paume: Vector
    doigts: Vector


# Du poignet au creux de la paume, le long de la main puis dans son épaisseur ; de ce creux au bout des doigts.
CREUX, CHAIR_DE_LA_PAUME = 0.085, 0.020
# L'os suit le majeur : la paume s'étend plus du côté du petit doigt.
VERS_LE_PETIT_DOIGT = {"l": -0.022, "r": 0.022}
BOUT_DES_DOIGTS = 0.090
PRONATION = 0.5


# C'est la paume qui touche, non le poignet : `contact` est un Contact, ou le rend selon `poses`.
def poser_la_paume(a, cote, contact, pole=None):
    main, coude = f"hand_{cote}", f"lowerarm_{cote}"
    repos = a.sq.repos[main].to_3x3()
    locale = G.repere_de_la_main(a.jointure[cote], a.paume[cote]).transposed() @ repos
    paume_au_repos = repos.inverted() @ a.paume[cote]

    def rotation(poses):
        voulu = G.lire(contact, poses)
        return G.repere_de_la_main(voulu.doigts, voulu.paume)

    def poignet(poses):
        return G.lire(contact, poses).point - rotation(poses) @ Vector((CREUX, CHAIR_DE_LA_PAUME, VERS_LE_PETIT_DOIGT[cote]))

    def pronation(m, poses):
        neutre = (m @ a.sq.relatif[main]).to_3x3() @ paume_au_repos
        return G.rouler(m, neutre, G.lire(contact, poses).paume, PRONATION)

    def orienter(m, poses):
        sortie = (rotation(poses) @ locale).to_4x4()
        sortie.translation = m.translation
        return sortie
    return G.composer(G.bras(a, cote, poignet, pole or coude_ouvert(a, cote)), {coude: pronation, main: orienter})


COUDE_DEVANT_SOI = Vector((0.3, -0.2, -1.0))


def sur_les_yeux(h, a, corps):
    """La droite sur les yeux, la paume contre la pommette, les doigts en travers du front."""
    # La tête vient après les bras dans l'ossature : le bras ne la trouve que dans le corps déjà posé.
    poses = a.sq.resoudre(corps)[0]
    contact = Contact(a.au("head", Vector((-0.060, -0.172, h.z_tete - 0.115)))(poses), a.dans("head", poses, -G.DEVANT - G.GAUCHE * 0.15),
                      a.dans("head", poses, G.GAUCHE + G.HAUT * 0.6))
    return G.composer(corps, poser_la_paume(a, "r", contact, G.Coude(a, "r", COUDE_DEVANT_SOI)), G.doigts(a, "r", 0.12, 0.1))


BRAS_ET_MAIN = ("clavicle", "upperarm", "lowerarm", "hand", *(f"{doigt}_{k:02d}" for doigt in ("thumb", *G.DOIGTS) for k in (1, 2, 3)))


def lever_le_bras(a, repos, pose, cote, part):
    """Des règles `repos` à celles de `pose`, chaque articulation du bras `cote` faisant sa part du chemin : la main ne traverse rien."""
    de, vers = (a.sq.resoudre(regles)[1] for regles in (repos, pose))

    def tourner(nom):
        rotation = de[nom].to_quaternion().slerp(vers[nom].to_quaternion(), part).to_matrix().to_4x4()
        return lambda m, _: m @ rotation
    return {**repos, **{f"{os_}_{cote}": tourner(f"{os_}_{cote}") for os_ in BRAS_ET_MAIN}}


def du_bout_des_doigts(cible, paume, doigts):
    return Contact(cible - doigts.normalized() * BOUT_DES_DOIGTS, paume, doigts)


# `objet(poses)` rend son repère : z vers le haut, x vers la gauche. Un flanc à `rayon` de l'axe, à `hauteur` du pied.
def mains_autour(a, objet, rayon, hauteur):
    def flanc(s):
        def contact(poses):
            m = objet(poses)
            r = m.to_3x3()
            return Contact(m @ Vector((s * rayon, 0.0, hauteur)), r @ Vector((-s, 0.0, 0.45)), r @ Vector((-0.35 * s, -1.0, 0.1)))
        return contact
    return G.composer(poser_la_paume(a, "l", flanc(1.0)), poser_la_paume(a, "r", flanc(-1.0)), G.doigts(a, "l", 0.35), G.doigts(a, "r", 0.35))


# Le pied de la coupe dans le creux de la main, les doigts qui remontent autour.
def main_sous_la_coupe(a, cote, objet):
    def contact(poses):
        m = objet(poses)
        return Contact(m @ Vector((0.0, 0.0, 0.004)), m.to_3x3() @ G.HAUT, m.to_3x3() @ G.DEVANT)
    return G.composer(poser_la_paume(a, cote, contact), G.doigts(a, cote, 0.40, 0.35))


def devant_poitrine(h, avance, sous_epaule, ecart=0.0):
    return Vector((ecart, -avance, h.z_epaule - sous_epaule))


def repere_devant(h):
    return repere_vers(devant_poitrine(h, 0.32, 0.34), G.HAUT, G.GAUCHE)


# Devant l'épaule droite : « אֵין עֲבוֹדָה אֶלָּא בְּיָמִין » (Rambam Biat HaMikdash 5:18).
def repere_mizrak(h):
    return repere_vers(devant_poitrine(h, 0.42, 0.28, -0.12), G.HAUT, G.GAUCHE)


def _se_pencher(a, horloge, t):
    incline = 0.5 - 0.5 * horloge.onde(t, 8.0, 0.25)
    return G.composer(G.debout(a, horloge, t, 0.2, regard=0.05), G.buste(flexion=0.18 * incline), G.tete(flexion=0.20 * incline))


def zerika(h, a, horloge, t):
    return G.composer(_se_pencher(a, horloge, t), main_sous_la_coupe(a, "r", a.repere("spine_03", repere_mizrak(h))),
                      G.bras_ballant(a, "l"), G.doigts(a, "l", 0.35, 0.15))


def incliner_a_deux_mains(rayon, hauteur):
    return lambda h, a, horloge, t: G.composer(
        _se_pencher(a, horloge, t), mains_autour(a, a.repere("spine_03", repere_devant(h)), rayon, hauteur))


# Calé contre le ventre, la tête penchée en avant : tenu à bout de bras, il tendait les bras comme deux perches.
def repere_kinor(h, echelle):
    base = Vector((0.05, -0.17 - 0.04 * (echelle - 1.0), h.z_epaule - 0.46 * echelle))
    return repere_vers(base, Vector((0.12, -0.42, 1.0)), Vector((1.0, 0.0, -0.1)))


# La gauche tient le montant par-derrière, la droite pince les cordes devant, à mi-hauteur.
def jouer_kinor(h, a, horloge, t, echelle, retard):
    lyre = a.repere("spine_03", repere_kinor(h, echelle))
    b = (t / BATTEMENT - retard) % 1.0
    geste = G.lisse(b / 0.30) if b < 0.30 else 1.0 - G.lisse((b - 0.30) / 0.70)
    e = echelle
    return G.composer(G.debout(a, horloge, t, retard, regard=0.03), G.balancement(t, BATTEMENT, retard=retard),
                      G.tete(flexion=0.12),
                      G.bras(a, "l", lambda poses: lyre(poses) @ Vector((0.15 * e, 0.035, 0.30 * e))),
                      G.bras(a, "r", lambda poses: lyre(poses) @ Vector(((-0.04 + 0.10 * geste) * e, -0.07, 0.22 * e))),
                      G.paume(a, "l", lambda poses: a.dans("spine_03", poses, G.DEVANT - G.GAUCHE * 0.3)),
                      G.paume(a, "r", lambda poses: a.dans("spine_03", poses, G.HAUT * 0.3 + G.GAUCHE)),
                      G.doigts(a, "l", 0.45, 0.3), G.doigts(a, "r", 0.35 + 0.35 * geste, 0.4))


def repere_cymbale(h, cote):
    a = G.Acteur(h.squelette, h.sol)
    centre = a.poignet[cote] + a.jointure[cote] * 0.085 + a.paume[cote] * 0.03
    return repere_vers(centre, a.jointure[cote].cross(-a.paume[cote]), a.jointure[cote])


# « וְהִקִּישׁ בֶּן אַרְזָא בַּצֶּלְצָל, וְדִבְּרוּ הַלְוִיִּם בַּשִּׁיר » (Tamid 7:3).
def frapper(h, a, horloge, t, retard):
    q = ((t / BATTEMENT - retard) % 4.0) / 4.0
    ecart = 0.09 + 0.22 * (G.lisse(q / 0.25) if q < 0.8 else 1.0 - G.lisse((q - 0.8) / 0.2))
    centre = a.au("spine_03", devant_poitrine(h, 0.30, 0.10))
    return G.composer(G.debout(a, horloge, t, retard), G.balancement(t, BATTEMENT, 0.6, retard),
                      G.bras(a, "l", lambda poses: centre(poses) + G.GAUCHE * (ecart / 2)),
                      G.bras(a, "r", lambda poses: centre(poses) - G.GAUCHE * (ecart / 2)),
                      G.paume(a, "l", -G.GAUCHE), G.paume(a, "r", G.GAUCHE),
                      G.doigts(a, "l", 0.8, 0.5), G.doigts(a, "r", 0.8, 0.5))


def priere(h, a, horloge, t):
    va = 0.5 + 0.5 * horloge.onde(t, 1.3)
    mains = a.au("spine_03", devant_poitrine(h, 0.24, 0.30))
    return G.composer(G.pied(a, "l"), G.pied(a, "r"), G.respiration(horloge, t),
                      G.buste(flexion=0.10 + 0.16 * va), G.tete(flexion=0.12 + 0.10 * va),
                      G.bras(a, "l", lambda poses: mains(poses) + G.GAUCHE * 0.035),
                      G.bras(a, "r", lambda poses: mains(poses) - G.GAUCHE * 0.035),
                      G.doigts(a, "l", 0.55), G.doigts(a, "r", 0.55))


# La main droite posée sur le dos de la gauche, les deux paumes vers le ventre.
def mains_jointes(h, a, sous_hanche=0.02):
    mains = a.au("spine_03", Vector((0.0, -0.17, h.z_hanche - sous_hanche)))

    def sur_le_ventre(s, devant):
        return lambda poses: Contact(mains(poses) + G.GAUCHE * (0.02 * s) + G.DEVANT * devant, a.dans("spine_03", poses, -G.DEVANT),
                                   a.dans("spine_03", poses, Vector((-s, 0.0, -0.55))))
    return G.composer(poser_la_paume(a, "l", sur_le_ventre(1.0, 0.0)), poser_la_paume(a, "r", sur_le_ventre(-1.0, 0.045)),
                      G.doigts(a, "l", 0.25, 0.15), G.doigts(a, "r", 0.30, 0.2))


def ecouter(h, a, horloge, t):
    return G.composer(G.debout(a, horloge, t, 0.4, regard=0.04), G.tete(flexion=0.06 + 0.04 * horloge.onde(t, 2.4)),
                      mains_jointes(h, a))


PENTE_KEVESH = (Z_MAARAKHA - Z_AZ) / 30.0


# Tenu sans peau : `matrice(h, a, horloge, t, poses)` le place dans le repère de l'armature, image par image.
class Accessoire(NamedTuple):
    nom: str
    construire: object
    matrice: object


# Une boucle de tekia, terua, tekia (Soucca 5:4), en secondes.
TEKIA = 12.0


# Le coude part en dehors et vers le bas : le pôle par défaut, en arrière, pliait les bras levés à rebours.
def coude_ouvert(a, cote):
    return G.Coude(a, cote, Vector((0.6, 0.1, -1.0)))


# `corps` posé, chaque main `cote` ferme sa poigne sur un manche de `rayon` au point `voulus[cote]`, dans l'axe
# `directions[cote]`, le coude porté vers `poles[cote]` autant que le poignet le permet. Le bras vise le poignet,
# la main tient plus loin : trois passes y ramènent le manche.
def saisir(a, corps, rayon, voulus, directions, poles=None):
    poles = poles or {c: coude_ouvert(a, c) for c in voulus}

    def coudes_pour(cibles):
        return {c: G.coude_pour_manche(a, c, rayon, cibles[c], directions[c], poles[c]) for c in voulus}

    def tenir_a(cibles, coudes):
        regles = [corps]
        for c in voulus:
            regles += [G.bras(a, c, cibles[c], coudes[c]), G.aligner_prise(a, c, rayon, directions[c]), G.poigne(a, c, rayon)]
        return G.composer(*regles)

    cibles, coudes = dict(voulus), coudes_pour(voulus)
    for tour in range(4):
        poses = a.sq.resoudre(tenir_a(cibles, coudes))[0]
        cibles = {c: cibles[c] + voulus[c] - G.manche(a, c, rayon, poses)[0] for c in voulus}
        # Rechoisi à chaque tour, le coude renverrait le poing d'un côté puis de l'autre sans jamais le poser où on le veut.
        if tour == 0:
            coudes = coudes_pour(cibles)
    return tenir_a(cibles, coudes)


# Le manche passe dans le poing fermé, la tête du côté du pouce.
def dans_la_poigne(cote, rayon):
    def matrice(h, a, horloge, t, poses):
        centre, axe = G.manche(a, cote, rayon, poses)
        return repere_vers(centre, axe, a.dans(f"hand_{cote}", poses, a.jointure[cote]))
    return matrice


# Un point du Temple, en amot, dans le repère de l'armature d'une figure posée en `ou`, tournée vers `cap`, pieds à `sol`.
def vers_la_figure(ou, cap, point, sol):
    d = Vector(point) - Vector(ou)
    regard = cap_vers(cap)
    local = Matrix.Rotation(-math.atan2(regard.x, -regard.y), 3, "Z") @ Vector((d.x, d.y, 0.0))
    return Vector((local.x * AMA, local.y * AMA, d.z * AMA + sol))


# Assis sur un siège de `hauteur` m : le bassin recule et descend, les pieds restent posés, un peu avancés.
RECUL_ASSIS = 0.40
SOUS_LE_BASSIN = 0.09
# Plus le siège est bas, plus les jambes s'allongent devant, les pieds sur le talon : sinon les genoux montent et s'écartent.
ENTRE_LES_PIEDS, SIEGE_HAUT, PIEDS_EN_AVANT, SUR_LE_TALON = 0.34, 0.48, 1.0, 2.2


def assis(a, horloge, t, hauteur, graine=0.0):
    descente, phase = a.sol + hauteur + SOUS_LE_BASSIN - a.bassin.z, graine + a.humeur
    penche = G.tenu(horloge.onde(t, 14.0, phase))

    trop_bas = max(SIEGE_HAUT - hauteur, 0.0)

    def pied(cote, s):
        return G.pied(a, cote, Vector((s * ENTRE_LES_PIEDS / 2.0 - a.cheville[cote].x, -PIEDS_EN_AVANT * trop_bas - 0.10, 0.0)), tangage=SUR_LE_TALON * trop_bas)
    return G.composer(pied("l", 1.0), pied("r", -1.0),
                      G.bassin(Vector((0.0, RECUL_ASSIS, descente)), tangage=-0.08),
                      G.respiration(horloge, t, phase=phase), G.buste(flexion=0.10 + 0.02 * horloge.onde(t, 8.0, phase + 0.2), inclinaison=0.035 * penche),
                      G.tete(lacet=0.10 * G.tenu(horloge.onde(t, 10.0, phase + 0.6), 2.0), inclinaison=-0.02 * penche))


# Un peu en retrait et plus bas que ses cuisses : la robe assise retombe dessus au lieu de le laisser percer.
def poser_un_siege(h, hauteur):
    mm = Maillage()
    tabouret(mm, Vector((0.0, RECUL_ASSIS + 0.03, h.sol)), hauteur - 0.03, 0.40)
    return porter(h, mm, f"{h.nom}_kisse")


def mains_aux_genoux(a, corps):
    poses = a.sq.resoudre(corps)[0]
    sur_le_genou = {c: Contact(poses[f"calf_{c}"].translation + Vector((0.0, 0.08, 0.09)), -G.HAUT, G.DEVANT - G.HAUT * 0.2) for c in "lr"}
    return G.composer(poser_la_paume(a, "l", sur_le_genou["l"]), poser_la_paume(a, "r", sur_le_genou["r"]),
                      G.doigts(a, "l", 0.25), G.doigts(a, "r", 0.25))


# Le haut du rouleau s'éloigne du visage : la colonne regarde les yeux.
def repere_sefer(h):
    return repere_vers(devant_poitrine(h, 0.38, 0.24), Vector((0.0, -0.60, 1.0)), G.GAUCHE)


def repere_sefer_sur_les_genoux(h):
    return repere_vers(devant_poitrine(h, 0.48, 0.17), Vector((0.0, -1.10, 1.0)), G.GAUCHE)


# Chaque main ferme son poing sur un des deux bois, sous le rouleau ; la tête penchée sur la colonne.
def lire_le_sefer(h, a, corps, horloge, t):
    corps = G.composer(corps, G.tete(flexion=0.30 + 0.04 * horloge.onde(t, 3.1)))
    rouleau = a.repere("spine_03", h.sefer)(a.sq.resoudre(corps)[0])
    bois = {"l": Vector((ECART_DES_ROULEAUX / 2, 0.0, PRISE_DU_SEFER)), "r": Vector((-ECART_DES_ROULEAUX / 2, 0.0, PRISE_DU_SEFER))}
    haut = rouleau.col[2].to_3d()
    return saisir(a, corps, RAYON_DU_BOIS, {c: rouleau @ p for c, p in bois.items()}, {c: haut for c in bois})


def tenir_le_sefer(h, repere=repere_sefer):
    h.sefer = repere(h)
    tenir(h, "sefer", sefer, "spine_03", h.sefer)
    return h


def _regarder_ce_qu_il_tient(a, horloge, t):
    return G.composer(G.debout(a, horloge, t, 0.3, regard=0.10), G.tete(flexion=0.12))


def porter_a_deux_mains(rayon, hauteur):
    return lambda h, a, horloge, t: G.composer(
        _regarder_ce_qu_il_tient(a, horloge, t), mains_autour(a, a.repere("spine_03", repere_devant(h)), rayon, hauteur))
