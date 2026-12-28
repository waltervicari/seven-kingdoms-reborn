"""La ropa de los mogoles de la India, como en su lámina, su ícono y su dibujo del mapa de 1997. El soldado: casaca del reino hasta arriba de la rodilla, con cuello parado; faja blanca de
la que cuelga una punta larga; bandolera blanca del hombro derecho a la cadera izquierda; calzas grises ceñidas y arrugadas; babuchas doradas de punta vuelta; turbante blanco enrollado al
gorro del reino; talwar de guarnición dorada, y rodela de cuero con seis bochas y borde claro. El aldeano, del que no hay lámina: camisa larga del reino, calzón de algodón, paño al hombro y
turbante chico, como los campesinos de las miniaturas de Akbar. El rey y el general, por sus íconos: el turbante oscuro con cadenas de oro y rubí, y el verde y pardo con su joya; lo demás,
de las miniaturas de la corte. Al final, los oficios. La capa, los bordados y los aros de oro son los de persa.py. 7k-moderno. GPL-3.0-or-later."""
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
from persa import FALDA_LARGA, ORO, X, Y, Z, _aro_de_oro, _bola, _brocado, _capa, _cenir, _entregar, _filete, _joyas, _pano_enrollado  # noqa: F401

BLANCO, GRIS_, ALGODON = T.rgb(.665, .64, .585), T.rgb(.455, .45, .43), T.rgb(.61, .565, .465)
DORADO = T.rgb(.70, .50, .16)


def _aire(t, cuanto=.009):
    """De la cintura para abajo, la túnica ya caída, un poco más afuera: al andar, lo de abajo asomaba por el muslo."""
    n = normales(t.P, t.une[t.tri], len(t.P))[t.une]
    t.P = t.P + n * (cuanto * medidas.suave(1.0, .90, t.P[:, 2]))[:, None]


def _babuchas(k, pincel, sube=.034, **mas):
    """De punta larga, vuelta para arriba."""
    p = G.calzado(k, pincel, cana=.108, cuero=.008, punta=.046, nombre="babuchas", **mas)
    y = p.P[:, 1]
    p.P = p.P + np.stack([0 * y, 0 * y, sube * medidas.suave(y.min() + .062, y.min(), y) ** 1.6], 1)
    return p


def _tenido(color, ancho, sentido="s"):
    """El paño de un turbante, que cambia de tono de un individuo a otro."""
    base = T.pano_doblado(color, ancho, .0032 if sentido == "s" else .0018, sentido, semilla=172)

    def pintar(L):
        base(L)
        L.tinte = np.full_like(L.h, .9)
    return pintar


def _cola(k, turbante, sobre, pincel, **mas):
    """La punta del turbante, que a algunos les cuelga por la nuca."""
    campo = G._con(k, sobre)
    y = turbante.P[:, 1].max()
    z = np.linspace(1.735, 1.40, 13)
    c = np.stack([.030 + .012 * np.sin(z * 14), np.interp(z, (1.40, 1.62, 1.735), (y - .01, y + .002, y - .012)), z], 1)
    for _ in range(40):
        q, g = campo.en(c)
        c += (np.clip(.012 - q, 0, .006))[:, None] * g * [0, 1, 0]
        c[1:-1] = c[1:-1] * .5 + (c[:-2] + c[2:]) * .25
    return F.cinta("cola", c, (0, 1, 0), np.interp(z, (1.40, 1.44, 1.735), (.040, .062, .040)), .004, pincel, pesa="pelo", niveles=2, **mas)


def _clavos(r, a, radio, color=T.rgb(.70, .67, .60)):
    """Capa: las bochas, pintadas en la rodela donde están. De lejos no se modelan, y así igual se las ve."""
    def capa(L, luz):
        d = np.min([np.hypot(L.s - a * np.sin(g), L.t - r - a * np.cos(g)) for g in 2 * np.pi * (np.arange(6) + .5) / 6], 0)
        T._tono(L, medidas.suave(radio * 1.9, radio * 1.15, d) * .6, T.rgb(.10, .07, .05), luz, .8)
        T._tono(L, medidas.suave(radio * 1.12, radio * 1.02, d), color, .5 + .5 * luz, .45)
    return capa


def _turbante(k, color, clase=0, nombre="turbante", tinte=None, **forma):
    p = G.turbante_plegado(k, None, clase=clase, nombre=nombre, **{"hueco": .012, "baja": .046, "sesgo": 2.2, "importa": 2.6} | forma)
    p.pincel = p.panos[0].pincel = T.al_sesgo(T.pano_doblado(color, p.pliegue, .0036, "s", semilla=171) if tinte is None else tinte(p.pliegue), p)
    return p


