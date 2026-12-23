"""Le martelage de chaque métal, de 0 (coulé, poli ou laminé : lisse) à 1 (battu au marteau, l'or du Heikhal) : le blockout et la visite le creusent tous deux.

Pur Python, sans bpy : modele/beit_hamikdash_partage.py le recopie dans visite/partage.js. Un métal absent est battu (1)."""

# Tout est CHOIX. Le Kiyor et les ustensiles de bronze sont COULÉS, puis polis : un creux de marteau n'a rien à y
# faire, et la cuve se lisait en chaudron. Les portes de Nikanor sont « מְצֻחְצָח » (Middot 2:3 ; Yoma 38a), le
# plus poli des cuivres. Le battu reste à l'or des parois et des ustensiles, et au cuivre des frises de Nikanor
# (`Nehoshet_martele`), qui l'est expressément ; les plaques d'or des parois sont des feuilles battues PUIS
# planées sur le cèdre, à moitié. Le fer des crochets est forgé ; la lame, affûtée ; la tôle et l'acier de la
# ville d'aujourd'hui, laminés.
MARTELAGE = {
    "Bronze": 0.25, "Nehoshet_matzhiv": 0.35, "Argent": 0.4, "Or_plaque": 0.6, "Fer_lame": 0.1, "Fer": 0.8,
    "Nehoshet_martele": 1.3, "Inox": 0.0, "Tole": 0.0, "Acier_blanc": 0.0, "Fer_brun": 0.3, "Mehitsa": 0.3,
}
