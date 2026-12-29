"""Les gestes de la ketoret, de la bénédiction et du nissoukh : paumes pleines, mains levées, trompette, soudar."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G

from .gestes_de_service import (_deux_mains, _du_repos_vers, aller_retour, bras_libre, charge_devant, dans_chaque_main, montee, poing_en_marche,
                                se_baisser_vers, tenir_le_manche_vers, un_pas_du_pied_gauche, une_main)
from .kelim import LONGUEUR_DE_LA_PRISE, RAYON_DE_LA_TROMPETTE
from .mise_en_scene import coude_ouvert, lever_le_bras, repere_vers, saisir


def paumes_ouvertes(j, regles, t):
    """« בְּחָפְנָיו » : les deux paumes en coupe, devant soi."""
    centre = j.a.au("spine_03", charge_devant(j) + Vector((0.0, -0.04, 0.06)))(j.a.sq.resoudre(regles)[0])
    return _en_coupe(j, regles, centre)


def _en_coupe(j, corps, centre, part=1.0):
    corps = _deux_mains(j, corps, centre, 0.035, part)
    return G.composer(corps, *(G.paume(j.a, c, G.HAUT - G.GAUCHE * (0.35 * s)) for c, s in (("l", 1.0), ("r", -1.0))),
                      G.doigts(j.a, "l", 0.45), G.doigts(j.a, "r", 0.45))


def au_creux_des_paumes(j, t, poses):
    gauche, droite = (poses[f"hand_{c}"].translation + j.a.dans(f"hand_{c}", poses, j.a.jointure[c]) * 0.09 for c in "lr")
    return repere_vers((gauche + droite) / 2 + G.HAUT * 0.02, G.HAUT, G.GAUCHE)


def faire_fumer(braises):
    """« שֶׁמָּא תַתְחִיל לְפָנֶיךָ, שֶׁלֹּא תִכָּוֶה » (Tamid 6:3) : il commence au loin et revient vers lui."""
    def geste(j, u, t):
        part, revient = aller_retour(u, 0.22, 0.86), montee(u, 0.30, 0.78)
        loin, pres = (j.dans_son_repere(braises, t) + Vector((0.0, d, 0.16)) for d in (-0.10, 0.13))
        egrene = G.GAUCHE * (0.05 * math.sin(2.0 * math.pi * 5.0 * u))
        corps = se_baisser_vers(j, t, {"l": loin, "r": loin}, part * (1.0 - 0.4 * revient))
        poitrine = j.a.au("spine_03", charge_devant(j) + Vector((0.0, -0.04, 0.06)))(j.a.sq.resoudre(corps)[0])
        return _en_coupe(j, corps, poitrine.lerp(loin.lerp(pres, revient) + egrene, part), 1.0 - montee(u, 0.90, 1.0))
    return geste


def egaliser(rayon, ou):
    """« וְרִדְּדָן בְּשׁוּלֵי הַמַּחְתָּה » (Tamid 6:2) : le dessous de la pelle tourne sur les braises."""
    def geste(j, u, t):
        part, tour = aller_retour(u, 0.24, 0.76), 2.0 * math.pi * 3.0 * u
        poing = poing_en_marche(j).lerp(j.dans_son_repere(ou, t) + Vector((0.06 * math.cos(tour), 0.05 * math.sin(tour), 0.03)), part)
        return tenir_le_manche_vers(j, se_baisser_vers(j, t, {"r": poing}, part), rayon, poing, G.DEVANT)
    return geste


def lever_les_mains(j, u, t):
    """« וּבַמִּקְדָּשׁ עַל גַּבֵּי רָאשֵׁיהֶן » (Tamid 7:2) : plus haut que la tête, les paumes vers le peuple."""
    a, part = j.a, aller_retour(u, 0.14, 0.88)
    corps = G.composer(G.debout(a, j.avoda.horloge, t, regard=0.0), G.tete(flexion=0.12 * part))
    for cote, s in (("l", 1.0), ("r", -1.0)):
        haut = Vector((0.17 * s, -0.17, j.h.z_tete + 0.05 + 0.01 * j.avoda.horloge.onde(t, 5.3)))
        cible = _du_repos_vers(a, a.poignet[cote] + G.GAUCHE * (0.03 * s), haut, part)
        corps = G.composer(corps, G.bras(a, cote, cible, coude_ouvert(a, cote)), G.paume(a, cote, (G.DEVANT - G.HAUT * 0.3).lerp(-G.GAUCHE * s, 1.0 - part)),
                           G.doigts(a, cote, 0.3 - 0.26 * part, 0.05))
    return corps


def _bouche(j):
    return Vector((0.0, -0.125, j.h.z_tete - 0.175))


# L'embouchure en haut, le pavillon vers le sol et un peu en avant : du pouce aux lèvres, le poignet n'a rien à retourner.
TROMPETTE_AU_REPOS = Vector((0.0, 0.35, 0.95))


def sonner(sons):
    """`sons` : les durées, en secondes, tekia tenue ou teroua brisée ; la trompette aux lèvres d'un bout à l'autre."""
    total = sum(duree for _, duree in sons)

    def geste(j, u, t):
        part, passe = aller_retour(u, 0.10, 0.90), (u - 0.10) / 0.80 * total
        son = next((nom for k, (nom, d) in enumerate(sons) if passe < sum(x for _, x in sons[:k + 1])), None)
        tremble = 0.006 * math.sin(2.0 * math.pi * 6.0 * t) if son == "teroua" else 0.0
        corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.buste(flexion=-0.07 * part), G.tete(flexion=-0.08 * part))
        poses = j.a.sq.resoudre(corps)[0]
        axe = j.a.dans("head", poses, Vector((0.0, -1.0, 0.10))).normalized()
        levres = j.a.au("head", _bouche(j))(poses)
        droite = j.a.au("spine_03", poing_en_marche(j))(poses).lerp(levres + axe * (LONGUEUR_DE_LA_PRISE + tremble), part)
        une_seule = saisir(j.a, G.composer(corps, bras_libre(j, "l")), RAYON_DE_LA_TROMPETTE, {"r": droite}, {"r": TROMPETTE_AU_REPOS.lerp(-axe, part)})
        les_deux = saisir(j.a, corps, RAYON_DE_LA_TROMPETTE, {"l": levres + axe * 0.12}, {"l": -axe})
        return lever_le_bras(j.a, une_seule, les_deux, "l", part)
    return geste


def agiter(coups):
    """« וְהֵנִיף הַסְּגָן בַּסּוּדָרִין » (Tamid 7:3)."""
    def geste(j, u, t):
        part = aller_retour(u, 0.12, 0.90)
        corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), bras_libre(j, "l"))
        poses = j.a.sq.resoudre(corps)[0]
        balance = math.sin(2.0 * math.pi * coups * u)
        haut = Vector((-0.30 + 0.24 * balance, -0.30, j.h.z_tete + 0.12 - 0.05 * abs(balance)))
        return une_main(j, corps, "r", dans_chaque_main(j, "r", poses).lerp(haut, part))
    return geste


def soudar_au_vent(debut, duree, coups):
    """Le linge suit la main d'un quart de temps en retard."""
    from .gestes_de_service import paume_a

    def repere(j, t, poses):
        u = (t - debut) / duree
        part = aller_retour(min(max(u, 0.0), 1.0), 0.12, 0.90)
        return Matrix.Translation(paume_a(j, "r", poses)) @ Matrix.Rotation(0.75 * part * math.sin(2.0 * math.pi * (coups * u - 0.18)), 4, "Y")
    return repere