def soldado(c):
    k = medidas.de(c)
    z = 1.045
    lienzo = T.pano_doblado(BLANCO, .018, .0016, "s")
    calzas = G.calzas(k, T.lana(GRIS_, barro=.14, dobladillo=0, sarga=False, gasta=.35, tinte=.6), abajo=.085, hueco=.007, ancho=1.10, arruga=1.13, arriba=.88, nombre="calzas")
    calzas = G.con_fondo(k, calzas, calzas.panos[0].pincel)
    babuchas = _babuchas(k, T.cuero(T.rgb(.66, .47, .15), barro=.03, dobladillo=.008, rug=.45, uso=.4), importa=1.2)
    t = G.tunica(k, T.lana("reino", barro=.0, arruga=1.4, dobladillo=.014, sarga=False, gasta=.10, hebra=T.rgb(.30, .30, .32)), ruedo=.635, holgura=1.15, vuelo=1.55, manga=1.0, puno=.135, brazo=.225, arruga_manga=1.12, escote=(.074, .030, .010), pliegues=(.06, .012), nombre="casaca", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    t.caer(k, encima_de=[calzas], aprieta=[(np.abs(t.st[:, 1] - z - .035) < .018, z, .012, .6, 1.4, .80)], dobla=9e-6, segundos=2.5)
    _aire(t, .008)
    cuello = G.rollos(k, T.pano_doblado("reino", .020, .0005, "t", gasta=.1), ((1.488, .030, .070, .0085, 2.0),), [t], nombre="cuello", importa=.6)
    faja, aro, d = G.faja(k, lienzo, z - .050, z + .050, 5, .0065, .9, sobre=[G.SinMangas(t)])
    campo = t.capa.copia().tela(*t.cerrada())
    cuelga = T.pano_doblado(BLANCO, .016, .0018, "t")
    puntas = [G.punta_de_cinto(campo, aro, d, cuelga, 160, .43, .085, nombre="punta_1", importa=1.2)]
    puntas += [G.punta_de_cinto(campo.copia().tela(*puntas[0].cerrada()), aro, d, cuelga, 151, .27, .060, nombre="punta_2", niveles=2), G.lazo(aro, d, lienzo, 156, .066, .056)]
    banda = G.tahali(k, t, T.lana(BLANCO, dobladillo=.006, sarga=False), "d", z_cadera=1.09, ancho=.044)
    # el turbante, blanco y alto como en el ícono, enrollado al gorro del reino, que asoma en la frente y en la coronilla: así se lo ve en el mapa.
    # Es uno para todos: con tres distintos no alcanzaban los triángulos, y a la cámara de juego quedaban en jirones. A algunos les cuelga la punta
    gorro = G.casco(k, T.lana("reino", dobladillo=0), ((1.0, .0), (1.0, .04), (.90, .09), (.56, .135), (.46, .174), (.30, .191), (0, .197)), .0105, .040, .12, nombre="kula", importa=.8)
    turbante = _turbante(k, BLANCO, alto=.134, panza=.034, pliegues=5, hondo=.0105, arco=.020)
    cola = _cola(k, turbante, [t], T.pano_doblado(BLANCO, .016, .0018, "t"), clase=1)
    oro = T.oro(DORADO, .25, .28)
    puno = T.oro(T.rgb(.62, .43, .14), .3, .34)
    sable = G.sable(T.acero(T.rgb(.77, .78, .79), abolla=.12, oxido=.05, rug=.24), oro, puno, largo_=.86, ancho=.058, curva=.21)
    vaina = G.vaina_de_sable(T.cuero(BLANCO, uso=.15, arruga=.4), oro, largo_=.80, curva=.17)
    r, curva = .270, (.62, .26)
    rodela = G.escudo(G.contorno_de_rodela(r), T.cuero_de_vaca(T.rgb(.33, .205, .12), T.rgb(.22, .135, .08), cuanto=.5, escala=7, orilla=.004, pelo_=.5, capas=(_clavos(r, .145, .028),)), T.cuero(T.rgb(.36, .25, .16)), T.cuero(T.rgb(.66, .63, .56), uso=.5, arruga=.6), agarre=r, canto=.034, curva=curva)
    clavos = G.bochas(T.oro(T.rgb(.72, .69, .62), .15, .30), r, 6, .145, .028, .022, curva, importa=1.9)
    punal = G.cuchillo(campo, aro, d, T.cuero(T.rgb(.36, .10, .07), uso=.3), oro, 214, clase=2, niveles=2)
    return entregar_todo([calzas, babuchas, t, cuello, banda, faja] + puntas + [punal, cola, gorro, turbante] + [rodela, clavos, sable, vaina, G.puno_de_sable(oro, puno)], c)


def aldeano(c):
    k = medidas.de(c)
    z = 1.045
    pantalon = G.calzas(k, T.lana(ALGODON, barro=.34, dobladillo=.012, sarga=False, tinte=.9), hueco=lambda x: np.interp(x, (.20, .26, .40, .60, .80), (.026, .034, .026, .015, .006)), ancho=1.22, arruga=1.05, abajo=.215, arriba=.87, nombre="pantalon", borra=("muslo",))
    pantalon = G.con_fondo(k, pantalon, pantalon.panos[0].pincel)
    sandalias = G.sandalias(k, T.cuero(T.rgb(.30, .18, .10)), T.cuero(T.rgb(.40, .27, .16)))
    t = G.tunica(k, T.lana("reino", barro=.28, arruga=1.3, gasta=.14, dobladillo=0, sarga=False, hebra=T.rgb(.30, .30, .32), capas=[T.franja(.010, .024, T.CREMA), T.franja(.030, .036, T.CREMA)]), ruedo=.585, holgura=1.20, vuelo=1.50, manga=.90, puno=.185, brazo=.245, arruga_manga=1.08, tajo_atras=0,
                 escote=(.080, .125, .010), pico=1.0, pliegues=(.07, .012), nombre="camisa", pesa="falda", borra=("brazo",)).cortar(.0125)
    t.caer(k, encima_de=[pantalon], aprieta=[(np.abs(t.st[:, 1] - z - .040) < .018, z, .012, .6, 1.4, .82)], dobla=7e-6, segundos=2.6)
    _aire(t, .020)
    lino = T.pano_doblado(ALGODON, .017, .0016, "s")
    faja, aro, d = G.faja(k, lino, z - .036, z + .036, 4, .006, .7, sobre=[G.SinMangas(t)])
    campo = t.capa.copia().tela(*t.cerrada())
    cuelga = [G.punta_de_cinto(campo, aro, d, lino, 204, .26, .050, nombre="punta_1", niveles=2), G.lazo(aro, d, lino, 200)]
    rojo = T.rgb(.38, .115, .08)
    chal = T.pano_doblado(ALGODON, .022, .0026, "s", capas=[T.lista(rojo, .18, .30), T.lista(rojo, .70, .82)])
    algunos = [G.tahali(k, t, chal, "i", z_cadera=1.10, ancho=.105, separa=.008, grueso=.010, nombre="chal", clase=1, niveles=3), G.bolsa(campo, aro, d, T.lana(T.rgb(.50, .36, .22)), 240, clase=2),
               G.parche(t, .11, .72, .10, .11, T.retazo(T.rgb(.42, .39, .34), barro=.3), -7, clase=3)]
    # uno para todos, de cuatro tonos según el individuo; encima, a unos una vuelta de paño rojo, y a otros la punta colgando
    turbante = _turbante(k, None, alto=.106, panza=.028, pliegues=4, hondo=.0085, importa=3.4, tinte=lambda ancho: _tenido(ALGODON, ancho))
    vuelta = G.turbante_plegado(k, T.pano_doblado(rojo, .016, .0016, "s"), alto=.040, panza=.010, hueco=.049, baja=.076, inclina=.02, pliegues=2, hondo=.005, sesgo=.8, tapa=False, nombre="vuelta", clase=2, importa=1.0, niveles=2)
    cola = _cola(k, turbante, [t], _tenido(ALGODON, .016, "t"), clase=3)
    return entregar_todo([pantalon, sandalias, t, faja] + cuelga + algunos + [cola, turbante, vuelta] + [G.garrote(T.corteza(T.rgb(.44, .31, .17)), .86, .017)], c)


# ================================================================ el rey y el general
GRANATE, AZAFRAN, VERDE = T.rgb(.33, .055, .065), T.rgb(.70, .40, .09), T.rgb(.055, .215, .165)


def _en_el_turbante(p, u, th, afuera=0.0):
    """Un punto del turbante: u, a qué altura (0 abajo, 1 arriba); th, dónde (0 atrás, pi adelante)."""
    n = 57
    g = p.P.reshape(-1, n, 3)
    m = len(g) - 4                                              # las cuatro de arriba son la coronilla
    a, b = np.clip(np.asarray(u), 0, 1) * (m - 1), np.mod(np.asarray(th) / (2 * np.pi), 1) * (n - 1)
    i, j = np.minimum(a.astype(int), m - 2), np.minimum(b.astype(int), n - 2)
    fa, fb = (a - i)[..., None], (b - j)[..., None]
    q = (g[i, j] * (1 - fb) + g[i, j + 1] * fb) * (1 - fa) + (g[i + 1, j] * (1 - fb) + g[i + 1, j + 1] * fb) * fa
    af = medidas.unidad((q - g[:m].mean((0, 1))) * [1, 1, 0])
    return q + af * afuera, af


def _cadenas(p, pincel, radio=.0062, nombre="cadenas"):
    """Las cadenas de oro del ícono: del rubí de la frente suben a los costados y dan la vuelta."""
    th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    f = np.abs(np.mod(th, 2 * np.pi) - np.pi) / np.pi            # 0 adelante
    ps = []
    for i, (a, b) in enumerate(((.12, .16), (.20, .52), (.30, .84))):
        c, _ = _en_el_turbante(p, a + (b - a) * np.sin(f * np.pi / 2) ** .8, th, .004)
        for _ in range(3):
            c = (np.roll(c, 1, 0) + 2 * c + np.roll(c, -1, 0)) / 4 + medidas.unidad((c - c.mean(0)) * [1, 1, 0]) * .001
        ps.append(F.tubo(f"cadena{i}", c, radio * (1.25 if i == 0 else 1), 6, pincel, True))
    return F.unir(nombre, ps, pesa="cabeza", dobladillo=0, importa=1.0, niveles=2)


def _joya(p, pincel_piedra, pincel_oro, u=.26, radio=.019, nombre="joya"):
    """La piedra de la frente, en su engarce."""
    o, af = _en_el_turbante(p, np.array([u]), np.array([np.pi]))
    o, af = o[0], af[0]
    forma = lambda r, z, pin, n: F.secciones(n, [o + af * q for q in z], [X] * len(z), [Z] * len(z), [(q * .92, q * 1.15) for q in r], 12, pincel=pin)
    en = forma((radio * .8, radio * 1.45, radio * 1.45, radio * 1.1), (-.010, .001, .007, .009), pincel_oro, "engarce")
    pi = forma((radio * 1.05, radio, radio * .7, .001), (.006, .012, .018, .020), pincel_piedra, "piedra")
    return F.unir(nombre, [en, pi], pesa="cabeza", dobladillo=0, importa=1.0, niveles=4)


def _airon(p, pincel, u=.40, alto=.20, cuantas=5, abre=.055, nombre="airon"):
    """El penacho de garza, que sale de la joya y se curva para atrás: en la corte mogola, sólo del rey y de a quien él se lo daba."""
    o, af = _en_el_turbante(p, np.array([u]), np.array([np.pi]), .004)
    o, ps = o[0], []
    for i in range(cuantas):
        w = (i - (cuantas - 1) / 2) / max((cuantas - 1) / 2, 1)
        h = alto * (1 - .16 * w * w)
        t = np.linspace(0, 1, 8)
        c = o + np.stack([w * abre * t ** 1.2, -.012 * np.sin(np.pi * t * .8) + .075 * t ** 2.4, h * t], 1)
        ps.append(F.cinta(f"pluma{i}", c, np.array([w * .5, -1, .1]), np.interp(t, (0, .15, .6, .9, 1), (.006, .016, .030, .024, .004)), .005, pincel))
    return F.unir(nombre, ps, pesa="cabeza", dobladillo=0, importa=1.5, niveles=4)


def _pluma(claro=T.rgb(.68, .66, .60), punta=T.rgb(.07, .06, .06)):
    """Una pluma por cinta: claras, con la punta negra."""
    def pintar(L):
        y = np.clip((L.p[..., 2] - L.prenda.P[:, 2].min()) / np.ptp(L.prenda.P[:, 2]), 0, 1)
        b = L.ruido3(160, 2, 9)
        luz = (.70 + .5 * b) * (.55 + .45 * L.ao)
        T._tono(L, 1 + 0 * y, claro, luz, .85)
        T._tono(L, medidas.suave(.66, .80, y + .08 * (b - .5)), punta, luz, .7)
    return pintar


def _turbante_de_dos(color, otro, ancho, veces=3, hilo=None):
    """Un turbante de dos paños retorcidos; hilo: con una hebra de oro entre los dos."""
    capas = []
    for i in range(veces):
        a = (i + .30) / veces
        capas.append(T.lista(otro, a, a + .42 / veces))
        if hilo is not None:
            capas.append(T.lista(hilo, a - .035, a + .012))
    return T.pano_doblado(color, ancho, .0036, "s", semilla=171, capas=capas)


def _churidar(k, color, barro=.0):
    lana = T.lana(color, barro=barro, dobladillo=0, sarga=False, gasta=.3)
    p = G.calzas(k, lana, abajo=.085, hueco=.007, ancho=1.10, arruga=1.13, arriba=.88, nombre="calzas")
    return G.con_fondo(k, p, lana)


def rey(c):
    """El ícono: turbante oscuro cruzado de cadenas de oro, con un rubí, y barba negra. De las miniaturas: la jama de brocado de oro, la faja, la capa y el talwar de oro, y el penacho de garza."""
    k = medidas.de(c)
    z = 1.045
    oro = T.oro(ORO, .2, .27)
    abajo = [_churidar(k, GRANATE), _babuchas(k, T.cuero(T.rgb(.66, .47, .15), barro=.0, dobladillo=.008, rug=.45, uso=.3), importa=1.2)]
    pano = T.rgb(.49, .335, .125)
    t = G.tunica(k, T.lana(pano, dobladillo=0, gasta=.12, sarga=False, arruga=1.1, rug=.72, capas=[_brocado(T.rgb(.36, .19, .05), .062, .0135, .072, .65), T.franja(-.01, .062, "reino"), _filete(-.01, .008), _brocado(ORO, .052, .0115, .0), _filete(.054, .064)]), ruedo=.40, holgura=1.17, vuelo=2.0, manga=1.0, puno=.140, brazo=.230, arruga_manga=1.12,
                 escote=(.076, .060, .010), pliegues=(.060, .016), nombre="jama", pesa="falda", borra=("torso", "brazo"), falda=FALDA_LARGA, importa=1.1).cortar(.0135)
    _cenir(t, k, z, encima_de=abajo[:1], peso=.45, dobla=1.2e-5, segundos=2.8, separa=.008)
    _aire(t, .006)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .020, .0016, "s"), z - .052, z + .052, 4, .0065, .9, sobre=[G.SinMangas(t)])
    cinto, _, _ = F.cincha("cinto", G._con(k, [G.SinMangas(t), faja]), z, .030, _joyas(oro, .015, .046, .0085), importa=1.1)
    campo = t.capa.copia().tela(*t.cerrada())
    cuelga = [G.punta_de_cinto(campo, aro, d, T.pano_doblado("reino", .018, .0014, "t", capas=[_filete(-.01, .010)]), 166, .52, .130, nombre="punta_1", importa=1.2)]
    capa = _capa(k, T.lana("reino", dobladillo=0, gasta=.10, sarga=False, capas=[_brocado(paso=.056, radio=.0165, desde=.068, cuanto=.85, hasta=.112), _filete(-.01, .050), _filete(.058, .066), _filete(.114, .122)]), encima_de=[t, faja], largo_=1.18, abajo=.92)
    cuello = G.esclavina(k, T.lana(GRANATE, dobladillo=0, sarga=False, capas=[_filete(-.01, .030), _brocado(ORO, .046, .0125, .040)]), alto=.165, cuello=.265, vuelo=.70, encima_de=[t, capa], nombre="cuello", importa=1.1)
    parado = G.rollos(k, T.pano_doblado(pano, .020, .0006, "t"), ((1.490, .028, .072, .0100, 2.0),), [t, capa, cuello], nombre="cuello_parado", importa=.6)
    perlas = G.collar(k, T.cuentas((T.rgb(.70, .68, .62), T.rgb(.70, .68, .62), T.rgb(.50, .03, .04)), .013), cae=.150, radio=.0075, encima_de=[t, capa, cuello, parado], nombre="perlas", niveles=2)
    turbante = _turbante(k, None, alto=.158, panza=.050, pliegues=6, hondo=.0105, tinte=lambda a: T.pano_doblado(T.rgb(.105, .100, .082), a, .0036, "s", semilla=171, capas=[T.lista(T.rgb(.40, .28, .09), q, q + .035) for q in (.24, .46, .68)]))
    sable = G.sable(T.acero(T.rgb(.80, .80, .80), abolla=.10, oxido=.02, rug=.22), oro, T.oro(T.rgb(.62, .43, .14), .3, .34), largo_=.88, ancho=.064, curva=.22)
    vaina = _al_costado(G.vaina_de_sable(T.cuero(GRANATE, uso=.15, arruga=.4), oro, largo_=.82, curva=.17))
    return _entregar([*abajo, t, faja, cinto] + cuelga + [capa, cuello, parado, perlas, turbante, _cadenas(turbante, oro), _joya(turbante, T.cuero(T.rgb(.55, .015, .03), rug=.18, uso=0, grano=.1), oro), _airon(turbante, _pluma()), sable, vaina], c, (6300, 1780, 490), entregar_todo)


