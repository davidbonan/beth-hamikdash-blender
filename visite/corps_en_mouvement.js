// Un corps qui va et vient, cohen en marche, passant ou servant : il a sa matière, donc sa lumière à lui, et rien ne l'écarte du cadre.
export function mettreEnMouvement(maillage) {
  Object.assign(maillage, { material: maillage.material.clone(), frustumCulled: false, castShadow: true, receiveShadow: true, raycast() {} });
  // Elle ne sert qu'au tri : absente, three la calculait os par os au premier tracé, un dixième de seconde par corps sur un iPhone.
  if (maillage.isSkinnedMesh) maillage.boundingSphere = maillage.geometry.boundingSphere;
}
export const mettreLaFigureEnMouvement = (figure) => figure.traverse((o) => { if (o.isMesh) mettreEnMouvement(o); });
