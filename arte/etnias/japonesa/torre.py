"""La torre de la ciencia japonesa, de 2x3: la misma esfera y los mismos aros que la de todas las naciones (arte/edificios/torre.py), sobre una torre
de dos pisos como las de los templos (tahoto): abajo cuadrada y arriba redonda.
  el cuerpo          abajo yeso blanco entre postes oscuros, con su galería de tablas; arriba un tambor redondo de cal con aros de madera
  los aleros         dos cuadrados, muy salidos, de teja gris
  el color del reino la alfombra, las dos banderas largas y las cortinas de la puerta y del tambor
Lo que no está acá sale del neutro, que se carga como N. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D_ = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la carpeta de la etnia va primero en sys.path
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402
import taller  # noqa: E402
from fabrica import AHUMADA, BLANCO, GRIS  # noqa: E402
from malla import ARRIBA, Malla, V, por, terna, uvr  # noqa: E402
from partes import PIEDRA, mad  # noqa: E402

_de = importlib.util.spec_from_file_location("torre_neutra", etnia.RAIZ / "arte/edificios/torre.py")      # con otro nombre: este archivo también se llama torre
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_el_eje, p, PISO = N.en_el_eje, N.p, N.PISO

LAJA = por(PIEDRA, .78)
MEDIO, ALERO1 = .455, 1.120                   # medio lado del piso de abajo, y su alero
R, Z0, Z1 = .475, 1.340, 1.900                # el tambor: radio, desde y hasta


@en_el_eje
def piso_bajo(m):
    """Cuadrado: yeso y barrotes entre postes, la puerta corrida con la cortina del reino, y alrededor la galería de tablas."""
    for o, d, L in O.lados(2 * MEDIO + .20, 2 * MEDIO + .20):
        n = d.cross(ARRIBA)
        m.tabla(o - n * .055 + ARRIBA * (PISO + .040), o + d * L - n * .055 + ARRIBA * (PISO + .040), .110, .030, ARRIBA, por(AHUMADA, 2.3))
        for k in range(4):
            x = .05 + (L - .10) * k / 3
            m.viga(o + d * x - n * .04 + ARRIBA * (PISO - .10), o + d * x - n * .04 + ARRIBA * (PISO + .03), .040, .040, arriba=n, reg="cepillada", bisel=0, tono=AHUMADA, caps=False)
    J.cuerpo(m, 2 * MEDIO, 2 * MEDIO, PISO, ALERO1 + .10, ("cpc", "cvc", "ccc", "cvc"), cal=BLANCO, tono=AHUMADA, tabla=por(AHUMADA, 1.6), poste=.052, solera=.048, riel=.40)
    J.cortina(m, V((0, -MEDIO - .035, ALERO1 - .110)), (1, 0, 0), .32, .230, 3, 1.15)
    for s in (-1, 1):                          # las ménsulas del alero, en las esquinas del frente y al medio
        for x in (-MEDIO, 0, MEDIO):
            m.viga((x, s * MEDIO, ALERO1 - .02), (x, s * (MEDIO + .19), ALERO1 + .035), .040, .050, reg="cepillada", bisel=0, tono=mad(m, AHUMADA, 1.15))
            m.viga((s * MEDIO, x, ALERO1 - .02), (s * (MEDIO + .19), x, ALERO1 + .035), .040, .050, reg="cepillada", bisel=0, tono=mad(m, AHUMADA, 1.15))


@en_el_eje
def tambor(m):
    """El piso redondo, de cal, que nace de una panza blanca: postes, dos aros de madera y las cortinas del reino al frente."""
    m.torno((0, 0, 0), [(R + .150, Z0 - .02), (R + .135, Z0 + .060), (R + .070, Z0 + .125), (R, Z0 + .150), (R, Z1 + .03)], 24, "revoque", BLANCO)
    for z, e, h in ((Z0 + .150, .030, .045), (Z1 - .070, .024, .044)):
        m.torno((0, 0, z), [(R - .01, 0), (R + e, .002), (R + e, h), (R - .01, h + .002)], 20, "cepillada", por(AHUMADA, 1.1))
    for i in range(10):
        a = 36 * (i + .5) - N.GIRO
        m.viga(p(R + .004, a, Z0 + .17), p(R + .004, a, Z1 + .02), .044, .032, arriba=N.fuera(a), reg="cepillada", bisel=.14, tono=mad(m, AHUMADA), caps=False)
    z1, z0, w = Z1 - .080, Z0 + .220, 13.5
    nu, nv = (4, 2) if malla.BAJO else (10, 4)
    for i in (-1, 0, 1):
        a, u0, fase = 36 * i - N.GIRO, m.r.uniform(.1, 2.2), m.r.uniform(0, 6)
        if i == 0:                             # la del medio, de barrotes
            q = 3 if malla.BAJO else 6
            m.cara([p(R + .006, a + e * w, z) for e, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))], [uvr("hueco", .1, .05)] * 4, N.fuera(a))
            for k in range(q):
                b = a + w * (2 * (k + .5) / q - 1)
                m.viga(p(R + .012, b, z0), p(R + .012, b, z1), .020, .018, arriba=N.fuera(b), reg="cepillada", bisel=0, tono=por(AHUMADA, 1.5), caps=False)
            continue
        m.grilla(lambda j, k: (p(R + .016 + .008 * math.sin(fase + j * 1.7), a + w * (2 * j / nu - 1), z1 + (z0 - z1) * k / nv), uvr("manto", u0 + .3 * k / nv, .05 + .25 * j / nu), terna(1.05 + .10 * math.sin(fase + j * 1.7))), nu, nv, hacia=N.fuera(a))


@en_el_eje
def aleros(m):
    J.falda(m, .800, .800, ALERO1, .500, .500, Z0 + .040, GRIS, punta=.045, curva=.18, sem=11.0, cabios=False)
    with B.tejas_del_reino():
        J.falda(m, .690, .690, Z1 + .020, .440, .440, Z1 + .185, B.DEL_REINO, punta=.045, curva=.18, sem=31.0, cabios=False)
    m.cara([V((x * .665, y * .665, Z1 + .019)) for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)
    # Un remate de bronce y madera en cada esquina. Pasan de 2,23 a propósito: con menos, la obra se arma con dos andamios, uno adentro del otro, y se pasa de triángulos
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.torno((sx * .625, sy * .625, Z1 + .020), [(.040, 0), (.030, .050), (.030, .215), (.046, .225), (.046, .245), (.028, .255), (.050, .290), (.046, .325), (.004, .375)], 5 if malla.BAJO else 8, "cepillada", por(AHUMADA, 1.5))


@en_el_eje
def banderas(m):
    """Las dos banderas largas del reino, a los lados de la escalera."""
    for a in (-40, 41):
        J.nobori(m, p(.905, a, 0), 1.06, .16, .70, d=p(1, a + 90, 0) * (1 if a > 0 else -1), tono=1.12)


ENTERAS = (*getattr(N, "ENTERAS", ()), "oni", "nobori")


def armar():
    m = Malla(1230)
    cuenta, antes = [], 0
    t = {**N.TRAJE, "remate": ("roca", por(PIEDRA, .42)), "peana": ("roca", por(PIEDRA, .30))}

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.escalinata(m, "roca", LAJA); van("escalones")
    piso_bajo(m); van("piso bajo")
    tambor(m); van("tambor")
    aleros(m); van("aleros")
    N.remate(m, *t["remate"], *t["disco"]); van("remate")
    N.pie_de_la_esfera(m, *t["peana"], *t["eje"], *t["aros"])
    N.esfera(m, *t["esfera"]); van("esfera")
    N.alfombra(m)
    banderas(m); van("alfombra y banderas")
    N.alrededor(m, *t["aros"], "roca", LAJA); van("alrededor")
    O.cerrar(m, 7, .010)
    g = Malla(1231)
    N.anillos(g, *t["aros"], *t["aro_oscuro"])
    g.hornear(32, suelo=False, suciedad=0)
    print("  " + ", ".join(cuenta) + f", anillos {g.tris}", flush=True)
    B.revisar_huella({"torre": m, "gira_y_anillos": g}, {"gira_y_anillos": (*N.EJE, 0)}, 1.0, 1.5)
    return {"torre": m, "gira_y_anillos": g}


if __name__ == "__main__":
    from armado.variante import Variante

    def ajustar(ed, comun):
        """Con el daño se vuelan tejas; el fondo oscuro del alero, que es una sola lámina, no."""
        comun(ed)
        for p in ed.piezas:
            if p.parte and p.parte[0] == "faldon" and max(p.hi - p.lo) > .9:
                p.dano = 9.0
        ed.dano_en_orden()
    obra = Variante(etnia.RAIZ / "arte/edificios/torre_obra.py", juntas=ENTERAS, LOSA=.42, SIN_REVES=("escalinata", "alfombra", "remate"), TROZO=(.28, .18, (.80, .60)), partes={"banderas": (.880, .905)}, es={"piso_bajo": "muro_bajo", "aleros": "faldon"}, MENUDO=(4e-3, (.44, .34)), ajustar=ajustar)
    obra.PRENDIDOS = {**obra.PRENDIDOS, "Banderin": ((.725, -.98, 2.01), True)}
    taller.sacar("japonesa_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D_),
                 obras=taller.con_obra({"torre": obra}, sys.modules[__name__], N, B, F, J, O, N.ob))
