// Ce que vaut le plus grand entier d'un attribut normalisé (`denormalize` de three).
const MAXIMUM = new Map([[Int8Array, 127], [Uint8Array, 255], [Int16Array, 32767], [Uint16Array, 65535]]);

/** Les sommets d'un maillage dans le monde, x y z à la suite. Pris un à un dans des Vector3, ils coûtaient des secondes à un iPhone sans JIT. */
export function sommetsDansLeMonde({ geometry: { attributes: { position } }, matrixWorld }) {
  const [m0, m1, m2, , m4, m5, m6, , m8, m9, m10, , m12, m13, m14] = matrixWorld.elements;
  const { array, stride: pas } = position.isInterleavedBufferAttribute ? position.data : { array: position.array, stride: position.itemSize };
  const maximum = position.normalized ? MAXIMUM.get(array.constructor) : 0, sommets = new Float64Array(position.count * 3);
  for (let i = 0, lu = position.offset ?? 0; i < sommets.length; i += 3, lu += pas) {
    let x = array[lu], y = array[lu + 1], z = array[lu + 2];
    if (maximum) {
      x = Math.max(x / maximum, -1);
      y = Math.max(y / maximum, -1);
      z = Math.max(z / maximum, -1);
    }
    sommets[i] = m0 * x + m4 * y + m8 * z + m12;
    sommets[i + 1] = m1 * x + m5 * y + m9 * z + m13;
    sommets[i + 2] = m2 * x + m6 * y + m10 * z + m14;
  }
  return sommets;
}
