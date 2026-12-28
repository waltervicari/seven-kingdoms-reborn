"""Cómo se pinta cada material del soldado, texel por texel, en el rectángulo de cada parte.

Cada función recibe un lienzo L con: p (posición 3D), u, v, cv (curvatura: + filo, - hueco), ao (oclusión)
y devuelve h (relieve fino, en unidades del mundo), color (sRGB), rug, metal, reino y cota.
Donde reino = 1 el color guardado es sólo la luz y sombra de la tela: el tono lo pone el juego.
Los tres canales de la máscara (reino, cota, tinte) cambian de sentido en dos piezas, que el sombreador reconoce
por su clase: en la cara son bigote, cota y barba; en el escudo, reino y dos dibujos de pintura saltada, guardados
como altura para que cada soldado corte a la suya.
7k-moderno. GPL-3.0-or-later.
"""
import numpy as np
import cuerpo as C
from superficies import campana, fbm, pchip, ruido, suave, unidad


def rgb(*c):
    return np.array(c, float)


def mez(a, b, t):
    t = np.asarray(t, float)
    if t.ndim and (np.ndim(a) > t.ndim or np.ndim(b) > t.ndim or np.shape(a) == (3,) or np.shape(b) == (3,)):
        t = t[..., None]
    return a * (1 - t) + b * t


class Lienzo:
    """Capa de trabajo: arranca con valores neutros y cada pintor la va completando."""

    def __init__(s, p, u, v, sup):
        s.p, s.u, s.v, s.sup = p, u, v, sup
        f = p.shape[:-1]
        s.h = np.zeros(f)
        s.color = np.ones(f + (3,)) * .5
        s.rug = np.full(f, .8)
        s.metal = np.zeros(f)
        s.reino = np.zeros(f)
        s.cota = np.zeros(f)
        s.tinte = np.zeros(f)
        s.cv = s.ao = None

    def poner(s, m, color=None, rug=None, metal=None, reino=None):
        """Pinta encima donde m > 0."""
        if color is not None:
            s.color = mez(s.color, color, m)
        for n, x in (("rug", rug), ("metal", metal), ("reino", reino)):
            if x is not None:
                setattr(s, n, getattr(s, n) * (1 - m) + np.asarray(x) * m)


# ---------------------------------------------------------------- relieve fino (antes de calcular normales)
PASO_ANILLO, PASO_FILA = .0138, .0082


def anillos(L, largo_v):
    """Cota de malla remachada: filas de anillos que se montan, inclinadas a un lado y a otro.
    Cada fila lleva un número entero de anillos según su contorno: no hay costura ni estiramiento."""
    H, W = L.u.shape
    cont = np.linalg.norm(np.diff(L.p, axis=1), axis=2).sum(1) / max(1e-6, (L.u[0, -1] - L.u[0, 0]))
    t = L.v * largo_v / PASO_FILA
    h = np.full(L.u.shape, -.0020)
    fila0 = np.round(t)
    tv = L.v[:, 0]
    r = .0098                                                                    # radio del anillo
    w = .0021                                                                    # medio alambre
    for df in (-2, -1, 0, 1, 2):
        fila = fila0 + df
        # contorno a la altura de esa fila
        cf = np.interp(fila * PASO_FILA / largo_v, tv, cont)
        n = np.maximum(3, np.round(cf / PASO_ANILLO))
        par = np.mod(fila, 2)
        q = L.u * n + par * .5
        cel = np.round(q)
        for dc in (-1, 0, 1):
            x = (q - cel - dc) * cf / n
            y = (t - fila) * PASO_FILA
            rr = np.hypot(x / 1.0, y / .92)
            d = np.abs(rr - r * .80)
            alt = np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)) * w
            incl = (par * 2 - 1) * x * .16 - y * .10
            h = np.maximum(h, np.where(d < w, alt * 1.0 + incl, -.0020))
    return h


def tejido(p, u, v, sup_largo, paso=.0042):
    """Trama gruesa de lana, apenas marcada."""
    a = np.sin(2 * np.pi * v * sup_largo / paso) * .5 + np.sin(2 * np.pi * (u * 190 + .25 * np.floor(v * sup_largo / paso * 2))) * .5
    return .00013 * a + .0011 * (fbm(p, 90, 3, 3) - .5)


# ---------------------------------------------------------------- materiales
def _polvo(L, desde, hasta, fuerza=.6):
    """Barro y polvo que suben desde el suelo."""
    n = fbm(L.p, 26, 4, 7)
    return np.clip(suave(desde, hasta, L.p[..., 2] + (n - .5) * .10) * fuerza, 0, 1)


BARRO = rgb(.36, .29, .20)


def r_cota(L):
    L.h = anillos(L, L.sup_largo) * 1.0
    L.hueco = L.h.copy()


