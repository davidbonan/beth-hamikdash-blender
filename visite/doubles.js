// Un figurant posé plusieurs fois : même maille et mêmes textures, chacun sa place, sa taille et son moment du geste.
// Quinze Léviim ne pèsent ainsi que ce que pèsent les visages qu'ils se partagent (`doubles` de <troupe>.json, écrit par beit_hamikdash_figures.py).
import { Matrix4 } from "three";
import { clone } from "three/addons/utils/SkeletonUtils.js";

export function poserLesDoubles(troupe, doubles) {
  for (const [nom, { de, deplacement }] of Object.entries(doubles)) {
    const double = clone(troupe.children.find(({ name }) => name === de));
    double.name = nom;
    double.applyMatrix4(new Matrix4().fromArray(deplacement));
    troupe.add(double);
  }
}

export function animerLesDoubles(melangeur, animations, doubles) {
  for (const [nom, { de, avance }] of Object.entries(doubles)) {
    const double = melangeur.getRoot().children.find(({ name }) => name === nom);
    melangeur.clipAction(animations.find(({ name }) => name === de), double).play().time = avance;
  }
}
