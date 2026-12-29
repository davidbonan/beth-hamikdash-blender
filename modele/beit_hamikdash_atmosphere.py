#!/usr/bin/env python3
"""L'atmosphère de Jérusalem en tables, une par hauteur de soleil : la visite n'a plus qu'à les lire.

    .venv/bin/python modele/beit_hamikdash_atmosphere.py      # ~20 s, écrit visite/atmosphere.bin et visite/atmosphere.json

Diffusion de Rayleigh, de Mie et ozone, avec les rebonds d'ordre supérieur (Hillaire, « A Scalable and Production Ready
Sky and Atmosphere Rendering Technique », EGSR 2020). Tout est rapporté au soleil sous lequel la lumière a été cuite :
à cette hauteur-là, la visite garde exactement son soleil.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources_de_lumiere import SOLEIL  # noqa: E402

VISITE = Path(__file__).resolve().parents[1] / "visite"

SOL_KM, TOIT_KM = 6360.0, 6460.0
ALTITUDE_KM = 0.75
RAYLEIGH, HAUTEUR_RAYLEIGH = np.array([5.802e-3, 13.558e-3, 33.1e-3]), 8.0
# Au niveau de la mer, par kilomètre : du Temple, soixante-cinq kilomètres de visibilité, un matin clair de Judée. CHOIX, entre un lendemain de pluie et un jour de sharav.
MIE_EXTINCTION, HAUTEUR_MIE = 0.11, 1.2
MIE_DIFFUSE = 0.92 * MIE_EXTINCTION
OZONE, ALTITUDE_OZONE, DEMI_COUCHE_OZONE = np.array([0.650e-3, 1.881e-3, 0.085e-3]), 25.0, 15.0
ALBEDO_DU_SOL = 0.3
LUMA = np.array([0.2126, 0.7152, 0.0722])
CUISSON = float(np.degrees(np.arcsin(SOLEIL[1] / np.linalg.norm(SOLEIL))))

HAUTEURS = np.array([-18, -15, -12, -10, -8, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 8, 10, 12.5, 15, 18, 21, 25, 30, 35, 40, 47, 54, 62, 70], float)
AZIMUTS, ELEVATIONS = 32, 32
# Ce que l'œil garde de la clarté d'une cour, en parts du matin de la cuisson : elle varie de un à dix mille, l'œil la suit presque toute.
CLARTE_VUE = {-18: 0.02, -14: 0.06, -10: 0.13, -6: 0.24, -3: 0.34, 0: 0.45, 3: 0.60, 6: 0.72, 10: 0.82, 15: 0.92, 25: 1.0, 35: 1.06, 47: 1.12, 70: 1.18}
# Il blanchit la moitié de ce qui teinte la lumière, et perd les couleurs avec le jour (effet Purkinje).
BLANCS_RETROUVES = 0.5
COULEURS_GARDEES = {-18: 0.40, -12: 0.50, -6: 0.62, 0: 0.80, 8: 1.0}
# À la cuisson, le ciel pose au sol le quart de ce qu'y pose le soleil (CIEL de beit_hamikdash_occlusion.py).
CIEL_SUR_SOLEIL = 0.25
# Le bleu calculé en trois couleurs sort deux fois trop sombre : à 25° de soleil, un zénith clair fait 0,023 à 0,042 fois l'éclairement du rayon (Krochmann, trouble 3 à 4,3), les tables 0,015.
CLARTE_DU_BLEU = 1.9


def densites(altitude):
    altitude = np.maximum(altitude, 0.0)
    return (np.exp(-altitude / HAUTEUR_RAYLEIGH), np.exp(-altitude / HAUTEUR_MIE),
            np.maximum(0.0, 1.0 - np.abs(altitude - ALTITUDE_OZONE) / DEMI_COUCHE_OZONE))


def extinction(altitude):
    rayleigh, mie, ozone = densites(altitude)
    return rayleigh[..., None] * RAYLEIGH + mie[..., None] * MIE_EXTINCTION + ozone[..., None] * OZONE


def jusqu_au_toit(r, mu):
    return -r * mu + np.sqrt(np.maximum(r * r * (mu * mu - 1.0) + TOIT_KM**2, 0.0))


def touche_le_sol(r, mu):
    return (mu < 0.0) & (r * r * (mu * mu - 1.0) + SOL_KM**2 >= 0.0)


def jusqu_au_bout(r, mu):
    au_sol = -r * mu - np.sqrt(np.maximum(r * r * (mu * mu - 1.0) + SOL_KM**2, 0.0))
    return np.where(touche_le_sol(r, mu), au_sol, jusqu_au_toit(r, mu))


def transmise_vers_l_astre(r, mu, pas=80):
    """Ce que l'air laisse passer du soleil jusqu'à `r`, nul sous l'horizon ; le bord du disque s'éteint sur un demi-degré."""
    longueur = jusqu_au_toit(r, mu)
    t = (np.arange(pas) + 0.5) / pas
    d = longueur[..., None] * t
    altitude = np.sqrt(r[..., None] ** 2 + d * d + 2 * r[..., None] * mu[..., None] * d) - SOL_KM
    profondeur = extinction(altitude).sum(axis=-2) * (longueur / pas)[..., None]
    horizon = -np.sqrt(np.maximum(1.0 - (SOL_KM / r) ** 2, 0.0))
    leve = np.clip((mu - horizon) / 0.0093 + 0.5, 0.0, 1.0)
    return np.exp(-profondeur) * leve[..., None]


class Table:
    """Une grandeur RVB tabulée en altitude et en cosinus de l'astre, relue en bilinéaire."""

    def __init__(self, fonction, altitudes=48, cosinus=192):
        self.r = SOL_KM + np.linspace(0.0, 1.0, altitudes) ** 2 * (TOIT_KM - SOL_KM - 1e-3) + 1e-4
        self.u = np.linspace(-1.0, 1.0, cosinus)
        r, u = np.meshgrid(self.r, self.u, indexing="ij")
        self.valeurs = fonction(r, np.sign(u) * u * u)

    def __call__(self, r, mu):
        i = np.sqrt(np.clip((r - SOL_KM) / (TOIT_KM - SOL_KM), 0, 1)) * (len(self.r) - 1)
        j = (np.sign(mu) * np.sqrt(np.abs(mu)) + 1) / 2 * (len(self.u) - 1)
        i0, j0 = np.clip(i.astype(int), 0, len(self.r) - 2), np.clip(j.astype(int), 0, len(self.u) - 2)
        a, b = (i - i0)[..., None], (j - j0)[..., None]
        v = self.valeurs
        return ((1 - a) * ((1 - b) * v[i0, j0] + b * v[i0, j0 + 1]) + a * ((1 - b) * v[i0 + 1, j0] + b * v[i0 + 1, j0 + 1]))


