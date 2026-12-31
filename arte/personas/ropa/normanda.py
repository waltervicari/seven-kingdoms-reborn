"""La ropa de los normandos. El soldado es el caballero de la lámina, el ícono y el dibujo del mapa de 1997 (ante la duda manda la miniatura); el aldeano, del que no hay
lámina, un campesino del siglo XI; el rey y el general, los de sus íconos. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import fundas as F
import guardarropa as G
import herramientas as Q
import medidas
import normanda_acero as V
import telas as T
from entrega import entregar_todo, normales


def _con_cinto(k, t, z, sube=.05, limite=.012, frunce=.80, **caer):
    """Deja caer la prenda y la ciñe a la altura z; sube: cuánta tela queda abuchada por encima."""
    return t.caer(k, aprieta=[(np.abs(t.st[:, 1] - z - sube) < .018, z, limite, .6, 1.4, frunce)], **caer)


def _tiro():
    return G.ballesta(T.madera(T.rgb(.36, .24, .14)), T.acero(T.HIERRO, abolla=.3), T.lana(T.CREMA, dobladillo=0))


def aldeano(c):
    k = medidas.de(c)
    calzas = G.calzas(k, T.lana(T.rgb(.40, .33, .25), barro=.30, dobladillo=0, tinte=.9))
    vendas = G.vendas(k, T.venda(T.rgb(.63, .55, .42), barro=.34), sobre=calzas)
    zapatos = G.calzado(k, T.cuero(T.rgb(.25, .165, .105), barro=.075, dobladillo=.012))
    t = G.tunica(k, T.lana(T.rgb(.47, .37, .26), barro=.30, tinte=.9, arruga=1.5), ruedo=.53, holgura=1.20, vuelo=2.0, pliegues=(.062, .016), arruga_manga=1.18, pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    z = 1.045
    _con_cinto(k, t, z, dobla=8e-6, segundos=2.8, encima_de=[calzas])
    campo = t.capa.copia().tela(*t.cerrada())
    suela = T.rgb(.27, .16, .095)
    cinto, aro, d = F.cincha("cinto", campo, z, .036, T.correa(suela))
    hierro = T.acero(T.rgb(.42, .40, .38), abolla=.2, oxido=.4)
    cuelga = [G.hebilla(aro, d, hierro, 186), G.punta_de_cinto(campo, aro, d, T.correa(suela, agujeros=.03), 176), G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 236),
              G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 112)]
    capucha = G.capucha(k, T.lana("reino", dobladillo=.018), puesta=False, vuelo=.80, encima_de=[t])
    # lo que no llevan todos: así, en un grupo, no son diez veces el mismo
    algunos = [G.parche(t, -.13, .80, .11, .10, T.retazo(T.rgb(.40, .36, .30), barro=.3), clase=1, nombre="parche_adelante"), G.parche(t, .15, .72, .10, .13, T.retazo(T.rgb(.44, .30, .20), barro=.3), -6, "atras", 3, "parche_atras"),
               G.sombrero(k, T.paja(), copa=.060, punta=.028, ala=.112, cae=.026, baja=.060, clase=2, dens=.8)]
    return entregar_todo([calzas, vendas, zapatos, t, cinto] + cuelga + algunos + [capucha, G.garrote(T.madera(T.rgb(.34, .24, .15))), _tiro()], c)


def _piernas_de_acero(k, malla, **tono):
    """Muslos de malla, rodilleras, grebas y escarpes."""
    calzas = G.calzas(k, malla, abajo=.452, arriba=.86, hueco=.010, arruga=1.04, ancho=1.05, peso=3, dobla=6e-6, nombre="calzas", borra=("muslo", "pierna"))
    escarpes = G.calzado(k, T.armadura(laminas=.030, semilla=236, **tono), cana=.150, cuero=.010, punta=.022, nombre="escarpes", importa=1.4)
    grebas = G.canon(k, T.armadura(costado=True, abolla=.8, semilla=232, **tono), ((.098, .018), (.106, .017), (.128, .0125), (.17, .0075), (.24, .008), (.32, .009), (.40, .010), (.440, .015), (.470, .022)), nombre="grebas", importa=2.0, borra=("pierna",))
    return [calzas, escarpes, grebas, *G.rodilleras(k, T.armadura(abolla=.8, semilla=234, **tono), calzas)]


def soldado(c):
    """El caballero de acero de la lámina, el ícono y el dibujo del mapa de 1997: yelmo ceñido, gorjal, peto con el león, cota de malla en brazos y muslos, brazales, rodilleras, grebas
    y escarpes. Del reino: las mangas cortas y el faldón del jubón, que asoma por debajo del peto, y el escudo; en el dibujo del mapa el azul también está en los hombros y la cintura."""
    k = medidas.de(c)
    z = 1.045
    malla = T.cota(barro=.0, oxido=.14)
    calzas, escarpes, grebas, *rodillas = _piernas_de_acero(k, malla, tono=V.ACERO)
    calzas = G.con_fondo(k, calzas, malla, z=.850)                                # con faldón corto, al caído se le veía la ropa por dentro
    cota = G.tunica(k, T.cota(oxido=.14), ruedo=.80, holgura=1.08, vuelo=1.06, arruga_manga=1.05, puno=.130, brazo=.195, nombre="cota", pesa="falda", peso=4, borra=("torso", "brazo")).cortar(.0125)
    _con_cinto(k, cota, z, sube=.02, dobla=6e-6, segundos=1.8, encima_de=[calzas])
    dorado = T.rgb(.58, .43, .16)
    pano = T.lana("reino", dobladillo=0, gasta=.12, sarga=False, relieve=1.0, rug=.86, arruga=1.5, capas=[T.franja(.004, .020, dorado)])
    jubon = G.tunica(k, pano, ruedo=.725, holgura=1.10, vuelo=1.13, manga=.40, puno=.215, brazo=.235, infla=.012, pliegues=(.066, .016), nombre="jubon", pesa="faldellin", borra=("torso",)).cortar(.0125)
    _con_cinto(k, jubon, z, sube=.02, limite=.018, dobla=9e-6, segundos=2.4, separa=.009, encima_de=[calzas, cota])
    V.plegar(jubon, .90, .75, .011)
    peto = G.coraza_de_chapa(k, V.peto_con_leon(T.armadura(T.rgb(.72, .70, .66), abolla=.12, semilla=250, oxido=.16, metal=.72, rug=.22), T.leon(.112, .0, 1.255), T.rgb(.70, .52, .20)), hueco=.020, abajo=(.965, .990), escote=(.090, 1.420, 1.462), sisa=(.158, .30), relieve=0, encima_de=[cota, jubon], nombre="peto", importa=1.8)
    V.despegar(peto, G._con(k, [cota, jubon]))                                      # que el jubón no asome por la chapa
    faldar = V.escarcelas(k, T.armadura(V.ACERO, abolla=.3, semilla=254, laminas=.043), jubon)
    brazales = G.canon(k, T.armadura(V.ACERO, abolla=.6, semilla=238), ((.17, .013), (.19, .022), (.24, .015), (.36, .0115), (.60, .0095), (.86, .0095), (.92, .012), (.99, .020), (1.01, .021)), "antebrazo", sobre=cota, nombre="brazales", importa=1.5)
    campo = G._con(k, [cota, jubon, peto, faldar])
    suela = T.rgb(.13, .095, .07)
    cinto, aro, d = F.cincha("cinto", campo, z, .036, T.correa(suela))
    oro = T.oro(T.rgb(.66, .48, .17), .2, .28)
    cuelga = [G.hebilla(aro, d, oro, 184, .050, .050), G.punta_de_cinto(campo, aro, d, T.correa(suela, agujeros=.03), 174, .15, .032, niveles=2)]
    gola = V.gorjal(k, T.armadura(V.ACERO, abolla=.3, semilla=252, laminas=.030), [cota, jubon, peto])
    # con el yelmo y el uniforme eran todos el mismo: la mayoría lleva la visera baja, de dos formas, y uno de cada cuatro la levanta
    casco, visera = V.yelmo_cenido(k, T.armadura(T.rgb(.64, .625, .59), semilla=240, abolla=.35, oxido=.16), V.respiros(k, T.armadura(T.rgb(.64, .625, .59), semilla=242, abolla=.35, oxido=.12)),
                                   T.armadura(semilla=244, tono=T.rgb(.80, .78, .73)), {"baja": 1, "hocico": 2, "alta": 3})
    acero = T.armadura(semilla=246, oxido=.2)
    esc = G.escudo(G.tarja(.81, .475), T.escudo_pintado(T.leon(.215, .015, .450), tajos=5, salta=-.05), T.cuero(T.rgb(.36, .25, .16)), acero, agarre=.41, canto=.036, curva=(.62, .10))
    puno, guarda = T.cuero(T.rgb(.10, .075, .06)), T.oro(T.rgb(.70, .50, .17), .25, .28)
    esp = G.espada(T.acero(T.rgb(.75, .76, .78), abolla=.15, oxido=.06, rug=.24), guarda, puno)
    return entregar_todo([calzas, escarpes, grebas, *rodillas, cota, jubon, faldar, peto, brazales, cinto] + cuelga + [gola, casco, *visera, esc, esp, G.vaina(T.cuero(T.rgb(.14, .10, .08)), guarda), G.puno_en_la_vaina(guarda, puno), _tiro()], c, (7650, 2130, 570))        # sin pelo, que no se ve


# ================================================================ los oficios: el ejemplo a copiar. Ropa de trabajo propia, y se los reconoce por la silueta
LINO_CRUDO, CUERO_VIEJO, SUELA = T.rgb(.64, .59, .48), T.rgb(.36, .23, .135), T.rgb(.25, .165, .105)


def _abajo(k, pano, barro=.30, vendas=None):
    """Calzas, zapatos y, si van, las vendas."""
    lana = T.lana(pano, barro=barro, dobladillo=0, tinte=.9)
    calzas = G.con_fondo(k, G.calzas(k, lana, arriba=.88), lana)          # los sayos de trabajo son cortos: al caído, desde los pies, se le veía la ropa por dentro
    r = [calzas] + ([G.vendas(k, T.venda(vendas, barro=barro), sobre=calzas)] if vendas is not None else [])
    return r + [G.calzado(k, T.cuero(SUELA, barro=.075, dobladillo=.012))]


def _sobre_el_pelo(p, aire=.008):
    """La cofia y la caperuza se cortan sobre la cabeza sin pelo: se las despega lo que el pelo levanta."""
    m = p.cerrada()
    inv = np.unique(p.une, return_inverse=True)[1]
    n = normales(*m)[inv]
    p.P = p.P + n * (aire * T.suave(1.50, 1.56, p.P[:, 2]))[:, None]
    return p


def _cofia(k, pincel, **mas):
    """La cofia de lino de los artesanos, atada bajo el mentón."""
    p = G.capucha(k, pincel, esclavina=0, punta=-.012, abierta=.02, cabeza=-.016, hondo=.235, frente=-.108, dobla=5e-6, peso=.18, **{"nombre": "cofia", "pesa": "cabeza", "importa": 1.5} | mas)
    return _sobre_el_pelo(p)


def constructor(c):
    """Sayo corto del reino, cofia blanca, cinto cargado de herramientas; maza en la mano y tablones al hombro."""
    k = medidas.de(c)
    z = 1.045
    abajo = _abajo(k, T.rgb(.34, .27, .20))
    camisa = G.tunica(k, T.lana(LINO_CRUDO, dobladillo=.010, sarga=False, tinte=.6), ruedo=.80, holgura=1.12, vuelo=1.10, arruga_manga=1.12, puno=.125, brazo=.205, nombre="camisa", pesa="falda", borra=("brazo",)).cortar(.0125)
    camisa.caer(k, encima_de=abajo[:1], dobla=6e-6, peso=.2, segundos=1.6)
    t = G.tunica(k, T.lana("reino", barro=.0, arruga=1.4, gasta=.30, capas=[Q.polvo(T.rgb(.66, .60, .49), .28)]), ruedo=.665, holgura=1.24, vuelo=1.55, manga=.50, puno=.215, brazo=.245, pliegues=(.07, .012), infla=.012, nombre="sayo", pesa="falda").cortar(.0125)
    _con_cinto(k, t, z, dobla=1e-5, segundos=2.4, encima_de=[abajo[0], camisa])
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .046, T.correa(T.rgb(.27, .16, .095)), importa=1.2)
    cuelga = [G.hebilla(aro, d, T.acero(T.HIERRO, abolla=.2, oxido=.4), 184, .050, .058), *Q.cinto_de_herramientas(aro, d, campo=campo)]
    algunos = [G.parche(t, -.12, .84, .11, .10, T.retazo(T.rgb(.36, .33, .28)), clase=1), G.parche(t, .13, 1.25, .10, .11, T.retazo(T.rgb(.44, .30, .20)), -6, "atras", 3, "parche_atras")]
    return entregar_todo([*abajo, camisa, t, cinto] + cuelga + algunos + [_cofia(k, T.lana(T.rgb(.68, .65, .57), dobladillo=.008, sarga=False)), *Q.maza_de_madera(), *Q.tablones(atado=T.soga(T.rgb(.50, .40, .25), aro=.010, vuelta=.020, brillo=.2)), _tiro()], c)


def minero(c):
    """Caperuza en punta del reino, sayo pardo lleno de polvo, el cuero de sentarse atrás, el canasto con mineral y el pico al hombro."""
    k = medidas.de(c)
    z = 1.045
    abajo = _abajo(k, T.rgb(.27, .235, .20), .36, T.rgb(.47, .41, .33))
    polvo = Q.polvo(T.rgb(.58, .53, .45), .50)
    t = G.tunica(k, T.lana(T.rgb(.31, .265, .215), barro=.0, tinte=.8, arruga=1.4, capas=[polvo]), ruedo=.62, holgura=1.20, vuelo=1.60, arruga_manga=1.12, puno=.130, brazo=.225, pliegues=(.066, .013), nombre="sayo", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    _con_cinto(k, t, z, dobla=1e-5, segundos=2.4, encima_de=abajo[:1])
    cuero = Q.mandil(k, T.cuero(T.rgb(.23, .15, .095), dobladillo=.010, uso=.8, capas=[polvo]), [t], grados=0, ancho=.34, abajo=.36, ruedo=.655, peso=1.0, dobla=3.0e-4, nombre="cuero_de_atras")
    campo = cuero.capa.copia().tela(*cuero.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .044, T.correa(T.rgb(.24, .15, .09)))
    hierro = T.acero(T.HIERRO, abolla=.2, oxido=.5)
    cuelga = [G.hebilla(aro, d, hierro, 184), G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    capucha = G.capucha(k, T.lana("reino", dobladillo=.018, capas=[Q.polvo(T.rgb(.62, .57, .49), .30)]), punta=.105, vuelo=.86, esclavina=.255, encima_de=[t], borra=("cuello",), importa=1.5)
    _sobre_el_pelo(capucha, .006)
    cesto = Q.canasto(k, pincel_carga=Q.mineral(), encima_de=[t, capucha, cinto])
    algunos = [G.parche(t, -.12, .80, .11, .10, T.retazo(T.rgb(.42, .36, .28)), clase=1), G.parche(t, .11, .88, .10, .11, T.retazo(T.rgb(.22, .18, .15)), -6, clase=2, nombre="parche_2")]
    return entregar_todo([*abajo, t, cuero, cinto] + cuelga + algunos + [capucha, *cesto, *Q.pico(), _tiro()], c)


def obrero(c):
    """El herrero: camisa del reino arremangada, brazos al aire, delantal largo de cuero, bonete de cuero; el mazo en una mano y las tenazas con el hierro caliente en la otra."""
    k = medidas.de(c)
    z = 1.045
    abajo = _abajo(k, T.rgb(.25, .21, .175), .26)
    cuello = G.esclavina(k, T.lana(LINO_CRUDO, dobladillo=.008, sarga=False), alto=.09, cuello=.23, vuelo=.40, nombre="cuello", pesa="ropa")          # tapa el escote, y así se puede borrar la piel del pecho y del hombro, que asomaba al levantar el mazo
    t = G.tunica(k, T.lana("reino", arruga=1.3, gasta=.26, sarga=False, tinte=.0), ruedo=.70, holgura=1.20, vuelo=1.40, manga=.53, puno=.215, brazo=.250, pliegues=(.07, .012), nombre="camisa", pesa="falda", cruza=.12, borra=("torso", "brazo")).cortar(.0125)
    _con_cinto(k, t, z, dobla=8e-6, segundos=2.4, encima_de=[abajo[0], cuello])
    t.P = t.P + normales(*t.cerrada())[np.unique(t.une, return_inverse=True)[1]] * .004                # los brazos van desnudos: que no asomen por la manga
    delantal, tira = Q.delantal(k, sobre=[t], ruedo=.50)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .034, T.correa(T.rgb(.20, .125, .08)))
    cuelga = [G.punta_de_cinto(campo, aro, d, T.correa(T.rgb(.20, .125, .08)), 14, .20, .030, niveles=2), G.bolsa(campo, aro, d, T.cuero(T.rgb(.30, .19, .11), dobladillo=.008), 84, clase=1), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 280, clase=2)]
    vuelta = G.canon(k, T.lana(LINO_CRUDO, dobladillo=0, sarga=False, relieve=1.4), ((.0, .002), (.015, .013), (.06, .017), (.12, .012), (.16, .017), (.22, .013), (.235, .003)), "antebrazo", sobre=t, nombre="vuelta_de_manga", importa=1.2)       # la manga arrollada en el codo, donde termina la piel
    bonete = G.casco(k, T.cuero(T.rgb(.15, .10, .075), dobladillo=.008, uso=.7), ((1.0, -.004), (1.03, .010), (1.02, .034), (.91, .062), (.66, .084), (.32, .094), (0, .096)), .013, .050, .16, nombre="bonete")
    muneca = G.canon(k, T.cuero(T.rgb(.27, .17, .10), dobladillo=.006), ((.70, .004), (.72, .008), (.94, .009), (.96, .005)), "antebrazo", nombre="munequeras")
    return entregar_todo([*abajo, cuello, t, delantal, tira, cinto, vuelta, muneca] + cuelga + [bonete, *Q.mazo(), *Q.tenazas(pieza=Q.al_rojo()), _tiro()], c)


def cientifico(c):
    """El letrado: toga larga del reino con guarda clara, esclavina de paño oscuro forrada en piel, birrete; lee un rollo, lleva otros a la espalda, y del cinto un libro y el astrolabio."""
    k = medidas.de(c)
    z = 1.045
    abajo = _abajo(k, T.rgb(.23, .20, .18), .10)
    crema = T.rgb(.66, .60, .46)
    t = G.tunica(k, T.lana("reino", gasta=.10, arruga=1.3, barro=.16, capas=[T.franja(.012, .040, crema), T.franja(.050, .056, crema)]), ruedo=.25, holgura=1.22, vuelo=1.75, arruga_manga=1.04, puno=.215, brazo=.250, pliegues=(.066, .015), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("brazo", "muslo")).cortar(.0135)
    _con_cinto(k, t, z, dobla=1.2e-5, segundos=2.8, encima_de=abajo[:1])
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .030, T.correa(T.rgb(.17, .11, .075)))
    cuelga = [G.hebilla(aro, d, T.bronce(T.rgb(.66, .48, .20), canto=.002), 184, .036, .038), *Q.libro_al_cinto(aro, d, 108), Q.astrolabio(aro, d, 216), Q.estuche(aro, d, 146, clase=1), Q.compas(aro, d, 150, clase=2)]
    capa = G.esclavina(k, T.lana(T.rgb(.17, .145, .14), dobladillo=0, capas=[T.orla_de_piel(.034, T.rgb(.60, .54, .44))]), alto=.215, cuello=.29, vuelo=.80, encima_de=[t], nombre="esclavina")
    birrete = G.casco(k, T.lana(T.rgb(.155, .125, .125), dobladillo=.010, sarga=False, relieve=.5), ((1.0, -.006), (1.04, .010), (1.04, .034), (1.17, .062), (1.20, .082), (1.02, .100), (.55, .108), (.12, .112), (.05, .128), (0, .130)), .018, .044, .14, nombre="birrete")
    rollos = Q.rollos_a_la_espalda(k, encima_de=[t, capa])
    return entregar_todo([*abajo, t, cinto] + cuelga + [capa, *rollos, birrete, *Q.rollo(Q.escrito(dibujo="plano")), *Q.baston(), _tiro()], c)


# ================================================================ los que mandan
ORO, VINO, ARMINO, AZABACHE = T.rgb(.72, .53, .20), T.rgb(.205, .040, .048), T.rgb(.70, .675, .61), T.rgb(.055, .045, .045)


def _armino(L):
    """Armiño: piel blanca con las colitas negras puestas en tresbolillo."""
    T.pelaje(ARMINO, .026, semilla=520)(L)
    f = np.floor(L.t / .052)
    x, y = np.mod(L.s / .056 + .5 * np.mod(f, 2), 1) - .5, np.mod(L.t / .052, 1) - .5
    m = T.suave(.0075, .0045, np.abs(x) * .056 + .10 * np.maximum(0, .10 - y) * .052) * T.suave(.26, .22, np.abs(y))
    L.color = L.color * (1 - m[..., None]) + AZABACHE * m[..., None]


def _rombos(color, paso=.150, desde=.085):
    """Capa: rombos bordados en oro, sembrados en el paño."""
    def capa(L, luz):
        f = np.floor(L.t / paso)
        x, y = np.mod(L.s / paso + .5 * np.mod(f, 2), 1) - .5, np.mod(L.t / paso, 1) - .5
        d = (np.abs(x) * 1.35 + np.abs(y)) * paso
        m = np.maximum(T.suave(.043, .040, d) * T.suave(.021, .024, d), T.suave(.013, .010, d)) * T.suave(desde, desde + .01, L.borde)
        L.h += .0010 * m
        T._tono(L, m, color, luz * (1.05 + .2 * np.sin((L.s + L.t) / .0009)), .6, .0)
    return capa


def corona(k, metal, piedras, hueco=.028, baja=.054, inclina=.06, alto=.092, valle=.046, puntas=8, bola=True, nombre="corona"):
    """Corona abierta de florones: un aro que sube en puntas, con un cordón arriba y otro abajo, piedras engarzadas y una perla en cada punta. Devuelve la corona y sus piedras.
    valle: hasta dónde llega el aro entre punta y punta. Va por encima del pelo."""
    o = k.J["ojos"]
    aro = k.anillo(np.array([0, o[1] + .085, o[2] + baja]), (0, -inclina, 1), (0, -1, 0), puntas * 8, k.tri("cabeza"), hueco)
    e = aro.mean(0)
    n = (aro - e) * [1, 1, 0]
    n /= np.linalg.norm(n, axis=1)[:, None]
    j = np.arange(len(aro)) % 8
    d = np.minimum(j, 8 - j)                                                      # 0 en la punta; 4 en el valle
    # el florón: fino en el arranque, ancho en el medio y en punta
    sube = np.array([1.0, .74, .38, .08, 0])[d]
    tope = valle + (alto - valle) * sube
    zs = np.linspace(0, 1, 7)
    P = np.array([aro + n * (.002 + .016 * z ** 1.5 + .003 * np.sin(np.pi * z)) + np.array([0, 0, 1.]) * (tope * z)[:, None] for z in zs])
    ps = [F.grilla("aro", P, metal, grueso=.004), F.cinta("cordon_bajo", aro + n * .003 + [0, 0, .006], n, .011, .0060, metal, True, .6), F.cinta("cordon_alto", aro + n * .0055 + [0, 0, valle - .008], n, .008, .0055, metal, True, .6)]
    Xs, engarce = [], []
    for i in range(puntas):
        q = i * 8
        lado, arriba = np.cross(n[q], [0, 0, 1.]), np.array([0, 0, 1.])
        if bola:
            engarce.append(F.secciones(f"perla{i}", [P[-1, q] + arriba * z for z in (-.004, .001, .006, .011, .013)], [lado] * 5, [n[q]] * 5, [(r, r) for r in (.004, .0075, .0085, .005, .001)], 8, pincel=metal))
        g = aro[q] + n[q] * .0045 + arriba * .024
        Xs.append(F.secciones(f"piedra{i}", [g + n[q] * z for z in (-.003, .003, .007, .010)], [lado] * 4, [arriba] * 4, [(.0125 * r, .0105 * r) for r in (1, 1, .7, .1)], 8, pincel=piedras[i % len(piedras)]))
    duro = {"pesa": "cabeza", "dobladillo": 0}
    return [F.unir(nombre, ps + engarce, **duro | {"importa": 2.4, "niveles": 4}), F.unir(nombre + "_piedras", Xs, **duro | {"importa": .7, "niveles": 2})]


def manto_real(k, pincel, largo_=1.16, cuello=.66, ancho=1.14, encima_de=(), separa=.012, paso=.0145, afuera=.0, nombre="manto", **mas):
    """El manto de G.manto prendido adelante, cortado en trapecio: angosto en el cuello y ancho abajo. El rectangular, si es ancho, se cae en la espalda y deja ver lo de abajo."""
    from molde import Pano, Prenda
    a, b, sh = cuello / 2, ancho / 2, k.J["hombro_i"][2] + .075
    p = lambda *q: np.array(q, float)
    lados = {"abajo": p((-b, -largo_), (b, -largo_)), "der": p((b, -largo_), (a, 0)), "arriba": p((a, 0), (-a, 0)), "izq": p((-a, 0), (-b, -largo_))}

    def poner(st):
        baja = -st[:, 1]
        g = st[:, 0] / (a + (b - a) * baja / largo_) * np.pi * .985
        r = .115 + .16 * T.suave(0, .24, baja) + .05 * T.suave(.2, .9, baja) + .018 * np.sin(g * 9) * T.suave(.1, .5, baja)
        return np.stack([-np.sin(g) * r * 1.12, np.cos(g) * r * .92 - .005, sh + .035 - .10 * T.suave(0, .22, baja) - np.clip(baja - .20, 0, None)], 1)
    q = Prenda(nombre, [Pano("manto", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel, **{"pesa": "manto", "suaviza": 8, "falda": (.585, .500, (.38, .12))} | mas).cortar(paso)
    broche = (np.abs(q.st[:, 0]) > a - .02) & (q.st[:, 1] > -.03)
    q.caer(k, encima_de, fija=broche * 1.0, segundos=2.6, peso=.45, dobla=1.4e-5, separa=separa)
    q.P = q.P + normales(*q.cerrada())[np.unique(q.une, return_inverse=True)[1]] * (afuera * T.suave(1.15, .70, q.P[:, 2]))[:, None]          # de la cintura para abajo, más afuera: al separar las piernas, la túnica lo atravesaba
    return q


def piedra(color, semilla=530):
    """Una gema tallada en cabujón: lisa y brillante."""
    def pintar(L):
        T._tono(L, 1 + 0 * L.h, color, .75 + .7 * np.clip(L.n[..., 2], 0, 1), .12)
    return pintar


def banda(z0, z1, color="reino"):
    """T.franja de z0 a z1 metros de altura en una túnica (la distancia al borde llega sólo a 20 cm): la banda ancha del reino, para el que de frente lo muestra poco, como el rey con el manto atrás."""
    def capa(L, luz):
        m = T.suave(z0 - .001, z0 + .001, L.t) * T.suave(z1 + .001, z1 - .001, L.t)
        L.h += .0008 * m
        T._tono(L, m, color, luz, .85)
    return capa


def rey(c):
    """El del ícono de 1997: corona de oro, melena ondeada y barba larga. Toga de color vino con guardas de oro, manto del reino sembrado de rombos y forrado de armiño, espada de puño dorado, siempre en la mano: la vaina atravesaba el manto."""
    k = medidas.de(c)
    z = 1.045
    oro = T.oro(ORO, .2, .26)
    abajo = _abajo(k, VINO, .0)[:1] + [G.calzado(k, T.cuero(T.rgb(.20, .075, .06), dobladillo=.012, uso=.2, capas=[T.franja(-.01, .014, ORO, .4)]), cana=.17)]
    guarda = [T.franja(-.01, .010, ORO, .35), T.galon(.040, T.rgb(.60, .44, .17), T.rgb(.16, .035, .035), .012), T.franja(.054, .060, ORO, .35), banda(.366, .620), banda(.620, .628, ORO)]
    t = G.tunica(k, T.lana(VINO, gasta=.05, arruga=1.3, sarga=False, rug=.72, capas=guarda), ruedo=.30, holgura=1.20, vuelo=1.70, arruga_manga=1.05, puno=.165, brazo=.235, pliegues=(.066, .015), nombre="toga", pesa="falda", falda=(.585, .500, (.38, .12)), borra=("brazo", "muslo", "torso")).cortar(.0135)
    _con_cinto(k, t, z, dobla=1.2e-5, segundos=2.8, encima_de=abajo[:1])
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .048, T.cuero(T.rgb(.17, .08, .055), uso=.2, capas=[T.tachones(.042, .0105, ORO)]), importa=1.2)
    cuelga = [G.hebilla(aro, d, oro, 180, .062, .066), G.punta_de_cinto(campo, aro, d, T.cuero(T.rgb(.17, .08, .055), uso=.2, capas=[T.franja(-.01, .006, ORO, .35)]), 171, .34, .036, niveles=2)]
    capa = manto_real(k, T.lana("reino", gasta=.05, sarga=False, relieve=.8, capas=[_rombos(T.rgb(.66, .43, .09), .165), T.orla_de_piel(.055, ARMINO)]), encima_de=[t, cinto], dens=.75, importa=1.3)
    cuello = G.esclavina(k, _armino, alto=.170, cuello=.265, vuelo=.76, encima_de=[t, capa], nombre="armino", grueso=.013, dobladillo=.012, importa=1.5)
    cuello.P = cuello.P + normales(*cuello.cerrada())[np.unique(cuello.une, return_inverse=True)[1]] * .008
    guarda_, puno = T.oro(ORO, .2, .26), T.cuero(T.rgb(.22, .05, .05))
    esp = G.espada(T.acero(T.rgb(.78, .79, .80), abolla=.10, oxido=.0, rug=.20), guarda_, puno, .84)
    return entregar_todo([*abajo, t, cinto] + cuelga + [capa, cuello, *corona(k, oro, [piedra(T.rgb(.50, .03, .05)), piedra(T.rgb(.05, .16, .42))]), esp, _tiro()], c, (5900, 1700, 455))


def general(c):
    """El caballero que manda: el yelmo del ícono, siempre abierto, con filos de oro y penacho; sobreveste claro con el león, hombreras de acero, la capa del reino y el león de oro en el escudo."""
    k = medidas.de(c)
    z = 1.045
    pavon = dict(tono=T.rgb(.60, .58, .55))
    malla = T.cota(oxido=.10)
    oro = T.oro(ORO, .2, .26)
    calzas, escarpes, grebas, *rodillas = _piernas_de_acero(k, malla)
    sayo = G.tunica(k, T.cota(oxido=.10, ribete=ORO), ruedo=.80, holgura=1.12, vuelo=1.10, arruga_manga=1.06, puno=.135, brazo=.215, nombre="cota", pesa="falda", peso=4, borra=("torso", "brazo")).cortar(.0125)
    _con_cinto(k, sayo, z, sube=.02, dobla=6e-6, segundos=1.8, encima_de=[calzas])
    claro = T.lana(T.rgb(.60, .56, .47), dobladillo=0, gasta=.10, sarga=False, relieve=.8, rug=.80, arruga=1.0, capas=[T.figura_bordada(T.leon(.150, .0, 1.245), T.rgb(.58, .38, .07)), T.solo_abajo(T.franja(-.01, .085, "reino")), T.solo_abajo(T.franja(.088, .100, ORO, .35))])
    veste = G.tunica(k, claro, ruedo=.610, holgura=1.28, vuelo=1.30, manga=.11, puno=.25, brazo=.265, sisa=.195, escote=(.090, .050, .012), infla=.026, pliegues=(.09, .010), nombre="sobreveste", pesa="falda", borra=("torso",)).cortar(.0125)
    _con_cinto(k, veste, z, sube=.035, limite=.022, dobla=1.6e-5, segundos=2.4, separa=.011, encima_de=[calzas, sayo])
    brazales = G.canon(k, T.armadura(abolla=.6, semilla=238, **pavon), ((.21, .012), (.23, .021), (.27, .016), (.36, .0125), (.60, .0105), (.86, .0105), (.92, .013), (.99, .020), (1.01, .021)), "antebrazo", sobre=sayo, nombre="brazales", importa=1.4)
    hombros = G.hombreras(k, T.armadura(laminas=.055, semilla=540), [sayo, veste], desde=-.060, hasta=.165, abre=100, laminas=4, bulto=.020, monta=.009, importa=1.4)
    campo = veste.capa.copia().tela(*veste.cerrada())
    suela = T.rgb(.13, .085, .06)
    cinto, aro, d = F.cincha("cinto", campo, z, .046, T.cuero(suela, uso=.3, capas=[T.tachones(.042, .0095, ORO)]))
    cuelga = [G.hebilla(aro, d, oro, 184, .058, .060), G.punta_de_cinto(campo, aro, d, T.correa(suela, agujeros=.03), 174, .20, .036, niveles=2)]
    capa = G.manto(k, T.lana("reino", gasta=.10, sarga=False, capas=[T.franja(.014, .034, T.rgb(.66, .60, .46)), T.franja(.040, .046, ORO, .3)]), 1.02, .90, "adelante", encima_de=[sayo, veste, hombros, cinto], separa=.012, nombre="capa", dens=.65, importa=1.2)
    capa.P[:, 2] -= np.maximum(capa.P[:, 2] - k.J["cuello"][2] + .040, 0) * .85   # el borde del cuello se paraba y volcaba por encima de la gola
    gola = V.gorjal(k, T.cota(ribete=ORO, ancho_ribete=.020, oxido=.10), [sayo, veste, capa], nombre="gola")
    cu = k.J["cuello"]                                                            # y lo que queda tapado, más adentro, así no asoma
    capa.P[:, :2] += (cu[:2] - capa.P[:, :2]) * (.16 * V.suave(cu[2] - .085, cu[2] - .055, capa.P[:, 2]))[:, None]
    casco, visera = V.yelmo_cenido(k, T.armadura(semilla=240, **pavon), V.respiros(k, T.armadura(semilla=242, **pavon)), oro, {"alta": 0}, nuca=.020)
    # el penacho sale de atrás de la visera y cae por la nuca
    o, p = k.J["ojos"], casco.P
    eje = np.array([0, o[1] + .085, o[2] + .030])
    m = p[(np.abs(p[:, 0]) < .012) & (p[:, 2] > eje[2] + .004)]
    m = m[np.argsort(np.arctan2(m[:, 1] - eje[1], m[:, 2] - eje[2]))] * [0, 1, 1]
    cresta = G.cimera(k, T.crin(("reino", "reino", T.rgb(.70, .66, .55)), .030), oro, m, eje, alto=(.060, .125, .115, .070), ancho=.020, desde=.36, cola=.19, nombre="penacho")
    acero = T.armadura(semilla=246, oxido=.1)
    esc = G.escudo(G.tarja(.81, .475), T.escudo_pintado(T.leon(.235, .015, .450), color_figura=T.rgb(.78, .56, .16), tajos=2, salta=-.05), T.cuero(T.rgb(.36, .25, .16)), oro, agarre=.41, canto=.040, curva=(.62, .10))
    puno = T.cuero(T.rgb(.22, .05, .05))
    esp, enc, vai = G.espada(T.acero(T.rgb(.75, .76, .78), abolla=.15, oxido=.04, rug=.22), oro, puno), G.puno_en_la_vaina(oro, puno), G.vaina(T.cuero(T.rgb(.20, .06, .055)), oro)
    return entregar_todo([calzas, escarpes, grebas, *rodillas, sayo, veste, brazales, hombros, cinto] + cuelga + [capa, gola, casco, *visera, *cresta, esc, esp, vai, enc, _tiro()], c, (7300, 2050, 550))


# el pelo del rey y la barba del general, que no son los de todos los días: el joven, el adulto y el mayor. El tipo de hebra, el que cada uno ya tiene: otro le achicaría la textura a los demás
def _barbado(tipo, largo, centro, melena, alto=.013):
    return dict(peinado=dict(estilo="hacia_atras", largo=melena, alto=alto, tipo=tipo, ondula=.0045, filas_=((.0005, 17, .15), (.034, 13, .16), (.070, 9, .17)), nuca=13, ancho=.034, suelto=.2),
                bigote=dict(estilo="bigote", largo=.034, cae=.022, corto=.011, grueso=.0050, tipo=tipo, n=9),
                barba_forma=dict(estilo="barba", largo=largo, centro=centro, alto=.015, tipo=tipo, angosta=.20, n=11, tramos=4, filas=((0, (5, 3)), (.012, (3, 4)), (.026, (0, 1, 2)))))


def _corta(tipo):
    """El general: sólo el bigote, que la barba atravesaría el yelmo."""
    return dict(peinado=[], barba_forma=[], bigote=dict(estilo="bigote", largo=.032, cae=.012, corto=.010, grueso=.0042, tipo=tipo, n=11))


def _coronado(tipo, largo, centro, corte, alto=.019):
    """El del ícono del rey: la melena sale por debajo de la corona, tapa las sienes y las orejas y cae hasta el cuello; barba larga."""
    return _barbado(tipo, largo, centro, 0) | dict(peinado=dict(estilo="melena", tipo=tipo, corte=corte, atras=corte - .020, frente=1.622, alto=alto, abre=.011, parejo=.012, ancho=.030, hileras=((.004, 12), (.030, 21), (.058, 22)), cenida=(1.612, 1.650)))


MELENUDOS = [_coronado("liso", .030, .060, 1.468), _coronado("ondas", .038, .085, 1.462), _coronado("ondas", .050, .105, 1.466, .016)]
BIGOTUDOS = [_corta("liso"), _corta("ondas"), _corta("ondas")]
OFICIO = dict(persona=1, pelo_hasta=(1.668, .10))
ASPECTOS = {"soldado": dict(persona=0, maneras=(), pelo=False, prendas=soldado), "aldeano": dict(persona=1, maneras=("libre", "suelto", "ballesta"), prendas=aldeano),
            "general": dict(persona=0, maneras=(), pelo_hasta=(1.585, 0), cabellera=dict(enumerate(BIGOTUDOS)), prendas=general),
            "rey": dict(persona=1, maneras=("arma", "suelto", "ballesta"), cabellera=dict(enumerate(MELENUDOS)), prendas=rey),
            "constructor": OFICIO | dict(maneras=("tablon", "martillo", "suelto", "ballesta_oficio"), pelo_hasta="cofia", prendas=constructor),
            "minero": OFICIO | dict(maneras=("hombro", "pico", "suelto", "ballesta_oficio"), pelo_hasta="capucha", prendas=minero),
            "obrero": OFICIO | dict(maneras=("tenazas", "martillo", "suelto", "ballesta_oficio"), prendas=obrero),
            "cientifico": OFICIO | dict(maneras=("rollo", "suelto", "ballesta_oficio"), prendas=cientifico)}
