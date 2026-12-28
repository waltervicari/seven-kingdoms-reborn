"""Con qué se pinta la ropa: cada función devuelve un pincel, que recibe el paño (horno.Lienzo) y le pone relieve, color, rugosidad y metal.

Todo se mide en metros de verdad sobre el molde, así que la trama tiene siempre el mismo tamaño y va al hilo. Lo fino está agrandado a propósito:
de cerca un píxel del juego son 9 milímetros, y un anillo de cota de 8 no se vería. Se combinan así:

    lana("reino", dobladillo=.025, capas=[galon(.03, CREMA), remiendo(.12, .80, .09, .08, PARDO)], barro=.45)

Un color es una terna sRGB o "reino": ahí se guarda sólo la luz de la tela, y el tono lo pone el juego. 7k-moderno. GPL-3.0-or-later.
"""
import numpy as np

import nativo as N
from medidas import suave

rgb = lambda *c: np.array(c, np.float32)
LINO, CREMA, CRUDO = rgb(.74, .68, .55), rgb(.80, .72, .54), rgb(.62, .54, .41)
PARDO, OSCURO, GRIS, OCRE, MUSGO = rgb(.36, .27, .19), rgb(.21, .16, .12), rgb(.45, .43, .40), rgb(.60, .44, .24), rgb(.33, .34, .22)
CUERO, CUERO_CLARO, CUERO_NEGRO = rgb(.33, .20, .12), rgb(.52, .36, .22), rgb(.14, .11, .09)
ACERO, HIERRO, BRONCE = rgb(.68, .66, .62), rgb(.42, .41, .40), rgb(.72, .54, .28)
BARRO = rgb(.30, .235, .16)
campana = lambda x, a: np.exp(-(x / a) ** 2)
_lineal = lambda c: np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
_srgb = lambda c: np.where(c > .0031308, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055, c * 12.92)


def _tono(L, m, color, luz, rug, metal=0.0, tinte=0.0, gasta=0.0):
    """Pone un color con su luz. gasta: cuánto se le fue el teñido (0 a 1) donde es del reino: asoma la lana cruda."""
    if isinstance(color, str):
        cruda = rgb(.60, .56, .49)
        gasta = np.asarray(gasta) * .28
        L.poner(m, np.repeat(np.clip(.70 * luz ** 1.2, 0, 1)[..., None], 3, -1) * (1 - np.asarray(gasta)[..., None]) + cruda * luz[..., None] * np.asarray(gasta)[..., None], rug, metal, 1 - gasta, tinte)
    else:
        L.poner(m, np.asarray(color) * luz[..., None], rug, metal, 0, tinte)


def _luz(L, fuerza=1.0, semilla=20):
    """Cómo cambia de tono una tela: teñido desparejo, lomos gastados, pliegues sucios."""
    a, b, c = L.ruido(5, 3, semilla), L.ruido(28, 3, semilla + 3), L.ruido(150, 2, semilla + 6)
    l = 1 + fuerza * (.34 * (a - .5) + .24 * (b - .5) + .20 * (c - .5)) + .06 * L.hueco.fino + .24 * L.hueco.medio + .22 * L.hueco.ancho
    return np.clip(l * (.50 + .50 * np.clip(L.ao * 1.25, 0, 1)), .16, 1.6)


# ---------------------------------------------------------------- hilos
def trama(L, hilo, alto=.0005, sarga=False):
    """Hilos que pasan por arriba y por abajo. hilo: ancho de cada uno."""
    u, v = L.s / hilo, L.t / hilo
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu - .5, v - iv - .5
    arriba = (np.mod(iu + iv, 2) < 1) if not sarga else (np.mod(iu + iv, 4) < 2)
    ha = np.sqrt(np.clip(1 - (2 * fu) ** 2, 0, 1)) * (.55 + .45 * np.cos(np.pi * fv))
    hb = np.sqrt(np.clip(1 - (2 * fv) ** 2, 0, 1)) * (.55 + .45 * np.cos(np.pi * fu))
    h = np.where(arriba, ha, hb)
    return alto * (h - .5)


def puntadas(d, s, a, largo=.011, hueco=.005, ancho=.0016):
    """Hilván a la distancia `a` de una línea. Devuelve 0 a 1."""
    p = largo + hueco
    q = np.abs(np.mod(s, p) - p / 2)
    return suave(ancho, ancho * .45, np.hypot(d - a, np.maximum(q - largo / 2, 0)))


def _barro(L, z, fuerza=.8, gotas=True):
    """Barro que sube del suelo hasta z, salpicado."""
    if not z:
        return
    n, f = L.ruido3(9, 4, 7), L.ruido3(60, 3, 11)
    m = suave(z * 1.15, z * .25, L.p[..., 2] + (n - .5) * z * .9) * fuerza
    m = np.clip(m * (.55 + .9 * f), 0, .92)
    if gotas:
        m = np.maximum(m, .75 * suave(.70, .76, L.ruido3(48, 2, 31)) * suave(z * 2.0, z * .5, L.p[..., 2]))
    luz = .75 + .6 * f
    L.poner(m, BARRO * luz[..., None], .96, 0, L.reino * (1 - m), 0)
    L.h += .0008 * m * f


def _costuras(L, hilo_color, luz, dobladillo, doble=True):
    """El dobladillo del borde libre, y las uniones entre paños: un surco con el hilo a cada lado."""
    d, c = L.borde, L.costura
    if dobladillo:
        L.h += .0016 * suave(dobladillo + .001, dobladillo - .001, d) - .0010 * campana(d - dobladillo - .001, .0018)
    L.h += -.0022 * campana(c, .0026) + .0010 * campana(c - .007, .004)
    p = np.zeros_like(d)
    if dobladillo:
        p = np.maximum(p, puntadas(d, L.borde_s, dobladillo * .74))
    if doble:
        p = np.maximum(p, puntadas(c, L.costura_s, .0085))
    L.h += .0011 * p
    s = np.exp(-(c / .004) ** 2) * .5
    if dobladillo:
        s = np.maximum(s, .35 * campana(d - dobladillo - .0012, .0022))
    L.color *= (1 - s)[..., None]
    return p


def _hilos(L, p, color, luz):
    if p is not None:
        L.poner(p * .85, np.asarray(color) * np.clip(luz, .6, 1.2)[..., None], .85, 0, 0)


def arrugas(L, fuerza=1.0, cintura=1.045, semilla=170):
    """Los pliegues chicos de una prenda con mangas y ceñida, que la tela simulada de a 12 mm no llega a hacer: los que junta el cinto, los que tiran de la axila al
    vientre y los que cruzan la manga en el codo y el puño. Devuelve el relieve, en metros, y cuánto cambia la luz (-1 a 1)."""
    x, z = np.abs(L.p[..., 0]), L.p[..., 2]
    lomo = lambda u, v, sem, fino: (1 - np.abs(2 * N.ruido(np.stack([u, v], -1).astype(np.float32), 1.0, 2, sem) - 1)) ** fino
    tronco, dz = suave(.235, .175, x), z - cintura
    junta = lomo(L.s * 24, L.t * 3.0 + 7, semilla, 2.2) * tronco * np.where(dz > 0, np.exp(-(dz / .11) ** 2), np.exp(-(dz / .17) ** 2)) * suave(.012, .03, np.abs(dz))
    al = .62                                                         # de la axila al ombligo
    u, v = np.abs(L.s) * np.cos(al) + L.t * np.sin(al) + L.cual * 3.1 + L.s * 1.3, -np.abs(L.s) * np.sin(al) + L.t * np.cos(al)
    tira = lomo(u * 3.2, v * 13 + L.s * 5, semilla + 3, 2.6) * tronco * suave(.05, .14, dz) * suave(.42, .30, dz)
    an = np.radians(38)
    a, b = np.abs(L.s) * np.cos(an) - L.t * np.sin(an), np.abs(L.s) * np.sin(an) + L.t * np.cos(an)
    largo = np.clip((x - .20) / .30, 0, 1)
    manga = lomo(a * 21 + 1.2 * N.ruido(np.stack([a * 9, b * 9], -1).astype(np.float32), 1.0, 2, semilla + 9), b * 5 + 2, semilla + 6, 2.0) * suave(.19, .25, x) * (.45 + .75 * np.exp(-((largo - .52) / .20) ** 2) + .55 * suave(.75, 1, largo))
    r = np.clip(junta + .75 * tira + manga, 0, 1.6)
    return .0060 * fuerza * r, fuerza * (r - .30)


# ---------------------------------------------------------------- telas
def lana(color="reino", hilo=.0052, dobladillo=.022, capas=(), hebra=CRUDO, barro=0.0, tinte=0.0, gasta=.22, relieve=1.0, rug=.95, sarga=True, semilla=20, arruga=0.0):
    """Lana o lino tejido, con dobladillo, costuras a la vista, desgaste en los lomos y barro hasta la altura `barro`. arruga: 1 en una prenda con mangas y cinto."""
    def pintar(L):
        luz = _luz(L, 1, semilla)
        if arruga:
            h, k = arrugas(L, arruga)
            luz = np.clip(luz * (1 + .30 * k), .16, 1.6)
        L.h += trama(L, hilo, .00062 * relieve, sarga)
        L.h += .0011 * (L.ruido(70, 3, 5) - .5)
        t = L.h / (.00062 * max(relieve, .01))
        if arruga:
            L.h += h
        uso = np.clip(suave(.35, 1.15, L.hueco.medio * .8 + L.hueco.ancho * .4 + (L.ruido(18, 4, 9) - .5) * 1.3), 0, 1) * gasta
        # los bordes son lo primero que se gasta
        uso = np.maximum(uso, gasta * .9 * suave(.006, .001, L.borde + (L.ruido(90, 2, 12) - .5) * .008))
        if isinstance(color, str):                                     # la tela teñida es de hebras: unas tomaron más color que otras, y se la ve lana y no pintura
            he = L.ruido(650, 2, 33, (.16, 1)) * .5 + L.ruido(650, 2, 37, (1, .16)) * .5
            uso = np.clip(uso + .07 * suave(.50, .74, he), 0, .8)
            luz = luz * (1 + .28 * (he - .5))
        _tono(L, 1.0 + 0 * luz, color, luz * (1 + .10 * np.clip(t, -1, 1)), rug, 0, tinte, uso if isinstance(color, str) else 0 * uso)
        if not isinstance(color, str):
            L.color = L.color * (1 + .28 * uso)[..., None]
        for c in capas:
            c(L, luz)
        p = _costuras(L, hebra, luz, dobladillo)
        _hilos(L, p, hebra, luz)
        _barro(L, barro)
    return pintar


# ---------------------------------------------------------------- capas que van encima de una tela
def galon(ancho, color, dibujo=OSCURO, desde=0.0, donde="borde", paso=.034):
    """Cinta tejida cosida a lo largo del borde (o de la costura), con rombos."""
    def capa(L, luz):
        d, s = (L.borde, L.borde_s) if donde == "borde" else (L.costura, L.costura_s)
        y = (d - desde) / ancho
        m = suave(-.02, .03, y) * suave(1.02, .97, y)
        r = np.abs(np.mod(s / paso, 1) - .5) * 2 + np.abs(y - .5) * 2
        dib = np.maximum(suave(.14, .06, np.abs(r - .78)), suave(.30, .20, r)) * suave(.05, .12, np.minimum(y, 1 - y))
        dib = np.maximum(dib, suave(.05, .02, np.abs(np.minimum(y, 1 - y) - .07)) * .8)
        h = np.sin(2 * np.pi * s / .0045) * .5
        L.h += m * (.0018 + .0003 * h + .0005 * dib)
        _tono(L, m, color, luz * (1 + .08 * h), .88)
        _tono(L, m * dib, dibujo, luz, .88)
    return capa


def franja(d0, d1, color, metal=0.0):
    """Banda lisa entre dos distancias al borde."""
    def capa(L, luz):
        m = suave(d0 - .001, d0 + .001, L.borde) * suave(d1 + .001, d1 - .001, L.borde)
        L.h += .0008 * m
        _tono(L, m, color, luz, .9)
    return capa


def remiendo(x, y, an, al, color, giro=8, pano=None, hebra=CREMA, semilla=3):
    """Un parche cosido a mano, centrado en (x, y) del molde."""
    def capa(L, luz):
        en = L.en(pano) if pano else 1.0
        if pano and not en.any():
            return
        a = np.radians(giro)
        dx, dy = L.s - x, L.t - y
        u, v = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        u, v = u + .006 * (L.ruido(25, 2, semilla) - .5), v + .006 * (L.ruido(25, 2, semilla + 1) - .5)
        d = np.where(en > .5, np.maximum(np.abs(u) - an / 2, np.abs(v) - al / 2), 9.0)
        m = suave(.0008, -.0008, d)
        L.h += .0026 * suave(.001, -.004, d) - .0016 * campana(d - .001, .003) + .0006 * m * np.sin(2 * np.pi * u / .006) * np.sin(2 * np.pi * v / .006)
        L.color *= (1 - .45 * campana(d - .001, .0035))[..., None]
        _tono(L, m, color, luz * (1 + .5 * (L.ruido(60, 2, semilla + 5) - .5)), .95)
        # puntadas grandes que muerden el borde
        s = np.where(np.abs(u) / an > np.abs(v) / al, v, u)
        q = np.abs(np.mod(s, .015) - .0075)
        p = suave(.0022, .0010, np.hypot(q, np.maximum(np.abs(d + .003) - .006, 0))) * en
        L.h += .0014 * p
        L.poner(p * .9, np.asarray(hebra), .85, 0, 0)
    return capa


