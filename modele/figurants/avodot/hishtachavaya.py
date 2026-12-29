"""La ketoret offerte, les frères entrent au Heikhal, se prosternent et sortent (Tamid 5:6, 7:1)."""
from beit_hamikdash_visite import AMA, Z_BAT

from ..gestes_de_service import se_prosterner

# Quatre rangs de deux, au large de l'autel d'or ; leur nombre et leurs places : CHOIX.
PLACES = ((-110.6, 2.4), (-110.6, -2.4), (-109.6, 6.6), (-109.6, -6.6), (-103.8, 2.4), (-103.8, -2.4), (-102.8, 6.6), (-102.8, -6.6))


def hishtachavaya(avoda):
    avoda.recul = 5.0
    cohanim = []
    for k, (x, y) in enumerate(PLACES):
        cote = 1.0 if y > 0.0 else -1.0
        cohen = avoda.joueur(f"cohen_{k + 1}", (-88.5 if k < 2 else -84.0, 1.5 * cote, Z_BAT), 180.0)
        cohen.attend(duree=0.2 + 1.5 * (k // 2) + 0.2 * (k % 2))
        if k >= 2:
            cohen.parait()
        cohanim.append(cohen.va([(-93.0, 1.5 * cote), (-98.6, 1.7 * cote), (x + 4.4, y), (x, y)]).se_tourne(180.0))
    avoda.etape(0.0, "Tamid 5:6", acteur=cohanim[0], fr="Au bruit de la magrefa ils ont su que leurs frères entrent se prosterner : la ketoret offerte, ils entrent à leur tour au Heikhal.",
                en="At the sound of the magrefa they knew that their brothers go in to bow down: the ketoret offered, they too enter the Heikhal.",
                he="כֹּהֵן שֶׁשּׁוֹמֵעַ אֶת קוֹלָהּ, יוֹדֵעַ שֶׁאֶחָיו הַכֹּהֲנִים נִכְנָסִים לְהִשְׁתַּחֲווֹת, וְהוּא רָץ וּבָא.")
    prets = max(c.t for c in cohanim) - 1.5
    avoda.etape(prets, "Tamid 7:1", acteur=cohanim[0], fr="Ils se prosternent, de tout leur long, bras et jambes étendus, et ils sortent. Le jour où le Cohen Gadol entre, il se prosterne d'abord, et eux après lui.",
                en="They bow down, full length, arms and legs outstretched, and go out. On a day when the Cohen Gadol enters, he bows first, and they after him.",
                he="וְנִכְנְסוּ אֶחָיו הַכֹּהֲנִים, וְהִשְׁתַּחֲווּ, וְיָצְאוּ.")
    for k, cohen in enumerate(cohanim):
        cohen.attend(jusqu_a=max(cohen.t, prets + 0.22 * ((k * 3) % 5))).fait(10.0, se_prosterner)
    releves = max(c.t for c in cohanim)
    # Les derniers entrés, les plus près de la porte, sortent les premiers.
    for k, cohen in enumerate(reversed(cohanim)):
        cote = 1.0 if cohen.ici.y > 0.0 else -1.0
        cohen.attend(jusqu_a=releves + 0.3 + 1.7 * (k // 2) + 0.2 * (k % 2)).va([(cohen.ici.x / AMA + 2.4, cohen.ici.y / AMA), (-98.4, 1.7 * cote), (-92.0, 1.5 * cote), (-85.0, 1.5 * cote)]).se_retire()
