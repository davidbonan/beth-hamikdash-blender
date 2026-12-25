"""python3 modele/beit_hamikdash_partage.py [--verifier] — écrit visite/partage.js ; avec --verifier, code 1 s'il n'est plus à jour.

Ce que Blender et la visite doivent tenir pour égal, chiffré une seule fois côté Python : l'ama, l'appareil de la pierre
(blockout/primitives/appareil.py), le martelage des métaux (facture_des_metaux.py), les cotes du Mizbea'h
(blockout/cotes_du_mizbeach.py), le soleil, le ciel et les lampes (sources_de_lumiere.py). Le repère des cotes est
(x, z) = (X, -Y) en amot ; les sources de lumière sont déjà en repère three.
"""
import json
import pathlib
import sys

MODELE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(MODELE))
from blockout import cotes_du_mizbeach as mizbeach  # noqa: E402
from blockout.primitives import appareil  # noqa: E402
from blockout.primitives.facture_des_metaux import MARTELAGE  # noqa: E402
from blockout.primitives.parametres import AMA, Z_MAARAKHA, Z_YESSOD  # noqa: E402
import sources_de_lumiere as lumiere  # noqa: E402

SORTIE = MODELE.parent / "visite" / "partage.js"


def centre_et_demi_cote(xa, xb, ya, yb):
    return [(xa + xb) / 2, -(ya + yb) / 2, (xb - xa) / 2]


def rapport_au_blanc(teinte):
    """La teinte rapportée au marbre blanc, seule couleur que le .glb emporte."""
    return [canal / blanc for canal, blanc in zip(teinte, appareil.MARMARA.clair)]


def partage():
    return {
        "AMA": AMA,
        "APPAREIL": {
            "assise": appareil.ASSISE, "assiseHerode": appareil.ASSISE_HERODE, "otem": appareil.H_OTEM, "longueurs": list(appareil.PIERRE_LONG),
            "joint": appareil.JOINT, "lisere": appareil.LISERE, "jointMarbre": appareil.JOINT_MARBRE, "lisereMarbre": appareil.LISERE_MARBRE,
            "rovadDalle": appareil.ROVAD_DALLE, "jointDalle": appareil.JOINT_DALLE, "creuxDalle": appareil.CREUX_DALLE,
            "ombreJoint": list(appareil.OMBRE_JOINT), "fondDuJoint": list(appareil.FOND_DU_JOINT),
            "coulureEntretenue": appareil.COULURE_ENTRETENUE, "coulureExposee": appareil.COULURE_EXPOSEE,
            "marbreProfond": rapport_au_blanc(appareil.MARMARA.profond),
            "vague": {"teintes": [[place, rapport_au_blanc(teinte)] for place, teinte in appareil.VAGUE], "hauteur": appareil.HAUTEUR_DE_VAGUE,
                      "rives": [list(rive) for rive in appareil.RIVES], "ecart": appareil.ECART_DES_PIERRES},
            "bancs": [list(banc) for banc in appareil.BANCS_CALCAIRE],
            "finitions": [dict(zip(("pas", "lit", "force", "couche", "fin", "strie", "relief", "lustre"), fini)) for fini in appareil.FINITIONS],
        },
        "MARTELAGE": MARTELAGE,
        "MIZBEACH": {
            "nordEst": [mizbeach.MX1, -mizbeach.MY1], "sudOuest": [mizbeach.MX0, -mizbeach.MY0],
            "retrait": mizbeach.RETRAIT_MIZBEACH, "zYessod": Z_YESSOD, "zSikra": mizbeach.Z_SIKRA, "zMaarakha": Z_MAARAKHA,
            "maarakhot": {"gedola": centre_et_demi_cote(*mizbeach.GEDOLA),
                          **{nom: centre_et_demi_cote(*cotes) for nom, *cotes in mizbeach.MAARAKHOT_DE_GZIRIN}},
        },
        "SOLEIL": {"direction": list(lumiere.SOLEIL), "couleur": lumiere.SOLEIL_COULEUR, "intensite": lumiere.SOLEIL_FORCE},
        "CIEL": lumiere.CIEL,
        "HALO_DU_SOLEIL": list(lumiere.HALO_DU_SOLEIL),
        "LAMPES": lumiere.LAMPES,
        "SOUFFLE_DES_BRAISES": lumiere.SOUFFLE_DES_BRAISES,
        "LUEURS_DE": lumiere.LUEURS_DE,
    }


def module_js():
    lignes = ["// Écrit par modele/beit_hamikdash_partage.py : ne pas modifier à la main. Cotes en amot, couleurs en entier RVB."]
    lignes += [f"export const {nom} = {json.dumps(valeur, ensure_ascii=False)};" for nom, valeur in partage().items()]
    return "\n".join(lignes) + "\n"


def ecrire_le_partage():
    SORTIE.write_text(module_js(), encoding="utf-8")


def main():
    if "--verifier" in sys.argv:
        a_jour = SORTIE.exists() and SORTIE.read_text(encoding="utf-8") == module_js()
        print("partage à jour" if a_jour else f"{SORTIE.name} à regénérer : python3 modele/beit_hamikdash_partage.py")
        sys.exit(0 if a_jour else 1)
    ecrire_le_partage()
    print(f"{SORTIE.relative_to(MODELE.parent)} écrit")


if __name__ == "__main__":
    main()
