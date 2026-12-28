"""La ropa de los vikingos. El soldado, como en el dibujo del mapa y el ícono de 1997: sayo del reino con mangas, piel gris sobre los hombros, cinto dorado, piernas vendadas,
zapatos claros, casco con cuernos, hacha de dos hojas y la rodela a la espalda. La lámina lo muestra con el torso y las piernas desnudos y sin nada del reino: de ella salen las botas
con vuelta de piel, los brazales de cuero atado, el tiracol, los clavos y el umbo de la rodela y la forma del hacha y de los cuernos. El aldeano, del que no hay lámina: sayo del
reino con galón tejido (las tablillas de Birka), pantalón ancho, vendas y zapatos de cuero. 7k-moderno. GPL-3.0-or-later."""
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
from normanda import banda, corona, manto_real, piedra

LOBO, OSO, SUELA = T.rgb(.56, .54, .50), T.rgb(.27, .185, .12), T.rgb(.25, .155, .095)


def _de_varios_tonos(base, cuanto=.9):
    """El mismo pincel, y que de un individuo a otro cambie de tono."""
    def pintar(L):
        base(L)
        L.tinte = np.maximum(L.tinte, cuanto)
    return pintar


def _atado(L, luz):
    """La correa cruzada que ciñe el brazal, como en la lámina."""
    y, x = T._alto(L), L.s / .058
    d = np.minimum(np.abs(np.mod(x + y * 3, 1) - .5), np.abs(np.mod(x - y * 3, 1) - .5))
    m = medidas.suave(.115, .080, d)
    L.h += .0026 * m
    T._tono(L, medidas.suave(.17, .12, d) * (1 - m) * .7, T.rgb(.07, .045, .03), luz, .8)
    T._tono(L, m, T.rgb(.15, .095, .06), luz, .6)


def _cenir(t, k, z, **mas):
    return t.caer(k, aprieta=[(np.abs(t.st[:, 1] - z - .045) < .018, z, .012, .6, 1.4, .80)], **mas)


def _piel(k, pincel, sobre, nombre="piel", **mas):
    """La piel de los hombros: baja en redondo, gruesa, y deja ver el cuello del sayo."""
    m = dict(alto=.165, cuello=.37, vuelo=.90) | mas
    p = G.esclavina(k, pincel, m.pop("alto"), m.pop("cuello"), m.pop("vuelo"), encima_de=sobre, nombre=nombre, **{"grueso": .014, "dobladillo": .012, "importa": 1.5} | m)
    p.P = p.P + normales(p.P, p.une[p.tri], len(p.P))[p.une] * .012                     # más afuera: es pelo, y al levantar el brazo el hombro no la atraviesa
    return p