def retazo(color, hebra=CREMA, barro=.0, semilla=3):
    """La tela de guardarropa.parche: con las puntadas grandes que lo cosen a mano por todo el borde."""
    base = lana(color, dobladillo=0, barro=barro, semilla=semilla)

    def pintar(L):
        base(L)
        q = np.abs(np.mod(L.borde_s, .015) - .0075)
        p = suave(.0024, .0011, np.hypot(q, np.maximum(np.abs(L.borde - .004) - .006, 0)))
        L.h += .0014 * p - .0010 * campana(L.borde - .011, .004)
        L.poner(p * .95, np.asarray(hebra), .85, 0, 0)
    return pintar


def cordon(d0, ancho, color, paso=.02):
    """Un cordón torcido cosido a esa distancia del borde."""
    def capa(L, luz):
        y = (L.borde - d0) / (ancho / 2)
        m = suave(1.05, .9, np.abs(y))
        tor = np.sin(2 * np.pi * (L.borde_s / paso + y * .35))
        L.h += m * (.0032 * np.sqrt(np.clip(1 - y * y, 0, 1)) + .0009 * tor)
        _tono(L, m, color, luz * (1 + .22 * tor), .8)
    return capa


# ---------------------------------------------------------------- cota de malla
def anillos(L, paso, alambre):
    """Anillos de hierro que se enganchan de a cuatro: filas que se montan, inclinadas a un lado y a otro. Devuelve el relieve y cuánto alambre hay."""
    fila = paso * .60
    r = paso * .56
    w = alambre / 2
    t = L.t / fila
    f0 = np.round(t)
    h = np.full(L.s.shape, -.0035, np.float32)
    for df in (-1, 0, 1):
        f = f0 + df
        par = np.mod(f, 2)
        q = L.s / paso + par * .5
        c0 = np.round(q)
        y = (t - f) * fila
        for dc in (-1, 0, 1):
            x = (q - c0 - dc) * paso
            rr = np.hypot(x, y * 1.02)
            d = np.abs(rr - (r - w))
            alt = np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)) * w * 1.3 + (par * 2 - 1) * x * .20 - y * .12
            h = np.where(d < w, np.maximum(h, alt), h)
    return h, suave(-.0032, -.0006, h)


def cota(paso=.0170, alambre=.0050, ribete=None, ancho_ribete=.022, oxido=.30, barro=0.0, capas=()):
    """Cota de malla. paso: de anillo a anillo (los de verdad, 9 mm; acá casi el doble, que es lo más chico que se lee). ribete: color de la cinta del borde.
    Hierro oscuro y no blanco, con el hueco apenas más oscuro: con agujeros negros, de lejos parecía un tejido a lunares."""
    def pintar(L):
        n, f, g = L.ruido(7, 4, 41), L.ruido(75, 3, 43), L.ruido(26, 3, 45)
        h, m = anillos(L, paso, alambre)
        L.h += h * .8
        luz = np.clip(1 + .34 * (n - .5) + .34 * (g - .5) + .30 * (f - .5) + .26 * L.hueco.ancho + .20 * L.hueco.medio, .3, 1.6) * (.50 + .50 * np.clip(L.ao * 1.2, 0, 1))
        ox = np.clip(oxido * suave(.50, .72, n + (f - .5) * .3), 0, 1)
        base = rgb(.52, .505, .48) * (1 - ox[..., None]) + rgb(.30, .215, .15) * ox[..., None]
        brillo = suave(-.0008, .0020, h)
        hondo = rgb(.150, .142, .132)
        L.color = (hondo * (1 - m[..., None]) + base * (.66 + .62 * brillo)[..., None] * m[..., None]).astype(np.float32) * luz[..., None]
        # medido en la partida: más clara, es un tejido a lunares; del todo metal, devuelve el cielo y parece lana azul
        L.color = _srgb((_lineal(L.color) * .65 + .060) * .45).astype(np.float32)
        L.metal = np.full(L.s.shape, .39, np.float32)
        L.rug = np.clip(.56 - .20 * brillo + .26 * ox + .12 * (f - .5), .28, .95).astype(np.float32)
        if ribete is not None:
            d = L.borde
            k = suave(ancho_ribete + .001, ancho_ribete - .001, d)
            lz = _luz(L)
            L.h = L.h * (1 - k) + k * (.0030 + trama(L, .0045, .0004))
            _tono(L, k, ribete, lz, .92, gasta=.15 * suave(.55, .75, f))
            p = puntadas(d, L.borde_s, ancho_ribete - .004, .010, .006)
            L.h += .0010 * p
            _hilos(L, p, CRUDO, lz)
        for c in capas:
            c(L, luz)
        _barro(L, barro, .55)
    return pintar


# ---------------------------------------------------------------- cuero
def cuero(color=CUERO, dobladillo=.0, uso=.6, barro=0.0, capas=(), hebra=CRUDO, grano=1.0, rug=.62, arruga=1.0, semilla=60):
    """Cuero engrasado: grano, arrugas donde se dobla, cantos claros por el roce."""
    def pintar(L):
        a, b, c = L.ruido(7, 4, semilla), L.ruido(45, 3, semilla + 4), L.ruido(230, 2, semilla + 8)
        arr = np.abs(L.ruido(26, 3, semilla + 11, (1, 2.4)) - .5) * 2
        L.h += grano * (.0009 * (c - .5) + .0008 * (b - .5)) - arruga * .0011 * suave(.12, .0, arr)
        roce = np.clip(suave(.1, .8, L.hueco.fino * .6 + L.hueco.medio * .7 + (b - .5) * .9), 0, 1) * uso
        roce = np.maximum(roce, uso * suave(.006, .001, L.borde + (b - .5) * .006))
        luz = np.clip(1 + .5 * (a - .5) + .35 * (b - .5) + .16 * (c - .5) + .15 * L.hueco.medio - .30 * suave(.12, .0, arr), .3, 1.6) * (.55 + .45 * np.clip(L.ao * 1.2, 0, 1))
        _tono(L, 1 + 0 * luz, color, luz, np.clip(rug + .22 * (b - .5) - .10 * roce, .3, .95))
        L.color = L.color * (1 + .55 * roce)[..., None]
        for k in capas:
            k(L, luz)
        p = _costuras(L, hebra, luz, dobladillo, True) if dobladillo else None
        _hilos(L, p, hebra, luz)
        _barro(L, barro, .9)
    return pintar


# ---------------------------------------------------------------- metal
def acero(tono=ACERO, abolla=1.0, oxido=.30, rug=.34, capas=(), semilla=80):
    """Hierro batido: golpes de martillo, rayas, óxido en los rincones y cantos brillantes."""
    def pintar(L):
        a, b, c = L.ruido(10, 4, semilla), L.ruido(60, 3, semilla + 3), L.ruido(260, 2, semilla + 5)
        # golpes: cuencos que se pisan
        gol = np.zeros(L.s.shape, np.float32)
        for k, esc in enumerate((38, 57)):
            q = np.stack([L.s, L.t], -1) * esc + k * 5.3
            i0 = np.floor(q)
            d = np.full(L.s.shape, 9.0)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    i = i0 + [dx, dy]
                    j = np.stack([np.mod(np.sin(i @ np.array([127.1, 311.7]) + k) * 43758.5453, 1), np.mod(np.sin(i @ np.array([269.5, 183.3]) + k) * 43758.5453, 1)], -1)
                    d = np.minimum(d, np.linalg.norm(q - i - j, axis=-1))
            gol += (np.clip(d, 0, .8) ** 2).astype(np.float32) * (.6 if k else 1)
        L.h += abolla * .0016 * gol + .0002 * (c - .5)
        raya = suave(.80, .86, L.ruido(30, 2, semilla + 9, (1, 9))) * .6 + suave(.80, .86, L.ruido(30, 2, semilla + 12, (9, 1))) * .6
        ox = oxido * np.clip(suave(.52, .75, a + (b - .5) * .4) + .8 * suave(.012, .0, L.borde + (b - .5) * .012) + .5 * np.clip(-L.hueco.medio, 0, 1), 0, 1)
        luz = np.clip(1 + .22 * (a - .5) + .25 * (b - .5) + .20 * raya - .16 * (gol - .3) * abolla, .4, 1.4) * (.6 + .4 * np.clip(L.ao * 1.2, 0, 1))
        L.color = (np.asarray(tono) * luz[..., None] * (1 - ox[..., None]) + rgb(.30, .19, .12) * luz[..., None] * ox[..., None]).astype(np.float32)
        L.metal = (.95 * (1 - .75 * ox)).astype(np.float32)
        L.rug = np.clip(rug + .22 * (b - .5) + .14 * (a - .5) + .45 * ox - .10 * raya, .16, .95).astype(np.float32)
        for k in capas:
            k(L, luz)
    return pintar


def remaches(d0, cada, radio, tono=ACERO, donde="borde"):
    """Fila de remaches a esa distancia del borde."""
    def capa(L, luz):
        d, s = (L.borde, L.borde_s) if donde == "borde" else (L.costura, L.costura_s)
        q = np.hypot(d - d0, np.abs(np.mod(s, cada) - cada / 2))
        b = np.sqrt(np.clip(1 - (q / radio) ** 2, 0, 1))
        L.h += .62 * radio * b
        m = suave(radio * 1.05, radio * .9, q)
        L.color *= (1 - .5 * campana(q - radio * 1.1, radio * .35))[..., None]
        L.poner(m, np.asarray(tono) * (.75 + .5 * b)[..., None], .32, .95, 0)
    return capa


def fleje(d0, d1, tono=ACERO, alto=.0022):
    """Banda de metal remachada entre dos distancias al borde."""
    def capa(L, luz):
        m = suave(d0 - .0008, d0 + .0008, L.borde) * suave(d1 + .0008, d1 - .0008, L.borde)
        L.h += alto * m
        L.color *= (1 - .55 * campana(L.borde - d1 - .0015, .0022))[..., None]
        L.poner(m, np.asarray(tono) * luz[..., None], np.clip(L.rug - .03, .2, 1), .95, 0)
    return capa


# ---------------------------------------------------------------- vendas
def venda(color=CRUDO, ancho=.052, hilo=.0045, barro=.0, hebra=CRUDO):
    """Para guardarropa.vendas: tiras tejidas que se montan una sobre otra, cada una algo distinta, deshilachadas en el borde."""
    from guardarropa import fase_de_venda

    def pintar(L):
        f = np.zeros_like(L.s)
        for i in range(len(L.islas)):
            m = L.cual == i
            f[m] = fase_de_venda(L.prenda, L.s[m], L.t[m], i)
        v = np.floor(f)
        q = f - v
        luz = _luz(L) * (1 + .22 * np.sin(v * 2.4 + 1)) * (.62 + .38 * suave(.0, .16, 1 - q)) * (.80 + .20 * suave(0, .10, q))
        L.h += trama(L, hilo, .0007) + .0012 * suave(.0, .05, q) - .0030 * suave(.90, .995, q) + .0010 * (L.ruido(60, 3, 5) - .5)
        orilla = np.maximum(campana(q - .10, .018), campana(q - .88, .018))
        L.h += .0008 * orilla
        _tono(L, 1 + 0 * luz, color, luz * (1 - .15 * orilla), .95)
        _barro(L, barro)
    return pintar


# ---------------------------------------------------------------- piezas sueltas
def correa(color=CUERO, agujeros=.0, uso=.7, semilla=60):
    """Cinto o correa: canto claro, hilván a los lados y agujeros cada tanto. La correa va a lo largo de t o de s, según cómo se armó: se fija sola."""
    base = cuero(color, uso=uso, semilla=semilla)

    def pintar(L):
        base(L)
        # fundas.cinta: t es el ancho, con el canto; s, el largo
        for i in range(len(L.islas)):
            m = L.cual == i
            if not m.any():
                continue
            t = L.t[m]
            lo, hi = np.percentile(t, 1), np.percentile(t, 99)
            y = np.zeros_like(L.t)
            y[m] = (t - lo) / max(hi - lo, 1e-6)
            d = np.minimum(y, 1 - y) * (hi - lo)
            p = puntadas(d, L.s, .0085, .010, .006, .0014) * m
            L.h -= .0012 * campana(d - .0085, .0022) * m
            L.h += .0010 * p
            L.poner(p * .7, CRUDO, .85, 0, 0)
            L.color *= (1 + .35 * campana(d - .0045, .002) * m)[..., None]
            if agujeros:
                q = np.hypot((y - .5) * (hi - lo), np.abs(np.mod(L.s, agujeros) - agujeros / 2))
                o = suave(.0036, .0026, q) * m
                L.h -= .002 * o
                L.color *= (1 - .85 * o)[..., None]
    return pintar


