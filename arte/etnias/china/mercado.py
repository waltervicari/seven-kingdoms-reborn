"""El mercado chino, de 3x3. La plaza, las mesas, el gancho, el carro y el camello de la caravana son los del mercado de todos (arte/edificios/mercado.py).
Mismos lugares y misma silueta que el neutro. Lo que cambia:
  el toldo de la izquierda  es un puesto techado: columnas rojas, pared de cal, y el techo de teja vidriada del reino con sus cuernos claros
  el toldo en punta         lo levanta una columna laqueada con una perla, y del borde cuelgan faroles de papel
  los toneles y cajones     son tinajas vidriadas, porcelana y canastos
  en la plaza               un león de piedra con el paño del reino, y el estante de la porcelana
Lo que no está acá sale del neutro, que se carga como N. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la china: la carpeta de la etnia va primero en sys.path
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CAL, OSCURA, PIEDRA, ROJA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("mercado_neutro", etnia.RAIZ / "arte/edificios/mercado.py")      # con otro nombre: este archivo también se llama mercado
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
P, en = N.P, N.en

PUESTO = (-.735, .905, -13)                   # el medio y el giro
W, FD, ZE, ZR = 1.02, .56, .985, 1.390        # de columna a columna, a lo ancho y al fondo; el alero y la cumbrera
CELADON, PORCELANA, AZUL, MIEL = (.40, .64, .52), (.98, 1.02, 1.04), (.15, .26, .56), (.40, .19, .09)      # los vidriados
_c, _s = math.cos(math.radians(PUESTO[2])), math.sin(math.radians(PUESTO[2]))


def del_puesto(x, y, z=0.0):
    return V((PUESTO[0] + x * _c - y * _s, PUESTO[1] + x * _s + y * _c, z))


# El volado que mueve el viento cuelga del borde de adelante del techo: al_viento() pregunta dónde está con esto
N.sup_a = lambda u, v: del_puesto(-W / 2 + .02 + (W - .04) * u, -FD / 2 - .055, ZE - .035)


@pieza
def puesto_techado(m):
    """Cuatro columnas rojas sobre sus basas, la pared de cal al fondo y el techo de teja del reino."""
    with puesto(m, PUESTO[0], PUESTO[1], 0, PUESTO[2]):
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * W / 2, sy * FD / 2
                m.torno((x, y, -.01), [(.062, 0), (.066, .022), (.046, .050)], 9, "losa", PIEDRA)
                m.tubo((x, y, .035), (x, y, ZE + .02), .031, .028, 8, reg="laca", tono=mad(m, ROJA, 1.12), caps=(False, False))
            m.viga((sx * W / 2, -FD / 2 - .05, ZE - .020), (sx * W / 2, FD / 2 + .05, ZE - .020), .040, .050, reg="laca", bisel=.14, tono=mad(m, OSCURA))
        for y in (-FD / 2, FD / 2):
            m.viga((-W / 2 - .07, y, ZE - .025), (W / 2 + .07, y, ZE - .025), .044, .056, reg="laca", bisel=.14, tono=B.NEGRA)
        S.cuerpo(m, W - .05, .03, .04, ZE - .05, ("cvvc", "-", "cccc", "-"), cy=FD / 2, r=.016, base=False, cal=CAL)
        desde = len(m.P)
        S.dos_aguas(m, W / 2 + .085, FD / 2 + .105, ZE, ZR, B.VIDRIADA, sem=33.0, curva=.24, sube=.050, punta=.055, h=.150)
        B.de_teja_del_reino(m, desde)


@pieza
def columna_del_toldo(m):
    """Lo que levanta la punta: una columna laqueada con dos aros dorados y una perla arriba."""
    a, b, r = N.PALOS["punta"]
    m.torno((a.x, a.y, -.01), [(.085, 0), (.090, .030), (.056, .065)], 10, "losa", PIEDRA)
    m.tubo(a + ARRIBA * .04, b, r * 1.05, r * .85, 9, reg="laca", tono=por(ROJA, 1.12))
    for z in (.34, 1.02):
        m.torno(a.lerp(b, z / b.z), [(r * 1.1, 0), (r * 1.35, .008), (r * 1.35, .030), (r * 1.05, .038)], 9, "oro", .9)
    S.bola(m, b - ARRIBA * .02, .030)


@pieza
def farolito(m, p, r=.052):
    """Un farol de papel, redondo, con sus tapas negras y la borla."""
    p = V(p)
    m.tubo(p, p - ARRIBA * .05, .004, n=4, reg="cuerda", tono=.8, caps=(False, False))
    c = p - ARRIBA * (.05 + r * 1.9)
    m.torno(c, [(r * .45, 0), (r * .85, r * .35), (r, r * .95), (r * .85, r * 1.55), (r * .45, r * 1.9)], 9, "manto", 1.25)
    for z in (-.008, r * 1.9 - .006):
        m.torno(c + ARRIBA * z, [(r * .30, 0), (r * .52, .004), (r * .52, .014), (r * .20, .016)], 7, "laca", B.NEGRA)
    m.torno(c - ARRIBA * .060, [(.001, 0), (.011, .006), (.008, .050)], 5, "manto", 1.1)


@pieza
def faroles(m):
    """Cuelgan de las puntas del toldo y de la viga del puesto."""
    for q in ("s", "o", "e"):
        c = N.PUNTAS_B[q]
        farolito(m, c.lerp(N.PICO, .06) - ARRIBA * .02)
    for s in (-1, 1):
        farolito(m, del_puesto(s * (W / 2 + .055), -FD / 2, ZE - .055), .046)


@pieza
def sogas(m):
    """Las del mapa: la del medio, la larga de la derecha y la corta del este; y las que sostienen el toldo en punta."""
    g = N.PALOS["gancho"][1] + V((-.100, -.022, .150))
    N.atar(m, "gancho", g)
    N.atar(m, "larga", N.PUNTAS_B["s"] + V((0, .014, .002)))
    N.atar(m, "este", N.en_palo("este", .96))
    N.atar(m, "norte", N.PUNTAS_B["ne"])
    N.atar(m, "gancho_atras", N.en_palo("gancho", 1.62))
    for cual, h, a in (("gancho", 1.55, del_puesto(W / 2 + .06, .06, ZR + .02)), ("este", .95, N.PUNTAS_B["e"]), ("gancho", 1.30, N.PUNTAS_B["no"])):
        p = N.en_palo(cual, h)
        N.nudo(m, p, N.PALOS[cual][1] - N.PALOS[cual][0], N.PALOS[cual][2] * 1.02, 4)
        N.soga(m, p, a, .0105, .0)
    N.soga(m, g.lerp(N.ESTACAS["gancho"] + ARRIBA * .105, .43), N.PUNTAS_B["o"], .0105, .0)


@pieza
def tinajon(m, x, s, r, h, tono, dentro=None):
    """La tinaja grande vidriada: abierta y llena, o con su tapa y su paño atado."""
    r, h = r * .88, h * .84
    S.tinaja(m, P(x, s), r, h, tono, boca=.72)
    if dentro:
        N.monton(m, P(x, s, h * .97), r * .66, .035, "granos", dentro)
    else:
        m.torno(P(x, s, h - .015), [(r * .80, -.02), (r * .82, .014), (r * .50, .036), (.001, .042)], 10, "lienzo", (1.10, .92, .66))
        m.torno(P(x, s, h - .030), [(r * .80, 0), (r * .85, .010), (r * .80, .020)], 9, "cuerda", .8)


@pieza
def estante(m, x, s, giro):
    """La porcelana, en un escalón de dos tablas."""
    with en(m, x, s, giro):
        for y, z in ((.075, .150), (-.055, .070)):
            m.viga((-.27, y, z), (.27, y, z), .125, .022, reg="tabla", tono=(1.2, .95, .72))
            for q in (-.21, .21):
                m.viga((q, y, 0), (q, y, z), .100, .026, arriba=V((0, 1, 0)), reg="laca", bisel=0, tono=OSCURA, caps=False)
        for i in range(5):
            S.tinaja(m, (-.21 + .105 * i, .075, .161), .040, (.115, .090, .130, .085, .110)[i], (PORCELANA, AZUL, CELADON, PORCELANA, AZUL)[i])
        for i in range(4):
            N.cuenco(m, V((-.18 + .12 * i, -.055, .081)), .044, .036, (N.DATIL, None, N.AZAFRAN, None)[i]) if (i % 2 == 0) else S.tinaja(m, (-.18 + .12 * i, -.055, .081), .036, .070, (CELADON, PORCELANA)[i // 2])


ENTERAS = (*N.ENTERAS, "farolito", "tinajon", "estante", "leon", "bola", "cola_de_buho")


def armar():
    m = Malla(1220)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    puesto_techado(m); van("puesto techado")
    N.toldo_punta(m)
    N.ribete_punta(m)
    N.collar(m); van("punta")
    for cual in ("gancho", "este"):
        N.palo(m, cual)
    N.gancho(m)
    columna_del_toldo(m); van("palos")
    faroles(m); van("faroles")
    sogas(m); van("sogas")
    N.puesto_comida(m); van("comida")
    N.puesto_oficios(m); van("oficios")
    N.entre_puestos(m)
    N.tendal(m); van("entre puestos")
    tinajon(m, 1.275, -.015, .175, .37, MIEL, N.HARINA)
    S.leon(m, -1.33, .42, 1, .10, 1.55); van("tinaja y león")
    estante(m, -.965, .600, -14)
    N.alfombra_suelo(m, -1.265, -.10, .56, .27, -62)
    tinajon(m, -1.275, -.255, .110, .40, CELADON)
    tinajon(m, -1.33, .070, .100, .34, MIEL)
    S.tinaja(m, P(-.875, -.455), .085, .26, PORCELANA); van("estante y tinajas")
    N.balanza(m, P(-1.0, .175), .60, .190, .088, 4, .10, tripode=True, cargas=(N.MANZANA, "pesa")); van("balanza")
    N.rollo_de_soga(m, -.25, 1.40)
    N.mazo(m, .66, 1.09)
    N.brasero(m, 1.17, -.41); van("soga, mazo y brasero")
    sueltos = {n: Malla(1223 + i) for i, n in enumerate(N.SUELTOS) if n != "camello"}
    N.carro(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    N.carga(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    q = sueltos["toneles"]
    with en(q, 0, 0, N.SUELTOS["toneles"][2]):
        tinajon(q, -.305, -.190, .170, .36, MIEL, N.ACEITUNA)
        tinajon(q, .340, .025, .160, .33, CELADON, N.TRIGO)
        tinajon(q, -.040, .175, .170, .35, AZUL)
        S.canasto(q, P(-.010, -.215), .095, .110, 1.25, (1.1, 1.1, 1.0))
    print("  " + ", ".join([*cuenta, *(f"{n} {q.tris}" for n, q in sueltos.items())]), flush=True)
    for q in (m, *sueltos.values()):
        O.cerrar(q, N.SEM, .012)
    N.plaza.revisar(m, N.plaza.DEL_MERCADO)
    N.revisar_variantes(m, {"camello": N.camello_echado.Bulto("lejos" if malla.BAJO else "juego", N.SUELTOS["camello"][2]), **sueltos})
    B.revisar_huella({"mercado": m})
    return {"mercado": m, **sueltos}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mercado_obra.py", juntas=[n for n in ENTERAS if n not in N.ENTERAS], partes={"puesto_techado": (.230, .590), "faroles": (.800, .830)}, es={"columna_del_toldo": "palo"})
    Q = obra.comun      # acá la vela es un puesto de columnas, que cae solo: los dos palos de ella no están, y al pedirlos volteaba el que tuviera más cerca
    esta = lambda g, *pies: [e for e in g if e[1] != "voltea" or tuple(e[2]["donde"]) in pies]
    obra.GUIONES = [esta(g, Q.PUNTA, Q.GANCHO, Q.ESTE) for g in obra.GUIONES]
    obra.BAJA = (obra.BAJA[0], esta(obra.BAJA[1], Q.GANCHO, Q.ESTE))
    taller.sacar("china_mercado", armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], N, B, S, O, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia6.tscn")
