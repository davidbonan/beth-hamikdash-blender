"""Les gestes dont les avodot sont faites : se baisser, prendre un manche, puiser, verser, porter. Chacun rend les règles du corps entier."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G

from .posture import CREUX_DE_LA_MAIN, Posture, flexion_pour, posture_pour, se_mettre
from .shechita import RAYON_DU_MANCHE_DE_SAKIN
from .mise_en_scene import coude_ouvert, dans_la_poigne, lever_le_bras, main_sous_la_coupe, repere_vers, saisir, sur_les_yeux


def montee(u, debut, fin):
    return G.lisse((u - debut) / (fin - debut))


def aller_retour(u, aller, retour):
    """0 au repos, 1 entre `aller` et `retour`, 0 à la fin."""
    return montee(u, 0.0, aller) * (1.0 - montee(u, retour, 1.0))


def se_baisser(j, t, posture):
    return G.composer(G.respiration(j.avoda.horloge, t), se_mettre(j.a, posture))


def se_baisser_vers(j, t, paumes, part):
    return se_baisser(j, t, posture_pour(j.a, paumes.items()).a(part))


def se_baisser_sur(j, t, trajet, part):
    """Assez pour que la droite aille d'un bout à l'autre de `trajet` sans que le dos suive chaque coup."""
    return se_baisser(j, t, posture_pour(j.a, [("r", bout) for bout in trajet]).a(part))


def bras_libre(j, cote):
    """Il pend ; accroupi, la main est sur le genou."""
    s = 1.0 if cote == "l" else -1.0
    chemin = _du_repos_vers(j.a, j.a.poignet[cote] + G.GAUCHE * (0.03 * s), G.HAUT, 0.0)
    return G.composer(G.bras(j.a, cote, chemin, coude_ouvert(j.a, cote)), G.paume(j.a, cote, -G.HAUT, lambda poses: G.accroupi(j.a, poses[f"thigh_{cote}"].translation)),
                      G.doigts(j.a, cote))


def main_au_genou(a, cote, poses):
    """Tout accroupi, l'épaule au ras du genou, elle va à terre devant lui."""
    epaule, genou = poses["spine_03"] @ a.sq.repos["spine_03"].inverted() @ a.epaule[cote], poses[f"calf_{cote}"].translation
    a_terre = Vector((epaule.x, epaule.y - 0.30, a.sol + 0.12))
    return (genou + G.DEVANT * 0.08 + G.HAUT * 0.12).lerp(a_terre, G.lisse((0.62 - epaule.z + a.sol) / 0.16))


def poing_en_marche(j):
    """Devant la hanche droite, le manche vers l'avant : « אֵין עֲבוֹדָה אֶלָּא בְּיָמִין » (Rambam Biat HaMikdash 5:18)."""
    return Vector((-0.20, -0.30, j.h.z_epaule - 0.40))


def porter_un_manche(rayon, direction=G.DEVANT):
    def tenue(j, regles, t):
        poing = j.a.au("spine_03", poing_en_marche(j))(j.a.sq.resoudre(regles)[0])
        return saisir(j.a, regles, rayon, {"r": poing}, {"r": direction})
    return tenue


def tenir_le_manche_vers(j, corps, rayon, poing, direction):
    """Le poing droit en `poing`, le manche dans l'axe `direction`, en repère d'armature."""
    return saisir(j.a, G.composer(corps, bras_libre(j, "l")), rayon, {"r": poing}, {"r": direction}, {"r": coude_ouvert(j.a, "r")})


def repere_du_manche(rayon):
    """Où la main droite tient ce manche, pour `Chose.tenu` : l'outil tourne avec le poing."""
    prise = dans_la_poigne("r", rayon)
    return lambda j, t, poses: prise(j.h, j.a, None, 0.0, poses)


def repere_de_la_pelle(rayon, renversee=lambda t: 0.0):
    """La pelle reste d'aplomb, quoi que fasse le poing ; `renversee(t)`, en radians, la vide d'un tour de poignet."""
    def repere(j, t, poses):
        centre, axe = G.manche(j.a, "r", rayon, poses)
        return repere_vers(centre, axe, G.HAUT) @ Matrix.Rotation(renversee(t), 4, "Z")
    return repere


def prendre_un_manche(rayon, ou, vers, aller=0.45, retour=0.55):
    """`ou` et `vers`, dans le monde : la prise du manche posé, à terre ou sur une table, et le sens du manche. Le poser est le même geste."""
    def geste(j, u, t):
        part = aller_retour(u, aller, retour)
        en_main = j.dans_son_repere(ou, t)
        axe = (j.dans_son_repere(Vector(ou) + Vector(vers), t) - en_main).normalized()
        repos = poing_en_marche(j)
        return tenir_le_manche_vers(j, se_baisser_vers(j, t, {"r": en_main}, part), rayon, repos.lerp(en_main, part), G.DEVANT.lerp(axe, part))
    return geste


def puiser(rayon, ou, coups=2):
    """Écarter la braise de part et d'autre, puis plonger la pelle dessous et la relever pleine (Tamid 1:4)."""
    def geste(j, u, t):
        part = aller_retour(u, 0.18, 0.86)
        cible, repos = j.dans_son_repere(ou, t), poing_en_marche(j)
        balaie = 0.22 * montee(u, 0.18, 0.24) * (1.0 - montee(u, 0.55, 0.60)) * _balancier((u - 0.18) / 0.40 * coups)
        plonge = 0.16 * montee(u, 0.62, 0.72) * (1.0 - montee(u, 0.80, 0.90))
        poing = repos.lerp(cible + Vector((balaie, -plonge, 0.0)), part)
        pique = montee(u, 0.58, 0.66) * (1.0 - montee(u, 0.74, 0.82))
        direction = G.DEVANT + G.GAUCHE * (1.1 * balaie) - G.HAUT * (0.30 * part + 0.25 * pique)
        return tenir_le_manche_vers(j, se_baisser(j, t, Posture(0.80).a(part)), rayon, poing, direction.normalized())
    return geste


