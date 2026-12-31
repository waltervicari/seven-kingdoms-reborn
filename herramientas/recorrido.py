"""Recorre las pantallas de un jugador y guarda una captura de cada una. Lo usa ./sk recorrer.

Cómo funciona:
- El juego se describe como un árbol de pantallas (TRAMOS, abajo): cómo se entra a cada una desde la
  de arriba y cómo se vuelve. Cada tramo es una rama que corre en su propia sesión de juego.
- Nunca se lee el texto. Entrar está bien si la pantalla cambió y se quedó quieta con el mouse
  estacionado; volver está bien si quedó igual, píxel por píxel, a la pantalla de arriba.
- La parte de adentro del juego usa una partida guardada (pruebas/recorrido/) que se abre en pausa:
  nada depende de cuánto se tarde, y hay de todo a mano.
- Si una pantalla falla se cierra esa sesión, se abre otra y se sigue con las que faltan.
"""
import contextlib
import fcntl
import fnmatch
import functools
import gzip
import itertools
import json
import os
import pathlib
import shutil
import signal
import threading
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass, replace

from PIL import Image, ImageChops, ImageDraw, ImageStat

import cortes

RAIZ = pathlib.Path(__file__).resolve().parent.parent
EJEMPLO = RAIZ / "pruebas" / "recorrido"
PARTIDA = "ELEN_001.SAV"         # con este nombre la ve el juego
NORMAL, EXTREMA = PARTIDA, "EXTREMA.SAV"    # la extrema: los nombres más largos y los números más grandes que puede haber
PARTIDA_EN_RED = "MULTI.SVM"    # de dos personas, para llegar a la sala de una partida guardada
FINALES = "finales.json"        # la partida normal a un día de terminar: {cómo termina: {posición: bytes distintos}}
SEMILLA_EJEMPLO = 17
OBJETOS = json.loads((EJEMPLO / "objetos.json").read_text()) if (EJEMPLO / "objetos.json").exists() else {}
ANCHO, ALTO = 800, 600
SESIONES = 6                    # juegos abiertos a la vez, sumando los recorridos de todas las copias del repo

ESTACIONADO = (795, 595)        # abajo a la derecha no hay botones ni ayudas en ninguna pantalla
RINCON = (790, 590, 800, 600)   # ahí se ve la punta del mouse, que no siempre está en el mismo píxel
MUNDO = (0, 56, 576, 600)       # el mapa grande
MINIMAPA = (588, 56)            # un píxel por casillero
MINIMAPA_ENTERO = (588, 56, 788, 256)
CASILLERO = 32
VISTA = (18, 17)                # casilleros que entran en el mapa grande
LADO_MAPA = 200

# Al comparar, fuera de las zonas animadas de una pantalla no puede cambiar ni un píxel; adentro se
# perdona hasta esta parte de la zona. Medido: las líneas de enlace mueven 1,1 % del mapa grande.
TOLERANCIA = 0.015
# Una captura tiene que parecerse más a la misma pantalla en otro idioma que a cualquier otra. Se avisa si
# otra se parece tantas veces más. Medido: 1,2 en los dos paneles automáticos, que sólo cambian en el texto.
PARECIDO = 1.5


class Falla(Exception):
    """Una pantalla no se pudo alcanzar. El recorrido sigue."""


class Cancelado(Exception):
    pass


# ------------------------------------------------------------------ el árbol de pantallas

def clic(x, y, boton=1):
    return "clic", x, y, boton


def abrir_partida(x, y):
    """Clic en un botón que carga una partida. El mouse no se mueve hasta que termina: si se mueve
    mientras el juego está cargando, se cae (Power::find_pointing_type mira un mundo a medio leer)."""
    return "abrir_partida", x, y


def tecla(*nombres):
    return ("tecla", *nombres)


def posar(x, y):
    """Dejar el mouse quieto encima, para que aparezca la ayuda."""
    return "posar", x, y


ESTACIONAR = ("estacionar", None)     # sacar el mouse, para que se vaya la ayuda
HASTA_EL_FINAL = ("hasta_el_final", None)  # sacar la pausa y esperar la lámina de fin de partida


def centrar(cosa):
    """Llevar la cámara a algo de objetos.json con un clic en el minimapa."""
    return "centrar", cosa


def tocar(cosa):
    """Clic en el mapa grande sobre algo de objetos.json."""
    return "tocar", cosa


ESC = (tecla("Escape"),)


@dataclass
class P:
    """Una pantalla. Sin `salir` no se vuelve de ella: tiene que ser la última de su tramo."""
    nombre: str
    que: str
    entrar: tuple = ()
    salir: tuple = ()
    hijos: tuple = ()
    sigue: tuple = ()           # ((nombre, qué es, pasos), ...): de una a la otra, sin volver
    animado: tuple = ()         # se hereda
    ruido: int = 0              # píxeles sueltos que se perdonan al comparar; se hereda
    mudo: bool = False          # láminas a pantalla completa: el juego no redibuja el mouse


@dataclass
class Tramo:
    nombre: str
    raiz: P
    aparte: bool = False        # no entra en el recorrido común
    partida: str = NORMAL
    final: str = ""             # con cuál de los FINALES de la partida normal


def panel(nombre, que, cosa, *hijos, animado=()):
    return P(f"panel-{nombre}", que, (centrar(cosa), tocar(cosa)), NEUTRO, hijos, animado=animado)


def enlazado(nombre, que, cosa, *hijos):
    """Un panel con el mapa animado: líneas que corren entre lo elegido y sus vecinos, o un barco, que se hamaca."""
    return panel(nombre, que, cosa, *hijos, animado=(MUNDO,))


def submenu(nombre, que, entrar, salir):
    """Casi siempre se sale con tocar(): elegir de nuevo un pueblo o edificio muestra su panel principal."""
    return P(f"panel-{nombre}", que, (entrar,), (salir,))


def reporte(n, nombre, que, *hijos):
    return P(f"reporte-{n}-{nombre}", f"F{n}, {que}", (tecla(f"F{n}"),), ESC, hijos)


def del_menu(nombre, que, y, *hijos):
    return P(nombre, que, (MENU, clic(287, y)), ESC, hijos)


# Nada en el juego quita una selección, y las marcas de enlace de un pueblo o edificio elegido tapan
# a los vecinos: entre panel y panel se vuelve siempre a un soldado, que no tiene enlaces.
NEUTRO = (centrar("soldado"), tocar("soldado"))
NUMERO_MAPA = tecla("End", *["BackSpace"] * 14, *"12345")       # si no, el número sale de la hora
CAMPO_MAPA = (clic(640, 243), NUMERO_MAPA)
CARGAR = (clic(400, 230), clic(400, 341), abrir_partida(160, 485))
A_BASICA = (clic(157, 157),)
UN_JUGADOR, MULTIJUGADOR = clic(400, 230), clic(400, 283)
RED_LOCAL = (MULTIJUGADOR, clic(400, 283), clic(400, 90))
CREAR_SALA = (clic(200, 555), tecla("Return"))      # Return acepta el nombre de la partida, sin contraseña
CANCELAR_RED, A_BASICA_SALA = (clic(605, 559),), (clic(157, 245),)
MENU = clic(755, 27)
INFORMACION = clic(75, 285)


def base(*hijos):
    return P("partida-mapa", "el mapa y la barra de arriba", CARGAR, (), hijos)


def con_neutro(*hijos):
    return base(P("panel-soldado", "soldado", NEUTRO, (), hijos))


