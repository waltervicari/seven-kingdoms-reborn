"""El atlas chico de las seis armas de guerra: lo que al de los edificios le falta. Hierro fundido ancho (el caño, la caldera), la púa entera, la cara de una rueda
maciza de tablones, madera pintada del color del reino que no se lava, madera hachada bien marcada, fuego, brasas y humo.

    import armas as A              # arte/unidades/armas.py lo carga y trae las piezas que lo usan

Lo pinta arte/unidades/construir.sh atlas_armas, con las herramientas de arte/normandos/lienzo.py. 448 píxeles son un casillero. LIBRE dice qué lugar queda para
otra franja; las que están no se mudan, porque hay modelos que las leen ahí. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1] / "normandos")]

LADOS = (512, 512)
FRANJAS = {      # nombre: (x, y, ancho, alto, cómo envejece). Las de 512 de ancho empalman consigo mismas a lo largo
    "fundido": (0, 0, 512, 160, ""),            # hierro fundido y pulido, con golpes y rajaduras finas. Empalma también de arriba a abajo
    "pintado": (0, 160, 512, 64, "madera"),     # un tablón pintado del color del reino (x=1), saltado en los cantos
    "cara": (0, 224, 224, 224, "madera"),       # la cara de una rueda maciza: tablones, dos travesaños clavados y el borde comido. El centro, en el medio
    "pua": (224, 224, 288, 64, ""),             # una púa entera: u = de la raíz herrumbrada a la punta brillante
    "fuego": (224, 288, 288, 96, ""),           # u = de la boca, casi blanca, a la punta roja
    "brasa": (224, 384, 96, 64, ""),            # carbón con las grietas encendidas
    "humo": (320, 384, 192, 64, ""),            # hollín y humo espeso
    "madero": (0, 448, 512, 64, "madera"),      # viga hachada, de veta muy marcada: u = a lo largo
}
LIBRE = []


def pintar():
    import atlas
    import lienzo as L_
    from lienzo import Lienzo, borrosa, cuadricula, f32, material, mez, n01, png, rampa, rgb, ruido, sembrar, suave, tam

    def veta(h, w, ax=9.0):
        """Las vetas de un tablón que corre a lo largo de u: finas y apretadas, casi derechas, con poros y algún nudo."""
        Y, X = cuadricula(h, w)
        onda = 1.5 * ruido(h, w, 2.2, ax=4.0)
        r = np.zeros((h, w), f32)
        for paso, p in ((9.7, .34), (4.9, .26), (2.7, .22)):
            r += p * np.sin((Y + onda * (1 + 3 / paso)) * 2 * math.pi / paso + 1.6 * ruido(h, w, 1.8, ax=ax))
        return r + .55 * borrosa(ruido(h, w, .8, ax=ax * 2), .45) + .30 * ruido(h, w, .7, ax=3)

    @material(2101)
    def fundido(L):
        h, w = tam("fundido")
        golpe, grande, grano = ruido(h, w, 2.1, corte=.008), ruido(h, w, 2.4), ruido(h, w, .5)
        curva = ruido(h, w, 2.3, corte=.004)
        donde = suave(-.1, .9, ruido(h, w, 2.4))                                  # las rajaduras van juntas, a manchones
        raja = suave(.035, .0, np.abs(curva + .10 * ruido(h, w, 1.4))) * donde
        raya = suave(1.7, 2.6, borrosa(ruido(h, w, .35, ax=18), .45))
        oxido = suave(1.3, 2.6, ruido(h, w, 1.5) + .7 * grande)
        lima = borrosa(ruido(h, w, .8, ax=7), .5)
        c = rampa(.50 + .022 * grande + .016 * golpe + .060 * lima, [(70, 72, 77), (112, 114, 118), (154, 155, 158), (196, 195, 193)])
        c = mez(c, rgb(232, 230, 225), .35 * raya)
        c = mez(c, rgb(112, 66, 38), .55 * oxido)
        c = mez(c, rgb(46, 38, 34), .85 * raja)
        L.poner("fundido", c, 1.25 * golpe + .45 * lima - 1.7 * raja - .5 * raya + .12 * grano + .3 * oxido, .32 + .36 * oxido + .10 * raja + .08 * n01(lima), metal=.50, fuerza=.62, ao=.7, radio=5, rep_y=True, filo=.10, mugre=.35)

    @material(2102)
    def pintado(L):
        h, w = tam("pintado")
        Y, X = cuadricula(h, w)
        v = veta(h, w)
        canto = suave(5.5, 1.0, np.minimum(Y, h - 1 - Y) + 1.6 * ruido(h, w, 1.5))
        rayon = suave(2.0, 2.6, borrosa(ruido(h, w, .5, ax=14), .4))
        salta = np.clip(suave(1.05, 1.60, ruido(h, w, 1.4, ax=3) + .55 * v) + .8 * suave(8, 2, np.minimum(Y, h - 1 - Y) + 3.2 * ruido(h, w, 1.4, ax=2)) + .7 * rayon, 0, 1)
        c = rampa(.42 + .15 * v + .10 * ruido(h, w, 1.8), [(34, 32, 30), (60, 57, 53), (84, 80, 75), (112, 107, 100)])
        c = mez(c, rampa(.45 + .20 * v, [(70, 56, 44), (118, 98, 76), (160, 140, 114)]), salta)
        c = c * (1 - .72 * canto)[..., None]
        L.poner("pintado", c, 1.0 * v - 3.2 * canto - 1.1 * salta, .80 + .10 * salta, fuerza=.8, ao=.8, radio=5, filo=.12, mugre=.30)
        L.gastar("pintado", 1 - .92 * salta)

    @material(2103)
    def cara(L):
        h, w = tam("cara")
        Y, X = cuadricula(h, w)
        m = (h - 1) / 2
        r = np.hypot(X - m, Y - m) / m
        cortes = [m - 38, m + 34]
        tabla = (Y > cortes[0]).astype(int) + (Y > cortes[1]).astype(int)
        v = np.choose(tabla, [veta(h, w, 5), veta(h, w, 6), veta(h, w, 5)])
        tono = np.choose(tabla, [-.05, .05, -.01])
        junta = sum(suave(3.2, .8, np.abs(Y - q + 1.4 * ruido(h, w, 1.8, ax=4))) for q in cortes)
        raja = suave(2.0, .5, np.abs(Y - m - 14 + 3 * ruido(h, w, 2.0, ax=3))) * suave(.2, .5, X / w) * suave(1.0, .8, X / w)
        borde = suave(.86, 1.0, r + .025 * ruido(h, w, 1.5))
        c = rampa(.50 + tono + .125 * v + .06 * ruido(h, w, 1.9), [(46, 36, 28), (84, 66, 50), (124, 101, 77), (164, 140, 110)])
        alt = 1.2 * v - 4.5 * junta - 3 * raja - 2.0 * borde
        for x0 in (m - 62, m + 62):                                                # los travesaños que juntan los tablones
            q = suave(17, 14.5, np.abs(X - x0)) * suave(.93, .89, r)
            vt = veta(w, h, 5).T
            c = mez(c, rampa(.42 + .13 * vt, [(40, 31, 24), (76, 60, 46), (114, 93, 72), (150, 128, 101)]), q)
            alt = alt * (1 - q) + (5.5 + 1.1 * vt) * q
            for y0 in (m - 74, m - 52, m - 18, m + 18, m + 54, m + 72):
                d = np.hypot(X - x0, Y - y0)
                k = suave(5.2, 4.0, d)
                chorro = suave(4, 1, np.abs(X - x0 + 1.2 * ruido(h, w, 1.6))) * suave(22, 4, Y - y0) * (Y > y0)
                c = mez(c, rgb(74, 40, 24), .5 * chorro)
                c = mez(c, rgb(128, 122, 116), k)
                alt = alt + 2.2 * k * (1 - (d / 5.2) ** 2).clip(0, 1)
        c = c * (1 - .55 * borde)[..., None] * (1 - .62 * suave(.17, .13, r))[..., None]
        barro = suave(.4, 1.6, ruido(h, w, 1.7) + 1.8 * (r - .72))
        c = mez(c, rgb(104, 84, 60), .45 * barro)
        L.poner("cara", c, alt, .86, fuerza=.85, ao=.85, radio=6, filo=.14, mugre=.42)

    @material(2104)
    def pua(L):
        h, w = tam("pua")
        Y, X = cuadricula(h, w)
        t = X / w + .05 * ruido(h, w, 1.7)
        lima = borrosa(ruido(h, w, .7, ax=9), .5)
        c = rampa(.20 + .72 * t + .045 * lima, [(70, 62, 58), (112, 108, 106), (158, 156, 154), (204, 203, 200), (242, 240, 235)])
        ox = suave(.42, .10, t + .10 * ruido(h, w, 1.4))
        c = mez(c, rampa(n01(ruido(h, w, 1.3)), [(62, 36, 24), (118, 66, 36)]), .75 * ox)
        L.poner("pua", c, .5 * lima + 1.4 * ox * ruido(h, w, 1.2), .36 + .38 * ox, metal=.28, fuerza=.6, ao=.6, radio=4, filo=.08, mugre=.25)

    # lo que arde: el rojo del orm dice cuánto tapa cada punto (armas.gdshaderinc)
    @material(2105)
    def fuego(L):
        h, w = tam("fuego")
        Y, X = cuadricula(h, w)
        lengua, fina = ruido(h, w, 1.6, ax=4.0), ruido(h, w, 1.0, ax=5.0)
        t = X / w
        c = rampa(t * .92 + .10 * lengua + .03 * fina, [(255, 246, 200), (255, 226, 128), (255, 184, 62), (252, 134, 28), (236, 92, 16), (204, 60, 12), (176, 44, 12)])
        L.poner("fuego", c, 0 * t, 1.0, ao=0)
        x, y, w, h = FRANJAS["fuego"][:4]
        L.orm[y:y + h, x:x + w, 0] = np.clip(1.18 - 1.05 * t ** 1.3 + (.10 + .42 * t) * lengua + .14 * fina, 0, 1)

    @material(2106)
    def brasa(L):
        h, w = tam("brasa")
        celda = np.abs(borrosa(ruido(h, w, 1.8, corte=.035), .7))
        viva = suave(.60, .05, celda) * suave(-1.6, .2, ruido(h, w, 1.8))
        c = mez(rampa(n01(ruido(h, w, 1.2)), [(26, 22, 21), (72, 62, 58)]), rampa(1 - viva + .25, [(255, 214, 96), (255, 132, 28), (206, 48, 10), (96, 20, 8)]), viva)
        L.poner("brasa", c, 3 * suave(.0, .9, celda), .95, ao=0)

    @material(2107)
    def humo(L):
        h, w = tam("humo")
        g, f = ruido(h, w, 1.9), ruido(h, w, 1.4)
        L.poner("humo", rampa(.5 + .15 * g + .05 * f, [(70, 66, 63), (112, 107, 102), (152, 147, 141), (190, 185, 178)]), 0 * g, 1.0, ao=0)
        x, y, w, h = FRANJAS["humo"][:4]
        L.orm[y:y + h, x:x + w, 0] = np.clip(.74 + .20 * g + .12 * f, .15, 1)

    @material(2108)
    def madero(L):
        h, w = tam("madero")
        Y, X = cuadricula(h, w)
        v = veta(h, w, 10)
        hacha = ruido(h, w, 2.3, ax=.8, ay=1.5, corte=.006)                        # los golpes de azuela, anchos y suaves
        canto = suave(4.5, .8, np.minimum(Y, h - 1 - Y) + 1.4 * ruido(h, w, 1.6, ax=2))
        raja = suave(1.3, .2, np.abs(Y - h * .42 + 7 * ruido(h, w, 2.1, ax=2.6))) * suave(.1, .9, ruido(h, w, 2.0, ax=4))
        raja = np.maximum(raja, .8 * suave(1.1, .2, np.abs(Y - h * .72 + 5 * ruido(h, w, 2.1, ax=2.6))) * suave(.4, 1.1, ruido(h, w, 2.0, ax=4)))
        c = rampa(.50 + .150 * v + .11 * ruido(h, w, 1.9, ax=2) + .030 * hacha, [(44, 34, 27), (84, 66, 51), (124, 100, 77), (166, 141, 111)])
        c = mez(c, rgb(24, 17, 13), .75 * raja) * (1 - .60 * canto)[..., None]
        L.poner("madero", c, 1.1 * v + 1.6 * hacha - 3 * canto - 3.4 * raja, .85, fuerza=.75, ao=.85, radio=5, filo=.16, mugre=.36)

    atlas.sumar("armas", FRANJAS, *LADOS)
    L = Lienzo(*LADOS)
    L.nor[...], L.col[...], L.orm[...] = (0, 0, 1), .4, (1, .9, 0)
    for n, (semilla, f) in L_.TODOS.items():
        sembrar(semilla)
        f(L)
    d = pathlib.Path(__file__).resolve().parents[2] / ".sk/unidades"
    d.mkdir(parents=True, exist_ok=True)
    png(d / "armas_color.png", np.dstack([L.col, L.alfa()]))
    png(d / "armas_normal.png", L.nor * .5 + .5)
    png(d / "armas_orm.png", L.orm)
    print("pintado: armas, 512 x 512")


if __name__ == "__main__":
    pintar()