def _balancier(tours):
    return math.sin(2.0 * math.pi * tours)


def renverser(debut, duree):
    """Le tour de poignet de `verser_a_terre`, commencé à `debut` : la pelle se vide, puis se redresse."""
    def angle(t):
        u = (t - debut) / duree
        return math.radians(140.0) * montee(u, 0.45, 0.62) * (1.0 - montee(u, 0.76, 0.88))
    return angle


def verser_a_terre(rayon, ou):
    """La pelle au-dessus du tas, inclinée et secouée ; `renverser` donne le tour de poignet."""
    def geste(j, u, t):
        part = aller_retour(u, 0.40, 0.80)
        cible, repos = j.dans_son_repere(ou, t), poing_en_marche(j)
        penche = montee(u, 0.42, 0.62) * (1.0 - montee(u, 0.74, 0.88))
        secoue = 0.015 * penche * math.sin(2.0 * math.pi * u * 12.0)
        poing = repos.lerp(cible + G.HAUT * (0.06 + 0.08 * penche + secoue), part)
        return tenir_le_manche_vers(j, se_baisser(j, t, Posture(0.85).a(part)), rayon, poing, (G.DEVANT - G.HAUT * 0.45 * penche).normalized())
    return geste


def sanctifier(j, u, t):
    """« מַנִּיחַ יָדוֹ הַיְמָנִית עַל גַּבֵּי רַגְלוֹ הַיְמָנִית, וְיָדוֹ הַשְּׂמָאלִית עַל גַּבֵּי רַגְלוֹ הַשְּׂמָאלִית, וּמְקַדֵּשׁ » (Zeva'him 19b)."""
    a, part = j.a, aller_retour(u, 0.22, 0.85)
    frotte = 0.035 * part * math.sin(2.0 * math.pi * 7.0 * u)
    corps = se_baisser(j, t, Posture(1.0, 0.30).a(part))
    for cote, s in (("l", 1.0), ("r", -1.0)):
        sur_le_pied = a.balle[cote] + G.GAUCHE * (0.07 * s) + Vector((0.0, 0.07 + frotte, 0.075))
        repos = a.poignet[cote] + G.GAUCHE * (0.03 * s)
        corps = G.composer(corps, G.bras(a, cote, _du_repos_vers(a, repos, sur_le_pied, part), coude_ouvert(a, cote)), G.doigts(a, cote, 0.25))
    return corps


def contourner_les_cuisses(poses, main, par_ou, part):
    """La main qui vient ou repart ne traverse pas la cuisse : elle passe à côté, vers `par_ou`."""
    for jambe in "lr":
        hanche, genou = (poses[f"{os_}_{jambe}"].translation for os_ in ("thigh", "calf"))
        cuisse = genou - hanche
        axe = hanche + cuisse * min(max((main - hanche).dot(cuisse) / cuisse.length_squared, 0.0), 1.0)
        ecart = main - axe
        main = main + (ecart + par_ou * 0.06).normalized() * (max(G.HORS_DE_LA_CUISSE - ecart.length, 0.0) * part)
    return main


def _du_repos_vers(a, repos, cible, part):
    cote = "l" if repos.x > 0.0 else "r"
    epaule, dehors = a.au("spine_03", a.epaule[cote]), G.GAUCHE * (1.0 if cote == "l" else -1.0)
    # Un bras qui ne fait rien pend de l'épaule, quoi que fasse le buste ; il se lève en passant devant, coude un peu plié : tout droit, la main lui traversait l'épaule.
    pend, bras = repos - a.epaule[cote], PLEINE_PORTEE * (a.sq.longueur[f"upperarm_{cote}"] + a.sq.longueur[f"lowerarm_{cote}"])

    def poignet(poses):
        tendu, en_chemin = cible - epaule(poses), 4.0 * part * (1.0 - part)
        portee = pend.length + (min(tendu.length, bras) - pend.length) * part
        de, vers = pend.normalized(), tendu.normalized()
        tour = 1.0 - de.dot(vers)
        devant = a.dans("spine_03", poses, G.DEVANT) * (PASSE_DEVANT * tour * en_chemin)
        debout = epaule(poses) + (de.lerp(vers, part) + devant).normalized() * portee * (1.0 - PLI_EN_CHEMIN * tour * en_chemin)
        accroupi = main_au_genou(a, cote, poses).lerp(cible, part)
        libre = debout.lerp(accroupi, G.accroupi(a, poses[f"thigh_{cote}"].translation))
        return contourner_les_cuisses(poses, libre, dehors.lerp((cible - libre).normalized(), part), G.lisse((1.0 - part) / 0.25))
    return poignet


CHAIR = 0.03
PASSE_DEVANT, PLI_EN_CHEMIN, PLEINE_PORTEE = 0.35, 0.08, 0.99


def paume_a(j, cote, poses):
    main = poses[f"hand_{cote}"]
    return main.translation + j.a.dans(f"hand_{cote}", poses, j.a.jointure[cote]) * CREUX_DE_LA_MAIN + j.a.dans(f"hand_{cote}", poses, j.a.paume[cote]) * CHAIR


def entre_les_mains(j, t, poses):
    """Ce qu'il porte à deux mains : au milieu des paumes, son x de la droite vers la gauche."""
    gauche, droite = paume_a(j, "l", poses), paume_a(j, "r", poses)
    travers = gauche - droite
    return repere_vers((gauche + droite) / 2, G.HAUT, travers if travers.length > 1e-3 else G.GAUCHE)


def dans_la_main(cote):
    """Ce qui pend d'une seule main, d'aplomb, tourné comme celui qui le tient."""
    return lambda j, t, poses: repere_vers(paume_a(j, cote, poses), G.HAUT, j.a.dans("spine_03", poses, G.GAUCHE))


def charge_devant(j):
    return Vector((0.0, -0.34, j.h.z_epaule - 0.36))


def _paumes(centre, ecart):
    return {cote: centre + G.GAUCHE * ((ecart + CHAIR) * s) for cote, s in (("l", 1.0), ("r", -1.0))}


