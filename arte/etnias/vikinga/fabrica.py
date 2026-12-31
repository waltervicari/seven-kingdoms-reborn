"""La fábrica vikinga de 3x3: el patio, la rueda, el horno, la fragua, las dos chimeneas y todo lo de afuera en los mismos lugares que la neutra
(arte/edificios/fabrica.py), hecha por la gente de su fuerte y su sede. Lo que cambia es lo que se ve de lejos:
  la torre        tablas embreadas con vigas cruzadas y un techo de tejuela del reino, a dos aguas y muy empinado, con un dragón en cada punta
  los muros       troncos acostados sobre un pie de granito, con una tabla clara encima
  las alas        techos de turba sobre corteza de abedul
  las chimeneas   de troncos cruzados y embarrados sobre un pie de granito, con sus bandas pintadas
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Medidas en casilleros, frente al sur (-Y), Z arriba.
Semilla 4210. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parent / "comun")]
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import naves as J  # noqa: E402    antes que el neutro
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as Q  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

N = J.neutro("fabrica")
cerca = J.cerca
U0, U1, V0, V1, GR, TU0, TU1, TV0, TV1 = N.U0, N.U1, N.V0, N.V1, N.GR, N.TU0, N.TU1, N.TV0, N.TV1
N.PIEDRA, N.CORNISA, N.VIEJA, N.PIEDRA_CHIMENEA = (.56, .58, .61), (.92, .93, .95), (.62, .50, .40), (1.22, 1.08, .90)
_mamposteria, _hilada = N.mamposteria, N.hilada
ZW, ZR = 1.90, 2.52                           # donde terminan los muros de la torre, y la cumbrera


# ---------- cómo se levanta un muro ----------
@pieza
def mamposteria(m, o, d, L, hiladas, tono, huecos=(), tapado=(), ancho=(.15, .30), prof=.036, corte=None, fondo=.08, puntas=(0, 0)):
    """Lo que el neutro hace de piedra: acá, la primera hilada de granito y el resto de troncos. La fragua y el pie del horno siguen de piedra."""
    if prof != .036:
        return _mamposteria(m, o, d, L, hiladas, tono, huecos, tapado, ancho, prof, corte, fondo, puntas)
    z = hiladas[0]
    if z < .1:
        _mamposteria(m, o, d, L, [z, .13], por(J.GRANITO, .95), huecos, tapado, ancho=(.16, .30))
        z = .13
    oeste = V(o).x < U0 + .01                    # ahí adelante va la mercadería
    J.troncos(m, V(o) + V((.012 * oeste, 0, 0)), d, L, z, hiladas[-1], huecos, tapado, por(J.TRONCO, .86), corte, sobra=0 if oeste else .045)


@pieza
def hilada(m, c, s, z, h, tono, al_reves=False, reg="sillar", bisel=.017, jit=.007, abierta=False, sucio=0.0):
    """Una hilada de chimenea: hasta media altura, piedra; de ahí para arriba, cuatro troncos cruzados. La boca, de piedra otra vez, que no se prenda."""
    if abierta or z < .62:
        return _hilada(m, c, s, z, h, por(tono, (.62, .70, .84)) if abierta else por(J.GRANITO, m.r.uniform(.85, 1.1)), al_reves, "sillar" if abierta else "roca", bisel, jit, abierta, sucio)
    r = h * .53
    for sg in (-1, 1):
        for x in (True, False):
            q = s - r + .010
            a = s + m.r.uniform(.012, .034)
            zz = z + h * (.5 if x else 1.0) * (1 if h > .06 else .5)
            p = lambda e: V((c[0] + e, c[1] + sg * q, zz)) if x else V((c[0] + sg * q, c[1] + e, zz))
            m.tubo(p(-a), p(a), r, r * .95, 7, tono=por(tono, m.r.uniform(.78, 1.10) * (1 - sucio * m.r.random())))


N.mamposteria, N.hilada = mamposteria, hilada


@N.en_el_taller
def muros_de_atras(m):
    """El este y el norte, de troncos, con un poste en cada esquina."""
    este, norte = V((U1, N.CHE[1] + .20, 0)), V((U1, V1, 0))
    mamposteria(m, este, (0, 1, 0), .15 - este.y, [-.02, N.MURO_Z], 1)
    mamposteria(m, (U1, .15, 0), (0, 1, 0), V1 - .15, [-.02, 1.56], 1, corte=lambda x: 1.20 + .36 * x / (V1 - .15))
    J.troncos(m, (U1 - GR, .15, 0), (0, -1, 0), .15 - este.y, 0, N.MURO_Z, tono=por(J.TRONCO, .7), sobra=0)
    mamposteria(m, norte, (-1, 0, 0), U1 - TU1, [-.02, 1.60], 1)
    mamposteria(m, (TU0, V1, 0), (-1, 0, 0), TU0 - U0, [-.02, 1.42], 1, corte=lambda x: max(1.04, 1.44 - .8155 * x))
    J.postes(m, [(U1 - .02, V1 - .02)], 0, 1.54, .055, J.TRONCO)
    J.postes(m, [(U0 + .02, V1 - .02)], 0, N.PRETIL - .02, .055, J.TRONCO)


@N.en_el_taller
def cornisa(m):
    """La tabla ancha y clara que tapa los muros del patio, en tramos."""
    ve = N.CHE[1] + .20
    for o, d, L in ((V((U0 + GR / 2 - .008, V1 + .02, N.PRETIL)), V((0, -1, 0)), V1 + .22), (V((N.SUR.x, V0 + GR / 2, N.MURO_Z)), V((1, 0, 0)), N.CHE[0] - .20 - N.SUR.x),
                    (V((U0 + GR / 2, -.17, N.MURO_Z)), V((0, -1, 0)), -.37 - N.CHO[1]), (V((U1 - GR / 2, ve, N.MURO_Z)), V((0, 1, 0)), .13 - ve)):
        k = max(1, round(L / .42))
        for i in range(k):
            a, b = o + d * (L * i / k), o + d * (L * (i + 1) / k)
            for s in (-1, 1):
                q = d.cross(ARRIBA) * (s * .050)
                m.viga(a + q + ARRIBA * (.030 + m.r.uniform(0, .008)), b + q + ARRIBA * (.030 + m.r.uniform(0, .008)), .112, .034, arriba=ARRIBA + q * 4, reg="tabla", tono=por(J.PALO, m.r.uniform(.88, 1.10)), bisel=.12)


@N.en_el_taller
def ventanas(m):
    """Las cuatro del frente: marco de vigas, dos barrotes de hierro y el tizne arriba."""
    w, h, z = N.V_W, N.V_H, N.V_Z
    for x in N.VENTANAS:
        y = V0 - .045
        for s in (-1, 1):
            m.viga((x + s * (w / 2 + .012), y, z - .03), (x + s * (w / 2 + .012), y, z + h + .03), .038, .046, arriba=(1, 0, 0), tono=por(J.VIGA, m.r.uniform(.8, .95)))
            m.viga((x - w / 2 - .05, y - .006, z + h / 2 + s * (h / 2 + .010)), (x + w / 2 + .05, y - .006, z + h / 2 + s * (h / 2 + .010)), .044, .042, tono=por(J.VIGA, m.r.uniform(.8, .95)))
            m.viga((x + s * w * .18, V0 + .010, z), (x + s * w * .18, V0 + .010, z + h), .014, .014, arriba=(0, 1, 0), reg="hierro", tono=1.1, caps=False, bisel=0)
        m.mancha((x, V0 - .02, z + h + .05), "hollin", .13, 0, .75)
    for x, z in ((-.180, .665), (.180, .665)):              # y dos escudos entre ellas
        Q.rodela(m, (x, V0 - .075, z), (0, -1, .14), .092)


@N.en_el_taller
def puerta(m):
    """Dos jambas talladas de una sola pieza, el dintel con cabezas de animal y dos hojas de tabla."""
    x, w, h = N.P_X, N.P_W, N.P_H + N.P_R
    for s in (-1, 1):
        m.viga((x + s * (w / 2 + .030), V0 - .050, -.02), (x + s * (w / 2 + .030), V0 - .050, h + .02), .050, .082, arriba=(1, 0, 0), reg="talla", bisel=0, tono=por(J.VIGA, 1.0))
        Q.cabeza(m, (x + s * (w / 2 + .10), V0 - .055, h + .035), (s, 0, .25), (0, 1, 0), .036, .040, por(J.VIGA, 1.05))
    m.viga((x - w / 2 - .11, V0 - .055, h + .035), (x + w / 2 + .11, V0 - .055, h + .035), .058, .072, reg="talla", bisel=0, tono=por(J.VIGA, 1.05))
    O.hojas_porton(m, V((x - w / 2, V0, 0)), V((x + w / 2, V0, 0)), V((0, -1, 0)), h - .02, h - .01, fondo=.045, abierta=.16, tono=(.58, .42, .32), banda=None, chapas=(.29, .09))
    for a, b in ((-.095, .165), (.085, .185)):
        m.laja(V((x + a, V0 - .085, .010)), V((1, 0, 0)), V((0, 1, 0)), ARRIBA, b, .13, .032, J.GRANITO, tosca=.8)


# ---------- la torre ----------
@N.en_el_taller
def torre(m):
    """Abajo, troncos; arriba, tablas embreadas con sus vigas cruzadas y los postes de las esquinas de una pieza."""
    W, L_ = TV1 - TV0, TU1 - TU0
    for k, (o, d, L) in enumerate(O.lados(L_, W, (TU0 + TU1) / 2, (TV0 + TV1) / 2)):
        z0 = N.ZOCALO_TORRE if k in (0, 2) else (.95 if k == 3 else 1.15)
        if k == 0:
            J.troncos(m, o, d, L, .60, z0, tono=por(J.TRONCO, .80), sobra=0)
        if k == 2:
            mamposteria(m, o, d, L, [-.02, z0], 1)
        huecos = {0: [(L * .5 - .05, 1.50, .10, .22)], 2: [(L * .5 - .055, 1.52, .11, .22)], 3: []}.get(k, [])
        J.duelas(m, o, d, L, z0, ZW, huecos, por(J.BREA, 1.0 if k == 0 else .9))
        if k in (0, 2):
            for a, b in ((.02, L * .5 - .10), (L * .5 + .10, L - .02)):
                J.aspa(m, o + d * a, d, b - a, z0 + .05, ZW - .04)
            m.viga(o + ARRIBA * z0 - d * .05 + d.cross(ARRIBA) * .030, o + d * (L + .05) + ARRIBA * z0 + d.cross(ARRIBA) * .030, .062, .068, tono=por(J.VIGA, .92))
            m.mancha(o + d * L * .5 + d.cross(ARRIBA) * .01 + ARRIBA * 1.70, "hollin", .20, 0, .7)
    J.postes(m, [(x, y) for x in (TU0 + .006, TU1 - .006) for y in (TV0 + .006, TV1 - .006)], .5, ZW + .02, .046)
    m.mancha((TU0 + .25, TV0, .95), "hollin", .34, 0, .75)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .30, 0, .85)


@N.en_el_taller
def armazon_del_techo(m):
    """Los tornapuntas que sostienen el alero del frente, y dos escudos colgados debajo."""
    for x in (TU0 + .02, TU1 - .02):
        m.viga((x, TV0 - .010, ZW - .30), (x, TV0 - .105, ZW - .10), .036, .042, arriba=(0, -1, 0), tono=por(J.VIGA, .85), caps=False)


@N.en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: el agua del reino, de tejuela, volcada a la cámara. La de atrás, sin pintar."""
    with J.puesto(m, (TU0 + TU1) / 2, (TV0 + TV1) / 2):
        J.dos_aguas(m, TU1 - TU0, TV1 - TV0, ZW, ZR, alero=.135, hastial=.165, s=.105, ventana=True)


