"""La ropa de los japoneses. El soldado, como en la lámina, el ícono y el dibujo del mapa de 1997: casco del reino con las dos astas, láminas de hierro en la nuca y orejeras de
cuero claro; peto de chapas de acero; hombreras grandes de láminas plateadas; faldar en paneles pardos con el canto claro; mangas, pantalón y faja del reino; guantelete de acero,
canilleras de tablillas atadas y sable a dos manos. De la época (siglo XVI) salen los nervios del casco, los cordones de las láminas, las medias con sandalia de paja y la vaina
en la faja. El aldeano: kimono corto de mangas anchas, pespunteado, faja anudada atrás, calzón, polainas y sandalias de paja. El rey y el general, como en sus íconos: ver cada uno. Los oficios, de los que no hay dibujo, de los
rollos pintados de artesanos de los siglos XV y XVI. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import china as H                                                                # lo que comparten: la capa, el pañuelo, caer, sacar
import fundas as F
import guardarropa as G
import herramientas as Q
import medidas
import telas as T
from entrega import entregar_todo, normales
from medidas import suave, unidad

A = lambda *p: np.array(p, float)
Z = 1.045                                                                        # la cintura
ACERO, PIZARRA, TOSTADO = T.rgb(.575, .57, .555), T.rgb(.40, .395, .385), T.rgb(.60, .43, .25)
NOCHE, HUESO = T.rgb(.105, .100, .105), T.rgb(.66, .63, .55)
PAJA = T.rgb(.70, .58, .34)


# ---------------------------------------------------------------- con qué se pinta
def _laminillas(tono=ACERO, n=4, cordon=NOCHE, metal=.44, baja=False, cada=.040, filo=None, rug=.34, semilla=300):
    """Láminas largas que se montan, cosidas con cordones parados. n: cuántas; baja: si t crece hacia abajo; filo: el color del canto de la última."""
    base = T.acero(tono, .35, .10, rug, (), semilla) if metal else None

    def pintar(L):
        y = T._alto(L)
        v = np.clip(1 - y if baja else y, 0, .9999) * n                          # crece para arriba
        fila = np.floor(v)
        f = v - fila
        if base:
            base(L)
            L.metal = L.metal * 0 + metal
        else:
            T._tono(L, 1 + 0 * f, tono, T._luz(L, 1, semilla), rug)
        b = L.ruido(30, 3, semilla + 2)
        L.h += .0050 * (1 - f) + .0022 * np.sin(np.pi * f)
        L.color *= np.clip((.62 + .55 * np.sin(np.pi * np.clip(f * .85 + .12, 0, 1))) * (1 + .25 * (b - .5)) * (.55 + .45 * np.clip(L.ao * 1.2, 0, 1)), .2, 1.3)[..., None]
        hueco = suave(.14, .03, 1 - f)                                           # la sombra que le hace la de arriba
        L.color *= (1 - .78 * hueco)[..., None]
        L.metal *= 1 - hueco
        s = (np.mod(L.s / cada, 1) - .5) * cada
        p = np.maximum(suave(.0040, .0026, np.abs(s - .0055)), suave(.0040, .0026, np.abs(s + .0055))) * suave(.16, .24, f) * suave(1.0, .93, f)
        L.h += .0022 * p
        T._tono(L, p, cordon, np.clip(.85 + .3 * (b - .5) - .5 * hueco, .2, 1.2), .85)
        L.metal *= 1 - p
        if filo is not None:
            k = suave(.30, .24, f) * (fila < .5)
            k = k * (.35 + .65 * (np.mod(L.s / .013 + 1.4 * f, 1) < .62))        # el canto en escalones de la lámina
            T._tono(L, k, filo, np.clip(.9 + .3 * (b - .5), .5, 1.2), .6)
    return pintar


def _ferulas(tono, fondo, ancho=.026, metal=.44, cordones=(.22, .78), cordon=NOCHE, rug=.36, semilla=320):
    """Tablillas paradas sobre un paño, atadas a la redonda: la canillera parda de la lámina y el guantelete de acero. cordones: a qué altura, de 0 a 1."""
    base = T.acero(tono, .30, .10, rug, (), semilla) if metal else T.madera(tono, semilla=semilla)
    pano = T.lana(fondo, dobladillo=0, semilla=semilla + 3)

    def pintar(L):
        pano(L)
        antes = {q: getattr(L, q).copy() for q in ("color", "rug", "metal", "reino", "h")}
        L.reino = L.reino * 0
        base(L)
        y = T._alto(L)
        u = np.mod(L.s / ancho, 1) - .5
        m = suave(.44, .38, np.abs(u)) * suave(.02, .05, y) * suave(.98, .95, y)
        lomo = np.sqrt(np.clip(1 - (u / .46) ** 2, 0, 1))
        L.color *= (.60 + .55 * lomo)[..., None]
        L.metal = L.metal * 0 + metal
        for q, v in antes.items():
            w = getattr(L, q)
            k = m[..., None] if q == "color" else m
            setattr(L, q, v * (.55 if q == "color" else 1) * (1 - k) + w * k)
        L.h = L.h + .0050 * lomo * m
        for c in cordones:
            d = np.abs(y - c)
            k = suave(.030, .022, d)
            L.h += .0040 * k
            T._tono(L, k, cordon, .75 + .45 * np.abs(np.sin(np.pi * L.s / .010)), .8)
            L.metal *= 1 - k
            L.color *= (1 - .45 * T.campana(d - .036, .010))[..., None]
    return pintar


def _laca(color="reino", nervios=16, eje=(0, 0), borde=None, rug=.36, semilla=340):
    """Hierro laqueado con nervios que suben a la coronilla: la copa del casco. eje: por dónde pasa, en (x, y)."""
    def pintar(L):
        a = np.arctan2(L.p[..., 0] - eje[0], L.p[..., 1] - eje[1]) / (2 * np.pi) * nervios
        y = T._alto(L)
        d = np.abs(np.mod(a, 1) - .5)
        r = np.hypot(L.p[..., 0] - eje[0], L.p[..., 1] - eje[1])
        n = suave(.0035, .0012, (.5 - d) * 2 * np.pi * r / max(nervios, 1)) * suave(.92, .82, y) if nervios else 0 * y
        b, c = L.ruido(16, 4, semilla), L.ruido(120, 2, semilla + 1)
        T._tono(L, 1 + 0 * y, color, np.clip((1 + .30 * (b - .5) + .10 * (c - .5)) * (.55 + .45 * np.clip(L.ao * 1.2, 0, 1)), .3, 1.3), rug + .15 * (b - .5), .10)
        L.h += .0030 * n + .0006 * (b - .5)
        L.color *= (1 + .45 * n - .28 * suave(.012, .003, np.abs((.5 - d) * 2 * np.pi * r / max(nervios, 1) - .006)) * (1 - n))[..., None]
        if borde is not None:
            k = suave(.17, .14, y)
            L.h += .0025 * k
            L.poner(k, np.asarray(borde) * (.8 + .4 * b)[..., None], .34, .44, 0)
    return pintar


def _mango(claro=HUESO, oscuro=NOCHE, paso=.030, semilla=350):
    """El puño del sable: cinta cruzada que deja ver, en rombos, el cuero de abajo."""
    def pintar(L):
        a = np.arctan2(L.n[..., 0], L.n[..., 1]) / np.pi
        v = L.t / paso
        d = np.minimum(np.abs(np.mod(v + a, 1) - .5), np.abs(np.mod(v - a, 1) - .5))
        k = suave(.33, .27, d)             # 1, la cinta
        b = L.ruido(200, 2, semilla)
        L.poner(1 + 0 * k, np.asarray(claro) * (.75 + .5 * b)[..., None], .7, 0, 0)
        L.poner(k, np.asarray(oscuro) * (.8 + .6 * b)[..., None], .85, 0, 0)
        L.h += .0014 * k
    return pintar


def _pespunte(paso=.058, color=T.rgb(.70, .67, .58)):
    """Capa: el sashiko, puntadas claras que dibujan rombos encadenados sobre la tela teñida."""
    def capa(L, luz):
        u, v = L.s / paso, L.t / (paso * 1.25)
        p = 0
        for w, q in ((u + v, u - v), (u - v, u + v)):
            d = np.abs(np.mod(w + .5, 1) - .5) * paso * .78
            p = np.maximum(p, suave(.0024, .0014, d) * (np.mod(q * 5, 1) < .62))
        p = p * suave(.024, .030, L.borde)
        L.h += .0009 * p
        L.poner(.50 * p, np.asarray(color) * np.clip(luz, .5, 1.2)[..., None], .9, 0, 0)
    return capa


# ---------------------------------------------------------------- piezas
def _sin_mangas(p, x=.215):
    """La prenda sin lo que cuelga del brazo: si no, la faja rodea también las mangas anchas."""
    V, t = p.cerrada()
    return SimpleNamespace(cerrada=lambda: (V, t[np.abs(V[t][:, :, 0]).max(1) < x]))


def katana(pincel_hoja, pincel_guarda, pincel_mango, largo_=.84, ancho=.036, curva=.075, mango=.215, nombre="katana", o=None, eje=None, plano=None, hoja=True, **mas):
    """Sable de un filo, con mango para las dos manos y guarda redonda. El filo mira a +X (como la hoja de todos los que tajan) y la punta se curva para el otro lado."""
    o = G._origen("espada") if o is None else o
    e = A(0, 0, 1) if eje is None else unidad(eje)
    x = A(1, 0, 0) if plano is None else unidad(plano - e * np.dot(plano, e))
    y = np.cross(e, x)
    ps = []
    if hoja:
        u = np.array([0, .10, .25, .40, .55, .70, .82, .90, .96, 1.0])
        w = np.array([1, 1, .97, .94, .91, .87, .83, .74, .48, .02]) * ancho / 2
        c = [o + e * (.058 + q * largo_) - x * (curva * q ** 1.9 - (ancho / 2 - a) * -.6) for q, a in zip(u, w)]
        d = unidad(np.gradient(np.array(c), axis=0))
        ps.append(F.secciones("hoja", c, [unidad(np.cross(y, q)) for q in d], [y] * 10, [(a, a * .22 + .0009) for a in w], 10, 1.35, pincel_hoja))
    pt = lambda *z: [o + e * q for q in z]
    ps.append(F.secciones("guarda", pt(.047, .048, .054, .055), [x] * 4, [y] * 4, [(.030, .027), (.042, .038), (.042, .038), (.030, .027)], 14, 2.2, pincel_guarda))
    ps.append(F.secciones("mango", pt(.048, .02, -.05, -.12, .046 - mango), [x] * 5, [y] * 5, [(.0155, .0125), (.0150, .0120), (.0140, .0112), (.0145, .0115), (.0155, .0125)], 10, 2.4, pincel_mango))
    ps.append(F.secciones("pomo", pt(.050 - mango, .040 - mango, .034 - mango), [x] * 3, [y] * 3, [(.0165, .0135), (.0165, .0135), (.009, .007)], 10, 2.4, pincel_guarda))
    return F.unir(nombre, ps, **{"pesa": "espada", "dobladillo": 0, "importa": 1.5} | mas)


def katana_envainada(pincel_vaina, pincel_guarda, pincel_mango, largo_=.84, ancho=.044, curva=.070, mango=.215):
    """Dos prendas: la vaina laqueada, con su cordón, y el puño que asoma cuando está guardada."""
    import esqueleto as E
    o, e = E.VAINA * medidas.METRO, E.VAINA_DIR
    x = unidad(A(0, 1, 0) - e * e[1])
    y = np.cross(e, x)
    u = np.array([-.012, .004, .10, .25, .40, .55, .70, .85, .97, 1.0])
    w = np.array([1, 1, 1, .98, .96, .93, .90, .86, .78, .40]) * ancho / 2
    v = F.secciones("cuerpo", [o + e * q * largo_ - x * curva * max(q, 0) ** 1.9 for q in u], [x] * 10, [y] * 10, [(a, a * .52) for a in w], 10, 2.3, pincel_vaina)
    aro = F.secciones("aro", [o + e * q for q in (.085, .088, .105, .108)], [x] * 4, [y] * 4, [(ancho / 2 + .001, .012), (ancho / 2 + .005, .017), (ancho / 2 + .005, .017), (ancho / 2 + .001, .012)], 10, 2.3, pincel_mango)
    return (F.unir("vaina", [v, aro], pesa="vaina", dobladillo=0),
            katana(None, pincel_guarda, pincel_mango, mango=mango, o=o - e * .066, eje=e, plano=A(0, 1, 0), hoja=False, nombre="puno", pesa="vaina_mango", importa=1.0))


def _aro_del_casco(k, hueco, baja, inclina, n=48):
    o = k.J["ojos"]
    aro = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, -inclina, 1), (0, -1, 0), n, k.tri("cabeza"), hueco)
    c = aro.mean(0)
    return aro, c, unidad((aro - c) * [1, 1, 0])


def kabuto(k, copa="reino", hierro=PIZARRA, laminas=None, orejeras=TOSTADO, cordon=NOCHE, alto=.128, hueco=.024, baja=.060, inclina=.10, n=4, nombre="casco"):
    """El casco: la copa de nervios con su visera, las láminas que abren sobre la nuca y las dos orejeras vueltas. Tres prendas; las astas, aparte (`astas`)."""
    aro, c, nor = _aro_del_casco(k, hueco, baja, inclina)
    p = G.casco(k, None, [(x, y * alto) for x, y in ((1.0, 0), (1.05, .20), (1.06, .42), (.98, .66), (.78, .86), (.46, .97), (.14, 1.0), (0, 1.0))], hueco, baja, inclina, libre=False, nombre="copa")
    p.pincel = p.panos[0].pincel = _laca(copa, 16, (c[0], c[1]), hierro)
    th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ade = np.clip((-np.cos(th) - .25) / .75, 0, 1) ** .8                          # 1 en el medio de la frente
    sale = .001 + .036 * ade
    filas = [aro + nor * .002 + [0, 0, .010], aro + nor * (.003 + sale * .55)[:, None] + [0, 0, 1] * (.004 - .010 * ade)[:, None], aro + nor * (.003 + sale)[:, None] + [0, 0, 1] * (-.002 - .012 * ade)[:, None],
             aro + nor * (.002 + sale)[:, None] + [0, 0, 1] * (-.008 - .012 * ade)[:, None], aro + nor * .001 + [0, 0, -.006]]
    vis = G._malla("visera", filas[::-1], T.hierro_gris(hierro, .4, .36), [c] * 5, libre=(False, False), dobladillo=0)
    t = p.P.reshape(16, -1, 3)[-1, 0]
    rem = F.secciones("remate", [t + [0, 0, z] for z in (-.004, .004, .008, .012, .013)], [A(1, 0, 0)] * 5, [A(0, 1, 0)] * 5, [(r, r) for r in (.022, .021, .013, .012, .002)], 10, pincel=T.oro(abolla=.2))
    comun = {"pesa": "cabeza", "grueso": .003, "dobladillo": 0}
    copa_ = F.unir(nombre, [p, vis, rem], **comun | {"importa": 1.8})
    # la nuca: de sien a sien
    m = 33
    b = np.radians(np.linspace(-116, 116, m))
    j = (b / (2 * np.pi) * 48) % 48
    ar = np.stack([np.interp(j, np.arange(49), np.r_[aro[:, i], aro[0, i]]) for i in range(3)], 1)
    af = unidad((ar - c) * [1, 1, 0])
    P = []
    for i in range(n):
        for q in (0, .5, .999):
            u = (i + q) / n
            P.append(ar + af * (-.002 + .066 * u ** 1.15 + .009 * q) + [0, 0, -.004 - .135 * u])
    P = np.array(P)[::-1]
    nuca = G._malla(nombre + "_nuca", P, laminas or _laminillas(ACERO, n, cordon, semilla=304), [A(c[0], c[1], z) for z in P[:, :, 2].mean(1)], False, pesa="cabeza", dobladillo=.006, grueso=.004, importa=1.4)
    ps, cuero = [], T.cuero(orejeras, uso=.8, rug=.5)
    for s in (0, -1):
        a = np.array([ar[s] + af[s] * (.004 + .020 * q) + [0, 0, .004 - .072 * q] for q in np.linspace(0, 1, 5)])
        lado = unidad(af[s] * [1, .15, 0])
        ps.append(F.cinta(f"orejera{s}", a + lado * .020, unidad(A(0, -1, .10) + lado * .10), .050, .006, cuero, False, .4))
    ore = F.unir(nombre + "_orejeras", ps, pesa="cabeza", dobladillo=0, importa=1.1)
    return [copa_, nuca, ore]


def astas(k, pincel, pincel_base, alto=.215, abre=.125, ancho=.040, punta=.35, hueco=.024, baja=.060, inclina=.10, clase=0, nombre="astas"):
    """Las dos astas de la frente, macizas, y la chapa redonda de la que salen. abre: cuánto se separan; punta: cuánto vuelven a cerrarse arriba."""
    aro, c, nor = _aro_del_casco(k, hueco, baja, inclina)
    o = aro[24] + A(0, -.016, .034)                                              # el medio de la frente
    u = np.linspace(0, 1, 10)
    ps = []
    for s in (-1, 1):
        x = s * (.010 + abre * (np.sin(u * np.pi / 2) ** 1.1 - punta * .5 * u ** 4))
        P = o + np.stack([x, -.010 - .022 * np.sin(np.pi * u) + .012 * u, alto * u ** 1.25], 1)
        d = unidad(np.gradient(P, axis=0))
        l = unidad(np.cross(d, A(0, -1, .1)))
        y = unidad(np.cross(l, d))
        w = np.interp(u, (0, .12, .55, .85, 1), (.38, .55, .92, 1.0, .08)) * ancho / 2
        ps.append(F.secciones(f"asta{s}", P, l, y, [(a, .0032 + .0016 * a / ancho) for a in w], 8, 1.8, pincel))
    ps.append(F.secciones("chapa", [o + A(0, z, 0) for z in (.012, -.010, -.016, -.018)], [A(1, 0, 0)] * 4, [A(0, 0, 1)] * 4, [(r, r) for r in (.021, .021, .016, .002)], 12, pincel=pincel_base))
    return F.unir(nombre, ps, pesa="cabeza", dobladillo=0, importa=1.5, clase=clase, niveles=4)


def faldar(k, pincel, paneles=7, arriba=1.030, largo_=.30, junta=.97, vuelo=1.20, encima_de=(), nombre="faldar", **mas):
    """El faldar en paneles sueltos que cuelgan del peto; adelante queda la juntura en el medio, como en la lámina. junta: qué parte de la cintura tapan; vuelo: cuánto se ensanchan."""
    aro, _d = F.rodear(G._con(k, encima_de), arriba, 240, separa=.006)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([aro, aro[:1]]), axis=0), axis=1))])
    an = s[-1] / paneles * junta / 2
    medio = np.interp(180, np.linspace(0, 360, 241), s)
    ps = []
    for i in range(paneles):                                                     # repartidos por lo que mide la cintura, no por ángulo: así las junturas salen parejas
        g = np.interp((medio + s[-1] / paneles * (i + .5)) % s[-1], s, np.linspace(0, 360, 241))
        ps.append(G.piel_colgada(k, pincel, ((0, an), (largo_ * .5, an * (1 + vuelo) / 2), (largo_, an * vuelo)), g, arriba, encima_de=encima_de, nombre=f"{nombre}{i}", peso=2.5, dobla=6e-4))
        p = ps[-1]                                                                # son láminas duras: las arrugas de la tela se planchan, menos arriba, de donde cuelgan
        e = np.concatenate([p.tri[:, [0, 1]], p.tri[:, [1, 2]], p.tri[:, [2, 0]]])
        e = np.concatenate([e, e[:, ::-1]])
        cu = np.bincount(e[:, 0], minlength=len(p.P))[:, None]
        baja = suave(.0, -.06, p.st[:, 1])[:, None]
        orilla = np.isin(np.arange(len(p.P)), p.libre)[:, None]
        for _ in range(30):
            m = np.stack([np.bincount(e[:, 0], p.P[e[:, 1], q], len(p.P)) for q in range(3)], 1) / cu
            p.P = p.P + (m - p.P) * baja * np.where(orilla, 0, .6)
        p.P = p.P + normales(p.P, p.une[p.tri], len(p.P))[p.une] * .009 * baja          # y 9 mm afuera: el pantalón las atravesaba al andar
    return F.unir(nombre, ps, **{"pesa": "faldellin", "grueso": .007, "importa": 1.3} | mas)


# ---------------------------------------------------------------- los dos aspectos
def soldado(c):
    k = medidas.de(c)
    medias = G.calzado(k, T.bota_de_lienzo(T.rgb(.40, .39, .38), correa_=PAJA, barro=.10), cana=.150, cuero=.010, punta=.012, nombre="medias")
    canilleras = G.canon(k, _ferulas(T.rgb(.34, .20, .125), T.rgb(.15, .11, .085), .027, 0, (.16, .84), T.rgb(.46, .33, .18)), ((.105, .010), (.112, .016), (.20, .014), (.32, .016), (.42, .018), (.468, .026), (.478, .020)), nombre="canilleras", importa=1.5, borra=("pierna",))
    pantalon = G.calzas(k, T.lana("reino", barro=.2, dobladillo=0), hueco=lambda x: np.interp(x, (.45, .49, .60), (.046, .044, .030)), ancho=1.18, arruga=1.10, abajo=.448, arriba=.88, encima_de=[canilleras], nombre="pantalon")
    sayo = G.tunica(k, T.lana("reino", arruga=1.3), ruedo=.925, holgura=1.12, vuelo=1.05, manga=.93, puno=.150, brazo=.235, arruga_manga=1.12, nombre="sayo", pesa="falda", borra=("torso", "brazo")).cortar(.013)
    sayo.caer(k, encima_de=[pantalon], aprieta=[(np.abs(sayo.st[:, 1] - Z - .02) < .018, Z, .012, .6, 1.3, .80)], dobla=8e-6, segundos=1.7)
    guante = G.canon(k, _ferulas(ACERO, "reino", .024, .44, (.10, .90)), ((.20, .012), (.21, .020), (.40, .018), (.70, .015), (.96, .014), (1.03, .017), (1.05, .010)), "antebrazo", sobre=sayo, nombre="guanteletes", importa=1.4)
    peto = G.tunica(k, T.laminas(T.rgb(.25, .25, .25), T.rgb(.58, .575, .56), ancho=.050, alto=.054, cordon=T.rgb(.10, .09, .09), ribete=NOCHE), ruedo=.965, holgura=1.15, vuelo=1.03, manga=.12, puno=.25, brazo=.25, sisa=.175, escote=(.088, .050, .012), infla=.018, pliegues=(.2, .0), nombre="peto", pesa="falda", grueso=.009, borra=("torso",)).cortar(.0145)
    peto.caer(k, encima_de=[pantalon, sayo], aprieta=[(np.abs(peto.st[:, 1] - Z - .01) < .018, Z, .016, .4, 1.0, .90)], peso=4, dobla=9e-4, cede=.003, separa=.009, segundos=1.7)
    paneles = faldar(k, _laminillas(T.rgb(.37, .27, .13), 5, T.rgb(.16, .11, .07), 0, filo=T.rgb(.70, .67, .60), cada=.036, rug=.6, semilla=308), encima_de=[pantalon, sayo, peto])
    hombreras = G.hombreras(k, _laminillas(ACERO, 6, "reino", baja=True, cada=.046, semilla=312), [sayo, peto], desde=-.055, hasta=.215, abre=92, laminas=6, bulto=.030, monta=.010, importa=1.4)
    obi, aro, d = G.faja(k, T.pano_doblado("reino", .020, .0016, "s"), Z - .034, Z + .034, 3, .006, .5, .010, sobre=[sayo, peto, paneles], nombre="obi")
    campo = peto.capa.copia().tela(*peto.cerrada()).tela(*paneles.cerrada())
    lienzo = T.pano_doblado("reino", .018, .0014, "s")
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 196, .19, .040, nombre="punta_1", niveles=2), G.lazo(aro, d, lienzo, 194)]
    cuello = G.rollos(k, T.pano_doblado(T.rgb(.20, .195, .20), .017, .0026), ((1.470, .036, .088, .024, .80), (1.492, .038, .080, .022, .85), (1.512, .044, .070, .016, .85)), [sayo, peto], nombre="cuello")
    casco = kabuto(k)
    # las astas los distinguen: anchas del reino, como en el dibujo del mapa; finas y claras, las de la lámina; o altas y casi juntas
    oro = T.oro(abolla=.2)
    cuernos = [astas(k, _laca("reino", 0), oro, clase=1, nombre="astas_anchas"),
               astas(k, T.lana(T.rgb(.68, .65, .58), dobladillo=0, relieve=.2, rug=.45), oro, .235, .075, .024, .1, clase=2, nombre="astas_claras"),
               astas(k, _laca("reino", 0), oro, .250, .090, .034, .9, clase=3, nombre="astas_altas")]
    hoja, guarda, puno = T.hierro_gris(T.rgb(.84, .845, .84), .12, .24, 330, .60), T.oro(T.rgb(.42, .33, .19), .3, .4), _mango()
    sable = katana(hoja, guarda, puno)
    vaina, envainado = katana_envainada(_laca(T.rgb(.13, .06, .055), 0, rug=.30), guarda, puno)
    return entregar_todo([medias, canilleras, pantalon, sayo, guante, peto, paneles, hombreras, obi] + cuelga + [cuello, *casco] + cuernos + [sable, vaina, envainado], c, (7400, 2050, 550))


def aldeano(c):
    k = medidas.de(c)
    canamo, tinta = T.rgb(.52, .48, .40), T.rgb(.135, .135, .165)
    calzon = G.calzas(k, T.lana(canamo, barro=.30, dobladillo=0, tinte=.9), hueco=lambda x: np.interp(x, (.34, .40, .50, .80), (.028, .028, .020, .006)), ancho=1.12, arruga=1.05, abajo=.335, arriba=.85, nombre="calzon")
    polainas = G.vendas(k, T.venda(tinta, barro=.25, hebra=canamo), arriba=.365, ancho=.050, hueco=.007, nombre="polainas")
    sandalias = G.sandalias(k, T.paja(PAJA, aro=.012), T.paja(PAJA * .85, aro=.014), importa=1.2)
    camisa = G.esclavina(k, T.lana(HUESO, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")
    t = G.tunica(k, T.lana("reino", barro=.25, arruga=1.2, gasta=.28, dobladillo=.014, capas=[_pespunte()]), ruedo=.585, holgura=1.22, vuelo=1.32, manga=.82, puno=.235, brazo=.250, arruga_manga=1.04, tajo=.80, escote=(.078, .085, .012), pliegues=(.08, .010), nombre="kimono", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    t.caer(k, encima_de=[calzon, camisa], aprieta=[(np.abs(t.st[:, 1] - Z - .03) < .018, Z, .012, .6, 1.4, .82)], dobla=9e-6, segundos=2.4, separa=.009)
    borde = T.lana(tinta, dobladillo=0)
    # la izquierda sobre la derecha, y las dos bajan hasta la faja: una V, y no el cierre al costado de los chinos
    cruce = [G.banda(t, ((-.082, 1.462), (-.062, 1.400), (-.034, 1.320), (-.004, 1.262)), .046, borde, nombre="solapa_abajo", importa=.8, niveles=4),
             G.banda(t, ((.082, 1.462), (.062, 1.400), (.010, 1.270), (-.050, 1.150), (-.075, 1.095)), .050, borde, grueso=.007, nombre="solapa", importa=1.2, niveles=4)]
    pardo = T.pano_doblado(T.rgb(.36, .27, .18), .018, .0016, "s")
    obi, aro, d = G.faja(k, pardo, Z - .040, Z + .040, 3, .006, .5, .007, sobre=[_sin_mangas(t)], nombre="obi")
    campo = t.capa.copia().tela(*_sin_mangas(t).cerrada())
    atras = [G.punta_de_cinto(campo, aro, d, pardo, 5, .24, .050, nombre="punta_1", niveles=2)]
    atras += [G.punta_de_cinto(campo.copia().tela(*atras[0].cerrada()), aro, d, pardo, 355, .17, .050, nombre="punta_2", niveles=2), G.lazo(aro, d, pardo, 0, .075, .060)]
    paja = T.paja(PAJA)
    algunos = [G.sombrero_conico(k, paja, ala=.150, alto=.095, cae=.030, baja=.092, inclina=.16, nombre="sombrero", clase=1, dens=.6, importa=.7),
               G.canon_de_cabeza(k, T.pano_doblado(HUESO, .012, .0014, "s"), ((.0, .006), (.002, .0125), (.030, .0140), (.032, .007)), baja=.052, clase=2, nombre="vincha", niveles=4),
               G.a_la_espalda(k, G.sombrero_conico(k, paja, ala=.150, alto=.095, cae=.030, baja=.092, inclina=.16, clase=3, dens=.6, importa=.7), nombre="sombrero_atras", encima_de=[t, camisa]),
               G.parche(t, .11, .74, .10, .11, T.retazo(T.rgb(.36, .34, .33), barro=.3), -7, clase=2)]
    algunos.append(G.cordon_del_sombrero(k, algunos[2], T.soga(T.rgb(.33, .27, .19), aro=.008, vuelta=.012, brillo=.2), [t, camisa, *cruce]))
    palo = katana(T.corteza(T.rgb(.47, .32, .18)), T.corteza(T.rgb(.47, .32, .18)), T.corteza(T.rgb(.40, .27, .15)), .62, .040, .055, .20, nombre="palo")
    return entregar_todo([calzon, polainas, sandalias, camisa, t] + cruce + [obi] + atras + algunos + [palo], c)


# ---------------------------------------------------------------- los que mandan
ORO, SANGRE, VERDE, OLIVA = T.rgb(.70, .51, .17), T.rgb(.40, .070, .050), T.rgb(.075, .235, .095), T.rgb(.50, .50, .17)


def _armado(k, peto_, faldar_, sode, largo_sode=.225, canilla=(T.rgb(.20, .19, .19), T.rgb(.10, .09, .09), T.rgb(.60, .45, .18)), bulto=.038):
    """La armadura del que manda, sobre la misma ropa del soldado: con qué se pintan el peto, el faldar y las hombreras. Devuelve lo de abajo, la faja con sus puntas y sobre qué se apoya lo demás."""
    medias = G.calzado(k, T.bota_de_lienzo(T.rgb(.52, .505, .48), correa_=PAJA, barro=.10), cana=.150, cuero=.010, punta=.012, nombre="medias")
    canilleras = G.canon(k, _ferulas(canilla[0], canilla[1], .027, .44, (.16, .84), canilla[2]), ((.105, .010), (.112, .016), (.20, .014), (.32, .016), (.42, .018), (.468, .026), (.478, .020)), nombre="canilleras", importa=1.4, borra=("pierna",))
    pantalon = G.calzas(k, T.lana("reino", barro=.2, dobladillo=0), hueco=lambda x: np.interp(x, (.45, .49, .60), (.046, .044, .030)), ancho=1.18, arruga=1.10, abajo=.448, arriba=.88, encima_de=[canilleras], nombre="pantalon")
    sayo = G.tunica(k, T.lana("reino", arruga=1.3), ruedo=.925, holgura=1.12, vuelo=1.05, manga=.93, puno=.150, brazo=.235, arruga_manga=1.12, nombre="sayo", pesa="falda", borra=("torso", "brazo")).cortar(.013)
    sayo.caer(k, encima_de=[pantalon], aprieta=[(np.abs(sayo.st[:, 1] - Z - .02) < .018, Z, .012, .6, 1.3, .80)], dobla=8e-6, segundos=1.7)
    guante = G.canon(k, _ferulas(canilla[0] * 1.5, "reino", .024, .44, (.10, .90), canilla[2]), ((.20, .012), (.21, .020), (.40, .018), (.70, .015), (.96, .014), (1.03, .017), (1.05, .010)), "antebrazo", sobre=sayo, nombre="guanteletes", importa=1.3)
    peto = G.tunica(k, peto_, ruedo=.965, holgura=1.15, vuelo=1.03, manga=.12, puno=.25, brazo=.25, sisa=.175, escote=(.088, .050, .012), infla=.018, pliegues=(.2, .0), nombre="peto", pesa="falda", grueso=.009, borra=("torso",)).cortar(.0145)
    peto.caer(k, encima_de=[pantalon, sayo], aprieta=[(np.abs(peto.st[:, 1] - Z - .01) < .018, Z, .016, .4, 1.0, .90)], peso=4, dobla=9e-4, cede=.003, separa=.009, segundos=1.7)
    paneles = faldar(k, faldar_, encima_de=[pantalon, sayo, peto], largo_=.33)
    hombreras = G.hombreras(k, sode, [sayo, peto], desde=-.060, hasta=largo_sode, abre=92, laminas=6, bulto=bulto, monta=.010, importa=1.4)
    lienzo = T.pano_doblado("reino", .020, .0016, "s")
    obi, aro, d = G.faja(k, lienzo, Z - .034, Z + .034, 3, .006, .5, .010, sobre=[sayo, peto, paneles], nombre="obi")
    campo = peto.capa.copia().tela(*peto.cerrada()).tela(*paneles.cerrada())
    cuelga = [G.punta_de_cinto(campo, aro, d, T.pano_doblado("reino", .018, .0014, "s"), 196, .19, .040, nombre="punta_1", niveles=2), G.lazo(aro, d, T.pano_doblado("reino", .018, .0014, "s"), 194)]
    return [medias, canilleras, pantalon, sayo, guante, peto, paneles, hombreras, obi, *cuelga], [sayo, peto, paneles, hombreras]


def _sable(vaina_, dorado):
    hoja, puno = T.hierro_gris(T.rgb(.84, .845, .84), .12, .24, 330, .60), _mango()
    vaina, envainado = katana_envainada(_laca(vaina_, 0, rug=.30), dorado, puno)
    return [katana(hoja, dorado, puno), vaina, envainado]


def _bola(k, pincel, radio=.020, z=.040, nombre="joya", **mas):
    """La piedra de la frente, adelante de las astas."""
    aro, c, nor = _aro_del_casco(k, .024, .060, .10)
    o = aro[24] + A(0, -.034, z)
    q = np.linspace(-1, 1, 9)
    return F.secciones(nombre, [o + A(0, 0, radio * x) for x in q], [A(1, 0, 0)] * 9, [A(0, 1, 0)] * 9, [(radio * max(np.sqrt(1 - x * x), .04),) * 2 for x in q], 14, pincel=pincel, **{"pesa": "cabeza", "dobladillo": 0, "importa": .9, "niveles": 4} | mas)


def general(c):
    """El del ícono: casco verde con los cuernos en V de oro viejo y la piedra violeta, y las láminas plateadas grandes en la nuca y los hombros; de la figura vieja, el peto rojo atado con oro y la capa."""
    k = medidas.de(c)
    dorado = T.oro(ORO, .2, .30)
    cuerpo, sobre = _armado(k, _laminillas(SANGRE, 9, ORO, 0, cada=.036, rug=.34, semilla=360), _laminillas(SANGRE, 5, ORO, 0, filo=ORO, cada=.036, rug=.4, semilla=362), _laminillas(T.rgb(.64, .635, .62), 6, "reino", baja=True, cada=.046, filo=ORO, semilla=364), .240, bulto=.044)
    cuello = G.rollos(k, T.pano_doblado(T.rgb(.20, .195, .20), .017, .0026), ((1.470, .036, .088, .024, .80), (1.492, .038, .080, .022, .85), (1.512, .044, .070, .016, .85)), sobre[:2], nombre="cuello")
    capa = H.capa_al_hombro(k, T.lana("reino", dobladillo=0, gasta=.12, capas=[T.franja(-.01, .028, ORO), T.franja(.038, .044, ORO)]), [*sobre, cuello], 1.02, .88, 72)
    casco = kabuto(k, copa=VERDE, hierro=OLIVA * .8, laminas=_laminillas(T.rgb(.64, .635, .62), 5, NOCHE, semilla=366), orejeras=T.rgb(.055, .16, .07), alto=.136, n=5)
    cuernos = astas(k, T.oro(T.rgb(.66, .56, .20), .2, .30), dorado, .235, .185, .060, .05)
    joya = _bola(k, T.cuero(T.rgb(.36, .22, .60), uso=0, rug=.18, grano=.1), .023)
    return entregar_todo([*cuerpo, cuello, capa, *casco, cuernos, joya, *_sable(T.rgb(.20, .035, .030), dorado)], c, (7400, 2050, 550))


def mempo(k, nombre="mascara"):
    """La media máscara de hierro del ícono: de abajo de los ojos al mentón, con la nariz, la boca de dientes de hueso y las arrugas de la mejilla."""
    o = k.J["ojos"]
    zs = np.linspace(o[2] - .128, o[2] - .014, 15)
    y0, th, d, R = G._contorno_de_cabeza(k, zs, .0085, 96)
    i = np.arange(20, 77)                                                           # de oreja a oreja, por adelante (48)
    a = (th[i] - np.pi)
    u = (zs - zs[0]) / (zs[-1] - zs[0])
    P = np.array([A(0, y0, z) + d[i] * (R[j, i] + .017 * np.exp(-(a / .13) ** 2) * np.exp(-((u[j] - .74) / .16) ** 2) + .005 * np.exp(-((np.abs(a) - .62) / .22) ** 2) * np.exp(-((u[j] - .62) / .22) ** 2) + .004 * np.exp(-(a / .3) ** 2) * (1 - u[j]))[:, None] + A(0, 0, 1) * (-.020 * u[j] ** 3 * suave(.25, .9, np.abs(a)))[:, None] for j, z in enumerate(zs)])
    base = T.hierro_gris(T.rgb(.33, .325, .32), .6, .36, 370)
    zb = o[2] - .078

    def pintar(L):
        base(L)
        x, z = L.p[..., 0], L.p[..., 2] - zb
        boca = suave(1.05, .92, np.hypot(x / .030, (z + .16 * np.abs(x)) / .0075))
        diente = boca * suave(.0034, .0022, np.abs(z - .0035 + .16 * np.abs(x))) * (np.abs(np.mod(x / .0072, 1) - .5) < .40)
        surco = suave(.0030, .0012, np.abs(np.hypot(x * .9, z - .004) - .046)) + suave(.0030, .0012, np.abs(np.hypot(x * .85, z - .004) - .058))
        surco = np.clip(surco, 0, 1) * suave(.018, .028, np.abs(x)) * suave(-.03, -.01, z)
        L.h += .0018 * surco
        L.color *= (1 + .8 * surco - .35 * np.roll(surco, 6, 0) * (1 - surco))[..., None]
        L.poner(boca, np.asarray(SANGRE) * .35, .8, 0, 0)
        L.poner(diente, np.asarray(HUESO) * .7, .5, 0, 0)
    return G._malla(nombre, P, pintar, [A(0, y0, z) for z in zs], False, pesa="cabeza", dobladillo=.004, grueso=.003, importa=1.5, niveles=4)


def rey(c):
    """El del ícono: casco dorado, las dos astas anchas de oro con la bola de plata, la media máscara de hierro, las láminas plateadas de la nuca y los cordones claros al cuello; de la figura vieja, la armadura negra
    atada con oro, las hombreras doradas y el manto del reino con guarda y emblemas."""
    k = medidas.de(c)
    dorado = T.oro(ORO, .2, .28)
    negra = lambda n, s, **q: _laminillas(T.rgb(.085, .080, .085), n, ORO, 0, cada=.036, rug=.30, semilla=s, **q)
    cuerpo, sobre = _armado(k, negra(9, 380), negra(5, 382, filo=ORO), _laminillas(T.rgb(.66, .48, .17), 6, "reino", baja=True, cada=.046, rug=.30, semilla=384), .245, (T.rgb(.46, .34, .13), T.rgb(.10, .09, .09), NOCHE), .046)
    cuello = G.rollos(k, T.pano_doblado(T.rgb(.60, .585, .56), .017, .0026), ((1.466, .056, .092, .025, .80), (1.490, .050, .082, .022, .85), (1.510, .046, .072, .016, .85)), sobre[:2], nombre="cuello")
    emblema = _emblemas((("capa", 0, -.34, .125), ("capa", -.17, -.72, .078), ("capa", .17, -.72, .078), ("capa", 0, -.88, .078)))
    capa = H.capa_al_hombro(k, T.lana("reino", dobladillo=0, gasta=.05, sarga=False, relieve=.7, rug=.65, capas=[T.franja(-.01, .042, ORO), T.franja(.052, .059, ORO), emblema]), [*sobre, cuello], 1.12, .94, 72)
    casco = kabuto(k, copa=ORO, hierro=T.rgb(.60, .59, .57), laminas=_laminillas(T.rgb(.64, .635, .62), 5, SANGRE, semilla=386), orejeras=ORO, alto=.138, n=5)
    cuernos = astas(k, dorado, dorado, .285, .225, .084, .10)
    bola = _bola(k, T.hierro_gris(T.rgb(.66, .65, .68), .1, .22, 388), .032, .046)
    return entregar_todo([*cuerpo, cuello, capa, mempo(k), *casco, cuernos, bola, *_sable(T.rgb(.050, .045, .050), dorado)], c, (7400, 2050, 550))


def _emblemas(lugares, color=ORO):
    """Capa: el emblema redondo de cinco pétalos. lugares: lista de (paño, x, y, radio) del molde."""
    def capa(L, luz):
        for pano, x, y, r in lugares:
            u, v = (L.s - x) / r, (L.t - y) / r
            d, a = np.hypot(u, v), np.arctan2(u, v)
            m = np.maximum(suave(.055, .035, np.abs(d - .93)), suave(.04, -.02, d - (.40 + .34 * np.abs(np.cos(2.5 * a)) ** .7)) * suave(.17, .21, d) * suave(.03, .06, np.abs(np.sin(2.5 * a)) * d))
            m = np.maximum(m, suave(.13, .10, d)) * L.en(pano)
            L.h += .0012 * m
            T._tono(L, m, color, luz * 1.05, .50, .22 if color is ORO else 0)
    return capa


# ---------------------------------------------------------------- los oficios
def _abajo(k, pano, polaina, barro=.30, ajustado=False):
    """El calzón, cerrado entre las piernas; las polainas atadas y las sandalias de paja. ajustado: el pantalón ceñido y largo de los carpinteros."""
    lana = T.lana(pano, barro=barro, dobladillo=0, tinte=.7)
    if ajustado:
        p = G.calzas(k, lana, hueco=.012, ancho=1.08, arruga=1.05, abajo=.105, arriba=.88, nombre="calzon")
    else:
        p = G.calzas(k, lana, hueco=lambda x: np.interp(x, (.34, .40, .50, .80), (.028, .028, .020, .006)), ancho=1.12, arruga=1.05, abajo=.335, arriba=.88, nombre="calzon")
    r = [G.con_fondo(k, p, lana)]
    if not ajustado:
        r.append(G.vendas(k, T.venda(polaina, barro=.25, hebra=T.rgb(.52, .48, .40)), arriba=.345, ancho=.050, hueco=.007, nombre="polainas"))
    return r + [G.sandalias(k, T.paja(PAJA, aro=.012), T.paja(PAJA * .85, aro=.014), importa=1.2)]


def _solapas(t, borde, ancho=.050):
    """La V del kimono: la izquierda sobre la derecha."""
    return [G.banda(t, ((-.082, 1.462), (-.062, 1.400), (-.034, 1.320), (-.004, 1.262)), ancho * .92, borde, nombre="solapa_abajo", importa=.8, niveles=4),
            G.banda(t, ((.082, 1.462), (.062, 1.400), (.010, 1.270), (-.050, 1.150), (-.075, 1.095)), ancho, borde, grueso=.007, nombre="solapa", importa=1.1, niveles=4)]


def _obi(k, sobre, pano, ancho=.034, nombre="obi"):
    return G.faja(k, pano, Z - ancho, Z + ancho, 3, .006, .5, .007, sobre=sobre, nombre=nombre)


def _vincha_atada(k, pincel, baja=.050, nombre="vincha"):
    """El paño de algodón que se atan los artesanos: doblado en una banda ancha, ceñido a la frente, con el nudo detrás de la oreja y las dos puntas caídas. Arriba se ve el peinado."""
    banda = G.canon_de_cabeza(k, pincel, ((.0, .006), (.002, .0125), (.016, .0148), (.034, .0140), (.036, .007)), baja=baja, nombre="banda")
    P = banda.P[np.abs(banda.P[:, 2] - np.median(banda.P[:, 2])) < .012]
    m = banda.P.mean(0)
    d = medidas.unidad(A(.72, .69, 0))                                              # detrás de su oreja izquierda: adelante, las puntas le caían en el ojo
    q = P[((P - m) @ d).argmax()]
    l = medidas.unidad(np.cross(A(0, 0, 1), d))                                       # a lo largo de la banda, para atrás
    f = q + d * .004
    ps = [banda, F.secciones("nudo", [f + l * x for x in (-.015, -.012, 0, .012, .015)], [d] * 5, [A(0, 0, 1)] * 5, [(r * .8, r * 1.25) for r in (.004, .011, .0125, .011, .004)], 8, pincel=pincel)]
    for s, largo_, abre in ((0, .070, .030), (1, .055, .052)):
        t = np.linspace(0, 1, 5)
        ps.append(F.cinta(f"punta{s}", [f + d * (.004 + .010 * np.sin(np.pi * x * .7)) + l * (.004 + abre * x) + A(0, 0, -.004 - largo_ * x * (.6 + .4 * x)) for x in t], d, np.linspace(.014, .026, 5), .0035, pincel))
    return F.unir(nombre, ps, pesa="cabeza", dobladillo=0, importa=1.5, niveles=4)


def constructor(c):
    """El carpintero: chaqueta corta del reino con el emblema blanco en la espalda, pantalón ceñido azul noche, el paño blanco atado en la frente, serrucho y cinceles; mazo, y los tablones al hombro."""
    k = medidas.de(c)
    tinta, blanco = T.rgb(.105, .110, .150), HUESO
    abajo = _abajo(k, tinta, tinta, ajustado=True)
    camisa = G.esclavina(k, T.lana(tinta, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")
    dentro = G.tunica(k, T.lana(tinta, dobladillo=.008, sarga=False), ruedo=.86, holgura=1.10, vuelo=1.08, arruga_manga=1.08, puno=.125, brazo=.200, nombre="camisola", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    dentro.caer(k, encima_de=abajo[:1], dobla=6e-6, peso=.2, segundos=1.6)
    t = G.tunica(k, T.lana("reino", arruga=1.2, gasta=.24, dobladillo=0, capas=[T.solo_abajo(T.franja(.030, .058, blanco)), _emblemas((("atras", 0, 1.255, .105),), blanco), Q.polvo(T.rgb(.70, .62, .46), .18)]), ruedo=.735, holgura=1.24, vuelo=1.24, manga=.58, puno=.300, brazo=.270, pliegues=(.08, .010), infla=.012, nombre="chaqueta", pesa="falda").cortar(.0125)
    H.caer(k, t, [abajo[0], dentro], dobla=1e-5)
    sin = _sin_mangas(t)
    pardo = T.pano_doblado(T.rgb(.36, .27, .18), .018, .0016, "s")
    obi, aro, d = _obi(k, [sin], pardo, .030)
    campo = t.capa.copia().tela(*sin.cerrada())
    cuelga = [*Q.cinto_de_herramientas(aro, d, campo=campo, cuelga="serrucho")]
    return entregar_todo([*abajo, dentro, camisa, t, *_solapas(t, T.lana(blanco, dobladillo=0), .056), obi, *cuelga, G.parche(t, .13, .84, .09, .09, T.retazo(T.rgb(.36, .34, .33)), -7, clase=2), _vincha_atada(k, T.pano_doblado(HUESO, .012, .0014, "s")),
                          *Q.martillo(largo_=.46, cabeza=.21, alto=.062, oreja=False), *Q.tablones(T_CEDRO, atado=T.soga(T.rgb(.50, .40, .25), aro=.010, vuelta=.020, brillo=.2))], c)


T_CEDRO = Q.tabla(T.rgb(.66, .46, .28), 424)


def minero(c):
    """La cabeza envuelta en un paño del reino atado bajo el mentón, chaqueta de cáñamo parda llena de polvo, faja, muñequeras y polainas del reino; canasto con mineral y pico al hombro."""
    k = medidas.de(c)
    polvo = Q.polvo(T.rgb(.62, .56, .47), .45)
    abajo = _abajo(k, T.rgb(.25, .215, .18), "reino", .36)
    camisa = G.esclavina(k, T.lana(HUESO, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")
    t = G.tunica(k, T.lana(T.rgb(.40, .315, .215), tinte=.8, arruga=1.4, dobladillo=.014, capas=[polvo]), ruedo=.660, holgura=1.20, vuelo=1.36, manga=.92, puno=.150, brazo=.235, arruga_manga=1.08, pliegues=(.08, .010), nombre="kimono", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    H.caer(k, t, [abajo[0], camisa], dobla=1e-5)
    chaleco = G.tunica(k, T.lana("reino", gasta=.34, dobladillo=0, capas=[_pespunte(), T.franja(-.01, .014, NOCHE), polvo]), ruedo=.830, holgura=1.20, vuelo=1.10, manga=.12, puno=.25, brazo=.25, sisa=.190, escote=(.088, .080, .012), infla=.014, pliegues=(.2, .0), nombre="chaleco", pesa="falda", borra=("torso",)).cortar(.0130)
    H.caer(k, chaleco, [abajo[0], t], limite=.018, dobla=3e-5, segundos=2.0)
    obi, aro, d = _obi(k, [chaleco], T.pano_doblado(T.rgb(.20, .17, .15), .018, .0016, "s"), .036)
    campo = chaleco.capa.copia().tela(*chaleco.cerrada())
    munecas = G.canon(k, T.lana("reino", dobladillo=.006), ((.40, .010), (.42, .018), (.70, .017), (.98, .016), (1.02, .010)), "antebrazo", sobre=t, nombre="munequeras")
    cuelga = [G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    pano = G.capucha(k, T.lana("reino", dobladillo=.010, sarga=False, capas=[Q.polvo(T.rgb(.66, .61, .52), .22)]), esclavina=0, punta=-.012, abierta=.02, cabeza=-.016, hondo=.235, frente=-.098, dobla=5e-6, peso=.18, nombre="panuelo", pesa="cabeza", importa=1.5)
    m = pano.cerrada()
    pano.P = pano.P + normales(*m)[np.unique(pano.une, return_inverse=True)[1]] * (.008 * suave(1.50, 1.56, pano.P[:, 2]))[:, None]
    b = H.en_la_cara(k, 0, k.J["ojos"][2] - .128, .012)
    nudo = F.unir("nudo_del_panuelo", [F.secciones("nudo", [b + A(x, 0, 0) for x in (-.020, -.016, 0, .016, .020)], [A(0, 1, 0)] * 5, [A(0, 0, 1)] * 5, [(r, r) for r in (.003, .010, .012, .010, .003)], 8, pincel=T.lana("reino", dobladillo=0))]
                  + [F.cinta(f"punta{s}", [b + A(s * (.006 + .030 * q), -.004 - .010 * q, -.004 - .055 * q) for q in np.linspace(0, 1, 5)], A(0, -1, .2), np.linspace(.012, .024, 5), .003, T.lana("reino", dobladillo=0)) for s in (-1, 1)], pesa="cabeza", dobladillo=0, importa=.8, niveles=2)
    frente = G.canon_de_cabeza(k, T.lana("reino", dobladillo=.006, sarga=False), ((.0, .006), (.002, .0125), (.030, .0150), (.062, .0150), (.064, .008)), baja=.046, nombre="frente", niveles=4)          # el paño doblado sobre la frente: con la coronilla afeitada, sin él parecía calvo
    cesto = Q.canasto(k, pincel_carga=Q.mineral(veta=T.rgb(.66, .62, .56)), encima_de=[t, chaleco, obi])
    return entregar_todo([*abajo, camisa, t, chaleco, obi, munecas, *cuelga, frente, pano, nudo, *cesto, *Q.pico()], c)


def obrero(c):
    """El herrero de sables: chaqueta del reino con las mangas recogidas por el cordón blanco cruzado en la espalda, brazos al aire, delantal de cuero, pañuelo oscuro; mazo y tenazas con el hierro caliente."""
    k = medidas.de(c)
    abajo = _abajo(k, T.rgb(.52, .48, .40), T.rgb(.135, .135, .165), .26)
    camisa = G.esclavina(k, T.lana(HUESO, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")
    t = G.tunica(k, T.lana("reino", arruga=1.3, gasta=.26, dobladillo=.012, capas=[_pespunte()]), ruedo=.68, holgura=1.20, vuelo=1.34, manga=.54, puno=.235, brazo=.255, pliegues=(.08, .010), nombre="kimono", pesa="falda", cruza=.12, borra=("torso", "brazo")).cortar(.0125)
    H.caer(k, t, [abajo[0], camisa])
    H.sacar(t, .004)
    blanco = T.pano_doblado(T.rgb(.70, .67, .60), .012, .0010, "t")
    cruz = [G.tahali(k, t, blanco, h, z_cadera=1.17, x_cadera=.185, ancho=.032, grueso=.006, nombre=f"cordon_{h}") for h in "id"]
    delantal, tira = Q.delantal(k, Q.cuero_de_fragua(T.rgb(.37, .27, .17), T.rgb(.17, .12, .08)), sobre=[t, *cruz], ruedo=.50, ancho=.42)
    obi, aro, d = _obi(k, [_sin_mangas(t), delantal], T.pano_doblado(T.rgb(.17, .165, .185), .018, .0016, "s"), .030)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    pano = T.pano_doblado(T.rgb(.17, .165, .185), .018, .0016, "s")
    cuelga = [G.punta_de_cinto(campo, aro, d, pano, 5, .22, .046, nombre="punta_1", niveles=2), G.lazo(aro, d, pano, 0, .070, .056), G.bolsa(campo, aro, d, T.cuero(T.rgb(.30, .19, .11), dobladillo=.008), 90, clase=1)]
    vuelta = G.canon(k, T.lana("reino", dobladillo=0, sarga=False, relieve=1.4), ((.0, .002), (.015, .015), (.06, .021), (.12, .015), (.16, .019), (.20, .013), (.215, .003)), "antebrazo", sobre=t, nombre="vuelta_de_manga", importa=1.2)
    muneca = G.canon(k, T.lana(T.rgb(.17, .165, .185), dobladillo=.006), ((.62, .004), (.64, .008), (.94, .009), (.96, .005)), "antebrazo", nombre="munequeras")
    gorro = H._panuelo(k, T.lana(T.rgb(.17, .165, .185), dobladillo=.008, sarga=False, hebra=T.rgb(.17, .165, .185)), .118, .046, .022)
    return entregar_todo([*abajo, camisa, t, *cruz, delantal, tira, obi, vuelta, muneca, *cuelga, gorro, *Q.mazo(largo_=.56), *Q.tenazas(pieza=Q.al_rojo())], c)


def eboshi(k, pincel, alto=.200, nombre="eboshi"):
    """El gorro negro laqueado y alto de los letrados y la corte, volcado hacia atrás, con el cordón blanco bajo el mentón."""
    hueco, baja = .020, .050
    aro, c, nor = _aro_del_casco(k, hueco, baja, .12)
    f = ((1.0, 1.0, -.004, 0), (1.02, 1.02, .020, 0), (.96, 1.0, .060, .004), (.84, .98, .105, .014), (.66, .90, .150, .028), (.42, .72, .185, .042), (.16, .40, .198, .050), (.01, .02, .200, .054))
    P = np.array([np.stack([c[0] + (aro[:, 0] - c[0]) * x, c[1] + (aro[:, 1] - c[1]) * y + atras, (aro[:, 2] if z < .03 else c[2] + (aro[:, 2] - c[2]) * .4) + z * alto / .2], 1) for x, y, z, atras in f])
    p = G._malla("copa", P, pincel, [A(c[0], c[1] + q[3], c[2] + q[2] * alto / .2 - .03 * (q[2] > .19)) for q in f], libre=(True, False))
    return F.unir(nombre, [p], pesa="cabeza", dobladillo=.006, importa=1.7, niveles=4)


def cientifico(c):
    """El letrado: túnica larga del reino con guarda blanca y mangas anchas, doble cuello claro, faja oscura, el gorro negro alto; lee un rollo de papel y lleva otros a la espalda."""
    k = medidas.de(c)
    lana = T.lana(T.rgb(.56, .53, .46), dobladillo=0)
    calzon = G.con_fondo(k, G.calzas(k, lana, arriba=.88), lana)
    medias = G.calzado(k, T.bota_de_lienzo(T.rgb(.62, .60, .55), correa_=NOCHE, barro=.03), cana=.170, cuero=.010, punta=.012, nombre="medias")
    camisa = G.esclavina(k, T.lana(HUESO, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")
    t = G.tunica(k, T.lana("reino", gasta=.10, arruga=1.2, dobladillo=0, barro=.12, capas=[T.franja(-.01, .034, HUESO), T.solo_abajo(T.franja(.050, .056, HUESO))]), ruedo=.185, holgura=1.22, vuelo=1.62, manga=.90, puno=.340, brazo=.275, arruga_manga=1.02, pliegues=(.066, .015), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("torso", "brazo", "muslo")).cortar(.0135)
    H.caer(k, t, [calzon, camisa], dobla=1.2e-5, segundos=2.8)
    sin = G.SinMangas(t, .180)
    pano = T.pano_doblado(T.rgb(.17, .165, .20), .018, .0016, "s")
    obi, aro, d = _obi(k, [sin], pano, .040)
    campo = t.capa.copia().tela(*sin.cerrada())
    cuelga = [G.punta_de_cinto(campo, aro, d, pano, 5, .30, .052, nombre="punta_1", niveles=2), G.lazo(aro, d, pano, 0, .080, .062), Q.estuche(aro, d, 140, _laca(T.rgb(.30, .055, .040), 0, rug=.30)), *[H._con_clase(x, 1) for x in Q.libro_al_cinto(aro, d, 104, Q.tapa_labrada(T.rgb(.10, .13, .22)))]]
    papel = Q.escrito(T.rgb(.72, .68, .57), T.rgb(.08, .07, .07), .024, "columnas")
    rollos = Q.rollos_a_la_espalda(k, encima_de=[t])
    return entregar_todo([calzon, medias, camisa, t, *_solapas(t, T.lana(HUESO, dobladillo=0), .058), obi, *cuelga, *rollos, eboshi(k, T.cuero(T.rgb(.060, .056, .062), uso=.2, rug=.36, arruga=.6)), *Q.rollo(papel, T.madera(T.rgb(.20, .10, .07))), *Q.baston()], c)


GORRO = dict(persona=1, adornos=False)
ASPECTOS = {"soldado": dict(persona=1, maneras=("libre", "sable", "suelto"), pelo=False, adornos=False, prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto"), prendas=aldeano),
            "general": dict(persona=1, maneras=("libre", "sable", "suelto"), pelo=False, adornos=False, prendas=general),
            "rey": dict(persona=1, maneras=("libre", "sable", "suelto"), pelo=False, adornos=False, prendas=rey),
            "constructor": dict(persona=1, maneras=("tablon", "martillo", "suelto"), prendas=constructor),
            "minero": GORRO | dict(maneras=("hombro", "pico", "suelto"), pelo_hasta=(1.60, -.75), prendas=minero),
            "obrero": GORRO | dict(maneras=("tenazas", "martillo", "suelto"), pelo_hasta=(1.668, .10), prendas=obrero),
            "cientifico": GORRO | dict(maneras=("rollo", "suelto"), pelo_hasta=(1.668, .10), prendas=cientifico)}
