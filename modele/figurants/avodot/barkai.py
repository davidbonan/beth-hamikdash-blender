"""« בַּרְקַאי » : l'aube guettée du toit, les portes ouvertes au son des trompettes, l'agneau tiré de sa chambre, les ustensiles sortis pour le jour (Tamid 3:2-4 ; Yoma 28a-b ; Souca 5:5)."""
from mathutils import Matrix

from beit_hamikdash_visite import AMA

from ..gestes_de_service import (appeler, coupe_portee, d_aplomb, guetter, lever_la_main, montrer_a, porter_devant, porter_la_coupe, porter_un_manche, repere_du_manche)
from ..gestes_du_heikhal import TROMPETTE_AU_REPOS, sonner
from ..kelim import DEMI_TENI, RAYON_DE_LA_TROMPETTE, kos_d_or, kouz, mizrak_d_or, teni, trompette
from ..seh_en_marche import SehEnMarche, main_sur_l_encolure
from .haktarat_haketoret import pendu_aux_mains
from .lieux import a_terre
from .portes_du_moked import portes_de_l_azara

# « עַל מָקוֹם גָּבוֹהַּ שֶׁהָיָה לָהֶם בַּמִּקְדָּשׁ » (Bartenura sur Tamid 3:2), « זֶה שֶׁעַל הַגַּג » (Rachi, Yoma 28b) : la terrasse de Sha'ar HaNitzotz, là où débouche sa mesiba (lishkot.py). CHOIX.
TERRASSE, SORTIE_DE_LA_MESIBA, AU_BORD_DU_LEVANT = 26.0, (-112.6, 81.4), (-111.3, 80.6)
SOUS_LA_TERRASSE = (-109.0, 45.0)
TEKIA_TEROUA_TEKIA = (("tekia", 2.4), ("silence", 0.4), ("teroua", 2.2), ("silence", 0.4), ("tekia", 2.6))
# Le kiton du sud-ouest, sa baie sur la nef, et la barrière qui la ferme (lishkot.py : BARRIERE_X).
DANS_LE_KITON, BARRIERE = (-26.4, 64.5), ("lishkat_hatlaim", (-23.75, 62.8, 0.3), (-23.25, 66.2, 1.9))


def barkai(avoda):
    ouest, est = portes_de_l_azara(avoda)
    leve = _guetter_l_aube(avoda)
    ouvert = _ouvrir_les_portes(avoda, ouest, est, leve)
    amene = _amener_l_agneau(avoda, ouvert)
    _sortir_les_kelim(avoda, amene - 9.0)


