// L'éclairage : les lampes du Temple, l'astre qui suit le visiteur, et le moment du jour qu'un parcours demande.
import * as THREE from "three";
import { cielA, cielDu, environnement, heureDu, peindreDome, teinterAir } from "./ciel.js";
import { TEMPS_FLAMME, flamme } from "./flamme.js";
import { CUITE_DU_MOMENT, ETENDUE_DE_LA_MENORA, REBOND_DU_FEU, VERRE_ALLUME, assombrir, eclairerLaSalle } from "./matieres.js";
import { LAMPES, LUEURS_DE, SOLEIL as ASTRE_DU_JOUR, SOUFFLE_DES_BRAISES } from "./partage.js";
import { FINESSE_LOINTAINE, calerSurLesTexels, releverLesLampes, tournerLesOmbres } from "./ombres.js";
import { PROFIL } from "./qualite.js";
import { sommetsDansLeMonde } from "./sommets_du_monde.js";

// Le soleil est posé loin devant la caméra, pas à sa hauteur : la fenêtre d'ombre le
// suit, et il faut que ce qui la surplombe — la façade fait cinquante mètres — tienne
// entre son `near` et son `far`.
const RECUL_SOLEIL = 200;
const PAS_OMBRE = PROFIL.ombres.portee / 10;
// Au-delà d'une heure d'écart, l'image attend que ses ombres soient prêtes ; en deçà, sa lumière les précède.
const SAUT = 1;

// L'Arche éclaire le Kodesh HaKodashim : « עד שלא ניטל הארון היה נכנס ויוצא לאורו של ארון »
// (Yerushalmi Yoma 5:3, fiche §8e) — une lumière posée entre les keruvim, qui ne vacille
// pas et dont la portée meurt avant les murs. Les braises de la ma'hta, elles, vacillent à
// la mesure d'un bassin de charbons — pas d'une flamme : deux sinus incommensurables et un
// peu de hasard, jamais une période. Elles ne sont plus que le point chaud de la pièce.
const ARCHE = { ...LAMPES.arche, couleur: 0xffd9a6, intensite: 2.4, portee: 4.6, carte: 512 };
// Remonter `intensite` rallume les stries d'auto-ombre sur la calotte des keruvim : les regarder avant de conclure.
// Au rouge des charbons, l'or de l'Arche sortait en sang ; au ras d'eux, leur relief barrait sa face d'une ombre en triangle.
const BRAISE = { ...LAMPES.braise, couleur: 0xffbe78, intensite: 0.35, portee: 6, carte: 512, hausse: 0.12 };
// La fumée au-dessus de la ma'hta, prise dans la lumière de l'Arche, la rend d'en haut : sans elle les keruvim n'en recevaient que par-dessous. En mètres depuis l'Arche.
const FUMEE_CLAIRE = { couleur: 0xffd9a6, intensite: 16, portee: 3.6, carte: 1, devant: 1.2, haut: 1.15 };
// Le feu de l'autel, une lampe au-dessus des ma'arakhot : de nuit, la seule lumière de l'Azara (Tamid 1:4).
const FEU = { couleur: 0xffa25a, intensite: 600, portee: 60, carte: 1024, hauteur: 3.0, biais: -0.0003, etendue: 24 };
// Ce que la pierre d'une cour rend du feu à ce qu'il n'éclaire pas, au pied de l'autel ; une pierre blanche ouverte sur le ciel en reçoit de l'ordre d'un vingtième de la lumière directe.
const PART_RENVOYEE = 0.35;
// L'or est métallique, il ne diffuse rien : à 150 cd l'or poli du mur brûlait autour d'elle, à 600 il brûlait déjà mat.
const MENORA = { ...LAMPES.menora, portee: 18, carte: 512 };
// À sa seule largeur, elle blanchissait encore le visage et effaçait les plis de qui l'allume.
const RETENUE_DE_PRES = 8;
// Les mâts d'or de l'Ezrat Nashim, qui ne brûlent que la nuit de Sim'hat Beit HaSho'éva (Soucca 5:2).
const SHOEVA = { couleur: 0xffc58a, intensite: 600, portee: 200, carte: 1024, biais: -0.0002, etendue: 12 };
const HAUTEUR_FLAMME_SHOEVA = 1.2;
// Les torches de la ronde, en une lueur sans ombre : une lampe par torche, c'est un nuanceur par torche.
const LUEUR = { couleur: 0xffa860, intensite: 40, portee: 16, hauteur: 1.5 };   // m : des mèches de caleçons et de ceintures de cohanim (Soucca 5:3)
// Les projecteurs de la place du Kotel d'aujourd'hui, sans ombre : une carte par lampe prendrait une unité de texture à tous les nuanceurs.
const PROJECTEUR = { couleur: 0xffe0b0, intensite: 800, portee: 110 };
const VERRE_DE_PROJECTEUR = "Verre_de_lampe";

