"""La caravana: un camello cargado, esculpido con la misma arcilla que el del retrato (escultura.py) y con la misma cabeza (camello_cabeza.py): tienen que ser el mismo animal.

El dibujo es CARAVAN.SPR (la caravana no tiene lámina): un camello pardo, con el cuello largo; a cada lado, dos fardos grandes del color del reino y, debajo, un rollo claro tan
largo como el lomo. Todo lo demás (la alfombra, los palos, las sogas, la olla, el odre, la jáquima) es lo que hace falta para que esa carga se sostenga.

Tres mallas (cerca, juego y lejos) y un mapa propio de 1792. La lana es de dos clases: los mechones pegados al cuerpo van pintados y en el relieve (Lana); los que se despegan del contorno son
cartas recortadas (cartas()). Lo que lleva el color del reino lo dice el alfa del mapa: ver caravana.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os

import numpy as np
from mathutils.kdtree import KDTree

import camello_cabeza as C
import escultura as S
import taller_unidad as T
from escultura import M, fractal, lomos, mezcla, paso_suave

S.LADO = 896 if S.BORRADOR else 1792
azar = np.random.RandomState(8)
v3 = lambda *a: np.array(a, float)

# ---------- medidas (x, y, z): mira al sur, o sea a -Y
# el lomo, de la cola al pecho: (y, z, radio)
TRONCO = [(.385, .672, .075), (.33, .688, .118), (.24, .706, .146), (.12, .712, .163), (-.02, .706, .170), (-.15, .698, .166), (-.26, .684, .146), (-.33, .668, .112)]
# el cuello, en U: sale bajo del pecho, sube derecho y llega por atrás de la quijada: (y, z, radio)
CUELLO = [(-.20, .690, .145), (-.33, .650, .134), (-.45, .626, .120), (-.565, .636, .106), (-.655, .690, .094), (-.705, .775, .080), (-.722, .870, .066), (-.718, .955, .054), (-.702, 1.025, .047)]
LARGO, NUCA, BAJA = .264, (-.664, 1.074), math.radians(7)          # la cabeza: su largo, dónde queda la nuca (y, z) y cuántos grados baja el hocico: casi horizontal
# cada pata: su eje, de arriba a abajo (y, z, medio ancho, para adelante, para atrás), y sus tres articulaciones (y, z)
PATA_D = [(-.225, .690, .050, .088, .092), (-.215, .590, .058, .084, .090), (-.205, .490, .050, .062, .066), (-.214, .390, .040, .044, .047), (-.222, .318, .036, .039, .036),
          (-.224, .272, .033, .038, .033), (-.219, .215, .023, .026, .027), (-.215, .130, .021, .023, .025), (-.215, .080, .028, .029, .031), (-.222, .045, .030, .034, .030)]
PATA_T = [(.265, .710, .050, .098, .100), (.245, .610, .064, .108, .104), (.228, .515, .055, .082, .086), (.255, .420, .041, .050, .052), (.298, .340, .030, .033, .036),
          (.308, .300, .029, .031, .034), (.298, .235, .022, .025, .026), (.286, .140, .021, .024, .025), (.279, .080, .027, .029, .030), (.270, .045, .029, .034, .029)]
JUNTAS = {"d": ((-.212, .580), (-.224, .292), (-.215, .078)), "t": ((.245, .610), (.308, .310), (.280, .078))}
SEPARA = {"d": .098, "t": .092}                     # del medio, en x
PASO, APOYO, ALZA = .84, .62, .085                  # lo que avanza en una vuelta, qué parte de ella apoya cada pie, y cuánto lo levanta
CARGA_Z = .90                                        # de dónde cuelga la carga

HUESOS = {"tronco": ((0, .02, .66), None), "cuello": ((0, -.30, .67), "tronco"), "nuca": ((0, -.60, .80), "cuello"), "cabeza": ((0, -.700, 1.030), "nuca"),
          "cola": ((0, .405, .70), "tronco"), "carga_i": ((.10, 0, CARGA_Z), "tronco"), "carga_d": ((-.10, 0, CARGA_Z), "tronco")}
for p in "dt":
    for l, s in (("i", 1), ("d", -1)):                # pata_di: delantera izquierda; pata_td: trasera derecha
        (ya, za), (yb, zb), (yc, zc) = JUNTAS[p]
        x = s * SEPARA[p]
        HUESOS |= {f"pata_{p}{l}": ((x, ya, za), "tronco"), f"cana_{p}{l}": ((x, yb, zb), f"pata_{p}{l}"), f"pie_{p}{l}": ((x, yc, zc), f"cana_{p}{l}")}


# ---------- la cabeza, en su propia medida: x de la nuca (0) al labio (1), y al costado +X, z para arriba desde el ojo
_c, _s = math.cos(BAJA), math.sin(BAJA)
GIRA = np.array([[0, 1, 0], [-_c, 0, -_s], [-_s, 0, _c]], float)       # sus columnas: adelante, al costado, arriba


def H(x, y, z):
    return v3(0, *NUCA) + GIRA @ (v3(x, y, z) * LARGO)


def de_cabeza(P):
    return (P - v3(0, *NUCA)) @ GIRA / LARGO


# ---------- con qué hueso se mueve cada punto
NOMBRES = list(HUESOS)
_n = {h: i for i, h in enumerate(NOMBRES)}


def _cuatro(W):
    """Los cuatro que más pesan."""
    k = np.sort(W, 1)[:, -4][:, None]
    W = np.where(W >= np.maximum(k, .01), W, 0)
    return NOMBRES, W / W.sum(1, keepdims=True)


def _del_cuello(P):
    """El cuello es de goma: del tronco al cuello, a la nuca y a la cabeza."""
    y, z = P[:, 1], P[:, 2]
    W = np.zeros((len(P), len(NOMBRES)))
    a = paso_suave(-.24, -.40, y)
    b = paso_suave(.70, .92, z) * paso_suave(-.50, -.60, y)
    c = paso_suave(.975, 1.045, z) * paso_suave(-.60, -.66, y)
    W[:, _n["tronco"]], W[:, _n["cuello"]], W[:, _n["nuca"]], W[:, _n["cabeza"]] = 1 - a, a * (1 - b), a * b * (1 - c), a * b * c
    return W


def pesos(P):
    """El cuerpo entero: cada pata donde está su eje, la cola, y lo demás según el cuello."""
    x, y, z = P.T
    W = _del_cuello(P)
    for p, eje in (("d", PATA_D), ("t", PATA_T)):
        e = np.array(eje)[::-1]
        cy, w, r = (np.interp(z, e[:, 1], q) for q in (e[:, 0], e[:, 2], (e[:, 3] + e[:, 4]) / 2))
        (_, za), (_, zb), (_, zc) = JUNTAS[p]
        for l, s in (("i", 1), ("d", -1)):
            d = np.hypot((x - s * SEPARA[p]) / w, (y - cy) / r)
            suya = (x * s > 0) & ((y < .02) if p == "d" else (y >= .02))
            m = suya * np.maximum(paso_suave(1.7, .9, d), paso_suave(.535, .47, z))
            a = paso_suave(za + .10, za - .05, z) * m
            b, c = paso_suave(zb + .040, zb - .040, z), paso_suave(zc + .022, zc - .014, z)
            W *= (1 - a)[:, None]
            W[:, _n[f"pata_{p}{l}"]], W[:, _n[f"cana_{p}{l}"]], W[:, _n[f"pie_{p}{l}"]] = a * (1 - b), a * b * (1 - c), a * b * c
    k = paso_suave(.400, .432, y) * (np.abs(x) < .045) * (z < .715)
    W *= (1 - k)[:, None]
    W[:, _n["cola"]] += k
    return _cuatro(W)


def pesos_cabeza(P):
    """El cráneo, duro; la garganta, con el cuello."""
    x, _, z = de_cabeza(P).T
    r = np.maximum(paso_suave(-.44, -.27, z) * paso_suave(-.14, .02, x), paso_suave(.48, .62, x))[:, None]
    W = _del_cuello(P) * (1 - r)
    W[:, _n["cabeza"]] += r[:, 0]
    return _cuatro(W)


def fijo(punto, f=pesos):
    """Todo junto, con los huesos de ese punto."""
    return lambda P: (NOMBRES, np.repeat(f(np.asarray(punto, float)[None])[1], len(P), 0))


# ---------- la forma
def _lado(s, y, z, x=0):
    return v3(s * x, y, z)


def poner_cuello(A):
    """El cuello con su garganta y su crin: dos lomos de lana todo a lo largo. Lo esculpen igual el cuerpo y la cabeza, que se cortan bajo la correa del cencerro: por eso no se nota."""
    A.curva([v3(0, y, z) for y, z, _ in CUELLO], [r for *_, r in CUELLO], .06, chato=((1, 0, 0), .84), tramos=32)
    eje = S.suave([v3(0, y, z) for y, z, _ in CUELLO], 24)
    r = S.suave([q for *_, q in CUELLO], 24)
    t = M.unidad(np.gradient(eje, axis=0))
    abajo = np.stack([t[:, 0], -t[:, 2], t[:, 1]], 1)                     # el lado de la garganta
    A.curva(list((eje + abajo * (r * .80)[:, None])[4:24]), list(np.interp(np.linspace(0, 1, 20), [0, .3, .7, 1], [.022, .046, .036, .026])), .05, chato=((1, 0, 0), .8), tramos=24)
    A.curva(list((eje - abajo * (r * .84)[:, None])[6:24]), list(np.interp(np.linspace(0, 1, 18), [0, .4, 1], [.018, .028, .026])), .045, chato=((1, 0, 0), .8), tramos=24)


def ondula(A):
    A.relieve(lambda P: .0040 * fractal(P, (11, 11, 8), 3, 4) * paso_suave(.42, .60, P[:, 2]) * paso_suave(.98, .92, P[:, 2] - 9 * (P[:, 1] > -.5)), .02)


COLLAR, COLLAR_T = v3(0, -.700, .775), M.unidad(v3(0, -.28, .96)[None])[0]          # por dónde pasa la correa del cencerro, y para dónde sube ahí el cuello


def cortar(p, planos):
    """Una Parte ya esculpida, cortada: de cada plano (punto, dirección, dónde vale) se va lo que queda del lado de la dirección. Sin cambiarle la forma ni las normales a lo que queda."""
    import bmesh
    V0, N0, c0 = p.HV, p.HN, p.cav
    b = bmesh.new()
    vs = [b.verts.new(v) for v in V0]
    for t in p.HT:
        b.faces.new([vs[i] for i in t])
    for punto, n, vale in planos:
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-6, plane_co=punto, plane_no=n)
        van = [f for f in b.faces if (np.array(f.calc_center_median()) - punto) @ n > 0 and vale(f.calc_center_median())]
        bmesh.ops.delete(b, geom=van, context="FACES")
    bmesh.ops.triangulate(b, faces=b.faces[:])
    b.verts.index_update()
    p.HV, p.HT = np.array([v.co[:] for v in b.verts]), np.array([[v.index for v in f.verts] for f in b.faces], int)
    b.free()
    a = KDTree(len(V0))
    for i, v in enumerate(V0):
        a.insert(v, i)
    a.balance()
    q = [a.find_n(v, 3) for v in p.HV]
    i, w = np.array([[x[1] for x in k] for k in q]), np.array([[1 / (x[2] + 1e-6) for x in k] for k in q])
    w /= w.sum(1, keepdims=True)
    p.HN, p.cav = M.unidad((N0[i] * w[..., None]).sum(1)), (c0[i] * w).sum(1)
    return p


CAE = ((-.165, -.034), (.165, .040))                  # las jorobas, blandas en la punta: cuánto se vuelca cada una, y para qué lado


def vuelca(V):
    """La forma es igual de los dos lados, y el mapa uno solo, el doble de nítido; esto, al final, la hace despareja."""
    V = np.array(V, float)
    for y, cae in CAE:
        V[:, 0] += cae * paso_suave(.90, 1.09, V[:, 2]) * paso_suave(.16, .11, np.abs(V[:, 1] - y))
    return V


def esculpir_cuerpo(solo_tronco=False):
    A = S.Arcilla((-.235, -.85, -.014), (.235, .49, 1.09), .0038)
    A.curva([v3(0, y, z) for y, z, _ in TRONCO], [r for *_, r in TRONCO], .02, chato=((1, 0, 0), 1.02))
    if solo_tronco:
        return A
    poner_cuello(A)
    # las jorobas: anchas de abajo y redondas arriba. La punta caída para un lado la pone vuelca()
    for y, cae, alto in ((-.165, 0, 1.062), (.165, 0, 1.045)):
        A.curva([(0, y, .770), (cae * .2, y, .868), (cae * .6, y - .004, .945), (cae, y - .010, alto - .060)], [.130, .116, .094, .062], .07, chato=((1, 0, 0), .84))
        A.bola((cae * 1.5, y - .014, alto - .058), (.044, .050, .040), .045)
    A.bola((0, -.215, .565), (.060, .095, .050), .06)                      # el pecho, con su callo
    for s in (1, -1):
        A.bola((s * .100, -.235, .650), (.066, .092, .118), .07)          # el hombro
        A.bola((s * .100, .262, .655), (.066, .112, .125), .07)           # el anca
        A.bola((s * .096, .225, .545), (.052, .078, .090), .05)           # el muslo
        A.bola((s * .094, -.202, .470), (.043, .056, .075), .04)          # el antebrazo
        for p, eje in (("d", PATA_D), ("t", PATA_T)):
            x0 = SEPARA[p]
            q = [_lado(s, y + (b - a) / 2, z, x0 - .004 * k / 9) for k, (y, z, w, a, b) in enumerate(eje)]
            g = [(a + b) / 2 for _, _, w, a, b in eje]
            A.curva(q[:5], g[:5], .035, chato=((1, 0, 0), .74))
            A.curva(q[3:], g[3:], .012, chato=((1, 0, 0), .90), tramos=24)
            (_, _), (yb, zb), (yc, zc) = JUNTAS[p]
            x = x0 - .003
            if p == "d":                                                    # la rodilla: ancha, chata adelante, con el callo
                A.bola(_lado(s, yb - .004, zb + .004, x), (.039, .038, .046), .018)
                A.bola(_lado(s, yb - .037, zb - .004, x), (.026, .010, .032), .010)
            else:                                                           # el corvejón, con su punta para atrás, y nada en la babilla: un callo ahí, con tan pocos triángulos, salía como una placa
                A.bola(_lado(s, yb - .002, zb - .006, x), (.031, .036, .042), .016)
                A.bola(_lado(s, yb + .030, zb + .016, x), (.014, .016, .032), .018)
            for d in (-1, 1):                                               # el surco entre el hueso y el tendón
                A.curva([_lado(s, yc + (yb - yc) * f + .010, zc + (zb - zc) * f, x + d * .023) for f in (.25, .5, .75)], [.005, .007, .005], .012, saca=True)
            A.bola(_lado(s, yc + .002, zc + .004, x), (.026, .028, .026), .022)      # el nudo
            # el pie: una almohadilla ancha y dos dedos que se abren, con su uña
            c = yc - .020
            A.bola(_lado(s, c + .012, .020, x), (.038, .050, .028), .034)
            for d in (-1, 1):
                A.bola(_lado(s, c - .034, .019, x + d * .021), (.025, .043, .023), .010, g=S.giro(z=s * d * 9))
                A.bola(_lado(s, c - .074, .016, x + d * .027), (.012, .013, .011), .007)
            A.curva([_lado(s, c - .085, .030, x), _lado(s, c - .045, .034, x), _lado(s, c - .015, .042, x)], [.006, .005, .002], .010, saca=True)
    A.curva([(0, .385, .715), (0, .432, .665), (0, .446, .570), (0, .448, .470)], [.022, .017, .013, .010], .02)       # la cola, con su mechón
    A.curva([(0, .448, .490), (0, .450, .430), (0, .449, .370)], [.010, .020, .007], .012)
    A.caja((0, 0, -.06), (.4, .9, .06), saca=True)
    ondula(A)
    return A


NARINA = []


def ancho_narina(n):
    """De punta a punta: fina adelante, más abierta atrás."""
    t = np.linspace(0, 1, n)
    return .0028 + .0072 * np.sin(math.pi * t ** .75) ** .8


def a_la_narina(q):
    """Cuánto falta, en el espacio y no de costado, para la ranura del ollar; en largos de cabeza. Cero o menos: adentro."""
    c, w = S.suave(NARINA[0], 60), ancho_narina(61)
    p = np.stack([q[:, 0], np.abs(q[:, 1]), q[:, 2]], 1)
    return np.concatenate([(np.sqrt(((p[a:a + 20000, None] - c[None]) ** 2).sum(-1)) - w).min(1) for a in range(0, len(p), 20000)])


def esculpir_cabeza():
    """Los mismos bultos del retrato (arte/interfaz/retratos/caravana.py), a su tamaño."""
    lo, hi = H(1.10, 0, -.42), H(-.22, 0, .36)
    A = S.Arcilla((-.115, lo[1], .715), (.115, -.560, max(lo[2], hi[2]) + .02), .0018)
    poner_cuello(A)

    def bola(c, r, k=.03, y=0, z=0, saca=False):
        for s in (-1, 1) if c[1] else (1,):
            A.bola(H(c[0], s * c[1], c[2]), np.array(r) * LARGO, k * LARGO, g=GIRA @ S.giro(z=s * z, y=y), saca=saca)

    def curva(pts, r, k=.02, saca=False):
        for s in (-1, 1) if any(p[1] for p in pts) else (1,):
            A.curva([H(p[0], s * p[1], p[2]) for p in pts], np.array(r) * LARGO, k * LARGO, saca)
    xs = np.linspace(0, .985, 200)
    t = np.array([C.corte(x) for x in xs])

    def perfil(P):
        q = de_cabeza(P)
        x = np.clip(q[..., 0], 0, .985)
        arriba, abajo, ancho, medio = (np.interp(x, xs, t[:, k]) for k in range(4))
        v = q[..., 2] - medio
        alto = np.where(v > 0, arriba - medio, medio - abajo)
        fuera = np.maximum(np.maximum(q[..., 0] - .985, -q[..., 0]), 0) / .030
        e = np.where(v > 0, 2.0 + .3 * paso_suave(.6, .8, x), 2.3)
        k0 = ((np.abs(q[..., 1]) / ancho) ** e + (np.abs(v) / alto) ** e + fuera ** 2) ** (1 / e)
        return (k0 - 1) * np.minimum(ancho, alto) * LARGO * .8
    A.pone(perfil, A.o, A.o + A.n * A.paso, .035 * LARGO)
    bola((.05, 0, -.02), (.14, .125, .13), .06)                                                    # la nuca, que se mete en la crin
    bola((.430, 0, .070), (.200, .120, .092), .08)
    bola((.490, .150, .074), (.100, .056, .044), .06, z=-14)
    bola((.330, .120, -.150), (.150, .080, .130), .06)
    curva([(.400, .196, -.075), (.520, .182, -.095), (.640, .148, -.105)], [.030, .028, .014], .05)
    bola((.665, .160, -.020), (.080, .022, .040), .05, saca=True)
    # el labio de arriba, en dos mitades gordas que cuelgan sobre el de abajo, flojo
    bola((.900, .058, -.045), (.078, .066, .062), .035)
    bola((.950, .045, -.096), (.054, .050, .078), .025, y=-12)
    bola((.868, 0, -.172), (.092, .090, .048), .030, y=12)
    bola((.925, 0, -.204), (.052, .062, .038), .022, y=24)
    curva([(.968, 0, .005), (1.006, 0, -.045), (1.004, 0, -.100), (.978, 0, -.135)], [.006, .013, .014, .010], .012, saca=True)
    curva([(1.005, .0, -.155), (.985, .055, -.156), (.945, .100, -.143), (.900, .126, -.120), (.860, .134, -.103), (.825, .134, -.092), (.800, .132, -.086)], [.026, .023, .016, .011, .008, .006, .004], .012, saca=True)
    bola((.788, .130, -.084), (.022, .016, .030), .02)
    # el ollar: una ranura fina, justo en la piel, con el pliegue de arriba como un párpado. Por dónde pasa queda en NARINA, y pinta_cabeza() oscurece eso mismo: pintada aparte, de costado, se corría
    def en_la_piel(sube, hunde):
        q = S.suave([(a, c) for a, _, c in C.OLLAR], 14) + np.stack([np.zeros(15), .007 * np.sin(np.linspace(0, 2 * math.pi, 15))], 1)      # apenas en ese
        y = np.linspace(.26, .02, 500)
        r = []
        for x, z in q:
            d = A.mide(np.array([H(x, t, z + sube) for t in y]))
            r.append((x, y[(d < 0).argmax()] - hunde, z + sube))
        return S.suave(np.array(r)[[0, 3, 7, 11, 14]], 14)
    curva(list(en_la_piel(.021, .003)), list(.004 + .014 * np.sin(np.linspace(0, math.pi, 15))), .014)
    curva(list(en_la_piel(-.020, .006)), list(.003 + .008 * np.sin(np.linspace(0, math.pi, 15))), .014)
    raja = en_la_piel(0, .002)
    curva(list(raja), list(ancho_narina(15) + .001), .004, saca=True)
    NARINA[:] = [raja]
    # el ojo y sus párpados: el de arriba, pesado
    x, y, z = C.OJO
    bola((x, y + .012, z), (.058, .038, .044), .02, saca=True)
    curva([(x - .072, y - .006, z - .006), (x - .040, y + .022, z + .025), (x + .006, y + .031, z + .024), (x + .050, y + .011, z + .012), (x + .072, y - .014, z - .014)], [.012, .020, .024, .018, .009], .012)
    curva([(x - .072, y - .006, z - .006), (x - .034, y + .016, z - .038), (x + .012, y + .017, z - .044), (x + .072, y - .014, z - .014)], [.009, .013, .013, .009], .012)
    # la lana: el copete, apoyado en el cráneo, las patillas y la barba de la quijada
    bola((.215, 0, .150), (.170, .110, .075), .05)
    bola((.360, 0, .172), (.110, .078, .050), .05)
    bola((.150, .105, -.200), (.120, .070, .130), .06)
    curva([(.590, 0, -.262), (.480, 0, -.330), (.360, 0, -.400), (.300, 0, -.520)], [.040, .080, .115, .130], .13)      # de la quijada a la garganta, llena de lana: un pliegue hondo salía liso y oscuro
    bola((.330, .110, -.330), (.130, .075, .120), .12)
    bola((.230, .110, -.450), (.130, .080, .130), .12)
    for s in (-1, 1):                                                                              # las orejas: en hoja, con el borde fino, abiertas para adelante y afuera
        a, b = H(.180, s * .125, .085), H(.040, s * .235, .225)
        u = M.unidad((b - a)[None])[0]
        cara = GIRA @ v3(.80, s * .60, .10)
        cara = M.unidad((cara - u * (cara @ u))[None])[0]
        en = lambda f, q=0: a + (b - a) * f + cara * q * LARGO
        A.curva([en(0), en(.35), en(.72), en(1)], np.array([.040, .066, .058, .022]) * LARGO, .012 * LARGO, chato=(cara, .50))
        A.curva([en(.22, .040), en(.45, .038), en(.72, .034), en(.92, .026)], np.array([.016, .046, .040, .012]) * LARGO, .006 * LARGO, saca=True, chato=(cara, .72))
    ondula(A)
    return A


# ---------- la lana: mechones encimados como tejas, con sus hebras, que salen en el relieve y en el color
def campo(cae, P, N):
    """Para dónde cae el pelo, sobre la piel: parejo por zonas, con remolinos anchos. Nunca mechón por mechón: eso lo hacía parecer paja."""
    c = cae(P, N) + v3(.16, 0, 0)
    d = M.unidad(c - N * (c * N).sum(1, keepdims=True) + 1e-6)
    a = .34 * fractal(P, 5, 2, 11) + .30 * fractal(P, 17, 2, 12)
    return d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]


class Lana:
    """Mechones repartidos por la piel. cae(P, N) -> para dónde; mide(P) -> (largo, medio ancho). Cada punto mira los que lo tapan: gana el de más arriba.
    Cada uno: raíz hundida y oscura, punta clara y despareja que tapa la raíz del de abajo, y hebras a lo largo que se juntan hacia la punta."""
    K = (40, 24)

    def __init__(s, V, F, N, cae, mide, tapa=9.0, sem=1):
        r = np.random.RandomState(sem)
        a = .5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
        L, W = mide(V[F].mean(1))
        q = a * tapa / (L * W)
        k = r.choice(len(F), int(q.sum()), p=q / q.sum())
        b = r.dirichlet((1, 1, 1), len(k))[..., None]
        s.P, s.N = (V[F[k]] * b).sum(1), M.unidad((N[F[k]] * b).sum(1))
        s.L, s.W = mide(s.P)
        s.L, s.W = s.L * r.uniform(.75, 1.3, len(k)), s.W * r.uniform(.7, 1.35, len(k))
        d = campo(cae, s.P, s.N) + r.normal(size=(len(k), 3)) * .085
        s.D = M.unidad(d - s.N * (d * s.N).sum(1, keepdims=True))
        s.X = np.cross(s.D, s.N)
        s.azar = r.uniform(size=(len(k), 4))
        s.cae, s.mide = cae, mide
        # los largos y los cortos se buscan aparte: donde se juntan, los cortos son tantos que llenaban la cuenta, ninguno largo entraba, y quedaba una mancha pelada (la de la quijada)
        s.arboles = []
        for son, k in ((s.L > .026, s.K[0]), (s.L <= .026, s.K[1])):
            son = np.nonzero(son)[0]
            if len(son) >= k:
                a = KDTree(len(son))
                for i in son:
                    a.insert(s.P[i], int(i))
                a.balance()
                s.arboles.append((a, k))

    def mira(s, P, N):
        """-> alto(P'), y para pintar: el tono de cada punto y cuánto falta para la punta del mechón que se ve."""
        L, _ = s.mide(P)
        atras = P - campo(s.cae, P, N) * (L * .45)[:, None]
        q = np.concatenate([np.array([[i for _, i, _ in a.find_n(p, k)] for p in atras]) for a, k in s.arboles], 1)

        def ver(P1, todo=False):
            h, tono, punta = np.empty(len(P1)), np.empty(len(P1)), np.empty(len(P1))
            for a in range(0, len(P1), 40000):
                z = slice(a, a + 40000)
                i = q[z]
                d = P1[z][:, None] - s.P[i]
                t = (d * s.D[i]).sum(-1) / s.L[i]
                a0, a1, a2, a3 = (s.azar[i, j] for j in range(4))
                fase = a0 * 6.28
                x = (d * s.X[i]).sum(-1) / s.W[i] + (.35 + .55 * a3) * (np.sin(fase + 3.4 * t) - np.sin(fase)) * np.clip(t, 0, 1)
                u = x / (np.clip(1.04 - t, 0, 1) ** .45 * paso_suave(-.25, .12, t) + 1e-3)          # de -1 a 1 a lo ancho: las hebras se juntan en la punta
                fina = np.sin(u * 13 + a1 * 40 + 2.5 * np.sin(3 * t + fase)) + .9 * np.sin(u * 23 + a2 * 60 - 2.2 * np.sin(2.4 * t + fase))
                hebra = .55 * np.sin(u * 5.2 + a0 * 30) + .62 * fina
                fin = 1 - .10 * (1 + np.sin(u * 6.5 + a2 * 50)) - .07 * fina                       # hasta dónde llega cada hebra
                va = (t > -.06) & (t < 1.03) & (np.abs(u) < 1) & (np.abs((d * s.N[i]).sum(-1)) < .5 * s.L[i])
                lomo = np.sqrt(np.clip(1 - u * u, 0, 1)) * paso_suave(fin + .04, fin - .30, t)
                sube = np.clip(t, 0, 1)
                alto = np.where(va, lomo * (.36 + .62 * sube + .26 * a1) + .070 * hebra * lomo, 0)
                w = np.exp(np.clip(alto * 13, 0, 40))
                h[z] = np.log(w.mean(1) + math.exp(3.0)) / 13
                if todo:
                    w /= w.sum(1, keepdims=True)
                    tono[z] = (w * (va * (.16 * (a2 - .5) + .135 * hebra * lomo + .10 * (lomo - .7)))).sum(1)
                    punta[z] = (w * np.where(va, sube, .30)).sum(1)
            return (h, tono, punta) if todo else h
        return ver


ARENA, CLARO, OSCURO, BARBA, CENIZA = v3(.680, .520, .355), v3(.775, .628, .458), v3(.462, .315, .195), v3(.380, .250, .150), v3(.700, .600, .505)
LANA_MEDIA = None          # el color medio de los mechones dibujados, en luz lineal: lo pone dibujar_cartas()
PELADO = v3(.520, .430, .360)


def del_cuello(P):
    """Cuánto es garganta (1) o nuca (-1) cada punto del cuello, por dónde va (0 el pecho, 1 la cabeza), y para dónde sube."""
    e = S.suave([v3(0, y, z) for y, z, _ in CUELLO], 48)
    r = S.suave([q for *_, q in CUELLO], 48)
    t = M.unidad(np.gradient(e, axis=0))
    i = np.concatenate([((P[a:a + 40000, None, 1:] - e[None, :, 1:]) ** 2).sum(-1).argmin(1) for a in range(0, len(P), 40000)])
    abajo = np.stack([t[:, 0], -t[:, 2], t[:, 1]], 1)[i]
    return ((P - e[i]) * abajo).sum(1) / r[i], i / 48, t[i]


def cae_cuerpo(P, N):
    """Del lomo para abajo y un poco para atrás; en el cuello parado, a lo largo."""
    g, u, t = del_cuello(P)
    k = (paso_suave(-.28, -.44, P[:, 1]) * paso_suave(.50, .56, P[:, 2]))[:, None]
    # en lo hondo de la U la lana cuelga; arriba baja pegada al cuello
    baja = -t * np.clip(t[:, 2:], .12, 1) ** .7 + v3(0, .10, -.40) + v3(0, .25, 0) * np.clip(-g, 0, 1)[:, None]
    return k * M.unidad(baja) + (1 - k) * v3(0, .30, -1.0)


def largo_de_lana(P):
    """De 0, el pelo corto de las patas, a 1, la lana del cuerpo. En el brazo baja casi hasta la rodilla."""
    y, z = P[:, 1], P[:, 2]
    k = np.where(y < .02, paso_suave(.34, .55, z), paso_suave(.42, .60, z))
    return np.maximum(k, paso_suave(.42, .44, y) * paso_suave(.34, .36, z))


def mide_cuerpo(P):
    z = P[:, 2]
    k = largo_de_lana(P)
    j = paso_suave(.80, 1.0, z) * (P[:, 1] > -.4)                                 # en las jorobas, más larga
    return .025 + .045 * k + .016 * j, .0040 + .0090 * k + .0015 * j


def cae_cabeza(P, N):
    q = de_cabeza(P)
    x, y, z = q[:, 0], np.abs(q[:, 1]), q[:, 2]
    copete = paso_suave(.06, .13, z) * paso_suave(.50, .42, x) * paso_suave(.16, .09, y) * paso_suave(.04, .14, x)
    b = paso_suave(-.20, -.40, z)[:, None]                # de la quijada para abajo, como el cuello
    raya = (4 * copete * (1 - copete))[:, None] * np.where(q[:, 1:2] < 0, -1.0, 1.0) * (GIRA @ v3(0, .9, 0))[None]      # donde se parte, va para el costado: si no, las dos caídas se anulaban
    return (1 - b) * ((GIRA @ v3(-1, 0, -.45))[None] + copete[:, None] * (GIRA @ v3(1.9, 0, .10))[None] + raya) + b * M.unidad(cae_cuerpo(P, N)) * 1.1


def lanudo(P):
    """De la cabeza, dónde deja de ser pelo corto."""
    x, y, z = de_cabeza(P).T
    k = paso_suave(.47, .20, x + .10 * fractal(P, 40, 2, 2))
    k = np.maximum(k, paso_suave(.50, .44, x) * paso_suave(.14, .165, z))
    z = z + .13 * fractal(P, 30, 2, 6)                    # el borde de la lana, desparejo
    return np.maximum(k, np.maximum(paso_suave(-.19, -.31, z) * paso_suave(.66, .50, x), paso_suave(-.34, -.42, z)))


def mide_cabeza(P):
    """En el cuello, lo mismo que el cuerpo; en la cara, pelo corto."""
    k, b = lanudo(P), paso_suave(-.20, -.46, de_cabeza(P)[:, 2])
    return .0085 + .040 * k + .0215 * b * k, .0021 + .0068 * k + .0041 * b * k


# ---------- los colores
def color_cuerpo(P):
    """El color de la lana en cada lugar, sin los mechones: lo usan la piel y las cartas."""
    x, y, z = P.T
    g, u, _ = del_cuello(P)
    m = fractal(P, 7, 3, 2)
    c = np.tile(ARENA, (len(P), 1))
    c = mezcla(c, CLARO, np.clip(.25 + .7 * m, 0, .6) * paso_suave(.55, .75, z))
    cuello = paso_suave(-.30, -.50, y) * paso_suave(.48, .54, z)
    # el pecho y las ancas, lana más oscura, como en el dibujo
    pecho = paso_suave(-.10, -.28, y + .10 * m) * paso_suave(.84, .68, z + .08 * m) * (1 - cuello)
    anca = paso_suave(.10, .30, y + .10 * m) * paso_suave(.86, .72, z + .08 * m)
    c = mezcla(c, OSCURO, .46 * np.maximum(pecho, anca) * paso_suave(.36, .50, z + .06 * m))
    c = mezcla(c, BARBA, np.clip(cuello * paso_suave(-.15, .85, g + .35 * m) * paso_suave(.06, .30, u), 0, .92))
    c = mezcla(c, OSCURO, .46 * cuello * paso_suave(-.45, -1.10, g + .2 * m))
    c = mezcla(c, OSCURO * 1.06, .80 * paso_suave(.90, 1.02, z + .06 * m) * (y > -.40))                    # la punta de las jorobas
    c = mezcla(c, CLARO, .22 * paso_suave(.46, .30, z))                                                # las patas, más claras
    return mezcla(c, BARBA, paso_suave(.415, .435, y) * paso_suave(.50, .44, z) * (z > .33) * .9)    # la punta de la cola


def gajos(lana, P, N):
    """La otra escala: los mechones grandes, de un palmo, en que se junta la lana. -> cuánto aclaran, de -.5 a .5, y su alto(P')."""
    ver = lana.mira(P, N)
    h, _, punta = ver(P, True)
    return (punta - .50) - .55 * paso_suave(.66, .34, h), ver


TIRA, HUECO, GAJO = .46, .18, .50          # cuánto se aclara el mechón de la raíz a la punta, y cuánto se oscurece entre uno y otro
CURVAS = {}                     # por dónde pasan las correas: se pintan debajo, para el nivel de lejos, donde ya no están


def ata(c, P, cuales):
    for q, ancho in cuales:
        q = S.suave(q, 8 * (len(q) - 1))
        d = np.concatenate([np.sqrt(((P[a:a + 20000, None] - q[None]) ** 2).sum(-1).min(1)) for a in range(0, len(P), 20000)])
        c = mezcla(c, v3(.37, .215, .135), paso_suave(ancho * 1.15, ancho * .8, d))
    return c


def pinta_cuerpo(lana, grande):
    def pinta(P, N, cav, ao):
        gajo, ver2 = gajos(grande, P, N)
        ver = lana.mira(P, N)
        h, tono, punta = ver(P, True)
        x, y, z = P.T
        m = fractal(P, 7, 3, 2)
        lanoso = largo_de_lana(P)
        arriba = 1 - .15 * paso_suave(.70, .96, N[:, 2])                        # en la punta de la joroba nacen todos los mechones: ahí todo sería raíz oscura
        c = color_cuerpo(P)
        # lo pelado: callos de la rodilla y del pecho, y los pies
        callo = np.zeros(len(P))
        for q, r in ((v3(.095, -.263, .288), .030), (v3(0, -.215, .512), .050)):
            callo = np.maximum(callo, paso_suave(r * 1.15, r * .7, np.linalg.norm(np.stack([np.abs(x), y, z], 1) - q, axis=1) + .004 * m))
        pie = paso_suave(.040, .018, z + .006 * m)
        c = mezcla(c, PELADO, np.maximum(.85 * callo, .55 * pie))
        una = paso_suave(.0165, .0125, np.linalg.norm((np.stack([np.abs(np.abs(x) - np.where(y < 0, .095, .089)) - .027, y - np.where(y < 0, -.312, -.312 + .497), z - .016], 1)), axis=1))
        c = mezcla(c, v3(.20, .155, .12), una)
        pelo = 1 - np.maximum(callo, una)
        c = c * (1 + pelo * (tono + TIRA * arriba * (punta - .52) * (.80 + .20 * lanoso)) + .06 * m)[:, None]
        c = c * (1 + GAJO * arriba * gajo * (.55 + .45 * lanoso) * pelo)[:, None] ** v3(.75, 1.0, 1.20)          # la sombra de la lana es parda, no gris
        c = c * (1 - HUECO * lanoso * paso_suave(.62, .30, h))[:, None]                                 # entre mechón y mechón
        c = c * np.clip(1 + .07 * cav, .86, 1.08)[:, None]
        c = ata(c, P, [(CURVAS["collar"], .0085)])
        ao = np.maximum(ao, .62 * paso_suave(.60, .45, z))                                              # lo que una pata le tapa a la otra ya lo hace la sombra
        W = mide_cuerpo(P)[1] / .013                                           # el relieve, según lo ancho del mechón
        hondo = .0004 + .0036 * W
        gr = lambda q: (ver(q) * hondo + ver2(q) * .0052 * W * lanoso) * pelo + callo * .0009 * lomos(q, 150, 2, 3)
        return dict(color=c, rug=.93 - .15 * una, alto=gr, ao=np.clip(ao * (1 - .22 * lanoso * paso_suave(.62, .30, h)), 0, 1))
    return pinta


def color_cabeza(P):
    """El arena de la cara, que se hace ceniza en el hocico, y la lana del copete y la barba. Donde empieza el cuello, el color del cuello."""
    q = de_cabeza(P)
    x, y, z = q[:, 0], np.abs(q[:, 1]), q[:, 2]
    gde = fractal(P, 26, 3, 3)
    k = lanudo(P)
    c = mezcla(ARENA * 1.03, CENIZA, paso_suave(*C.CENIZA, x + .05 * gde))
    c = mezcla(c, OSCURO, .34 * k * paso_suave(.02, .15, z + .05 * gde) * paso_suave(.20, .08, y + .04 * gde))
    c = mezcla(c, BARBA, .45 * k * paso_suave(-.20, -.50, z + .10 * gde) * paso_suave(.10, .30, x))
    return mezcla(c, color_cuerpo(P), k * np.maximum(paso_suave(.26, .10, x) * paso_suave(.0, -.16, z), paso_suave(-.26, -.66, z + .10 * gde)))


def pinta_cabeza(lana, grande):
    def pinta(P, N, cav, ao):
        gajo, ver2 = gajos(grande, P, N)
        ver = lana.mira(P, N)
        h, tono, punta = ver(P, True)
        q = de_cabeza(P)
        x, y, z = q[:, 0], np.abs(q[:, 1]), q[:, 2]
        gde, med = fractal(P, 26, 3, 3), fractal(P, 70, 2, 5)
        k = lanudo(P)
        ceniza = paso_suave(*C.CENIZA, x + .05 * gde)
        c = color_cabeza(P)
        costado = paso_suave(.05, .09, y)
        ojo = C.al_ojo(x, z)
        c = mezcla(c, v3(.40, .275, .19), .66 * paso_suave(C.OJERA[1], C.OJERA[0], ojo + .03 * gde) * costado * paso_suave(.66, .57, x))
        c = mezcla(c, v3(.19, .125, .09), paso_suave(.058, .046, ojo) * costado)
        lagrimal = np.hypot((x - .60) / 2.4, z + .055 + .35 * (x - .60))
        c = mezcla(c, v3(.38, .27, .20), .5 * paso_suave(.030, .008, lagrimal) * costado)
        o = a_la_narina(q)
        c = mezcla(c, v3(.42, .33, .275), .45 * paso_suave(.028, .004, o))
        c = mezcla(c, v3(.022, .014, .013), paso_suave(.0035, -.0015, o))
        ao = ao * (1 - .85 * paso_suave(.003, -.002, o))
        bx, bz = zip((.800, -.086), (.825, -.092), (.860, -.103), (.900, -.120), (.945, -.143), (.985, -.156), (1.005, -.155))
        d = z - np.interp(x, bx, bz)
        largo = paso_suave(.785, .83, x)
        c = mezcla(c, v3(.43, .335, .285), .6 * largo * paso_suave(.040, .006, np.abs(d + .006)))
        c = mezcla(c, v3(.085, .052, .045), largo * paso_suave(.012, .004, np.abs(d)))
        labio = paso_suave(.72, .82, x) * paso_suave(.085, .03, np.abs(d))
        c = c * (1 + .055 * np.sin(x * 150 + 5 * med + d * 40) * labio)[:, None]
        c = mezcla(c, v3(.27, .18, .145), .7 * paso_suave(.014, .004, y) * paso_suave(.94, .97, x) * (z > -.14))      # el labio de arriba, partido
        # el hueco de la oreja, y su pelusa
        a, b = v3(.180, .125, .085), v3(.040, .235, .225)
        p3 = np.stack([x, y, z], 1)
        t = ((p3 - a) @ (b - a)) / ((b - a) @ (b - a))
        lejos = np.linalg.norm(p3 - a - np.clip(t, 0, 1)[:, None] * (b - a), axis=1)
        oreja = paso_suave(.075, .060, lejos) * paso_suave(.12, .30, t)
        c = mezcla(c, ARENA, oreja)
        c = mezcla(c, v3(.36, .24, .175), .85 * oreja * paso_suave(.25, .7, N @ (GIRA @ v3(.80, .60, .10))) * paso_suave(.058, .036, lejos))
        k = k * (1 - .75 * oreja)
        pelo = 1 - np.maximum.reduce([paso_suave(.10, .065, ojo) * costado, paso_suave(.018, .004, o), largo * paso_suave(.020, .008, np.abs(d))])
        c = c * (1 + pelo * (tono * (.70 + .30 * k) + TIRA * (punta - .52) * (.35 + .65 * k)) + (.05 * gde + .03 * med) * (1 - k))[:, None]
        c = c * (1 + GAJO * gajo * k)[:, None] ** v3(.75, 1.0, 1.20)
        c = c * (1 - HUECO * k * paso_suave(.62, .30, h))[:, None] * np.clip(1 + .06 * cav, .86, 1.08)[:, None]
        c = ata(c, P, [(CURVAS["collar"], .0085), (CURVAS["hocico"], .0055), (CURVAS["nuca"], .0052), (CURVAS["mejilla"], .0050)])
        W = mide_cabeza(P)[1] / .013
        hondo = .0002 + .0038 * W
        return dict(color=c, rug=.93 - .28 * paso_suave(.78, .96, x) * (1 - .6 * pelo) - .06 * ceniza, alto=lambda q: (ver(q) * hondo + ver2(q) * .0052 * W * k) * pelo, ao=np.clip(np.maximum(ao, .60 * k) * (1 - .22 * k * paso_suave(.62, .30, h)), 0, 1))
    return pinta


# ---------- lo que lleva: tiras y sogas apoyadas, y lo colgado
def tira(pts, afuera, ancho, alto, cerrada=False):
    """Una correa o una soga apoyada: tres hileras de puntos, el lomo afuera y los cantos hundidos. pts ya sobre la piel; afuera = para dónde mira cada punto."""
    p, n = np.asarray(pts, float), M.unidad(np.asarray(afuera, float))
    d = M.unidad(np.roll(p, -1, 0) - np.roll(p, 1, 0) if cerrada else np.gradient(p, axis=0))
    n = M.unidad(n - d * (n * d).sum(1, keepdims=True))
    b = np.cross(d, n)
    k = len(p)
    V = np.concatenate([p - b * ancho - n * .002, p + n * alto, p + b * ancho - n * .002])
    F = []
    for i in range(k if cerrada else k - 1):
        j = (i + 1) % k
        for a in (0, k):
            F += [(a + i, a + k + i, a + k + j), (a + i, a + k + j, a + j)]
    F = np.array(F)
    c = np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]]) @ n[0]
    return V, F if c > 0 else F[:, ::-1]


