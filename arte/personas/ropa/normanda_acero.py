"""El acero del soldado y el general normandos: el yelmo ceñido con sus viseras, el gorjal y el faldar; y cómo se plancha o se pliega una tela ya caída. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import fundas as F
import guardarropa as G
import medidas
import telas as T
from entrega import normales

A = lambda *p: np.array(p, float)
suave = T.suave
ACERO = T.rgb(.55, .53, .49)                         # más oscuro que el de hoy, que al sol parecía yeso
OJOS = {"baja": ((0, 57, .0165, .0185),), "hocico": ((-29, 24, .0095, .0125), (29, 24, .0095, .0125))}      # las ranuras: el medio y hasta dónde, en grados, y cuánto bajan y suben desde los ojos
CARA = (43, -.072, .040)                              # la abertura del yelmo: cuántos grados de cada lado, y desde dónde hasta dónde, medido desde los ojos


def yelmo_cenido(k, chapa, chapa_visera, filo, viseras={"baja": 0}, hueco=.0145, nuca=0):
    """Yelmo que copia el cráneo a `hueco` de distancia, sin aire arriba, abierto en la cara. viseras: cuáles y de qué clase (0, la llevan todos): "baja", con una ranura ancha y el filo de la nariz;
    "hocico", baja, en punta y con una ranura por ojo; "alta", levantada y apoyada en la copa. nuca: cuánto más baja y se abre sobre el cuello, para el que no lleva gorjal. Devuelve el yelmo y una lista con las viseras y los bordes."""
    o, cu = k.J["ojos"], k.J["cuello"]
    y0 = o[1] + .085
    V = k.V[np.unique(k.tri("cabeza"))]
    V = V[V[:, 2] > o[2] - .125]
    nariz = (np.abs(V[:, 0]) < .026) & (V[:, 1] < o[1] - .004) & (V[:, 2] < o[2] + .02)
    oreja = (np.abs(V[:, 0]) > .070) & (V[:, 2] < o[2] + .035)
    g = np.arange(900) + .5                                                       # direcciones parejas en la esfera
    fi, ph = np.arccos(1 - 2 * g / 900), np.pi * (1 + 5 ** .5) * g
    D = np.stack([np.cos(ph) * np.sin(fi), np.sin(ph) * np.sin(fi), np.cos(fi)], 1)
    apoyo = np.maximum((V[~nariz & ~oreja] @ D.T).max(0) + hueco, (V[oreja] @ D.T).max(0) + .003)          # las orejas van aplastadas adentro

    def radio(c, d):
        """Hasta dónde llega la chapa desde c hacia cada d."""
        co = d @ D.T
        return np.where(co > .03, (apoyo - c @ D.T) / np.maximum(co, .03), 9).min(-1)
    n = 64
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)                             # 0 atrás; crece por su derecha; pi, adelante
    d = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
    ec, men = o[2] + .030, V[V[:, 1] < o[1] + .02][:, 2].min()                     # lo más ancho del cráneo, y el mentón
    zs = np.linspace(cu[2] - .012 - nuca, ec, 21)
    cuello = k.anillo(A(0, cu[1] + .004, cu[2] + .040), (0, 0, 1), (0, -1, 0), 120, k.tri("cuello"), .017) - A(0, y0, 0)
    c_ = np.interp(th, *(lambda q, i: (q[i], np.linalg.norm(cuello[i, :2], axis=1)))(*(lambda q: (q, np.argsort(q)))(np.arctan2(-cuello[:, 0], cuello[:, 1]) % (2 * np.pi))), period=2 * np.pi)
    R = []
    for z in zs:
        alto = radio(A(0, y0, max(z, men + .008)), d)
        m = suave(men - .036, men + .002, z)
        R.append(c_ * (1 - m) + alto * m)
    R = np.array(R)
    for _ in range(3):
        R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
        R = (np.roll(R, 1, 1) + 4 * R + np.roll(R, -1, 1)) / 6
    R += nuca * .36 * suave(cu[2] + .030, zs[0], zs)[:, None]
    lado = lambda x: np.exp(-(x / .011) ** 2)
    filas = [A(0, y0, 0) + d * r[:, None] + A(0, 0, z) for r, z in zip(R, zs)]
    for e in np.radians(np.linspace(0, 90, 13)[1:]):                              # el casquete, con un filo apenas marcado de adelante a atrás
        q = d * np.cos(e) + A(0, 0, np.sin(e))
        c = A(0, y0, ec)
        P = c + q * (radio(c, q) * (1 + 0 * th))[:, None]
        filas.append(P + q * (.0035 * lado(P[:, 0]) * suave(0, .5, e))[:, None])
    filas[-1][:] = filas[-1].mean(0)
    P = np.array(filas)
    duro = {"pesa": "cabeza", "dobladillo": .006, "grueso": .003}
    casco = G._malla("yelmo", P, chapa, [A(0, y0, min(q[:, 2].mean(), ec)) for q in P], libre=(True, False), **duro | {"importa": 2.6})
    ag, z0, z1 = CARA
    medio, semi = o[2] + (z0 + z1) / 2, (z1 - z0) / 2

    def punta_(a_, z):
        """Abajo termina en punta, como el pico de una jarra."""
        return np.where(z < medio, .014 * np.clip(1 - np.abs(a_) / ag, 0, 1), 0)

    def cara(p):
        """Positivo adentro de la abertura de la cara, de puntas redondas."""
        a_ = np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - y0)))
        return np.where(p[:, 1] < y0, semi * (1 - (np.clip(np.abs(a_) / ag, 0, 2) ** 4 + np.clip(np.abs(p[:, 2] - medio) / (semi + punta_(a_, p[:, 2])), 0, 2) ** 4) ** .25), -1)
    casco = G._bordes(G.recortar(casco, -cara(casco.P)))

    def ranura(p, cuales):
        """Positivo adentro de las ranuras: anchas, de puntas redondas; la única, con un pico para abajo en la nariz."""
        a_, z = np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - y0))), p[:, 2] - o[2]
        f = np.full(len(p), -1.0)
        for c_a, abre, baja, sube in cuales:
            m, h = (sube - baja) / 2, (sube + baja) / 2
            h = h + (np.where(z < m, .010 * np.exp(-(a_ / 9) ** 2), 0) if not c_a else 0)
            f = np.maximum(f, np.where(p[:, 1] < y0, h * (1 - np.clip(np.abs(a_ - c_a) / abre, 0, 1.4) ** 5) - np.abs(z - m), -1))
        return f
    # la visera: de sien a sien, del mentón a la frente, con filo en el medio
    af = np.radians(np.linspace(-84, 84, 57))                                     # positivo, su izquierda
    dv = np.stack([np.sin(af), -np.cos(af), 0 * af], 1)
    co = np.clip(np.cos(af * .97), 0, 1)

    def en(z, a, mas=.0052, punta=.023, ancho=.36):
        """El punto de la visera a esa altura y ese ángulo. punta: cuánto sale el filo de adelante."""
        f = np.array([np.interp(q, zs, [np.interp(np.pi + w, th, r, period=2 * np.pi) for r in R]) for q, w in zip(z, a)])
        dd = np.stack([np.sin(a), -np.cos(a), 0 * a], 1)
        arriba = z > ec
        if arriba.any():
            f = np.where(arriba, np.array([radio(A(0, y0, q), w[None])[0] for q, w in zip(z, dd)]), f)
        h = z - o[2]
        filo_ = punta * np.exp(-(a / ancho) ** 2) * suave(-.108, -.050, h) * suave(.034, -.022, h) + .11 * punta * np.exp(-(a / .10) ** 2)
        return A(0, y0, 0) + dd * (f + filo_ + mas)[:, None] + A(0, 0, 1) * z[:, None]
    zp = o[2] + .022                                                              # la altura del perno
    abajo, arriba = men - .003, o[2] + .062
    c1 = np.clip(co, 0, 1) ** .55
    salen, luces = [], {}
    chapa_de = {"pesa": "cabeza", "dobladillo": .006, "grueso": .0032, "importa": 2.4}
    for cual, clase in viseras.items():
        nombre = "visera_" + cual
        if cual == "alta":                                                        # gira en los pernos y queda pegada a la copa: el borde de abajo, apenas despegado de la frente
            cp, ps_ = A(0, y0, zp), np.radians(np.linspace(-85, 85, 45))
            vis = []
            for u in np.linspace(0, 1, 17):
                f = np.radians(11 + 58 * u)
                q = np.stack([np.sin(ps_), -np.cos(ps_) * np.cos(f), np.cos(ps_) * np.sin(f)], 1)
                cres = np.exp(-(ps_ / .20) ** 2)
                vis.append(cp + q * (radio(cp, q) + .0050 + .0085 * (1 - u) ** 3 * np.cos(ps_) ** .5 + .0055 * cres * (1 - .5 * u))[:, None])
            vis = np.array(vis)
            v = G._malla(nombre, vis, chapa_visera(cual, zp, y0), [cp] * len(vis), False, **chapa_de)
        else:
            punta = dict(punta=.023) if cual == "baja" else dict(punta=.056, ancho=.27)
            vis = np.array([en(zp + (abajo * (1 - u) + arriba * u - zp) * c1 + .030 * (u - .5) * (1 - c1), af, **punta) for u in np.linspace(0, 1, 29)])
            v = G._malla(nombre, vis, chapa_visera(cual, zp, y0), [A(0, y0, q[:, 2].mean()) for q in vis], False, **chapa_de)
            v = G._bordes(G.recortar(v, -ranura(v.P, OJOS[cual])))
            # el filo claro de la ranura, que en el ícono es lo que más se ve
            t = np.linspace(0, 2 * np.pi, 56 if cual == "baja" else 32, endpoint=False)
            a = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .55
            for c_a, abre, baja, sube in OJOS[cual]:
                m, h = (sube - baja) / 2, (sube + baja) / 2
                ang = np.radians(c_a + abre * a * .985)
                pico = .010 * np.exp(-(np.degrees(ang) / 9) ** 2) * (1 - np.abs(a) ** 5) * (np.sin(t) < 0) if not c_a else 0
                z = o[2] + m + np.sign(np.sin(t) + 1e-9) * (h * (1 - np.abs(a * .985) ** 5) + pico) * np.minimum(1, np.abs(np.sin(t)) * 6)
                L = en(z, ang, .0074, **punta)
                luces.setdefault(clase, []).append(F.cinta(f"filo{len(luces.get(clase, []))}", L, medidas.unidad((L - [0, y0, 0]) * [1, 1, 0]), .0085 if cual == "baja" else .0065, .0035, filo, True))
        v.clase = clase
        salen.append(v)
        if cual == "alta":                                                        # el canto de la abertura, que con la visera baja no se ve
            t = np.linspace(0, 2 * np.pi, 60, endpoint=False)
            a, z = (np.sign(f(t)) * np.abs(f(t)) ** .5 for f in (np.cos, np.sin))
            L = en(medio + (semi + punta_(ag * a, medio + z)) * z, np.radians(ag) * a, .0012, 0)
            luces.setdefault(clase, []).append(F.cinta("canto", L, medidas.unidad((L - [0, y0, 0]) * [1, 1, 0]), .0070, .0034, filo, True))
    ps = []
    lado_ = en(np.full(2, zp), np.radians([-84, 84]))
    for i, q in enumerate(lado_):
        e = medidas.unidad(A(np.sign(q[0]), -.10, 0))
        b = medidas.unidad(np.cross(e, A(0, 0, 1)))
        ps.append(F.secciones(f"perno{i}", [q + e * x - [0, .006, 0] for x in (-.004, .0005, .0028, .0040)], [b] * 4, [A(0, 0, 1)] * 4, [(r, r) for r in (.0125, .0125, .0095, .002)], 12, pincel=filo))
    luces.setdefault(0, []).extend(ps)
    for clase, qs in luces.items():
        b = F.unir(f"yelmo_bordes{clase or ''}", qs, **duro | {"dobladillo": 0, "importa": 1.4, "niveles": 2})
        b.clase = clase
        salen.append(b)
    return casco, salen


def gorjal(k, chapa, sobre, nombre="gorjal"):
    """Cuello de acero: sube alrededor del yelmo y baja en hojas sobre los hombros, el pecho y la espalda, apoyado en lo que haya abajo."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    cu, n = k.J["cuello"], 56
    c = A(0, cu[1] + .004, 0)
    ani = k.anillo(c + [0, 0, cu[2] + .034], (0, 0, 1), (0, -1, 0), n, k.tri("cuello"), .036)
    d = medidas.unidad((ani - c) * [1, 1, 0])
    r0 = np.linalg.norm((ani - c)[:, :2], axis=1)
    Vs, Ts, m = [k.V], [k.tri("torso", "cuello", "brazo")], len(k.V)
    for q in sobre:
        v, t = q.cerrada()
        Vs.append(v), Ts.append(t + m)
        m += len(v)
    arbol = BVHTree.FromPolygons(np.concatenate(Vs).tolist(), np.concatenate(Ts).tolist())
    ade = -d[:, 1]
    o = c + [0, 0, cu[2] - .045]                                                  # desde el pecho, para afuera: el yelmo queda más arriba
    fin = np.radians(14 - 44 * np.clip(ade, 0, 1) ** 1.3 - 24 * np.clip(-ade, 0, 1) ** 1.3)
    R, Q = [], []
    for u in np.linspace(0, 1, 10):
        e = np.radians(52) * (1 - u) + fin * u
        q = d * np.cos(e)[:, None] + A(0, 0, 1) * np.sin(e)[:, None]
        r = []
        for x in q:
            h = arbol.ray_cast(Vector(o + x * .34), Vector(-x), .34)[3]
            r.append(.34 - h if h is not None else .10)
        R.append(r), Q.append(q)
    R, Q = np.array(R), np.array(Q)
    R[0] = np.minimum(R[0], r0 / np.maximum((Q[0] * d).sum(1), .1) - .009)        # arriba, el cuello y no la mandíbula
    R1 = R.copy()
    for i in range(24):
        R[1:-1] = R[1:-1] * .5 + (R[:-2] + R[2:]) * .25
        R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
        R = np.maximum(R, R1)
    P = o + Q * (R + .0085)[..., None]
    tope = cu[2] + .046 - .034 * suave(-.2, .9, ade)
    sube = [np.stack([*(P[0] * (1 - v) + (c + d * (r0 + .002)[:, None]) * v)[:, :2].T, P[0][:, 2] * (1 - v) + tope * v], 1) for v in (.34, .67, 1)]
    P = np.array([*P[::-1], *sube])
    return G._malla(nombre, P, chapa, [c + [0, 0, q[:, 2].mean() - .05] for q in P], pesa="ropa", suaviza=14, grueso=.004, dobladillo=.008, importa=1.4, borra=("cuello",))


