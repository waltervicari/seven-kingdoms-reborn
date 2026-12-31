"""El mercado egipcio, de 3x3, a la orilla del Nilo. La plaza, las mesas, el gancho, el carro y el camello son los del mercado de todos (arte/edificios/mercado.py).

Mismos lugares y misma silueta que el neutro. Lo que cambia:
  el toldo de la izquierda  tendido y parejo, sobre seis columnas de papiro y un marco de vigas pintadas
  el toldo de la derecha    abovedado, como los camarotes de los barcos, sobre palos blancos de punta dorada
  los toneles               son vasijas pintadas y canastos de dátiles
  en la plaza               una palmera, y esteras en el suelo
Semillas 8820 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as K  # noqa: E402
import sede as Q  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from compartido import ARENA, cerca, puesto  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402

N = C.neutro("mercado")
P, en = N.P, N.en
PAB = (-.735, .885, 13)                       # el pabellón: el medio y el giro
W, FD, ZF, ZB = 1.08, .72, 1.08, 1.30          # ancho y fondo entre columnas; lo alto adelante y atrás
_c, _s = math.cos(math.radians(-PAB[2])), math.sin(math.radians(-PAB[2]))


def del_pabellon(x, y, z=0.0):
    return V((PAB[0] + x * _c - y * _s, PAB[1] + x * _s + y * _c, z))


N.ESTACAS["norte"] = P(1.54, -1.535)                # con esta soga, más echada, la estaca salía de la huella
# El volado que mueve el viento cuelga de la viga de adelante: al_viento() pregunta dónde está con esto
N.sup_a = lambda u, v: del_pabellon(-W / 2 - .02 + (W + .04) * u, -FD / 2 - .075, ZF - .040)


@pieza
def pabellon(m):
    """Seis columnas de papiro, su marco de vigas con gola adelante, y la tela del reino con dos franjas de lino, tirante de atrás para adelante."""
    with puesto(m, *PAB[:2], 0, -PAB[2]):
        for y, z in ((-FD / 2, ZF), (FD / 2, ZB)):
            for x in (-W / 2 + .03, 0, W / 2 - .03):
                m.bloque((x, y, .010), (.150, .150, .045), "roca", .010, tono=por(ARENA, .98), sin=("z-",), jit=.003)
                K.columna(m, (x, y, .030), z - .075, .038)
            m.bloque((0, y, z - .018), (W + .14, .095, .056), "yeso", .006, tono=por(K.BLANCO, 1.0))
        for x in (-W / 2 + .03, W / 2 - .03):
            m.viga((x, -FD / 2, ZF - .010), (x, FD / 2, ZB - .010), .050, .050, reg="yeso", tono=por(K.BLANCO, .95), bisel=.15)
        a, b = (-W / 2 - .07, -FD / 2 - .0475), (W / 2 + .07, -FD / 2 - .0475)
        C.friso(m, a, b, ZF - .044, .003, .052)
        x, y0, y1 = W / 2 + .085, -FD / 2 - .085, FD / 2 + .070
        C.toldo(m, (-x, y0, ZF + .050), (x, y0, ZF + .050), (-x, y1, ZB + .050), (x, y1, ZB + .050),
                ((0, .16, "manto"), (.16, .30, "lona"), (.30, .70, "manto"), (.70, .84, "lona"), (.84, 1, "manto")), flecha=.022, fleco=0, nu=16)


ARCO = (.835, .92, -10)                       # el toldo abovedado: el medio y el giro
AX, AY, ZA, ZC = .60, .50, 1.10, 1.70         # medio ancho, medio fondo, de dónde arranca y hasta dónde llega


def boveda(s, t, e=0.0):
    """s de -1 a 1, de un lado al otro, por el arco; t de 0, adelante, a 1, atrás."""
    a = math.pi / 2 * (1 - s)
    return V((math.cos(a) * (AX + e), -AY + 2 * AY * t, ZA + math.sin(a) * (ZC - ZA + e) - .022 * math.sin(math.pi * t) * math.sin(a)))


@pieza
def toldo_abovedado(m):
    """La tela del reino, a franjas, sobre cuatro arcos de caña."""
    with puesto(m, *ARCO[:2], 0, ARCO[2]):
        n, sem = cerca(18, 8), m.r.uniform(0, 40)
        largo = 2.95 * .60
        for t0, t1, reg in ((0, .14, "manto"), (.14, .27, "lona"), (.27, .73, "manto"), (.73, .86, "lona"), (.86, 1, "manto")):
            k, u, v = max(1, round((t1 - t0) * cerca(8, 4))), m.r.uniform(.02, .5), m.r.uniform(.02, .10)
            u = .02 if reg == "lona" else u
            esc = min(1, (REG[reg][2] / PX - .06) / largo)
            for sg, e, som in ((1, 0, 1.0), (-1, -.007, .55)):
                m.grilla(lambda i, j: (boveda(-1 + 2 * i / n, t0 + (t1 - t0) * j / k, e), uvr(reg, u * esc + largo * esc * i / n, v + 2 * AY * (t1 - t0) * j / k), por(terna(1.08 if reg == "manto" else 1.04), som * (1 + .10 * ruido((i * .5, j + t0 * 9, sem), 1, 4)))),
                         n, k, hacia=lambda q, sg=sg: V((q[0], 0, q[2] - ZA + .1)) * sg)
        for t in (.005, .335, .665, .995):
            for i in range(n):
                m.tubo(boveda(-1 + 2 * i / n, t, .010 if t in (.005, .995) else -.022), boveda(-1 + 2 * (i + 1) / n, t, .010 if t in (.005, .995) else -.022), .013, n=5, tono=K.PALO, caps=(False, False))
        for s in (-1, 1):
            m.tubo((s * AX, -AY - .05, ZA), (s * AX, AY + .05, ZA), .017, n=7, reg="yeso", tono=K.BLANCO)
            for y in (-AY + .03, AY - .03):
                C.palo(m, (s * (AX + .02), y, -.03), (s * AX, y, ZA + .05), .022, True, 1)
        # el fondo, de esteras; y del arco de adelante, el sol
        q = [boveda(-1 + 2 * i / 8, .97, -.03) for i in range(9)]
        for sg in (1, -1):
            m.cara(q, [uvr("estera", .5 + p.x * .75, .60 - (p.z - ZA) * .9) for p in q], (0, sg, 0), (1.05, .98, .86) if sg > 0 else (.80, .74, .64))
        Q.disco(m, (0, -AY - .015, ZC - .022), .062, (0, -1, 0), Q.SOL, .018)


@pieza
def asta(m):
    """El palo del banderín, detrás del arco."""
    a, b, _ = N.PALOS["punta"]
    C.palo(m, V((a.x, a.y, -.04)), b, .026, True, 2)


@pieza
def sogas(m):
    """Las del mapa: la del medio, la larga de la derecha y la corta del este; y la que tira del pabellón."""
    g = N.PALOS["gancho"][1] + V((-.100, -.022, .150))
    r = lambda x, y, z: V((ARCO[0], ARCO[1], 0)) + O.en(0, 0, ARCO[2]) @ V((x, y, z))
    N.atar(m, "gancho", g)
    N.atar(m, "larga", r(*boveda(.10, 0, .02)))
    N.atar(m, "este", r(AX, -AY + .03, ZA - .05))
    N.atar(m, "norte", r(AX, AY - .03, ZA - .03))
    N.atar(m, "gancho_atras", N.en_palo("gancho", 1.62))
    for h, a in ((1.60, del_pabellon(W / 2 + .03, FD / 2, ZB + .02)), (1.30, r(-AX, AY - .03, ZA))):
        p = N.en_palo("gancho", h)
        N.nudo(m, p, N.PALOS["gancho"][1] - N.PALOS["gancho"][0], N.PALOS["gancho"][2] * 1.02, 4)
        N.soga(m, p, a, .0105, .0)


@pieza
def vasija_grande(m, x, s, h, dentro=None, reg="alfar", tono=(1.08, 1.04, .98)):
    K.vasija(m, P(x, s), h, reg, tono)
    if dentro:
        N.monton(m, P(x, s, h * .985), h * .215, .028, "granos", dentro)


@pieza
def canasto(m, x, s, r, lleno="datiles"):
    c = P(x, s)
    K.canasto(m, c, r, lleno)
    N.monton(m, c + ARRIBA * r * .86, r * .90, r * .42, "granos", N.DATIL)


ENTERAS = (*N.ENTERAS, "columna", "vasija", "vasija_grande", "canasto", "tapete", "palmera")


def armar():
    m = Malla(8820)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    pabellon(m); van("pabellón")
    toldo_abovedado(m); van("toldo abovedado")
    N.palo(m, "gancho")
    N.gancho(m)
    asta(m); van("palos")
    sogas(m); van("sogas")
    N.puesto_comida(m); van("comida")
    N.puesto_oficios(m); van("oficios")
    N.entre_puestos(m)
    N.tendal(m); van("entre puestos")
    vasija_grande(m, 1.275, -.015, .44, N.HARINA)
    canasto(m, -1.33, .425, .150)
    with en(m, -.965, .615, -14):
        N.cajon(m, .34, .34, .27, dentro="piedras")
    van("vasija, canasto y cajón")
    K.tapete(m, *P(-1.265, -.10, .004), .52, .30, math.radians(62))
    vasija_grande(m, -1.275, -.255, .46)
    vasija_grande(m, -1.33, .070, .38, None, "yeso", K.TERRACOTA)
    vasija_grande(m, -.875, -.455, .24); van("vasijas")
    N.balanza(m, P(-1.0, .175), .60, .190, .088, 4, .10, tripode=True, cargas=(N.MANZANA, "pesa")); van("balanza")
    N.rollo_de_soga(m, -.25, 1.40)
    N.mazo(m, .66, 1.09)
    N.brasero(m, 1.17, -.41)
    C.palmera(m, (-1.38, 1.38), 1.66, 20, .31); van("soga, mazo, brasero y palmera")
    sueltos = {n: Malla(8823 + i) for i, n in enumerate(N.SUELTOS) if n != "camello"}
    N.carro(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    N.carga(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    q = sueltos["toneles"]
    with en(q, 0, 0, N.SUELTOS["toneles"][2]):
        vasija_grande(q, -.305, -.190, .44, N.ACEITUNA)
        canasto(q, .340, .025, .165)
        vasija_grande(q, -.040, .175, .40, None, "yeso", K.TERRACOTA)
        K.vasija(q, P(.17, .24), .20)
    print("  " + ", ".join([*cuenta, *(f"{n} {q.tris}" for n, q in sueltos.items())]), flush=True)
    for q in (m, *sueltos.values()):
        O.cerrar(q, N.SEM, .012)
    N.plaza.revisar(m, N.plaza.DEL_MERCADO)
    N.revisar_variantes(m, {"camello": N.camello_echado.Bulto("lejos" if malla.BAJO else "juego", N.SUELTOS["camello"][2]), **sueltos})
    return {"mercado": m, **sueltos}


if __name__ == "__main__":
    from armado.variante import Variante

    def turnos(ed, los_de_todos=None):
        """El pabellón, de abajo para arriba: columnas, marco y al final la tela. Antes el marco llegaba antes que sus columnas."""
        suyas = [p for p in ed.piezas if p.parte and p.parte[0] == "pabellon"]
        tela = lambda p: p.junta and str(p.junta).startswith("toldo")          # las columnas también son de una pieza: van con los palos
        palos = sorted((p for p in suyas if not tela(p)), key=lambda p: (round(p.lo.z / .1), p.c.x))
        for i, p in enumerate(palos):
            p.turno = .180 + .270 * i / len(palos)
        for p in suyas:
            if tela(p):
                p.turno = .500
        ed.apoyar()
    obra = Variante(etnia.RAIZ / "arte/edificios/mercado_obra.py", juntas=(*ENTERAS, "toldo"), partes={"pabellon": (.180, .520), "toldo_abovedado": (.400, .620)}, es={"asta": "palo"}, SIN_REVES=("toldo_abovedado",))
    obra.turnos = turnos          # la obra común del mercado no tiene los suyos
    obra.PRENDIDOS = {**obra.PRENDIDOS, "volado": (tuple(N.sup_a(.5, 0)), True)}
    taller.sacar("egipcia_mercado", armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], C, K, Q, O, N, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia8.tscn")