def soldado(c):
    k = medidas.de(c)
    z = 1.045
    calzas = G.calzas(k, T.lana(T.rgb(.27, .255, .24), barro=.2, dobladillo=0), hueco=lambda x: np.interp(x, (.60, .72, .86), (.012, .007, .002)), ancho=1.10)
    vendas = G.vendas(k, T.venda(T.rgb(.50, .485, .455), barro=.25), sobre=calzas, arriba=.43, importa=1.2)
    zapatos = G.calzado(k, T.cuero(T.rgb(.50, .48, .44), barro=.08, dobladillo=.012), cana=.15, cuero=.010)
    vuelta = G.canon(k, T.pelaje(OSO, .040), ((.385, .010), (.392, .034), (.415, .044), (.450, .044), (.478, .036), (.488, .014)), sobre=calzas, nombre="vuelta", importa=1.2)
    galon = T.solo_abajo(T.galon(.030, T.rgb(.62, .50, .28), T.rgb(.30, .10, .07), .010))
    sayo = G.tunica(k, T.lana("reino", arruga=1.5, dobladillo=.010, capas=[galon]), ruedo=.635, holgura=1.17, vuelo=1.80, pliegues=(.058, .015), arruga_manga=1.12, puno=.140, brazo=.225, nombre="sayo", pesa="falda", borra=("brazo",)).cortar(.0125)
    _cenir(sayo, k, z, encima_de=[calzas], dobla=8e-6, segundos=2.4)
    campo = sayo.capa.copia().tela(*sayo.cerrada())
    dorado = T.oro(T.rgb(.70, .53, .22), .2, .30)
    cinto, aro, d = F.cincha("cinto", campo, z, .046, T.cuero(T.rgb(.52, .38, .17), uso=.5, capas=[T.tachones(.034, .0080)]))
    cuelga = [G.hebilla(aro, d, dorado, 180, .058, .062), G.punta_de_cinto(campo, aro, d, T.correa(SUELA), 170, .20, .032, niveles=2)]
    brazales = G.canon(k, T.cuero(T.rgb(.27, .165, .10), dobladillo=.010, capas=[_atado]), ((.22, .010), (.225, .019), (.45, .014), (.75, .012), (.955, .013), (.96, .006)), "antebrazo", sobre=sayo, nombre="brazales", importa=1.2)
    tiracol = G.banda(sayo, ((.120, 1.440), (.080, 1.350), (.020, 1.250), (-.060, 1.150), (-.125, 1.075)), .038, T.correa(SUELA), grueso=.006, nombre="tiracol")
    piel = _piel(k, _de_varios_tonos(T.pelaje(LOBO, .036)), [sayo])
    # el casco: copa de acero, vincha y nervios dorados, nasal, y los cuernos, distintos de uno a otro
    acero = T.armadura(semilla=290, oxido=.14, abolla=.5)
    casco = G.yelmo_conico(k, acero, T.bronce(T.rgb(.62, .48, .24), canto=0, capas=[T.tachones(.030, .0050, T.rgb(.80, .70, .48))]), alto=.142, baja=.040, nasal=.026, nombre="casco", importa=2.0)
    o = k.J["ojos"]
    borde = k.anillo(np.array([0, o[1] + .085, o[2] + .040]), (0, -.10, 1), (0, -1, 0), 40, k.tri("cabeza"), .020)
    eje = borde.mean(0)
    hueso, negro = T.cuerno(), T.cuerno(T.rgb(.30, .26, .21), T.rgb(.075, .065, .06))
    astas = [*G.cuernos(k, hueso, T.bronce(canto=0), borde, eje, .165, .088, .0215, clase=1, nombre="cuernos_1"), G.cuernos(k, negro, None, borde, eje, .200, .080, .0225, clase=2, nombre="cuernos_2")[0],
             G.cuernos(k, _de_varios_tonos(hueso, .6), None, borde, eje, .135, .108, .0205, clase=3, nombre="cuernos_3")[0]]
    hacha = G.hacha_doble(T.corteza(T.rgb(.33, .21, .125)), T.filo_de_hacha(T.acero(T.rgb(.72, .73, .74), abolla=.35, oxido=.12, rug=.28)), T.cuero(T.rgb(.12, .08, .055)), hoja=(.33, .165))
    # la rodela, colgada en la espalda
    R = .275
    rodela = G.escudo(G.redondo(R), T.tablas_pintadas(radio=R), T.madera(), T.pelaje(T.rgb(.30, .25, .20), .016), curva=(1.6, 1 / 3.2), canto=.030, espesor=.014, importa=.8)
    e = G._origen("escudo") + np.array([0, -.052, 0])
    X, Z_ = np.array([1., 0, 0]), np.array([0, 0, 1.])
    umbo = F.secciones("umbo", [e - [0, q, 0] for q in (-.004, .002, .006, .024, .038, .044, .045)], [X] * 7, [Z_] * 7, [(r, r) for r in (.080, .080, .060, .054, .036, .014, .001)], 16, pincel=T.armadura(semilla=294), importa=.8)
    puas = G.puas_de_escudo(T.hierro_pardo(T.rgb(.34, .30, .26)), R - .045, 12, 1.6)
    G.a_la_espalda_escudo(k, [rodela, umbo, puas], 1.135, .004, 6, 20, encima_de=[sayo, cinto, piel])
    return entregar_todo([calzas, vendas, zapatos, vuelta, sayo, cinto] + cuelga + [brazales, tiracol, piel, casco] + astas + [rodela, umbo, puas, *hacha], c, (6100, 1750, 470))


def aldeano(c):
    k = medidas.de(c)
    z = 1.045
    pantalon = G.calzas(k, T.lana(T.rgb(.36, .30, .235), barro=.30, dobladillo=0, tinte=.9), hueco=lambda x: np.interp(x, (.10, .43, .485, .60, .72, .86), (.009, .012, .036, .024, .008, .002)), ancho=1.20, arruga=1.10, nombre="pantalon")
    vendas = G.vendas(k, T.venda(T.rgb(.40, .335, .25), barro=.34), sobre=pantalon, arriba=.455)
    zapatos = G.calzado(k, T.cuero(T.rgb(.29, .185, .11), barro=.075, dobladillo=.012))
    crema, rojo = T.rgb(.68, .60, .43), T.rgb(.40, .10, .07)
    galon = T.guarda(crema, rojo, .010, .040, .044, "zigzag")
    t = G.tunica(k, T.lana("reino", barro=.30, arruga=1.5, gasta=.26, dobladillo=.008, capas=[galon]), ruedo=.555, holgura=1.20, vuelo=1.85, pliegues=(.066, .015), arruga_manga=1.12, puno=.150, escote=(.080, .085, .012), nombre="sayo", pesa="falda", borra=("brazo",)).cortar(.0125)
    _cenir(t, k, z, encima_de=[pantalon], dobla=8e-6, segundos=2.6)
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .034, T.correa(SUELA))
    hierro = T.acero(T.rgb(.42, .40, .38), abolla=.2, oxido=.4)
    cuelga = [G.hebilla(aro, d, hierro, 184), G.punta_de_cinto(campo, aro, d, T.correa(SUELA, agujeros=.03), 174, .22, .030), G.bolsa(campo, aro, d, T.cuero(T.rgb(.37, .24, .14), dobladillo=.008), 118),
              G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.55, .47, .34)), 246)]
    gorro = T.lana(T.rgb(.27, .215, .15), dobladillo=0, sarga=False, tinte=.9)
    # lo que no llevan todos: el gorro de lana con vuelta de piel, la piel de oveja en los hombros, y el manto
    algunos = [G.casco(k, gorro, ((.98, 0), (1.03, .012), (1.01, .040), (.90, .072), (.66, .098), (.32, .111), (0, .114)), .018, .052, .16, nombre="gorro", clase=1, dens=.8, importa=.7),
               G.canon_de_cabeza(k, _de_varios_tonos(T.pelaje(OSO, .022)), ((-.002, .014), (.000, .027), (.018, .034), (.036, .029), (.040, .016)), baja=.046, inclina=.16, nombre="vuelta_de_gorro", clase=1, dens=.8, importa=.7),
               _piel(k, _de_varios_tonos(T.pelaje(T.rgb(.58, .52, .42), .030)), [t], "zalea", alto=.150, vuelo=.84, clase=2, dens=.7, importa=.6),
               G.manto(k, T.lana(T.rgb(.34, .31, .27), dobladillo=.010, barro=.3, tinte=.9, capas=[T.franja(.018, .030, crema)]), .92, 1.10, "adelante", encima_de=[t], separa=.010, nombre="manto", clase=3, dens=.6, importa=.55, pesa="espalda", con_brazos=True),
               G.parche(t, -.12, .74, .11, .10, T.retazo(T.rgb(.40, .36, .30), barro=.3), 7, clase=2, nombre="parche")]
    q = algunos[3]
    q.P = q.P + normales(q.P, q.une[q.tri], len(q.P))[q.une] * (.009 + .024 * medidas.suave(1.02, .74, q.P[:, 2]))[:, None]                       # el paño de la espalda, más afuera: de lejos el sayo lo atravesaba
    return entregar_todo([pantalon, vendas, zapatos, t, cinto] + cuelga + algunos + [G.garrote(T.corteza(T.rgb(.36, .25, .16)))], c, (5800, 1650, 440))


