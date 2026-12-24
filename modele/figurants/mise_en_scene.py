import math
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA
from blockout.primitives.parametres import Z_AZ, Z_MAARAKHA

from .maillage import Maillage
from .habillage import HAUT_Z, lier, materiau_de, porter
from .ustensiles import ECART_DES_ROULEAUX, PRISE_DU_SEFER, RAYON_DU_BOIS, RAYON_DU_MANCHE, sefer, tabouret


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


# Relevé avant de poser les figures : un rayon tiré ensuite toucherait les corps.
class Terrain:
    def __init__(self, x0, x1, y0, y1, z_haut, pas=0.1):
        self.x0, self.y0, self.pas = x0, y0, pas
        nx, ny = int((x1 - x0) / pas) + 2, int((y1 - y0) / pas) + 2
        self.z = np.array([[_rayon_sol(x0 + i * pas, y0 + j * pas, z_haut) for j in range(ny)] for i in range(nx)])

    def __call__(self, x, y):
        u = min(max((x - self.x0) / self.pas, 0.0), self.z.shape[0] - 1.001)
        v = min(max((y - self.y0) / self.pas, 0.0), self.z.shape[1] - 1.001)
        i, j = int(u), int(v)
        fu, fv = u - i, v - j
        z = self.z
        return ((z[i, j] * (1 - fu) + z[i + 1, j] * fu) * (1 - fv) + (z[i, j + 1] * (1 - fu) + z[i + 1, j + 1] * fu) * fv)


# En amot : aller-retour de `a` à `b`, demi-tours de `rayon` aux deux bouts ; l'aller se fait à gauche de `a` → `b`, ou à droite avec `sens=-1`.
class Stade:
    def __init__(self, a, b, rayon, pas=0.04, sens=1):
        a, b, r = Vector(a) * AMA, Vector(b) * AMA, rayon * AMA
        d = (b - a).normalized()
        n = Vector((-d.y, d.x)) * sens
        droit = (b - a).length
        k, m = max(2, int(droit / pas)), max(8, int(math.pi * r / pas))
        points = [a + n * r + d * (droit * i / k) for i in range(k)]
        points += [b + n * (r * math.cos(math.pi * i / m)) + d * (r * math.sin(math.pi * i / m)) for i in range(m)]
        points += [b - n * r - d * (droit * i / k) for i in range(k)]
        points += [a - n * (r * math.cos(math.pi * i / m)) - d * (r * math.sin(math.pi * i / m)) for i in range(m)]
        self.points = points
        self.cumul = [0.0]
        for p, q in zip(points, points[1:] + points[:1]):
            self.cumul.append(self.cumul[-1] + (q - p).length)
        self.longueur = self.cumul[-1]

    def en(self, s):
        s %= self.longueur
        i = max(0, np.searchsorted(self.cumul, s, side="right") - 1)
        p, q = self.points[i], self.points[(i + 1) % len(self.points)]
        t = (s - self.cumul[i]) / max(self.cumul[i + 1] - self.cumul[i], 1e-9)
        return p.lerp(q, t)

    def direction(self, s):
        return (self.en(s + 0.25) - self.en(s - 0.25)).normalized()

    def bornes(self, marge):
        xs, ys = [p.x for p in self.points], [p.y for p in self.points]
        return min(xs) - marge, max(xs) + marge, min(ys) - marge, max(ys) + marge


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


# Le bassin du côté du pouce, ouvert vers le ciel quand la main a pris sa pose `poses`.
def repere_machta(a, poses):
    _, centre, axe = G.prise(a, "r", RAYON_DU_MANCHE)
    haut = a.sq.repos["hand_r"].to_3x3() @ (poses["hand_r"].to_3x3().inverted() @ HAUT_Z)
    return repere_vers(centre, axe, haut)


PENTE_KEVESH = (Z_MAARAKHA - Z_AZ) / 30.0


# Tenue par le jarret, l'épaule en bas.
RAYON_DU_JARRET, JARRET = 0.023, 0.38


# « אֶבֶן הָיְתָה לִפְנֵי הַמְּנוֹרָה וּבָהּ שָׁלֹשׁ מַעֲלוֹת שֶׁעָלֶיהָ הַכֹּהֵן עוֹמֵד וּמֵטִיב אֶת הַנֵּרוֹת » (Tamid 3:9) :
# debout sur la pierre, il se penche sur les lampes ; le kouz attend sur la deuxième marche.
def hatava(petila):
    def geste(h, a, horloge, t):
        va = 0.5 + 0.5 * horloge.onde(t, 2.5)
        au_dessus = petila(a.sol) + G.HAUT * (0.015 + 0.05 * va)
        return G.composer(G.debout(a, horloge, t, 0.6, regard=0.02), G.buste(flexion=0.20, torsion=0.08), G.tete(flexion=0.22),
                          G.bras_ballant(a, "l"), G.doigts(a, "l", 0.3),
                          poser_la_paume(a, "r", du_bout_des_doigts(au_dessus, -G.HAUT + G.GAUCHE * 0.4, G.DEVANT - G.HAUT * 0.5)),
                          G.doigts(a, "r", 0.35, 0.45))
    return geste