def _al_costado(p, atras=21, afuera=7, sale=.028):
    """La vaina, más parada y por afuera de la falda: con la inclinación de siempre atravesaba la capa."""
    import esqueleto as E
    o, a, b = E.VAINA * medidas.METRO, np.radians(-atras), np.radians(-afuera)
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    p.P = (p.P - o) @ (Ry @ Rx).T + o + X * sale
    return p


def _espejos(L):
    """El chahar-aina, «los cuatro espejos»: chapas de acero pulido con la orla y el medallón de oro, sobre el pecho, la espalda y los costados."""
    T.armadura(T.rgb(.66, .65, .62), abolla=.5, semilla=246)(L)
    x, z = np.abs(L.p[..., 0]), L.p[..., 2]
    luz = np.clip(.45 + .6 * L.ao, .3, 1.1)
    oro = lambda m, a=.0014: (setattr(L, "h", L.h + a * m), T._tono(L, m, ORO, luz, .34, .42))
    T._tono(L, medidas.suave(.0045, .003, np.abs(x - .118)), T.rgb(.10, .08, .06), luz, .7)                       # la juntura con la chapa del costado
    oro(medidas.suave(.013, .011, np.abs(x - .118)) * medidas.suave(.005, .007, np.abs(x - .118)))
    r, a = np.hypot(x, z - 1.235), np.arctan2(z - 1.235, x)
    oro(medidas.suave(.006, .004, np.abs(r - .070)))
    oro(medidas.suave(.004, .0, r - .046 * (.55 + .45 * np.abs(np.cos(4 * a)))), .002)
    oro(medidas.suave(.015, .013, L.borde))


