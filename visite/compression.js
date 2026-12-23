// Les cartes de lumière encodées en ASTC 4 × 4 par le GPU au chargement : un octet par texel au lieu de quatre, sans alourdir les WebP téléchargés.
import { CompressedTexture, RGBA_ASTC_4x4_Format, SRGBColorSpace } from "three";

const COTE_DU_BLOC = 4;
const OCTETS_PAR_BLOC = 16;
const RELEVE_MS = 4;

const SOMMET = `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0, 0.0, 1.0); }`;

const FRAGMENT = `#version 300 es
precision highp float;
precision highp int;
uniform highp sampler2D uCarte;
uniform int uNiveau;
out uvec4 bloc;

const uint MODE_4x4_POIDS_DE_3_BITS = 0x53u;
const uint COULEURS_RVB_DIRECTES = 8u << 13;

vec3 enSRGB(vec3 c) { return mix(12.92 * c, 1.055 * pow(max(c, 1e-6), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }

vec3 axePrincipal(vec3 texels[16], vec3 moyenne) {
  mat3 covariance = mat3(0.0);
  for (int i = 0; i < 16; i++) { vec3 d = texels[i] - moyenne; covariance += outerProduct(d, d); }
  vec3 axe = vec3(1.0);
  for (int i = 0; i < 6; i++) {
    vec3 suivant = covariance * axe;
    float force = max(suivant.r, max(suivant.g, suivant.b));
    if (force < 1e-9) break;
    axe = suivant / force;
  }
  return normalize(axe);
}

float poidsDe(vec3 texel, vec3 bas, vec3 haut) {
  vec3 corde = haut - bas;
  return round(clamp(dot(texel - bas, corde) / max(dot(corde, corde), 1e-9), 0.0, 1.0) * 7.0);
}

void main() {
  ivec2 origine = ivec2(gl_FragCoord.xy) * 4, bord = textureSize(uCarte, uNiveau) - 1;
  vec3 texels[16], moyenne = vec3(0.0);
  for (int i = 0; i < 16; i++) {
    texels[i] = enSRGB(texelFetch(uCarte, min(origine + ivec2(i & 3, i >> 2), bord), uNiveau).rgb);
    moyenne += texels[i] / 16.0;
  }
  vec3 axe = axePrincipal(texels, moyenne);
  float debut = 0.0, fin = 0.0;
  for (int i = 0; i < 16; i++) { float t = dot(texels[i] - moyenne, axe); debut = min(debut, t); fin = max(fin, t); }
  vec3 bas = clamp(moyenne + debut * axe, 0.0, 1.0), haut = clamp(moyenne + fin * axe, 0.0, 1.0);

  float aa = 0.0, ab = 0.0, bb = 0.0;
  vec3 versBas = vec3(0.0), versHaut = vec3(0.0);
  for (int i = 0; i < 16; i++) {
    float b = poidsDe(texels[i], bas, haut) / 7.0, a = 1.0 - b;
    aa += a * a; ab += a * b; bb += b * b;
    versBas += a * texels[i]; versHaut += b * texels[i];
  }
  float determinant = aa * bb - ab * ab;
  if (determinant > 1e-3) {
    bas = clamp((versBas * bb - versHaut * ab) / determinant, 0.0, 1.0);
    haut = clamp((versHaut * aa - versBas * ab) / determinant, 0.0, 1.0);
  }

  uvec3 b = uvec3(round(bas * 255.0)), h = uvec3(round(haut * 255.0));
  // Un premier point plus clair que le second ferait lire au décodeur des couleurs contractées vers le bleu.
  if (b.r + b.g + b.b > h.r + h.g + h.b) { uvec3 t = b; b = h; h = t; }
  bloc = uvec4(MODE_4x4_POIDS_DE_3_BITS | COULEURS_RVB_DIRECTES | b.r << 17 | h.r << 25,
               h.r >> 7 | b.g << 1 | h.g << 9 | b.b << 17 | h.b << 25,
               h.b >> 7, 0u);
  // Les poids s'écrivent depuis la fin du bloc, bits retournés.
  for (int i = 0; i < 16; i++) {
    uint poids = uint(poidsDe(texels[i], vec3(b) / 255.0, vec3(h) / 255.0));
    for (int k = 0; k < 3; k++) {
      int place = 3 * i + k;
      uint bit = (poids >> k & 1u) << (31 - (place & 31));
      if (place < 32) bloc.a |= bit; else bloc.b |= bit;
    }
  }
}`;

function lierLEncodeur(gl) {
  const programme = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, SOMMET], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const nuanceur = gl.createShader(type);
    gl.shaderSource(nuanceur, source);
    gl.compileShader(nuanceur);
    gl.attachShader(programme, nuanceur);
  }
  gl.linkProgram(programme);
  return gl.getProgramParameter(programme, gl.LINK_STATUS) ? programme : null;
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

// À fermer après usage ; `null` si la machine ne lit pas l'ASTC.
export function ouvrirCompresseur() {
  const gl = document.createElement("canvas").getContext("webgl2", { antialias: false, depth: false });
  if (!gl?.getExtension("WEBGL_compressed_texture_astc")) return null;
  const programme = lierLEncodeur(gl);
  if (!programme) return null;
  gl.useProgram(programme);
  const uNiveau = gl.getUniformLocation(programme, "uNiveau");
  gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer());

  // Chaque lecture part dans un tampon : attendre le GPU à chaque niveau figeait la page pendant tout le chargement.
  function encoderDansLeTampon(niveaux) {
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
    while (!gl.isContextLost() && gl.getSyncParameter(borne, gl.SYNC_STATUS) !== gl.SIGNALED) await new Promise((r) => setTimeout(r, RELEVE_MS));
    const lus = new Uint8Array(octets);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, tampon);
    gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, lus);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.deleteBuffer(tampon);
    gl.deleteSync(borne);
    return lus;
  }

  return {
    // `image` peut être fermée dès le retour de l'appel ; rend `null` si le contexte est tombé.
    async encoder(image, cote) {
      const carte = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, carte);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_NEAREST);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, image);
      gl.generateMipmap(gl.TEXTURE_2D);
      const niveaux = niveauxDe(image, cote);
      const cible = gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER, cible);
      gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA32UI, enBlocs(niveaux[0].width), enBlocs(niveaux[0].height));
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, cible);
      const tampon = encoderDansLeTampon(niveaux);
      gl.deleteTexture(carte);
      gl.deleteRenderbuffer(cible);
      const blocs = await lireLeTampon(tampon, octetsDe(niveaux));
      if (gl.isContextLost()) return null;
      return niveaux.map(({ width, height, debut, octets }) => ({ data: blocs.subarray(debut, debut + octets), width, height }));
    },
    fermer() { gl.getExtension("WEBGL_lose_context")?.loseContext(); },
  };
}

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