def _poignet(cote, paume):
    return _paumes(paume, 0.0)[cote] - G.DEVANT * CREUX_DE_LA_MAIN


def _deux_mains(j, corps, centre, ecart, part=1.0):
    """Les paumes de part et d'autre de `centre`, à `ecart` de lui ; à `part` 0 les bras pendent."""
    for cote, s in (("l", 1.0), ("r", -1.0)):
        corps = une_main(j, corps, cote, centre + G.GAUCHE * (ecart * s), part)
    return corps


def porter_devant(ecart):
    def tenue(j, regles, t):
        centre = j.a.au("spine_03", charge_devant(j))(j.a.sq.resoudre(regles)[0])
        return _deux_mains(j, regles, centre, ecart)
    return tenue


def prendre_a_deux_mains(ou, ecart):
    """Se baisser vers `ou`, dans le monde, saisir des deux mains, ramener contre soi."""
    def geste(j, u, t):
        va, revient = montee(u, 0.0, 0.45), montee(u, 0.55, 1.0)
        cible = j.dans_son_repere(ou, t)
        corps = se_baisser_vers(j, t, _paumes(cible, ecart), va * (1.0 - revient))
        devant = j.a.au("spine_03", charge_devant(j))(j.a.sq.resoudre(corps)[0])
        return _deux_mains(j, corps, cible.lerp(devant, revient), ecart, va)
    return geste


def poser_a_deux_mains(ou, ecart):
    """Le même chemin à rebours : les mains se vident à mi-geste."""
    prendre = prendre_a_deux_mains(ou, ecart)
    return lambda j, u, t: prendre(j, 1.0 - u, t)


COUPS_DE_PELLE, REPRISE = 5, 0.16   # m : de combien le fer revient avant de repousser


def coup_de_pelle(u):
    """Où en est le fer de `racler`, en coups depuis le premier, s'il pousse, et sa part du retour."""
    coup = min(max((u - 0.12) / 0.78, 0.0), 0.999) * COUPS_DE_PELLE
    fait, phase = divmod(coup, 1.0)
    return fait, G.lisse(min(phase / 0.60, 1.0)), max(phase - 0.60, 0.0) / 0.40


def racler(rayon, fer_au_bout, de, vers, ecart=0.24):
    """À deux mains sur le manche, le fer, à `fer_au_bout` de la prise, pousse la cendre de `de` à `vers` : chaque coup la reprend où le précédent l'a laissée."""
    def geste(j, u, t):
        part, (fait, pousse, revient) = aller_retour(u, 0.12, 0.90), coup_de_pelle(u)
        haut, repos = Vector((-0.10, -0.12, j.h.sol + 0.95)), poing_en_marche(j)
        pres, loin = (j.dans_son_repere(bout, t) for bout in (de, vers))
        long_ = (loin - pres).length
        derriere = REPRISE * (1.0 - pousse if revient == 0.0 else G.lisse(revient))
        fer = pres.lerp(loin, (fait + pousse) / COUPS_DE_PELLE - derriere / long_) + G.HAUT * (0.07 * math.sin(math.pi * revient))

        def posture_au(fer):
            la, dans_l_axe = prise_pour(fer)
            return posture_pour(j.a, [("r", la), ("l", la + dans_l_axe * ecart)])

        def prise_pour(fer):
            axe = (fer - haut).normalized()
            return fer - axe * fer_au_bout, axe
        prise, axe = prise_pour(fer)
        # Le corps avance avec la cendre ; il ne suit pas chaque coup.
        corps = se_baisser(j, t, posture_au(pres).vers(posture_au(loin), montee(u, 0.12, 0.90)).a(part))
        droite, direction = repos.lerp(prise, part), G.DEVANT.lerp(axe, part).normalized()
        pendante = j.a.au("spine_03", j.a.poignet["l"] + G.GAUCHE * 0.03)(j.a.sq.resoudre(corps)[0])
        return saisir(j.a, corps, rayon, {"r": droite, "l": pendante.lerp(droite + direction * ecart, part)}, {"r": direction, "l": direction})
    return geste


def une_main(j, corps, cote, centre, part=1.0, paume=None):
    """La paume contre ce qui est en `centre`, en repère d'armature, tournée vers `paume`, sinon vers l'autre main ; à `part` 0 le bras pend."""
    s = 1.0 if cote == "l" else -1.0
    paume = paume or G.HAUT * 0.5 - G.GAUCHE * s
    repos = j.a.poignet[cote] + G.GAUCHE * (0.03 * s)

    def vers(vise, part):
        return G.composer(corps, G.bras(j.a, cote, _du_repos_vers(j.a, repos, _poignet(cote, vise), part), coude_ouvert(j.a, cote)),
                          G.paume(j.a, cote, paume, part), G.doigts(j.a, cote, 0.35 + 0.2 * part, 0.3))
    if part < 1e-3:
        return vers(centre, 0.0)
    # Le creux de la main ne suit pas l'avant-bras au même angle partout : on corrige de ce qui manque.
    vise = centre
    for _ in range(2):
        vise = vise + centre - paume_a(j, cote, j.a.sq.resoudre(vers(vise, 1.0))[0])
    return vers(vise, part)


def dans_chaque_main(j, cote, poses):
    """Où la main garde ce qu'elle porte : devant soi, et au-dessus du genou s'il s'accroupit."""
    devant = j.a.au("spine_03", Vector((0.23 if cote == "l" else -0.23, -0.34, j.h.z_epaule - 0.42)))(poses)
    return devant.lerp(main_au_genou(j.a, cote, poses) + G.HAUT * 0.06, G.accroupi(j.a, poses[f"thigh_{cote}"].translation))


def porter_de(cotes):
    """Une charge dans chaque main de `cotes`, l'avant-bras devant soi."""
    def tenue(j, regles, t):
        poses = j.a.sq.resoudre(regles)[0]
        for cote in cotes:
            regles = une_main(j, regles, cote, dans_chaque_main(j, cote, poses))
        return regles
    return tenue


