// La jupe d'une tunique tombe de la taille : les jambes la poussent, l'air la retient, et rien d'elle ne passe à travers un genou.
// Ses colonnes d'os viennent de modele/figurants/jupe.py ; un maillage qui n'en a pas garde sa robe telle quelle.
import * as THREE from "three";

const OS_DE_LA_JUPE = /^jupe_(\d+)_(\d+)$/;
// Plusieurs corps d'un même fichier : le chargeur numérote les os des suivants.
const OS_UTILES = /^(jupe_\d+_\d+|Root|pelvis|(?:thigh|calf|foot|lowerarm|hand)_[lr])(_\d+)?$/;
const PESANTEUR = 9.81;
const AIR = 0.9;                   // 1/s : la course la rejette en arrière
const AMORTI = 7;                  // 1/s : ce qu'elle perd de son propre balancement
const FORME = 5;                   // 1/s : ses plis la ramènent à sa coupe
const LARGEUR_MAX = 1.3;           // d'une colonne à l'autre, de fois l'écart au repos
const VERS_LE_MEMBRE = 0.5;        // part du chemin de côté que fait un pan poussé : il enveloppe la jambe au lieu de faire une boîte
const RETOMBEE = 0.03;             // m
const EPAISSEUR = 0.012;           // m : le lin posé par terre
// Verticale de celui de ses mollets qui l'est le plus : accroupi, sa robe tombe encore ; à genoux ou prosterné, elle est prise sous lui et suit ses jambes.
const SUR_SES_PIEDS = 0.62, A_GENOUX = 0.25;
// Un seul genou à terre retient sa moitié de la robe ; celui d'un coureur, le mollet à plat lui aussi, passe bien plus haut.
const GENOU_A_TERRE = 0.16, GENOU_LEVE = 0.32;   // m
// Verticale de sa cuisse la plus droite : les deux levées, le devant de la robe se couche sur elles, et ne pend plus que des genoux.
const CUISSE_DROITE = 0.65, CUISSE_COUCHEE = 0.30;
// Une seule levée jusqu'à l'horizontale, un pied loin devant l'autre : la robe s'y couche de ce côté-là. Une course ou une marche n'y montent pas.
const SEULE_DROITE = 0.55, SEULE_COUCHEE = 0.28;
// D'un nœud à l'autre, une robe couchée sur la cuisse couperait à travers le genou plié : elle s'avance avec lui, et fait tente dans son creux.
const AVANCE_DU_GENOU = 0.19, EVASE = 0.06, PRES_DU_GENOU = 0.30;   // m
const DANS_LE_CREUX = -1.2;        // de fois cette avance, et plus rien quand le mollet touche la cuisse
const PLIS_AU_SOL = 0.6;           // part de sa longueur que garde un pan arrêté par le sol
const SUR_LES_JAMBES = ["pelvis", "thigh_l", "calf_l", "thigh_r", "calf_r"];
const DE_LA_TAILLE_A_LA_CUISSE = 0.14, AU_DESSUS_DE_LA_HANCHE = 0.06, AUTOUR_DU_GENOU = 0.07, ENTRE_LES_JAMBES = 0.09;   // m
const PAS_MAX = 1 / 20;            // s
// Rayons d'une cuisse, d'un genou et d'une cheville, le creux des plis compris.
const HANCHE = 0.09, GENOU = 0.102, CHEVILLE = 0.096, TALON = 0.10;
const SEGMENTS = [["thigh_l", "calf_l", HANCHE, GENOU], ["calf_l", "foot_l", GENOU, CHEVILLE], ["thigh_r", "calf_r", HANCHE, GENOU], ["calf_r", "foot_r", GENOU, CHEVILLE]];
// Un avant-bras qui plonge entre les genoux enfonce le lin tendu de l'un à l'autre, sur une main de large.
const AVANT_BRAS = 0.055, JUSQU_AUX_DOIGTS = 1.4, SOUS_LE_BRAS = 0.09, A_COTE_DU_BRAS = 0.22, ENFONCE_AU_PLUS = 0.20;   // m, sauf la longueur, de fois l'os
const ENTRE_LES_CUISSES = 0.07, SUR_LA_CUISSE = 0.15;   // m, de l'axe du corps à la colonne, debout : sur la cuisse, le lin n'a pas où s'enfoncer
const RELACHE = 9, REPIT_MAX = 5;   // m, images : tous les neuf mètres, elle peut attendre une image de plus
const PASSES = 2, ETIREMENT = 1.06, SANS_REBOND = 0.75, PRES_DE_LA_TAILLE = 0.3, ETALE = 0.3;
// Couché sur le mollet d'un coureur, un pan glissait sur lui-même jusqu'au genou et rendait la jambe nue : le lin plisse, il ne rentre pas en lui.
const TASSE_AU_PLUS = 0.85;        // de fois sa longueur, debout ; accroupi, le sol l'arrête et il s'y tasse

