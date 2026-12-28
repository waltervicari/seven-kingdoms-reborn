"""Con qué se pinta la gente. Cada pincel devuelve dos funciones, como las del soldado normando (pintura.py): la primera hace el
relieve (L.h) y la segunda el color, la rugosidad, el metal y la máscara. Se usan así:

    tela("reino", [(ruedo(.022), CREMA)])          tela del color del reino con el borde crema
    tela(LINO, [(franjas(8, .3), "reino")])        lino con rayas del reino

Un color es una terna sRGB de 0 a 1, "reino" (lo pone el juego) o "piel". Una zona es una función del lienzo que da de 0 a 1.
Máscara: R = reino, G = piel, B = tela que cambia de tinte de una persona a otra. En la cara: R = bigote, G = pelo, B = barba.
7k-moderno. GPL-3.0-or-later.
"""
import numpy as np
import piezas  # noqa: F401  (deja a mano los módulos del soldado)
import cuerpo as C
import pintura as P
from superficies import campana, fbm, suave

rgb = P.rgb
LINO, CREMA, BLANCO = rgb(.76, .70, .56), rgb(.82, .74, .56), rgb(.88, .86, .80)
PARDO, OSCURO, NEGRO, GRIS = rgb(.36, .26, .17), rgb(.20, .145, .10), rgb(.10, .09, .085), rgb(.50, .50, .48)
CUERO, CUERO_CLARO = rgb(.30, .18, .10), rgb(.50, .33, .19)
ACERO, HIERRO, BRONCE, ORO, COBRE = rgb(.72, .735, .755), rgb(.46, .47, .50), rgb(.78, .57, .27), rgb(.95, .72, .26), rgb(.72, .42, .25)
MADERA, MADERA_CLARA = rgb(.42, .27, .15), rgb(.72, .54, .32)


# ---------------------------------------------------------------- zonas
def ruedo(ancho):
    """El borde de abajo de la pieza."""
    return lambda L: suave(ancho + .003, ancho, L.v * L.sup_largo)


def arriba(ancho):
    return lambda L: suave(ancho + .003, ancho, (1 - L.v) * L.sup_largo)


def bordes(ancho):
    """Los cuatro lados de un paño."""
    return lambda L: suave(ancho + .003, ancho, np.minimum(np.minimum(L.v, 1 - L.v) * L.sup_largo, np.minimum(L.u, 1 - L.u) * L.contorno))


def altura(z0, z1):
    return lambda L: suave(z0 - .0015, z0 + .0015, L.p[..., 2]) * suave(z1 + .0015, z1 - .0015, L.p[..., 2])


def delante(ancho, x=0.0):
    return lambda L: suave(ancho + .003, ancho, np.abs(L.p[..., 0] - x)) * (L.p[..., 1] < 0)


def franjas(n, parte=.5, corre=0.0):
    """Rayas a lo largo de la pieza: n en la vuelta."""
    return lambda L: suave(parte / 2 + .02, parte / 2 - .02, np.abs(((L.u * n + corre) % 1) - .5))


def aros(paso, parte=.5, desde=0.0):
    return lambda L: suave(parte / 2 + .03, parte / 2 - .03, np.abs((((L.v * L.sup_largo - desde) / paso) % 1) - .5))


def bandolera(ancho, signo=1, z=.66, pende=1.15):
    """Tira que cruza el pecho del hombro a la cadera."""
    return lambda L: suave(ancho + .003, ancho, np.abs((L.p[..., 2] - z) - signo * pende * L.p[..., 0] * np.where(L.p[..., 1] < 0, 1, -1)) * .66)


def rombos(n, paso, grueso=.22):
    return lambda L: suave(grueso + .08, grueso, np.abs(np.abs(((L.u * n) % 1) - .5) + np.abs(((L.v * L.sup_largo / paso) % 1) - .5) - .5))