def escarcelas(k, chapa, sobre, zs=(.992, .950, .908, .866), nombre="escarcelas"):
    """El faldar de acero: aros que se montan uno sobre otro, de la cintura a la cadera, por encima del jubón."""
    V, t = sobre.cerrada()
    n, filas = 60, []
    for i in range(len(zs) - 1):
        for u in (0, .5, .98):
            z = zs[i] * (1 - u) + zs[i + 1] * u
            q = k.anillo(A(0, 0, z), (0, 0, 1), (0, -1, 0), n, t, .005 + .005 * u + .001 * i, V, .30)
            filas.append(q + A(0, 0, 1) * (.010 * np.cos(np.linspace(0, 4 * np.pi, n, endpoint=False)) * (i + u) / 3)[:, None])
    P = np.array(filas)
    for _ in range(3):
        P = (np.roll(P, 1, 1) + 2 * P + np.roll(P, -1, 1)) / 4
    return G._malla(nombre, P, chapa, [q.mean(0) for q in P], pesa="faldellin", suaviza=6, grueso=.004, dobladillo=.008, importa=1.2)


def plegar(t, z0, z1, hondo, paso=.062, semilla=0):
    """Pliegues parejos del cinto al ruedo: la tela de los costados cae bien sola, pero la de adelante y la de atrás queda lisa. Sólo hacia afuera, así no toca las piernas."""
    n = medidas.unidad(normales(*t.cerrada())[np.unique(t.une, return_inverse=True)[1]] * [1, 1, .001])
    a = np.arctan2(t.P[:, 0], -t.P[:, 1]) * .17                                   # lo que mide la vuelta, desde el medio
    f = 2 * np.pi / (2 * np.pi * .17 / round(2 * np.pi * .17 / paso))
    u = a * f + .9 * np.sin(a / .17 * 3 + semilla) + .5 * np.sin(a / .17 * 5 + 2 * semilla)
    lomo = (.5 + .5 * np.cos(u)) ** 1.5 * (.75 + .25 * np.sin(a / .17 * 2 + semilla))
    t.P = t.P + n * (hondo * lomo * suave(z0, z1, t.P[:, 2]))[:, None]