# Tenu sans peau : `matrice(h, a, horloge, t, poses)` le place dans le repère de l'armature, image par image.
class Accessoire(NamedTuple):
    nom: str
    construire: object
    matrice: object


# Une boucle de tekia, terua, tekia (Soucca 5:4), en secondes.
TEKIA = 12.0


# Le coude part en dehors et vers le bas : le pôle par défaut, en arrière, pliait les bras levés à rebours.
def coude_ouvert(a, cote):
    s = 1.0 if cote == "l" else -1.0
    return lambda poses: a.dans("spine_03", poses, Vector((s, 0.2, -0.6)))


# `corps` posé, chaque main `cote` ferme sa poigne sur un manche de `rayon` au point `voulus[cote]`, dans l'axe
# `directions[cote]`, le coude porté vers `poles[cote]` autant que le poignet le permet. Le bras vise le poignet,
# la main tient plus loin : trois passes y ramènent le manche.
def saisir(a, corps, rayon, voulus, directions, poles=None):
    poles = poles or {c: coude_ouvert(a, c) for c in voulus}

    def tenir_a(cibles):
        regles = [corps]
        for c in voulus:
            coude = G.coude_pour_manche(a, c, rayon, cibles[c], directions[c], poles[c])
            regles += [G.bras(a, c, cibles[c], coude), G.aligner_prise(a, c, rayon, directions[c]),
                       G.poigne(a, c, rayon)]
        return G.composer(*regles)

    cibles = dict(voulus)
    for _ in range(3):
        poses = a.sq.resoudre(tenir_a(cibles))[0]
        cibles = {c: cibles[c] + voulus[c] - G.manche(a, c, rayon, poses)[0] for c in voulus}
    return tenir_a(cibles)


# Le manche passe dans le poing fermé, la tête du côté du pouce.
def dans_la_poigne(cote, rayon):
    def matrice(h, a, horloge, t, poses):
        centre, axe = G.manche(a, cote, rayon, poses)
        return repere_vers(centre, axe, a.dans(f"hand_{cote}", poses, a.jointure[cote]))
    return matrice


def pas_de_marche(h, a, horloge, t, phase, foulee, sol):
    return G.composer(G.marche(a, phase, foulee, sol), G.respiration(horloge, t),
                      G.tete(lacet=0.08 * horloge.onde(t, 6.0)))


# Un point du Temple, en amot, dans le repère de l'armature d'une figure posée en `ou`, tournée vers `cap`, pieds à `sol`.
def vers_la_figure(ou, cap, point, sol):
    d = Vector(point) - Vector(ou)
    regard = cap_vers(cap)
    local = Matrix.Rotation(-math.atan2(regard.x, -regard.y), 3, "Z") @ Vector((d.x, d.y, 0.0))
    return Vector((local.x * AMA, local.y * AMA, d.z * AMA + sol))


# Assis sur un siège de `hauteur` m : le bassin recule et descend, les pieds restent posés, un peu avancés.
RECUL_ASSIS = 0.40
SOUS_LE_BASSIN = 0.09


def assis(a, horloge, t, hauteur, graine=0.0):
    descente = a.sol + hauteur + SOUS_LE_BASSIN - a.bassin.z
    return G.composer(G.pied(a, "l", G.DEVANT * 0.10), G.pied(a, "r", G.DEVANT * 0.10),
                      G.bassin(Vector((0.0, RECUL_ASSIS, descente)), tangage=-0.08),
                      G.respiration(horloge, t, phase=graine), G.buste(flexion=0.10))


# Un peu en retrait et plus bas que ses cuisses : la robe assise retombe dessus au lieu de le laisser percer.
def poser_un_siege(h, hauteur):
    mm = Maillage()
    tabouret(mm, Vector((0.0, RECUL_ASSIS + 0.09, h.sol)), hauteur - 0.05, 0.34)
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
    return repere_vers(devant_poitrine(h, 0.40, 0.17), Vector((0.0, -1.10, 1.0)), G.GAUCHE)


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