# ---------- las alas ----------
@N.en_el_taller
def techo_oeste(m):
    """Tepes sobre corteza de abedul, que caen contra el pretil."""
    x0, x1, y0, y1, za, zb = N.AO
    J.turba(m, (x0, y1, za), (x0, y0, za), (x1, y1, zb), (x1, y0, zb), sem=2.0)


@N.en_el_taller
def ala_este(m):
    """El frente de la fragua, de troncos, con su viga."""
    o, L = V((TU1, .15, 0)), U1 - TU1
    J.troncos(m, o, (1, 0, 0), L, .60, 1.20, tapado=[(.25, .5, .38, .52)], tono=por(J.TRONCO, .84), sobra=0)
    m.viga(o + V((0, -.030, 1.15)), o + V((L + .03, -.030, 1.15)), .060, .070, tono=por(J.VIGA, .9))
    for y in (.13, V1 - .02):
        z = N.AE[4] + (y - N.AE[2]) * (N.AE[5] - N.AE[4]) / (N.AE[3] - N.AE[2])
        m.viga((N.AE[0], y, z - .030), (N.AE[1] - .04, y, z - .030), .050, .046, tono=.75)
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


@N.en_el_taller
def techo_este(m):
    x0, x1, y0, y1, za, zb = N.AE
    J.turba(m, (x0, y0, za), (x1, y0, za), (x0, y1, zb), (x1, y1, zb), sem=5.0, tono=por(J.TURBA, .94))