def madera(color=rgb(.45, .32, .20), hilo=(1, .12), semilla=70):
    """Tabla con veta a lo largo de t."""
    def pintar(L):
        v, n = L.ruido(120, 4, semilla, hilo), L.ruido(8, 3, semilla + 2)
        luz = np.clip(.55 + .75 * v + .30 * (n - .5), .3, 1.5) * (.5 + .5 * np.clip(L.ao * 1.2, 0, 1))
        L.h += .0010 * (v - .5)
        tabla = np.abs(np.mod(L.s / .085, 1) - .5) * 2
        L.h -= .0022 * suave(.93, .99, tabla)
        _tono(L, 1 + 0 * luz, color, luz * (1 - .55 * suave(.93, .99, tabla)), .86)
    return pintar


def escudo_pintado(figura=None, color_figura=rgb(.86, .79, .62), campo="reino", filete=None, tajos=9, semilla=90, orla=.055, salta=0.0):
    """La cara de un escudo: lienzo encolado sobre la tabla y pintado a pincel, con la pintura saltada, tajos y clavos en la orla.
    figura: función (x, z) -> distancia al contorno del dibujo, en metros, negativa adentro. L.s y L.t son x y z desde la punta. salta: cuánta pintura le falta de más o de menos."""
    def pintar(L):
        a, b, c = L.ruido(6, 4, semilla), L.ruido(40, 3, semilla + 3), L.ruido(120, 3, semilla + 5, (1, .10))
        d = L.borde
        L.h += trama(L, .0055, .0005) + .0010 * (c - .5)
        luz = np.clip(1 + .30 * (a - .5) + .22 * (b - .5) + .30 * (c - .5), .3, 1.5) * (.6 + .4 * np.clip(L.ao * 1.2, 0, 1))
        _tono(L, 1 + 0 * luz, campo, luz * 1.12, np.clip(.66 + .25 * (b - .5), .3, .95), gasta=.05 * a)
        if filete is not None:
            m = suave(orla - .001, orla + .001, d) * suave(orla + .013, orla + .011, d)
            L.h += .0004 * m
            _tono(L, m, filete, luz, .7)
        f = None
        if figura is not None:
            f = figura(L.s, L.t)
            f, adentro = f if isinstance(f, tuple) else (f, None)
            f = f + .0030 * (L.ruido(45, 3, semilla + 7) - .5)
            _tono(L, suave(.011, .0085, f), OSCURO, luz * .8, .72)
            _tono(L, suave(.0012, -.0012, f), color_figura, luz * (1 + .15 * (c - .5)), .64)
            if adentro is not None:
                _tono(L, suave(.0022, .0002, adentro) * suave(0, -.002, f) * .85, OSCURO, luz * .9, .72)
            L.h += .0005 * suave(.001, -.001, f)
        # pintura saltada: primero el lienzo, y en lo hondo la madera
        sal = L.ruido(17, 4, semilla + 11) + .55 * (L.ruido(70, 3, semilla + 13) - .5) + .16 * suave(.06, .01, d) - .02 + salta
        rng = np.random.default_rng(semilla)
        z0, z1 = float(L.t.min()), float(L.t.max())
        tj = np.zeros_like(L.s)
        for _ in range(tajos):
            an, la = rng.uniform(-1.2, 1.2), rng.uniform(.05, .16)
            x0, y0 = rng.uniform(-.2, .2), rng.uniform(z0 + (z1 - z0) * .3, z1 - .05)
            u, v = (L.s - x0) * np.cos(an) + (L.t - y0) * np.sin(an), -(L.s - x0) * np.sin(an) + (L.t - y0) * np.cos(an)
            w = .0034 * np.sqrt(np.clip(1 - (u / la) ** 2, 0, 1))
            tj = np.maximum(tj, suave(w + .0012, w - .0008, np.abs(v)) * (np.abs(u) < la))
        m = suave(.70, .74, sal)
        L.h -= .0007 * m
        _tono(L, m * .9, rgb(.60, .52, .38), luz, .92)
        m = np.maximum(suave(.80, .84, sal), tj)
        L.h -= .0012 * m + .0014 * tj
        _tono(L, m, rgb(.34, .23, .14), luz * (.7 + .8 * c), .9)
        b_ = .5 * suave(z0 + .26, z0, L.t + (a - .5) * .16) * (.5 + b)
        L.poner(b_, BARRO * (.7 + .7 * b)[..., None], .95, 0, L.reino * (1 - b_))
    return pintar


def _curva(ps, n=10):
    """Una línea suave que pasa por esos puntos (Catmull-Rom)."""
    p = np.asarray(ps, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    r = [.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2 + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3) for i in range(1, len(q) - 2)]
    return np.concatenate(r + [p[-1:]])


