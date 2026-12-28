"""La ropa de los chinos. El soldado, como en la lámina, el ícono y el dibujo del mapa de 1997: coraza de chapas cuadradas de cuero y bronce, con hombreras y faldar; cuello,
cinto y puños de lienzo blanco; mangas y pantalón del reino; botas blancas; casco gris con cubrenuca; alabarda de hoja y gancho, y arco. De la época salen los tientos que atan
las chapas (los soldados de terracota, las corazas Song), el casco de gajos remachados y el arco recurvo. El aldeano: chaqueta que cruza sobre la derecha, pantalón ancho con
polainas, zapatos de paño y sombrero de paja. El general, como en su ícono: el casco gris de visera dorada con cubrenuca de malla, el lienzo blanco al cuello y la barba; de la figura
vieja, la coraza de acero atada con cordón rojo, la borla y la capa. El rey, como en el suyo: bigotazo y perilla negros, la frente ceñida de negro, tocado y cuello rojos con oro; y la
corona de tablero con sartas de cuentas. Los oficios, de los que no hay dibujo: ropa de trabajo Song y Ming. 7k-moderno. GPL-3.0-or-later."""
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

BLANCO = T.rgb(.665, .64, .585)
LACA = T.rgb(.34, .13, .075)
A = G.A
Z = 1.045                                                                        # la cintura
ORO, ROJO, NEGRO, TINTA = T.rgb(.68, .49, .17), T.rgb(.50, .075, .050), T.rgb(.060, .055, .060), T.rgb(.13, .125, .15)
CRUDO, PARDO, SUELA = T.rgb(.58, .53, .43), T.rgb(.30, .235, .17), T.rgb(.24, .15, .09)


def _tiro():
    return [G.arco(T.madera(T.rgb(.50, .27, .13)), T.lana(T.CREMA, dobladillo=0)), G.flecha(T.madera(T.rgb(.66, .52, .34)))]


def soldado(c):
    k = medidas.de(c)
    z = 1.045
    botas = G.calzado(k, T.bota_de_lienzo(BLANCO, barro=.10), cana=.415, cuero=.014, punta=.018, nombre="botas")
    tobillo = G.canon(k, T.pano_doblado(BLANCO, .016, .0020, "s", barro=.08), ((.106, -.003), (.114, .009), (.126, .010), (.133, .004), (.142, .010), (.153, .011), (.163, .004), (.172, .007), (.182, -.002)), sobre=botas, nombre="tobillo")
    vuelta = G.canon(k, T.pano_doblado(BLANCO, .016, .0022, "s"), ((.400, .017), (.407, .030), (.425, .036), (.455, .037), (.474, .033), (.482, .020)), nombre="vuelta")
    # el pantalón cae por encima de la vuelta de la bota
    pantalon = G.calzas(k, T.lana("reino", barro=.2, dobladillo=0), hueco=lambda x: np.interp(x, (.47, .50, .58), (.048, .044, .028)), ancho=1.16, arruga=1.10, abajo=.466, arriba=.88, encima_de=[vuelta], nombre="pantalon")
    sayo = G.tunica(k, T.lana("reino", arruga=1.3), ruedo=.66, holgura=1.14, vuelo=1.45, manga=.93, puno=.150, brazo=.225, arruga_manga=1.12, nombre="sayo", pesa="falda", borra=("torso", "brazo")).cortar(.013)
    sayo.caer(k, encima_de=[pantalon], aprieta=[(np.abs(sayo.st[:, 1] - z - .02) < .018, z, .012, .6, 1.3, .80)], dobla=8e-6, segundos=1.9)
    punos = G.canon(k, T.pano_doblado(BLANCO, .022, .0016, "s"), ((.72, .010), (.725, .018), (.80, .022), (.93, .025), (1.03, .026), (1.05, .022), (1.05, .009)), "antebrazo", nombre="punos")
    coraza = G.tunica(k, T.laminas(), ruedo=.80, holgura=1.16, vuelo=1.20, manga=.15, puno=.25, brazo=.25, sisa=.175, escote=(.092, .050, .012), infla=.018, pliegues=(.2, .0), nombre="coraza", pesa="falda", grueso=.009, borra=("torso",)).cortar(.0145)
    coraza.caer(k, encima_de=[pantalon, sayo], aprieta=[(np.abs(coraza.st[:, 1] - z - .01) < .018, z, .016, .4, 1.0, .88)], peso=4, dobla=9e-4, cede=.003, separa=.009, segundos=1.8)
    hombreras = G.hombreras(k, T.laminas(ancho=.046, alto=.055, ribete=None), [sayo, coraza], hasta=.185, bulto=.016, monta=.0045)
    cenidor, aro, d = G.faja(k, T.pano_doblado(BLANCO, .020, .0014, "s"), z - .030, z + .030, 3, .005, .5, sobre=[sayo, coraza], nombre="cenidor")
    campo = coraza.capa.copia().tela(*coraza.cerrada())
    lienzo = T.pano_doblado(BLANCO, .018, .0014, "s")
    puntas = [G.punta_de_cinto(campo, aro, d, lienzo, 206, .20, .040, nombre="punta_1", niveles=2)]
    puntas += [G.punta_de_cinto(campo.copia().tela(*puntas[0].cerrada()), aro, d, lienzo, 211, .14, .040, nombre="punta_2", niveles=2), G.lazo(aro, d, lienzo, 208)]
    cuello = G.rollos(k, T.pano_doblado(BLANCO, .017, .0028), ((1.470, .040, .092, .027, .80), (1.492, .040, .084, .024, .85), (1.514, .046, .074, .018, .85)), [sayo, coraza], nombre="cuello")
    nuca = G.cubrenuca(k, T.acolchado(T.rgb(.47, .45, .415), .036, False, .0045), encima_de=[sayo, coraza, cuello])
    casco = G.casco_gajos(k, T.hierro_gris(T.rgb(.60, .60, .59), 1.0, .36), T.hierro_gris(T.rgb(.70, .69, .665), .4, .32), pincel_ala=T.oro(T.rgb(.66, .56, .40), .3, .42))
    ala = G.alabarda(T.corteza(LACA), T.hierro_gris(T.rgb(.80, .80, .79), .15, .26, 230, .62), T.oro(T.BRONCE))
    return entregar_todo([botas, tobillo, vuelta, pantalon, sayo, punos, coraza, hombreras, cenidor] + puntas + [cuello, nuca, *casco, ala] + _tiro(), c, (7400, 2050, 550))


