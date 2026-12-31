"""El mercado japonés, de 3x3. La plaza, las mesas, el gancho, el carro y el camello de la caravana son los del mercado de todos (arte/edificios/mercado.py).
Mismos lugares y misma silueta que el neutro. Lo que cambia:
  el toldo de la izquierda  es un puesto techado: postes oscuros, fondo de tablas y cal, y el techo de teja del reino con el caballete gris
  el toldo en punta         es una sombrilla enorme de papel aceitado, con sus varillas a la vista
  los toneles y cajones     son barriles de sake forrados de paja, cubas y fardos de arroz
  en la plaza               dos banderas largas del reino, atadas a su palo
Lo que no está acá sale del neutro, que se carga como N. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la japonesa: la carpeta de la etnia va primero en sys.path
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402
import taller  # noqa: E402
from fabrica import AHUMADA, BLANCO, DEL_REINO  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, terna, uvr  # noqa: E402
from partes import mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("mercado_neutro", etnia.RAIZ / "arte/edificios/mercado.py")      # con otro nombre: este archivo también se llama mercado
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
P, en = N.P, N.en

PUESTO = (-.735, .905, -13)                   # el medio y el giro
W, FD, ZE, ZR = 1.02, .56, .985, 1.370        # de poste a poste, a lo ancho y al fondo; el alero y la cumbrera
PICO, R_SOMBRILLA = P(.76, -1.0, 1.72), .70
PAPEL = (1.55, 1.42, 1.12)
_c, _s = math.cos(math.radians(PUESTO[2])), math.sin(math.radians(PUESTO[2]))


def del_puesto(x, y, z=0.0):
    return V((PUESTO[0] + x * _c - y * _s, PUESTO[1] + x * _s + y * _c, z))


# El volado que mueve el viento cuelga del borde de adelante del techo: al_viento() pregunta dónde está con esto
N.sup_a = lambda u, v: del_puesto(-W / 2 + .02 + (W - .04) * u, -FD / 2 - .055, ZE - .035)
N.PALOS = {**N.PALOS, "este": (P(1.40, -.52), P(1.42, -.51, 1.02), .026)}


@pieza
def puesto_techado(m):
    """Cuatro postes escuadrados sobre sus piedras, el fondo de tablas y cal, y el techo de teja del reino."""
    with puesto(m, PUESTO[0], PUESTO[1], 0, PUESTO[2]):
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * W / 2, sy * FD / 2
                m.roca((x, y, .010), .070, .5, 1.0)
                m.viga((x, y, .020), (x, y, ZE + .02), .054, .054, arriba=V((1, 0, 0)), reg="cepillada", bisel=.16, tono=mad(m, AHUMADA), caps=False)
            m.viga((sx * W / 2, -FD / 2 - .05, ZE - .020), (sx * W / 2, FD / 2 + .05, ZE - .020), .040, .050, reg="cepillada", bisel=.14, tono=mad(m, AHUMADA, 1.1))
        for y in (-FD / 2, FD / 2):
            m.viga((-W / 2 - .07, y, ZE - .025), (W / 2 + .07, y, ZE - .025), .046, .056, reg="cepillada", bisel=.14, tono=por(AHUMADA, 1.1))
        J.cuerpo(m, W - .05, .03, .04, ZE - .05, ("aaaa", "", "aaa", ""), cy=FD / 2, cal=BLANCO, tono=AHUMADA, tabla=por(AHUMADA, 1.5), riel=.45, poste=.030)
        with B.tejas_del_reino():
            J.dos_aguas(m, W / 2 + .095, FD / 2 + .115, ZE, ZR, DEL_REINO, sem=33.0, curva=.16, placa=.13, cabios=False, tabla=por(AHUMADA, 1.4))


def _sombrilla(c, i, n, r, baja=0.0):
    a = 2 * math.pi * i / n + .12
    return c + V((math.cos(a) * R_SOMBRILLA * r, math.sin(a) * R_SOMBRILLA * r * .92, -.40 * r ** 1.35 - baja + .05 * math.cos(a - 2.2) * r))


@pieza
def sombrilla(m):
    """Del reino, con dos anillos claros; por debajo, las varillas de caña que la abren."""
    n = 12 if malla.BAJO else 24
    tramos = ((.03, .34, "manto", 1.0), (.34, .50, "lona", 1.0), (.50, .86, "manto", 1.08), (.86, 1.0, "lona", .95))
    for i in range(n):
        for a, b, reg, k in tramos:
            q = [(i, a), (i, b), (i + 1, b), (i + 1, a)]
            t = k * (1.05 if (i // (1 if malla.BAJO else 2)) % 2 else .92)
            uv = [uvr(reg, .3 + r * .6, .04 + (j - i) * r * .18 + .02 * (i % 6)) for j, r in q]
            hacia = _sombrilla(V((0, 0, 0)), i + .5, n, .5)
            m.cara([_sombrilla(PICO, j, n, r) for j, r in q], uv, (hacia.x * .5, hacia.y * .5, 1), terna(t))
            m.cara([_sombrilla(PICO, j, n, r, .006) for j, r in q], uv, (0, 0, -1), por(PAPEL, .42) if reg == "lona" else terna(.55))
    a, b, r = N.PALOS["punta"]
    for i in range(0, n, 2):                       # las varillas y los puntales que suben por el palo
        m.viga(_sombrilla(PICO, i, n, .05, .014), _sombrilla(PICO, i, n, 1.015, .010), .012, .014, reg="cepillada", bisel=0, tono=(1.1, .85, .55))
        if not malla.BAJO:
            m.viga(V((PICO.x, PICO.y, PICO.z - .42)), _sombrilla(PICO, i, n, .52, .018), .008, .010, reg="cepillada", bisel=0, tono=(.9, .7, .45), caps=False)
    m.torno(PICO - ARRIBA * .45, [(r * .9, 0), (r * 1.4, .010), (r * 1.4, .040), (r * .9, .050)], 9, "cepillada", AHUMADA)
    m.torno(PICO - ARRIBA * .035, [(.075, 0), (.050, .040), (.030, .075)], 10, "cepillada", AHUMADA)
    m.roca((a.x, a.y, .020), .115, .55, 1.0)
    m.tubo(a + ARRIBA * .03, b, r * .95, r * .75, 9, tono=(1.25, 1.02, .68))
    m.torno(b - ARRIBA * .015, [(r * .8, 0), (r * 1.1, .015), (r * .5, .045), (.001, .065)], 8, "hierro", .9)


@pieza
def sogas(m):
    """Las del mapa que tienen de dónde salir: la del medio y las que sostienen el palo del gancho."""
    g = N.PALOS["gancho"][1] + V((-.100, -.022, .150))
    N.atar(m, "gancho", g)
    N.atar(m, "larga", _sombrilla(PICO, 18.3, 24, .99))
    N.atar(m, "gancho_atras", N.en_palo("gancho", 1.62))
    p = N.en_palo("gancho", 1.50)
    N.nudo(m, p, ARRIBA, N.PALOS["gancho"][2] * 1.02, 4)
    N.soga(m, p, del_puesto(W / 2 + .06, .06, ZR + .02), .0105, .0)


@pieza
def barril_de_sake(m, x, s, h0=0.0, r=.125, h=.225):
    """Un barril forrado de estera y atado con soga, con la marca del reino al frente."""
    c = P(x, s, h0)
    m.torno(c, [(r * .90, 0), (r * 1.02, h * .22), (r * 1.02, h * .78), (r * .92, h)], 14, "estera", 1.5)
    m.torno(c + ARRIBA * (h - .004), [(r * .92, 0), (r * .70, .006), (.001, .008)], 12, "estera", 1.25)
    for z in (.20, .80):
        m.torno(c + ARRIBA * h * z, [(r * 1.0, -.012), (r * 1.10, 0), (r * 1.0, .012)], 12, "cuerda", .95)
    n = 1 if malla.BAJO else 4
    for reg, w, a, e, t in (("lona", .80, .54, 1.045, 1.1), ("manto", .62, .40, 1.060, 1.15)):      # el parche, curvo, mirando al sur y un poco al oeste
        f = lambda i, j: (c + V((math.sin(w * (2 * i / n - 1)) * r * e, -math.cos(w * (2 * i / n - 1)) * r * e, h * (.5 + a * (.5 - j)))), uvr(reg, .3 + .12 * i / n, .2 + .1 * j), terna(t))
        m.grilla(f, n, 1, hacia=(0, -1, 0))


@pieza
def fardo(m, x, s, giro, h0=0.0, l=.30, r=.085):
    """Un fardo de arroz: estera enrollada, con sus tapas redondas y cinco ataduras."""
    d = V((math.cos(math.radians(giro)), math.sin(math.radians(giro)), 0))
    G = d.to_track_quat("Z", "Y").to_matrix()
    c = P(x, s, h0 + r * .94) - d * l / 2
    m.torno(c, [(.001, 0), (r * .92, .012), (r, .040), (r, l - .040), (r * .92, l - .012), (.001, l)], 11, "estera", m.r.uniform(1.35, 1.6), giro=G)
    for q in (.16, .5, .84) if not malla.BAJO else (.5,):
        m.torno(c + d * l * q, [(r * .98, -.010), (r * 1.09, 0), (r * .98, .010)], 9, "cuerda", .85, giro=G)


@pieza
def banderas(m):
    J.nobori(m, P(-1.385, .470), 1.12, .17, .74, d=(1, -.25, 0))
    J.nobori(m, N.PALOS["este"][0], 1.16, .17, .74, d=(1, -.35, 0))


ENTERAS = (*N.ENTERAS, "barril_de_sake", "fardo", "oni", "nobori")


def armar():
    m = Malla(1220)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    puesto_techado(m); van("puesto techado")
    sombrilla(m); van("sombrilla")
    N.palo(m, "gancho")
    N.gancho(m); van("palos")
    sogas(m); van("sogas")
    banderas(m); van("banderas")
    N.puesto_comida(m); van("comida")
    N.puesto_oficios(m); van("oficios")
    N.entre_puestos(m)
    N.tendal(m); van("entre puestos")
    N.tonel(m, 1.275, -.015, .185, .30, N.HARINA)
    with en(m, -.965, .615, -14):
        N.cajon(m, .34, .34, .27, dentro="piedras")
    van("cuba y cajón")
    barril_de_sake(m, -1.33, -.255)
    barril_de_sake(m, -1.345, .015)
    barril_de_sake(m, -1.335, -.120, .222)
    N.anfora(m, -.875, -.455, .092, .27); van("barriles")
    N.balanza(m, P(-1.0, .175), .60, .190, .088, 4, .10, tripode=True, cargas=(N.MANZANA, "pesa")); van("balanza")
    N.rollo_de_soga(m, -.25, 1.40)
    N.mazo(m, .66, 1.09)
    N.brasero(m, 1.17, -.41); van("soga, mazo y brasero")
    sueltos = {n: Malla(1223 + i) for i, n in enumerate(N.SUELTOS) if n != "camello"}
    N.carro(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    N.carga(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    q = sueltos["toneles"]
    with en(q, 0, 0, N.SUELTOS["toneles"][2]):
        N.tonel(q, -.305, -.190, .185, .29, "peces")
        fardo(q, .330, -.070, 4)
        fardo(q, .335, .115, -3)
        fardo(q, .330, .022, 2, .150)
        N.tonel(q, -.040, .175, .180, .28, "agua")
    print("  " + ", ".join([*cuenta, *(f"{n} {q.tris}" for n, q in sueltos.items())]), flush=True)
    for q in (m, *sueltos.values()):
        O.cerrar(q, N.SEM, .012)
    N.plaza.revisar(m, N.plaza.DEL_MERCADO)
    N.revisar_variantes(m, {"camello": N.camello_echado.Bulto("lejos" if malla.BAJO else "juego", N.SUELTOS["camello"][2]), **sueltos})
    B.revisar_huella({"mercado": m})
    return {"mercado": m, **sueltos}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mercado_obra.py", juntas=[n for n in ENTERAS if n not in N.ENTERAS], partes={"puesto_techado": (.230, .590), "banderas": (.830, .855)}, es={"sombrilla": "toldo_punta"})
    Q = obra.comun      # de los palos del común queda el del gancho; el de la sombrilla es parte de ella, y se tumban juntos, con la punta de hierro (suelta, se quedaba en el aire). Los demás no están: al pedirlos volteaba el que tuviera más cerca
    esta = lambda g, *pies: [e for e in g if e[1] != "voltea" or tuple(e[2]["donde"]) in pies]
    obra.GUIONES = [[(t, q, {**d, "parte": "toldo_punta", "con": (*Q.PUESTO, "toldo_punta")} if q == "voltea" and tuple(d["donde"]) == Q.PUNTA else d) for t, q, d in esta(g, Q.PUNTA, Q.GANCHO)] for g in obra.GUIONES]
    obra.BAJA = (obra.BAJA[0], esta(obra.BAJA[1], Q.GANCHO))
    taller.sacar("japonesa_mercado", armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], N, B, J, O, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia7.tscn")