def _pincelada(x, y, puntos):
    """Distancia a un trazo de grosor que cambia: puntos (x, y, radio)."""
    c = _curva(puntos)
    d = np.full(np.shape(x), 9.0, np.float32)
    for (x0, y0, r0), (x1, y1, r1) in zip(c[:-1], c[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(x - x0 - t * dx, y - y0 - t * dy) - (r0 + (r1 - r0) * t))
    return d


def _leon(x, y):
    """León rampante a la manera del siglo XI: cuerpo de galgo, melena en mechones, garras y la cola que sube. Mira a la izquierda del que lo ve; caja de -1 a 1.
    Devuelve la distancia a la silueta y la de los trazos de adentro (ojo, melena, muslo)."""
    P = lambda *q: _pincelada(x, y, q)
    f = [P((.30, -.52, .15), (.27, -.28, .125), (.12, -.02, .115), (-.02, .20, .165), (-.10, .40, .170)),                    # del anca al pecho, con la cintura fina
         P((-.10, .42, .165), (-.16, .60, .150), (-.27, .74, .135)),                                                          # cuello
         P((-.27, .77, .140), (-.39, .785, .108), (-.51, .765, .072), (-.565, .745, .054)),                                   # cráneo y hocico
         P((-.30, .67, .070), (-.43, .615, .045), (-.525, .600, .022)),                                                        # la quijada, abierta
         P((-.19, .88, .045), (-.155, .965, .012)),                                                                            # oreja
         # manos: la alta y la baja
         P((-.12, .34, .110), (-.34, .27, .072), (-.55, .32, .054), (-.70, .45, .048)),
         P((-.04, .12, .110), (-.24, -.03, .068), (-.45, -.09, .052), (-.63, -.03, .046)),
         # patas: la de adelante levantada, la de atrás apoyada
         P((.24, -.44, .150), (.02, -.50, .105), (-.17, -.54, .066), (-.26, -.68, .046), (-.33, -.80, .044)),
         P((.33, -.54, .150), (.42, -.76, .088), (.34, -.93, .052), (.24, -1.06, .046), (.17, -1.12, .044)),
         # la cola: baja, sube en ese y termina en un penacho
         P((.38, -.42, .050), (.56, -.50, .042), (.72, -.36, .038), (.68, -.10, .036), (.55, .10, .036), (.58, .32, .040), (.74, .46, .046)),
         P((.72, .44, .060), (.84, .62, .050), (.82, .82, .008)), P((.72, .46, .050), (.70, .64, .040), (.60, .76, .006)), P((.74, .44, .045), (.92, .50, .030), (1.02, .60, .006)), P((.56, .12, .030), (.44, .17, .018), (.40, .27, .005))]
    for cx, cy, a in ((-.72, .485, 128), (-.66, -.015, 165), (-.36, -.84, 205), (.13, -1.13, 185)):                             # garras: tres dedos y el pulgar
        for g, l in ((-52, .115), (-16, .150), (20, .150), (58, .110)):
            u, v = np.cos(np.radians(a + g)), np.sin(np.radians(a + g))
            f.append(P((cx, cy, .040), (cx + l * .62 * u, cy + l * .62 * v, .030), (cx + l * u - .02 * v, cy + l * v + .02 * u, .004)))
    for i, a in enumerate(np.linspace(112, -70, 10)):                                                                           # melena: mechones que se curvan para abajo
        u, v = np.cos(np.radians(a)), np.sin(np.radians(a))
        cx, cy = -.18 + .018 * i, .72 - .055 * i
        l = .235 + .050 * (i % 2)
        f.append(P((cx, cy, .085), (cx + l * .65 * u, cy + l * .65 * v, .058), (cx + l * u + .045 * v, cy + l * v - .075, .006)))
    d = np.minimum.reduce(f)
    t = [P((-.36, .825, .018), (-.40, .834, .020), (-.44, .822, .008)), P((-.525, .785, .016), (-.545, .778, .014)),          # ojo y nariz
         P((-.24, .66, .008), (-.17, .56, .016), (-.15, .42, .008)), P((-.13, .72, .008), (-.05, .60, .016), (-.02, .45, .008)), P((-.02, .50, .007), (.05, .36, .015), (.04, .20, .007)),
         P((.17, -.38, .008), (.13, -.52, .016), (.19, -.66, .008)), P((-.02, .22, .008), (-.12, .15, .014), (-.18, .17, .006)), P((.10, .02, .006), (.16, -.12, .012), (.17, -.24, .006))]
    return d, np.minimum.reduce(t)


def leon(escala=.215, x=0.0, z=.60, alto=1.0):
    """El león rampante del dibujo original, para escudo_pintado: medio alto `escala`, centrado en (x, z)."""
    def f(s, t):
        d, e = _leon((s - x) / escala, (t - z) / escala / alto)
        return d * escala, e * escala
    return f


# ================================================================ lo que piden las otras etnias de la muestra
def placas(color=CUERO, ancho=.045, alto=.055, cordon=CREMA, metalico=False, monta=.25, capas=(), ribete=None, ancho_ribete=.022, semilla=110, barro=0.0):
    """Chapitas de cuero o de hierro en hileras que se montan, atadas con cordón: la armadura china. Van al hilo del paño: horizontales en cualquier prenda."""
    def pintar(L):
        f = L.t / alto
        fila = np.floor(f)
        v = f - fila
        u = L.s / ancho + .5 * np.mod(fila, 2)
        col = np.floor(u)
        u = u - col
        az = N.ruido(np.stack([col * 7.3, fila * 5.1], -1).astype(np.float32), 1.0, 1, semilla)
        b = np.minimum(np.minimum(u, 1 - u) * ancho, v * alto)
        L.h += .0042 * (1 - v) * (1 + monta) + .0016 * suave(0, .006, b) - .0030 * suave(.004, 0, b) + .0012 * (az - .5)
        luz = _luz(L) * (.80 + .45 * az)
        if metalico:
            acero(color, .5, .25, capas=(), semilla=semilla)(L)
            L.color *= (.72 + .5 * az)[..., None]
        elif isinstance(color, str):
            _tono(L, 1 + 0 * luz, color, luz, .55)
        else:
            _tono(L, 1 + 0 * luz, color, luz, .52 + .2 * (L.ruido(40, 3, semilla + 1) - .5))
            L.color *= (1 + .5 * suave(.008, .003, b) * suave(0, .003, b))[..., None]
        L.color *= (1 - .72 * suave(.0045, .0005, b))[..., None]
        # dos ataduras por chapa
        p = np.maximum(suave(.0030, .0018, np.abs(u - .3) * ancho), suave(.0030, .0018, np.abs(u - .7) * ancho)) * suave(.010, .008, np.abs(v - .62) * alto)
        L.h += .0022 * p
        _tono(L, p, cordon, luz, .9)
        if ribete is not None:
            k = suave(ancho_ribete + .001, ancho_ribete - .001, L.borde)
            L.h = L.h * (1 - k) + k * (.005 + trama(L, .0045, .0004))
            _tono(L, k, ribete, _luz(L), .92)
            L.metal *= 1 - k
            _hilos(L, puntadas(L.borde, L.borde_s, ancho_ribete - .004), CRUDO, luz)
        for c in capas:
            c(L, luz)
        _barro(L, barro)
    return pintar


def escamas(color=BRONCE, ancho=.036, alto=.030, metalico=True, capas=(), semilla=120):
    """Escamas redondas que se montan de arriba abajo."""
    def pintar(L):
        h, az = np.full(L.s.shape, -1.0), np.zeros_like(L.s)
        for df in (0, 1, 2):
            fila = np.floor(L.t / alto) + df
            u = L.s / ancho + .5 * np.mod(fila, 2)
            c = np.floor(u)
            x, y = (u - c - .5) * 2, L.t / alto - fila + .15                # la escama cuelga desde y = 1 y termina redonda en y = -1
            m = np.hypot(x * .98, np.minimum(y - .15, 0) / 1.1) < 1
            m = m & (y < 1.15)
            q = np.where(m, .55 - .28 * y + .25 * np.sqrt(np.clip(1 - x * x, 0, 1)), -1)
            g = q > h
            h, az = np.where(g, q, h), np.where(g, N.ruido(np.stack([c * 7.3, fila * 5.1], -1).astype(np.float32), 1.0, 1, semilla), az)
        L.h += .0052 * h
        luz = _luz(L) * (.78 + .5 * az) * np.clip(.35 + 1.0 * h, .25, 1.2)
        if metalico:
            acero(color, .3, .2, semilla=semilla)(L)
            L.color *= (np.clip(.30 + 1.05 * h, .2, 1.2) * (.75 + .5 * az))[..., None]
        else:
            _tono(L, 1 + 0 * luz, color, luz, .6)
        for c in capas:
            c(L, luz)
    return pintar


def acolchado(color=LINO, paso=.052, rombo=True, hondo=.0070, capas=(), ribete=None, barro=0.0, gasta=.2):
    """Tela rellena y pespunteada: la coraza de algodón maya, el jubón, los gambesones."""
    def pintar(L):
        lana(color, dobladillo=.0, gasta=gasta, sarga=False)(L)
        a, b = (L.s + L.t, L.s - L.t) if rombo else (L.s, L.s * 0 + .5 * paso)
        q = np.minimum(np.abs(np.mod(a / paso, 1) - .5), np.abs(np.mod(b / paso, 1) - .5)) if False else np.minimum(*(.5 - np.abs(np.mod(x / paso, 1) - .5) for x in (a, b)))
        L.h += hondo * (np.sqrt(np.clip(q * 2, 0, 1)) - .5)
        L.color *= (.62 + .38 * suave(0, .16, q))[..., None]
        L.h -= .0010 * suave(.03, .0, q) * (np.mod((L.s if not rombo else L.t) / .011, 1) < .6)
        luz = _luz(L)
        if ribete is not None:
            k = suave(.021, .019, L.borde)
            L.h = L.h * (1 - k) + k * (.004 + trama(L, .0045, .0004))
            _tono(L, k, ribete, luz, .92)
        for c in capas:
            c(L, luz)
        _barro(L, barro)
    return pintar


def pelaje(color=rgb(.62, .52, .38), largo_=.030, manchas=None, color_mancha=OSCURO, capas=(), semilla=130):
    """Piel con pelo: mechones que caen a lo largo de t. manchas: escala de las manchas (vaca, 9; leopardo, 34 con anillo=True)."""
    anillo = isinstance(manchas, tuple)

    def pintar(L):
        cor = L.ruido(12, 2, semilla) - .5
        a = N.ruido(np.stack([(L.s + .02 * cor) * 260, L.t / largo_ * 1.4 + 9 * L.ruido(60, 1, semilla + 2)], -1).astype(np.float32), 1.0, 3, semilla + 4)
        m = N.ruido(np.stack([(L.s + .03 * cor) * 55, L.t / largo_ * .9], -1).astype(np.float32), 1.0, 3, semilla + 7)
        L.h += .0046 * (m - .5) + .0022 * (a - .5)
        luz = np.clip(.45 + .75 * a + .55 * (m - .3), .2, 1.6) * (.5 + .5 * np.clip(L.ao * 1.2, 0, 1))
        _tono(L, 1 + 0 * luz, color, luz, .9)
        if manchas:
            e = manchas[0] if anillo else manchas
            n = L.ruido(e, 2, semilla + 11) + .10 * (a - .5)
            q = suave(.055, .030, np.abs(n - .62)) if anillo else suave(.53, .57, n)
            _tono(L, q, color_mancha, luz, .9)
        for c in capas:
            c(L, luz)
    return pintar


def plumas(colores=(rgb(.10, .42, .26), rgb(.13, .36, .52)), ancho=.026, alto=.060, semilla=140, capas=()):
    """Hileras de plumas que se montan, con su raquis: collares y penachos. colores: se alternan por hilera; puede haber "reino"."""
    def pintar(L):
        t = L.borde if len(L.prenda.libre) else L.t
        s = L.borde_s if len(L.prenda.libre) else L.s
        fila = np.floor(t / alto)
        v = t / alto - fila                                                # 0, la punta, contra el borde
        u = s / ancho + .5 * np.mod(fila, 2)
        c = np.floor(u)
        x = (u - c - .5) * 2
        az = N.ruido(np.stack([c * 7.3, fila * 5.1], -1).astype(np.float32), 1.0, 1, semilla)
        den = np.hypot(x, np.minimum(v - .35, 0) / .35) < .97
        barba = np.sin((v * alto + np.abs(x) * ancho * .8) * 2 * np.pi / .0032)
        L.h += np.where(den, .0030 * (1 - v) + .0014 * (1 - x * x) + .0003 * barba, -.0012) + .0010 * suave(.14, .04, np.abs(x)) * den
        luz = _luz(L) * (.7 + .6 * az) * np.where(den, 1.0 + .10 * barba, .35) * (1 - .25 * suave(.10, .03, np.abs(x))) * (.75 + .35 * suave(0, .4, v))
        for i, col in enumerate(colores):
            _tono(L, (np.mod(fila, len(colores)) == i) * 1.0, col, luz, .55)
        for k in capas:
            k(L, luz)
    return pintar


def paja(color=rgb(.70, .57, .33), hebra=.0060, aro=.022, capas=(), semilla=150):
    """Paja trenzada en aros: sombreros, sandalias, canastos."""
    def pintar(L):
        a = np.mod(L.s / hebra + .5 * np.mod(np.floor(L.t / aro), 2), 1) - .5
        b = np.mod(L.t / aro, 1) - .5
        L.h += .0014 * np.sqrt(np.clip(1 - 4 * a * a, 0, 1)) + .0022 * np.sqrt(np.clip(1 - 4 * b * b, 0, 1))
        n = L.ruido(90, 3, semilla, (1, .3))
        luz = _luz(L) * (.55 + .9 * n) * (.72 + .28 * suave(.5, .30, np.abs(b))) * (.80 + .20 * suave(.5, .3, np.abs(a)))
        _tono(L, 1 + 0 * luz, color, luz, .85)
        for c in capas:
            c(L, luz)
    return pintar


def solapa(color, x0=.0, z0=1.40, x1=.17, z1=1.06, ancho=.045, pano="adelante", signo=1):
    """El cuello cruzado de las túnicas orientales: una banda que baja del cuello al costado, y el filo de la hoja de arriba."""
    def capa(L, luz):
        m = L.en(pano)
        dx, dz = (x1 - x0) * signo, z1 - z0
        l = np.hypot(dx, dz)
        d = ((L.s - x0) * -dz + (L.t - z0) * dx) / l * signo                  # distancia a la línea, positiva del lado de afuera
        u = ((L.s - x0) * dx + (L.t - z0) * dz) / l
        k = m * suave(ancho / 2 + .001, ancho / 2 - .001, np.abs(d)) * suave(-.16, -.15, u) * suave(l + .04, l + .03, u)
        L.h += .0022 * k - .0020 * m * campana(d - ancho / 2 - .001, .0028) * suave(-.16, -.15, u)
        L.color *= (1 - .4 * m * campana(d - ancho / 2 - .002, .004) * suave(-.16, -.15, u))[..., None]
        _tono(L, k, color, luz, .92)
        _hilos(L, puntadas(np.abs(d), u, ancho / 2 - .005) * k, CRUDO, luz)
    return capa


def guarda(color, dibujo, desde=.0, ancho=.05, paso=.05, forma="greca"):
    """Franja tejida a lo largo del borde con dibujo: "greca" (escalones mayas), "zigzag" o "cuadros"."""
    def capa(L, luz):
        y, x = (L.borde - desde) / ancho, np.mod(L.borde_s / paso, 1)
        m = suave(-.02, .02, y) * suave(1.02, .98, y)
        if forma == "zigzag":
            q = suave(.10, .05, np.abs(np.abs(x - .5) * 2 - y))
        elif forma == "cuadros":
            q = ((np.floor(x * 4) + np.floor(np.clip(y, 0, .999) * 4)) % 2)
        else:
            e = np.floor(np.clip(np.abs(x - .5) * 2, 0, .999) * 4) / 4
            q = ((y > e * .8 + .1) & (y < e * .8 + .42)) * 1.0
        L.h += m * (.0010 + .0004 * q)
        _tono(L, m, color, luz, .92)
        _tono(L, m * q, dibujo, luz, .92)
    return capa


# ================================================================ pieles, plumas y cuentas (los zulúes)
ORO = rgb(.80, .58, .22)


def tiras(colores, barro=0.0, semilla=160, raiz=None, capas=()):
    """Para guardarropa.pechera_de_tiras y falda_de_tiras: cada tira es de una cosa. colores: lista de (color, qué parte de las tiras, "piel" | "pluma" | "cuero").
    raiz: (color, hasta qué altura) del borde de donde cuelgan."""
    def pintar(L):
        i, u, v, largo_ = L.prenda.lenguas(L.s, L.t, L.cual)
        v = np.clip(v, 0, 1)
        az = lambda k: N.ruido(np.stack([i * 7.31 + k * 3.7, i * 0 + 1.3 + k], -1).astype(np.float32), 1.0, 1, semilla + k)
        dado = np.mod(i * .61803 + .13 * semilla, 1)                       # parejo: que las de un color no queden todas juntas
        ancho = .042
        a = N.ruido(np.stack([u * ancho * 150 + i * 5.7, v * largo_ * 24], -1).astype(np.float32), 1.0, 3, semilla + 4)            # mechones
        b = N.ruido(np.stack([u * ancho * 430 + i * 5.7, v * largo_ * 34 + a], -1).astype(np.float32), 1.0, 2, semilla + 7)        # pelos
        m1 = np.abs(u)
        base = _luz(L, 1, semilla) * (.66 + .46 * az(1)) * (1 - .54 * suave(.58, 1.0, m1)) * (.72 + .28 * suave(.0, .12, v))
        L.h += .0055 * np.sqrt(np.clip(1 - m1 ** 2, 0, 1)) - .0040 * suave(.90, 1.0, m1)
        desde = 0.0
        for color, parte, clase in colores:
            m = ((dado >= desde) & (dado < desde + parte)) * 1.0
            desde += parte
            if clase == "pluma":                                           # raquis claro, barbas en espiga, y alguna abierta
                barba = np.sin((v * largo_ * 1.0 + m1 * ancho * .55) * 2 * np.pi / .0075)
                raq = suave(.12, .04, m1)
                abre = suave(.80, .90, N.ruido(np.stack([v * largo_ * 40 + i * 9.1, np.sign(u) * 3.0], -1).astype(np.float32), 1.0, 2, semilla + 9)) * suave(.25, .6, m1)
                luz = base * (1 + .14 * barba) * (1 - .55 * abre) * (.80 + .40 * v) * (.62 + .76 * a)
                L.h += m * (.0006 * barba + .0016 * raq - .0014 * abre)
                _tono(L, m, color, luz, .58)
                L.color *= (1 + .55 * raq * m * (not isinstance(color, str)))[..., None]
            elif clase == "cuero":
                luz = base * (1 + .30 * (b - .5))
                _tono(L, m, color, luz, .62)
            else:
                luz = base * (.24 + .92 * a + .62 * b)
                L.h += m * (.0042 * (a - .5) + .0016 * (b - .5))
                _tono(L, m, color, luz * (1.06 - .22 * v), .86)
        if raiz:
            y = v * largo_
            k = suave(raiz[1] + .002, raiz[1] - .002, y)
            tor = np.sin(2 * np.pi * (L.s / .016 + y / .02))
            L.h += k * (.0030 + .0010 * tor)
            _tono(L, k, raiz[0], _luz(L) * (1 + .22 * tor), .75)
        for c in capas:
            c(L, base)
        _barro(L, barro, .6)
    return pintar


def cuero_de_vaca(claro=rgb(.80, .70, .52), mancha=rgb(.27, .17, .10), cuanto=.56, escala=5.2, tajos=None, orilla=.030, semilla=170, pelo_=1.0, capas=()):
    """El cuero de buey con su pelo corto y sus manchas. tajos: (separación, medio ancho, alto, cada cuánto, z de abajo, z de arriba): las dos hileras de lonjas negras del escudo."""
    def pintar(L):
        a, b = L.ruido(150, 3, semilla, (1, .16)), L.ruido(420, 2, semilla + 3, (1, .20))
        n = L.ruido(escala, 3, semilla + 5) + .10 * (a - .5) + .05 * (b - .5)
        L.h += pelo_ * (.0016 * (a - .5) + .0010 * (b - .5)) + .0020 * (L.ruido(9, 2, semilla + 6) - .5)
        luz = np.clip(1 + .42 * (a - .5) + .26 * (b - .5) + .26 * (L.ruido(8, 3, semilla + 8) - .5), .4, 1.5) * (.55 + .45 * np.clip(L.ao * 1.2, 0, 1))
        _tono(L, 1 + 0 * luz, claro, luz, .80)
        m = suave(cuanto - .012, cuanto + .020, n)
        _tono(L, m, mancha, luz, .78)
        o = suave(orilla + .012, orilla - .004, L.borde + .012 * (a - .5))      # el canto, más oscuro y engrasado
        L.color *= (1 - .34 * o)[..., None]
        if tajos:
            sep, an, al, cada, z0, z1 = tajos
            x = np.abs(np.abs(L.s) - sep)
            f = (L.t - z0) / cada
            i = np.clip(np.round(f), 0, round((z1 - z0) / cada))
            tor = .10 * np.sin(i * 2.4 + np.sign(L.s))                         # cortados a mano: cada uno algo torcido
            d = np.maximum(x - an * (1 + .10 * np.sin(i * 3.1)), np.abs(L.t - z0 - i * cada - tor * (np.abs(L.s) - sep)) - al)
            t = suave(.0015, -.0015, d)
            L.h += .0026 * suave(.002, -.003, d) - .0022 * campana(d - .001, .0026)      # la lonja pasa por encima del cuero
            L.color *= (1 - .45 * campana(d - .002, .005))[..., None]
            _tono(L, t, rgb(.055, .046, .040), luz * (1 + .5 * (L.ruido(60, 2, semilla + 12) - .5)), .82)
        for c in capas:
            c(L, luz)
    return pintar


def soga(color=rgb(.105, .090, .080), aro=.0185, vuelta=.034, brillo=.60, semilla=180, capas=()):
    """Cordones torcidos y engrasados, enrollados uno sobre otro a lo largo de s: el gorro de la lámina."""
    def pintar(L):
        f = L.t / aro
        i = np.floor(f)
        y = (f - i) * 2 - 1
        tor = np.sin(2 * np.pi * (L.s / vuelta + y * .30 + i * .37))
        n = L.ruido(260, 2, semilla, (.35, 1))
        L.h += .0042 * np.sqrt(np.clip(1 - y * y, 0, 1)) + .0012 * tor * (1 - y * y) + .0006 * (n - .5)
        luz = _luz(L) * (.50 + .50 * np.sqrt(np.clip(1 - y * y, 0, 1))) * (1 + .12 * tor) * (.80 + .40 * n)
        _tono(L, 1 + 0 * luz, color, luz * 1.15, brillo)
        for c in capas:
            c(L, luz)
    return pintar


def cuentas(colores=(rgb(.86, .83, .76), rgb(.62, .10, .08), rgb(.08, .07, .07)), paso=.0088, dibujo=None, semilla=190):
    """Cuentas enhebradas, en hileras. dibujo: función (columna, fila) -> qué color; si no, rombos."""
    def pintar(L):
        f = L.t / paso
        i = np.floor(f)
        c = L.s / paso + .5 * np.mod(i, 2)
        j = np.floor(c)
        x, y = (c - j) * 2 - 1, (f - i) * 2 - 1
        r = np.hypot(x, y * 1.05)
        b = np.sqrt(np.clip(1 - r * r, 0, 1))
        k = dibujo(j, i) if dibujo else (np.abs(np.mod(j, 8) - 4) + np.abs(np.mod(i, 6) - 3) < 2.5) * 1 + (np.abs(np.mod(j + 4, 8) - 4) + np.abs(np.mod(i, 6) - 3) < 1.5) * 2
        L.h += .0036 * b
        az = N.ruido(np.stack([j * 7.3, i * 5.1], -1).astype(np.float32), 1.0, 1, semilla)
        luz = _luz(L) * (.34 + .72 * b) * (.82 + .36 * az)
        for q, col in enumerate(colores):
            _tono(L, (np.mod(k, len(colores)) == q) * 1.0, col, luz, .34)
    return pintar


def fruncido(paso=.020, hondo=.0040):
    """Capa: surcos a lo ancho, parejos pero no derechos, como la falda de cuero sobado y trenzado de la lámina."""
    def capa(L, luz):
        o = L.t / paso + .55 * (L.ruido(16, 2, 201) - .5) * 2 + .10 * np.sin(L.s * 60)
        r = np.abs(np.mod(o, 1) - .5) * 2
        L.h += hondo * (r - .5)
        L.color *= (.58 + .56 * r)[..., None]
    return capa


def hierro_pardo(tono=rgb(.30, .285, .26), semilla=80):
    """Hierro de fragua casero, oscuro y engrasado: mitad metal, para que no devuelva el cielo."""
    base = acero(tono, .5, .35, .44, (), semilla)

    def pintar(L):
        base(L)
        filo = suave(.45, 1.0, np.clip(L.hueco.fino, 0, 1))
        L.color *= (1 + .5 * filo)[..., None]
        L.metal = np.minimum(L.metal, .42)
        L.rug = np.maximum(L.rug, .36)
    return pintar


def orla_de_piel(ancho=.032, color=rgb(.78, .68, .50), semilla=210):
    """Capa: el borde de una prenda de cuero, dado vuelta y con el pelo para afuera."""
    def capa(L, luz):
        a = N.ruido(np.stack([L.borde_s * 260, L.borde * 34], -1).astype(np.float32), 1.0, 3, semilla)
        b = L.ruido(40, 2, semilla + 3)
        m = suave(ancho * (.80 + .55 * a) + .002, ancho * (.80 + .55 * a) - .002, L.borde)
        L.h += m * (.0050 + .0050 * (a - .5))
        L.color *= (1 - .40 * campana(L.borde - ancho * 1.12, .006))[..., None]
        _tono(L, m, color, luz * (.45 + .70 * a + .30 * b), .92)
    return capa


def debajo_de(prendas, radio=.007, color=ORO):
    """Capa: pinta del color de un collar lo que tiene justo debajo. A la cámara de juego un cordón de medio centímetro no tiene con qué dibujarse, y así igual se lo ve.
    prendas: una lista que se llena después, con los collares ya apoyados (guardarropa.collar)."""
    def capa(L, luz):
        for p in prendas:
            e = p.eje
            m = suave(radio * 1.35, radio * .85, _al_camino(L.p, e))
            L.poner(m, np.asarray(color) * np.clip(luz, .55, 1.1)[..., None], .36, .85, 0)
    return capa


def _al_camino(P, e):
    """Distancia de cada punto a una línea cerrada."""
    r = np.full(P.shape[:-1], 9.0, np.float32)
    cerca = np.linalg.norm(P - e.mean(0), axis=-1) < np.linalg.norm(e - e.mean(0), axis=1).max() + .03
    q = P[cerca].astype(np.float32)
    v = np.full(len(q), 9.0, np.float32)
    for a, b in zip(e, np.roll(e, -1, 0)):
        d = (b - a).astype(np.float32)
        t = np.clip(((q - a) @ d) / max(float(d @ d), 1e-12), 0, 1)
        v = np.minimum(v, np.linalg.norm(q - a - t[:, None] * d, axis=1))
    r[cerca] = v
    return r


# ================================================================ lo que pidieron los chinos y los mayas
ORO, HUESO, JADE = rgb(.80, .57, .24), rgb(.86, .82, .72), rgb(.20, .50, .38)


def _alto(L, eje=1):
    """De 0 (abajo) a 1 (arriba) en cada paño por separado, medido en el molde: varias piezas unidas no miden lo mismo, y en el margen de la textura hay valores mezclados. eje=0, a lo ancho."""
    v, y = (L.s, L.t)[eje], np.zeros_like(L.t)
    for i in range(len(L.islas)):
        m = L.cual == i
        q = L.prenda.st[L.prenda.isla == i, eje]
        if m.any() and len(q):
            y[m] = np.clip((v[m] - q.min()) / max(np.ptp(q), 1e-6), 0, 1)
    return y


def laminas(cuero_=rgb(.27, .165, .10), bronce=rgb(.64, .475, .265), ancho=.050, alto=.062, junta=.0040, brillo=.44, cordon=rgb(.20, .12, .07), ribete=rgb(.17, .11, .07), ancho_ribete=.013, capas=(), semilla=160, barro=0.0):
    """La coraza china de la lámina: chapas cuadradas, en columnas derechas, de cuero laqueado y bronce, abombadas y atadas con tiento; las junturas, oscuras.
    brillo: cuánto de metal (con más de .45 devuelve el cielo). A la cámara de juego un píxel son 29 mm: más chicas no se leen como cuadros."""
    def pintar(L):
        u, v = L.s / ancho, L.t / alto
        col, fila = np.floor(u), np.floor(v)
        u, v = u - col, v - fila
        az = N.ruido(np.stack([col * 7.3 + L.cual * 3.1, fila * 5.1], -1).astype(np.float32), 1.0, 1, semilla)
        a, b, c = L.ruido(9, 4, semilla + 2), L.ruido(70, 3, semilla + 4), L.ruido(240, 2, semilla + 6)
        d = np.minimum(np.minimum(u, 1 - u) * ancho, np.minimum(v, 1 - v) * alto) - junta / 2
        x, y = 2 * u - 1, 2 * v - 1
        combo = np.clip(1 - np.abs(x) ** 2.6, 0, 1) * np.clip(1 - np.abs(y) ** 2.6, 0, 1)
        chapa = suave(0, .0016, d)
        L.h += chapa * (.0034 * combo + .0026 * (1 - v) + .0008 * (az - .5)) - .0030 * (1 - chapa) + .0005 * (c - .5)
        # cada chapa entre el cuero y el bronce; lo que sobresale, gastado y claro
        k = np.clip(.46 + 1.35 * (az - .5) + .55 * (a - .5) + .85 * (combo - .55) + .25 * L.hueco.ancho, 0, 1)
        luz = np.clip((.66 + .52 * combo) * (1 + .30 * (b - .5) + .16 * (c - .5) + .35 * (a - .5)), .3, 1.5) * (.50 + .50 * np.clip(L.ao * 1.2, 0, 1))
        base = np.asarray(cuero_) * (1 - k[..., None]) + np.asarray(bronce) * k[..., None]
        filo = suave(.0040, .0008, d) * chapa * (.4 + .6 * b)
        L.poner(1 + 0 * luz, base * (luz * (1 + .45 * filo))[..., None], np.clip(.47 - .15 * k + .18 * (b - .5) - .08 * filo, .26, .9), brillo * (.60 + .40 * k), 0)
        L.poner(1 - chapa, rgb(.075, .052, .038) * luz[..., None], .9, 0, 0)
        # el tiento: dos puntadas que cruzan cada juntura de arriba
        p = np.maximum(suave(.0032, .0018, np.abs(u - .32) * ancho), suave(.0032, .0018, np.abs(u - .68) * ancho)) * suave(.0095, .0075, np.minimum(v, 1 - v) * alto)
        L.h += .0022 * p
        L.poner(p * .9, np.asarray(cordon) * luz[..., None] * 1.3, .85, 0, 0)
        if ribete is not None:
            r = suave(ancho_ribete + .001, ancho_ribete - .001, L.borde)
            L.h = L.h * (1 - r) + r * (.0050 + .0007 * (b - .5))
            _tono(L, r, ribete, _luz(L) * (1 + .4 * suave(.004, .001, L.borde)), .68)
            _hilos(L, puntadas(L.borde, L.borde_s, ancho_ribete - .003), CRUDO, luz)
        for q in capas:
            q(L, luz)
        _barro(L, barro)
    return pintar


def pano_doblado(color=HUESO, pliegue=.020, hondo=.0030, a_lo_largo="t", capas=(), barro=0.0, semilla=170, gasta=.22, hilo=.0050):
    """Lienzo enrollado o plegado: bufandas, fajas, la vuelta de una bota. Los pliegues corren a lo largo de t (un rollo), de s (una faja) o del borde (un cuello), y se juntan y se abren."""
    base = lana(color, dobladillo=0, hilo=hilo, sarga=False, gasta=gasta, semilla=semilla)

    def pintar(L):
        L.costura = L.costura * 0 + .2                                    # sin costura a la vista
        base(L)
        a, b = {"t": (L.s, L.t), "s": (L.t, L.s), "borde": (L.borde, L.borde_s)}[a_lo_largo]
        w = (N.ruido(np.stack([a * 9 + L.cual * 3.7, b * 5], -1).astype(np.float32), 1.0, 3, semilla + 1) if a_lo_largo != "borde" else L.ruido3(6, 3, semilla + 1)) - .5
        f = np.abs(np.sin(np.pi * (a / pliegue + 2.2 * w + L.cual * .37 * (a_lo_largo != "borde"))))
        g = np.abs(np.sin(np.pi * (a / (pliegue * .43) + 3.4 * w)))
        L.h += hondo * (f ** .7 - .6) + hondo * .25 * g
        L.color *= np.clip(.70 + .36 * f ** .8 + .06 * g, .5, 1.15)[..., None]
        for c in capas:
            c(L, np.clip(.7 + .4 * f, 0, 1.2))
        _barro(L, barro)
    return pintar


def bota_de_lienzo(color=HUESO, suela=.017, correa_=rgb(.30, .19, .11), barro=.17, semilla=176):
    """La bota blanca de la lámina: lienzo grueso acolchado a lo largo de la pierna, arrugado en el tobillo, suela de cuero y las tiras de la sandalia por encima."""
    base = lana(color, dobladillo=0, hilo=.0058, semilla=semilla)

    def pintar(L):
        L.costura = L.costura * 0 + .2
        base(L)
        x, y, z = L.p[..., 0], L.p[..., 1], L.p[..., 2]
        luz = _luz(L)
        w = L.ruido(11, 3, semilla + 1) - .5
        ar = np.abs(np.sin(np.pi * (z / .026 + 2.4 * w))) * suave(.23, .13, z) * suave(.06, .10, z)
        fl = np.abs(np.sin(np.pi * (z / .070 + 3 * w))) * suave(.15, .22, z)
        L.h += .0042 * ar + .0022 * fl
        L.color *= np.clip(1 - .30 * (suave(.4, 0, ar) * suave(.23, .13, z) * suave(.06, .10, z)) - .12 * suave(.35, 0, fl) * suave(.15, .22, z), .4, 1)[..., None]
        # las tiras: una cruza el empeine, la otra abraza el talón y sube al tobillo
        t1 = np.abs((y + .075) * .80 + (z - .055) * .60)
        t2 = np.abs((y + .010) * .45 - (z - .070) * .89)
        d = np.where(z < .115, np.minimum(np.where(y < -.02, t1, 1), np.where(y < .10, t2, 1)), 1)
        m = suave(.0085, .0070, d) * (z > suela)
        L.h += .0036 * m
        L.color *= (1 - .45 * campana(d - .0095, .003) * (z > suela))[..., None]
        L.poner(m, np.asarray(correa_) * luz[..., None], .6, 0, 0)
        L.poner(suave(suela + .001, suela - .001, z), rgb(.20, .135, .09) * luz[..., None], .8, 0, 0)
        _barro(L, barro, .75)
    return pintar


def bordado(fondo=rgb(.42, .085, .065), hilo_=rgb(.80, .62, .30), marco=.012, bloque=.105, oscuro=rgb(.16, .05, .04), segundo=rgb(.20, .45, .34), semilla=180, barro=0.0):
    """El paño bordado que cuelga adelante de los mayas: marco doble y, uno abajo del otro, cartuchos con un glifo (la voluta, la cara del dios, la greca). Van al hilo del paño, centrados en s = 0."""
    base = lana(fondo, dobladillo=0, sarga=False, hilo=.0046, semilla=semilla)

    def pintar(L):
        base(L)
        luz = _luz(L)
        d = L.borde
        m = np.maximum(suave(marco * .16, marco * .24, d) * suave(marco * .72, marco * .64, d), suave(marco * 1.05, marco * 1.12, d) * suave(marco * 1.36, marco * 1.28, d))
        an = float(np.abs(L.s).max()) - marco * 1.7
        x = L.s / max(an, .01)
        q = (L.t - float(L.t.min()) - marco * 1.8) / bloque
        i = np.floor(q)
        y = (q - i) * 2 - 1
        e = bloque / 2 / max(an, .01)                                         # alto contra ancho de un cartucho
        Y = y * e
        r = np.maximum(np.abs(x), np.abs(y) * 1.0)
        aro = suave(.055, .03, np.abs((np.abs(x) ** 5 + np.abs(y) ** 5) ** .2 - .86))
        # tres glifos distintos
        vo = np.hypot(x + .10, Y - .05)
        an_ = np.arctan2(Y - .05, x + .10)
        voluta = suave(.085, .05, np.abs(((vo * 3.1 - an_ / (2 * np.pi)) % 1) - .5) * .62) * (vo < .56) * (vo > .05)
        cara = np.maximum.reduce([suave(.05, .02, np.abs(np.hypot((np.abs(x) - .30) / 1.0, (Y - .18)) - .16)), suave(.03, 0, np.maximum(np.abs(np.abs(x) - .30) - .045, np.abs(Y - .16) - .05)),
                                  suave(.03, 0, np.maximum(np.abs(x) - .07 - .10 * suave(.15, -.15, Y), np.abs(Y) - .17)), suave(.03, 0, np.maximum(np.abs(x) - .46, np.abs(Y + .33) - .06)) * (np.abs(np.mod(x * 5, 1) - .5) < .36)])
        g = np.floor(np.clip(np.abs(x) * 5, 0, 4.99)) / 5
        greca = ((Y > g * .9 - .52) & (Y < g * .9 - .24)) * 1.0 + ((Y > g * -.9 + .28) & (Y < g * -.9 + .56) & (np.abs(x) < .5)) * 1.0
        cual = np.mod(i, 3)
        dib = np.where(cual == 0, voluta, np.where(cual == 1, cara, np.clip(greca, 0, 1))) * (r < .80)
        dentro = (d > marco * 1.5) & (q > 0) & (i < np.floor((float(L.t.max()) - float(L.t.min()) - marco * 3) / bloque + .15))
        dib = np.maximum(dib * dentro, aro * dentro)
        L.poner(suave(.9, .8, r) * dentro * .55, np.asarray(oscuro) * luz[..., None], .95, 0, 0)
        L.poner(suave(.03, .0, np.abs(r - .70)) * dentro * .8, np.asarray(segundo) * luz[..., None], .9, 0, 0)
        m = np.maximum(m, dib)
        pun = .82 + .30 * np.abs(np.sin(2 * np.pi * (L.s + L.t) / .0052))              # punto de relleno, al sesgo
        L.h += .0016 * m + .0003 * m * pun
        L.poner(m, np.asarray(hilo_) * (luz * pun)[..., None], .62, 0, 0)
        _barro(L, barro)
    return pintar


def guarda_maya(fondo=HUESO, dibujo="reino", filete=rgb(.30, .20, .12), paso=.052, hilo_=.0046, semilla=186, canto=.13, metal=rgb(.62, .40, .13)):
    """La vincha: grecas en escalera entre dos filetes, y arriba y abajo un canto de metal (qué parte del alto es cada uno; 0, sin él). t va a lo alto."""
    base = lana(fondo, dobladillo=0, sarga=False, hilo=hilo_, semilla=semilla)

    def pintar(L):
        base(L)
        luz = _luz(L)
        Y = _alto(L)
        y = (Y - canto) / (1 - 2 * canto)
        x = np.mod(L.s / paso, 1)
        e = np.floor(np.clip(np.abs(x - .5) * 2, 0, .999) * 4) / 4
        g = ((y > .20 + e * .42) & (y < .42 + e * .42)) * 1.0
        g = np.maximum(g, ((np.abs(np.mod(x + .5, 1) - .5) < .085) & (y > .20) & (y < .36)) * 1.0)
        f = np.maximum(suave(.035, .02, np.abs(y - .13)), suave(.035, .02, np.abs(y - .90)))
        L.h += .0014 * g + .0010 * f
        _tono(L, g, dibujo, luz * 1.08, .9)
        _tono(L, f, filete, luz, .9)
        if canto:
            m = suave(canto + .012, canto - .012, np.minimum(Y, 1 - Y))
            tor = np.sin(2 * np.pi * (L.s / .012 + Y * 6))
            L.h += .0010 * m * tor
            _tono(L, m, metal, np.clip(1 + .20 * tor + .25 * (L.ruido(60, 3, semilla + 4) - .5), .3, 1.4), .36, .16)
    return pintar


def plumon(color="reino", punta=HUESO, raya=.16, semilla=190, raiz=.55, n=0, canto=None):
    """Las plumas de guardarropa.fleco y hojas: una por diente, con su raquis claro, las barbas y la punta. t sube: la punta es el borde de abajo.
    raya: qué parte es la punta de otro color; raiz: cuánto se oscurece contra el borde del que cuelgan. n: cuántos dientes hay en la vuelta. canto: color del cordón de donde nacen."""
    def pintar(L):
        y = _alto(L)
        x = (np.mod(_alto(L, 0) * n - .5, 1) - .5) * 2 if n else np.zeros_like(L.s)      # de -1 a 1 en cada diente
        ax = np.abs(x)
        barba = np.sin(2 * np.pi * (y * 9 + ax * 1.6))
        filo = suave(.80, .98, ax) * suave(.85, .55, y)                         # entre pluma y pluma, sombra
        luz = _luz(L) * (1 + .03 * barba) * (1 - .62 * filo) * (1.10 - raiz * suave(.45, 1.0, y))
        L.h += .0001 * barba + .0022 * (1 - ax ** 2) + .0010 * suave(.16, .05, ax) - .0020 * filo
        _tono(L, 1 + 0 * luz, color, luz, .60)
        _tono(L, suave(raya * 1.25, raya * .75, y + .06 * ax ** 2) * .80, punta, luz, .65)
        _tono(L, suave(.13, .06, ax) * suave(.92, .75, y) * .35, punta, luz, .6)
        if canto is not None:
            m = suave(.86, .90, y)
            L.h += .0022 * m
            _tono(L, m, canto, _luz(L) * (.8 + .4 * np.abs(np.sin(np.pi * L.s / .009))), .45, .5)
    return pintar


def oro(tono=ORO, abolla=.25, rug=.27, semilla=196, metal=.44):
    """Bronce dorado, batido: a medias de metal, que si no devuelve el cielo y se ve celeste."""
    base = acero(tono, abolla, .10, rug, (), semilla)

    def pintar(L):
        base(L)
        L.metal = (L.metal * metal).astype(np.float32)
        s = np.clip(-L.hueco.medio, 0, 1) * .5 + .35 * suave(.55, .2, L.ao)
        L.color = L.color * (1 - np.clip(s, 0, .7))[..., None]
    return pintar


def greba(tono=ORO, semilla=200):
    """Bronce dorado repujado: el filo de la canilla, dos cordones arriba y abajo, y escamas entre medio."""
    base = oro(tono, .20, .29, semilla, .36)

    def pintar(L):
        base(L)
        y = _alto(L)
        x = L.s / .052                                                     # s = 0, adelante o atrás, según de qué lado se cerró: por eso el dibujo se repite
        u = x - np.round(x)
        fila = y * 7
        e = np.hypot(u * 2.1, (fila - np.floor(fila)) - .95)
        r = suave(.10, .04, np.abs(e - .80)) * suave(.14, .18, y) * suave(.86, .82, y)
        c = np.maximum.reduce([suave(.012, .006, np.abs(y - z)) for z in (.095, .125, .885, .915)])
        L.h += .0022 * r + .0030 * c
        L.color *= (1 + .30 * np.maximum(r, c) - .32 * suave(.16, .08, np.abs(e - .62)) * suave(.14, .18, y) * suave(.86, .82, y))[..., None]
    return pintar


def hierro_gris(tono=rgb(.56, .56, .55), abolla=.8, rug=.40, semilla=204, metal=.45):
    """Hierro pulido a medias, gris y no espejo: el casco chino del ícono."""
    base = acero(tono, abolla, .12, rug, (), semilla)

    def pintar(L):
        base(L)
        L.metal = (L.metal * metal).astype(np.float32)
    return pintar


def corteza(color=rgb(.27, .165, .095), semilla=210, hilo=.16):
    """Madera sin tablas, con la veta honda y el lomo gastado: el garrote, un palo. t o s a lo largo da lo mismo: la veta sigue el lado más largo."""
    def pintar(L):
        largo = np.ptp(L.t) > np.ptp(L.s)
        v = L.ruido(95, 4, semilla, (1, hilo) if largo else (hilo, 1))
        n, f = L.ruido(9, 3, semilla + 3), L.ruido(190, 2, semilla + 5, (1, .3) if largo else (.3, 1))
        g = suave(.42, .30, v)
        L.h += .0036 * (v - .5) - .0016 * g + .0005 * (f - .5)
        luz = np.clip(.50 + .85 * v + .35 * (n - .5) + .18 * (f - .5), .22, 1.5) * (.5 + .5 * np.clip(L.ao * 1.2, 0, 1)) * (1 - .45 * g)
        _tono(L, 1 + 0 * luz, color, luz, np.clip(.70 + .2 * (v - .5), .3, 1))
    return pintar


def pedernal(color=HUESO, semilla=216):
    """Púas de hueso o de pedernal claro: la base, sucia de brea."""
    def pintar(L):
        a, b = L.ruido(60, 3, semilla), L.ruido(16, 2, semilla + 2)
        y = _alto(L)
        luz = np.clip(.78 + .35 * (a - .5) + .25 * (b - .5) + .16 * y, .3, 1.2)
        L.h += .0010 * (a - .5)
        _tono(L, 1 + 0 * luz, color, luz, .45)
        L.poner(suave(.26, .10, y + (a - .5) * .2) * .85, rgb(.20, .13, .085) * luz[..., None], .7, 0, 0)
    return pintar


def zapato_de_pano(color=rgb(.115, .115, .135), suela=rgb(.74, .70, .60), alto=.018, barro=.07, semilla=220):
    """El zapato chino: paño negro y suela blanca de lienzo cosido en capas."""
    base = lana(color, dobladillo=.010, semilla=semilla)

    def pintar(L):
        base(L)
        z = L.p[..., 2]
        m = suave(alto + .001, alto - .001, z)
        L.h += .0020 * m + .0010 * m * np.sin(2 * np.pi * z / .005)
        L.poner(m, np.asarray(suela) * (_luz(L) * (.85 + .15 * np.sin(2 * np.pi * z / .005)))[..., None], .9, 0, 0)
        _barro(L, barro)
    return pintar


# ---------------------------------------------------------------- el caballero de la lámina normanda
def solo_abajo(capa, z=1.0):
    """La misma capa, sólo en los bordes que están por debajo de esa altura del molde: el ruedo sí, la sisa y el escote no."""
    def pintar(L, luz):
        b = L.borde
        L.borde = np.where(L.t < z, b, 9.0).astype(np.float32)
        capa(L, luz)
        L.borde = b
    return pintar


# ================================================================ los persas y los mogoles
def estera(color=rgb(.62, .52, .35), paso=.026, hebras=4, capas=(), barro=0.0, tinte=0.0, arruga=0.0, dobladillo=0.0, semilla=250):
    """La tela de la lámina persa: tejida en cuadros, unos con los hilos a lo largo y otros a lo ancho, como una estera. paso: el lado de cada cuadro."""
    def pintar(L):
        luz = _luz(L, 1, semilla)
        if arruga:
            h, k = arrugas(L, arruga)
            luz = np.clip(luz * (1 + .30 * k), .16, 1.6)
        u, v = L.s / paso + .10 * (L.ruido(9, 2, semilla + 4) - .5), L.t / (paso * .72) + .10 * (L.ruido(9, 2, semilla + 5) - .5)
        fu, fv = np.mod(u, 1) - .5, np.mod(v, 1) - .5
        acostado = np.mod(np.floor(u) + np.floor(v), 2) < 1
        a, b = np.where(acostado, fu, fv), np.where(acostado, fv, fu)                    # a lo largo del hilo y a lo ancho
        lomo = np.sqrt(np.clip(1 - (1.9 * a) ** 2, 0, 1))
        hilo = np.abs(np.sin(np.pi * (b + .5) * hebras)) ** .6
        t = lomo * (.62 + .38 * hilo)
        L.h += .0022 * t + (h if arruga else 0)
        tono = N.ruido(np.stack([np.floor(u) * .73, np.floor(v) * .73], -1).astype(np.float32), 1.0, 1, semilla + 7) - .5
        _tono(L, 1 + 0 * luz, color, luz * (.62 + .50 * t + .26 * tono), .92, 0, tinte)
        for c in capas:
            c(L, luz)
        _costuras(L, CRUDO, luz, dobladillo, False)
        _barro(L, barro)
    return pintar


def laberinto(color=rgb(.045, .042, .045), dibujo=rgb(.62, .56, .43), desde=0.0, ancho=.056, donde="borde"):
    """Capa: la orilla negra con el laberinto claro de la lámina persa. donde="cinta": a lo largo de una banda entera (guardarropa.banda), y no de un borde."""
    def capa(L, luz):
        if donde == "cinta":
            y, x = _alto(L), L.s / ancho
        else:
            y, x = (L.borde - desde) / ancho, L.borde_s / ancho
        m = suave(-.02, .01, y) * suave(1.02, .99, y)
        u, d = np.mod(x, 1), np.full(x.shape, 9.0)                          # un solo trazo claro que se enrosca, y el filete de cada lado
        P = ((0, .22), (0, .78), (.80, .78), (.80, .36), (.30, .36), (.30, .58), (.56, .58))
        for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
            d = np.minimum(d, np.maximum(np.maximum(min(x0, x1) - u, u - max(x0, x1)), np.maximum(min(y0, y1) - y, y - max(y0, y1))))
        d = np.minimum(np.minimum(d, np.abs(y - .22)), np.minimum(np.maximum(1 - u, np.abs(y - .50) - .28), np.abs(y - .07)))
        q = suave(.062, .040, d)
        h = .5 + .5 * np.sin(2 * np.pi * L.s / .0045)
        L.h += m * (.0012 + .0007 * q + .0002 * h)
        _tono(L, m, color, .55 + .5 * luz, .90)
        _tono(L, m * q, dibujo, luz * (.88 + .12 * h), .90)
    return capa


def al_sesgo(pincel, p):
    """Un pincel de pliegues, corrido como los de guardarropa.turbante_plegado (p): suben de la frente a los costados, y no a la redonda."""
    def pintar(L):
        t = L.t
        L.t = (t + p.corre(L.s, t)).astype(t.dtype)
        pincel(L)
        L.t = t
    return pintar


def lista(color, d0, d1):
    """Capa: una raya a lo largo de una cinta o de un paño, entre dos partes de su ancho (0 a 1): el chal de los campesinos."""
    def capa(L, luz):
        y = _alto(L)
        _tono(L, suave(d0 - .01, d0 + .01, y) * suave(d1 + .01, d1 - .01, y), color, luz, .92)
    return capa


def cuero_labrado(color="reino", metal=ORO, paso=.075, semilla=254):
    """La aljaba: cuero teñido con rombos repujados y un clavo dorado en cada uno."""
    base = cuero(color, uso=.30, arruga=.3, semilla=semilla)

    def pintar(L):
        base(L)
        u, v = np.mod(L.s / paso + L.t / paso, 1) - .5, np.mod(L.s / paso - L.t / paso, 1) - .5
        r = np.minimum(np.abs(np.abs(u) - .5), np.abs(np.abs(v) - .5)) * paso * .7
        surco, clavo = suave(.0034, .0012, r), suave(.0085, .0065, np.hypot(u, v) * paso * .72)
        L.h += -.0014 * surco + .0024 * clavo
        L.color *= (1 - .55 * surco)[..., None]
        L.poner(clavo, metal, .34, .5, L.reino * (1 - clavo))
    return pintar


def armadura(tono=rgb(.69, .67, .63), laminas=0.0, costado=False, metal=.70, rug=.23, semilla=230, oxido=.10, abolla=.22):
    """Acero pulido, a medias metal (del todo, devuelve el cielo y se ve celeste): yelmo, brazales, grebas y escarpes. Con el brillo del lomo y la sombra de los costados ya puestos,
    que sin eso parecía yeso. laminas: cada cuánto se monta una sobre otra. costado: la juntura con sus dos hebillas, para un canon que cierra atrás. abolla: golpes de martillo; en una chapa grande y lisa hacen falta, o refleja un solo pedazo de cielo."""
    base = acero(tono, abolla, oxido, rug, (), semilla)

    def pintar(L):
        base(L)
        L.metal = (L.metal * metal).astype(np.float32)
        lomo = .80 * np.abs(L.n[..., 1]) + .60 * L.n[..., 2]                     # adelante y atrás brillan; los costados, no
        s = np.clip(-L.hueco.medio, 0, 1) * .5 + .55 * suave(.7, .2, L.ao)
        L.color = L.color * ((.50 + .70 * suave(-.20, .98, lomo) ** 1.3) * (1 - np.clip(s, 0, .75)))[..., None]
        if laminas:
            f = np.mod(L.t / laminas, 1)
            L.h += .0030 * suave(0, .10, f) * (1 - .55 * f)
            L.color *= (1 - .60 * suave(.14, .02, f) + .16 * suave(.10, .2, f) * suave(.38, .2, f))[..., None]
        if costado:
            d = np.abs(np.abs(L.s) - np.abs(L.s).max() * .52)
            m, y = suave(.0040, .0026, d), _alto(L)
            h = suave(.0125, .0105, np.maximum(d, np.minimum(np.abs(y - .16), np.abs(y - .80)) * .37))
            L.h += .0030 * h - .0022 * m * (1 - h)
            L.color *= (1 - .85 * m * (1 - h) + .10 * h - .5 * suave(.0035, .001, np.abs(d - .0135)) * suave(.0150, .0125, np.minimum(np.abs(y - .16), np.abs(y - .80)) * .37))[..., None]
        c = suave(.0085, .0065, L.borde)
        L.h += .0013 * c
        L.color *= (1 + .16 * c - .42 * suave(.0035, .001, np.abs(L.borde - .0098)))[..., None]
    return pintar


def visera(base):
    """La pintura de la visera: dos ranuras para ver, tres filas de agujeros para respirar y el canto remachado."""
    def pintar(L):
        base(L)
        y = _alto(L)
        s = L.s
        r = np.maximum(suave(.0052, .0030, np.hypot(np.maximum(np.abs(np.abs(s) - .052) - .028, 0), (y - .60) * .125)), 0)
        for j, f in enumerate((.26, .36)):
            q = (np.abs(s) - .012 - .006 * j) / .017
            q = (q - np.clip(np.round(q), 0, 4)) * .017
            r = np.maximum(r, suave(.0036, .0020, np.hypot(q, (y - f) * .125)))
        L.h -= .0030 * r
        L.color = L.color * (1 - .93 * r)[..., None]
        L.metal, L.rug = L.metal * (1 - r), np.clip(L.rug + .5 * r, 0, 1)
        c = suave(.0095, .0075, L.borde)
        L.h += .0014 * c
        L.color = L.color * (1 + .16 * c)[..., None]
    return pintar


def figura_bordada(figura, color=rgb(.60, .43, .13), pano="adelante", semilla=240):
    """Una figura aplicada en paño y bordada con hilo de oro, para poner encima de una tela (capas=[...]). figura: la misma función que en un escudo (leon)."""
    def capa(L, luz):
        f, adentro = figura(L.s, L.t)
        en = L.en(pano)
        f = f + .0016 * (L.ruido(60, 2, semilla) - .5)
        m = suave(.0010, -.0010, f) * en
        hilo = np.sin(2 * np.pi * (L.s * .8 + L.t) / .0060) * .5
        L.h += m * (.0016 + .0005 * hilo)
        _tono(L, suave(.0070, .0050, f) * en, rgb(.17, .12, .07), luz, .9)
        _tono(L, m, color, luz * (1.06 + .16 * hilo + .3 * (L.ruido(25, 2, semilla + 3) - .5)), .55, .25)
        _tono(L, suave(.0020, .0002, adentro) * m * .85, rgb(.17, .12, .07), luz, .9)
    return capa


# ================================================================ griegos y vikingos (G-78, 27-12)
def bronce_musculoso(tono=rgb(.66, .48, .20), hondo=.0032, semilla=250, tinte=.45):
    """Una coraza de bronce que copia el torso (guardarropa.coraza_de_chapa): el relieve de los músculos, sus surcos oscuros y los lomos gastados, y el canto doblado."""
    base = oro(tono, .30, .36, semilla, .34)

    def pintar(L):
        import guardarropa as G
        base(L)
        a = L.en("atras")
        m = G.musculos(L.p) * (1 - a) + G.musculos(L.p, True) * a
        L.h += hondo * m
        lomo = suave(-.3, .95, .75 * np.abs(L.n[..., 1]) + .65 * L.n[..., 2])
        L.color = L.color * ((.62 + .52 * lomo) * (1 + .26 * np.clip(m, 0, 1) - .55 * np.clip(-m, 0, 1)))[..., None]
        c = suave(.0125, .0100, L.borde)
        L.h += .0016 * c
        L.color = L.color * (1 + .18 * c - .50 * suave(.0045, .001, np.abs(L.borde - .0145)))[..., None]
        L.tinte = np.full_like(L.h, tinte)
    return pintar


def bronce(tono=rgb(.66, .48, .20), canto=.009, nervio=0.0, semilla=256, abolla=.25, capas=(), tinte=.45):
    """Bronce batido y pulido, con el canto doblado: casco, brazales, grebas. nervio: el filo de la canilla."""
    base = oro(tono, abolla, .35, semilla, .34)

    def pintar(L):
        base(L)
        lomo = suave(-.3, .95, .75 * np.abs(L.n[..., 1]) + .65 * L.n[..., 2])
        L.color = L.color * (.62 + .56 * lomo)[..., None]
        if canto:
            c = suave(canto, canto - .002, L.borde)
            L.h += .0014 * c
            L.color = L.color * (1 + .18 * c - .50 * suave(.0040, .001, np.abs(L.borde - canto - .0018)))[..., None]
        if nervio:
            x = np.abs(L.s)
            L.h += nervio * campana(x, .010)
            y = _alto(L)
            for z in (.10, .86):
                f = suave(.016, .008, np.abs(y - z))
                L.h += .0018 * f
                L.color = L.color * (1 + .22 * f)[..., None]
        L.tinte = np.full_like(L.h, tinte)
        for k in capas:
            k(L, np.ones_like(L.h))
    return pintar


def ceja_de_casco(z, alto=.012, punta=.020):
    """El lomo que cruza la frente del casco griego, en punta sobre la nariz, y las dos volutas de las sienes. z: a qué altura (p.borde_)."""
    def capa(L, luz):
        x = np.abs(L.p[..., 0])
        y = L.p[..., 2] - z - punta * campana(x, .030) + .10 * np.clip(x - .055, 0, .05)
        f, o = suave(alto * .55, alto * .30, np.abs(y)), suave(.0045, .001, np.abs(y + alto * .72))
        L.h += .0036 * f
        L.color = L.color * (1 + .22 * f - .62 * o)[..., None]
    return capa


def crin(colores=("reino",), franja_=.030, semilla=260, raiz=.20):
    """Crin de caballo teñida, en mechones que van de la base a la punta. Con dos colores, alternados cada franja_ metros."""
    def pintar(L):
        a, b = L.ruido(260, 2, semilla, (.05, 1)), L.ruido(75, 3, semilla + 3, (.10, 1))
        n = np.abs(L.s) / max(float(np.abs(L.s).max()), 1e-6)
        luz = np.clip(.42 + .55 * a + .62 * b, .22, 1.45) * (.62 + .38 * np.clip(L.ao * 1.2, 0, 1))
        L.h += .0040 * (b - .5) + .0016 * (a - .5)
        i = np.floor(L.t / franja_ + .25 * (b - .5)) % len(colores)
        for j, c in enumerate(colores):
            _tono(L, (i == j) * 1.0, c, luz, .78)
        L.color = L.color * (1 - .10 * n)[..., None]
    return pintar


def pteruges(colores, tira=.60, semilla=264, flecos=True):
    """Las tiras de cuero que cuelgan de la coraza (guardarropa.falda_de_tiras, con fina=.9). colores: lista de (color, "cuero" | "oro"), que se repiten en orden. Con ribete, un tachón y la punta de metal."""
    def pintar(L):
        i, u, v, largo_ = L.prenda.lenguas(L.s, L.t, L.cual)
        v, m = np.clip(v, 0, 1), np.abs(u)
        a, b = L.ruido(30, 3, semilla), L.ruido(150, 2, semilla + 3, (1, .3))
        luz = _luz(L, .7, semilla) * (1 - .62 * suave(.80, .98, m)) * (.92 + .16 * a + .18 * (b - .5))
        for j, (c, q) in enumerate(colores):
            k = (np.mod(i, len(colores)) == j) * 1.0
            _tono(L, k, c, luz, .46 if q == "oro" else .72, .40 if q == "oro" else 0)
        L.h += .0034 * np.sqrt(np.clip(1 - m ** 4, 0, 1))
        r = suave(.055, .035, np.abs(m - .70)) * suave(.06, .10, v)                       # el ribete cosido
        L.h += .0009 * r
        L.color = L.color * (1 - .28 * r)[..., None]
        p = suave(.835, .850, v)                                                       # la punta de metal, con su tachón
        _tono(L, p * suave(.98, .92, m), ORO * .92, luz * (1.05 - .55 * suave(.018, .004, np.abs(v - .855))), .34, .40)
        L.h += .0012 * p
        if flecos:
            f = suave(.955, .965, v)
            L.color = L.color * (1 - f * (.35 + .35 * (np.sin(u * 22) > 0)))[..., None]
    return pintar


def _espiral(x, z):
    """La serpiente enroscada de la lámina: distancia a una espiral de tres vueltas, con cabeza y cola."""
    r, a = np.hypot(x, z), np.arctan2(z, x)
    paso = .062
    n = np.round((r - .028) / paso - a / (2 * np.pi))
    s = n + a / (2 * np.pi)                                                             # vueltas desde el centro
    f = np.abs(r - .028 - paso * s) - .0105 * np.interp(s, (0, .3, 2.3, 3.05), (.4, 1, 1.15, .25))
    f = np.where((s < -.05) | (s > 3.05), .05, f)
    return np.minimum(f, np.hypot((x - .010), (z - .022) * 1.5) - .021)


def _estrella(x, z, puntas=16):
    """La estrella de muchos rayos de los macedonios, con su botón."""
    r, a = np.hypot(x, z), np.arctan2(z, x)
    q = np.abs(np.mod(a * puntas / (2 * np.pi) + .5, 1) - .5) * 2                      # 0 en el rayo
    largo_ = np.where(np.mod(np.round(a * puntas / (2 * np.pi)), 2) == 0, .205, .150)
    ancho = .017 * np.clip(1 - (r - .045) / (largo_ - .045), 0, 1)
    f = np.where((r > .052) & (r < largo_), q * np.pi * r / puntas - ancho, .02)
    return np.minimum(f, np.where(r < .052, r - .036, .02))


def _lambda(x, z):
    """La letra de los lacedemonios."""
    f = np.abs(np.abs(x) - (.155 - z) * .46) * .908 - .022
    return np.maximum(f, np.maximum(z - .155, -.150 - z))


DE_ESCUDO = {"serpiente": _espiral, "estrella": _estrella, "lambda": _lambda}


def campo_de_escudo(dibujo="serpiente", color=rgb(.70, .56, .32), campo="reino", radio=.245, semilla=270):
    """El campo esmaltado de un escudo de bronce, para guardarropa.disco: el color del reino, gastado, con una figura de metal en relieve y una orla."""
    fig = DE_ESCUDO[dibujo] if isinstance(dibujo, str) else dibujo

    def pintar(L):
        a, b, c = L.ruido(7, 4, semilla), L.ruido(45, 3, semilla + 3), L.ruido(160, 2, semilla + 5)
        x, z = L.p[..., 0] - np.round(L.p[..., 0] / 1.739) * 1.739, L.p[..., 2] - .5 * 1.739
        r = np.hypot(x, z)
        luz = np.clip(1.02 + .34 * (a - .5) + .30 * (b - .5) + .16 * (c - .5), .3, 1.4) * (.6 + .4 * np.clip(L.ao * 1.2, 0, 1))
        _tono(L, 1 + 0 * luz, campo, luz * 1.05, .52, gasta=.10 * a)
        L.h += .0009 * (b - .5)
        f = np.minimum(fig(x, z) + .0035 * (b - .5), np.abs(r - radio + .020) - .0035)
        _tono(L, suave(.0085, .005, f), rgb(.17, .12, .07), luz, .7)
        m = suave(.0012, -.0012, f)
        L.h += .0022 * m
        _tono(L, m, color, luz * 1.06, .38, .40)
        s = suave(.70, .75, L.ruido(16, 4, semilla + 11) + .5 * (b - .5)) * (1 - m)       # el esmalte saltado: abajo está el bronce
        L.h -= .0007 * s
        _tono(L, s * .9, rgb(.50, .37, .18), luz, .5, .3)
    return pintar


def escudo_de_bronce(radio=.36, campo=.245, semilla=274, tono=rgb(.66, .48, .20)):
    """La chapa de un escudo redondo: el aro ancho, dos cordones y, por si se ve, el fondo."""
    base = bronce(tono, 0, 0, semilla, .5)

    def pintar(L):
        base(L)
        r = np.hypot(L.s, L.t)
        for q in (campo + .012, radio - .030):
            f = suave(.0065, .0035, np.abs(r - q))
            L.h += .0024 * f
            L.color = L.color * (1 + .24 * f - .55 * suave(.0045, .001, np.abs(np.abs(r - q) - .0085)))[..., None]
    return pintar


def meandro(color, fondo=None, desde=.012, ancho=.042, semilla=280):
    """La greca griega: la llave que se enrosca, corrida, entre dos filetes, a lo largo del borde. Va en capas=[...]."""
    dib = np.array([[1, 1, 1, 1, 1, 1, 1, 0], [1, 0, 0, 0, 0, 0, 1, 0], [1, 0, 1, 1, 1, 0, 1, 0], [1, 0, 1, 0, 1, 0, 1, 0], [1, 0, 1, 0, 0, 0, 1, 0], [1, 0, 1, 1, 1, 1, 1, 0], [1, 0, 0, 0, 0, 0, 0, 0], [1, 1, 1, 1, 1, 1, 1, 1]])

    def capa(L, luz):
        y, c = (L.borde - desde) / ancho, ancho / 8
        m = suave(-.02, .02, y) * suave(1.02, .98, y)
        if fondo is not None:
            _tono(L, m, fondo, luz, .92)
        q = dib[np.clip(np.floor(y * 8), 0, 7).astype(int), np.mod(np.floor(L.borde_s / c), 8).astype(int)] * m
        f = suave(.0032, .0018, np.abs(L.borde - desde + .0055)) + suave(.0032, .0018, np.abs(L.borde - desde - ancho - .0055))
        q = np.clip(q + f, 0, 1)
        L.h += .0009 * q
        _tono(L, q, color, luz, .88)
    return capa


def filo_de_hacha(base, ancho=.20):
    """Sobre el hierro de la hoja, el filo recién afilado y un dibujo grabado."""
    def pintar(L):
        base(L)
        y = _alto(L)                                                                 # 0 y 1, el cabo; .5, el filo: la hoja va y vuelve
        d = np.abs(y - .5) * 2
        f = suave(ancho, ancho * .8, d)
        L.color = L.color * (1 + .34 * f - .40 * suave(.022, .006, np.abs(d - ancho)))[..., None]
        L.rug = np.clip(L.rug - .10 * f, .16, 1)
    return pintar


def tachones(cada, radio, tono=ORO, altos=(.5,)):
    """Una fila de tachones a lo largo de una correa, una faja o una vincha, que no tienen borde libre. altos: a qué parte del ancho va cada fila. Va en capas=[...]."""
    def capa(L, luz):
        ancho = np.zeros_like(L.t)
        for i in range(len(L.islas)):
            ancho[L.cual == i] = np.ptp(L.prenda.st[L.prenda.isla == i, 1])
        y = _alto(L)
        for a in altos:
            q = np.hypot((y - a) * ancho, np.abs(np.mod(L.s, cada) - cada / 2))
            b = np.sqrt(np.clip(1 - (q / radio) ** 2, 0, 1))
            L.h += .55 * radio * b
            L.color = L.color * (1 - .55 * campana(q - radio * 1.1, radio * .4))[..., None]
            L.poner(suave(radio * 1.05, radio * .9, q), np.asarray(tono) * (.70 + .55 * b)[..., None], .32, .40, 0)
    return capa


def cuerno(color=rgb(.62, .56, .44), punta=rgb(.13, .115, .10), semilla=284):
    """Un cuerno de buey: claro en la base, con anillos, y oscuro en la punta."""
    def pintar(L):
        z = L.p[..., 2]
        y = suave(np.percentile(z, 12), np.percentile(z, 88), z)
        a, b = L.ruido(150, 3, semilla, (1, .12)), L.ruido(20, 3, semilla + 3)
        luz = np.clip(.72 + .34 * a + .26 * (b - .5), .3, 1.4) * (.6 + .4 * np.clip(L.ao * 1.2, 0, 1))
        L.h += .0007 * (a - .5) + .0008 * np.sin(z * 520) * (1 - y)
        k = suave(.35, .92, y + .16 * (b - .5))[..., None]
        _tono(L, 1 + 0 * luz, color, luz, .42)
        L.color = L.color * (1 - k) + punta * luz[..., None] * k
    return pintar


def tablas_pintadas(cuartos=rgb(.27, .055, .040), madera_=rgb(.45, .335, .21), radio=.37, semilla=288, orla=rgb(.20, .15, .11)):
    """La rodela vikinga: tablas a la vista, dos cuartos pintados, la orla de cuero cosida y la luz alrededor del umbo."""
    base = madera(madera_, (1, .10), semilla)

    def pintar(L):
        base(L)
        r, g = np.hypot(L.s, L.t), np.arctan2(L.t, L.s)
        a, b, c = L.ruido(9, 4, semilla + 2), L.ruido(60, 3, semilla + 4), L.ruido(120, 3, semilla + 5, (1, .10))
        luz = np.clip(1 + .3 * (a - .5) + .5 * (c - .5), .3, 1.5) * (.6 + .4 * np.clip(L.ao * 1.2, 0, 1))
        q = suave(-.02, .02, np.sin(2 * (g + .35 * r / radio)))                            # los cuartos, apenas en remolino
        sal = suave(.66, .72, L.ruido(18, 4, semilla + 9) + .5 * (b - .5) + .25 * (c - .5))
        _tono(L, q * (1 - sal), cuartos, luz, .75)
        o = suave(radio - .052, radio - .048, r)
        L.h += .0020 * o
        _tono(L, o, orla, luz * (.9 + .3 * b), .72)
        L.color = L.color * (1 - .5 * suave(.10, .070, r))[..., None]
    return pintar
# ---------------------------------------------------------------- hasta acá, griegos y vikingos