def general(c):
    """El ícono: turbante verde y pardo retorcido, con su joya de oro, y cuello claro. Los cuatro espejos de acero y oro sobre la casaca, hombreras, brazales, capa del reino y rodela de acero."""
    k = medidas.de(c)
    z = 1.045
    oro = T.oro(ORO, .2, .28)
    acero = lambda q: T.armadura(T.rgb(.66, .65, .62), abolla=.5, semilla=q)
    abajo = [_churidar(k, T.rgb(.60, .56, .47), .12), _babuchas(k, T.cuero(T.rgb(.36, .10, .07), barro=.03, dobladillo=.008, rug=.45, uso=.4), importa=1.2)]
    t = G.tunica(k, T.lana("reino", arruga=1.3, dobladillo=0, sarga=False, gasta=.10, hebra=T.rgb(.30, .30, .32), capas=[_filete(-.01, .022), _filete(.030, .036)]), ruedo=.55, holgura=1.15, vuelo=1.80, manga=1.0, puno=.135, brazo=.225, arruga_manga=1.12, escote=(.074, .030, .010), pliegues=(.06, .014), nombre="casaca", pesa="falda",
                 borra=("torso", "brazo")).cortar(.0125)
    _cenir(t, k, z, sube=.035, encima_de=abajo[:1], dobla=9e-6, segundos=2.5)
    _aire(t, .008)
    coraza = G.coraza_de_chapa(k, _espejos, hueco=.017, abajo=(1.075, 1.085), relieve=0, encima_de=[t], nombre="espejos")
    faja, aro, d = G.faja(k, T.pano_doblado(AZAFRAN, .020, .0016, "s"), z - .046, z + .046, 4, .0065, .9, sobre=[G.SinMangas(t)])
    campo = t.capa.copia().tela(*t.cerrada())
    cuelga = [G.punta_de_cinto(campo, aro, d, T.pano_doblado(AZAFRAN, .016, .0018, "t"), 164, .40, .085, nombre="punta_1", importa=1.2), G.lazo(aro, d, T.pano_doblado(AZAFRAN, .018, .0016, "s"), 160, .066, .056)]
    capa = _capa(k, T.lana("reino", dobladillo=0, gasta=.16, capas=[_filete(-.01, .034)]), encima_de=[t, coraza, faja], largo_=.90, abajo=.80)
    hombreras = G.hombreras(k, acero(248), [t, coraza, capa], hasta=.150, bulto=.014, monta=.004, laminas=3)
    cuello = G.esclavina(k, T.lana(T.rgb(.56, .54, .49), dobladillo=0, capas=[_filete(-.01, .020)]), alto=.115, cuello=.265, vuelo=.56, encima_de=[t, coraza, capa, hombreras], nombre="cuello")
    brazales = G.canon(k, acero(250), ((.40, .008), (.41, .016), (.48, .014), (.70, .011), (.90, .011), (.955, .015), (.96, .007)), "antebrazo", sobre=t, nombre="brazales", importa=1.2)
    turbante = _turbante(k, None, alto=.138, panza=.046, pliegues=5, hondo=.0110, tinte=lambda a: _turbante_de_dos(VERDE, T.rgb(.33, .175, .075), a, 2))
    aro_ = _aro_de_oro(k, oro, .015, .040, .019, .12, .005, "vincha_de_oro")
    r, curva = .275, (.62, .26)
    rodela = G.escudo(G.contorno_de_rodela(r), _rodela_de_acero(r), T.cuero(T.rgb(.36, .10, .07)), oro, agarre=r, canto=.026, curva=curva)
    clavos = G.bochas(oro, r, 4, .125, .030, .024, curva, importa=1.7)
    sable = G.sable(T.acero(T.rgb(.78, .78, .78), abolla=.12, oxido=.03, rug=.23), oro, T.cuero(T.rgb(.30, .07, .05)), largo_=.87, ancho=.062, curva=.21)
    vaina = _al_costado(G.vaina_de_sable(T.cuero(T.rgb(.33, .075, .06), uso=.2, arruga=.4), oro, largo_=.81, curva=.17))
    return _entregar([*abajo, t, coraza, faja] + cuelga + [capa, hombreras, brazales, cuello, turbante, aro_, _joya(turbante, oro, oro, .22, .017), _airon(turbante, _pluma(punta=T.rgb(.60, .58, .52)), .34, .15, 3, .030), rodela, clavos, sable, vaina], c, (6500, 1840, 505), entregar_todo)


