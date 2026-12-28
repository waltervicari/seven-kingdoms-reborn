"""Rokken: un gigante hecho de peñascos, sin cuello, con la cabeza como una laja hundida entre los hombros, dos ranuras encendidas por ojos y brazos que casi arrastran. Es de la
misma piedra que su guarida: bandas pardas, hierro rojo en las grietas, tierra y algo de liquen. Cada peñasco va suelto: al morir se desarma. Mandan su lámina y sus dibujos
del mapa. GPL-3.0-or-later. Parte de 7k-moderno."""
import math

import numpy as np

import escultura as S
import taller_unidad as T
from bipedo import Bipedo
from fluido import acto, suelto
from escultura import Arcilla, Parte, celdas, fractal, giro, lomos, mezcla, paso_suave, ruido

I = lambda p: np.asarray(p, float) * (-1, 1, 1)
# ---------------------------------------------------------------- medidas, del lado izquierdo (+X). El soldado mide 0,85; éste, encorvado como anda, 1,55
CADERA, PECHO, CABEZA = (0, .02, .66), (0, .03, .80), (0, -.135, 1.300)
HOMBRO, CODO, MUNECA = (.395, .010, 1.205), (.505, .030, .815), (.540, -.040, .455)
MUSLO, RODILLA, TOBILLO = (.150, .010, .640), (.190, -.030, .375), (.200, .020, .120)
HUESOS = {"cadera": (CADERA, None), "pecho": (PECHO, "cadera"), "costado": ((-.12, .03, 1.02), "pecho"), "cabeza": (CABEZA, "pecho")}
for l, f in (("d", I), ("i", np.array)):
    HUESOS |= {f"brazo_{l}": (tuple(f(HOMBRO)), "pecho"), f"antebrazo_{l}": (tuple(f(CODO)), f"brazo_{l}"), f"mano_{l}": (tuple(f(MUNECA)), f"antebrazo_{l}"),
               f"muslo_{l}": (tuple(f(MUSLO)), "cadera"), f"pierna_{l}": (tuple(f(RODILLA)), f"muslo_{l}"), f"pie_{l}": (tuple(f(TOBILLO)), f"pierna_{l}")}


# ---------------------------------------------------------------- la piedra
def capas(P, sem=0):
    """La altura en las bandas de la piedra: inclinadas y onduladas, distintas en cada peñasco."""
    a = np.array([[.25, -.18, 1], [-.35, .22, .9], [.55, .30, .75], [-.12, -.5, .85]])[sem % 4]
    return P @ (a / np.linalg.norm(a)) + .030 * fractal(P, 4, 3, 20 + sem)


DE_LEJOS = False


def roca(a, sem=0, tosco=1.0, bandas=1.0):
    """Lascas planas, bandas comidas por el agua, grietas y grano. De lejos, sólo el bulto: las grietas no dejan bajar los triángulos."""
    if DE_LEJOS:
        return a.relieve(lambda P: tosco * (.012 * fractal(P, 7, 2, 4 + sem) + .022 * (celdas(P * (1, 1, 1.25), 6.5, sem + 1)[2] - .5)), .045)

    def f(P):
        d1, d2, q = celdas(P * (1, 1, 1.25), 6.5, sem + 1)
        lasca = .030 * (q - .5) * paso_suave(.02, .16, d2 - d1) - .016 * paso_suave(.10, .0, d2 - d1)
        h = capas(P, sem)
        dura = ruido(np.stack([h * 0 + sem, h * 0, h], 1), 15, 3)
        r = lasca + bandas * (.013 * dura + .0050 * np.sin(h * 210 + 5 * ruido(P, 5, 2)) * paso_suave(-.3, .3, ruido(P, 5, 8)))
        r += .012 * fractal(P, 12, 4, 4 + sem) - .016 * paso_suave(.90, .985, lomos(P, (5, 5, 5), 2, 7 + sem))
        return r * tosco
    return a.relieve(f, .045)