def zigzag(n, paso, grueso=.18):
    return lambda L: suave(grueso + .08, grueso, np.abs(((L.v * L.sup_largo / paso) % 1) - .5 - .5 * (np.abs(((L.u * n) % 1) - .5) * 2 - .5)))


def manchas(escala, corte=.56, semilla=5):
    return lambda L: suave(corte - .02, corte + .02, fbm(L.p, escala, 3, semilla))


def ocelos(escala=30, semilla=3):
    """Manchas de leopardo: anillos partidos."""
    def f(L):
        n = fbm(L.p, escala, 2, semilla)
        return suave(.055, .035, np.abs(n - .60)) * suave(.40, .5, fbm(L.p, escala * 2.2, 2, semilla + 4))
    return f


def y(a, b):
    return lambda L: a(L) * b(L)


def menos(a, b):
    return lambda L: a(L) * (1 - b(L))


# ---------------------------------------------------------------- cómo se junta todo
def _capa(L, m, color, luz, rug, metal=0.0, tinte=0.0):
    m = np.broadcast_to(np.asarray(m, float), luz.shape)
    if isinstance(color, str) and color == "reino":
        L.poner(m, np.repeat(np.clip(.80 * luz, 0, 1)[..., None], 3, -1), rug, metal, 1)
        piel = 0
    elif isinstance(color, str) and color == "reino_oscuro":
        L.poner(m, np.repeat(np.clip(.50 * luz, 0, 1)[..., None], 3, -1), rug, metal, 1)
        piel = 0
    else:
        L.poner(m, np.asarray(color) * luz[..., None], rug, metal, 0)
        piel = 0
    L.cota = L.cota * (1 - m) + piel * m
    L.tinte = L.tinte * (1 - m) + tinte * m


def _luz(L, semilla=21, fuerza=1.0):
    n, f = fbm(L.p, 12, 4, semilla), fbm(L.p, 70, 3, semilla + 1)
    l = 1 + fuerza * (.24 * (n - .5) + .18 * (f - .5) + .34 * np.clip(L.cv_ancha, -1, 1) + .22 * np.clip(L.cv_media, -1, 1) + .10 * np.clip(L.cv, -1, 1))
    return np.clip(l, .3, 1.45)


def _polvo(L, luz, hasta=.26, fuerza=.40):
    b = P._polvo(L, hasta, .02, fuerza)
    L.poner(b, P.BARRO * luz[..., None], .96, 0, L.reino * (1 - b))


def _capas(L, luz, capas, rug):
    for zona, color, *extra in capas:
        k = extra[0] if extra else {}
        l = luz
        if k.get("metal"):
            c, r, me = P._acero(L, np.asarray(color))
            m = zona(L)
            L.poner(m, c, r, me, 0)
            L.cota, L.tinte = L.cota * (1 - m), L.tinte * (1 - m)
            continue
        _capa(L, zona(L), color, l, k.get("rug", rug), 0, k.get("tinte", 0))


def tela(color="reino", capas=(), tinte=0.0, polvo=True, rug=.92, paso=.0044, salta=.0011):
    """salta: cuánto sobresalen las capas (galones, cintos)."""
    def relieve(L):
        L.h = P.tejido(L.p, L.u, L.v, L.sup_largo, paso)
        for zona, *_ in capas:
            L.h = L.h + salta * zona(L)

    def pintar(L):
        luz = _luz(L)
        _capa(L, 1.0, color, luz, rug, 0, tinte)
        _capas(L, luz, capas, rug)
        if polvo:
            _polvo(L, luz)
    return relieve, pintar


def cuero(color=CUERO, capas=(), polvo=True):
    def relieve(L):
        P.r_cuero(L)
        for zona, *_ in capas:
            L.h = L.h + .0014 * zona(L)

    def pintar(L):
        if isinstance(color, str):
            _capa(L, 1.0, color, _luz(L), .6)
        else:
            L.color, L.rug = P._cuero(L, np.asarray(color))
        _capas(L, _luz(L), capas, .7)
        if polvo:
            _polvo(L, _luz(L), .16, .5)
    return relieve, pintar