# ================================================================ los que mandan
ORO, HOLLIN, NIEVE = T.rgb(.72, .53, .20), T.rgb(.15, .115, .09), T.rgb(.68, .655, .60)


def _hacha(palo, acero, atado, incrustado=None):
    """El hacha de dos hojas del soldado; incrustado: un nudo de oro en las hojas, para los que mandan."""
    filo = T.filo_de_hacha(acero)

    def labrada(L):
        filo(L)
        o = G._origen("espada")
        x, z = np.abs(L.p[..., 0] - o[0]), L.p[..., 2]
        zm = float(np.median(L.prenda.P[:, 2]))
        a, w = (z - zm) / .034, (x - .058) / .013
        d = np.minimum(np.abs(w - np.sin(a * np.pi)), np.abs(w + np.sin(a * np.pi)))
        m = T.suave(.30, .18, d) * T.suave(.072, .066, np.abs(z - zm))
        m = np.maximum(m, T.suave(.0030, .0018, np.abs(np.hypot(x - .058, (z - zm) * .30) - .024)) * T.suave(.080, .074, np.abs(z - zm)))
        L.poner(m, incrustado, .30, .35, 0)
    return G.hacha_doble(palo, labrada if incrustado is not None else filo, atado, hoja=(.33, .165))


def _borde_del_casco(k):
    """De dónde salen los cuernos: la vuelta de la vincha y su centro."""
    o = k.J["ojos"]
    borde = k.anillo(np.array([0, o[1] + .085, o[2] + .040]), (0, -.10, 1), (0, -1, 0), 40, k.tri("cabeza"), .020)
    return borde, borde.mean(0)


def _piernas(k, pano, venda=None, piel=None, zapato=SUELA, barro=.28, corto=True):
    """Pantalón ancho, vendas hasta la rodilla, zapatos y, si va, la vuelta de piel."""
    lana = T.lana(pano, barro=barro, dobladillo=0, tinte=.9)
    pantalon = G.calzas(k, lana, hueco=lambda x: np.interp(x, (.10, .43, .485, .60, .72, .86), (.009, .012, .034, .022, .008, .002)), ancho=1.18, arruga=1.10, arriba=.88, nombre="pantalon")
    r = [G.con_fondo(k, pantalon, lana) if corto else pantalon]
    if venda is not None:
        r.append(G.vendas(k, T.venda(venda, barro=barro), sobre=r[0], arriba=.455))
    r.append(G.calzado(k, T.cuero(zapato, barro=.075, dobladillo=.012), cana=.15, cuero=.010))
    if piel is not None:
        r.append(G.canon(k, T.pelaje(piel, .040), ((.385, .010), (.392, .034), (.415, .044), (.450, .044), (.478, .036), (.488, .014)), sobre=r[0], nombre="vuelta", importa=1.2))
    return r


