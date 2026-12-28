"""El retrato de la caravana: el camello de dos jorobas de arte/unidades/caravana.py, visto de cerca. El del juego no aguanta tan cerca, y así no se encarece: éste es otro,
esculpido con la arcilla de arte/unidades/escultura.py, con pelo de verdad, que nunca entra en la partida. Sale a .sk/retratos/caravana.png, sin fondo: ver taller.py.

La cabeza sale de arte/unidades/camello_cabeza.py, medida sobre camellos de verdad y compartida con el del mapa: hocico corto, alto y ancho, el ojo en la mitad.
Va a la derecha, como el ícono de 1997 (I_UNITLI.RES), pero se aleja un poco: lo que dice «camello» a 46 x 38 es el contorno: la cabeza casi horizontal con su copete, el
cuello en U con la barba, las jorobas detrás. El ícono no cambiaba con el reino: la carga es de lienzo crudo.
gris.sh costado (o tres_cuartos, frente, entero): sólo la forma y sus medidas; para corregir el perfil antes que el pelo. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import os

import numpy as np

import taller as R
from taller import S

import camello_cabeza as C

GRIS = bool(os.environ.get("GRIS"))
# ---------- la cabeza, en su propia medida: x de la nuca (0) al labio (1), y a los costados, z para arriba desde el ojo
LARGO, NUCA = .60, np.array([.500, 0, .785])
GIRA = S.giro(y=7, z=0 if GRIS else -15)                 # casi horizontal, y mira un poco hacia quien lo ve


def H(x, y, z):
    return NUCA + GIRA @ (np.array([x, y, z]) * LARGO)


def de_cabeza(P):
    return (P - NUCA) @ GIRA / LARGO


# el cuello, de la cabeza al pecho: baja, da la vuelta y vuelve a subir al lomo
CUELLO = [(.605, 0, .700), (.640, 0, .575), (.640, 0, .430), (.580, 0, .300), (.460, 0, .220), (.300, 0, .200), (.120, 0, .230)]
GRUESO = [.118, .128, .140, .158, .182, .215, .260]
OJO = C.OJO
# La cabeza está girada hacia quien mira, y eso corre para atrás lo que está al costado: acá el ollar va un poco más adelante y arriba que en la tabla, y la boca es más corta,
# para que en la foto midan como en un camello de perfil
OLLAR = tuple((x + .012, y - .002, z + .012) for x, y, z in C.OLLAR)
COMISURA = .800
OREJA = ((.180, .130, .090), (.075, .245, .185))         # despegada de la lana: de acá a acá
A = R.arcilla((-.80, -.40, -.20), (1.30, .40, 1.06), .0032)


def bola(c, r, k=.03, **q):
    for s in (-1, 1) if c[1] else (1,):
        A.bola(H(c[0], s * c[1], c[2]), np.array(r) * LARGO, k * LARGO, g=GIRA @ S.giro(z=s * q.get("z", 0), y=q.get("y", 0)), saca=q.get("saca", False))


def curva(pts, r, k=.02, saca=False, chato=None):
    for s in (-1, 1) if any(p[1] for p in pts) else (1,):
        A.curva([H(p[0], s * p[1], p[2]) for p in pts], np.array(r) * LARGO, k * LARGO, saca, (GIRA @ np.array(chato[0], float), chato[1]) if chato else None)


def perfil(P):
    """La distancia al bulto de la cabeza, corte por corte, según la tabla."""
    q = de_cabeza(P)
    xs = np.linspace(0, .985, 200)
    t = np.array([C.corte(x) for x in xs])
    x = np.clip(q[..., 0], 0, .985)
    arriba, abajo, ancho, medio = (np.interp(x, xs, t[:, k]) for k in range(4))
    v = q[..., 2] - medio
    alto = np.where(v > 0, arriba - medio, medio - abajo)
    fuera = np.maximum(np.maximum(q[..., 0] - .985, -q[..., 0]), 0) / .030
    u, w = np.abs(q[..., 1]) / ancho, np.abs(v) / alto
    e = np.where(v > 0, 2.0 + .3 * S.paso_suave(.6, .8, x), 2.3)              # el hocico, un poco cuadrado
    k0 = (u ** e + w ** e + fuera ** 2) ** (1 / e)
    return (k0 - 1) * np.minimum(ancho, alto) * LARGO * .8


def cuello_y_cuerpo():
    A.curva([(.22, 0, .150), (-.05, 0, .13), (-.35, 0, .12), (-.75, 0, .11)], [.265, .300, .31, .29], .05, chato=((0, 1, 0), .86))
    for x, alto, cae in ((-.020, .930, .035), (-.440, .900, -.040)):          # las dos jorobas: anchas de abajo, la punta un poco caída
        A.curva([(x, 0, .34), (x + .005, 0, .52), (x + cae * .3, .008, .68), (x + cae, .018, alto - .070)], [.195, .160, .115, .070], .08, chato=((0, 1, 0), .80))
    A.curva(CUELLO, GRUESO, .05, tramos=24, chato=((0, 1, 0), .72))


def cabeza():
    A.pone(perfil, H(-.05, -.25, -.40) - .06, H(1.05, .25, .25) + .06, .035 * LARGO)
    # el entrecejo, las cejas huesudas, la quijada, y el hueco entre la mejilla y el hocico
    bola((.430, 0, .070), (.200, .120, .092), .08)
    bola((.490, .150, .074), (.100, .056, .044), .06, z=-14)
    bola((.330, .120, -.150), (.150, .080, .130), .06)
    curva([(.400, .196, -.075), (.520, .182, -.095), (.640, .148, -.105)], [.030, .028, .014], .05)
    bola((.665, .160, -.020), (.080, .022, .040), .05, saca=True)
    # los morros: el labio de arriba en dos mitades gordas que cuelgan sobre el de abajo, que es flojo y asoma
    bola((.900, .058, -.045), (.078, .066, .062), .035)
    bola((.950, .045, -.092), (.052, .050, .074), .025, y=-12)
    bola((.868, 0, -.168), (.092, .090, .046), .030, y=12)
    bola((.922, 0, -.194), (.050, .062, .036), .022, y=24)
    curva([(.968, 0, .005), (1.004, 0, -.045), (1.000, 0, -.100), (.975, 0, -.125)], [.004, .010, .010, .006], .010, saca=True)
    # la boca, hasta la comisura, que sube
    curva([(1.005, .0, -.150), (.985, .055, -.152), (.945, .100, -.140), (.900, .126, -.118), (.860, .134, -.102), (.825, .134, -.092), (COMISURA, .132, -.086)], [.024, .021, .014, .009, .007, .005, .003], .012, saca=True)
    # la comisura
    bola((COMISURA - .012, .130, -.084), (.022, .016, .030), .02)
    # los ollares: una raja inclinada, cerrada, con el borde de arriba como un párpado
    a, b, c = OLLAR
    curva([(a[0] - .010, a[1] - .006, a[2] + .016), (b[0], b[1] - .004, b[2] + .020), (c[0] + .006, c[1], c[2] + .014)], [.012, .020, .012], .016)
    curva([(a[0], a[1] + .010, a[2]), (b[0], b[1] + .012, b[2]), (c[0], c[1] + .012, c[2])], [.006, .014, .008], .007, saca=True)
    # el hueco del ojo y los párpados: el de arriba, pesado
    x, y, z = OJO
    bola((x, y + .012, z), (.064, .038, .052), .02, saca=True)
    curva([(x - .072, y - .006, z - .006), (x - .040, y + .021, z + .031), (x + .006, y + .028, z + .037), (x + .050, y + .010, z + .021), (x + .072, y - .014, z - .014)], [.012, .020, .024, .018, .009], .012)
    curva([(x - .072, y - .006, z - .006), (x - .034, y + .016, z - .038), (x + .012, y + .017, z - .044), (x + .072, y - .014, z - .014)], [.009, .013, .013, .009], .012)
    # las orejas: chicas, redondas, abiertas para adelante y bien atrás
    for s in (-1, 1):
        a, b = (H(p[0], s * p[1], p[2]) for p in OREJA)
        A.curva([a, a * .55 + b * .45, a * .15 + b * .85, b], np.array([.034, .056, .050, .034]) * LARGO, .012 * LARGO)
        q = GIRA @ np.array([.034, s * .010, .000]) * LARGO                 # el hueco, abierto para adelante
        A.curva([a * .70 + b * .30 + q, a * .40 + b * .60 + q * 1.15, a * .08 + b * .92 + q], np.array([.018, .038, .020]) * LARGO, .008 * LARGO, saca=True)
    A.relieve(lambda p: .0016 * S.fractal(p, 34, 3), .012)


# ---------- el pelo
CLARO, ARENA, PARDO, OSCURO, NEGRO = (.50, .310, .155), (.33, .180, .080), (.125, .056, .024), (.022, .010, .005), (.030, .016, .011)
GRISES = (.42, .315, .235)                     # el pelito corto del hocico
_c = S.suave(CUELLO, 60)


def zonas(P, N):
    """De cada punto: q (en la medida de la cabeza), si es cabeza, y para dónde va y cuánto de abajo tiene el cuello ahí."""
    q = de_cabeza(P)
    d = ((P[:, None, :] - _c[None]) ** 2).sum(-1)
    i = d.argmin(1)
    baja = np.gradient(_c, axis=0)[i]
    baja /= np.linalg.norm(baja, axis=1, keepdims=True)
    adelante = np.cross(baja, (0, 1, 0))                    # del cuello, el lado de la garganta
    garganta = ((P - _c[i]) * adelante).sum(1) / np.interp(i, np.linspace(0, len(_c) - 1, len(GRUESO)), GRUESO)
    cabeza = S.paso_suave(-.02, .10, q[:, 0]) * S.paso_suave(-.36, -.24, q[:, 2])
    cuello = (1 - cabeza) * S.paso_suave(.16, .34, P[:, 0])
    return q, cabeza, cuello, baja, garganta


def raya(x):
    """La raja de la boca, como quedó en cabeza()."""
    return np.interp(x, (COMISURA, .825, .860, .900, .945, .985, 1.005), (-.086, -.092, -.102, -.118, -.140, -.152, -.150))


def a_la_raja(x, z):
    """Qué tan lejos está del ollar de este retrato (OLLAR), que no es el de la tabla."""
    a, b = np.array(OLLAR[0])[[0, 2]], np.array(OLLAR[2])[[0, 2]]
    p, d = np.stack([x, z], -1) - a, b - a
    return np.linalg.norm(p - np.clip(p @ d / (d @ d), 0, 1)[:, None] * d, axis=1)


def a_la_oreja(q):
    """Qué tan lejos está del eje de la oreja, y si es la oreja y no la lana de alrededor."""
    p = np.stack([q[:, 0], np.abs(q[:, 1]), q[:, 2]], 1)
    a, b = np.array(OREJA[0]), np.array(OREJA[1])
    t = ((p - a) @ (b - a)) / ((b - a) @ (b - a))
    return np.linalg.norm(p - a - np.clip(t, 0, 1)[:, None] * (b - a), axis=1), S.paso_suave(.10, .28, t)


def pelaje(P, N, azar):
    """-> para dónde cae, largo, cuánto se para, color, cuánto se enrula, cuánto se junta en mechones"""
    q, cabeza, cuello, baja, garganta = zonas(P, N)
    x, y, z = q[:, 0], np.abs(q[:, 1]), q[:, 2]
    cuerpo = 1 - cabeza - cuello
    atras = (GIRA @ np.array([-1, 0, -.45]))[None]
    m = S.fractal(P, 7, 3, 2)
    # la cara, corta; la lana crece de la mejilla para atrás
    cara = cabeza * S.paso_suave(.34, .50, x + .10 * m)
    # en el cuello parado cae a lo largo; donde da la vuelta, para abajo y un poco atrás, como en el pecho: una sola caída
    cae = cabeza[:, None] * atras + cuello[:, None] * (baja * np.clip(-baja[:, 2:], 0, 1) ** 1.5 + np.array([[-.22, 0, -.80]])) + cuerpo[:, None] * np.array([[-.25, 0, -1.0]])
    largo = cabeza * (.034 - .021 * S.paso_suave(.34, .50, x)) + cuello * (.082 + .026 * m) + cuerpo * (.118 + .040 * m)
    para = .22 + .16 * (1 - cara) * cabeza
    # el copete, entre las orejas y hasta la frente; la melena de la nuca; la barba, de la quijada a lo hondo de la U
    copete = cabeza * S.paso_suave(.03, .10, z + .4 * np.maximum(0, .16 - y)) * S.paso_suave(.46, .36, x + .05 * m) * S.paso_suave(.14, .08, y)
    crin = cuello * S.paso_suave(-.45, -.85, garganta)
    barba = np.maximum(cuello * S.paso_suave(.05, .62, garganta + .18 * m) * S.paso_suave(.22, .42, P[:, 0]), cabeza * S.paso_suave(-.16, -.24, z) * S.paso_suave(.68, .56, x + .05 * m))
    punta_joroba = cuerpo * S.paso_suave(.66, .82, P[:, 2] + .05 * m)
    largo = largo + .048 * crin + .150 * barba * (.80 + .5 * m) + .060 * copete + .040 * punta_joroba
    cae = cae + barba[:, None] * np.array([[-.10, 0, -2.0]]) + copete[:, None] * (GIRA @ np.array([1.2, 0, .7]))[None]
    para = para + .55 * copete + .22 * crin + .30 * punta_joroba - .10 * barba
    # sin pelo: los labios, el borde de los ollares y de los párpados
    dojo = C.al_ojo(x, z)
    lejos, es = a_la_oreja(q)
    oreja = S.paso_suave(.080, .062, lejos) * es * S.paso_suave(-.2, .0, x + .1)
    cerca = S.paso_suave(.17, .08, lejos) * (1 - oreja) * (x > -.15)                 # la lana de alrededor, más corta: que la oreja asome
    largo = largo * (1 - .55 * cerca) * (1 - oreja) + .0085 * oreja
    para = para * (1 - .7 * oreja)
    pelado = np.maximum(S.paso_suave(.105, .070, dojo) * (y > .10), S.paso_suave(.93, 1.0, x) * .35)
    pelado = np.maximum(pelado, S.paso_suave(.034, .014, a_la_raja(x, z)) * (y > .03))
    pelado = np.maximum(pelado, S.paso_suave(.022, .010, np.abs(z - raya(x))) * S.paso_suave(COMISURA - .02, COMISURA + .02, x))
    largo = largo * (1 - .85 * pelado * cabeza)
    # los colores: arena en el lomo y el cuello; el hocico, ceniza claro; oscuro en la barba, el copete, la crin y lo alto de las jorobas
    c = S.mezcla(ARENA, CLARO, np.clip(.48 + .55 * m, 0, 1))
    c = S.mezcla(c, GRISES, cara * S.paso_suave(*C.CENIZA, x + .018 * S.fractal(P, 22, 3, 9)) * .85)
    c = S.mezcla(c, PARDO, cabeza * .52 * S.paso_suave(C.OJERA[1], C.OJERA[0], dojo) * S.paso_suave(.62, .54, x))
    labio = cabeza * S.paso_suave(COMISURA - .06, COMISURA + .04, x) * S.paso_suave(.085, .025, np.abs(z - raya(x)))
    c = c * (1 + .13 * labio * np.sin(150 * x + 45 * z + 5 * m))[:, None]                                       # las arrugas de los labios: talladas, el pelo se paraba
    oscuro = np.maximum.reduce([1.0 * barba, .60 * crin, .75 * copete, .85 * punta_joroba])
    c = S.mezcla(c, S.mezcla(PARDO, OSCURO, np.clip(.45 + .8 * m, 0, 1)), np.clip(oscuro + .12 * m * (oscuro > .05), 0, 1))
    junta = np.clip(.75 * (1 - cara) + .2 * barba, 0, .95) * (1 - oreja)
    c = S.mezcla(c, PARDO, .45 * oreja * S.paso_suave(.0, .4, N @ (GIRA @ np.array([1.0, 0, 0]))))            # el hueco de la oreja, más oscuro
    gira = 1 - .85 * (1 - cabeza)
    return cae, largo * azar.uniform(.55, 1.2, len(P)), para, c * azar.uniform(.80, 1.16, len(P))[:, None], .12 + .75 * (1 - cara) * (cabeza + .45 * (1 - cabeza)), junta, gira


def piel(P, N):
    """El color de abajo del pelo."""
    q, cabeza, _, _, _ = zonas(P, N)
    x, y, z = q[:, 0], np.abs(q[:, 1]), q[:, 2]
    c = np.tile(np.array(ARENA) * .7, (len(P), 1))
    c = S.mezcla(c, (.30, .215, .165), cabeza * S.paso_suave(.70, .90, x))
    c = S.mezcla(c, NEGRO, cabeza * S.paso_suave(.018, .007, a_la_raja(x, z)) * (y > .03))
    dojo = C.al_ojo(x, z)
    c = S.mezcla(c, (.150, .082, .054), cabeza * S.paso_suave(.112, .080, dojo) * (y > .10))
    c = S.mezcla(c, NEGRO, .8 * cabeza * S.paso_suave(.062, .050, dojo) * (y > .10))                       # sólo el borde, pegado al ojo
    c = S.mezcla(c, NEGRO, cabeza * S.paso_suave(.014, .005, np.abs(z - raya(x))) * S.paso_suave(COMISURA - .01, COMISURA + .03, x))
    lejos, es = a_la_oreja(q)
    c = S.mezcla(c, (.115, .062, .042), S.paso_suave(.05, .035, lejos) * es)
    c = S.mezcla(c, NEGRO, cabeza * S.paso_suave(.018, .005, y) * S.paso_suave(.95, .975, x) * (z < .0))
    return c


# ---------- la jáquima y la carga
CUERO, LANA = (.135, .050, .026), (.78, .62, .40)


def vuelta(c, n, aire=.007, g=np.linspace(0, 2 * np.pi, 72, endpoint=False)):
    """Los puntos de una correa que rodea la cabeza por el punto c, en el plano de normal n (en la medida de la cabeza)."""
    n = np.array(n, float) / np.linalg.norm(n)
    a = np.array([0, 1.0, 0])
    b = np.cross(n, a)
    d = (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b) @ GIRA.T
    return R.hasta_la_piel(A, np.repeat(H(*c)[None], len(g), 0), d, aire)


def jaquima():
    cuero, bronce = R.cuero("cuero", CUERO), R.metal("bronce", (.95, .60, .20), .28)
    hocico = vuelta((.690, 0, -.070), (1, 0, .10))
    nuca = vuelta((.270, 0, -.080), (.80, 0, -.36), g=np.linspace(-.12, np.pi + .12, 40))
    R.correa("hocico", hocico, .0235, .0050, cuero, A, cerrada=True)
    R.correa("nuca", nuca, .0215, .0050, cuero, A)
    for s in (-1, 1):
        lado = [H(.688, s * .30, -.090), H(.560, s * .30, -.118), H(.410, s * .30, -.122), H(.268, s * .30, -.104)]
        R.correa(f"mejilla{s}", R.apoyar(A, lado, (0, -s, 0), .007), .0200, .0050, cuero, A)
        for q in (H(.688, s * .30, -.090), H(.268, s * .30, -.104)):
            p = R.apoyar(A, [q], (0, -s, 0), .011)[0]
            R.aro(f"argolla{s}{q[0]:.2f}", p, (0, s, 0), .0215, .0052, bronce)
    # el cabestro: de la argolla del hocico cae y vuelve al lomo
    p = R.apoyar(A, [H(.688, -.30, -.090)], (0, 1, 0), .012)[0]
    R.soga("cabestro", S.suave([p, p + (-.02, -.03, -.12), (.800, -.200, .34), (.660, -.235, .215), (.50, -.265, .195), (.35, -.290, .28), (.22, -.300, .42), (.11, -.23, .60), (.07, -.05, .70)], 60), .0085, R.tela("soga", LANA, 260))


def carga():
    """Los fardos de lienzo crudo, colgados delante y detrás de la joroba, atados con soga; y una alfombra arrollada encima."""
    lienzo, soga = R.tela("lienzo", (.70, .56, .37), 620), R.tela("soga2", (.40, .25, .12), 260)
    for n, (c, r) in enumerate((((-.030, -.300, .330), (.185, .105, .150)), ((-.030, .300, .330), (.185, .105, .150)))):
        B = R.arcilla(np.array(c) - .26, np.array(c) + .26, .004)
        B.caja(c, np.array(r), .085)
        for x in (-.075, .070):
            B.F += .020 * np.exp(-((np.arange(B.n[0]) * B.paso + B.o[0] - c[0] - x) / .016) ** 2)[:, None, None].astype(np.float32)
        B.relieve(lambda p: .010 * S.fractal(p, (9, 9, 5), 3, 4) + .004 * S.lomos(p, (30, 14, 8), 2, 1), .03)
        R.malla(f"fardo{n}", *B.malla(), lienzo)
        for x in (-.075, .070):
            g = np.linspace(0, 2 * np.pi, 60, endpoint=False)
            d = np.stack([g * 0, np.cos(g), np.sin(g)], 1)
            R.soga(f"ata{n}{x}", R.hasta_la_piel(B, np.repeat((np.array(c) + (x, 0, 0))[None], 60, 0), d, .004), .0095, soga, cerrada=True)
    # las sogas que cruzan el lomo, delante de la joroba
    g = np.linspace(-2.7, 2.7, 80)
    for x in (-.115, .150):
        R.soga(f"cruza{x}", R.hasta_la_piel(A, np.repeat([[x, 0, .25]], 80, 0), np.stack([g * 0, np.sin(g), np.cos(g)], 1), .016), .0110, soga)


def en_gris():
    """La forma sola, de costado, y lo que mide cada corte de la cabeza (sin el cuello, que entra después)."""
    print("LISTA medidas: del ojo a la punta %.2f" % (1 - OJO[0]))
    for x in np.arange(.3, 1.0, .1):
        z, y = np.linspace(-.42, .34, 400), np.linspace(0, .34, 300)
        d = A.mide(np.array([H(x, 0, k) for k in z])) < 0
        medio = C.corte(x)[3]
        a = A.mide(np.array([H(x, k, medio) for k in y])) < 0
        print("LISTA x %.1f: arriba %.3f, abajo %.3f, alto %.3f, ancho %.3f" % (x, z[d].max(), z[d].min(), z[d].max() - z[d].min(), 2 * y[a].max()))


cabeza()
if GRIS:
    en_gris()
cuello_y_cuerpo()
V, F = A.malla()
if GRIS:
    R.malla("gris", V, F, R.liso("gris", (.42, .42, .42)))
    for s in (-1, 1):
        R.ojo(f"ojo{s}", H(OJO[0], s * (OJO[1] - .022), OJO[2] - .002), .058 * LARGO, (0, s, 0))
    cuanto = {"costado": 0, "tres_cuartos": 35, "frente": 80}
    v = os.environ["GRIS"]
    R.foto("gris_" + v, mira=H(.45, 0, -.10) if v in cuanto else (.35, 0, .44), alto=.60 if v in cuanto else 1.35, de_frente=cuanto.get(v, 0), de_arriba=3 if v in cuanto else 0)
    raise SystemExit
R.malla("camello", V, F, R.piel("piel"), color=piel)
for s in (-1, 1):
    R.ojo(f"ojo{s}", H(OJO[0], s * (OJO[1] - .022), OJO[2] - .002), .058 * LARGO, H(OJO[0] + .10, s * (OJO[1] + .25), OJO[2]) - H(*(OJO * np.array([1, s, 1]))))
    # las pestañas, largas, del párpado de arriba
    x, y, z = OJO
    raiz = S.suave([H(x - .052, s * (y + .012), z + .014), H(x - .018, s * (y + .040), z + .020), H(x + .022, s * (y + .040), z + .018), H(x + .058, s * (y + .014), z - .002)], 46)
    R.pestanas(f"pestanas{s}", raiz, GIRA @ np.array([.45, s * 1.0, -.30]), .098 * LARGO, NEGRO, 170)
    # los bigotes, ralos, de los dos labios
    az = np.random.RandomState(17 + s)
    lados = np.array([[az.uniform(.87, .955), s * .30, az.choice((az.uniform(-.09, -.03), az.uniform(-.19, -.15)))] for _ in range(46)])
    raiz = np.asarray(R.apoyar(A, [H(*p) for p in lados], (0, -s, 0), 0))
    raiz = raiz[(np.abs(A.mide(raiz)) < .002) & (de_cabeza(raiz)[:, 1] * s > .03)]                 # los que no dieron con la cara, afuera
    R.pestanas(f"bigotes{s}", raiz, GIRA @ np.array([.55, s * .8, -.75]), .050 * LARGO, (.10, .06, .04), 40)
R.pelo("pelo", V, F, pelaje, 560000, .00080, mechones=6500, junto=.058)
jaquima()
carga()
R.foto("caravana", mira=(.390, 0, .495), alto=1.17, de_frente=24, de_arriba=3, chispa=(H(OJO[0], -OJO[1], OJO[2]), GIRA @ np.array([.42, -1.0, -.02])))