def cota(L):
    n = fbm(L.p, 14, 4, 11)
    fino = fbm(L.p, 60, 3, 12)
    lleno = suave(-.0010, .0011, L.hueco)
    base = mez(rgb(.41, .425, .45), rgb(.57, .58, .60), suave(.35, .65, fino))
    base = mez(base, rgb(.42, .37, .32), suave(.56, .74, n) * .55)               # óxido y grasa
    L.color = mez(rgb(.10, .095, .09), base, lleno)
    L.color = L.color * (1 + .20 * np.clip(L.cv_ancha, -1, 1))[..., None]
    L.metal = .90 * lleno
    L.rug = np.clip(.62 - .22 * lleno + .16 * (n - .5) + .10 * (fino - .5), .28, .9)
    L.cota = np.ones_like(L.h)
    b = _polvo(L, .38, .24, .45)
    L.poner(b, BARRO, .95, .1)


def r_sobreveste(L):
    z, u = L.p[..., 2], L.u
    L.h = tejido(L.p, u, L.v, L.sup_largo)
    en = suave(C.Z_CINTO[0] - .001, C.Z_CINTO[0] + .001, z) * suave(C.Z_CINTO[1] + .001, C.Z_CINTO[1] - .001, z)
    L.en_cinto = en
    # cinto de cuero: canto, costura, agujeros y hebilla
    q = (z - C.Z_CINTO[0]) / (C.Z_CINTO[1] - C.Z_CINTO[0])
    x = L.p[..., 0]
    fr = L.p[..., 1] < 0
    cue = .0012 * suave(0, .10, q) * suave(1, .90, q) - .0008 * (campana(q - .16, .03) + campana(q - .84, .03)) * (np.sin(u * 900) > -.3)
    cue += .0010 * (fbm(L.p, 60, 3, 15) - .5)
    for k in range(4):
        cue -= .0014 * fr * suave(.0024, .0016, np.hypot(x + .036 + k * .012, (q - .5) * .027))
    zc = (C.Z_CINTO[0] + C.Z_CINTO[1]) / 2
    dx, dz = np.abs(x + .004), np.abs(z - zc)
    marco = np.maximum(dx - .0165, dz - .0165)
    L.hebilla = fr * suave(.0008, -.0006, marco) * suave(-.0062, -.0048, marco)
    L.hebilla = np.maximum(L.hebilla, fr * suave(.0018, .0010, dz) * (dx < .015))
    L.puntera = fr * suave(.0008, -.0004, np.maximum(np.abs(x - .040) - .0075, dz - .0105))
    L.h = L.h * (1 - en) + cue * en + .0034 * L.hebilla + .0016 * L.puntera
    # ribete bordado del ruedo y del tajo
    w_borde = np.minimum(np.abs(u - .5), np.minimum(u, 1 - u)) * L.contorno
    d_ruedo = (z - C.Z_RUEDO)
    tajo = np.where(z < C.Z_TAJO + .004, w_borde, 1)
    L.borde = np.minimum(d_ruedo, tajo)
    L.banda = suave(.0235, .0225, L.borde) * (z < C.Z_TAJO + .02)
    L.h += .0010 * L.banda + .0008 * campana(L.borde - .0230, .0012) + .0008 * campana(L.borde - .0035, .0012)


def _tela(L):
    """Tela del reino: el color guardado es luminosidad; los lomos gastados aclaran, los valles oscurecen."""
    n = fbm(L.p, 12, 4, 21)
    fino = fbm(L.p, 70, 3, 22)
    lum = .74 + .20 * (n - .5) + .16 * (fino - .5) + .26 * np.clip(L.cv_ancha, -1, 1) + .16 * np.clip(L.cv_media, -1, 1) + .06 * np.clip(L.cv, -1, 1)
    return np.repeat(np.clip(lum, .25, 1)[..., None], 3, -1), fino


def _galon(L, borde, a_lo_largo, fino):
    """Banda crema con rombos: color, a lo largo de un borde."""
    rombo = np.abs(((a_lo_largo % 1) - .5) * .0215) + np.abs(borde - .0130)
    dib = np.maximum(suave(.0024, .0010, np.abs(rombo - .0072)), suave(.0028, .0016, rombo))
    crema = rgb(.80, .70, .50) * (1 + .5 * (fino - .5))[..., None] * (1 + .25 * np.clip(L.cv_ancha, -1, 1))[..., None]
    return mez(crema, rgb(.42, .22, .12), dib)


def r_manga(L):
    """Arriba, la manga corta de la túnica; abajo asoma la cota."""
    t = C.tramo(L.p, C.HOMBRO, C.CODO)
    L.tela = suave(C.T_MANGA + .010, C.T_MANGA + .004, t)
    L.borde = (C.T_MANGA + .006 - t) * .158                     # largo del brazo
    L.banda = suave(.0235, .0225, L.borde) * L.tela
    r_cota(L)
    L.h = L.h * (1 - L.tela) + L.tela * (tejido(L.p, L.u, L.v, L.sup_largo) + .0010 * L.banda + .0008 * campana(L.borde - .0230, .0012))