CLASES = ("pueblos", "armas", "barcos", "edificios", "sedes", "seres-superiores", "fryhtans")


def clase(c):
    return clic(87, 28 + 30 * (c - 1))


def todas_las_laminas():
    """Las 65 láminas de la enciclopedia. Los fryhtans van en tres páginas de botones."""
    def tema(boton):
        return clic(87, 250 + 31 * (boton - 1))

    r = []
    for c, cantidad in enumerate((10, 6, 4, 8, 10, 10, 17), 1):
        for n in range(1, cantidad + 1):
            boton = n if c < 7 or n <= 7 else {8: 9, 14: 9}.get(n, n - 7 if n < 14 else n - 13)
            r.append((f"enciclopedia-lamina-{c}-{n:02}", f"lámina {n} de {CLASES[c - 1]}",
                      (clase(c) if n == 1 else tema(boton),)))
    return tuple(r)


LAMINAS = todas_las_laminas()


def todos_los_carteles(nombre, que, cantidad, y, a_la_vista):
    """Cada renglón de la lista de entrenamientos o de escenarios, con su cartel arriba. Los que no entran en la
    pantalla se traen de a uno con la flecha de abajo de la barra."""
    return tuple((f"cartel-{nombre}-{n:02}", f"cartel {n} de {que}",
                  (clic(300, y + 44 * (n - 1) + 22),) if n <= a_la_vista else
                  (clic(764, 501), clic(300, y + 44 * (a_la_vista - 1) + 22)))
                 for n in range(1, cantidad + 1))


CARTELES = {"entrenamiento": (230, todos_los_carteles("entrenamiento", "entrenamientos", 13, 292, 5)),
            "escenario": (397, todos_los_carteles("escenario", "escenarios", 38, 336, 4))}

TRAMOS = (
    Tramo("menu", P("menu-principal", "menú principal", hijos=(
        P("menu-idiomas", "elegir idioma desde el menú principal", (clic(87, 576),), ESC),
        P("menu-un-jugador", "menú de un jugador", (UN_JUGADOR,), (clic(400, 452),)),
        P("nueva-1-basica", "partida nueva, primera solapa", (UN_JUGADOR, clic(400, 283)), (clic(523, 561),), (
            P("nueva-2-avanzada-1", "partida nueva, segunda solapa", (clic(300, 157), *CAMPO_MAPA), A_BASICA),
            P("nueva-3-avanzada-2", "partida nueva, tercera solapa", (clic(440, 157),), A_BASICA),
            P("nueva-4-metas", "partida nueva, cuarta solapa", (clic(585, 157),), A_BASICA),
        )),
        P("lista-entrenamiento", "elegir entrenamiento", (UN_JUGADOR, clic(400, 230)), ESC),
        P("lista-escenarios", "elegir escenario", (UN_JUGADOR, clic(400, 397)), (clic(613, 546),)),
        P("lista-cargar", "cargar partida", (UN_JUGADOR, clic(400, 341)), ESC),
        P("entrenamiento-en-juego", "el texto de un entrenamiento", (UN_JUGADOR, clic(400, 230), abrir_partida(205, 553)),
          (MENU, clic(287, 408), tecla("Return")), animado=(MINIMAPA_ENTERO,)),
        P("menu-multijugador", "menú multijugador", (MULTIJUGADOR,), (clic(400, 452),)),
        P("multijugador-servicio", "elegir cómo conectarse", (MULTIJUGADOR, clic(400, 283)), CANCELAR_RED),
        P("multijugador-modo", "crear una partida en red o unirse", RED_LOCAL, CANCELAR_RED),
    ))),
    Tramo("red", P("menu-principal", "menú principal", hijos=(
        # animado: aparecen las salas de los otros recorridos que corren a la vez en esta máquina
        P("multijugador-lista", "partidas en red disponibles", (*RED_LOCAL, clic(400, 555)), CANCELAR_RED,
          animado=((30, 160, 771, 512),)),
        P("multijugador-sala-1", "sala de una partida en red, primera solapa", (*RED_LOCAL, *CREAR_SALA), CANCELAR_RED, (
            P("multijugador-sala-2", "sala, segunda solapa", (clic(300, 245), clic(640, 302), NUMERO_MAPA), A_BASICA_SALA),
            P("multijugador-sala-3", "sala, tercera solapa", (clic(440, 245),), A_BASICA_SALA),
            P("multijugador-sala-4", "sala, cuarta solapa", (clic(585, 245),), A_BASICA_SALA),
        )),
        P("multijugador-sala-cargada", "sala de una partida en red guardada",
          (MULTIJUGADOR, clic(400, 341), clic(300, 180), clic(160, 482), clic(400, 90), *CREAR_SALA), CANCELAR_RED),
    ))),
    # ruido: en la enciclopedia quedan hasta 3 píxeles del mouse en el botón que se tocó
    Tramo("laminas", P("menu-principal", "menú principal", hijos=(
        P("salon-de-la-fama", "salón de la fama", (clic(400, 397),), (clic(400, 300),), mudo=True),
        P("creditos-1", "créditos, página 1", (clic(400, 452),), ESC, mudo=True,
          sigue=tuple((f"creditos-{i}", f"créditos, página {i}", (clic(400, 300),)) for i in range(2, 6))),
        P("enciclopedia-1-pueblos", "el marco y la primera lámina de cada clase", (clic(400, 340),), (clic(85, 572),), ruido=6,
          sigue=tuple((f"enciclopedia-{c}-{CLASES[c - 1]}", f"enciclopedia, {CLASES[c - 1]}", (clase(c),))
                      for c in range(2, 8))),
    ))),
    Tramo("partida", base(
        reporte(1, "reinos", "reinos",
                P("reporte-1-otro-reino", "F1 con otro reino elegido", (clic(100, 137),), (clic(100, 115),)),
                P("reporte-1-diplomacia", "F1, qué decirle a otro reino", (clic(100, 137), clic(210, 285)),
                  (clic(100, 115), INFORMACION)),
                P("reporte-1-registro", "F1, registro diplomático", (clic(344, 285),), (INFORMACION,))),
        reporte(2, "pueblos", "pueblos"),
        reporte(3, "economia", "economía"),
        reporte(4, "comercio", "comercio",
                P("reporte-4-barcos", "F4, barcos", (clic(512, 297),), (clic(422, 297),)),
                P("reporte-4-fabricas", "F4, fábricas", (clic(142, 297),), (clic(52, 297),)),
                P("reporte-4-minas", "F4, minas", (clic(232, 297),), (clic(52, 297),)),
                P("reporte-4-todos", "F4, cualquier edificio", (clic(322, 297),), (clic(52, 297),))),
        reporte(5, "militar", "ejército"),
        reporte(6, "tecnologia", "tecnología"),
        reporte(7, "espionaje", "espías"),
        reporte(8, "clasificacion", "clasificación"),
        reporte(9, "noticias", "noticias"),
        P("ayuda-emergente", "ayuda del botón MENU", (posar(755, 27),), (ESTACIONAR,)),
        P("partida-menu", "menú de partida", (MENU,), ESC),
        del_menu("partida-opciones", "opciones", 238,
                 P("partida-opciones-idiomas", "elegir idioma desde Opciones", (clic(477, 48),), ESC)),
        del_menu("partida-guardar", "guardar partida", 272),
        del_menu("partida-cargar", "cargar partida desde el juego", 306),
        del_menu("pregunta-retirarse", "cuadro de pregunta", 374),
        del_menu("pregunta-salir", "cuadro de pregunta más ancho", 442),
        P("fin-1-estadisticas", "fin de partida, estadísticas", (MENU, clic(287, 374), tecla("Return")), mudo=True,
          sigue=(("fin-2-puntaje", "fin de partida, puntaje", (clic(400, 300),)),
                 ("fin-3-salon", "fin de partida, salón de la fama", (clic(400, 300),)))),
    )),
    Tramo("victoria", base(
        P("fin-victoria-1-lamina", "la lámina de ganar, con japoneses", (HASTA_EL_FINAL,), mudo=True,
          sigue=(("fin-victoria-2-texto", "ganaste por población, y estadísticas", (clic(400, 300),)),
                 ("fin-seguir", "la pregunta de si seguir en la partida", (clic(400, 300),) * 3))),
    ), final="victoria"),
    Tramo("derrota", base(
        P("fin-derrota-1-lamina", "la lámina de perder", (HASTA_EL_FINAL,), mudo=True,
          sigue=(("fin-derrota-2-texto", "ganó un rival, y estadísticas", (clic(400, 300),)),)),
    ), final="rival"),
    Tramo("plazo", base(
        P("fin-derrota-3-plazo", "se venció el plazo, y estadísticas", (HASTA_EL_FINAL, clic(400, 300)), mudo=True),
    ), final="plazo"),
    Tramo("unidades", con_neutro(
        panel("obrero", "obrero", "obrero",
              submenu("construir", "menú de construcción", tecla("b"), clic(611, 537)),
              P("panel-ubicar", "elegir dónde construir", (tecla("b"), clic(635, 295)), (tecla("z"),))),
        panel("general", "general", "general"),
        enlazado("espia", "espía", "espia"),
        panel("catapulta", "catapulta", "catapulta"),
        panel("caravana", "caravana", "caravana"),
        enlazado("barco", "barco", "barco",
                 P("panel-barco-bienes", "barco, carga", (clic(706, 330),), (clic(627, 330),))),
        panel("ser-superior", "ser superior", "dios"),
        enlazado("pueblo", "pueblo propio", "pueblo",
                 P("ayuda-boton", "ayuda de un botón del panel", (posar(609, 489),), (ESTACIONAR,)),
                 submenu("entrenar", "entrenar", clic(661, 489), tocar("pueblo")),
                 submenu("impuesto-automatico", "impuesto automático", clic(713, 489, 3), tocar("pueblo")),
                 submenu("subvencion-automatica", "subvención automática", clic(765, 489, 3), tocar("pueblo"))),
        enlazado("pueblo-con-espia", "pueblo ajeno con un espía nuestro", "pueblo_con_espia",
                 # el ojo cambia la tarea del espía, y otra vez la deja como estaba. Se vuelve sin reabrir el panel a propósito:
                 # si el juego no borrara entero el nombre anterior, la vuelta no quedaría igual. No va último: la última vuelta de un tramo no se mira
                 P("panel-espias-en-pueblo", "nuestros espías en un pueblo", (clic(610, 491),), (tocar("pueblo_con_espia"),),
                   (submenu("espia-discordia", "un espía sembrando discordia", clic(713, 468), clic(713, 468)),))),
        enlazado("pueblo-independiente", "pueblo independiente", "pueblo_independiente"),
    )),
    Tramo("edificios", con_neutro(
        enlazado("fuerte", "fuerte propio", "fuerte"),
        enlazado("fuerte-con-espia", "fuerte ajeno con un espía nuestro", "fuerte_con_espia",
                 P("panel-espias-en-fuerte", "nuestros espías en un fuerte", (clic(610, 527),), (clic(660, 542),),
                   (submenu("espia-en-fuerte-otra-tarea", "el espía del fuerte con otra tarea", clic(713, 494), clic(713, 494)),)),
                 submenu("soborno", "sobornar", clic(661, 527), clic(690, 470))),
        enlazado("mina", "mina", "mina"),
        enlazado("fabrica", "fábrica", "fabrica"),
        enlazado("mercado", "mercado", "mercado"),
        enlazado("torre", "torre de la ciencia", "torre",
                 submenu("investigar", "elegir qué investigar", clic(609, 519), tocar("torre"))),
        enlazado("fabrica-de-guerra", "fábrica de guerra", "fabrica_de_guerra",
                 submenu("armas", "elegir qué arma hacer", clic(610, 519), tocar("fabrica_de_guerra"))),
        panel("posada", "posada", "posada"),
        enlazado("puerto", "puerto", "puerto",
                 submenu("astillero", "elegir qué barco hacer", clic(610, 539), tocar("puerto"))),
        panel("sede", "sede del poder", "sede"),
        enlazado("obra", "edificio en construcción", "obra"),
        panel("guarida", "guarida", "guarida"),
    )),
)