def general(c):
    """El jarl: el casco del ícono, dorado y con los cuernos más grandes, piel de oso, cota de malla sobre el sayo del reino, la capa del reino y el hacha con un nudo de oro."""
    k = medidas.de(c)
    z = 1.045
    oro = T.oro(ORO, .25, .28)
    abajo = _piernas(k, T.rgb(.20, .185, .175), T.rgb(.36, .30, .23), OSO, T.rgb(.20, .13, .085), .2)
    galon = T.solo_abajo(T.galon(.034, T.rgb(.62, .48, .22), T.rgb(.22, .05, .04), .010))
    sayo = G.tunica(k, T.lana("reino", arruga=1.4, dobladillo=.010, capas=[galon]), ruedo=.600, holgura=1.17, vuelo=1.80, pliegues=(.058, .015), arruga_manga=1.12, puno=.140, brazo=.225, nombre="sayo", pesa="falda", borra=("brazo",)).cortar(.0125)
    _cenir(sayo, k, z, encima_de=abajo[:1], dobla=8e-6, segundos=2.2)
    cota = G.tunica(k, T.cota(oxido=.12, ribete=ORO, ancho_ribete=.016), ruedo=.800, holgura=1.24, vuelo=1.42, manga=.40, puno=.235, brazo=.255, infla=.018, pliegues=(.08, .010), nombre="cota", pesa="falda", peso=4, borra=("torso",)).cortar(.0125)
    cota.caer(k, encima_de=[abajo[0], sayo], aprieta=[(np.abs(cota.st[:, 1] - z - .03) < .018, z, .016, .5, 1.3, .84)], dobla=6e-6, segundos=2.0, separa=.009)
    campo = cota.capa.copia().tela(*cota.cerrada())
    cuero = T.rgb(.20, .12, .075)
    cinto, aro, d = F.cincha("cinto", campo, z, .056, T.cuero(cuero, uso=.4, capas=[T.tachones(.040, .0100, ORO)]), importa=1.2)
    cuelga = [G.hebilla(aro, d, oro, 180, .066, .072), G.punta_de_cinto(campo, aro, d, T.correa(cuero), 170, .24, .036, niveles=2), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.17, .10, .07)), T.cuerno(), 236, .22)]
    brazales = G.canon(k, T.cuero(T.rgb(.23, .14, .085), dobladillo=.010, capas=[_atado, T.franja(-.01, .016, ORO, .35)]), ((.22, .010), (.225, .019), (.45, .014), (.75, .012), (.955, .013), (.96, .006)), "antebrazo", sobre=sayo, nombre="brazales", importa=1.2)
    capa = manto_real(k, T.lana("reino", gasta=.12, capas=[T.guarda(T.rgb(.66, .58, .41), T.rgb(.26, .07, .05), .012, .046, .050, "zigzag")]), 1.06, .66, 1.12, encima_de=[sayo, cota, cinto], nombre="capa", dens=.7, importa=1.2)
    piel = _piel(k, _de_varios_tonos(T.pelaje(OSO * 1.05, .044)), [sayo, cota, capa], "oso", alto=.185, cuello=.35, vuelo=.86, grueso=.018)
    broches = _broches(k, piel, oro)
    casco = G.yelmo_conico(k, T.oro(ORO, .35, .30), T.armadura(semilla=340, oxido=.05, abolla=.4), alto=.152, baja=.040, nasal=.028, nombre="casco", importa=2.0)
    astas = G.cuernos(k, T.cuerno(T.rgb(.66, .60, .48), T.rgb(.10, .085, .075)), oro, *_borde_del_casco(k), .245, .118, .0275)
    hacha = _hacha(T.corteza(T.rgb(.22, .14, .09)), T.acero(T.rgb(.72, .73, .74), abolla=.25, oxido=.05, rug=.25), T.cuero(T.rgb(.34, .07, .05)), ORO)
    return entregar_todo([*abajo, sayo, cota, cinto] + cuelga + [brazales, capa, piel, broches, casco, *astas, *hacha], c, (6150, 1740, 465))


def _broches(k, piel, oro, z=1.385, x=.072, radio=.027):
    """Dos broches redondos que prenden la piel, y la cadena que los une."""
    V = piel.cerrada()[0]
    ps, en = [], []
    for s in (-1, 1):
        cerca = V[(np.abs(V[:, 0] - s * x) < .03) & (np.abs(V[:, 2] - z) < .03) & (V[:, 1] < 0)]
        q = np.array([s * x, (cerca[:, 1].min() if len(cerca) else -.15) - .002, z])
        en.append(q)
        ps.append(F.secciones(f"broche{s}", [q - [0, y, 0] for y in (-.010, .002, .008, .009, .015, .018)], [np.array([1., 0, 0])] * 6, [np.array([0, 0, 1.])] * 6, [(r, r) for r in (radio, radio, radio * .84, radio * .5, radio * .36, .001)], 14, pincel=oro))
    t = np.linspace(0, 1, 11)[:, None]
    cad = en[0] * (1 - t) + en[1] * t + np.array([0, -.004, -.045]) * (4 * t * (1 - t))
    ps.append(F.tubo("cadena", cad, .0045, 6, oro))
    return F.unir("broches", ps, pesa="capucha", dobladillo=0, importa=.9, niveles=2)