def prendre_de(cibles, deja=()):
    """`cibles` : la main → où elle prend, dans le monde. Se baisser, prendre, ramener devant soi ; `deja` : la main qui tient déjà sa part."""
    def geste(j, u, t):
        va, revient = montee(u, 0.0, 0.45), montee(u, 0.55, 1.0)
        locales = {cote: j.dans_son_repere(ou, t) for cote, ou in cibles.items()}
        corps = se_baisser_vers(j, t, locales, va * (1.0 - revient))
        poses = j.a.sq.resoudre(corps)[0]
        for cote, ou in locales.items():
            corps = une_main(j, corps, cote, ou.lerp(dans_chaque_main(j, cote, poses), revient), va)
        for cote in sorted(set("lr") - set(cibles)):
            corps = une_main(j, corps, cote, dans_chaque_main(j, cote, poses)) if cote in deja else G.composer(corps, bras_libre(j, cote))
        return corps
    return geste


def poser_de(cibles):
    prendre = prendre_de(cibles)
    return lambda j, u, t: prendre(j, 1.0 - u, t)


def un_pas_du_pied_gauche(j, u, longueur, aller, retour):
    """Il part devant puis revient, levé tant qu'il passe, le poids sur l'autre ; `aller` et `retour` sont des parts du geste."""
    va, revient = montee(u, *aller), montee(u, *retour)
    en_l_air = math.sin(math.pi * va) + math.sin(math.pi * revient)
    return G.composer(G.pied(j.a, "l", G.DEVANT * (longueur * va * (1.0 - revient)) + G.HAUT * (0.04 * en_l_air)), G.bassin(-G.GAUCHE * (0.03 * en_l_air)))


def jeter_devant(ecart):
    """À deux mains, de bas en haut et en avant ; la charge part à la moitié du geste."""
    def geste(j, u, t):
        arme, lance, revient = montee(u, 0.0, 0.35), montee(u, 0.36, 0.52), montee(u, 0.62, 1.0)
        corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), un_pas_du_pied_gauche(j, u, 0.18, (0.10, 0.32), (0.66, 0.88)),
                           G.bassin(Vector((0.0, 0.06 * arme - 0.14 * lance, -0.10 * arme + 0.06 * lance)) * (1.0 - revient)),
                           G.buste(flexion=(0.28 * arme - 0.12 * lance) * (1.0 - revient)))
        poitrine = j.a.au("spine_03", charge_devant(j))(j.a.sq.resoudre(corps)[0])
        centre = poitrine.lerp(Vector((0.0, -0.26, j.h.z_epaule - 0.62)), arme).lerp(Vector((0.0, -0.62, j.h.z_epaule - 0.16)), lance)
        return _deux_mains(j, corps, centre, ecart, 1.0 - revient)
    return geste


def se_prosterner(j, u, t):
    """« הִשְׁתַּחֲוָאָה זוֹ פִּשּׁוּט יָדַיִם וְרַגְלַיִם » (Megilla 22b) : à genoux, puis de tout son long, la face contre terre."""
    a, sol = j.a, j.h.sol
    genoux = montee(u, 0.0, 0.22) * (1.0 - montee(u, 0.80, 1.0))
    long_ = montee(u, 0.20, 0.42) * (1.0 - montee(u, 0.60, 0.82))
    pieds = G.composer(*(G.pied(a, c, G.HAUT * 0.01 * genoux, tangage=1.05 * genoux + 0.25 * long_, pivot="balle") for c in "lr"))
    cheville = a.sq.resoudre(pieds)[0]["foot_l"].translation
    # Allongé, la jambe est presque tendue : un genou qui aurait du jeu se dresserait.
    jambe = 0.985 * (a.sq.longueur["thigh_l"] + a.sq.longueur["calf_l"])
    debout, a_genoux, a_terre = a.bassin, Vector((0.0, 0.06, sol + 0.52)), Vector((0.0, cheville.y - jambe, sol + 0.13))
    bassin = debout.lerp(a_genoux, genoux).lerp(a_terre, long_)
    corps = G.composer(G.respiration(j.avoda.horloge, t), G.bassin(bassin - debout, tangage=0.30 * genoux + 1.24 * long_),
                       G.buste(flexion=0.25 * genoux - 0.22 * long_), G.tete(flexion=0.20 * genoux - 0.25 * long_), pieds)
    for cote, s in (("l", 1.0), ("r", -1.0)):
        etendu = Vector((0.20 * s, bassin.y - 0.94, sol + 0.05))
        appui = Vector((0.20 * s, bassin.y - 0.42, sol + 0.08 + 0.55 * (1.0 - long_)))
        chemin = _du_repos_vers(a, a.poignet[cote] + G.GAUCHE * (0.03 * s), appui.lerp(etendu, long_), max(genoux, long_))
        cible = lambda poses, s=s, chemin=chemin: contourner_les_cuisses(poses, chemin(poses), G.GAUCHE * s, 1.0)
        corps = G.composer(corps, G.bras(a, cote, cible, coude_ouvert(a, cote)), G.doigts(a, cote, 0.12))
    return corps


def sur_soi(j, coupe, part_gauche=1.0):
    """La droite sous le pied de la coupe, la gauche à son bord : « אֵין עֲבוֹדָה אֶלָּא בְּיָמִין »."""
    def poser(corps):
        corps = G.composer(corps, main_sous_la_coupe(j.a, "r", lambda poses: coupe))
        bord = coupe @ Vector((0.11, 0.0, 0.06))
        return une_main(j, corps, "l", bord, part_gauche)
    return poser


def coupe_portee(j, poses):
    return j.a.repere("spine_03", repere_vers(Vector((-0.06, -0.33, j.h.z_epaule - 0.34)), G.HAUT, G.GAUCHE))(poses)


def porter_la_coupe(j, regles, t):
    return sur_soi(j, d_aplomb(coupe_portee(j, j.a.sq.resoudre(regles)[0])))(regles)


def d_aplomb(repere):
    """Un vase plein ne penche pas avec le buste."""
    return repere_vers(repere.translation, G.HAUT, G.GAUCHE)