def manga(L):
    cota(L)
    tela, fino = _tela(L)
    L.poner(L.tela, tela, .92, 0, 1)
    L.poner(L.banda, _galon(L, L.borde, L.u * np.round(L.contorno / .0215), fino), .88, 0, 0)
    L.cota = L.cota * (1 - L.tela)


def sobreveste(L):
    z = L.p[..., 2]
    L.color, fino = _tela(L)
    L.reino = np.ones_like(z)
    L.rug = .92 - .08 * np.clip(L.cv_ancha, 0, 1)
    # banda clara con galón
    paso = np.where(z < C.Z_RUEDO + .024, L.u * np.round(L.contorno / .0215), (z - C.Z_RUEDO) / .0215)
    L.poner(L.banda, _galon(L, L.borde, paso, fino), .88, 0, 0)
    b = _polvo(L, .440, .32, .30)
    L.poner(b, BARRO * (.75 + .5 * fino[..., None]), .97, 0, L.reino * (1 - b))
    # cinto
    cu = _cuero(L, rgb(.27, .155, .085))
    L.poner(L.en_cinto, cu[0], cu[1], 0, 0)
    br = rgb(.80, .62, .30) * (.80 + .4 * np.clip(L.cv, -.5, 1))[..., None]
    L.poner(np.maximum(L.hebilla, L.puntera), br, .34, 1, 0)


def _cuero(L, tono):
    n = fbm(L.p, 20, 4, 31)
    f = fbm(L.p, 85, 3, 32)
    c = tono * (.78 + .5 * n + .24 * (f - .5))[..., None]
    gasto = np.clip(L.cv * .9 + L.cv_ancha * .5, 0, 1) * suave(.35, .6, n)
    c = mez(c, tono * 1.75 + .06, gasto * .75)
    c = c * (1 + .35 * np.clip(np.minimum(L.cv, 0) + .6 * np.minimum(L.cv_ancha, 0), -1, 0))[..., None]
    return c, np.clip(.66 + .18 * (n - .5) - .16 * gasto, .35, .95)


def r_cuero(L):
    L.h = .0016 * (fbm(L.p, 55, 4, 33) - .5)


def guante(L):
    L.color, L.rug = _cuero(L, rgb(.36, .235, .135))
    L.poner(suave(.15, .135, L.v) * suave(.0, .02, L.v) * .7, rgb(.22, .13, .075), .6)


def r_guante(L):
    r_cuero(L)
    L.h += .0012 * (campana(L.v - .115, .006) + campana(L.v - .137, .006))


def bota(L):
    fin = suave(.80, .90, L.v)
    L.color, L.rug = _cuero(L, rgb(.29, .175, .10))
    z = L.p[..., 2]
    # costura del empeine y vuelta de la caña
    L.poner(campana(np.abs(L.u - .5) * L.contorno - .020, .0022) * suave(.075, .06, z) * (1 - fin), rgb(.12, .07, .045), .8)
    L.poner(suave(.0140, .0125, z), rgb(.10, .07, .05), .9)
    f = fbm(L.p, 60, 3, 34)
    L.poner(_polvo(L, .055, -.02, .75) * (.45 + .9 * f), BARRO * (.7 + .6 * f)[..., None], .97)


def r_bota(L):
    r_cuero(L)
    z = L.p[..., 2]
    # correa con hebilla sobre el empeine y cordón de la caña
    L.correa = suave(.0080, .0068, np.abs(z - .088 - .10 * (L.p[..., 1] - .012)))
    L.h += .0026 * L.correa


def bota_final(L):
    bota(L)
    L.poner(L.correa * .85, rgb(.17, .10, .06) * (1 + .5 * np.clip(L.cv, -.5, 1))[..., None], .55)


def bolsa(L):
    L.color, L.rug = _cuero(L, rgb(.34, .19, .10))
    z = L.p[..., 2] - C._bo[2]
    L.poner(suave(.0045, .0035, np.hypot((L.u - .5) * .11, z + .006)), rgb(.78, .60, .30), .35, 1)


def r_bolsa(L):
    r_cuero(L)
    z = L.p[..., 2] - C._bo[2]
    tapa = suave(-.012 + .012 * np.cos((L.u - .5) * 14), -.010 + .012 * np.cos((L.u - .5) * 14), z + .012)
    L.h += .0028 * tapa


def r_lana(L):
    L.h = tejido(L.p, L.u, L.v, L.sup_largo, .0046)


def manga_tela(L):
    """Mangas acolchadas del gambesón: lino crudo con costuras a lo largo; toma el mismo tinte que las calzas."""
    n, f = fbm(L.p, 16, 4, 41), fbm(L.p, 70, 3, 42)
    luz = 1 + .34 * (n - .5) + .22 * (f - .5) + .34 * np.clip(L.cv_ancha, -1, 1) + .22 * np.clip(L.cv, -1, 1)
    L.color = rgb(.52, .44, .32) * np.clip(luz, .3, 1.5)[..., None]
    L.tinte = np.full_like(n, .8)
    L.rug = np.full_like(n, .93)


