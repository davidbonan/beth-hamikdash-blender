"""Entre les deux tamid, l'ola d'un particulier : au nord, son sang en deux dons qui en font quatre (Zeva'him 5:4)."""
from ..gestes_de_service import porter_la_coupe
from .shechitat_hatamid import shechita_d_une_ola
from .zerika import deux_matanot

# Un anneau plus à l'est que celui du tamid du matin.
ANNEAU_SUIVANT = 8.0


def korban_ola(avoda):
    mekabel, mizrak, dam = shechita_d_une_ola(avoda, ANNEAU_SUIVANT)
    fin_de_la_shechita = mekabel.t
    deux_matanot(avoda, mekabel.tient(porter_la_coupe), mizrak, dam)
    avoda.etapes.clear()
    avoda.etape(0.0, "Zeva'him 5:4", fr="L'ola : on l'égorge au nord, et l'on reçoit son sang au nord, dans un ustensile du service.",
                en="The ola: it is slaughtered in the north, and its blood received in the north, in a vessel of service.",
                he="הָעוֹלָה קָדְשֵׁי קָדָשִׁים. שְׁחִיטָתָהּ בַּצָּפוֹן, וְקִבּוּל דָּמָהּ בִּכְלִי שָׁרֵת בַּצָּפוֹן.")
    avoda.etape(fin_de_la_shechita, "Zeva'him 5:4", fr="Son sang demande deux dons qui en font quatre.", en="Its blood requires two applications that are four.",
                he="וְדָמָהּ טָעוּן שְׁתֵּי מַתָּנוֹת שֶׁהֵן אַרְבַּע.")