class JetDeSang:
    """La zerika : la coupe s'arme, part vers le mur, et se redresse. La main et la coupe lisent le même chemin."""
    PART = 0.50

    def __init__(self, debut, duree):
        self.debut, self.duree = debut, duree

    def coupe(self, j, t):
        u = (t - self.debut) / self.duree
        arme, lance, revient = montee(u, 0.0, 0.34), montee(u, 0.38, 0.54), montee(u, 0.64, 1.0)
        portee = Vector((-0.06, -0.33, j.h.z_epaule - 0.34))
        ou = portee.lerp(Vector((-0.24, -0.20, j.h.z_epaule - 0.50)), arme).lerp(Vector((-0.10, -0.60, j.h.z_epaule - 0.12)), lance).lerp(portee, revient)
        penche = (-0.15 * arme + 1.35 * lance) * (1.0 - revient)
        return Matrix.Translation(ou) @ Matrix.Rotation(penche, 4, "X")

    def geste(self, j, u, t):
        arme, lance, revient = montee(u, 0.0, 0.34), montee(u, 0.38, 0.54), montee(u, 0.64, 1.0)
        corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), un_pas_du_pied_gauche(j, u, 0.20, (0.10, 0.32), (0.66, 0.88)),
                           G.bassin(Vector((0.0, -0.10 * lance, -0.05 * arme)) * (1.0 - revient)),
                           G.buste(flexion=0.14 * lance * (1.0 - revient), torsion=(-0.35 * arme + 0.45 * lance) * (1.0 - revient)))
        return sur_soi(j, self.coupe(j, t), max(1.0 - arme, revient))(corps)

    def repere(self, j, t, poses):
        return self.coupe(j, t)


def verser(ou, debut, duree):
    """Le vase, d'une main au-dessus de `ou`, dans le monde, s'incline et se vide. Rend le geste, et la place du vase."""
    def coupe(j, t):
        u = (t - debut) / duree
        part, penche = aller_retour(u, 0.30, 0.80), montee(u, 0.32, 0.55) * (1.0 - montee(u, 0.74, 0.88))
        cible = j.dans_son_repere(ou, t) + Vector((0.0, 0.16, 0.20))
        portee = Vector((-0.06, -0.33, j.h.z_epaule - 0.34))
        return Matrix.Translation(portee.lerp(cible, part)) @ Matrix.Rotation(1.35 * penche, 4, "X")

    def geste(j, u, t):
        cible = j.dans_son_repere(ou, t) + Vector((0.0, 0.16, 0.20))
        part = aller_retour(u, 0.30, 0.80)
        return sur_soi(j, coupe(j, t), 1.0 - part)(se_baisser_vers(j, t, {"r": cible}, part))
    return geste, lambda j, t, poses: coupe(j, t)


# La lame le long de la cuisse, vers l'arrière.
LAME_AU_REPOS = Vector((-0.10, -0.75, 0.65))


def couteau_au_repos(j, poses):
    return j.a.au("spine_03", poing_en_marche(j) + Vector((0.0, 0.10, -0.08)))(poses)


def couteau_en_main(j, regles, t):
    return saisir(j.a, regles, RAYON_DU_MANCHE_DE_SAKIN, {"r": couteau_au_repos(j, j.a.sq.resoudre(regles)[0])}, {"r": LAME_AU_REPOS})


# La lame devant soi, le tranchant vers ce qu'il ouvre.
LAME_AU_TRAVAIL = Vector((-0.10, 0.45, 0.88))


def _mener_la_lame(repos, ou, part):
    """De la cuisse à ce qu'il coupe, par le dehors : ramené droit devant le ventre, le poignet se retournerait."""
    return repos.lerp(ou, part) + Vector((-0.16, -0.10, 0.0)) * (4.0 * part * (1.0 - part))


def ecorcher(haut, bas, passes=5):
    """« הָיָה מַפְשִׁיט וְיוֹרֵד » (Tamid 4:2) : la lame descend de `haut` à `bas`, passe après passe, la gauche tire la peau."""
    def geste(j, u, t):
        part, avance = aller_retour(u, 0.08, 0.94), min(max((u - 0.08) / 0.86, 0.0), 1.0)
        phase = (min(avance, 0.999) * passes) % 1.0
        descend = Vector(haut).lerp(Vector(bas), avance)
        ou = j.dans_son_repere(descend, t) + Vector((-0.05 + 0.10 * math.sin(2.0 * math.pi * phase), 0.02, 0.05 * math.cos(2.0 * math.pi * phase)))
        peau = j.dans_son_repere(descend, t) + Vector((0.15, 0.02, -0.06 - 0.05 * phase))
        corps = une_main(j, _suivre(j, t, ou, part), "l", peau, part)
        poses = j.a.sq.resoudre(corps)[0]
        return saisir(j.a, corps, RAYON_DU_MANCHE_DE_SAKIN, {"r": _mener_la_lame(couteau_au_repos(j, poses), ou, part)}, {"r": LAME_AU_REPOS.lerp(LAME_AU_TRAVAIL, part)})
    return geste


def _suivre(j, t, ou, part):
    """Il plie à mesure que ses mains descendent, sans marche d'escalier d'une posture à l'autre."""
    bas = part * flexion_pour(j.a, ou)
    return se_baisser(j, t, Posture(0.75 * bas, 0.35 * part))


def trancher(ou, coups=3):
    """Quelques passes de lame au même endroit."""
    def geste(j, u, t):
        part, la = aller_retour(u, 0.25, 0.80), j.dans_son_repere(ou, t)
        va = 0.05 * part * math.sin(2.0 * math.pi * coups * u)
        corps = _suivre(j, t, la, part)
        corps = une_main(j, corps, "l", la + Vector((0.13, 0.02, 0.03)), part)
        poses = j.a.sq.resoudre(corps)[0]
        return saisir(j.a, corps, RAYON_DU_MANCHE_DE_SAKIN, {"r": _mener_la_lame(couteau_au_repos(j, poses), la + Vector((-0.04 + va, 0.05, 0.0)), part)},
                      {"r": LAME_AU_REPOS.lerp(LAME_AU_TRAVAIL, part)})
    return geste