def piedra(sem=0):
    def pinta(P, N, cav, ao):
        g, m = fractal(P, 5, 4, 1 + sem), fractal(P, 21, 4, 5 + sem)
        h = capas(P, sem)
        banda = ruido(np.stack([h * 0 + sem, h * 0, h], 1), 24, 3) + .35 * ruido(np.stack([h * 0, h * 0 + 1, h], 1), 75, 5)
        c = mezcla((.285, .205, .170), (.425, .320, .262), paso_suave(-.55, .55, .75 * banda + .5 * g + .25 * m))
        c = mezcla(c, (.50, .405, .335), .26 * paso_suave(.30, .62, banda) * paso_suave(-.2, .3, m))                # las vetas claras
        c = mezcla(c, (.40, .205, .135), .36 * paso_suave(.02, .45, fractal(P, 8, 4, 31 + sem)) * paso_suave(.35, -.25, banda))          # hierro
        d1, d2, q = celdas(P * (1, 1, 1.25), 6.5, sem + 1)
        c = c * (.86 + .28 * q[:, None])
        c = mezcla(c, (.63, .54, .45), .55 * paso_suave(.06, .34, cav + .10 * m))                              # el canto gastado
        gr = paso_suave(.90, .985, lomos(P, (5, 5, 5), 2, 7 + sem))
        hueco = np.clip(paso_suave(-.03, -.32, cav) * .75 + paso_suave(.58, .14, ao) * .85 + gr * .8, 0, .94)
        c = mezcla(c, (.070, .046, .036), hueco)
        # liquen y polvo donde da el cielo
        arriba = paso_suave(.35, .85, N[:, 2]) * paso_suave(.45, .8, ao)
        c = mezcla(c, mezcla((.33, .345, .185), (.52, .53, .37), paso_suave(-.2, .5, ruido(P, 60, 4))), .38 * arriba * paso_suave(.16, .36, fractal(P, 9, 4, 41 + sem)))
        barro = paso_suave(.22, .0, P[:, 2] + .09 * fractal(P, 9, 3, 8))
        c = mezcla(c, (.165, .115, .080), .7 * barro)

        def alto(Q):
            hq = capas(Q, sem)
            return .0022 * ruido(np.stack([hq * 0 + sem, hq * 0, hq], 1), 95, 5) + .0030 * fractal(Q, 48, 4, 3) - .0030 * paso_suave(.40, .70, ruido(Q, 85, 6)) - .0035 * paso_suave(.93, .99, lomos(Q, 17, 2, 9))
        return dict(color=c, rug=.86 - .16 * paso_suave(.05, .35, cav) + .06 * m, alto=alto)
    return pinta


OJO = (.058, -.262, 1.398)


def cabeza_(P, N, cav, ao):
    r = piedra(2)(P, N, cav, ao)
    A = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)
    d = np.linalg.norm((A - np.array(OJO)) / (.050, .070, .020), axis=1)
    k = paso_suave(1.55, .8, d)                                       # la piedra de alrededor, al rojo
    r["color"] = mezcla(r["color"], (.95, .10, .01), .85 * k)
    r["brilla"] = .32 * k ** 2
    return r


def ojo_(P, N, cav, ao):
    x = (P[:, 0] - OJO[0]) / .045
    c = mezcla((1.0, .42, .06), (1.0, .07, .0), paso_suave(.1, .9, np.hypot(x, (P[:, 2] - OJO[2]) / .012)))
    return dict(color=c, brilla=1.0, rug=.5)


# ---------------------------------------------------------------- los peñascos
def _rajadura(q):
    """De qué lado de la rajadura del pecho queda cada punto, y a cuánto."""
    return (q[:, 0] + .12 + .35 * (q[:, 2] - 1.05) + .050 * fractal(q, 5, 3, 13)) * .9


def pecho_(P, N, cav, ao):
    """Lo de adentro, que se ve cuando se abre: piedra fresca, más clara, y sin la sombra de la otra mitad."""
    r = piedra(0)(P, N, cav, ao)
    k = paso_suave(.016, .008, np.abs(_rajadura(P)))
    c = mezcla((.33, .235, .18), (.57, .44, .35), paso_suave(-.5, .5, fractal(P, 26, 4, 3) + .4 * ruido(P, (6, 6, 40), 5)))
    r["color"] = mezcla(r["color"], c, k)
    r["ao"] = np.maximum(ao, .85 * k)
    return r