// De proche en proche : deux points à moins de `pas` l'un de l'autre sont du même groupe.
function centresDesGroupes(points, pas) {
  let groupes = [];
  for (const p of points) {
    const { x, y, z } = p, estProche = (q) => (q.x - x) ** 2 + (q.y - y) ** 2 + (q.z - z) ** 2 < pas ** 2;
    const voisins = groupes.filter((g) => g.some(estProche));
    groupes = [...groupes.filter((g) => !voisins.includes(g)), [p, ...voisins.flat()]];
  }
  return groupes.map((g) => g.reduce((somme, p) => somme.add(p), new THREE.Vector3()).divideScalar(g.length));
}

// Le bord des coupes est le plus haut du mât : ses sommets, groupés, donnent le centre de chacune.
function coupesDeLaShoeva(candelabres) {
  const tables = candelabres.map(sommetsDansLeMonde);
  let haut = -Infinity;
  for (const sommets of tables) for (let y = 1; y < sommets.length; y += 3) haut = Math.max(haut, sommets[y]);
  const bord = [];
  for (const sommets of tables) for (let i = 0; i < sommets.length; i += 3) if (sommets[i + 1] > haut - 0.02) bord.push(new THREE.Vector3().fromArray(sommets, i));
  return centresDesGroupes(bord, 0.25);
}

const SANS_OMBRE = new THREE.MeshDistanceMaterial({ colorWrite: false, depthWrite: false });