def semer_le_sel(ou):
    """La poignée de sel, au-dessus de `ou`, dans le monde."""
    def geste(j, u, t):
        part, chair = aller_retour(u, 0.38, 0.62), j.dans_son_repere(ou, t) + G.HAUT * 0.26
        secoue = G.GAUCHE * (0.07 * part * math.sin(2.0 * math.pi * 4.0 * u))
        corps = se_baisser_vers(j, t, {"r": chair}, part)
        return G.composer(une_main(j, corps, "r", chair + secoue, part), bras_libre(j, "l"))
    return geste


def remplir_a_deux_mains(de, vers, poignees=4):
    """« הָיָה חוֹפֵן וְנוֹתֵן לְתוֹכוֹ » (Tamid 3:9) : les deux paumes ensemble vont de `de` à `vers`."""
    def geste(j, u, t):
        part = aller_retour(u, 0.10, 0.92)
        phase = (min(max((u - 0.10) / 0.82, 0.0), 0.999) * poignees) % 1.0
        verse = montee(phase, 0.30, 0.60) * (1.0 - montee(phase, 0.80, 1.0))
        tas, vase = j.dans_son_repere(de, t), j.dans_son_repere(vers, t) + G.HAUT * 0.10
        milieu = tas.lerp(vase, 0.6)
        corps = se_baisser_vers(j, t, _paumes(milieu, 0.05), part)
        centre = tas.lerp(vase, verse) + G.HAUT * (0.14 * math.sin(math.pi * verse))
        return _deux_mains(j, corps, centre, 0.05, part)
    return geste


def lever_le_doigt(j, u, t):
    """« מוֹצִיאִין אֶצְבַּע » (Yoma 2:1) : l'avant-bras levé, l'index tendu."""
    return _tendre_le_doigt(j, t, aller_retour(u, 0.12, 0.90), Vector((-0.31, -0.27, j.h.z_epaule + 0.02)))


def compter(j, u, t):
    """Le memouneh pointe celui qu'il compte."""
    return _tendre_le_doigt(j, t, aller_retour(u, 0.30, 0.70), Vector((-0.12, -0.52, j.h.z_epaule - 0.12)))


def _tendre_le_doigt(j, t, part, ou):
    a = j.a
    corps = G.composer(G.debout(a, j.avoda.horloge, t, regard=0.0), bras_libre(j, "l"))
    bras = G.bras(a, "r", _du_repos_vers(a, a.poignet["r"] - G.GAUCHE * 0.03, ou, part), coude_ouvert(a, "r"))
    # Plus fermée, la main se froisse et l'index ne s'en détache plus.
    main = G.doigts(a, "r", 0.35 + 0.75 * part, 0.15 + 0.35 * part)
    index = {nom: regle for nom, regle in G.doigts(a, "r", 0.35 - 0.45 * part).items() if nom.startswith("index")}
    return G.composer(corps, bras, G.paume(a, "r", G.GAUCHE * 0.6 + G.DEVANT * 0.8 - G.HAUT * 0.4, part), {**main, **index})


def voiler_les_yeux(j, u, t):
    """Au « Shema », la main droite sur les yeux (Berakhot 13b)."""
    part = aller_retour(u, 0.14, 0.88)
    corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.tete(flexion=0.16 * part), bras_libre(j, "l"))
    return lever_le_bras(j.a, G.composer(corps, bras_libre(j, "r")), sur_les_yeux(j.h, j.a, corps), "r", part)


def s_incliner(j, u, t):
    part = aller_retour(u, 0.35, 0.60)
    return G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.bassin(Vector((0.0, 0.10 * part, -0.03 * part)), tangage=0.55 * part),
                      G.buste(flexion=0.65 * part), G.tete(flexion=0.25 * part), bras_libre(j, "l"), bras_libre(j, "r"))


def remettre(de, vers):
    """La gauche prend en `de`, dans le monde, et met en `vers(t)` ; la droite garde la lame."""
    def geste(j, u, t):
        part, va = aller_retour(u, 0.24, 0.80), montee(u, 0.36, 0.62)
        ou = j.dans_son_repere(Vector(de).lerp(vers(t), va), t) + G.HAUT * (0.10 * math.sin(math.pi * va))
        return couteau_en_main(j, une_main(j, _suivre(j, t, ou, part), "l", ou, part), t)
    return geste


def rincer(ou, fois):
    """Des deux mains, il plonge en `ou`, frotte et relève, `fois` fois."""
    def geste(j, u, t):
        part = aller_retour(u, 0.12, 0.90)
        phase = min(max((u - 0.14) / 0.74, 0.0), 0.999) * fois % 1.0
        releve = montee(phase, 0.55, 0.75) * (1.0 - montee(phase, 0.82, 1.0))
        frotte = 0.03 * math.sin(2.0 * math.pi * 4.0 * phase) * (1.0 - releve)
        eau = j.dans_son_repere(ou, t)
        # Le dos reste penché sur l'eau : seuls les bras montent et descendent.
        corps = se_baisser_vers(j, t, _paumes(eau + G.HAUT * 0.05, 0.07), 0.8 * part)
        return _deux_mains(j, corps, eau + G.HAUT * (0.20 * releve) + G.DEVANT * frotte, 0.07, part)
    return geste


def echanger(laisse, prend):
    """`laisse` et `prend` : la main → où, dans le monde. Il se baisse une fois : l'une se vide, l'autre se remplit."""
    def geste(j, u, t):
        va, revient = montee(u, 0.0, 0.45), montee(u, 0.55, 1.0)
        locales = {cote: j.dans_son_repere(ou, t) for cote, ou in {**laisse, **prend}.items()}
        corps = se_baisser_vers(j, t, locales, va * (1.0 - revient))
        poses = j.a.sq.resoudre(corps)[0]
        for cote in "lr":
            if cote not in locales:
                corps = G.composer(corps, bras_libre(j, cote))
                continue
            tenu = dans_chaque_main(j, cote, poses)
            au_loin, part = (1.0 - va, 1.0 - revient) if cote in laisse else (revient, va)
            corps = une_main(j, corps, cote, locales[cote].lerp(tenu, au_loin), part)
        return corps
    return geste


