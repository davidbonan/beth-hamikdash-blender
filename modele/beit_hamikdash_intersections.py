"""Contrôle des intersections : pénétrations entre pièces et dans une même pièce, sur les maillages finaux.

    $BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_intersections.py -- [groupe,…] [--json sortie.json]

Sans groupe, tous ceux de GROUPES qui sont dans la scène du Temple (pas `levi`, qui a son propre blend). Chaque maillage est lu après ses modificateurs, dans le repère du monde,
en triangles. Deux triangles qui se coupent sont un CONTACT si aucun sommet de l'un ne s'enfonce de plus de
TOLERANCE sous l'autre, une PÉNÉTRATION au-delà. Les triangles qui partagent un sommet ne comptent pas.
La dernière ligne dit « intersections : aucune pénétration » ou « intersections : ÉCHEC » ; une pièce sans objet ou une
pénétration non voulue fait sortir Blender en code 1, un groupe inconnu en code 2.
"""
import fnmatch
import json
import sys
from itertools import combinations

import bpy
from mathutils.bvhtree import BVHTree

TOLERANCE = 0.002   # m : l'écart que la simulation de tissu et l'arrondi des sommets laissent à un contact

# Une pièce : des motifs de noms d'objets, réunis en un seul maillage.
# `traversees` : paires de pièces dont la pénétration est voulue, avec sa raison.
GROUPES = {
    "parokhot": {
        "pieces": {
            "Parokhet_ext": ["Parokhet_ext"],
            "Parokhet_int": ["Parokhet_int"],
            "keres_ext": ["Parokhet_ext_keres"],
            "keres_int": ["Parokhet_int_keres"],
            "tension_N": ["Parokhet_int_tension_N"],
            "tension_S": ["Parokhet_int_tension_S"],
        },
        "traversees": {
            ("Parokhet_ext", "keres_ext"): "l'anneau d'or prend les deux épaisseurs du repli (Rashi Yoma 52b)",
            ("Parokhet_int", "keres_int"): "l'anneau d'or prend les deux épaisseurs du repli (Rashi Yoma 52b)",
        },
    },
    "kiyor": {
        "pieces": {
            "poulie": ["Mukhni_poulie"],
            "corde": ["Mukhni_hevel"],
            "potence": ["Mukhni_potence*"],
            "chapes": ["Mukhni_chape*"],
            "yeux": ["Mukhni_oeil_*"],
            "frette": ["Mukhni_frette"],
            "axe": ["Mukhni_axe_poulie"],
            "tambour": ["Mukhni_tambour*"],
        },
        "traversees": {},
    },
    # Le Lévi pilote, bâti seul par beit_hamikdash_levi.py -- --enregistrer : sa kutonet sur son corps, en jeu.
    "levi": {
        "hors_du_temple": True,
        "pieces": {
            "corps": ["leviim_6_corps"],
            "kutonet": ["leviim_6_kutonet"],
            "kippa": ["leviim_6_kippa"],
            "kinor": ["leviim_6_kinor"],
        },
        "traversees": {
            ("kinor", "kinor"): "bras, joug et cordes sont des tubes emboîtés dans la caisse et le joug (ustensiles.kinor)",
        },
    },
}


def triangles_du_monde(objets):
    """Sommets en coordonnées du monde et triangles d'un ensemble d'objets, modificateurs appliqués."""
    graphe = bpy.context.evaluated_depsgraph_get()
    sommets, tris = [], []
    for o in objets:
        evalue = o.evaluated_get(graphe)
        me = evalue.to_mesh()
        me.calc_loop_triangles()
        base = len(sommets)
        sommets += [evalue.matrix_world @ v.co for v in me.vertices]
        tris += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
        evalue.to_mesh_clear()
    return sommets, tris


def franchissement(t, sommets_t, s, sommets_s):
    """De combien la pointe de t qui passe le plan de s s'y enfonce, comptée sur les seuls sommets
    qui tombent dans s : deux triangles qui se croisent par un coin ne pénètrent pas pour autant."""
    a, b, c = (sommets_s[i] for i in s)
    n = (b - a).cross(c - a)
    if n.length < 1e-12:
        return 0.0
    n.normalize()
    d = [n.dot(sommets_t[i] - a) for i in t]
    pointe = 1.0 if max(d) < -min(d) else -1.0
    return max([pointe * e for p, e in zip(t, d) if pointe * e > 0 and dans_le_triangle(sommets_t[p] - n * e, a, b, c)], default=0.0)