def tronco():
    a = Arcilla((-.47, -.36, .72), (.47, .37, 1.47), .0060)
    a.bola((0, .035, 1.120), (.365, .265, .255)).bola((0, .100, 1.240), (.300, .200, .180), .10)
    for f in (1, -1):
        a.bola((f * .185, -.075, 1.115), (.185, .185, .200), .06)
        a.bola((f * .300, .030, 1.245), (.130, .165, .130), .05)
        a.bola((f * .400, .010, 1.200), (.135, .150, .150), .03, saca=True)                                  # donde encaja el hombro
    a.bola((0, .0, .890), (.235, .185, .140), .07)
    a.bola((0, -.175, 1.375), (.150, .150, .075), .05, saca=True)                                           # y la cabeza

    def surcos(P):                                                                                       # las canaletas de arriba abajo que tiene en la lámina
        an = np.arctan2(P[:, 0], -(P[:, 1] - .03))
        k = paso_suave(.80, .92, P[:, 2]) * paso_suave(1.33, 1.22, P[:, 2])
        return -.030 * k * paso_suave(.35, 1, np.cos(an * 13 + 3.0 * ruido(P, 3.5, 3))) * (.5 + .5 * ruido(P, 5, 6))
    a.relieve(surcos, .06)
    return roca(a, 0, 1.15)


def _parte_del_tronco(cual):
    """La rajadura que lo cruza: al morir se abre en dos."""
    _T = tronco()
    a = Arcilla(_T.o, _T.o + (_T.n - 1) * _T.paso, .0060)
    a.paso, a.n, a.F = _T.paso, _T.n, _T.F.copy()
    ej = [np.arange(a.n[k]) * a.paso + a.o[k] for k in range(3)]
    P = np.stack(np.meshgrid(*ej, indexing="ij"), -1).reshape(-1, 3)
    c = np.abs(P[:, 0] + .12) < .34
    d = np.full(len(P), 1.0) * np.sign(P[:, 0] + .12)
    q = P[c]
    d[c] = _rajadura(q)
    d = d.reshape(a.n)
    a.F = np.maximum(a.F, (.0035 - d) if cual == "pecho" else (d + .0035)).astype(np.float32)
    return a


def panza():
    a = Arcilla((-.30, -.24, .50), (.30, .26, .90), .0055)
    a.bola((0, .010, .720), (.205, .165, .125)).bola((.095, .02, .665), (.115, .130, .090), .04).bola((-.10, .015, .660), (.115, .130, .090), .04)
    return roca(a, 1, .9)


def cabeza():
    a = Arcilla((-.22, -.36, 1.22), (.22, .10, 1.54), .0036)
    a.bola((0, -.135, 1.335), (.118, .125, .085))
    a.pone(lambda P: np.linalg.norm((P - (0, -.135, 1.405)) / (.182, .172, .080), axis=-1) * .10 - .10, (-.19, -.32, 1.32), (.19, .05, 1.49), .02)
    for f in (1, -1):                                                                                    # las ranuras, bajo la visera
        a.bola((f * OJO[0], OJO[1] - .030, OJO[2] - .002), (.054, .055, .0150), .005, giro(0, f * 15, 0), saca=True)
    a.bola((0, -.285, 1.340), (.085, .060, .012), .006, saca=True)                                         # algo como una boca
    a.bola((0, -.285, 1.425), (.150, .040, .022), .02)
    return roca(a, 2, .55, .8)


def ojo():
    return Arcilla((OJO[0] - .06, OJO[1] - .03, OJO[2] - .035), (OJO[0] + .06, OJO[1] + .03, OJO[2] + .035), .0028).bola((OJO[0], OJO[1] + .006, OJO[2] - .001), (.046, .016, .0110), 0, giro(0, 15, 0))


def brazo():
    a = Arcilla((.23, -.21, .74), (.66, .22, 1.40), .0055)
    a.bola((.405, .010, 1.205), (.150, .155, .150)).bola((.440, .0, 1.250), (.105, .120, .090), .03)
    a.bola((.465, .025, .985), (.105, .110, .125), .025)
    for p, r in (((.385, .085, 1.065), .040), ((.520, -.055, 1.090), .036), ((.425, -.090, 1.055), .034)):
        a.bola(p, (r * 1.1, r, r * .85), .008)
    return roca(a, 3, .95)