def _rodela_de_acero(r):
    """Acero pulido con el campo del reino, y las orlas de oro."""
    base = T.armadura(T.rgb(.58, .57, .55), abolla=1.2, semilla=252)

    def pintar(L):
        base(L)
        d = np.hypot(L.s, L.t - r)
        luz = .62 + .5 * L.ruido(9, 3, 5)
        T._tono(L, medidas.suave(.190, .188, d) * medidas.suave(.072, .074, d), "reino", luz, .55, 0, 0, .4)
        for q, a in ((.194, .006), (.068, .006), (.030, .004)):
            m = medidas.suave(a, a - .0015, np.abs(d - q))
            L.h += .0012 * m
            T._tono(L, m, ORO, luz, .36, .42)
    return pintar


# ================================================================ los oficios, sobre el patrón de normanda.py: la guía, en LEEME.md
def _bombacha(k, color, barro=.34, capas=(), abajo=.215):
    """El calzón ancho de algodón del aldeano, con su fondo, y las sandalias."""
    lana = T.lana(color, barro=barro, dobladillo=.012, sarga=False, tinte=.8, capas=capas)
    p = G.calzas(k, lana, hueco=lambda x: np.interp(x, (.20, .26, .40, .60, .80), (.024, .032, .032, .024, .006)), ancho=1.20, arruga=1.05, abajo=abajo, arriba=.87, nombre="pantalon", borra=("muslo",))
    return [G.con_fondo(k, p, lana), G.sandalias(k, T.cuero(T.rgb(.30, .18, .10)), T.cuero(T.rgb(.40, .27, .16)))]


