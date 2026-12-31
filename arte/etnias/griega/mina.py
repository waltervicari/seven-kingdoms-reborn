"""La mina griega, de 3x3: el cerro, la vía y la vagoneta de la mina de todos (arte/edificios/mina.py), y lo que se levanta, como en las de plata de Laurión.

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  la roca       mármol gris y esquisto dorado, la del Ática: más clara y más cálida que la de todos
  la boca       un frente de templo: dos columnas dóricas, el dintel con sus cuadros del reino, el frontón y el techo a dos aguas de teja
  los costados  muros encalados con zócalo de piedra, en lugar de las tablas
  el cartel     dos columnas altas con su arquitrabe y un tejadito encima; el paño es un peplo, con la greca abajo
  la entrada    la chica, de paredes encaladas y un agua de teja
  al pie        espuertas de mineral, un ánfora y una tinaja; en el cerro, dos matas de olivo
Semillas 3360 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as G  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from fuerte import CLARA, MARMOL, cerca, puesto  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402

# La de todos también se llama mina.py: se carga por su ruta, y después de lo griego, que también tiene su fuerte.py
_de = importlib.util.spec_from_file_location("mina_comun", etnia.RAIZ / "arte/edificios/mina.py")
N = importlib.util.module_from_spec(_de)
sys.modules["mina_comun"] = N
_de.loader.exec_module(N)
S = N.S

# ---------- el cerro: las mismas losas, de otra piedra ----------
MARMOLINA, GRIS, ESQUISTO, MIEL = (1.44, 1.36, 1.21), (1.08, 1.03, .96), (.42, .39, .35), (1.30, 1.02, .73)
_TONOS = {N.CLARA: MARMOLINA, N.MEDIA: GRIS, N.PIZARRA: ESQUISTO, N.OCRE: MIEL}
N.CAPAS = [(s, _TONOS.get(t), dura) for s, t, dura in N.CAPAS]
N.CLARA, N.MEDIA, N.PIZARRA, N.OCRE = MARMOLINA, GRIS, ESQUISTO, MIEL
TEJA = (.62, .50, .46)                        # parda rojiza, entre la clara de las casas y la oscura de la sede
_, _E, _, ANCHO = N._boca()
GIRO = math.degrees(math.atan2(_E.y, _E.x))   # la boca, en lo suyo: x a lo ancho, y para adentro, 0 en la cara de las columnas
PIE_BOCA = N._boca()[0]
Z_DINTEL, Z_TECHO, PEND, W_TECHO = .900, 1.035, .52, .98
HONDO = .52
_huecos = N._huecos


def _con_techo(P):
    """Lo que ya quedaba libre de roca, más el techo a dos aguas de la boca, que es más alto que el de tablas."""
    import numpy as np
    c, d, n, w = N._boca()
    q = P - np.array(c)
    u, v = q @ np.array(d), q @ np.array(n)
    return np.minimum(_huecos(P), np.max([np.abs(u) - .62, P[..., 2] - (Z_TECHO + .12 + PEND * (W_TECHO / 2 - np.abs(u))), -v - HONDO, v - 1.0], axis=0))


N._huecos = _con_techo


# ---------- la boca ----------
@pieza
def boca(m):
    """Las dos columnas y sus pilares, que sostienen el dintel; más adentro, el entibado de troncos de toda mina."""
    x = ANCHO / 2 + .015
    for s in (-1, 1):
        m.bloque((s * x, .010, .012), (.150, .150, .070), "piedra", .010, tono=por(CLARA, m.r.uniform(.86, .94)), sin=("z-",), jit=.003)
        G.columna(m, (s * x, .010, .045), .056, Z_DINTEL - .045, tono=por(MARMOL, 1.02), acanalada=True)
        m.bloque((s * (x + .008), .150, Z_DINTEL / 2), (.100, .110, Z_DINTEL), "marmol", .009, tono=por(MARMOL, .90), sin=("z-", "z+"), jit=.002)
    m.bloque((0, .060, Z_DINTEL + .050), (2 * x + .20, .190, .100), "losas", .009, tono=por(F.SILLAR, 1.05))
    for y, a, alto, g in ((.42, x, .94, .080), (.68, x - .03, .90, .074), (.92, x - .04, .86, .070)):
        for s in (-1, 1):
            m.viga((s * a, y, -.04), (s * a, y, alto), g, g, arriba=V((0, -1, 0)), tono=m.r.uniform(.80, 1.0), segs=2, combado=.005, bisel=.2)
        m.viga((-a - .05, y, alto + g * .5), (a + .05, y, alto + g * .5), g, g, tono=m.r.uniform(.85, 1.0), segs=2, combado=.004, bisel=.2)
    m.cara([(-x, .985, -.02), (x, .985, -.02), (x, .985, 1.02), (-x, .985, 1.02)], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.6, .6, .6))


@pieza
def costados_boca(m):
    """Los dos muros encalados, con su zócalo; por adentro, en sombra."""
    x = ANCHO / 2 + .082
    G.muros(m, [(x, .10), (x, .92)], 0, Z_TECHO, G.CREMA, zocalo=.16, cerrado=False)
    G.muros(m, [(-x, .92), (-x, .10)], 0, Z_TECHO, G.BLANCA, zocalo=.16, cerrado=False)
    for s in (-1, 1):
        a, b = (V((s * (x - .06), y, 0)) for y in ((.98, .19) if s > 0 else (.19, .98)))
        m.muro(a, b - a, (b - a).length, Z_DINTEL + .06, "cal", paso=.3, tono=por(G.OCRE, .66))


@pieza
def techo_boca(m):
    """El frontón y sus dos aguas de teja, que se meten en la roca."""
    m.bloque((0, .060, Z_TECHO - .018), (ANCHO + .30, .215, .036), "losas", .007, tono=por(F.SILLAR, 1.12))
    G.fronton(m, 0, -.020, W_TECHO - .11, Z_TECHO, PEND, .88, reino=False, tono=TEJA, cal=G.BLANCA, sem=33.0, remates=False, alero=.062, vuela=.045, h_arq=.030)
    z = Z_TECHO + PEND * (W_TECHO - .11) / 2
    F.palmeta(m, (0, -.050, z + .058), .120)
    for s in (-1, 1):
        F.palmeta(m, (s * (W_TECHO / 2 - .035), -.050, Z_TECHO + .012), .080)


@pieza
def chapa_reino(m):
    """El color del reino en el dintel: los cuadros del friso y el campo del frontón."""
    L = ANCHO + .16
    F.cuadros(m, (-L / 2, -.037), (1, 0), L, Z_DINTEL + .052, 5, .072)
    w, H = W_TECHO - .11, PEND * (W_TECHO - .11) / 2
    q = [V((a * w * .40, -.030, Z_TECHO + .016 + b * H * .82)) for a, b in ((-1, 0), (1, 0), (0, 1))]
    m.cara(q, [uvr("manto", .3 + p.x, .40 - (p.z - Z_TECHO)) for p in q], (0, -1, 0), terna(1.15))
    m.torno((0, -.034, Z_TECHO + .085), [(.050, 0), (.050, .008), (.034, .014), (.001, .017)], 14, "bronce", por(F.BATIDO, 1.5), giro=F.giro_a((0, -1, 0)))


# ---------- el cartel ----------
ALTO = 2.30                                  # arriba de los capiteles
SOGA = ALTO - .115, ALTO - .735              # las dos varas del paño


def _del_cartel():
    a, b = N.CARTEL
    return a, math.degrees(math.atan2((b - a).y, (b - a).x)), (b - a).length


@pieza
def cartel(m):
    """Las dos columnas, el arquitrabe y su tejadito de dos aguas. En lo suyo: x va de una columna a la otra."""
    a, giro, L = _del_cartel()
    with puesto(m, a.x, a.y, 0, giro):
        for x in (0, L):
            m.bloque((x, 0, .020), (.150, .150, .085), "piedra", .010, tono=por(CLARA, m.r.uniform(.84, .94)), sin=("z-",), jit=.004)
            m.bloque((x, 0, .085), (.122, .122, .050), "piedra", .008, tono=por(CLARA, 1.02), sin=("z-",))
            G.columna(m, (x, 0, .108), .049, ALTO - .108, tono=por(MARMOL, 1.05), acanalada=True)
        for s in (-1, 1):                                                         # dos piedras, que se juntan al medio
            m.bloque((L / 2 + s * (L + .26) / 4, 0, ALTO + .040), ((L + .26) / 2 - .002, .125, .080), "losas", .009, tono=por(F.SILLAR, 1.08))
        p = lambda x, z, c=0.0: V((x, -c, z))
        for s in (-1, 1) if not malla.BAJO else (1,):                          # la greca, en las dos caras largas
            q = [V((x, -s * .0645, z)) for x, z in ((-.12, ALTO + .012), (L + .12, ALTO + .012), (L + .12, ALTO + .070), (-.12, ALTO + .070))]
            m.cara(q, [uvr("guarda", *e) for e in ((.2, .135), (.2 + L + .24, .135), (.2 + L + .24, .008), (.2, .008))], (0, -s, 0), (1.15, 1.12, 1.05))
        G.alas(m, [(-.10, 0), (L + .10, 0)], .125, ALTO + .078, .60, fuera=.060, dentro=.060, vuela=.045, tono=TEJA, sem=35.0, cal=G.BLANCA)
        for x, s in ((-.125, -1), (L + .125, 1)):
            F.palmeta(m, (x, 0, ALTO + .155), .125, (0, -1, 0))
        for z in SOGA:                                                            # las varas de fresno, tomadas a las columnas con aros de bronce
            m.tubo((-.10, -.070, z), (L + .10, -.070, z), .019, .019, 8, tono=por(F.FRESNO, .80), segs=2, combado=.003)
            for x in (0, L):
                m.torno((x, 0, z - .016), [(.052, 0), (.058, .006), (.058, .026), (.052, .032)], 12, "cobre", por(F.BRONCE, 1.2))
                m.bloque((x, -.062, z), (.030, .040, .034), "cobre", .004, tono=por(F.BRONCE, 1.1))


@pieza
def pano_cartel(m):
    """El paño del reino, tirante entre las dos varas, con la greca y el ruedo de lino abajo, como el peplo de Atenea."""
    a, giro, L = _del_cartel()
    x0, x1, za, zb = .075, L - .075, SOGA[0] - .010, SOGA[1] + .018
    nu, nv, lazos = cerca(30, 12), cerca(8, 4), 8
    sem, u0 = m.r.uniform(0, 40), .03
    H = za - zb

    def f(i, j, c=0.0):
        s, q = i / nu, j / nv                       # q: 0 arriba, 1 abajo
        fr = abs(((s * lazos) % 1) - .5) * 2
        plie = .009 * math.cos(2 * math.pi * s * lazos) * (abs(1 - 2 * q) ** 1.6) + .010 * ruido((s * 4, q * 1.6, sem), 1.0, 2)
        z = za - .018 * (1 - fr) ** 1.5 * (1 - q) - q * H
        return V((x0 + (x1 - x0) * s, -(.066 + .026 * math.sin(math.pi * q) * math.sin(math.pi * s) + plie + c), z)), 1.05 + 7 * plie
    with puesto(m, a.x, a.y, 0, giro):
        lh = REG["manto"][3] / PX
        mitad = nu // 2                              # dos anchos de tela: la franja no alcanza para uno
        for lado in (0, 1):
            v = lambda i: .02 + min(lh - .04, (x1 - x0) / 2) * i / mitad
            m.grilla(lambda i, j: (f(i + lado * mitad, j)[0], uvr("manto", u0 + .06 * lado + H * j / nv, v(i)), terna(f(i + lado * mitad, j)[1])), mitad, nv, hacia=(0, -1, 0))
            m.grilla(lambda i, j: (f(i + lado * mitad, j, -.005)[0], uvr("manto", u0 + .06 * lado + H * j / nv, v(i)), terna(.70)), mitad, nv, hacia=(0, 1, 0))
        for q0, q1, reg, v0, v1 in ((.70, .88, "guarda", .008, .135), (.93, .985, "lona", .10, .13)):      # lo tejido, pegado a la tela
            def tira(i, j, q0=q0, q1=q1, reg=reg, v0=v0, v1=v1):
                q = q0 + (q1 - q0) * j
                k = min(nv - 1, int(q * nv))
                p = f(i, k, .005)[0].lerp(f(i, k + 1, .005)[0], q * nv - k)
                return p, uvr(reg, .3 + (x1 - x0) * i / nu, v0 + (v1 - v0) * j), (1.10, 1.06, .98)
            m.grilla(tira, nu, 1, hacia=(0, -1, 0))
        for i in range(lazos + 1) if not malla.BAJO else ():
            for j, z in ((0, SOGA[0]), (nv, SOGA[1])):
                p = f(min(nu - .4, max(.4, i / lazos * nu)), j)[0]
                m.torno((p.x, -.070, z), [(.020, -.006), (.025, -.004), (.025, .004), (.020, .006)], 7, "cuerda", 1.0, giro=F.giro_a((1, 0, 0)))


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Por donde salen los rieles: paredes encaladas, un pilar y un agua de teja. A la derecha la pared es corta: por ahí doblan los rieles."""
    x0, x1, zf, za = -1.46, -1.00, .22, -.18
    G.muros(m, [(x0, -za), (x0, -zf)], 0, .60, G.BLANCA, zocalo=.12, cerrado=False)
    G.muros(m, [(x1, -.04), (x1, -za)], 0, .66, G.CREMA, zocalo=.12, cerrado=False)
    m.bloque(S(x0 + .020, zf - .010, .255), (.085, .085, .51), "piedra", .009, tono=por(CLARA, .95), sin=("z-",), jit=.003)
    m.bloque(S(x1 - .012, .035, .300), (.070, .070, .60), "piedra", .009, tono=por(CLARA, .90), sin=("z-",), jit=.003)
    m.viga(S(x1 - .012, zf + .05, .535), S(x1 - .012, za, .725), .050, .055, tono=.85, bisel=.2)
    m.viga(S(x0 - .06, zf, .540), S(x1 + .05, zf, .540), .060, .062, tono=por(G.CEDRO, .85), bisel=.2)
    G.aguada(m, S(x0 - .075, zf + .125, .515), S(x1 + .060, zf + .125, .515), S(x0 - .075, za - .06, .800), S(x1 + .060, za - .06, .800), TEJA, sem=37.0, costados=True)
    G.cobijera(m, [S(x0 - .085, za - .055, .832), S(x1 + .070, za - .055, .832)], .036, TEJA)
    m.cara([S(x0, za - .03, -.02), S(x1, za - .03, -.02), S(x1, za - .03, .72), S(x0, za - .03, .72)], [uvr("hueco", .1, .05)] * 4, S(0, 1), (.7, .7, .7))


