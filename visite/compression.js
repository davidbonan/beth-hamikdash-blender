// Les cartes encodées en ASTC 4 × 4 par le GPU au chargement : un octet par texel au lieu de quatre, sans alourdir les WebP téléchargés.
import { CompressedTexture, RGBA_ASTC_4x4_Format, SRGBColorSpace } from "three";
import { rendreLaMain } from "./fil.js";

const COTE_DU_BLOC = 4;
const OCTETS_PAR_BLOC = 16;
const RELEVE_MS = 4;

const SOMMET = `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0, 0.0, 1.0); }`;

// Ce que porte une carte décide de ses blocs : trois canaux et des poids de 3 bits, ou un alpha de plus et des poids de 2 bits.
// `bloc` : le mode du bloc 4 × 4 ; `bouts` : la forme de ses deux couleurs, rvb ou rvba, huit bits par valeur.
const SORTES = {
  couleur: { srgb: true, canaux: 3, bits: 3, bloc: "0x53u", bouts: 8 },
  donnees: { srgb: false, canaux: 3, bits: 3, bloc: "0x53u", bouts: 8 },
  couleurEtAlpha: { srgb: true, canaux: 4, bits: 2, bloc: "0x42u", bouts: 12 },
  donneesEtAlpha: { srgb: false, canaux: 4, bits: 2, bloc: "0x42u", bouts: 12 },
};

const ENTETE = `#version 300 es
precision highp float;
precision highp int;
uniform highp sampler2D uCarte;
uniform int uNiveau;
out uvec4 bloc;
uvec4 mots;

void ecrire(int place, int bits, uint valeur) {
  int mot = place >> 5, decalage = place & 31;
  mots[mot] |= valeur << decalage;
  if (decalage + bits > 32) mots[mot + 1] |= valeur >> (32 - decalage);
}
// Les poids s'écrivent depuis la fin du bloc, bits retournés.
void ecrirePoids(int rang, uint poids) {
  for (int k = 0; k < BITS; k++) ecrire(127 - rang * BITS - k, 1, poids >> k & 1u);
}
vec4 lire(int i) {
  vec4 t = texelFetch(uCarte, min(ivec2(gl_FragCoord.xy) * 4 + ivec2(i & 3, i >> 2), textureSize(uCarte, uNiveau) - 1), uNiveau);
  if (SRGB) t.rgb = mix(12.92 * t.rgb, 1.055 * pow(max(t.rgb, 1e-6), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, t.rgb));
  return t;
}
float poidsDe(V texel, V bas, V haut) {
  V corde = haut - bas;
  return round(clamp(dot(texel - bas, corde) / max(dot(corde, corde), 1e-9), 0.0, 1.0) * float((1 << BITS) - 1));
}
// Les deux bouts qui rendent au mieux les seize texels, leurs poids arrondis.
void ajuster(V texels[16], inout V bas, inout V haut) {
  float aa = 0.0, ab = 0.0, bb = 0.0;
  V versBas = V(0.0), versHaut = V(0.0);
  for (int i = 0; i < 16; i++) {
    float b = poidsDe(texels[i], bas, haut) / float((1 << BITS) - 1), a = 1.0 - b;
    aa += a * a; ab += a * b; bb += b * b;
    versBas += a * texels[i]; versHaut += b * texels[i];
  }
  float determinant = aa * bb - ab * ab;
  if (determinant < 1e-3) return;
  bas = clamp((versBas * bb - versHaut * ab) / determinant, 0.0, 1.0);
  haut = clamp((versHaut * aa - versBas * ab) / determinant, 0.0, 1.0);
}`;