def _sobre(t, cuanto):
    t.P = t.P + normales(*t.cerrada())[np.unique(t.une, return_inverse=True)[1]] * cuanto
    return t


def constructor(c):
    """Chaleco del reino sobre camisa de algodón, turbante azafrán, el cinto cargado, la maza y un haz de bambúes para el andamio."""
    k = medidas.de(c)
    z = 1.045
    abajo = _bombacha(k, T.rgb(.50, .42, .30))
    camisa = G.tunica(k, T.lana(ALGODON, dobladillo=.010, sarga=False, tinte=.6), ruedo=.74, holgura=1.12, vuelo=1.20, arruga_manga=1.10, puno=.150, brazo=.225, nombre="camisa", pesa="falda", borra=("brazo",)).cortar(.0125)
    camisa.caer(k, encima_de=abajo[:1], dobla=6e-6, peso=.2, segundos=1.8)
    t = G.tunica(k, T.lana("reino", gasta=.28, arruga=.8, dobladillo=0, sarga=False, capas=[T.franja(-.01, .012, AZAFRAN), Q.polvo(T.rgb(.66, .60, .49), .28)]), ruedo=.77, holgura=1.20, vuelo=1.25, manga=.12, puno=.235, brazo=.245, sisa=.19, escote=(.084, .160, .012), pico=1.0, infla=.012, pliegues=(.08, .010), nombre="chaleco", pesa="falda").cortar(.0125)
    _cenir(t, k, z, sube=.03, encima_de=[abajo[0], camisa], dobla=1.2e-5, segundos=2.0, separa=.008)
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .046, T.correa(T.rgb(.27, .16, .095)), importa=1.2)
    cuelga = [G.hebilla(aro, d, T.bronce(T.rgb(.60, .43, .19), canto=.002), 184, .050, .058), *Q.cinto_de_herramientas(aro, d, campo=campo)]
    algunos = [G.parche(t, -.10, .88, .09, .09, T.retazo(T.rgb(.42, .39, .34)), clase=1), G.parche(t, .10, 1.24, .10, .11, T.retazo(T.rgb(.40, .22, .10)), -6, "atras", 3, "parche_atras")]
    turbante = _turbante(k, AZAFRAN, alto=.122, panza=.027, pliegues=5, hondo=.0085, importa=2.8)
    return entregar_todo([*abajo, camisa, t, cinto] + cuelga + algunos + [turbante, *Q.maza_de_madera(), *Q.canas()], c)


