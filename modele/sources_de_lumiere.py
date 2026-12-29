"""Le soleil, le ciel de jour et les lampes, réglés une fois pour Cycles et pour la visite.

Python pur, sans bpy : beit_hamikdash_occlusion.py les cuit, beit_hamikdash_partage.py les écrit dans
visite/partage.js, que ciel.js et eclairage.js lisent. Repère three (x est, y haut, z sud), comme reperes.json ;
intensités en candela, celles de three.js. Ce qui ne vaut que pour un moteur (portée et carte d'ombre d'une lampe
de la visite, diamètre du disque solaire de Cycles) reste dans le module de ce moteur.
"""

# Direction vers le soleil, non normée : un matin d'équinoxe vers 8 h solaires, 25° de haut, azimut 110°. Le témoin de 45° était (150, 160, 55).
SOLEIL = (150.0, 74.4, 54.6)
SOLEIL_COULEUR = 0xFFEAD6
SOLEIL_FORCE = 4.9
# Le dôme vu de jour : zénith, horizon, sol, raideur du passage à l'horizon, et le halo autour du soleil.
CIEL = {"haut": 0x2F5FA6, "bas": 0xA8C6E6, "sol": 0xA89C86, "horizon": 6.0}
HALO_DU_SOLEIL = (1.00, 0.84, 0.58)

# La Menora (sa flamme est `hauteur` au-dessus du bec), l'Arche entre les keruvim, les braises de la ma'hta.
LAMPES = {"menora": {"couleur": 0xFFE1AA, "intensite": 35.0, "hauteur": 0.35},
          "arche": {"couleur": 0xFFEED2, "intensite": 9.0},
          "braise": {"couleur": 0xFF7A2A, "intensite": 6.0}}
# Le souffle moyen des braises : la visite les fait vaciller autour de lui.
SOUFFLE_DES_BRAISES = 0.86
# Les lueurs d'une salle, une lampe par point, sous le concept qui les porte. Les lampes de terre de la Lishkat HaGazit,
# une par mèche : sans elles, la pierre et les gradins rendaient à plat sous la seule lumière cuite. Les suspensions de
# l'arche de Wilson sont électriques et ne vacillent pas. Les deux foyers du Beit HaMoked brûlent jour et nuit,
# « מדורות דולקים בה תמיד » (Bartenura sur Middot 1:5) ; à 16 candelas ils noyaient d'orange le jour qui entre par la porte de vingt amot.
LUEURS_DE = {"lishkat_hagazit": {"couleur": 0xFFD8A0, "intensite": 4.0, "vacille": True},
             "arche_wilson": {"couleur": 0xFFE2B8, "intensite": 24.0, "vacille": False},
             "beit_hamoked": {"couleur": 0xFFA45C, "intensite": 5.0, "vacille": True}}