def antebrazo():
    a = Arcilla((.35, -.19, .38), (.70, .21, .94), .0052)
    a.bola((.505, .030, .820), (.092, .095, .080))
    a.bola((.525, .005, .640), (.128, .132, .165), .025).bola((.555, -.030, .590), (.090, .110, .115), .03)
    a.bola((.440, .090, .745), (.036, .032, .030), .008).bola((.590, -.050, .765), (.034, .036, .030), .008)
    return roca(a, 1, .95)


def mano():
    a = Arcilla((.41, -.21, .17), (.68, .12, .52), .0042)
    a.caja((.545, -.045, .400), (.058, .092, .062), .030)
    a.bola((.545, -.040, .450), (.066, .080, .050), .02)
    for i, y in enumerate((-.112, -.045, .024)):
        z = (.012, 0, .014)[i]
        a.caja((.556, y, .322 + z), (.036, .031, .040), .014, .006, giro(0, 8, 0)).caja((.546, y - .004, .252 + z), (.031, .027, .038), .012, .004, giro(0, -14, 0))
    a.caja((.490, -.112, .365), (.030, .034, .040), .014, .006, giro(24, 20, 0)).caja((.474, -.142, .310), (.025, .028, .034), .012, .004, giro(28, 8, 0))
    return roca(a, 0, .42, .8)


def muslo():
    a = Arcilla((.03, -.16, .36), (.33, .19, .76), .0052)
    a.bola((.160, .010, .620), (.118, .128, .115)).bola((.180, -.005, .500), (.094, .100, .095), .025)
    return roca(a, 2, .85)


def pierna():
    a = Arcilla((.05, -.18, .08), (.35, .18, .48), .0050)
    a.bola((.190, -.035, .385), (.088, .092, .075)).bola((.200, .010, .235), (.108, .118, .125), .022)
    a.bola((.265, -.055, .330), (.032, .034, .028), .008)
    return roca(a, 0, .85)


def pie():
    a = Arcilla((.05, -.30, -.012), (.37, .19, .22), .0046)
    a.caja((.205, -.045, .062), (.112, .165, .058), .035, 0, giro(4, 0, 0)).bola((.202, .025, .115), (.090, .095, .065), .03)
    for i, x in enumerate((.140, .208, .272)):
        a.caja((x, -.215 + .012 * i, .038), (.034, .050, .034), .016, .008)
    roca(a, 3, .6, .8)
    a.pone(lambda P: P[..., 2] - .002, (.05, -.30, -.012), (.37, .19, .002), 0, saca=True)
    return a


def lejos(f, *a):
    global DE_LEJOS
    DE_LEJOS = True
    r = f(*a)
    DE_LEJOS = False
    return r


PARTES = [
    Parte("pecho", _parte_del_tronco("pecho"), "pecho", pecho_, 2200, cortes=11, minimo=130, lejos=lejos(_parte_del_tronco, "pecho")),
    Parte("costado", _parte_del_tronco("costado"), "costado", pecho_, 1700, cortes=11, minimo=100, lejos=lejos(_parte_del_tronco, "costado")),
    Parte("panza", panza(), "cadera", piedra(1), 560, nitido=.8, cortes=8, minimo=40, lejos=lejos(panza)),
    Parte("cabeza", cabeza(), "cabeza", cabeza_, 1100, nitido=1.6, cortes=8, minimo=70, lejos=lejos(cabeza), peso=1.2),
    Parte("ojo", ojo(), "cabeza", ojo_, 60, espejo="cabeza", nitido=1.0, cortes=2, minimo=8),
    Parte("brazo", brazo(), "brazo_i", piedra(3), 720, espejo="brazo_d", cortes=8, minimo=52, lejos=lejos(brazo)),
    Parte("antebrazo", antebrazo(), "antebrazo_i", piedra(1), 640, espejo="antebrazo_d", cortes=8, minimo=48, lejos=lejos(antebrazo)),
    Parte("mano", mano(), "mano_i", piedra(0), 620, espejo="mano_d", cortes=8, minimo=44, lejos=lejos(mano)),
    Parte("muslo", muslo(), "muslo_i", piedra(2), 340, espejo="muslo_d", nitido=.9, cortes=7, minimo=26, lejos=lejos(muslo)),
    Parte("pierna", pierna(), "pierna_i", piedra(0), 400, espejo="pierna_d", cortes=7, minimo=30, lejos=lejos(pierna)),
    Parte("pie", pie(), "pie_i", piedra(3), 400, espejo="pie_d", cortes=7, minimo=30, lejos=lejos(pie))]

