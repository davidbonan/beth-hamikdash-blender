// Le décor ne bouge pas : sa carte d'ombre au soleil se garde, et ne se refait que lorsque la fenêtre glisse. Ce qui marche se trace par-dessus, à chaque image, sur une copie :
// refaite entière pour un seul cohen, elle coûtait deux fois l'image à un téléphone.
import * as THREE from "three";
import { grefferSurLesOmbres } from "./passe_des_ombres.js";
import { PROFIL } from "./qualite.js";

function paraitDansLaScene(maillage) {
  for (let o = maillage; o; o = o.parent) if (!o.visible) return false;
  return true;
}

/** `tuilesMobiles()` : ce que les niveaux de détail tracent à la place d'un maillage qui bouge ; `troupePres(point)` : leur ombre tombe-t-elle dans la fenêtre. */
export function ombresMobiles({ renderer, scene, soleil, tuilesMobiles, troupePres }) {
  const gl = renderer.getContext();
  const { shadow: ombre } = soleil;
  const confies = new Set();
  const position = new THREE.Vector3(), ancre = new THREE.Vector3();
  let decor = null, copie = null, demandee = false;

  const tampon = (carte) => renderer.properties.get(carte).__webglFramebuffer;
  const decorPerdu = () => decor === null || !tampon(decor);

  const mobiles = () => [...confies, ...tuilesMobiles()];
  function mobilesPres() {
    const troupe = troupePres(ancre);
    // Un marcheur n'est jamais coupé du cadre par three : loin de la fenêtre, on l'écarte ici.
    const estPres = (maillage) => (maillage.frustumCulled ? troupe : position.setFromMatrixPosition(maillage.matrixWorld).distanceTo(ancre) < PROFIL.ombres.portee);
    return mobiles().filter((maillage) => maillage.castShadow && estPres(maillage) && paraitDansLaScene(maillage));
  }

  function recopierLeDecor() {
    const { width, height } = decor;
    renderer.state.bindFramebuffer(gl.READ_FRAMEBUFFER, tampon(decor));
    renderer.state.bindFramebuffer(gl.DRAW_FRAMEBUFFER, tampon(ombre.map));
    gl.blitFramebuffer(0, 0, width, height, 0, 0, width, height, gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT, gl.NEAREST);
    renderer.state.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
  }

  let tracer = null;

  function tracerLeDecor(oeil) {
    const caches = mobiles().filter(({ visible }) => visible);
    for (const maillage of caches) maillage.visible = false;
    ombre.map = decor;
    ombre.needsUpdate = true;
    try {
      tracer([soleil], scene, oeil);
    } finally {
      for (const maillage of caches) maillage.visible = true;
    }
    decor = ombre.map;
  }

  // Three efface la carte avant d'y tracer : la copie du décor prend la place de l'effacement.
  function tracerPardessus(porteurs, oeil) {
    const effacer = renderer.clear;
    ombre.map = copie;
    ombre.needsUpdate = true;
    renderer.clear = recopierLeDecor;
    try {
      tracer([soleil], { visible: true, layers: scene.layers, children: porteurs }, oeil);
    } finally {
      renderer.clear = effacer;
    }
    copie = ombre.map;
  }

  // Un lot qu'on prépare n'est pas la scène : son ombre va sur la copie, la carte du décor reste.
  function tracerUnLot(lampes, lot, oeil) {
    ombre.map = copie;
    tracer(lampes, lot, oeil);
    copie = ombre.map;
    ombre.map = decor ?? copie;
  }

  grefferSurLesOmbres(renderer, (passe, lampes, vue, oeil) => {
    tracer = passe;
    const suspendues = !renderer.shadowMap.autoUpdate && !renderer.shadowMap.needsUpdate;
    if (suspendues || !lampes.includes(soleil)) return tracer(lampes, vue, oeil);
    if (vue !== scene) return tracerUnLot(lampes, vue, oeil);
    tracer(lampes.filter((lampe) => lampe !== soleil), vue, oeil);
    if (ombre.needsUpdate || decorPerdu()) tracerLeDecor(oeil);
    const porteurs = demandee ? mobilesPres() : [];
    demandee = false;
    if (porteurs.length) tracerPardessus(porteurs, oeil);
    else ombre.map = decor;
  });

  return {
    confier(maillages) { for (const maillage of maillages) confies.add(maillage); },
    oublier(maillages) { for (const maillage of maillages) confies.delete(maillage); },
    // À chaque image tracée pour l'œil : les sondes et les lots de préparation gardent le décor seul.
    demander(point) {
      ancre.copy(point);
      demandee = true;
    },
  };
}
