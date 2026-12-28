"""La ropa de los mayas. El soldado, como en la lámina, el ícono y el dibujo del mapa de 1997: vincha ancha bordada, torso descubierto, collar de paño y plumas del reino sobre los
hombros, faja roja, taparrabo largo bordado, paño al sesgo en la cadera, brazaletes, grebas y sandalias doradas, y el garrote con púas claras. Sin coraza. De la época salen los
bordados (los murales de Bonampak), los flecos de pluma y el ex, el taparrabo enrollado que va debajo. El aldeano: taparrabo de algodón y manta anudada al hombro. El rey y el
general salen de sus íconos: la banda ocre con las plumas verdes y las cuentas de jade; el gorro de plumas paradas y el jaguar. Los oficios, de la época. `abanico`, `corona_de_plumas` y
`cuentas_grandes` son de acá y las usan también los zulúes.
7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import fundas as F
import guardarropa as G
import herramientas as Q
import medidas
import telas as T
from entrega import entregar_todo, normales, pesos

ROJO, PIZARRA, NOCHE = T.rgb(.31, .070, .058), T.rgb(.262, .252, .236), T.rgb(.115, .155, .135)
ALGODON = T.rgb(.66, .61, .50)


def _debajo_del_gris(L, luz):
    """Lo rojo que queda debajo del paño gris se tiñe de gris: si un pliegue lo atraviesa al moverse, no se ve una mancha. Rojo se ve sólo del costado derecho hasta el frente."""
    a = np.degrees(np.arctan2(-L.p[..., 0], L.p[..., 1]))                      # 0 atrás, 90 a su derecha, 180 adelante
    T._tono(L, 1 - medidas.suave(66, 74, a), PIZARRA, luz, .95)


def _sigue_al_muslo(r, c, nombre="ex", desde=-.055, hasta=-.085):
    """Por afuera de la pierna, el paño se mueve igual que la piel que tiene abajo: siguiendo a la falda, el muslo le asomaba por el costado. desde, hasta: dónde empieza (negativo, su derecha)."""
    from types import SimpleNamespace
    if not r:                                                               # mirar.py sólo dibuja formas: no entrega nada
        return r
    m = next(q for q in r if q.nombre == nombre).malla
    k = medidas.suave(desde, hasta, m["V"][:, 0])[:, None]
    m["W"] = m["W"] * (1 - k) + pesos(SimpleNamespace(pesa="ropa", suaviza=4), c, m["V"], m["T"]) * k
    return r


def soldado(c):
    k = medidas.de(c)
    # el ex, el taparrabo enrollado: el paño rojo de la faja da la vuelta a la cadera. Es lo que se ve del lado derecho, donde el otro paño se abre
    braga = G.braga(k, T.lana(ROJO, dobladillo=0, capas=[_debajo_del_gris]), hueco=.007, importa=.5)
    ex = G.falda(k, T.pano_doblado(ROJO, .040, .0036, "s", capas=[_debajo_del_gris]), arriba=1.02, ruedo=.725, vuelo=1.36, abre=196, holgura=1.10, pliegues=(.048, .012), corte=lambda u: .055 * float(medidas.suave(1.0, .62, u)) + .10 * float(medidas.suave(.10, 0, u)), encima_de=[braga], nombre="ex", infla=.05, cruza=.17)
    # del lado izquierdo y atrás, largo; por la derecha sube al sesgo y deja ver el muslo
    pano = G.falda(k, T.lana(PIZARRA, dobladillo=0, gasta=.12, capas=[T.guarda(T.rgb(.17, .20, .23), T.rgb(.56, .50, .37), .006, .030, .040)]), arriba=1.02, ruedo=.50, vuelo=1.32, abre=172, holgura=.76,
                   corte=lambda u: .10 * float(medidas.suave(.35, .0, u)) + .30 * float(medidas.suave(.45, 1.0, u)), encima_de=[braga, ex], nombre="pano", pliegues=(.10, .010), infla=.06, pesa="faldellin", cruza=.17)
    pano.P = pano.P + normales(pano.P, pano.une[pano.tri], len(pano.P))[pano.une] * .012                  # el muslo lo rozaba y al achicar la malla asomaba
    largo = G.colgante(k, T.lana(NOCHE, dobladillo=.010, sarga=False, barro=.34), 183, .165, 1.02, .66, .185, encima_de=[braga, ex, pano], nombre="pano_largo", dobla=3e-5, cruza=.17)
    bordado = G.colgante(k, T.bordado(), 183, .135, 1.02, .43, .140, encima_de=[braga, ex, pano, largo], nombre="bordado", dobla=4e-5, cruza=.17, importa=1.3, dens=1.2)
    faja, aro, d = G.faja(k, T.pano_doblado(ROJO, .019, .0022, "s"), .985, 1.105, 5, .0075, .9, sobre=[braga, ex, pano, largo, bordado])
    collar = G.esclavina(k, T.pano_doblado("reino", .021, .0040, "borde"), alto=.120, cuello=.33, vuelo=.68, nombre="collar", grueso=.006)
    collar.P = collar.P + normales(collar.P, collar.une[collar.tri], len(collar.P))[collar.une] * .007         # al levantar el brazo, el hombro lo atravesaba
    orilla = G.borde_de(collar, ("esclavina_i", "fuera"), ("esclavina_d", "fuera"))
    plumas = G.fleco(k, T.plumon("reino", T.rgb(.66, .55, .33), raya=.10, n=32, canto=T.ORO), collar, orilla, 32, .070, .020, importa=2.6)
    oro = T.oro()
    brazal = G.canon(k, T.pano_doblado("reino", .012, .0014, "s"), ((.70, .004), (.705, .011), (.735, .012), (.745, .006), (.755, .012), (.785, .011), (.79, .004)), "brazo", nombre="brazal")
    munequera = G.canon(k, T.cuero(ALGODON, uso=.3, arruga=.6), ((.58, .004), (.585, .010), (.75, .008), (.93, .009), (.935, .003)), "antebrazo", "d", nombre="munequera")
    correa = G.canon(k, T.cuero(T.CUERO_NEGRO), ((.84, .003), (.845, .009), (.93, .009), (.935, .003)), "antebrazo", "i", nombre="correa")
    hojas = G.hojas(k, T.plumon("reino", T.ORO, raya=.10, n=9), t=.94, n=9, largo_=.056, abre=.62, importa=1.5)
    grebas = G.canon(k, T.greba(), ((.185, .004), (.187, .012), (.194, .015), (.201, .012), (.204, .007), (.27, .006), (.36, .007), (.425, .008), (.428, .013), (.435, .016), (.443, .013), (.446, .004)), nombre="grebas", importa=2.2)
    tobilleras = G.canon(k, T.pano_doblado("reino", .012, .0014, "s"), ((.125, .004), (.127, .011), (.145, .014), (.163, .011), (.165, .004)), nombre="tobilleras")
    sandalias = G.sandalias(k, oro, T.cuero(T.rgb(.42, .29, .17)), importa=1.2)
    talon = G.talonera(k, oro)
    vincha = G.tocado(k, T.guarda_maya(ALGODON), dens=1.7)
    palo, puas = G.garrote_puas(T.corteza(), T.pedernal())
    return _sigue_al_muslo(_sigue_al_muslo(entregar_todo([braga, ex, pano, largo, bordado, faja, collar, plumas, brazal, munequera, correa, hojas, grebas, tobilleras, sandalias, talon, vincha, palo, puas], c, (4600, 1255, 380)), c), c, "pano", .058, .088)


def aldeano(c):
    k = medidas.de(c)
    crudo = T.rgb(.62, .565, .45)
    braga = G.braga(k, T.lana(crudo, dobladillo=0, barro=.2), z0=.79)
    ex = G.falda(k, T.lana(crudo, dobladillo=.012, barro=.4, tinte=.7, capas=[T.guarda(crudo, ROJO, .012, .035, .045, "zigzag")]), arriba=1.02, ruedo=.75, vuelo=1.14, abre=150, corte=lambda u: .05 * (1 - u), encima_de=[braga], nombre="ex", infla=.05, pesa="faldellin", cruza=.17)
    punta = lambda g, l, n, e: G.colgante(k, T.lana(crudo, dobladillo=.010, barro=.4, tinte=.7, capas=[T.guarda("reino", T.CREMA, .012, .05, .05), T.franja(.075, .083, ROJO)]), g, .19, 1.02, l, .20, encima_de=e, nombre=n, cruza=.17)
    adelante = punta(180, .56, "punta_adelante", [braga, ex])
    atras = punta(0, .50, "punta_atras", [braga, ex])
    faja, aro, d = G.faja(k, T.pano_doblado(crudo, .018, .0020, "s"), .990, 1.080, 4, .008, .9, sobre=[braga, ex, adelante, atras])
    abajo = [braga, ex, adelante, atras, faja]
    manta = G.manto(k, T.lana("reino", dobladillo=.012, barro=.3, capas=[T.guarda(T.CREMA, "reino", .016, .045, .055), T.franja(.070, .078, T.CREMA)]), .74, 1.06, "derecha", encima_de=abajo, separa=.013, suaviza=5)
    p = manta.P[(np.abs(manta.st[:, 0]) > .50) & (manta.st[:, 1] > -.03)].mean(0)
    atado = G.nudo(k, p, T.lana("reino", dobladillo=0))
    sandalias = G.sandalias(k, T.cuero(), T.paja(aro=.014))
    # la vincha, de uno u otro color, y algunos sin ella
    vincha = [G.canon_de_cabeza(k, T.pano_doblado(color, .012, .0012, "s"), ((.0, .010), (.002, .0165), (.028, .0185), (.030, .011)), baja=.058, clase=i, nombre=f"vincha_{i}")
              for i, color in ((1, T.rgb(.46, .12, .08)), (2, T.rgb(.70, .65, .53)))]
    return entregar_todo([braga, ex, adelante, atras, faja, manta, atado, sandalias] + vincha + [G.garrote(T.corteza(T.rgb(.36, .24, .14)))], c, (4600, 1255, 380))


# ================================================================ plumas, jade y jaguar: para los que mandan
QUETZAL, QUETZAL_CLARO, JADE, OCRE = T.rgb(.055, .33, .20), T.rgb(.22, .56, .30), T.rgb(.13, .43, .31), T.rgb(.60, .40, .13)
CUERO_VIEJO = T.rgb(.35, .22, .13)
A, suave = G.A, medidas.suave


def pluma(colores, punta, n, raya=.12, semilla=300, ojo=None):
    """Las plumas de `abanico` y `corona_de_plumas`, n en la vuelta. colores: se alternan de una a otra. ojo: una mancha de ese color cerca de la punta."""
    def pintar(L):
        y, f = T._alto(L), T._alto(L, 0) * n                               # y: 0, la punta
        i, x = np.floor(f), (np.mod(f, 1) - .5) * 2
        ax = np.abs(x)
        barba = np.sin(2 * np.pi * (y * 26 + ax * 1.5))
        az = np.mod(np.sin(i * 12.99 + semilla) * 43758.5, 1)
        filo = suave(.74, .98, ax)
        luz = np.clip((.80 + .34 * az) * (1 + .09 * barba) * (1 - .66 * filo) * (.62 + .46 * suave(1.0, .45, y)), .15, 1.4)
        L.h += .0022 * (1 - ax ** 2) + .0002 * barba + .0012 * suave(.14, .05, ax) - .0020 * filo
        for j, c in enumerate(colores):
            T._tono(L, (np.mod(i, len(colores)) == j) * 1.0, c, luz, .50)
        if ojo is not None:
            T._tono(L, suave(1.0, .8, np.hypot(ax / .62, (y - raya * 1.9) / (raya * .8))), ojo, luz * 1.1, .5)
        T._tono(L, suave(raya * 1.15, raya * .85, y + .05 * ax ** 2), punta, luz * 1.15, .55)
        T._tono(L, suave(.12, .05, ax) * suave(.10, .3, y) * .45, T.HUESO, luz, .55)
    return pintar


def _plumas(nombre, filas, pincel, cerrada, **mas):
    """De la punta a la raíz. El molde se mide a media pluma: la raíz es angosta y la punta un zigzag, y medido ahí el dibujo sale estirado."""
    c = np.mean([f.mean(0) for f in filas], 0)
    p = F.grilla(nombre, np.array(filas), pincel, cerrada, (False, False), False, dobladillo=0, **mas)
    n = len(filas[0]) + cerrada
    q = p.st.reshape(-1, n, 2)
    r = np.linalg.norm(np.diff(np.concatenate([filas[2], filas[2][:1]]) if cerrada else filas[2], axis=0), axis=1).sum()
    q[..., 0] = np.linspace(-r / 2, r / 2, n)
    return p


def abanico(k, pincel, n=15, largo_=(.40, .26), desde=-105, hasta=105, pie=.045, z=.075, y=.115, echa=20, curva=.10, muesca=.16, nombre="penacho", **mas):
    """Un penacho abierto en abanico detrás de la cabeza, de una sola pieza: así de lejos se achica sin deshacerse. n: plumas (las mismas en `pluma`). largo_: el de la del medio y el de las
    de los costados. desde, hasta: grados desde lo alto (negativo, su derecha). pie: a cuánto del centro nacen. z, y: el centro, desde los ojos. echa: cuánto se inclina hacia atrás. muesca: lo que
    se separan en la punta."""
    o = k.J["ojos"]
    c, a = A(0, o[1] + y, o[2] + z), np.radians(np.linspace(desde, hasta, n * 4 + 1))
    e = np.radians(echa)
    d = np.sin(a)[:, None] * A(1, 0, 0) + np.cos(a)[:, None] * A(0, np.sin(e), np.cos(e))
    m = max(abs(desde), abs(hasta))
    L = largo_[1] + (largo_[0] - largo_[1]) * np.cos(np.degrees(a) / m * np.pi / 2) ** .8
    x = np.abs(np.mod(np.arange(n * 4 + 1) / 4, 1) - .5) * 2                  # 1 entre pluma y pluma
    L = L * (1 + .05 * np.sin(np.minimum(np.arange(n * 4 + 1) // 4, n - 1) * 2.4))
    filas = []
    for u in (1.0, .90, .70, .45, .20, 0):
        r = pie + L * u * (1 - muesca * x ** 1.5 * suave(.60, 1.0, u))
        filas.append(c + d * r[:, None] + A(0, 1, -.25) * (curva * u ** 2.2 - .010 * (1 - x) * u)[:, None])
    return _plumas(nombre, filas, pincel, False, **{"pesa": "cabeza", "importa": 1.7, "niveles": 4} | mas)


def corona_de_plumas(k, pincel, n=20, alto=.12, z=.055, hueco=.020, abre=.35, inclina=.10, nombre="corona_de_plumas", **mas):
    """Plumas cortas y paradas todo alrededor de la cabeza (el ícono del general)."""
    o = k.J["ojos"]
    aro = k.anillo(A(0, o[1] + .085, o[2] + z), A(0, -inclina, 1), (0, -1, 0), n * 4, k.tri("cabeza"), hueco)
    m = aro.mean(0)
    af = medidas.unidad((aro - m) * [1, 1, 0])
    x = np.abs(np.mod(np.arange(n * 4) / 4, 1) - .5) * 2
    f = []
    for u in (1.0, .85, .55, .25, 0):
        h = alto * u * (1 - .28 * x ** 1.5 * suave(.4, 1, u)) * (1 + .06 * np.sin((np.arange(n * 4) // 4) * 2.7))
        f.append(aro + af * (abre * alto * u ** 1.6 + .004 * (1 - x))[:, None] + A(0, 0, 1) * h[:, None])
    return _plumas(nombre, f, pincel, True, **{"pesa": "cabeza", "importa": 1.8, "niveles": 4} | mas)


def diadema(k, pincel, alto=.066, hueco=.021, baja=.046, abre=.010, inclina=.12, canto=.0055, nombre="diadema", **mas):
    """Una banda alta y derecha, que arriba no se cierra sobre el cráneo como G.tocado."""
    o = k.J["ojos"]
    a = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, -inclina, 1), (0, -1, 0), 36, k.tri("cabeza"), hueco)
    n = medidas.unidad((a - a.mean(0)) * [1, 1, 0])
    P = [a + A(0, 0, alto * u) + n * (h + abre * u) for u, h in ((0, -.008), (.02, canto * .8), (.07, canto), (.12, canto * .7), (.145, 0), (.5, .002), (.855, 0), (.88, canto * .7), (.93, canto), (.98, canto * .8), (1, -.008))]
    return G._malla(nombre, P, pincel, [p.mean(0) for p in P], **{"pesa": "cabeza", "dobladillo": .006, "grueso": .003, "importa": 1.8, "niveles": 4} | mas)


def cuentas_grandes(k, pincel, encima_de=(), atras=1.480, cae=.13, radio=.017, n=22, ancho=.108, nombre="cuentas", junta=T.rgb(.11, .075, .035), **mas):
    """El collar de cuentas gordas del ícono: un cordón que engorda y se angosta, de una sola pieza."""
    from molde import repartir
    campo, cu = G._con(k, encima_de), k.J["cuello"]
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    d = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
    f = suave(95, 150, np.degrees(np.minimum(th, 2 * np.pi - th)))[:, None]        # por atrás y los costados cae de arriba, cerca del cuello; adelante viene de afuera, contra el pecho
    d = medidas.unidad(d * f + A(0, 0, 1) * (1 - f))
    c = A(0, cu[1] - .008, atras) + np.stack([-np.sin(th), np.cos(th), 0 * th], 1) * ancho * (1 - f) - A(0, 0, 1) * (.10 * (1 - f) + cae * f)
    u = np.full(72, .34)
    for _ in range(120):
        v, _g = campo.en(c + d * u[:, None])
        u -= np.clip((v - radio * .70) * .6, 0, .012)
    u = np.maximum(u, .03)
    for _ in range(3):
        u = np.maximum(u, (np.roll(u, 1) + np.roll(u, -1)) / 2)
    for _ in range(3):
        u = (np.roll(u, 1) + 2 * u + np.roll(u, -1)) / 4
    q = c + d * u[:, None]
    q = repartir(np.concatenate([q, q[:1]]), n * 6)[:-1]
    r = radio * (.22 + .78 * np.abs(np.sin(np.pi * np.arange(n * 6) / 6 + .26)) ** .6)
    una = np.linalg.norm(np.diff(np.concatenate([q, q[:1]]), axis=0), axis=1).sum() / n

    def pintar(L):                                                         # la juntura, oscura: con pocos triángulos la forma sola parecía una soga
        pincel(L)
        x = np.abs(np.mod(L.t / una + .083 + .5, 1) - .5)
        L.color = L.color * (1 - .35 * suave(.30, .14, x))[..., None]
        T._tono(L, suave(.125, .085, x), junta, 1 + 0 * x, .6)
    af = medidas.unidad((q - q.mean(0)) * [1, 1, .3])
    return F.tubo(nombre, q, r, 7, pintar, True, af, **{"suaviza": 2, "pesa": "capucha", "importa": 1.1, "niveles": 3} | mas)


def jade(color=JADE, semilla=310, capas=()):
    """Jade pulido, con vetas claras."""
    def pintar(L):
        a, b = L.ruido3(22, 4, semilla), L.ruido3(70, 3, semilla + 3)
        luz = np.clip(.62 + .95 * a + .25 * (b - .5), .4, 1.6) * (.45 + .55 * np.clip(L.ao * 1.2, 0, 1))
        T._tono(L, 1 + 0 * luz, color, luz, .26)
        T._tono(L, suave(.56, .72, a) * .5, T.rgb(.42, .66, .52), luz, .24)
        for c in capas:
            c(L, luz)
    return pintar


def jaguar(fondo=T.rgb(.66, .43, .17), claro=T.rgb(.74, .62, .42), mancha=T.rgb(.085, .055, .035), paso=.052, semilla=320, capas=(), centro=.28):
    """Piel de jaguar o de leopardo: rosetas partidas, una por casilla de una grilla despareja; más claro hacia el borde. centro: cuánto se oscurece adentro de cada roseta."""
    base = T.pelaje(fondo, .022, semilla=semilla)

    def pintar(L):
        base(L)
        luz = np.clip(.80 + .55 * (L.ruido(130, 3, semilla, (1, .2)) - .5) + .3 * (L.ruido(7, 3, semilla + 1) - .5), .4, 1.3) * (.5 + .5 * np.clip(L.ao * 1.2, 0, 1))
        T._tono(L, suave(.055, .015, L.borde) * .75, claro, luz, .9)
        s, t = L.s / paso + .35 * (L.ruido(16, 2, semilla + 2) - .5), L.t / paso + .35 * (L.ruido(16, 2, semilla + 3) - .5)
        m, dentro = np.zeros_like(s), np.zeros_like(s)
        h = lambda a, b, q: np.mod(np.sin(a * 127.1 + b * 311.7 + q * 74.7 + semilla) * 43758.5453, 1)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                j = np.floor(t) + dj
                i = np.floor(s + .5 * np.mod(j, 2)) + di
                x = s + .5 * np.mod(j, 2) - i - .5 - .28 * (h(i, j, 1) - .5)
                y = t - j - .5 - .28 * (h(i, j, 2) - .5)
                r, a = np.hypot(x, y), np.arctan2(y, x)
                R = .30 + .08 * h(i, j, 3)
                parte = suave(.10, .35, np.abs(np.sin(a * 1.5 + 6.28 * h(i, j, 4))))      # la roseta, en tres pedazos
                m = np.maximum(m, suave(.095, .055, np.abs(r - R)) * parte)
                m = np.maximum(m, suave(.075, .045, r) * (h(i, j, 5) > .5))
                dentro = np.maximum(dentro, suave(R, R - .06, r))
        L.color = L.color * (1 - centro * dentro)[..., None]
        T._tono(L, m, mancha, luz, .88)
        for c in capas:
            c(L, luz)
    return pintar


def _afuera(p, cuanto):
    """Despega una prenda ya caída, para que al moverse no asome lo de abajo."""
    p.P = p.P + normales(p.P, p.une[p.tri], len(p.P))[p.une] * cuanto
    return p


def manto_real(k, pincel, largo_=.98, arriba=.44, abajo=.92, media=80, encima_de=(), separa=.014, peso=.45, dobla=1.4e-5, nombre="manto", **mas):
    """El manto de los reyes: cosido a un cuello, cae por la espalda y deja los brazos afuera. Un G.manto entero los tapaba, y al moverlos lo atravesaban. Después, `sin_brazos`."""
    from molde import Pano, Prenda
    x = np.linspace(-1, 1, 13)
    ab, ar = np.stack([x * abajo / 2, -largo_ - .030 * (1 - x ** 2)], 1), np.stack([-x * arriba / 2, 0 * x], 1)
    lados = {"abajo": ab, "der": np.stack([ab[-1], ar[0]]), "arriba": ar, "izq": np.stack([ar[-1], ab[0]])}
    z0 = k.J["hombro_i"][2] + .100

    def poner(st):
        baja = -st[:, 1]
        w = (arriba + (abajo - arriba) * np.clip(baja / largo_, 0, 1)) / 2
        a = st[:, 0] / w * np.radians(media)
        r = .108 + .13 * suave(0, .22, baja) + .06 * suave(.2, .9, baja) + .016 * np.sin(a * 11) * suave(.1, .5, baja)
        return np.stack([-np.sin(a) * r * .98, np.cos(a) * r * .95 + .004, z0 - .09 * suave(0, .20, baja) - np.clip(baja - .18, 0, None)], 1)
    p = Prenda(nombre, [Pano("manto", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel, **{"pesa": "capa", "suaviza": 8} | mas).cortar(.0145)
    return p.caer(k, encima_de, fija=(p.st[:, 1] > -.03) * 1.0, segundos=2.4, peso=peso, dobla=dobla, separa=separa)


def sin_brazos(r, nombre="manto", al_pecho=0.0, vuelo=0.0):
    """Lo que cuelga de la espalda no sigue a los brazos: lo que tomó de ellos, al pecho. al_pecho: cuánto del vuelo de la capa va también con el pecho; al que tira la jabalina, agachado de golpe, la espalda le atravesaba el manto.
    vuelo: para el que va con pesa="falda", apoyado en la espalda y la falda (el del rey maya: colgado de los huesos de la capa, al agacharse en un golpe lo atravesaban la espalda y la faja), cuánto sigue abajo a la capa."""
    from entrega import H
    if not r:
        return r
    W = next(q for q in r if q.nombre == nombre).malla["W"]
    for l in "di":
        for h in ("brazo", "antebrazo", "mano"):
            W[:, H["pecho"]] += W[:, H[f"{h}_{l}"]]
            W[:, H[f"{h}_{l}"]] = 0
    for h, k in (("capa", al_pecho), ("capa_baja", al_pecho * .6)):
        x = W[:, H[h]] * k
        W[:, H[h]] -= x
        W[:, H["pecho"]] += x
    if vuelo:
        v = vuelo * suave(.50, .30, next(q for q in r if q.nombre == nombre).malla["V"][:, 2])
        W *= (1 - v)[:, None]
        W[:, H["capa_baja"]] += v
    return r


def _al_muslo(r, c, nombre):
    """Un faldellín cerrado con `cruza`: en cada muslo se mueve como la piel, o al pegar la pierna lo atraviesa."""
    return _sigue_al_muslo(_sigue_al_muslo(r, c, nombre, -.030, -.062), c, nombre, .030, .062)


def _tieso(k, p, encima_de, dobla=5e-4, peso=.9):
    """Un pectoral de cuentas o una piel gruesa no se arruga: se lo deja asentar otra vez, duro."""
    return p.caer(k, encima_de, segundos=.8, peso=peso, dobla=dobla, cede=.004, separa=.009)


def _adorno_de_sien(k, disco, caida, radio=.034, z=.035, sale=.026, cae=.165, ancho=.040):
    """Los costados del ícono del rey: un disco grande de jade y oro en cada sien, y la tira de plumas verdes que baja junto a la cara."""
    o, d, t = k.J["ojos"], [], []
    for s in (-1, 1):
        c = k.anillo(A(0, o[1] + .085, o[2] + z), A(0, -.1, 1), (0, -1, 0), 40, k.tri("cabeza"), sale)
        c = c[np.argmin(np.abs(c[:, 1] - (o[1] + .062)) + 9 * (c[:, 0] * s < 0))]
        x, y, zz = A(s, -.25, 0) / np.hypot(1, .25), A(.25 * s, 1, 0) / np.hypot(1, .25), A(0, 0, 1)
        d.append(F.secciones(f"disco{s}", [c + x * q for q in (-.010, -.008, .004, .008, .008, .016, .017)], [y] * 7, [zz] * 7, [(radio * q,) * 2 for q in (.1, 1, 1, .84, .50, .40, .02)], 14, pincel=disco))
        w = np.linspace(0, 1, 6)
        cam = c + np.stack([s * (.004 + .018 * w), -.006 * w, -.012 - cae * w], 1)
        t.append(F.cinta(f"caida{s}", cam, x, ancho * np.array([.5, .8, 1, 1.05, .9, .25]), .006, caida))
    return [F.unir("caidas", t, pesa="cabeza", dobladillo=0, importa=1.0), F.unir("discos", d, pesa="cabeza", dobladillo=0, importa=1.1)]


def _sandalias(k):
    oro = T.oro()
    return [G.sandalias(k, oro, T.cuero(T.rgb(.42, .29, .17)), importa=1.0), G.talonera(k, oro)]


GREBA = ((.185, .004), (.187, .012), (.194, .015), (.201, .012), (.204, .007), (.27, .006), (.36, .007), (.425, .008), (.428, .013), (.435, .016), (.443, .013), (.446, .004))


def rey(c):
    """El ícono: la banda ocre y oro, las plumas verdes que bajan a los costados de la cara, los discos en las sienes y las cuentas de jade en los hombros. De la época, el penacho de quetzal, el pectoral,
    el manto y el cetro. El reino, en el manto, la falda y la primera hilera del penacho."""
    k = medidas.de(c)
    oro = T.oro()
    braga = G.braga(k, T.lana("reino", dobladillo=0), z0=.56, hueco=.007, importa=.5)               # casi hasta el ruedo, y sin piel debajo (`muestra`): si la pierna atraviesa el faldellín al pelear, es de su color
    braga = G.con_fondo(k, braga, T.lana("reino", dobladillo=0))              # al caído, desde los pies, se le veía el manto por dentro
    falda = G.falda(k, T.lana("reino", dobladillo=0, gasta=.08, capas=[T.franja(-.01, .012, T.ORO, .4), T.guarda("reino", T.rgb(.66, .48, .18), .020, .050, .052), T.franja(.074, .082, T.ORO, .4)]), arriba=1.02, ruedo=.545, vuelo=1.42, holgura=1.05, encima_de=[braga], nombre="falda", pesa="faldellin", cruza=.17, pliegues=(.10, .010), infla=.04)
    pano = G.colgante(k, T.bordado(ROJO, T.rgb(.72, .53, .20)), 180, .185, 1.02, .60, .200, encima_de=[braga, falda], nombre="bordado", dobla=4e-5, cruza=.17, importa=1.3, dens=1.1)
    faja, aro, d = G.faja(k, jaguar(paso=.045), .985, 1.085, 3, .006, .5, sobre=[braga, falda, pano])
    hachas = []
    for g in (152, 166, 194, 208):                                            # las hachuelas de jade que cuelgan del cinto de los reyes de Tikal
        p, af, l = F.en_el_aro(aro, d, g, .010, -.045)
        hachas.append(F.secciones(f"hacha{g}", [p - A(0, 0, q) for q in (0, .004, .05, .088, .092)], [l] * 5, [af] * 5, [(.008, .004), (.012, .006), (.016, .007), (.019, .005), (.012, .001)], 8, 2.6, jade()))
    hachas = F.unir("hachuelas", hachas, pesa="falda", cruza=.17, dobladillo=0, niveles=2, importa=.8)
    mascara = F.secciones("mascara", [F.en_el_aro(aro, d, 180, q)[0] for q in (.002, .006, .020, .030, .032)], [A(1, 0, 0)] * 5, [A(0, 0, 1)] * 5, [(w, h) for w, h in ((.040, .046), (.046, .052), (.042, .048), (.022, .030), (.002, .002))], 12, 3.0, jade(), entera=True, dobladillo=0, importa=1.0)
    manto = manto_real(k, T.lana("reino", dobladillo=0, gasta=.06, capas=[T.franja(-.01, .016, T.ORO, .4), T.guarda(QUETZAL, T.rgb(.70, .52, .20), .022, .070, .070), T.franja(.098, .106, T.ORO, .4)]), .98, encima_de=[braga, falda, pano, faja], pesa="falda", falda=(.585, .500, (.38, .12)))
    hombro = G.esclavina(k, T.cuentas((JADE, JADE * 1.25, T.rgb(.66, .48, .18)), .0125, lambda i, j: np.where(np.mod(j, 7) == 0, 2, np.mod(i + j, 2))), alto=.155, cuello=.31, vuelo=.80, encima_de=[manto], nombre="pectoral", grueso=.007, importa=1.3)
    _afuera(_tieso(k, hombro, [manto]), .006)
    orilla = G.borde_de(hombro, ("esclavina_i", "fuera"), ("esclavina_d", "fuera"))
    plumas = G.fleco(k, T.plumon("reino", T.rgb(.66, .55, .33), raya=.12, n=30, canto=T.ORO), hombro, orilla, 30, .068, .020, encima_de=[manto], importa=1.8)
    cuentas = cuentas_grandes(k, jade(T.rgb(.34, .62, .47)), [manto, hombro], cae=.13, radio=.023, n=17, importa=1.7)
    muneca = G.canon(k, T.guarda_maya(JADE, T.rgb(.70, .52, .20), T.rgb(.50, .34, .11)), ((.55, .004), (.555, .012), (.58, .014), (.75, .011), (.92, .014), (.945, .012), (.95, .004)), "antebrazo", nombre="munequeras", importa=1.2)
    brazal = G.canon(k, oro, ((.62, .004), (.63, .011), (.66, .013), (.70, .010), (.74, .013), (.77, .011), (.78, .004)), "brazo", nombre="brazales")
    grebas = G.canon(k, T.greba(), GREBA, nombre="grebas", importa=1.6)
    banda = diadema(k, T.guarda_maya(OCRE, T.rgb(.12, .085, .05), T.rgb(.055, .20, .19), .046, canto=.12, metal=T.rgb(.70, .49, .16)), dens=1.7)
    sien = _adorno_de_sien(k, jade(capas=[lambda L, luz: T._tono(L, suave(.45, .55, T._alto(L)) * suave(.75, .65, T._alto(L)), T.ORO, luz, .35, .4)]), T.plumas((QUETZAL, QUETZAL_CLARO), .016, .045))
    atras = abanico(k, pluma((QUETZAL, QUETZAL * 1.25), QUETZAL_CLARO, 17, .10, ojo=T.rgb(.62, .47, .16)), 17, (.40, .27), -112, 112, echa=24, curva=.12, nombre="penacho")
    corto = abanico(k, pluma(("reino",), T.rgb(.72, .55, .24), 13, .16), 13, (.20, .13), -98, 98, y=.092, echa=16, curva=.04, nombre="penacho_corto", importa=1.4)
    rojas = T.crin(("reino",))
    o = G._origen("espada")
    cetro = G.asta(T.corteza(T.rgb(.30, .11, .07)), T.oro(T.rgb(.72, .52, .18)), 1.98, .98, .0145, (.34, .105), nombre="cetro")
    borla = F.secciones("borla", [o + A(0, 0, .69 - q) for q in (-.012, -.010, .0, .05, .11, .13)], [A(1, 0, 0)] * 6, [A(0, 1, 0)] * 6, [(q, q) for q in (.012, .020, .024, .036, .044, .020)], 12, pincel=rojas, pesa="espada", dobladillo=0, niveles=4, importa=.9)
    return sin_brazos(_al_muslo(entregar_todo([braga, falda, pano, faja, mascara, hachas, manto, hombro, plumas, cuentas, brazal, muneca, grebas, *_sandalias(k), banda, *sien, atras, corto, cetro, borla], c, (4900, 1330, 400)), c, "falda"), vuelo=.30)


def general(c):
    """El ícono: el gorro de plumas verdes paradas, las cuentas gordas de jade y el ocre de los hombros, que es piel de jaguar. La armadura, la de algodón acolchado de los capitanes, del reino; el garrote del soldado, más grande."""
    k = medidas.de(c)
    braga = G.braga(k, T.lana(ROJO, dobladillo=0), hueco=.007, importa=.5)
    braga = G.con_fondo(k, braga, T.lana(ROJO, dobladillo=0))
    ex = G.falda(k, T.lana(PIZARRA, dobladillo=0, gasta=.12, capas=[T.guarda(T.rgb(.17, .20, .23), T.rgb(.60, .47, .22), .006, .040, .044)]), arriba=1.02, ruedo=.60, vuelo=1.34, holgura=1.04, encima_de=[braga], nombre="ex", pesa="faldellin", cruza=.17, infla=.04)
    bordado = G.colgante(k, T.bordado(), 180, .150, 1.02, .55, .160, encima_de=[braga, ex], nombre="bordado", dobla=4e-5, cruza=.17, importa=1.2, dens=1.1)
    peto = G.tunica(k, T.acolchado("reino", .046, True, .0062, ribete=T.rgb(.60, .43, .17)), ruedo=.845, holgura=1.12, vuelo=1.16, manga=.13, puno=.25, brazo=.26, sisa=.19, escote=(.088, .055, .012), pliegues=(.09, .006), infla=.012, nombre="peto", pesa="falda", cruza=.17).cortar(.0125)
    peto.caer(k, encima_de=[braga, ex, bordado], aprieta=[(np.abs(peto.st[:, 1] - 1.045 - .02) < .018, 1.045, .016, .5, 1.2, .9)], dobla=6e-5, peso=.7, segundos=2.0, separa=.009)
    _afuera(peto, .005)
    faja, aro, d = G.faja(k, T.pano_doblado(ROJO, .019, .0022, "s"), .995, 1.095, 4, .0075, .9, sobre=[peto])
    piel = G.mantilla(k, jaguar(capas=[T.franja(-.01, .020, "reino")]), adelante=.20, atras=.50, separa=.075, encima_de=[peto, faja], nombre="jaguar", importa=1.3)
    _afuera(piel, .007)
    cuentas = cuentas_grandes(k, jade(), [peto, piel], cae=.14, radio=.022, n=18, importa=1.8)
    oro = T.oro()
    muneca = G.canon(k, T.greba(), ((.42, .004), (.425, .012), (.45, .015), (.48, .010), (.70, .009), (.90, .010), (.93, .015), (.955, .012), (.96, .004)), "antebrazo", nombre="munequeras", importa=1.2)
    hojas = G.hojas(k, T.plumon("reino", T.ORO, raya=.10, n=9), t=.96, n=9, largo_=.050, abre=.62)
    brazal = G.canon(k, T.pano_doblado("reino", .012, .0014, "s"), ((.70, .004), (.705, .011), (.735, .012), (.745, .006), (.755, .012), (.785, .011), (.79, .004)), "brazo", nombre="brazal")
    grebas = G.canon(k, T.greba(), GREBA, nombre="grebas", importa=1.7)
    banda = G.tocado(k, T.guarda_maya(ALGODON), alto=.046, dens=1.5, importa=1.5)
    corona = corona_de_plumas(k, pluma((QUETZAL_CLARO, QUETZAL, QUETZAL_CLARO * .85), T.rgb(.40, .62, .24), 20), 20, .125, z=.080, hueco=.014, abre=.30)
    cola = abanico(k, pluma(("reino",), T.rgb(.72, .55, .24), 7, .14), 7, (.31, .22), -46, 46, y=.125, z=.07, echa=34, curva=.13, nombre="cola", importa=1.4)
    palo, puas = G.garrote_puas(T.corteza(T.rgb(.20, .115, .065)), T.pedernal(), .92, .021, 5, (.056, .0165), importa=1.2)
    atado = F.secciones("atado", [G._origen("espada") + A(0, 0, q) for q in (.13, .135, .17, .21, .215)], [A(1, 0, 0)] * 5, [A(0, 1, 0)] * 5, [(q, q) for q in (.018, .027, .029, .030, .020)], 10, pincel=T.pano_doblado("reino", .012, .0014, "s"), pesa="espada", dobladillo=0, niveles=2, importa=.6)
    return _al_muslo(entregar_todo([braga, ex, bordado, peto, faja, piel, cuentas, brazal, muneca, hojas, grebas, *_sandalias(k), banda, corona, cola, palo, puas, atado], c, (5200, 1420, 420)), c, "ex")


# ================================================================ los oficios. En la época no había hierro: maza de madera, pico y cincel de piedra verde, códice de corteza
PIEDRA, PIEDRA_FILO, CAL = T.rgb(.27, .32, .28), T.rgb(.46, .52, .45), T.rgb(.64, .61, .53)
TOSCO = T.rgb(.39, .31, .215)


def _piedra(**mas):
    return Q.hierro_usado(PIEDRA, PIEDRA_FILO, **{"oxido": 0.0} | mas)


def _ex(k, color, capas=(), ruedo=.70, guarda=True, **mas):
    """Lo de abajo de los que trabajan: la braga, el paño a la cadera, cerrado, y la faja se pone después."""
    lana = T.lana(color, dobladillo=.012, barro=.0, capas=capas)
    b = G.con_fondo(k, G.braga(k, T.lana(color, dobladillo=0), z0=.79, hueco=.007), T.lana(color, dobladillo=0))
    return [b, G.falda(k, lana, **{"arriba": 1.02, "ruedo": ruedo, "vuelo": 1.34, "holgura": 1.05, "encima_de": [b], "nombre": "ex", "infla": .04, "pesa": "faldellin", "cruza": .17, "pliegues": (.10, .010)} | mas)]


def _hule(k):
    return [G.sandalias(k, T.cuero(), T.paja(aro=.014))]


def constructor(c):
    """El albañil: pañuelo blanco atado, faldellín del reino manchado de cal, la soga cruzada al pecho, el cinto con cinceles y azuela de piedra; maza de madera y cañas al hombro."""
    k = medidas.de(c)
    cal = Q.polvo(CAL, .34)
    abajo = _ex(k, "reino", [T.guarda(T.CREMA, "reino", .014, .040, .052), cal], .66)
    punta = G.colgante(k, T.lana(ALGODON, dobladillo=.010, capas=[T.guarda("reino", T.CREMA, .012, .045, .05), cal]), 180, .19, 1.02, .48, .20, encima_de=abajo, nombre="punta_adelante", cruza=.17)
    faja, aro, d = G.faja(k, T.pano_doblado(ALGODON, .018, .0020, "s"), .990, 1.075, 4, .008, .9, sobre=[*abajo, punta])
    ma, pi = Q.cabo_usado(), _piedra()
    cuelga = Q.cinto_de_herramientas(aro, d, T.cuero(CUERO_VIEJO, dobladillo=.008), ma, pi, campo=G._con(k, [*abajo, punta, faja]))
    capita = G.esclavina(k, T.lana("reino", dobladillo=.010, capas=[T.franja(.022, .034, T.CREMA), cal]), alto=.150, cuello=.33, vuelo=.76, nombre="capita", grueso=.005)
    _afuera(capita, .007)
    panuelo = _panuelo(k, T.pano_doblado(T.rgb(.66, .63, .55), .017, .0026, "s"))
    muneca = G.canon(k, T.pano_doblado("reino", .012, .0014, "s"), ((.70, .004), (.72, .008), (.94, .009), (.96, .005)), "antebrazo", nombre="munequeras")
    canas = Q.canas(T.corteza(T.rgb(.56, .47, .24), hilo=.05), radio=.026)
    return _al_muslo(entregar_todo([*abajo, punta, faja, *cuelga, capita, muneca, *_hule(k), panuelo, *Q.maza_de_madera(zunchos=False), *canas], c, (4900, 1330, 390)), c, "ex")


def _panuelo(k, pincel, alto=.098, hueco=.017, nudo=True, **mas):
    """Un paño enrollado a la cabeza que tapa la coronilla."""
    p = G.casco(k, pincel, ((1.0, -.004), (1.045, .010), (1.06, .030), (.98, .058), (.74, .080), (.36, alto - .004), (0, alto)), hueco, .046, .13, **{"nombre": "panuelo", "dobladillo": .008, "importa": 1.5} | mas)
    if not nudo:
        return p
    o = k.J["ojos"]
    m = p.P[np.argmax(p.P[:, 1] - 3 * np.abs(p.P[:, 2] - o[2] - .055))]
    n = G.nudo(k, m, pincel, .020, pesa="cabeza")
    for q in n.panos:
        q.pincel = pincel
    n.P[:, 1] = np.maximum(n.P[:, 1], m[1] - .004)
    return F.unir(p.nombre, [p, n], importa=p.importa, dobladillo=.008)


def minero(c):
    """El que saca jade y pedernal: chaleco y paño toscos, llenos de polvo, gorro de cuero, pañuelo del reino en los hombros, canasto con piedra verde y pico de piedra."""
    k = medidas.de(c)
    polvo = Q.polvo(T.rgb(.60, .55, .46), .52)
    abajo = _ex(k, TOSCO, [T.franja(.020, .052, "reino"), polvo], .67)
    chaleco = G.tunica(k, T.lana(TOSCO, capas=[polvo], arruga=.6), ruedo=.93, holgura=1.14, vuelo=1.10, manga=.13, puno=.25, brazo=.25, sisa=.19, escote=(.090, .075, .012), pliegues=(.08, .008), infla=.004, nombre="chaleco", pesa="falda", cruza=.17).cortar(.0125)
    chaleco.caer(k, encima_de=abajo, aprieta=[(np.abs(chaleco.st[:, 1] - 1.045 - .03) < .018, 1.045, .012, .5, 1.3, .86)], dobla=1e-5, segundos=2.0)
    _afuera(chaleco, .005)
    atras = Q.mandil(k, T.cuero(T.rgb(.24, .155, .10), dobladillo=.010, uso=.8, capas=[polvo]), [*abajo, chaleco], grados=0, ancho=.32, abajo=.34, ruedo=.66, peso=1.0, dobla=3e-4, nombre="cuero_de_atras", cruza=.17)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .018, .0020, "s", capas=[Q.polvo(T.rgb(.60, .55, .46), .30)]), 1.000, 1.080, 4, .008, .9, sobre=[*abajo, chaleco, atras])
    cuelga = [G.bolsa(G._con(k, [*abajo, chaleco, atras, faja]), aro, d, T.cuero(CUERO_VIEJO, dobladillo=.008), 132), *Q.colgada(Q.martillo(None, _piedra(), largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    pano = G.esclavina(k, T.lana("reino", dobladillo=.012, capas=[Q.polvo(T.rgb(.62, .57, .49), .34)]), alto=.165, cuello=.34, vuelo=.78, encima_de=[chaleco], nombre="pano_de_hombros", importa=1.2)
    _afuera(pano, .006)
    cesto = Q.canasto(k, pincel_carga=Q.mineral(T.rgb(.33, .34, .31), T.rgb(.20, .52, .36)), encima_de=[*abajo, chaleco, pano, faja])
    gorro = _panuelo(k, T.cuero(T.rgb(.27, .17, .10), dobladillo=.008, uso=.8, arruga=1.3, capas=[polvo]), .108, .018, False, nombre="gorro")
    return _al_muslo(entregar_todo([*abajo, chaleco, atras, faja, *cuelga, pano, *cesto, *_hule(k), gorro, *Q.pico(Q.cabo_usado(), _piedra(desde=.70), grueso=.032, curva=.060)], c, (5000, 1360, 400)), c, "ex")


def obrero(c):
    """El que funde y martilla el cobre y el oro: brazos y espalda al aire, delantal largo de cuero, vincha del reino, faldellín del reino; mazo de piedra y tenazas con la pieza al rojo."""
    k = medidas.de(c)
    abajo = _ex(k, "reino", [T.franja(.016, .030, T.CREMA)], .645, vuelo=1.30, cruza=.12)
    delantal, tira = Q.delantal(k, sobre=abajo, peto=.285, arriba=1.345, ruedo=.52)
    _afuera(delantal, .006)
    campo = G._con(k, [*abajo, delantal])
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .018, .0020, "s"), 1.005, 1.075, 3, .008, .9, sobre=[*abajo, delantal])
    cuelga = [G.punta_de_cinto(campo, aro, d, T.lana("reino", dobladillo=.006, capas=[T.franja(.012, .022, T.CREMA)]), 14, .26, .070, nombre="punta_de_faja")]
    capita = G.esclavina(k, T.pano_doblado("reino", .021, .0040, "borde", capas=[T.franja(.0, .010, T.CREMA)]), alto=.085, cuello=.33, vuelo=.56, nombre="cuello", encima_de=[delantal])
    _afuera(capita, .007)
    muneca = G.canon(k, T.cuero(T.rgb(.27, .17, .10), dobladillo=.006), ((.40, .004), (.42, .009), (.60, .008), (.92, .010), (.94, .005)), "antebrazo", nombre="munequeras", importa=1.2)
    brazal = G.canon(k, T.pano_doblado("reino", .012, .0014, "s"), ((.70, .004), (.705, .011), (.745, .007), (.785, .011), (.79, .004)), "brazo", nombre="brazal")
    vincha = G.canon_de_cabeza(k, T.pano_doblado("reino", .014, .0016, "s"), ((.0, .010), (.002, .0175), (.020, .0205), (.038, .0185), (.040, .011)), baja=.055, importa=1.5)
    return _al_muslo(entregar_todo([*abajo, delantal, tira, faja, *cuelga, capita, muneca, brazal, *_hule(k), vincha, *Q.mazo(None, _piedra(desde=.80), cabeza=.200, alto=.100), *Q.tenazas(Q.cabo_usado(T.rgb(.30, .20, .12)), pieza=Q.al_rojo())], c, (4900, 1330, 390)), c, "ex")


def cientifico(c):
    """El escriba y astrónomo: túnica larga de algodón con guardas del reino, capa corta del reino, el bonete alto de lienzo de los escribas, un códice abierto, el espejo de obsidiana y los pinceles."""
    k = medidas.de(c)
    z = 1.045
    claro = T.rgb(.63, .59, .49)
    b = G.braga(k, T.lana(claro, dobladillo=0), z0=.79)
    corto = G.falda(k, T.lana(claro, dobladillo=0), arriba=1.02, ruedo=.56, vuelo=1.20, holgura=1.02, encima_de=[b], nombre="enagua", infla=.03, dens=.5, importa=.6)
    t = G.tunica(k, T.lana(claro, dobladillo=.010, sarga=False, arruga=1.2, barro=.12, capas=[T.guarda("reino", T.CREMA, .012, .075, .070), T.franja(.095, .103, ROJO)]), ruedo=.25, holgura=1.20, vuelo=1.70, arruga_manga=1.04, manga=.62, puno=.235, brazo=.250, pliegues=(.066, .015), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("muslo",)).cortar(.0135)
    t.caer(k, encima_de=[b, corto], aprieta=[(np.abs(t.st[:, 1] - z - .05) < .018, z, .012, .6, 1.4, .80)], dobla=1.1e-5, segundos=2.8)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .019, .0022, "s"), 1.000, 1.085, 4, .008, .9, sobre=[G.SinMangas(t)])
    punta = G.colgante(k, T.bordado(ROJO, T.rgb(.72, .56, .28)), 180, .125, 1.035, .52, .135, encima_de=[G.SinMangas(t), faja], nombre="bordado", dobla=4e-5, falda=(.585, .500, (.38, .12)), dens=1.1)
    obsidiana = T.acero(T.rgb(.075, .08, .085), .1, 0, .10)
    cuelga = [Q.astrolabio(aro, d, 226, obsidiana, .058, nombre="espejo"), Q.estuche(aro, d, 122, T.corteza(T.rgb(.50, .36, .18)))]
    capa = G.esclavina(k, T.lana("reino", dobladillo=.010, capas=[T.franja(.018, .032, T.CREMA), T.guarda("reino", T.CREMA, .045, .045, .050)]), alto=.225, cuello=.31, vuelo=.84, encima_de=[t], nombre="capa_corta", importa=1.2)
    _afuera(capa, .005)
    cuentas = cuentas_grandes(k, jade(), [t, capa], cae=.10, radio=.013, n=26)
    bonete = G.casco(k, T.lana(T.rgb(.66, .63, .55), dobladillo=.008, sarga=False, capas=[lambda L, luz: [T._tono(L, suave(a - .008, a, T._alto(L)) * suave(e + .008, e, T._alto(L)), co, luz, .9) for a, e, co in ((.02, .15, "reino"), (.42, .50, "reino"), (.54, .57, ROJO))]]),
                     ((1.0, -.004), (1.05, .008), (1.02, .040), (.98, .085), (1.02, .125), (1.12, .158), (1.06, .172), (.55, .176), (0, .172)), .018, .044, .20, nombre="bonete", importa=1.7)
    codice = Q.libro(jaguar(paso=.05), Q.escrito(T.rgb(.68, .60, .45), T.rgb(.33, .07, .05), .030, "columnas"), alto=.22, ancho=.34)
    return entregar_todo([b, corto, t, faja, punta, *cuelga, capa, cuentas, *_hule(k), bonete, *codice, *Q.baston(puno=jade())], c, (5700, 1560, 430))


OFICIO = dict(persona=1, piel="descubierta", pelo_hasta=(1.680, .10))
ASPECTOS = {"soldado": dict(persona=0, maneras=("arma", "suelto"), piel="descubierta", prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto"), piel="descubierta", prendas=aldeano),
            "rey": dict(muestra=("torso",), persona=1, maneras=("asta", "dos", "suelto"), piel="descubierta", prendas=rey),
            "general": dict(persona=0, maneras=("arma", "suelto"), piel="descubierta", prendas=general),
            "constructor": OFICIO | dict(maneras=("tablon", "martillo", "suelto"), prendas=constructor),
            "minero": OFICIO | dict(maneras=("hombro", "pico", "suelto"), prendas=minero),
            "obrero": dict(persona=1, piel="descubierta", maneras=("tenazas", "martillo", "suelto"), prendas=obrero),
            "cientifico": dict(persona=1, maneras=("rollo", "suelto"), pelo_hasta=(1.680, .10), prendas=cientifico)}