def aldeano(c):
    k = medidas.de(c)
    z = 1.045
    lienzo, negro = T.rgb(.60, .55, .45), T.rgb(.13, .125, .15)
    pantalon = G.calzas(k, T.lana(lienzo, barro=.30, dobladillo=0, tinte=.9), hueco=lambda x: np.interp(x, (.30, .36, .42, .54, .66, .80), (.023, .032, .034, .025, .010, .004)), ancho=1.18, arruga=1.035, abajo=.30, arriba=.85, nombre="pantalon")
    polainas = G.vendas(k, T.venda(T.rgb(.50, .47, .41), barro=.30), arriba=.335, ancho=.044, hueco=.007, nombre="polainas")
    zapatos = G.calzado(k, T.zapato_de_pano(), cana=.105, cuero=.008, punta=.012)
    camisa = G.esclavina(k, T.lana(BLANCO, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")
    t = G.tunica(k, T.lana("reino", barro=.30, arruga=1.5, gasta=.28, dobladillo=0, capas=[T.franja(-.01, .026, negro)]), ruedo=.64, holgura=1.20, vuelo=1.55, manga=.86, puno=.235, brazo=.255, arruga_manga=1.08, tajo=.84, escote=(.078, .072, .012), pliegues=(.07, .012), nombre="chaqueta", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    t.caer(k, encima_de=[pantalon, camisa], aprieta=[(np.abs(t.st[:, 1] - z - .035) < .018, z, .012, .6, 1.4, .80)], dobla=8e-6, segundos=2.4, separa=.009)
    # la hoja izquierda cruza sobre la derecha y se cierra debajo del brazo derecho
    cruce = [G.banda(t, ((-.080, 1.462), (-.050, 1.415), (-.012, 1.372)), .040, T.lana(negro, dobladillo=0), nombre="solapa_abajo", importa=.8),
             G.banda(t, ((.080, 1.462), (.060, 1.420), (.018, 1.368), (-.045, 1.300), (-.105, 1.215), (-.150, 1.120)), .046, T.lana(negro, dobladillo=0), grueso=.006, nombre="solapa")]
    cenidor, aro, d = G.faja(k, T.pano_doblado(T.rgb(.25, .22, .20), .018, .0014, "s"), z - .034, z + .034, 3, .006, .6, sobre=[t])
    campo = t.capa.copia().tela(*t.cerrada())
    paja = T.paja(T.rgb(.72, .60, .37))
    pardo = T.pano_doblado(T.rgb(.25, .22, .20), .018, .0014, "s")
    cuelga = [G.punta_de_cinto(campo, aro, d, pardo, 158, .27, .042, nombre="punta_1", niveles=2)]
    cuelga += [G.punta_de_cinto(campo.copia().tela(*cuelga[0].cerrada()), aro, d, pardo, 153, .18, .042, nombre="punta_2", niveles=2), G.lazo(aro, d, pardo, 156)]
    algunos = [G.calabaza(campo, aro, d, T.cuero(T.rgb(.58, .37, .17), rug=.45, arruga=.2), T.madera(), 243, clase=1), G.parche(t, .10, .77, .10, .11, T.retazo(T.rgb(.42, .39, .34), barro=.3), -7, clase=2),
               G.parche(t, -.13, .86, .11, .09, T.retazo(T.rgb(.36, .30, .24), barro=.3), 9, "atras", 3, "parche_atras")]
    # el sombrero lo llevan todos: unos el cónico, otros el de ala, y otros echado a la espalda
    chico = dict(dens=.6, importa=.45)                                        # el de ala, más: con pocos triángulos la copa se angosta y de lejos asomaba la cabeza
    algunos += [G.sombrero_conico(k, paja, nombre="sombrero_conico", clase=1, **chico),
                G.sombrero(k, paja, .092, .105, .008, .020, baja=.070, nombre="sombrero_de_ala", clase=2, dens=.6, importa=1.25),
                G.a_la_espalda(k, G.sombrero_conico(k, paja, clase=3, **chico), nombre="sombrero_atras", encima_de=[t, camisa])]
    algunos.append(G.cordon_del_sombrero(k, algunos[-1], T.soga(T.rgb(.40, .10, .07), aro=.008, vuelta=.012, brillo=.2), [t, camisa, *cruce]))
    return entregar_todo([pantalon, polainas, zapatos, camisa, t] + cruce + [cenidor] + cuelga + algunos + [G.garrote(T.corteza(T.rgb(.42, .29, .17)))] + _tiro(), c)


# ---------------------------------------------------------------- piezas del que manda y de los oficios (las japonesas usan varias)
def aro_de_cabeza(k, hueco=.024, baja=.050, inclina=.10, n=48):
    """El contorno por donde apoya un casco: los puntos, su centro y para dónde mira cada uno. El 0 es la frente... o la nuca: ver `frente`."""
    o = k.J["ojos"]
    aro = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, -inclina, 1), (0, -1, 0), n, k.tri("cabeza"), hueco)
    c = aro.mean(0)
    return aro, c, unidad((aro - c) * [1, 1, 0])


def en_la_cara(k, x, z, separa=.004):
    """El punto de la cara que está a ese costado (x) y a esa altura (z), mirándola de frente."""
    r = G._arrimar(k.campo(), A(x, 0, z), A((0, -1, 0)), .30, separa)
    return A(x, -r[0], z)


def bigotes(k, pincel, largo_=.085, perilla=.085, grueso=.0085, nombre="bigotes", **mas):
    """El bigotazo del ícono: sale de debajo de la nariz, da la vuelta a la boca y cuelga a los costados del mentón; y la perilla en punta. Va con la cabeza, así que lo llevan las tres caras."""
    z0 = k.J["ojos"][2] - .062
    ps = []
    for s in (-1, 1):
        p = [en_la_cara(k, s * x, z0 - b, .003) for x, b in ((.002, -.001), (.012, .000), (.023, .005), (.032, .015), (.036, .028))]
        p += [p[-1] + A(s * .003 * q, -.004 * q, -largo_ * q) for q in (.25, .5, .75, 1.0)]
        ps.append(F.tubo(f"guia{s}", p, grueso * A(.70, .95, 1.0, .95, .85, .75, .62, .42, .08), 7, pincel, False, (0, -1, 0), .75))
    m = en_la_cara(k, 0, z0 - .044, .0)
    ps.append(F.secciones("perilla", [m + A(0, -.004 - .010 * q, .004 - perilla * q) for q in (0, .04, .2, .45, .75, 1)], [A(1, 0, 0)] * 6, [A(0, 1, 0)] * 6, [(w, g) for w, g in ((.004, .003), (.012, .007), (.016, .010), (.014, .010), (.008, .007), (.001, .001))], 9, pincel=pincel))
    return F.unir(nombre, ps, **{"pesa": "cabeza", "dobladillo": 0, "importa": 1.4, "niveles": 4} | mas)


def medallones(lugares, color=ORO, semilla=500):
    """Capa: redondeles bordados con el dragón enroscado. lugares: lista de (paño, x, y, radio) del molde."""
    def capa(L, luz):
        for pano, x, y, r in lugares:
            u, v = (L.s - x) / r, (L.t - y) / r
            d, a = np.hypot(u, v), np.arctan2(v, u) / (2 * np.pi)
            v_ = d * 2.05 - a + .075 * np.sin(2 * np.pi * a * 5 + d * 5)               # la espiral del cuerpo, que ondula
            q = np.abs(v_ - np.round(v_))
            cuerpo = suave(.235, .175, q) * suave(.80, .75, d) * suave(.17, .21, d)
            cresta = suave(.34, .27, q) * (np.mod(a * 22 * np.maximum(d, .3), 1) < .5) * suave(.80, .75, d) * suave(.22, .27, d)          # las púas del lomo
            garras = suave(.060, .035, np.abs(np.mod(a * 4 + .13 * np.sin(d * 16), 1) - .5) * np.maximum(d, .1) * 1.6) * suave(.44, .50, d) * suave(.84, .80, d)
            perla = suave(.115, .085, d)
            escama = .72 + .28 * (np.mod(a * 26 * np.maximum(d, .2) + v_ * 2, 1) > .35)
            m = np.maximum.reduce([suave(.040, .026, np.abs(d - .94)), cuerpo, cresta, garras, perla]) * L.en(pano)
            L.h += .0014 * m
            T._tono(L, m, color, luz * escama * 1.05, .50, .22)
    return capa


def _tablero(centro, medio, fondo):
    """La cara de arriba del tablero: negra, con un filete de oro y el dragón enroscado en el medio; por abajo, roja."""
    tela = T.lana(NEGRO, hebra=NEGRO, dobladillo=0, sarga=False, relieve=.3, gasta=0)

    def pintar(L):
        tela(L)
        x, y = L.p[..., 0] / medio, (L.p[..., 1] - centro[1]) / fondo
        luz = T._luz(L, .5)
        arriba = L.n[..., 2] > 0
        T._tono(L, ~arriba * 1.0, ROJO, luz, .8)
        b = np.minimum((1 - np.abs(x)) * medio, (1 - np.abs(y)) * fondo)
        u, v = x * medio / .066, y * fondo / .066
        d, a = np.hypot(u, v), np.arctan2(v, u) / (2 * np.pi)
        q = d * 2.05 - a + .075 * np.sin(10 * np.pi * a + d * 5)
        m = np.maximum.reduce([suave(.0045, .0030, np.abs(b - .030)), suave(.05, .03, np.abs(d - .95)), suave(.25, .18, np.abs(q - np.round(q))) * suave(.80, .75, d) * suave(.17, .21, d), suave(.13, .09, d)]) * arriba
        T._tono(L, m, ORO, luz * 1.05, .5, .22)
    return pintar


def corona_de_tablero(k, sale=(.135, .215), alto=.112, nombre="corona"):
    """La corona imperial: vincha negra en la frente, copa roja con aros y varillas de oro, el tablero encima, volcado hacia adelante, y las sartas de cuentas. Tres prendas."""
    hueco, baja, inc = .023, .050, .10
    aro, c, nor = aro_de_cabeza(k, hueco, baja, inc)
    oro = T.oro(ORO, .2, .30)
    copa = G.casco(k, T.lana(ROJO, dobladillo=0, sarga=False, relieve=.5, gasta=.05), [(1.0, 0), (1.01, .02), (1.0, alto * .6), (.96, alto), (.5, alto + .001), (0, alto + .002)], hueco, baja, inc, libre=False, nombre="copa")
    ps = [F.cinta("negra", aro + nor * .001 + [0, 0, .016], nor, .040, .006, T.lana(NEGRO, hebra=NEGRO, dobladillo=0, sarga=False, relieve=.4, gasta=0), True),
          F.cinta("aro_1", aro + nor * .002 + [0, 0, .042], nor, .012, .0065, oro, True), F.cinta("aro_2", (aro - c) * [.985, .985, 1] + c + [0, 0, alto - .010], nor, .016, .006, oro, True)]
    frente = aro[np.argmin(aro[:, 1])]
    ps.append(F.secciones("placa", [frente + A(0, y, .060) for y in (.006, -.006, -.012, -.013)], [A(1, 0, 0)] * 4, [A(0, 0, 1)] * 4, [(w, w * 1.15) for w in (.026, .026, .018, .002)], 12, pincel=oro))
    v = np.array([aro[:, 1].min() - sale[0] * .55, aro[:, 1].max() + sale[0] * .35])
    z0, vuelca = c[2] + alto + .010, .11
    y = np.linspace(v[0], v[1], 5)
    z = z0 + vuelca * (y - y.mean())
    e = unidad(A(0, 1, vuelca))
    w = sale[1] / 2 * A(1.0, 1.0, .98, .96, .94)
    alza = np.cross(A(1, 0, 0), e)
    cen = [A(0, a, b) for a, b in zip(y, z)]
    tapa = F.secciones("tablero", [cen[0] - e * .002, *cen, cen[-1] + e * .002], [A(1, 0, 0)] * 7, [alza] * 7, [(w[0] * .96, .004), *[(q, .0085) for q in w], (w[-1] * .96, .004)], 16, 9.0, _tablero(cen[2], w[2], abs(y[-1] - y[0]) / 2))
    canto = []
    for yy, zz, ww in ((y[0], z[0], w[0]), (y[-1], z[-1], w[-1])):
        canto.append(F.tubo(f"canto{yy:.2f}", [A(x * ww, yy - .004 * np.sign(y[-1] - yy + 1e-9) * (yy == y[0]), zz) for x in np.linspace(-1, 1, 5)], .0155, 7, oro))
    for s in (-1, 1):
        canto.append(F.tubo(f"lado{s}", [q + A(s * a, 0, 0) for q, a in zip(cen, w)], .0150, 7, oro))
    cuentas = []
    for lado, yy, zz, ww, largo_ in ((0, y[0] - .002, z[0], w[0], .062), (1, y[-1] + .002, z[-1], w[-1], .095)):
        for i, x in enumerate(np.linspace(-.86, .86, 7)):
            t = np.linspace(0, 1, 9)
            cuentas.append(F.tubo(f"sarta{lado}{i}", [A(x * ww, yy, zz - .004 - largo_ * q) for q in t], .0042 * (1 + .45 * np.cos(np.pi * np.arange(9))), 6, T.cuentas((T.rgb(.70, .10, .06), T.rgb(.74, .55, .20), T.rgb(.72, .68, .58)), .014, lambda a, b: (np.floor(b) % 3).astype(int)), False, (0, -1, 0)))
    comun = {"pesa": "cabeza", "dobladillo": 0}
    return [F.unir(nombre, [copa, *ps], **comun | {"importa": 1.7}), F.unir(nombre + "_tablero", [tapa, *canto], **comun | {"importa": 1.7, "niveles": 4}), F.unir(nombre + "_sartas", cuentas, **comun | {"importa": 1.6, "niveles": 2})]


def borla(k, pincel, pincel_base, alto=.150, hueco=.024, baja=.050, copa=.142, ancho=.034, nombre="borla", **mas):
    """El penacho del casco: una caña dorada y la crin teñida, que sube y cae alrededor. copa: dónde termina el casco. Dos prendas."""
    aro, c, nor = aro_de_cabeza(k, hueco, baja)
    o = A(c[0], c[1] + .010, c[2] + copa - .006)
    X, Y = A(1, 0, 0), A(0, 1, 0)
    cana = F.secciones(nombre + "_base", [o + [0, 0, z] for z in (0, .012, .016, .030, .046)], [X] * 5, [Y] * 5, [(r, r) for r in (.017, .017, .009, .010, .016)], 8, pincel=pincel_base, pesa="cabeza", dobladillo=0, niveles=4, importa=.7)
    u = A(0, .06, .22, .45, .68, .86, 1.0)
    r = A(.30, .62, .95, 1.0, .80, .45, .05) * ancho
    crin = F.secciones(nombre, [o + [0, .10 * alto * q * q + .02 * q, .038 + alto * q] for q in u], [X] * 7, [Y] * 7, [(a, a) for a in r], 11, pincel=pincel, **{"pesa": "cabeza", "dobladillo": 0, "niveles": 4, "importa": 1.3} | mas)
    return [crin, cana]


def capa_al_hombro(k, pincel, encima_de, largo_=1.02, ancho=1.10, abre=86, nombre="capa", **mas):
    """La capa del que manda: prendida a los dos hombros, cae por la espalda por encima de las hombreras y deja ver la armadura. abre: hasta cuántos grados de la espalda da la vuelta."""
    from molde import Pano, Prenda
    sh, m = k.J["hombro_i"][2] + .070, .21
    lados = {"abajo": A((-ancho / 2, -largo_), (ancho / 2, -largo_)), "der": A((ancho / 2, -largo_), (m, 0)), "arriba": A((m, 0), (-m, 0)), "izq": A((-m, 0), (-ancho / 2, -largo_))}
    cy = k.J["cuello"][1]

    def poner(st):
        baja = -st[:, 1]
        a = np.radians(abre) * st[:, 0] / (m + (ancho / 2 - m) * baja / largo_)
        r = .140 + .17 * suave(0, .22, baja) + .015 * np.sin(a * 8) * suave(.1, .5, baja)
        return np.stack([-np.sin(a) * r * 1.15, cy + np.cos(a) * r * .95, sh + .030 - .060 * suave(0, .20, baja) - np.clip(baja - .16, 0, None)], 1)
    p = Prenda(nombre, [Pano("capa", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel, **{"pesa": "espalda", "suaviza": 8, "importa": 1.5} | mas).cortar(.0145)
    p.caer(k, encima_de, fija=(p.st[:, 1] > -.012) * 1.0, segundos=2.4, peso=.5, dobla=3e-5, separa=.012)
    p.P = p.P + A(0, 1, 0) * (.062 * suave(-.12, -.55, p.st[:, 1]))[:, None]                          # al andar, el ruedo del sayo la tocaba
    return p


def _abajo(k, pano, barro=.30, arriba=.335, vendas=None, zapatos=None, abajo=.30):
    """El pantalón ancho del aldeano, cerrado entre las piernas (la ropa de trabajo es corta: al caído se le veía por dentro), polainas y zapatos."""
    lana = T.lana(pano, barro=barro, dobladillo=0, tinte=.9)
    p = G.calzas(k, lana, hueco=lambda x: np.interp(x, (.30, .36, .42, .54, .66, .80), (.023, .032, .034, .025, .010, .004)), ancho=1.18, arruga=1.035, abajo=abajo, arriba=.88, nombre="pantalon")
    return [G.con_fondo(k, p, lana), G.vendas(k, T.venda(T.rgb(.50, .47, .41) if vendas is None else vendas, barro=barro), arriba=arriba, ancho=.044, hueco=.007, nombre="polainas"),
            G.calzado(k, zapatos or T.zapato_de_pano(), cana=.105, cuero=.008, punta=.012)]


def _panuelo(k, pincel, alto=.112, baja=.046, hueco=.023, nombre="panuelo", cola=True):
    """El pañuelo atado que tapa el rodete: más alto atrás, con el nudo y las dos puntas en la nuca."""
    p = G.casco(k, pincel, [(1.0, -.004), (1.03, .010), (1.01, alto * .30), (.93, alto * .52), (.76, alto * .73), (.48, alto * .90), (.2, alto * .98), (0, alto)], hueco, baja, .16, nombre="gorro", dobladillo=.008)
    if not cola:
        p.nombre = nombre
        return p
    aro, c, nor = aro_de_cabeza(k, hueco, baja, .16)
    n = aro[np.argmax(aro[:, 1])] + A(0, .008, .010)
    ps = [p, F.secciones("nudo", [n + A(x, 0, 0) for x in (-.022, -.018, 0, .018, .022)], [A(0, 1, 0)] * 5, [A(0, 0, 1)] * 5, [(r, r * 1.2) for r in (.004, .011, .013, .011, .004)], 8, pincel=pincel)]
    for s in (-1, 1):
        ps.append(F.cinta(f"cola{s}", [n + A(s * (.006 + .034 * q), .004 + .016 * q, -.005 - .085 * q) for q in np.linspace(0, 1, 6)], A(0, 1, .25), np.linspace(.018, .040, 6), .003, pincel))
    return F.unir(nombre, ps, pesa="cabeza", dobladillo=.008, importa=1.5, niveles=4)


def _cruzada(t, color, ancho=.044, grueso=.006):
    """El cuello cruzado de la chaqueta, la izquierda sobre la derecha."""
    b = T.lana(color, dobladillo=0)
    return [G.banda(t, ((-.080, 1.462), (-.050, 1.415), (-.012, 1.372)), ancho * .9, b, nombre="solapa_abajo", importa=.8), G.banda(t, ((.080, 1.462), (.060, 1.420), (.018, 1.368), (-.045, 1.300), (-.105, 1.215), (-.150, 1.120)), ancho, b, grueso=grueso, nombre="solapa")]


def _tiro_oficio():
    return [_tiro()[0], Q.flecha(T.madera(T.rgb(.66, .52, .34)))]


def _camisa(k):
    return G.esclavina(k, T.lana(BLANCO, dobladillo=.008), alto=.09, cuello=.23, vuelo=.40, nombre="camisa", pesa="ropa")


def caer(k, t, encima_de, sube=.035, limite=.012, frunce=.80, dobla=8e-6, segundos=2.4, separa=.009, **mas):
    return t.caer(k, encima_de=encima_de, aprieta=[(np.abs(t.st[:, 1] - Z - sube) < .018, Z, limite, .6, 1.4, frunce)], dobla=dobla, segundos=segundos, separa=separa, **mas)


def sacar(p, m):
    """Aparta la prenda ya caída esa cantidad de metros: lo que se le despega al pelo, a un brazo desnudo o a lo que tiene abajo."""
    p.P = p.P + normales(*p.cerrada())[np.unique(p.une, return_inverse=True)[1]] * m
    return p


# ---------------------------------------------------------------- los que mandan
def general(c):
    k = medidas.de(c)
    rojo = T.rgb(.46, .085, .055)
    acero = lambda n, **q: T.laminas(T.rgb(.33, .325, .31), T.rgb(.66, .645, .61), cordon=rojo, semilla=n, **q)
    ribete = dict(ribete=ORO, ancho_ribete=.016)
    botas = G.calzado(k, T.bota_de_lienzo(BLANCO, barro=.10), cana=.415, cuero=.014, punta=.018, nombre="botas")
    grebas = G.canon(k, T.oro(ORO, .3, .32), ((.150, .012), (.160, .026), (.24, .026), (.34, .029), (.40, .035), (.425, .041), (.44, .026)), nombre="grebas", importa=1.2)
    pantalon = G.calzas(k, T.lana("reino", barro=.2, dobladillo=0), hueco=lambda x: np.interp(x, (.47, .50, .58), (.048, .044, .028)), ancho=1.16, arruga=1.10, abajo=.440, arriba=.88, encima_de=[grebas], nombre="pantalon")
    sayo = G.tunica(k, T.lana("reino", arruga=1.3, capas=[T.solo_abajo(T.franja(-.01, .022, ORO))]), ruedo=.60, holgura=1.14, vuelo=1.45, manga=.93, puno=.150, brazo=.225, arruga_manga=1.12, nombre="sayo", pesa="falda", borra=("torso", "brazo")).cortar(.013)
    sayo.caer(k, encima_de=[pantalon], aprieta=[(np.abs(sayo.st[:, 1] - Z - .02) < .018, Z, .012, .6, 1.3, .80)], dobla=8e-6, segundos=1.9)
    punos = G.canon(k, T.oro(ORO, .3, .32), ((.42, .010), (.43, .019), (.60, .017), (.90, .020), (1.00, .027), (1.02, .018)), "antebrazo", sobre=sayo, nombre="brazales", importa=1.2)
    coraza = G.tunica(k, acero(162, **ribete), ruedo=.735, holgura=1.16, vuelo=1.26, manga=.15, puno=.25, brazo=.25, sisa=.175, escote=(.092, .050, .012), infla=.018, pliegues=(.2, .0), nombre="coraza", pesa="falda", grueso=.009, borra=("torso",)).cortar(.0145)
    coraza.caer(k, encima_de=[pantalon, sayo], aprieta=[(np.abs(coraza.st[:, 1] - Z - .01) < .018, Z, .016, .4, 1.0, .88)], peso=4, dobla=9e-4, cede=.003, separa=.009, segundos=1.8)
    # el espejo del pecho: la chapa redonda que sólo llevaban los jefes, con sus dos correas
    espejos = F.unir("espejo", [en_el_pecho(k, coraza, 0, 1.245, .074, "chapa_del_pecho")], pesa="ropa", dobladillo=0, importa=1.3, niveles=4, entera=True)
    hombreras = G.hombreras(k, acero(164, ancho=.046, alto=.055, **ribete), [sayo, coraza], hasta=.215, bulto=.030, monta=.007, laminas=5, importa=1.3)
    faja, aro, d = G.faja(k, T.pano_doblado(rojo, .020, .0014, "s"), Z - .034, Z + .034, 3, .005, .5, sobre=[sayo, coraza], nombre="cenidor")
    campo = coraza.capa.copia().tela(*coraza.cerrada())
    lienzo = T.pano_doblado(rojo, .018, .0014, "s")
    cuelga = [G.hebilla(aro, d, T.oro(ORO, .2, .28), 180, .070, .066), G.punta_de_cinto(campo, aro, d, lienzo, 206, .30, .046, nombre="punta_1", niveles=2), G.punta_de_cinto(campo, aro, d, lienzo, 154, .30, .046, nombre="punta_2", niveles=2)]
    cuello = G.rollos(k, T.pano_doblado(BLANCO, .017, .0028), ((1.470, .040, .092, .027, .80), (1.492, .040, .084, .024, .85), (1.514, .046, .074, .018, .85)), [sayo, coraza], nombre="cuello")
    capa = capa_al_hombro(k, T.lana("reino", dobladillo=0, gasta=.12, capas=[T.franja(-.01, .030, ORO), T.franja(.040, .046, ORO)]), [sayo, coraza, hombreras, cuello], 1.06, 1.16)
    nuca = G.cubrenuca(k, T.laminas(T.rgb(.22, .22, .22), T.rgb(.50, .50, .485), ancho=.034, alto=.040, cordon=rojo, ribete=ORO, ancho_ribete=.012, semilla=166), encima_de=[sayo, coraza, cuello, capa])
    casco = G.casco_gajos(k, T.hierro_gris(T.rgb(.60, .60, .59), .8, .34), T.oro(ORO, .2, .30), pincel_ala=T.oro(T.rgb(.70, .54, .28), .3, .36), visera=.044)
    casco[1].niveles = 4
    ala = G.alabarda(T.corteza(LACA), T.hierro_gris(T.rgb(.80, .80, .79), .15, .26, 230, .62), T.oro(ORO), hoja=(.38, .078), gancho=.215)
    o = G._origen("espada")
    crin = F.secciones("crin", [o + [0, 0, .86 - z] for z in (-.012, .0, .03, .08, .125, .14)], [A(1, 0, 0)] * 6, [A(0, 1, 0)] * 6, [(r, r) for r in (.012, .026, .040, .046, .036, .012)], 9, pincel=T.crin((ROJO * 1.25,)), pesa="espada", dobladillo=0, niveles=4, importa=.9)
    return entregar_todo([botas, grebas, pantalon, sayo, punos, coraza, espejos, hombreras, faja, *cuelga, cuello, capa, nuca, bigotes(k, T.crin((T.rgb(.085, .065, .050),), semilla=512), .012, .050, .0068), *casco, *borla(k, T.crin((ROJO * 1.25,)), T.oro(ORO)), ala, crin] + _tiro(), c, (7100, 1985, 540))


def en_el_pecho(k, sobre, x, z, radio, nombre, pincel=None):
    """Una chapa redonda y abombada, apoyada en lo que lleva puesto en el pecho."""
    campo = G._con(k, [sobre])
    r = G._arrimar(campo, A(x, 0, z), A((0, -1, 0)), .40, .004)[0]
    p = A(x, -r, z)
    g = campo.en(p[None])[1][0]
    e = unidad(g + A(0, -.6, 0))
    l = unidad(np.cross(e, A(0, 0, 1)))
    return F.secciones(nombre, [p + e * q for q in (-.012, .004, .007, .006, .013, .015)], [l] * 6, [np.cross(l, e)] * 6, [(radio * q, radio * q) for q in (1.0, 1.0, .93, .78, .40, .02)], 18, pincel=pincel or T.oro(ORO, .2, .26))


def rey(c):
    k = medidas.de(c)
    lana = T.lana(T.rgb(.50, .45, .36), dobladillo=0)
    calzon = G.con_fondo(k, G.calzas(k, lana, arriba=.88), lana)
    botas = G.calzado(k, T.zapato_de_pano(NEGRO, alto=.030, barro=.03), cana=.300, cuero=.012, punta=.030, nombre="botas")
    oro = T.oro(ORO, .2, .28)
    bordes = [T.franja(-.01, .034, ORO), T.franja(.042, .048, ORO), medallones((("adelante", 0, 1.235, .088), ("atras", 0, 1.235, .100), ("adelante", -.150, .56, .080), ("adelante", .150, .56, .080), ("atras", -.14, .60, .080), ("atras", .14, .60, .080), ("atras", 0, .84, .075)))]
    t = G.tunica(k, T.lana("reino", gasta=.05, arruga=1.2, dobladillo=0, sarga=False, relieve=.7, rug=.62, capas=bordes), ruedo=.135, holgura=1.24, vuelo=1.80, manga=.95, puno=.345, brazo=.275, arruga_manga=1.02, pliegues=(.066, .015), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("torso", "brazo", "muslo")).cortar(.0135)
    caer(k, t, [calzon], dobla=1.4e-5, segundos=2.8)
    sin = G.SinMangas(t, .180)
    faldon = G.colgante(k, T.lana(ROJO, dobladillo=0, sarga=False, relieve=.6, rug=.6, capas=[T.franja(-.01, .016, ORO), T.franja(.022, .026, ORO), medallones((("colgante", 0, -.16, .058), ("colgante", 0, -.32, .058), ("colgante", 0, -.48, .058)))]), 180, .165, Z, .62, .200, encima_de=[sin], nombre="faldon", cruza=.12, importa=1.2)
    sacar(faldon, .013)
    atras = G.colgante(k, T.lana(ROJO, dobladillo=0, sarga=False, relieve=.6, rug=.6, capas=[T.franja(-.01, .016, ORO)]), 0, .120, Z, .66, .150, encima_de=[sin], nombre="banda", cruza=.12)
    campo = t.capa.copia().tela(*sin.cerrada()).tela(*faldon.cerrada()).tela(*atras.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, Z, .056, T.correa(NEGRO), importa=1.2)
    placas = F.unir("placas", [G.hebilla(aro, d, oro, 180, .075, .070, nombre="broche")] + [chapa_de_cinto(aro, d, g, oro) for g in (0, 36, 72, 108, 144, 216, 252, 288, 324)], pesa="ropa", dobladillo=0, importa=.9, niveles=2)
    cuello = G.esclavina(k, T.lana(ROJO, dobladillo=0, sarga=False, relieve=.6, rug=.6, capas=[T.franja(-.01, .020, ORO), T.franja(.028, .033, ORO)]), alto=.180, cuello=.27, vuelo=.74, encima_de=[t], nombre="esclavina")
    camisa = G.rollos(k, T.pano_doblado(BLANCO, .017, .0020), ((1.492, .030, .076, .012, 1.0),), [t, cuello], nombre="camisa")
    pelo = T.crin((T.rgb(.050, .043, .040),), semilla=510)
    laca = T.cuero(ROJO, uso=.3, rug=.4)
    esp = G.espada(T.acero(T.rgb(.78, .79, .80), abolla=.1, oxido=.03, rug=.22), oro, laca, .84, .046)
    return entregar_todo([calzon, botas, t, faldon, atras, cinto, placas, camisa, cuello, *corona_de_tablero(k), bigotes(k, pelo), esp, G.vaina(T.cuero(ROJO, uso=.3, rug=.42), oro, .84, .052), G.puno_en_la_vaina(oro, laca)] + _tiro(), c)


def chapa_de_cinto(aro, d, grados, pincel, ancho=.038, alto=.046):
    p, af, l = F.en_el_aro(aro, d, grados, .004)
    return F.secciones(f"chapa{grados}", [p + af * q for q in (-.002, .004, .007, .008)], [l] * 4, [A(0, 0, 1)] * 4, [(ancho / 2 * q, alto / 2 * q) for q in (1, 1, .8, .05)], 12, 5.0, pincel)


# ---------------------------------------------------------------- los oficios
def constructor(c):
    """Chaqueta corta del reino, pañuelo blanco con nudo atrás, cinto cargado de herramientas; maza de madera, y al hombro un haz de bambúes."""
    k = medidas.de(c)
    abajo = _abajo(k, CRUDO)
    camisa = G.tunica(k, T.lana(BLANCO, dobladillo=.010, sarga=False, tinte=.6), ruedo=.80, holgura=1.12, vuelo=1.10, arruga_manga=1.12, puno=.130, brazo=.205, nombre="camisa", pesa="falda", borra=("brazo",)).cortar(.0125)
    camisa.caer(k, encima_de=abajo[:1], dobla=6e-6, peso=.2, segundos=1.6)
    t = G.tunica(k, T.lana("reino", arruga=1.4, gasta=.28, dobladillo=0, capas=[T.franja(-.01, .020, TINTA), Q.polvo(T.rgb(.66, .60, .49), .22)]), ruedo=.700, holgura=1.24, vuelo=1.45, manga=.52, puno=.240, brazo=.255, pliegues=(.07, .012), infla=.012, nombre="chaqueta", pesa="falda", borra=("torso",)).cortar(.0125)
    caer(k, t, [abajo[0], camisa], dobla=1e-5)
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, Z, .046, T.correa(SUELA), importa=1.2)
    cuelga = [G.hebilla(aro, d, T.bronce(T.rgb(.58, .44, .22), canto=.002), 184, .046, .054), *Q.cinto_de_herramientas(aro, d, campo=campo, cuelga="serrucho")]
    algunos = [G.parche(t, .13, .82, .10, .10, T.retazo(T.rgb(.42, .39, .34)), -7, clase=1), G.parche(t, .13, 1.25, .10, .11, T.retazo(T.rgb(.36, .30, .24)), -6, "atras", 3, "parche_atras")]
    canas = Q.canas(cuantas=4)
    return entregar_todo([*abajo, camisa, t, *_cruzada(t, TINTA), cinto, *cuelga, *algunos, _panuelo(k, T.lana(BLANCO, dobladillo=.008, sarga=False)), *Q.maza_de_madera(), *(canas if isinstance(canas, list) else [canas])] + _tiro_oficio(), c)


def minero(c):
    """Turbante y chaleco del reino sobre una chaqueta parda llena de polvo; polainas, canasto con mineral a la espalda y el pico al hombro."""
    k = medidas.de(c)
    abajo = _abajo(k, T.rgb(.33, .28, .22), .38, .335, T.rgb(.44, .39, .31))
    polvo = Q.polvo(T.rgb(.60, .54, .45), .50)
    t = G.tunica(k, T.lana(T.rgb(.33, .265, .195), tinte=.8, arruga=1.4, dobladillo=.014, capas=[polvo]), ruedo=.66, holgura=1.18, vuelo=1.50, arruga_manga=1.12, puno=.135, brazo=.225, pliegues=(.066, .013), nombre="chaqueta", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    caer(k, t, abajo[:1], sube=.05, dobla=1e-5)
    chaleco = G.tunica(k, T.acolchado("reino", .046, False, .0045, capas=[T.franja(-.01, .014, TINTA), Q.polvo(T.rgb(.62, .57, .49), .30)]), ruedo=.800, holgura=1.20, vuelo=1.16, manga=.13, puno=.25, brazo=.25, sisa=.185, escote=(.088, .060, .012), infla=.016, pliegues=(.2, .0), nombre="chaleco", pesa="falda", borra=("torso",)).cortar(.0130)
    caer(k, chaleco, [abajo[0], t], limite=.018, dobla=3e-5, segundos=2.0)
    campo = chaleco.capa.copia().tela(*chaleco.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, Z, .044, T.soga(T.rgb(.50, .40, .25), aro=.012, vuelta=.022, brillo=.2))
    cuelga = [G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico"), G.calabaza(campo, aro, d, T.cuero(T.rgb(.58, .37, .17), rug=.45, arruga=.2), T.madera(), 226, clase=1)]
    camisa = _camisa(k)
    gorro = turbante(k)
    cesto = Q.canasto(k, pincel_carga=Q.mineral(veta=T.rgb(.60, .42, .18)), encima_de=[t, chaleco, cinto])
    return entregar_todo([*abajo, camisa, t, chaleco, cinto, *cuelga, gorro, *cesto, *Q.pico()] + _tiro_oficio(), c)


def turbante(k, color="reino", alto=.118, **mas):
    p = G.turbante_plegado(k, None, **{"alto": alto, "panza": .026, "hueco": .014, "baja": .046, "pliegues": 4} | mas)
    p.pincel = T.al_sesgo(T.pano_doblado(color, p.pliegue, .0036, "s"), p)
    for x in p.panos:
        x.pincel = p.pincel
    return p


def obrero(c):
    """El de la fragua: chaqueta del reino arremangada, brazos al aire, delantal de cuero oscuro, el rodete a la vista y una vincha blanca; mazo y tenazas con el hierro caliente."""
    k = medidas.de(c)
    abajo = _abajo(k, T.rgb(.20, .185, .18), .26, vendas=T.rgb(.40, .37, .32))
    camisa = _camisa(k)
    t = G.tunica(k, T.lana("reino", arruga=1.3, gasta=.26, sarga=False, capas=[T.solo_abajo(T.franja(-.01, .018, TINTA))]), ruedo=.68, holgura=1.20, vuelo=1.42, manga=.53, puno=.225, brazo=.250, pliegues=(.07, .012), nombre="chaqueta", pesa="falda", cruza=.12, borra=("torso", "brazo")).cortar(.0125)
    caer(k, t, [abajo[0], camisa])
    sacar(t, .004)
    delantal, tira = Q.delantal(k, Q.cuero_de_fragua(T.rgb(.30, .175, .10), T.rgb(.14, .09, .06)), sobre=[t], ruedo=.50, ancho=.42)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    ceni, aro, d = G.faja(k, T.pano_doblado(BLANCO, .018, .0014, "s"), Z - .028, Z + .028, 2, .005, .5, sobre=[G.SinMangas(t), delantal], nombre="cenidor")
    lienzo = T.pano_doblado(BLANCO, .018, .0014, "s")
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 6, .26, .044, nombre="punta_1", niveles=2), G.punta_de_cinto(campo, aro, d, lienzo, 352, .18, .044, nombre="punta_2", niveles=2), G.lazo(aro, d, lienzo, 0), G.bolsa(campo, aro, d, T.cuero(T.rgb(.30, .19, .11), dobladillo=.008), 90, clase=1), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 280, clase=2)]
    vuelta = G.canon(k, T.lana(BLANCO, dobladillo=0, sarga=False, relieve=1.4), ((.0, .002), (.015, .013), (.06, .017), (.12, .012), (.16, .017), (.22, .013), (.235, .003)), "antebrazo", sobre=t, nombre="vuelta_de_manga", importa=1.2)
    muneca = G.canon(k, T.cuero(T.rgb(.27, .17, .10), dobladillo=.006), ((.70, .004), (.72, .008), (.94, .009), (.96, .005)), "antebrazo", nombre="munequeras")
    vincha = G.canon_de_cabeza(k, T.pano_doblado(BLANCO, .012, .0014, "s"), ((.0, .006), (.002, .0125), (.034, .0150), (.036, .007)), baja=.050, nombre="vincha", niveles=4)
    sacar(vincha, .004)
    return entregar_todo([*abajo, camisa, t, delantal, tira, ceni, vuelta, muneca, *cuelga, vincha, *Q.mazo(), *Q.tenazas(pieza=Q.al_rojo())] + _tiro_oficio(), c)


def gorro_de_letrado(k, pincel, alas=.225, nombre="gorro"):
    """El de los funcionarios Song: el casquete bajo, el cuerpo más alto de atrás, y las dos alas largas y derechas a los costados. Dos prendas."""
    hueco, baja = .022, .046
    aro, c, nor = aro_de_cabeza(k, hueco, baja)
    p = G.casco(k, pincel, [(1.0, -.004), (1.03, .010), (1.02, .045), (.95, .062), (.5, .066), (0, .068)], hueco, baja, .10, nombre="base")
    X, Y = A(1, 0, 0), A(0, 1, 0)
    o = A(c[0], c[1] + .018, c[2])
    alto = F.secciones("alto", [o + [0, 0, z] for z in (.040, .060, .120, .132, .134)], [X] * 5, [Y] * 5, [(a, b) for a, b in ((.078, .068), (.076, .064), (.072, .056), (.062, .048), (.010, .008))], 20, 3.0, pincel)
    y = c[1] + .070
    ps = []
    for s in (-1, 1):
        q = np.linspace(0, 1, 6)
        ps.append(F.secciones(f"ala{s}", [A(s * (.045 + alas * u), y + .004, c[2] + .036 + .012 * u) for u in q], [A(0, 0, 1)] * 6, [Y] * 6, [(w, .0045) for w in (.010, .012, .015, .018, .020, .012)], 8, 3.0, pincel))
    return [F.unir(nombre, [p, alto], pesa="cabeza", dobladillo=.006, importa=1.6, niveles=4), F.unir(nombre + "_alas", ps, pesa="cabeza", dobladillo=0, importa=1.4, niveles=4)]


def cientifico(c):
    """El letrado: túnica larga del reino, de mangas anchas y bordes negros, gorro de alas; lee un rollo de tablillas de bambú y lleva otros a la espalda."""
    k = medidas.de(c)
    lana = T.lana(T.rgb(.56, .52, .44), dobladillo=0)
    calzon = G.con_fondo(k, G.calzas(k, lana, arriba=.88), lana)
    zapatos = G.calzado(k, T.zapato_de_pano(NEGRO, alto=.026, barro=.03), cana=.200, cuero=.010, punta=.022)
    camisa = _camisa(k)
    borde = T.rgb(.095, .085, .095)
    t = G.tunica(k, T.lana("reino", gasta=.10, arruga=1.2, dobladillo=0, barro=.12, capas=[T.franja(-.01, .044, borde)]), ruedo=.20, holgura=1.22, vuelo=1.72, manga=.92, puno=.320, brazo=.265, arruga_manga=1.02, pliegues=(.066, .015), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("torso", "brazo", "muslo")).cortar(.0135)
    caer(k, t, [calzon, camisa], dobla=1.2e-5, segundos=2.8)
    sin = G.SinMangas(t, .180)
    ceni, aro, d = G.faja(k, T.pano_doblado(borde, .018, .0014, "s"), Z - .034, Z + .034, 3, .006, .6, sobre=[sin], nombre="cenidor")
    campo = t.capa.copia().tela(*sin.cerrada())
    lienzo = T.pano_doblado(BLANCO, .018, .0014, "s")
    cuelga = [G.punta_de_cinto(campo, aro, d, lienzo, 180, .52, .052, nombre="punta", niveles=4), G.lazo(aro, d, lienzo, 180), Q.estuche(aro, d, 140, T.oro(T.rgb(.60, .44, .20))), Q.astrolabio(aro, d, 226, T.oro(T.rgb(.66, .50, .22), .2, .30), clase=1), *[_con_clase(x, 2) for x in Q.libro_al_cinto(aro, d, 104)]]
    bambu = Q.escrito(T.rgb(.66, .54, .32), T.rgb(.11, .08, .06), .021, "columnas")
    rollos = Q.rollos_a_la_espalda(k, encima_de=[t])
    return entregar_todo([calzon, zapatos, camisa, t, *_cruzada(t, borde, .056), ceni, *cuelga, *rollos, *gorro_de_letrado(k, T.lana(NEGRO, hebra=NEGRO, dobladillo=.006, sarga=False, relieve=.5, gasta=.05)), *Q.rollo(bambu), *Q.baston()] + _tiro_oficio(), c)


def _con_clase(p, n):
    p.clase = n
    return p


TAPADO = dict(persona=1, pelo_hasta=(1.668, .10), adornos=False)                # el rodete, adentro del gorro
ASPECTOS = {"soldado": dict(persona=0, maneras=("asta", "dos", "arco"), pelo=False, adornos=False, prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto", "arco"), prendas=aldeano),
            "general": dict(persona=1, maneras=("asta", "dos", "arco"), pelo_hasta=(1.655, .10), adornos=False, prendas=general),
            "rey": TAPADO | dict(maneras=("libre", "suelto", "arco"), prendas=rey),
            "constructor": TAPADO | dict(maneras=("tablon", "martillo", "suelto", "arco_oficio"), prendas=constructor),
            "minero": TAPADO | dict(maneras=("hombro", "pico", "suelto", "arco_oficio"), prendas=minero),
            "obrero": dict(persona=1, maneras=("tenazas", "martillo", "suelto", "arco_oficio"), prendas=obrero),
            "cientifico": TAPADO | dict(maneras=("rollo", "suelto", "arco_oficio"), prendas=cientifico)}