def rey(c):
    """El rey: el casco con cuernos y la barba larga del ícono, con una corona de oro alrededor; piel blanca, manto del reino orlado de lobo, túnica parda con oro sobre mangas de malla."""
    k = medidas.de(c)
    z = 1.045
    oro = T.oro(ORO, .2, .26)
    abajo = _piernas(k, T.rgb(.19, .155, .13), T.rgb(.50, .45, .37), None, T.rgb(.17, .11, .08), .06, corto=False)
    malla = G.tunica(k, T.cota(oxido=.08, ribete=ORO, ancho_ribete=.014), ruedo=.90, holgura=1.10, vuelo=1.05, arruga_manga=1.05, puno=.140, brazo=.215, nombre="malla", pesa="falda", peso=4, borra=("brazo",)).cortar(.0125)
    malla.caer(k, encima_de=abajo[:1], dobla=6e-6, segundos=1.5)
    guarda = [T.franja(-.01, .010, ORO, .35), T.galon(.050, T.rgb(.62, .46, .18), T.rgb(.12, .05, .035), .012), T.franja(.064, .070, ORO, .35), banda(.516, .770), banda(.770, .778, ORO)]
    t = G.tunica(k, T.lana(T.rgb(.225, .130, .085), gasta=.10, arruga=1.3, capas=guarda), ruedo=.440, holgura=1.24, vuelo=1.48, manga=.42, puno=.250, brazo=.260, infla=.014, pliegues=(.066, .015), nombre="tunica", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("torso", "muslo")).cortar(.0130)
    _cenir(t, k, z, encima_de=[abajo[0], malla], dobla=1.1e-5, segundos=2.6, separa=.009)
    campo = t.capa.copia().tela(*t.cerrada())
    cuero = T.rgb(.16, .085, .055)
    cinto, aro, d = F.cincha("cinto", campo, z, .062, T.cuero(cuero, uso=.3, capas=[T.franja(-.01, .007, ORO, .35), T.tachones(.046, .0125, ORO)]), importa=1.2)
    cuelga = [G.hebilla(aro, d, oro, 180, .074, .080), G.punta_de_cinto(campo, aro, d, T.cuero(cuero, uso=.2, capas=[T.franja(-.01, .006, ORO, .35)]), 170, .30, .040, niveles=2)]
    brazales = G.canon(k, T.cuero(T.rgb(.20, .115, .07), dobladillo=.010, capas=[T.franja(-.01, .020, ORO, .35), _atado]), ((.30, .010), (.305, .019), (.50, .014), (.75, .012), (.955, .013), (.96, .006)), "antebrazo", sobre=malla, nombre="brazales", importa=1.2)
    manto = manto_real(k, T.lana("reino", gasta=.08, capas=[T.orla_de_piel(.060, LOBO), _nudos(T.rgb(.66, .45, .12))]), 1.16, .66, 1.14, encima_de=[malla, t, cinto], afuera=.014, dens=.75, importa=1.3)
    piel = _piel(k, _de_varios_tonos(T.pelaje(NIEVE, .046)), [malla, t, manto], "piel_blanca", alto=.200, cuello=.34, vuelo=.88, grueso=.020)
    broches = _broches(k, piel, oro, 1.375, .078, .031)
    casco = G.yelmo_conico(k, T.armadura(semilla=344, oxido=.03, abolla=.35), oro, alto=.150, hueco=.018, baja=.040, nasal=.028, nombre="casco", importa=1.7)
    cor = corona(k, oro, [piedra(T.rgb(.50, .03, .05)), piedra(T.rgb(.60, .30, .04))], .025, .044, .10, .088, .044, 8)
    astas = G.cuernos(k, T.cuerno(T.rgb(.70, .65, .53), T.rgb(.66, .47, .16)), oro, *_borde_del_casco(k), .225, .135, .0280, z=.052)
    hacha = _hacha(T.corteza(T.rgb(.20, .12, .075)), T.acero(T.rgb(.74, .75, .76), abolla=.2, oxido=.03, rug=.23), T.cuero(T.rgb(.34, .07, .05)), ORO)
    return entregar_todo([*abajo, malla, t, cinto] + cuelga + [brazales, manto, piel, broches, casco, *cor, *astas, *hacha], c, (6050, 1720, 460))


def _nudos(color, paso=.175, desde=.105):
    """Capa: nudos de cuatro lazos bordados, sembrados en el manto."""
    def capa(L, luz):
        f = np.floor(L.t / paso)
        x, y = (np.mod(L.s / paso + .5 * np.mod(f, 2), 1) - .5) * paso, (np.mod(L.t / paso, 1) - .5) * paso
        r, a = np.hypot(x, y), np.arctan2(y, x)
        d = np.minimum(np.abs(r - .034 * np.abs(np.cos(2 * a)) ** .6), np.abs(r - .020))
        m = T.suave(.0046, .0028, d) * T.suave(.045, .040, r) * T.suave(desde, desde + .01, L.borde)
        L.h += .0010 * m
        T._tono(L, m, color, luz * 1.05, .65)
    return capa