def metal(tono=ACERO, capas=(), relieve_=None, manchado=1.0):
    def relieve(L):
        L.h = .0008 * (fbm(L.p, 30, 3, 65) - .5)
        if relieve_:
            L.h = L.h + relieve_(L)

    def pintar(L):
        L.color, L.rug, L.metal = P._acero(L, np.asarray(tono))
        L.metal = L.metal * .86
        _capas(L, _luz(L), capas, .7)
    return relieve, pintar


def piel(tono, capas=(), musculo=0.0, bello=0.0):
    """tono: el de la etnia. musculo: relieve de pecho y vientre, para el tronco."""
    tono = np.asarray(tono)

    def relieve(L):
        x, z, f = np.abs(L.p[..., 0]), L.p[..., 2], (L.p[..., 1] < 0) * 1.0
        L.h = .0006 * (fbm(L.p, 60, 3, 73) - .5)
        if musculo:
            m = .0075 * campana(x - .046, .036) * campana(z - .690, .026) * f                    # pectorales
            m -= .0045 * campana(x, .0075) * suave(.56, .60, z) * suave(.725, .70, z) * f       # surco del medio
            m -= .0040 * campana(z - .662 - .10 * x, .0060) * suave(.095, .07, x) * f
            for zz in (.640, .612, .584):
                m += .0034 * campana(x - .020, .013) * campana(z - zz, .010) * f
            m += .0060 * campana(x - .055, .028) * campana(z - .715, .024) * (1 - f)              # omóplatos
            m -= .0050 * campana(x, .010) * suave(.52, .56, z) * suave(.76, .74, z) * (1 - f)
            L.h = L.h + musculo * m
        for zona, *_ in capas:
            L.h = L.h + .0016 * zona(L)

    def pintar(L):
        n, f = fbm(L.p, 24, 4, 74), fbm(L.p, 120, 2, 75)
        luz = np.clip(1 + .14 * (n - .5) + .08 * (f - .5) + .42 * np.clip(L.cv_ancha, -1, .6) + .24 * np.clip(L.cv_media, -1, 1) + .10 * np.clip(L.cv, -1, 1), .4, 1.4)
        L.color = tono * luz[..., None]
        L.rug = np.clip(.56 + .12 * (n - .5), .3, .9)
        L.cota = np.ones_like(luz)
        _capas(L, _luz(L), capas, .85)
        _polvo(L, luz, .10, .35)
    return relieve, pintar


def laminillas(tono=ACERO, n=16, paso=.034, cordon=OSCURO, metalico=True, capas=()):
    """Chapitas atadas con cordón, en hileras que se montan de abajo arriba."""
    def zonas(L):
        t = L.v * L.sup_largo / paso
        fila = np.floor(t)
        q = (L.u * n + .5 * np.mod(fila, 2)) % 1
        return t - fila, q

    def relieve(L):
        s, q = zonas(L)
        L.h = .0042 * (1 - s) + .0016 * suave(0, .14, q) * suave(1, .86, q) - .0022 * suave(.07, .0, s)

    def pintar(L):
        s, q = zonas(L)
        if metalico:
            L.color, L.rug, L.metal = P._acero(L, np.asarray(tono))
            L.metal = L.metal * .8
        else:
            L.color, L.rug = P._cuero(L, np.asarray(tono)) if not isinstance(tono, str) else (L.color, L.rug)
            if isinstance(tono, str):
                _capa(L, 1.0, tono, _luz(L) * (.72 + .45 * (1 - s)), .55)
        borde = np.maximum(suave(.09, .02, s), np.maximum(suave(.07, .02, q), suave(.93, .98, q)))
        L.color = L.color * (1 - .62 * borde)[..., None]
        ata = campana((s - .66) * paso, .0034) * np.maximum(campana(q - .32, .055), campana(q - .68, .055))
        _capa(L, np.clip(ata * 1.4, 0, 1), cordon, _luz(L), .9)
        _capas(L, _luz(L), capas, .8)
    return relieve, pintar