@N.en_el_taller
def alero(m, x):
    """El tinglado a cada lado de la puerta: tablas claras sobre dos postes tallados."""
    y0, y1 = V0 - .285, V0 - .045
    for s in (-1, 1):
        m.viga((x + s * .175, y0 + .055, -.02), (x + s * .175, y0 + .055, .350), .052, .052, reg="talla", bisel=0, arriba=(0, -1, 0), tono=por(J.VIGA, m.r.uniform(.9, 1.0)))
    m.viga((x - .225, y0 + .055, .368), (x + .225, y0 + .055, .368), .050, .046, tono=por(J.VIGA, .85))
    O.techo_tablas(m, (x - .245, y0, .385), (x + .245, y0, .385), (x - .245, y1, .490), (x + .245, y1, .490), ancho=.075, tono=por(J.PALO, 1.12), grueso=.024, listones=(), palos=1, piedras=2, faltan=0)


for f in (muros_de_atras, cornisa, ventanas, puerta, torre, armazon_del_techo, techo_grande, techo_oeste, ala_este, techo_este, alero):
    setattr(N, f.__name__, f)
N.Malla = lambda semilla: Malla(4210)
ENTERAS, LUGARES = (*N.ENTERAS, "rodela", "cabeza"), N.LUGARES


def armar():
    return N.armar()