def rebonds_multiples(transmise, prises=64, pas=20):
    k = np.arange(prises) + 0.5
    mu, phi = 1 - 2 * k / prises, np.pi * (1 + 5**0.5) * k
    directions = np.stack([np.sqrt(1 - mu * mu) * np.cos(phi), mu, np.sqrt(1 - mu * mu) * np.sin(phi)], -1)

    def psi(r, mu_s):
        astre = np.stack([np.sqrt(np.maximum(1 - mu_s**2, 0)), mu_s, np.zeros_like(mu_s)], -1)
        recue, rendue = np.zeros((*r.shape, 3)), np.zeros((*r.shape, 3))
        for d in directions:
            longueur = jusqu_au_bout(r, np.full_like(r, d[1]))
            dt = longueur / pas
            traverse = np.ones((*r.shape, 3))
            for n in range(pas):
                t = (n + 0.5) * dt
                p = np.stack([d[0] * t, r + d[1] * t, d[2] * t], -1)
                rp = np.linalg.norm(p, axis=-1)
                mus = (p * astre).sum(-1) / rp
                ray, mie, _ = densites(rp - SOL_KM)
                diffuse = ray[..., None] * RAYLEIGH + mie[..., None] * MIE_DIFFUSE
                passe = np.exp(-extinction(rp - SOL_KM) * dt[..., None])
                integre = (1 - passe) / np.maximum(extinction(rp - SOL_KM), 1e-9)
                recue += traverse * diffuse * transmise(rp, mus) / (4 * np.pi) * integre
                rendue += traverse * diffuse * integre
                traverse *= passe
            au_sol = touche_le_sol(r, np.full_like(r, d[1]))
            p = np.stack([d[0] * longueur, r + d[1] * longueur, d[2] * longueur], -1)
            mus = (p * astre).sum(-1) / np.linalg.norm(p, axis=-1)
            recue += np.where(au_sol[..., None], traverse * ALBEDO_DU_SOL / np.pi * np.maximum(mus, 0)[..., None] * transmise(np.full_like(r, SOL_KM + 1e-3), mus), 0)
        return (recue / prises) / (1 - np.minimum(rendue / prises, 0.98))

    return Table(psi, altitudes=16, cosinus=48)