def cano(pts, r, lados=5):
    """Una soga en el aire, o un palo, con las puntas tapadas."""
    p = np.asarray(pts, float)
    d = M.unidad(np.gradient(p, axis=0))
    a = np.cross(d, v3(.31, .17, .93))
    a = M.unidad(a)
    b = np.cross(d, a)
    r = np.broadcast_to(np.asarray(r, float), len(p))
    g = np.arange(lados) * 2 * math.pi / lados
    V = np.concatenate([p + (a * math.cos(q) + b * math.sin(q)) * r[:, None] for q in g] + [p[:1], p[-1:]])
    k, F = len(p), []
    for j in range(lados):
        e = (j + 1) % lados
        for i in range(k - 1):
            F += [(j * k + i, e * k + i, e * k + i + 1), (j * k + i, e * k + i + 1, j * k + i + 1)]
        F += [(lados * k, e * k, j * k), (lados * k + 1, j * k + k - 1, e * k + k - 1)]
    F = np.array(F)
    c = V[F].mean(1)
    return V, F if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[0] @ (c[0] - p[:2].mean(0))) > 0 else F[:, ::-1]


def torno(c, eje, perfil, n=9):
    """Un perfil (radio, alto) dado vuelta alrededor de un eje."""
    u = M.unidad(np.asarray(eje, float))
    a = M.unidad(np.cross(u, v3(.2, .97, .1)))
    b = np.cross(u, a)
    V = np.array([np.asarray(c) + u * z + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * r for r, z in perfil for j in range(n)])
    F = []
    for i in range(len(perfil) - 1):
        for j in range(n):
            e = (j + 1) % n
            F += [(i * n + j, i * n + e, i * n + n + e), (i * n + j, i * n + n + e, i * n + n + j)]
    return V, np.array(F)