def escamas(tono=BRONCE, n=18, paso=.026, metalico=True, capas=()):
    def forma(L):
        h = np.zeros(L.u.shape)
        t = L.v * L.sup_largo / paso
        for df in (0, 1):
            fila = np.floor(t) + df
            q = ((L.u * n + .5 * np.mod(fila, 2)) % 1 - .5) * 2
            s = t - fila + 1                                   # 0 en la punta de abajo, crece hacia arriba
            r = np.hypot(q * .95, np.minimum(s - .72, 0) / .72)
            h = np.maximum(h, (r < 1) * (1.1 - .30 * s) * suave(1.0, .86, r))
        return h

    def relieve(L):
        L.f = forma(L)
        L.h = .0052 * L.f

    def pintar(L):
        if isinstance(tono, str):
            _capa(L, 1.0, tono, _luz(L), .6)
        elif metalico:
            L.color, L.rug, L.metal = P._acero(L, np.asarray(tono))
            L.metal = L.metal * .8
        else:
            _capa(L, 1.0, tono, _luz(L), .8)
        L.color = L.color * np.clip(.35 + .85 * L.f, .3, 1.15)[..., None]
        _capas(L, _luz(L), capas, .8)
    return relieve, pintar


def pelaje(tono=PARDO, capas=(), largo=1.0):
    def relieve(L):
        L.m = fbm(L.p * [1, 1, .28], 95, 3, 45)
        L.h = .0075 * largo * (L.m - .5) + .010 * largo * (fbm(L.p, 26, 3, 46) - .5)

    def pintar(L):
        luz = np.clip(_luz(L) * (.55 + .95 * L.m), .25, 1.6)
        _capa(L, 1.0, tono, luz, .95)
        _capas(L, luz, capas, .95)
    return relieve, pintar


def plumas(colores, n=22, filas=2.0, punta=None):
    """Plumas a lo largo de la pieza (v), con su raquis; los colores se turnan."""
    def partes(L):
        fila = np.floor(L.v * filas)
        c = L.u * n + .5 * np.mod(fila, 2)
        return np.floor(c), (c % 1 - .5) * 2, L.v * filas - fila

    def relieve(L):
        _, q, s = partes(L)
        L.h = .0050 * (1 - q * q) + .0026 * campana(q, .10) - .0030 * suave(.10, 0, s) + .0010 * np.sin((s * 22 + np.abs(q) * 6) * 3.1)

    def pintar(L):
        i, q, s = partes(L)
        luz = _luz(L) * (.62 + .5 * (1 - q * q)) * (.80 + .35 * s)
        cual = np.mod(i, len(colores)).astype(int)
        for k, c in enumerate(colores):
            _capa(L, (cual == k) * 1.0, c, luz, .7)
        if punta is not None:
            _capa(L, suave(.70, .80, s if filas <= 1.01 else 1 - s), punta, luz, .7)
        L.color = L.color * (1 + .35 * campana(q, .10))[..., None]
    return relieve, pintar


def paja(tono=(.74, .60, .34), capas=(), trenza=0):
    """Paja, junco o fleco de fibra. trenza: cuántas tiras cruzadas a la vuelta (canasto, sombrero)."""
    def relieve(L):
        if trenza:
            a, b = L.u * trenza, L.v * L.sup_largo * trenza / np.maximum(L.contorno.mean(), 1e-3)
            L.m = .5 + .5 * np.sin(2 * np.pi * a) * np.sign(np.sin(2 * np.pi * b * 1.0)) * np.abs(np.sin(2 * np.pi * b))
        else:
            L.m = .5 + .5 * np.sin(L.u * 260 + 7 * fbm(L.p, 14, 2, 9) * 3)
        L.h = .0034 * (L.m - .5)

    def pintar(L):
        luz = _luz(L) * (.66 + .5 * L.m)
        _capa(L, 1.0, tono, luz, .9)
        _capas(L, luz, capas, .9)
    return relieve, pintar


