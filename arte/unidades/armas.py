"""Lo que comparten las seis armas de guerra: la rueda maciza con púas, el madero hachado con sus zunchos, los clavos, la soga enrollada, el caño, los tirantes que
siguen a lo que atan y las llamas. Lo cargan catapulta.py, balista.py, lanzallamas.py, canon.py, puercoespin.py y unicornio.py:

    import armas as A
    T, malla = A.T, A.malla

Suma al taller dos cosas, sin tocarlo: un hueso puede cambiar de tamaño (grados, corrido, talla), y los de A.ESCONDIDOS no se ven fuera del movimiento que los nombra
(la llama, el humo, una bala que ya salió). Texturas propias: atlas_armas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import taller_unidad as T

T.familia("armas")
import bpy  # noqa: E402
import malla  # noqa: E402
import numpy as np  # noqa: E402
from formas import cordon, volumen  # noqa: E402,F401: los guiones los toman de acá
from mathutils.geometry import tessellate_polygon  # noqa: E402
from malla import ARRIBA, V, pieza, por, ruido, terna, uvr  # noqa: E402

ESCONDIDOS = set()       # huesos que no se ven si el movimiento no los nombra
LUZ = set()              # huesos de lo que arde: sin mugre ni sombra propia
NADA = .001
# Las armas ruedan: con el barro y la sombra del piso horneados abajo, la mancha subiría con la rueda. El barro lo ponen las piezas, parejo
SACAR = dict(tuerce=0, piso=False, barro=.004, suciedad=.8)
X, Y = V((1, 0, 0)), V((0, 1, 0))
OSCURO, VIEJO, CLARO = (.62, .58, .55), (.84, .80, .76), (1.18, 1.14, 1.08)


# ---------- al taller le falta: tamaño por hueso, y que lo que arde no lleve sombra
class Arma(T.Cuerpo):
    """Para calcular las sombras de los rincones, cada rueda y lo que arde se apartan del resto: la rueda gira y se suelta, y llevaría pintada la sombra del carro.
    Vuelven a su lugar al armar el objeto."""
    def _apartar(s, va):
        suyos = sorted({h for w in s.W for h in w if h.startswith("rueda") or h in LUZ})
        for i, w in enumerate(s.W):
            h = next(iter(w))
            if h in suyos:
                s.P[i] = s.P[i] + X * (va * 4 * (suyos.index(h) + 1))

    def hornear(s, *a, **k):
        color, cuenta = list(s.C), {}
        s._apartar(1)
        super().hornear(*a, **k)
        for q in s.T:
            h = next(iter(s.W[q[0]]))
            cuenta[h] = cuenta.get(h, 0) + 1
        print(f"  {'de lejos' if malla.BAJO else 'de cerca'}: " + ", ".join(f"{h} {n}" for h, n in sorted(cuenta.items(), key=lambda q: -q[1])))
        for i, w in enumerate(s.W):
            if LUZ & w.keys():
                s.C[i], s.A[i], s.G[i] = color[i], 1.0, False

    def objeto(s, *a, **k):
        s._apartar(-1)
        return super().objeto(*a, **k)


def _pose(p, h):
    if p is None:
        return (*T._pose(None), (NADA if h in ESCONDIDOS else 1.0,) * 3)
    if not isinstance(p[0], (tuple, list)):
        p = (p, (0, 0, 0))
    t = p[2] if len(p) > 2 else 1.0
    return (*T._pose(p[:2]), tuple(max(NADA, q) for q in (t if isinstance(t, (tuple, list)) else (t,) * 3)))


def _mover(esq, movimientos):
    """El _mover del taller, más el tamaño."""
    bpy.context.scene.render.fps = T.FPS
    esq.animation_data_create()
    nombres = [b.name for b in esq.data.bones]
    for nombre, (dura, f) in movimientos.items():
        n = round(dura * T.FPS)
        assert abs(n / T.FPS - dura) < 1e-6, f"{nombre}: {dura} s no son cuadros enteros de un treintavo"
        poses = [f(i / n, i / T.FPS) for i in range(n + 1)]
        act = bpy.data.actions.new(nombre)
        act.use_fake_user = True
        for h in nombres:
            antes, giros, lugares, tallas = None, [], [], []
            for p in poses:
                assert not set(p) - set(nombres), f"{nombre}: no hay ningún hueso {set(p) - set(nombres)}"
                q, l, t = _pose(p.get(h), h)
                q = -q if antes and antes.dot(q) < 0 else q
                antes = q
                giros.append(q)
                lugares.append(l)
                tallas.append(t)
            if nombre.endswith("-loop"):
                assert abs(giros[0].dot(giros[-1])) > .9999 and (lugares[0] - lugares[-1]).length < .004, f"{nombre}: {h} no termina donde empezó"
            for ruta, vals, reposo in (("rotation_quaternion", np.array(giros), None), ("location", np.array(lugares), 0), ("scale", np.array(tallas), 1)):
                if reposo is not None and np.abs(vals - reposo).max() < 1e-6:
                    continue
                for c in range(vals.shape[1]):
                    fc = act.fcurves.new(f'pose.bones["{h}"].{ruta}', index=c, action_group=h)
                    fc.keyframe_points.add(len(vals))
                    fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(vals)), vals[:, c]], 1).ravel())
                    fc.keyframe_points.foreach_set("interpolation", [1] * len(vals))
                    fc.update()
        esq.animation_data.action = act
    esq.animation_data.action = None


T.Cuerpo, T._mover = Arma, _mover
T.TRES = T.TRES.replace("unidad_tropa.gdshader", "armas_tropa.gdshader")      # el mismo material, más lo que arde: armas.gdshaderinc


# ---------- madera ----------
def madero(m, a, b, ancho, alto, tono=1.0, reg="madero", x=None, arriba=ARRIBA, **k):
    """Una viga hachada, con los cantos gastados."""
    k = {"bisel": .16, "desgaste": 1.25} | k
    m.viga(a, b, ancho, alto, arriba=arriba, reg=reg, tono=por(terna(tono), m.r.uniform(.90, 1.10)), x=x, **k)


def pintada(m, a, b, ancho, alto, tono=1.0, **k):
    """La misma viga, pintada del color del reino."""
    madero(m, a, b, ancho, alto, tono, reg="pintado", x=1.0, **k)


@pieza
def zuncho(m, a, b, t, ancho, alto, largo=.035, arriba=ARRIBA, reg="hierro", tono=1.15, x=None, grueso=.006, clavos=True):
    """Una faja que abraza una viga de a a b, en t (de 0 a 1): de hierro, o pintada con reg="pintado", x=1. Se le ven los cuatro lados."""
    a, b = V(a), V(b)
    eje = (b - a).normalized()
    c = a.lerp(b, t)
    m.viga(c - eje * largo / 2, c + eje * largo / 2, ancho + grueso * 2, alto + grueso * 2, arriba=arriba, reg=reg, tono=tono, x=x, bisel=0, caps=False)
    if clavos and not malla.BAJO:
        arr = (V(arriba) - eje * eje.dot(V(arriba))).normalized()
        lado = eje.cross(arr)
        for d, h in ((arr, alto), (lado, ancho), (-lado, ancho)):
            clavo(m, c + d * (h / 2 + grueso), d, .0075)


@pieza
def clavo(m, p, n, r=.008, tono=1.5, reg="hierro"):
    """La cabeza de un clavo: cuatro caras. Sólo de cerca."""
    if malla.BAJO:
        return
    n = V(n).normalized()
    a = n.orthogonal().normalized()
    b = n.cross(a)
    g = m.r.uniform(0, 1.5)
    q = [V(p) + (a * math.cos(g + i * math.pi / 2) + b * math.sin(g + i * math.pi / 2)) * r for i in range(4)]
    alto = V(p) + n * r * .6
    for i in range(4):
        j = (i + 1) % 4
        m.cara([q[i], q[j], alto], [uvr(reg, .05, .05), uvr(reg, .07, .05), uvr(reg, .06, .07)], n + (q[i] + q[j]) / 2 - V(p), terna(tono))


@pieza
def atado(m, a, b, t, r, vueltas=4, grueso=.011, tono=1.0, lados=6, soga=(.74, .66, .56)):
    """Soga dada vuelta alrededor de un palo que va de a a b, en t."""
    tono = por(soga, tono)
    a, b = V(a), V(b)
    G = (b - a).to_track_quat("Z", "Y").to_matrix()
    eje = (b - a).normalized()
    c = a.lerp(b, t) - eje * grueso * vueltas
    if malla.BAJO:
        m.torno(c, [(r + grueso * .7, 0), (r + grueso * .9, grueso * vueltas * 2)], 6, "cuerda", tono, giro=G)
        return
    for k in range(vueltas):
        m.torno(c + eje * grueso * 2 * k, [(r, 0), (r + grueso, grueso), (r, grueso * 2)], lados, "cuerda", por(terna(tono), m.r.uniform(.82, 1.12)), giro=G, fase=m.r.uniform(0, 1))


# ---------- hierro ----------
@pieza
def pua(m, p, d, largo=.055, r=.017, lados=5, tono=1.0, base=False, doblada=0.0):
    """Una púa de hierro que nace en p y apunta a d: herrumbre en la raíz y la punta brillante."""
    p, d = V(p), V(d).normalized()
    n = max(3, lados - 2) if malla.BAJO else lados
    if malla.BAJO:                                   # de lejos, un poco más gordas y claras: si no, no se ven
        largo, r, tono = largo * 1.12, r * 1.30, por(terna(tono), 1.35)
    a = d.orthogonal().normalized()
    b = d.cross(a)
    g0 = m.r.uniform(0, 6.28)
    curva = (a * m.r.uniform(-1, 1) + b * m.r.uniform(-1, 1)) * doblada * largo
    # un punto por lado en la raíz, otro al medio (de cerca) y la punta
    filas = [(0, 1.0)] + ([(.42, .60)] if not malla.BAJO else []) + [(1, 0)]
    t = por(terna(tono), m.r.uniform(.92, 1.10))
    ids = []
    for f, w in filas:
        ids.append([m.vert(p + d * largo * f + curva * f * f + (a * math.cos(g0 + 2 * math.pi * i / n) + b * math.sin(g0 + 2 * math.pi * i / n)) * r * w,
                           a * math.cos(g0 + 2 * math.pi * i / n) + b * math.sin(g0 + 2 * math.pi * i / n) + d * r / largo,
                           uvr("pua", .012 + .615 * f, .012 + .115 * abs(2 * i / n - 1)), t) for i in range(n + 1)])
    for f in range(len(ids) - 1):
        for i in range(n):
            m.tri(ids[f][i], ids[f][i + 1], ids[f + 1][i + 1])
            if f + 1 < len(ids) - 1:
                m.tri(ids[f][i], ids[f + 1][i + 1], ids[f + 1][i])
    if base and not malla.BAJO:                      # la arandela donde se clava
        m.torno(p - d * .002, [(r * 1.5, 0), (r * 1.35, .006), (r * .9, .008)], 6, "hierro", 1.1, giro=d.to_track_quat("Z", "Y").to_matrix())


@pieza
def hoja(m, base, eje, ancha, largo, ancho, tono=1.0, grueso=.16):
    """Un hierro de lanza ancho y claro, con el nervio al medio y el filo brillante. ancha = para dónde es ancho."""
    base, eje = V(base), V(eje).normalized()
    a = (V(ancha) - eje * V(ancha).dot(eje)).normalized()
    n = eje.cross(a)
    perfil = [(0, .24), (.22, .92), (.36, 1.0), (.68, .58), (1, 0)] if malla.BAJO else [(0, .24), (.08, .50), (.20, .90), (.33, 1.0), (.52, .82), (.74, .46), (.90, .17), (1, 0)]
    for sa in (-1, 1):
        for sn in (-1, 1):
            nn = (n * sn + a * sa * grueso * 2.2).normalized()
            ids = [(m.vert(base + eje * largo * f + n * sn * ancho * grueso * (.35 + .65 * w) * (1 - f ** 5), nn, uvr("pua", .20 + .42 * f, .020), terna(tono)),
                    m.vert(base + eje * largo * f + a * sa * ancho * w / 2, (nn + a * sa * .5).normalized(), uvr("pua", .30 + .33 * f, .020 + .10 * max(w, .1)), por(terna(tono), 1.22))) for f, w in perfil]
            for (p0, q0), (p1, q1) in zip(ids, ids[1:]):
                m.tri(p0, q0, q1)
                m.tri(p0, q1, p1)


@pieza
def domo(m, p, d, r, alto=.55, tono=1.0, reg="fundido", x=None):
    """La maza de hierro de una rueda: media bola sobre su aro."""
    d = V(d).normalized()
    G = d.to_track_quat("Z", "Y").to_matrix()
    if malla.BAJO:
        m.torno(p, [(r, 0), (r * .72, r * alto * .72), (.002, r * alto)], 8, reg, tono, giro=G, x=x)
        return
    m.torno(p, [(r * 1.22, 0), (r * 1.20, .008), (r * 1.02, .011)], 10, "hierro", 1.05, giro=G)
    m.torno(p, [(r, .006), (r * .93, r * alto * .42), (r * .70, r * alto * .76), (r * .36, r * alto * .95), (.002, r * alto)], 10, reg, tono, giro=G, x=x)


@pieza
def tubo_de_hierro(m, a, b, perfil, lados=14, reg="fundido", tono=1.0, giro=0.0, x=None, adentro=False):
    """El caño, la caldera: perfil = [(por dónde va de a a b, radio)]. La franja da dos vueltas justas alrededor, sin costura."""
    a, b = V(a), V(b)
    eje = b - a
    L = eje.length
    eje.normalize()
    u = eje.orthogonal().normalized()
    v = eje.cross(u)
    n = max(6, lados // 2) if malla.BAJO else lados
    n += n % 2
    al = malla.alto_reg(reg)
    u0 = m.r.uniform(0, 1)
    for media in range(2):
        ids = []
        for i in range(n // 2 + 1):
            g = giro + math.pi * media + 2 * math.pi * i / n
            d = u * math.cos(g) + v * math.sin(g)
            fila, l = [], 0.0
            for k, (f, r) in enumerate(perfil):
                p, q = perfil[max(k - 1, 0)], perfil[min(k + 1, len(perfil) - 1)]
                if k:
                    l += math.hypot((f - perfil[k - 1][0]) * L, r - perfil[k - 1][1])
                nn = (d * (q[0] - p[0]) * L - eje * (q[1] - p[1])) * (-1 if adentro else 1)
                fila.append(m.vert(a + eje * L * f + d * r, nn if nn.length > 1e-7 else d, uvr(reg, u0 + l, .002 + (al - .004) * i / (n // 2)), terna(tono(f) if callable(tono) else tono), x))
            ids.append(fila)
        for i in range(n // 2):
            for k in range(len(perfil) - 1):
                m.tri(ids[i][k], ids[i + 1][k], ids[i + 1][k + 1])
                m.tri(ids[i][k], ids[i + 1][k + 1], ids[i][k + 1])


@pieza
def silueta(m, x, pts, grueso, reg="tablon", tono=1.0, lado=0, borde=1.12, pinta=None):
    """Una tabla recortada: pts = su contorno (y, z), parada de adelante a atrás y centrada en x. Con «tablon» se le ven los tablones y sus clavos."""
    al = malla.alto_reg(reg)
    y0, z0 = min(p[0] for p in pts), min(p[1] for p in pts)
    ajuste = min(1.0, (al - .012) / (max(p[1] for p in pts) - z0))
    u0 = m.r.uniform(.05, max(.06, malla.ancho_reg(reg) - 1.3)) if not malla.se_repite(reg) else m.r.uniform(0, 1)
    en = lambda p: uvr(reg, u0 + p[0] - y0, al - .006 - (p[1] - z0) * ajuste)
    tris = tessellate_polygon([[V((0, *p)) for p in pts]])
    for s in (-1, 1):
        if lado and s != lado:
            continue
        ids = [m.vert((x + s * grueso / 2, *p), X * s, en(p), terna(tono)) for p in pts]
        for q in tris:
            m.tri(*(ids[i] for i in q))
    giro = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = V((0, b[1] - a[1], a[0] - b[0])) * (1 if giro > 0 else -1)
        L = n.length
        m.cara([(x - grueso / 2, *a), (x - grueso / 2, *b), (x + grueso / 2, *b), (x + grueso / 2, *a)], [uvr("madero", .1, .05), uvr("madero", .1 + L, .05), uvr("madero", .1 + L, .05 + grueso), uvr("madero", .1, .05 + grueso)], n, por(terna(tono), borde))


@pieza
def anillo(m, c, eje, afuera, adentro, grueso, reg="madero", tono=1.0, x=None, lados=14, chaflan=.014):
    """Un disco grueso de madera con un agujero: los que sostienen la flecha, la corona de arriba."""
    h, q = grueso / 2, 0 if malla.BAJO else chaflan
    G = V(eje).to_track_quat("Z", "Y").to_matrix()
    n = 9 if malla.BAJO else lados
    # cada cara aparte, para que el canto quede vivo
    for perfil, t in (([(afuera, -h + q), (afuera, h - q)], .92), ([(adentro, h), (adentro, -h)], .55), ([(afuera - q, h), (adentro, h)], 1.08), ([(adentro, -h), (afuera - q, -h)], 1.0),
                      *([([(afuera, h - q), (afuera - q, h)], 1.3), ([(afuera - q, -h), (afuera, -h + q)], 1.3)] if q else [])):
        _vuelta(m, V(c), G, perfil, n, reg, por(terna(tono), t), x)


def _vuelta(m, c, G, perfil, n, reg, tono, x):
    """Un tramo de torno con las normales derechas y la franja sin estirar."""
    (r0, z0), (r1, z1) = perfil
    L = math.hypot(r1 - r0, z1 - z0)
    v = min(malla.alto_reg(reg) - .008, L)
    nn = V((z1 - z0, 0, r0 - r1)).normalized()
    ids = []
    for i in range(n + 1):
        g = 2 * math.pi * i / n
        gira = lambda r, z: G @ V((r * math.cos(g), r * math.sin(g), z))
        ids.append([m.vert(c + gira(r, z), G @ V((nn.x * math.cos(g), nn.x * math.sin(g), nn.z)), uvr(reg, g * max(r0, r1), .004 + v * k), tono, x) for k, (r, z) in enumerate(perfil)])
    for a, b in zip(ids, ids[1:]):
        m.tri(a[0], b[0], b[1])
        m.tri(a[0], b[1], a[1])


# ---------- ruedas ----------
@pieza
def rueda(m, c, r, ancho, puas=9, largo=.061, lados=8, panza=.78, maza=.46, caras=(-1, 1), pintar=True, tono=1.0, aros=False, fase=math.pi / 4, mazas=None, gruesa=.027, reino=lambda q: q % 2 == 0):
    """La rueda maciza de las armas: un tambor de tablones gruesos con púas, los cantos comidos y una maza de hierro. El eje va de este a oeste.
    La mitad de los tablones, de a cuartos, va del color del reino: parada, el de arriba; andando, se ve en cualquier vuelta. panza = el radio en los costados, respecto del medio."""
    c = V(c)
    n = 8 if malla.BAJO else lados
    d = lambda g: V((0, math.cos(g), math.sin(g)))
    xs = [(-.5, panza), (-.27, 1.0), (.27, 1.0), (.5, panza)]
    for i in range(n):
        g0, g1 = fase + 2 * math.pi * i / n, fase + 2 * math.pi * (i + 1) / n
        gm = (g0 + g1) / 2
        suya = pintar and reino(int(4 * (i + .01) / n))
        reg = "pintado" if suya else "madero"
        salta = 0 if malla.BAJO else m.r.uniform(-.005, .004)
        t = por(terna(tono), m.r.uniform(.86, 1.12) * (1.0 if not suya else 1.02))
        u0, abre = m.r.uniform(0, 1), 0 if malla.BAJO else .0035 / r
        for k, ((xa, ra), (xb, rb)) in enumerate(zip(xs, xs[1:])):
            q = [c + X * (ancho * x_) + d(g) * ((r + salta) * rr) for x_, rr, g in ((xa, ra, g0 + abre), (xb, rb, g0 + abre), (xb, rb, g1 - abre), (xa, ra, g1 - abre))]
            lados_ = X * ((k - 1) * 1.1)
            nn = [(d(gm) * .65 + d(g) * .35 + lados_ * .8).normalized() for g in (g0, g0, g1, g1)]
            a, b = u0 + (xa + .5) * ancho * 1.15, u0 + (xb + .5) * ancho * 1.15
            m.cara(q, [uvr(reg, a, .002), uvr(reg, b, .002), uvr(reg, b, .141), uvr(reg, a, .141)], d(gm) + lados_, t if k == 1 else por(t, .88), normales=nn, x=1.0 if suya else None)
    if not malla.BAJO:                                  # el fondo oscuro que se ve por las juntas
        m.torno(c - X * ancho * .28, [(r * .955, 0), (r * .955, ancho * .56)], n, "hueco", 1.0, giro=X.to_track_quat("Z", "Y").to_matrix(), fase=fase)
        if aros:
            for s in (-1, 1):
                m.torno(c + X * (s * ancho * .27 - .011), [(r * 1.0, -.002), (r * 1.028, .002), (r * 1.028, .020), (r * 1.0, .024)], lados, "hierro", 1.25, giro=X.to_track_quat("Z", "Y").to_matrix(), fase=fase)
    for s in caras:
        k = n
        q = [c + X * (s * ancho * .5) + d(fase + 2 * math.pi * i / k) * (r * panza) for i in range(k)]
        vuelta = m.r.uniform(0, 6.28)
        uv = [uvr("cara", .25 + .238 * math.cos(vuelta + 2 * math.pi * i / k), .25 + .238 * math.sin(vuelta + 2 * math.pi * i / k)) for i in range(k)]
        m.cara(q, uv, X * s, por(terna(tono), m.r.uniform(.9, 1.1)))
        if maza and (mazas is None or s in mazas):
            domo(m, c + X * (s * ancho * .5), X * s, r * maza, .62, 1.0)
    for i in range(puas if not malla.BAJO else max(puas * 2 // 3, 4)):
        N = puas if not malla.BAJO else max(puas * 2 // 3, 4)
        g = fase + 2 * math.pi * (i + .5) / N + (0 if malla.BAJO else m.r.uniform(-.05, .05))
        s = (-1) ** i
        pua(m, c + X * (s * ancho * .24) + d(g) * r * .985, d(g) + X * s * .32, largo, gruesa, tono=1.22)


def rodar(f, *ruedas, vueltas=1):
    """Lo que gira para adelante (hacia el sur) mientras anda."""
    return {h: (360 * vueltas * f, 0, 0) for h in ruedas}


def onda(f, fase=0.0):
    return math.sin(2 * math.pi * (f + fase))


# ---------- lo que sigue a otra cosa, y lo que arde ----------
def tirante(m, hueso, p, largo, r=.0075, tono=1.0):
    """Una soga que después estirar() lleva de p a donde haga falta: se modela parada."""
    with m.en(hueso):
        cordon(m, [V(p) + ARRIBA * largo * k / 3 for k in range(4)], r, tono=tono)


def estirar(p, q, largo):
    """La pose del tirante para que vaya de p a q, dos puntos en el plano de adelante y atrás (y, z), o en el espacio."""
    if len(p) == 2:
        p, q = (0, *p), (0, *q)
    d = V(q) - V(p)
    giro = ARRIBA.rotation_difference(d).to_euler("XYZ")
    return tuple(math.degrees(g) for g in giro), (0, 0, 0), (1, 1, d.length / largo)


def girado(p, eje, grados):
    """Dónde queda p = (y, z) después de girar tantos grados alrededor de eje = (y, z), como giran los huesos en X."""
    g = math.radians(grados)
    y, z = p[0] - eje[0], p[1] - eje[1]
    return eje[0] + y * math.cos(g) - z * math.sin(g), eje[1] + y * math.sin(g) + z * math.cos(g)


CHICA = 20               # las llamas se modelan así de chicas, adentro de algo; el movimiento los agranda


@pieza
def llamarada(m, p, d, largo, ancho, lenguas=7, tono=1.0, abre=.35, desparejo=.5):
    """Un chorro de fuego que sale de p hacia d: lenguas finas, torcidas y encimadas, que el material deshilacha en los bordes. Se modela CHICA veces más chico."""
    p, d = V(p), V(d).normalized()
    a = d.orthogonal().normalized()
    b = d.cross(a)
    k = max(min(2, lenguas), lenguas // 2) if malla.BAJO else lenguas
    n = 4 if malla.BAJO else 6
    eje = [(0, .42), (.30, 1.0), (.64, .66), (1.0, .05)] if malla.BAJO else [(0, .42), (.14, .84), (.34, 1.0), (.58, .74), (.80, .40), (1.0, .05)]
    for i in range(k):
        g, j = 2.4 * i + .5, (0 if i == 0 else 1)
        lado = a * math.cos(g) + b * math.sin(g)
        L = largo * (1.0 if i == 0 else m.r.uniform(1 - desparejo, .95)) / CHICA
        w = ancho * (.60 if i == 0 else m.r.uniform(.28, .50)) / CHICA
        va = (d + lado * abre * j * m.r.uniform(.5, 1.2)).normalized()
        tuerce = (a * m.r.uniform(-1, 1) + b * m.r.uniform(-1, 1)) * L * .16
        s1 = va.orthogonal().normalized()
        s2 = va.cross(s1)
        v0 = m.r.uniform(.0, .07)
        ids = []
        for f, q in eje:
            c = p + lado * j * ancho * .20 / CHICA + va * L * f + tuerce * math.sin(f * 4.5 + i) * f
            ids.append([m.vert(c + (s1 * math.cos(h) + s2 * math.sin(h)) * w * q, s1 * math.cos(h) + s2 * math.sin(h), uvr("fuego", .015 + .60 * f, .012 + v0 + .12 * abs(2 * t / n - 1)), terna(tono))
                        for t, h in ((t, 6.283 * t / n) for t in range(n + 1))])
        for f in range(len(eje) - 1):
            for t in range(n):
                m.tri(ids[f][t], ids[f][t + 1], ids[f + 1][t + 1])
                m.tri(ids[f][t], ids[f + 1][t + 1], ids[f + 1][t])


def sale(t, desde, hasta, tope=1.0):
    """El tamaño de algo que aparece de golpe en «desde», crece y se apaga en «hasta»: para una llama."""
    if t <= desde or t >= hasta:
        return NADA
    f = (t - desde) / (hasta - desde)
    return CHICA * tope * (min(1, f / .22) ** .6) * (1 - max(0, (f - .45) / .55) ** 1.6)