def _guetter_l_aube(avoda):
    memouneh = avoda.joueur("memouneh", (*SOUS_LA_TERRASSE, 0.0), 100.0)
    freres = [avoda.joueur(nom, (SOUS_LA_TERRASSE[0] + dx, SOUS_LA_TERRASSE[1] + dy, 0.0), cap) for nom, dx, dy, cap in (("ach_1", 2.6, 1.4, 120.0), ("ach_2", -2.8, 1.0, 80.0))]
    avoda.etape(0.0, "Tamid 3:2", acteur=memouneh, fr="« Sortez et voyez si le temps de la che'hita est venu. » On n'égorge que de jour : l'un monte guetter l'aube.",
                en="“Go out and see whether the time for slaughter has come.” One slaughters only by day: one of them goes up to watch for the dawn.",
                he="אָמַר לָהֶם הַמְמֻנֶּה: צְאוּ וּרְאוּ, אִם הִגִּיעַ זְמַן הַשְּׁחִיטָה.")
    memouneh.attend(duree=0.3).fait(3.0, montrer_a(-0.1))
    guetteur = avoda.joueur("roeh", (*SORTIE_DE_LA_MESIBA, TERRASSE), 330.0)
    guetteur.attend(jusqu_a=2.4).parait().va([AU_BORD_DU_LEVANT]).se_tourne(0.0)
    avoda.etape(guetteur.t - 1.2, "Tamid 3:2", acteur=guetteur, fr="De la terrasse, il regarde vers le levant : une pointe de lumière ne suffit pas, il attend que l'orient s'éclaire. « Barkaï ! »",
                en="From the terrace he looks to the east: a point of light is not enough, he waits until the horizon brightens. “Barkai!”",
                he="אִם הִגִּיעַ, הָרוֹאֶה אוֹמֵר: בַּרְקַאי! מַתְיָא בֶּן שְׁמוּאֵל אוֹמֵר: הֵאִיר פְּנֵי כָל הַמִּזְרָח!")
    guetteur.fait(9.0, guetter).fait(3.0, lever_la_main)
    crie = guetteur.t
    memouneh.attend(jusqu_a=crie - 0.6)
    avoda.etape(crie - 0.6, "Yoma 3:1", acteur=memouneh, fr="D'en bas on lui demande : « Jusqu'à Hébron ? » Et il répond : « Oui ! » On nomme Hébron pour rappeler le mérite des Pères (Bartenura).",
                en="From below they ask him: “As far as Hebron?” And he answers: “Yes!” Hebron is named to recall the merit of the Fathers (Bartenura).",
                he="עַד שֶׁבְּחֶבְרוֹן? וְהוּא אוֹמֵר: הֵן!")
    memouneh.fait(3.4, appeler)
    guetteur.se_tourne(265.0).attend(jusqu_a=memouneh.t - 0.3).fait(3.2, lever_la_main)
    for k, frere in enumerate(freres):
        frere.fait(2.0, lever_la_main) if k else frere.attend(duree=0.6)
        frere.attend(jusqu_a=crie + 1.2 + 0.4 * k).fait(3.0, appeler)
    entendu = guetteur.t
    guetteur.va([(-112.2, 81.2), SORTIE_DE_LA_MESIBA]).se_retire()
    for k, cohen in enumerate((memouneh, *freres)):
        cohen.attend(jusqu_a=max(cohen.t, entendu + 0.4 * k)).va([(SOUS_LA_TERRASSE[0] + 4.0, 49.0 + 1.3 * k), (SOUS_LA_TERRASSE[0] + 13.0, 49.0 + 1.3 * k)]).se_retire()
    return entendu


def _ouvrir_les_portes(avoda, ouest, est, leve):
    ouvreurs = [avoda.joueur(nom, (*ou, 0.0), 270.0) for nom, ou in (("poteach_1", (-18.6, 67.0)), ("poteach_2", (-15.4, 67.0)))]
    for ouvreur, vantail, cote in zip(ouvreurs, (ouest, est), (1.0, -1.0)):
        ouvreur.attend(jusqu_a=leve - 5.0).parait()
        ici, _ = vantail.aupres(leve, cote)
        ouvreur.va([ici / AMA])
        ouvreur.attend(jusqu_a=max(ouvreur.t, leve))
    avoda.etape(leve - 0.8, "Souca 5:5", acteur=ouvreurs[0], fr="Le jour est là : on ouvre les portes de l'Azara, et trois sonneries l'annoncent, tekia, teroua, tekia, les premières des vingt et une de chaque jour.",
                en="Day has come: the gates of the Azara are opened, and three blasts proclaim it, tekia, terua, tekia, the first of each day's twenty-one.",
                he="בְּכָל יוֹם הָיוּ שָׁם עֶשְׂרִים וְאַחַת תְּקִיעוֹת בַּמִּקְדָּשׁ: שָׁלֹשׁ לִפְתִיחַת שְׁעָרִים.")
    for ouvreur, vantail, cote in zip(ouvreurs, (ouest, est), (1.0, -1.0)):
        vantail.mene_par(ouvreur, 7.0, 0.0, cote)
    for k, x in enumerate((-20.4, -13.6)):
        tokea = avoda.joueur(f"tokea_{k + 1}", (x, 45.0, 0.0), 90.0)
        avoda.chose_tenue(f"hatzotzra_{k + 1}", trompette, tokea, repere_du_manche(RAYON_DE_LA_TROMPETTE))
        tokea.tient(porter_un_manche(RAYON_DE_LA_TROMPETTE, TROMPETTE_AU_REPOS)).attend(jusqu_a=leve - 3.6).parait().va([(x, 48.6)]).se_tourne(270.0)
        tokea.attend(jusqu_a=max(tokea.t, leve + 0.8 + 0.08 * k)).fait(10.0, sonner(TEKIA_TEROUA_TEKIA)).attend(duree=0.6).va([(x - 3.0 + 6.0 * k, 45.0)]).se_retire()
    ouvert = ouvreurs[0].t
    for k, (ouvreur, x) in enumerate(zip(ouvreurs, (-19.6, -14.4))):
        ouvreur.attend(duree=0.4 + 0.5 * k).va([(x, 65.6), (x + 0.6 - 1.2 * k, 69.4)]).se_retire()
    return ouvert


