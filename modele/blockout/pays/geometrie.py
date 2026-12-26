"""La géométrie plane des emprises : aires, retraits, coupes. Anneaux ouverts, pur Python."""
import math
import zlib

COTE_MIN = 0.15        # m : un côté plus court ne se voit pas, et fausse les retraits


def tirage(cle, rang):
    """Un nombre de 0 à 1 que la clé et le rang fixent une fois pour toutes."""
    return zlib.crc32(f"{cle}#{rang}".encode()) / 0xffffffff


def aire(anneau, signee=False):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(anneau, anneau[1:] + anneau[:1])) / 2
    return a if signee else abs(a)


def direct(anneau):
    return list(anneau) if aire(anneau, signee=True) > 0 else list(anneau)[::-1]


def centre(anneau):
    return sum(x for x, _ in anneau) / len(anneau), sum(y for _, y in anneau) / len(anneau)


def dans(p, anneau):
    x, y = p
    impair = False
    for (x0, y0), (x1, y1) in zip(anneau, anneau[1:] + anneau[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            impair = not impair
    return impair


def distance_au_segment(p, a, b):
    ux, uy = b[0] - a[0], b[1] - a[1]
    long2 = ux * ux + uy * uy
    t = 0 if long2 == 0 else min(max(((p[0] - a[0]) * ux + (p[1] - a[1]) * uy) / long2, 0), 1)
    return math.dist(p, (a[0] + ux * t, a[1] + uy * t))


def distance_au_bord(p, anneau):
    return min(distance_au_segment(p, a, b) for a, b in zip(anneau, anneau[1:] + anneau[:1]))


def _epure(anneau):
    garde = []
    for p in anneau:
        if not garde or math.dist(p, garde[-1]) > COTE_MIN:
            garde.append(p)
    while len(garde) > 1 and math.dist(garde[0], garde[-1]) <= COTE_MIN:
        garde.pop()
    return garde


def rentrer(anneau, retrait):
    """L'anneau direct rentré de `retrait` mètres, point pour point ; None s'il se replie sur lui-même."""
    n = len(anneau)
    cotes = []
    for p, q in zip(anneau, anneau[1:] + anneau[:1]):
        longueur = math.dist(p, q)
        if longueur < COTE_MIN:
            return None
        cotes.append(((q[0] - p[0]) / longueur, (q[1] - p[1]) / longueur))
    rentre = []
    for i, p in enumerate(anneau):
        (ax, ay), (bx, by) = cotes[i - 1], cotes[i]
        nx, ny = -(ay + by), ax + bx
        saillie = (nx * -by + ny * bx)
        if saillie < 0.25:
            return None
        rentre.append((p[0] + nx * retrait / saillie, p[1] + ny * retrait / saillie))
    for i in range(n):
        p, q = rentre[i], rentre[(i + 1) % n]
        if (q[0] - p[0]) * cotes[i][0] + (q[1] - p[1]) * cotes[i][1] <= 0.02:
            return None
    return rentre


def _moitie(anneau, axe, seuil):
    """La part de l'anneau où la projection sur `axe` dépasse `seuil` (Sutherland-Hodgman)."""
    garde = []
    for p, q in zip(anneau, anneau[1:] + anneau[:1]):
        dp, dq = (r[0] * axe[0] + r[1] * axe[1] - seuil for r in (p, q))
        if dp >= 0:
            garde.append(p)
        if dp * dq < 0:
            t = dp / (dp - dq)
            garde.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return _epure(garde)


def scinder(anneau, aire_max, cle, reste=6):
    """Coupe l'emprise en travers de sa longueur jusqu'à ce que chaque part tienne sous `aire_max`."""
    if aire(anneau) <= aire_max * (0.8 + 0.7 * tirage(cle, 0)) or reste == 0:
        return [anneau]
    p, q = max(zip(anneau, anneau[1:] + anneau[:1]), key=lambda c: math.dist(*c))
    longueur = math.dist(p, q)
    u = ((q[0] - p[0]) / longueur, (q[1] - p[1]) / longueur)
    etendue = lambda axe: [r[0] * axe[0] + r[1] * axe[1] for r in anneau]
    axe = max((u, (-u[1], u[0])), key=lambda a: max(etendue(a)) - min(etendue(a)))
    bas, haut = min(etendue(axe)), max(etendue(axe))
    seuil = bas + (haut - bas) * (0.38 + 0.24 * tirage(cle, 8))
    parts = [_moitie(anneau, axe, seuil), _moitie(anneau, (-axe[0], -axe[1]), -seuil)]
    if any(len(part) < 3 or aire(part) < 12 for part in parts):
        return [anneau]
    return [corps for k, part in enumerate(parts) for corps in scinder(part, aire_max, f"{cle}.{k}", reste - 1)]