def extrema(tramo, *mas):
    """El mismo tramo con la partida extrema. Los nombres llevan `extremo-` adelante."""
    def otra(p):
        return replace(p, nombre=f"extremo-{p.nombre}", hijos=tuple(map(otra, p.hijos)),
                       sigue=tuple((f"extremo-{n}", *r) for n, *r in p.sigue))

    raiz = tramo.raiz
    if mas:
        neutro, = raiz.hijos
        raiz = replace(raiz, hijos=(replace(neutro, hijos=neutro.hijos + mas),))
    return Tramo(f"extremo-{tramo.nombre}", otra(raiz), aparte=True, partida=EXTREMA)


# Sólo si se piden por nombre (--solo "enciclopedia-lamina-*") o, las extremas y los carteles, con --cortes
TRAMOS += (
    Tramo("enciclopedia", P(LAMINAS[0][0], LAMINAS[0][1], (clic(400, 340),), (), sigue=LAMINAS[1:], ruido=6), aparte=True),
    # y --solo "cartel-*"
    *(Tramo(f"carteles de {nombre}", P(c[0][0], c[0][1], (UN_JUGADOR, clic(400, y)), (), sigue=c[1:]), aparte=True)
      for nombre, (y, c) in CARTELES.items()),
    *(extrema(t) for t in TRAMOS if t.nombre in ("partida", "edificios")),
    *(extrema(t,
              panel("recurso", "recurso natural", "recurso"),
              panel("pergamino", "pergamino del poder", "pergamino"),
              panel("tesoro", "tesoro", "tesoro"),
              P("panel-secretos", "qué secretos robar",
                (centrar("pueblo_con_espia"), tocar("pueblo_con_espia"), clic(610, 491), clic(763, 468)),
                (clic(688, 482), *NEUTRO), animado=(MUNDO,))) for t in TRAMOS if t.nombre == "unidades"),
)


def recorrer_arbol(p, animado=(), ruido=0, camara=None, ruta=()):
    """Da (nombre, qué es, zonas animadas, ruido, cámara, ruta de nombres) de cada pantalla, en orden."""
    for tipo, *a in p.entrar:
        if tipo == "centrar":
            camara = a[0]
    if p.entrar == CARGAR:
        camara = "base"
    animado, ruido = p.animado or animado, p.ruido or ruido
    ruta = (*ruta, p.nombre)
    yield p.nombre, p.que, animado, ruido, camara, ruta
    for h in p.hijos:
        yield from recorrer_arbol(h, animado, ruido, camara, ruta)
    for nombre, que, _ in p.sigue:
        yield nombre, que, animado, ruido, camara, (*ruta, nombre)


def nodos(p):
    yield p
    for h in p.hijos:
        yield from nodos(h)


@dataclass
class Ficha:
    nombre: str
    que: str
    animado: tuple
    ruido: int
    camara: str
    tramo: str
    aparte: bool


