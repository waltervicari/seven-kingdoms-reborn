"""Convierte las superficies del soldado en mallas livianas con UV y pesos, y reparte la textura.

7k-moderno. GPL-3.0-or-later. Sólo usa numpy.
"""
import numpy as np
import cuerpo as C
from cuerpo import suave
from superficies import normal

TAM = 1024
MARGEN = 3

# ---------------------------------------------------------------- huesos: cabeza, cola, padre
_e = lambda p: np.asarray(p, float) * [-1, 1, 1]
HUESOS = {
    "raiz": ((0, 0, 0), (0, 0, .12), None),
    "cadera": (C.CADERA, C.CINTURA, "raiz"),
    "columna": (C.CINTURA, C.PECHO, "cadera"),
    "pecho": (C.PECHO, C.CUELLO, "columna"),
    "cuello": (C.CUELLO, C.CABEZA, "pecho"),
    "cabeza": (C.CABEZA, C.CORONILLA, "cuello"),
}
for _l, _f in (("d", lambda p: np.asarray(p, float)), ("i", _e)):
    HUESOS.update({
        f"clavicula_{_l}": (_f(C.CLAVICULA), _f(C.HOMBRO), "pecho"),
        f"brazo_{_l}": (_f(C.HOMBRO), _f(C.CODO), f"clavicula_{_l}"),
        f"antebrazo_{_l}": (_f(C.CODO), _f(C.MUNECA), f"brazo_{_l}"),
        f"mano_{_l}": (_f(C.MUNECA), _f(C.MANO_FIN), f"antebrazo_{_l}"),
        f"muslo_{_l}": (_f(C.MUSLO), _f(C.RODILLA), "cadera"),
        f"pierna_{_l}": (_f(C.RODILLA), _f(C.TOBILLO), f"muslo_{_l}"),
        f"pie_{_l}": (_f(C.TOBILLO), _f(C.PUNTA), f"pierna_{_l}"),
        f"punta_{_l}": (_f(C.PUNTA), _f(C.PUNTA_FIN), f"pie_{_l}"),
        f"falda_del_{_l}": (_f((-.060, -.062, .520)), _f((-.072, -.100, .330)), "cadera"),
        f"falda_tra_{_l}": (_f((-.060, .066, .520)), _f((-.072, .100, .330)), "cadera"),
    })
HUESOS.update({
    "escudo": (C.ORIGEN["escudo"], C.ORIGEN["escudo"] + [0, 0, .1], "raiz"),
    "espada": (C.ORIGEN["espada"], C.ORIGEN["espada"] + [0, 0, .1], "raiz"),
    "ballesta": (C.ORIGEN["ballesta"], C.ORIGEN["ballesta"] + [0, 0, .1], "raiz"),
    "vaina": (C.VAINA, C.VAINA + C._vt * .1, "cadera"),
    "vaina_mango": (C.VAINA, C.VAINA - C._vt * .08, "vaina"),
})


# ---------------------------------------------------------------- pesos
def _eslabon(x, a, b):
    """1 en el hueso de arriba, 0 en el de abajo."""
    return suave(a, b, x)


def p_torso(p, u, v, lado):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    ax = np.abs(x)
    alto = suave(.625, .690, z)
    medio = suave(.545, .600, z) * (1 - alto)
    bajo = 1 - alto - medio
    r = {"pecho": alto.copy(), "columna": medio, "cadera": bajo}
    hombro = suave(.075, .120, ax) * suave(.665, .715, z) * .55
    for l, s in (("d", -1), ("i", 1)):
        r[f"clavicula_{l}"] = hombro * (x * s > 0) * alto
    r["pecho"] = r["pecho"] - hombro * alto
    # faldón
    w = suave(.535, .435, z) * bajo
    del_ = suave(.055, -.055, y - .004)
    # cada mitad es de su pierna, pero el borde del tajo acompaña también a la otra: así la tela cae
    # hacia adentro del muslo que sube, en vez de salir tiesa como una chapa
    propio = .62 + .38 * suave(.004, .075, ax)
    izq = np.where(lado > 0, propio, 1 - propio) if lado is not None else suave(-.05, .05, x)
    centro = suave(C.Z_TAJO - .035, C.Z_TAJO + .010, z)
    izq = izq * (1 - centro) + suave(-.05, .05, x) * centro
    r["cadera"] = r["cadera"] - w
    for l, wl in (("d", 1 - izq), ("i", izq)):
        r[f"falda_del_{l}"] = w * wl * del_
        r[f"falda_tra_{l}"] = w * wl * (1 - del_)
    return r


