"""La ropa de los egipcios. El soldado, como en la lámina, el ícono y el dibujo del mapa de 1997: corona alta y chata del reino con su aro y su cobra de oro, camisa corta del reino con
el peto de escamas claras y las rayas rojas y negras, la panza al aire, cinto ancho de oro, falda del reino cruzada al sesgo, brazales de oro, descalzo, la espada curva (khopesh) y
el arco. De la época (Imperio Nuevo) salen las escamas de lino encolado, el cinto con cuentas y el arco de una pieza. El aldeano: faldellín de lino plisado, delantal, faja y collar
ancho del reino y sandalias de junco. El rey, como en su ícono: el nemes rayado con la cobra, la barba trenzada de oro y el collar; encima, la corona blanca. El general, como en el suyo: peluca
negra, diadema gruesa de oro con la cobra y dos plumas verdes; coraza de escamas doradas y piel de leopardo. Los oficios, de la figura vieja y las pinturas de Tebas. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import fundas as F
import griega
import guardarropa as G
import herramientas as Q
import medidas
import telas as T
from entrega import entregar_todo, normales
from medidas import suave, unidad

A = lambda *p: np.array(p, float)
Z = 1.030                                                                        # la cintura
LINO, NACAR = T.rgb(.665, .635, .555), T.rgb(.565, .55, .505)
ROJO, NEGRO, TURQUESA = T.rgb(.47, .10, .065), T.rgb(.095, .085, .085), T.rgb(.14, .42, .43)
ORO = T.rgb(.70, .49, .17)


# ---------------------------------------------------------------- con qué se pinta
def _peto(claro=NACAR, semilla=400):
    """La camisa de la lámina: del reino en el cuello, las mangas y el borde de abajo; escamas claras cruzadas sobre el pecho; y abajo de ellas, rayas rojas y negras."""
    tela = T.lana("reino", hilo=.0046, dobladillo=.010, sarga=False, arruga=.6, semilla=semilla)
    esc = T.escamas(claro, .036, .030, False, (), semilla + 4)

    def pintar(L):
        tela(L)
        campos = ("color", "rug", "metal", "reino", "h", "tinte")
        de_tela = {q: getattr(L, q).copy() for q in campos}
        for q in campos:
            setattr(L, q, getattr(L, q) * 0)
        esc(L)
        x, z = np.abs(L.p[..., 0]), L.p[..., 2]
        ade = L.p[..., 1] < 0
        # las escamas: bajan de los hombros, se juntan en el medio y se van para los costados
        abajo = 1.262 + .035 * suave(.0, .10, np.abs(x - .085)) - .030 * suave(.055, .0, x)
        cuello = np.hypot(L.p[..., 0], (L.p[..., 1] + .01) * .9) + np.abs(z - 1.475) * .55
        d = np.minimum(np.minimum(z - abajo, .158 - x), cuello - .118)
        m = suave(-.001, .001, d)
        for q in campos:
            v = getattr(L, q)
            k = m[..., None] if q == "color" else m
            setattr(L, q, de_tela[q] * (1 - k) + v * k)
        L.h += .0035 * m
        luz = T._luz(L, 1, semilla + 7)
        orilla = suave(.0065, .0050, np.abs(d))                                  # el vivo de oro que las separa de la tela
        L.h += .0020 * orilla
        L.poner(orilla, ORO * luz[..., None], .38, .40, 0)
        r = suave(.0, .002, -d - .006) * suave(1.176, 1.180, z) * suave(.112, .108, x) * suave(1.30, 1.29, z) * ade
        u = np.mod(L.p[..., 0] / .030 + .25, 1)
        L.poner(r, np.where((u < .5)[..., None], ROJO, NEGRO) * luz[..., None], .8, 0, 0)
        L.h += .0014 * r * np.sin(np.pi * np.mod(u * 2, 1))
        f = suave(.0045, .0030, np.abs(z - 1.176)) * suave(.118, .114, x) * ade
        L.poner(f, ORO * luz[..., None], .38, .40, 0)
        L.poner(suave(.012, .010, L.borde) * (x > .20), LINO * luz[..., None], .9, 0, 0)
    return pintar


def _cuentas_en_vueltas(colores, fila=.0155, cuenta=.0085, semilla=410):
    """El collar ancho: vueltas de cuentas alargadas, una de cada color, que siguen el borde."""
    def pintar(L):
        v = L.borde / fila
        i = np.floor(v).astype(int)
        f = v - i
        u = np.mod(L.borde_s / cuenta + .5 * (i % 2), 1)
        lomo = np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)) * np.sqrt(np.clip(1 - np.abs(2 * f - 1) ** 5, 0, 1))
        luz = T._luz(L, .6, semilla) * (.62 + .50 * lomo)
        L.h += .0030 * lomo
        for j in range(int(i.max()) + 1):
            col = colores[min(j, len(colores) - 1)]
            m = (i == j) * 1.0
            oro = col is ORO
            T._tono(L, m, col, luz, .34 if oro else .45, .42 if oro else 0)
        L.color *= (1 - .55 * suave(.10, .02, np.minimum(f, 1 - f)))[..., None]
    return pintar


def _oro_en_vueltas(n=5, tono=ORO, semilla=420):
    """Oro batido con lomos a la redonda: el cinto y los brazales de la lámina."""
    base = T.oro(tono, .25, .29, semilla)

    def pintar(L):
        base(L)
        s = np.abs(np.sin(np.pi * T._alto(L) * n))
        L.h += .0036 * s ** .6
        L.color *= (.55 + .55 * s ** .5)[..., None]
    return pintar


def _plisado(color, paso=.030, hondo=.0040, capas=(), barro=0.0, tinte=0.0, semilla=430):
    """Lino fino plisado: tablas que bajan de la cintura."""
    base = T.lana(color, hilo=.0044, dobladillo=.010, sarga=False, barro=barro, tinte=tinte, gasta=.12, capas=capas, semilla=semilla)

    def pintar(L):
        base(L)
        L.costura = L.costura * 0 + .2
        x = L.s / paso + .25 * np.sin(L.t * 9)
        f = np.mod(x, 1)
        L.h += hondo * f
        L.color *= (.74 + .34 * suave(0, .55, f))[..., None]
    return pintar


# ---------------------------------------------------------------- piezas
def corto(k, color="reino"):
    """Lo de abajo de la falda, del mismo color: al caer o en un paso largo no se ve un hueco. Ver ropa/zulu.py."""
    lienzo = T.lana(color, dobladillo=0, gasta=.1)
    p = G.calzas(k, lienzo, abajo=.735, arriba=.985, hueco=.006, ancho=1.04, arruga=1.0, peso=.5, dobla=5e-5, nombre="piernas", borra=())
    aro = k.anillo(A(0, 0, .865), (0, 0, 1), (0, -1, 0), 20, k.tri("cadera", "muslo"), .004)
    fondo = F.grilla("fondo", np.array([aro.mean(0) + (aro - aro.mean(0)) * f - [0, 0, .03 * (1 - f)] for f in (0, .5, 1)]), lienzo, True, (False, False), dobladillo=0)
    return F.unir("corto", [p, fondo], borra=(), importa=.5)


def corona(k, color="reino", metal=ORO, alto=.200, abre=1.17, hueco=.013, baja=.046, inclina=.13, nombre="corona"):
    """La corona alta y chata, que se abre hacia arriba. Tres prendas: la copa, el aro con el cordón, y la cobra de la frente con el remate de atrás (el del dibujo del mapa)."""
    tela = T.cuero(color, uso=.35, arruga=.3, rug=.55, semilla=440)
    p = G.casco(k, tela, [(x, y * alto) for x, y in ((1.0, 0), (1.01, .16), (1.055, .45), (abre, .80), (abre + .015, .90), (abre - .03, .97), (abre * .75, 1.0), (.35, 1.015), (0, 1.02))], hueco, baja, inclina, libre=False, nombre=nombre, grueso=.003, importa=1.9)
    q = p.P.reshape(16, 41, 3)[:, :-1]
    c = q[0].mean(0)

    def aro(z):
        """La vuelta de la copa a esa altura de su borde."""
        h = (q[:, :, 2] - q[0, :, 2])
        i = np.array([[np.interp(z, h[:, j], q[:, j, a]) for a in range(3)] for j in range(40)])
        return i, unidad((i - i.mean(0)) * [1, 1, 0])
    a, n = aro(.014)
    b, m = aro(.050)
    oro = T.oro(metal, .2)
    ban = F.unir(nombre + "_aro", [F.cinta("aro", a, n, .027, .0050, oro, True, .4), F.cinta("cordon", b, m, .008, .0040, oro, True, .5)], pesa="cabeza", dobladillo=0, importa=1.5, niveles=4)
    # la cobra: sube pegada a la copa, saca el pecho y mira al frente
    f, g = (aro(.030)[0][20], aro(.085)[0][20])
    e = unidad(g - f)
    s = [(-.012, .004, .006, .005), (.010, .008, .008, .006), (.026, .016, .017, .006), (.044, .022, .021, .006), (.058, .024, .014, .007), (.066, .030, .010, .008), (.070, .040, .008, .006), (.068, .048, .003, .003)]
    cobra = F.secciones("cobra", [f + e * z + A(0, -y, 0) for z, y, _, _ in s], [A(1, 0, 0)] * 8, [A(0, 1, 0)] * 8, [(w, h) for _, _, w, h in s], 8, pincel=oro)
    t = aro(.070)
    atras = F.cinta("atras", np.array([aro(z)[0][0] for z in (.03, .07, .11, alto * .90)]), A(0, 1, 0), .012, .004, oro)
    top = q[-1, 0] + A(0, .045, .004)
    bola = F.secciones("bola", [top + [0, 0, z] for z in (-.006, .002, .010, .018, .022)], [A(1, 0, 0)] * 5, [A(0, 1, 0)] * 5, [(r, r) for r in (.007, .010, .012, .008, .001)], 8, pincel=oro)
    return [p, ban, F.unir(nombre + "_cobra", [cobra, atras, bola], pesa="cabeza", dobladillo=0, importa=1.3, niveles=4)]


def recortar(p, z):
    """Corta derecho, a la altura z del molde, una prenda ya caída: la camisa que no llega a la cintura (G.tunica no se puede cortar más arriba que ella)."""
    t0, tri = p.st[:, 1].copy(), p.tri[(p.st[p.tri, 1] > z + 1e-6).any(1)]
    abajo = np.zeros(len(t0), bool)
    abajo[tri] = True
    abajo &= t0 <= z + 1e-6
    ar = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    ar = np.concatenate([ar, ar[:, ::-1]])
    ar = ar[abajo[ar[:, 0]] & (t0[ar[:, 1]] > z + 1e-6)]
    empina = (t0[ar[:, 1]] - t0[ar[:, 0]]) / np.linalg.norm(p.st[ar[:, 1]] - p.st[ar[:, 0]], axis=1)
    ar = ar[np.argsort(empina)]                                                  # queda la más derecha de cada punto
    va = np.full(len(t0), -1)
    va[ar[:, 0]] = ar[:, 1]
    P, st = p.P.copy(), p.st.copy()
    i = np.nonzero(abajo)[0]
    f = ((z - t0[i]) / (t0[va[i]] - t0[i]))[:, None]
    P[i], st[i] = p.P[i] * (1 - f) + p.P[va[i]] * f, p.st[i] * (1 - f) + p.st[va[i]] * f
    _u, pri, inv = np.unique(p.une[i], return_index=True, return_inverse=True)
    P[i] = P[i[pri]][inv.reshape(-1)]                                            # en la costura, los dos paños al mismo lugar
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    _k, donde, veces = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True)
    e = e[donde[veces == 1]]
    quedan = np.unique(tri)
    n = np.full(len(t0), -1)
    n[quedan] = np.arange(len(quedan))
    vive = lambda q: q[(n[q] >= 0).all(1) & ~abajo[q].all(1)] if len(q) else q
    p.libre, p.costura = n[np.concatenate([vive(p.libre), e[abajo[e].all(1)]])], n[vive(p.costura)]
    rep = np.full(len(t0), -1)
    for v in quedan[::-1]:
        rep[p.une[v]] = n[v]
    p.une = rep[p.une[quedan]]
    p.P, p.st, p.isla, p.tri = P[quedan], st[quedan], p.isla[quedan], n[tri]
    return p


def khopesh(pincel_hoja, pincel_mango, pincel_virola, escala=1.0, nombre="khopesh", **mas):
    """La espada curva: mango de madera, un tramo derecho y la media luna, con el filo por afuera (+X)."""
    o, x, y = G._origen("espada"), A(1, 0, 0), A(0, 1, 0)
    g = np.array([(0, .055), (0, .10), (.002, .165), (.036, .215), (.094, .275), (.138, .355), (.146, .445), (.112, .530), (.046, .592), (-.014, .612)]) * [escala, escala]
    w = np.array([.022, .023, .027, .042, .060, .072, .072, .058, .034, .002]) / 2
    P = o + np.stack([g[:, 0], 0 * g[:, 0], g[:, 1]], 1)
    d = unidad(np.gradient(P, axis=0))
    ps = [F.secciones("hoja", P, [unidad(np.cross(y, q)) for q in d], [y] * 10, [(a, a * .16 + .0014) for a in w], 10, 1.4, pincel_hoja)]
    pt = lambda *z: [o + [0, 0, q] for q in z]
    ps.append(F.secciones("mango", pt(-.095, -.05, 0, .04, .060), [x] * 5, [y] * 5, [(.0145, .0125), (.0130, .0110), (.0150, .0120), (.0135, .0112), (.0125, .0105)], 10, 2.2, pincel_mango))
    ps.append(F.secciones("virola", pt(.050, .052, .070, .072), [x] * 4, [y] * 4, [(.0135, .0115), (.0165, .0135), (.0160, .0130), (.0110, .0060)], 10, 2.2, pincel_virola))
    ps.append(F.secciones("pomo", pt(-.112, -.108, -.095, -.090), [x] * 4, [y] * 4, [(.010, .008), (.0195, .0160), (.0190, .0155), (.013, .011)], 10, 2.2, pincel_virola))
    return F.unir(nombre, ps, **{"pesa": "espada", "dobladillo": 0, "importa": 1.7} | mas)


def collar_ancho(k, colores, alto=.105, cuello=.31, vuelo=.64, encima_de=(), nombre="collar_ancho", **mas):
    """El collar de cuentas en vueltas (usej), apoyado 8 mm afuera: si no, al mover el brazo asoma la piel."""
    p = G.esclavina(k, _cuentas_en_vueltas(colores), alto=alto, cuello=cuello, vuelo=vuelo, encima_de=encima_de, nombre=nombre, **{"grueso": .006, "importa": 1.3} | mas)
    p.P = p.P + normales(p.P, p.une[p.tri], len(p.P))[p.une] * .008
    return p


def _tiro():
    return [G.arco(T.madera(T.rgb(.47, .30, .15)), T.lana(T.CREMA, dobladillo=0), alto=.62, curva=.150, recurvo=.035), G.flecha(T.madera(T.rgb(.66, .52, .34)))]


# ---------------------------------------------------------------- los dos aspectos
def soldado(c):
    k = medidas.de(c)
    abajo = corto(k)
    # cruzada adelante: de su izquierda cae larga, y a la derecha sube al sesgo
    falda = G.falda(k, _plisado("reino", .036, .0045, [T.franja(-.01, .014, ORO)], barro=.0), arriba=Z, ruedo=.560, vuelo=1.32, holgura=1.22, abre=196, encima_de=[abajo], nombre="falda", infla=.05, pesa="faldellin", cruza=.17, peso=.45, dobla=1.5e-5,
                    corte=lambda u: .13 * float(suave(.30, .0, u)) + .20 * float(suave(.62, 1.0, u)))
    camisa = G.tunica(k, _peto(), ruedo=.95, holgura=1.07, vuelo=1.0, manga=.34, puno=.185, brazo=.215, arruga_manga=1.02, escote=(.088, .055, .012), pliegues=(.2, .0), nombre="camisa", pesa="ropa", grueso=.005).cortar(.0125)
    camisa.caer(k, dobla=4e-5, segundos=1.5, separa=.008)
    recortar(camisa, 1.130)
    cinto, aro, d = G.faja(k, _oro_en_vueltas(4), Z - .036, Z + .040, 1, .001, 0, .011, sobre=[abajo, falda], nombre="cinto", importa=1.4)
    campo = falda.capa.copia().tela(*falda.cerrada())
    brazales = G.canon(k, _oro_en_vueltas(6, semilla=424), ((.44, .003), (.445, .010), (.55, .009), (.75, .0085), (.94, .009), (.985, .012), (.99, .004)), "antebrazo", nombre="brazales", importa=1.6)
    lienzo = T.pano_doblado(LINO, .018, .0014, "s")
    algunos = [collar_ancho(k, [ORO, TURQUESA, ROJO, ORO], alto=.105, cuello=.27, vuelo=.64, encima_de=[camisa], clase=1),
               G.colgante(k, _plisado(LINO, .022, .003, [T.franja(-.01, .012, ORO)]), 180, .095, Z, .34, .130, encima_de=[abajo, falda], nombre="pano", cruza=.17, clase=2),
               G.aros(k, T.oro(ORO), "pierna", .91, 2, .0058, nombre="tobilleras", clase=3, niveles=2), G.aros(k, T.oro(ORO), "brazo", .74, 2, .0058, nombre="aros", clase=3, niveles=2)]
    arma = khopesh(T.oro(T.rgb(.76, .70, .58), .15, .24, 446, .60), T.corteza(T.rgb(.30, .17, .10)), T.oro(ORO))
    return entregar_todo([abajo, falda, algunos[1], camisa, cinto, algunos[0], brazales] + algunos[2:] + corona(k) + [arma] + _tiro(), c, (5600, 1500, 420))


def aldeano(c):
    k = medidas.de(c)
    abajo = corto(k, LINO)
    falda = G.falda(k, _plisado(LINO, .034, .0045, [T.franja(.006, .040, "reino"), T.franja(.048, .053, ROJO)], barro=.35, tinte=.6), arriba=Z, ruedo=.585, vuelo=1.36, holgura=1.12, encima_de=[abajo], nombre="falda", infla=.05, pesa="faldellin", cruza=.17, peso=.4, dobla=1.5e-5)
    falda.P = falda.P + normales(falda.P, falda.une[falda.tri], len(falda.P))[falda.une] * .010 * suave(Z - .03, Z - .10, falda.P[:, 2])[:, None]      # rozaba el muslo, y al moverse se le abría un agujero
    delantal = G.colgante(k, T.lana("reino", dobladillo=.010, barro=.25, capas=[T.franja(.014, .024, T.CREMA)]), 180, .150, Z, .40, .205, encima_de=[abajo, falda], nombre="delantal", cruza=.17, pesa="faldellin", importa=1.2)
    delantal.P = delantal.P + normales(delantal.P, delantal.une[delantal.tri], len(delantal.P))[delantal.une] * .007 * suave(Z - .03, Z - .10, delantal.P[:, 2])[:, None]
    tela = T.pano_doblado("reino", .019, .0018, "s")
    faja, aro, d = G.faja(k, tela, Z - .036, Z + .036, 4, .007, .8, .009, sobre=[abajo, falda, delantal])
    campo = falda.capa.copia().tela(*falda.cerrada()).tela(*delantal.cerrada())
    collar = collar_ancho(k, ["reino", T.CREMA, "reino", TURQUESA], alto=.115, cuello=.29, vuelo=.62)
    sandalias = G.sandalias(k, T.paja(T.rgb(.62, .52, .31), aro=.012), T.paja(T.rgb(.58, .48, .28), aro=.014))
    # el pañuelo atado: tapa la cabeza rapada y también la peluca, que levanta unos 14 mm; una vincha a esa distancia flotaba en los rapados
    algunos = [G.casco(k, T.pano_doblado("reino", .030, .0026, "s"), ((1.0, -.004), (1.03, .012), (1.04, .040), (.96, .078), (.70, .104), (.35, .114), (0, .116)), .0125, .050, .16, nombre="panuelo", clase=1, dobladillo=.010, importa=1.0),
               G.bolsa(campo, aro, d, T.cuero(T.rgb(.42, .28, .16), dobladillo=.008), 240, clase=2), G.aros(k, T.oro(T.rgb(.55, .35, .17)), "brazo", .72, 2, .0056, nombre="aros", clase=3, niveles=2),
               G.punta_de_cinto(campo, aro, d, tela, 95, .30, .050, nombre="punta", clase=3)]
    return entregar_todo([abajo, falda, delantal, faja, collar, sandalias] + algunos + [G.garrote(T.corteza(T.rgb(.40, .27, .16)))] + _tiro(), c, (4900, 1340, 350))


# ================================================================ el rey, el general y los tocados de tela
BLANCO, ORO_REY, NEGRA = T.rgb(.69, .665, .60), T.rgb(.76, .55, .20), T.rgb(.060, .050, .048)
LARGA = dict(pesa="falda", falda=(.585, .500, (.38, .12)), cruza=.12)


def _rayas(a, b, paso=.034, parte=.5, eje="t", semilla=450):
    """El lienzo rayado del nemes, plisado: a, el color ancho; b, el otro. eje: "t", a la redonda; "s", de la frente a la nuca. El oro va a medias de metal."""
    def pintar(L):
        v = getattr(L, eje) / paso + 100
        f = np.mod(v, 1)
        lomo = np.where(f < parte, np.sin(np.pi * f / parte), .8 * np.sin(np.pi * (f - parte) / (1 - parte)))
        luz = T._luz(L, .8, semilla) * (.66 + .42 * lomo)
        L.h += .0032 * lomo
        m = suave(parte + .03, parte - .03, f) * suave(0, .04, f)
        for col, q in ((b, 1 - m), (a, m)):
            oro = col is ORO_REY
            T._tono(L, q, col, luz, .36 if oro else .85, .38 if oro else 0)
    return pintar


def _trencitas(color=NEGRA, ancho=.0125, semilla=456):
    """La peluca: trenzas finas, una al lado de la otra, con las puntas atadas."""
    def pintar(L):
        u = L.s / ancho + .10 * np.sin(L.t * 40)
        f = 2 * np.mod(u, 1) - 1
        nudo = .5 + .5 * np.sin(2 * np.pi * (L.t / .016 + .5 * np.mod(np.floor(u), 2)))
        lomo = np.sqrt(np.clip(1 - f * f, 0, 1)) * (.72 + .28 * nudo)
        L.h += .0034 * lomo
        a = L.ruido(30, 3, semilla)
        T._tono(L, 1 + 0 * lomo, color, np.clip(.35 + 1.25 * lomo, .2, 1.6) * (.8 + .4 * a), .52)
        T._tono(L, suave(.026, .023, L.borde), ORO, .5 + .6 * lomo, .4, .4)
    return pintar


def _pluma(color, semilla=460):
    """Una pluma de avestruz parada: el raquis de oro y las barbas."""
    def pintar(L):
        x, y = 2 * T._alto(L, 0) - 1, T._alto(L)
        a, b = L.ruido(200, 2, semilla, (.3, 1)), L.ruido(26, 3, semilla + 2)
        L.h += .0020 * (a - .5)
        T._tono(L, 1 + 0 * x, color, np.clip(.55 + .7 * a + .5 * (b - .5) + .25 * y, .25, 1.5), .8)
        r = suave(.10, .06, np.abs(np.mod(x * 2 + 1, 1) - .5))
        T._tono(L, r * .9, ORO, 1 + 0 * x, .4, .4)
        T._tono(L, suave(.93, .96, y), ORO, 1 + 0 * x, .4, .4)
    return pintar


def _leopardo(semilla=464, celda=.046, fondo=T.rgb(.70, .49, .23), mancha=T.rgb(.12, .075, .05), orla=0):
    """Piel de leopardo: pelo corto y rosetas, cada una un anillo cortado con el centro más tostado. orla: el ancho del ribete de lana del reino, con su filete de oro."""
    base = T.pelaje(fondo, .026, capas=[T.franja(-.01, .012, T.rgb(.62, .54, .40))], semilla=semilla)
    azar = lambda i, j, k: np.mod(np.sin(i * 12.9898 + j * 78.233 + k * 37.719 + semilla) * 43758.5453, 1)

    def pintar(L):
        base(L)
        n = .006 * (L.ruido(70, 2, semilla + 3) - .5)
        u, v = L.s / celda + 50, L.t / celda + 50
        anillo, centro = np.zeros_like(L.s), np.zeros_like(L.s)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                i, j = np.floor(u) + di, np.floor(v) + dj
                x, y = (u - i - .25 - .5 * azar(i, j, 1)) * celda, (v - j - .25 - .5 * azar(i, j, 2)) * celda
                d, a = np.hypot(x, y) + n, np.arctan2(y, x)
                gajo = suave(-.75, -.45, np.cos(3 * a + 6.3 * azar(i, j, 3)))
                anillo = np.maximum(anillo, suave(.0050, .0032, np.abs(d - .0125)) * gajo)
                centro = np.maximum(centro, suave(.012, .009, d))
        L.color = L.color * (1 - .30 * centro)[..., None]
        L.poner(anillo * suave(.010, .014, L.borde), mancha, .9, 0, 0)
        if orla:
            luz = T._luz(L, 1, semilla + 9)
            T.franja(-.01, orla, "reino")(L, luz)
            T.franja(orla, orla + .010, ORO, .35)(L, luz)
    return pintar


def _aro_de_la_copa(p, z):
    """La vuelta de una copa de G.casco a esa altura desde su borde: puntos, y hacia dónde es afuera."""
    q = p.P.reshape(16, 41, 3)[:, :-1]
    h = q[:, :, 2] - q[0, :, 2]
    i = np.array([[np.interp(z, h[:, j], q[:, j, a]) for a in range(3)] for j in range(40)])
    return i, unidad((i - i.mean(0)) * [1, 1, 0])


def cobra(f, e, oro, escala=1.0, nombre="cobra"):
    """La cobra de la frente (uraeus): sube pegada a la tela, abre el pecho y mira al frente. f, dónde nace; e, para dónde sube."""
    s = [(-.012, .004, .006, .005), (.010, .008, .008, .006), (.026, .016, .017, .006), (.044, .022, .021, .006), (.058, .024, .014, .007), (.066, .030, .010, .008), (.070, .040, .008, .006), (.068, .048, .003, .003)]
    return F.secciones(nombre, [f + (e * z + A(0, -y, 0)) * escala for z, y, _, _ in s], [A(1, 0, 0)] * 8, [A(0, 1, 0)] * 8, [(w * escala, h * escala) for _, _, w, h in s], 8, pincel=oro)


def tocado(k, pincel_copa, pincel_velo, atras=.25, delante=.0, abre=62, afuera=.28, hueco=.016, baja=.046, inclina=.13, encima_de=(), separa=.010, banda=None, ancho_banda=.024, nombre="tocado", lejos=0., **mas):
    """Los tocados egipcios de tela: la copa y el velo que cae de sien a sien por detrás de las orejas. Con `delante`, las dos puntas largas que bajan al pecho: el nemes. Sin él, el jat de los que
    trabajan; con _trencitas, una peluca. abre: a cuántos grados del medio de la cara empieza. banda: con qué se pinta la de la frente.
    lejos: desde cuánto más afuera se apoyan las puntas en el pecho; si no, pueden quedar debajo del collar. Devuelve la copa, el velo y, si va, la banda."""
    copa = G.casco(k, pincel_copa, ((1.0, 0), (1.035, .020), (1.03, .052), (.92, .086), (.64, .108), (.31, .117), (0, .119)), hueco, baja, inclina, nombre=nombre, **{"importa": 1.3} | mas)
    o, campo = k.J["ojos"], G._con(k, encima_de)
    n, m = 57, 20
    aro = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, -inclina, 1), (0, -1, 0), 72, k.tri("cabeza"), hueco + .003)
    g = np.linspace(-(180 - abre), 180 - abre, n)                                  # 0 atrás; crece por su derecha
    th = np.radians(g)
    j = (th / (2 * np.pi) * 72) % 72
    p = np.stack([np.interp(j, np.arange(73), np.r_[aro[:, i], aro[0, i]]) for i in range(3)], 1) + A(0, 0, .012)
    c = aro.mean(0)
    af = unidad((p - c) * [1, 1, 0])
    largo_ = atras * (1 - .22 * suave(35, 75, np.abs(g)))
    P = [p.copy()]
    for i in range(1, m):
        q = i / m
        d = af * (afuera * (1 - q) ** 1.5 + .06) + A(0, 0, -1)
        p = p + unidad(d) * (largo_ / (m - 1))[:, None]
        for _ in range(4):
            r, gr = campo.en(p)
            p = p + gr * np.clip(separa - r, 0, .012)[:, None]
        p[1:-1] = p[1:-1] * .6 + (p[:-2] + p[2:]) * .2
        P.append(p.copy())
    P = np.array(P)
    for _ in range(3):
        P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
    for _ in range(3):
        r, gr = campo.en(P.reshape(-1, 3))
        P = P + (gr * np.clip(separa - r, 0, .02)[:, None]).reshape(P.shape)
    velo = G._malla(nombre + "_velo", P[::-1], pincel_velo, [A(c[0], c[1], z) for z in P[::-1, :, 2].mean(1)], False, **{"pesa": "capucha", "suaviza": 3, "dobladillo": .010, "importa": 1.3} | mas)
    r = [velo, copa]
    if delante:                                                                    # las dos puntas del nemes: de atrás de la oreja, por delante del hombro, al pecho
        ps = []
        for s in (-1, 1):
            q, af = Q._sobre_la_ropa(campo, [(s * .088, c[1] + .016, c[2] - .040), (s * .108, c[1] - .004, 1.55), (s * .108, -.055 - lejos, 1.47), (s * .092, -.13 - lejos, 1.40), (s * .080, -.17, 1.66 - delante)], 22, separa + .004)
            w = np.linspace(0, 1, len(q))
            q = q - A(s * .012, 0, 0) * suave(.45, .2, w)[:, None]                 # arriba nacen debajo del velo y de plano contra él: si no, el borde de atrás lo atraviesa a la altura de la oreja
            af = unidad(af * suave(.15, .5, w)[:, None] + A(s, -.25, 0) * suave(.5, .15, w)[:, None])
            ps.append(F.cinta(f"punta{s}", q, af, np.interp(w, (0, .3, 1), (.050, .068, .082)), .0065, pincel_velo, bombeo=.15))
        r.append(F.unir(nombre + "_puntas", ps, **{"pesa": "capucha", "suaviza": 3, "dobladillo": 0, "importa": 1.4} | mas))
    if banda:
        a, d = _aro_de_la_copa(copa, .012)
        r.append(F.cinta(nombre + "_banda", a, d, ancho_banda, .0055, banda, True, .4, pesa="cabeza", importa=1.2, niveles=4))
    return r


def _brazales(k, **mas):
    return G.canon(k, _oro_en_vueltas(6, semilla=424), ((.44, .003), (.445, .010), (.55, .009), (.75, .0085), (.94, .009), (.985, .012), (.99, .004)), "antebrazo", nombre="brazales", **{"importa": 1.4} | mas)


def _mas_afuera(p, cuanto, z=None):
    """Aparta una prenda ya caída lo que rozaría al moverse; con z, sólo por debajo de esa altura."""
    p.P = p.P + normales(p.P, p.une[p.tri], len(p.P))[p.une] * (cuanto * (suave(z, z - .07, p.P[:, 2]) if z else np.ones(len(p.P))))[:, None]
    return p


def _ruedo_parejo(p, hasta=.10):
    """El ruedo de una capa ya caída, sin las muescas que deja al plegarse: se corta por encima de ellas, siguiendo la vuelta; hasta: lo más que se le saca."""
    e = np.sort(np.concatenate([p.une[p.tri[:, q]] for q in ([0, 1], [1, 2], [2, 0])]), 1)
    e, veces = np.unique(e, axis=0, return_counts=True)
    b = np.unique(e[veces == 1])
    a = np.arctan2(p.P[:, 0], p.P[:, 1] - .02)
    b = b[(p.st[b, 1] < p.st[:, 1].min() + .02) & (np.abs(a[b]) < 2.6)]
    rr = np.linspace(a[b].min(), a[b].max(), 41)
    alto = np.array([p.P[b[np.abs(a[b] - q) < .14], 2].max(initial=0) for q in rr])                    # lo más alto del ruedo, alrededor de cada ángulo
    bajo = float(np.median(p.P[b, 2]))
    alto = np.convolve(np.pad(alto, 6, "edge"), np.hanning(15)[1:-1] / np.hanning(15).sum(), "valid")
    print("PERSONAS ruedo: mediana %.3f, de %.3f a %.3f; corte de %.3f a %.3f" % (bajo, p.P[b, 2].min(), p.P[b, 2].max(), alto.min(), alto.max()))
    G.recortar(p, p.P[:, 2] - np.interp(a, rr, np.clip(alto, 0, bajo + hasta)) - .002)
    return p


def _con_vuelo(prendas, nombre):
    """La capa larga va con la falda, como la de los persas, y sólo en parte con sus huesos: así el ruedo se mueve parejo. Colgada de los suyos (pesa="capa"), lo que toca a la pierna se iba con ella y el
    ruedo quedaba con picos."""
    import esqueleto as E
    H = {n: i for i, n in enumerate(E.HUESOS)}
    q = next(q for q in prendas if q.nombre == nombre)
    v = .30 * suave(.50, .30, q.malla["V"][:, 2])
    q.malla["W"] *= (1 - v)[:, None]
    q.malla["W"][:, H["capa_baja"]] += v
    q.junta = (.30, .70, .080, 14)                                  # al costado, el peso pasa del brazo al cuerpo de a poco: de golpe, un pedazo se daba vuelta y salía por la espalda como una mancha
    return prendas


def cayado(oro, banda, abajo=.86, alto=.80, radio=.0135):
    """El cetro del rey (heka), de su altura: el palo de oro con vueltas del reino, y en prenda aparte el gancho."""
    o, x, y = G._origen("espada"), A(1, 0, 0), A(0, 1, 0)
    zs = np.linspace(-abajo, alto, 7)
    una = lambda n, ps, **mas: F.unir(n, ps, **{"pesa": "espada", "dobladillo": 0, "niveles": 4, "importa": 1.1} | mas)
    t = np.linspace(0, 1, 13)
    a = np.pi * (1 - 1.22 * t)
    r = .082
    g = np.concatenate([[[0, 0, alto - .03]], np.stack([r + r * np.cos(a), 0 * a, alto + .05 + r * 1.15 * np.sin(a)], 1)])
    vueltas = [F.secciones(f"vuelta{i}", [o + A(0, 0, z + q) for q in (-.026, -.024, .024, .026)], [x] * 4, [y] * 4, [(radio * u,) * 2 for u in (.9, 1.35, 1.35, .9)], 10, pincel=banda) for i, z in enumerate((-.72, -.50, -.28, .26, .48, .70))]
    return [una("cayado", [F.secciones("palo", [o + A(0, 0, z) for z in zs], [x] * 7, [y] * 7, [(radio, radio)] * 7, 8, pincel=oro)], importa=.9),
            una("cayado_gancho", [F.tubo("gancho", o + g, radio * np.interp(np.arange(14), (0, 2, 12, 13), (1.0, 1.35, 1.15, 1.6)), 8, oro, False, (0, 1, 0))], importa=1.4), una("cayado_vueltas", vueltas, importa=.7, niveles=2)]


def _barba_trenzada(vueltas=9):
    """La barba postiza: anillos gruesos de oro y, entre ellos, otros finos de lapislázuli, que la despegan del collar."""
    oro = _oro_en_vueltas(vueltas, ORO_REY)

    def pintar(L):
        oro(L)
        t = T._alto(L) * vueltas
        T._tono(L, suave(.24, .16, np.abs(t - np.round(t))), T.rgb(.05, .11, .36), np.clip(.4 + .8 * L.ao, .3, 1.2), .40)
    return pintar


def rey(c):
    """Nemes de oro y del reino con la cobra y la corona blanca, barba de oro, collar ancho, falda blanca plisada hasta los tobillos con el paño real, manto del reino con orla de oro; el cayado de oro."""
    k = medidas.de(c)
    oro = T.oro(ORO_REY, .2, .26)
    abajo = corto(k, BLANCO)
    falda = G.falda(k, _plisado(BLANCO, .032, .0045, [T.franja(-.01, .016, ORO)]), arriba=Z, ruedo=.25, vuelo=1.55, holgura=1.16, encima_de=[abajo], nombre="falda", infla=.05, peso=.35, dobla=1.2e-5, **LARGA)
    _mas_afuera(falda, .012, Z - .03)
    pano = G.colgante(k, T.lana("reino", dobladillo=.0, sarga=False, gasta=.05, capas=[T.franja(-.01, .018, ORO, .35), T.franja(.030, .036, ORO, .35)]), 180, .125, Z, .54, .215, encima_de=[abajo, falda], nombre="pano_real", importa=1.3, **LARGA)
    _mas_afuera(pano, .007, Z - .03)
    cinto, aro, d = G.faja(k, _oro_en_vueltas(4, ORO_REY), Z - .036, Z + .040, 1, .001, 0, .011, sobre=[abajo, falda, pano], nombre="cinto", importa=1.2)
    manto = griega.capa_de_jefe(k, T.lana("reino", dobladillo=0, gasta=.05, sarga=False, relieve=.6, capas=[T.franja(-.01, .034, ORO_REY, .35), T.franja(.044, .051, ORO_REY, .35)]), 1.32, .70, 1.40, encima_de=[cinto, falda], atras=.34, nombre="manto", peso=.34, dobla=9e-6, aparta=.050, **(LARGA | dict(pesa="falda")))
    _ruedo_parejo(manto)
    collar = collar_ancho(k, [ORO, TURQUESA, ORO, "reino", ORO, ROJO, ORO, TURQUESA, ORO], alto=.150, cuello=.28, vuelo=.72, encima_de=[manto], sube=.022)
    copa_y_velo = tocado(k, _rayas(ORO_REY, "reino", .034, .68, "s"), _rayas(ORO_REY, "reino", .032, .68), .27, .36, 60, .34, encima_de=[manto, collar], banda=oro, nombre="nemes", lejos=.03)
    velo, copa, puntas, banda = copa_y_velo                                    # se entregan las puntas antes que el velo: armar.py le saca a cada prenda lo que tapan las de después, y le hacía un agujero en la sien
    b, _n = _aro_de_la_copa(copa_y_velo[1], .020)
    a, _n = _aro_de_la_copa(copa_y_velo[1], .075)
    uraeus = F.unir("uraeus", [cobra(b[20], unidad(a[20] - b[20]), T.oro(T.rgb(.82, .60, .22), .2, .24), 1.25)], pesa="cabeza", dobladillo=0, importa=1.2, niveles=4)

    # la doble corona: la copa del reino con su respaldo alto, y adentro la blanca del Alto Egipto
    roja = G.casco(k, T.lana("reino", dobladillo=0, sarga=False, relieve=.3, gasta=0, rug=.6, semilla=470), ((.93, .050), (.965, .070), (1.00, .110), (1.075, .150), (1.075, .156), (.98, .158), (.5, .152), (0, .150)), .017, .046, .13, libre=False, nombre="corona_roja", importa=1.5, niveles=4)
    blanca = G.casco(k, T.lana(BLANCO * 1.04, dobladillo=0, sarga=False, relieve=.3, gasta=0, rug=.7, semilla=472), ((.74, .140), (.80, .175), (.76, .220), (.60, .262), (.45, .288), (.39, .300), (.42, .316), (.34, .331), (0, .337)), .017, .046, .13, libre=False, nombre="corona_blanca", importa=1.5, niveles=4)
    e, n = _aro_de_la_copa(roja, .085)
    filo = F.cinta("filo", e + n * .001, n, .013, .0045, oro, True, .4)
    t = e[0] - A(0, .006, 0)
    respaldo = F.secciones("respaldo", [t + A(0, y, z) for z, y in ((-.02, -.010), (.02, -.002), (.08, .010), (.150, .026), (.156, .027))], [A(1, 0, 0)] * 5, [A(0, 1, 0)] * 5, [(.048, .004), (.046, .0065), (.036, .006), (.026, .005), (.020, .001)], 12, 3.0, T.lana("reino", dobladillo=0, sarga=False, relieve=.3, gasta=0, rug=.6, semilla=474))
    corona_ = [roja, blanca, F.unir("corona_filo", [filo, respaldo], pesa="cabeza", dobladillo=0, importa=1.3, niveles=4)]
    # la barba postiza: del mentón, trenzada, con la punta para adelante
    V, o = k.V[np.unique(k.tri("cabeza"))], k.J["ojos"]
    m = V[(np.abs(V[:, 2] - o[2] + .112) < .010) & (np.abs(V[:, 0]) < .014)]
    q = m[m[:, 1].argmin()] * [0, 1, 1] + A(0, .007, -.002)
    perfil = ((-.004, 0, .006), (0, .003, .0190), (.03, .013, .0195), (.07, .024, .0215), (.105, .037, .0225), (.128, .054, .0170), (.131, .057, .003))      # cuánto baja, cuánto se adelanta y su radio
    barba = F.secciones("barba", [q + A(0, -y, -z) for z, y, _ in perfil], [A(1, 0, 0)] * 7, [A(0, 1, 0)] * 7, [(r, r * .85) for _, _, r in perfil], 12, 2.4, _barba_trenzada(), pesa="cabeza", importa=1.8, niveles=4)
    aros = G.aros(k, oro, "brazo", .70, 2, .0065, nombre="aros", niveles=2)
    sandalias = G.sandalias(k, T.oro(ORO, .2, .32), T.oro(ORO * .8, .2, .4))
    return _con_vuelo(entregar_todo([abajo, falda, pano, cinto, aros, _brazales(k), sandalias, manto, collar, puntas, velo, copa, banda, uraeus, barba, *corona_, *cayado(oro, T.lana("reino", dobladillo=0, sarga=False)), *_tiro()], c, (6000, 1650, 470)), "manto")


def _coraza_de_escamas(semilla=480):
    """La coraza del jefe: escamas doradas en todo el tronco, con el cuello, las mangas y los vivos del reino."""
    tela = T.lana("reino", hilo=.0046, dobladillo=.010, sarga=False, arruga=.4, semilla=semilla)
    esc = T.escamas(T.rgb(.78, .57, .22), .036, .030, True, (), semilla + 4)

    def pintar(L):
        tela(L)
        campos = ("color", "rug", "metal", "reino", "h", "tinte")
        t = {q: getattr(L, q).copy() for q in campos}
        for q in campos:
            setattr(L, q, getattr(L, q) * 0)
        esc(L)
        L.metal *= .5
        x, z = np.abs(L.p[..., 0]), L.p[..., 2]
        cuello = np.hypot(L.p[..., 0], (L.p[..., 1] + .01) * .9) + np.abs(z - 1.475) * .55
        d = np.minimum(.168 - x, cuello - .112)
        m = suave(-.001, .001, d)
        for q in campos:
            v, w = getattr(L, q), m[..., None] if q == "color" else m
            setattr(L, q, t[q] * (1 - w) + v * w)
        orilla = suave(.0070, .0055, np.abs(d))
        L.h += .0035 * m + .0020 * orilla
        L.poner(orilla, ORO * T._luz(L, 1, semilla + 7)[..., None], .38, .40, 0)
    return pintar


def general(c):
    """Peluca negra, diadema gruesa de oro con la cobra y dos plumas verdes, como en su ícono; coraza de escamas doradas, piel de leopardo a la espalda, falda del reino, y la khopesh dorada."""
    k = medidas.de(c)
    oro = T.oro(ORO, .2, .28)
    abajo = corto(k)
    falda = G.falda(k, _plisado("reino", .036, .0045, [T.franja(-.01, .022, ORO), T.franja(.032, .038, ORO)]), arriba=Z, ruedo=.560, vuelo=1.34, holgura=1.20, encima_de=[abajo], nombre="falda", infla=.05, pesa="faldellin", cruza=.17, peso=.45, dobla=1.5e-5)
    _mas_afuera(falda, .008, Z - .03)
    pano = G.colgante(k, _plisado(BLANCO, .022, .003, [T.franja(-.01, .014, ORO)]), 180, .110, Z, .40, .150, encima_de=[abajo, falda], nombre="pano", cruza=.17, pesa="faldellin")
    _mas_afuera(pano, .006, Z - .03)
    camisa = G.tunica(k, _coraza_de_escamas(), ruedo=.93, holgura=1.08, vuelo=1.0, manga=.34, puno=.190, brazo=.215, arruga_manga=1.02, escote=(.088, .055, .012), pliegues=(.2, .0), nombre="camisa", pesa="ropa", grueso=.005, borra=("torso",)).cortar(.0125)
    camisa.caer(k, dobla=8e-5, segundos=1.5, separa=.009, encima_de=[falda])
    recortar(camisa, 1.000)
    cinto, aro, d = G.faja(k, _oro_en_vueltas(4), Z - .038, Z + .044, 1, .001, 0, .011, sobre=[abajo, falda, pano, camisa], nombre="cinto", importa=1.3)
    collar = collar_ancho(k, [ORO, "reino", ORO, TURQUESA, ORO], alto=.095, cuello=.27, vuelo=.60, encima_de=[camisa])
    leopardo = griega.capa_de_jefe(k, _leopardo(orla=.075), .80, .68, 1.12, encima_de=[camisa, cinto, falda, collar], atras=.36, nombre="leopardo", peso=.7, dobla=4e-5, dens=.8, importa=1.0, aparta=.040)
    pelu = tocado(k, _trencitas(), _trencitas(), .165, 0, 66, .20, hueco=.015, encima_de=[leopardo, collar], nombre="peluca")
    a, n = _aro_de_la_copa(pelu[1], .020)
    diadema = F.cinta("diadema", a, n, .036, .0085, _oro_en_vueltas(2, ORO_REY), True, .5, pesa="cabeza", importa=1.6, niveles=4)
    b, _n = _aro_de_la_copa(pelu[1], .075)
    uraeus = F.unir("uraeus", [cobra(a[20] + A(0, -.006, 0), unidad(b[20] - a[20]), T.oro(T.rgb(.82, .60, .22), .2, .24), 1.35)], pesa="cabeza", dobladillo=0, importa=1.2, niveles=4)
    ps = []
    for s in (-1, 1):                                                              # las dos plumas, paradas detrás de las sienes
        o = a[20] * [0, 0, 1] + A(s * .078, a[0][1] * .30 + a[20][1] * .70 + .030, .0)
        e = unidad(A(s * .16, .24, 1))
        x = unidad(np.cross(A(0, 1, 0), e))
        x = unidad(A(.55 * s, .83, 0) - e * np.dot(A(.55 * s, .83, 0), e))
        y = np.cross(e, x)
        h = (0, .02, .07, .15, .23, .285, .315, .322)
        w = (.006, .010, .022, .030, .031, .027, .015, .002)
        ps.append(F.secciones(f"pluma{s}", [o + e * z + A(0, .05, 0) * (z / .32) ** 2.5 for z in h], [x] * 8, [y] * 8, [(q, .0045) for q in w], 10, 2.0, _pluma(TURQUESA * .95)))
    plumas = F.unir("plumas", ps, pesa="cabeza", dobladillo=0, importa=1.7, niveles=4)
    arma = khopesh(T.oro(T.rgb(.80, .66, .40), .15, .24, 446, .55), T.corteza(T.rgb(.16, .09, .06)), T.oro(ORO), 1.06)
    aros = G.aros(k, oro, "pierna", .91, 2, .0058, nombre="tobilleras", niveles=2)
    return entregar_todo([abajo, falda, pano, camisa, cinto, _brazales(k), aros, collar, leopardo, griega.broches(leopardo, oro, .024), *pelu, diadema, uraeus, plumas, arma, *_tiro()], c, (6000, 1650, 470))


# ================================================================ los oficios
POLVO, BRONCE_VIEJO = T.rgb(.66, .58, .44), T.rgb(.50, .35, .17)


def _tiro_de_oficio():
    return [G.arco(T.madera(T.rgb(.47, .30, .15)), T.lana(T.CREMA, dobladillo=0), alto=.62, curva=.150, recurvo=.035), Q.flecha(T.madera(T.rgb(.66, .52, .34)))]


def _de_bronce():
    return Q.hierro_usado(BRONCE_VIEJO, T.rgb(.74, .56, .28), oxido=.12)


def _faldellin(k, pincel, abajo, ruedo=.60, **mas):
    f = G.falda(k, pincel, **{"arriba": Z, "ruedo": ruedo, "vuelo": 1.36, "holgura": 1.14, "encima_de": [abajo], "nombre": "falda", "infla": .05, "pesa": "faldellin", "cruza": .17, "peso": .42, "dobla": 1.5e-5} | mas)
    return _mas_afuera(f, .010, Z - .03)


def _junco(k):
    return G.sandalias(k, T.paja(T.rgb(.62, .52, .31), aro=.012), T.paja(T.rgb(.58, .48, .28), aro=.014))


def _jat(k, pincel, encima, atras=.23, **mas):
    """El pañuelo de los que trabajan al sol: ceñido a la frente y suelto en la nuca."""
    return tocado(k, pincel, pincel, atras, 0, 70, .42, encima_de=encima, nombre="jat", **{"importa": 1.7} | mas)


def constructor(c):
    """Torso al aire, faldellín del reino con su paño de lino, pañuelo blanco con la banda del reino; el cinto cargado, la maza de madera y los tablones."""
    k = medidas.de(c)
    abajo = corto(k)
    falda = _faldellin(k, _plisado("reino", .036, .0042, [T.franja(.010, .026, LINO), Q.polvo(POLVO, .25)], barro=.0), abajo)
    pano = _mas_afuera(G.colgante(k, T.lana(LINO, dobladillo=.010, sarga=False, capas=[Q.polvo(POLVO, .3)]), 180, .130, Z, .36, .170, encima_de=[abajo, falda], nombre="pano", cruza=.17, pesa="faldellin"), .007, Z - .03)
    campo = falda.capa.copia().tela(*falda.cerrada()).tela(*pano.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, Z, .050, T.correa(T.rgb(.33, .20, .11)), importa=1.2)
    cuelga = Q.cinto_de_herramientas(aro, d, hierro=_de_bronce(), campo=campo)
    collar = collar_ancho(k, ["reino", T.CREMA, "reino"], alto=.075, cuello=.27, vuelo=.52)
    jat = _jat(k, T.pano_doblado(LINO, .034, .0022, "t", capas=[Q.polvo(POLVO, .25)]), [collar], banda=T.lana("reino", dobladillo=0, sarga=False), ancho_banda=.030)
    aros = G.aros(k, T.oro(T.rgb(.55, .35, .17)), "brazo", .72, 2, .0056, nombre="aros", clase=3, niveles=2)
    return entregar_todo([abajo, falda, pano, cinto] + cuelga + [collar, _junco(k), aros, *jat, *Q.maza_de_madera(zunchos=False), *Q.tablones(atado=T.soga(T.rgb(.50, .40, .25), aro=.010, vuelta=.020, brillo=.2)), *_tiro_de_oficio()], c, (5900, 1700, 540))


def minero(c):
    """El de las minas de turquesa del Sinaí: pañuelo del reino hasta los hombros, faldellín pardo lleno de polvo, faja del reino, el cuero de atrás, el canasto con la piedra verde y el pico."""
    k = medidas.de(c)
    polvo, pardo = Q.polvo(POLVO, .50), T.rgb(.40, .31, .21)
    abajo = corto(k, LINO)
    falda = _faldellin(k, _plisado(pardo, .036, .0040, [polvo], tinte=.7), abajo, .59)
    cuero = Q.mandil(k, T.cuero(T.rgb(.25, .16, .10), dobladillo=.010, uso=.8, capas=[polvo]), [abajo, falda], grados=0, ancho=.32, abajo=.34, ruedo=.63, arriba=Z + .01, peso=1.0, dobla=3.0e-4, nombre="cuero_de_atras", pesa="faldellin")
    campo = cuero.capa.copia().tela(*cuero.cerrada())
    lienzo = T.pano_doblado("reino", .020, .0018, "s", capas=[Q.polvo(POLVO, .20)])
    faja, aro, d = G.faja(k, lienzo, Z - .040, Z + .044, 4, .007, .8, .009, sobre=[abajo, falda, cuero])
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 186, .32, .070, nombre="punta_1"), G.punta_de_cinto(campo, aro, d, lienzo, 172, .24, .060, nombre="punta_2", niveles=2), G.bolsa(campo, aro, d, T.cuero(T.rgb(.40, .27, .16), dobladillo=.008), 128),
              *Q.colgada(Q.martillo(pincel_hierro=_de_bronce(), largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    jat = _jat(k, T.pano_doblado("reino", .034, .0024, "t", capas=[Q.polvo(POLVO, .28)]), [], .25, banda=T.cuero(T.rgb(.33, .21, .12)))
    cesto = Q.canasto(k, pincel_carga=Q.mineral(T.rgb(.42, .37, .30), T.rgb(.16, .52, .47)), encima_de=[abajo, falda, faja, jat[0]])
    return entregar_todo([abajo, falda, cuero, faja] + cuelga + [_junco(k), *jat, *cesto, *Q.pico(pincel_hierro=_de_bronce()), *_tiro_de_oficio()], c, (5900, 1700, 540))


def obrero(c):
    """El fundidor de bronce: delantal largo de cuero sobre el faldellín del reino, collar y ceñidor del reino, casquete de lienzo tiznado; mazo y tenazas."""
    k = medidas.de(c)
    abajo = corto(k)
    falda = _faldellin(k, _plisado("reino", .036, .0042, [T.franja(.010, .024, LINO)]), abajo, .57, cruza=.12, holgura=1.20)
    _mas_afuera(falda, .006, Z - .03)
    delantal, tira = Q.delantal(k, sobre=[abajo, falda], ruedo=.53, cintura=Z)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    lienzo = T.pano_doblado("reino", .018, .0016, "s")
    faja, aro, d = G.faja(k, lienzo, Z - .026, Z + .030, 3, .006, .7, .006, sobre=[abajo, falda, delantal])
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 10, .26, .050, nombre="punta", niveles=3), G.bolsa(campo, aro, d, T.cuero(T.rgb(.30, .19, .11), dobladillo=.008), 84, clase=1), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 280, clase=2)]
    collar = collar_ancho(k, ["reino", T.CREMA, "reino", "reino"], alto=.105, cuello=.28, vuelo=.60, encima_de=[delantal])
    muneca = G.canon(k, T.cuero(T.rgb(.27, .17, .10), dobladillo=.006), ((.60, .004), (.62, .009), (.94, .010), (.96, .005)), "antebrazo", nombre="munequeras", importa=1.2)
    bonete = G.casco(k, T.pano_doblado(T.rgb(.66, .60, .46), .026, .0026, "s", capas=[Q.polvo(T.rgb(.25, .20, .16), .35)]), ((1.0, -.018), (1.03, .006), (1.02, .040), (.91, .072), (.64, .096), (.31, .106), (0, .108)), .0135, .050, .18, nombre="bonete")
    return entregar_todo([abajo, falda, delantal, tira, faja, muneca] + cuelga + [collar, _junco(k), bonete, *Q.mazo(pincel_hierro=_de_bronce()), *Q.tenazas(pincel=_de_bronce(), pieza=Q.al_rojo()), *_tiro_de_oficio()], c, (5900, 1700, 540))


def cientifico(c):
    """El sabio del templo: túnica larga de lino plisado con mangas anchas, ceñidor del reino con la punta hasta el ruedo, piel de leopardo sobre los hombros y el casquete ceñido de Ptah; lee un papiro."""
    k = medidas.de(c)
    abajo = corto(k, BLANCO)
    t = G.tunica(k, _plisado(BLANCO, .030, .0036, [T.solo_abajo(T.franja(.010, .040, "reino"))], barro=.12), ruedo=.25, holgura=1.18, vuelo=1.62, manga=.62, puno=.270, brazo=.262, arruga_manga=1.03, escote=(.088, .055, .012), pliegues=(.05, .014), nombre="toga", borra=("torso",), **LARGA).cortar(.0135)
    t.caer(k, encima_de=[abajo], aprieta=[(np.abs(t.st[:, 1] - Z - .04) < .018, Z, .011, .6, 1.4, .80)], dobla=8e-6, segundos=2.6, separa=.007)
    griega._hombros(t)
    _mas_afuera(t, .012, Z - .03)
    lienzo = T.pano_doblado("reino", .022, .0022, "s")
    punta = G.colgante(k, T.lana("reino", dobladillo=.0, sarga=False, gasta=.08, capas=[T.franja(-.01, .014, ORO, .35), T.franja(.024, .030, T.CREMA)]), 180, .150, Z + .01, .60, .200, encima_de=[abajo, t], nombre="punta_larga", importa=1.2, **LARGA)
    _mas_afuera(punta, .007, Z - .03)
    faja, aro, d = G.faja(k, lienzo, Z - .045, Z + .060, 4, .008, .8, .009, sobre=[abajo, G.SinMangas(t), punta])
    cuelga = [Q.estuche(aro, d, 226, T.madera(T.rgb(.42, .28, .15))), Q.astrolabio(aro, d, 128, T.oro(ORO), .050, nombre="disco")]
    piel_ = G.esclavina(k, _leopardo(), alto=.235, cuello=.28, vuelo=.84, encima_de=[t], nombre="leopardo", importa=1.1)
    collar = collar_ancho(k, [ORO, "reino", ORO, "reino", TURQUESA], alto=.095, cuello=.27, vuelo=.56, encima_de=[t, piel_])
    gorro = G.casco(k, T.cuero("reino", uso=.2, arruga=.2, rug=.6, semilla=490, capas=[T.franja(-.01, .010, ORO, .35)]), ((1.0, -.020), (1.02, .004), (1.01, .036), (.90, .068), (.63, .090), (.31, .099), (0, .101)), .0105, .052, .30, nombre="casquete", importa=1.3)
    rollos = Q.rollos_a_la_espalda(k, encima_de=[t, piel_])
    return entregar_todo([abajo, t, punta, faja] + cuelga + [piel_, collar, *rollos, _junco(k), gorro, *Q.rollo(Q.escrito(T.rgb(.74, .64, .40), sentido="columnas")), *Q.baston(), *_tiro_de_oficio()], c, (6000, 1700, 640))


DESNUDO = dict(persona=1, pelo=False, piel="descubierta")
ASPECTOS = {"soldado": dict(persona=1, maneras=("arma", "suelto", "arco"), pelo=False, piel="descubierta", prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto", "arco"), piel="descubierta", prendas=aldeano),
            "general": dict(persona=1, pelo=False, muestra=("muslo",), maneras=("arma", "suelto", "arco"), prendas=general),
            "rey": DESNUDO | dict(rostros="REYES", muestra=("torso",), maneras=("asta", "dos", "arco"), prendas=rey),
            "constructor": DESNUDO | dict(maneras=("tablon", "martillo", "suelto", "arco_oficio"), prendas=constructor),
            "minero": DESNUDO | dict(maneras=("hombro", "pico", "suelto", "arco_oficio"), prendas=minero),
            "obrero": DESNUDO | dict(maneras=("tenazas", "martillo", "suelto", "arco_oficio"), prendas=obrero),
            "cientifico": dict(persona=1, pelo=False, maneras=("rollo", "suelto", "arco_oficio"), prendas=cientifico)}