def meter(t, cuanto, donde):
    """Hunde lo de abajo donde lo tapa otra prenda, para que no asome por el hombro. donde: de 0 a 1, un número por punto."""
    n = normales(*t.cerrada())[np.unique(t.une, return_inverse=True)[1]]
    t.P = t.P - n * (cuanto * donde)[:, None]


def alisar(t, donde, veces=6):
    """Plancha las arrugas sueltas de la tela, donde diga `donde` (de 0 a 1, un número por punto)."""
    us, inv = np.unique(t.une, return_inverse=True)
    V, tri = t.P[us], inv[t.tri]
    e = np.unique(np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1), axis=0)
    e = np.concatenate([e, e[:, ::-1]])
    n = np.maximum(np.bincount(e[:, 0], minlength=len(V)), 1)[:, None]
    for _ in range(veces):
        V = V + (np.stack([np.bincount(e[:, 0], V[e[:, 1], j], len(V)) for j in range(3)], 1) / n - V) * .5 * np.asarray(donde)[us][:, None]
    t.P = V[inv]


def despegar(t, campo, aire=.008):
    """Lo saca de adentro de lo que tiene abajo."""
    for _ in range(8):
        q, g = campo.en(t.P)
        t.P = t.P + g * np.clip(aire - q, 0, .006)[:, None]