# ---------------------------------------------------------------- cómo se mueve: pesa, y cada paso se siente
B = Bipedo(HUESOS)
PASO, APOYO = 1.10, .66
_s = lambda x: math.sin(2 * math.pi * x)
_c = lambda x: math.cos(2 * math.pi * x)
v3 = lambda *a: np.array(a, float)
DEDOS = (0, 0, -1)                                       # hacia dónde apuntan en la pose de modelado


def torso(q, baja=.04, inclina=20, tuerce=0, x=0, y=.05, ladea=0, mira=0, cabeza=0):
    q.va("cadera", (x, y, -baja), (inclina * .25, ladea * .4, tuerce * .25))
    q.gira("pecho", inclina * .75, ladea * .6, tuerce * .75)
    q.va("cabeza", (0, 0, 0), (-inclina * .75 + mira, 0, -tuerce * .7 + cabeza))


def mano(q, l, donde, dedos, codo=None):
    f = -1 if l == "d" else 1
    q.brazo(l, donde, (f * 1, .8, 0) if codo is None else codo, (DEDOS, dedos))


def pies(q, d=(-.05, .08, 0), i=(.05, -.10, 0), pd=0, pi=0):
    q.pierna("d", d, pd, 16, (.25, -1, 0))
    q.pierna("i", i, pi, 12, (.25, -1, 0))


def quieto(f, t):
    q = B.pose()
    r = _s(f)
    torso(q, .050 + .010 * r, 20 + 1.8 * r, 3 * _s(f + .2), x=.012 * _s(f + .15), cabeza=18 * max(0, _s(f + .05)) ** 3 - 20 * max(0, -_s(f + .05)) ** 3)
    pies(q)
    mano(q, "d", (-.560, -.190, .470 + .012 * r), (.10, -.10, -1))
    mano(q, "i", (.565, -.230, .490 + .012 * _s(f + .12)), (-.10, -.14, -1))
    return q.sale()


def caminar(f, t):
    q = B.pose()
    # el cuerpo cae sobre el pie que pisa, y se frena de golpe
    golpe = sum(math.exp(-((f - c) % 1) / .07) for c in (.02, .52))
    torso(q, .060 + .026 * _c(2 * f + .15) + .012 * golpe, 25 + 2.5 * _s(2 * f + .1), 17 * _s(f + .04), x=.050 * _s(f + .28), ladea=6 * _s(f + .28), mira=2 * golpe, cabeza=2 * _s(f))
    for l, g in (("d", f), ("i", f + .5)):
        a, z = T.pisada(g, PASO, .120, APOYO)
        p = float(np.interp(g % 1, [0, .08, .48, .66, .78, .92, 1.0], [12, 0, 0, -22, -16, 12, 12]))
        q.pierna(l, ((-1 if l == "d" else 1) * .005, a, z + max(-p, 0) * .0032), p, 12, (.22, -1, 0))
    b = _s(f + .04)
    mano(q, "d", (-.545, -.130 + .330 * b, .485 + .075 * b * b), (.10, -.10 + .45 * b, -1))
    mano(q, "i", (.545, -.130 - .330 * b, .485 + .075 * b * b), (-.10, -.10 - .45 * b, -1))
    return q.sale()


# ---- la pelea: todo empieza en la cadera, sigue por el pecho y termina en el puño. Las manos y los pies, como los piden mano() y pies()
G = dict(baja=.095, inclina=27, tuerce=4, x=.012, y=.030, ladea=0, mira=-4, gira=0,
         md=(-.500, -.390, .600), dd=(.25, -.55, -.80), kd=(-1, .8, 0), mi=(.500, -.430, .640), di=(-.25, -.55, -.80), ki=(1, .8, 0),
         pd=(-.070, .120, 0), ad=0, pi=(.070, -.130, 0), ai=0)