def r_manga_tela(L):
    r_lana(L)
    k = (L.u * 9) % 1
    L.h += .0030 * (np.sin(np.pi * k) ** .55 - .7)


def calza(L):
    z = L.p[..., 2]
    n, f = fbm(L.p, 18, 4, 51), fbm(L.p, 75, 3, 52)
    luz = (1 + .30 * np.clip(L.cv_ancha, -1, 1) + .22 * np.clip(L.cv, -1, 1) + .30 * (n - .5) + .22 * (f - .5))[..., None]
    lana = rgb(.35, .275, .205) * luz
    venda = rgb(.60, .53, .41) * luz
    L.color = mez(lana, venda, suave(.2245, .2225, z))
    L.tinte = suave(.2225, .2245, z)
    L.rug = np.full_like(z, .95)
    L.poner(_polvo(L, .24, .06, .55), BARRO * luz, .97)


def _acero(L, tono=rgb(.70, .715, .735)):
    n = fbm(L.p, 18, 4, 61)
    f = fbm(L.p * [1, 1, .25], 120, 3, 62)
    c = tono * (.86 + .22 * n + .12 * (f - .5))[..., None]
    filo = np.clip(L.cv, 0, 1)
    hueco = np.clip(-L.cv, 0, 1)
    c = mez(c, rgb(.86, .87, .88), filo * .55)
    mugre = np.clip(suave(.52, .75, n) * .45 + hueco * .8, 0, 1)
    c = mez(c, rgb(.25, .19, .14), mugre * .75)
    return c, np.clip(.34 + .26 * (n - .35) + .12 * (f - .5) + .35 * mugre - .08 * filo, .18, .9), 1 - .45 * mugre


def acero(L):
    L.color, L.rug, L.metal = _acero(L)


def yelmo(L):
    L.color, L.rug, L.metal = _acero(L)
    z = L.p[..., 2]
    r = np.hypot(L.p[..., 0], L.p[..., 1] + .010)
    d = np.abs(((L.u * 4 + .5) % 1) - .5) / 4 * 2 * np.pi * r
    fleje = np.maximum(suave(.0078, .0070, d) * (z > .9042), suave(.9048, .9042, z))
    n = fbm(L.p, 30, 3, 63)
    laton = rgb(.66, .50, .27) * (.80 + .35 * n + .35 * np.clip(L.cv, -1, 1))[..., None]
    L.poner(fleje * .88, laton, .40 + .2 * (n - .5), .95)
    # rayones de golpes
    ray = np.zeros_like(z)
    for i, (uu, zz, a, la) in enumerate(((.30, .935, .7, .018), (.38, .955, -.5, .022), (.62, .925, .4, .020), (.70, .950, 1.1, .014), (.56, .965, -.9, .016), (.12, .93, .5, .02), (.90, .94, -.6, .02))):
        x, y = (L.u - uu) * 2 * np.pi * r, z - zz
        s, t = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
        ray = np.maximum(ray, campana(t, .0009) * suave(la, la * .5, np.abs(s)))
    L.poner(ray * .7, rgb(.92, .92, .92), .28, 1)


def yelmo_2(L):
    """Hierro de una pieza, pavonado: más oscuro y sin latón, con la banda apenas más clara."""
    L.color, L.rug, L.metal = _acero(L, rgb(.47, .485, .515))
    z = L.p[..., 2]
    L.poner(suave(.9035, .9025, z) * .7, rgb(.62, .63, .64) * (1 + .4 * np.clip(L.cv, -1, 1))[..., None], .42, 1)
    L.poner(suave(.50, .72, fbm(L.p, 34, 4, 64)) * .55, rgb(.30, .185, .115), .8, .35)          # óxido


def yelmo_3(L):
    """Capacete de chapas con cruz de hierro remachada y aro ancho."""
    L.color, L.rug, L.metal = _acero(L, rgb(.60, .605, .60))
    z = L.p[..., 2]
    r = np.hypot(L.p[..., 0], L.p[..., 1] + .010)
    d = np.abs(((L.u * 4) % 1) - .5) / 4 * 2 * np.pi * r
    tira = np.maximum(suave(.0100, .0092, d), suave(.8940, .8925, z))
    n = fbm(L.p, 30, 3, 65)
    L.poner(tira * .92, rgb(.33, .30, .275) * (.8 + .5 * n + .45 * np.clip(L.cv, -1, 1))[..., None], .55, .85)


def r_nasal(L):
    z, x = L.p[..., 2], L.p[..., 0]
    L.rem = np.sqrt(np.clip(1 - (x ** 2 + (z - .8895) ** 2) / .0030 ** 2, 0, 1))
    L.h = .0020 * L.rem + .0012 * suave(.62, .80, np.abs(L.u - .5) * 2)