const DROITE_DES_COULEURS = `
V axePrincipal(V texels[16], V moyenne) {
  M covariance = M(0.0);
  for (int i = 0; i < 16; i++) { V d = texels[i] - moyenne; covariance += outerProduct(d, d); }
  V axe = V(1.0);
  for (int i = 0; i < 6; i++) {
    V suivant = covariance * axe;
    float force = sqrt(dot(suivant, suivant));
    if (force < 1e-9) break;
    axe = suivant / force;
  }
  return normalize(axe);
}

void main() {
  mots = uvec4(MODE_DU_BLOC | FORME_DES_BOUTS, 0u, 0u, 0u);
  V texels[16], moyenne = V(0.0);
  for (int i = 0; i < 16; i++) { texels[i] = V(lire(i)); moyenne += texels[i] / 16.0; }
  V axe = axePrincipal(texels, moyenne);
  float debut = 0.0, fin = 0.0;
  for (int i = 0; i < 16; i++) { float t = dot(texels[i] - moyenne, axe); debut = min(debut, t); fin = max(fin, t); }
  V bas = clamp(moyenne + debut * axe, 0.0, 1.0), haut = clamp(moyenne + fin * axe, 0.0, 1.0);
  ajuster(texels, bas, haut);

  bas = round(bas * 255.0); haut = round(haut * 255.0);
  // Un premier point plus clair que le second ferait lire au décodeur des couleurs contractées vers le bleu.
  if (bas.r + bas.g + bas.b > haut.r + haut.g + haut.b) { V t = bas; bas = haut; haut = t; }
  for (int c = 0; c < CANAUX; c++) { ecrire(17 + 16 * c, 8, uint(bas[c])); ecrire(25 + 16 * c, 8, uint(haut[c])); }
  for (int i = 0; i < 16; i++) ecrirePoids(i, uint(poidsDe(texels[i], bas / 255.0, haut / 255.0)));
  bloc = mots;
}`;

function fragmentDe(sorte) {
  const { srgb, canaux, bits, bloc, bouts } = SORTES[sorte];
  const definitions = { SRGB: srgb, BITS: bits, CANAUX: canaux, MODE_DU_BLOC: bloc, FORME_DES_BOUTS: `${bouts}u << 13`, V: `vec${canaux}`, M: `mat${canaux}` };
  const lignes = Object.entries(definitions).map(([nom, valeur]) => `#define ${nom} ${valeur}`).join("\n");
  return ENTETE.replace("\n", `\n${lignes}\n`) + DROITE_DES_COULEURS;
}

const attendreUnPeu = () => new Promise((suite) => setTimeout(suite, RELEVE_MS));

async function lierLEncodeur(gl, sorte) {
  const programme = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, SOMMET], [gl.FRAGMENT_SHADER, fragmentDe(sorte)]]) {
    const nuanceur = gl.createShader(type);
    gl.shaderSource(nuanceur, source);
    gl.compileShader(nuanceur);
    gl.attachShader(programme, nuanceur);
  }
  gl.linkProgram(programme);
  // Demander le résultat avant qu'il soit prêt figeait la page d'un iPhone sept secondes, le temps des quatre encodeurs.
  const parallele = gl.getExtension("KHR_parallel_shader_compile");
  while (parallele && !gl.isContextLost() && !gl.getProgramParameter(programme, parallele.COMPLETION_STATUS_KHR)) await attendreUnPeu();
  if (!gl.getProgramParameter(programme, gl.LINK_STATUS)) return null;
  return { programme, uNiveau: gl.getUniformLocation(programme, "uNiveau") };
}

const enBlocs = (cote) => Math.ceil(cote / COTE_DU_BLOC);
const octetsDe = (niveaux) => niveaux.at(-1).debut + niveaux.at(-1).octets;

function niveauxDe({ width: largeur, height: hauteur }, cote) {
  const niveaux = [];
  let debut = 0;
  for (let niveau = 0; Math.max(largeur, hauteur) >> niveau > 0; niveau++) {
    const width = Math.max(largeur >> niveau, 1), height = Math.max(hauteur >> niveau, 1);
    if (Math.max(width, height) > cote) continue;
    const octets = enBlocs(width) * enBlocs(height) * OCTETS_PAR_BLOC;
    niveaux.push({ niveau, width, height, debut, octets });
    debut += octets;
  }
  return niveaux;
}