def balayer(de, vers, coups=3):
    """« וּבָאַחֲרוֹנָה, כִּבֵּד אֶת הַשְּׁאָר לְתוֹכוֹ » (Tamid 3:9) : le tranchant de la droite ramène de `de` à `vers`, puis se lève et revient."""
    def geste(j, u, t):
        part = aller_retour(u, 0.14, 0.88)
        phase = min(max((u - 0.14) / 0.74, 0.0), 0.999) * coups % 1.0
        va = montee(phase, 0.0, 0.62) * (1.0 - montee(phase, 0.66, 1.0))
        leve = G.HAUT * (0.08 * montee(phase, 0.62, 0.76) * (1.0 - montee(phase, 0.86, 1.0)))
        bouts = [j.dans_son_repere(bout, t) for bout in (de, vers)]
        ou, corps = bouts[0].lerp(bouts[1], va) + leve, se_baisser_sur(j, t, bouts, part)
        return G.composer(une_main(j, corps, "r", ou, part), bras_libre(j, "l"))
    return geste


def pousser_du_fer(rayon, de, vers, coups=3):
    """La pelle au ras du sol, le poing va de `de` à `vers` et revient."""
    def geste(j, u, t):
        part = aller_retour(u, 0.18, 0.86)
        phase = min(max((u - 0.18) / 0.68, 0.0), 0.999) * coups % 1.0
        va = montee(phase, 0.0, 0.60) * (1.0 - montee(phase, 0.64, 1.0))
        ou = j.dans_son_repere(Vector(de).lerp(Vector(vers), va), t) + G.HAUT * (0.05 * montee(phase, 0.60, 0.72) * (1.0 - montee(phase, 0.88, 1.0)))
        return tenir_le_manche_vers(j, se_baisser(j, t, Posture(0.90).a(part)), rayon, poing_en_marche(j).lerp(ou, part), (G.DEVANT - G.HAUT * 0.12 * part).normalized())
    return geste


def suivre_de(prises, au_plus_loin=None):
    """`prises` : la main → où elle tient, dans le monde, à l'instant t : une dalle qu'on lève, une serrure. `au_plus_loin` : l'instant où il se baisse le plus."""
    # La posture se choisit entre quelques-unes : la moyenne de celles de la seconde qui l'entoure passe de l'une à l'autre sans sursaut.
    def instants(t):
        return [t + (k / 8.0 - 0.5) for k in range(9)] if au_plus_loin is None else [au_plus_loin]

    def posture_a(j, t, quand):
        return posture_pour(j.a, [(cote, j.dans_son_repere(ou(quand), t)) for cote, ou in prises.items()])

    def geste(j, u, t):
        part = aller_retour(u, 0.27, 0.73)
        locales = {cote: j.dans_son_repere(ou(t), t) for cote, ou in prises.items()}
        moyenne = Posture(*(sum(p) / len(p) for p in zip(*(posture_a(j, t, quand) for quand in instants(t)))))
        corps = se_baisser(j, t, moyenne.a(part))
        for cote in "lr":
            if cote in locales:
                corps = une_main(j, corps, cote, locales[cote], part)
            else:
                corps = G.composer(corps, bras_libre(j, cote))
        return corps
    return geste


def frapper(ou, coups=3):
    """« וְדוֹפֵק עֲלֵיהֶם » (Tamid 1:2) : le poing droit contre la porte."""
    def geste(j, u, t):
        part = aller_retour(u, 0.18, 0.86)
        phase = min(max((u - 0.20) / 0.62, 0.0), 0.999) * coups % 1.0
        recule = 0.16 * (1.0 - montee(phase, 0.0, 0.28)) + 0.16 * montee(phase, 0.45, 1.0)
        cible = j.dans_son_repere(ou, t) - G.DEVANT * (0.09 + recule)
        corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), bras_libre(j, "l"))
        bras = G.bras(j.a, "r", _du_repos_vers(j.a, j.a.poignet["r"] - G.GAUCHE * 0.03, cible, part), coude_ouvert(j.a, "r"))
        return G.composer(corps, bras, G.doigts(j.a, "r", 0.35 + 0.95 * part, 0.15 + 0.45 * part))
    return geste


def se_chauffer(j, u, t):
    """Les paumes vers le feu ; elles se frottent, puis se rouvrent."""
    part = aller_retour(u, 0.10, 0.92)
    frotte = max(math.sin(2.0 * math.pi * 0.16 * t + j.ici.x), 0.0) ** 2
    corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.10), G.buste(flexion=0.10 * part))
    va = 0.03 * frotte * math.sin(2.0 * math.pi * 2.2 * t)
    for cote, s in (("l", 1.0), ("r", -1.0)):
        ou = Vector((s * (0.16 - 0.11 * frotte), -0.44 + s * va, j.h.z_epaule - 0.34))
        corps = une_main(j, corps, cote, ou, part)
    return corps


def appeler(j, u, t):
    """La main près de la bouche, la voix qui porte."""
    part = aller_retour(u, 0.18, 0.86)
    corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.buste(flexion=-0.06 * part), G.tete(flexion=-0.16 * part), bras_libre(j, "l"))
    joue = j.a.au("head", Vector((-0.10, -0.15, j.h.z_tete - 0.17)))(j.a.sq.resoudre(corps)[0])
    return G.composer(une_main(j, corps, "r", joue, part), G.paume_tournee(j.a, "r", 0.7 * part))