def ciel_sous(hauteur, transmise, rebonds, pas=56):
    """Le ciel vu du Temple : ce que Rayleigh et les rebonds en rendent, puis la diffusion de Mie, sans sa phase."""
    elevation = (np.arange(ELEVATIONS) / (ELEVATIONS - 1)) ** 2 * np.pi / 2
    azimut = np.arange(AZIMUTS) / (AZIMUTS - 1) * np.pi
    el, az = np.meshgrid(elevation, azimut, indexing="ij")
    d = np.stack([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)], -1)
    h = np.radians(hauteur)
    astre = np.array([np.cos(h), np.sin(h), 0.0])
    r0 = np.full(el.shape, SOL_KM + ALTITUDE_KM)
    longueur = jusqu_au_toit(r0, d[..., 1])
    cos_astre = d @ astre
    phase_rayleigh = 3 / (16 * np.pi) * (1 + cos_astre**2)
    lisse, mie_seule, traverse = np.zeros((*el.shape, 3)), np.zeros((*el.shape, 3)), np.ones((*el.shape, 3))
    bornes = (np.arange(pas + 1) / pas) ** 2
    for n in range(pas):
        dt = longueur * (bornes[n + 1] - bornes[n])
        t = longueur * 0.5 * (bornes[n + 1] + bornes[n])
        p = d * t[..., None]
        p[..., 1] += r0
        rp = np.linalg.norm(p, axis=-1)
        mus = (p @ astre) / rp
        ray, mie, _ = densites(rp - SOL_KM)
        ext = extinction(rp - SOL_KM)
        passe = np.exp(-ext * dt[..., None])
        integre = traverse * (1 - passe) / np.maximum(ext, 1e-9)
        direct = transmise(rp, mus)
        diffuse_ray, diffuse_mie = ray[..., None] * RAYLEIGH, mie[..., None] * MIE_DIFFUSE
        lisse += integre * (diffuse_ray * direct * phase_rayleigh[..., None] + (diffuse_ray + diffuse_mie) * rebonds(rp, mus))
        mie_seule += integre * diffuse_mie * direct
        traverse *= passe
    return lisse, mie_seule


def clarte(rvb):
    return rvb @ LUMA


def moyenne(ciel):
    """Le ciel qu'une dalle reçoit, tous azimuts confondus."""
    elevation = (np.arange(ELEVATIONS) / (ELEVATIONS - 1)) ** 2 * np.pi / 2
    poids = np.gradient(elevation) * np.sin(elevation) * np.cos(elevation)
    return (ciel.mean(axis=1) * poids[:, None]).sum(axis=0) / poids.sum()


def recue(hauteur, soleil, ciel):
    """Ce qu'une cour reçoit, en parts du matin de la cuisson : le ciel, et le soleil sur ses dalles comme sur ses murs."""
    prise = lambda h: max(np.sin(np.radians(h)), 0.0) + 0.6 * np.cos(np.radians(h))
    return (CIEL_SUR_SOLEIL * ciel + soleil * prise(hauteur) / prise(CUISSON)) / (1 + CIEL_SUR_SOLEIL)


def oeil(hauteur, lumiere):
    """Le gain de l'œil sur chaque couleur : son ouverture, et le blanc qu'il se refait."""
    teinte = np.maximum(lumiere / clarte(lumiere), 0.02)
    balance = teinte**-BLANCS_RETROUVES
    voulue = np.interp(hauteur, list(CLARTE_VUE), list(CLARTE_VUE.values()))
    return balance * voulue / clarte(balance * lumiere)


def main():
    transmise = Table(transmise_vers_l_astre)
    rebonds = rebonds_multiples(transmise)
    ici = lambda hauteurs: transmise_vers_l_astre(np.full(len(hauteurs), SOL_KM + ALTITUDE_KM), np.sin(np.radians(hauteurs)), pas=400)
    a_la_cuisson = ici(np.array([CUISSON]))[0]
    soleils = ici(HAUTEURS) / a_la_cuisson

    def ciel_de(hauteur):
        lisse, mie = ciel_sous(hauteur, transmise, rebonds)
        return np.stack([lisse * CLARTE_DU_BLEU, mie]) / clarte(a_la_cuisson)

    reference = moyenne(ciel_de(CUISSON)[0])
    tables, soleils_vus, gains = [], [], []
    for hauteur, soleil in zip(HAUTEURS, soleils):
        ciel = ciel_de(hauteur)
        gain = oeil(hauteur, recue(hauteur, soleil, moyenne(ciel[0]) / reference))
        vu = ciel * gain
        garde = np.interp(hauteur, list(COULEURS_GARDEES), list(COULEURS_GARDEES.values()))
        vu = clarte(vu)[..., None] * (1 - garde) + vu * garde
        tables.append(vu)
        soleils_vus.append(soleil * gain)
        gains.append(gain)
        print(f"  {hauteur:6.1f}°  gain {np.round(gain, 2)}  soleil {np.round(soleil * gain, 2)}  ciel moyen {np.round(moyenne(vu[0]) * 4.9, 3)}  zénith {np.round(vu[0][-1, 0] * 4.9, 3)}")

    tableau = np.stack(tables).astype(np.float16)
    (VISITE / "atmosphere.bin").write_bytes(tableau.tobytes())
    (VISITE / "atmosphere.json").write_text(json.dumps({
        "hauteurs": HAUTEURS.tolist(), "azimuts": AZIMUTS, "elevations": ELEVATIONS, "cuisson": round(CUISSON, 3),
        "soleil": np.round(soleils_vus, 5).tolist(), "gains": np.round(gains, 4).tolist(),
    }) + "\n")
    print(f"  visite/atmosphere.bin : {tableau.nbytes / 1e3:.0f} ko, {tableau.shape}")


if __name__ == "__main__":
    main()