def madera(tono=MADERA, capas=(), veta=(1, 1, .1)):
    def relieve(L):
        L.m = fbm(L.p * np.array(veta), 110, 4, 88)
        L.h = .0014 * (L.m - .5)

    def pintar(L):
        luz = np.clip((.62 + .72 * L.m) * (1 + .4 * np.clip(L.cv, -.6, .8)), .3, 1.5)
        _capa(L, 1.0, tono, luz, .72)
        _capas(L, luz, capas, .7)
    return relieve, pintar


def mineral(tono=(.42, .36, .33), brillo=COBRE):
    def relieve(L):
        L.m = fbm(L.p, 34, 3, 17)
        L.h = .022 * (np.abs(L.m - .5) * 2)

    def pintar(L):
        luz = np.clip(.55 + 1.1 * L.m, .3, 1.5)
        _capa(L, 1.0, tono, luz, .85)
        _capa(L, suave(.54, .60, fbm(L.p, 60, 3, 19)), brillo, luz * 1.25, .45, .6)
    return relieve, pintar


def color(tono, rug=.8, metal_=0.0):
    """Un color parejo, apenas variado: lo chico."""
    def relieve(L):
        L.h = .0006 * (fbm(L.p, 60, 3, 33) - .5)

    def pintar(L):
        _capa(L, 1.0, tono, _luz(L, fuerza=.6), rug, metal_)
    return relieve, pintar


def pelo(largo=1.0):
    """Pelo, melena o barba: guarda sólo la luz de cada mechón; el color es el de cada persona (clases PELO y BARBA)."""
    def relieve(L):
        L.m = np.clip(.5 + .5 * np.sin(L.u * 150 + 9 * fbm(L.p, 24, 3, 71)) * .7 + .5 * (fbm(L.p * [1, 1, .4], 80, 3, 76) - .5), 0, 1)
        L.h = .0055 * largo * (L.m - .5) + .008 * largo * (fbm(L.p, 22, 3, 47) - .5)

    def pintar(L):
        l = np.clip((.30 + .60 * L.m) * (1 + .5 * np.clip(L.cv_ancha, -1, 1)), .1, 1)
        L.color = np.repeat(l[..., None], 3, -1)
        L.rug = np.full_like(l, .78)
    return relieve, pintar


class Pincel(tuple):
    """El de la cara, que además dice de qué tono es: el pescuezo va igual."""


