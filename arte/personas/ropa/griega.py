"""La ropa de los griegos. El soldado, como en la lámina, el ícono y el dibujo del mapa de 1997: coraza de bronce con los músculos marcados, casco corintio con la cimera del reino,
mangas cortas, pollera y ceñidor del reino, tiras doradas y claras, brazales y grebas de bronce, sandalias, espada corta y el escudo redondo de aro ancho. El cinto con su lazo
y las puntas de las tiras salen de los vasos y los relieves áticos. El aldeano, del que no hay lámina: quitón del reino con greca, ceñido y abuchado, y sandalias.
El rey y el general, como en sus íconos: casco abierto con visera y carrilleras, que deja ver la cara y la barba, surcos en la copa y la crin de dos colores. Los cuatro oficios siguen a la
figura vieja (arte/gente/etnias/griega.py) y a los vasos: el herrero con la exómide y el delantal, el sabio con el himatión.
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
from entrega import entregar_todo, normales
from medidas import suave, unidad

A = G.A

CLARO, SUELA = T.rgb(.70, .62, .43), T.rgb(.24, .145, .085)


TIRAS = [(T.ORO * .84, "oro"), (T.ORO * .80, "oro"), (CLARO, "cuero")]


def _debajo_de_las_tiras(L, luz):
    """Las tiras, pintadas en la pollera: de lejos no van (con cuatro triángulos cada una se rompen) y se ven éstas. De cerca las tapan las de verdad."""
    p = L.p
    a = (np.arctan2(p[..., 0], -p[..., 1]) / (2 * np.pi) + .5) * 24
    m = medidas.suave(.46, .40, np.abs(a - np.floor(a) - .5)) * medidas.suave(.742, .748, p[..., 2]) * medidas.suave(1.10, 1.06, p[..., 2]) * (np.abs(p[..., 0]) < .30)
    for i, (color, _) in enumerate(TIRAS):
        T._tono(L, m * (np.mod(np.floor(a), 3) == i), np.minimum(color * 1.3, .86), np.clip(luz, .05, 1.2) ** .45, .6)


def soldado(c):
    k = medidas.de(c)
    z = 1.045
    corto = G.corto(k, T.lana(T.rgb(.40, .35, .27), dobladillo=0))
    sayo = G.tunica(k, T.lana("reino", dobladillo=.010, arruga=1.2, capas=[_debajo_de_las_tiras]), ruedo=.675, holgura=1.05, vuelo=1.62, manga=.37, puno=.195, brazo=.215, arruga_manga=1.10, pliegues=(.050, .014), nombre="sayo", pesa="faldellin", borra=()).cortar(.0125)
    sayo.caer(k, encima_de=[corto], aprieta=[(np.abs(sayo.st[:, 1] - z) < .018, z - .03, .008, .4, 1.2, .74)], dobla=8e-6, segundos=2.0)
    coraza = G.coraza_de_chapa(k, T.bronce_musculoso(), encima_de=[sayo], borra=())
    tiras = G.falda_de_tiras(k, T.pteruges(TIRAS), arriba=1.022, largo_=.285, tiras=24, corte=.10, fina=.90, vuelo=1.42, suelto=.0, encima_de=[corto, sayo],
                             nombre="tiras", pesa="faldellin", peso=.9, dobla=1.2e-4, importa=1.5, niveles=2)
    campo = sayo.capa.copia().tela(*coraza.cerrada()).tela(*tiras.cerrada())
    lienzo = T.pano_doblado("reino", .016, .0014, "s")
    faja, aro, d = G.faja(k, lienzo, 1.022, 1.060, 2, .005, .5, sobre=[sayo, coraza, tiras], nombre="faja")
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 186, .19, .034, nombre="punta_1", niveles=2), G.punta_de_cinto(campo, aro, d, lienzo, 173, .15, .034, nombre="punta_2", niveles=2), G.lazo(aro, d, lienzo, 180)]
    brazales = G.canon(k, T.bronce(canto=.008), ((.20, .010), (.21, .018), (.25, .015), (.45, .010), (.75, .008), (.93, .009), (.97, .013), (.985, .008)), "antebrazo", nombre="brazales", importa=1.4)
    grebas = G.canon(k, T.bronce(canto=.008, nervio=.0045), ((.100, .010), (.103, .016), (.125, .011), (.20, .0065), (.32, .0065), (.42, .008), (.465, .012), (.50, .017), (.535, .017), (.560, .012), (.563, .006)), nombre="grebas", importa=1.8)
    sandalias = G.sandalias(k, T.cuero(SUELA), T.cuero(T.rgb(.30, .19, .115)), importa=1.2)
    ceja = T.ceja_de_casco(k.J["ojos"][2] + .046)
    casco = G.casco_corintio(k, T.bronce(canto=.007, capas=[ceja]), ranura=.029)
    crin, base = G.cimera(k, T.crin(), T.bronce(canto=0), casco.cima, casco.eje)
    esc = G.escudo(G.redondo(.36), T.escudo_de_bronce(), T.cuero(T.rgb(.30, .20, .12)), T.bronce(canto=0), curva=(.90, 1 / 1.80), canto=.030, espesor=.014)
    campos = [G.disco(T.campo_de_escudo(q), clase=i, nombre="campo_" + q, niveles=3) for i, q in enumerate(("serpiente", "estrella", "lambda"), 1)]
    esp = G.espada(T.acero(T.rgb(.75, .76, .78), abolla=.15, oxido=.06, rug=.24), T.bronce(canto=0), T.cuero(T.rgb(.16, .10, .07)), .64, .060)
    return entregar_todo([corto, sayo, coraza, tiras, faja] + cuelga + [brazales, grebas, sandalias, casco, base, crin, esc] + campos + [esp], c, (6700, 1850, 520), tiras=dict(tapa=False))


def aldeano(c):
    k = medidas.de(c)
    z = 1.045
    lana = T.rgb(.60, .54, .42)
    corto = G.corto(k, T.lana(lana, dobladillo=0))
    # el quitón: ancho, ceñido con un cordón y con la tela de más abuchada encima
    t = G.tunica(k, T.lana("reino", barro=.30, arruga=1.4, gasta=.25, dobladillo=.008, sarga=False, capas=[T.meandro(T.CREMA, None, .016, .040)]), ruedo=.585, holgura=1.30, vuelo=1.74, manga=.46, puno=.235, brazo=.250, arruga_manga=1.06, escote=(.098, .070, .020),
                 pliegues=(.045, .020), nombre="quiton", pesa="faldellin", borra=()).cortar(.0125)
    t.caer(k, encima_de=[corto], aprieta=[(np.abs(t.st[:, 1] - z - .085) < .018, z, .011, .6, 1.4, .72)], dobla=6e-6, segundos=2.6, separa=.008)
    campo = t.capa.copia().tela(*t.cerrada())
    suela = T.rgb(.30, .185, .11)
    cinto, aro, d = F.cincha("cinto", campo, z, .026, T.correa(suela))
    cuelga = [G.lazo(aro, d, T.cuero(suela), 176, .034, .030), G.punta_de_cinto(campo, aro, d, T.correa(suela), 179, .15, .017, nombre="punta_1", niveles=2), G.punta_de_cinto(campo, aro, d, T.correa(suela), 172, .11, .017, nombre="punta_2", niveles=1),
              G.bolsa(campo, aro, d, T.cuero(T.rgb(.40, .26, .15), dobladillo=.008), 244)]
    sandalias = G.sandalias(k, T.cuero(suela), T.cuero(T.rgb(.36, .23, .13)), cana=.30, importa=1.3)
    fieltro = T.lana(T.rgb(.42, .32, .215), dobladillo=0, sarga=False, relieve=.6, tinte=.7)
    chico = dict(dens=.7, importa=.6)
    # lo que no llevan todos: el gorro de fieltro, el sombrero de viaje a la espalda, y la clámide de lana cruda, prendida al cuello
    algunos = [G.casco(k, fieltro, ((1.0, 0), (1.03, .010), (.985, .040), (.83, .076), (.54, .106), (.22, .122), (0, .126)), .017, .056, .22, nombre="pilos", clase=1, **chico),
               G.a_la_espalda(k, G.sombrero(k, T.paja(), .070, .105, .006, .010, baja=.070, nombre="petaso", clase=2, **chico), nombre="petaso", encima_de=[t]),
               G.manto(k, T.lana(lana, dobladillo=.010, barro=.25, tinte=.8, capas=[T.franja(.020, .034, T.rgb(.36, .12, .08))]), .80, 1.02, "adelante", encima_de=[t], separa=.010, nombre="clamide", clase=3, dens=.6, importa=.55)]
    q = algunos[2]
    q.P = q.P + normales(q.P, q.une[q.tri], len(q.P))[q.une] * .009                       # el paño de la espalda, más afuera: de lejos el sayo lo atravesaba
    return entregar_todo([corto, t, cinto] + cuelga + [sandalias] + algunos + [G.garrote(T.corteza(T.rgb(.42, .30, .18)))], c, (5600, 1600, 430))


# ================================================================ el rey y el general: el casco abierto de sus íconos
ORO_REY, BLANCO, GRANATE = T.rgb(.74, .54, .19), T.rgb(.70, .67, .58), T.rgb(.40, .07, .06)
PALIDO = T.rgb(.60, .55, .45)                                                     # el casco de los íconos: acero claro, no bronce


def casco_atico(k, pincel, hueco=.017, alto=.150, abajo=(1.474, 1.500, 1.462), frente=.036, nombre="casco", **mas):
    """El casco abierto de los íconos: la copa, la nuca y las dos carrilleras que se adelantan hasta la comisura; la cara y la barba, a la vista. Es G.casco_corintio con otra abertura, y deja lo
    mismo: cima, eje y borde_, para la cimera; y aro, la vuelta de la visera."""
    o = k.J["ojos"]
    borde = o[2] + .040
    zs = np.linspace(min(abajo) - .004, borde, 26)
    y0, th, d, R = G._contorno_de_cabeza(k, zs, hueco)
    ade = (1 - np.cos(th)) / 2
    u = ((zs - zs[0]) / (zs[-1] - zs[0]))[:, None]
    R = R + .018 * (1 - u) ** 3 * (1 - ade) ** 1.5
    abajo_ = np.array([A(0, y0, z) + d * r[:, None] for z, r in zip(zs, R)])
    f = np.array(((1.040, .008), (1.060, .026), (1.050, .050), (1.000, .080), (.89, .108), (.71, .130), (.47, .144), (.22, .1495), (0, .150)))
    aro = abajo_[-1]
    copa = np.array([A(0, y0, 0) + (aro - A(0, y0, 0)) * [x, x, 0] + A(0, .012 * h / .15, borde + h * alto / .150) for x, h in f])
    P = np.concatenate([abajo_, copa])
    p = G._malla(nombre, P, pincel, [A(0, y0, q[:, 2].mean() - .02 * (i > 25)) for i, q in enumerate(P)], libre=(True, False), **{"pesa": "cabeza", "grueso": .0035, "dobladillo": .008, "importa": 2.2} | mas)
    x, y, z = p.P.T
    a = np.degrees(np.arctan2(np.abs(x), y0 - y))                                  # 0 adelante, 180 atrás
    abre = np.interp(z - o[2], (-.170, -.130, -.092, -.060, -.030, .010, .040), (60, 47, 40, 45, 60, 64, 60))        # la carrillera se adelanta a la altura de la boca y deja libre el ojo
    ceja = o[2] + frente - .010 * suave(.0, .055, np.abs(x)) - z
    G.recortar(p, np.maximum((a - abre) * .0017, -ceja))
    x, y, z = p.P.T
    a = np.degrees(np.arctan2(np.abs(x), y0 - y))
    G.recortar(p, z - np.interp(a, (0, 40, 62, 100, 135, 180), (abajo[0] + .012, abajo[0] + .004, abajo[0], abajo[1], (abajo[1] + abajo[2]) / 2, abajo[2])))
    p.cima = [P[i, j] for j, i0 in ((36, range(26, 35)), (0, range(33, 25, -1))) for i in i0]
    p.eje, p.borde_, p.aro = A(0, y0, borde), borde, copa[0]
    return p


def visera_atica(p, pincel, nombre="visera", **mas):
    """El lomo que rodea la copa y adelante sale en punta sobre la frente: la raya oscura del ícono."""
    c = p.aro.copy()
    n = unidad((c - p.eje) * [1, 1, 0])
    a = np.clip(-n[:, 1], 0, 1)                                                    # 1 adelante
    c = c + n * (.002 + .010 * a ** 3)[:, None] + A(0, 0, 1) * (.012 * a ** 8 - .006)[:, None]
    return F.cinta(nombre, c, unidad(n + [0, 0, .25]), .017 + .010 * a ** 4, .0065, pincel, True, .4, **{"pesa": "cabeza", "importa": 1.0, "niveles": 3} | mas)


def surcos_de_casco(p, volutas=False):
    """Capa: los surcos que barren la copa de la frente a la nuca, como en los íconos; y en las carrilleras, dos filetes o la voluta del rey."""
    def capa(L, luz):
        x, y, z = L.p[..., 0], L.p[..., 1] - p.eje[1], L.p[..., 2] - p.borde_
        v = z - .42 * (y + .09) - .035
        s = np.zeros_like(z)
        for q in (0, .017, .034):
            s = np.maximum(s, suave(.0050, .0022, np.abs(v - q)))
        s = s * suave(.012, .024, z) * suave(.018, .034, np.abs(x))
        abajo = suave(-.020, -.030, z) * (y < .02)
        if volutas:
            e = .34
            f = T._espiral((-y - .040) / e, (z + .092) / e) * e
            m = suave(.0016, -.0010, f) * abajo
            L.h += .0024 * m
            L.color = L.color * (1 + .30 * m - .55 * suave(.0065, .001, f) * (1 - m) * abajo)[..., None]
        else:
            w = y + .55 * z
            for q in (-.105, -.088):
                s = np.maximum(s, suave(.0046, .0020, np.abs(w - q)) * abajo)
        L.h -= .0028 * s
        L.color = L.color * (1 - .60 * s)[..., None]
    return capa


def corona_en_punta(aro, eje, pincel, alto=.060, puntas=14, afuera=.012, honda=.55, grueso=.004, nombre="corona", **mas):
    """Una vuelta de puntas u hojas paradas, de una sola pieza y con las dos caras: de lejos se achica sin romperse. aro: por dónde pasa; honda: qué parte del alto baja entre punta y punta."""
    from molde import repartir
    n = puntas * 4
    c = repartir(np.concatenate([aro, aro[:1]]), n)[:-1]
    d = unidad((c - eje) * [1, 1, 0])
    h = alto * (1 - honda * np.abs(2 * np.mod(np.arange(n) / 4 + .5, 1) - 1) ** .8)
    f = lambda q, sale: c + d * (sale + afuera * (q * h / alto) ** 1.5)[:, None] + A(0, 0, 1) * (q * h)[:, None]
    uno = np.ones(n)
    P = np.array([f(0 * uno, grueso), f(.3 * uno, grueso * 1.5), f(.7 * uno, grueso), f(uno, grueso * .4), f(uno, 0), f(.5 * uno, 0), f(0 * uno, 0)])
    p = F.grilla(nombre, P, pincel, True, (False, False), **{"pesa": "cabeza", "dobladillo": 0, "importa": 1.6, "niveles": 4} | mas)
    t = p.tri[(p.st[p.tri, 1] < np.unique(p.st[:, 1])[2] + 1e-6).all(1)]
    q = p.P[t]
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - eje)).sum() < 0:
        p.tri, p.st, p.libre = p.tri[:, ::-1], p.st * [-1, 1], p.libre[:, ::-1]
    return p


def capa_de_jefe(k, pincel, largo_=1.38, arriba=.68, abajo=1.45, encima_de=(), atras=.40, abre=.80, nombre="capa", peso=.42, dobla=1.3e-5, paso=.0145, separa=.012, aparta=.016, **mas):
    """La capa del que manda: angosta en el cuello y ancha en el ruedo, prendida en las dos clavículas, cae por la espalda y deja ver la coraza y los brazos. arriba y abajo: anchos. abre: qué parte de la
    vuelta del cuello ocupa. atras: cuánto se corren para atrás los dos bordes de adelante (0, G.manto), que si no el faldellín los atraviesa al pelear. aparta: cuánto más se la aleja
    de la espalda, que al agacharse la atraviesa. La usan también los egipcios. Con broches(...)."""
    from molde import Pano, Prenda
    sh, w0, w1 = k.J["hombro_i"][2] + .075, arriba / 2, abajo / 2
    lados = {"abajo": A((-w1, -largo_), (w1, -largo_)), "der": A((w1, -largo_), (w0, 0)), "arriba": A((w0, 0), (-w0, 0)), "izq": A((-w0, 0), (-w1, -largo_))}
    u_ = lambda st: st[:, 0] / (w0 + (w1 - w0) * np.clip(-st[:, 1] / largo_, 0, 1))

    def poner(st):
        u, baja = u_(st), -st[:, 1]
        a = u * np.pi * (abre - .10 * suave(.2, .9, baja))
        r = .125 + .16 * suave(0, .24, baja) + .05 * suave(.2, .9, baja) + .016 * np.sin(a * 8) * suave(.1, .5, baja)
        z = sh + .030 - .10 * suave(0, .22, baja) - np.clip(baja - .20, 0, None) - .070 * suave(.55, 1, np.abs(u)) * suave(.30, 0, baja)
        return np.stack([-np.sin(a) * r * 1.12, np.cos(a) * r * .92 - .005, z], 1)
    p = Prenda(nombre, [Pano("manto", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel, **{"pesa": "capa", "suaviza": 8, "dens": .6, "importa": .9} | mas).cortar(paso)
    p.prende = (np.abs(u_(p.st)) > .90) & (p.st[:, 1] > -.03)
    p.caer(k, encima_de, fija=p.prende * 1.0, segundos=2.6, peso=peso, dobla=dobla, separa=separa)
    x, y, z = p.P[:, 0], p.P[:, 1] - .02, p.P[:, 2]
    an, r = np.arctan2(x, y), np.hypot(x, y)                                       # 0, la espalda
    an = an * (1 - atras * suave(1.40, 1.12, z) * suave(.6, 1.6, np.abs(an)))
    p.P = np.stack([np.sin(an) * r, np.cos(an) * r + .02, z], 1)
    p.P = p.P + normales(p.P, p.une[p.tri], len(p.P))[p.une] * .008
    q = p.P * [1, 1, 0] - A(0, .02, 0)
    p.P = p.P + unidad(q) * (aparta * suave(1.42, 1.30, z) * suave(.45, .75, z) * suave(1.9, 1.2, np.abs(np.arctan2(q[:, 0], q[:, 1]))))[:, None]
    return p


def broches(capa, pincel, radio=.027, sale=.006):
    """Los dos discos que prenden la capa."""
    ps = []
    for i, s in enumerate((-1, 1)):
        c = capa.P[capa.prende & (capa.P[:, 0] * s > 0)].mean(0)
        n = unidad(A(c[0] * 2.5, -.30, .12))
        l = unidad(np.cross(n, A(0, 0, 1)))
        ps.append(F.secciones(f"broche{i}", [c + n * (sale + q) for q in (-.006, -.005, .003, .007, .009)], [l] * 5, [np.cross(l, n)] * 5, [(r * radio, r * radio) for r in (.4, 1, 1, .58, .08)], 12, pincel=pincel))
    return F.unir("broches", ps, pesa="ropa", entera=False, dobladillo=0, niveles=2, importa=.8)


def rey(c):
    """Casco de oro con la corona de puntas y la crin alta del reino, coraza de oro, quitón blanco hasta la rodilla, manto del reino hasta los talones con orla de oro, y la lanza de oro."""
    k = medidas.de(c)
    corto = G.corto(k, T.lana(BLANCO, dobladillo=0))
    sayo = G.tunica(k, T.lana(BLANCO, dobladillo=.008, arruga=1.2, gasta=.05, sarga=False, capas=[T.meandro("reino", None, .016, .044)]), ruedo=.575, holgura=1.06, vuelo=1.74, manga=.40, puno=.205, brazo=.220, arruga_manga=1.10, pliegues=(.045, .016), nombre="sayo", pesa="faldellin", borra=()).cortar(.0125)
    sayo.caer(k, encima_de=[corto], aprieta=[(np.abs(sayo.st[:, 1] - 1.045) < .018, 1.015, .008, .4, 1.2, .74)], dobla=7e-6, segundos=2.2)
    oro = lambda **m: T.bronce(ORO_REY, tinte=0, **m)
    coraza = G.coraza_de_chapa(k, T.bronce_musculoso(ORO_REY, tinte=0), encima_de=[sayo], borra=())
    tiras = G.falda_de_tiras(k, T.pteruges([(ORO_REY, "oro"), (BLANCO, "cuero")]), arriba=1.022, largo_=.285, tiras=24, corte=.10, fina=.90, vuelo=1.42, suelto=.0, encima_de=[corto, sayo], nombre="tiras", pesa="faldellin", peso=.9, dobla=1.2e-4, importa=1.4, niveles=2)
    lienzo = T.pano_doblado("reino", .018, .0016, "s")
    faja, aro, d = G.faja(k, lienzo, 1.018, 1.066, 2, .006, .5, sobre=[sayo, coraza, tiras], nombre="faja")
    brazales = G.canon(k, oro(canto=.008), ((.20, .010), (.21, .018), (.25, .015), (.45, .010), (.75, .008), (.93, .009), (.97, .013), (.985, .008)), "antebrazo", nombre="brazales", importa=1.2)
    grebas = G.canon(k, oro(canto=.008, nervio=.0045), ((.100, .010), (.103, .016), (.125, .011), (.20, .0065), (.32, .0065), (.42, .008), (.465, .012), (.50, .017), (.535, .017), (.560, .012), (.563, .006)), nombre="grebas", importa=1.4)
    sandalias = G.sandalias(k, T.cuero(SUELA), T.cuero(T.rgb(.30, .19, .115)))
    capas = []
    casco = casco_atico(k, T.bronce(PALIDO, canto=.006, capas=capas, tinte=0))
    capas.append(surcos_de_casco(casco, True))
    vis = visera_atica(casco, T.oro(ORO_REY * .62, .2, .34))
    corona = corona_en_punta(casco.aro + unidad((casco.aro - casco.eje) * [1, 1, 0]) * .006 + A(0, 0, .010), casco.eje, T.oro(T.rgb(.88, .65, .22), .2, .24), .105, 12, .024, .62)
    crin, base = G.cimera(k, T.crin(("reino", "reino", GRANATE), .034), oro(canto=0), casco.cima, casco.eje, alto=(.085, .150, .145, .10), ancho=.021, cola=.24)
    manto = capa_de_jefe(k, T.lana("reino", dobladillo=0, gasta=.05, sarga=False, relieve=.7, capas=[T.franja(-.01, .052, ORO_REY, .35), T.franja(.062, .070, ORO_REY, .35)]), encima_de=[sayo, coraza, casco], pesa="espalda")
    return entregar_todo([corto, sayo, coraza, tiras, faja, G.lazo(aro, d, lienzo, 180), brazales, grebas, sandalias, casco, vis, corona, base, crin, manto, broches(manto, oro(canto=.004)), *_lanza(T.madera(T.rgb(.30, .17, .09)), T.oro(T.rgb(.80, .60, .24), .2, .24))], c, (6500, 1800, 510), tiras=dict(tapa=False))


def _lanza(palo, metal, largo_=2.12, puno=.98, radio=.0135, hoja=(.34, .064)):
    """La lanza del rey: palo oscuro y, en prendas aparte para que de lejos no se separen, la hoja ancha, los anillos y el regatón de oro."""
    o, x, y = G._origen("espada"), A(1, 0, 0), A(0, 1, 0)
    r = lambda n, zs, m, pin, e=2.0, lados=10, **mas: F.secciones(n, [o + A(0, 0, z) for z in zs], [x] * len(zs), [y] * len(zs), m, lados, e, pin)
    b, (L, w) = largo_ - puno - .05, hoja
    una = lambda n, ps, **mas: F.unir(n, ps, **{"pesa": "espada", "dobladillo": 0, "niveles": 4, "importa": 1.2} | mas)
    q = np.array([0, .01, .05, .085, .10, .10 + (L - .1) * .22, .10 + (L - .1) * .55, .10 + (L - .1) * .85, L])
    m = [(radio * 1.2,) * 2, (radio * 1.6,) * 2, (radio * 1.4,) * 2, (radio,) * 2, (radio * 1.2, radio * .7), (w / 2, .007), (w / 2 * .82, .006), (w / 2 * .36, .004), (.001, .001)]
    aros = [r(f"aro{i}", (z - .022, z - .020, z, z + .020, z + .022), [(radio * u,) * 2 for u in (.9, 1.35, 1.75, 1.35, .9)], metal) for i, z in enumerate((-.14, .16, b - .10))]
    reg = r("regaton", (-puno - .16, -puno - .10, -puno, -puno + .02, -puno + .022), [(radio * u,) * 2 for u in (.08, .8, 1.4, 1.5, .9)], metal, 3.0, 8)
    return [una("lanza_palo", [r("palo", np.linspace(-puno, largo_ - puno - .03, 7), [(radio, radio)] * 7, palo, lados=8)], importa=.9),
            una("lanza_hoja", [F.secciones("hoja", [o + A(0, 0, b + i) for i in q], [x] * 9, [y] * 9, m, 12, [2, 2, 2, 2, 1.6, 1.3, 1.25, 1.25, 1.3], metal)], importa=1.6), una("lanza_oro", aros + [reg], importa=.8, niveles=3)]


def general(c):
    """El soldado, y encima lo del jefe: casco abierto con la crin atravesada de oreja a oreja, clámide del reino con orla de oro, coraza y escudo dorados, y la banda roja del mando."""
    k = medidas.de(c)
    corto = G.corto(k, T.lana(T.rgb(.40, .35, .27), dobladillo=0))
    sayo = G.tunica(k, T.lana("reino", dobladillo=.010, arruga=1.2, capas=[T.solo_abajo(T.franja(.006, .022, ORO_REY, .3)), _debajo_de_las_tiras]), ruedo=.665, holgura=1.05, vuelo=1.62, manga=.37, puno=.195, brazo=.215, arruga_manga=1.10, pliegues=(.050, .014), nombre="sayo", pesa="faldellin", borra=()).cortar(.0125)
    sayo.caer(k, encima_de=[corto], aprieta=[(np.abs(sayo.st[:, 1] - 1.045) < .018, 1.015, .008, .4, 1.2, .74)], dobla=8e-6, segundos=2.0)
    dorado = T.rgb(.72, .52, .20)
    coraza = G.coraza_de_chapa(k, T.bronce_musculoso(dorado), encima_de=[sayo], borra=())
    tiras = G.falda_de_tiras(k, T.pteruges([(CLARO, "cuero"), (dorado, "oro")]), arriba=1.022, largo_=.285, tiras=24, corte=.10, fina=.90, vuelo=1.42, suelto=.0, encima_de=[corto, sayo], nombre="tiras", pesa="faldellin", peso=.9, dobla=1.2e-4, importa=1.4, niveles=2)
    campo = sayo.capa.copia().tela(*coraza.cerrada()).tela(*tiras.cerrada())
    lienzo = T.pano_doblado(GRANATE, .016, .0014, "s")
    faja, aro, d = G.faja(k, lienzo, 1.022, 1.064, 2, .006, .5, sobre=[sayo, coraza, tiras], nombre="faja")
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 186, .21, .038, nombre="punta_1", niveles=2), G.punta_de_cinto(campo, aro, d, lienzo, 173, .17, .038, nombre="punta_2", niveles=2), G.lazo(aro, d, lienzo, 180)]
    brazales = G.canon(k, T.bronce(dorado, canto=.008), ((.20, .010), (.21, .018), (.25, .015), (.45, .010), (.75, .008), (.93, .009), (.97, .013), (.985, .008)), "antebrazo", nombre="brazales", importa=1.2)
    grebas = G.canon(k, T.bronce(dorado, canto=.008, nervio=.0045), ((.100, .010), (.103, .016), (.125, .011), (.20, .0065), (.32, .0065), (.42, .008), (.465, .012), (.50, .017), (.535, .017), (.560, .012), (.563, .006)), nombre="grebas", importa=1.4)
    sandalias = G.sandalias(k, T.cuero(SUELA), T.cuero(T.rgb(.30, .19, .115)))
    capas = []
    casco = casco_atico(k, T.bronce(PALIDO, canto=.006, capas=capas))
    capas.append(surcos_de_casco(casco))
    vis = visera_atica(casco, T.oro(dorado * .55, .2, .36))
    crin, base = G.cimera(k, T.crin(("reino", "reino", T.CREMA), .034), T.bronce(dorado, canto=0), casco.cima, casco.eje, alto=(.115, .155, .155, .115), ancho=.021, desde=.0, cola=0, traves=True)
    manto = capa_de_jefe(k, T.lana("reino", dobladillo=0, gasta=.10, relieve=.8, capas=[T.franja(-.01, .022, dorado, .35)]), .84, .66, 1.10, encima_de=[sayo, coraza, casco], aparta=.046, pesa="espalda")
    esc = G.escudo(G.redondo(.36), T.escudo_de_bronce(tono=dorado), T.cuero(T.rgb(.30, .20, .12)), T.bronce(dorado, canto=0), curva=(.90, 1 / 1.80), canto=.030, espesor=.014)
    campo_ = G.disco(T.campo_de_escudo("estrella", T.rgb(.78, .62, .34)), nombre="campo_estrella", niveles=3)
    esp = G.espada(T.acero(T.rgb(.75, .76, .78), abolla=.15, oxido=.06, rug=.24), T.oro(dorado), T.cuero(T.rgb(.30, .07, .05)), .66, .060)
    return entregar_todo([corto, sayo, coraza, tiras, faja] + cuelga + [brazales, grebas, sandalias, casco, vis, base, crin, manto, broches(manto, T.bronce(dorado, canto=.004)), esc, campo_, esp], c, (6700, 1850, 520), tiras=dict(tapa=False))


# ================================================================ los oficios
LANA_CRUDA, POLVO = T.rgb(.61, .55, .43), T.rgb(.62, .56, .46)


def _quiton(k, pincel, corto, ruedo=.63, manga=.40, cruza=None, **mas):
    """El quitón corto de trabajo: el del aldeano, más corto y sin greca, ceñido con el cinto que venga."""
    t = G.tunica(k, pincel, **{"ruedo": ruedo, "holgura": 1.24, "vuelo": 1.66, "manga": manga, "puno": .225, "brazo": .250, "arruga_manga": 1.06, "escote": (.094, .065, .018), "pliegues": (.050, .018), "nombre": "quiton", "pesa": "faldellin", "borra": ()} | ({"cruza": cruza} if cruza else {}) | mas).cortar(.0125)
    z = 1.045
    t.caer(k, encima_de=[corto], aprieta=[(np.abs(t.st[:, 1] - z - .070) < .018, z, .011, .6, 1.4, .74)], dobla=7e-6, segundos=2.5, separa=.008)
    return _hombros(t)


def _hombros(t, cuanto=.009):
    """Aparta la tela de los hombros y lo alto de las mangas: al levantar la herramienta asomaba la piel."""
    t.P = t.P + normales(t.P, t.une[t.tri], len(t.P))[t.une] * (cuanto * suave(1.24, 1.32, t.P[:, 2]) * suave(.08, .13, np.abs(t.P[:, 0])))[:, None]
    return t


def _sandalias(k, **mas):
    return G.sandalias(k, T.cuero(SUELA, barro=.08), T.cuero(T.rgb(.33, .21, .12)), **{"importa": 1.2} | mas)


def constructor(c):
    """Quitón corto del reino, mandil de lona a la cadera y el gorro de fieltro; el cinto cargado, la maza y los tablones al hombro."""
    k = medidas.de(c)
    lona = T.lana(LANA_CRUDA, dobladillo=.012, sarga=False, barro=.0, capas=[Q.polvo(POLVO, .30)])
    corto = G.corto(k, T.lana(LANA_CRUDA, dobladillo=0))
    t = _quiton(k, T.lana("reino", arruga=1.4, gasta=.30, dobladillo=.010, capas=[T.solo_abajo(T.franja(.014, .034, T.CREMA)), Q.polvo(POLVO, .28)]), corto)
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, 1.045, .046, T.correa(T.rgb(.27, .16, .095)), importa=1.2)
    bronce = Q.hierro_usado(T.rgb(.50, .35, .16), T.rgb(.74, .56, .28), oxido=.15)
    cuelga = [G.hebilla(aro, d, T.bronce(canto=.002), 184, .050, .056), *Q.cinto_de_herramientas(aro, d, hierro=bronce, campo=campo)]
    pilos = G.casco(k, T.lana(T.rgb(.56, .46, .32), dobladillo=0, sarga=False, relieve=.6, tinte=.6), ((1.0, 0), (1.03, .010), (.985, .040), (.83, .076), (.54, .106), (.22, .122), (0, .126)), .017, .056, .22, nombre="pilos")
    return entregar_todo([corto, t, cinto] + cuelga + [_sandalias(k), pilos, G.parche(t, -.12, .84, .11, .10, T.retazo(T.rgb(.46, .40, .30)), clase=1), G.parche(t, .13, 1.22, .10, .11, T.retazo(T.rgb(.44, .30, .20)), -6, "atras", 3, "parche_atras"),
                          *Q.maza_de_madera(pincel_zuncho=bronce), *Q.tablones(atado=T.soga(T.rgb(.50, .40, .25), aro=.010, vuelta=.020, brillo=.2))], c, (5600, 1600, 430))


def minero(c):
    """Sayo de cuero y lana parda lleno de polvo, casquete de cuero, pañoleta y faja del reino; el canasto con la galena de Laurión y el pico al hombro."""
    k = medidas.de(c)
    polvo = Q.polvo(POLVO, .50)
    pardo = T.rgb(.33, .265, .20)
    corto = G.corto(k, T.lana(pardo, dobladillo=0))
    t = _quiton(k, T.lana(pardo, arruga=1.4, gasta=.3, dobladillo=.010, tinte=.7, capas=[polvo]), corto, ruedo=.60)
    cuero = Q.mandil(k, T.cuero(T.rgb(.23, .15, .095), dobladillo=.010, uso=.8, capas=[polvo]), [corto, t], grados=0, ancho=.34, abajo=.36, ruedo=.64, peso=1.0, dobla=3.0e-4, nombre="cuero_de_atras", pesa="faldellin")
    campo = cuero.capa.copia().tela(*cuero.cerrada())
    lienzo = T.pano_doblado("reino", .020, .0018, "s", capas=[Q.polvo(POLVO, .22)])
    faja, aro, d = G.faja(k, lienzo, 1.012, 1.078, 3, .007, .8, sobre=[corto, t, cuero], nombre="faja")
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 196, .24, .055, nombre="punta_1"), G.lazo(aro, d, lienzo, 194), G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    panoleta = G.esclavina(k, T.lana("reino", dobladillo=.012, capas=[Q.polvo(POLVO, .30)]), alto=.215, cuello=.27, vuelo=.74, encima_de=[t], nombre="panoleta", importa=1.3)
    cesto = Q.canasto(k, pincel_carga=Q.mineral(T.rgb(.30, .30, .31), T.rgb(.62, .62, .64)), encima_de=[t, panoleta, faja])
    gorro = G.casco(k, T.cuero(T.rgb(.24, .15, .09), dobladillo=.010, uso=.8, capas=[Q.polvo(POLVO, .35)]), ((1.0, -.018), (1.04, .004), (1.03, .036), (.92, .072), (.66, .096), (.32, .107), (0, .110)), .017, .050, .20, nombre="gorro")
    return entregar_todo([corto, t, cuero, faja] + cuelga + [_sandalias(k, cana=.30), panoleta, *cesto, gorro, *Q.pico()], c, (5600, 1600, 430))


def obrero(c):
    """El herrero, como Hefesto en los vasos: quitón del reino de mangas cortas, brazos desnudos, delantal largo de cuero y un paño claro atado en la frente; mazo y tenazas."""
    k = medidas.de(c)
    corto = G.corto(k, T.lana(LANA_CRUDA, dobladillo=0))
    t = _quiton(k, T.lana("reino", arruga=1.3, gasta=.28, dobladillo=.010, sarga=False), corto, ruedo=.66, manga=.30, cruza=.12, pesa="falda")
    delantal, tira = Q.delantal(k, sobre=[corto, t], ruedo=.54)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, 1.045, .034, T.correa(T.rgb(.20, .125, .08)))
    cuelga = [G.punta_de_cinto(campo, aro, d, T.correa(T.rgb(.20, .125, .08)), 14, .20, .030, niveles=2), G.bolsa(campo, aro, d, T.cuero(T.rgb(.30, .19, .11), dobladillo=.008), 84, clase=1), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 280, clase=2)]
    muneca = G.canon(k, T.cuero(T.rgb(.27, .17, .10), dobladillo=.006), ((.60, .004), (.62, .009), (.94, .010), (.96, .005)), "antebrazo", nombre="munequeras", importa=1.2)
    vincha = G.tocado(k, T.pano_doblado(T.rgb(.66, .62, .52), .016, .0022, "s"), alto=.046, hueco=.0195, baja=.036, canto=.004, nombre="vincha")
    return entregar_todo([corto, t, delantal, tira, cinto, muneca] + cuelga + [_sandalias(k), vincha, *Q.mazo(), *Q.tenazas(pieza=Q.al_rojo())], c, (5600, 1600, 430))


def cientifico(c):
    """El filósofo: quitón claro hasta los tobillos y el himatión del reino, cruzado del hombro izquierdo a la cadera y envuelto hasta media pierna; corona de laurel, un rollo abierto y el bastón."""
    k = medidas.de(c)
    larga = dict(pesa="falda", falda=(.585, .500, (.38, .12)))
    corto = G.corto(k, T.lana(BLANCO, dobladillo=0))
    t = G.tunica(k, T.lana(BLANCO, arruga=1.2, gasta=.10, barro=.14, dobladillo=.008, sarga=False, capas=[T.solo_abajo(T.franja(.014, .030, "reino"))]), ruedo=.24, holgura=1.20, vuelo=1.62, manga=.52, puno=.245, brazo=.255, arruga_manga=1.05, escote=(.092, .060, .018), pliegues=(.045, .018), nombre="quiton", **larga).cortar(.0135)
    t.caer(k, encima_de=[corto], aprieta=[(np.abs(t.st[:, 1] - 1.045 - .03) < .018, 1.045, .011, .6, 1.4, .78)], dobla=8e-6, segundos=2.6, separa=.007)
    _hombros(t)
    pano = T.lana("reino", arruga=.0, gasta=.10, dobladillo=.010, sarga=False, capas=[T.franja(.018, .040, T.CREMA)])
    himation = G.falda(k, pano, arriba=1.075, ruedo=.36, vuelo=1.52, holgura=1.26, infla=.06, pliegues=(.055, .016), corte=lambda u: .17 * float(suave(.30, .62, u)) + .06 * float(suave(.8, 1.0, u)), encima_de=[corto, t], nombre="himation", peso=.42, dobla=1.2e-5, importa=1.2, **larga)
    lienzo = T.pano_doblado("reino", .034, .0050, "s", gasta=.12)
    vuelta, aro, d = G.faja(k, lienzo, 1.030, 1.110, 3, .012, .9, sobre=[corto, G.SinMangas(t), himation], nombre="vuelta")
    cruza = G.tahali(k, t, lienzo, "i", 1.468, .115, 1.075, .165, .150, .010, .012, nombre="cruzado", importa=1.3)
    cruza.P = cruza.P + normales(cruza.P, cruza.une[cruza.tri], len(cruza.P))[cruza.une] * .004
    campo = himation.capa.copia().tela(*himation.cerrada())
    bronce = T.bronce(T.rgb(.70, .51, .20), canto=.004)
    cuelga = [Q.astrolabio(aro, d, 212), Q.estuche(aro, d, 150, clase=1), Q.compas(aro, d, 152, clase=2)]
    o = k.J["ojos"]
    vuelta_ = k.anillo(A(0, o[1] + .085, o[2] + .050), A(0, -.16, 1), (0, -1, 0), 60, k.tri("cabeza"), .021)
    laurel = corona_en_punta(vuelta_, vuelta_.mean(0), T.cuero(T.rgb(.24, .30, .10), uso=.6, arruga=.4, semilla=300), .050, 17, .012, .60, .006, nombre="laurel")
    rollos = Q.rollos_a_la_espalda(k, encima_de=[t, cruza])
    return entregar_todo([corto, t, himation, vuelta, cruza] + cuelga + [G.sandalias(k, T.cuero(SUELA), T.cuero(T.rgb(.36, .23, .13))), *rollos, laurel, *Q.rollo(Q.escrito(T.rgb(.72, .63, .42), dibujo="plano")), *Q.baston()], c, (5600, 1600, 430))


CON_CASCO = dict(persona=1, muestra=("muslo",), pelo_hasta=(1.560, -.8), piel_hasta=(1.50, -6), adornos=False)
OFICIO = dict(persona=1, muestra=("muslo",), adornos=False, pelo_hasta=(1.676, .16))
ASPECTOS = {"soldado": dict(persona=1, maneras=("escudo_arma",), muestra=("muslo",), pelo_hasta=(1.525, -.8), piel_hasta=(1.26, -6), adornos=False, prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto"), muestra=("muslo",), prendas=aldeano),
            "general": CON_CASCO | dict(maneras=("escudo_arma",), prendas=general),
            "rey": CON_CASCO | dict(maneras=("asta", "dos"), prendas=rey),
            "constructor": OFICIO | dict(maneras=("tablon", "martillo", "suelto"), prendas=constructor),
            "minero": OFICIO | dict(maneras=("hombro", "pico", "suelto"), prendas=minero),
            "obrero": dict(persona=1, muestra=("muslo",), adornos=False, maneras=("tenazas", "martillo", "suelto"), prendas=obrero),
            "cientifico": dict(persona=1, adornos=False, maneras=("rollo", "suelto"), prendas=cientifico)}
