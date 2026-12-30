// Quand l'œil et la lumière se sont posés : l'image passe à une définition que la machine ne tiendrait pas en marche.
const POSE_S = 0.5;
// En mètres et en cosinus : le lissage du regard s'approche de sa consigne sans jamais l'atteindre.
const ECART_DE_VUE = 1e-4;
const ECART_DE_LUMIERE = 0.02;

export function guetterLeRepos(camera) {
  const vue = camera.matrixWorld.clone();
  let champ = camera.fov, lumiere = [], immobile = 0, repos = false;

  const vueChangee = () => camera.fov !== champ || camera.matrixWorld.elements.some((e, i) => Math.abs(e - vue.elements[i]) > ECART_DE_VUE);
  const lumiereChangee = (valeurs) => valeurs.some((v, i) => !(Math.abs(v - lumiere[i]) <= ECART_DE_LUMIERE));

  function reprendre() {
    vue.copy(camera.matrixWorld);
    champ = camera.fov;
    immobile = 0;
    repos = false;
  }

  return {
    get repos() { return repos; },
    reprendre,
    // `lumiere` : ce qui s'adapte encore après le dernier pas, chacun à l'ordre de l'unité ; au repos elle n'est plus jugée, l'image posée n'en dépend plus.
    suivre(dt, { occupe, lumiere: valeurs }) {
      camera.updateMatrixWorld();
      if (vueChangee() || (!repos && (occupe || lumiereChangee(valeurs)))) {
        reprendre();
        lumiere = valeurs;
      } else immobile += dt;
      repos = immobile >= POSE_S;
      return repos;
    },
  };
}