# ================================================================ los oficios
def _sayo(k, pincel, abajo, z=1.045, **mas):
    t = G.tunica(k, pincel, **dict(ruedo=.62, holgura=1.20, vuelo=1.65, pliegues=(.066, .014), arruga_manga=1.12, puno=.145, brazo=.225, nombre="sayo", pesa="falda", borra=("brazo",)) | mas).cortar(.0125)
    return _cenir(t, k, z, encima_de=abajo, dobla=8e-6, segundos=2.4)


def _gorro(k, pano, vuelta):
    """El gorro de lana con vuelta de piel del aldeano, para todos."""
    return [G.casco(k, T.lana(pano, dobladillo=0, sarga=False, tinte=.9), ((.98, 0), (1.03, .012), (1.01, .040), (.90, .072), (.66, .098), (.32, .111), (0, .114)), .018, .052, .16, nombre="gorro"),
            G.canon_de_cabeza(k, T.pelaje(vuelta, .022), ((-.002, .014), (.000, .027), (.018, .034), (.036, .029), (.040, .016)), baja=.046, inclina=.16, nombre="vuelta_de_gorro", niveles=4)]


def constructor(c):
    """El carpintero de barcos: chaleco de cuero claro sobre el sayo del reino, gorro gris con vuelta de piel, cinto de herramientas con la azuela, martillo y tablones."""
    k = medidas.de(c)
    z = 1.045
    abajo = _piernas(k, T.rgb(.33, .27, .20), T.rgb(.47, .41, .32))
    t = _sayo(k, T.lana("reino", arruga=1.4, gasta=.28, dobladillo=.010, capas=[T.solo_abajo(T.franja(.014, .034, T.rgb(.64, .57, .42))), Q.polvo(T.rgb(.66, .60, .49), .22)]), abajo[:1], ruedo=.60)
    chaleco = G.tunica(k, T.cuero(T.rgb(.49, .345, .20), dobladillo=.012, uso=.7, capas=[T.franja(-.01, .010, T.rgb(.27, .17, .10))]), ruedo=.845, holgura=1.23, vuelo=1.24, manga=.10, puno=.245, brazo=.255, sisa=.190, escote=(.088, .100, .012), infla=.020, pliegues=(.10, .006), nombre="chaleco", pesa="falda").cortar(.0135)
    chaleco.caer(k, encima_de=[abajo[0], t], aprieta=[(np.abs(chaleco.st[:, 1] - z - .02) < .018, z, .018, .5, 1.2, .88)], peso=1.6, dobla=9e-5, cede=.004, segundos=2.0, separa=.010)
    campo = chaleco.capa.copia().tela(*chaleco.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .046, T.correa(T.rgb(.20, .125, .08)), importa=1.2)
    cuelga = [G.hebilla(aro, d, T.acero(T.HIERRO, abolla=.2, oxido=.4), 184, .050, .058), *Q.cinto_de_herramientas(aro, d, campo=campo)]
    return entregar_todo([*abajo, t, chaleco, cinto] + cuelga + [*_gorro(k, T.rgb(.42, .41, .385), LOBO), *Q.martillo(largo_=.46, cabeza=.200, alto=.058), *Q.tablones(atado=T.soga(T.rgb(.50, .40, .25), aro=.010, vuelta=.020, brillo=.2))], c, (5800, 1650, 440))