def pelea(v):
    q = B.pose()
    torso(q, v.baja, v.inclina, v.tuerce, v.x, v.y, v.ladea, v.mira, v.gira)
    pies(q, v.pd, v.pi, v.ad, v.ai)
    mano(q, "d", v.md, v.dd, v.kd)
    mano(q, "i", v.mi, v.di, v.ki)
    return q


def guardia(f, t):
    """Los puños cerrados delante, y el peso que se le va de una pierna a la otra: cuando apoya, se hunde."""
    v = acto(1, G)(0)
    a, b, c = _s(f), 1 - _c(f), _s(2 * f)                    # valen cero al empezar: de ahí salen los golpes
    v.x += .048 * a
    v.baja += .016 * c * c + .008 * b
    v.ladea += 4.5 * a
    v.tuerce += 6 * a
    v.inclina += 2.2 * c
    v.gira += 5 * b * .5 - 6 * a
    v.md = v3(*v.md) + v3(.030 * a, .022 * a, .024 * a + .012 * c)
    v.mi = v3(*v.mi) + v3(.030 * a, .022 * -a, -.024 * a + .012 * c)
    return pelea(v).sale()


# De abajo para arriba, como en 1997: se agacha con los dos puños contra la panza, y el izquierdo sale con todo el cuerpo detrás, pasa por el pecho del otro y termina en alto. Toca a los 0,5 s
_uno = acto(1.0, G,
            (.12, dict(baja=.120, inclina=31)),
            (.29, dict(baja=.225, inclina=47, tuerce=30, x=-.020, y=.105, ladea=-4, mira=-14, md=(-.270, -.420, .440), dd=(.75, -.45, -.5), mi=(.340, -.250, .330), di=(-.45, -.60, -.65), ki=(1, .9, .1), pd=(-.075, .165, 0), pi=(.070, -.120, 0))),
            (.40, dict(baja=.200, inclina=43, tuerce=10, x=.010, y=.020, md=(-.440, -.330, .470), dd=(.30, -.30, -.9), mi=(.340, -.420, .360), di=(-.25, -.90, -.40), pi=(.075, -.250, .050), ai=8)),
            (.50, dict(baja=.105, inclina=23, tuerce=-28, x=.045, y=-.160, ladea=4, mira=-8, md=(-.610, .030, .560), dd=(.05, .10, -1), mi=(.150, -.890, .710), di=(-.02, -.97, .22), ki=(1, .1, -.6), pi=(.075, -.300, 0), ai=0, pd=(-.075, .175, .066), ad=-14)),
            (.565, dict(baja=.055, inclina=9, tuerce=-37, y=-.150, mira=-14, md=(-.630, .120, .580), mi=(.200, -.710, 1.330), di=(-.05, -.50, .86), ki=(1, .3, -.3))),
            (.65, dict(baja=.035, inclina=1, tuerce=-40, x=.045, y=-.080, mira=-16, md=(-.640, .150, .590), mi=(.285, -.440, 1.630), di=(-.08, -.25, 1), ki=(1, .3, 0), pi=(.075, -.300, 0), pd=(-.075, .175, .074), ad=-16)),
            (.74, dict(baja=.060, inclina=8, tuerce=-32, y=-.060, mi=(.350, -.480, 1.520), di=(-.05, -.60, .8))),
            (.87, dict(baja=.110, inclina=25, tuerce=-10, x=.030, y=-.010, ladea=1, mira=-6, md=(-.560, -.200, .590), mi=(.470, -.500, .930), di=(-.20, -.85, -.10), pi=(.072, -.200, .035), ai=6, pd=(-.072, .145, .012), ad=-4)),
            tarde=dict(mira=.03, md=.03, dd=.03, ladea=.02))