def cara(tono, corte="corto", pintada=None):
    """corte: por dónde nace el pelo pintado: corto, rapado (sin pelo), coronilla (sólo un rodete arriba: el resto, afeitado) o tapado."""
    tono = np.asarray(tono)
    nace = {"corto": (.905, .30), "tapado": (.895, .30), "coronilla": (.935, .10), "rapado": (2.0, 0)}[corte]

    def relieve(L):
        x, z, y_ = L.p[..., 0], L.p[..., 2], L.p[..., 1]
        ax = np.abs(x)
        an = np.arctan2(x, .90 - z)
        mech = (np.sin(an * 150 + 26 * fbm(L.p, 38, 3, 71)) * .5 + .5) * .55 + .6 * fbm(L.p, 190, 2, 76)
        n = fbm(L.p, 45, 3, 72)
        fr = suave(.012, -.018, y_)
        bigote = suave(.0065, .0030, np.abs(z - (.8455 - .16 * ax - 7 * ax ** 2))) * suave(.026, .019, ax) * fr
        barba = np.maximum(suave(.8395, .8330, z - .9 * np.maximum(ax - .012, 0)), suave(.028, .036, ax) * suave(.876, .860, z)) * suave(.030, -.002, y_)
        barba *= 1 - suave(.0052, .0030, np.hypot(ax * .42, z - .8372))
        barba *= suave(.800, .808, z)
        corte_ = suave(.15, .45, n + .25)
        m = .45 + .55 * np.clip(mech * .9, 0, 1)
        L.bigote, L.barba = bigote * corte_ * m, barba * corte_ * m
        # el pelo nace arriba de la frente, baja por las sienes y tapa la nuca
        linea = nace[0] - nace[1] * np.clip(y_ + .030, 0, .20) + .006 * (n - .5)
        L.pelo = suave(linea - .003, linea + .003, z) * (.45 + .55 * np.clip(mech, 0, 1)) * (1 - campana(ax - .058, .010) * campana(z - .862, .020))
        L.cejas = suave(.0040, .0020, np.abs(z - (.8872 + .09 * ax - 2.6 * ax ** 2))) * suave(.030, .025, ax) * suave(.004, .007, ax) * fr
        L.h = .0004 * (fbm(L.p, 160, 2, 73) - .5) + (.0020 + .0013 * (mech - .5)) * np.clip(bigote + barba, 0, 1) * corte_ + .0014 * L.cejas + .0050 * L.pelo
        ex, ez = ax - .0180, z - (.8735 + .05 * (ax - .018))
        ojo = (ex / .0086) ** 2 + (ez / np.where(ez > 0, .0035, .0031)) ** 2
        L.ojo = suave(1.05, .92, ojo) * fr
        L.parpado = campana(np.sqrt(ojo) - 1.13, .14) * fr
        L.h += .0010 * L.parpado - .0006 * L.ojo
        L.iris = np.hypot(ax - .0178, z - .8737)

    def pintar(L):
        x, z, y_ = L.p[..., 0], L.p[..., 2], L.p[..., 1]
        ax = np.abs(x)
        fr = suave(.012, -.018, y_)
        n, f = fbm(L.p, 30, 4, 74), fbm(L.p, 150, 2, 75)
        c = tono * (.92 + .16 * n + .10 * (f - .5))[..., None]
        rojo = (campana(ax - .030, .013) * campana(z - .858, .011) * .8 + campana(ax, .009) * campana(z - .852, .009) * .9) * fr
        c = P.mez(c, tono * [1.02, .74, .72], np.clip(rojo, 0, 1) * .5)
        c = P.mez(c, tono * [.66, .55, .52], np.clip(campana(ax - .018, .012) * campana(z - .872, .0085), 0, 1) * .55 * fr)
        c = P.mez(c, tono * [.84, .56, .60], campana(ax, .0110) * campana(z - .8372, .0036) * .8 * fr)
        c = P.mez(c, tono * [.38, .26, .26], campana(ax, .0125) * campana(z - .8372, .0009) * .8 * fr)
        c = c * (1 + .40 * np.clip(L.cv_ancha, -1, .5) + .20 * np.clip(L.cv, -1, .6))[..., None]
        c = P.mez(c, rgb(.12, .08, .055), L.cejas * .9)
        ojo = P.mez(rgb(.72, .67, .61), rgb(.15, .10, .07), suave(.0044, .0037, L.iris))
        ojo = P.mez(ojo, rgb(.03, .03, .03), suave(.0022, .0016, L.iris))
        c = P.mez(c, tono * [.30, .23, .22], np.clip(L.parpado * .95 * suave(-.004, .001, z - .8735) + L.parpado * .4, 0, 1))
        L.color = P.mez(c, ojo, L.ojo)
        L.rug = .56 + .1 * (n - .5) - .28 * L.ojo
        L.reino, L.cota, L.tinte = L.bigote, L.pelo, L.barba
        if pintada:
            for zona, col in pintada:
                m = zona(L)
                L.color = P.mez(L.color, np.asarray(col), m)
                L.reino, L.cota, L.tinte = L.reino * (1 - m), L.cota * (1 - m), L.tinte * (1 - m)
    r = Pincel((relieve, pintar))
    r.tono = tono
    return r