def nasal(L):
    L.color, L.rug, L.metal = _acero(L)
    m = np.maximum(suave(.60, .70, np.abs(L.u - .5) * 2), suave(.8845, .8855, L.p[..., 2]))
    L.poner(m, rgb(.62, .47, .25) * (1 + .4 * np.clip(L.cv, -1, 1))[..., None], .42, .95)


def r_nada(L):
    L.h = .0004 * (fbm(L.p, 50, 3, 65) - .5)


def cuero_mango(L):
    L.color, L.rug = _cuero(L, rgb(.24, .13, .08))


def r_mango(L):
    L.h = .0013 * np.abs(np.sin(np.pi * (L.v * 7 + L.u)))


def pomo(L):
    n = fbm(L.p, 40, 3, 66)
    L.color = rgb(.80, .60, .28) * (.78 + .4 * n + .3 * np.clip(L.cv, -1, 1))[..., None]
    L.rug, L.metal = np.clip(.34 + .3 * (n - .5), .2, .8), np.ones_like(n)


def hoja(L):
    L.color, L.rug, L.metal = _acero(L, rgb(.90, .915, .93))
    L.rug = np.clip(L.rug - .02, .24, .8)
    L.metal = L.metal * .72                                        # algo de luz difusa: la hoja no se apaga cuando refleja el suelo
    L.poner(np.clip(-L.cv_ancha, 0, 1) * .5, rgb(.42, .43, .45), .45, 1)


def vaina(L):
    L.color, L.rug = _cuero(L, rgb(.23, .10, .07))
    t = (L.p - C.VAINA) @ C._vt
    m = np.maximum(suave(.0235, .0225, t), suave(.398, .400, t))
    m = np.maximum(m, suave(.0060, .0050, np.abs(t - .11)))
    pomo_c = rgb(.76, .58, .29) * (.8 + .5 * (fbm(L.p, 40, 3, 67) - .3))[..., None]
    L.poner(m, pomo_c, .38, 1)


def r_vaina(L):
    r_cuero(L)
    t = (L.p - C.VAINA) @ C._vt
    L.h += .0022 * suave(.0065, .0055, np.abs(t - .11))


def vaina_mango(L):
    t = (L.p - C.VAINA) @ C._vt
    pomo(L)
    c = _cuero(L, rgb(.24, .13, .08))
    L.poner(suave(-.067, -.065, t) * suave(-.012, -.016, t), c[0], c[1], 0)


# ---------------------------------------------------------------- cabeza
def r_cabeza(L):
    th = 2 * np.pi * (L.u - .5)
    z = L.p[..., 2]
    ab = C.abertura(th, z)
    L.piel = suave(1.03, .99, ab)
    fuera = suave(1.17, 1.20, ab)
    a = anillos(L, L.sup_largo)
    L.hueco = a
    L.ab = ab
    x = L.p[..., 0]
    ax = np.abs(x)
    # barba y bigote en mechones; cejas
    an = np.arctan2(x, .90 - z)
    pelo = (np.sin(an * 150 + 26 * fbm(L.p, 38, 3, 71)) * .5 + .5) * .55 + .6 * fbm(L.p, 190, 2, 76)
    n = fbm(L.p, 45, 3, 72)
    bigote = suave(.0060, .0030, np.abs(z - (.8455 - .16 * ax - 7 * ax ** 2))) * suave(.024, .018, ax)
    barba = np.maximum(suave(.8395, .8330, z + .9 * np.maximum(ax - .012, 0) * -1) , suave(.030, .037, ax) * suave(.870, .858, z))
    barba *= 1 - suave(.0052, .0030, np.hypot(ax * .42, z - .8372))
    corte = suave(.15, .45, n + .25) * L.piel
    L.pelo = np.clip(np.maximum(bigote, barba) * corte, 0, 1)
    # cubre donde pasa de un décimo, y lo que pasa es la luz de cada mechón
    mechon = .45 + .55 * np.clip(pelo * .9, 0, 1)
    L.bigote, L.barba = bigote * corte * mechon, barba * corte * mechon
    L.cejas = suave(.0036, .0018, np.abs(z - (.8872 + .09 * ax - 2.6 * ax ** 2))) * suave(.030, .025, ax) * suave(.004, .007, ax) * L.piel
    L.h = a * fuera + .0004 * (fbm(L.p, 160, 2, 73) - .5) * L.piel
    L.h += (.0020 + .0013 * (pelo - .5)) * L.pelo + .0014 * L.cejas
    L.pelo_t = pelo
    # párpados y globo
    ex, ez = ax - .0180, z - (.8735 + .05 * (ax - .018))
    ojo = (ex / .0082) ** 2 + (ez / np.where(ez > 0, .0031, .0029)) ** 2
    L.ojo = suave(1.05, .92, ojo) * L.piel
    L.parpado = campana(np.sqrt(ojo) - 1.13, .13) * L.piel
    L.h += .0010 * L.parpado - .0006 * L.ojo
    L.iris = np.hypot(ax - .0178, z - .8737)