# El segundo: levanta el derecho atrás de la cabeza, aguanta ahí todo ese peso, y lo baja como quien parte una piedra; el otro brazo se le va para atrás. Toca a los 0,667 s
_dos = acto(1.2, G,
            (.12, dict(baja=.130, inclina=33, tuerce=12, y=.020, md=(-.520, -.330, .500))),
            (.34, dict(baja=.075, inclina=2, tuerce=-34, x=-.050, y=.110, ladea=7, mira=-6, md=(-.640, .260, 1.450), dd=(-.25, .55, .80), kd=(-1, .5, -.2), mi=(.440, -.560, .860), di=(-.20, -.95, -.10), pi=(.070, -.140, .045), ai=12, pd=(-.075, .190, 0))),
            (.47, dict(baja=.055, inclina=-9, tuerce=-43, x=-.045, y=.135, mira=-2, md=(-.500, .310, 1.710), dd=(-.05, .60, .85), kd=(-1, .5, .3), mi=(.420, -.620, .930), di=(-.15, -1, .05), pi=(.072, -.190, .100), ai=16)),
            (.575, dict(baja=.105, inclina=14, tuerce=-16, x=.010, y=.010, md=(-.420, -.250, 1.690), dd=(.02, -.55, .85), kd=(-1, .1, .5), mi=(.560, -.330, .820), di=(.10, -.6, -.7), pi=(.075, -.300, .030), ai=6)),
            (.6667, dict(baja=.200, inclina=50, tuerce=26, x=.045, y=-.170, ladea=-2, mira=-14, md=(-.180, -.910, .720), dd=(.05, -.95, -.40), kd=(-1, .2, .5), mi=(.690, .150, .860), di=(.50, .55, -.65), ki=(1, .4, .3), pi=(.075, -.340, 0), ai=0, pd=(-.075, .230, .114), ad=-26)),
            (.74, dict(baja=.240, inclina=62, tuerce=40, y=-.180, mira=-10, md=(-.110, -.730, .270), dd=(.12, -.45, -.9), mi=(.760, .330, 1.140), di=(.65, .75, .25), ki=(.7, .8, .3), pd=(-.075, .235, .128), ad=-30)),
            (.80, dict(baja=.222, inclina=59, md=(-.110, -.730, .300))),
            (.90, dict(baja=.215, inclina=56, tuerce=38, x=.045, y=-.125, ladea=-3, md=(-.130, -.680, .310), dd=(.12, -.45, -.9), mi=(.750, .230, 1.040), di=(.65, .55, -.1), pi=(.075, -.340, 0), pd=(-.075, .225, .108), ad=-25)),
            (1.06, dict(baja=.140, inclina=39, tuerce=16, x=.028, y=-.030, mira=-6, md=(-.400, -.520, .480), mi=(.610, -.180, .740), di=(.10, -.35, -.9), pi=(.072, -.215, .040), ai=6, pd=(-.072, .160, .036), ad=-8)),
            tarde=dict(mira=.03, mi=.03, di=.045, ladea=.02))

# Le dan: es de piedra. El golpe le gira los hombros y se queda firme
_golpe = acto(.5, G,
              (.09, dict(baja=.075, inclina=14, tuerce=18, x=-.018, y=.070, ladea=-6, mira=-12, gira=16, md=(-.540, -.260, .660), mi=(.560, -.330, .750), di=(.05, -.6, -.7))),
              (.20, dict(baja=.128, inclina=25, tuerce=10, y=.062, ladea=-2, mira=-2, gira=6, md=(-.530, -.330, .560))),
              (.34, dict(baja=.108, inclina=29, tuerce=2, y=.042)),
              tarde=dict(mira=.02, gira=.02, mi=.02, di=.02))


def _monton():
    r = {}

    def deja(h, medio, donde, g):
        R = giro(*g)
        r[h] = R, np.asarray(donde, float) - R @ (np.asarray(medio, float) - B.p0[h])
    deja("pecho", (.12, .03, 1.10), (.16, .06, .235), (62, 12, 25))
    deja("costado", (-.20, .03, 1.10), (-.26, .12, .185), (20, -78, -20))
    deja("cadera", (0, .01, .71), (.02, .36, .125), (70, 0, 40))
    deja("cabeza", (0, -.135, 1.38), (-.05, -.42, .085), (-10, 14, 30))
    for l, f in (("d", -1), ("i", 1)):
        w = I if l == "d" else np.array
        deja(f"brazo_{l}", w((.435, .01, 1.12)), (f * .46, -.10 + f * .08, .125), (80, f * 20, f * 50))
        deja(f"antebrazo_{l}", w((.525, .0, .68)), (f * .58, -.42 + f * .05, .115), (86, 0, f * 24 + 10))
        deja(f"mano_{l}", w((.545, -.05, .36)), (f * .42, -.70 + f * .04, .060), (30, f * 78, f * 30))
        deja(f"muslo_{l}", w((.17, 0, .57)), (f * .34, .42 - f * .05, .098), (70, 0, f * 66))
        deja(f"pierna_{l}", w((.20, 0, .27)), (f * .60, .24 + f * .06, .100), (84, 0, -f * 40))
        deja(f"pie_{l}", w((.20, -.05, .06)), (f * .40, .66 + f * .04, .068), (10, f * 12, f * 60))
    return r