def minero(c):
    """El que saca hierro del pantano: capuchón de cuero, sayo del reino lleno de polvo, piel de oveja a la cintura, canasto con mineral rojizo y pico."""
    k = medidas.de(c)
    z = 1.045
    abajo = _piernas(k, T.rgb(.235, .205, .175), T.rgb(.40, .345, .275), barro=.40)
    polvo = Q.polvo(T.rgb(.50, .39, .29), .50)
    t = _sayo(k, T.lana("reino", arruga=1.4, gasta=.34, dobladillo=.010, capas=[polvo]), abajo[:1], borra=("torso", "brazo"))
    zalea = Q.mandil(k, T.pelaje(T.rgb(.50, .44, .34), .034, capas=[polvo]), [t], grados=0, ancho=.36, abajo=.38, ruedo=.665, peso=1.0, dobla=2.0e-4, nombre="zalea")
    campo = zalea.capa.copia().tela(*zalea.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .044, T.correa(T.rgb(.24, .15, .09)))
    cuelga = [G.hebilla(aro, d, T.acero(T.HIERRO, abolla=.2, oxido=.5), 184), G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    capucha = G.capucha(k, T.cuero(T.rgb(.33, .205, .12), dobladillo=.014, uso=.7, capas=[Q.polvo(T.rgb(.55, .46, .37), .35)]), punta=.030, vuelo=.84, esclavina=.235, encima_de=[t], borra=("cuello",), importa=1.5)
    _sobre_el_pelo(capucha, .007)
    cesto = Q.canasto(k, pincel_carga=Q.mineral(T.rgb(.33, .24, .19), T.rgb(.50, .20, .09)), encima_de=[t, capucha, cinto])
    return entregar_todo([*abajo, t, zalea, cinto] + cuelga + [capucha, *cesto, *Q.pico()], c, (5800, 1650, 440))


def _sobre_el_pelo(p, aire=.008):
    """El capuchón se corta sobre la cabeza sin pelo: se lo despega lo que el pelo levanta."""
    n = normales(*p.cerrada())[np.unique(p.une, return_inverse=True)[1]]
    p.P = p.P + n * (aire * T.suave(1.50, 1.56, p.P[:, 2]))[:, None]


def obrero(c):
    """El herrero: brazos al aire con muñequeras, delantal de cuero negro, vincha de cuero en vez de gorro; el mazo y las tenazas con el hierro caliente."""
    k = medidas.de(c)
    z = 1.045
    lino = T.rgb(.62, .565, .455)
    abajo = _piernas(k, T.rgb(.27, .225, .18), T.rgb(.36, .30, .235))
    cuello = G.esclavina(k, T.lana(lino, dobladillo=.008, sarga=False), alto=.09, cuello=.23, vuelo=.40, nombre="cuello", pesa="ropa")
    t = _sayo(k, T.lana("reino", arruga=1.3, gasta=.28, sarga=False), [abajo[0], cuello], ruedo=.64, vuelo=1.45, manga=.53, puno=.215, brazo=.250, arruga_manga=1.10, cruza=.12, borra=("torso", "brazo"))
    t.P = t.P + normales(*t.cerrada())[np.unique(t.une, return_inverse=True)[1]] * .004
    delantal, tira = Q.delantal(k, Q.cuero_de_fragua(T.rgb(.20, .145, .105), T.rgb(.42, .29, .17), .7), sobre=[cuello, t], ruedo=.50)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .036, T.correa(T.rgb(.33, .21, .125)))
    cuelga = [G.punta_de_cinto(campo, aro, d, T.correa(T.rgb(.33, .21, .125)), 14, .20, .030, niveles=2), *Q.colgada(Q.martillo(largo_=.32, cabeza=.14), aro, d, 82, .85, .020, nombre="martillo_chico")]
    vuelta = G.canon(k, T.pelaje(OSO, .024), ((.0, .002), (.015, .014), (.07, .020), (.14, .020), (.20, .014), (.225, .003)), "antebrazo", sobre=t, nombre="vuelta_de_manga", importa=1.2)
    muneca = G.canon(k, T.cuero(T.rgb(.27, .165, .10), dobladillo=.006, capas=[_atado]), ((.56, .004), (.58, .009), (.76, .009), (.94, .010), (.96, .005)), "antebrazo", nombre="munequeras")
    vincha = G.canon_de_cabeza(k, T.cuero(T.rgb(.25, .145, .085), dobladillo=.005, uso=.5), ((-.001, .012), (.001, .019), (.018, .021), (.034, .019), (.036, .012)), baja=.060, inclina=.10, nombre="vincha", niveles=4)
    return entregar_todo([*abajo, cuello, t, delantal, tira, cinto, vuelta, muneca] + cuelga + [vincha, *Q.mazo(), *Q.tenazas(pieza=Q.al_rojo())], c, (5800, 1650, 440))


def _runas(cera=T.rgb(.46, .325, .19), tinta=T.rgb(.13, .045, .03), alto=.030, letra=.017, semilla=560):
    """Runas talladas y teñidas, del lado que lee: un palo derecho y dos ramas, distintas en cada letra, entre dos rayas."""
    base = Q.tabla(cera, semilla)

    def pintar(L):
        base(L)
        o, V = G._origen("escudo"), L.prenda.P
        x, z = L.p[..., 0] - o[0], L.p[..., 2] - V[:, 2].mean()
        an, al = np.abs(V[:, 0] - o[0]).max(), np.ptp(V[:, 2]) / 2
        i, f = np.floor(x / letra), np.floor(z / (alto * 1.35))
        u, v = np.mod(x, letra) - letra / 2, np.mod(z, alto * 1.35) - alto * .675
        dado = lambda s: np.mod(np.sin(i * 12.9898 + f * 78.233 + s * 37.7) * 43758.5453, 1)
        w = lambda d: T.suave(.0021, .0011, np.abs(d))
        m = w(u + .003)
        for s in (1, 2):
            baja = (dado(s) - .5) * alto * .55
            m = np.maximum(m, w((v - baja - (u + .003) * np.where(dado(s + 5) > .5, 1.3, -1.3)) * .7) * (u > -.003) * (u < .0065))
        m = m * T.suave(alto * .44, alto * .40, np.abs(v))
        m = np.maximum(m, w(np.abs(v) - alto * .56)) * T.suave(an * .93, an * .89, np.abs(x)) * T.suave(al * .93, al * .88, np.abs(z)) * T.suave(.15, .5, -L.n[..., 1])
        L.h -= .0016 * m
        L.poner(m * .92, tinta, .85, 0, 0)
    return pintar