def minero(c):
    """Turbante chico y paño de los hombros del reino, camisa parda llena de polvo, el canasto con mineral de oro, y el pico-azada."""
    k = medidas.de(c)
    z = 1.045
    polvo = Q.polvo(T.rgb(.62, .52, .40), .50)
    abajo = _bombacha(k, T.rgb(.40, .33, .25), .40, [polvo], .30)
    t = G.tunica(k, T.lana(T.rgb(.37, .285, .20), barro=.0, tinte=.8, arruga=1.4, sarga=False, capas=[polvo]), ruedo=.66, holgura=1.20, vuelo=1.50, manga=.92, arruga_manga=1.10, puno=.165, brazo=.235, pliegues=(.066, .013), nombre="camisa", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    _cenir(t, k, z, encima_de=abajo[:1], dobla=8e-6, segundos=2.4)
    faja, aro, d = G.faja(k, T.pano_doblado("reino", .018, .0016, "s"), z - .040, z + .040, 4, .006, .7, sobre=[G.SinMangas(t)])
    campo = t.capa.copia().tela(*t.cerrada())
    cuelga = [G.punta_de_cinto(campo, aro, d, T.pano_doblado("reino", .018, .0016, "t"), 186, .27, .080, nombre="punta_1"), G.bolsa(campo, aro, d, T.cuero(T.rgb(.34, .22, .13), dobladillo=.008), 128), *Q.colgada(Q.martillo(largo_=.34, cabeza=.15), aro, d, 268, .85, .020, ladea=-6, nombre="martillo_chico")]
    pano = G.esclavina(k, T.lana("reino", dobladillo=.012, sarga=False, gasta=.3, capas=[Q.polvo(T.rgb(.64, .57, .47), .32)]), alto=.175, cuello=.27, vuelo=.72, encima_de=[t], nombre="pano_de_hombros", importa=1.1)
    turbante = _turbante(k, None, alto=.098, panza=.019, pliegues=4, hondo=.0080, importa=2.6, tinte=lambda a: T.pano_doblado("reino", a, .0034, "s", semilla=171, capas=[Q.polvo(T.rgb(.64, .57, .47), .30)]))
    cesto = Q.canasto(k, pincel_carga=Q.mineral(T.rgb(.40, .33, .26), T.rgb(.74, .52, .16)), encima_de=[t, pano, faja], cuadrado=2.0)
    algunos = [G.parche(t, -.12, .82, .11, .10, T.retazo(T.rgb(.46, .38, .27)), clase=1), G.parche(t, .11, .90, .10, .11, T.retazo(T.rgb(.24, .18, .13)), -6, clase=2, nombre="parche_2")]
    return entregar_todo([*abajo, t, faja] + cuelga + algunos + [pano, turbante, *cesto, *Q.pico(pala_=True)], c)


def obrero(c):
    """El herrero: camisa del reino arremangada, delantal de cuero claro, turbante chico granate; el mazo y las tenazas con el hierro caliente."""
    k = medidas.de(c)
    z = 1.045
    abajo = _bombacha(k, T.rgb(.34, .29, .235), .30)
    cuello = G.esclavina(k, T.lana(ALGODON, dobladillo=.008, sarga=False), alto=.09, cuello=.23, vuelo=.40, nombre="cuello", pesa="ropa")
    t = G.tunica(k, T.lana("reino", arruga=1.3, gasta=.26, sarga=False), ruedo=.68, holgura=1.20, vuelo=1.45, manga=.53, puno=.215, brazo=.250, pliegues=(.07, .012), nombre="camisa", pesa="falda", cruza=.12, borra=("torso", "brazo")).cortar(.0125)
    _cenir(t, k, z, sube=.05, encima_de=[abajo[0], cuello], dobla=8e-6, segundos=2.4)
    _sobre(t, .004)
    delantal, tira = Q.delantal(k, Q.cuero_de_fragua(T.rgb(.47, .30, .165), T.rgb(.22, .13, .08)), sobre=[t], ruedo=.50)
    campo = delantal.capa.copia().tela(*delantal.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, z, .034, T.correa(T.rgb(.22, .13, .08)))
    cuelga = [G.punta_de_cinto(campo, aro, d, T.correa(T.rgb(.22, .13, .08)), 14, .20, .030, niveles=2), G.bolsa(campo, aro, d, T.cuero(T.rgb(.30, .19, .11), dobladillo=.008), 84, clase=1), G.cuchillo(campo, aro, d, T.cuero(T.rgb(.20, .13, .09)), T.madera(T.rgb(.40, .27, .16)), 280, clase=2)]
    vuelta = G.canon(k, T.lana(ALGODON, dobladillo=0, sarga=False, relieve=1.4), ((.0, .002), (.015, .013), (.06, .017), (.12, .012), (.16, .017), (.22, .013), (.235, .003)), "antebrazo", sobre=t, nombre="vuelta_de_manga", importa=1.2)
    muneca = G.canon(k, T.bronce(T.rgb(.60, .42, .19), canto=.004), ((.82, .003), (.83, .009), (.88, .0095), (.94, .009), (.95, .004)), "antebrazo", nombre="munequeras")
    turbante = _turbante(k, T.rgb(.33, .10, .07), alto=.098, panza=.019, pliegues=4, hondo=.0080, importa=2.6)
    return entregar_todo([*abajo, cuello, t, delantal, tira, cinto, vuelta, muneca] + cuelga + [turbante, *Q.mazo(), *Q.tenazas(pieza=Q.al_rojo())], c)


def cientifico(c):
    """El astrónomo de la corte: jama blanca hasta los tobillos, sobretodo del reino abierto adelante, turbante blanco enorme; lee un libro, y del cinto cuelga el astrolabio."""
    k = medidas.de(c)
    z = 1.045
    blanco = T.rgb(.655, .635, .57)
    abajo = [_churidar(k, blanco * .82, .10), _babuchas(k, T.cuero(T.rgb(.30, .17, .09), barro=.06, dobladillo=.008))]
    t = G.tunica(k, T.lana(blanco, gasta=.08, arruga=1.2, barro=.14, dobladillo=.012, sarga=False), ruedo=.25, holgura=1.16, vuelo=1.75, manga=1.0, arruga_manga=1.10, puno=.170, brazo=.235, escote=(.074, .034, .010), pliegues=(.066, .015), nombre="jama", pesa="falda", falda=FALDA_LARGA, borra=("brazo", "muslo")).cortar(.0135)
    _cenir(t, k, z, sube=.04, encima_de=abajo[:1], dobla=1.0e-5, segundos=2.6)
    s = G.tunica(k, T.lana("reino", gasta=.10, sarga=False, dobladillo=0, capas=[T.franja(-.01, .028, T.rgb(.58, .53, .41)), T.guarda(T.rgb(.58, .53, .41), GRANATE, .002, .022, .034, "zigzag"), T.franja(.030, .036, ORO)]), ruedo=.36, holgura=1.24, vuelo=1.72, manga=.12, puno=.245, brazo=.255, sisa=.195, escote=(.092, .270, .012), pico=1.0, tajo=1.02, abre=.100,
                 infla=.016, pliegues=(.075, .012), nombre="sobretodo", pesa="falda", falda=FALDA_LARGA).cortar(.0135)
    _cenir(s, k, z, sube=.025, limite=.020, encima_de=[abajo[0], t], dobla=1.5e-5, segundos=2.6, separa=.010)
    faja, aro, d = G.faja(k, T.pano_doblado(T.rgb(.60, .55, .42), .018, .0016, "s"), z - .040, z + .040, 4, .006, .8, sobre=[G.SinMangas(t), G.SinMangas(s)])
    campo = s.capa.copia().tela(*s.cerrada())
    cuelga = [Q.astrolabio(aro, d, 222), *Q.libro_al_cinto(aro, d, 104), Q.estuche(aro, d, 146, clase=1), Q.compas(aro, d, 150, clase=2)]
    turbante = _turbante(k, BLANCO, alto=.158, panza=.050, pliegues=6, hondo=.0095, importa=2.6)
    return entregar_todo([*abajo, t, s, faja] + cuelga + [turbante, *Q.libro(), *Q.baston()], c)


GORRO = dict(persona=1, pelo_hasta=(1.676, .12))
ASPECTOS = {"soldado": dict(persona=1, maneras=("escudo_arma",), pelo_hasta=(1.676, .12), prendas=soldado),
            "aldeano": dict(persona=1, maneras=("libre", "suelto"), pelo_hasta=(1.676, .12), prendas=aldeano),
            "general": GORRO | dict(maneras=("escudo_arma",), prendas=general),
            "rey": GORRO | dict(maneras=("arma", "suelto"), prendas=rey),
            "constructor": GORRO | dict(maneras=("tablon", "martillo", "suelto"), prendas=constructor),
            "minero": GORRO | dict(maneras=("hombro", "pico", "suelto"), prendas=minero),
            "obrero": GORRO | dict(maneras=("tenazas", "martillo", "suelto"), prendas=obrero),
            "cientifico": GORRO | dict(maneras=("rollo", "suelto"), prendas=cientifico)}