def hasta(A, desde, dirs, aire, tope=.45, afuera=True):
    """Desde adentro de la arcilla, por cada dirección, hasta la última salida (o la primera), a «aire» de la piel."""
    o, d = np.broadcast_to(np.asarray(desde, float), np.shape(dirs)), M.unidad(np.asarray(dirs, float))
    t = np.linspace(0, tope, 700)
    m = np.stack([A.mide(o + d * k) for k in t], 1) < aire
    i = np.where(m.any(1), (len(t) - 1 - m[:, ::-1].argmax(1)) if afuera else np.maximum((~m).argmax(1) - 1, 0), 0)
    return o + d * t[np.minimum(i + 1, len(t) - 1)][:, None]


def redondo(c, medio, n=10, chato=.80):
    """Un bulto de pocos triángulos, para los niveles de lejos: cuatro vueltas a lo largo de Y, más angosta en las puntas, y las dos tapas."""
    g = np.arange(n) * 2 * math.pi / n
    e = lambda q: np.sign(q) * np.abs(q) ** .75
    V = [np.asarray(c) + np.stack([e(np.cos(g)) * medio[0] * k, g * 0 + medio[1] * y, e(np.sin(g)) * medio[2] * k], 1) for y, k in ((-1, chato * .62), (-.80, chato + (1 - chato) * .7), (.80, chato + (1 - chato) * .7), (1, chato * .62))]
    V = np.concatenate(V + [np.asarray(c)[None] - (0, medio[1] * 1.04, 0), np.asarray(c)[None] + (0, medio[1] * 1.04, 0)])
    F = []
    for i in range(3):
        for j in range(n):
            k = (j + 1) % n
            F += [(i * n + j, i * n + n + j, i * n + n + k), (i * n + j, i * n + n + k, i * n + k)]
    for j in range(n):
        k = (j + 1) % n
        F += [(4 * n, j, k), (4 * n + 1, 3 * n + k, 3 * n + j)]
    F = np.array(F)
    if (np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]]) @ (V[F[0]].mean(0) - c)) < 0:
        F = F[:, ::-1]
    return V, F


