"""El atlas chico de los animales y su carga: pelo corto, melena, cuero pelado, casco, ojo y tela de fardo. Los pelos y el cuero van en pardo claro, casi gris: el color de cada bicho se lo da el tono de la pieza.

    P = T.familia("pelaje")        # y desde ahí: volumen(m, eje, 20, 14, "pelo", ...), mechon(m, ...)

Lo pinta arte/unidades/construir.sh atlas_pelaje, con las herramientas de arte/normandos/lienzo.py. 448 píxeles son un casillero. LIBRE dice qué lugar queda para
otra franja; las que están no se mudan, porque hay modelos que las leen ahí. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1] / "normandos")]

LADOS = (1024, 512)
FRANJAS = {      # nombre: (x, y, ancho, alto). A la izquierda, lo de todo animal con pelo; a la derecha, lo del camello
    "pelo": (0, 0, 512, 192),            # pelo corto y lanudo: u = para donde va el pelo
    "melena": (0, 192, 512, 128),        # pelo largo en mechones, colgando: u = a lo ancho, v = de la raíz a la punta
    "piel": (0, 320, 512, 96),           # cuero pelado, con arrugas: hocico, panza, callos. u = a lo largo de la arruga
    "casco": (0, 416, 128, 64),          # pezuña, uña o cuerno: u = de la raíz a la punta
    "ojo": (128, 416, 64, 64),           # el iris en el medio
    "lana": (512, 0, 512, 160),          # lana larga en mechones encimados, que caen hacia u = 0
    "cara": (512, 160, 512, 256),        # media cabeza de camello, ya con su color: u = de la nuca al labio, v = de arriba (la frente) a abajo (la quijada)
    "bolsa": (192, 416, 320, 96),        # tela gruesa del color del reino, arrugada: para fardos, alforjas y borlas. Las arrugas cruzan a lo ancho
}
LIBRE = [(0, 480, 192, 32), (512, 416, 512, 96)]


def pintar():
    import atlas
    import lienzo as L_
    from lienzo import Lienzo, borrosa, cuadricula, f32, material, mez, n01, png, rampa, rgb, ruido, sembrar, suave, tam

    def correr(z, dy, dx=0):
        """El mismo dibujo con cada punto corrido, interpolando: así las hebras se curvan sin cortarse."""
        h, w = z.shape
        Y, X = cuadricula(h, w)
        y, x = (Y + dy) % h, (X + dx) % w
        i, j = np.floor(y).astype(int), np.floor(x).astype(int)
        p, q = y - i, x - j
        i0, j0, i1, j1 = i % h, j % w, (i + 1) % h, (j + 1) % w
        return ((z[i0, j0] * (1 - q) + z[i0, j1] * q) * (1 - p) + (z[i1, j0] * (1 - q) + z[i1, j1] * q) * p).astype(f32)

    @material(2001)
    def pelo(L):
        h, w = tam("pelo")
        onda = 6 * ruido(h, w, 1.8, ax=1.3) + 1.6 * ruido(h, w, 1.5)          # la lana hace rulos: las hebras no van derechas
        hebra, mata = correr(borrosa(ruido(h, w, .55, ax=9, ay=.9), .5), onda), correr(ruido(h, w, 1.0, ax=5.5, corte=.012), onda)
        grande, rulo = ruido(h, w, 1.9), correr(ruido(h, w, 1.2, ax=1.5, corte=.015), onda)
        c = rampa(.52 + .050 * hebra + .040 * mata + .055 * grande + .012 * rulo, [(112, 94, 74), (158, 136, 108), (184, 162, 131), (214, 194, 162)])
        L.poner("pelo", c, .55 * hebra + 1.0 * mata + .8 * rulo, .96 - .04 * n01(hebra), fuerza=.32, ao=.34, radio=5, filo=.08, mugre=.16)

    @material(2002)
    def melena(L):
        h, w = tam("melena")
        Y, X = cuadricula(h, w)
        onda = 13 * ruido(h, w, 2.0, ay=1.7) * (.3 + Y / h)
        hebra, mata = correr(borrosa(ruido(h, w, .8, ay=24, ax=.9), .5), 0, onda), correr(ruido(h, w, 1.2, ay=12), 0, onda)
        t = Y / h
        c = rampa(.42 + .075 * hebra + .085 * mata + .20 * t, [(94, 76, 59), (140, 117, 91), (180, 156, 124), (212, 190, 157)])
        L.poner("melena", c, .8 * hebra + 2.0 * mata, .93, fuerza=.65, ao=.6, radio=5, filo=.12, mugre=.32)

    @material(2003)
    def piel(L):
        h, w = tam("piel")
        arruga = ruido(h, w, 1.25, ax=3.2, corte=.006)
        arruga = borrosa(arruga, .8)
        gr = suave(.12, .0, np.abs(arruga)) * suave(-.2, 1.2, ruido(h, w, 1.6))
        poro, medio = ruido(h, w, .9), ruido(h, w, 1.6)
        c = rampa(.58 + .10 * medio + .05 * poro, [(110, 90, 76), (158, 134, 114), (194, 170, 148)])
        c = mez(c, c * .62, gr * .8)
        L.poner("piel", c, .6 * poro + 1.6 * arruga - 2.2 * gr, .72 - .06 * n01(medio), fuerza=.7, ao=.9, radio=4, mugre=.3)

    @material(2004)
    def casco(L):
        h, w = tam("casco")
        Y, X = cuadricula(h, w)
        anillo, veta = ruido(h, w, 1.2, ay=9), borrosa(ruido(h, w, 1.0, ax=14), .5)
        c = rampa(.34 + .13 * anillo + .12 * veta + .30 * X / w, [(44, 36, 30), (92, 76, 62), (146, 126, 104), (188, 168, 142)])
        L.poner("casco", c, 1.4 * anillo + .8 * veta, .52, fuerza=.7, ao=.8, radio=4, filo=.1, mugre=.3)

    @material(2005)
    def ojo(L):
        h, w = tam("ojo")
        Y, X = cuadricula(h, w)
        r, g = np.hypot(X - 31.5, Y - 31.5) / 32, np.arctan2(Y - 31.5, X - 31.5)
        raya = np.sin(g * 23 + 2 * ruido(h, w, 1.2)) * .5
        c = mez(np.full((h, w, 3), .11, f32) * rgb(255, 235, 215), rampa(.45 + .25 * raya + .4 * (.5 - r), [(26, 13, 6), (74, 40, 18), (128, 78, 38)]), suave(.80, .70, r))
        c = mez(c, rgb(4, 3, 3), suave(.40, .32, r))
        brillo = np.hypot(X - 40, Y - 21) / 32
        c = mez(c, rgb(225, 230, 235), suave(.13, .07, brillo))
        L.poner("ojo", c, np.zeros((h, w), f32), .10, ao=0)

    @material(2006)
    def bolsa(L):
        h, w = tam("bolsa")
        Y, X = cuadricula(h, w)
        pliegue = borrosa(ruido(h, w, 1.5, ax=.8, ay=3.2, corte=.012), 1.2)
        chica, medio, gde = borrosa(ruido(h, w, 1.2, ay=1.8, corte=.02), .8), ruido(h, w, 1.5), ruido(h, w, 2.0)
        trama = np.sin(X * 2 * math.pi / 3.2) * .5 + np.sin(Y * 2 * math.pi / 3.2) * .5
        lum = .62 + .050 * pliegue + .02 * chica + .012 * gde + .030 * trama
        c = np.repeat(lum[..., None], 3, 2) * rgb(255, 252, 246)
        gasto = suave(1.5, 3.0, medio + .4 * gde) * .5                                 # donde roza se le va la tintura
        L.poner("bolsa", mez(c, rgb(170, 156, 130), gasto * .55), 4.2 * pliegue + 1.4 * chica + .5 * trama, .94, masc=1 - .6 * gasto, fuerza=.62, ao=.6, radio=6, filo=.08, mugre=.20)

    @material(2007)
    def lana(L):
        """Mechón por mechón, de abajo para arriba: cada uno termina en punta y tapa la raíz del que sigue."""
        h, w = tam("lana")
        Y, X = cuadricula(h, w)
        alt, tono, raiz = np.zeros((h, w), f32), np.full((h, w), .3, f32), np.zeros((h, w), f32)
        fino = ruido(h, w, .7, ax=14, ay=.8)
        for x0 in np.sort(L_.G.uniform(-20, w + 90, 420)):                       # x0: la raíz; la punta, a la izquierda
            y0, largo, ancho = L_.G.uniform(0, h), L_.G.uniform(60, 130), L_.G.uniform(7, 17)
            rulo, fase, claro = L_.G.uniform(2, 9), L_.G.uniform(0, 6.28), L_.G.normal() * .055
            a, b = int(max(0, x0 - largo)), int(min(w, x0 + 1))
            if b - a < 2:
                continue
            t = (x0 - X[:, a:b]) / largo
            medio = y0 + rulo * (np.sin(fase + 4.2 * t) - math.sin(fase))
            y = (Y[:, a:b] - medio + h / 2) % h - h / 2
            q = y / (ancho * np.clip(1.15 * np.maximum(1 - t, 0) ** .62, .03, 1) * suave(-.02, .10, t) + .4)
            va = np.abs(q) < 1
            lomo = np.sqrt(np.maximum(0, 1 - q * q))
            surco = np.sin(q * 6.5 + fase) * .10
            alt[:, a:b] = np.where(va, 1.2 + 2.2 * lomo + 1.0 * t + 1.6 * surco, alt[:, a:b])
            tono[:, a:b] = np.where(va, .34 + .17 * lomo + .20 * t + claro + .5 * surco, tono[:, a:b])
        alt, tono = borrosa(alt, .6, True), borrosa(tono, .55, True)              # lana, no corteza: sin cantos duros
        c = rampa(tono + .085 * fino, [(92, 74, 57), (150, 127, 99), (190, 167, 134), (224, 204, 172)])
        L.poner("lana", c, alt + .6 * fino, .97, fuerza=.55, ao=.35, radio=5, filo=.05, mugre=.12)

    @material(2008)
    def cara(L):
        """La media cabeza, en la medida de camello_cabeza.py: cada punto de la textura sabe a qué lugar de la cara va."""
        import camello_cabeza as C
        h, w = tam("cara")
        Y, X = cuadricula(h, w)
        x, a = (X - 4) / (w - 8), np.radians(180 * (1 - (Y - 4) / (h - 8)))        # a: 0 abajo, 180 arriba, como en formas.volumen
        xs = np.linspace(0, .985, 200)
        t = np.array([C.corte(k) for k in xs])
        arriba, abajo, ancho, medio = (np.interp(x, xs, t[:, k]) for k in range(4))
        co = -np.cos(a)
        z = medio + np.sign(co) * np.abs(co) ** (2 / 2.2) * np.where(co > 0, arriba - medio, medio - abajo)
        y = ancho * np.abs(np.sin(a)) ** (2 / 2.2)
        gde, med = ruido(h, w, 1.9), ruido(h, w, 1.4)
        onda = 7 * ruido(h, w, 1.9)
        hebra = correr(borrosa(ruido(h, w, .6, ax=7, ay=.8), .5), onda)
        ceniza = suave(*C.CENIZA, x + .035 * gde + .012 * hebra)
        c = mez(rgb(206, 168, 122), rgb(180, 158, 134), ceniza)
        c = mez(c, rgb(150, 112, 78), .55 * suave(-.20, -.32, z + .03 * gde) * suave(.62, .48, x))        # la quijada
        c = c * (1 + .055 * hebra + .045 * gde + .02 * med)[..., None]
        costado = suave(.05, .09, y)
        # la ojera, con el párpado de arriba más claro por encima
        ojo = C.al_ojo(x, z)
        c = mez(c, rgb(104, 72, 50), .80 * suave(C.OJERA[1], C.OJERA[0], ojo + .012 * gde) * costado)
        c = mez(c, rgb(40, 27, 20), suave(.095, .055, ojo) * costado)
        lagrimal = np.hypot((x - .60) / 2.4, z + .055 + .35 * (x - .60))
        c = mez(c, rgb(96, 68, 50), .55 * suave(.030, .008, lagrimal) * costado)
        # el ollar, hundido: la raja negra, su borde claro arriba y la sombra que deja
        o = C.al_ollar(x, z)
        c = mez(c, rgb(108, 84, 70), .55 * suave(.042, .018, o) * suave(.02, .05, y))
        c = mez(c, rgb(16, 10, 9), suave(.014, .007, o) * suave(.02, .05, y))
        # la boca, sombra blanda y raya fina; los labios, con arrugas
        d = z - C.raya(x)
        largo = suave(C.BOCA[-1][0] - .01, C.BOCA[-1][0] + .05, x)
        c = mez(c, rgb(112, 86, 72), .65 * largo * suave(.034, .004, np.abs(d + .008)))
        c = mez(c, rgb(22, 14, 12), largo * suave(.0115, .004, np.abs(d)))
        labio = suave(.70, .82, x) * suave(.085, .03, np.abs(d))
        arruga = np.sin(x * 150 + 5 * med + d * 40) * labio
        c = c * (1 + .05 * arruga)[..., None]
        poro = (ruido(h, w, .3) > 2.1) * labio                                       # de donde salen los bigotes
        c = mez(c, rgb(84, 62, 50), .6 * borrosa(poro.astype(f32), .7))
        c = mez(c, rgb(70, 48, 38), .8 * suave(.012, .004, y) * suave(.93, .96, x) * (co > -.3))      # el labio de arriba, partido
        alt = .55 * hebra + .5 * med + .8 * arruga - 5 * suave(.024, .006, o) * suave(.02, .05, y) + 2.2 * np.exp(-((o - .034) / .012) ** 2) * (z > C.OLLAR[1][2] - .01) - 3 * largo * suave(.018, .004, np.abs(d)) + 1.6 * largo * np.exp(-((d - .032) / .018) ** 2)
        L.poner("cara", c, alt, .95 - .22 * suave(.75, .95, x), fuerza=.45, ao=.35, radio=5, mugre=.10)

    atlas.sumar("pelaje", FRANJAS, *LADOS)
    L = Lienzo(*LADOS)
    L.nor[...], L.col[...], L.orm[...] = (0, 0, 1), .4, (1, .9, 0)
    for n, (semilla, f) in L_.TODOS.items():
        sembrar(semilla)
        f(L)
    d = pathlib.Path(__file__).resolve().parents[2] / ".sk/unidades"
    d.mkdir(parents=True, exist_ok=True)
    png(d / "pelaje_color.png", np.dstack([L.col, L.alfa()]))
    png(d / "pelaje_normal.png", L.nor * .5 + .5)
    png(d / "pelaje_orm.png", L.orm)
    print("pintado: pelaje, %d x %d" % LADOS)


if __name__ == "__main__":
    pintar()
