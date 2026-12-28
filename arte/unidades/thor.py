"""Thor, el dios de los vikingos. El dibujo del mapa: un gigante de hombros enormes parado en una nube de tormenta, la melena y la barba anaranjadas que le tapan el pecho, dos
correas del color del reino cruzadas, un faldellín pardo y Mjölnir en la derecha. La lámina: el casco liso con cuernos largos, los ojos encendidos, el medallón de oro donde se
cruzan las correas, las muñecas vendadas, el faldellín de piel de oso en jirones y el martillo de dos cabezas que revienta de luz.

El cuerpo y la cara son de MakeHuman, con el esqueleto y las poses de arte/personas (ver su LEEME: la base humana no está en el repositorio); lo demás se hace acá. Lo corre
construir.sh con arte/personas/blender.sh. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
antes = set(sys.modules)
sys.path.insert(0, str(AQUI.parent / "personas"))
import base  # noqa: E402
import cuerpo as CU  # noqa: E402
import esqueleto as E  # noqa: E402
import numpy as np  # noqa: E402
import piel as PI  # noqa: E402
import pose as PO  # noqa: E402

dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
FICHA = dict(nombre="thor", origen=dict(caucasian=1), edad=.62, musculo=1.0, peso=.40, proporciones=.85, alto=.9, asimetria=.25, mirada=(0, 2), gesto=dict(cejas_abajo=.75, entrecierra=.35),
             rasgos={"head-scale-horiz-incr": .25, "head-square": .75, "eyebrows-trans-down": .55, "eyebrows-trans-forward": .85, "nose-scale-vert-decr": .15, "nose-width2-incr": .30, "nose-hump-incr": .45, "nose-volume-incr": .30,
                     "chin-width-incr": .70, "chin-bones-incr": .50, "chin-prominent-incr": .4, **dos("cheek-bones-incr", .70)},
             piel="middleage_caucasian_male", tez="#a8775a", rubor=.40, curtido=.62, ojeras=.30, relieve=1.3, ojos="grey", iris="#c03018", pelo_color="#a04a18", cejas_forma=dict(grosor=2.0, arco=.2, interno=0, fuerza=1.0, color="#7a3410"),
             sombra_barba=dict(completa=1.0, bigote=1.0), barba_color="#8a3c14")
if __name__ == "__main__":
    PERSONA = CU.hacer(FICHA)
    # MakeHuman no llega a un dios: los hombros, el pecho, el cuello y los brazos se hinchan todavía más, parejo con los pesos
    _mas = {"clavicula": .016, "brazo": .009, "antebrazo": .007, "pecho": .012, "columna": .002, "cuello": .012, "muslo": .010, "pierna": .009, "mano": .005, "dedos": .003, "yemas": .002, "pulgar": .003}
    _m = PERSONA.malla
    _k = sum(_m["W"][:, i] * _mas.get(n.rsplit("_", 1)[0] if n[-2:] in ("_i", "_d") else n, 0) for i, n in enumerate(CU.NOMBRES))
    _m["V"] = _m["V"] + _m["N"] * _k[:, None]
    CARA_COLOR, CARA_NORMAL = PERSONA.cara.piel()
    _foto = PI.imagen(base.uno(f"skins/{FICHA['piel']}/{PI._foto(FICHA['piel'])}"))[..., :3]
    _foto = PI.srgb(PI.lineal(_foto) * PERSONA.cara.tono())
    _tez = PI.lineal([int(FICHA["tez"][i:i + 2], 16) / 255 for i in (1, 3, 5)])
    CUERPO_COLOR = PI.srgb(PI.lineal(_foto) * _tez / PI._pecho(_foto) * 1.15)
# lo de personas ya hizo lo suyo: su malla.py se llama igual que la de los edificios, que es la que usa el taller
for n in set(sys.modules) - antes:
    f = getattr(sys.modules[n], "__file__", None) or ""
    if f.startswith(str(AQUI.parent / "personas")):
        del sys.modules[n]
sys.path = [p for p in sys.path if p != str(AQUI.parent / "personas")]
sys.path.insert(0, str(AQUI))

import cielo as C  # noqa: E402
import thor_taller as TT  # noqa: E402
from cielo import M, Piel, bola, cano, celdas, curva, mez, rgb, ruido, suave, unidad  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

C.LADO = 2048
A = np.array
TALLA, SUBE = 1.62, .20                                    # lo que mide de los pies a la coronilla, y a qué altura pisa: en la panza de la nube


def gigante(P):
    """De la persona al gigante de la lámina, igual para el cuerpo, los huesos y lo que lleva puesto: el tronco más largo, los hombros más anchos y la cabeza más chica."""
    P = np.asarray(P, float)
    x, z = np.abs(P[..., 0]), P[..., 2]
    brazo = suave(.17, .24, x)                             # el brazo entero acompaña al hombro
    k = suave(.830, .870, z) * (1 - brazo)
    Q = P + (A((0, -.005, .845)) - P) * (.09 * k)[..., None]
    Q = Q + A((1.0, 0, 0)) * (np.sign(P[..., 0]) * .013 * suave(.05, .17, x) * np.maximum(suave(.64, .74, z), brazo))[..., None]
    return Q + A((0, 0, 1.0)) * (.036 * np.maximum(suave(.605, .715, z), brazo))[..., None]


mundo = lambda P: gigante(P) * TALLA + [0, 0, SUBE]


def persona(Q):
    """Lo contrario de mundo()."""
    Q = (np.asarray(Q, float) - [0, 0, SUBE]) / TALLA
    P = Q.copy()
    for _ in range(14):
        P = P + (Q - gigante(P))
    return P


if __name__ == "__main__":
    # el músculo se esculpe exagerando el que ya tiene; las manos, los pies y la cabeza, casi nada
    _z, _x = _m["V"][:, 2], np.abs(_m["V"][:, 0])
    # la cintura más angosta y el pecho más ancho que los de MakeHuman: la espalda en V de la lámina
    _tro = 1 - suave(.17, .24, _x) * (_z > .55)
    _ang = 1 - .17 * suave(.50, .60, _z) * suave(.70, .64, _z) + .07 * suave(.68, .76, _z) * suave(.86, .80, _z)
    _m["V"] = _m["V"] * A([1, 1, 1]) + np.stack([_m["V"][:, 0] * (_ang - 1), (_m["V"][:, 1] - .004) * (_ang - 1) * .8, _z * 0], 1) * _tro[:, None]
    _de = suave(.86, .82, _z) * suave(.05, .12, _z) * (1 - suave(.44, .48, _x)) + .12
    _m["V"], _ = TT.esculpir(_m["V"], _m["T"], _m["N"], .42 * _de, vueltas=26)
    _m["N"] = M.normales(_m["V"], _m["T"])
    # los surcos que separan un músculo de otro en el brazo y en el antebrazo: MakeHuman los deja lisos
    _surco = np.zeros(len(_z))
    for _s in (1, -1):
        _q = _m["V"] * A([_s, 1, 1])
        for _a, _b, _que in ((E.HOMBRO, E.CODO, "brazo"), (E.CODO, E.MUNECA, "antebrazo")):
            _a, _b = np.abs(A(_a, float)) * [1, np.sign(_a[1]), 1], np.abs(A(_b, float)) * [1, np.sign(_b[1]), 1]
            _e = unidad(_b - _a)
            _t = ((_q - _a) @ _e) / np.linalg.norm(_b - _a)
            _r = _q - _a - np.outer((_q - _a) @ _e, _e)
            _af = unidad(np.cross(_e, (0, 1, 0)))              # hacia afuera y arriba del brazo
            _af = _af * np.sign(_af[2])
            _g = np.degrees(np.arctan2(_r @ _af, -_r[:, 1]))   # 0 adelante, 90 afuera, 180 atrás, -90 adentro
            _lejos = lambda g, c: np.abs((g - c + 180) % 360 - 180)
            _en = (np.linalg.norm(_r, axis=1) < .11) * (_q[:, 0] > .10)
            if _que == "brazo":                                 # el hombro termina en punta; de ahí para abajo, el bíceps adelante y el tríceps atrás
                _k = suave(.055, .015, np.abs(_t - .56 + .30 * _lejos(_g, 95) / 90)) * suave(120, 95, _lejos(_g, 95))
                _k = np.maximum(_k, suave(17, 4, np.minimum(_lejos(_g, 78), _lejos(_g, -75))) * suave(.40, .55, _t) * suave(1.0, .86, _t))
                _k = np.maximum(_k, .7 * suave(15, 4, _lejos(_g, 165)) * suave(.38, .5, _t) * suave(.86, .74, _t))
            else:
                _k = np.maximum(suave(16, 4, _lejos(_g, 40 + 50 * _t)), .8 * suave(14, 4, _lejos(_g, 130 - 20 * _t))) * suave(.04, .16, _t) * suave(.62, .45, _t)
            _surco = np.maximum(_surco, _k * _en)
    _m["V"] = _m["V"] - _m["N"] * (.0034 * _surco)[:, None]
    _m["N"] = M.normales(_m["V"], _m["T"])
    _co = np.abs(A(E.CODO, float)) * [1, np.sign(E.CODO[1]), 1]      # el pliegue del codo, que en MakeHuman es un tajo
    _k = suave(.085, .030, np.linalg.norm(_m["V"] * A([1, 1, 1]) * np.stack([np.sign(_m["V"][:, 0]), _z * 0 + 1, _z * 0 + 1], 1) - _co, axis=1))[:, None]
    _m["V"] = _m["V"] * (1 - .85 * _k) + TT.alisar(_m["V"], _m["T"], 14) * .85 * _k
    _m["N"] = M.normales(_m["V"], _m["T"])
    _m["V"], _alto = TT.esculpir(_m["V"], _m["T"], _m["N"], .8 * _de, vueltas=7, tope=.006)
    _m["N"] = M.normales(_m["V"], _m["T"])
    MUSCULO, _hay = M.raster(_m["UV"], _alto[_m["T"]][..., None], 1024)
    MUSCULO = M.difuminar(M.rellenar(MUSCULO, _hay, 8), 2)
    # lo que en la foto de la piel es un pliegue o un poro, también en el relieve
    fino = lambda im: (lambda l: np.clip((l - M.difuminar(l, max(im.shape[0] // 340, 2))) * 9, -1, 1))((np.asarray(im, float)[..., :3] @ A([.3, .5, .2]))[..., None])
    CUERPO_FINO, CARA_FINA = fino(CUERPO_COLOR), fino(np.asarray(CARA_COLOR, float))
NO = {"espada", "escudo", "ballesta", "vaina", "vaina_mango", "capa", "capa_baja"}
CAB = {n: np.asarray(h[0], float) for n, h in E.HUESOS.items() if n not in NO}
PADRE = {n: E.HUESOS[n][2] for n in CAB}
# el martillo, en la mano derecha: el mango sale por el pulgar
EJE, GOLPEA = unidad(E.EJE_MANGO), unidad(E.DIR_MANO - E.EJE_MANGO * np.dot(E.DIR_MANO, E.EJE_MANGO))
CABEZA_M = E.MANGO + EJE * .270
HUESOS = {n: (tuple(mundo(p)), PADRE[n] if PADRE[n] != "raiz" else None) for n, p in CAB.items() if n != "raiz"}
HUESOS["martillo"] = (tuple(mundo(CABEZA_M)), "mano_d")
HUESOS["nube"] = ((0, 0, .12), None)
# lo que se mueve después que él: la barba, y las dos trenzas que le caen adelante
HUESOS["barba"] = (tuple(mundo((0, -.075, .862))), "cabeza")
TRENZAS = {"i": A((.074, -.062, .868)), "d": A((-.074, -.062, .868))}
for _l, _p in TRENZAS.items():
    HUESOS["trenza_" + _l] = (tuple(mundo(_p)), "cabeza")

ORO, HIERRO, CUERO_, HUESO_ = rgb(206, 150, 62), rgb(132, 136, 142), rgb(74, 48, 32), rgb(206, 190, 158)


# ---------------------------------------------------------------- pinturas
def piel(q):
    uv, P = q.uv, q.P
    p = persona(P)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    k = suave(.843, .858, z) * (uv[:, 0] > .60)
    c = mez(M.muestra(CUERPO_COLOR, uv), M.muestra(np.asarray(CARA_COLOR, float), uv), k)
    foto = mez(M.muestra(CUERPO_FINO, uv)[:, 0], M.muestra(CARA_FINA, uv)[:, 0], k)
    mus = M.muestra(MUSCULO, uv)[:, 0]                      # 1 en lo alto del músculo, -1 en el surco
    m1, m2, m3 = ruido(P, .34, 3, 2), ruido(P, .10, 5, 3), ruido(P, .022, 7, 2)
    # el surco, más hondo y más colorado; el lomo, curtido por el sol y con brillo de sudor
    c = c * mez(rgb(188, 128, 104), rgb(255, 255, 255), suave(-.85, .10, mus))
    c = mez(c, c * rgb(255, 236, 206) + .035, .55 * suave(.1, .9, mus))
    c = c * (1 + .07 * m1 + .06 * m2 + .045 * m3)[:, None]
    sol = suave(.70, .80, z) * suave(.10, .20, x) * (1 - k)      # hombros y antebrazos quemados, pecas
    brazo = suave(.21, .26, x) * (1 - k)
    c = mez(c, c * rgb(255, 205, 178), .55 * np.maximum(sol, .75 * brazo))
    e, i = celdas(P, .016, 71)
    peca = (i > .70) * suave(.30, .75, e) * np.clip(sol + .55 * brazo, 0, 1) * suave(-.1, .5, m2)
    c = mez(c, c * rgb(176, 116, 84), .60 * peca)
    rojo = suave(-.2, .6, ruido(P, .16, 9)) * (suave(.40, .44, x) + suave(.10, .05, np.abs(z - .29)) * (z < .4) + .5 * suave(.06, .03, z))      # nudillos, rodillas, pies
    c = mez(c, c * rgb(255, 184, 164), .5 * np.clip(rojo, 0, 1))
    # las venas del antebrazo y del bíceps: un relieve ramificado, apenas azulado
    vena = suave(.13, .02, np.abs(ruido(P * [1, 1, 1], .085, 15, 2))) * suave(.23, .30, x) * suave(.46, .40, x) * suave(-.5, .1, mus) * (1 - k)
    c = mez(c, c * rgb(198, 196, 206), .40 * vena)
    # el vello: del pecho, del vientre y de los brazos, pelo por pelo
    pecho = suave(.655, .735, z) * suave(.80, .765, z) * suave(-.02, -.08, y) * suave(.15, .05, x) + .8 * suave(.028, .010, x) * suave(.60, .62, z) * suave(.74, .68, z) * (y < 0)
    pelo = np.clip(pecho + .42 * suave(.27, .33, x) + .45 * suave(.36, .26, z) * suave(.06, .10, z), 0, 1) * (1 - k)
    hebra = suave(.45, .80, ruido(P * [1, 1, .22] + .012 * m2[:, None], .0085, 17)) * suave(-.6, .2, m2 + .3)
    c = mez(c, rgb(134, 62, 26), .75 * pelo * hebra)
    # cicatrices de guerra
    cic = np.zeros(len(P))
    for a, b in (((.055, .742), (.135, .690)), ((-.120, .660), (-.070, .628)), ((-.125, .672), (-.080, .640))):
        t = p[:, 0], p[:, 2]
        cic = np.maximum(cic, suave(.0042, .0014, TT.segmento(t[0], t[1] + .004 * np.sin(p[:, 0] * 90), a, b)) * (y < -.02))
    cic = cic * (1 - k)
    c = mez(c, rgb(214, 156, 138), .75 * cic)
    # el tizne de la tormenta, de la pantorrilla para abajo y en los pliegues
    c = mez(c, c * rgb(255, 226, 204) * 1.28, .8 * k)
    mugre = .55 * suave(.20, .02, z) * suave(-.5, .5, m2) + .22 * suave(.35, .8, ruido(P, .055, 19, 3)) * (1 - k)
    c = mez(c, c * rgb(120, 104, 98), mugre)
    # la cara: la frente y los pómulos al sol, la cuenca hundida
    cuenca = k * suave(.030, .012, np.hypot(x - .034, (z - .905) * 1.4)) * (y < -.04)
    c = mez(c, c * rgb(170, 104, 84), .50 * cuenca)
    ade = suave(-.02, -.05, y) * (1 - k)
    alba = suave(.0075, .001, x) * suave(.585, .61, z) * suave(.775, .75, z)
    panza = np.maximum.reduce([suave(.0070, .0010, np.abs(z - h - .10 * x)) for h in (.630, .662, .694)]) * suave(.052, .040, x)
    recto = suave(.0080, .0015, np.abs(x - .054 + .25 * np.abs(z - .66))) * suave(.60, .62, z) * suave(.715, .70, z)
    pectoral = .55 * suave(.0170, .0015, np.abs(z - .716 - .9 * np.clip(x - .055, 0, 1) ** 1.6 * 6)) * suave(.012, .03, x) * suave(.135, .115, x)
    surco = np.maximum.reduce([.8 * alba, .7 * panza, .75 * recto, pectoral]) * ade
    fibra = ruido(np.stack([p[:, 0] * 60 + z * 25, z * 7, y * 9], 1), 1.0, 91, 2) * suave(-.2, .6, mus) * (1 - k)
    c = c * (1 - .24 * surco)[:, None] * mez(rgb(255, 255, 255), rgb(255, 214, 200), surco)
    poro = celdas(P, .0075, 73)[0]
    alto = .0008 * foto + .0002 * suave(0, .5, poro) + .0002 * m3 + .0022 * vena + .0018 * cic + .0009 * pelo * hebra - .0035 * surco + .0012 * mus + .0010 * fibra
    sudor = suave(.0, .8, mus) * suave(-.4, .5, m1)
    return Piel(np.clip(c, 0, 1), alto, rug=.66 - .13 * sudor + .10 * mugre + .05 * foto + .08 * k, pasa=.10 + .55 * suave(.875, .915, z) * suave(.072, .082, x) * k)


def ojo(q):
    c = M.muestra(PERSONA.ojos["imagen"][..., :3], q.uv)
    o = mundo(PERSONA.ojos["V"])
    lado = np.sign(q.P[:, 0])
    medio = A([(o[np.sign(o[:, 0]) == s].min(0) + o[np.sign(o[:, 0]) == s].max(0)) / 2 for s in (-1, 1)])[(lado > 0).astype(int)]
    d = -unidad(q.P - medio)[:, 1]                          # encendidos, como en la lámina y en el ícono: brasa en el borde, blanca en el medio
    iris, medio_ = suave(.74, .84, d), suave(.95, .995, d)
    c = mez(mez(c * .8, rgb(255, 48, 12), iris), rgb(255, 170, 70), medio_)
    return Piel(c, rug=.10, brilla=.04 + .80 * iris + .16 * medio_)


ANCHO = lambda v: np.interp(v, [0, .25, .5, .75, 1], [0, .08, .5, .92, 1])      # las filas de faja() están juntas en el canto


def cuero(tono=CUERO_, reino=0.0, ribete=True, tachas=0, largo=1.0):
    def f(q):
        u, v = q.uv[:, 0] * caja["largo"], (ANCHO(q.uv[:, 1]) - .5) * caja["ancho"]
        an = caja["ancho"] / 2
        e, i = celdas(q.P, .016, 21)
        g, gr, fino = ruido(q.P, .11, 22, 3), ruido(q.P, .022, 24, 2), ruido(q.P * [1, 1, 1], .005, 25)
        canto = an - np.abs(v)
        borde = suave(.011, .006, canto) * ribete
        raja = suave(.10, .0, np.abs(ruido(q.P, .035, 23, 2))) * suave(0, .5, g)
        gasta = np.clip(suave(.010, .002, canto) * suave(-.5, .3, gr) + .55 * raja + .35 * suave(.2, .7, gr), 0, 1)
        l = .80 + .22 * g + .09 * i + .10 * gr + .05 * fino
        base = np.full((len(u), 3), .46) if reino else np.broadcast_to(tono, (len(u), 3))
        c = base * (l * (.74 + .26 * suave(0, .25, e)))[:, None]
        c = mez(c, base * 1.55 + .06, .50 * gasta)
        surco = suave(.0045, .0015, np.abs(canto - .0165)) * ribete
        paso = (u / .024) % 1
        puntada = surco * suave(.10, .20, paso) * suave(.90, .80, paso)
        c = mez(c * (1 - .45 * surco)[:, None], rgb(206, 176, 126) * (.8 + .3 * fino)[:, None], puntada)
        alto = .0011 * suave(0, .4, e) + .0026 * borde - .0016 * surco + .0024 * puntada + .0009 * gr - .0014 * raja
        metal, rug = np.zeros(len(u)), .66 - .14 * gasta + .06 * gr
        if tachas:
            x = ((u / caja["largo"] * tachas) % 1 - .5) * caja["largo"] / tachas
            d = np.hypot(x, v) / .0150
            t, aro = suave(1.04, .94, d), suave(.10, .03, np.abs(d - 1.22))
            c, metal = mez(c, ORO * (.62 + .40 * suave(1, .2, d) + .18 * gr)[:, None], t), t
            c = c * (1 - .55 * suave(1.45, 1.0, d) * (1 - t))[:, None]
            alto, rug = alto + .0090 * np.sqrt(np.clip(1 - d ** 2, 0, 1)) + .0008 * aro, rug * (1 - t) + .34 * t
        return Piel(c, alto, rug=rug, metal=metal * .9, reino=reino * (1 - (metal > .2)) * (1 - .9 * puntada))
    caja = {"largo": 1.0, "ancho": .05}                       # lo dice faja(), que es la que sabe cuánto mide
    f.caja = caja
    return f


def venda(q):
    u, v = q.uv[:, 0], q.uv[:, 1]
    cruz = u * 7.5 + v * 1.0 + .10 * np.sin(v * 6.283 * 2 + 1)
    s, n = cruz % 1, np.floor(cruz)
    a = C._azar3(np.stack([n, n, n], 1), 4)
    trama = np.sin(q.P[:, 2] * 1150 + n) * np.sin((q.P[:, 0] + q.P[:, 1] * .7) * 1300)
    g, gr = ruido(q.P, .05, 4, 3), ruido(q.P, .012, 5, 2)
    c = mez(rgb(150, 122, 88), rgb(204, 184, 148), a[:, 0]) * (.86 + .07 * trama + .16 * g + .08 * gr)[:, None]
    c = mez(c, rgb(104, 62, 44), .55 * suave(.25, .75, ruido(q.P, .045, 6, 2)))      # sudor y sangre vieja
    c = mez(c * .34, c, suave(.0, .14, s) * suave(1.0, .95, s))
    return Piel(c, .0075 * suave(0, .22, s) * (1 - .45 * s) + .0007 * trama + .0010 * gr, rug=.90, pasa=.12)


def piel_de_oso(q):
    P = q.P
    h = ruido(P * [1, 1, .16], .010, 31, 2)
    m = ruido(P * [1, 1, .30], .060, 32, 2)
    c = mez(rgb(30, 21, 16), rgb(92, 64, 44), suave(-.6, .8, h + m * .6))
    return Piel(c, .003 * h + .008 * m, rug=.92)


def fierro(q):
    """El casco: hierro viejo, batido a martillo, con óxido en lo hondo y el canto gastado."""
    P = q.P
    g, gr = ruido(P, .10, 41, 3), ruido(P, .014, 47, 2)
    gol, tono = celdas(P, .034, 42)
    raya = suave(.62, .9, ruido(P * [1, .15, 1], .007, 43)) + suave(.66, .9, ruido(P * [.15, 1, 1], .007, 48))
    c = rgb(104, 96, 88) * (.60 + .22 * g + .22 * suave(0, .7, gol) + .12 * tono + .08 * gr)[:, None]
    oxido = suave(.10, .70, ruido(P, .075, 44, 3) + .25 * (1 - suave(0, .4, gol)) + .15 * gr)
    c = mez(c, mez(rgb(66, 36, 22), rgb(128, 70, 36), suave(-.4, .6, gr)), .62 * oxido)
    c = mez(c, rgb(178, 180, 184), .35 * np.clip(raya, 0, 1) * (1 - oxido))
    return Piel(c, .0042 * suave(0, .8, gol) - .0008 * raya + .0012 * gr * oxido, rug=.50 + .08 * g + .32 * oxido, metal=.30 * (1 - .75 * oxido))


def oro_viejo(c, q, hundido):
    """Al oro le queda la mugre en lo hondo y se le pule el lomo."""
    g, gr = ruido(q.P, .05, 45, 3), ruido(q.P, .010, 46, 2)
    c = c * (.80 + .16 * g + .10 * gr)[:, None]
    c = mez(c, rgb(62, 36, 16), .80 * hundido)
    return c, .30 + .12 * g + .08 * gr + .38 * hundido, .95 * (1 - .8 * hundido)


def dorado(q):
    u, v = q.uv[:, 0], ANCHO(q.uv[:, 1])
    n = TT.nudo(u * 11, np.clip((v - .20) / .60, 0, 1), 3) * suave(.20, .24, v) * suave(.80, .76, v)
    filo = suave(.13, .10, np.abs(np.abs(v - .5) - .40) * 2)
    c, rug, metal = oro_viejo(mez(ORO * .72, rgb(244, 196, 104), np.maximum(n, filo * .8)), q, (1 - np.maximum(suave(0, .5, n), filo)) * suave(.12, .18, v) * suave(.88, .82, v))
    return Piel(c, .0042 * n + .0030 * filo, rug=rug, metal=metal)


def dorado_liso(q):
    """Las cintas del casco, los aros y el pomo: con remaches si es largo."""
    u, v = q.uv[:, 0], q.uv[:, 1]
    g = ruido(q.P, .018, 49, 2)
    d = np.hypot(((u * 7) % 1 - .5) * 1.4, ((v * 2) % 1 - .5)) * 2.6
    t = suave(1.0, .85, d)
    c, rug, metal = oro_viejo(mez(ORO, rgb(250, 206, 118), .5 * t), q, .75 * suave(1.0, 1.15, d) * suave(1.6, 1.2, d) + .30 * suave(.2, .7, g))
    return Piel(c, .0030 * np.sqrt(np.clip(1 - d ** 2, 0, 1)) + .0008 * g, rug=rug, metal=metal)


def asta(q):
    t, a = q.uv[:, 0], q.uv[:, 1] * 6.283
    cil = np.stack([t * 3.2, np.cos(a) * .30, np.sin(a) * .30], 1)
    an = ruido(np.stack([t * 34 + .5 * ruido(cil, .4, 7), t * 0, t * 0], 1), 1.0, 5, 2)
    ve, fi = ruido(cil * [.6, 6, 6], 1.0, 6, 3), ruido(cil * [.5, 26, 26], 1.0, 8)
    raiz = suave(.42, .04, t)
    c = mez(mez(rgb(150, 128, 96), rgb(222, 206, 172), suave(-.5, .6, ve)), rgb(50, 36, 30), suave(.52, .97, t + .10 * ve))
    c = c * (.86 + .12 * an * raiz + .10 * fi + .08 * ve)[:, None]
    c = mez(c, rgb(92, 66, 44), .55 * raiz * suave(.1, -.5, an))
    raja = suave(.05, .0, np.abs(ruido(cil * [.5, 4, 4], 1.0, 9, 2))) * suave(.8, .4, t)
    return Piel(c * (1 - .45 * raja)[:, None], .0050 * an * raiz + .0010 * fi + .0012 * ve - .0022 * raja, rug=.40 + .22 * raiz + .08 * fi, pasa=.22 * suave(.5, 1, t))


LM, RM = .155 * TALLA, .066 * TALLA                          # Mjölnir: medio largo y medio lado


def acero(q):
    """La cabeza de Mjölnir: acero forjado, oscuro en lo hondo y pulido en los cantos. En las cuatro caras de cada maza, el lazo tallado; en las dos bandas, las runas, y en
    los golpeadores el nudo de los tres triángulos. Lo tallado es lo que se enciende."""
    d = q.P - mundo(CABEZA_M)
    x, y, z = d @ GOLPEA / LM, d @ LADO_M / RM, d @ EJE / RM
    ax, r = np.abs(x), np.maximum(np.abs(y), np.abs(z))
    cara = np.abs(y) > np.abs(z)
    a = np.where(cara, z, y) / np.maximum(r, 1e-6)           # de -1 a 1 a lo ancho de esa cara
    lado = np.where(cara, np.sign(y) + 1, np.sign(z) + 5).astype(int) + 9 * (x > 0)
    g, gr, fi = ruido(q.P, .10, 51, 3), ruido(q.P, .016, 53, 2), ruido(q.P, .004, 54)
    gol, tono = celdas(q.P, .036, 52)
    # el lazo
    lon = (ax - .245) / .395
    zona = suave(0, .03, lon) * suave(1, .97, lon) * suave(.80, .77, np.abs(a))
    n = TT.nudo(lon * 1.0 + .25, .5 + a / 1.60, 3) * zona
    fondo = zona * (1 - suave(.0, .35, n))
    marco = suave(.040, .018, np.abs(np.abs(a) - .86)) * suave(-.03, 0, lon) * suave(1.03, 1, lon) + suave(.030, .012, np.minimum(np.abs(lon + .045), np.abs(lon - 1.045))) * (np.abs(a) < .88)
    # las runas de la banda
    ban = (ax - .755) / .165
    en = (ban > 0) & (ban < 1) & (np.abs(a) < .84)
    col = (a / .84 * .5 + .5) * 5
    dr = TT.runa((col % 1 - .16) / .68, np.clip(ban, 0, 1), np.floor(col).astype(int) + lado * 5)
    dr[~en] = 9
    corte = suave(.155, .085, dr)
    # el valknut de los golpeadores
    tapa = ax > .985
    dv = np.full(len(x), 9.0)
    for k in range(3):
        an = math.pi / 2 + k * 2 * math.pi / 3
        cx, cy = .20 * math.cos(an), .20 * math.sin(an)
        pts = [(cx + .42 * math.cos(an + j * 2 * math.pi / 3), cy + .42 * math.sin(an + j * 2 * math.pi / 3)) for j in range(4)]
        for j in range(3):
            dv = np.minimum(dv, TT.segmento(y, z, pts[j], pts[j + 1]))
    valk = suave(.050, .026, dv) * tapa
    talla = np.maximum(corte, valk)
    canto = np.clip(suave(.90, .985, np.abs(a)) * (~tapa) + suave(.955, .985, ax) * (~tapa) + suave(.93, 1.0, r) * tapa + suave(.72, .745, ax) * suave(.765, .75, ax), 0, 1) * suave(-.9, .3, gr + .4)
    # el acero
    c = rgb(74, 70, 66) * (.62 + .24 * g + .20 * suave(0, .7, gol) + .10 * tono + .10 * gr)[:, None]
    raya = suave(.70, .92, ruido(q.P @ np.stack([GOLPEA * .12, LADO_M, EJE], 1), .006, 55)) * suave(-.3, .5, g)
    c = mez(c, rgb(186, 186, 188), .40 * raya)
    c = mez(c, rgb(130, 125, 118) * (.9 + .15 * gr)[:, None], .75 * suave(.25, .9, n))
    c = mez(c, rgb(30, 27, 25), .82 * fondo)
    c = mez(c, rgb(150, 146, 140), .75 * canto)
    tizne = suave(.25, .85, ruido(q.P, .085, 56, 3)) * (1 - canto)
    c = mez(c, rgb(44, 38, 38), .50 * tizne)
    c = mez(c, rgb(20, 19, 20), talla)
    brilla = np.maximum(talla, .07 * fondo * suave(.35, .0, n))
    golpe = tapa * suave(.2, .8, ruido(q.P, .03, 57, 2))
    alto = .0050 * n - .0040 * fondo + .0034 * marco - .0055 * talla + (1 - zona) * (.0026 * suave(0, .7, gol) + .0008 * gr) - .0010 * raya - .0030 * golpe * (1 - valk)
    return Piel(c, alto, rug=np.clip(.52 + .14 * g + .08 * gr + .22 * tizne + .20 * fondo - .16 * canto - .05 * raya + .03 * fi, .16, 1), metal=.72 * (1 - .5 * tizne) * (1 - talla), brilla=brilla)


def mango(q):
    """Fresno oscuro arriba, y del puño para abajo una tira de cuero enroscada."""
    d = (q.P - mundo(E.MANGO)) @ EJE / TALLA
    v = q.uv[:, 1]
    cuero_ = suave(.066, .060, d)
    s = (d * 46 + v) % 1
    g, gr = ruido(q.P, .03, 3, 2), ruido(q.P, .007, 8, 2)
    veta = ruido(q.P @ np.stack([EJE * .10, GOLPEA, LADO_M], 1), .008, 5, 3)
    c1 = mez(rgb(44, 24, 16), rgb(104, 62, 38), suave(0, .4, s) * suave(1, .75, s)) * (.9 + .18 * g + .12 * gr)[:, None]
    c2 = mez(rgb(66, 42, 26), rgb(138, 96, 60), suave(-.6, .7, veta)) * (.92 + .15 * g)[:, None]
    return Piel(mez(c2, c1, cuero_), mez(.0022 * veta, .0055 * np.sin(s * math.pi) ** .7 + .0008 * gr, cuero_), rug=.62 + .12 * g)


def cuerda(q):
    u, v = q.uv[:, 0], q.uv[:, 1]
    s = (u * 26 + v * 2) % 1
    g = ruido(q.P, .02, 3)
    c = mez(rgb(72, 46, 30), rgb(168, 126, 82), np.sin(s * math.pi)) * (.9 + .2 * g)[:, None]
    return Piel(c, .0036 * np.sin(s * math.pi), rug=.80)


def tormenta(q):
    """El bulto de la nube: sólo da sombra y silueta. La nube que se ve la hace el juego (thor_nube.gdshader)."""
    return Piel(np.full((len(q.P), 3), .3), rug=1.0)


def trenzada(sem):
    """Una trenza de tres cabos: cada cabo asoma en V, con sus hebras."""
    def f(q):
        u, a = q.uv[:, 0] * 17, q.uv[:, 1] * 2
        frente = np.abs(a % 1 - .5) * 2                      # 0 en el medio de cada cara, 1 en el costado
        lado = (a % 1 > .5)
        s = (u + frente * .62 + .5 * lado) % 1
        n = np.floor(u + frente * .62 + .5 * lado)
        cabo = np.sin(s * math.pi) ** .55
        fino = ruido(np.stack([s * 11, u * .9 + frente, n * 3.7 + sem], 1), 1.0, 81, 2)
        t = np.clip(.52 + .30 * fino + .30 * (cabo - .6) + .16 * (C._azar3(np.stack([n, n, n], 1), sem)[:, 0] - .5), 0, 1)
        c = mez(mez(ROJO[0], ROJO[1], suave(.05, .55, t)), ROJO[2], suave(.55, .98, t)) * (.74 + .32 * cabo)[:, None]
        return Piel(c, .0100 * cabo + .0016 * fino, rug=.48, pasa=.20)
    return f


# pelirrojo de verdad: caoba en lo hondo, cobre, y al sol casi rubio
ROJO = (rgb(36, 13, 8), rgb(108, 43, 20), rgb(186, 108, 56))
PELO = [TT.mechon(11 + k, ROJO, n=470, fina=1.15, mechones=5 + k, onda=.055 + .02 * k, corto=.60 + .06 * k) for k in range(3)]
BARBA = [TT.mechon(31 + k, (ROJO[0] * 1.05, rgb(116, 47, 21), rgb(196, 116, 60)), n=470, fina=1.15, mechones=5 + k, onda=.10 + .03 * k, corto=.50 + .08 * k, junta=.80) for k in range(3)]
OSO = [TT.mechon(51 + k, t, n=300, mechones=5 + k, onda=.05, corto=.45, junta=.62, rug=.80, pasa=.25, hondo=.0024)
       for k, t in enumerate(((rgb(16, 11, 9), rgb(60, 41, 28), rgb(132, 98, 66)), (rgb(12, 8, 7), rgb(44, 29, 21), rgb(98, 69, 47)), (rgb(20, 14, 11), rgb(78, 55, 38), rgb(158, 124, 88))))]
LADO_M = np.cross(EJE, GOLPEA)
HOJAS = {"pelo": (.325, .075), "barba": (.325, .075), "oso": (.24, .060)}


# ---------------------------------------------------------------- armarlo
CLASE = dict(pelo="pelo", barba="pelo", trenza="pelo", oso="pelo", falda="pelo", correa="cuero", cinto="cuero", cinto2="cuero", panio="pelo", venda="cuero", cuerda="cuero", mango="cuero", medallon="metal",
             hebilla="metal", casco="metal", vincha="metal", cinta="metal", casquillo="metal", aro="metal", pomo="metal", mjolnir="metal", golpeador="metal", cuerno="cuero", nube="nube", piel="piel", ojos="ojo")


def armar():
    e = TT.Escultura("thor", 13)
    e.clases = CLASE
    e.propio_entero = True
    m = PERSONA.malla
    V, N_ = mundo(m["V"]), m["N"]
    bvh = BVHTree.FromPolygons(V.tolist(), m["T"].tolist())
    sin_brazos = ~np.isin(np.array(CU.REGIONES)[m["region"]], ["brazo", "antebrazo", "mano"])
    tronco = BVHTree.FromPolygons(V.tolist(), m["T"][sin_brazos].tolist())
    from mathutils.kdtree import KDTree
    kd = KDTree(len(V))
    for i, p in enumerate(V):
        kd.insert(Vector(p), i)
    kd.balance()
    nombres = CU.NOMBRES

    def pesos(P, k=5):
        """Los del cuerpo que tiene abajo."""
        W = np.zeros((len(P), len(nombres)))
        for i, p in enumerate(P):
            for _, j, d in kd.find_n(Vector(p), k):
                W[i] += m["W"][j] / (d + .004)
        W /= W.sum(1, keepdims=True)
        return {n: W[:, i] for i, n in enumerate(nombres) if W[:, i].max() > .01 and n not in NO}

    def toca(o, d, lejos=.6, pierde=.1, en=None):
        """Dónde sale del cuerpo el rayo que va del eje para afuera: el último cruce."""
        o, d, ult = Vector(o), Vector(unidad(A(d, float))), None
        for _ in range(8):
            h = (en or bvh).ray_cast(o, d, lejos)
            if h[0] is None:
                break
            ult = h[0]
            o = h[0] + d * .0015
        return A(ult) if ult is not None else A(o) + A(d) * pierde

    def faja(nombre, linea, ancho, sale, pintar, n=None, w=None, denso=.8, cierra=True, gordo=.35, **k):
        """Una banda alrededor del cuerpo: linea(f) -> (eje, dirección para afuera, hacia dónde es ancha); apoyada en la piel, con canto."""
        n = n or 28
        P = []
        for i in range(n + 1):
            o, d, a = linea(i / n)
            a = unidad(A(a, float))
            fila = []
            for j, s in enumerate((-.5, -.42, 0, .42, .5)):      # ANCHO dice lo mismo
                x = toca(o + a * ancho * s, d, lejos=.25 * TALLA, en=tronco)
                fila.append(x + unidad(A(d, float)) * (sale * (gordo if j in (0, 4) else 1.0 if j != 2 else 1.12)))
            P.append(fila)
        P = A(P)
        # tirante: donde la piel se hunde, la correa pasa de largo
        for _ in range(3):
            Q = P.copy()
            Q[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
            if cierra:
                Q[0] = Q[-1] = (P[0] * 2 + P[1] + P[-2]) / 4
            P = np.where(((Q - P) * unidad(P - P.mean((0, 1)))).sum(-1, keepdims=True) > 0, Q, P * .7 + Q * .3)
        if hasattr(pintar, "caja"):
            pintar.caja.update(largo=float(np.linalg.norm(np.diff(P[:, 2], axis=0), axis=1).sum()), ancho=ancho)
        V_, t, uv = C.grilla(P)
        c = (np.cross(V_[t[:, 1]] - V_[t[:, 0]], V_[t[:, 2]] - V_[t[:, 0]]) * (V_[t].mean(1) - V_.mean(0))).sum()
        e.parte(nombre, V_, t if c > 0 else t[:, ::-1], w(V_) if callable(w) else w or pesos(V_), pintar, uv=uv, denso=denso, **k)
        return P

    e_ = lambda *a: mundo(A(a, float))
    # ------------ el pelo y la barba primero: sus dibujos van abajo en el mapa
    azar = np.random.default_rng(21)
    ojo_ = mundo(PERSONA.ojos["V"].mean(0))
    craneo = e_(0, -.012, .935)
    esfera = lambda g, h: A((math.sin(g) * math.cos(h), -math.cos(g) * math.cos(h), math.sin(h)))      # g: 0 adelante, 90 su izquierda

    def cae(p, d, largo, n, afuera, peso=1.6, rulo=0.0, fase=0.0, suelta=.0):
        """El camino de un mechón que nace en p hacia d, cae y se apoya en lo que haya abajo."""
        r, d, paso = [p], unidad(d), largo / (n - 1)
        for i in range(1, n):
            d = unidad(d + A((0, 0, -1)) * peso * paso / .10 * .35)
            lat = unidad(np.cross(d, (0, 0, 1)) + 1e-6)
            q = r[-1] + unidad(d + lat * rulo * math.cos(fase + i * 1.9)) * paso
            for _ in range(3):
                h = bvh.find_nearest(Vector(q))
                nn = A(h[1])
                s = (q - A(h[0])) @ nn
                falta = (afuera + suelta * i / n) * min(.30 + i * .25, 1)      # sale de abajo del casco, no lo atraviesa
                if s < falta:
                    q = A(h[0]) + nn * falta
            d = unidad(unidad(q - r[-1]) * .7 + d * .3)
            r.append(q)
        r = A(r)
        for _ in range(4):                                 # sin codos: el quiebre se veía en el dibujo de las hebras
            r[1:-1] = r[1:-1] * .5 + (r[:-2] + r[2:]) * .25
        return r

    cuenta = {}

    def tira(nombre, r, ancho, sale, pinturas, w, comba=.18, **k):
        """Un mechón: una lámina apenas combada. Usa los dibujos por turno, y cada tanto espejados."""
        i = cuenta[nombre] = cuenta.get(nombre, -1) + 1
        t = unidad(np.gradient(r, axis=0))
        if nombre != "oso":                                 # mira para donde mira el cuerpo en cada lugar: si no, se retuerce
            eje = r * [1, 1, 0] - A((0, .005 * TALLA, 0))
            sale = unidad(np.broadcast_to(sale, r.shape) * .5 + unidad(eje))
        l = unidad(np.cross(t, sale))
        for _ in range(3):
            l[1:-1] = l[1:-1] * .5 + (l[:-2] + l[2:]) * .25
        l = unidad(l)
        s = unidad(np.cross(l, t))
        g = ancho * np.interp(np.linspace(0, 1, len(r)), [0, .30, 1], [dict(oso=.80, barba=.08).get(nombre, .38), 1, .78])[:, None]
        L = np.stack([r - l * g / 2 - s * g * comba, r + s * g * .05, r + l * g / 2 - s * g * comba], 1)
        V_, t_, uv = C.grilla(L)
        if (np.cross(V_[t_[:, 1]] - V_[t_[:, 0]], V_[t_[:, 2]] - V_[t_[:, 0]]) * s.mean(0)).sum() < 0:      # la cara, para afuera
            t_ = t_[:, ::-1]
        if i % 5 > 2:
            uv = uv * [1, -1] + [0, 1]
        j = i % len(pinturas)
        e.parte(nombre, V_, t_, w(V_), pinturas[j], uv=uv * [.99, .96] + [.005, .02], hoja=(f"{nombre}{j}", *HOJAS[nombre]), sombra=False, **k)

    def w_pelo(P):
        z = persona(P)[:, 2]
        k = suave(.90, .82, z)
        return {"cabeza": 1 - k, "pelo": k}

    def w_barba(P):
        z = persona(P)[:, 2]
        k = suave(.875, .74, z)
        return {"cabeza": 1 - k, "pecho": .28 * k, "barba": .72 * k}
    baja = lambda g: .30 - .36 * (1 - math.cos(g)) / 2             # el borde del casco: atrás baja a la nuca
    for capa, (nh, alto, largo, afuera) in enumerate(((17, .02, .25, .010), (18, .12, .29, .017), (18, .24, .31, .025), (17, .36, .32, .034), (13, .30, .30, .043))):
        for i in range(nh):
            g = math.radians(np.interp(i / (nh - 1), [0, 1], [74 + 4 * capa, 286 - 4 * capa]) + azar.uniform(-5, 5))
            d = esfera(g, min(alto, baja(g) + .02) + azar.uniform(-.05, .02))
            p = toca(craneo, d) + d * .004
            frente = max(math.cos(math.pi - g), 0)
            r = cae(p, d * .55 + A((0, .22, -.7)), (largo + azar.uniform(-.06, .04)) * TALLA * (.78 + .32 * frente), 8, (afuera + azar.uniform(-.003, .004)) * TALLA * .8, rulo=.24, fase=azar.uniform(0, 6), suelta=.012 + .010 * azar.uniform(0, 1))
            tira("pelo", r, .056 * TALLA * azar.uniform(.72, 1.25), d, PELO, w_pelo, hasta=2 if capa in (1, 3) else 1 if capa < 4 else 0)
    for capa, (nh, alto, largo, afuera, abre) in enumerate(((15, -1.02, .090, .007, 1.0), (17, -.96, .115, .011, 1.0), (17, -.88, .135, .016, .94), (15, -.80, .145, .021, .80), (13, -.72, .140, .026, .62), (9, -.76, .150, .030, .40))):
        for i in range(nh):
            x = i / (nh - 1) * 2 - 1
            g = math.radians(74 * abre * x + azar.uniform(-4, 4))
            d = esfera(g, alto + .64 * abs(x * abre) ** 1.5 + azar.uniform(-.03, .03))
            p = toca(craneo, d) + d * .003
            r = cae(p, d * .55 + A((-.10 * x, -.12, -.8)), (largo * (1 - .30 * abs(x)) + azar.uniform(-.035, .025)) * TALLA, 12, (afuera + azar.uniform(-.002, .003)) * TALLA * .8, rulo=.30, fase=azar.uniform(0, 6), suelta=.014 + .012 * azar.uniform(0, 1))
            tira("barba", r, .043 * TALLA * azar.uniform(.72, 1.25), d, BARBA, w_barba, hasta=2 if capa in (1, 3) else 1 if capa < 5 else 0)
    for sx in (1, -1):                                      # el bigote, largo y caído
        for k in range(5):
            d = esfera(math.radians(sx * (2.5 + 5 * k)), -.335 - .022 * k)
            r = cae(toca(craneo, d) + d * .005, A((sx * .85, -.35, -.30)), (.135 - .010 * k) * TALLA, 11, (.014 + .003 * (k % 2)) * TALLA, peso=1.25, rulo=.10, suelta=.010)
            tira("barba", r, .030 * TALLA, d, BARBA, w_barba, hasta=1)
    # las dos trenzas que le caen de las sienes, con sus aros de oro
    for l, sx in (("i", 1), ("d", -1)):
        r = cae(mundo(TRENZAS["i"]), A((.42, -.55, -.8)), .245 * TALLA, 14, .034 * TALLA, peso=2.2, rulo=.05, suelta=.004) * A([sx, 1, 1])
        gordo = np.interp(np.linspace(0, 1, 14), [0, .08, .75, .88, .92, 1], [.009, .0125, .0095, .0062, .0085, .002]) * TALLA
        V_, t = cano([(*a, g, g * .86) for a, g in zip(r, gordo)], 46, 10, arriba=(0, -1, .2), forma=lambda t, a: 1 + .09 * math.sin((t * 17 + abs(((a / 180) % 1) - .5) * 1.24 + .5 * ((a / 180) % 2 > 1)) * math.pi) ** 2)
        w = lambda P, l=l: (lambda k: {"cabeza": 1 - k, "trenza_" + l: k})(suave(.875, .80, persona(P)[:, 2]))
        e.parte("trenza", V_, t, w(V_), trenzada(5 + sx), uv=C.lateral(46, 10), denso=1.15, hasta=1)
        for f, an in ((.10, .0142), (.86, .0098)):
            i = f * 13
            c0 = r[int(i)] * (1 - i % 1) + r[int(i) + 1] * (i % 1)
            t0 = unidad(r[min(int(i) + 1, 13)] - r[int(i)])
            V_, t = cano([(*(c0 + t0 * h * TALLA), an * k * TALLA, an * k * TALLA) for h, k in ((-.0125, .86), (-.0105, 1.02), (0, 1.0), (.0105, 1.02), (.0125, .86))], 9, 14, arriba=(0, -1, .2))
            e.parte("aro", V_, t, w(V_), dorado_liso, uv=C.lateral(9, 14), denso=1.2, hasta=1)
    # ------------ el faldellín de oso: una pollera y dos vueltas de jirones
    n, alt = 30, 7
    P = np.zeros((n + 1, alt, 3))
    for i in range(n + 1):
        g = 2 * math.pi * i / n
        d = A((math.sin(g), -math.cos(g), 0))
        cin = toca(e_(0, .004, .600), d, en=tronco)
        for j in range(alt):
            f = j / (alt - 1)
            z = .605 - .215 * f
            r = toca(e_(0, .004, max(z, .535)), d, en=tronco)
            rr = max(np.linalg.norm((r - e_(0, .004, max(z, .535)))[:2]), np.linalg.norm((cin - e_(0, .004, .600))[:2]) * .98) + (.005 + .013 * f + .006 * math.sin(g * 9 + 1) * f + (.026 * f + .006) * max(math.cos(g), 0)) * TALLA
            P[i, j] = e_(0, .004, z) + d * rr
    P[-1] = P[0]

    def w_falda(Q):
        x, y, z = persona(Q).T
        k = suave(.585, .47, z) * .92
        izq, ade = suave(-.10, .10, x), suave(.05, -.05, y)
        return {"cadera": 1 - k, "falda_del_i": k * izq * ade, "falda_del_d": k * (1 - izq) * ade, "falda_tra_i": k * izq * (1 - ade), "falda_tra_d": k * (1 - izq) * (1 - ade)}
    V_, t, uv = C.grilla(P)
    e.parte("falda", V_, t[:, ::-1], w_falda(V_), piel_de_oso, uv=uv, denso=.6)
    for capa, (nh, z0, largo, af) in enumerate(((30, .440, .135, .002), (32, .485, .130, .006), (32, .530, .125, .010), (30, .568, .115, .014), (28, .600, .095, .017))):
        for i in range(nh):
            g = 2 * math.pi * (i + .5 * (capa % 2)) / nh + azar.uniform(-.10, .10)
            d = A((math.sin(g), -math.cos(g), 0))
            f0 = (.605 - z0) / .215
            i0 = (g / (2 * math.pi) * n) % n
            a = P[int(i0)] * (1 - i0 % 1) + P[min(int(i0) + 1, n)] * (i0 % 1)
            pun = lambda f: A([np.interp(f, np.linspace(0, 1, alt), a[:, k]) for k in range(3)])
            l = largo * azar.uniform(.70, 1.25)
            tuerce = np.cross(d, (0, 0, 1)) * azar.uniform(-.022, .022) * TALLA
            r = A([pun(min(f0 + s * l / .215, 1)) + d * (af + .009 * s + .006 * math.sin(s * 5 + i)) * TALLA + tuerce * s + A((0, 0, -max(f0 + s * l / .215 - 1, 0) * .215 * TALLA)) for s in np.linspace(0, 1, 5)])
            tira("oso", r, .058 * TALLA * azar.uniform(.8, 1.35), d, OSO, w_falda, hasta=2 if capa in (0, 2, 4) else 1, comba=.14)
    # ------------ las correas cruzadas, el cinto y el medallón
    for sx in (1, -1):
        u = unidad(A((sx * .150, 0, .245)))
        nor = unidad(np.cross(u, (0, 1, 0)))
        faja("correa", lambda f: (e_(0, .000, .705), u * math.cos(2 * math.pi * f) + A((0, -1, 0)) * math.sin(2 * math.pi * f), nor), .064 * TALLA, .0095 * TALLA, cuero(reino=1.0, tachas=19), n=56, denso=1.15, cuida=1.5)
    cinto = lambda z: lambda f: (e_(0, .004, z), A((math.sin(2 * math.pi * f), -math.cos(2 * math.pi * f), 0)), A((0, 0, 1)))
    faja("cinto", cinto(.606), .066 * TALLA, .0165 * TALLA, cuero(reino=1.0), n=44, denso=1.05)
    faja("cinto2", cinto(.630), .018 * TALLA, .0125 * TALLA, cuero(rgb(58, 36, 24), ribete=False), n=44, hasta=1)
    frente = toca(e_(0, .0, .712), A((0, -1, 0)))
    def disco(c, r, g, pin, w, nom, k=28):
        """Un medallón de frente: el canto, el borde levantado y el plato de adentro."""
        an = [(.96, 0), (1.0, .25), (1.0, .60), (.955, .92), (.90, 1.0), (.80, 1.0), (.75, .80), (.60, .74), (.34, .80), (.28, 1.02), (.14, 1.22), (.01, 1.28)]
        P = A([[c + A((math.sin(a) * r * q, -g * h, math.cos(a) * r * q)) for a in np.linspace(0, 2 * math.pi, k + 1)] for q, h in an])
        P[:, -1] = P[:, 0]
        V_, t, uv = C.grilla(P)
        s = np.einsum("ij,ij->", np.cross(V_[t[:, 1]] - V_[t[:, 0]], V_[t[:, 2]] - V_[t[:, 0]]), V_[t].mean(1) - (c + A((0, g * .5, 0))))
        rr = np.repeat([q for q, _ in an], k + 1)
        e.parte(nom, V_, t if s > 0 else t[:, ::-1], w, pin(c, r), uv=np.stack([(V_[:, 0] - c[0]) / (2.2 * r) + .5, (V_[:, 2] - c[2]) / (2.2 * r) + .5], 1), denso=1.5, cuida=1.5)

    def medalla(c, r_):
        def f(q):
            x, z = (q.P[:, 0] - c[0]) / r_, (q.P[:, 2] - c[2]) / r_
            r, a = np.hypot(x, z), np.arctan2(z, x) / (2 * math.pi)
            v = (r - .36) / .38
            zona = suave(0, .08, v) * suave(1, .92, v)
            n = TT.nudo(a * 7, np.clip(v, 0, 1), 3) * zona
            soga = np.sin((a * 44 + r * 6) * 2 * math.pi) * suave(.80, .83, r) * suave(.97, .94, r)
            rayos = suave(.30, .1, r) * (.5 + .5 * np.cos(a * 2 * math.pi * 6))
            c0, rug, metal = oro_viejo(mez(ORO * .74, rgb(248, 204, 116), np.clip(n + .4 * soga + .4 * rayos, 0, 1)), q, zona * (1 - suave(0, .45, n)) + .6 * suave(.03, .01, np.abs(r - .78)))
            return Piel(c0, .0060 * n + .0018 * soga + .0020 * rayos, rug=rug, metal=metal)
        return f
    disco(frente + A((0, -.011, 0)) * TALLA, .043 * TALLA, .017 * TALLA, medalla, pesos(frente[None]), "medallon")
    fr = toca(e_(0, .004, .606), A((0, -1, 0)))
    disco(fr + A((0, -.0215, 0)) * TALLA, .046 * TALLA, .015 * TALLA, medalla, {"cadera": 1.0}, "hebilla")
    # el paño del reino, adelante y atrás, por encima de la piel de oso: es lo que dice de quién es, visto de arriba. Con una guarda dorada y el ruedo gastado
    def panio(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        g, gr = ruido(q.P, .07, 26, 3), ruido(q.P, .012, 27, 2)
        trama = np.sin(u * 420) * np.sin(v * 230)
        guarda = suave(.70, .72, u) * suave(.90, .88, u)
        lazo = TT.nudo(v * 3, np.clip((u - .72) / .16, 0, 1), 3) * guarda
        orla = np.maximum(suave(.07, .055, np.minimum(v, 1 - v)), suave(.016, .008, np.minimum(np.abs(u - .70), np.abs(u - .90))))
        claro = np.maximum(suave(.1, .5, lazo), orla)
        c = np.full((len(u), 3), .46) * (.86 + .20 * g + .10 * gr + .05 * trama)[:, None]
        c = mez(c, rgb(206, 162, 84) * (.85 + .2 * gr)[:, None], claro)
        c = mez(c, rgb(66, 48, 36), .55 * suave(.72, 1.05, u + .18 * g))
        rec = suave(1.0, .985, u + .055 * (.5 + .5 * ruido(np.stack([v * 9, u * 0, u * 0], 1), 1.0, 28, 2)) + .03 * (gr > .5))
        return Piel(c, .0012 * trama + .0030 * claro + .0020 * g, rug=.84, reino=(1 - claro) * (1 - .5 * suave(.8, 1.05, u + .18 * g)), pasa=.20, recorte=rec)
    for nombre, mira, ancho, largo_ in (("panio", 0, .098, .205), ("panio", math.pi, .105, .195)):
        filas = []
        for f in np.linspace(0, 1, 9):
            z = .600 - largo_ * f
            fila = []
            for s in np.linspace(-1, 1, 7):
                g = mira + s * ancho * (1 + .16 * f) / 2 / .13
                d = A((math.sin(g), -math.cos(g), 0))
                i0 = (g / (2 * math.pi) * n) % n
                a = P[int(i0)] * (1 - i0 % 1) + P[min(int(i0) + 1, n)] * (i0 % 1)
                ff = min((.605 - z) / .215, 1)
                q = A([np.interp(ff, np.linspace(0, 1, alt), a[:, k]) for k in range(3)])
                q[2] = e_(0, 0, z)[2]
                fila.append(q + d * ((.030 if mira == 0 else .034) + .012 * suave(0, .3, f) + .006 * f + .005 * math.sin(s * 5 + f * 3) * f) * TALLA)
            filas.append(fila)
        V_, t, uv = C.grilla(A(filas))
        s = (np.cross(V_[t[:, 1]] - V_[t[:, 0]], V_[t[:, 2]] - V_[t[:, 0]]) @ A((math.sin(mira), -math.cos(mira), 0))).sum()
        e.parte(nombre, V_, t if s > 0 else t[:, ::-1], w_falda(V_), panio, uv=uv, denso=1.15, cuida=2, sombra=False)
    # ------------ las vendas de las muñecas
    for l, sx in (("d", -1), ("i", 1)):
        a, b = e_(*(E.CODO * [-sx, 1, 1])), e_(*(E.MUNECA * [-sx, 1, 1]))
        t = unidad(b - a)
        x = unidad(np.cross(t, (0, 0, 1)))
        y = np.cross(t, x)
        filas = []
        for f in np.linspace(.42, 1.0, 11):
            filas.append([(lambda d: toca(a + (b - a) * f, d, lejos=.075 * TALLA, pierde=.03 * TALLA) + d * .0065 * TALLA * (.4 if f in (.42, 1.0) else 1))(x * math.cos(g) + y * math.sin(g)) for g in np.linspace(0, 2 * math.pi, 23)])
        filas = A(filas)
        filas[:, -1] = filas[:, 0]
        V_, tt, uv = C.grilla(filas)
        s = (np.cross(V_[tt[:, 1]] - V_[tt[:, 0]], V_[tt[:, 2]] - V_[tt[:, 0]]) * (V_[tt].mean(1) - (a + b) / 2)).sum()
        e.parte("venda", V_, tt if s > 0 else tt[:, ::-1], pesos(V_), venda, uv=uv, denso=.9)
    # ------------ el casco: calota batida, vincha de oro y los cuernos
    n, mm = 13, 36
    filas = []
    for i in range(n):
        filas.append([(lambda d: toca(craneo, d) + d * (.013 + .004 * i / n) * TALLA)(esfera(g, baja(g) + (math.pi / 2 - baja(g)) * (i / (n - 1)) * .995)) for g in np.linspace(0, 2 * math.pi, mm + 1)])
    P = A(filas)
    P[:, -1] = P[:, 0]
    for _ in range(2):
        P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
    V_, t, uv = C.grilla(P)
    s = (np.cross(V_[t[:, 1]] - V_[t[:, 0]], V_[t[:, 2]] - V_[t[:, 0]]) * (V_[t].mean(1) - craneo)).sum()
    cab = lambda P: {"cabeza": np.ones(len(P))}
    e.parte("casco", V_, t if s > 0 else t[:, ::-1], cab(V_), fierro, uv=uv, denso=1.0, cuida=1.5)
    faja("vincha", lambda f: (craneo + A((0, 0, 0)), esfera(2 * math.pi * f + math.pi, baja(2 * math.pi * f + math.pi) + .06), A((0, 0, 1))), .030 * TALLA, .0205 * TALLA, dorado, n=44, w=cab, denso=1.4, cuida=1.5)
    for a0, abre_ in ((0, 1.0), (math.pi / 2, .92), (math.pi, 1.0), (-math.pi / 2, .92)):      # las cuatro cintas, de la vincha a la coronilla
        pts, dd = [], []
        for h in np.linspace(baja(a0) + .02, math.pi / 2 - .02, 11):
            d = esfera(a0, h)
            dd.append(d)
            pts.append(toca(craneo, d) + d * .0205 * TALLA)
        pts, dd = A(pts), A(dd)
        l = unidad(np.cross(np.gradient(pts, axis=0), dd)) * .0125 * TALLA * np.linspace(abre_, .62, 11)[:, None]
        V_, t, uv = C.grilla(np.stack([pts - l - dd * .008 * TALLA, pts - l * .86, pts + dd * .0012 * TALLA, pts + l * .86, pts + l - dd * .008 * TALLA], 1))
        s = np.einsum("ij,ij->", np.cross(V_[t[:, 1]] - V_[t[:, 0]], V_[t[:, 2]] - V_[t[:, 0]]), V_[t].mean(1) - craneo)
        e.parte("cinta", V_, t if s > 0 else t[:, ::-1], cab(V_), dorado_liso, uv=uv, denso=1.2, hasta=1)
    p = toca(craneo, esfera(0, 1.555)) + A((0, 0, .018)) * TALLA
    V_, t = cano([(*(p + A((0, 0, h)) * TALLA), r * TALLA, r * TALLA) for h, r in ((-.004, .024), (.004, .023), (.010, .015), (.014, .010), (.024, .0125), (.033, .008), (.040, .001))], 15, 14, arriba=(0, 1, 0))
    e.parte("pomo", V_, t, cab(V_), dorado_liso, uv=C.lateral(15, 14), denso=1.0, hasta=1)
    for sx in (1, -1):                                      # los cuernos: largos y finos, para los costados y para arriba
        p = toca(craneo, esfera(math.radians(sx * 82), .42))
        pts = [(p - A((sx * .010, 0, 0)) * TALLA, .0200), (p + A((sx * .050, .002, .006)) * TALLA, .0185), (p + A((sx * .115, -.006, .018)) * TALLA, .0155), (p + A((sx * .178, -.026, .056)) * TALLA, .0115), (p + A((sx * .222, -.050, .118)) * TALLA, .0068), (p + A((sx * .236, -.066, .186)) * TALLA, .0008)]
        V_, t = cano([(*a, r * TALLA, r * TALLA) for a, r in pts], 26, 14, forma=lambda t, a: 1 + .030 * math.sin(t * 95) * max(1 - t * 1.8, 0))
        e.parte("cuerno", V_, t, cab(V_), asta, uv=C.lateral(26, 14), denso=1.1, cuida=2.5)
        eje = unidad(A((sx, .02, .10)))
        for d0, gr in ((.004, .0268), (.062, .0222)):
            V_, t = cano([(*(p + eje * (d0 + h) * TALLA), gr * k * TALLA, gr * k * TALLA) for h, k in ((-.011, .88), (-.009, 1.05), (-.004, 1.0), (.004, 1.0), (.009, 1.05), (.011, .88))], 11, 18)
            e.parte("casquillo", V_, t, cab(V_), dorado_liso, uv=C.lateral(11, 18), denso=1.0, hasta=1)
    # ------------ Mjölnir
    c = mundo(CABEZA_M)
    L, R = LM, RM
    medio_ = [(.0, .84), (.19, .84), (.205, .82), (.215, .76), (.235, .745), (.45, .735), (.655, .745), (.675, .76), (.695, .82), (.715, .955), (.735, .985), (.80, 1.0), (.88, 1.0), (.935, .985), (.965, .955), (.985, .90), (.998, .80), (1.0, .74), (1.0, .72)]
    secc = [(-f * L, a * R, a * R) for f, a in medio_[:0:-1]] + [(f * L, a * R, a * R) for f, a in medio_]
    V_, t, uv = TT.prisma(c, GOLPEA, EJE, secc, chaflan=.11)
    e.parte("mjolnir", V_, t, {"martillo": 1.0}, acero, uv=uv, denso=1.75, cuida=9)
    for s in (-1, 1):                                       # los golpeadores: planos, con su dibujo derecho
        n = 9
        k_ = np.linspace(-.722, .722, n)
        esq = lambda a, b: (a, b * (1 - .11 * max(abs(a) / .722 - .75, 0) * 4 * (abs(b) > .7)))
        P = A([[c + GOLPEA * s * L + LADO_M * esq(a, b)[0] * R + EJE * esq(b, a)[0] * R for b in k_] for a in k_])
        V_, t, uv = C.grilla(P)
        g = (np.cross(V_[t[:, 1]] - V_[t[:, 0]], V_[t[:, 2]] - V_[t[:, 0]]) @ (GOLPEA * s)).sum()
        e.parte("golpeador", V_, t if g > 0 else t[:, ::-1], {"martillo": 1.0}, acero, uv=uv, denso=1.75, cuida=.4)
    pie = mundo(E.MANGO)
    V_, t = cano([(*(pie + EJE * h * TALLA), r * TALLA, r * TALLA) for h, r in ((-.150, .0125), (-.10, .0128), (0, .0128), (.055, .0130), (.075, .0118), (.14, .0122), (.21, .0140), (.270, .0140), (.350, .0135))], 34, 12, arriba=tuple(GOLPEA))
    e.parte("mango", V_, t, {"martillo": 1.0}, mango, uv=C.lateral(34, 12), denso=.9, cuida=1.5)
    for h0, perfil in ((-.158, ((-.018, .004), (-.014, .015), (-.006, .0205), (.004, .0205), (.010, .0165), (.016, .0175), (.020, .0135))), (.068, ((-.009, .0135), (-.006, .0170), (.006, .0170), (.009, .0135))), (.351, ((-.012, .0150), (-.006, .0215), (.004, .0215), (.012, .0150), (.018, .004)))):
        V_, t = cano([(*(pie + EJE * (h0 + h) * TALLA), r * TALLA, r * TALLA) for h, r in perfil], 15, 14, arriba=tuple(GOLPEA))
        e.parte("aro", V_, t, {"martillo": 1.0}, dorado_liso, uv=C.lateral(15, 14), denso=.9, hasta=1)
    lazo = [pie - EJE * .168 * TALLA + v * TALLA for v in (A((0, 0, 0)), GOLPEA * .018 - EJE * .030, LADO_M * .012 - EJE * .062, -GOLPEA * .016 - EJE * .034, A((0, 0, 0)))]
    V_, t = cano([(*x, .0042 * TALLA, .0042 * TALLA) for x in curva(lazo, 17)], 17, 6)
    e.parte("cuerda", V_, t, {"martillo": 1.0}, cuerda, uv=C.lateral(17, 6), denso=.7, hasta=0)
    for s in (-1, 1):                                       # las cuerdas cruzadas que lo sujetan, como en la lámina: dos vueltas en cruz sobre el medio
        for corre in (-.0085, .0085):
            q, vuelta = [], []
            for an in np.linspace(0, 2 * math.pi, 41):
                y, z = math.cos(an), math.sin(an)
                k = 1 / max(abs(y), abs(z))                  # da la vuelta al cuadrado
                k = min(k, 1.32)
                q.append(c + (LADO_M * y + EJE * z) * k * R * .875 + GOLPEA * (s * .115 * L * z * k / 1.0 + corre * TALLA * 1.0))
            V_, t = cano([(*x, .0062 * TALLA, .0052 * TALLA) for x in q], 41, 6, arriba=tuple(GOLPEA))
            e.parte("cuerda", V_, t, {"martillo": 1.0}, cuerda, uv=C.lateral(41, 6), denso=.7, hasta=1 if corre > 0 else 0)
    # ------------ la nube: el cuerpo de adentro; los jirones los pone el juego
    az = np.random.default_rng(5)
    bs = []
    for k in range(30):
        f = (k + .5) / 30
        a, r = k * 2.39996, math.sqrt(f)
        t_ = .20 + .16 * (1 - r) + az.uniform(-.02, .05)
        bs.append(bola((math.cos(a) * r * .74, .03 + math.sin(a) * r * .54, .10 + .10 * (1 - r) + az.uniform(-.09, .07)), (t_ * 1.15, t_ * 1.05, t_ * .82)))
    nube = C.Cadena("nube", [(-.5, 0, .12, .06, .06), (.5, 0, .12, .06, .06)], [(0, "nube")])
    e.cuerpo("nube", [nube], bs, grano=.030, tris=420, pintar=tormenta, talla=lambda q: .055 * ruido(q.P, .22, 66, 2) + .02 * ruido(q.P, .08, 67), denso=.05, alisa=2, cuida=.6)
    e.partes[-1].desde = 2                                  # sólo para la sombra y la silueta: la que se ve la pone thor3d.gd
    # ------------ la piel, al final, sin lo que tapan el faldellín y la nube
    z = m["V"][m["T"]].mean(1)[:, 2]
    region = np.array(CU.REGIONES)[m["region"]]
    ve = ~((region == "cadera") | (region == "muslo") & (z > .432) | (region == "torso") & (z < .612) | (m["isla"] == -1))
    tapa = (z > .955 + .0) | (z > .925) & (m["V"][m["T"]].mean(1)[:, 1] > -.03)      # debajo del casco
    ve &= ~tapa
    G = M.quedan({k: m[k] for k in ("V", "T", "UV", "W", "N")}, ve)
    isla = m["isla"][ve]
    imp = np.ones(len(G["V"]))
    imp += 7 * suave(.85, .88, G["V"][:, 2]) * suave(.03, -.03, G["V"][:, 1]) + 1.0 * (np.abs(G["V"][:, 0]) > .26)
    ch = M.reducir(G, 12000, imp=imp)
    de = {}
    medio = lambda q: q["UV"].mean(1)
    isl = CU.isla_de(ch["UV"], ch["V"][ch["T"]])
    isl = np.where(isl < 0, 3, isl)                         # alguno que quedó a caballo entre dos: del cuerpo
    e.parte("piel", mundo(ch["V"]), ch["T"], {n: ch["W"][:, i] for i, n in enumerate(nombres) if n not in NO and ch["W"][:, i].max() > 0}, piel, uv=ch["UV"], cuida=lambda q: 1 + 5 * suave(.85, .88, persona(q.P)[:, 2]) * suave(.03, -.03, q.P[:, 1]), denso=1.0)
    p = e.partes[-1]
    p.grande, p.islas, p.Ng = (mundo(G["V"]), G["T"]), isl, G["N"]
    # la cara lleva el triple de detalle que el cuerpo
    p.densos = np.where(isl == 2, 1.9, 1.0)
    o = PERSONA.ojos
    e.parte("ojos", mundo(o["V"]), o["T"], {"cabeza": 1.0}, ojo, uv=o["UV"], denso=1.4, cuida=1, hasta=1)
    e.partes[-1].islas = (o["V"][o["T"]].mean(1)[:, 0] > 0).astype(int)
    return e


# ---------------------------------------------------------------- los movimientos: poses de arte/personas, pasadas a este esqueleto
def pasar(P, nube=((0, 0, 0), (0, 0, 0)), cuelga=None):
    """cuelga = {hueso: (x, y, z) en grados}: la barba y las trenzas, que en las poses de la gente no están."""
    from mathutils import Matrix
    P.cerrar()
    r = {}
    for n in CAB:
        if n == "raiz":
            continue
        p = PADRE[n]
        R = P.R[p].T @ P.R[n]
        va = P.R[p].T @ (P.h[n] - P.h[p]) - (CAB[n] - CAB[p])
        g = tuple(math.degrees(x) for x in Matrix(R.tolist()).to_euler("XYZ"))
        r[n] = (g, tuple(float(x) * TALLA for x in va)) if np.abs(va).max() > 1e-5 else g
    r["nube"] = nube
    r.update(cuelga or {})
    return r


TAU = 2 * math.pi
sen = lambda f, c=0.0: math.sin(TAU * (f - c))
cos = lambda f, c=0.0: math.cos(TAU * (f - c))


def piernas(P, baja=0.0, f=0.0):
    """Bien plantado en la nube: la izquierda adelante y más alta, en un copo; la derecha atrás."""
    P.pierna("i", (.105, -.115, .075 + .006 * sen(f)), giro_pie=14, rodilla=(.35, -1, .2))
    P.pierna("d", (-.125, .085, .0 - .004 * sen(f)), giro_pie=-34, rodilla=(-.55, -1, .1))


# En guardia: el martillo parado al costado, como en el dibujo del mapa, y no cruzado en el pecho, que le tapaba las correas del reino
MANO, MANGO_ = A((-.405, -.110, .705)), A((-.62, -.14, .72))
IZQ, PALMA_I = A((.330, -.085, .600)), A((-.3, .3, -1.0))


def base_(f, mira=0.0, inc=0.0, resp=0.0, peso=0.0):
    """resp: el aire que tiene adentro. peso: hacia qué pierna carga, de -1 a 1."""
    P = PO.Pose()
    P.tronco(pos=(.004 * sen(f) + .010 * peso, -.010, -.016 + .005 * resp), cadera=(3 + inc * .4, -8 + 2 * peso, 1.0 * sen(f) + 2.0 * peso), columna=(-2 + inc * .3 - 1.8 * resp, 4, -1.5 * peso), pecho=(-5 + inc * .3 - 3.0 * resp, 6, -1.5 * peso),
             cabeza=(6 + inc * .2 + 1.5 * resp, mira, 0), mirada=.85)
    for l in "di":
        P.hombro(l, 2 + 4.0 * resp, 0)
    piernas(P, f=f)
    P.faldas(1.02)
    return P


def quieto(f, t):
    """Respira hondo, cambia el peso, mira a los lados y sopesa el martillo."""
    resp = .5 - .5 * cos(2 * f)
    peso = sen(f, .05)
    sopesa = suave(.50, .60, f) * suave(.78, .66, f)
    P = base_(f, mira=18 * sen(f), resp=resp, peso=peso)
    P.brazo_mango("d", tuple(MANO + (0, .004 * sen(f), .012 * resp - .020 * sopesa)), (-1, .5, -.5), tuple(MANGO_ + (-.10 * sopesa + .03 * sen(f, .2), -.10 * sopesa, 0)))
    P.brazo("i", tuple(IZQ + (0, 0, .010 * resp)), (1, .55, -.2), palma=tuple(PALMA_I))
    P.mano("i", .42 + .22 * sen(f, .3))
    P.hijo("pelo", PO.giro(PO.X, 3 + 2.5 * sen(2 * f, .15)) @ PO.giro(PO.Z, -5 * sen(f, .12)))
    return pasar(P, ((1.5 * sen(f), 1.5 * cos(f), 3 * sen(f)), (0, 0, .012 * sen(2 * f))),
                 {"barba": (-1.5 - 2.5 * sen(2 * f, .12), 4 * sen(f, .10), 0), "trenza_i": (-2 - 3 * sen(2 * f, .18), 6 * sen(f, .14), 0), "trenza_d": (-2 - 3 * sen(2 * f, .21), 6 * sen(f, .17), 0)})


def caminar(f, t):
    """Va montado en la nube, volcado para adelante, con el martillo por delante y el pelo atrás."""
    P = base_(f, inc=15 + 2 * sen(f), resp=.4 + .3 * sen(f, .2), peso=.5 * sen(f, .1))
    P.brazo_mango("d", tuple(A((-.390, -.225, .745)) + (0, .010 * sen(f, .15), .016 * sen(f, .1))), (-1, .1, -.7), (-.58, -.42 + .06 * sen(f, .2), .70))
    P.brazo("i", (.330, .085, .610 + .016 * sen(f, .3)), (1, .8, 0), palma=(-.2, .2, -1))
    P.mano("i", .30 + .10 * sen(f, .4))
    P.hijo("pelo", PO.giro(PO.X, 30 + 7 * sen(f, .3) + 3 * sen(2 * f, .1)) @ PO.giro(PO.Z, 5 * sen(f, .45)))
    for l in "di":
        P.hijo(f"falda_tra_{l}", PO.giro(PO.X, 14 + 6 * sen(f, .35 if l == "d" else .45)))
    return pasar(P, ((4 + 2 * sen(f), 2 * sen(f, .25), 0), (0, .02, .02 * sen(f, .4))),
                 {"barba": (5 + 4 * sen(f, .35), 7 * sen(f, .30), 0), "trenza_i": (8 + 7 * sen(f, .40), 12 + 9 * sen(f, .36), 0), "trenza_d": (8 + 7 * sen(f, .48), -12 + 9 * sen(f, .44), 0)})


def mezcla(t, claves):
    """claves = [(segundos, tupla de números)]"""
    return tuple(C.T.pasa(t, *[(k, v[i]) for k, v in claves]) for i in range(len(claves[0][1])))


G0 = (*MANO, *MANGO_)
#                  la mano (x, y, z), hacia dónde sale el mango (x, y, z), cuánto se inclina, cuánto se estira, cuánto gira
GOLPE = [(0, (*G0, 0, 0, 0)), (.09, (-.300, .060, .760, -.45, .60, .70, -7, .25, -18)), (.23, (-.150, -.020, 1.150, -.06, .06, 1.0, -13, 1, -6)), (.33, (-.145, -.045, 1.155, -.02, -.08, 1.0, -10, 1, 0)),
         (.45, (-.115, -.400, .650, .02, -1.0, .05, 23, 0, 18)), (.52, (-.115, -.395, .585, .02, -1.0, -.22, 27, 0, 18)), (.64, (-.130, -.385, .610, -.02, -1.0, -.05, 22, 0, 15)), (1.0, (*G0, 0, 0, 0))]


def atacar(f, t):
    """Toma envión, levanta el martillo al cielo (a los 0,25 s, cuando usa su poder: ahí le baja el rayo), lo descarga para adelante, rebota y vuelve."""
    x, y, z, hx, hy, hz, inc, sube, giro = mezcla(t, GOLPE)
    # lo que cuelga llega tarde
    x1, y1, z1, _, _, _, inc1, sube1, giro1 = mezcla(max(t - .085, 0), GOLPE)
    tarde = (inc - inc1) * suave(1.0, .8, t)
    P = PO.Pose()
    P.tronco(pos=(0, -.010 - .02 * max(inc, 0) / 20, -.016 - .025 * max(inc, 0) / 20 + .024 * sube), cadera=(3 + inc * .35, -8 + giro * .4, 0), columna=(-2 + inc * .4, 4 + giro * .3, 0), pecho=(-5 + inc * .5, 6 + giro * .5, 0), cabeza=(6 - 26 * sube + inc * .3, 0, 0), mirada=.8)
    P.hombro("d", 2 + 18 * sube, 0)
    P.hombro("i", 2 + 6 * sube, 0)
    piernas(P)
    P.faldas(1.02)
    P.brazo_mango("d", (x, y, z), (-1, .4, -.3 + .5 * sube), (hx, hy, hz))
    k = float(suave(0, .3, t) * suave(1.0, .6, t))
    P.brazo("i", tuple(IZQ + (.045 * sube + .02 * k, -.10 * sube + .10 * k * (1 - sube), .16 * sube + .03 * k)), (1, .55, -.3), palma=(-.3, .3 - .2 * k, -1))
    P.mano("i", .42 - .12 * k - .28 * sube)
    P.hijo("pelo", PO.giro(PO.X, 3 + 1.1 * tarde + 6 * sube) @ PO.giro(PO.Z, .5 * (giro1 - giro)))
    return pasar(P, ((0, 0, 0), (0, 0, -.03 * max(inc, 0) / 20)),
                 {"barba": (float(np.clip(.7 * tarde - 1.5 - .4 * inc1, -24, 12)), .3 * (giro1 - giro), 0), "trenza_i": (float(np.clip(1.0 * tarde - 2 - .7 * inc1, -36, 16)), .6 * (giro1 - giro), 0),
                  "trenza_d": (float(np.clip(1.0 * tarde - 2 - .7 * inc1, -36, 16)), .6 * (giro1 - giro), 0)})


def morir(f, t):
    """Alza el martillo y se lo traga la nube, que sube y se cierra (la pone thor3d.gd)."""
    k = float(suave(0, .45, f))
    P = base_(0, inc=-12 * k, resp=k)
    P.brazo_mango("d", tuple(MANO * (1 - k) + A((-.150, -.040, 1.140)) * k), (-1, .5, -.4 + .5 * k), tuple(MANGO_ * (1 - k) + A((-.1, .05, 1.0)) * k))
    P.brazo("i", tuple(IZQ * (1 - k) + A((.36, -.10, .86)) * k), (1, .55, -.2), palma=(-.3, .3 - .2 * k, -1))
    P.mano("i", .42 - .30 * k)
    P.hijo("pelo", PO.giro(PO.X, 3 + 22 * k))
    return pasar(P, ((0, 0, 60 * f), (0, 0, .28 * f * f)), {"barba": (-1.5 - 10 * k, 0, 0), "trenza_i": (-2 - 14 * k, 16 * k, 0), "trenza_d": (-2 - 14 * k, -16 * k, 0)})


if __name__ == "__main__":
    e = armar()
    if os.environ.get("MIRAR"):
        C.mirar(e, os.environ["MIRAR"], float(os.environ.get("ANCHO", 3.0)))
        sys.exit()
    e.sacar(HUESOS, {"quieto-loop": (3.0, quieto), "caminar-loop": (1.6, caminar), "atacar_1": (1.0, atacar), "morir": (1.8, morir)}, paso=2.4, sombreador="thor",
            datos="shader_parameter/polvo = Color(0.45, 0.70, 1, 1)\nshader_parameter/trasluz = Color(1, 0.6, 0.35, 1)\nmetadata/ejes = [%s]\n" % ", ".join("Vector3(%.4f, %.4f, %.4f)" % (v[0], v[2], -v[1]) for v in (GOLPEA, EJE)))