def cilindro(c, r, medio, n=8):
    """El rollo de lejos: el caño, y las dos tapas aparte, para que cada una tenga su luz."""
    g = np.arange(n) * 2 * math.pi / n
    aro = lambda y: np.asarray(c) + np.stack([np.cos(g) * r, g * 0 + y, np.sin(g) * r], 1)
    V = np.concatenate([aro(-medio), aro(medio), aro(-medio), aro(medio), [np.asarray(c) - (0, medio, 0), np.asarray(c) + (0, medio, 0)]])
    F = []
    for j in range(n):
        k = (j + 1) % n
        F += [(j, n + j, n + k), (j, n + k, k), (4 * n, 2 * n + j, 2 * n + k), (4 * n + 1, 3 * n + k, 3 * n + j)]
    F = np.array(F)
    return V, F if np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]]) @ (V[F[0]].mean(0) - c) > 0 else F[:, ::-1]


class Apoyo:
    """La malla de una Parte como va a quedar en el juego, ya achicada. Una soga puesta sobre la arcilla se hundía donde la malla corta camino."""

    def __init__(s, p):
        from mathutils.bvhtree import BVHTree
        s.V, s.F = S._achicar(S._alisar(p.HV, p.HT, p.liso) if p.liso else p.HV, p.HT, p.tris, p.cuida)
        s.a = BVHTree.FromPolygons(s.V.tolist(), s.F.tolist())

    def hasta(s, desde, dirs, aire, de=.5):
        """Desde adentro, por cada dirección, hasta afuera de todo, a «aire» de la malla."""
        r, D = [], M.unidad(np.asarray(dirs, float))
        for o, d in zip(np.broadcast_to(np.asarray(desde, float), D.shape), D):
            q = s.a.ray_cast((o + d * de).tolist(), (-d).tolist())[0]
            r.append((np.array(q) if q is not None else o + d * .05) + d * aire)
        return np.array(r)

    def afuera(s, c, P, aire):
        """Los puntos que quedaron metidos, vistos desde el eje c, se corren para afuera."""
        d = (P - c) * (1, 0, 1)
        q = s.hasta(np.where([True, False, True], c, P), d, aire)
        dentro = np.linalg.norm((q - c) * (1, 0, 1), axis=1) > np.linalg.norm(d, axis=1)
        return np.where(dentro[:, None], q, P)


def tensa(f, eje, P, aire, cerrada=False):
    """Entre dos puntos la soga va derecha: donde ese tramo se metería en la tela, se corren los dos para afuera."""
    P = np.array(P, float)
    for _ in range(3):
        Q = np.roll(P, -1, 0) if cerrada else P[1:]
        A = P if cerrada else P[:-1]
        falta = np.zeros(len(P))
        for t in (.3, .5, .7):
            m = A + (Q - A) * t
            d = (m - eje) * (1, 0, 1)
            q = f.hasta(np.where([True, False, True], eje, m), d, aire)
            e = np.maximum(np.linalg.norm((q - eje) * (1, 0, 1), axis=1) - np.linalg.norm(d, axis=1), 0)
            i = np.arange(len(A))
            np.maximum.at(falta, i, e)
            np.maximum.at(falta, (i + 1) % len(P), e)
        P = P + M.unidad((P - eje) * (1, 0, 1)) * falta[:, None] * .7
    return P


class Soga:
    """Para pintar sogas y correas: cada punto sabe por dónde de cuál va."""

    def __init__(s, curvas):
        s.C = [S.suave(c, 12 * (len(c) - 1)) for c in curvas]
        s.P = np.concatenate(s.C)
        s.T = np.concatenate([M.unidad(np.gradient(c, axis=0)) for c in s.C])
        s.S = np.concatenate([np.concatenate([[0], np.linalg.norm(np.diff(c, axis=0), axis=1).cumsum()]) + 7.3 * i for i, c in enumerate(s.C)])
        s.arbol = KDTree(len(s.P))
        for i, p in enumerate(s.P):
            s.arbol.insert(p, i)
        s.arbol.balance()

    def donde(s, P, N):
        """-> por dónde va a lo largo, y cuánto se aparta del medio, para el costado."""
        i = np.array([s.arbol.find(p)[1] for p in P])

        def f(Q):
            d = Q - s.P[i]
            return s.S[i] + (d * s.T[i]).sum(1), (d * M.unidad(np.cross(s.T[i], N))).sum(1)
        return f


CANAMO = v3(.735, .625, .450)


def pinta_soga(soga, r, color=CANAMO):
    def pinta(P, N, cav, ao):
        f = soga.donde(P, N)

        def cabo(Q):
            a, b = f(Q)
            return np.abs(np.sin(math.pi * (a / (r * 2.6) + .55 * b / r)))
        k = cabo(P)
        c = np.asarray(color) * (.62 + .46 * k ** .7 + .16 * fractal(P, 90, 3, 1) + .10 * fractal(P, 12, 2, 6))[:, None]
        return dict(color=c, rug=.92, alto=lambda q: r * .40 * cabo(q) ** .6, ao=ao)
    return pinta


def pinta_correa(soga, ancho, color=v3(.400, .235, .145)):
    def pinta(P, N, cav, ao):
        a, b = soga.donde(P, N)(P)
        b = np.abs(b) / ancho
        c = np.asarray(color) * (1 + .22 * fractal(P, 40, 4, 1) + .10 * fractal(P, 160, 2, 2))[:, None]
        c = mezcla(c, np.asarray(color) * 1.45, .55 * paso_suave(.78, .95, b))                          # el canto gastado
        c = mezcla(c, v3(.62, .47, .32), .4 * paso_suave(.10, .04, np.abs(b - .62)) * (np.sin(a * 700) > .1))      # la costura
        return dict(color=c, rug=.62 + .12 * fractal(P, 30, 2, 4), alto=lambda q: .0006 * fractal(q, 130, 3, 2), ao=ao)
    return pinta


def pinta_tela(claro, sem, sogas=()):
    """La tela gruesa del color del reino: en gris, y el alfa en cero dice que se tiñe."""
    def pinta(P, N, cav, ao):
        trama = lambda q: fractal(q, (90, 260, 90), 2, sem + 2)                      # hilos gruesos y desparejos: una trama pareja y fina hacía ondas
        gde = fractal(P, 8, 3, sem)
        gasto = paso_suave(.30, .62, fractal(P, (16, 16, 16), 4, sem + 5) + .10 * np.clip(cav, -1, 1.5)) * .30
        l = claro * (1 + .16 * gde + .10 * np.clip(cav, -1.6, 1.4) + .07 * trama(P)) * (.80 + .20 * ao)
        c = np.clip(l, .05, 1)[:, None] * v3(1.0, .985, .96)
        alfa = .5 * gasto
        if sogas:                                                                                      # debajo de cada soga, la soga: si la malla la tapa un poco, no se corta
            q = np.concatenate([x[:-1] + (x[1:] - x[:-1]) * f for x in sogas for f in np.linspace(0, .9, 10)])
            d = np.concatenate([np.sqrt(((P[a:a + 20000, None] - q[None]) ** 2).sum(-1).min(1)) for a in range(0, len(P), 20000)])
            k = paso_suave(.0070, .0052, d)
            c, alfa = mezcla(c, CANAMO * (.80 + .3 * fractal(P, 90, 2, 1))[:, None], k), np.maximum(alfa, k)
        return dict(color=c, alfa=alfa, rug=.93, alto=lambda q: .0004 * trama(q) + .0011 * fractal(q, 45, 3, sem), ao=ao)
    return pinta


def dura(nombre, malla, hueso, pinta, **k):
    """Una Parte que ya viene en pocos triángulos: sin alisar."""
    V, F = S.juntas(malla) if isinstance(malla, list) else malla
    p = S.Parte(nombre, (V, F), hueso, pinta, len(F), **k)
    p.HV = np.asarray(V, float)
    p.HN = M.normales(p.HV, p.HT)
    p.cav = p.cav * 0
    return p


def fardo(c, largo, ancho, alto, sem, ladea=0.0):
    """Un bulto de tela hinchado entre soga y soga, con los pliegues que nacen de donde lo aprietan. Devuelve la arcilla, y por dónde lo atan."""
    c = np.asarray(c, float)
    A = S.Arcilla(c - (ancho + .04, largo / 2 + .075, alto + .04), c + (ancho + .04, largo / 2 + .075, alto + .04), .0030)
    A.caja(c, (ancho * .97, largo / 2, alto * .97), min(ancho, alto) * .72, g=S.giro(x=math.degrees(math.atan2(ladea, largo / 2))))
    atado = [c[1] + largo * f for f in (-.21, .21)]

    def pliega(P):
        cerca = sum(np.exp(-((P[:, 1] - y) / .011) ** 2) for y in atado)
        lejos = sum(np.exp(-(np.abs(P[:, 1] - y) / .040)) for y in atado)
        punta = paso_suave(.62, 1.0, np.abs(P[:, 1] - c[1]) / (largo / 2))
        g = np.arctan2(P[:, 2] - c[2], P[:, 0] - c[0])
        raya = np.stack([np.cos(g) * 1.6, P[:, 1] * 3.2, np.sin(g) * 1.6], 1)                          # arrugas que cruzan la soga
        medio = np.exp(-((P[:, 2] - c[2] - (P[:, 1] - c[1]) * 2 * ladea / largo) / .012) ** 2)
        return .010 * fractal(P, 9, 2, sem) + (.0042 + .0085 * lejos + .0085 * punta) * (lomos(raya, 3.4, 2, sem) - .72) * 1.6 - .013 * cerca - .008 * medio * (P[:, 0] > c[0])
    A.relieve(pliega, .035)
    for d in (-1, 1):                                                        # la tela sobrante, anudada en la punta
        q = c + (0, d * largo * .49, d * ladea)
        A.curva([q - (0, d * .020, 0), q + (0, d * .012, .002), q + (.003, d * .030, .006)], [.040, .015, .017], .030)
        A.bola(q + (.004, d * .044, .010), (.030, .018, .024), .012)
    return A, atado


