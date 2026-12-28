"""La ropa de los persas, como en su lámina, su ícono y su dibujo del mapa de 1997. El soldado: túnica larga y abierta, tejida en cuadros, de mangas anchas y con la orilla negra del
laberinto; sandalias; lanza larga de hoja de laurel, con la manzana al pie; el paño de la cabeza, la faja y la aljaba grande a la espalda, del color del reino, como en el mapa y el ícono.
El aldeano, del que no hay lámina: saco hasta la rodilla, pantalón y gorro de fieltro, como los medos de los relieves de Persépolis. El rey y el general, por sus íconos: el paño del reino
en la frente, y el gorro alto con el borde de pliegues claros; lo demás, de los relieves. Al final, los oficios. También están acá las prendas de reyes y generales que usa mogola.py. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import fundas as F
import guardarropa as G
import herramientas as Q
import medidas
import telas as T
from entrega import entregar_todo, normales

PAJIZO, LINO, NEGRO = T.rgb(.63, .52, .34), T.rgb(.62, .565, .45), T.rgb(.045, .042, .045)
SUELA = T.rgb(.22, .115, .07)


def _tiro():
    return [G.arco(T.madera(T.rgb(.40, .20, .09)), T.lana(T.CREMA, dobladillo=0)), G.flecha(T.madera(T.rgb(.66, .52, .34)))]


def _aire(t, cuanto=.009):
    """De la cintura para abajo, la túnica ya caída, un poco más afuera: al andar, lo de abajo asomaba por el muslo."""
    n = normales(t.P, t.une[t.tri], len(t.P))[t.une]
    t.P = t.P + n * (cuanto * medidas.suave(1.0, .90, t.P[:, 2]))[:, None]


def _despega(p, adelante):
    """Lo de adelante, de la cintura para abajo, más afuera."""
    x, y, z = p.P.T
    p.P = p.P + np.stack([0 * x, -adelante * np.exp(-(x / .11) ** 2) * medidas.suave(.02, -.04, y) * medidas.suave(.96, .74, z), 0 * x], 1)
    return p


def _encima(p, t, sobra=.008):
    """Lo que cuelga adelante, por afuera de la túnica ya despegada, que si no se lo comía."""
    q = t.P[t.P[:, 1] < 0]
    for i, (x, y, z) in enumerate(p.P):
        cerca = np.hypot(q[:, 0] - x, q[:, 2] - z) < .022
        if cerca.any():
            p.P[i, 1] = min(y, q[cerca, 1].min() - sobra)
    return p


def _lugar_al_paso(t, pantalon, ruedo, adelante=.024, adentro=.011):
    """La túnica cerrada, sobre un pantalón ancho: al dar un paso, el muslo asomaba por el medio de adelante, como un tajo. La túnica se despega un poco ahí, y el pantalón se afina en lo que ella tapa. La punta de la faja, después, con _encima."""
    _despega(t, adelante)
    p, z = pantalon, pantalon.P[:, 2]
    n = normales(p.P, p.une[p.tri], len(p.P))[p.une]
    p.P = p.P - n * (adentro * medidas.suave(ruedo + .02, ruedo + .10, z) * medidas.suave(.87, .80, z))[:, None]


def _calzon(k, pincel, abajo=.60):
    """Debajo de la túnica abierta: hasta media pierna y con el fondo cerrado. Ni al caer ni al dar un paso largo se ve un hueco."""
    p = G.calzas(k, pincel, abajo=abajo, arriba=.985, hueco=.006, ancho=1.04, arruga=1.0, nombre="calzon", borra=())
    return G.con_fondo(k, p, pincel, importa=.6)


def _manzana(k_, pincel, puno, radio=.024):
    """La bola al pie de la lanza: en la lámina, de madera; en la guardia del rey de Persia, de oro."""
    o = G._origen("espada") - [0, 0, puno]
    x, y = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    return F.secciones("manzana", [o + [0, 0, z * radio] for z in (-1.0, -.8, -.3, .3, .8, 1.1, 1.9, 2.0)], [x] * 8, [y] * 8, [(r * radio,) * 2 for r in (.05, .62, .97, .97, .66, .60, .62, .4)], 10, pincel=pincel, pesa="espada", dobladillo=0, importa=.6, niveles=2)


def soldado(c):
    k = medidas.de(c)
    z = 1.045
    calzon = _calzon(k, T.lana(PAJIZO * .82, dobladillo=.012, barro=.2))
    orilla = [T.laberinto(), T.franja(.056, .072, "reino")]
    t = G.tunica(k, T.estera(PAJIZO, barro=.24, tinte=.8, arruga=1.1, capas=orilla), ruedo=.39, holgura=1.24, vuelo=1.85, manga=.92, puno=.32, brazo=.250, arruga_manga=1.02, tajo=1.01, abre=.060, escote=(.080, .195, .012), pico=.9,
                 pliegues=(.075, .013), nombre="tunica", pesa="falda", borra=("brazo",), importa=1.3, falda=(.585, .500, (.38, .12))).cortar(.0135)
    t.caer(k, encima_de=[calzon], aprieta=[(np.abs(t.st[:, 1] - z - .035) < .018, z, .012, .6, 1.4, .80)], peso=.45, dobla=1.6e-5, segundos=2.8, separa=.009)
    _aire(t)
    tronco = G.SinMangas(t, .195)
    cruce = G.banda(t, ((.006, 1.292), (.006, 1.20), (.004, 1.08), (.002, 1.0)), .056, T.lana(NEGRO, dobladillo=0, capas=[T.laberinto(donde="cinta")]), nombre="cruce", importa=.8)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .020, .0016, "s"), z - .046, z + .046, 4, .006, .8, sobre=[calzon, tronco])
    correa, _, _ = F.cincha("correa", G._con(k, [calzon, tronco, faja]), z, .026, T.correa(SUELA), niveles=2)
    campo = G._con(k, [calzon, tronco])
    pano = T.pano_doblado("reino", .018, .0014, "s", capas=[])
    puntas = [G.punta_de_cinto(campo, aro, d, pano, 206, .30, .050, nombre="punta_1", niveles=2)]
    puntas += [G.punta_de_cinto(campo.copia().tela(*puntas[0].cerrada()), aro, d, pano, 212, .21, .050, nombre="punta_2", niveles=2), G.lazo(aro, d, pano, 209)]
    banda = G.tahali(k, tronco, T.correa(SUELA), "i", z_cadera=1.10, ancho=.036)
    aljaba = G.aljaba(k, T.cuero_labrado(), T.oro(T.rgb(.66, .48, .17), .2, .30), T.lana(T.CREMA, dobladillo=0), encima_de=[tronco, faja, banda])
    sandalias = G.sandalias(k, T.cuero(SUELA, uso=.4), T.cuero(T.rgb(.30, .19, .11)), importa=1.1)
    pano_cabeza = T.pano_doblado("reino", .016, .0016, "s")
    vincha = G.turbante_plegado(k, pano_cabeza, alto=.050, panza=.008, hueco=.0105, baja=.044, pliegues=3, hondo=.005, sesgo=.7, tapa=False, nombre="vincha")
    # el del ícono lleva la cabeza cubierta; el de la lámina y el del mapa, la coronilla al aire: hay de los dos
    gorro = G.casco(k, T.lana("reino", dobladillo=0, arruga=0), ((1.0, .030), (.98, .062), (.80, .098), (.45, .120), (0, .127)), .0145, .046, .12, libre=False, nombre="gorro", clase=2)
    puno = 1.02
    lanza = G.asta(T.corteza(T.rgb(.33, .15, .075)), T.acero(T.rgb(.76, .76, .75), abolla=.2, oxido=.08, rug=.30), 2.02, puno, .0130, (.36, .062), nombre="lanza")
    return entregar_todo([calzon, sandalias, t, cruce, faja, correa] + puntas + [banda, *aljaba, vincha, gorro, lanza, _manzana(k, T.oro(T.rgb(.60, .42, .16)), puno)] + _tiro(), c)


def aldeano(c):
    k = medidas.de(c)
    z = 1.045
    pantalon = G.calzas(k, T.lana(T.rgb(.50, .43, .32), barro=.32, dobladillo=0, tinte=.9, capas=[]), hueco=lambda x: np.interp(x, (.10, .16, .30, .54, .70, .80), (.014, .022, .026, .015, .008, .005)), ancho=1.16, arruga=1.07, abajo=.125, arriba=.88, nombre="pantalon")
    pantalon = G.con_fondo(k, pantalon, pantalon.panos[0].pincel)
    zapatos = G.calzado(k, T.cuero(T.rgb(.34, .20, .115), barro=.08, dobladillo=.010), cana=.150, cuero=.009, punta=.026)
    camisa = G.esclavina(k, T.lana(LINO, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")
    t = G.tunica(k, T.lana("reino", barro=.30, arruga=1.4, gasta=.14, hebra=T.rgb(.30, .30, .32), dobladillo=0, capas=[T.franja(-.01, .010, NEGRO), T.guarda(PAJIZO, T.rgb(.33, .10, .07), .010, .036, .044, "zigzag"), T.franja(.046, .052, NEGRO)]), ruedo=.60, holgura=1.20, vuelo=1.60, manga=.96, puno=.160, brazo=.245,
                 arruga_manga=1.12, escote=(.080, .110, .012), pico=.8, pliegues=(.07, .012), nombre="saco", pesa="falda", borra=("brazo",)).cortar(.0125)
    t.caer(k, encima_de=[pantalon, camisa], aprieta=[(np.abs(t.st[:, 1] - z - .045) < .018, z, .012, .6, 1.4, .80)], dobla=8e-6, segundos=2.6)
    _aire(t, .020)
    pardo = T.pano_doblado(T.rgb(.34, .24, .15), .018, .0014, "s")
    faja, aro, d = G.faja(k, pardo, z - .032, z + .032, 3, .006, .6, sobre=[t])
    campo = t.capa.copia().tela(*t.cerrada())
    cuelga = [G.punta_de_cinto(campo, aro, d, pardo, 160, .25, .042, nombre="punta_1", niveles=2)]
    cuelga += [G.punta_de_cinto(campo.copia().tela(*cuelga[0].cerrada()), aro, d, pardo, 154, .17, .042, nombre="punta_2", niveles=2), G.lazo(aro, d, pardo, 157)]
    algunos = [G.bolsa(campo, aro, d, T.cuero(T.rgb(.40, .26, .15), dobladillo=.008), 238, clase=1), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 112, clase=2),
               G.parche(t, .11, .74, .10, .11, T.retazo(T.rgb(.45, .36, .24), barro=.3), -7, clase=3), G.parche(t, -.12, .84, .11, .09, T.retazo(T.rgb(.40, .30, .20), barro=.3), 9, "atras", 1, "parche_atras")]
    # la cabeza: el bonete de fieltro de los medos, un paño enrollado, o la vincha de cada uno
    bonete = G.casco(k, T.lana(T.rgb(.56, .47, .34), dobladillo=.012, sarga=False, relieve=.5), ((.99, .0), (1.02, .030), (.98, .070), (.76, .104), (.40, .120), (0, .124)), .023, .040, .12, nombre="bonete", clase=1, dobladillo=.004)
    rollo = G.turbante_plegado(k, T.pano_doblado(LINO, .016, .0016, "s"), alto=.056, panza=.010, hueco=.0105, baja=.044, pliegues=4, hondo=.005, sesgo=.8, tapa=False, nombre="rollo", clase=2)
    return entregar_todo([pantalon, zapatos, camisa, t, faja] + cuelga + algunos + [bonete, rollo, G.garrote(T.corteza(T.rgb(.40, .27, .16)))] + _tiro(), c, (5700, 1610, 460))        # la vincha de cada cara y la barba larga se llevan lo que falta)


# ================================================================ prendas del que manda. Las usa también mogola.py
PURPURA, ORO, MARFIL = T.rgb(.235, .045, .135), T.rgb(.72, .51, .17), T.rgb(.66, .62, .53)
X, Y, Z = np.eye(3)
FALDA_LARGA = (.585, .500, (.38, .12))


def _brocado(color=ORO, paso=.060, radio=.0125, desde=.0, cuanto=1.0, hasta=9.0):
    """Capa: rosetas de Persépolis en hilo de oro, un botón y doce pétalos dentro de un aro, en tresbolillo y entre `desde` y `hasta` del borde. cuanto: cuánto resaltan."""
    def capa(L, luz):
        f = np.floor(L.t / paso)
        x, y = (np.mod(L.s / paso + .5 * np.mod(f, 2), 1) - .5) * paso, (L.t / paso - f - .5) * paso
        r, a = np.hypot(x, y) / radio, np.arctan2(y, x)
        petalo = medidas.suave(.25, .55, np.abs(np.cos(6 * a))) * medidas.suave(.84, .76, r) * medidas.suave(.26, .34, r)
        m = np.maximum(np.maximum(petalo, medidas.suave(.24, .16, r)), medidas.suave(.10, .05, np.abs(r - .94))) * medidas.suave(desde - .001, desde + .001, L.borde) * medidas.suave(hasta + .001, hasta - .001, L.borde) * cuanto
        L.h += .0008 * m
        T._tono(L, m, color, .25 + .75 * luz, .6, .25)
    return capa


def _filete(d0, d1, color=ORO):
    """Capa: la orilla de hilo de oro; de lejos es lo que dice que es de rey."""
    def capa(L, luz):
        m = medidas.suave(d0 - .001, d0 + .001, L.borde) * medidas.suave(d1 + .001, d1 - .001, L.borde)
        h = np.sin(2 * np.pi * L.borde_s / .016) * np.sin(2 * np.pi * L.borde / .016)
        L.h += m * (.0014 + .0006 * h)
        T._tono(L, m, color, (.40 + .60 * luz) * (1 + .22 * h), .55, .32)
    return capa


def _joyas(base, alto=.45, cada=.052, radio=.0095, colores=(T.rgb(.55, .03, .04), T.rgb(.05, .25, .30))):
    """Una hilera de piedras engarzadas, a esa parte del alto de la pieza."""
    def pintar(L):
        base(L)
        i = np.floor(L.s / cada)
        x, y = (L.s / cada - i - .5) * cada, L.t - alto
        r = np.hypot(x, y)
        L.h += .004 * medidas.suave(radio, radio * .4, r) - .002 * medidas.suave(.003, .001, np.abs(r - radio * 1.15))
        for k, c in enumerate(colores):
            brillo = .75 + .9 * medidas.suave(radio * .5, 0, np.hypot(x + radio * .3, y - radio * .3))
            T._tono(L, medidas.suave(radio, radio * .85, r) * (np.mod(i, len(colores)) == k), c, brillo, .22)
    return pintar


def _capa(k, pincel, largo_=1.02, arriba=.36, abajo=.84, encima_de=(), nombre="capa", paso=.0145, **mas):
    """La capa de los que mandan: un paño que nace en la nuca y los hombros y cae sólo por la espalda, así los brazos quedan libres. arriba y abajo: su ancho. Lo de arriba lo tapa un cuello."""
    cu = k.J["cuello"]
    med = lambda t: (arriba + (abajo - arriba) * np.clip(-t / largo_, 0, 1) ** .8) / 2
    t = np.linspace(0, -largo_, 15)
    cos = np.stack([med(t), t], 1)
    ru = np.stack([np.linspace(-abajo / 2, abajo / 2, 21), -largo_ - .020 * (1 - np.linspace(-1, 1, 21) ** 2)], 1)
    ru[0, 1] = ru[-1, 1] = -largo_
    lados = {"abajo": ru, "der": cos[::-1], "arriba": np.array([[arriba / 2, 0], [-arriba / 2, 0]]), "izq": cos * [-1, 1]}

    def poner(st):
        u, b = st[:, 0] / np.maximum(med(st[:, 1]), 1e-6), -st[:, 1]                      # -1 a 1 de hombro a hombro; cuánto bajó
        an = .145 + .10 * medidas.suave(0, .9, b)
        fr = .030 * np.sin(u * 15) * medidas.suave(.04, .5, b)
        z = cu[2] + .012 - .055 * np.abs(u) ** 2 - np.clip(b - .05, 0, None) * .97
        y = cu[1] + .085 - .075 * np.abs(u) ** 2.2 + .125 * medidas.suave(0, .16, b) + .05 * medidas.suave(.2, .9, b) - .03 * u * u * medidas.suave(0, .3, b)
        return np.stack([-u * an, y + fr, z], 1)
    p = G.Prenda(nombre, [G.Pano("capa", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel, **{"pesa": "falda", "falda": (.585, .500, (.38, .12)), "suaviza": 8, "importa": 1.1} | mas).cortar(paso)
    fija = (p.st[:, 1] > -.012) * 1.0
    p.caer(k, encima_de, fija=fija, segundos=2.4, peso=.5, dobla=2.6e-5, separa=.009)
    p.P = p.P + Y * (.020 * medidas.suave(1.25, 1.06, p.P[:, 2]))[:, None]                      # lejos de la faja: en guardia, la cadera la atravesaba
    return p


def _entregar(prendas, c, total, todo=None):
    """entregar_todo, y dos cosas de la capa. No tapa: si no, a la toga se le borraba lo de atrás, y de costado, al dar un paso, se le veía la ropa por dentro. Y va apoyada en la espalda y la
    cadera, como la túnica que tiene abajo, no colgada del pecho: con sus huesos solos, al echarse adelante en un golpe la espalda y la faja la atravesaban. Los huesos de la capa le dan el vuelo abajo."""
    import esqueleto as E
    H = {n: i for i, n in enumerate(E.HUESOS)}
    r = (todo or entregar_todo)(prendas, c, total, capa=dict(tapa=False))
    for q in r:
        if q.nombre == "capa":
            W, z = q.malla["W"], q.malla["V"][:, 2]
            bajo, medio = medidas.suave(.82, .74, z), medidas.suave(.70, .62, z)
            for l in "di":                                              # los brazos no la arrastran
                for h in ("brazo", "antebrazo", "mano"):
                    m = W[:, H[f"{h}_{l}"]] * (bajo if h == "brazo" else 1)
                    W[:, H[f"{h}_{l}"]] -= m
                    W[:, H["pecho"]] += m * (1 - medio)
                    W[:, H["columna"]] += m * medio
            v = .30 * medidas.suave(.50, .30, z)
            W *= (1 - v)[:, None]
            W[:, H["capa_baja"]] += v
    return r


def _corona(k, pincel, puntas=9, alto=.076, sube=.042, baja=.080, hueco=.021, grueso=.0065, abre=.013, nombre="corona", **mas):
    """Un aro macizo con almenas en escalones, las de los muros de Persépolis. alto: el aro; sube: la almena."""
    o = k.J["ojos"]
    n = puntas * 10
    aro = k.anillo(np.array([0, o[1] + .085, o[2] + baja]), np.array([0, -.12, 1.0]), (0, -1, 0), n, k.tri("cabeza"), hueco)
    c = aro.mean(0)
    af = medidas.unidad((aro - c) * [1, 1, 0])
    f = np.array([0, 0, 0, .5, .5, 1, 1, .5, .5, 0])
    h = alto + sube * np.tile(f, puntas)
    corre = np.tile([0, 0, .8, -.8, .8, -.8, .8, -.8, .8, -.8], puntas)                          # las dos caras de cada escalón, casi en el mismo lugar: así baja derecho
    i = np.arange(n) + corre * .45
    en = lambda q: np.stack([np.interp(i % n, np.arange(n + 1), np.r_[q[:, j], q[0, j]]) for j in range(3)], 1)
    b, af = en(aro), medidas.unidad(en(af))
    al = lambda q, r: b + af * (r + abre * (q / alto))[:, None] + Z * q[:, None]
    P = [al(0 * h, 0), al(h * 0 + .006, .0035), al(h * 0 + .014, .0035), al(h * 0 + .017, 0), al(h * 0 + alto * .86, 0), al(h * 0 + alto * .90, .003), al(h * 0 + alto * .98, .003), al(h, 0), al(h, -grueso), al(0 * h, -grueso)]
    return F.grilla(nombre, np.array(P), pincel, True, (False, False), **{"pesa": "cabeza", "dobladillo": 0, "importa": 2.0, "niveles": 4} | mas)


def _aro_de_oro(k, pincel, alto=.026, baja=.036, hueco=.016, inclina=.12, grueso=.006, nombre="aro", **mas):
    """Una vincha de metal, a esa distancia de la cabeza: por encima de un gorro o de un turbante."""
    o = k.J["ojos"]
    aro = k.anillo(np.array([0, o[1] + .085, o[2] + baja]), np.array([0, -inclina, 1.0]), (0, -1, 0), 40, k.tri("cabeza"), hueco)
    return F.cinta(nombre, aro, medidas.unidad((aro - aro.mean(0)) * [1, 1, 0]), alto, grueso, pincel, True, .4, **{"pesa": "cabeza", "niveles": 4} | mas)


def _bola(z, pincel, radio=.030, nombre="bola", chato=1.0, **mas):
    """Una bola en el palo de lo que lleva en la mano, a z metros del puño."""
    o = G._origen("espada") + Z * z
    a = np.radians((-88, -65, -35, 0, 35, 65, 88))
    return F.secciones(nombre, [o + Z * np.sin(q) * radio * chato for q in a], [X] * 7, [Y] * 7, [(np.cos(q) * radio,) * 2 for q in a], 10, pincel=pincel, **{"pesa": "espada", "dobladillo": 0, "importa": .7} | mas)


def _borla(z, pincel, largo_=.21, radio=.040, nombre="borla", **mas):
    """El mechón de crin al pie de la moharra: la insignia del que manda."""
    o = G._origen("espada") + Z * z
    q = ((.0, .010), (-.004, .020), (-.016, .021), (-.024, .016), (-largo_ * .45, radio * .66), (-largo_ * .85, radio * .95), (-largo_, radio), (-largo_ + .012, .002))
    p = F.secciones(nombre, [o + Z * a for a, _ in q], [X] * 8, [Y] * 8, [(r, r) for _, r in q], 14, pincel=pincel, **{"pesa": "espada", "dobladillo": 0, "importa": .9, "niveles": 4} | mas)
    return p


def _gorito(k, pincel, pincel_metal, pincel_flecha, sale=.052, nombre="gorito"):
    """El gorito de los relieves: la funda chata del arco y las flechas, colgada de la cadera izquierda. No va a la espalda, que es de la capa. Dos prendas: la funda, y las flechas que asoman."""
    import esqueleto as E
    o, e = E.VAINA * medidas.METRO, medidas.unidad(np.array([.05, .13, -.99]))
    x = medidas.unidad(Y - e * e[1])
    y = np.cross(e, x)
    y = y if y[0] > 0 else -y
    o = o + y * sale - e * .05 - Y * .010
    L, z = .56, np.array([0, .003, .10, .30, .60, .88, .985, 1.0])
    w = np.interp(z, (0, .1, .6, 1), (.082, .080, .064, .050))
    cu = F.secciones("funda", [o + e * q * L for q in z], [x] * 8, [y] * 8, [(a * g, (.030 - .010 * q) * g) for a, q, g in zip(w, z, (.94, 1, 1, 1, 1, 1, .8, .05))], 16, 2.6, pincel)
    zu = [F.secciones(f"zuncho{i}", [o + e * (q * L + d) for d in (-.013, -.011, .011, .013)], [x] * 4, [y] * 4, [(np.interp(q, z, w) + g, .030 - .010 * q + g) for g in (-.001, .004, .004, -.001)], 16, 2.6, pincel_metal) for i, q in enumerate((.03, .52, .94))]
    fl, rng = [], np.random.default_rng(3)
    for i in range(6):
        a = o + x * (i - 2.5) * .021 + y * (.008 * (-1) ** i)
        h = .100 * rng.uniform(.8, 1.15)
        u = medidas.unidad(x * np.cos(i * 1.9) + y * np.sin(i * 1.9))
        q = ((-.06, .0036, .0036), (h - .078, .0036, .0036), (h - .066, .0150, .0055), (h - .012, .0165, .0060), (h - .004, .0050, .0050), (h + .006, .0010, .0010))
        fl.append(F.secciones(f"flecha{i}", [a - e * b for b, _, _ in q], [u] * 6, [np.cross(e, u)] * 6, [(m, n) for _, m, n in q], 6, 1.4, pincel_flecha))
    return [F.unir(nombre, [cu] + zu, pesa="vaina", dobladillo=0, importa=1.1), F.unir(nombre + "_flechas", fl, pesa="vaina", dobladillo=0, importa=.7, niveles=2)]


def _abajo(k, color, barro=.28, zapato=T.rgb(.30, .18, .105), cana=.150, abajo=.125, capas=(), **mas):
    """El pantalón de los medos, con su fondo, y los zapatos."""
    lana = T.lana(color, barro=barro, dobladillo=0, tinte=.8, capas=capas)
    p = G.calzas(k, lana, **{"hueco": lambda x: np.interp(x, (.10, .16, .30, .54, .70, .80), (.012, .018, .024, .020, .012, .005)), "ancho": 1.14, "arruga": 1.07, "abajo": abajo, "arriba": .88, "nombre": "pantalon"} | mas)
    return [G.con_fondo(k, p, lana), G.calzado(k, T.cuero(zapato, barro=barro * .3, dobladillo=.010), cana=cana, cuero=.009, punta=.026)]


def _cenir(t, k, z=1.045, sube=.04, frunce=.80, limite=.012, **caer):
    return t.caer(k, aprieta=[(np.abs(t.st[:, 1] - z - sube) < .018, z, limite, .6, 1.4, frunce)], **caer)


def _borde_de_pliegues(k, pincel, baja=.040, hueco=.018, lobulos=23, alto=.052, abre=.020, nombre="borde", **mas):
    """El borde claro del gorro del general en el ícono: un paño plisado, parado como un abanico alrededor de la frente, que se abre hacia arriba."""
    o = k.J["ojos"]
    n = lobulos * 4
    aro = k.anillo(np.array([0, o[1] + .085, o[2] + baja]), np.array([0, -.14, 1.0]), (0, -1, 0), n, k.tri("cabeza"), hueco)
    af = medidas.unidad((aro - aro.mean(0)) * [1, 1, 0])
    g = .5 - .5 * np.cos(2 * np.pi * lobulos * np.arange(n) / n)
    fila = lambda z, r, onda: aro + af * (r + onda * g)[:, None] + Z * (z * alto + .007 * g * (z > .5))[:, None]
    P = [fila(0, 0, 0), fila(.04, .006, .002), fila(.5, .006 + abre * .3, .006), fila(.97, .004 + abre, .009), fila(1.0, abre, .009), fila(.96, abre - .006, .009), fila(.3, -.002, 0)]
    return F.grilla(nombre, np.array(P), pincel, True, (False, False), **{"pesa": "cabeza", "dobladillo": 0, "importa": 1.7, "niveles": 4} | mas)


def _pliegue_claro(color, n=23):
    base = T.lana(color, dobladillo=0, sarga=False, gasta=.1)

    def pintar(L):
        base(L)
        an = np.interp(L.t, L.prenda.vuelta[0], L.prenda.vuelta[1])
        g = .5 - .5 * np.cos(2 * np.pi * n * (L.s / an + .5))
        L.color = L.color * (.50 + .55 * g ** .6)[..., None]
    return pintar


# ================================================================ el rey y el general
def rey(c):
    """El ícono: paño del reino en la frente, barba cerrada, cuello claro. De los relieves, la corona de almenas, la toga púrpura con rosetas, la capa y la lanza de oro."""
    k = medidas.de(c)
    z = 1.045
    oro = T.oro(ORO, .2, .28)
    abajo = _abajo(k, PURPURA * .8, .0, T.rgb(.60, .42, .15), .13)
    t = G.tunica(k, T.lana(PURPURA, dobladillo=0, gasta=.10, sarga=False, arruga=1.1, capas=[_brocado(desde=.085, cuanto=.6), _filete(-.01, .010), T.franja(.014, .052, MARFIL), _filete(.024, .042), _filete(.056, .066)]), ruedo=.27, holgura=1.20, vuelo=1.70, manga=.95, puno=.250, brazo=.245, arruga_manga=1.03,
                 pliegues=(.070, .014), nombre="toga", pesa="falda", borra=("torso", "brazo", "muslo"), falda=FALDA_LARGA, importa=1.1).cortar(.0135)
    _cenir(t, k, encima_de=abajo[:1], peso=.45, dobla=1.5e-5, segundos=2.8, separa=.008)
    _aire(t, .006)
    _lugar_al_paso(t, abajo[0], .27, .046, .016)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .020, .0016, "s"), z - .046, z + .046, 4, .006, .8, sobre=[G.SinMangas(t, .195)])
    cinto, _, _ = F.cincha("cinto", G._con(k, [G.SinMangas(t, .195), faja]), z, .034, _joyas(oro, .017, .046, .0085), importa=1.2)
    campo = G._con(k, [t])
    pano = T.pano_doblado("reino", .018, .0014, "t", capas=[_filete(-.01, .008)])
    cuelga = [_encima(G.punta_de_cinto(campo, aro, d, pano, 180, .50, .120, nombre="punta_1", importa=1.1), t)]
    capa = _capa(k, T.lana("reino", dobladillo=0, gasta=.10, sarga=False, capas=[_brocado(paso=.056, radio=.0165, desde=.068, cuanto=.85, hasta=.112), _filete(-.01, .050), _filete(.058, .066), _filete(.114, .122)]), encima_de=[t, faja], largo_=1.18, abajo=.92)
    cuello = G.esclavina(k, T.lana(MARFIL, dobladillo=0, sarga=False, capas=[_filete(-.01, .030), T.franja(.034, .042, PURPURA), _brocado(T.rgb(.52, .33, .10), .044, .0115, .048)]), alto=.180, cuello=.265, vuelo=.72, encima_de=[t, capa], nombre="cuello", importa=1.1)
    golilla = G.rollos(k, T.pano_doblado(MARFIL, .018, .0020), ((1.478, .034, .080, .020, .9),), [t, capa, cuello], nombre="golilla", importa=.6)
    pano_cabeza = T.pano_doblado("reino", .016, .0016, "s")
    vincha = G.turbante_plegado(k, pano_cabeza, alto=.054, panza=.010, hueco=.0125, baja=.040, pliegues=3, hondo=.005, sesgo=.7, tapa=False, nombre="vincha")
    gorro = G.casco(k, T.lana("reino", dobladillo=0, arruga=0), ((1.0, .030), (.98, .070), (.80, .105), (.45, .128), (0, .134)), .0100, .046, .12, libre=False, nombre="gorro")
    corona = _corona(k, _joyas(oro, .046, .050, .0115))
    puno = 1.02
    lanza = G.asta(T.oro(T.rgb(.66, .46, .15), .15, .30), T.oro(T.rgb(.80, .60, .24), .1, .24), 2.00, puno, .0150, (.34, .082), nombre="cetro")
    return _entregar([*abajo, t, faja, cinto] + cuelga + [capa, cuello, golilla, vincha, gorro, corona, *_gorito(k, T.cuero_labrado(PURPURA, ORO), oro, T.lana(T.CREMA, dobladillo=0)), lanza, _bola(.63, oro, .036), _manzana(k, oro, puno, .030)] + _tiro(), c, (6400, 1800, 500))


def general(c):
    """El ícono: gorro alto del reino con el borde de pliegues claros. Coraza de escamas de bronce sobre la túnica tejida del soldado, capa del reino, y la crin en la lanza."""
    k = medidas.de(c)
    z = 1.045
    oro = T.oro(ORO, .2, .30)
    abajo = _abajo(k, T.rgb(.27, .085, .075), .22, T.rgb(.24, .13, .08))
    t = G.tunica(k, T.estera(PAJIZO, barro=.0, tinte=.6, arruga=1.1, capas=[T.laberinto(), T.franja(.056, .072, "reino")]), ruedo=.52, holgura=1.20, vuelo=1.70, manga=.96, puno=.165, brazo=.235, arruga_manga=1.08, pliegues=(.072, .013), nombre="tunica", pesa="falda", borra=("torso", "brazo"), importa=1.1).cortar(.0130)
    _cenir(t, k, sube=.03, encima_de=abajo[:1], dobla=1.2e-5, segundos=2.4)
    _aire(t, .006)
    _lugar_al_paso(t, abajo[0], .52)
    coraza = G.tunica(k, T.escamas(T.rgb(.66, .47, .21), .040, .034, capas=[T.franja(-.01, .014, T.rgb(.20, .10, .06))]), ruedo=.865, holgura=1.16, vuelo=1.12, manga=.15, puno=.25, brazo=.25, sisa=.175, escote=(.092, .050, .012), infla=.018, pliegues=(.2, .0), nombre="coraza", pesa="falda", grueso=.008, borra=("torso",), importa=1.2).cortar(.0145)
    coraza.caer(k, encima_de=[abajo[0], t], aprieta=[(np.abs(coraza.st[:, 1] - z - .01) < .018, z, .016, .4, 1.0, .88)], peso=4, dobla=9e-4, cede=.003, separa=.009, segundos=1.8)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .020, .0016, "s"), z - .040, z + .040, 3, .006, .7, sobre=[G.SinMangas(t, .195), coraza])
    campo = G._con(k, [t, coraza])
    pano = T.pano_doblado("reino", .018, .0014, "s")
    cuelga = [G.punta_de_cinto(campo, aro, d, pano, 206, .34, .056, nombre="punta_1", niveles=2), G.lazo(aro, d, pano, 209)]
    capa = _capa(k, T.lana("reino", dobladillo=0, gasta=.16, capas=[_filete(-.01, .036)]), encima_de=[t, coraza, faja], largo_=.90, abajo=.80)
    hombreras = G.hombreras(k, T.escamas(T.rgb(.66, .47, .21), .036, .034), [t, coraza, capa], hasta=.150, bulto=.014, monta=.003)
    cuello = G.esclavina(k, T.lana("reino", dobladillo=0, gasta=.12, capas=[_filete(-.01, .020)]), alto=.125, cuello=.27, vuelo=.56, encima_de=[t, coraza, capa, hombreras], nombre="cuello")
    nuca = G.cubrenuca(k, T.lana("reino", dobladillo=0, gasta=.12, arruga=0), hueco=.017, baja=.052, largo_=.215, afuera=.05, abre=78, encima_de=[t, coraza, capa, cuello], importa=1.1)
    gorro = G.casco(k, T.lana("reino", dobladillo=0, sarga=False, relieve=.8), ((1.0, .0), (1.03, .050), (1.06, .090), (1.00, .128), (.76, .158), (.40, .174), (0, .178)), .0165, .046, .14, libre=False, nombre="gorro", importa=1.7)
    q = medidas.suave(.06, .17, gorro.P[:, 2] - gorro.P[:, 2].min())                    # la punta, blanda, se vuelca para atrás
    gorro.P = gorro.P + np.stack([0 * q, .045 * q ** 1.4, -.010 * q ** 2], 1)
    borde = _borde_de_pliegues(k, _pliegue_claro(T.rgb(.66, .61, .49)))
    diadema = _aro_de_oro(k, _joyas(oro, .013, .040, .0070), alto=.026, baja=.026, hueco=.0165, inclina=.14, nombre="diadema")
    brazales = G.canon(k, T.bronce(canto=.008), ((.52, .008), (.525, .016), (.60, .014), (.75, .011), (.90, .011), (.955, .014), (.96, .007)), "antebrazo", sobre=t, nombre="brazales")
    puno = 1.02
    lanza = G.asta(T.corteza(T.rgb(.27, .12, .06)), T.acero(T.rgb(.78, .78, .77), abolla=.15, oxido=.05, rug=.26), 2.06, puno, .0135, (.36, .072), nombre="lanza")
    return _entregar([*abajo, t, coraza, faja] + cuelga + [capa, hombreras, brazales, cuello, nuca, gorro, borde, diadema, *_gorito(k, T.cuero_labrado(), oro, T.lana(T.CREMA, dobladillo=0)), lanza, _borla(.70, T.pano_doblado("reino", .012, .0034, "t")), _manzana(k, oro, puno, .028)] + _tiro(), c, (6900, 1950, 530))


# ================================================================ los oficios, sobre el patrón de normanda.py: la guía, en LEEME.md
FIELTRO, PARDO, BRUNO = T.rgb(.56, .47, .34), T.rgb(.40, .31, .20), T.rgb(.27, .205, .15)


def _tiro_oficio():
    """El arco del oficio: la flecha va en otro hueso, que en el del escudo lleva la carga."""
    return [_tiro()[0], Q.flecha(T.madera(T.rgb(.66, .52, .34)))]


def _pano_enrollado(k, color, alto=.088, panza=.016, tapa=True, nombre="pano", **mas):
    """El paño de trabajo en la cabeza."""
    p = G.turbante_plegado(k, None, alto=alto, panza=panza, tapa=tapa, nombre=nombre, **{"hueco": .012, "baja": .044, "pliegues": 3, "hondo": .007, "sesgo": 1.2, "importa": 2.2} | mas)
    p.pincel = p.panos[0].pincel = T.al_sesgo(T.pano_doblado(color, p.pliegue, .0034, "s", semilla=171), p)
    return p


def constructor(c):
    """Sayo corto del reino sobre camisa de lino, paño claro en la cabeza, el cinto cargado, martillo y tablones."""
    k = medidas.de(c)
    z = 1.045
    abajo = _abajo(k, PARDO)
    camisa = G.tunica(k, T.lana(LINO, dobladillo=.010, sarga=False, tinte=.6), ruedo=.80, holgura=1.12, vuelo=1.10, arruga_manga=1.12, puno=.135, brazo=.210, nombre="camisa", pesa="falda", borra=("brazo",)).cortar(.0125)
    camisa.caer(k, encima_de=abajo[:1], dobla=6e-6, peso=.2, segundos=1.6)
    t = G.tunica(k, T.lana("reino", arruga=1.3, gasta=.30, dobladillo=0, capas=[T.guarda(PAJIZO, T.rgb(.33, .10, .07), -.004, .030, .044, "zigzag"), Q.polvo(T.rgb(.66, .60, .49), .28)]), ruedo=.70, holgura=1.24, vuelo=1.50, manga=.48, puno=.225, brazo=.245, pliegues=(.07, .012), infla=.012, pico=.8, escote=(.080, .110, .012),
                 nombre="sayo", pesa="falda").cortar(.0125)
    _cenir(t, k, z, encima_de=[abajo[0], camisa], dobla=1e-5, segundos=2.4)
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .046, T.correa(T.rgb(.27, .16, .095)), importa=1.2)
    cuelga = [G.hebilla(aro, d, T.bronce(T.rgb(.60, .43, .19), canto=.002), 184, .050, .058), *Q.cinto_de_herramientas(aro, d, campo=campo, cuelga="serrucho")]
    algunos = [G.parche(t, -.12, .86, .11, .10, T.retazo(T.rgb(.45, .36, .24)), clase=1), G.parche(t, .13, 1.25, .10, .11, T.retazo(T.rgb(.40, .30, .20)), -6, "atras", 3, "parche_atras")]
    return entregar_todo([*abajo, camisa, t, cinto] + cuelga + algunos + [_pano_enrollado(k, T.rgb(.67, .635, .55)), *Q.martillo(largo_=.46, cabeza=.215, alto=.060), *Q.tablones(atado=T.soga(T.rgb(.50, .40, .25), aro=.010, vuelta=.020, brillo=.2)), *_tiro_oficio()], c, (5900, 1660, 455))


def minero(c):
    """La capucha de los medos, del reino, atada con un cordón; saco pardo con polvo, faja del reino, canasto con mineral de cobre y el pico."""
    k = medidas.de(c)
    z = 1.045
    polvo = Q.polvo(T.rgb(.62, .56, .46), .50)
    abajo = _abajo(k, BRUNO, .36, capas=[polvo])
    t = G.tunica(k, T.lana(T.rgb(.36, .29, .205), barro=.0, tinte=.8, arruga=1.4, dobladillo=0, capas=[T.franja(.012, .024, T.rgb(.20, .145, .10)), polvo]), ruedo=.63, holgura=1.20, vuelo=1.55, arruga_manga=1.12, puno=.140, brazo=.230, pliegues=(.066, .013), nombre="saco", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    _cenir(t, k, z, encima_de=abajo[:1], dobla=1e-5, segundos=2.4)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .020, .0016, "s"), z - .036, z + .036, 3, .006, .7, sobre=[G.SinMangas(t)])
    campo = t.capa.copia().tela(*t.cerrada())
    cuelga = [G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    capucha = G.capucha(k, T.lana("reino", dobladillo=.018, capas=[Q.polvo(T.rgb(.64, .59, .50), .30)]), punta=.050, vuelo=.86, esclavina=.235, encima_de=[t], borra=("cuello",), importa=1.5)
    n = normales(*capucha.cerrada())[np.unique(capucha.une, return_inverse=True)[1]]
    capucha.P = capucha.P + n * (.006 * medidas.suave(1.50, 1.56, capucha.P[:, 2]))[:, None]                       # lo que levanta el pelo
    o = k.J["ojos"]
    campo_c, centro = G._con(k, [capucha]), np.array([0, o[1] + .085, o[2] + .068])
    vuelta, _ = F.rodear(campo_c, centro[2], 48, .26, .004, (0, centro[1]))
    vuelta = vuelta + Z * (.012 * (vuelta[:, 1:2] - vuelta[:, 1:2].mean()) / -.1)
    afuera = medidas.unidad((vuelta - centro) * [1, 1, 0])
    for _ in range(40):                                                                                            # inclinado, otra vez apoyado en la tela: atrás se hundía
        vuelta = vuelta + afuera * np.clip(.005 - campo_c.en(vuelta)[0], -.004, .004)[:, None]
    cordon = F.tubo("cordon", vuelta, .0095, 7, T.soga(T.rgb(.33, .22, .13), aro=.010, vuelta=.022, brillo=.2), True, achata=1.4, pesa="cabeza", niveles=4)
    cesto = Q.canasto(k, pincel_carga=Q.mineral(T.rgb(.33, .31, .28), T.rgb(.16, .42, .33)), encima_de=[t, capucha, faja])
    algunos = [G.parche(t, -.12, .80, .11, .10, T.retazo(T.rgb(.46, .38, .27)), clase=1), G.parche(t, .11, .88, .10, .11, T.retazo(T.rgb(.24, .18, .13)), -6, clase=2, nombre="parche_2")]
    return entregar_todo([*abajo, t, faja] + cuelga + algunos + [capucha, cordon, *cesto, *Q.pico(), *_tiro_oficio()], c, (5900, 1660, 455))


def obrero(c):
    """El fundidor: camisa del reino arremangada, delantal de cuero oscuro, paño teñido con rubia en la cabeza; el mazo y las tenazas con el hierro caliente."""
    k = medidas.de(c)
    z = 1.045
    abajo = _abajo(k, BRUNO, .26)
    cuello = G.esclavina(k, T.lana(LINO, dobladillo=.008, sarga=False), alto=.09, cuello=.23, vuelo=.40, nombre="cuello", pesa="ropa")
    t = G.tunica(k, T.lana("reino", arruga=1.3, gasta=.26, sarga=False), ruedo=.70, holgura=1.20, vuelo=1.40, manga=.53, puno=.215, brazo=.250, pliegues=(.07, .012), nombre="camisa", pesa="falda", cruza=.12, borra=("torso", "brazo")).cortar(.0125)
    _cenir(t, k, z, sube=.05, encima_de=[abajo[0], cuello], dobla=8e-6, segundos=2.4)
    t.P = t.P + normales(*t.cerrada())[np.unique(t.une, return_inverse=True)[1]] * .004
    delantal, tira = Q.delantal(k, Q.cuero_de_fragua(T.rgb(.30, .165, .095), T.rgb(.13, .075, .05)), sobre=[t], ruedo=.50)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .034, T.correa(T.rgb(.17, .105, .065)))
    cuelga = [G.punta_de_cinto(campo, aro, d, T.correa(T.rgb(.17, .105, .065)), 14, .20, .030, niveles=2), G.bolsa(campo, aro, d, T.cuero(T.rgb(.30, .19, .11), dobladillo=.008), 84, clase=1), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 280, clase=2)]
    vuelta = G.canon(k, T.lana(LINO, dobladillo=0, sarga=False, relieve=1.4), ((.0, .002), (.015, .013), (.06, .017), (.12, .012), (.16, .017), (.22, .013), (.235, .003)), "antebrazo", sobre=t, nombre="vuelta_de_manga", importa=1.2)
    muneca = G.canon(k, T.cuero(T.rgb(.27, .17, .10), dobladillo=.006), ((.70, .004), (.72, .008), (.94, .009), (.96, .005)), "antebrazo", nombre="munequeras")
    pano = _pano_enrollado(k, T.rgb(.36, .135, .085), alto=.082, panza=.018)
    return entregar_todo([*abajo, cuello, t, delantal, tira, cinto, vuelta, muneca] + cuelga + [pano, *Q.mazo(), *Q.tenazas(pieza=Q.al_rojo()), *_tiro_oficio()], c, (5900, 1660, 455))


def _estrellas(color=ORO, paso=.068, radio=.017):
    """Capa: estrellas de ocho puntas, en tresbolillo."""
    def capa(L, luz):
        f = np.floor(L.t / paso)
        x, y = (np.mod(L.s / paso + .5 * np.mod(f, 2), 1) - .5) * paso, (L.t / paso - f - .5) * paso
        r, a = np.hypot(x, y), np.arctan2(y, x)
        m = medidas.suave(.0015, -.0005, r - radio * (.38 + .62 * np.abs(np.cos(4 * a)) ** 3)) * medidas.suave(.020, .022, L.borde)
        T._tono(L, m, color, .3 + .7 * luz, .6, .25)
    return capa


def cientifico(c):
    """El mago, el astrónomo de Babilonia y Persia: toga blanca hasta los tobillos con la orilla del laberinto, bonete alto y esclavina del reino con estrellas; lee una tablilla de arcilla."""
    k = medidas.de(c)
    z = 1.045
    blanco = T.rgb(.655, .63, .56)
    abajo = _abajo(k, blanco * .85, .10, T.rgb(.27, .16, .10), .13)
    t = G.tunica(k, T.lana(blanco, gasta=.10, arruga=1.2, barro=.16, dobladillo=0, sarga=False, capas=[T.franja(-.01, .050, "reino"), T.franja(.050, .058, ORO), T.franja(.066, .072, "reino")]), ruedo=.25, holgura=1.22, vuelo=1.72, manga=.95, arruga_manga=1.04, puno=.245, brazo=.250, pliegues=(.066, .015), nombre="toga",
                 pesa="falda", falda=FALDA_LARGA, borra=("brazo", "muslo")).cortar(.0135)
    _cenir(t, k, z, sube=.05, encima_de=abajo[:1], dobla=1.2e-5, segundos=2.8)
    _lugar_al_paso(t, abajo[0], .25, .046, .016)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .020, .0016, "s"), z - .040, z + .040, 3, .006, .7, sobre=[G.SinMangas(t, .195)])
    campo = t.capa.copia().tela(*t.cerrada())
    pano = T.pano_doblado("reino", .018, .0014, "s")
    cuelga = [_encima(G.punta_de_cinto(campo, aro, d, pano, 188, .46, .062, nombre="punta_1"), t), G.lazo(aro, d, pano, 190), Q.astrolabio(aro, d, 226), Q.estuche(aro, d, 128, clase=1), Q.compas(aro, d, 132, clase=2)]
    capa = G.esclavina(k, T.lana("reino", dobladillo=0, gasta=.12, capas=[T.franja(-.01, .016, ORO), _estrellas()]), alto=.215, cuello=.28, vuelo=.80, encima_de=[t], nombre="esclavina", importa=1.1)
    bonete = G.casco(k, T.lana("reino", dobladillo=0, sarga=False, relieve=.5, capas=[_estrellas(paso=.060, radio=.016)]), ((1.0, .0), (1.0, .030), (.97, .080), (.95, .130), (.93, .168), (.86, .176), (.40, .179), (0, .180)), .0150, .042, .14, libre=False, nombre="bonete", importa=1.8)
    aro_ = _aro_de_oro(k, T.oro(ORO, .2, .30), alto=.024, baja=.056, hueco=.0165, inclina=.14)
    arcilla = Q.escrito(T.rgb(.50, .335, .205), T.rgb(.22, .13, .075), .015)
    rollos = Q.rollos_a_la_espalda(k, encima_de=[t, capa])
    return entregar_todo([*abajo, t, faja] + cuelga + [capa, *rollos, bonete, aro_, *Q.tablilla(T.lana(T.rgb(.47, .31, .19), dobladillo=0, sarga=False), arcilla, alto=.22, ancho=.27, marco=.012), *Q.baston(), *_tiro_oficio()], c, (5900, 1660, 455))


GORRO = dict(persona=1, adornos=False, pelo_hasta=(1.676, .12))
CAPUCHA = GORRO | dict(pelo_hasta=(1.60, -.75))
ASPECTOS = {"soldado": dict(persona=1, maneras=("asta", "dos", "arco"), adornos=False, prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto", "arco"), prendas=aldeano),
            "general": CAPUCHA | dict(maneras=("asta", "dos", "arco"), prendas=general),
            "rey": GORRO | dict(maneras=("asta", "dos", "arco"), prendas=rey),
            "constructor": GORRO | dict(maneras=("tablon", "martillo", "suelto", "arco_oficio"), prendas=constructor),
            "minero": GORRO | dict(pelo_hasta="capucha", maneras=("hombro", "pico", "suelto", "arco_oficio"), prendas=minero),
            "obrero": GORRO | dict(maneras=("tenazas", "martillo", "suelto", "arco_oficio"), prendas=obrero),
            "cientifico": GORRO | dict(maneras=("rollo", "suelto", "arco_oficio"), prendas=cientifico)}