export function eclairerLeTemple({ scene, renderer, rendu, detail, astres: { soleil, appoint, cielAmbiant }, ciel, brume, temple, sousSonde,
  emprises, reperes }) {
  let braise = null, fumeeClaire = null;
  let vacillement = 0;
  let feuDeLAutel = null;
  // L'or est métallique : sans environnement à réfléchir, il rend noir.
  let refletDuJour = environnement(renderer, cielDu("jour"));
  let refletCourant = refletDuJour;
  scene.environment = refletDuJour.texture;

  // La scène ne bouge pas : la carte cubique se calcule une fois, au premier rendu.
  function poserLampe(reglage, position, ombrage) {
    const carte = Math.min(reglage.carte, ombrage.carte);
    const lumiere = new THREE.PointLight(reglage.couleur, reglage.intensite, reglage.portee, 2);
    lumiere.position.copy(position);
    lumiere.castShadow = ombrage.ombre;
    lumiere.shadow.autoUpdate = false;
    lumiere.shadow.needsUpdate = true;
    lumiere.shadow.mapSize.set(carte, carte);
    lumiere.shadow.camera.near = 0.05;
    lumiere.shadow.camera.far = reglage.portee;
    // En parts de la portée : 0,002 des soixante mètres du feu laissait passer un filet de lumière de douze centimètres au pied de l'autel.
    lumiere.shadow.bias = reglage.biais ?? -0.002;
    // En quarts de texel.
    lumiere.shadow.radius = reglage.etendue ?? 1;
    // Pas de `normalBias` ici, contrairement au soleil : ces trois lampes éclairent des
    // objets plus fins que le décalage qu'il faudrait. Une penne d'aile fait 2,5 mm, et
    // 2 cm — l'ordre de grandeur qui vaut pour le soleil — la traversent : la lumière
    // passe sous les ailes, les keruvim perdent l'ombre propre de leur visage et les
    // marches du Heikhal voient la leur se décoller du sol.
    scene.add(lumiere);
    return lumiere;
  }

  function eclairerKodeshHakodashim(arche, braises) {
    if (!arche?.length || !braises?.length) return;
    const lumiereArche = poserLampe(ARCHE, new THREE.Vector3(...arche[0]), PROFIL.sanctuaire);
    const foyer = new THREE.Vector3(...braises[0]);
    braise = poserLampe(BRAISE, foyer.clone().setY(foyer.y + BRAISE.hausse), PROFIL.sanctuaire);
    fumeeClaire = poserLampe(FUMEE_CLAIRE, lumiereArche.position.clone().add(new THREE.Vector3(FUMEE_CLAIRE.devant, FUMEE_CLAIRE.haut, 0)), { ombre: false, carte: 1 });
    // La pièce n'a aucune ouverture, mais le ciel y entrait quand même — par l'ambiance, par
    // le rebond, par l'or qui le réfléchit. La pénombre est dans la pièce, pas dans le
    // temps : elle se lit sur la position de chaque point, et la fumée y prend la lumière
    // des deux sources.
    assombrir(emprises.get("kodesh_hakodashim"));
    rendu.enfumer(emprises.get("kodesh_hakodashim"), foyer, lumiereArche.position);
  }

  let releverLesAllumees = () => {};
  function vaciller(dt) {
    vacillement += dt;
    const t = vacillement;
    TEMPS_FLAMME.value = t;
    const eclat = cielCourant.lumieres.shoeva ? SHOEVA.intensite : 0;
    shoeva.lampes.forEach((l, i) => {
      l.intensity = eclat * (0.93 + 0.04 * Math.sin(t * 7.3 + i) + 0.03 * Math.sin(t * 17.9 + i * 2.1));
    });
    if (shoeva.lueur) shoeva.lueur.intensity = eclat ? LUEUR.intensite * (0.9 + 0.1 * Math.sin(t * 11.3)) : 0;
    meches.forEach(({ lueur, intensite }, i) => {
      lueur.w = intensite * (0.94 + 0.04 * Math.sin(t * 8.3 + i * 1.7) + 0.02 * Math.sin(t * 19.1 + i));
    });
    if (lumiereMenora) {
      lumiereMenora.intensity = partDesNerot * MENORA.intensite * (0.95 + 0.03 * Math.sin(t * 9.1) + 0.02 * Math.sin(t * 23.0 + 2.0));
    }
    feuDeLAutel.intensity = cielCourant.lumieres.feu * FEU.intensite * (0.9 + 0.06 * Math.sin(t * 2.3) + 0.04 * Math.sin(t * 6.1 + 1.3));
    REBOND_DU_FEU.value.w = PART_RENVOYEE * feuDeLAutel.intensity / FEU.intensite / Math.max(CUITE_DU_MOMENT.value, 1e-3);
    // Éteinte hors de la salle close : allumée, chaque pixel du Temple la calculerait.
    if (fumeeClaire) fumeeClaire.intensity = rendu.pieceEnfumeeVue() ? FUMEE_CLAIRE.intensite : 0;
    releverLesAllumees();
    if (!braise) return;
    const souffle = SOUFFLE_DES_BRAISES + 0.09 * Math.sin(t * 1.7) + 0.05 * Math.sin(t * 4.3 + 1.0) + 0.04 * (Math.random() - 0.5);
    braise.intensity = BRAISE.intensite * souffle;
  }

  let lumiereMenora = null, nerot = [], partDesNerot = 1;

  function allumerMenora(flammes) {
    if (!flammes?.length) return;
    const centre = new THREE.Vector3();
    nerot = flammes.map((p, i) => {
      const meche = flamme(i * 2.39);
      meche.position.set(...p);
      scene.add(meche);
      centre.add(meche.position);
      return meche;
    }).sort((a, b) => b.position.z - a.position.z);
    // Au-dessus des mèches et non entre elles : à un doigt de la lampe du milieu, son or brûlait.
    centre.divideScalar(flammes.length);
    const largeur = 2 * Math.max(...flammes.map((p) => centre.distanceTo(new THREE.Vector3(...p))));
    const point = centre.add(new THREE.Vector3(0, MENORA.hauteur, 0));
    ETENDUE_DE_LA_MENORA.value.set(...point, RETENUE_DE_PRES * largeur ** 2);
    lumiereMenora = poserLampe(MENORA, point, PROFIL.sanctuaire);
  }

  /** `etat` : du sud au nord, celles qui brûlent. */
  function allumerLesNerot(etat) {
    nerot.forEach((meche, rang) => { meche.visible = etat[rang]; });
    partDesNerot = etat.filter(Boolean).length / etat.length;
  }

  const meches = [];

  function allumerLesSalles(salles) {
    for (const [concept, { points, salle }] of Object.entries(salles)) {
      const { couleur, intensite, vacille } = LUEURS_DE[concept];
      const lueurs = eclairerLaSalle(new THREE.Matrix4().fromArray(salle), points, couleur);
      if (vacille) meches.push(...lueurs.map((lueur) => ({ lueur, intensite })));
      else for (const lueur of lueurs) lueur.w = intensite;
    }
  }

  // Un moment nommé par un parcours, ou une heure du curseur.
  let moment = "jour";
  let cielCourant = cielDu(moment);
  let directionDeLAstre = cielCourant.versLumiere;
  let shoeva = null;
  let projecteurs = null;
  let lumiereCuiteDuCiel = null;

  // Le Heikhal et le Kodesh HaKodashim ont leur lumière cuite à leurs propres lampes, que la nuit n'éteint pas.
  function eclaireParSesLampes(maillage) {
    if (sousSonde.has(maillage)) return true;
    const centre = maillage.geometry.boundingBox.getCenter(new THREE.Vector3()).applyMatrix4(maillage.matrixWorld);
    return emprises.get("kodesh_hakodashim").containsPoint(centre);
  }

  // Une lampe par mât, au milieu de ses quatre coupes : seize lampes à carte d'ombre, c'est seize cubes à rendre.
  function poserShoeva() {
    const candelabres = [];
    temple.traverse((o) => { if (o.isMesh && o.userData.concept === "candelabres_shoeva") candelabres.push(o); });
    // Leurs coupes sont sous la lampe du mât : leur ombre poserait quatre disques noirs sur les murs.
    for (const o of candelabres) o.customDistanceMaterial = SANS_OMBRE;
    const coupes = coupesDeLaShoeva(candelabres);
    const flammes = coupes.map((coupe, i) => {
      const meche = flamme(i * 2.39, HAUTEUR_FLAMME_SHOEVA);
      meche.position.copy(coupe).y -= 0.1;
      scene.add(meche);
      return meche;
    });
    const lampes = centresDesGroupes(coupes, 2).map((mat) =>
      poserLampe(SHOEVA, mat.add(new THREE.Vector3(0, HAUTEUR_FLAMME_SHOEVA / 2, 0)), PROFIL.feux));
    return { candelabres, flammes, lampes, lueur: eclairerLaRonde(emprises.get("hassidim_veanshei_maase")) };
  }

  function eclairerLaRonde(ronde) {
    if (!ronde) return null;
    const lueur = new THREE.PointLight(LUEUR.couleur, 0, LUEUR.portee, 2);
    ronde.getCenter(lueur.position).y += LUEUR.hauteur;
    scene.add(lueur);
    return lueur;
  }

  // L'intensité de jour de chaque lumière cuite au ciel seul, celle que le moment module.
  function lumieresCuitesAuCiel() {
    const intensites = new Map();
    temple.traverse((o) => {
      if (o.isMesh && o.material.lightMap && !eclaireParSesLampes(o)) intensites.set(o.material, o.material.lightMapIntensity);
    });
    return intensites;
  }

  function poserLesProjecteurs() {
    const verres = new Set();
    temple.traverse((o) => { if (o.isMesh && o.material.name === VERRE_DE_PROJECTEUR) verres.add(o.material); });
    for (const verre of verres) verre.emissive = new THREE.Color(VERRE_ALLUME.couleur);
    const lampes = (reperes.projecteurs ?? []).map((point) => {
      const lampe = new THREE.PointLight(PROJECTEUR.couleur, 0, PROJECTEUR.portee, 2);
      lampe.position.set(...point);
      scene.add(lampe);
      return lampe;
    });
    return { lampes, verres };
  }

  function allumerLeFeu() {
    const dessus = emprises.get("maarakhot");
    const foyer = dessus.getCenter(new THREE.Vector3()).setY(dessus.max.y + FEU.hauteur);
    REBOND_DU_FEU.value.set(...foyer, 0);
    return poserLampe(FEU, foyer, PROFIL.feux);
  }

  function allumerLaNuit(lumieres) {
    for (const lampe of projecteurs.lampes) lampe.intensity = PROJECTEUR.intensite * lumieres.projecteurs;
    for (const verre of projecteurs.verres) verre.emissiveIntensity = VERRE_ALLUME.eclat * lumieres.projecteurs;
    for (const f of shoeva.flammes) f.visible = lumieres.shoeva;
    releverLesAllumees();
  }

  // Une lampe par image : tracées ensemble, leurs cubes figeaient la première.
  async function tracerLesOmbresDeNuit(uneImage) {
    for (const lampe of lampesDeNuit.filter(({ castShadow }) => castShadow)) {
      lampe.shadow.needsUpdate = true;
      await uneImage();
    }
  }

  function eclairerLAirAu({ versLumiere, vu, lumieres }) {
    rendu.eclairerLAir(versLumiere, lumieres.astre.couleur, vu.rayons * Math.min(lumieres.astre.intensite / ASTRE_DU_JOUR.intensite, 1));
    rendu.eclairerLeFeu(versLumiere, lumieres.astre, lumieres.cuite);
    rendu.teinterLaLumiereCuite(lumieres.chaleurCuite);
    rendu.lueurs.regler({ nuit: lumieres.lueurs });
  }

  // Le ciel de jour revient à la fin de chaque parcours et se garde ; celui d'un autre moment se refait s'il revient.
  const refletDe = (voulu) => (voulu === "jour" ? refletDuJour : environnement(renderer, cielDe(voulu)));
  function refleter(suivant) {
    if (refletCourant !== refletDuJour) refletCourant.dispose();
    refletCourant = suivant;
    scene.environment = suivant.texture;
  }

  const cielDe = (voulu) => (typeof voulu === "number" ? cielA(voulu) : cielDu(voulu));

  // Ce qui change d'une image à l'autre quand l'heure passe : des couleurs et des intensités, jamais une passe de scène.
  function teinter(voulu) {
    const cielVoulu = cielDe(voulu);
    moment = voulu;
    cielCourant = cielVoulu;
    const { lumieres } = cielVoulu;
    soleil.color.set(lumieres.astre.couleur);
    soleil.intensity = lumieres.astre.intensite;
    appoint.intensity = lumieres.appoint;
    cielAmbiant.intensity = lumieres.ciel;
    peindreDome(ciel, cielVoulu);
    eclairerLAirAu(cielVoulu);
    teinterAir(cielVoulu);
    CUITE_DU_MOMENT.value = lumieres.cuite;
    lumiereCuiteDuCiel ??= lumieresCuitesAuCiel();
    for (const [materiau, intensite] of lumiereCuiteDuCiel) materiau.lightMapIntensity = intensite * lumieres.cuite;
    allumerLaNuit(lumieres);
  }

  const estUnSaut = (voulu) => Math.abs(heureDu(voulu) - heureDu(moment)) > SAUT;

  // Le reflet du ciel, puis les ombres : un pas par image, et tout sert ensemble au dernier. D'un coup, ils figeaient un quart de seconde l'image d'un téléphone.
  function* tournerVers(voulu) {
    const attendue = estUnSaut(voulu);
    let reflet = refletDe(voulu);
    try {
      yield;
      const versLAstre = cielDe(voulu).versLumiere;
      yield* tournerLesOmbres({ renderer, scene, versLAstre, enceinte, avantUneBande: () => detail.niveler(FINESSE_LOINTAINE) });
      if (attendue) teinter(voulu);
      directionDeLAstre = versLAstre;
      ANCRE_OMBRE.set(Infinity, Infinity, Infinity);
      ombresTournees = true;
      refleter(reflet);
      reflet = null;
    } finally {
      if (reflet !== refletDuJour) reflet?.dispose();
    }
  }

  let tournant = null;
  function finirDeTourner() {
    tournant?.etapes.return();
    tournant?.arriver();
    tournant = null;
  }
  function tournerDUnCoup() {
    finirDeTourner();
    const etapes = tournerVers(moment);
    while (!etapes.next().done);
  }

  function passerAu(voulu) {
    if (voulu === moment) return;
    teinter(voulu);
    tournerDUnCoup();
  }

  /** L'image suit l'heure sans s'arrêter ; la promesse tient quand ses ombres l'ont rejointe. */
  function rejoindre(voulu) {
    finirDeTourner();
    return new Promise((arriver) => { tournant = { etapes: tournerVers(voulu), arriver }; });
  }
  function approcher(voulu) {
    if (!estUnSaut(voulu)) teinter(voulu);
  }

  // L'ombre portée est une fenêtre de 110 amot ; à l'échelle du Har HaBayit une seule
  // carte figée serait illisible. Elle suit donc le visiteur — mais par sauts, pas à
  // chaque image : la refaire coûte une passe de géométrie entière, et la fenêtre fait cinquante
  // mètres de large quand on n'avance que d'une douzaine de centimètres par image, en
  // courant. Tant qu'on ne la rafraîchit pas, three garde aussi la matrice qui va avec :
  // carte et matrice restent d'accord, et l'ombre reste juste — elle est simplement
  // calculée depuis un pas en arrière.
  const ANCRE_OMBRE = new THREE.Vector3(Infinity, Infinity, Infinity);

  // Le Har HaBayit entre ses murs, du dallage au faîte du Heikhal : ce que la carte lointaine tient.
  const enceinte = emprises.get("mur_har_habayit").clone();
  enceinte.min.y = emprises.get("sol_har_habayit").min.y;
  enceinte.max.y = new THREE.Box3().setFromObject(temple).max.y;
  let ombresTournees = false;

  function suivreSoleil(oeil) {
    if (!ombresTournees) tournerDUnCoup();
    else if (tournant?.etapes.next().done) finirDeTourner();
    if (oeil.distanceToSquared(ANCRE_OMBRE) < PAS_OMBRE * PAS_OMBRE) return;
    ANCRE_OMBRE.copy(oeil);
    soleil.target.position.copy(calerSurLesTexels(oeil, directionDeLAstre));
    soleil.position.copy(soleil.target.position).addScaledVector(directionDeLAstre, RECUL_SOLEIL);
    soleil.target.updateMatrixWorld();
    soleil.shadow.needsUpdate = true;
  }

  // L'emprise du Heikhal compte ses cellules : sa nef a la largeur et la hauteur du Kodesh HaKodashim (Middot 4:6-7).
  function nefDuHeikhal() {
    const { min, max } = emprises.get("kodesh_hakodashim");
    return new THREE.Box3(new THREE.Vector3(max.x, min.y, min.z), new THREE.Vector3(emprises.get("portes_heikhal").max.x, max.y, max.z));
  }

  // Three ne refait pas seul les environnements après une perte de contexte.
  function refaireLesReflets() {
    if (refletCourant !== refletDuJour) refletCourant.dispose();
    refletDuJour.dispose();
    refletDuJour = environnement(renderer, cielDu("jour"));
    refletCourant = refletDuJour;
    refleter(refletDe(moment));
  }

  eclairerLAirAu(cielCourant);
  allumerMenora(reperes.flammes);
  allumerLesSalles(reperes.lueurs);
  eclairerKodeshHakodashim(reperes.arche, reperes.braises);
  rendu.lueurs.dorerLaSalle(nefDuHeikhal(), emprises.get("portes_heikhal"));
  feuDeLAutel = allumerLeFeu();
  // Les plus rares en dernier : la boucle des lampes s'arrête à la dernière allumée.
  projecteurs = poserLesProjecteurs();
  shoeva = poserShoeva();
  const lampesDeNuit = [feuDeLAutel, ...shoeva.lampes, shoeva.lueur, ...projecteurs.lampes].filter(Boolean);
  allumerLaNuit(cielCourant.lumieres);
  for (const lampe of lampesDeNuit) if (lampe.castShadow) lampe.shadow.needsUpdate = false;
  releverLesAllumees = releverLesLampes(scene);
  releverLesAllumees();

  return {
    allumerLesNerot, passerAu, rejoindre, approcher, teinter, vaciller, suivreSoleil, refaireLesReflets, tracerLesOmbresDeNuit,
    retracerLesOmbres() { ombresTournees = false; },
    get tourne() { return tournant !== null; },
    get moment() { return moment; },
    get lumieres() { return cielCourant.lumieres; },
  };
}