# ---------- al pie ----------
@pieza
def canastos(m):
    """Una espuerta de mineral, y lo que toma el que trabaja al sol: el ánfora del agua y la tinaja."""
    N.canasto(m, S(1.17, .80), .088, .125)
    G.tinaja(m, S(1.38, .82), .25, tono=(.96, .82, .72), hundida=.02, tapa=True)
    G.anfora(m, S(1.31, 1.03), .21)
    G.anfora(m, S(1.12, 1.03), .18, acostada=.9)
    for x, z, r in ((1.03, .93, .036), (1.44, 1.02, .032), (1.22, 1.17, .028)):
        N.cascote(m, S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 10)


@pieza
def matas(m):
    """Dos matas de olivo que crecen en las grietas del cerro, donde haya un escalón."""
    from mathutils.bvhtree import BVHTree
    P, T = [], []
    for q in N._esculpir()["bloques"]:
        T += (q["cerca"][1] + len(P)).tolist()
        P += q["cerca"][0].tolist()
    roca = BVHTree.FromPolygons(P, T)
    for x, z, r in ((-1.12, -.34, .115), (1.20, -.36, .105), (-.30, -.52, .10)):
        p = roca.ray_cast(S(x, z, 4), -ARRIBA, 5)[0]
        if p is None:
            continue
        q = p + V((.02, -.03, .10))
        m.tubo(p - ARRIBA * .04, q, .020, .012, 6, tono=(1.10, 1.0, .90), caps=(False, False))
        G.follaje(m, [(q + V((math.cos(k * 2.4) * r * .6, math.sin(k * 2.4) * r * .6, .03 + .03 * (k % 2))), r * .75, 44) for k in range(3)], .034, (.80, .84, .66), .35, .26, .50, 1.9)