def cabeza(L):
    cota(L)
    c_cota, r_c, m_c = L.color, L.rug, L.metal
    x, z = L.p[..., 0], L.p[..., 2]
    ax = np.abs(x)
    n, f = fbm(L.p, 30, 4, 74), fbm(L.p, 150, 2, 75)
    piel = rgb(.80, .585, .455) * (.92 + .16 * n + .10 * (f - .5))[..., None]
    rojo = campana(ax - .030, .013) * campana(z - .858, .011) * .8 + campana(ax, .009) * campana(z - .852, .009) * .9
    piel = mez(piel, rgb(.78, .42, .33), np.clip(rojo, 0, 1) * .55)
    piel = mez(piel, rgb(.52, .32, .24), np.clip(campana(ax - .018, .012) * campana(z - .872, .0085), 0, 1) * .55)       # cuencas
    piel = mez(piel, rgb(.66, .33, .28), campana(ax, .0110) * campana(z - .8372, .0036) * .8)                            # labios
    piel = mez(piel, rgb(.30, .15, .12), campana(ax, .0125) * campana(z - .8372, .0009) * .8)
    piel = piel * (1 + .40 * np.clip(L.cv_ancha, -1, .5) + .20 * np.clip(L.cv, -1, .6))[..., None]
    piel = mez(piel, rgb(.22, .13, .075), L.cejas * .92)
    ojo = mez(rgb(.66, .60, .54), rgb(.17, .22, .24), suave(.0040, .0034, L.iris))
    ojo = mez(ojo, rgb(.04, .04, .045), suave(.0020, .0015, L.iris))
    piel = mez(piel, rgb(.26, .14, .11), np.clip(L.parpado * .95 * suave(-.004, .001, z - .8735) + L.parpado * .4, 0, 1))
    piel = mez(piel, ojo, L.ojo)
    L.color = mez(c_cota, piel, L.piel)
    # cuero del ribete de la abertura
    rib = suave(.99, 1.03, L.ab) * suave(1.20, 1.17, L.ab)
    L.metal = m_c * (1 - L.piel)
    L.rug = r_c * (1 - L.piel) + L.piel * (.58 + .1 * (n - .5) + .3 * L.pelo - .30 * L.ojo)
    L.cota = (1 - L.piel) * (1 - rib)
    L.reino, L.tinte = L.bigote, L.barba
    L.poner(rib, rgb(.26, .16, .10) * (1 + .4 * np.clip(L.cv, -1, 1))[..., None], .7, 0)


# ---------------------------------------------------------------- escudo
def _capsulas(x, y, lista):
    d = np.full(x.shape, 9.0)
    for pts in lista:
        for (x0, y0, r0), (x1, y1, r1) in zip(pts[:-1], pts[1:]):
            dx, dy = x1 - x0, y1 - y0
            t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
            e = np.hypot(x - x0 - t * dx, y - y0 - t * dy) - (r0 + (r1 - r0) * t)
            k = .035
            hh = np.clip(.5 + .5 * (d - e) / k, 0, 1)
            d = d * (1 - hh) + e * hh - k * hh * (1 - hh)
    return d


def leon(x, y):
    """León rampante, distancia al contorno. Mira a la izquierda del que lo ve. Caja de -1 a 1."""
    def zarpa(cx, cy, a):
        r = [[(cx, cy, .080), (cx + .05 * np.cos(np.radians(a)), cy + .05 * np.sin(np.radians(a)), .070)]]
        for g in (-46, 0, 46):
            c, d = np.cos(np.radians(a + g)), np.sin(np.radians(a + g))
            r.append([(cx + .08 * c, cy + .08 * d, .040), (cx + .20 * c, cy + .20 * d, .010)])
        return r
    L = [
        [(.27, -.46, .21), (.17, -.08, .135), (-.06, .24, .235), (-.12, .50, .205)],          # lomo y pecho
        [(-.10, .50, .24), (-.22, .74, .20)], [(-.26, .76, .165), (-.44, .75, .110), (-.53, .73, .075)],     # cuello, cabeza, hocico
        [(-.32, .64, .080), (-.48, .575, .042)],                                               # quijada abierta
        [(-.24, .92, .060), (-.24, 1.03, .025)],                                               # oreja
        [(-.14, .36, .13), (-.44, .40, .085), (-.64, .56, .065)],                              # mano alta
        [(-.08, .14, .12), (-.40, .02, .085), (-.62, .10, .062)],                              # mano baja
        [(.14, -.42, .18), (-.17, -.50, .130), (-.30, -.70, .072), (-.46, -.73, .062)],        # pata de adelante
        [(.30, -.50, .20), (.36, -.80, .115), (.17, -.97, .066), (.15, -1.12, .062)],          # pata de atrás
        [(.38, -.40, .062), (.66, -.36, .048), (.74, -.08, .045), (.57, .15, .045), (.60, .38, .050), (.74, .52, .060)],   # cola
        [(.74, .52, .085), (.92, .78, .015)], [(.72, .54, .075), (.66, .84, .015)], [(.76, .50, .070), (1.02, .54, .015)],
        *zarpa(-.72, .60, 150), *zarpa(-.70, .11, 185), *zarpa(-.55, -.74, 180), *zarpa(.06, -1.16, 185),
    ]
    for a in range(-66, 80, 28):                                                                 # melena, en rizos
        r = np.radians(a)
        L.append([(-.14 + .16 * np.cos(r), .54 + .22 * np.sin(r), .12), (-.12 + .34 * np.cos(r - .2), .54 + .40 * np.sin(r - .2), .040)])
    return _capsulas(x, y, L)