# Se desarma: el golpe lo arquea, las piernas se le vencen, y los peñascos se van soltando de arriba para abajo; el pecho, que es lo que más pesa, cae al final sobre los demás
_vence = acto(1.2, G,
              (.11, dict(baja=.070, inclina=-4, tuerce=18, x=-.020, y=.110, ladea=-6, mira=-20, gira=14, md=(-.640, -.120, .760), dd=(-.25, -.45, -.85), mi=(.680, -.150, .860), di=(.35, -.40, -.8), pd=(-.075, .170, .020), ad=6)),
              (.26, dict(baja=.170, inclina=4, tuerce=22, y=.135, ladea=-9, mira=-6, md=(-.640, -.060, .560), mi=(.690, -.060, .640), pd=(-.080, .200, 0), ad=0)),
              (.55, dict(baja=.420, inclina=16, tuerce=26, y=.150, ladea=-14)), vuelve=False)
_dobla = acto(1.2, G,
              (.11, dict(baja=.060, inclina=8, tuerce=-10, y=-.040, ladea=5, mira=-24, gira=-10, md=(-.640, -.100, .720), mi=(.660, -.120, .780), pi=(.075, -.190, .030))),
              (.26, dict(baja=.190, inclina=34, tuerce=-14, y=-.140, ladea=8, mira=-8, md=(-.600, -.420, .480), mi=(.620, -.460, .520), pi=(.080, -.240, 0))),
              (.55, dict(baja=.430, inclina=64, tuerce=-18, y=-.200, ladea=10)), vuelve=False)
_cuando = {"cabeza": .15, "costado": .19, "pecho": .30, "cadera": .27}
_cuando |= {f"{h}_{l}": t + (.035 if l == "i" else 0) for h, t in (("mano", .11), ("antebrazo", .14), ("brazo", .18), ("muslo", .30), ("pierna", .33), ("pie", .36)) for l in "di"}


def derrumbe(a, reposo):
    """f(fase, segundos): cada peñasco va con el cuerpo hasta que le toca; ahí se suelta con la velocidad que traía, cae, pica y queda en su lugar del montón."""
    va = {}
    for h, t in _cuando.items():
        x0, x1 = (pelea(a(t + d)).global_(h) for d in (-.02, .02))
        va[h] = suelto(t, pelea(a(t)).global_(h), (x1[1] - x0[1]) / .04, reposo[h])

    def f(fase, t):
        p = pelea(a(t))
        q = B.pose()
        for h in B.padre:
            q.solo(h, *(p.global_(h) if t <= _cuando[h] else va[h](t)))
        return q.sale()
    return f


def _para_adelante(r):
    """El mismo montón, más adelante y torcido."""
    M = giro(0, 0, -38)
    return {h: (M @ R, M @ x + v3(.04, -.34, 0)) for h, (R, x) in r.items()}


_cae = derrumbe(_vence, _monton())
_cae_2 = derrumbe(_dobla, _para_adelante(_monton()))
de = lambda a: lambda f, t: pelea(a(t)).sale()

S.sacar("rokken", PARTES, HUESOS, {"quieto-loop": (3.6, quieto), "guardia-loop": (2.0, guardia), "caminar-loop": (1.4, caminar), "atacar_1": (1.0, de(_uno)), "atacar_2": (1.2, de(_dos)), "golpeado": (.5, de(_golpe)),
                                   "morir": (32 / 30, _cae), "morir_2": (32 / 30, _cae_2)}, paso=PASO, material={"brillo": 3.5})