def p_manto(p, u, v, lado):
    x, z = p[:, 0], p[:, 2]
    ax = np.abs(x)
    cue = suave(.772, .800, z) * .85
    cab = suave(.800, .835, z) * .75
    br = suave(.105, .175, ax) * .75
    cl = suave(.045, .110, ax) * .75 * (1 - br)
    r = {"cuello": cue * (1 - cab), "cabeza": cue * cab, "pecho": (1 - cue) * (1 - br - cl)}
    for l, s in (("d", -1), ("i", 1)):
        r[f"brazo_{l}"] = (1 - cue) * br * (x * s > 0)
        r[f"clavicula_{l}"] = (1 - cue) * cl * (x * s > 0)
    return r


def p_cabeza(p, u, v, lado):
    c = suave(.798, .812, p[:, 2]) * .55 + .45
    return {"cabeza": c, "cuello": 1 - c}


def p_manga(p, u, v, lado):
    t = C.tramo(p, C.HOMBRO, C.CODO)
    cl = suave(.25, -.30, t) * .95
    an = suave(.88, 1.15, t) * .35
    return {"clavicula_d": cl, "antebrazo_d": an, "brazo_d": 1 - cl - an}


def p_ante(p, u, v, lado):
    t = (p - C.CODO) @ C._tm
    a = suave(-.030, .030, t)
    m = suave(.80, 1.02, C.tramo(p, C.CODO, C.MUNECA)) * .4
    return {"brazo_d": 1 - a, "antebrazo_d": a * (1 - m), "mano_d": a * m}


def p_mano(p, u, v, lado):
    m = suave(-.050, .004, (p - C.MUNECA) @ C._d)
    return {"mano_d": m, "antebrazo_d": 1 - m}


def p_pierna(p, u, v, lado):
    z = p[:, 2]
    k = suave(.290, .220, z)
    c = suave(.455, .500, z) * .5
    f = suave(.095, .070, z) * .5
    return {"cadera": c, "muslo_d": (1 - k) * (1 - c), "pierna_d": k * (1 - f), "pie_d": k * f}


def p_bota(p, u, v, lado):
    z = p[:, 2]
    ad = (p - C.TOBILLO * [1, 1, 0]) @ C._ade
    sh = suave(.050, .098, z) * suave(.055, .035, ad)
    pu = suave(.062, .094, ad)
    return {"pierna_d": sh, "pie_d": (1 - sh) * (1 - pu), "punta_d": (1 - sh) * pu}


def p_bolsa(p, u, v, lado):
    f = suave(.525, .480, p[:, 2]) * .5
    return {"cadera": 1 - f, "falda_tra_d": f}


def rigido(h):
    return lambda p, u, v, lado: {h: np.ones(len(p))}


# ---------------------------------------------------------------- partes
def _lin(n, a=0.0, b=1.0):
    return list(np.linspace(a, b, n + 1))


_zs = C.v_sobreveste
_zy = C.v_yelmo
_zh = C.v_cabeza
_zp = C.v_pierna
_ucab = [0, .13, .235, .315, .362, .405, .443, .474, .5, .526, .557, .595, .638, .685, .765, .87, 1]


_alt = [0, .10, .28, .48, .66, .78, .87, .935, .978, 1]


# clase de pieza: va en la segunda UV y le dice al sombreador qué cambia de un soldado a otro (soldado.gdshaderinc)
YELMO_1, YELMO_2, YELMO_3, NASAL, ESCUDO, CARA = 1, 2, 3, 4, 5, 6
# no se notan en la sombra: están adentro de otra cosa, son chicas o se turnan con una que ya la hace
SIN_SOMBRA = {"yelmo_2", "yelmo_3", "nasal", "manto", "escudo_atras", "escudo_canto", "guarda", "empunadura", "pomo", "vaina_mango", "vaina_guarda", "cuerda", "estribo", "pulgar"}