def carga(cuerpo, tronco):
    """Lo de un costado (+X), que se espeja: el rollo de lona, los dos fardos, y las sogas de las que cuelga todo."""
    partes = []
    rx, rz, r = .232, .612, .053
    ca, cb = v3(.262, -.137, .782), v3(.256, .140, .776)
    fa, ya = fardo(ca, .262, .098, .112, 3, .010)
    fb, yb = fardo(cb, .258, .102, .106, 11, -.012)
    en = dict(espejo="carga_d")
    atadas = ([], [])                                                       # se llenan más abajo
    bultos = [S.Parte("fardo_a", fa, "carga_i", pinta_tela(.55, 3, atadas[0]), 300, nitido=1.1, liso=3, minimo=50, lejos=redondo(ca, (.100, .135, .114), 8), **en),
              S.Parte("fardo_b", fb, "carga_i", pinta_tela(.66, 11, atadas[1]), 300, nitido=1.1, liso=3, minimo=50, lejos=redondo(cb, (.104, .133, .108), 8), **en)]
    partes += bultos
    pa, pb = (Apoyo(p) for p in bultos)
    R = S.Arcilla((rx - .075, -.43, rz - .075), (rx + .075, .43, rz + .075), .0028)
    R.curva([(rx, -.330, rz), (rx, -.1, rz - .003), (rx, .1, rz - .003), (rx, .330, rz)], [r, r * 1.02, r * 1.02, r], tramos=10)
    R.caja((rx, -.39, rz), (.09, .053, .09), .001, saca=True)
    R.caja((rx, .39, rz), (.09, .053, .09), .001, .006, saca=True)
    correas = (-.170, 0, .170)
    R.relieve(lambda P: .0040 * fractal(P, (16, 5, 16), 3, 2) + .0035 * (lomos(np.stack([P[:, 0] * 26, P[:, 1] * 7, P[:, 2] * 26], 1), 1, 2, 5) - .7) - .0085 * sum(np.exp(-((P[:, 1] - q) / .014) ** 2) for q in correas), .02)

    def lona(P, N, cav, ao):
        d = np.hypot(P[:, 0] - rx, P[:, 2] - rz)
        g = np.arctan2(P[:, 2] - rz, P[:, 0] - rx)
        punta = paso_suave(.326, .333, np.abs(P[:, 1])) * paso_suave(.7, .9, np.abs(N[:, 1]))
        vuelta = np.sin(2 * math.pi * (d / .0105 - g / 6.283))
        c = v3(.830, .765, .650) * (1 + .13 * fractal(P, 11, 4, 2) + .07 * np.clip(cav, -1.5, 1.2) + .03 * np.sin(P[:, 1] * 1700))[:, None]
        c = mezcla(c, v3(.62, .52, .40), .55 * paso_suave(.10, .55, fractal(P, (9, 14, 9), 4, 8)))        # mugre del camino
        c = c * (1 - punta * (.42 - .34 * vuelta))[:, None]
        return dict(color=c, rug=.92, alto=lambda q: .0006 * fractal(q, 120, 3, 1), ao=ao)
    partes.append(S.Parte("rollo", R, "carga_i", lona, 204, liso=2, minimo=32, lejos=cilindro((rx, 0, rz), r * .99, .335), lejos_desde=2, **en))
    palos = [cano([(rx - .018, -.405, rz + .016), (rx - .018, -.30, rz + .016)], .0100, 6), cano([(rx - .018, .30, rz + .016), (rx - .018, .380, rz + .016)], .0100, 6),
             cano([(rx + .016, -.380, rz - .012), (rx + .016, -.30, rz - .012)], .0095, 6), cano([(rx + .016, .30, rz - .012), (rx + .016, .415, rz - .012)], .0095, 6)]
    partes.append(dura("palos", palos, "carga_i", madera(1), niveles=2, **en))
    g = np.radians(np.linspace(-60, 200, 9))
    cs = [hasta(R, np.tile((rx, q, rz), (9, 1)), np.stack([np.cos(g), g * 0, np.sin(g)], 1), .0045, .12) for q in correas]
    partes.append(dura("correas", [tira(c, c - (rx, q, rz), .0105, .0035) for c, q in zip(cs, correas)], "carga_i", pinta_correa(Soga(cs), .0105), cortes=2, niveles=2, **en))
    # las que cuelgan todo del palo de la montura: por fuera de los fardos, y abrazan el rollo por abajo
    cuelgan, dense = [], []
    for f, c, y in ((pa, ca, -.218), (pa, ca, -.056), (pb, cb, .060), (pb, cb, .220)):
        eje = v3(c[0], y, c[2])
        g = np.radians(np.linspace(88, -46, 11))
        q = f.hasta(np.tile(eje, (11, 1)), np.stack([np.cos(g), g * 0, np.sin(g)], 1), .0050)
        g = np.radians(np.array([28, -8, -45, -85, -125]))
        w = np.stack([rx + np.cos(g) * (r + .003), g * 0 + y, rz + np.sin(g) * (r + .003)], 1)
        c1 = np.concatenate([[(.087, y * .92, .893), (.092, y * .92, .908), (.106, y * .92, .910), (.150, y * .97, .910)], q[0 if q[0, 2] < .925 else 1:], w])
        d = S.suave(c1, 23)
        en_fardo = (d[:, 2] > .69) & (d[:, 0] > .150)                       # entre dos apoyos tampoco se mete en la tela
        d[en_fardo] = tensa(f, eje, f.afuera(eje, d[en_fardo], .0045), .0040)
        cuelgan.append(c1)
        dense.append(d)
    fuera = lambda d: d - np.where(d[:, 2:] > .69, v3(.20, 0, .74), v3(rx, 0, rz)) * (1, 0, 1) - d * (0, 1, 0)
    atan, ejes = [], []
    for f, c, ys in ((pa, ca, ya), (pb, cb, yb)):
        for y in ys:                                                        # dan la vuelta entera
            g = np.radians(np.arange(16) * 22.5)
            atan.append(f.hasta(np.tile((c[0], y, c[2]), (16, 1)), np.stack([np.cos(g), g * 0, np.sin(g)], 1), .0078))
            ejes.append(v3(c[0], y, c[2]))
            atan[-1] = tensa(f, ejes[-1], atan[-1], .0045, True)
    largas, bocas = [], []
    for f, c, medio, ladea in ((pa, ca, .131, .010), (pb, cb, .129, -.012)):         # y una a lo largo, de nudo a nudo; el nudo, con dos vueltas apretadas
        g = np.radians(np.linspace(-74, 74, 9))
        cuello = [c + (0, d * (medio * .98 + .012), d * ladea + .002) for d in (-1, 1)]
        largas.append(np.concatenate([[cuello[0] + (.014, 0, 0)], f.hasta(np.tile(c, (9, 1)), np.stack([np.cos(g) * .8, np.sin(g), np.sin(g) * ladea / medio], 1), .0042), [cuello[1] + (.014, 0, 0)]]))
        g = np.arange(5) * 2 * math.pi / 5
        bocas += [(q, q + np.stack([np.cos(g) * .0175, g * 0, np.sin(g) * .0175], 1)) for q in cuello]
    mallas = [tira(c, c - e, .0060, .0058, cerrada=True) for c, e in zip(atan, ejes)] + [tira(c, c - e, .0056, .0056) for c, e in zip(largas, (ca, cb))] + [tira(d, fuera(d), .0064, .0066) for d in dense] + [tira(b, b - q, .0085, .0060, cerrada=True) for q, b in bocas]
    for i in (0, 1):
        atadas[i].extend([np.concatenate([c, c[:1]]) for c in atan[2 * i:2 * i + 2]] + [largas[i]])
    cerradas = [np.concatenate([c, c[:1]]) for c in atan]
    partes.append(dura("sogas", mallas, "carga_i", pinta_soga(Soga(cerradas + largas + dense + [np.concatenate([b, b[:1]]) for _, b in bocas]), .0064), cortes=1, niveles=3, minimo=48, lejos=S.juntas([tira(S.suave(c, 8), fuera(S.suave(c, 8)), .008, .008) for c in cuelgan]), **en))
    return partes


def madera(sem):
    def pinta(P, N, cav, ao):
        v = fractal(P, (120, 14, 120), 3, sem)
        c = v3(.470, .345, .235) * (1 + .30 * v + .15 * fractal(P, 20, 2, sem + 3))[:, None]
        return dict(color=c, rug=.80, alto=lambda q: .0011 * fractal(q, (120, 14, 120), 3, sem), ao=ao)
    return pinta


PIEL, MALLA = [], []


def montura(cuerpo, tronco):
    partes = []
    # la alfombra, sobre el lomo: el dibujo va una vez de cada lado
    nu, nv = 6, 6
    y, a = np.meshgrid(np.linspace(-.222, .222, nu), np.radians(np.linspace(0, 118, nv)), indexing="ij")
    aire = .012 + .008 * (a / 2) * np.abs(np.sin(y * 30))
    o = np.stack([y * 0, y, y * 0 + .705], -1).reshape(-1, 3)
    d = np.stack([np.sin(a), a * 0, np.cos(a)], -1).reshape(-1, 3)
    P = hasta(tronco, o, d, .010, .3, afuera=False) + d * (aire.ravel()[:, None] - .010)
    F = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            k = i * nv + j
            F += [(k, k + nv, k + nv + 1), (k, k + nv + 1, k + 1)]
    F = np.array(F)
    if np.cross(P[F[7, 1]] - P[F[7, 0]], P[F[7, 2]] - P[F[7, 0]]) @ d[F[7, 0]] < 0:
        F = F[:, ::-1]

    def alfombra(P, N, cav, ao):
        u, w = P[:, 1] / .222, np.arctan2(np.abs(P[:, 0]), P[:, 2] - .705) / math.radians(118)
        rojo, crema, azul, ocre = v3(.50, .155, .115), v3(.80, .72, .57), v3(.135, .150, .215), v3(.70, .46, .18)
        cuadra = lambda q, n: np.floor(q * n) / n                                     # el tejido va en escalones
        U, W = cuadra(u, 34), cuadra(w, 44)
        c = np.tile(rojo, (len(P), 1))
        rombo = (np.abs((U * 1.5) % 1 - .5) * 1.3 + np.abs((W * 2.6 + .35) % 1 - .5))
        c = mezcla(c, azul, (rombo < .40) * 1.0)
        c = mezcla(c, ocre, (rombo < .27) * 1.0)
        c = mezcla(c, rojo * .8, (rombo < .14) * 1.0)
        borde = np.maximum(np.abs(U), (W - .5) * 2)
        c = mezcla(c, azul, (borde > .80) * 1.0)
        c = mezcla(c, crema, ((borde > .84) & (borde < .955) & ((np.floor((U + W * 1.3) * 17) % 2) == 0)) * 1.0)
        c = mezcla(c, ocre, (borde > .965) * 1.0)
        hilo = lambda q: np.sin(q[:, 1] * 900)
        c = c * (1 + .16 * fractal(P, 14, 4, 5) + .06 * hilo(P))[:, None]
        return dict(color=c, rug=.95, alto=lambda q: .0006 * hilo(q) + .0010 * fractal(q, 90, 2, 5), ao=ao)
    partes.append(dura("alfombra", (P, F), pesos, alfombra, espejo=pesos, cortes=1, niveles=3, minimo=22))
    orilla = P.reshape(nu, nv, 3)[:, -1]
    # la montura: dos arcos de palo entre las jorobas, y las varas de los costados
    palos = [cano(S.suave([(.100, -.250, .895), (.101, -.08, .899), (.099, .10, .896), (.100, .250, .891)], 3), .0115, 5)]
    for q in (-.040, .040):
        palos.append(cano([(-.030, q, .952), (.045, q * 1.1, .902), (.150, q * 1.3, .806)], .0125, 4))
    partes.append(dura("varas", palos, "tronco", madera(4), espejo="tronco", niveles=3, minimo=20))
    # las cinchas y el pretal, pegados a la piel
    cin = []
    for q in (-.085, .085):
        g = np.radians(np.linspace(100, 180, 7))
        cin.append(hasta(cuerpo, np.tile((0, q, .70), (7, 1)), np.stack([np.sin(g), g * 0, np.cos(g)], 1), .003, .3))
    partes.append(dura("cinchas", [tira(c, c - (0, 0, .70), .0125, .0035) for c in cin], pesos, pinta_correa(Soga(cin), .0125), espejo=pesos, niveles=2))
    g = np.radians(np.linspace(8, 90, 10))
    lejos = np.linspace(0, 1, 10) ** 1.4
    o = np.stack([g * 0, -.245 + .045 * lejos, .655 + .080 * lejos], 1)
    pre = hasta(cuerpo, o, np.stack([np.sin(g), -np.cos(g) * .9, -.50 * (1 - lejos)], 1), .004, .4, afuera=False)
    pre = np.concatenate([[pre[0] * (0, 1, 1)], pre])
    partes.append(dura("pretal", tira(pre, pre - (0, -.18, .70), .0120, .0040), pesos, pinta_tela(.62, 21), espejo=pesos, cortes=2, niveles=2))
    for i, q in enumerate(pre[[0, 2, 4, 6, 8]]):                              # con borlas
        n = M.unidad((q - (0, -.18, q[2]))[None])[0]
        for s in (1, -1) if i else (1,):
            c = (q + n * .010) * (s, 1, 1)
            partes.append(dura(f"borla{i}{s}", torno(c + (0, 0, .006), (0, 0, -1), [(.001, 0), (.0062, .006), (.0095, .038), (.001, .050)], 5), fijo(c), pinta_borla, cortes=1, niveles=2, minimo=8))
    # atrás, sobre el anca: la olla de cobre y el odre
    olla = torno((.048, .300, .848), (.55, .45, .62), [(.001, 0), (.034, .003), (.053, .026), (.050, .048), (.032, .068), (.039, .081), (.027, .070), (.001, .052)], 9)

    def cobre(P, N, cav, ao):
        t = fractal(P, 30, 4, 3)
        c = mezcla(np.tile(v3(.66, .37, .235), (len(P), 1)), v3(.30, .20, .15), paso_suave(-.05, .45, t))
        return dict(color=c * (.55 + .45 * ao)[:, None], metal=.55 - .35 * paso_suave(-.05, .45, t), rug=.44 + .2 * paso_suave(-.1, .4, t), alto=lambda q: .0010 * fractal(q, 60, 2, 2), ao=ao)
    partes.append(dura("olla", olla, "tronco", cobre, cortes=2, minimo=18))
    B = S.Arcilla((-.16, .22, .70), (-.02, .43, .92), .0026)
    B.curva([(-.056, .250, .868), (-.066, .285, .858), (-.082, .330, .826), (-.095, .372, .780), (-.100, .398, .750)], [.022, .036, .042, .030, .011], .01)
    B.curva([(-.100, .396, .752), (-.103, .414, .735)], [.010, .014], .006)
    B.relieve(lambda P: .0045 * (lomos(P, 24, 3, 4) - .7), .01)

    def odre(P, N, cav, ao):
        c = v3(.455, .285, .190) * (1 + .22 * fractal(P, 30, 4, 7) + .12 * np.clip(cav, -1.5, 1.2))[:, None]
        return dict(color=c, rug=.60, alto=lambda q: .0007 * fractal(q, 110, 3, 1), ao=ao)
    partes.append(S.Parte("odre", B, "tronco", odre, 130, liso=2, cortes=2, minimo=16))
    # el cencerro: la correa da la vuelta por encima de la lana, y él cuelga adelante
    global MALLA
    MALLA = [Apoyo(PIEL[0])]
    e, t = COLLAR, COLLAR_T
    ad = np.cross(t, v3(1, 0, 0))
    ad = ad if ad[1] < 0 else -ad
    g = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    dirs = np.cos(g)[:, None] * ad + np.sin(g)[:, None] * v3(1, 0, 0)
    vuelta = MALLA[0].hasta(np.tile(e, (16, 1)), np.maximum(np.abs(dirs * (1, 0, 0)), v3(.02, 0, 0)) + dirs * (0, 1, 1), 0, .15)      # la malla es media: el otro lado, espejado
    vuelta = vuelta * np.where(dirs[:, :1] < 0, v3(-1, 1, 1), 1.0) * np.where(np.abs(dirs[:, :1]) < 1e-6, v3(0, 1, 1), 1.0)
    vuelta = vuelta + dirs * (.0012 - .0050 * paso_suave(.35, .95, np.cos(g)))[:, None]                   # apretado en la nuca; adelante se va hundiendo en la melena
    collar = np.concatenate([vuelta, vuelta[:1]])
    CURVAS["collar"] = collar
    partes.append(dura("collar", tira(vuelta, vuelta - e, .0095, .0045, cerrada=True), pesos, pinta_correa(Soga([collar]), .0095), cortes=3, niveles=2))
    q = vuelta[0] + ad * .030 + (0, 0, .002)                                 # por fuera de la melena, que si no lo tapa

    def bronce(P, N, cav, ao):
        t = fractal(P, 40, 4, 3)
        return dict(color=mezcla(np.tile(v3(.72, .54, .27), (len(P), 1)), v3(.36, .29, .19), paso_suave(0, .5, t)), metal=.55, rug=.42 + .2 * paso_suave(0, .5, t), ao=ao)
    partes.append(dura("cencerro", torno(q, (0, 0, -1), [(.001, 0), (.013, .003), (.018, .028), (.024, .050), (.001, .040)], 8), fijo(q), bronce, cortes=1, niveles=2, minimo=14))
    return partes, orilla