def cientifico(c):
    """El sabio de las runas: toga larga del reino con guarda de tablillas, piel de lobo angosta, gorro alto de piel, barba larga; lee una tabla tallada, y del cinto cuelgan un cuerno, la bolsa y varillas."""
    k = medidas.de(c)
    z = 1.045
    abajo = _piernas(k, T.rgb(.23, .20, .17), barro=.10, corto=False)
    crema = T.rgb(.66, .59, .43)
    t = G.tunica(k, T.lana("reino", gasta=.12, arruga=1.3, barro=.14, capas=[T.guarda(crema, T.rgb(.36, .09, .06), .010, .044, .050, "zigzag")]), ruedo=.25, holgura=1.22, vuelo=1.75, arruga_manga=1.04, puno=.225, brazo=.250, pliegues=(.066, .015), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("brazo", "muslo")).cortar(.0135)
    _cenir(t, k, z, encima_de=abajo[:1], dobla=1.2e-5, segundos=2.8)
    t.P = t.P + normales(*t.cerrada())[np.unique(t.une, return_inverse=True)[1]] * (.014 * T.suave(1.02, .94, t.P[:, 2]))[:, None]          # al andar, las calzas la atravesaban
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .036, T.correa(T.rgb(.22, .135, .08)))
    bronce = T.bronce(T.rgb(.62, .46, .22), canto=.002)
    p, af, l = F.en_el_aro(aro, d, 112, .030, -.030)
    q = np.linspace(0, 1, 9)[:, None]
    cuerno = F.tubo("cuerno_de_beber", p + l * (.105 - .20 * q) + np.array([0, 0, -1.]) * (.02 + .085 * np.sin(np.pi * q * .85)) + af * .012, .0045 + .0215 * (1 - q[:, 0]), 10, T.cuerno(), pesa="falda", importa=.8, niveles=2)
    cuelga = [G.hebilla(aro, d, bronce, 184, .042, .046), G.punta_de_cinto(campo, aro, d, T.correa(T.rgb(.22, .135, .08)), 174, .24, .030, niveles=2), cuerno, G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .21, .125), dobladillo=.008), 232), Q.estuche(aro, d, 146, T.corteza(T.rgb(.46, .32, .19)), clase=1)]
    piel = _piel(k, T.pelaje(LOBO, .034), [t], "piel_de_lobo", alto=.130, cuello=.32, vuelo=.70)
    gorro = G.casco(k, T.pelaje(OSO, .030), ((.99, -.004), (1.07, .010), (1.09, .040), (1.06, .078), (.92, .108), (.55, .122), (0, .126)), .020, .046, .14, nombre="gorro")
    varas = Q.rollos_a_la_espalda(k, T.corteza(T.rgb(.50, .36, .21)), T.madera(T.rgb(.62, .48, .31)), encima_de=[t, piel], cuantos=4, largo_=.52, radio=.019, nombre="varas")
    return entregar_todo([*abajo, t, cinto] + cuelga + [piel, *varas, gorro, *Q.tablilla(Q.tabla(T.rgb(.34, .22, .13), 562), _runas(), alto=.27, ancho=.32, marco=.016), *Q.baston(T.corteza(T.rgb(.30, .20, .125)), puno=bronce)], c, (5700, 1620, 435))


# el pelo del rey y del sabio: melena y barba más largas que las de todos los días. Las trenzas del adulto son para los demás. El tipo de hebra, el que cada uno ya tiene
def _barbado(largo, centro, melena, angosta=.25, alto=.0105):
    return dict(peinado=dict(estilo="hacia_atras", largo=melena, alto=alto, filas_=((.0005, 15, .14), (.038, 10, .15), (.080, 7, .15)), nuca=9, ancho=.034),
                bigote=dict(estilo="bigote", largo=.034, cae=.030, corto=.011, grueso=.0054, tipo="ondas", n=9),
                barba_forma=dict(estilo="barba", largo=largo, centro=centro, alto=.015, tipo="ondas", angosta=angosta, n=11, tramos=4, filas=((0, (5, 3)), (.012, (3, 4)), (.026, (0, 1, 2)))))


REYES = [_barbado(.045, .105, .115), _barbado(.050, .130, .120, .35), _barbado(.060, .150, .110, .20)]
SABIOS = [_barbado(.040, .115, .115, .55), _barbado(.045, .150, .120, .60), _barbado(.055, .175, .125, .55, .0085)]
OFICIO = dict(persona=1, adornos=False)
ASPECTOS = {"soldado": dict(persona=1, maneras=("arma", "suelto"), pelo_hasta=(1.668, .10), adornos=False, prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto"), prendas=aldeano),
            "general": dict(persona=1, maneras=("arma", "suelto"), pelo_hasta=(1.668, .10), adornos=False, prendas=general),
            "rey": dict(persona=1, maneras=("arma", "suelto"), pelo_hasta=(1.668, .10), adornos=False, cabellera=dict(enumerate(REYES)), prendas=rey),
            "constructor": OFICIO | dict(maneras=("tablon", "martillo", "suelto"), pelo_hasta=(1.668, .10), prendas=constructor),
            "minero": OFICIO | dict(maneras=("hombro", "pico", "suelto"), pelo_hasta="capucha", prendas=minero),
            "obrero": dict(persona=1, maneras=("tenazas", "martillo", "suelto"), prendas=obrero),
            "cientifico": OFICIO | dict(maneras=("rollo", "suelto"), pelo_hasta=(1.660, .10), cabellera=dict(enumerate(SABIOS)), prendas=cientifico)}
