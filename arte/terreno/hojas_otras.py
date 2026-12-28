# Las láminas de hojas de los otros dos terrenos, en los mismos lugares que las del normal (hojas.py): con ellas, los mismos árboles son otros.
#   nevado    ramas peladas con nieve encima y alguna hoja que no cayó; ramitas finas; rama de abeto azul cargada de nieve; fronda seca y escarchada
#   arido     hojita rala de acacia; escamas tupidas de ciprés; rama de pino seco; fronda amarilla
# De guía, I_PLANT2.RES e I_PLANT3.RES (1998). Uso: blender --background -t 4 --python hojas_otras.py -- nevado|arido     Salida: hojas_NOMBRE_color.png
# 7k-moderno, GPL-3.0-or-later
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hojas import *

BLANCA = ("#eef2f7", "#dfe7f0", "#ccd8e6")
CORTEZA = "#54493d"


def copos(r, x, y, z, radio, chato=(.35, .6)):
    """Nieve apoyada: bultitos blandos que se pisan."""
    n = len(x); c = np.array([color(h) for h in BLANCA])[r.integers(0, 3, n)] * r.uniform(.94, 1.04, n)[:, None]
    return guijarros(r, x, y, z, radio, np.clip(c, 0, 1), 2, chato, .30, 3, (.62, 1.0), 1.0)


def sobre(r, ejes, por_largo, radio, alto, falta=.0):
    """Nieve a lo largo de esas ramas; falta: qué parte quedó pelada, de a tramos."""
    X, Y, Z, R = [], [], [], []
    for c, fuerza in ejes:
        l = np.linalg.norm(np.diff(c, axis=0), axis=1).sum(); n = max(int(l * por_largo), 2)
        u = np.sort(r.uniform(0, 1, n)) * (len(c) - 1.001); i = u.astype(int); q = c[i] + (c[i + 1] - c[i]) * (u - i)[:, None]
        hay = np.sin(u / len(c) * 9 + r.uniform(0, 6)) * .5 + .5 >= falta
        q = q[hay]; m = len(q)
        X.append(q[:, 0] + r.normal(0, radio * .25, m)); Y.append(q[:, 1] + r.normal(0, radio * .25, m)); Z.append(q[:, 2] + alto); R.append(radio * r.uniform(.55, 1.25, m) * fuerza)
    return copos(r, *map(np.concatenate, (X, Y, Z, R)))


def pelada(r, ramas, gruesa, hijas, hojas, tonos, con_nieve, radio=.70):
    """Rama sin hojas vista de arriba: sale del medio, se abre en ramitas, y encima la nieve."""
    p, ejes = [], []
    def rama(o, a, l, g, nivel):
        t = np.linspace(0, 1, 6)[:, None]; tuerce = r.uniform(-1, 1)
        c = o + np.array([np.cos(a), np.sin(a), 0]) * l * t + np.array([-np.sin(a), np.cos(a), 0]) * .20 * l * np.sin(t * 2.6) * tuerce + np.array([0, 0, .12]) * (1 - t) * (nivel == 0)
        p.append(tallo(c, g, g * .45, color(CORTEZA) * r.uniform(.8, 1.25))); ejes.append((c, mezclar(.55, 1., min(g / gruesa, 1))))
        if nivel < 2:
            for k in range(hijas - nivel):
                u = r.uniform(.25, .95); i = min(int(u * 5), 4); rama(c[i] + (c[i + 1] - c[i]) * (u * 5 - i), a + r.choice([-1, 1]) * r.uniform(.35, .95), l * r.uniform(.36, .52), g * .64, nivel + 1)
    for i in range(ramas):
        a = i * 2 * np.pi / ramas + r.uniform(-.25, .25); rama(np.array([np.cos(a), np.sin(a), 0]) * .04, a, radio * r.uniform(.62, .84), gruesa, 0)
    if hojas:
        e = [ejes[k][0][r.integers(2, 6)] for k in r.integers(0, len(ejes), hojas)]; b = np.array(e) + r.normal(0, .02, (hojas, 3))
        t = np.array([color(c) for c in tonos])[r.integers(0, len(tonos), hojas)] * r.uniform(.8, 1.2, hojas)[:, None]
        p.append(poner_hojas(hoja(ROBLE), b, r.uniform(0, 6.28, hojas), r.normal(.0, .4, hojas), r.uniform(.10, .17, hojas), t, r.normal(0, .6, hojas)))
    p.append(sobre(r, ejes, con_nieve, .040, .018, .22))      # bultos grandes: de lejos, los chicos eran puntos sueltos
    return p


def abeto_nevado(r):
    """La rama de abeto, de aguja azulada, con la nieve apoyada en el medio de cada ramilla: en el borde se ve la aguja."""
    p = abeto(r); v, c, k = p[-1]                                          # las agujas son la última pieza: del verde al azul del dibujo original
    p[-1] = (v, c, np.clip(k * np.array([.72, 1.02, 1.75]), 0, 1))
    ejes = [(np.array([[.03 * np.sin(t * 3), -.98 + 1.93 * t, .12 - .12 * t] for t in np.linspace(0, 1, 10)]), 1.25)]
    for i in range(15):
        t = .05 + i / 15 * .9; o = ejes[0][0][min(int(t * 9), 9)]
        for s in (-1, 1):
            l = .62 * (1 - t) ** .75 + .05; a = np.pi / 2 - s * .95; u = np.linspace(.06, 1, 7)[:, None]
            ejes.append((o + np.array([np.cos(a), np.sin(a), 0]) * l * u + np.array([0, .10, -.08]) * u ** 2, 1.))
    p.append(sobre(r, ejes, 150, .034, .045, .20)); p.append(sobre(r, ejes, 40, .052, .040, .45))
    return p


def fronda_seca(r, tono, escarcha):
    p = [(v, c, k @ np.full((3, 3), 1 / 3) * color(tono) / color(tono).mean() * 1.5) for v, c, k in helecho(r)]
    if escarcha:
        n = 90; t = r.uniform(.1, 1, n); p.append(copos(r, r.normal(0, .16, n) * np.sin(np.pi * np.minimum(t * .8 + .16, 1)) * 1.6, -.97 + 1.9 * t, np.full(n, .10), r.uniform(.012, .030, n)))
    return p


if __name__ == "__main__":
    nombre = sys.argv[sys.argv.index("--") + 1]; r = azar(177 if nombre == "nevado" else 277)
    if nombre == "nevado":
        L = [pelada(r, 8, .030, 5, 60, ("#7a5230", "#8d6238", "#5f4229"), 46), pelada(r, 12, .024, 5, 0, (), 40), abeto_nevado(r), fronda_seca(r, "#9a7d4e", True)]
    else:
        L = [ramita(r, hoja(ABEDUL * .62, .2), 300, .125, ("#7f8450", "#989a5c", "#676d40", "#b0a665"), .92), ramita(r, hoja(ABEDUL * .9, .3), 900, .085, ("#5f7038", "#71813f", "#4c5c30", "#8b8a45"), .90),
             [(v, c, np.clip(k * np.array([1.75, 1.15, .72]), 0, 1)) for v, c, k in abeto(r)], fronda_seca(r, "#b09a55", False)]
    guardar_laminas(f"hojas_{nombre}_color", [lamina(l) for l in L])
    print(nombre, "lista")