def respiros(k, base):
    """Con qué se pinta cada visera: los agujeros para respirar y, en la levantada, también las ranuras, que ahí dan contra la copa."""
    o = k.J["ojos"]

    def de(cual, zp, y0):
        def pintar(L):
            base(L)
            x, z = L.p[..., 0], L.p[..., 2] - o[2]
            r = np.zeros_like(L.h)
            if cual == "hocico":                                                  # tajos parados a los dos lados de la punta
                q = (np.abs(x) - .018) / .011
                q = (q - np.clip(np.round(q), 0, 3)) * .011
                r = suave(.0032, .0018, np.hypot(q, np.maximum(np.abs(z + .058) - .013, 0)))
            else:
                if cual == "alta":                                                # donde le toca a cada punto si se la bajara
                    f = np.degrees(np.arctan2(L.p[..., 2] - zp, -(L.p[..., 1] - y0)))
                    z = (f - 57) * .0019
                    r = suave(.0078, .0060, np.abs(z)) * suave(.074, .068, np.abs(x)) * suave(.004, .008, np.abs(x))
                for j, f in enumerate((-.042, -.055, -.068)):
                    q = (np.abs(x) - .024 - .0055 * (j % 2)) / .0125
                    q = (q - np.clip(np.round(q), 0, 2)) * .0125
                    r = np.maximum(r, suave(.0036, .0022, np.hypot(q, z - f)))
            L.h -= .0030 * r
            L.color = L.color * (1 - .92 * r)[..., None]
            L.metal, L.rug = L.metal * (1 - r), np.clip(L.rug + .5 * r, 0, 1)
        return pintar
    return de