class Parte:
    def __init__(self, nombre, sup, mat, u, v, ul, vl, pesos, dens=1.0, espejo=False, cerrado=True, mitades=False, escala=None, clase=0, solo=None):
        self.nombre, self.sup, self.mat = nombre, sup, mat
        self.u, self.v, self.ul, self.vl = u, v, ul, vl
        self.pesos, self.dens, self.espejo, self.cerrado = pesos, dens, espejo, cerrado
        self.mitades, self.escala, self.clase, self.solo = mitades, escala, clase, solo


_v = lambda sup, idx: [sup.vk[i] for i in idx]
CABEZON = (np.array([0, -.004, .806]), 1.07)      # cabeza y yelmo un poco grandes: se leen de lejos
PARTES = [
    Parte("sobreveste", C.sobreveste, "tela", _lin(20), [0, *_zs(np.array([.444, .488, .5265, .5535, .5795, .603, .645, .690, .728, .755]))],
          _lin(10), [0, *_zs(np.array([.470, .566, .640, .735]))], p_torso, 1.0, mitades=True),
    Parte("cota_baja", C.cota_baja, "cota", _lin(20), [0, float(C.cota_baja.vk[1]), *C.v_cota(np.array([.315, .365, .425]))], _lin(10), [float(C.cota_baja.vk[1]), float(C.v_cota(.425))], p_torso, .95, mitades=True),
    Parte("manto", C.manto, "cota", _lin(16), _v(C.manto, [0, 1, 3, 5, 6, 7]), _lin(8), _v(C.manto, [1, 4, 7]), p_manto, 1.0),
    Parte("cabeza", C.cabeza, "cabeza", _ucab, list(_zh(np.array([.7975, .810, .824, .837, .851, .865, .8785, .8915]))),
          [0, .235, .38, .47, .53, .62, .765, 1], list(_zh(np.array([.7975, .815, .851, .8915]))), p_cabeza, 1.7, escala=CABEZON, clase=CARA),
    Parte("yelmo", C.yelmo, "acero", _lin(16), _v(C.yelmo, [0, 1, 2, 4, 5, 6, 8]), _lin(6), _v(C.yelmo, [1, 3, 5, 8]), rigido("cabeza"), 1.15, escala=CABEZON, clase=YELMO_1),
    Parte("yelmo_2", C.yelmo_2, "acero", _lin(16), _v(C.yelmo_2, [0, 1, 2, 4, 5, 6, 8]), _lin(6), _v(C.yelmo_2, [1, 3, 5, 8]), rigido("cabeza"), .90, escala=CABEZON, clase=YELMO_2),
    Parte("yelmo_3", C.yelmo_3, "acero", _lin(16), _v(C.yelmo_3, [0, 1, 3, 4, 5, 6, 8]), _lin(6), _v(C.yelmo_3, [1, 4, 5, 8]), rigido("cabeza"), .85, escala=CABEZON, clase=YELMO_3),
    Parte("nasal", C.nasal, "acero", [0, .15, .5, .85, 1], [0, .12, .55, 1], [.15, .85], [.1, 1], rigido("cabeza"), 1.5, cerrado=False, escala=CABEZON, clase=NASAL),
    Parte("manga", C.manga, "cota", _lin(10), _v(C.manga, [0, 1, 2, 3, 4, 5, 7, 8]), _lin(6), _v(C.manga, [0, 2, 4, 7]), p_manga, 1.0, True),
    Parte("antebrazo", C.antebrazo, "tela2", _lin(8), [0, .165, .235, .30, .50, .76, 1], _lin(5), [.05, .24, .55, 1], p_ante, 1.0, True),
    Parte("mano", C.mano, "cuero", _lin(8), _v(C.mano, [0, 1, 3, 5, 6, 7, 10]), _lin(5), _v(C.mano, [1, 3, 5, 7, 10]), p_mano, 1.15, True),
    Parte("pulgar", C.pulgar, "cuero", _lin(5), _v(C.pulgar, [0, 1, 2, 3, 5]), None, None, rigido("mano_d"), 1.0, True),
    Parte("pierna", C.pierna, "calza", _lin(10), list(_zp(np.array([.470, .385, .315, .276, .254, .230, .190, .145, .095]))),
          _lin(6), list(_zp(np.array([.40, .285, .235, .170, .10]))), p_pierna, .95, True),
    Parte("bota", C.bota, "cuero", _lin(8), _v(C.bota, [0, 1, 3, 4, 5, 6, 7, 9, 10]), _lin(6), _v(C.bota, [1, 4, 5, 7, 10]), p_bota, 1.0, True),
    Parte("bolsa", C.bolsa, "cuero", _lin(6), _v(C.bolsa, [0, 1, 2, 4, 5]), None, None, p_bolsa, .9),
    Parte("escudo_frente", C.escudo_frente, "escudo", [0, .2, .4, .6, .8, 1], _alt, [0, .5, 1], [0, .3, .7, .93, 1], rigido("escudo"), 1.20, cerrado=False, clase=ESCUDO, solo="cerca"),
    # de lejos, otro dibujo: el león ocupa todo el escudo y tiene trazos gruesos
    Parte("escudo_lejos", C.escudo_frente, "escudo", [0, .5, 1], [0, .3, .7, .93, 1], [0, .5, 1], [0, .3, .7, .93, 1], rigido("escudo"), .42, cerrado=False, clase=ESCUDO, solo="lejos"),
    Parte("escudo_atras", C.escudo_atras, "madera", [0, .33, .67, 1], _alt, [0, .5, 1], [0, .3, .7, .93, 1], rigido("escudo"), .6, cerrado=False),
    Parte("escudo_canto", C.escudo_canto, "acero", None, [0, 1], None, None, rigido("escudo"), .7, cerrado=False),
    Parte("hoja", C.hoja, "acero", _lin(6), _v(C.hoja, [0, 2, 3, 4]), _lin(4), _v(C.hoja, [0, 3, 4]), rigido("espada"), 1.0),
    Parte("guarda", C.guarda, "acero", _lin(4), _v(C.guarda, [0, 1, 2, 3, 4, 5]), _lin(4), _v(C.guarda, [1, 4]), rigido("espada"), 1.0),
    Parte("empunadura", C.empunadura, "cuero", _lin(5), [0, 1], _lin(3), [0, 1], rigido("espada"), 1.0),
    Parte("pomo", C.pomo, "acero", _lin(6), _v(C.pomo, [0, 1, 2, 3]), _lin(4), _v(C.pomo, [0, 2, 4]), rigido("espada"), 1.0),
    Parte("vaina", C.vaina, "vaina", _lin(6), _v(C.vaina, [0, 1, 4, 6, 7]), _lin(4), _v(C.vaina, [1, 6]), rigido("vaina"), .8),
    Parte("vaina_mango", C.vaina_mango, "acero", _lin(6), _v(C.vaina_mango, [0, 1, 2, 3, 5]), _lin(4), _v(C.vaina_mango, [1, 5]), rigido("vaina_mango"), .8),
    Parte("vaina_guarda", C.vaina_guarda, "acero", _lin(4), _v(C.vaina_guarda, [0, 1, 2, 3]), _lin(4), _v(C.vaina_guarda, [1, 2]), rigido("vaina_mango"), .8),
    Parte("tablero", C.tablero, "madera", _lin(6), _v(C.tablero, [0, 1, 2, 4, 5, 6]), _lin(4), _v(C.tablero, [1, 5]), rigido("ballesta"), .9),
    Parte("arco", C.arco, "acero", _lin(4), _lin(8), _lin(4), _lin(4), rigido("ballesta"), .9),
    Parte("cuerda", C.cuerda, "tela2", _lin(3), [0, .497, 1], None, None, rigido("ballesta"), .5),
    Parte("estribo", C.estribo, "acero", _lin(4), _lin(7), None, None, rigido("ballesta"), .7),
]
# el canto del escudo usa los mismos puntos que el borde del frente