def pinta_borla(P, N, cav, ao):
    k = np.sin(np.arctan2(N[:, 0], N[:, 1]) * 11 + 4 * fractal(P, 60, 2, 3)) + .5 * np.sin(np.arctan2(N[:, 0], N[:, 1]) * 23)
    return dict(color=np.repeat(np.clip(.58 + .17 * k, .15, 1)[:, None], 3, 1), alfa=np.zeros(len(P)), rug=.95, ao=ao)


def jaquima(cab, cuerpo):
    """Tres correas de cuero apoyadas en la cara, con argollas, una borla del reino en cada una, y la rienda."""
    partes = []

    def vuelta(c, n, g, aire=.0012):
        n = v3(*n) / np.linalg.norm(n)
        a = v3(0, 1, 0)
        b = np.cross(n, a)
        d = (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b) @ GIRA.T
        return hasta(cab, np.tile(H(*c), (len(g), 1)), d, aire, .14, afuera=False)
    hoc = vuelta((.690, 0, -.070), (1, 0, .10), np.linspace(0, 2 * math.pi, 16, endpoint=False))
    nuca = vuelta((.270, 0, -.080), (.80, 0, -.36), np.linspace(-.12, math.pi + .12, 17))
    xs = np.array((.688, .600, .500, .400, .300, .262))
    lado = hasta(cab, np.array([H(x, 0, z) for x, z in zip(xs, (-.090, -.112, -.126, -.126, -.110, -.098))]), np.tile((1.0, 0, 0), (6, 1)), .0012, .14, afuera=False)
    medio = H(.5, 0, -.07)
    ejes = [H(.690, 0, -.070), H(.270, 0, -.080)]
    cerrada = np.concatenate([hoc, hoc[:1]])
    CURVAS.update(hocico=cerrada, nuca=nuca, mejilla=lado)
    partes.append(dura("correas_cara", [tira(hoc, hoc - ejes[0], .0062, .0022, cerrada=True), tira(nuca, nuca - ejes[1], .0058, .0022)], "cabeza", pinta_correa(Soga([cerrada, nuca]), .0062), cortes=3, niveles=2))
    partes.append(dura("mejillas", tira(lado, np.tile((1.0, 0, 0), (6, 1)), .0054, .0022), "cabeza", pinta_correa(Soga([lado]), .0054), espejo="cabeza", cortes=1, niveles=2))

    def bronce(P, N, cav, ao):
        return dict(color=np.tile(v3(.80, .60, .28), (len(P), 1)), metal=.6, rug=.35, ao=ao)
    aros = []
    for q in (lado[0], lado[-1]):
        g = np.linspace(0, 2 * math.pi, 13)[:-1]
        pts = np.stack([g * 0 + q[0] + .0032, q[1] + .0085 * np.cos(g), q[2] + .0085 * np.sin(g)], 1)
        aros.append(tira(pts, np.tile((1.0, 0, 0), (12, 1)), .0024, .0022, cerrada=True))
    partes.append(dura("argollas", aros, "cabeza", bronce, espejo="cabeza", cortes=1, niveles=1))
    c = lado[-1] + (.006, .002, -.006)
    partes.append(dura("borla_cara", torno(c, (.10, .12, -1), [(.001, 0), (.0056, .004), (.0040, .009), (.0070, .022), (.0082, .036), (.003, .035)], 7), "cabeza", pinta_borla, espejo="cabeza", cortes=1, nitido=2.4, niveles=2, minimo=8))
    # la rienda, floja, de la argolla a la montura
    a = lado[0] + (.005, 0, -.008)
    r = S.suave([a, a + (.012, .040, -.075), (.105, -.700, .850), (.140, -.560, .800), (.152, -.400, .800), (.130, -.290, .850), (.101, -.245, .895)], 14)

    def suelta(P):
        W = np.zeros((len(P), len(NOMBRES)))
        k, c = paso_suave(-.30, -.62, P[:, 1]), paso_suave(-.76, -.84, P[:, 1])
        W[:, _n["tronco"]], W[:, _n["nuca"]], W[:, _n["cabeza"]] = 1 - k, k * (1 - c), k * c
        return NOMBRES, W
    partes.append(dura("rienda", cano(r, .0042, 3), suelta, pinta_soga(Soga([r]), .0042), cortes=2, niveles=2, minimo=30))
    return partes


# ---------- los mechones recortados
VARIAS, PESTANA, FLECO = 7, 14, 15             # siete mechones de dos lugares cada uno