def peto_con_leon(base, figura, oro):
    """El peto de acero con el león dorado, a fuego: apenas en relieve, con el surco oscuro alrededor."""
    def pintar(L):
        base(L)
        f, adentro = figura(L.s, L.t)
        en = L.en("adelante")
        x, z = np.abs(L.p[..., 0]), L.p[..., 2]
        # el brillo del lomo, los costados en sombra y el filo del medio: sin eso, una chapa tan grande y lisa parecía piedra
        L.color = L.color * (.60 + .50 * np.exp(-((x - .052) / .036) ** 2) * suave(1.02, 1.16, z) + .10 * suave(1.20, 1.38, z) - .16 * suave(.10, .15, x))[..., None]
        fi = suave(.0030, .0010, x) * suave(1.41, 1.39, z)
        L.color = L.color * (1 + .34 * fi - .22 * suave(.010, .003, x) * (1 - fi))[..., None]
        c = np.maximum(suave(.0032, .0014, np.abs(L.borde - .016)), 0)
        L.h -= .0016 * c
        L.color = L.color * (1 - .5 * c)[..., None]
        luz = np.clip(L.color.mean(-1) / .40, .55, 1.25)
        m = suave(.0010, -.0010, f) * en
        T._tono(L, suave(.0062, .0040, f) * en * .85, T.rgb(.15, .115, .08), luz, .7, .2)
        T._tono(L, m, oro, luz * 1.06, .36, .40)
        T._tono(L, suave(.0022, .0002, adentro) * m * .85, T.rgb(.17, .12, .07), luz, .8)
        L.h += .0022 * m
    return pintar