def _u_canto(altos):
    from superficies import pchip
    t = np.linspace(0, 1, 4000)
    vv = 1 - pchip([0, .1, .24, 1], [0, .06, C.ARCO_ESCUDO / C.ALTO_ESCUDO, 1], t)
    ts = np.interp(-np.array(altos), -vv, t)
    d = np.sort(ts) / 2
    return sorted(set(np.round(np.concatenate([d, 1 - d]), 6)))


for _p in PARTES:
    if _p.nombre == "escudo_canto":
        _p.u, _p.ul, _p.vl = _u_canto(_alt), _u_canto([0, .3, .7, .93, 1]), [0, 1]


# ---------------------------------------------------------------- reparto de la textura
def medida(parte):
    """Ancho y alto típicos de la superficie, en unidades del mundo."""
    n = 48
    u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1))
    vv = parte.v[0] + v * (parte.v[-1] - parte.v[0])
    p = parte.sup(u, vv, False)
    an = np.sort(np.linalg.norm(np.diff(p, axis=1), axis=2).sum(1))
    al = np.linalg.norm(np.diff(p, axis=0), axis=2).sum(0).mean()
    return an[int(n * .7)], al


def repartir():
    """Rectángulo en píxeles de cada parte: {nombre: (x, y, ancho, alto)}. Busca la densidad más alta que entra."""
    med = {p.nombre: medida(p) for p in PARTES}

    def probar(d):
        cajas = []
        for p in PARTES:
            an, al = med[p.nombre]
            cajas.append([p.nombre, max(8, int(an * d * p.dens)) + 2 * MARGEN, max(8, int(al * d * p.dens)) + 2 * MARGEN])
        # estantes con relleno: cada caja va al hueco más bajo donde entra (perfil del cielo)
        cajas.sort(key=lambda c: -c[2] * 1.0 - c[1] * .25)
        cielo = np.zeros(TAM, int)
        r = {}
        for nom, an, al in cajas:
            if an > TAM:
                return None
            mejor = None
            for x in range(0, TAM - an + 1, 2):
                y = cielo[x:x + an].max()
                gasto = (y - cielo[x:x + an]).sum()
                if y + al <= TAM and (mejor is None or (y + al, gasto) < mejor[0]):
                    mejor = ((y + al, gasto), x, y)
            if mejor is None:
                return None
            _, x, y = mejor
            cielo[x:x + an] = y + al
            r[nom] = (x + MARGEN, y + MARGEN, an - 2 * MARGEN, al - 2 * MARGEN)
        return r

    d = 1100
    while d > 200:
        r = probar(d)
        if r:
            return r, d
        d = int(d * .985)
    raise SystemExit("no entra la textura")