def lancer_un_manche(rayon):
    """Le bras en arrière, puis vers l'avant ; l'outil part à mi-geste."""
    def geste(j, u, t):
        arme, lance, revient = montee(u, 0.0, 0.34), montee(u, 0.36, 0.52), montee(u, 0.62, 1.0)
        corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), un_pas_du_pied_gauche(j, u, 0.22, (0.10, 0.32), (0.66, 0.88)),
                           G.buste(flexion=0.18 * arme * (1.0 - revient), torsion=(-0.45 * arme + 0.65 * lance) * (1.0 - revient)))
        poses = j.a.sq.resoudre(corps)[0]
        ou = lambda p: j.a.au("spine_03", p)(poses)
        repos = ou(poing_en_marche(j))
        poing = repos.lerp(ou(Vector((-0.34, 0.16, j.h.z_epaule - 0.50))), arme).lerp(ou(Vector((-0.20, -0.52, j.h.z_epaule - 0.10))), lance).lerp(repos, revient)
        direction = G.DEVANT.lerp(Vector((0.0, -0.5, -0.85)), arme).lerp(Vector((0.0, -0.9, 0.45)), lance).lerp(G.DEVANT, revient)
        return G.composer(tenir_le_manche_vers(j, corps, rayon, poing, direction.normalized()), G.lacher(j.a, "r", rayon, montee(u, 0.45, 0.53)))
    return geste
