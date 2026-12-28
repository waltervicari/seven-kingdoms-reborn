"""El atlas chico de los barcos: las velas de cada uno, con su dibujo del color del reino, y lo que al de los edificios le falta: el forro de un casco, la estera de un
toldo, un fardo con su red y el espejo de popa del galeón.

    T.familia("velas")             # y desde ahí, las franjas «v_...», «forro», «estera», «red» y «espejo»

Las velas están vistas de frente: u = a lo ancho, v = de la verga para abajo, y cada una ocupa su franja entera, sea del tamaño que sea (barco_piezas.vela).
El dibujo de cada barco es el de su SPR: franjas acostadas el mercante, damero de paños el transporte, franjas al sesgo la carabela, el paño del medio el galeón.
Lo pinta arte/unidades/construir.sh atlas_velas, con las herramientas de arte/normandos/lienzo.py. 1,5 MB en la placa, una sola vez para los cuatro barcos.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1] / "normandos")]

LADOS = (1024, 512)
FRANJAS = {      # nombre: (x, y, ancho, alto, cómo envejece)
    "v_listas": (0, 0, 288, 256),               # mercante, la mayor: siete franjas acostadas
    "v_damero": (288, 0, 224, 256),             # transporte: paños cuadrados, uno sí y uno no
    "v_sesgo": (512, 0, 288, 256),              # carabela: vela latina, con la baluma a la izquierda y el puño bajo a la derecha; arriba a la derecha queda sin usar
    "v_medio": (800, 0, 224, 256),               # galeón: cruda, con el paño del medio del reino
    "forro": (0, 256, 1024, 128, "madera"),     # el casco: 4 tracas de 32, con sus cabillas, sus topes y la brea en las costuras. Empalma a lo largo
    "estera": (0, 384, 384, 128),               # estera de caña con sus varas: u = a lo largo del barco
    "red": (384, 384, 256, 128),                # arpillera abultada adentro de una red de soga
    "espejo": (640, 384, 256, 128, "madera"),   # la popa del galeón: ventanas arriba, tablas y molduras
    "v_rayas": (896, 384, 128, 128),            # mercante, la chica de proa: franjas paradas
}
TRACA = 32           # píxeles de una traca de «forro»
TRACAS = 4


def pintar():
    import atlas
    import lienzo as L_
    from lienzo import G, Lienzo, borrosa, cuadricula, f32, material, mez, n01, png, rampa, rgb, ruido, sembrar, suave, tam

    CRUDO, SUCIO, MOHO = rgb(226, 214, 186), rgb(150, 128, 94), rgb(148, 150, 104)

    def cosido(Y, X, d, a_lo_largo, paso=5.0):
        """Puntadas: un guion cada tanto a lo largo de una línea; d = la distancia a ella."""
        return suave(1.3, .5, np.abs(d)) * (((a_lo_largo / paso) % 1) < .55)

    def lona(L, reg, reino, panos, parches, costuras=(), rizos=(), baja=.18):
        """Una vela usada. reino = 0 a 1, por dónde va teñida; panos = en cuántas tiras paradas está cosida; parches = [(x, y, ancho, alto, giro, teñido o no)], de 0
        a 1; costuras = más costuras, [distancia en píxeles, coordenada a lo largo]; rizos = a qué altura lleva las fajas de rizos."""
        h, w = tam(reg)
        Y, X = cuadricula(h, w)
        u, v = X / (w - 1), Y / (h - 1)
        gde, medio, chico = ruido(h, w, 2.0), ruido(h, w, 1.5), ruido(h, w, .9)
        # arrugas: colgantes desde la verga, y las que tiran de los puños de abajo
        cuelga = borrosa(ruido(h, w, 1.5, ax=.7, ay=4.2, corte=.008), 1.4) * (1 - .5 * v)
        tira = np.zeros((h, w), f32)
        for px, py in ((0, 1), (1, 1), (0, 0), (1, 0)):
            ang = np.arctan2(Y - py * (h - 1), X - px * (w - 1))
            r = np.hypot(X - px * (w - 1), Y - py * (h - 1)) / w
            tira += np.sin(ang * 19 + 1.7 * medio + px * 2 + py) * suave(.55, .02, r) * suave(.0, .06, r)
        trama = np.sin(X * math.pi * 2 / 3.1) * .5 + np.sin(Y * math.pi * 2 / 3.1) * .5
        lum = .70 + .030 * cuelga + .035 * tira + .016 * gde + .012 * chico + .022 * trama
        tono = G.normal(0, .022, panos + 1)[np.minimum((u * panos).astype(int), panos)]                  # cada paño es de otra pieza de tela
        lum = lum + tono
        c = np.repeat((lum / .72)[..., None], 3, 2) * CRUDO
        alt = 2.6 * cuelga + 2.2 * tira + .45 * trama + .5 * medio
        # las costuras de los paños: tela doble y dos hilos
        for k in range(1, panos):
            d = X - w * k / panos - 1.2 * np.sin(Y / 23 + k)
            doble = suave(4.6, 3.4, np.abs(d))
            c = c * (1 - .10 * suave(5.8, 4.4, np.abs(d)) + .07 * doble)[..., None]
            alt += 1.5 * doble
            hilo = cosido(Y, X, d - 3, Y) + cosido(Y, X, d + 3, Y + 2)
            c = mez(c, c * .62, np.clip(hilo, 0, 1) * .8)
        for d, largo in costuras:
            alt += 1.1 * suave(3.5, 2.4, np.abs(d))
            c = mez(c, c * .60, (cosido(Y, X, d - 2.4, largo) + cosido(Y, X, d + 2.4, largo + 2)) * .85)
        # la tintura: el borde se corrió, y con el sol y la sal se fue a manchones
        lava = suave(.5, 2.6, medio + .5 * gde + .3 * cuelga)
        masc = np.clip(reino, 0, 1) * (1 - .30 * lava)
        # los remiendos: otra tela, otro tono, y las puntadas alrededor
        for px, py, pw, ph, giro, suyo in parches:
            a = math.radians(giro)
            dx, dy = X - px * w, Y - py * h
            p, q = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
            d = np.minimum(pw * w / 2 - np.abs(p), ph * h / 2 - np.abs(q)) + .3 * chico + .5 * ruido(h, w, 1.8, corte=.01)
            es = suave(-.4, .6, d)
            t = G.uniform(.80, .94) if suyo else G.uniform(.86, 1.02)
            c = mez(c, np.repeat(((.655 + .02 * medio + .03 * trama) * t / .72)[..., None], 3, 2) * (CRUDO if not suyo else rgb(228, 218, 196)), es)
            masc = masc * (1 - es) + suyo * .92 * es
            alt = alt * (1 - .6 * es) + 2.0 * es
            c = mez(c, c * .62, cosido(Y, X, d - 3.0, np.where(np.abs(p) / pw > np.abs(q) / ph, q, p), 4.0) * es * .8)
            c = c * (1 - .16 * suave(-3.0, .0, d) * (1 - es))[..., None]
        # la faja de rizos, con sus cabos colgando
        for z in rizos:
            d = Y - z * h - 1.5 * np.sin(X / 31)
            faja = suave(5.0, 4.0, np.abs(d))
            alt += 1.3 * faja
            c = c * (1 + .06 * faja - .12 * suave(2, 0, np.abs(np.abs(d) - 5.5)))[..., None]
            for k in range(1, 2 * panos):
                x0 = w * k / (2 * panos) + G.uniform(-1, 1)
                largo = 13 + G.uniform(0, 5)
                cabo = suave(1.5, .6, np.abs(X - x0 - .06 * k % 2 * d)) * suave(-2, 0, d) * suave(largo + 3, largo, d)
                c, masc = mez(c, rgb(184, 164, 124) * np.ones((h, w, 1), f32), cabo * .8), masc * (1 - cabo * .8)
                c = c * (1 - .20 * suave(1.6, .7, np.abs(X - x0 - 2.2)) * suave(0, 2, d) * suave(largo, largo - 4, d) * (1 - cabo))[..., None]
                alt += 1.5 * cabo
        # la mugre: el agua que baja de la verga, la sal de abajo y el moho
        chorro = suave(.35, 1.9, ruido(h, w, 1.5, ay=9) + .5 * medio) * suave(.75, .0, v)
        c = mez(c, c * SUCIO / .56, np.clip(chorro * .55 + baja * 2.2 * suave(.62, 1.0, v + .06 * medio) + .5 * suave(1.0, 2.4, gde), 0, .8) * .62)
        c = mez(c, c * MOHO / .56, suave(.8, 2.3, ruido(h, w, 1.7) + .8 * suave(.3, .0, np.minimum(u, 1 - u))) * .34)
        # la relinga: la soga cosida todo alrededor
        d = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y))
        soga = suave(5.0, 3.6, d)
        vuelta = np.sin((X + Y) * 2 * math.pi / 5.5) * .5 + .5
        c, masc = mez(c, mez(rgb(134, 110, 76) * np.ones((h, w, 1), f32), rgb(188, 164, 120), vuelta), soga), masc * (1 - soga)
        c = c * (1 - .22 * suave(9, 5, d) * (1 - soga))[..., None]
        alt = alt * (1 - soga) + (2.5 + .9 * vuelta) * soga
        L.poner(reg, np.clip(c, 0, 1), alt, .93, masc=masc, fuerza=.42, ao=.45, radio=6, filo=.05, mugre=.14)

    def orilla(h, w, amp=2.2):
        """El borde de lo teñido no es una regla."""
        return .55 * amp * ruido(h, w, 2.2, corte=.004) + .22 * ruido(h, w, 1.2)

    @material(2101)
    def listas(L):
        h, w = tam("v_listas")
        Y, X = cuadricula(h, w)
        y = Y + orilla(h, w) + 3.5 * np.sin(X / w * 2 * math.pi)                       # siete franjas de reino y crudo, cosidas de a una
        p = h / 7
        reino = np.zeros((h, w), f32)
        for k in range(0, 7, 2):
            reino = np.maximum(reino, suave(-1.2, 1.2, y - k * p) * suave(1.2, -1.2, y - (k + 1) * p))
        y0 = Y + 3.5 * np.sin(X / w * 2 * math.pi)
        lona(L, "v_listas", reino, 6, [(.27, .22, .12, .10, 3, 0), (.69, .64, .10, .12, -5, 1)],
             costuras=[(y0 - k * p, X) for k in range(1, 7)], rizos=(.255,))

    @material(2102)
    def rayas(L):
        h, w = tam("v_rayas")
        Y, X = cuadricula(h, w)
        x = X + orilla(h, w, 1.4)
        p = w / 5
        reino = np.zeros((h, w), f32)
        for k in range(0, 5, 2):
            reino = np.maximum(reino, suave(-1, 1, x - k * p) * suave(1, -1, x - (k + 1) * p))
        lona(L, "v_rayas", reino, 5, [(.52, .62, .16, .20, 7, 1)])

    @material(2103)
    def damero(L):
        h, w = tam("v_damero")
        Y, X = cuadricula(h, w)
        nx, ny = 5, 5
        x, y = X + orilla(h, w, 2.0) + 2.4 * np.sin(Y / 31), Y + orilla(h, w, 2.0) + 2.4 * np.sin(X / 37)
        a = np.sin(math.pi * x * nx / w) * np.sin(math.pi * y * ny / h)
        reino = suave(-.05, .05, a)
        c = [(X + 2.4 * np.sin(Y / 31) - w * k / nx, Y) for k in range(1, nx)] + [(Y + 2.4 * np.sin(X / 37) - h * k / ny, X) for k in range(1, ny)]
        lona(L, "v_damero", reino, 1, [(.705, .485, .10, .11, 6, 0)], costuras=c, baja=.34)

    @material(2104)
    def sesgo(L):
        h, w = tam("v_sesgo")
        Y, X = cuadricula(h, w)
        # franjas casi paradas que se abren como un abanico desde arriba de la baluma
        u = (X + orilla(h, w, 2.0)) / w - .30 * (1 - Y / h)
        reino = np.zeros((h, w), f32)
        for a, b in ((-.6, .02), (.16, .37), (.53, .74), (.88, 1.4)):
            reino = np.maximum(reino, suave(-.004, .004, u - a) * suave(.004, -.004, u - b))
        s = X / w - .30 * (1 - Y / h)
        lona(L, "v_sesgo", reino, 1, [(.445, .60, .085, .13, 17, 1)], costuras=[((s - q) * w, Y) for q in (.02, .16, .37, .53, .74, .88)])

    @material(2105)
    def del_medio(L):
        h, w = tam("v_medio")
        Y, X = cuadricula(h, w)
        x = np.abs(X + orilla(h, w, 2.4) - w / 2) / w
        lona(L, "v_medio", suave(.186, .176, x), 8, [(.19, .58, .12, .13, 6, 0), (.55, .74, .12, .10, -4, 1), (.83, .70, .10, .12, 3, 0)], rizos=(.24,))

    @material(2106)
    def forro(L):
        """Roble curado con brea: cada traca con su veta, los topes cada tanto, dos cabillas por cuaderna y la costura calafateada."""
        h, w = tam("forro")
        alt, c, queda = np.zeros((h, w), f32), np.zeros((h, w, 3), f32), np.zeros((h, w), f32)
        for k in range(TRACAS):
            s = slice(k * TRACA, (k + 1) * TRACA)
            Y, X = cuadricula(TRACA, w)
            topes = (np.array([.18, .66]) * w + G.uniform(-90, 90, 2) + k * 137) % w
            cual = np.searchsorted(np.sort(topes), X[0]) % 2
            veta, fina, gde = ruido(TRACA, w, 1.5, ax=16), ruido(TRACA, w, 1.0, ax=22), ruido(TRACA, w, 1.9, ax=3)
            onda = np.sin((Y + 5 * ruido(TRACA, w, 2.0, ax=2)) * 2 * math.pi / G.uniform(6, 9)) * .5
            raja = suave(1.75, 2.5, ruido(TRACA, w, 1.25, ax=20))
            t = .47 + .10 * veta + .055 * fina + .07 * onda + .06 * gde + np.array(G.uniform(-.09, .09, 2))[cual][None, :]
            q = rampa(t, [(84, 63, 46), (124, 97, 71), (158, 128, 96), (186, 156, 121), (210, 184, 150)])
            q = mez(q, q.mean(2, keepdims=True) * rgb(262, 252, 236), suave(.2, 1.7, gde + .4 * fina) * .40)         # donde le dio el sol, gris
            q = mez(q, rgb(40, 30, 23), raja * .70)
            a = 1.2 * veta + .6 * fina + .8 * onda - 2.4 * raja
            b = np.minimum(Y, TRACA - 1 - Y) + .7 * ruido(TRACA, w, 1.3, ax=4)
            cc = suave(.4, 3.2, b)
            a = a * cc + 5 * cc
            q = q * (.26 + .74 * suave(.3, 2.0, b))[..., None] * (1 + .16 * suave(1.8, 3.4, b) * suave(8, 4, b))[..., None]
            brea = suave(.2, 1.4, ruido(TRACA, w, 1.5, ax=5)) * suave(9, 1, b)                                    # la brea se corrió de la costura
            q = mez(q, rgb(44, 34, 27), brea * .45)
            for x0 in topes:
                d = np.abs((X - x0 + w / 2) % w - w / 2)
                q = q * (.30 + .70 * suave(.4, 2.0, d))[..., None]
                a -= 4 * suave(2.0, .4, d)
            for j in range(16):                                                                                  # las cabillas, de a dos, y alguna de hierro que chorrea
                x0 = (j + .5) * w / 16 + G.uniform(-3, 3)
                for y0 in (9 + G.uniform(-1.5, 1.5), 22 + G.uniform(-1.5, 1.5)):
                    d = np.hypot((X - x0 + w / 2) % w - w / 2, Y - y0)
                    m = suave(2.9, 2.0, d)
                    if G.random() < .3:
                        dx = (X - x0 + w / 2) % w - w / 2
                        q = mez(q, rgb(104, 54, 28), np.exp(-(dx / 3.0) ** 2) * np.exp(-np.maximum(Y - y0, 0) / 9) * (Y > y0 - 2) * .62)
                        q = mez(q, rgb(52, 40, 34), m)
                    else:
                        q = mez(q, q * .52, suave(3.8, 2.6, d) * (1 - m) * .8)
                        q = mez(q, rgb(150, 122, 88), m * .55)
                    a += 1.2 * m
            alt[s], c[s] = a, q
            queda[s] = suave(1.25, .5, .5 * ruido(TRACA, w, 1.3, ax=3) + .3 * fina + 1.0 * suave(6, 0, b))
        L.poner("forro", c, alt, .80 + .06 * n01(alt, .1), fuerza=.85, ao=.95, radio=5, filo=.13, mugre=.28)
        L.gastar("forro", queda)

    @material(2107)
    def estera(L):
        """Caña partida, tejida en espiga, con una vara cada tanto que la aprieta y sus ataduras."""
        h, w = tam("estera")
        Y, X = cuadricula(h, w)
        p = 7.0                                      # lo que mide una tira
        i, j = np.floor(X / p), np.floor(Y / p)
        fx, fy = X / p % 1, Y / p % 1
        acostada = ((i + j) % 4) < 2                  # espiga: de a dos, corrida una en cada hilada
        tira = np.where(acostada, np.abs(fy - .5), np.abs(fx - .5)) * 2
        punta = np.where(acostada, np.where((i + j) % 4 < 1, 1 - fx, fx), np.where((i + j) % 4 < 3, 1 - fy, fy))
        s = np.sin(i * 12.9898 + j * 78.233) * 43758.5453
        cada = s - np.floor(s)
        gde, medio, fino = ruido(h, w, 1.9), ruido(h, w, 1.5), ruido(h, w, .8)
        alto = (1 - tira ** 2) * 2.2 + .9 * (1 - punta) + .2 * fino
        t = .46 + .24 * (cada - .5) + .07 * gde + .05 * medio + .03 * fino + .05 * (1 - tira ** 2)
        c = rampa(t, [(74, 56, 36), (118, 92, 60), (158, 128, 86), (190, 162, 114), (214, 192, 148)])
        c = c * (.45 + .55 * suave(1.02, .70, tira))[..., None]
        c = mez(c, c * rgb(150, 156, 112) / .56, suave(.9, 2.2, ruido(h, w, 1.8) + .3 * medio) * .40)
        rota = suave(2.2, 2.7, ruido(h, w, 1.2, corte=.02) + .5 * medio)
        c, alto = mez(c, rgb(34, 26, 18), rota * .85), alto - 3 * rota
        for k in range(4):                            # las varas, a lo ancho del barco
            d = X - (k + .5) * w / 4 - 1.2 * np.sin(Y / 17 + k)
            v = suave(5.2, 4.2, np.abs(d))
            cana = rampa(.60 + .10 * ruido(h, w, 1.0, ay=9) - .30 * (np.abs(d) / 5) ** 2, [(74, 54, 34), (136, 104, 66), (188, 154, 104)])
            c = c * (1 - .40 * suave(9, 5, np.abs(d - 1)) * (1 - v))[..., None]
            c = mez(c, cana, v)
            alto = alto * (1 - v) + (3.4 + 2.6 * np.sqrt(np.clip(1 - (d / 5.2) ** 2, 0, 1))) * v
            nudo = v * suave(2.0, .6, np.abs((Y + 9 * k) % 37 - 18))
            c = mez(c, c * .55, nudo)
            ata = suave(7.5, 6.5, np.abs(d)) * suave(3.4, 2.4, np.abs((Y + 13 * k) % 32 - 16))
            c = mez(c, rgb(192, 170, 126) * (.72 + .28 * np.sin(Y * 2.1 + X * .8))[..., None], ata)
            alto += 1.6 * ata
        L.poner("estera", c, alto, .90, fuerza=.75, ao=1.0, radio=5, filo=.12, mugre=.30)

    @material(2108)
    def red(L):
        """Arpillera llena, apretada por una red de rombos."""
        h, w = tam("red")
        Y, X = cuadricula(h, w)
        P, Q = 32.0, 32.0                              # el rombo: 8 a lo largo y 4 a lo alto
        a, b = (X / P + Y / Q), (X / P - Y / Q)
        da, db = np.abs(a - np.round(a)) * P / 1.414, np.abs(b - np.round(b)) * P / 1.414
        d = np.minimum(da, db)
        medio, gde, fino = ruido(h, w, 1.5), ruido(h, w, 1.9), ruido(h, w, .9)
        panza = suave(0, 11, d + .8 * medio)
        trama = np.sin(X * 2 * math.pi / 3.3) * .5 + np.sin(Y * 2 * math.pi / 3.3) * .5
        t = .40 + .26 * panza + .05 * medio + .05 * gde + .04 * trama + .03 * fino
        c = rampa(t, [(84, 68, 46), (134, 112, 78), (176, 154, 114), (206, 186, 146), (226, 210, 176)])
        c = mez(c, c * rgb(150, 158, 108) / .56, suave(1.0, 2.2, gde + .4 * medio) * .45)
        soga = suave(2.5, 1.7, d)
        vuelta = np.sin(np.where(da < db, b, a) * 2 * math.pi * 6) * .5 + .5
        c = c * (1 - .42 * suave(5, 2.4, d) * (1 - soga))[..., None]
        c = mez(c, mez(rgb(120, 92, 56) * np.ones((h, w, 1), f32), rgb(206, 176, 122), vuelta * .8 + .1), soga)
        nudo = suave(4.2, 3.0, np.hypot(da, db))
        c = mez(c, rgb(196, 164, 112) * (.85 + .15 * np.sin(X * 1.9 + Y))[..., None], nudo * .8)
        L.poner("red", c, 9 * panza + .5 * trama + 4.5 * soga + 2 * nudo, .93, fuerza=.55, ao=.7, radio=7, filo=.08, mugre=.22)

    @material(2109)
    def espejo(L):
        """La popa del galeón: moldura, cuatro ventanas de arco con sus vidrios emplomados, moldura, y el tablado al sesgo de abajo."""
        h, w = tam("espejo")
        Y, X = cuadricula(h, w)
        veta, fina, gde, medio = ruido(h, w, 1.5, ax=12), ruido(h, w, 1.0, ax=16), ruido(h, w, 1.9), ruido(h, w, 1.4)
        t = .40 + .09 * veta + .05 * fina + .06 * gde
        mad = [(44, 30, 20), (78, 54, 35), (112, 80, 53), (144, 108, 74), (174, 138, 100)]
        c, alt = rampa(t, mad), .9 * veta + .5 * fina
        # tablado de arriba, acostado; el de abajo, en espiga hacia el codaste
        z = np.where(Y > 74, (Y + .55 * np.abs(X - w / 2)) % 14, (Y + 2) % 12)
        junta = suave(1.6, .4, np.minimum(z, np.where(Y > 74, 14, 12) - z))
        c, alt = c * (1 - .72 * junta)[..., None], alt - 3 * junta
        for y0, gr, sale, claro in ((5, 5, 4.5, .20), (64, 5.5, 5, .22), (74, 2.5, 2.5, .10), (124, 4, 4, .12)):      # molduras
            m = suave(gr + .8, gr - .4, np.abs(Y - y0))
            perfil = np.sqrt(np.clip(1 - ((Y - y0) / (gr + .8)) ** 2, 0, 1))
            c = mez(c, rampa(.42 + claro + .22 * perfil + .08 * veta, mad) * rgb(262, 244, 214), m)
            c = c * (1 - .42 * suave(gr + 5, gr, Y - y0) * (Y > y0 + gr))[..., None]
            alt = alt * (1 - m) + (3 + sale * perfil) * m
        for k in range(16):                            # y las tallas de la moldura del medio: una hilera de bolas
            d = np.hypot(X - (k + .5) * w / 16, Y - 64)
            m = suave(5.4, 4.4, d)
            c = mez(c, rampa(.92 - .055 * d, [(90, 56, 26), (150, 100, 44), (206, 154, 74), (232, 192, 116)]), m * .85)
            alt += 2.4 * np.sqrt(np.clip(1 - (d / 5.4) ** 2, 0, 1))
        for k in range(4):
            x0, y1, r = (k + .5) * w / 4, 53.0, 17.0
            dx = X - x0
            arco = np.where(Y < 27, np.hypot(dx, Y - 27), np.abs(dx))
            d = np.minimum(r - arco, y1 - Y)
            marco, vidrio = suave(-6.2, -4.8, d) * suave(1.0, -.4, d), suave(-.4, 1.0, d)
            c = c * (1 - .45 * suave(-10, -5, d) * (d < -5))[..., None]
            c = mez(c, rampa(.66 + .10 * veta + .12 * suave(-6, -2, d), mad) * rgb(262, 244, 214), marco)
            alt = alt * (1 - marco) + 6 * marco
            rombo = np.minimum(np.abs((dx + Y) % 9 - 4.5), np.abs((dx - Y) % 9 - 4.5))
            s = np.sin(np.floor((dx + Y) / 9) * 12.9 + np.floor((dx - Y) / 9) * 78.2 + k) * 43758.5
            cada = s - np.floor(s)
            vid = rampa(.25 + .55 * cada, [(18, 26, 30), (38, 54, 58), (78, 96, 92), (150, 150, 112)])
            vid = mez(vid, rgb(20, 18, 17), suave(4.5 - 1.5, 4.5 - .5, 4.5 - rombo) * .9)
            c, alt = mez(c, vid, vidrio), alt * (1 - vidrio) - 3 * vidrio
            parte = suave(1.8, .9, np.abs(dx)) * vidrio
            c, alt = mez(c, rampa(.62 + .1 * veta, mad), parte), alt + 5 * parte
            chorro = suave(9, 0, np.abs(dx - 8 * np.sin(k * 2.1))) * suave(62, 66, Y) * suave(1.2, .2, (Y - 66) / 50)
            c = mez(c, c * .55, chorro * .55 * (Y > 69))
        L.poner("espejo", c, alt, .78, fuerza=.7, ao=.9, radio=6, filo=.12, mugre=.28)

    atlas.sumar("velas", FRANJAS, *LADOS)
    L = Lienzo(*LADOS)
    L.nor[...], L.col[...], L.orm[...] = (0, 0, 1), .4, (1, .9, 0)
    for n, (semilla, f) in L_.TODOS.items():
        sembrar(semilla)
        f(L)
    d = pathlib.Path(__file__).resolve().parents[2] / ".sk/unidades"
    d.mkdir(parents=True, exist_ok=True)
    png(d / "velas_color.png", np.dstack([L.col, L.alfa()]))
    png(d / "velas_normal.png", L.nor * .5 + .5)
    png(d / "velas_orm.png", L.orm)
    print("pintado: velas, 1024 x 512")


if __name__ == "__main__":
    pintar()