def leon_lejos(x, y):
    """El mismo león para verlo a 25 píxeles, apenas engordado. En crema, lo claro ya se come lo que lo rodea y lo
    frena el contorno; en oscuro, el contorno se suma a la figura."""
    return leon(x, y) - .004


def _enescudo(L):
    o = C.ORIGEN["escudo"]
    return L.p[..., 0] - o[0], L.p[..., 2] - o[2] + C.ZC_ESCUDO


def _remaches(x, z):
    rem = np.zeros_like(x)
    cz = np.linspace(.02, 1, 400)
    cw = C.medio_ancho_escudo(cz) - .007
    pts = np.stack([np.concatenate([cw, -cw[::-1]]), np.concatenate([cz, cz[::-1]]) * C.ALTO_ESCUDO], 1)
    pts = pts[np.abs(pts[:, 0]) > .012]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    for t in np.arange(.02, s[-1], .046):
        q = np.array([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])])
        rem = np.maximum(rem, np.sqrt(np.clip(1 - ((x - q[0]) ** 2 + (z - q[1]) ** 2) / .0042 ** 2, 0, 1)))
    return rem


def r_escudo(L):
    x, z = _enescudo(L)
    L.d = C.distancia_borde_escudo(x, z)
    L.leon = leon(x / .134, (z - .368) / .134) * .134
    L.rem = _remaches(x, z)
    L.h = .0009 * suave(.0012, -.0012, L.leon) + .0012 * (fbm(L.p * [1, 1, .25], 60, 4, 81) - .5) * suave(.013, .016, L.d) + .0030 * L.rem
    L.trazo = .0016


def r_escudo_lejos(L):
    x, z = _enescudo(L)
    L.d = C.distancia_borde_escudo(x, z)
    # estirado a lo alto: la cámara de juego mira 50 grados desde arriba y aplasta el escudo
    # y con aire alrededor: es lo que recorta la figura
    L.leon = leon_lejos(x / .128, (z - .352) / .166) * .140
    L.h = np.zeros_like(x)
    L.trazo = .0052


def _saltado(L, semilla, tajos):
    """Altura de la pintura que falta: ruido, más en los bordes, y tajos de espada. Cada soldado corta a la suya:
    con el corte en 0,8 el escudo está casi nuevo; en 0,5, castigado."""
    x, z = _enescudo(L)
    borde = suave(.05, .012, L.d)
    h = fbm(L.p, 44, 4, semilla) + .13 * borde + .14 * (fbm(L.p, 13, 3, semilla + 9) - .5)
    h = np.clip((h - .45) / .45, 0, 1)
    for cx, cy, a, la, an, nivel in tajos:
        dx, dz = x - cx, z - cy
        s_, t_ = dx * np.cos(a) + dz * np.sin(a), -dx * np.sin(a) + dz * np.cos(a)
        fino = an * np.clip(1 - (s_ / la) ** 2, 0, 1) ** .5
        h = np.maximum(h, nivel * suave(fino + .0016, fino - .0004, np.abs(t_)) * (np.abs(s_) < la))
    return h


TAJOS = (((-.06, .50, .9, .045, .0022, .95), (.07, .33, -.6, .07, .0026, .85), (-.05, .22, 1.2, .04, .0020, .72), (.09, .47, 1.35, .03, .0020, .66), (.02, .41, .2, .035, .0018, .60)),
         ((.05, .52, -.8, .06, .0026, .93), (-.08, .36, .5, .055, .0024, .82), (.03, .25, -1.1, .045, .0020, .74), (-.02, .45, 1.5, .03, .0018, .64), (-.10, .46, -.4, .03, .0020, .58)))