// `null` si la machine ne lit pas l'ASTC.
function ouvrirCompresseur() {
  const gl = document.createElement("canvas").getContext("webgl2", { antialias: false, depth: false });
  if (!gl?.getExtension("WEBGL_compressed_texture_astc")) return null;
  const encodeurs = new Map(Object.keys(SORTES).map((sorte) => [sorte, lierLEncodeur(gl, sorte)]));
  let tour = Promise.resolve();
  const monTour = () => (tour = tour.then(rendreLaMain));
  gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer());

  // Chaque lecture part dans un tampon : attendre le GPU à chaque niveau figeait la page pendant tout le chargement.
  function encoderDansLeTampon(niveaux, uNiveau) {
    const tampon = gl.createBuffer();
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, tampon);
    gl.bufferData(gl.PIXEL_PACK_BUFFER, octetsDe(niveaux), gl.STREAM_COPY);
    for (const { niveau, width, height, debut } of niveaux) {
      gl.viewport(0, 0, enBlocs(width), enBlocs(height));
      gl.uniform1i(uNiveau, niveau);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.readPixels(0, 0, enBlocs(width), enBlocs(height), gl.RGBA_INTEGER, gl.UNSIGNED_INT, debut);
    }
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    return tampon;
  }

  async function lireLeTampon(tampon, octets) {
    const borne = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    while (!gl.isContextLost() && gl.getSyncParameter(borne, gl.SYNC_STATUS) !== gl.SIGNALED) await attendreUnPeu();
    const lus = new Uint8Array(octets);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, tampon);
    gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, lus);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.deleteBuffer(tampon);
    gl.deleteSync(borne);
    return lus;
  }

  return {
    // `image` se ferme une fois les blocs rendus, pas avant ; `null` si le contexte est tombé.
    async encoder(image, { cote, sorte = "couleur", retourner = false }) {
      const encodeur = await encodeurs.get(sorte);
      await monTour();
      if (!encodeur || gl.isContextLost()) return null;
      gl.useProgram(encodeur.programme);
      const carte = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, carte);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_NEAREST);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, retourner);
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      gl.texImage2D(gl.TEXTURE_2D, 0, SORTES[sorte].srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, image);
      gl.generateMipmap(gl.TEXTURE_2D);
      const niveaux = niveauxDe(image, cote);
      const cible = gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER, cible);
      gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA32UI, enBlocs(niveaux[0].width), enBlocs(niveaux[0].height));
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, cible);
      const tampon = encoderDansLeTampon(niveaux, encodeur.uNiveau);
      gl.deleteTexture(carte);
      gl.deleteRenderbuffer(cible);
      const blocs = await lireLeTampon(tampon, octetsDe(niveaux));
      if (gl.isContextLost()) return null;
      return niveaux.map(({ width, height, debut, octets }) => ({ data: blocs.subarray(debut, debut + octets), width, height }));
    },
    fermer() { gl.getExtension("WEBGL_lose_context")?.loseContext(); },
  };
}

// Un seul contexte pour tous ceux qui encodent en même temps, fermé après le dernier : un iPhone les compte.
let ouvert = null, usagers = 0;
export async function avecLeCompresseur(travail) {
  if (usagers++ === 0) ouvert = ouvrirCompresseur();
  try { return await travail(ouvert); } finally { if (--usagers === 0) ouvert?.fermer(); }
}

/** Prépare les encodeurs pendant que les fichiers descendent, et les garde jusqu'à la fin de `travail`. */
export const enPrechauffant = (travail) => avecLeCompresseur(() => travail);

const BLOC_NOIR = [0xfc, 0xfd, 255, 255, 255, 255, 255, 255, 0, 0, 0, 0, 0, 0, 255, 255];

// De quoi libérer une carte envoyée : three plante sur une texture compressée sans aucun niveau.
export const niveauxNoirs = () => [{ data: new Uint8Array(BLOC_NOIR), width: COTE_DU_BLOC, height: COTE_DU_BLOC }];

export function textureCompressee(niveaux) {
  const [{ width, height }] = niveaux;
  const texture = new CompressedTexture(niveaux, width, height, RGBA_ASTC_4x4_Format);
  texture.colorSpace = SRGBColorSpace;
  texture.needsUpdate = true;
  return texture;
}

/** Rouge, vert, bleu sur 255 : la moyenne de la carte, lue dans le premier bout de son dernier niveau, d'un seul texel. */
export function teinteEncodee({ mipmaps }) {
  const octets = mipmaps.at(-1).data;
  return [17, 33, 49].map((bit) => (octets[bit >> 3] | octets[(bit >> 3) + 1] << 8) >> (bit & 7) & 255);
}

// Deux textures d'un .glb partagent parfois leur image : elle ne s'encode qu'une fois.
const encodees = new WeakMap();
/** Encode une texture sur place, plafonnée à `cote` ; faux si la machine ne le peut pas, et la texture reste telle quelle. */
export async function compresser(texture, { cote, sorte }) {
  const { source } = texture;
  if (!encodees.has(source)) encodees.set(source, avecLeCompresseur((compresseur) => compresseur?.encoder(source.data, { cote, sorte, retourner: texture.flipY })));
  const niveaux = await encodees.get(source);
  if (!niveaux) return false;
  source.data.close?.();
  const [{ width, height }] = niveaux;
  texture.image = { width, height };
  Object.assign(texture, { isCompressedTexture: true, mipmaps: niveaux, format: RGBA_ASTC_4x4_Format, flipY: false, generateMipmaps: false, needsUpdate: true });
  return true;
}
