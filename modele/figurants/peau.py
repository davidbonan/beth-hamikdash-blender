import bpy
from io_scene_gltf2.blender.com.material_helpers import create_settings_group, get_gltf_node_name

from .cuisson import Plateau, cuire, ecrire, image_a_cuire, pixels

# Orbites, narines, oreilles, entre les doigts : ce que le corps cache de lui-même, pas l'ombre d'un bras posé.
PORTEE_DU_CREUX = 0.15
# Cuit tel quel, le creux ne fonçait que l'oreille : creusé d'une puissance, l'orbite et la narine se lisent à l'ombre.
CONTRASTE = 3.0

_creux = None


def _cuire_le_creux(humain):
    h = humain
    cuite = image_a_cuire("peau_creux_cuite", (1.0, 1.0, 1.0, 1.0))
    with Plateau([h.corps, *h.accessoires], PORTEE_DU_CREUX):
        cuire("AO", h.corps, cuite, [])
    creux = pixels(cuite)[..., :3] ** CONTRASTE
    bpy.data.images.remove(cuite)
    return ecrire("Peau_creux", creux, True)


def _sortie_gltf():
    # Le groupe entier de l'extension : l'import d'un GLB le réemploie, et tombe sur une entrée absente.
    return bpy.data.node_groups.get(get_gltf_node_name()) or create_settings_group(get_gltf_node_name())


# Les corps MakeHuman partagent leurs UV : le creux du premier, cuit une fois, sert à tous.
def creuser_la_peau(humain):
    global _creux
    if _creux is None:
        _creux = _cuire_le_creux(humain)
    for mat in humain.corps.data.materials:
        arbre = mat.node_tree
        image = arbre.nodes.new("ShaderNodeTexImage")
        image.image = _creux
        sortie = arbre.nodes.new("ShaderNodeGroup")
        sortie.node_tree = _sortie_gltf()
        arbre.links.new(image.outputs["Color"], sortie.inputs["Occlusion"])