def escudo_frente(L):
    x, z = _enescudo(L)
    n, f = fbm(L.p, 13, 4, 82), fbm(L.p * [1, 1, .3], 70, 4, 83)
    lum = .78 + .22 * (n - .5) + .16 * (f - .5) + .10 * np.clip(L.cv, -1, 1)
    L.color = np.repeat(np.clip(lum, .2, 1)[..., None], 3, -1)
    L.reino = np.ones_like(x)
    L.rug = np.clip(.60 + .25 * (n - .5), .4, .9)
    crema = rgb(.93, .87, .70) * (.90 + .24 * (n - .4) + .10 * (f - .5))[..., None]
    L.poner(suave(.0010, -.0010, L.leon), crema, .58, 0, 0)
    # contorno oscuro por fuera del dibujo: lo separa del color del reino, sea cual sea
    L.poner(suave(-.0006, .0004, L.leon) * suave(L.trazo + .0012, L.trazo, L.leon) * .88, rgb(.14, .09, .06), .7, 0, 0)
    ac = _acero(L, rgb(.60, .61, .62))
    m = suave(.0148, .0138, L.d)
    L.poner(m, ac[0], ac[1] + .06, ac[2], 0)
    barro = _polvo(Lz(L, z - .02), .16, 0, .5)
    L.poner(barro, BARRO, .95, 0, L.reino * (1 - barro))
    L.cota = _saltado(L, 84, TAJOS[0]) * (1 - m)
    L.tinte = _saltado(L, 184, TAJOS[1]) * (1 - m)


class Lz:
    """El mismo lienzo con otra altura, para ensuciar desde la punta del escudo."""

    def __init__(s, L, z):
        s.p = L.p.copy()
        s.p[..., 2] = z


def r_escudo_atras(L):
    x, z = _enescudo(L)
    L.tabla = np.abs(((x + .5) / .052) % 1 - .5)
    L.h = -.0020 * suave(.47, .50, L.tabla) + .0010 * (fbm(L.p * [1, 1, .15], 80, 4, 85) - .5)
    # correas para el brazo y la mano, y almohadilla
    L.correa = np.maximum(suave(.0105, .0090, np.abs(x - .052 - .05 * (z - .36))) * suave(.115, .110, np.abs(z - .37)),
                          suave(.0105, .0090, np.abs(x + .058 + .05 * (z - .36))) * suave(.115, .110, np.abs(z - .37)))
    L.almo = suave(.058, .050, np.maximum(np.abs(x) * 1.1, np.abs(z - .37) * .78))
    L.h += .0045 * L.almo + .0040 * L.correa


def escudo_atras(L):
    f = fbm(L.p * [1, 1, .12], 90, 4, 86)
    n = fbm(L.p, 14, 3, 87)
    L.color = rgb(.42, .29, .175) * (.65 + .55 * f + .25 * n)[..., None] * (1 - .55 * suave(.45, .5, L.tabla))[..., None]
    L.rug = np.full_like(f, .86)
    c = _cuero(L, rgb(.30, .18, .10))
    L.poner(L.almo, c[0] * 1.15, c[1])
    L.poner(L.correa, c[0] * .75, c[1] - .08)


def madera(L):
    f = fbm(L.p * [1, .12, 1], 130, 4, 88)
    n = fbm(L.p, 20, 3, 89)
    L.color = rgb(.43, .265, .145) * (.62 + .6 * f + .25 * n)[..., None] * (1 + .5 * np.clip(L.cv, -.6, .8))[..., None]
    L.rug = np.clip(.62 + .3 * (n - .5), .4, .9)


def r_madera(L):
    L.h = .0010 * (fbm(L.p * [1, .12, 1], 130, 4, 88) - .5)


def cuerda(L):
    L.color = np.ones_like(L.color) * rgb(.72, .64, .48)
    L.rug = np.full_like(L.h, .9)


PINTORES = {
    "sobreveste": (r_sobreveste, sobreveste), "cota_baja": (r_cota, cota), "manto": (r_cota, cota), "manga": (r_manga, manga),
    "yelmo_2": (r_nada, yelmo_2), "yelmo_3": (r_nada, yelmo_3), "escudo_lejos": (r_escudo_lejos, escudo_frente),
    "cabeza": (r_cabeza, cabeza), "yelmo": (r_nada, yelmo), "nasal": (r_nasal, nasal), "antebrazo": (r_manga_tela, manga_tela),
    "mano": (r_guante, guante), "pulgar": (r_cuero, guante), "pierna": (r_lana, calza), "bota": (r_bota, bota_final), "bolsa": (r_bolsa, bolsa),
    "escudo_frente": (r_escudo, escudo_frente), "escudo_atras": (r_escudo_atras, escudo_atras), "escudo_canto": (r_nada, acero),
    "hoja": (r_nada, hoja), "guarda": (r_nada, pomo), "empunadura": (r_mango, cuero_mango), "pomo": (r_nada, pomo),
    "vaina": (r_vaina, vaina), "vaina_mango": (r_nada, vaina_mango), "vaina_guarda": (r_nada, pomo),
    "tablero": (r_madera, madera), "arco": (r_madera, madera), "cuerda": (r_nada, cuerda), "estribo": (r_nada, acero),
}
