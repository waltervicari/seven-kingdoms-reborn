"""La ropa de los zulúes, como en su lámina, su ícono y su dibujo del mapa de 1997; los materiales son los de los nguni del siglo XIX: cuero de buey, colas y tiras de
piel, plumas, cuentas y latón. El rey y el general salen de sus íconos: la piel gris en la cabeza, los dos arcos
naranja y las plumas verdeazules; la vincha gorda de piel con la banda ocre. Los oficios, de la época: herreros, mineros, techadores y el sabio de los cuernos. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import fundas as F
import guardarropa as G
import herramientas as Q
import maya as J
import medidas
import telas as T
from entrega import entregar_todo, normales

LEONADO, PARDO, CREMA = T.rgb(.72, .49, .22), T.rgb(.42, .26, .13), T.rgb(.74, .65, .49)
Z = 1.040                                                                        # la cintura


def _corto(k):
    """Un taparrabo de cuero oscuro debajo del faldellín: al caer o al dar un paso largo no se ve un hueco."""
    cuero = T.cuero(T.rgb(.17, .115, .08))
    p = G.calzas(k, cuero, abajo=.735, arriba=.985, hueco=.006, ancho=1.04, arruga=1.0, peso=.8, dobla=1e-4, nombre="piernas", borra=())
    aro = k.anillo(np.array([0, 0, .865]), (0, 0, 1), (0, -1, 0), 20, k.tri("cadera", "muslo"), .004)      # y entre las dos piernas, un fondo: si no, tirado en el suelo se le ve el revés del manto
    fondo = F.grilla("fondo", np.array([aro.mean(0) + (aro - aro.mean(0)) * f - [0, 0, .03 * (1 - f)] for f in (0, .5, 1)]), cuero, True, (False, False), dobladillo=0)
    return F.unir("corto", [p, fondo], borra=(), importa=.5)


def _gorro(k):
    """Redondo, oscuro y ceñido, de cordón engrasado, con la banda del color del reino."""
    o, baja, incl = k.J["ojos"], .056, .13
    g = G.casco(k, T.soga(), ((1.0, .0), (1.035, .016), (1.03, .040), (.95, .058), (.72, .069), (0, .072)), .0145, baja, incl, nombre="gorro", dobladillo=.008, importa=2.2)
    q = g.P.reshape(16, 41, 3)[:, :-1]                                          # la banda, apoyada en el gorro mismo
    i = np.arange(16)
    alto = q[:, 0, 2] - q[0, 0, 2]
    f = np.interp(.0135, alto, i)
    aro = q[int(f)] * (1 - f % 1) + q[int(f) + 1] * (f % 1)
    n = medidas.unidad((aro - aro.mean(0)) * [1, 1, 0])
    b = F.cinta("banda", aro + n * .0004, n, .025, .0024, T.lana("reino", hilo=.0060, dobladillo=0, gasta=.10), True, .35, pesa="cabeza", importa=1.6, niveles=4)
    return [g, b]


def soldado(c):
    k = medidas.de(c)
    corto = _corto(k)
    falda = G.falda(k, T.pelaje(T.rgb(.34, .225, .135), .030, capas=[T.fruncido()]), arriba=Z, ruedo=.665, vuelo=1.30, holgura=1.03, pesa="faldellin", encima_de=[corto], nombre="falda", peso=.9, dobla=1e-4, pliegues=(.12, .004), grueso=.006)
    tiras = G.falda_de_tiras(k, T.tiras([("reino", .76, "piel"), (LEONADO, .13, "piel"), (PARDO, .11, "piel")], raiz=(T.rgb(.20, .13, .09), .016)), arriba=Z, largo_=.315, tiras=30, vuelo=1.38, pesa="faldellin", encima_de=[corto, falda], nombre="tiras")
    piel = G.piel_colgada(k, T.cuero_de_vaca(T.rgb(.74, .63, .45), T.rgb(.60, .46, .29), cuanto=.60, escala=9, orilla=.004, pelo_=2.4), ((0, .036), (.10, .052), (.22, .061), (.33, .046), (.42, .013)), 180, Z + .002, encima_de=[corto, falda, tiras], nombre="piel", pesa="faldellin", grueso=.007, importa=1.3)
    colas = [G.falda_de_tiras(k, T.tiras([(LEONADO, 1.0, "piel")], semilla=163 + i), arriba=Z + .004, largo_=.37, tiras=4, corte=.12, vuelo=1.20, suelto=.18, semilla=8 + i, desde=a - .042, hasta=a + .042, encima_de=[corto, falda, tiras], nombre="colas_" + l, pesa="faldellin", niveles=2) for i, (l, a) in enumerate((("d", .265), ("i", .735)))]
    cinto, aro, d = F.cincha("cinto", tiras.capa.copia().tela(*tiras.cerrada()), Z - .002, .030, T.cuentas((T.rgb(.84, .82, .77), T.rgb(.60, .58, .55), T.rgb(.10, .09, .09)), .0075))
    collares = []                                                                # se apoyan en la pechera, que se pinta cuando ya están
    pechera = G.pechera_de_tiras(k, T.tiras([("reino", .72, "pluma"), (LEONADO, .18, "piel"), (PARDO, .10, "pluma")], capas=[T.debajo_de(collares)]), largo_=.40, hombro=.085, tiras=13, encima_de=[falda, tiras, cinto], nombre="pechera", importa=1.35)
    cuello = G.pechera_de_tiras(k, T.tiras([("reino", .76, "pluma"), (LEONADO, .24, "piel")], semilla=161, raiz=(T.rgb(.45, .30, .15), .014), capas=[T.debajo_de(collares)]), largo_=.245, hombro=.045, tiras=11, corte=.26, semilla=4, cuello=.285, encima_de=[falda, tiras, cinto, pechera], nombre="cuello", importa=1.35)
    oro = T.acero(T.ORO, abolla=.25, oxido=.10, rug=.30)
    collares += [G.collar(k, oro, 1.486, .090, .0056, nombre="collar", encima_de=[pechera, cuello]), G.collar(k, oro, 1.480, .200, .0062, pico=1.35, abre=80, nombre="collar_largo", encima_de=[pechera, cuello])]
    brazos = G.aros(k, oro, "brazo", .80, 3, .0066, nombre="brazales", niveles=2)
    esc = G.escudo(G.hoja_larga(ancho=.40), T.cuero_de_vaca(T.rgb(.66, .55, .37), T.rgb(.25, .165, .10), cuanto=.585, escala=6.0, tajos=(.040, .020, .0165, .066, .165, 1.02)), T.cuero_de_vaca(T.rgb(.52, .40, .27), T.rgb(.40, .29, .19), pelo_=.4, semilla=175), T.cuero(T.rgb(.36, .25, .16)), agarre=.58, curva=(.75, .10), fondo=.050, canto=.012, espesor=.017, importa=.9)
    palo = G.palo_de_escudo(k, T.madera(T.rgb(.34, .23, .14)), T.pelaje(T.rgb(.66, .53, .33), .016), agarre=.58, curva=.10, fondo=.050)
    lanza = G.lanza(T.madera(T.rgb(.33, .225, .14)), T.hierro_pardo(), 1.90, 1.0)
    # lo que no llevan todos
    algunos = [G.aros(k, oro, "antebrazo", .90, 2, .0055, nombre="pulseras", clase=1, niveles=2), G.brazalete(k, T.pelaje(CREMA, .045), "pierna", .20, .085, .016, nombre="flecos_pierna", clase=2, niveles=2),
               G.aros(k, oro, "pierna", .92, 2, .0055, nombre="tobilleras", clase=3, niveles=2)]
    return entregar_todo([corto, falda, tiras] + colas + [piel, cinto, pechera, cuello] + collares + [brazos] + algunos + _gorro(k) + [esc, *palo, lanza], c, (5190, 1350, 400))


def aldeano(c):
    k = medidas.de(c)
    corto = _corto(k)
    falda = G.falda(k, T.cuero(T.rgb(.37, .235, .145), dobladillo=.014, uso=.30, arruga=.7, capas=[T.franja(.018, .062, "reino")]), arriba=Z, ruedo=.630, vuelo=1.38, pesa="faldellin", holgura=1.05, encima_de=[corto], nombre="falda", peso=.9, dobla=6e-5, pliegues=(.09, .008), grueso=.005, curva=.03)
    delantal = G.piel_colgada(k, T.cuero_de_vaca(T.rgb(.78, .64, .45), T.rgb(.34, .21, .13), cuanto=.55, escala=8, orilla=.004), ((0, .075), (.12, .085), (.26, .080), (.31, .060)), 180, Z + .002, encima_de=[corto, falda], nombre="delantal", pesa="faldellin", grueso=.006)
    manto = G.mantilla(k, T.cuero("reino", uso=.10, arruga=.6, capas=[T.orla_de_piel()], rug=.80), adelante=.29, separa=.028, encima_de=[falda], nombre="manto", importa=1.2)
    manto.P = manto.P + normales(manto.P, manto.une[manto.tri], len(manto.P))[manto.une] * .008                 # al abrir los brazos, el hombro lo atravesaba
    cinto, aro, d = F.cincha("cinto", falda.capa.copia().tela(*falda.cerrada()), Z + .002, .040, T.cuentas((T.rgb(.86, .83, .76), "reino", T.rgb(.08, .07, .07)), .0085))
    oro = T.acero(T.ORO, abolla=.25, oxido=.12, rug=.32)
    collares = [G.collar(k, T.cuentas((T.rgb(.86, .83, .76), T.rgb(.62, .10, .08)), .0085, lambda j, i: np.floor(j / 5)), 1.486, .055, .0060, nombre="collar"),
                G.collar(k, T.cuentas((T.rgb(.12, .30, .34), T.rgb(.86, .83, .76)), .0085, lambda j, i: np.floor(j / 7)), 1.484, .100, .0060, nombre="collar_2"),
                G.collar(k, oro, 1.480, .165, .0050, pico=1.2, abre=85, nombre="collar_largo")]
    brazos = G.aros(k, oro, "brazo", .84, 2, .0060, nombre="brazales", niveles=2)
    campo = falda.capa.copia().tela(*falda.cerrada())
    algunos = [G.bolsa(campo, aro, d, T.cuero(T.rgb(.33, .22, .13), dobladillo=.008), 240, clase=1), G.vincha(k, T.cuentas((T.rgb(.86, .83, .76), "reino", T.rgb(.08, .07, .07)), .0080), .020, .005, .062, .10, clase=2), G.aros(k, oro, "pierna", .91, 2, .0055, nombre="tobilleras", clase=3, niveles=2)]
    return entregar_todo([corto, falda, delantal, cinto] + collares + [manto, brazos] + algunos + [G.maza(T.madera(T.rgb(.30, .19, .115))), _azagaya()], c, (4900, 1340, 350))


# ================================================================ los que mandan
GRULLA, GRULLA_CLARA, NARANJA = T.rgb(.035, .27, .28), T.rgb(.12, .47, .47), T.rgb(.72, .36, .06)
GRIS_PIEL = T.rgb(.47, .45, .42)
LEOPARDO = dict(fondo=T.rgb(.66, .45, .20), claro=T.rgb(.76, .66, .47), mancha=T.rgb(.075, .05, .035), semilla=340)
A, suave = G.A, medidas.suave
_oro = lambda: T.acero(T.ORO, abolla=.25, oxido=.10, rug=.30)


def _gorro_de_piel(k, perfil, pincel, hueco=.0145, baja=.050, incl=.13, nombre="gorro", **mas):
    """Piel gruesa alrededor de la cabeza: el rulo de los íconos. De una pieza, con la coronilla."""
    return G.casco(k, pincel, perfil, hueco, baja, incl, nombre=nombre, **{"dobladillo": .008, "importa": 1.9} | mas)


def _arcos(k, pincel, alto=.215, sale=.066, radio=.0135, z=.018, nombre="arcos"):
    """Los dos arcos naranja que suben a los costados de la cabeza en el ícono del rey."""
    o, ps = k.J["ojos"], []
    for s in (-1, 1):
        u = np.linspace(0, 1, 13)
        c = A(s * .092, o[1] + .070, o[2] + z) + np.stack([s * (sale * np.sin(np.pi * u) ** .8 - .030 * u), .030 * u, alto * u], 1)
        ps.append(F.tubo(f"arco{s}", c, radio * np.interp(u, (0, .1, .5, 1), (.8, 1, 1.1, .35)), 8, pincel, False, (0, 1, 0), 1.0))
    return F.unir(nombre, ps, pesa="cabeza", dobladillo=0, importa=1.1, niveles=4)


def _rayas(a, b, paso=.030):
    """A rayas a lo largo de lo que sea."""
    base = T.lana(a, dobladillo=0, sarga=False)

    def pintar(L):
        base(L)
        v = L.t if np.ptp(L.prenda.st[:, 1]) > np.ptp(L.prenda.st[:, 0]) else L.s
        x = np.mod(v / paso, 1)
        L.h += .0016 * np.abs(np.sin(np.pi * v / paso * 2))
        T._tono(L, suave(.62, .66, x) * suave(1.0, .96, x), b, .9 + 0 * v, .8)
    return pintar


def _orejeras(k, pincel, largo_=.185, ancho=.058, z=.020, niveles=3):
    """Las tiras de piel que bajan de la vincha junto a las mejillas."""
    o, t = k.J["ojos"], []
    for s in (-1, 1):
        x, w = medidas.unidad(A(s, -.45, 0)), np.linspace(0, 1, 7)
        c = A(s * .090, o[1] + .052, o[2] + z)
        cam = c + np.stack([s * (.006 + .018 * w ** 1.5), -.010 * w, -largo_ * w], 1)
        t.append(F.cinta(f"orejera{s}", cam, x, ancho * np.array([.7, .9, 1, 1.05, 1.0, .85, .35]), .011, pincel, bombeo=.3))
    return F.unir("orejeras", t, pesa="cabeza", dobladillo=0, importa=1.2, niveles=niveles)


def _garras(k, sobre, n=24, largo_=.050):
    """El collar de garras de leopardo de los jefes, sobre la orilla de lo que lleva en los hombros."""
    p = J.cuentas_grandes(k, T.pedernal(T.rgb(.72, .67, .55)), sobre, cae=.115, radio=.0155, n=20, importa=1.4, nombre="cuentas_de_hueso")
    q = J.cuentas_grandes(k, T.cuentas((T.rgb(.62, .10, .08), NARANJA, T.rgb(.08, .07, .07)), .012, lambda i, j: np.mod(np.floor(j / 4), 3)), sobre, cae=.165, radio=.012, n=26, nombre="cuentas_de_color")
    return [p, q]


def rey(c):
    """El ícono: el gorro de piel gris, los dos arcos naranja, las plumas verdeazules, la piel moteada junto a la cara y las rayas naranja del cuello. Con el manto del reino orlado de leopardo hasta la rodilla."""
    k = medidas.de(c)
    leo = J.jaguar(**LEOPARDO)
    corto = _corto(k)
    falda = G.falda(k, leo, arriba=Z, ruedo=.60, vuelo=1.32, holgura=1.04, pesa="faldellin", encima_de=[corto], nombre="falda", peso=.9, dobla=8e-5, pliegues=(.12, .005), grueso=.006)
    colas = G.falda_de_tiras(k, T.tiras([("reino", .55, "piel"), (T.rgb(.74, .68, .56), .45, "piel")], raiz=(T.rgb(.20, .13, .09), .016)), arriba=Z, largo_=.30, tiras=26, vuelo=1.36, pesa="faldellin", encima_de=[corto, falda], nombre="tiras", desde=.20, hasta=.80)
    delante = G.piel_colgada(k, J.jaguar(**LEOPARDO | dict(claro=T.rgb(.80, .73, .58), semilla=344)), ((0, .060), (.12, .075), (.30, .070), (.42, .045), (.50, .012)), 180, Z + .002, encima_de=[corto, falda, colas], nombre="piel", pesa="faldellin", grueso=.007, importa=1.2)
    faja, aro, d = G.faja(k, T.cuentas((T.rgb(.84, .82, .77), "reino", NARANJA), .0105), 1.012, 1.080, 1, .006, 0, sobre=[corto, falda, colas, delante], nombre="cinto")
    manto = J.manto_real(k, T.cuero("reino", uso=.10, arruga=.5, rug=.82, capas=[T.franja(.055, .066, NARANJA), T.orla_de_piel(.050, T.rgb(.74, .67, .53))]), 1.00, encima_de=[falda, colas, delante, faja], separa=.016, peso=.7, dobla=4e-5)
    J._afuera(manto, .010)
    hombros = G.esclavina(k, leo, alto=.185, cuello=.32, vuelo=.80, encima_de=[manto], nombre="hombros", grueso=.009, importa=1.4)
    J._afuera(J._tieso(k, hombros, [manto], 2e-4), .007)
    collares = _garras(k, [manto, hombros])
    oro = _oro()
    brazos = G.aros(k, oro, "brazo", .80, 4, .0068, nombre="brazales", niveles=2)
    munecas = G.canon(k, oro, ((.62, .004), (.63, .012), (.70, .009), (.78, .012), (.86, .009), (.94, .012), (.95, .004)), "antebrazo", nombre="munequeras")
    piernas = G.brazalete(k, T.pelaje(T.rgb(.76, .71, .60), .050), "pierna", .20, .10, .018, nombre="flecos_pierna")
    tobillos = G.aros(k, oro, "pierna", .92, 3, .0060, nombre="tobilleras", niveles=2)
    gorro = _gorro_de_piel(k, ((1.0, .0), (1.13, .014), (1.17, .040), (1.12, .068), (.90, .090), (.55, .100), (0, .102)), T.pelaje(GRIS_PIEL, .018, semilla=350))
    aro_oro = diadema_sobre(k, oro)
    arcos = _arcos(k, _rayas(NARANJA, T.rgb(.12, .07, .04), .026))
    orejeras = _orejeras(k, J.jaguar(**LEOPARDO | dict(paso=.034, semilla=348)))
    plumas = J.abanico(k, J.pluma((GRULLA, T.rgb(.70, .66, .57), GRULLA_CLARA), T.rgb(.045, .04, .04), 13, .14), 13, (.36, .24), -88, 88, z=.075, y=.120, echa=22, curva=.12)
    cortas = J.abanico(k, J.pluma(("reino",), T.rgb(.74, .70, .60), 9, .14), 9, (.215, .16), -56, 56, z=.075, y=.095, echa=14, curva=.05, nombre="penacho_corto", importa=1.3)
    lanza = G.lanza(T.corteza(T.rgb(.17, .10, .065)), T.oro(T.rgb(.72, .52, .18)), 1.95, 1.0, .0140, (.42, .105))
    o = G._origen("espada")
    borla = F.secciones("borla", [o + A(0, 0, .51 - q) for q in (-.012, -.010, .0, .05, .10, .12)], [A(1, 0, 0)] * 6, [A(0, 1, 0)] * 6, [(q, q) for q in (.012, .020, .025, .036, .042, .020)], 12, pincel=T.pelaje("reino", .03), pesa="espada", dobladillo=0, niveles=4, importa=.8)
    return J.sin_brazos(entregar_todo([corto, falda, colas, delante, faja, manto, hombros, *collares, brazos, munecas, piernas, tobillos, gorro, aro_oro, orejeras, arcos, plumas, cortas, lanza, borla], c, (5100, 1470, 400)), al_pecho=.55)


def diadema_sobre(k, pincel, z=.030):
    """El aro de oro que ciñe la piel del gorro."""
    o = k.J["ojos"]
    a = k.anillo(A(0, o[1] + .085, o[2] + .050 + z), A(0, -.13, 1), (0, -1, 0), 36, k.tri("cabeza"), .0145)
    m = a.mean(0)
    n = medidas.unidad((a - m) * [1, 1, 0])
    a = m + (a - m) * [1.175, 1.175, 1]
    return F.cinta("aro_de_oro", a, n, .020, .0050, pincel, True, .4, pesa="cabeza", niveles=2)


def _lonjas_del_reino(tajos):
    """Capa: las lonjas del escudo, del color del reino, como en el dibujo del mapa."""
    sep, an, al, cada, z0, z1 = tajos

    def capa(L, luz):
        i = np.clip(np.round((L.t - z0) / cada), 0, round((z1 - z0) / cada))
        d = np.maximum(np.abs(np.abs(L.s) - sep) - an, np.abs(L.t - z0 - i * cada) - al)
        T._tono(L, suave(.0015, -.0015, d), "reino", luz, .8)
    return capa


def general(c):
    """El ícono: el rulo gordo de piel gris, encima la banda ocre con su piedra verdeazul, y las plumas a los costados. Pechera y colas del reino, leopardo al hombro, y el escudo claro de los jefes con las lonjas del reino."""
    k = medidas.de(c)
    corto = _corto(k)
    falda = G.falda(k, T.pelaje(T.rgb(.27, .18, .11), .030, capas=[T.fruncido(), T.franja(-.01, .060, "reino")]), arriba=Z, ruedo=.655, vuelo=1.30, holgura=1.03, pesa="faldellin", encima_de=[corto], nombre="falda", peso=.9, dobla=1e-4, pliegues=(.12, .004), grueso=.006)
    tiras = G.falda_de_tiras(k, T.tiras([("reino", .78, "piel"), (T.rgb(.74, .68, .56), .22, "piel")], raiz=(T.rgb(.20, .13, .09), .016)), arriba=Z, largo_=.345, tiras=30, vuelo=1.38, pesa="faldellin", encima_de=[corto, falda], nombre="tiras")
    piel = G.piel_colgada(k, J.jaguar(**LEOPARDO), ((0, .050), (.10, .066), (.24, .070), (.35, .050), (.43, .013)), 180, Z + .002, encima_de=[corto, falda, tiras], nombre="piel", pesa="faldellin", grueso=.007, importa=1.2)
    cinto, aro, d = F.cincha("cinto", G._con(k, [corto, falda, tiras, piel]), Z, .040, T.cuentas((T.rgb(.84, .82, .77), NARANJA, T.rgb(.10, .09, .09)), .0085))
    pechera = G.pechera_de_tiras(k, T.tiras([("reino", .74, "pluma"), (T.rgb(.74, .68, .56), .26, "piel")]), largo_=.40, hombro=.085, tiras=13, encima_de=[falda, tiras, cinto], nombre="pechera", importa=1.2)
    manto = G.mantilla(k, J.jaguar(**LEOPARDO, capas=[T.franja(-.01, .034, "reino")]), adelante=.17, atras=.50, separa=.085, encima_de=[falda, tiras, cinto, pechera], nombre="leopardo", importa=1.3, grueso=.007)
    J._afuera(manto, .008)
    collares = _garras(k, [pechera, manto])[:1]
    oro = _oro()
    brazos = G.aros(k, oro, "brazo", .80, 3, .0066, nombre="brazales", niveles=2)
    munecas = G.canon(k, T.cuero("reino", dobladillo=.006), ((.50, .004), (.51, .010), (.70, .009), (.92, .010), (.94, .005)), "antebrazo", nombre="munequeras")
    piernas = G.brazalete(k, T.pelaje(T.rgb(.76, .71, .60), .045), "pierna", .20, .090, .017, nombre="flecos_pierna")
    # el rulo y, adentro, la banda ocre que sube
    gorro = _gorro_de_piel(k, ((1.0, .0), (1.15, .010), (1.24, .026), (1.22, .044), (1.08, .056), (1.02, .060), (1.03, .098), (.98, .104), (.60, .106), (0, .104)), _rulo_y_banda())
    o = k.J["ojos"]
    joya = F.secciones("joya", [A(0, o[1] + y, o[2] + .134) for y in (-.040, -.038, -.032, -.026, -.0)][::-1], [A(1, 0, 0)] * 5, [A(0, 0, 1)] * 5, [(w, w * 1.25) for w in (.014, .014, .012, .007, .001)], 9, pincel=J.jade(GRULLA_CLARA), pesa="cabeza", dobladillo=0, niveles=2, importa=.6)
    penacho = [J.abanico(k, J.pluma((GRULLA, GRULLA_CLARA), T.rgb(.05, .045, .04), 4, .15), 4, (.25, .25), *g, pie=.080, z=.075, y=.085, echa=10, curva=.05, nombre=n, importa=1.2) for n, g in (("plumas_d", (-78, -30)), ("plumas_i", (30, 78)))]
    alta = J.abanico(k, J.pluma(("reino",), T.rgb(.74, .70, .60), 3, .16), 3, (.30, .27), -17, 17, pie=.060, z=.085, y=.120, echa=14, curva=.07, nombre="plumas_del_reino", importa=1.1)
    tajos = (.042, .024, .021, .078, .165, 1.02)
    esc = G.escudo(G.hoja_larga(ancho=.42), T.cuero_de_vaca(T.rgb(.72, .68, .58), T.rgb(.34, .27, .13), cuanto=.66, escala=4.2, tajos=tajos, capas=[_lonjas_del_reino(tajos)]), T.cuero_de_vaca(T.rgb(.52, .40, .27), T.rgb(.40, .29, .19), pelo_=.4, semilla=175), J.jaguar(**LEOPARDO), agarre=.58, curva=(.75, .10), fondo=.050, canto=.016, espesor=.017, importa=.9)
    palo = G.palo_de_escudo(k, T.madera(T.rgb(.34, .23, .14)), J.jaguar(**LEOPARDO | dict(paso=.03)), agarre=.58, curva=.10, fondo=.050)
    lanza = G.lanza(T.madera(T.rgb(.20, .125, .08)), T.hierro_pardo(T.rgb(.44, .42, .38)), 1.92, 1.0, .0135, (.44, .108))
    return entregar_todo([corto, falda, tiras, piel, cinto, pechera, manto, *collares, brazos, munecas, piernas, gorro, joya, *penacho, alta, esc, *palo, lanza], c, (5150, 1470, 400))


def _rulo_y_banda():
    piel, tela = T.pelaje(GRIS_PIEL * .92, .018, semilla=352), T.pano_doblado(T.rgb(.56, .36, .13), .016, .0022, "s")

    def pintar(L):
        campos = ("h", "color", "rug", "metal", "reino", "tinte")
        ini = {q: getattr(L, q).copy() for q in campos}
        tela(L)
        a = {q: getattr(L, q).copy() for q in campos}
        for q in campos:
            setattr(L, q, ini[q].copy())
        piel(L)
        m = suave(.300, .316, T._alto(L))
        for q in campos:
            v = getattr(L, q)
            w = m[..., None] if v.ndim == 3 else m
            setattr(L, q, v * (1 - w) + a[q] * w)
    return pintar


# ================================================================ los oficios
def _azagaya():
    """La jabalina corta de los que no son soldados: sólo se ve al tirarla ("jabalina_oficio"), y va en el hueso de la ballesta, porque en la mano llevan la herramienta."""
    p = G.lanza(T.madera(T.rgb(.33, .225, .14)), T.hierro_pardo(), 1.50, .72, .0115, (.24, .062), nombre="azagaya", importa=.45)
    p.P = p.P - G._origen("espada") + G._origen("ballesta")
    p.pesa = "ballesta"
    return p


PAJA_ = T.rgb(.60, .47, .24)


def _faldellin(k, pincel, ruedo=.640, **mas):
    corto = _corto(k)
    return [corto, G.falda(k, pincel, **{"arriba": Z, "ruedo": ruedo, "vuelo": 1.36, "pesa": "faldellin", "holgura": 1.05, "encima_de": [corto], "nombre": "falda", "peso": .9, "dobla": 6e-5, "pliegues": (.09, .008), "grueso": .005, "curva": .03} | mas)]


def constructor(c):
    """El que hace las chozas: sombrero de paja, capita y faldellín del reino, el rollo de soga y la azuela al cinto, el haz de varas al hombro."""
    k = medidas.de(c)
    abajo = _faldellin(k, T.cuero("reino", dobladillo=.014, uso=.25, arruga=.7, capas=[T.franja(.016, .034, T.rgb(.76, .70, .56))]))
    delantal = G.piel_colgada(k, T.cuero_de_vaca(T.rgb(.70, .56, .38), T.rgb(.34, .21, .13), cuanto=.60, escala=8, orilla=.004), ((0, .080), (.14, .092), (.28, .085), (.34, .060)), 180, Z + .002, encima_de=abajo, nombre="delantal", pesa="faldellin", grueso=.006)
    cinto, aro, d = F.cincha("cinto", G._con(k, [*abajo, delantal]), Z + .002, .044, T.correa(T.rgb(.27, .16, .095)), importa=1.2)
    hierro = Q.hierro_usado(T.rgb(.25, .24, .225))
    soga = T.soga(T.rgb(.58, .46, .27), aro=.010, vuelta=.020, brillo=.2)
    cuelga = Q.cinto_de_herramientas(aro, d, T.cuero(T.rgb(.33, .22, .13), dobladillo=.008), Q.cabo_usado(), hierro, soga, campo=G._con(k, [*abajo, delantal]))
    capita = G.esclavina(k, T.cuero("reino", uso=.15, arruga=.5, rug=.80, capas=[T.orla_de_piel(.022)]), alto=.150, cuello=.32, vuelo=.74, nombre="capita", grueso=.006, importa=1.1)
    J._afuera(capita, .008)
    brazos = G.aros(k, _oro(), "brazo", .84, 2, .0060, nombre="brazales", niveles=2)
    gorro = G.sombrero(k, T.paja(PAJA_), copa=.075, punta=.030, ala=.090, cae=.030, baja=.056, nombre="sombrero", importa=1.7)
    varas = Q.canas(T.corteza(T.rgb(.40, .29, .17), hilo=.10), cuantas=5, radio=.021, nudos=.46, nombre="varas")
    return entregar_todo([*abajo, delantal, cinto, *cuelga, capita, brazos, gorro, *Q.maza_de_madera(zunchos=False), *varas, _azagaya()], c, (4900, 1450, 380))


def minero(c):
    """El que saca el hierro: gorro de cuero, piel de buey a la espalda, todo con polvo rojo; faja y pañuelo del reino, canasto y pico."""
    k = medidas.de(c)
    polvo = Q.polvo(T.rgb(.52, .36, .25), .50)
    abajo = _faldellin(k, T.cuero(T.rgb(.25, .16, .10), dobladillo=.014, uso=.5, arruga=1.0, capas=[T.franja(.020, .058, "reino"), polvo]), .650)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .018, .0020, "s", capas=[Q.polvo(T.rgb(.52, .36, .25), .24)]), .985, 1.080, 4, .008, .9, sobre=abajo)
    punta = G.colgante(k, T.lana("reino", dobladillo=.012, capas=[polvo]), 180, .17, 1.03, .42, .19, encima_de=[*abajo, faja], nombre="punta", cruza=.17)
    hierro = Q.hierro_usado(T.rgb(.25, .24, .225))
    cuelga = [G.bolsa(G._con(k, [*abajo, faja]), aro, d, T.cuero(T.rgb(.33, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(None, hierro, largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    cuero = G.mantilla(k, T.cuero_de_vaca(T.rgb(.56, .43, .29), T.rgb(.23, .145, .09), cuanto=.50, escala=6, orilla=.006, capas=[polvo]), adelante=.20, atras=.36, separa=.060, encima_de=[*abajo, faja], nombre="cuero_de_hombros", importa=1.1)
    J._afuera(cuero, .008)
    pano = G.esclavina(k, T.lana("reino", dobladillo=.010, capas=[Q.polvo(T.rgb(.55, .40, .29), .30)]), alto=.105, cuello=.31, vuelo=.60, encima_de=[cuero], nombre="panuelo", importa=1.1)
    J._afuera(pano, .005)
    cesto = Q.canasto(k, Q.mimbre(T.rgb(.55, .42, .24)), Q.mineral(T.rgb(.33, .20, .15), T.rgb(.48, .20, .10)), encima_de=[*abajo, faja, cuero, pano])
    gorro = J._panuelo(k, T.cuero(T.rgb(.30, .185, .11), dobladillo=.008, uso=.8, arruga=1.2, capas=[polvo]), .100, .0145, False, nombre="gorro")
    return entregar_todo([*abajo, faja, punta, *cuelga, cuero, pano, *cesto, gorro, *Q.pico(None, hierro), _azagaya()], c, (4950, 1450, 380))


def obrero(c):
    """El herrero, el oficio más respetado: brazos al aire, delantal de cuero con peto, faldellín y vincha del reino, aros de cobre; mazo y tenazas."""
    k = medidas.de(c)
    abajo = _faldellin(k, T.cuero("reino", dobladillo=.014, uso=.25, arruga=.7, capas=[T.franja(.016, .030, T.rgb(.76, .70, .56))]), .630, vuelo=1.32, cruza=.12)
    delantal, tira = Q.delantal(k, Q.cuero_de_fragua(T.rgb(.44, .30, .18)), sobre=abajo, peto=.290, arriba=1.345, ruedo=.50)
    J._afuera(delantal, .006)
    campo = G._con(k, [*abajo, delantal])
    cinto, aro, d = F.cincha("cinto", campo, Z + .004, .040, T.cuentas((T.rgb(.86, .83, .76), "reino", T.rgb(.08, .07, .07)), .0085))
    cuelga = [G.punta_de_cinto(campo, aro, d, T.lana("reino", dobladillo=.006, capas=[T.franja(.012, .022, T.CREMA)]), 14, .28, .080, nombre="punta_de_faja")]
    cuello = G.esclavina(k, T.cuero("reino", uso=.10, arruga=.4, rug=.80, capas=[T.franja(0, .012, T.rgb(.76, .70, .56))]), alto=.115, cuello=.32, vuelo=.62, nombre="cuello", encima_de=[delantal])
    J._afuera(cuello, .007)
    cobre = T.bronce(T.rgb(.62, .33, .17), canto=0)
    brazos = G.aros(k, cobre, "brazo", .80, 3, .0066, nombre="brazales", niveles=2)
    muneca = G.canon(k, T.cuero("reino", dobladillo=.006), ((.42, .004), (.44, .009), (.62, .008), (.92, .010), (.94, .005)), "antebrazo", nombre="munequeras", importa=1.2)
    vincha = G.canon_de_cabeza(k, T.pano_doblado("reino", .014, .0016, "s"), ((.0, .008), (.002, .0145), (.020, .0185), (.040, .0165), (.042, .010)), baja=.052, importa=1.5)
    return entregar_todo([*abajo, delantal, tira, cinto, *cuelga, cuello, brazos, muneca, vincha, *Q.mazo(), *Q.tenazas(pieza=Q.al_rojo()), _azagaya()], c, (4900, 1450, 380))


def cientifico(c):
    """El sabio que lee los huesos y conoce las hierbas: bonete de piel con cuernos, manto largo de pieles cosidas, collar de plumas del reino, calabazas y estuches al cinto; lee una piel pintada."""
    k = medidas.de(c)
    corto = _corto(k)
    t = G.tunica(k, T.cuero_de_vaca(T.rgb(.62, .52, .37), T.rgb(.33, .215, .13), cuanto=.60, escala=4.5, orilla=.006, capas=[T.franja(.055, .135, "reino"), T.franja(.150, .160, T.rgb(.76, .70, .56)), T.orla_de_piel(.040, T.rgb(.72, .64, .48))]), ruedo=.27, holgura=1.20, vuelo=1.62, manga=.46, puno=.235, brazo=.250, pliegues=(.08, .012), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("torso", "muslo")).cortar(.0135)
    t.caer(k, encima_de=[corto], aprieta=[(np.abs(t.st[:, 1] - Z - .04) < .018, Z, .012, .6, 1.4, .84)], dobla=2.5e-5, peso=.5, segundos=2.6)
    campo = G._con(k, [corto, G.SinMangas(t)])
    cinto, aro, d = F.cincha("cinto", campo, Z, .044, T.cuentas((T.rgb(.86, .83, .76), "reino", T.rgb(.08, .07, .07)), .0095))
    calabaza = T.corteza(T.rgb(.58, .40, .19), hilo=.3)
    cuelga = [G.calabaza(campo, aro, d, calabaza, T.madera(T.rgb(.25, .16, .10)), 112, .15, .040), G.bolsa(campo, aro, d, T.pelaje(T.rgb(.60, .50, .35), .02), 222, .115, .135), Q.estuche(aro, d, 146, T.pedernal(T.rgb(.72, .67, .55)), nombre="cuerno_de_polvos")]
    colas = G.pechera_de_tiras(k, T.tiras([("reino", .78, "pluma"), (T.rgb(.74, .68, .56), .22, "piel")]), largo_=.30, hombro=.120, tiras=13, encima_de=[corto, t, cinto], nombre="pechera", importa=1.2)
    J._afuera(colas, .004)
    collares = _garras(k, [t, colas])
    gorro = _gorro_de_piel(k, ((1.0, -.004), (1.10, .012), (1.15, .036), (1.08, .066), (.88, .094), (.50, .112), (0, .116)), T.pelaje(T.rgb(.42, .29, .17), .030, capas=[lambda L, luz: T._tono(L, suave(.06, .08, T._alto(L)) * suave(.24, .22, T._alto(L)), "reino", luz, .85)]))
    o = k.J["ojos"]
    aro_c = gorro.P.reshape(16, 41, 3)[7, :-1]
    cuernos, anillos = G.cuernos(k, T.cuerno(), _oro(), aro_c, aro_c.mean(0), alto=.150, sale=.085, radio=.0205, z=.012, niveles=4)
    piel = Q.rollo(Q.escrito(T.rgb(.62, .47, .29), T.rgb(.27, .08, .05), .032), T.corteza(T.rgb(.30, .19, .11)), alto=.25, ancho=.31)
    brazos = G.aros(k, _oro(), "antebrazo", .86, 3, .0058, nombre="pulseras", niveles=2)
    return entregar_todo([corto, t, cinto, *cuelga, colas, *collares, brazos, gorro, cuernos, anillos, *piel, *Q.baston(puno=T.pedernal(T.rgb(.72, .67, .55))), _azagaya()], c, (5650, 1540, 420))


CON_GORRO = dict(persona=1, piel="descubierta", pelo_hasta=(1.692, .13))
ASPECTOS = {"soldado": dict(persona=1, maneras=("escudo_largo_asta", "lanza", "jabalina"), prendas=soldado, piel="descubierta", pelo_hasta=(1.692, .13)),
            "aldeano": dict(persona=1, maneras=("libre", "suelto", "jabalina_oficio"), prendas=aldeano, piel="descubierta"),
            "rey": CON_GORRO | dict(maneras=("asta", "lanza", "jabalina"), prendas=rey),
            "general": CON_GORRO | dict(maneras=("escudo_largo_asta", "lanza", "jabalina"), prendas=general),
            "constructor": CON_GORRO | dict(maneras=("tablon", "martillo", "suelto", "jabalina_oficio"), prendas=constructor),
            "minero": CON_GORRO | dict(maneras=("hombro", "pico", "suelto", "jabalina_oficio"), prendas=minero),
            "obrero": dict(persona=1, piel="descubierta", maneras=("tenazas", "martillo", "suelto", "jabalina_oficio"), prendas=obrero),
            "cientifico": dict(persona=1, piel="descubierta", maneras=("rollo", "suelto", "jabalina_oficio"), pelo_hasta=(1.692, .13), prendas=cientifico)}