function osDe(figure) {
  let peau = null;
  figure.traverse((o) => { if (o.isSkinnedMesh) peau ??= o; });
  if (!peau) return null;
  const { bones, boneInverses } = peau.skeleton, parNom = new Map();
  bones.forEach((os, i) => parNom.set(os.name.match(OS_UTILES)?.[1] ?? os.name, { os, repos: boneInverses[i].clone().invert() }));
  return parNom;
}

const lisse = (x) => THREE.MathUtils.smoothstep(x, 0, 1);

const partDesCuisses = ({ x }, lieu) => {
  const gauche = lisse((x * Math.sign(lieu("thigh_l").x) / ENTRE_LES_JAMBES + 1) / 2);
  return [gauche, 1 - gauche];
};

/** Ce qu'un point de la robe doit au bassin, aux cuisses et aux mollets, dans l'ordre de `SUR_LES_JAMBES` : les poids de `genere.plier_la_robe`. */
function partsDesJambes(point, lieu) {
  const cuisse = lisse((lieu("thigh_l").y + AU_DESSUS_DE_LA_HANCHE - point.y) / DE_LA_TAILLE_A_LA_CUISSE);
  const mollet = lisse((lieu("calf_l").y + AUTOUR_DU_GENOU - point.y) / (2 * AUTOUR_DU_GENOU));
  return [1 - cuisse, ...partDesCuisses(point, lieu).flatMap((part) => [cuisse * part * (1 - mollet), cuisse * part * mollet])];
}