# Para la obra: lo que se arma como una sola cosa
ENTERAS = (*N.ENTERAS, "columna", "anfora", "tinaja", "palmeta", "follaje")
LUGARES = {}


def armar():
    m = Malla(3360)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N._esculpir(15500, 9500)
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    N.yuyos(m)
    matas(m); van("derrumbe, yuyos y matas")
    with puesto(m, PIE_BOCA.x, PIE_BOCA.y, 0, GIRO):
        boca(m)
        costados_boca(m); van("boca")
        techo_boca(m)
        chapa_reino(m); van("frontón")
    cartel(m)
    pano_cartel(m); van("cartel")
    N.durmientes(m)
    N.rieles(m); van("vía")
    N.vagoneta(m)
    N.carga(m); van("vagoneta")
    entrada_chica(m); van("entrada chica")
    canastos(m); van("canastos")
    N.herramientas(m)
    llama = N.farol(m)
    N.puntales(m); van("herramientas, farol y puntales")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    # lo de dos caras muy juntas va de una pieza: por partes, el dorso que se le agrega a la de atrás tapa la pintura de la de adelante hasta el final
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=(*ENTERAS, "pano_cartel"), partes={"matas": (.880, .930)})
    taller.sacar("griega_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, F, G, O, N.ob))
    taller.anotar("edificios/edificio6_etnia3.tscn", LUGARES)