def lever_la_main(j, u, t):
    """Il répond, ou il salue : la droite levée, ouverte."""
    part = aller_retour(u, 0.22, 0.78)
    haut = Vector((-0.26, -0.24, j.h.z_epaule + 0.18 + 0.02 * math.sin(2.0 * math.pi * 1.2 * t)))
    corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), bras_libre(j, "l"))
    bras = G.bras(j.a, "r", _du_repos_vers(j.a, j.a.poignet["r"] - G.GAUCHE * 0.03, haut, part), coude_ouvert(j.a, "r"))
    return G.composer(corps, bras, G.paume_tournee(j.a, "r", math.pi / 2.0 * part), G.doigts(j.a, "r", 0.30 - 0.22 * part, 0.10))


def guetter(j, u, t):
    """La main au front, le regard au loin, d'un bord de l'horizon à l'autre."""
    part, balaie = aller_retour(u, 0.12, 0.90), math.sin(2.0 * math.pi * 1.0 * u)
    corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.buste(torsion=0.22 * part * balaie), G.tete(lacet=0.45 * part * balaie), bras_libre(j, "l"))
    front = j.a.au("head", Vector((-0.09, -0.16, j.h.z_tete - 0.06)))(j.a.sq.resoudre(corps)[0])
    bras = G.bras(j.a, "r", _du_repos_vers(j.a, j.a.poignet["r"] - G.GAUCHE * 0.03, front + Vector((-0.12, 0.0, 0.0)), part), coude_ouvert(j.a, "r"))
    return G.composer(corps, bras, G.paume(j.a, "r", -G.HAUT), G.doigts(j.a, "r", 0.10, 0.05))


def petrir(ou, coups=7):
    """« לִישָׁתָן וַעֲרִיכָתָן » (Mena'hot 11:3) : les deux paumes pèsent sur la pâte et la ramènent."""
    def geste(j, u, t):
        part = aller_retour(u, 0.10, 0.92)
        pese = 0.5 + 0.5 * math.sin(2.0 * math.pi * coups * u)
        centre = j.dans_son_repere(ou, t) + G.DEVANT * (0.10 * pese - 0.04) + G.HAUT * (0.10 - 0.05 * pese)
        corps = se_baisser_vers(j, t, _paumes(j.dans_son_repere(ou, t), 0.05), part * (0.85 + 0.15 * pese))
        return _deux_mains(j, corps, centre, 0.05, part)
    return geste


def pointer(azimut, part=1.0, bat=0.0):
    """La droite tendue, l'index vers `azimut`, en radians depuis sa face, la gauche positive ; `bat` : ce que le doigt avance au compte."""
    def regles(j, corps):
        vers = Vector((math.sin(azimut), -math.cos(azimut), 0.0))
        ou = Vector((-0.15, 0.0, j.h.z_epaule - 0.12)) + vers * (0.46 + 0.07 * bat)
        return G.composer(corps, G.bras(j.a, "r", _du_repos_vers(j.a, j.a.poignet["r"] - G.GAUCHE * 0.03, ou, part), coude_ouvert(j.a, "r")),
                          {**G.doigts(j.a, "r", 0.3 + 1.0 * part, 0.6 * part),
                           **({nom: regle for nom, regle in G.doigts(j.a, "r", 0.05).items() if nom.startswith("index")} if part > 0.05 else {})})
    return regles


def eclairer(ou):
    """La torche haute au-dessus de ce qu'on examine."""
    from .kelim import RAYON_DE_L_AVOUKA

    def geste(j, u, t):
        part = aller_retour(u, 0.14, 0.88)
        va = G.GAUCHE * (0.10 * math.sin(2.0 * math.pi * 1.5 * u))
        corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.buste(flexion=0.14 * part), bras_libre(j, "l"))
        vers = j.dans_son_repere(ou, t)
        haut = Vector((max(min(vers.x, 0.15), -0.35), -0.44, j.h.z_epaule - 0.06)) + va
        poing = j.a.au("spine_03", poing_en_marche(j))(j.a.sq.resoudre(corps)[0]).lerp(haut, part)
        return saisir(j.a, corps, RAYON_DE_L_AVOUKA, {"r": poing}, {"r": Vector((-0.10, -0.40, 0.90)).lerp(Vector((0.05, -0.62, 0.78)), part)})
    return geste


def compter_du_doigt(ou, larges=0.45, combien=4):
    """« הָיוּ בוֹדְקִין » (Tamid 1:3) : penché, il touche chaque ustensile et passe au suivant."""
    def geste(j, u, t):
        part = aller_retour(u, 0.22, 0.78)
        pas = min(max((u - 0.20) / 0.60, 0.0), 0.999) * combien
        rang, touche = math.floor(pas), math.sin(math.pi * (pas % 1.0))
        passe = rang + G.lisse((pas % 1.0) / 0.35) - 1.0 if rang else 0.0
        travers = G.GAUCHE * (larges * (0.5 - max(passe, 0.0) / (combien - 1)))
        vise = j.dans_son_repere(ou, t) + travers + G.HAUT * (0.16 - 0.10 * touche)
        corps = se_baisser_vers(j, t, {"r": j.dans_son_repere(ou, t)}, part)
        return G.composer(une_main(j, corps, "r", vise, part, paume=-G.HAUT), bras_libre(j, "l"))
    return geste


def montrer_a(azimut):
    """Un bras se tend, montre, et retombe."""
    def geste(j, u, t):
        return pointer(azimut, aller_retour(u, 0.30, 0.70))(j, G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), bras_libre(j, "l")))
    return geste


def toucher_la_mitznefet(coiffe):
    """« נוֹטֵל מִצְנֶפֶת מֵעַל רֹאשׁוֹ שֶׁל אֶחָד מֵהֶן וּמַחֲזִירָהּ » (Rambam Temidin 4:1)."""
    def geste(j, u, t):
        part = aller_retour(u, 0.30, 0.74)
        ou = j.dans_son_repere(coiffe, t) + G.HAUT * (0.07 * montee(u, 0.34, 0.46) * (1.0 - montee(u, 0.60, 0.72)))
        corps = G.debout(j.a, j.avoda.horloge, t, regard=0.0)
        return _deux_mains(j, corps, ou, 0.11, part)
    return geste