def dibujar_cartas(alto):
    """Dieciséis lugares en fila: siete mechones anchos, las pestañas y los flecos de la alfombra. La raíz va arriba. Se pintan al doble y se achican."""
    r = np.random.RandomState(5)
    L = S.LADO
    h, w, paso = alto * 2, L * 2, L * 2 // 16
    col, alfa, orden = np.zeros((h, w, 3)), np.zeros((h, w)), np.full((h, w), -9.0)
    e = L / 1792

    def hebra(x, y, tono, gordo, z):
        for a in range(-3, 4):
            q = np.round(x + a * .8).astype(int)
            f = np.round(y).astype(int)
            d = np.abs(q - x) / np.maximum(gordo, .35)
            k = (d <= 1) & (q >= 0) & (q < w) & (f >= 0) & (f < h)
            zz = z + .25 * np.sqrt(np.clip(1 - d * d, 0, 1))
            k &= zz > orden[np.clip(f, 0, h - 1), np.clip(q, 0, w - 1)]
            orden[f[k], q[k]] = zz[k]
            alfa[f[k], q[k]] = 1
            col[f[k], q[k]] = (tono * (.86 + .20 * np.sqrt(np.clip(1 - d * d, 0, 1)))[:, None])[k]
    lana = v3(.80, .655, .480)
    t = np.linspace(0, 1, int(h * 1.7))
    for i in range(VARIAS):
        c0 = paso * (2 * i + 1)
        # cada carta son muchos mechones finos que nacen de lado a lado y terminan en punta, cada uno a su altura; y entre ellos, pelos sueltos. Nada de bordes anchos: parecían plumas
        n = 13
        matas = [((j + .5) / n * 1.16 - .58 + r.normal() * .05, r.normal() * .16, r.uniform(.45, 1.0) * (1 - .28 * abs((j + .5) / n * 2 - 1)), r.uniform(0, 6.28), r.uniform(.84, 1.10), r.uniform(), .20 * r.uniform() + .16 * abs((j + .5) / n * 2 - 1) ** 1.5) for j in range(n)]      # el último: dónde nace cada uno, para que la raíz no sea un corte derecho
        for m0, m1, largo, fase, tono, z, nace in matas:
            for k in range(64):
                suelto = k > 54
                q = r.normal()
                x0 = m0 + q * .080
                x1 = m0 * .90 + m1 + q * (.13 if suelto else .016)
                x = x0 + (x1 - x0) * t ** (1.0 if suelto else .8) + .075 * (np.sin(fase + 4.2 * t) - math.sin(fase)) * t + .008 * np.sin(r.uniform(0, 6) + 8 * t)
                y0 = nace + r.uniform(0, 1) ** 1.2 * .26
                y = h * (1 - y0 - (.985 - y0) * t * largo * (1 - .45 * r.uniform() ** 1.3))
                k = np.clip(x, -.95, .95)
                hebra(c0 + k * paso, y, (lana * tono * r.uniform(.80, 1.12))[None] * (.72 + .36 * t)[:, None], e * 2.2 * (1 - .60 * t ** 2), z + .7 * r.uniform())
    for i in (PESTANA, FLECO):
        c0 = paso * (i + .5)
        if i == PESTANA:
            for q in np.linspace(-.40, .40, 9):                       # pocas y gruesas: treinta finas se deshacían en puntitos
                x = q + (.18 * q + r.normal() * .03) * t ** 1.6
                gordo = e * 9 * (1 - .75 * t ** 1.5)
                largo = .94 * r.uniform(.78, 1.0) * (1 - .5 * q * q)
                for a in np.linspace(-1, 1, 7):
                    hebra(c0 + x * paso + a * gordo, h * (1 - largo * t), np.tile(v3(.085, .055, .045), (len(t), 1)), np.full(len(t), e * 2.5), r.uniform())
        else:
            for k, q in enumerate(np.linspace(-.42, .42, 9)):
                tono = (v3(.84, .77, .62), v3(.55, .18, .13), v3(.72, .48, .20))[k % 3]
                for _ in range(16):
                    x = q + r.normal() * .013 + (r.normal() * .022) * t ** 3 + .010 * np.sin(t * 5 + k)
                    hebra(c0 + x * paso, h * (1 - .88 * t * r.uniform(.93, 1.06)), (tono * r.uniform(.75, 1.1))[None] * np.ones((len(t), 1)), e * 2.6 * np.ones(len(t)), r.uniform())
    chico = lambda m: m.reshape(h // 2, 2, w // 2, 2, *m.shape[2:]).mean((1, 3))
    a = chico(alfa)
    c = chico(col) / np.maximum(a, 1e-3)[..., None]
    hay = a > .02
    c = np.where(hay[..., None], c, 0)
    global LANA_MEDIA
    LANA_MEDIA = (c[:, :L * VARIAS // 8] ** 2.2 * a[:, :L * VARIAS // 8, None]).sum((0, 1)) / a[:, :L * VARIAS // 8].sum()
    c = M.rellenar(c, hay, 12)
    medio = np.tile(lana * .85, (L // 1, 1))
    c = np.where(c.sum(-1, keepdims=True) > 0, c, medio[None])
    lum = M.difuminar(np.where(hay, c.mean(-1), .5)[..., None], 1)[..., 0]
    gx = (np.roll(lum, -1, 1) - np.roll(lum, 1, 1)) * 1.1
    n = M.unidad(np.stack([-gx, gx * 0, np.ones_like(gx)], -1)) * .5 + .5
    v = np.linspace(0, 1, alto)[:, None] * np.ones((1, L))                                  # 1 en la raíz
    o = np.stack([1 - .30 * paso_suave(.45, 1.0, v), np.full_like(v, .94), np.zeros_like(v)], -1)
    return dict(color=np.concatenate([c, a[..., None]], 2), normal=n, orm=o)


def cartas(cuerpo, cabeza, orilla, alto):
    """Dónde va cada mechón: encimados como tejas y sólo donde rompen el contorno, que es donde el relieve no alcanza: la punta de las jorobas, la crin, la melena de la garganta al
    pecho, el copete, la cola y lo alto de las patas. Uno de cada tantos queda a la cámara de juego; de lejos, ninguno."""
    r = np.random.RandomState(12)
    tira_alta = alto / S.LADO
    hojas = [[], []]
    dibujo_ = dibujar_cartas(alto)

    def pone(p, n, d, largo, ancho, tono, dibujo, raiz, alza=.20, pesa=.30, juego=False, tramos=3, curva=0.0, hunde=.0055, luz=None):
        """n: para dónde mira; d: para dónde cae. Sale pegada a la piel, se despega «alza» y vuelve a caer. curva: cuánto se tuerce de costado, en largos."""
        d = M.unidad((d - n * (d @ n))[None])[0]
        b = np.cross(d, n)
        lana = dibujo < VARIAS
        medio, ala = (2 * dibujo + 1, .90) if lana else (dibujo + .5, .47)
        for k, tr in ((0, tramos), (1, min(tramos, 2))):
            if k and not juego:
                continue
            anc = ancho * (1.3 if k else 1) / 2
            V, N, UV = [], [], []
            for i in range(tr + 1):
                t = i / tr
                q = p - n * (hunde + .007 * k) + d * largo * t * (1 - .12 * t) + n * largo * alza * math.sin(min(t * 2.2, 1.9)) + v3(0, 0, -1) * largo * pesa * t * t + b * largo * curva * t * t
                for a in (-1, 1):
                    V.append(q + b * a * anc)
                    N.append((n if luz is None else luz) + b * a * .12 * (luz is None) + d * .10 * t)
                    UV.append(((medio + a * ala) / 16, tira_alta * (.985 - .97 * t)))
            F = [q for i in range(tr) for q in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]
            hojas[k].append((np.array(V), np.array(F), np.array(UV), np.array(N), np.tile(tono, (len(V), 1)), np.tile(raiz, (len(V), 1))))

    asiento = {id(p): Apoyo(p) for p in (cuerpo, cabeza)}                     # la malla del juego: la carta nace de ésa, y no de la esculpida, que ahí ya no está

    def siembra(parte, cuantos, donde, largo, ancho, tono, cae, uno_de=3, parada=0.0, hunde=.0055, **k):
        """«cuantos» de cada lado, bien repartidos. parada: cuánto mira al costado en vez de a donde mira la piel; en el medio del animal, de perfil se vería de canto."""
        V, F, N = parte.HV, parte.HT, parte.HN
        c, n = V[F].mean(1), M.unidad(N[F].mean(1))
        a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) * np.maximum(donde(c, n), 0)
        for s in (1, -1):
            # de muchos al azar, los que quedan más lejos entre ellos
            i = r.choice(len(F), min(cuantos * 9, (a > 0).sum()), p=a / a.sum(), replace=False)
            van = [i[0]]
            d = np.linalg.norm(c[i] - c[i[0]], axis=1)
            for _ in range(min(cuantos, len(i)) - 1):
                q = d.argmax()
                van.append(i[q])
                d = np.minimum(d, np.linalg.norm(c[i] - c[i[q]], axis=1))
            dirs = cae(c[van], n[van])
            for j, (q, dd) in enumerate(zip(van, dirs)):
                dd = M.unidad(dd[None])[0] + r.normal(size=3) * .10
                t = tono(c[q][None], n[q][None])[0] * r.uniform(.92, 1.08)
                t = t * (1 + (v3(.60, .50, .42) - 1) * paso_suave(-.05, -.75, n[q][2]))      # lo que mira para abajo está en sombra, y ahí la piel es parda: sin esto la carta salía gris
                a_, _, _, lejos_ = asiento[id(parte)].a.find_nearest(c[q].tolist())
                nace = np.array(a_) if lejos_ < .02 else c[q]
                m = M.unidad((n[q] * (1 - parada) + v3(1, 0, 0) * parada)[None])[0]
                dd = dd + n[q] * .42 * parada                                  # la de canto nace adentro de la piel y va saliendo: si no, se le ve la raíz cortada
                pone((nace - n[q] * ancho * .48 * parada) * (s, 1, 1), m * (s, 1, 1), dd * (s, 1, 1), largo * r.uniform(.70, 1.30), ancho * r.uniform(.60, 1.15), t, r.randint(VARIAS), c[q] * (s, 1, 1), juego=j % uno_de == 0, hunde=hunde if parada else min(hunde, .0016), curva=r.normal() * .17, luz=n[q] * (s, 1, 1) if parada else None, **k)      # la de canto recibe la luz como la piel de donde sale
    # el tono de una carta es lo que hay que multiplicarle a la lana del dibujo para llegar al color de abajo (en luz lineal)
    def al_tono(c):
        c = c ** 2.2
        return (.92 * c + .08 * c.mean(1, keepdims=True) * v3(1.15, 1.0, .80)) * v3(.90, .855, .785) / LANA_MEDIA                              # la piel, con sus hebras oscuras, sale más parda que su color: medido en las fotos
    tono = lambda P, N: al_tono(color_cuerpo(P))
    tono_cara = lambda P, N: al_tono(color_cabeza(P))
    x_, y_, z_ = (lambda P: P[:, 0]), (lambda P: P[:, 1]), (lambda P: P[:, 2])
    g_ = lambda P: del_cuello(P)[0]
    sube = lambda P: del_cuello(P)[2]
    cual = lambda P: np.where(P[:, 1] < 0, CAE[0][0], CAE[1][0])

    def de_la_punta(P, N):                                                   # de la punta de la joroba para todos lados, y siempre para abajo
        d = (P - np.stack([P[:, 0] * 0, cual(P) - .012, P[:, 2]], 1)) * (1, 1, 0)
        return M.unidad(d) * paso_suave(.02, .05, np.linalg.norm(d, axis=1))[:, None] + v3(.15, .35, -1.0) + v3(.5, 1.2, 0) * paso_suave(.05, .01, np.linalg.norm(d, axis=1))[:, None]

    def cuelga(P, N):                                                        # la melena: por el cuello abajo, y donde el cuello se acuesta, para abajo y un poco atrás
        t = sube(P)
        return M.unidad(-t * np.clip(t[:, 2:], .0, 1) + v3(0, .22, -.62))
    jor = lambda P: (np.abs(y_(P) - cual(P)) < .12) * (y_(P) > -.40)
    def al_borde(P, N, de, a=.55):                                                  # sólo donde la piel da la vuelta y se hace contorno: en lo plano, se le ve la raíz
        t = sube(P)
        return paso_suave(a, a + .2, de * (N[:, 2] * t[:, 1] - N[:, 1] * t[:, 2])) * paso_suave(.78, .60, np.abs(N[:, 0]))
    cue = lambda P: (y_(P) < -.36) * (z_(P) > .46)
    bajo = lambda P: z_(P) < .955
    siembra(cuerpo, 28, lambda P, N: jor(P) * (paso_suave(.965, 1.03, z_(P)) + 1.5 * (z_(P) > .98) * (N[:, 2] > .75)), .074, .054, tono, de_la_punta, alza=.15, pesa=.30, uno_de=2, hunde=.0065)
    remolino = lambda P, N: np.stack([np.cos(P[:, 1] * 90 + P[:, 0] * 60), np.sin(P[:, 1] * 90 + P[:, 0] * 60) + .5, P[:, 0] * 0], 1)
    siembra(cuerpo, 12, lambda P, N: jor(P) * (z_(P) > .98) * (N[:, 2] > .80), .056, .058, tono, remolino, alza=.17, pesa=.32, uno_de=3, hunde=.005, tramos=2)      # la coronilla, revuelta: ahí nacen todos y quedaba pelada
    siembra(cuerpo, 11, lambda P, N: jor(P) * (z_(P) > .90) * (z_(P) < .985), .075, .056, tono, de_la_punta, alza=.13, pesa=.10, tramos=2)
    for parte in (cuerpo, cabeza):                                           # la garganta y la crin siguen de una pieza a la otra, sin cortarse bajo la correa
        n = 1 if parte is cuerpo else .62
        siembra(parte, int(20 * n), lambda P, N: cue(P) * bajo(P) * (g_(P) > .9) * (x_(P) < .022), .125, .052, tono, cuelga, alza=.17, pesa=.12, parada=.80, uno_de=2, tramos=2)
        siembra(parte, int(13 * n), lambda P, N: cue(P) * bajo(P) * al_borde(P, N, 1, .62) * (g_(P) > .5) * (x_(P) > .018), .100, .055, tono, cuelga, alza=.16, pesa=.10, tramos=2)
        siembra(parte, int(9 * n), lambda P, N: cue(P) * bajo(P) * (y_(P) < -.50) * (g_(P) < -.9) * (x_(P) < .022), .078, .044, tono, cae_cuerpo, alza=.17, pesa=.08, parada=.75, uno_de=2)
        siembra(parte, int(6 * n), lambda P, N: cue(P) * bajo(P) * (y_(P) < -.50) * al_borde(P, N, -1, .72) * (g_(P) < -.5) * (x_(P) > .016), .070, .046, tono, cae_cuerpo, alza=.11, pesa=.05, tramos=2)
    siembra(cuerpo, 9, lambda P, N: (z_(P) < .60) * (z_(P) > .49) * (y_(P) > -.40) * (y_(P) < .0) * (x_(P) < .08) * (N[:, 2] < -.2), .085, .060, tono, lambda P, N: np.tile(v3(.1, .5, -.8), (len(P), 1)), alza=.15, pesa=.45, parada=.5, tramos=2)
    siembra(cuerpo, 15, lambda P, N: (z_(P) < .60) * (z_(P) > .40) * (y_(P) < -.14) * (y_(P) > -.31) * (x_(P) > .05), .075, .048, tono, lambda P, N: np.tile(v3(0, .20, -1), (len(P), 1)), alza=.10, pesa=.05, tramos=2)      # los calzones de las patas de adelante
    siembra(cuerpo, 8, lambda P, N: (z_(P) < .60) * (z_(P) > .50) * (y_(P) > .14) * (x_(P) > .06), .065, .050, tono, lambda P, N: np.tile(v3(0, .15, -1), (len(P), 1)), alza=.10, pesa=.05, tramos=2)
    siembra(cuerpo, 6, lambda P, N: (y_(P) > .432) * (z_(P) < .47) * (z_(P) > .39), .105, .036, tono, lambda P, N: np.tile(v3(.05, .05, -1), (len(P), 1)), alza=.06, pesa=.1, parada=.6)
    q_ = lambda P: de_cabeza(P)
    # el copete: nace entre las orejas y se vuelca para la frente, siguiendo el cráneo
    adelante = lambda P, N: np.tile(GIRA @ v3(1, .16, -.10), (len(P), 1))
    arriba = lambda P: (q_(P)[:, 2] > .09) * (q_(P)[:, 1] < .115)
    siembra(cabeza, 13, lambda P, N: arriba(P) * (q_(P)[:, 0] < .40) * (q_(P)[:, 0] > .04), .066, .038, tono_cara, adelante, alza=.24, pesa=.22, uno_de=2)
    siembra(cabeza, 4, lambda P, N: arriba(P) * (q_(P)[:, 0] < .30) * (q_(P)[:, 0] > .06) * (q_(P)[:, 1] < .03), .058, .036, tono_cara, adelante, alza=.30, pesa=.25, parada=.7, uno_de=2)
    # la coronilla: nacen adelante, debajo del copete, y caen para atrás, cruzadas con él. Así ninguna de las dos muestra la raíz, ni queda la raya pelada
    atras = lambda P, N: np.stack([.3 + 4 * P[:, 0], P[:, 1] * 0 + 1.0, P[:, 0] * 0 - .18], 1)
    siembra(cabeza, 10, lambda P, N: arriba(P) * (q_(P)[:, 0] < .26) * (q_(P)[:, 0] > .08), .074, .036, tono_cara, atras, alza=.17, pesa=.42, uno_de=3)
    siembra(cabeza, 7, lambda P, N: (q_(P)[:, 0] < .07) * (q_(P)[:, 2] > -.10) * (N[:, 1] > .2) * (q_(P)[:, 1] < .13), .070, .036, tono_cara, cae_cuerpo, alza=.12, pesa=.12, tramos=2)
    # y la barba de la quijada
    siembra(cabeza, 8, lambda P, N: (q_(P)[:, 0] < .10) * (q_(P)[:, 2] < -.08) * (z_(P) > .94) * (N[:, 1] > .5) * (q_(P)[:, 1] < .13), .058, .030, tono_cara, cae_cuerpo, alza=.09, pesa=.05, tramos=2)
    abajo = lambda P, N: np.tile(GIRA @ v3(-.45, 0, -1), (len(P), 1))
    quijada = lambda P: (q_(P)[:, 2] < -.25) * (q_(P)[:, 0] < .66) * (q_(P)[:, 0] > .10) * (z_(P) > .90)
    siembra(cabeza, 6, lambda P, N: quijada(P) * (x_(P) < .015), .062, .044, tono_cara, abajo, alza=.10, pesa=.3, parada=.8, uno_de=2)
    x, y, z = C.OJO                                                                      # las pestañas, del párpado de arriba, largas y caídas
    for s in (-1, 1):
        for k, dx in enumerate((-.036, .004, .044)):
            p = H(x + dx, s * (y + (.034, .042, .024)[k]), z + (.020, .025, .008)[k])          # del borde del párpado, siguiéndole la curva
            pone(p, GIRA @ v3(0, s * .45, .9), GIRA @ v3((-.35, .05, .45)[k], s * 1.0, -.60), .0210, .0165, np.ones(3), PESTANA, H(x, 0, z), alza=.02, pesa=-.30, tramos=2, hunde=.0015)
    for s in (-1, 1):                                                                    # los flecos de la alfombra
        for a, b in zip(orilla, orilla[1:]):
            p = (a + b) / 2 * (s, 1, 1)
            pone(p + (0, 0, .004), v3(s, 0, .1), v3(s * .05, 0, -1), .036, np.linalg.norm(b - a) * 1.06, np.ones(3), FLECO, p, alza=.05, pesa=0, tramos=1, hunde=.002)
    niveles = []
    for h in hojas:
        n = np.cumsum([0] + [len(q[0]) for q in h])
        V, F, UV, N, K, R = (np.concatenate([q[j] + (n[i] if j == 1 else 0) for i, q in enumerate(h)]) for j in range(6))
        niveles.append(dict(V=vuelca(V), T=F, UV=UV[F], N=M.unidad(N), C=K, raiz=R))
        print("  mechones: %d cartas, %d triángulos" % (len(h), len(F)), flush=True)

    def hueso(P):
        q = de_cabeza(P)
        a, b = pesos(P)[1], pesos_cabeza(P)[1]
        k = ((q[:, 0] > -.05) & (q[:, 2] > -.40) & (P[:, 2] > .93))[:, None]
        return NOMBRES, np.where(k, b, a)
    return dict(fondo=(.62, .47, .33, 1), dibujo=dibujo_, niveles=[*niveles, None], hueso=hueso)


# ---------- cómo se mueve ----------
FASES = {"ti": 0.0, "di": .13, "td": .5, "dd": .63}             # las dos de un lado casi juntas: así anda un camello
ANTES = {"d": (JUNTAS["d"]), "t": (JUNTAS["t"])}


def parado(cuerpo=(0, 0, 0), baja=0.0, pies=None):
    """Las cuatro patas llegando al suelo esté como esté el cuerpo. cuerpo = grados que giró el tronco; baja = cuánto bajó; pies = {pata: (dy, dz, cuánto dobla el pie)}."""
    r = {"tronco": (cuerpo, (0, 0, -baja))}
    g = math.radians(cuerpo[0])
    yo, zo = HUESOS["tronco"][0][1:]
    for q in FASES:
        a, b, c = JUNTAS[q[0]]
        dy, dz, dobla = (pies or {}).get(q, (0, 0, 0))
        # dónde quedó la cadera con el tronco girado y bajado
        y, z = a[0] - yo, a[1] - zo
        a2 = (yo + y * math.cos(g) - z * math.sin(g), zo - baja + y * math.sin(g) + z * math.cos(g))
        corrida = (a2[0] - a[0], a2[1] - a[1])
        g1, g2 = T.plegar(a, b, c, (c[0] + dy - corrida[0], c[1] + dz - corrida[1]), cuerpo[0])
        r |= {f"pata_{q}": (g1, 0, 0), f"cana_{q}": (g2, 0, 0), f"pie_{q}": (dobla - g1 - g2 - cuerpo[0], 0, 0)}
    return r


def onda(f, fase=0.0):
    return math.sin(2 * math.pi * (f + fase))


def caminar(f, t):
    pies = {}
    for q, fase in FASES.items():
        k = (f + fase) % 1
        dy, dz = T.pisada(k, PASO, ALZA if q[0] == "d" else ALZA * .8, APOYO)
        en_el_aire = 0 if k < APOYO else math.sin(math.pi * (k - APOYO) / (1 - APOYO))
        pies[q] = (dy, dz, 34 * en_el_aire)
    r = parado((1.0 * onda(2 * f, .1), 2.2 * onda(f, .08), 1.2 * onda(f, .3)), .012 + .008 * onda(2 * f, .30), pies)
    # el cuello acompaña y la cabeza queda casi quieta; la carga se hamaca un poco después que el cuerpo
    r |= {"cuello": (3.6 * onda(2 * f, .55), 0, 1.6 * onda(f, .1)), "nuca": (-4.2 * onda(2 * f, .50), 0, 1.0 * onda(f)), "cabeza": (2.6 * onda(2 * f, .35), 0, 0),
          "cola": (6 + 5 * onda(2 * f), 0, 12 * onda(f, .2)), "carga_i": (0, 3.0 * onda(f, -.10) - 1.0, 0), "carga_d": (0, 3.0 * onda(f, -.10) + 1.0, 0)}
    return r


def quieto(f, t):
    r = parado((0, .6 * onda(f), 0), .004 + .003 * onda(2 * f))
    mira = T.pasa(f, (0, 0), (.18, 0), (.30, 20), (.52, 22), (.64, -8), (.84, -8), (.95, 0), (1, 0))
    r |= {"cuello": (1.2 * onda(2 * f, .2), 0, mira * .25), "nuca": (-1.4 * onda(2 * f, .1), 0, mira * .35), "cabeza": (2.0 * onda(3 * f) + abs(mira) * .15, 0, mira * .5),
          "cola": (3, 0, T.pasa(f, (0, 0), (.40, 0), (.46, 26), (.52, -22), (.58, 14), (.64, 0), (1, 0))), "carga_i": (0, .5 * onda(f, -.1), 0), "carga_d": (0, .5 * onda(f, -.1), 0)}
    return r


# Tendido de costado, con el lomo a la derecha: cuánto gira cada parte para que apoye en el suelo y no quede en el aire
TENDIDO = dict(alto=.047, cuello=(12, 0, 10.8), nuca=(30, 0, -1.9), cabeza=(16, 14, 16.5), pata_dd=(-28, -2.5, 0), pata_di=(22, 17.1, 0), pata_td=(-14, 0, 0), pata_ti=(24, 14.4, 0),
               cana_dd=(62, -3, 0), cana_di=(34, -11.5, 0), cana_td=(-16, -6, 0), cana_ti=(-34, -10, 0), cola=(30, 0, -21), carga_i=((0, -65, 0), (-.158, 0, .113)), carga_d=((0, 4, 0), (0, 0, 0)))
RUEDA = .07                                                   # cuánto se alza mientras rueda sobre las patas dobladas: sin esto se le hundían en el suelo


def morir(f, t):
    """Se le doblan las manos, cae de pecho y se vuelca de costado. La alforja de ese lado se le corre por el lomo y queda atrás, en el suelo: si no, el cuerpo quedaba acostado
    encima, con la cabeza y dos patas en el aire."""
    cae, vuelca = T.pasa(t, (0, 0), (.36, 1)), T.pasa(t, (.24, 0), (.74, 1), (.84, .965), (.93, 1))
    corre, afloja = T.pasa(t, (.36, 0), (.76, 1)), T.pasa(t, (.40, 0), (.98, 1))          # la alforja; y el cuello y las patas, que apoyan un poco después que el cuerpo
    cabecea, baja = 17 * cae * (1 - .8 * vuelca), .235 * cae
    r = parado((cabecea, 0, 0), baja, {"dd": (.10 * cae, .02 * cae, 60 * cae), "di": (.13 * cae, .02 * cae, 60 * cae), "td": (-.05 * cae, 0, 0), "ti": (-.02 * cae, 0, 0)})
    F = TENDIDO
    for h in [h for h in F if h[:4] in ("pata", "cana")]:
        g = r[h]
        r[h] = (g[0] + (F[h][0] - g[0]) * vuelca, F[h][1] * afloja, F[h][2] * afloja)
    for q in FASES:
        g = r[f"pie_{q}"]
        r[f"pie_{q}"] = (g[0] + (26 - g[0]) * vuelca, 0, 0)
    r["raiz"] = ((0, 71 * vuelca, 0), (-.30 * vuelca, 0, F["alto"] * vuelca + RUEDA * 4 * vuelca * (1 - vuelca)))
    r["cuello"] = (T.pasa(t, (0, 0), (.20, -16), (.50, 6), (.90, F["cuello"][0])), F["cuello"][1] * afloja, F["cuello"][2] * afloja)
    r["nuca"] = (T.pasa(t, (0, 0), (.22, -14), (.60, 14), (.95, F["nuca"][0])), F["nuca"][1] * afloja, F["nuca"][2] * afloja)
    r["cabeza"] = (T.pasa(t, (0, 0), (.30, -10), (.95, F["cabeza"][0])), F["cabeza"][1] * afloja, F["cabeza"][2] * afloja)
    r["cola"] = (30 * cae, 0, F["cola"][2] * afloja)
    gi, va = F["carga_i"]
    r["carga_i"] = (tuple(q * corre for q in gi), tuple(q * corre for q in va))
    gi, va = F["carga_d"]
    r["carga_d"] = ((gi[0] * corre, T.pasa(t, (0, 0), (.5, -4), (.80, gi[1] + 5), (1.0, gi[1])), gi[2] * corre), tuple(q * corre for q in va))
    return r


def lanudas():
    """El cuerpo y la cabeza, cortados al medio (el otro lado es el espejo: el doble de mapa para el pelo) y uno del otro bajo la correa del cencerro."""
    cuerpo_, cab = esculpir_cuerpo(), esculpir_cabeza()
    cuida = lambda V: np.maximum.reduce([.75 * paso_suave(.42, .36, V[:, 2]), 1.0 * (V[:, 2] < .055), .55 * (V[:, 1] < -.40), .85 * paso_suave(.88, .94, V[:, 2])])
    q = de_cabeza
    cuerpo = S.Parte("cuerpo", cuerpo_, pesos, None, 2200, espejo=pesos, cortes=8, liso=6, minimo=245, nitido=1.12, cuida=cuida, peso=1.15)
    cabeza = S.Parte("cabeza", cab, pesos_cabeza, None, 1210, espejo=pesos_cabeza, cortes=4, nitido=1.55, liso=2, minimo=92,
                     cuida=lambda V: np.maximum(.8 * paso_suave(.38, .46, q(V)[:, 0]) * (V[:, 2] > .93), 1.0 * (np.abs(q(V)[:, 1]) > .12) * ((q(V)[:, 2] > .085) | (C.al_ojo(q(V)[:, 0], q(V)[:, 2]) < .13))))
    casi = lambda p: p.HT[p.HV[p.HT].mean(1)[:, 0] > -.03]                     # los mechones del otro lado, que se asoman al medio
    gr = lambda f, a, b: lambda P: (f(P)[0] * a, f(P)[1] * b)
    cuerpo.pinta = pinta_cuerpo(Lana(cuerpo.HV, casi(cuerpo), cuerpo.HN, cae_cuerpo, mide_cuerpo, sem=1), Lana(cuerpo.HV, casi(cuerpo), cuerpo.HN, cae_cuerpo, gr(mide_cuerpo, 1.5, 2.0), 7, sem=3))
    cabeza.pinta = pinta_cabeza(Lana(cabeza.HV, casi(cabeza), cabeza.HN, cae_cabeza, mide_cabeza, sem=2), Lana(cabeza.HV, casi(cabeza), cabeza.HN, cae_cabeza, gr(mide_cabeza, 1.5, 2.0), 7, sem=4))
    al_medio = (np.zeros(3), v3(-1, 0, 0), lambda c: True)
    cortar(cuerpo, [al_medio, (COLLAR + COLLAR_T * .005, COLLAR_T, lambda c: c[1] < -.5)])
    cortar(cabeza, [al_medio, (COLLAR - COLLAR_T * .005, -COLLAR_T, lambda c: True)])
    for p in (cuerpo, cabeza):
        p.medio, p.tuerce = True, vuelca
    return cuerpo_, cab, cuerpo, cabeza


def muestra():
    """La lana sola, para probarla en un minuto: seis fotos planas, sin placa, en .sk/caravana/muestra.png."""
    from mathutils.bvhtree import BVHTree
    import bpy
    CURVAS.update({q: np.array([(9.0, 9, 9), (9, 9, 9.1)]) for q in ("collar", "hocico", "nuca", "mejilla")})
    _, _, cuerpo, cabeza = lanudas()
    salen = []
    # de qué pieza, el medio, desde dónde se mira (vuelta e inclinación) y cuánto entra
    for p, medio_, vuelta, incl, entra in ((cabeza, (0, -.80, 1.05), 90, 5, .42), (cabeza, (0, -.83, 1.05), 40, 5, .36), (cabeza, (0, -.69, 1.05), 150, 25, .36), (cabeza, (0, -.76, 1.0), 60, -25, .36), (cuerpo, (0, -.165, .98), 60, 30, .34), (cuerpo, (0, .2, .50), 60, 0, .40)):
        n = 520
        k = entra / n
        g_, i_ = math.radians(vuelta), math.radians(incl)
        D = v3(math.sin(g_) * math.cos(i_), -math.cos(g_) * math.cos(i_), math.sin(i_))
        der = M.unidad(np.cross(-D, v3(0, 0, 1))[None])[0]
        arr = np.cross(der, -D)
        a = BVHTree.FromPolygons(p.HV.tolist(), p.HT.tolist())
        P, N, C_, donde = [], [], [], []
        for i in range(n):
            for j in range(n):
                c, m, f, _ = a.ray_cast((v3(*medio_) + D + der * (j - n / 2) * k + arr * (i - n / 2) * k).tolist(), (-D).tolist())
                if f is not None:
                    t = p.HT[f]
                    w = S._en_triangulo(np.array(c), *p.HV[t])
                    P.append(np.array(c)); N.append(w @ p.HN[t]); C_.append(w @ p.cav[t]); donde.append((i, j))
        P, N, C_, donde = np.array(P), M.unidad(np.array(N)), np.array(C_), np.array(donde)
        r = p.pinta(P, N, C_, np.ones(len(P)))
        h0 = r["alto"](P)
        gr = np.stack([r["alto"](P + np.eye(3)[q] * .0012) - h0 for q in range(3)], 1) / .0012
        N = M.unidad(N - (gr - (gr * N).sum(1, keepdims=True) * N))
        luz = np.clip(N @ M.unidad(v3(.75, -.35, .60)[None])[0] + .17, 0, 1) / 1.17
        im = np.full((n, n, 3), .35)
        im[donde[:, 0], donde[:, 1]] = np.clip(np.clip(r["color"], 0, 1) ** 2.2 * (1.15 * luz + .28 * r["ao"])[:, None], 0, 1) ** (1 / 2.2)
        salen.append(im)
    im = np.concatenate([np.concatenate(salen[3:], 1), np.concatenate(salen[:3], 1)])
    im = np.concatenate([im, np.ones((*im.shape[:2], 1))], 2)
    b = bpy.data.images.new("m", im.shape[1], im.shape[0], alpha=True)
    b.pixels.foreach_set(im.astype(np.float32).ravel())
    b.filepath_raw, b.file_format = str(T.RAIZ / ".sk/caravana/muestra.png"), "PNG"
    b.save()


def hacer():
    cuerpo_, cab, cuerpo, cabeza = lanudas()
    tronco = esculpir_cuerpo(True)
    x, y, z = C.OJO
    c, rad = H(x, y - .012, z - .003), .058 * LARGO
    O = S.Arcilla(c - rad * 1.3, c + rad * 1.3, .0012)
    O.bola(c, rad)
    mira = M.unidad((GIRA @ v3(.22, 1.0, .02))[None])[0]
    alto_, ancho_ = GIRA[:, 2], GIRA[:, 0]

    def ojo(P, N, cav, ao):
        a, b = N @ ancho_ - mira @ ancho_, N @ alto_ - mira @ alto_
        d = np.hypot(a, b)
        k = np.tile(v3(.150, .082, .048), (len(P), 1)) * (1 + .8 * paso_suave(.55, .25, d) + .3 * fractal(P, 400, 2, 1))[:, None]
        k = mezcla(k, v3(.012, .009, .008), paso_suave(1.05, .85, np.hypot(a / .36, b / .20)))
        k = mezcla(k, v3(.05, .03, .025), paso_suave(.72, .85, d))
        k = mezcla(k, v3(.80, .80, .78), paso_suave(.09, .05, np.hypot(a - .10, b - .34)))
        return dict(color=k, rug=.10, ao=np.maximum(ao, .85))
    cuerpo.tris = 1150                                                        # más o menos lo que le va a tocar: sobre esa malla se apoya el collar
    PIEL[:] = [cuerpo]
    ojo_ = S.Parte("ojo", O, "cabeza", ojo, 44, espejo="cabeza", cortes=2, nitido=2.2, minimo=6, niveles=2)
    partes, orilla = montura(cuerpo_, tronco)
    partes = [cuerpo, cabeza, ojo_] + carga(cuerpo_, tronco) + partes + jaquima(cab, cuerpo_)
    alto = S.LADO // 8
    mechones = cartas(cuerpo, cabeza, orilla, alto)
    # el cuerpo se queda con todos los triángulos que le dejan los demás
    otros = sum(min(q.tris, len(q.HT)) * (2 if q.espejo else 1) for q in partes if q is not cuerpo)
    toca = (11970 - otros - len(mechones["niveles"][0]["T"])) // 2
    cuerpo.borra = lambda c, n: (np.abs(c[:, 1]) < .185) & (np.arctan2(np.abs(c[:, 0]), c[:, 2] - .705) < math.radians(98)) & (np.hypot(c[:, 0], c[:, 2] - .705) < np.interp(-c[:, 1], [-y for y, *_ in TRONCO], [q[2] for q in TRONCO]) - .004)      # lo que tapa la alfombra: esos triángulos van a donde se ven
    cuerpo.tris = toca
    for _ in range(4):
        V, F = Apoyo(cuerpo).V, Apoyo(cuerpo).F
        van = int((~cuerpo.borra(V[F].mean(1), None)).sum())
        cuerpo.tris += toca - van
    print("  al cuerpo le tocan", toca * 2, "triángulos", flush=True)
    S.sacar("caravana", partes, HUESOS, MOVIMIENTOS, paso=PASO, sombreador="caravana", cartas=mechones)


MOVIMIENTOS = {"quieto-loop": (5, quieto), "caminar-loop": (1, caminar), "morir": (1.1, morir)}
if os.environ.get("SOLO_MUEVE"):                              # mover.py: cambia los movimientos sin volver a esculpir nada
    S.sacar("caravana", [], HUESOS, MOVIMIENTOS, paso=PASO)
elif os.environ.get("MUESTRA"):
    muestra()
else:
    hacer()
