"""« בָּרְכוּ בְרָכָה אַחַת » : une bénédiction, les dix paroles, le Shema, et trois bénédictions, à la Lishkat HaGazit (Tamid 5:1)."""
from ..gestes_de_service import s_incliner, voiler_les_yeux
from .haalaat_haevarim import laisser_sur_le_kevesh

# Deux rangs, tournés vers le Heikhal ; leur nombre : CHOIX.
RANGS = [(-153.6 + 3.1 * i + 1.5 * r, 63.4 + 3.4 * r) for r in range(2) for i in range(4)]
VERS_LE_HEIKHAL = 290.0


def shema(avoda):
    avoda.recul = 5.0
    laisser_sur_le_kevesh(avoda)
    memouneh = avoda.joueur("memouneh", (-147.0, 57.5, 0.0), 120.0)
    cohanim = []
    for k, (x, y) in enumerate(RANGS):
        # Ils entrent en file par le sud-est, celui qui va le plus loin d'abord ; chaque rang a son allée devant lui.
        rang = 2 * (k % 4) + k // 4
        cohen = avoda.joueur(f"cohen_{k + 1}", (-142.0 + 1.5 * rang, 57.8, 0.0), 180.0)
        cohen.attend(duree=0.4 + 0.75 * rang).va([(-143.0, 58.4), (-142.6 + 1.2 * (k // 4), y - 1.9), (x + 1.8, y - 1.8), (x, y)]).se_tourne(VERS_LE_HEIKHAL)
        cohanim.append(cohen)
    avoda.etape(0.0, "Tamid 5:1", fr="Le memouneh leur dit : « Bénissez une bénédiction. » Et ils bénirent.", en="The appointed one said to them: “Recite one blessing.” And they blessed.",
                he="אָמַר לָהֶם הַמְמֻנֶּה: בָּרְכוּ בְרָכָה אֶחָת! וְהֵן בֵּרְכוּ.")
    memouneh.attend(duree=1.0).va([(-148.8, 59.0)]).se_tourne(110.0)
    prets = max(c.t for c in (memouneh, *cohanim)) + 2.6
    memouneh.attend(jusqu_a=prets - 2.0).se_tourne(VERS_LE_HEIKHAL)
    paroles, voile = prets + 5.0, prets + 11.0
    avoda.etape(paroles, "Tamid 5:1", fr="Ils lisent les dix paroles, puis le Shema.", en="They recite the Ten Utterances, then the Shema.",
                he="קָרְאוּ עֲשֶׂרֶת הַדְּבָרִים, שְׁמַע, וְהָיָה אִם־שָׁמֹעַ, וַיֹּאמֶר.")
    for k, cohen in enumerate([memouneh, *cohanim]):
        cohen.attend(jusqu_a=prets + 0.12 * k).fait(3.6, s_incliner).attend(jusqu_a=voile + 0.17 * ((k * 5) % 7)).fait(9.0, voiler_les_yeux)
        cohen.attend(jusqu_a=voile + 15.0 + 0.12 * k).fait(3.6, s_incliner).attend(duree=4.0)
    avoda.etape(voile + 14.0, "Tamid 5:1", fr="Et ils bénissent le peuple de trois bénédictions : Emet veyatziv, l'Avoda, et la bénédiction des cohanim.",
                en="And they bless the people with three blessings: Emet veyatziv, the Avoda, and the priestly blessing.",
                he="בֵּרְכוּ אֶת הָעָם שָׁלֹשׁ בְּרָכוֹת: אֱמֶת וְיַצִּיב, וַעֲבוֹדָה, וּבִרְכַּת כֹּהֲנִים.")