/** Rend `tomber(dt)`, à appeler le corps posé, ou null ; `dt` infini la laisse pendre d'un coup, là où on vient de le poser. */
export function jupeDe(figure) {
  const os = osDe(figure);
  const noms = os ? [...os.keys()].map((nom) => nom.match(OS_DE_LA_JUPE)).filter(Boolean) : [];
  if (!noms.length) return null;
  const colonnes = 1 + Math.max(...noms.map(([, c]) => Number(c))), rangs = 1 + Math.max(...noms.map(([, , r]) => Number(r)));
  const cle = (c, r) => `jupe_${String(c).padStart(2, "0")}_${r}`;
  const racine = os.get("Root"), bassin = os.get("pelvis"), versLeRepos = racine.repos.clone().invert();
  const porteurs = SUR_LES_JAMBES.map((nom) => os.get(nom)), lieu = (nom) => new THREE.Vector3().setFromMatrixPosition(os.get(nom).repos);
  for (const porteur of porteurs) Object.assign(porteur, { deboutInverse: new THREE.Quaternion().setFromRotationMatrix(porteur.repos).invert(), tourne: new THREE.Quaternion() });
  const membres = SEGMENTS.map(([haut, bas, ...rayons]) => ({ haut: os.get(haut), bas: os.get(bas).os, rayons, bout: bas.startsWith("foot"), a: new THREE.Vector3(), b: new THREE.Vector3(), avance: new THREE.Vector3(), normales: [] }));

  const avantBras = ["l", "r"].map((cote) => ({ coude: os.get(`lowerarm_${cote}`)?.os, main: os.get(`hand_${cote}`)?.os, a: new THREE.Vector3(), b: new THREE.Vector3(), versLeCorps: new THREE.Vector3() })).filter(({ coude, main }) => coude && main);

  const v = new THREE.Vector3(), w = new THREE.Vector3(), n = new THREE.Vector3(), dessus = new THREE.Vector3(), dessous = new THREE.Vector3(), q = new THREE.Quaternion(), parent = new THREE.Quaternion();
  const tour = new THREE.Quaternion(), somme = new THREE.Quaternion();
  const pose = new THREE.Matrix4(), rotation = new THREE.Quaternion(), rien = new THREE.Vector3(), echelle = new THREE.Vector3();

  // Au repos, dans le repère du squelette : les nœuds, l'ourlet compris, et vers où chaque colonne regarde.
  const pans = Array.from({ length: colonnes }, (_, c) => {
    const noeuds = Array.from({ length: rangs }, (_, r) => new THREE.Vector3().setFromMatrixPosition(os.get(cle(c, r)).repos));
    noeuds.push(noeuds[rangs - 1].clone().multiplyScalar(2).sub(noeuds[rangs - 2]));
    return {
      noeuds,
      os: Array.from({ length: rangs }, (_, r) => ({ os: os.get(cle(c, r)).os, repos: new THREE.Quaternion().setFromRotationMatrix(os.get(cle(c, r)).repos) })),
      segments: noeuds.slice(1).map((noeud, r) => noeud.clone().sub(noeuds[r])),
      attache: noeuds[0].clone().applyMatrix4(bassin.repos.clone().invert()),
      pend: Array.from({ length: rangs }, () => new THREE.Vector3()),
      p: Array.from({ length: rangs + 1 }, () => new THREE.Vector3()),
      avant: Array.from({ length: rangs + 1 }, () => new THREE.Vector3()),
      libre: Array.from({ length: rangs + 1 }, () => new THREE.Vector3()),
      ecart: new THREE.Vector3(),
      dehors: new THREE.Vector3(),
      jambes: noeuds.map((noeud) => partsDesJambes(noeud, lieu).map((part, k) => ({ part, ou: noeud.clone().applyMatrix4(porteurs[k].repos.clone().invert()) }))),
      cotes: partDesCuisses(noeuds[1], lieu),
      creuse: 1 - THREE.MathUtils.smoothstep(Math.abs(noeuds[1].x), ENTRE_LES_CUISSES, SUR_LA_CUISSE),
      auGenou: noeuds.map(({ y }) => lisse(1 - Math.abs(y - lieu("calf_l").y) / PRES_DU_GENOU)),
      surElles: noeuds.map(() => new THREE.Vector3()),
      portee: noeuds.map(() => 0),
    };
  });
  const bas = pans[0].segments[0].clone().normalize();
  for (let r = 0; r <= rangs; r++) {
    const centre = pans.reduce((somme, { noeuds }) => somme.add(noeuds[r]), new THREE.Vector3()).divideScalar(colonnes);
    for (const pan of pans) pan.dehors.add(v.copy(pan.noeuds[r]).sub(centre));
  }
  pans.reduce((somme, { segments }) => segments.reduce((s, un) => s.add(un), somme), bas.set(0, 0, 0)).normalize();
  for (const pan of pans) pan.dehors.addScaledVector(bas, -pan.dehors.dot(bas)).normalize();
  for (const membre of membres) {
    const auRepos = new THREE.Quaternion().setFromRotationMatrix(membre.haut.repos).invert();
    membre.dehors = pans.map(({ dehors }) => dehors.clone().applyQuaternion(auRepos));
    membre.normales = pans.map(() => new THREE.Vector3());
    membre.entre = pans.map(() => new THREE.Vector3());
    membre.seuils = pans.map(() => 0);
    membre.seuilsEntre = pans.map(() => 0);
  }
  const ecarts = Array.from({ length: rangs + 1 }, (_, r) => pans.map(({ noeuds }, c) => noeuds[r].distanceTo(pans[(c + 1) % colonnes].noeuds[r])));

  let grandeur = 1, posee = false, sol = 0, pliee = 0, tasse = 0;
  const cuisses = membres.filter(({ bout }) => !bout), mollets = membres.filter(({ bout }) => bout);
  const verticale = ({ a, b }) => (a.y - b.y) / a.distanceTo(b), leMieuxDebout = (siens) => Math.max(...siens.map(verticale));

  // Le long de cette normale, un tissu tout entier au-delà ne touche pas le membre.
  const seuilDe = ({ a, b, rayons }, normale) => Math.max(a.dot(normale), b.dot(normale)) + Math.max(...rayons) * grandeur;

  function relever() {
    for (const { haut, bas: suivant } of membres) {
      haut.os.updateWorldMatrix(true, false);
      suivant.updateWorldMatrix(false, false);
    }
    pose.multiplyMatrices(racine.os.matrixWorld, versLeRepos).decompose(rien, rotation, echelle);
    grandeur = echelle.x;
    for (const membre of membres) {
      membre.a.setFromMatrixPosition(membre.haut.os.matrixWorld);
      membre.b.setFromMatrixPosition(membre.bas.matrixWorld);
      membre.haut.os.matrixWorld.decompose(rien, q, echelle);
      membre.dehors.forEach((dehors, c) => membre.normales[c].copy(dehors).applyQuaternion(q));
      membre.entre.forEach((normale, c) => normale.addVectors(membre.normales[c], membre.normales[(c + 1) % colonnes]).normalize());
      membre.normales.forEach((normale, c) => { membre.seuils[c] = seuilDe(membre, normale); });
      membre.entre.forEach((normale, c) => { membre.seuilsEntre[c] = seuilDe(membre, normale); });
    }
    sol = v.setFromMatrixPosition(racine.os.matrixWorld).y;
    const aPlat = (droit) => 1 - THREE.MathUtils.smoothstep(droit, A_GENOUX, SUR_SES_PIEDS);
    pliee = aPlat(leMieuxDebout(mollets));
    cuisses.forEach((cuisse, k) => { cuisse.aTerre = aPlat(verticale(mollets[k])) * (1 - THREE.MathUtils.smoothstep((cuisse.b.y - sol) / grandeur, GENOU_A_TERRE, GENOU_LEVE)); });
    const accroupi = 1 - THREE.MathUtils.smoothstep(leMieuxDebout(cuisses), CUISSE_COUCHEE, CUISSE_DROITE);
    for (const cuisse of cuisses) cuisse.couchee = Math.max(accroupi, 1 - THREE.MathUtils.smoothstep(verticale(cuisse), SEULE_COUCHEE, SEULE_DROITE));
    tasse = TASSE_AU_PLUS * (1 - Math.max(pliee, ...cuisses.map(({ couchee }) => couchee)));
    cuisses.forEach((cuisse, k) => {
      const { a: hanche, b: genou } = cuisse, cheville = mollets[k].b;
      const pli = (1 - v.subVectors(genou, hanche).normalize().dot(w.subVectors(cheville, genou).normalize())) / 2;
      cuisse.creux = DANS_LE_CREUX * (1 - pli);
      cuisse.evase = pli * EVASE * grandeur;
      cuisse.avance.copy(genou).addScaledVector(hanche, -0.5).addScaledVector(cheville, -0.5).normalize().multiplyScalar(pli * AVANCE_DU_GENOU * grandeur);
    });
    for (const pan of pans) {
      pan.p[0].copy(pan.attache).applyMatrix4(bassin.os.matrixWorld);
      pan.segments.forEach((segment, r) => pan.pend[r].copy(segment).applyQuaternion(rotation).multiplyScalar(grandeur));
    }
  }

  function mesurerCeQueLesJambesPortent() {
    pans.forEach(({ jambes, surElles, portee, cotes, auGenou }, c) => {
      const aGenoux = Math.max(pliee, cuisses.reduce((somme, { aTerre }, k) => somme + cotes[k] * aTerre, 0));
      const surLaCuisse = cuisses.reduce((somme, { couchee, normales }, k) => somme + cotes[k] * couchee * THREE.MathUtils.smoothstep(normales[c].y, 0.2, 0.7), 0);
      const devantOuDerriere = cuisses.map(({ avance, creux, normales }) => THREE.MathUtils.lerp(creux, 1, THREE.MathUtils.smoothstep(normales[c].dot(v.copy(avance).normalize()), -0.6, 0)));
      for (let r = 1; r <= rangs; r++) {
        portee[r] = Math.max(aGenoux, r < rangs ? surLaCuisse : 0);
        if (portee[r] === 0) continue;
        surElles[r].set(0, 0, 0);
        jambes[r].forEach(({ part, ou }, k) => { if (part > 0) surElles[r].addScaledVector(v.copy(ou).applyMatrix4(porteurs[k].os.matrixWorld), part); });
        cuisses.forEach(({ avance, evase, normales }, k) => {
          const part = cotes[k] * auGenou[r];
          surElles[r].addScaledVector(avance, part * devantOuDerriere[k]).addScaledVector(normales[c], part * evase);
        });
        surElles[r].y = Math.max(surElles[r].y, sol + EPAISSEUR);
      }
    });
  }

  function suivreLesJambes() {
    for (const { p, surElles, portee } of pans) for (let r = 1; r <= rangs; r++) if (portee[r] > 0) p[r].lerp(surElles[r], portee[r]);
  }

  // Ce que le sol arrête s'étale au lieu d'entrer dans la pierre.
  function poserAuSol({ p, segments, dehors }, r) {
    if (p[r].y >= sol + EPAISSEUR) return;
    p[r].y = sol + EPAISSEUR;
    const long = segments[r - 1].length() * grandeur * PLIS_AU_SOL, tombe = Math.max(p[r - 1].y - p[r].y, 0);
    if (tombe >= long) return;
    v.subVectors(p[r], p[r - 1]).setY(0);
    const manque = Math.sqrt(long * long - tombe * tombe) - v.length();
    if (manque > 0) p[r].addScaledVector(v.addScaledVector(w.copy(dehors).applyQuaternion(rotation), 0.05).setY(0).normalize(), manque);
  }

  function pendreDUnCoup() {
    for (const { p, avant, pend } of pans) {
      for (let r = 1; r <= rangs; r++) p[r].copy(p[r - 1]).add(pend[r - 1]);
      p.forEach((noeud, r) => avant[r].copy(noeud));
    }
  }

  function laisserAller(dt) {
    const garde = Math.exp(-dt * AMORTI), air = Math.exp(-dt * AIR), forme = 1 - Math.exp(-dt * FORME);
    for (const { p, avant, pend } of pans) {
      // Ce qu'a fait sa taille depuis la dernière image : elle emporte le pan, qui ne balance que de ce qu'il a en plus.
      w.subVectors(p[0], avant[0]);
      for (let r = 1; r <= rangs; r++) {
        v.subVectors(p[r], avant[r]).sub(w).multiplyScalar(garde).add(w).multiplyScalar(air);
        avant[r].copy(p[r]);
        p[r].add(v);
        p[r].y -= PESANTEUR * dt * dt;
        p[r].lerp(v.copy(p[r - 1]).add(pend[r - 1]), forme);
      }
      avant[0].copy(p[0]);
    }
  }

  const retenir = (p, haut, longueur, auPlus = longueur) => {
    v.subVectors(p, haut);
    const d = v.length(), voulue = THREE.MathUtils.clamp(d, longueur * tasse, auPlus);
    if (d !== voulue && d > 1e-4) p.copy(haut).addScaledVector(v, voulue / d);
  };

  function tenirEnsemble(r) {
    for (let c = 0; c < colonnes; c++) {
      const a = pans[c].p[r], b = pans[(c + 1) % colonnes].p[r], large = ecarts[r][c] * LARGEUR_MAX * grandeur;
      v.subVectors(b, a);
      const d = v.length();
      if (d <= large) continue;
      v.multiplyScalar((d - large) / d / 2);
      a.add(v);
      b.sub(v);
    }
  }

  // Où le tissu [p, q] et l'axe du membre sont le plus près : `le` le long du tissu, `du` le long du membre.
  const pres = { le: 0, du: 0 };
  function rapprocher(p, q, { a, b }) {
    v.subVectors(q, p);
    w.subVectors(b, a);
    n.subVectors(p, a);
    const vv = v.lengthSq(), ww = w.lengthSq(), vw = v.dot(w), vn = v.dot(n), wn = w.dot(n), det = vv * ww - vw * vw;
    pres.le = det > 1e-8 ? THREE.MathUtils.clamp((vw * wn - vn * ww) / det, 0, 1) : 0;
    pres.du = THREE.MathUtils.clamp((vw * pres.le + wn) / ww, 0, 1);
    pres.le = THREE.MathUtils.clamp((vw * pres.du - vn) / vv, 0, 1);
    n.addScaledVector(v, pres.le).addScaledVector(w, -pres.du);
  }

  // Du point du segment [a, b] le plus proche de `p` jusqu'à lui.
  function ecartAuSegment(p, a, b) {
    w.subVectors(b, a);
    n.subVectors(p, a);
    return n.addScaledVector(w, -THREE.MathUtils.clamp(n.dot(w) / w.lengthSq(), 0, 1));
  }

  // Le pan reste du côté du membre qu'il couvre, même quand le mollet passe à l'horizontale. Rend de combien il faut l'écarter ; `n` va du membre au tissu.
  function manqueEntre(p, q, membre, normale) {
    rapprocher(p, q, membre);
    if (pres.du === 0) return 0;
    // Au-delà de la cheville, il n'y a plus que le talon.
    if (pres.du === 1 && membre.bout && n.lengthSq() > (TALON * grandeur) ** 2) return 0;
    const [large, etroit] = membre.rayons;
    // Devant un genou levé, le pan pend au lieu de monter par-dessus.
    if (pres.du === 1 && !membre.bout) return Math.max(etroit * grandeur - n.length(), 0);
    return Math.max((large + (etroit - large) * pres.du) * grandeur - n.dot(normale), 0);
  }

  // Ce que chaque bout du tissu prend de l'écart ; la taille ne bouge pas.
  function partager(manque, r) {
    const bas = r > 1 ? pres.le : Math.max(pres.le - PRES_DE_LA_TAILLE, 0), haut = r > 1 ? 1 - bas : 0, poids = Math.max(bas * bas + haut * haut, 0.2);
    return [Math.min(haut / poids, 1.5) * manque, Math.min(bas / poids, 1.5) * manque];
  }

  // Passé le genou, l'ourlet d'un pan couché pend devant le mollet : la cuisse ne le soulève plus.
  const poussee = ({ bout }, portee, r) => bout || r < rangs ? 1 : 1 - portee[r - 1];

  function pousserLePan({ p, portee }, c, r) {
    for (const membre of membres) {
      const normale = membre.normales[c];
      if (Math.min(p[r - 1].dot(normale), p[r].dot(normale)) >= membre.seuils[c]) continue;
      const manque = manqueEntre(p[r - 1], p[r], membre, normale) * poussee(membre, portee, r);
      if (manque === 0) continue;
      const [enHaut, enBas] = partager(manque, r), bas = pres.le;
      p[r - 1].addScaledVector(normale, enHaut);
      p[r].addScaledVector(normale, enBas);
      n.addScaledVector(normale, -n.dot(normale));
      const cote = n.length();
      if (cote > 1e-4) p[r].addScaledVector(n, -Math.min(manque * VERS_LE_MEMBRE, cote) * bas / cote);
    }
  }

  // Une jambe passe entre deux colonnes comme sous l'une d'elles.
  function pousserEntre(r, c) {
    const { p: a, portee } = pans[c], b = pans[(c + 1) % colonnes].p;
    for (const membre of membres) {
      const normale = membre.entre[c];
      dessus.addVectors(a[r - 1], b[r - 1]).multiplyScalar(0.5);
      dessous.addVectors(a[r], b[r]).multiplyScalar(0.5);
      if (Math.min(dessus.dot(normale), dessous.dot(normale)) >= membre.seuilsEntre[c]) continue;
      const manque = manqueEntre(dessus, dessous, membre, normale) * poussee(membre, portee, r);
      if (manque === 0) continue;
      const [enHaut, enBas] = partager(manque, r);
      for (const p of [a, b]) {
        p[r - 1].addScaledVector(normale, enHaut);
        p[r].addScaledVector(normale, enBas);
      }
    }
  }

  // Un pan soulevé seul se retournait en cornet : ce qui l'écarte de sa chute se partage avec ses voisins.
  function etaler(r) {
    for (const { p, pend, ecart } of pans) {
      ecart.subVectors(p[r], p[0]);
      for (let k = 0; k < r; k++) ecart.sub(pend[k]);
    }
    pans.forEach(({ p, ecart }, c) => {
      const moyenne = v.addVectors(pans[(c + 1) % colonnes].ecart, pans[(c + colonnes - 1) % colonnes].ecart).multiplyScalar(0.5);
      p[r].addScaledVector(moyenne.sub(ecart), ETALE);
    });
  }

  // Un genou plus haut que la taille y porte la robe ; sinon elle ne fait que descendre.
  const plafond = ({ p, surElles, portee }, r, retombee) => Math.max(p[r - 1].y - retombee, portee[r] > 0 ? surElles[r].y : -Infinity);

  function contraindre() {
    for (const { p, libre } of pans) p.forEach((noeud, r) => libre[r].copy(noeud));
    for (let passe = 0; passe < PASSES; passe++) {
      for (let r = 1; r <= rangs; r++) {
        etaler(r);
        tenirEnsemble(r);
        for (const pan of pans) {
          const { p, segments } = pan;
          retenir(p[r], p[r - 1], segments[r - 1].length() * grandeur);
          // Relevé par un talon, un pan se couche sur le mollet : il ne se retourne pas au-dessus de sa propre attache.
          p[r].y = Math.min(p[r].y, plafond(pan, r, RETOMBEE));
        }
      }
      for (let r = 1; r <= rangs; r++) for (let c = 0; c < colonnes; c++) {
        pousserLePan(pans[c], c, r);
        pousserEntre(r, c);
      }
    }
    for (const pan of pans) for (let r = 1; r <= rangs; r++) {
      const { p, segments, libre, avant } = pan;
      retenir(p[r], p[r - 1], segments[r - 1].length() * grandeur, segments[r - 1].length() * grandeur * ETIREMENT);
      p[r].y = Math.min(p[r].y, plafond(pan, r, 0));
      poserAuSol(pan, r);
      // Une jambe repousse le lin, elle ne le lance pas.
      avant[r].addScaledVector(v.subVectors(p[r], libre[r]), SANS_REBOND);
    }
  }

  // De `p` vers le corps, le chemin libre avant la chair d'une cuisse, au plus `voulu`.
  function cheminLibre(p, vers, voulu) {
    let fait = 0;
    for (let pas = 0; pas < 4 && fait < voulu; pas++) {
      dessus.copy(p).addScaledVector(vers, fait);
      const libre = Math.min(...cuisses.map(({ a, b }) => ecartAuSegment(dessus, a, b).length())) - GENOU * grandeur;
      if (libre <= 0) return fait;
      fait = Math.min(fait + libre, voulu);
    }
    return fait;
  }

  function enfoncerSousLesBras() {
    if (!cuisses.some(({ couchee }) => couchee > 0)) return;
    for (const { coude, main, a, b, versLeCorps } of avantBras) {
      main.updateWorldMatrix(true, false);
      a.setFromMatrixPosition(coude.matrixWorld);
      b.setFromMatrixPosition(main.matrixWorld).sub(a).multiplyScalar(JUSQU_AUX_DOIGTS).add(a);
      versLeCorps.setFromMatrixPosition(bassin.os.matrixWorld).sub(a);
      v.subVectors(b, a).normalize();
      versLeCorps.addScaledVector(v, -versLeCorps.dot(v)).normalize();
      for (const { p, avant, creuse } of pans) for (let r = 1; creuse > 0 && r < rangs; r++) {
        const ecart = ecartAuSegment(p[r], a, b), devant = ecart.dot(versLeCorps), manque = AVANT_BRAS * grandeur - devant;
        if (manque <= 0) continue;
        const deCote = Math.sqrt(Math.max(ecart.lengthSq() - devant * devant, 0)) / grandeur;
        const voulu = Math.min(manque, ENFONCE_AU_PLUS * grandeur) * creuse * (1 - THREE.MathUtils.smoothstep(deCote, SOUS_LE_BRAS, A_COTE_DU_BRAS));
        const enfonce = cheminLibre(p[r], versLeCorps, voulu);
        p[r].addScaledVector(versLeCorps, enfonce);
        avant[r].addScaledVector(versLeCorps, enfonce);
      }
    }
  }

  // Couchée sur un mollet replié, la robe a tourné de plus d'un demi-tour depuis sa chute : il faut savoir par où.
  function tourDesJambes(jambes) {
    somme.set(0, 0, 0, 0);
    jambes.forEach(({ part }, k) => {
      const { tourne } = porteurs[k], sens = somme.dot(tourne) < 0 ? -part : part;
      somme.set(somme.x + tourne.x * sens, somme.y + tourne.y * sens, somme.z + tourne.z * sens, somme.w + tourne.w * sens);
    });
    return somme.normalize();
  }

  function habiller() {
    bassin.os.matrixWorld.decompose(rien, parent, echelle);
    const taille = parent.clone();
    if (pans.some(({ portee }) => portee.some(Boolean))) for (const { os: { matrixWorld }, deboutInverse, tourne } of porteurs) {
      matrixWorld.decompose(rien, tourne, echelle);
      tourne.multiply(deboutInverse);
    }
    for (const { p, segments, jambes, portee, os: siens } of pans) {
      parent.copy(taille);
      siens.forEach(({ os: un, repos }, r) => {
        v.subVectors(p[r + 1], p[r]).normalize();
        const porte = portee[r + 1] > 0 ? tour.copy(rotation).slerp(tourDesJambes(jambes[r + 1]), portee[r + 1]) : rotation;
        q.setFromUnitVectors(w.copy(segments[r]).applyQuaternion(porte).normalize(), v).multiply(porte).multiply(repos);
        parent.invert();
        if (r > 0) un.position.subVectors(p[r], p[r - 1]).applyQuaternion(parent).divideScalar(grandeur);
        un.quaternion.multiplyQuaternions(parent, q);
        parent.copy(q);
      });
    }
  }

  return function tomber(dt) {
    relever();
    if (!posee || dt === Infinity) pendreDUnCoup();
    else if (dt > 0) laisserAller(Math.min(dt, PAS_MAX));
    posee = true;
    mesurerCeQueLesJambesPortent();
    suivreLesJambes();
    if (pliee < 1) contraindre();
    suivreLesJambes();
    enfoncerSousLesBras();
    habiller();
  };
}

let rang = 0;

/** La jupe de qui passe : rend `tomber(dt, distance)`, `distance` étant celle du visiteur ; de loin elle retombe moins souvent, et jamais une jambe ne la traverse. */
export function jupeDuPassant(figure) {
  const tomber = jupeDe(figure);
  let retard = 0, image = rang++;
  return function tomberVuDe(dt, distance) {
    if (!tomber) return;
    retard += dt;
    const attente = Math.min(1 + Math.floor(distance / RELACHE), REPIT_MAX);
    if (retard < Infinity && ++image % attente) return;
    tomber(retard);
    retard = 0;
  };
}
