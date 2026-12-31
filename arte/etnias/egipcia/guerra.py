"""La fábrica de guerra egipcia, de 3x3: un arsenal con cuatro hornos redondos. Los hornos de hierro, el portón y lo de afuera son los de todos (arte/edificios/guerra.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  las torres     de los hornos: papiros gigantes, con el tallo a rayas, las ataduras del reino y el capullo cerrado, de punta dorada
  el cuerpo      tres casas en talud, una arriba de la otra, cada una con su gola y su azotea; en la del medio, columnas de papiro entre las telas del reino
  los cuernos    los de vaca de Isis, del color del reino, con el sol de oro en el medio
  el porche      un pilono de arenisca, con el sol en el dintel
  en los muros   los escudos de punta redonda que salen del taller
Semillas 8840 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as K  # noqa: E402
import sede as Q  # noqa: E402
import taller  # noqa: E402
from compartido import ARENA, CRUDO, cerca, puesto  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

N = C.neutro("guerra")
AN, V0, V1, AN2, W0, W1 = N.AN, N.V0, N.V1, N.AN2, N.W0, N.W1
CU, CA, C0, C1, PU, PA, P0 = N.CU, N.CA, N.C0, N.C1, N.PU, N.PA, N.P0
Z1, Z2, Z3 = .93, 1.62, 2.20                  # hasta dónde llegan las paredes de cada casa; arriba va la gola


# ---------- las torres ----------
@N.en_la_torre
def polleras(m, r, h):
    """El faldón de adobe que tapa el horno, las hojas del pie y el tallo del papiro, a rayas."""
    z0, z1, z2, _ = N.alturas(h)
    m.torno(V((0, 0, z0 - .035)), [(r * 1.10, 0), (r * 1.26, .004), (r * 1.26, .035), (r * 1.18, .045)], 18, "yeso", K.BLANCO)
    C.banda_redonda(m, r * 1.20, z0 + .005, r * .86, z1 + .035, "adobe", tono=por(CRUDO, 1.06), k=cerca(2, 1))
    ra, zb = r * .80, z1 + .035
    m.torno(V((0, 0, zb - .010)), [(r * .84, 0), (r * .92, .006), (r * .92, .026), (ra, .034)], 18, "yeso", K.BLANCO)
    C.banda_redonda(m, ra, zb + .015, ra * .88, z2 + .01, "papiro", .20, .20 + min(.42, z2 - zb), (1.12, 1.08, 1.02), veces=.96)
    k = 8
    for i in range(k):                              # las hojas que envuelven el pie del tallo
        a, w, al = 2 * math.pi * i / k, math.pi / k * .92, (z2 - zb) * .42
        p = lambda b, z, e=.010: N.rueda(a + b, ra * (1 - .12 * (z - zb) / (z2 - zb)) + e, z)
        m.cara([p(-w, zb + .02), p(w, zb + .02), p(w * .7, zb + al * .55), p(0, zb + al), p(-w * .7, zb + al * .55)], [uvr("yeso", .2 + e, .1 + f) for e, f in ((0, .1), (.1, .1), (.09, .05), (.05, 0), (.01, .05))], N.rueda(a), por(Q.TINTA["verde" if i % 2 else "azul"], 1.35))


@N.en_la_torre
def anillo(m, r, h):
    """Las ataduras del tallo: una faja ancha del reino entre filetes blancos y azules, y la ventana, del lado de la cámara."""
    _, _, z0, z1 = N.alturas(h)
    cu = r * .70
    C.banda_redonda(m, cu, z0, cu * .97, z1 + .02, "manto", tono=1.0)
    for z, reg, t, s in ((z0 - .006, "yeso", K.BLANCO, .016), (z0 + .022, "yeso", Q.TINTA["azul"], .012), (z1 - .050, "yeso", Q.TINTA["azul"], .012), (z1 - .024, "yeso", K.BLANCO, .016)):
        m.torno(V((0, 0, z)), [(cu - .008, 0), (cu + s, .003), (cu + s, .021), (cu - .008, .024)], 16, reg, t)
    a = N.AL_SUR + .30
    d, n, al, w = N.rueda(a + math.pi / 2), N.rueda(a), (z1 - z0) * .40, cu * .40
    c = n * (cu + .006) + ARRIBA * ((z0 + z1) / 2)
    m.cara([c + d * (sx * w / 2) + ARRIBA * (sz * al / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, n)
    for s in (-1, 1):
        m.bloque(c + d * (s * w * .60), (.026, .028, al * 1.1), "yeso", 0, a + math.pi / 2, tono=K.BLANCO, sin=("y+",))
        m.bloque(c + ARRIBA * (s * al * .57), (w * 1.6, .032, .026), "yeso", 0, a + math.pi / 2, tono=K.BLANCO, sin=("y+",))


@N.en_la_torre
def cucurucho(m, r, h):
    """El capullo cerrado: los sépalos verdes, los pétalos claros, y la punta de oro."""
    z = N.alturas(h)[3]
    H = h - z
    perfil = [(.70, 0), (.88, .09), (.94, .20), (.90, .36), (.75, .54), (.53, .71), (.30, .86), (.10, .97)]
    m.torno(V((0, 0, z)), [(r * a, H * b) for a, b in (perfil[::2] + perfil[-1:] if malla.BAJO else perfil)], 18, "yeso", (1.16, .98, .70))

    def en(q):
        for (a0, b0), (a1, b1) in zip(perfil, perfil[1:]):
            if q <= b1:
                return a0 + (a1 - a0) * (q - b0) / (b1 - b0)
        return perfil[-1][0]
    k = 8
    for capa, (tope, tinta, ancho, e) in enumerate(((.92, "azul", .62, .007), (.80, "verde", .84, .014))):
        for i in range(k):
            a, nv = 2 * math.pi * (i + .5 * capa) / k, cerca(6, 3)
            t = por(Q.TINTA[tinta], 1.05 * m.r.uniform(.92, 1.08))
            ancho_en = lambda q: math.pi / k * ancho * (1.01 - (q / tope) ** 2.2)
            m.grilla(lambda x, j: (N.rueda(a + (x - 1) * ancho_en(tope * j / nv), r * en(tope * j / nv) + e, z + H * tope * j / nv), uvr("yeso", .2 + .05 * x, .28 - .26 * j / nv), por(t, .85 + .35 * j / nv)), 2, nv, hacia=lambda p: V((p[0], p[1], .02)))
    m.torno(V((0, 0, z)), [(r * .10, H * .95), (r * .20, H * .965), (r * .16, H * 1.0), (.002, H * 1.0 + .085)], 10, "bronce", C.ORO)


# ---------- el cuerpo ----------
@N.en_el_cuerpo
def nave(m):
    """La planta baja: adobe en talud, con su gola. Al frente, los escudos que salen del taller."""
    w, d = 2 * AN + .06, V1 - V0 + .06
    C.cuerpo(m, w, d, 0, Z1, por(CRUDO, 1.02), norte=[("v", .35, .5, .11, .16), ("v", .75, .5, .11, .16)], cy=(V0 + V1) / 2, zocalo=.14, banda="ocre", reg="adobe", talud=.026)
    for x in (.215, .400):
        F.escudo_chico(m, (x, V0 + .010, .49), (0, -1, .05), .27, .150)
    F.escudo_chico(m, (AN + .012, -.06, .50), (1, 0, .05), .30, .165)


@N.en_el_cuerpo
def piso_alto(m):
    """La casa del medio, encalada, con la guarda de lotos."""
    w, d = 2 * AN2, W1 - W0
    reja = lambda x: ("r", x, .18, .20, .22)
    C.cuerpo(m, w, d, Z1 + .036, Z2, K.CAL, (), [reja(.16)], [reja(.22), reja(.58)], [reja(.16)], cy=(W0 + W1) / 2, zocalo=0, banda="friso", talud=.022)


@N.en_el_cuerpo
def ventana_larga(m):
    """La galería del piso alto: las telas del reino, entre columnas de papiro."""
    a, b, z0, z1, y = -.42, .30, Z1 + .040, 1.440, W0 - .004
    m.cara([V((x, y + .003, z)) for x, z in ((a, z0), (b, z0), (b, z1), (a, z1))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0))
    for i in range(3):
        c = a + (b - a) * (i + .5) / 3
        O.colgadura(m, (c, y - .010, z1 - .008), (1, 0, 0), .175, (z1 - z0) * .84, n=V((0, -1, 0)), reg="manto", sale=.0, onda=.008, rota=.0, tono=1.0, vara=False, dorso=False)
    for i in range(4):
        K.columna(m, (a + (b - a) * i / 3, y - .046, z0), z1 - z0, .024)
    m.bloque(((a + b) / 2, y - .030, z1 + .020), (b - a + .12, .100, .044), "yeso", .007, tono=K.BLANCO)


@N.en_el_cuerpo
def azoteas(m):
    """Lo que hay arriba de las casas: esteras, vasijas, y ruedas de carro al sol."""
    z = Z1 + .040
    K.tapete(m, -.33, -.26, z, .30, .16, .06)
    K.vasija(m, (.44, -.22, z), .13)
    N.rueda_maciza(m, V((.27, -.225, z + .035)), V((.05, .04, 1)), .105, .034)
    K.vasija(m, (-.40, .30, Z2 + .040), .14, "yeso", K.TERRACOTA)
    K.vasija(m, (-.30, .35, Z2 + .040), .11)


@N.en_el_cuerpo
def casita_este(m):
    """El tomavientos del costado este, que baja aire a los hornos."""
    m.bloque((AN2 + .075, .17, 1.07), (.20, .25, .20), "yeso", .010, tono=por(K.CAL, .96))
    with puesto(m, AN2 + .075, .17, 1.165, 90):
        K.tomavientos(m, 0, 0, 0, .22, .20, .24)


@N.en_el_cuerpo
def casilla(m):
    """La capilla de arriba, con la faja del reino y su gola: de ahí salen los cuernos."""
    vm, w, d = (C0 + C1) / 2, 2 * CA + .06, C1 - C0 + .02
    C.cuerpo(m, w, d, Z2 + .036, Z3, K.CAL, [("h", w / 2 - .055, 0, .11, .26)], cx=CU, cy=vm, zocalo=0, banda="manto", talud=.022)
    for s in (-1, 1):
        m.bloque((CU + s * .072, C0 - .012, Z2 + .165), (.034, .036, .27), "yeso", .005, tono=(1.10, .56, .40), sin=("z-",))
    m.bloque((CU, C0 - .010, Z2 + .312), (.20, .044, .034), "yeso", .005, tono=K.BLANCO)


@N.en_el_cuerpo
def cuernos(m):
    """La corona de Isis: dos cuernos de vaca del reino, que se abren desde los costados de la capilla, y el sol de oro."""
    y = (C0 + C1) / 2
    for s in (-1, 1):
        o = V((CU + s * (CA + .01), y, Z3 + .02))
        q = [(.0, .0), (.10, .035), (.19, .11), (.245, .22), (.250, .34), (.215, .46), (.150, .575), (.100, .650)]
        q = [o + V((s * a, 0, b)) for a, b in q]
        N.rama(m, q, [.070, .070, .066, .060, .050, .038, .022, .005], 1.0, "viga", .98, 9, .02)
        m.torno(o + V((s * .010, 0, 0)), [(.074, -.022), (.088, -.012), (.088, .012), (.074, .022)], 10, "bronce", C.ORO, giro=V((1, 0, 0)).to_track_quat("Z", "Y").to_matrix())
    m.bloque((CU, y, Z3 + .165), (.10, .10, .080), "yeso", .008, tono=K.BLANCO, sin=("z-",))
    Q.disco(m, (CU, y, Z3 + .365), .175, (0, -1, 0), Q.SOL, .045)


# ---------- el porche ----------
@N.en_el_cuerpo
def porche(m):
    """El pilono: dos macizos de arenisca y el dintel con el sol; atrás, el paso techado hasta la casa."""
    z = .72
    C.cuerpo(m, 2 * PA + .12, V0 - P0 + .02, 0, z, por(CRUDO, 1.0), cx=PU, cy=(V0 + P0) / 2 + .06, zocalo=0, banda=None, reg="adobe", talud=.020, lados="eo", corona="barro")
    for s in (-1, 1):
        C.macizo(m, PU + s * (PA + .055), P0 + .020, .225, .235, 1.00, .036)
        C.palo(m, (PU + s * (PA + .070), P0 - .135, -.02), (PU + s * (PA + .070), P0 - .110, 1.42), .020, True, 2)
    C.dintel(m, PU, P0 + .010, 2 * PA - .10, z - .010, .140, .044)
    m.cara([V((PU + x * PA, P0 + .14, zz)) for x, zz in ((-1, 0), (1, 0), (1, z), (-1, z))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0))


# ---------- lo que se usa ----------
@pieza
def taller_al_frente(m):
    """Vasijas de agua y aceite junto a la torre del oeste, un escudo a medio hacer, y el yunque al lado del carbón."""
    K.vasija(m, (-.93, -.70, 0), .21)
    K.vasija(m, (-1.10, -.63, 0), .18, "yeso", K.TERRACOTA)
    K.canasto(m, (-.86, -.90, 0), .070)
    x, y = .02, -1.24
    m.tubo(V((x, y, -.02)), V((x, y, .105)), .060, .054, 9, tono=.85)
    d = Matrix.Rotation(.35, 3, 'Z') @ V((1, 0, 0))
    m.bloque((x, y, .125), (.075, .050, .040), "hierro", .006, .35, tono=.75, sin=("z-",))
    m.bloque((x, y, .165), (.170, .062, .042), "hierro", .008, .35, tono=1.1)
    m.tubo(V((x, y, .166)) + d * .08, V((x, y, .172)) + d * .155, .024, .006, 8, reg="hierro", tono=1.1, caps=(False, False))


ENTERAS = ("columna", "vasija", "canasto", "tapete", "macizo", "dintel", "escudo_chico", "rama", "rueda_maciza", "yuyo")
LUGARES = {}


def armar():
    m = Malla(8840)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    for cual in N.TORRES:
        N.pie_de_torre(m, cual, tono=ARENA)
        N.jaula(m, cual)
        polleras(m, cual)
        anillo(m, cual)
        cucurucho(m, cual); van("torre " + cual)
    nave(m)
    piso_alto(m); van("muros")
    ventana_larga(m)
    azoteas(m)
    casita_este(m); van("galería, azoteas y tomavientos")
    casilla(m)
    cuernos(m); van("capilla y cuernos")
    porche(m)
    N.porton(m); van("porche y portón")
    N.carbonera(m)
    N.ruedas(m)
    taller_al_frente(m)
    N.al_pie(m); van("afuera")
    Q.ensuciar(m, 0, 0, .10, .55, 9)
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    for cual, (x, y, r, h) in N.TORRES.items():
        LUGARES[f"Fuego_{cual}"] = N.BASE @ V((x, y, .15)) - V((0, r * .45, 0))
        LUGARES[f"Luz_{cual}" if h < 2.5 else f"Humo_{cual}"] = N.BASE @ V((x, y, .40 if h < 2.5 else h))
    return {"guerra": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/guerra_obra.py", juntas=(*ENTERAS, "cucurucho", "anillo"), partes={"azoteas": (.720, .750)}, es={"macizo": "porche", "palo": "porche"},
                    SIN_REVES=("polleras", "jaula"), SIN_REVES_LEJOS=("nave", "piso_alto", "casilla", "porche", "ventana_larga"), TROZO=(.30, .19), MENUDO=(4e-3, (.40, .28)))
    taller.sacar("egipcia_guerra", armar, (1024, 1024), 4, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], C, F, K, Q, O, N, N.ob))
    taller.anotar("edificios/edificio8_etnia8.tscn", LUGARES)