def dans_le_triangle(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
    det = d00 * d11 - d01 * d01
    if det < 1e-18:
        return False
    v, w = (d11 * d20 - d01 * d21) / det, (d00 * d21 - d01 * d20) / det
    return v >= 0 and w >= 0 and v + w <= 1


def classer(paires, tris_a, tris_b, sommets_a, sommets_b, meme_piece):
    """Écarte les triangles voisins, puis sépare contacts et pénétrations ; garde la profondeur et l'emprise."""
    contacts, penetrations, pire, points = 0, 0, 0.0, []
    for i, j in paires:
        ta, tb = tris_a[i], tris_b[j]
        if meme_piece and set(ta) & set(tb):
            continue
        profondeur = max(franchissement(ta, sommets_a, tb, sommets_b), franchissement(tb, sommets_b, ta, sommets_a))
        if profondeur <= TOLERANCE:
            contacts += 1
            continue
        penetrations += 1
        pire = max(pire, profondeur)
        points += [sommets_a[k] for k in ta]
    emprise = None
    if points:
        emprise = [[round(min(p[k] for p in points), 4) for k in range(3)], [round(max(p[k] for p in points), 4) for k in range(3)]]
    return {"contacts": contacts, "penetrations": penetrations, "profondeur_max": round(pire, 4), "emprise": emprise}


def controler(nom, groupe):
    pieces, manquantes = {}, []
    for piece, motifs in groupe["pieces"].items():
        objets = [o for o in bpy.data.objects if o.type == 'MESH' and any(fnmatch.fnmatchcase(o.name, m) for m in motifs)]
        if not objets:
            print(f"  {nom}/{piece} : MANQUANTE, aucun objet ne répond à {motifs}")
            manquantes.append(f"{nom}/{piece}")
            continue
        sommets, tris = triangles_du_monde(objets)
        pieces[piece] = (sommets, tris, BVHTree.FromPolygons(sommets, tris, all_triangles=True))
    resultats = []
    for piece, (sommets, tris, arbre) in pieces.items():
        r = classer(arbre.overlap(arbre), tris, tris, sommets, sommets, True)
        resultats.append({"groupe": nom, "a": piece, "b": piece, "sommets": len(sommets), "voulue": groupe["traversees"].get((piece, piece)), **r})
    for (pa, (sa, ta, aa)), (pb, (sb, tb, ab)) in combinations(pieces.items(), 2):
        r = classer(aa.overlap(ab), ta, tb, sa, sb, False)
        raison = groupe["traversees"].get((pa, pb)) or groupe["traversees"].get((pb, pa))
        resultats.append({"groupe": nom, "a": pa, "b": pb, "voulue": raison, **r})
    return resultats, manquantes


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sortie = args[args.index("--json") + 1] if "--json" in args else None
    noms = [a for a in args if not a.startswith("--") and a != sortie]
    noms = noms[0].split(",") if noms else [n for n, g in GROUPES.items() if not g.get("hors_du_temple")]
    inconnus = [n for n in noms if n not in GROUPES]
    if inconnus:
        print(f"intersections : groupe inconnu {inconnus}, connus {list(GROUPES)}")
        sys.exit(2)
    resultats, manquantes = [], []
    for n in noms:
        r, m = controler(n, GROUPES[n])
        resultats += r
        manquantes += m
    fautes = len(manquantes)
    for r in resultats:
        if not (r["contacts"] or r["penetrations"]):
            continue
        quoi = "dans la pièce" if r["a"] == r["b"] else f"contre {r['b']}"
        voulue = f"  (voulue : {r['voulue']})" if r.get("voulue") else ""
        print(f"  {r['groupe']}/{r['a']} {quoi} : {r['penetrations']} pénétrations (jusqu'à {r['profondeur_max'] * 1000:.0f} mm), "
              f"{r['contacts']} contacts{voulue}" + (f" ; emprise {r['emprise']}" if r["emprise"] else ""))
        if r["penetrations"] and not r.get("voulue"):
            fautes += 1
    if sortie:
        with open(sortie, "w") as f:
            json.dump({"tolerance": TOLERANCE, "manquantes": manquantes, "resultats": resultats}, f, ensure_ascii=False, indent=1)
    print("intersections : " + (f"ÉCHEC, {fautes} fautes ({len(manquantes)} pièces manquantes)" if fautes else "aucune pénétration"))
    sys.exit(1 if fautes else 0)


main()