@functools.lru_cache
def fichas():
    r = {}
    for t in TRAMOS:
        for nombre, que, animado, ruido, camara, _ in recorrer_arbol(t.raiz):
            r.setdefault(nombre, Ficha(nombre, que, animado, ruido, camara, t.nombre, t.aparte))
    return r


# ------------------------------------------------------------------ comparar imágenes

def esquina(cosa):
    """Casillero de arriba a la izquierda cuando la cámara se centra en algo."""
    return tuple(min(max(c - v // 2, 0), LADO_MAPA - v) for c, v in zip(OBJETOS[cosa], VISTA))


def sin_importancia(cosa):
    """Zonas que no dicen nada en una partida, con la cámara en `cosa`: se saltean siempre.

    El recuadro de la cámara en el minimapa cambia de color todo el tiempo (sus cuatro bordes).
    """
    if not cosa:
        return (RINCON,)
    x, y = (m + e for m, e in zip(MINIMAPA, esquina(cosa)))
    w, h = VISTA
    return ((x, y, x + w, y + 1), (x, y + h - 1, x + w, y + h), (x, y, x + 1, y + h), (x + w - 1, y, x + w, y + h), RINCON)


def cambios(a, b, animado=(), ignorar=()):
    """(píxeles distintos fuera de lo animado, peor proporción dentro de una zona animada, recuadro, máscara entera)."""
    if a.tobytes() == b.tobytes():
        return 0, 0.0, None, None
    r, g, z = ImageChops.difference(a, b).split()
    m = ImageChops.lighter(ImageChops.lighter(r, g), z).point(lambda v: 255 if v else 0)
    entera = m.copy()
    for zona in ignorar:
        m.paste(0, zona)
    peor = 0.0
    for zona in animado:
        n = m.crop(zona).histogram()[255]
        peor = max(peor, n / ((zona[2] - zona[0]) * (zona[3] - zona[1])))
    for zona in animado:
        m.paste(0, zona)
    return m.histogram()[255], peor, m.getbbox(), entera


def iguales(a, b, animado=(), ignorar=(), minimo=1):
    fuera, dentro, *_ = cambios(a, b, animado, ignorar)
    return fuera < minimo and dentro <= TOLERANCIA


# ------------------------------------------------------------------ una sesión de juego

def con_final(partida, final):
    """La partida de ejemplo, a un día de terminar."""
    d = bytearray(partida)
    for posicion, distinto in json.loads((EJEMPLO / FINALES).read_text())[final].items():
        distinto = bytes.fromhex(distinto)
        d[int(posicion):int(posicion) + len(distinto)] = distinto
    return bytes(d)


def diferencias(a, b):
    """{posición: bytes de b en hexadecimal} de cada tramo en que b es distinto de a."""
    if len(a) != len(b):
        raise ValueError(f"miden {len(a)} y {len(b)}")
    r, i = {}, 0
    while i < len(a):
        if a[i:i + 4096] == b[i:i + 4096]:
            i += 4096
        elif a[i] == b[i]:
            i += 1
        else:
            fin = i
            while fin < len(a) and a[fin] != b[fin]:
                fin += 1
            r[i], i = b[i:fin].hex(), fin
    return r


class Juego:
    """Una sesión manejada por Xlib desde este proceso: una captura cuesta 3 ms."""

    def __init__(self, sk, nombre, idioma, cancelar, cortes=False, partida=NORMAL, final="", config=()):
        from Xlib import X, XK, display
        from Xlib.ext import xtest
        self.X, self.XK, self.xtest = X, XK, xtest
        self.sk, self.cancelar = sk, cancelar
        self.camara = None              # nombre de lo que está en el centro
        self.ultimo_clic = 0
        self.lento = 1
        self.ciego = False              # la pantalla actual no redibuja el mouse
        self.d = None
        archivos = {PARTIDA: gzip.decompress((EJEMPLO / f"{partida}.gz").read_bytes()),
                    PARTIDA_EN_RED: gzip.decompress((EJEMPLO / f"{PARTIDA_EN_RED}.gz").read_bytes())}
        archivos["HALLFAME.DAT"] = (EJEMPLO / "HALLFAME.DAT").read_bytes()
        if final:
            archivos[PARTIDA] = con_final(archivos[PARTIDA], final)
        config = ["game_load_default_frame_speed=0",    # la partida se abre en pausa: no pasa ni un cuadro
                  "bindkey=KEYEVENT_UNIT_CANCEL,z",     # el botón Cancelar cambia de lugar según el largo del texto
                  *config]
        try:
            self.aviso = sk.ruta_sesion(nombre) / "textos.jsonl"
            self.s = sk.abrir(nombre, ["-testtexts", str(self.aviso)] if cortes else [], idioma, config_extra=config,
                              archivos=archivos)
        except SystemExit:
            raise Falla("no se pudo abrir el juego")
        try:
            self.d = display.Display(self.s["display"])
            self.raiz = self.d.screen().root
        except Exception as e:
            self.cerrar()
            raise Falla(f"no se pudo conectar con la pantalla virtual: {e}")

    def cerrar(self):
        """A la fuerza: no hay nada que guardar, y varios menús del juego no obedecen el cierre."""
        for pid, nombre in ((self.s["pid"], "7kaa"), (self.s["xpid"], "Xvfb")):
            if self.sk.vivo(pid, nombre):
                os.kill(pid, signal.SIGKILL)
        try:
            self.s["proc"].wait(5)
            if self.d:
                self.d.close()
        except Exception:
            pass
        shutil.rmtree(self.sk.ruta_sesion(self.s["nombre"]), ignore_errors=True)
        self.sk.devolver_turno(self.s)

    def pedir(self, f, *a, **kw):
        """Llama a Xlib; si la pantalla se fue, dice qué le pasó al juego."""
        if self.cancelar.is_set():
            raise Cancelado
        try:
            return f(*a, **kw)
        except Exception as e:
            self.revisar_vida()
            raise Falla(repr(e))

    def revisar_vida(self):
        if not self.sk.vivo(self.s["pid"], "7kaa"):
            raise Falla(self.sk.motivo_cierre(self.s))

    def arrancar(self, limite=40):
        """Espera el menú principal."""
        fin = time.time() + limite
        self.mover(*ESTACIONADO)
        while time.time() < fin and self.sk.vivo(self.s["pid"], "7kaa"):
            if len(self.foto().getcolors(1 << 24) or ()) > 40:
                return self.quieta()
            time.sleep(0.05)
        raise Falla(self.sk.motivo_cierre(self.s))

    # ---- ver

    def foto(self):
        self.revisar_vida()
        datos = self.pedir(self.raiz.get_image, 0, 0, ANCHO, ALTO, self.X.ZPixmap, 0xffffffff).data
        return Image.frombytes("RGB", (ANCHO, ALTO), datos, "raw", "BGRX")

    def textos(self, limite=10):
        """Lo que está mal en los textos que se ven ahora, según el juego (TextCheck.h): contesta al vaciarle el archivo."""
        with open(self.aviso, "r+b") as f:
            f.truncate(0)
        fin = time.time() + limite
        while time.time() < fin:
            datos = self.aviso.read_text(errors="replace")
            if '"que": "fin"' in datos and datos.endswith("\n"):
                return [json.loads(l) for l in datos.splitlines()]
            self.revisar_vida()
            time.sleep(0.005)
        raise Falla("el juego no contestó qué textos se ven")

    def igual(self, a, b, animado=(), minimo=1):
        return iguales(a, b, animado, sin_importancia(self.camara), minimo)

    # ---- saber que el juego ya leyó lo que se le mandó

    def mouse(self, tipo, detalle=0, x=0, y=0):
        self.pedir(self.xtest.fake_input, self.d, tipo, detalle, x=x, y=y)
        self.pedir(self.d.sync)

    def mover(self, x, y, limite=0.0):
        """Mueve el mouse. Con límite, espera a que el juego lo redibuje ahí: prueba que dio una vuelta entera.

        Es lo que permite no usar esperas fijas: si la máquina está cargada o el juego está leyendo un
        archivo, se espera lo que haga falta. El juego saca un evento de su cola por vuelta.
        """
        def alrededor():
            ex, ey = max(0, min(x - 6, ANCHO - 24)), max(0, min(y - 6, ALTO - 24))
            return self.pedir(self.raiz.get_image, ex, ey, 24, 24, self.X.ZPixmap, 0xffffffff).data

        antes = alrededor() if limite else None
        self.mouse(self.X.MotionNotify, x=x, y=y)
        fin = time.time() + limite
        while time.time() < fin:
            if alrededor() != antes:
                return True
            time.sleep(0.003)
        return False

    def vueltas(self, n, mudo=False):
        """Espera al menos n vueltas del juego, con el mouse estacionado."""
        if mudo:
            time.sleep(0.04 * n * self.lento)
            return
        # Tres lugares distintos: yendo y viniendo entre dos, un juego atrasado vería los dos movimientos
        # juntos y el mouse no se le movería. Y si lee un movimiento junto con un botón soltado, tampoco
        # lo dibuja: por eso cada lugar se espera poco y se prueba con el siguiente. El tercero es ESTACIONADO.
        k, fin = 0, time.time() + 8
        while (n > 0 or k % 3) and time.time() < fin:
            k += 1
            self.revisar_vida()
            corrido = 2 * (k % 3)
            n -= self.mover(ESTACIONADO[0] - corrido, ESTACIONADO[1] - corrido, 0.25)

    def quieta(self, animado=(), mudo=False, limite=20.0):
        """La pantalla, cuando no cambia de una vuelta del juego a otra. None si no para de cambiar."""
        fin = time.time() + limite
        while time.time() < fin:
            a = self.foto()
            self.vueltas(3, mudo)
            b = self.foto()
            if self.igual(a, b, animado):
                return b
        return None

    # ---- tocar

    def hacer_clic(self, x, y, boton=1, a_ciegas=False, hasta=None):
        """Clic que espera al juego en cada parte. Con `hasta`, no suelta el botón hasta que se cumple."""
        a_ciegas = a_ciegas or self.ciego
        self.mover(x, y, 0 if a_ciegas else 5)
        self.ultimo_clic = time.time()
        self.mouse(self.X.ButtonPress, boton)
        # El juego mira por vuelta si el botón sigue apretado y si, al soltarlo, el mouse sigue encima: un
        # clic instantáneo se pierde. Un temblor de unos píxeles muestra que ya se enteró de cada cosa.
        if a_ciegas:
            time.sleep(0.06 * self.lento)
        elif hasta:
            hasta()
        else:
            for d in (2, 4, 0):
                self.mover(x + d, y + d, 0.5)
        self.mouse(self.X.ButtonRelease, boton)
        if a_ciegas:
            time.sleep(0.05 * self.lento)
        else:
            self.mover(x + 2, y + 2, 0.06)  # si lo lee junto con el botón, dibuja el mouse en el lugar viejo
            self.mover(x + 4, y + 4, 0.5)

    def camara_en(self, cosa, limite=3.0):
        """Espera a que el recuadro del minimapa, que titila, esté donde tiene que estar."""
        def minimapa():
            datos = self.pedir(self.raiz.get_image, *MINIMAPA, LADO_MAPA, LADO_MAPA, self.X.ZPixmap, 0xffffffff).data
            return Image.frombytes("RGB", (LADO_MAPA, LADO_MAPA), datos, "raw", "BGRX")

        x, y = esquina(cosa)
        esperado = (x, y, x + VISTA[0], y + VISTA[1])
        antes, fin = minimapa(), time.time() + limite
        while time.time() < fin:
            time.sleep(0.01)
            ahora = minimapa()
            if ImageChops.difference(antes, ahora).getbbox() == esperado:
                return True
            antes = ahora
        return False

    def pulsar(self, nombre):
        codigo = self.d.keysym_to_keycode(self.XK.string_to_keysym(nombre))
        self.mouse(self.X.KeyPress, codigo)
        time.sleep(0.01 * self.lento)
        self.mouse(self.X.KeyRelease, codigo)
        time.sleep(0.01 * self.lento)

    def actuar(self, paso, mudo):
        """Hace el paso, estaciona el mouse y espera a que el juego haya leído todo."""
        tipo, *a = paso
        if tipo == "clic":
            # dos clics en menos de 0,3 s cuentan como doble aunque sean en lugares distintos
            time.sleep(max(0, self.ultimo_clic + 0.33 - time.time()))
            self.hacer_clic(*a, a_ciegas=mudo)
        elif tipo == "abrir_partida":
            antes, fin = self.foto(), time.time() + 40
            self.hacer_clic(*a, a_ciegas=True)
            while time.time() < fin and self.igual(antes, self.foto(), minimo=ANCHO * ALTO // 4):
                time.sleep(0.05)
        elif tipo == "tecla":
            for t in a:
                self.pulsar(t)
        elif tipo == "hasta_el_final":
            antes, fin = self.foto(), time.time() + 40
            self.pulsar("8")
            while time.time() < fin and (self.igual(antes, im := self.foto(), minimo=ANCHO * ALTO // 2) or im.getcolors(40)):
                time.sleep(0.05)        # antes de la lámina, la pantalla queda negra un momento
        elif tipo == "posar":
            self.mover(*a)
            time.sleep(1.0)             # la ayuda sale a los 0,8 s de quieto
            return
        elif tipo == "centrar":
            x, y = OBJETOS[a[0]]
            self.hacer_clic(MINIMAPA[0] + x, MINIMAPA[1] + y, hasta=lambda: self.camara_en(a[0]))
            self.camara = a[0]
        elif tipo == "tocar":
            cx, cy = esquina(self.camara)
            x, y = OBJETOS[a[0]]
            self.hacer_clic((x - cx) * CASILLERO + 16, (y - cy) * CASILLERO + MUNDO[1] + 16)
        self.mover(*ESTACIONADO)
        self.vueltas(2 * (len(a) if tipo == "tecla" else 1) + 1, mudo)

    def ya_esta(self, paso):
        return paso[0] == "centrar" and self.camara and esquina(paso[1]) == esquina(self.camara)

    def paso(self, paso, antes, animado=(), mudo=False):
        """Hace un paso y da la pantalla nueva, con el mouse estacionado."""
        if self.ya_esta(paso):
            self.camara = paso[1]
            return antes
        posado = paso[0] == "posar"
        minimo = 2500 if posado else 1  # que el mouse en otro lado no cuente como cambio
        # moverlo borraría la ayuda que se está esperando, y las láminas no lo dibujan
        mudo = mudo or posado or paso == HASTA_EL_FINAL
        try:
            for self.lento in (1, 4, 8):
                self.actuar(paso, mudo)
                fin = time.time() + 4
                while mudo and time.time() < fin and self.igual(antes, self.foto(), animado, minimo):
                    time.sleep(0.03)    # sin mouse que mirar, no apurarse: repetir el clic pasaría dos láminas
                im = self.quieta(animado, mudo)
                if paso[0] == "centrar" and not self.camara_en(paso[1]):
                    continue
                if im is None:
                    raise Falla(f"no se queda quieta después de: {' '.join(map(str, paso))}")
                if not self.igual(antes, im, animado, minimo):
                    # Un reporte primero enciende su nombre arriba y recién en otra vuelta se dibuja
                    fin = time.time() + 4
                    while not mudo and im and time.time() < fin and self.solo_la_barra(antes, im, animado):
                        im = self.quieta(animado, mudo) or im
                    self.ciego = mudo and not posado
                    return im
        finally:
            self.lento = 1
        raise Falla(f"no pasó nada con: {' '.join(map(str, paso))}")

    def solo_la_barra(self, antes, im, animado):
        """Si lo único que cambió es la barra de arriba."""
        zona = cambios(antes, im, animado, sin_importancia(self.camara))[2]
        return bool(self.camara and zona and zona[3] <= MUNDO[1])

    def volver(self, pasos, actual, arriba, animado, animado_arriba):
        for p in pasos:
            if not self.ya_esta(p):
                actual = self.paso(p, actual, animado)
        if not self.igual(arriba, actual, animado_arriba):
            fuera, _, zona, _ = cambios(arriba, actual, animado_arriba, sin_importancia(self.camara))
            raise Falla(f"no volvió a la pantalla de arriba: cambian {fuera} píxeles en {zona}")


# ------------------------------------------------------------------ un tramo en un idioma

class Recorrido:
    def __init__(self, sk, idioma, tramo, pedidas, destino, cancelar, cortes=False):
        self.sk, self.idioma, self.tramo, self.destino, self.cancelar = sk, idioma, tramo, destino, cancelar
        self.cortes = cortes            # preguntar en cada pantalla qué textos no entran
        self.textos = {}                # nombre -> lo que contestó el juego
        self.arbol = list(recorrer_arbol(tramo.raiz))
        self.faltan = {n for n, *_ in self.arbol} & pedidas
        self.errores, self.avisos = {}, []
        self.vistas = {}                # nombre -> miniatura en grises
        self.en = None                  # pantalla a la que se está entrando
        self.volviendo = False

    def bajo(self, nombre):
        """Una pantalla y todas las que se alcanzan pasando por ella."""
        rutas = {n: ruta for n, *_, ruta in self.arbol}
        r = {n for n, ruta in rutas.items() if nombre in ruta}
        for p in nodos(self.tramo.raiz):  # de una serie, también las que siguen
            nombres = [n for n, *_ in p.sigue]
            if nombre in nombres:
                r |= set(nombres[nombres.index(nombre):])
        return r

    def correr(self):
        try:
            with cupo(self.sk, self.cancelar):
                self.correr_con_cupo()
        except Cancelado:
            pass

    def correr_con_cupo(self):
        intentos = Counter()
        while self.faltan and not self.cancelar.is_set():
            j = None
            self.en, self.volviendo = self.tramo.raiz.nombre, False
            try:
                j = Juego(self.sk, f"rec-{os.getpid()}-{self.idioma}-{self.tramo.nombre}", self.idioma, self.cancelar,
                          self.cortes, self.tramo.partida, self.tramo.final)
                self.visitar(j, self.tramo.raiz, j.arrancar(), ())
            except Cancelado:
                raise
            except Exception as e:      # también un error de este programa: que no frene a las demás
                self.anotar_falla(j, e if isinstance(e, Falla) else repr(e), intentos)
            finally:
                if j:
                    j.cerrar()

    def anotar_falla(self, j, e, intentos):
        intentos[self.en] += 1
        donde = self.destino / "fallas" / f"{self.idioma}-{self.en}{'-al-volver' if self.volviendo else ''}.png"
        donde.parent.mkdir(parents=True, exist_ok=True)
        try:
            j.foto().save(donde)
            e = f"{e} (se veía: {self.sk.relativo(donde)})"
        except Exception:
            pass
        with open(self.destino / "fallas" / "registro.txt", "a") as f:
            f.write(f"{time.strftime('%X')} {self.idioma} {self.en}{' al volver' if self.volviendo else ''}: {e}\n")
        if self.volviendo:              # la captura ya está: sólo hay que abrir otra sesión
            self.avisos.append((self.en, str(e)))
        elif intentos[self.en] >= 2:
            for n in self.bajo(self.en) & self.faltan:
                self.errores[n] = str(e) if n == self.en else f"se llega por {self.en}, que falló"
                self.faltan.discard(n)
        else:
            self.avisos.append((self.en, str(e)))

    def visitar(self, j, p, arriba, animado_arriba):
        if not self.bajo(p.nombre) & self.faltan:
            return
        animado = p.animado or animado_arriba
        self.en, self.volviendo = p.nombre, False
        im = arriba
        if p.entrar == CARGAR:
            for paso in p.entrar[:-1]:
                im = j.paso(paso, im)
            j.camara = "base"           # la partida se guardó mirando ahí
            im = j.paso(p.entrar[-1], im)
        else:
            for paso in p.entrar:
                im = j.paso(paso, im, animado, p.mudo and paso is p.entrar[-1])
        self.sacar(j, p.nombre, im, animado)
        for h in p.hijos:
            self.visitar(j, h, im, animado)
        for i, (nombre, _, pasos) in enumerate(p.sigue):
            if not {n for n, *_ in p.sigue[i:]} & self.faltan:
                break
            self.en, self.volviendo = nombre, False
            for paso in pasos:
                im = j.paso(paso, im, animado, p.mudo)
            self.sacar(j, nombre, im, animado)
        if self.faltan and p.salir:
            self.en, self.volviendo = p.nombre, True
            j.volver(p.salir, im, arriba, animado, animado_arriba)

    def sacar(self, j, nombre, im, animado):
        if nombre not in self.faltan:
            return
        im.save(self.destino / self.idioma / f"{nombre}.png", compress_level=1)
        self.vistas[nombre] = im.convert("L").resize((100, 75), Image.BOX)
        if self.cortes:
            self.textos[nombre] = j.textos()
        self.faltan.discard(nombre)


# ------------------------------------------------------------------ todo junto

@contextlib.contextmanager
def cupo(sk, cancelar):
    """Uno de los SESIONES lugares de esta máquina: si hay otro recorriendo, se turnan."""
    d = sk.carpeta_tomadas().parent / "sk-cupos"
    d.mkdir(exist_ok=True)
    while not cancelar.is_set():
        for k in range(SESIONES):
            with open(d / str(k), "w") as f:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                yield                   # el lugar se libera al cerrar el archivo, aunque el proceso muera
                return
        cancelar.wait(0.2)
    raise Cancelado


def cerrar_huerfanas(sk):
    """Sesiones de un recorrido que murió sin poder cerrarlas."""
    for s in sk.listar_sesiones():
        partes = s["nombre"].split("-")
        if partes[0] == "rec" and not pathlib.Path(f"/proc/{partes[1]}").exists():
            sk.cerrar(s)
            shutil.rmtree(sk.ruta_sesion(s["nombre"]), ignore_errors=True)


def elegir(patrones, extremas=False):
    todas = fichas()
    if not patrones:
        return {n for n, f in todas.items() if not f.aparte or (extremas and n.startswith(("extremo-", "cartel-")))}
    return {n for n in todas for p in patrones.split(",") if fnmatch.fnmatch(n, p.strip())}


def correr(sk, idiomas, pedidas, destino, sesiones=SESIONES, cortes=False):
    """Saca las capturas. Devuelve ({idioma: {nombre: error}}, avisos, {idioma: {nombre: vista}}, {idioma: {nombre: textos}})."""
    cancelar = threading.Event()
    for idioma in idiomas:
        d = destino / idioma
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("*.png"):       # una captura vieja no puede pasar por nueva
            if f.stem in pedidas or f.stem not in fichas():
                f.unlink()
        for f in (destino / "fallas").glob(f"{idioma}-*.png"):
            f.unlink()
    trabajos = [Recorrido(sk, i, t, pedidas, destino, cancelar, cortes) for i in idiomas for t in TRAMOS]
    hechas = set()
    for t in trabajos:                  # partida-mapa abre varios tramos: se saca una sola vez
        repetidas = {(t.idioma, n) for n in t.faltan} & hechas
        t.faltan -= {n for _, n in repetidas}
        hechas |= {(t.idioma, n) for n in t.faltan}
    trabajos = sorted((t for t in trabajos if t.faltan), key=lambda t: -len(t.faltan))

    def cortar(*_):
        raise KeyboardInterrupt

    anterior = signal.signal(signal.SIGTERM, cortar)
    hilos = ThreadPoolExecutor(max_workers=max(1, min(sesiones, len(trabajos) or 1)))
    try:
        for f in [hilos.submit(t.correr) for t in trabajos]:
            f.result()
    finally:                            # pase lo que pase, ninguna sesión queda abierta
        cancelar.set()
        hilos.shutdown(wait=True, cancel_futures=True)
        signal.signal(signal.SIGTERM, anterior)
    errores, avisos, vistas, textos = {i: {} for i in idiomas}, [], {i: {} for i in idiomas}, {i: {} for i in idiomas}
    for t in trabajos:
        errores[t.idioma].update(t.errores)
        vistas[t.idioma].update(t.vistas)
        textos[t.idioma].update(t.textos)
        avisos += [f"{t.idioma} {n}: {e}" for n, e in t.avisos if n not in t.errores]
    return errores, avisos, vistas, textos


def abrir_png(ruta):
    with Image.open(ruta) as im:
        return im.convert("RGB")


def sospechas(vistas, donde):
    """Lo que delata una captura con el nombre de otra pantalla, sin leer textos. vistas: {idioma: {nombre: miniatura}}"""
    def distancia(a, b):
        return ImageStat.Stat(ImageChops.difference(a, b)).sum[0]

    r = []
    for i, v in vistas.items():         # dos nombres con la misma imagen
        for a, b in itertools.combinations(v, 2):
            fa, fb = fichas()[a], fichas()[b]
            if (fa.aparte, fa.camara) == (fb.aparte, fb.camara) and distancia(v[a], v[b]) < 10000:
                if iguales(*(abrir_png(donde / i / f"{n}.png") for n in (a, b)), fa.animado, sin_importancia(fa.camara)):
                    r.append(f"{i}: {a} y {b} son la misma imagen")
    base, *otros = vistas               # o que se parece más a otra que a la misma en otro idioma
    for i in otros:
        for n, mini in vistas[i].items():
            demas = [(distancia(mini, m), o) for o, m in vistas[base].items() if o != n and fichas()[o].aparte == fichas()[n].aparte]
            if n not in vistas[base] or not demas:
                continue
            cerca, otra = min(demas)
            if distancia(mini, vistas[base][n]) > cerca * PARECIDO:
                r.append(f"{n} en {i} se parece más a {otra} en {base}: puede ser otra pantalla")
    return r


def comparar(idiomas, pedidas, antes, despues):
    """([(idioma, nombre, píxeles fuera de lo animado, parte de lo animado, recuadro)] de lo que cambió, cuántas había)."""
    r, comunes = [], 0
    for i in idiomas:
        for n, f in fichas().items():
            a, b = antes / i / f"{n}.png", despues / i / f"{n}.png"
            if n not in pedidas or not (a.exists() and b.exists()):
                continue
            comunes += 1
            fuera, dentro, zona, _ = cambios(abrir_png(a), abrir_png(b), f.animado, sin_importancia(f.camara))
            if fuera > f.ruido or dentro > TOLERANCIA:
                r.append((i, n, fuera, dentro, zona))
    return r, comunes


# ------------------------------------------------------------------ láminas

def hoja(filas, destino, w, h):
    """Una lámina en JPG. Cada celda es (título, ruta de un PNG o imagen, o None si falta)."""
    lienzo = Image.new("RGB", (max(map(len, filas)) * (w + 4), len(filas) * (h + 18)), "white")
    dibujo = ImageDraw.Draw(lienzo)
    for y, fila in enumerate(filas):
        for x, (titulo, im) in enumerate(fila):
            ex, ey = x * (w + 4), y * (h + 18) + 15
            dibujo.text((ex + 3, ey - 13), titulo, fill="black" if im else "red")
            if im is None:
                dibujo.rectangle((ex, ey, ex + w, ey + h), outline="red")
            else:
                im = im if isinstance(im, Image.Image) else abrir_png(im)
                lienzo.paste(im.resize((w, h), Image.BILINEAR), (ex, ey))
    destino.parent.mkdir(parents=True, exist_ok=True)
    lienzo.save(destino, quality=90)
    return destino


def en_grupos(cosas, n):
    return [cosas[k:k + n] for k in range(0, len(cosas), n)]


def laminas(idiomas, pedidas, destino, parcial):
    """Una lámina general por idioma, para ubicarse, y hojas de 12 pantallas que se pueden leer."""
    trabajos = []
    for i in idiomas:
        for vieja in (destino / "laminas").glob(f"{i}-{'solo-' if parcial else ''}*.jpg"):
            if parcial or "-solo-" not in vieja.name:
                vieja.unlink()
        celdas = [(n, f if (f := destino / i / f"{n}.png").exists() else None) for n in fichas() if n in pedidas]
        if parcial:
            grupos = {"solo": celdas}
        else:
            trabajos.append((en_grupos(celdas, 9), destino / f"lamina-{i}.jpg", 320, 240))
            grupos = {t.nombre: [c for c in celdas if fichas()[c[0]].tramo == t.nombre] for t in TRAMOS}
        for grupo, cs in grupos.items():
            for k, parte in enumerate(en_grupos(cs, 12), 1):
                trabajos.append((en_grupos(parte, 4), destino / "laminas" / f"{i}-{grupo}-{k}.jpg", 640, 480))
    with ProcessPoolExecutor(4) as procesos:
        return list(procesos.map(hoja, *zip(*trabajos))) if trabajos else []


def laminas_de_cambios(cambiadas, antes, despues, destino):
    r = []
    for vieja in (destino / "laminas").glob("cambios-*.jpg"):
        vieja.unlink()
    for k, parte in enumerate(en_grupos(cambiadas, 4), 1):
        filas = []
        for i, n, *_ in parte:
            a, b = abrir_png(antes / i / f"{n}.png"), abrir_png(despues / i / f"{n}.png")
            f = fichas()[n]
            filas.append([(f"{i} {n}: antes", a), ("ahora", b),
                          ("diferencia", cambios(a, b, f.animado, sin_importancia(f.camara))[3].convert("RGB"))])
        r.append(hoja(filas, destino / "laminas" / f"cambios-{k}.jpg", 640, 480))
    return r


# ------------------------------------------------------------------ la partida de ejemplo

def rehacer_partida(sk):
    """Vuelve a jugar y guardar las dos partidas de pruebas/recorrido/. Hace falta si cambia el formato de las partidas."""
    bin_, error = sk.enlazar_sonda(EJEMPLO / "ejemplo.cpp", sk.SALIDA / "7kaa-ejemplo",
                                   ("_ZN3Sys7processEv", "_ZN6Battle3runEP13NewNationParai",
                                    "_ZN11NationArray10new_nationEiiij", "time"))
    if not bin_:
        sk.morir(f"no se pudo armar el generador de la partida:\n{error}")
    objetos = {}
    for partida in (NORMAL, EXTREMA):
        d = sk.SALIDA / "ejemplo"
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        env = dict(os.environ, SKDATA=str(sk.DATOS), SKCONFIG=str(d), LC_ALL="C", SALIDA=str(d / "objetos.json"))
        env.pop("DISPLAY", None)
        env.pop("EXTREMA", None)
        if partida == EXTREMA:
            env["EXTREMA"] = "1"
        r = sk.correr([str(bin_), "-demo", "-noif", "-rnd", str(SEMILLA_EJEMPLO), "-speed", "99"], cwd=sk.DATOS, env=env,
                      timeout=60)
        if r.returncode or not (d / PARTIDA).exists():
            sk.morir(f"el generador terminó con {r.returncode}: {(r.stderr or r.stdout).strip()[-500:]}")
        (EJEMPLO / f"{partida}.gz").write_bytes(gzip.compress((d / PARTIDA).read_bytes(), 9, mtime=0))
        nuevos = json.loads((d / "objetos.json").read_text())
        if any(objetos.get(n, xy) != xy for n, xy in nuevos.items()):
            sk.morir("las dos partidas no tienen las cosas en los mismos lugares")
        objetos.update(nuevos)
        if partida == NORMAL:
            shutil.copyfile(d / "HALLFAME.DAT", EJEMPLO / "HALLFAME.DAT")
            finales = {f: diferencias((d / PARTIDA).read_bytes(), (d / f"{f.upper()}.SAV").read_bytes())
                       for f in ("victoria", "rival", "plazo")}
            (EJEMPLO / FINALES).write_text(json.dumps(finales, indent=1) + "\n")
    (EJEMPLO / "objetos.json").write_text("{\n" + ",\n".join(f'  "{n}": {json.dumps(xy)}' for n, xy in objetos.items()) + "\n}\n")
    usadas = {a for t in TRAMOS for p in nodos(t.raiz) for tipo, a, *_ in p.entrar + p.salir if tipo in ("centrar", "tocar")}
    faltan = usadas - set(objetos)
    if faltan:
        sk.morir(f"la partida nueva no tiene: {', '.join(sorted(faltan))}. Probar otra SEMILLA_EJEMPLO")
    print(f"Partidas de ejemplo rehechas en {sk.relativo(EJEMPLO)}. Las capturas hechas con las anteriores pueden diferir por eso.")


# ------------------------------------------------------------------ ./sk recorrer

def informar_cambios(sk, cambiadas, comunes, antes, despues, destino):
    for i, n, fuera, dentro, zona in cambiadas:
        print(f"  {i} {n}: {fuera} píxeles, zona {zona}" + (f", y {dentro:.1%} de lo animado" if dentro > TOLERANCIA else ""))
    hojas = laminas_de_cambios(cambiadas, antes, despues, destino)
    if hojas:
        print("  antes | ahora | diferencia:", *(sk.relativo(h) for h in hojas), sep="\n    ")
    print(f"  {comunes} pantallas comparadas, {len(cambiadas)} cambiaron")


def principal(sk, a):
    if a.lista:
        for t in TRAMOS:
            print(f"{t.nombre}{' (sólo si se pide)' if t.aparte else ''}:")
            for n, f in fichas().items():
                if f.tramo == t.nombre:
                    print(f"  {n:<28} {f.que}")
        return
    if a.rehacer_partida:
        rehacer_partida(sk)
        return
    try:
        import Xlib  # noqa: F401
    except ImportError:
        sk.morir("falta python3-xlib (con el administrador de paquetes)")
    pedidas = elegir(a.solo, a.cortes)
    if not pedidas:
        sk.morir(f"ninguna pantalla se llama {a.solo}. Los nombres: ./sk recorrer --lista")
    idiomas = a.idiomas.split(",")
    for i in idiomas:
        if i not in sk.IDIOMAS:
            sk.morir(f"idioma {i} desconocido. Hay: {', '.join(sk.IDIOMAS)}")
    if not sk.BINARIO.exists():
        sk.morir("falta compilar: ./sk compilar")
    for f in sk.compilar_idiomas():
        print("IDIOMA CON ERRORES:", f)
    destino = pathlib.Path(a.salida).resolve()
    antes = pathlib.Path(a.comparar_con).resolve() if a.comparar_con else None
    if antes and not any((antes / i).is_dir() for i in idiomas):
        sk.morir(f"en {sk.relativo(antes)} no hay capturas de {', '.join(idiomas)}")
    if antes == destino:
        sk.morir("la carpeta para comparar es la misma donde se guarda: usá --salida OTRA para una de las dos")
    candado = open(sk.SALIDA / "recorrer.lock", "w")
    try:
        fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sk.morir("ya hay un recorrido corriendo en esta carpeta")
    cerrar_huerfanas(sk)

    mal = False
    try:
        for vuelta in range(2 if a.comprobar else 1):
            t0 = time.time()
            donde = destino if vuelta == 0 else destino.with_name(destino.name + "-otra-vez")
            errores, avisos, vistas, textos = correr(sk, idiomas, pedidas, donde, a.sesiones, a.cortes)
            print(f"Capturas en {time.time() - t0:.0f} s" + (f", vuelta {vuelta + 1}" if a.comprobar else ""), flush=True)
            for x in avisos:
                print("  salió, pero hubo que repetir algo:", x)
            for i in idiomas:
                print(f"{i}: {len(pedidas) - len(errores[i])} de {len(pedidas)} pantallas en {sk.relativo(donde / i)}/")
                for n, e in sorted(errores[i].items()):
                    print(f"  FALTA {n}: {e}")
                    mal = True
            if a.cortes and vuelta == 0:
                for i in idiomas if not a.solo else ():
                    textos[i]["todas-las-ayudas"] = cortes.ayudas(sk, i)
                mal = cortes.informar(sk, textos, destino) or mal
            for x in sospechas(vistas, donde):
                print("  SOSPECHOSA", x)
                mal = True
    except KeyboardInterrupt:
        sk.morir("recorrido cortado; las sesiones de juego quedaron cerradas", 130)

    if a.comprobar:
        otra = destino.with_name(destino.name + "-otra-vez")
        cambiadas, comunes = comparar(idiomas, pedidas, destino, otra)
        print("Las dos vueltas coinciden, salvo en lo animado:" if not cambiadas else "LAS DOS VUELTAS NO COINCIDEN:")
        informar_cambios(sk, cambiadas, comunes, destino, otra, destino)
        mal = mal or bool(cambiadas)
        if not mal:
            shutil.rmtree(otra)         # son 100 MB, y ya se sabe que es igual
    if antes:
        cambiadas, comunes = comparar(idiomas, pedidas, antes, destino)
        print(f"Comparado con {sk.relativo(antes)}:")
        informar_cambios(sk, cambiadas, comunes, antes, destino, destino)
    hojas = laminas(idiomas, pedidas, destino, bool(a.solo))
    print("Láminas para MIRAR:", *(sk.relativo(h) for h in hojas), sep="\n  ")
    if mal:
        raise SystemExit(1)
