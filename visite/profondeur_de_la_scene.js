// La distance à l'œil de ce que la scène a tracé, relue dans sa profondeur par les passes d'écran que la géométrie arrête.
export const PROFONDEUR_DE_LA_SCENE = { tProfondeur: { value: null }, uProche: { value: 0 }, uLoin: { value: 0 } };

export const DISTANCE_LUE = /* glsl */`
    uniform sampler2D tProfondeur;
    uniform float uProche, uLoin;
    // En mètres ; nulle sur le ciel, qui n'écrit pas sa profondeur.
    float distanceLue(vec2 uv){
      float profondeur = texture2D(tProfondeur, uv).x;
      return profondeur >= 1.0 ? 0.0 : uProche * uLoin / (uLoin - profondeur * (uLoin - uProche));
    }`;

// Le lieu et la face d'un pixel, dans le repère de l'œil, refaits de sa distance et de celle de ses voisins.
export const POSITION_LUE = /* glsl */`${DISTANCE_LUE}
    uniform float uTanFov, uAspect;
    // La position de vue se déduit de la distance par le rayon qui traverse le pixel.
    vec3 positionVue(vec2 uv, float z){
      return vec3((uv * 2.0 - 1.0) * uTanFov * vec2(uAspect, 1.0) * z, -z);
    }

    // De chaque côté, le voisin le plus proche en distance : celui d'au-delà d'une arête fausserait la face.
    vec3 normaleVue(vec2 uv, vec3 P, vec2 texel){
      vec2 dx = vec2(texel.x, 0.0), dy = vec2(0.0, texel.y);
      vec3 est = positionVue(uv + dx, distanceLue(uv + dx)) - P, ouest = P - positionVue(uv - dx, distanceLue(uv - dx));
      vec3 nord = positionVue(uv + dy, distanceLue(uv + dy)) - P, sud = P - positionVue(uv - dy, distanceLue(uv - dy));
      return normalize(cross(abs(est.z) < abs(ouest.z) ? est : ouest, abs(nord.z) < abs(sud.z) ? nord : sud));
    }`;