def _amener_l_agneau(avoda, ouvert):
    avoda.efface(*BARRIERE)
    mevi = avoda.joueur("mevi", (-17.0, 50.6, 0.0), 90.0)
    seh = SehEnMarche(avoda, Matrix.Translation(a_terre(DANS_LE_KITON[0] - 1.08, DANS_LE_KITON[1] + 0.83)))
    mevi.attend(jusqu_a=ouvert - 1.0).parait()
    avoda.etape(mevi.t, "Tamid 3:3", acteur=mevi, fr="« Sortez et amenez-moi un agneau de la Lishkat HaTla'im » : la chambre du Beit HaMoked où six agneaux examinés attendent toujours (Arakhin 2:5).",
                en="“Go out and bring me a lamb from the Chamber of the Lambs”: the room in the Beit HaMoked where six inspected lambs always wait (Arakhin 2:5).",
                he="אָמַר לָהֶם: צְאוּ וְהָבִיאוּ טָלֶה מִלִּשְׁכַּת הַטְּלָאִים.")
    mevi.va([(-17.6, 58.0), (-19.4, 63.6), (-22.6, 64.5), DANS_LE_KITON]).se_tourne(0.0)
    mevi.fait(1.2, lambda j, u, t: main_sur_l_encolure(j, j.corps_debout(t), t))
    mevi.tient(main_sur_l_encolure)
    seh.suit(mevi, des=mevi.t - 0.5)
    mevi.va([(-22.6, 64.4), (-19.4, 63.4), (-18.0, 57.0), (-18.0, 50.4), (-22.0, 48.0)])
    return mevi.t


def _sortir_les_kelim(avoda, debut):
    en_coupe = lambda j, t, poses: d_aplomb(coupe_portee(j, poses))
    # Chacun va là où l'ustensile servira : la coupe à l'agneau, le mizrak au nord de l'autel, le teni et le kouz devant l'Oulam.
    kelim = (("teni", teni, porter_devant(DEMI_TENI), pendu_aux_mains(0.10), [(-24.0, 12.4), (-48.0, 12.2), (-57.6, 9.0), (-63.0, 1.2)]),
             ("kouz", kouz, porter_devant(0.085), pendu_aux_mains(0.10), [(-24.0, 12.4), (-48.0, 12.2), (-57.6, 6.0), (-62.0, -1.6)]),
             ("mizrak", mizrak_d_or, porter_la_coupe, en_coupe, [(-24.0, 14.2), (-46.0, 14.0), (-54.6, 11.0)]),
             ("kos", kos_d_or, porter_la_coupe, en_coupe, [(-18.0, 20.0), (-20.6, 38.0), (-21.4, 46.4), (-40.6, 46.4)]))
    porteurs = []
    for k, (nom, forme, tenue, repere, chemin) in enumerate(kelim):
        cohen = avoda.joueur(f"notel_{k + 1}", (-14.8, 1.8 + 0.2 * k, 0.0), 180.0)
        avoda.chose_tenue(nom, forme, cohen, repere)
        cohen.tient(tenue).attend(jusqu_a=debut + 1.5 * k).parait().va([(-17.4, 6.0), *chemin])
        porteurs.append(cohen)
    avoda.etape(debut + 0.5, "Tamid 3:4", acteur=porteurs[0], fr="On entre à la Lishkat HaKelim et l'on en sort quatre-vingt-treize ustensiles d'argent et d'or, tout ce qu'il faut pour le jour (Rambam Temidin 6:1).",
                en="They enter the Chamber of the Vessels and bring out ninety-three vessels of silver and gold, all that the day requires (Rambam Temidin 6:1).",
                he="נִכְנְסוּ לְלִשְׁכַּת הַכֵּלִים, וְהוֹצִיאוּ מִשָּׁם תִּשְׁעִים וּשְׁלֹשָׁה כְּלֵי כֶסֶף וּכְלֵי זָהָב.")
    fin = max(p.t for p in porteurs)
    for cohen in porteurs:
        cohen.attend(jusqu_a=fin + 0.6)