def turnos(ed):
    """Las chimeneas: el cañón se reviste de abajo para arriba, y la faja y la corona van al final, cuando los troncos ya llegaron."""
    for n in ("chimenea_oeste", "chimenea_este"):
        ps = [p for p in ed.piezas if p.parte and p.parte[0] == n and p.mat not in ("hueco", "planta")]
        a, b, alto = .150, .600, max(p.hi.z for p in ps)
        for p in ps:
            p.turno = a + (b - a) * max(0, p.c.z) / alto
    ed.apoyar()
    for n in ("chimenea_oeste", "chimenea_este"):
        ps = [p for p in ed.piezas if p.parte and p.parte[0] == n and p.mat not in ("hueco", "planta")]
        troncos = [p for p in ps if p.mat == "madera" and p.area > .01]
        t, z = max(p.turno for p in troncos), max(p.c.z for p in troncos)
        for p in ps:
            if p.c.z > z:
                p.turno = max(p.turno, t + .05 * (p.c.z - z))
        print(f"  {n}: troncos hasta {t:.2f}, corona hasta {max(p.turno for p in ps):.2f}", flush=True)


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/fabrica_obra.py", juntas=ENTERAS, MENUDO=(3.2e-3, (.38, .28)),
                   SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "techo_oeste", "techo_grande", "chimenea_oeste", "chimenea_este"))
    obra.turnos = turnos
    a = obra.aca                                        # los postes de atrás de la torre quedaban parados
    obra.GUIONES[0] += [obra.voltea(1.30, "torre", a(-.40, .86), a.hacia(.3, -1)), obra.voltea(1.45, "torre", a(.34, .86), a.hacia(-.5, -1))]
    taller.sacar("vikinga_fabrica", armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], N, J, J.F, Q, O, N.ob))
    taller.anotar("edificios/edificio2_etnia4.tscn", LUGARES)