# ---------------------------------------------------------------- mallas
def _abrir(p, u, v, lado, parte):
    """Separa las dos mitades del faldón a lo largo del tajo."""
    z = p[..., 2]
    borde = np.minimum(np.abs(u - .5), np.minimum(u, 1 - u))
    g = (.013 * suave(C.Z_TAJO, .34, z)) * suave(.06, 0, borde)
    p = p.copy()
    p[..., 0] += lado * g
    return p


def es_polo(fila):
    return np.abs(fila - fila.mean(0)).max() < .0062


def corregir(parte, U, V, malla_xyz=None):
    """El horno mira cada texel como (u, v) de la superficie, pero la malla liviana no siempre lo interpola
    igual: en las puntas los rectángulos se vuelven triángulos y en el escudo, trapecios. Devuelve el (u, v)
    que de verdad se ve en ese texel."""
    if parte.nombre in ("escudo_frente", "escudo_lejos", "escudo_atras"):
        o = C.ORIGEN["escudo"]
        x, z = malla_xyz[..., 0] - o[0], malla_xyz[..., 2] - o[2] + C.ZC_ESCUDO
        if parte.nombre == "escudo_atras":
            x = -x
        v = np.clip(z / C.ALTO_ESCUDO, 0, 1)
        return np.clip(x / (2 * C.medio_ancho_escudo(v)) + .5, 0, 1), v
    if not parte.cerrado:
        return U, V
    us, vs = np.asarray(parte.u, float), np.asarray(parte.v, float)
    P = parte.sup(*np.meshgrid(us, vs), False)
    U = U.copy()
    for j0, j1 in ((0, 1), (len(vs) - 1, len(vs) - 2)):
        if not es_polo(P[j0]):
            continue
        s = (V - vs[j0]) / (vs[j1] - vs[j0])                    # 0 en la punta, 1 en el primer anillo
        m = (s >= 0) & (s < 1)
        w = np.mod(U, 1)
        i = np.clip(np.searchsorted(us, w, side="right") - 1, 0, len(us) - 2)
        f = (w - us[i]) / (us[i + 1] - us[i])
        nu = us[i] + np.clip(f / np.maximum(s, 1e-3), 0, 1) * (us[i + 1] - us[i])
        U[m] = (nu + np.floor(U))[m]
    return U, V


def parche(parte, us, vs, rect, lado=None):
    """Malla de una parte: (vértices, normales, uv, triángulos, u, v)."""
    us, vs = np.asarray(us, float), np.asarray(vs, float)
    U, V = np.meshgrid(us, vs)
    P = parte.sup(U, V, False)
    N = normal(lambda a, b: parte.sup(a, b, False), U, V, 4e-3)
    if parte.mitades:
        P = _abrir(P, U, V, lado, parte)
    if parte.escala is not None:
        P = parte.escala[0] + (P - parte.escala[0]) * parte.escala[1]
    nu, nv = len(us), len(vs)
    x, y, an, al = rect
    v0, v1 = parte.v[0], parte.v[-1]
    uv = np.stack([(x + U * an) / TAM, (y + (V - v0) / (v1 - v0) * al) / TAM], -1)
    polo = [es_polo(P[j]) for j in range(nv)]
    for j in range(nv):
        if parte.cerrado and polo[j]:
            P[j] = P[j].mean(0)                                 # la punta se cierra en un solo lugar
    tris = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a, b, c, d = j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i
            pa, pb, pc, pd = P[j, i], P[j, i + 1], P[j + 1, i + 1], P[j + 1, i]
            if parte.cerrado and polo[j]:
                tris.append((a, c, d))
            elif parte.cerrado and polo[j + 1]:
                tris.append((a, b, d))
            elif np.sum((pa - pc) ** 2) <= np.sum((pb - pd) ** 2):
                tris += [(a, b, c), (a, c, d)]
            else:
                tris += [(a, b, d), (b, c, d)]
    P, N, uv = P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2)
    t = np.array(tris)
    ar = np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=1)
    return P, N, uv, t[ar > 1e-9], U.ravel(), V.ravel()


def generar(nivel, rects):
    """Junta todas las partes. nivel: 'cerca', 'lejos', u 'horno' (cerca más lo que sólo existe de lejos)."""
    vs, ns, uvs, ts, pesos, mats, noms, clases, ocultas = [], [], [], [], [], [], [], [], []
    base = 0
    for parte in PARTES:
        if parte.solo and nivel != "horno" and parte.solo != nivel:
            continue
        u, v = (parte.ul, parte.vl) if nivel == "lejos" else (parte.u, parte.v)
        if u is None or v is None:
            continue
        if parte.mitades:
            u = np.array(u)
            trozos = [(u[u <= .5 + 1e-6], -1), (u[u >= .5 - 1e-6], 1)]
        else:
            trozos = [(u, None)]
        for us, lado in trozos:
            P, N, uv, t, uu, vv = parche(parte, us, v, rects[parte.nombre], lado)
            w = parte.pesos(P, uu, vv, lado)
            for esp in ((False, True) if parte.espejo else (False,)):
                p2, n2, t2, w2 = P, N, t, w
                if esp:
                    p2, n2, t2 = P * [-1, 1, 1], N * [-1, 1, 1], t[:, ::-1]
                    w2 = {(k[:-2] + "_i" if k.endswith("_d") else k): x for k, x in w.items()}
                clases.append(np.full(len(P), parte.clase))
                ocultas.append(np.full(len(P), parte.nombre in SIN_SOMBRA))
                vs.append(p2); ns.append(n2); uvs.append(uv); ts.append(t2 + base)
                pesos.append((base, len(P), w2))
                mats += [parte.mat] * len(t2)
                noms += [parte.nombre + ("_i" if esp else "")] * len(t2)
                base += len(P)
    return dict(v=np.concatenate(vs), n=np.concatenate(ns), uv=np.concatenate(uvs), t=np.concatenate(ts), pesos=pesos, mats=mats, noms=noms, clase=np.concatenate(clases), sin_sombra=np.concatenate(ocultas))


if __name__ == "__main__":
    r, d = repartir()
    print("texeles por unidad:", d, "ocupación: %.0f %%" % (100 * sum(a * b for _, _, a, b in r.values()) / TAM ** 2))
    for n in ("cerca", "lejos"):
        m = generar(n, r)
        cu = {}
        for x in m["noms"]:
            cu[x] = cu.get(x, 0) + 1
        print(n, len(m["t"]), "triángulos", len(m["v"]), "vértices", cu)
