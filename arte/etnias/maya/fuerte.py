"""El fuerte maya, de 3x3 casilleros: el mismo lugar para cada cosa que en el dibujo del fuerte, hecho por otra gente.

Un recinto cuadrado de esquinas cortas sobre una plataforma baja, como las ciudades amuralladas de Tulum, Becán y Mayapán: muro de lajas con talud,
estucado y descascarado, con almenas escalonadas adelante y una empalizada de estacas atrás. Al sur, un portón de arco falso como el de Labná, con sus
hojas de tablones atados; al costado, un escudo redondo gigante con la cara del sol de la noche y su orla de plumas. En el medio, un cuerpo alto y angosto de tres
taludes con las esquinas metidas, la escalinata a pique, dos mascarones y el templete con su crestería calada, que es la sede en chico. Alrededor, techos
de palma: la casa de la guardia, el mirador y la sombra de mantas. Y contra el muro oeste, atadas, las armas gigantes: dos garrotes de púas, que es
el arma del guerrero de la lámina, dos macuahuitl con filos de obsidiana y tres lanzas de pedernal con su collar de plumas.
El color del reino va donde lo lleva la sede, en las cornisas y la crestería, y en las mantas, los escudos, las plumas y la bandera.

Todo se modela derecho y con frente al sur (-Y), y marco() lo gira GIRO grados, hacia el sudoeste, como la sede. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as Y  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

GIRO = -12
PLAT = .11                              # alto de la plataforma: el piso del patio
MURO, GR = 1.18, .22                    # media planta del muro, al pie, y su espesor
Z_CORNISA, Z_ADARVE, Z_PRETIL = .50, .565, .66
PORTON, ANCHO_P = .30, .90              # dónde está el portón y cuánto mide
TORRE, GIRO_T = (-.04, .29), -8         # el medio del cuerpo alto, y cuánto más girado está que el muro: se le ven dos caras
CREMA, PARDA = (1.02, .96, .86), (1.0, .95, .90)       # el estuco y la laja, sobre las franjas propias
CALIZA = (.98, .89, .74)                # piedra labrada, en las franjas de base
JADE, CRUDA = (.30, 1.06, .72), (1.78, 1.62, 1.28)       # plumas: de quetzal y de garza


# ---------- piezas de este fuerte ----------
@pieza
def pluma(m, o, d, n, largo, ancho, tono=CRUDA, x=None, cae=.25):
    """Una pluma: nace en o, va hacia d, mira hacia n y la punta se vence."""
    o, d, n = V(o), V(d).normalized(), V(n).normalized()
    lat = d.cross(n).normalized()
    al, an = alto_reg("pluma") - .01, ancho_reg("pluma") - .02
    ts, ws = ((0, .55, 1), (.5, 1, 0)) if malla.BAJO else ((0, .30, .78, 1), (.35, .85, 1, 0))
    t = por(tono, m.r.uniform(.82, 1.14))
    f = lambda k: o + d * (largo * ts[k]) - ARRIBA * (cae * largo * ts[k] ** 2)
    for k in range(len(ts) - 1):
        a, b, wa, wb = f(k), f(k + 1), ws[k] * ancho / 2, ws[k + 1] * ancho / 2
        q = [a - lat * wa, a + lat * wa, b + lat * wb] + ([b - lat * wb] if wb else [])
        uv = [uvr("pluma", .01 + an * ts[k], .005 + al * (.5 - .5 * ws[k])), uvr("pluma", .01 + an * ts[k], .005 + al * (.5 + .5 * ws[k])),
              uvr("pluma", .01 + an * ts[k + 1], .005 + al * (.5 + .5 * ws[k + 1]))] + ([uvr("pluma", .01 + an * ts[k + 1], .005 + al * (.5 - .5 * ws[k + 1]))] if wb else [])
        for s in (1, -1):
            m.cara([p + n * s * .0025 for p in q], uv, n * s, t if s > 0 else por(t, .75), normales=[n * s] * len(q), x=x)      # apenas separadas: en obra se ve el revés de cada cara


@pieza
def collar(m, p, eje, r, largo, ancho, k, tonos=((CRUDA, None), (1.0, 1.0)), abre=.9, arriba=False):
    """Un collar de plumas alrededor de un asta, colgando o parado."""
    p, eje = V(p), V(eje).normalized()
    a = eje.orthogonal().normalized()
    b = eje.cross(a)
    k = max(5, round(k * .6)) if malla.BAJO else k
    for i in range(k):
        an = 2 * math.pi * (i + m.r.uniform(-.2, .2)) / k
        q = a * math.cos(an) + b * math.sin(an)
        t, x = tonos[i % len(tonos)]
        d = (q * abre + eje * (1 if arriba else -1)).normalized()
        pluma(m, p + q * r, d, (q + eje * (-.6 if arriba else .6)).normalized(), largo * m.r.uniform(.85, 1.12), ancho * (1.5 if malla.BAJO else 1), t, x, .15 if not arriba else .30)


@pieza
def punta_pedernal(m, base, eje, lado_, largo, ancho, reg="pedernal", tono=(1.18, 1.08, .92)):
    """Una hoja partida a golpes, con el filo desparejo."""
    base, eje = V(base), V(eje).normalized()
    a = V(lado_) - eje * eje.dot(V(lado_))
    a.normalize()
    n = eje.cross(a)
    perf = [(0, .42), (.20, 1), (.62, .62), (1, 0)] if malla.BAJO else [(0, .40), (.06, .72), (.16, 1.0), (.27, .93), (.38, .90), (.50, .76), (.62, .66), (.74, .47), (.86, .28), (1, 0)]
    esp, an, al = ancho * .15, ancho_reg(reg) - .02, alto_reg(reg) - .01
    e = lambda f, w: esp * (.35 + .65 * w) * (1 - f ** 5)
    t = por(tono, m.r.uniform(.94, 1.08))
    de = [1 + (m.r.uniform(-.09, .06) if not malla.BAJO else 0) for _ in perf]
    eu = min(1.0, an / largo)
    for i in range(len(perf) - 1):
        (f0, w0), (f1, w1) = perf[i], perf[i + 1]
        for sa in (-1, 1):
            for sn in (-1, 1):
                v0, v1 = w0 * de[i] * ancho / 2, w1 * de[i + 1] * ancho / 2
                q = [base + eje * largo * f0 + n * sn * e(f0, w0), base + eje * largo * f0 + a * sa * v0, base + eje * largo * f1 + a * sa * v1, base + eje * largo * f1 + n * sn * e(f1, w1)]
                uv = [uvr(reg, .01 + largo * eu * f, .005 + al * g) for f, g in ((f0, .5), (f0, .5 + sa * .48 * w0), (f1, .5 + sa * .48 * w1), (f1, .5))]
                m.cara(q[:3] if w1 == 0 else q, uv[:3] if w1 == 0 else uv, n * sn + a * sa * .5, por(t, 1.0 if sa * sn > 0 else .90))


def _asta(m, p, alto, r, inclina, tono=(1.05, .84, .66)):
    p = V(p)
    top = p + V((*inclina, 1)).normalized() * alto
    eje = (top - p).normalized()
    return p, top, eje, por(tono, m.r.uniform(.88, 1.12))


@pieza
def tronco(m, base, eje, perfil, n, tono, reg="viga"):
    """Un palo de grueso variable, con la veta a lo largo: perfil = [(radio, distancia)]."""
    base, eje = V(base), V(eje).normalized()
    a = eje.orthogonal().normalized()
    b = eje.cross(a)
    n = max(5, n // 2 + 1) if malla.BAJO else n
    u0, v0, al, sem = m.r.uniform(0, 3), .008, alto_reg(reg) - .016, m.r.uniform(0, 50)
    t = terna(tono)

    def f(i, j):
        an = 2 * math.pi * (i % n) / n
        d = a * math.cos(an) + b * math.sin(an)
        r, h = perfil[j]
        r *= 1 + .07 * ruido((math.cos(an) * 1.3, math.sin(an) * 1.3, h * 5), 1.0, sem)
        q = 2 * i / n % 2                       # la franja va y vuelve: sin costura
        return base + d * r + eje * h, uvr(reg, u0 + h * 1.6, v0 + al * (q if q <= 1 else 2 - q)), por(t, 1 + .10 * ruido((h * 6, an, 0), 1.0, sem))
    m.grilla(f, n, len(perfil) - 1, hacia=lambda p: (p - base) - eje * (p - base).dot(eje) + eje * 1e-4)


@pieza
def garrote(m, p, alto, cabeza, R, inclina):
    """El garrote de púas de la lámina: un tronco que engorda hacia la punta, con púas de pedernal clavadas en hileras."""
    p, top, eje, t = _asta(m, p, alto, .05, inclina, (.58, .42, .32))
    G = eje.to_track_quat('Z', 'Y').to_matrix()
    m.tubo(p - eje * .03, top - eje * cabeza * .92, .046, .052, 8, tono=t, segs=2, combado=.010, caps=(False, False))
    perf = [(.052, 0), (.070, .10), (R * .72, .30), (R * .96, .58), (R * 1.04, .80), (R * .88, .94), (R * .45, 1.0), (.001, 1.01)]
    tronco(m, top - eje * cabeza, eje, [(a, b * cabeza) for a, b in perf], 14, por(t, 1.1))
    hileras, k = max(3, round(cabeza * .74 / .125)), 6 if R > .11 else 5
    for i in range(hileras):
        f = .26 + .66 * i / (hileras - 1)
        rr = next(a0 + (a1 - a0) * (f - b0) / (b1 - b0) for (a0, b0), (a1, b1) in zip(perf, perf[1:]) if b0 <= f <= b1)
        for j in range(k):
            an = 2 * math.pi * (j + .5 * (i % 2)) / k + .3
            d = G @ V((math.cos(an), math.sin(an), .10 + .25 * max(0, f - .8)))
            o = top - eje * cabeza * (1 - f) + (G @ V((math.cos(an), math.sin(an), 0))) * rr * .90
            if m.r.random() < .06 and not malla.BAJO:         # alguna se rompió
                continue
            rp, lp = R * .27, R * m.r.uniform(.78, .98)
            nn = 3 if malla.BAJO else 6
            a_, b_ = d.orthogonal().normalized(), d.cross(d.orthogonal()).normalized()
            pie = [o + (a_ * math.cos(2 * math.pi * q / nn) + b_ * math.sin(2 * math.pi * q / nn)) * rp for q in range(nn)]
            u = m.r.uniform(.02, .9)
            for q in range(nn):
                c = [pie[q], pie[(q + 1) % nn], o + d.normalized() * (lp + rr * .1)]
                m.cara(c, [uvr("pedernal", u, .02), uvr("pedernal", u + .04, .02), uvr("pedernal", u + .02, .10)], (c[0] + c[1]) / 2 - o, [por(1.0, 1.0)] * 2 + [por(1.0, 1.55)])
    for z in (.10, .16):
        O.atadura(m, top - eje * (cabeza - z * .4), .060)
    collar(m, top - eje * (cabeza * .97), eje, .055, .24, .070, 10)
    m.mancha(top - eje * cabeza * .5, "chorro", .10, .5, .5)


@pieza
def macuahuitl(m, p, alto, hoja, ancho, inclina, gira):
    """La espada de madera con los dos filos de navajas de obsidiana."""
    p, top, eje, t = _asta(m, p, alto, .045, inclina)
    a = V((math.cos(gira), math.sin(gira), 0))
    a = (a - eje * eje.dot(a)).normalized()
    n = eje.cross(a)
    n = n if n.y < 0 else -n
    m.tubo(p - eje * .03, top - eje * hoja * .96, .042, .040, 8, tono=t, segs=2, combado=.010, caps=(False, False))
    g, z0 = .034, top - eje * hoja
    f = lambda u, w, s=0.0: z0 + eje * (hoja * u) + a * (w * ancho / 2) + n * (g * s)
    perf = [(-.05, .42), (.07, .92), (.55, .96), (.94, 1.0), (1.0, .82)]
    al, an = alto_reg("labrada") - .02, ancho_reg("labrada") - .02
    uv = lambda u, w: uvr("labrada", .01 + an * min(1, max(0, u)), .01 + al * (.5 + .5 * w))
    for s in (1, -1):
        for (u0, w0), (u1, w1) in zip(perf, perf[1:]):
            for a0, a1, x in ((-1, -.74, None), (-.74, .74, 1.0), (.74, 1, None)):      # pintada del color del reino entre dos cantos de madera
                m.cara([f(u0, a0 * w0, s), f(u0, a1 * w0, s), f(u1, a1 * w1, s), f(u1, a0 * w1, s)], [uv(u0, a0 * w0), uv(u0, a1 * w0), uv(u1, a1 * w1), uv(u1, a0 * w1)], n * s, (1.45, 1.45, 1.45) if x else (.92, .84, .76), x=x)
    for sg in (-1, 1):
        for (u0, w0), (u1, w1) in zip(perf, perf[1:]):
            m.cara([f(u0, sg * w0, 1), f(u1, sg * w1, 1), f(u1, sg * w1, -1), f(u0, sg * w0, -1)], [uvr("viga", *q) for q in ((.1, .02), (.4, .02), (.4, .09), (.1, .09))], a * sg, por(t, .80))
    m.cara([f(1, -.82, 1), f(1, .82, 1), f(1, .82, -1), f(1, -.82, -1)], [uvr("testa", *q) for q in ((.05, .05), (.25, .05), (.25, .12), (.05, .12))], eje, 1.1 * V((1, 1, 1)))
    k = max(4, round(hoja * .86 / .135))                     # las navajas
    for sg in (-1, 1):
        for i in range(k):
            if not malla.BAJO and m.r.random() < .05:
                continue
            u0, u1 = .08 + .86 * i / k + .008, .08 + .86 * (i + 1) / k - .008
            sale, q0, q1 = m.r.uniform(.066, .088), m.r.uniform(0, .02), m.r.uniform(.01, .03)
            b0, b1 = f(u0, sg * .93), f(u1, sg * .93)
            c0, c1 = b0 + a * sg * sale + eje * hoja * q0, b1 + a * sg * (sale * m.r.uniform(.8, 1.1)) - eje * hoja * q1
            u = m.r.uniform(.02, .9)
            for s in (1, -1):
                e = n * s * .016
                m.cara([b0 + e, b1 + e, c1, c0], [uvr("obsidiana", *q) for q in ((u, .02), (u + .13, .02), (u + .13, .10), (u, .10))], n * s + a * sg * .4, 1.35 * V((1, 1, 1)))
            if not malla.BAJO:
                m.cara([b0 + n * .016, c0, b0 - n * .016], [uvr("obsidiana", u, .02), uvr("obsidiana", u + .05, .1), uvr("obsidiana", u + .05, .02)], -eje, V((1, 1, 1)))
                m.cara([b1 + n * .016, c1, b1 - n * .016], [uvr("obsidiana", u, .02), uvr("obsidiana", u + .05, .1), uvr("obsidiana", u + .05, .02)], eje, V((1, 1, 1)))
    for z in (.03, .11, .19):
        O.atadura(m, z0 - eje * z, .048)
    m.tubo(z0 - eje * .40, z0 - eje * .24, .052, .050, 8, reg="manto", tono=.95, caps=(False, False))      # la faja del reino en el puño
    collar(m, z0 - eje * .20, eje, .046, .20, .060, 8, ((1.0, 1.0), (CRUDA, None)))


@pieza
def lanza(m, p, alto, hoja, ancho, inclina, gira, tonos=((CRUDA, None), (1.0, 1.0))):
    """Una lanza con hoja de pedernal, atada con soga, y su collar de plumas."""
    p, top, eje, t = _asta(m, p, alto, .04, inclina)
    m.tubo(p - eje * .03, top, .044, .034, 8, tono=t, segs=3, combado=.014)
    punta_pedernal(m, top - eje * hoja * .10, eje, (math.cos(gira), math.sin(gira), 0), hoja, ancho)
    for z in (.02, .075, .13):
        O.atadura(m, top - eje * z, .040)
    collar(m, top - eje * .16, eje, .036, hoja * .46, .070, 11, tonos)


@pieza
def escudo(m, c, n, r, plumas=0, largo=.13, grande=False):
    """Un escudo redondo, abombado, con la cara del sol de la noche. grande = con la nariz, las cejas y las orejeras de bulto, y el dorso de varas."""
    c, n = V(c), V(n).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    R = Matrix((a, b, n)).transposed()
    rt = ancho_reg("rostro") / 2
    k = (14 if grande else 8) if malla.BAJO else (28 if grande else 16)
    rs = (0, .62, 1) if malla.BAJO else (0, .30, .62, .84, 1)
    comba = lambda q: r * .20 * (1 - q * q)
    m.grilla(lambda i, j: (c + R @ V((r * rs[j] * math.cos(2 * math.pi * i / k), r * rs[j] * math.sin(2 * math.pi * i / k), comba(rs[j]))),
                           uvr("rostro", rt + .97 * rt * rs[j] * math.cos(2 * math.pi * i / k), rt - .97 * rt * rs[j] * math.sin(2 * math.pi * i / k)), V((1.12, 1.10, 1.06))), k, len(rs) - 1, hacia=n)
    m.torno(c, [(r * 1.0, -r * .10), (r * 1.06, -r * .04), (r * 1.06, r * .04), (r * .98, r * .07), (r * .95, .0)], k * (2 if malla.BAJO else 1), "cuerda", (.92, .74, .50), giro=R)
    q = [c + R @ V((r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), -r * .06)) for i in range(k)]
    m.cara(q, [uvr("petate", .30 + .25 * math.cos(2 * math.pi * i / k), .28 + .25 * math.sin(2 * math.pi * i / k)) for i in range(k)], -n, (.62, .54, .42))
    if grande and not malla.BAJO:
        e = .88                               # la cara mide .88 del disco: CARA_EN_ESCUDO, en pintores.py
        p = lambda x, y, z: c + R @ V((x * r * e, -y * r * e, comba(min(1, e * math.hypot(x, y))) + z * r))
        u0 = lambda x, y: uvr("rostro", rt + x * e * rt * .97, rt + y * e * rt * .97)
        for x0, x1, s_ in ((-.055, 0, -1), (0, .055, 1)):        # la nariz, en dos planos
            y0, y1 = -.31, .19
            f0, f1 = (0 if x0 == 0 else -.05, .05 if x1 > 0 else 0), (0 if x0 == 0 else -.17, .17 if x1 > 0 else 0)
            q = [p(f0[0], y0, .03 if f0[0] == 0 else 0), p(f0[1], y0, .03 if f0[1] == 0 else 0), p(f1[1], y1, .17 if f1[1] == 0 else .02), p(f1[0], y1, .17 if f1[0] == 0 else .02)]
            m.cara(q, [u0(f0[0], y0), u0(f0[1], y0), u0(f1[1], y1), u0(f1[0], y1)], n + a * s_ * .4, (1.15, 1.12, 1.06))
        m.cara([p(-.17, .19, .02), p(0, .19, .17), p(.17, .19, .02)], [u0(-.08, .175), u0(0, .165), u0(.08, .175)], -b, (.80, .76, .70))
        for sg in (-1, 1):
            m.torno(p(sg * .795, .023, .01), [(r * .118, 0), (r * .122, r * .035), (r * .092, r * .070), (r * .052, r * .045)], 12, "lienzo", (.42, .78, .62), giro=R)
            m.torno(p(sg * .795, .023, .03), [(r * .050, 0), (r * .046, r * .10), (.001, r * .115)], 8, "pedernal", 1.1, giro=R)
    if plumas:
        kk = round(plumas * .75) if malla.BAJO else plumas
        for i in range(kk):
            an = 2 * math.pi * (i + m.r.uniform(-.15, .15)) / kk
            d = R @ V((math.cos(an), math.sin(an), -.10))
            t, x = ((1.0, 1.0), (CRUDA, None), (JADE, None), (CRUDA, None))[i % 4]
            pluma(m, c + d * r * 1.0 - n * (.012 + .006 * (i % 2)), d, n, largo * m.r.uniform(.86, 1.10) * (1.12 if i % 2 else 1), 2 * math.pi * r / kk * 1.65, t, x, .10)


# ---------- la plataforma y el muro ----------
@pieza
def plataforma(m):
    """El piso del patio, de tierra blanca apisonada, sobre una hilada de piedra en talud; y las gradas del portón."""
    A, r = 1.255, .14
    C = _lados(A, r)
    af, ar = (lambda p: Y._afuera(V((p[0], p[1], 0)), A, A, r) + ARRIBA * .1), (lambda p: ARRIBA)
    _banda(m, C, .016, -.02, -.012, .066, "mampo", (1.05, .96, .84), af, .1)
    _banda(m, C, .0, .066, -.003, PLAT, "sillar", (1.0, .92, .78), af, .3)
    _banda(m, C, -.003, PLAT, -.075, PLAT + .002, "sillar", (1.02, .94, .80), ar, .4)
    n, k, x = (5, 5, 1.20) if malla.BAJO else (10, 10, 1.20)
    paso = 2 * x / n
    al = alto_reg("revoque") - .02

    def piso(i, j):                                         # la franja va y vuelve, sin costura
        q = (j * 5 / k) % 2
        c = V((-x + paso * i, -x + paso * j, PLAT + .001))
        return c, uvr("revoque", 1 + paso * i, .01 + al * (q if q <= 1 else 2 - q)), por((1.0, .88, .70), 1 + .10 * ruido(c, 2.2, 3))
    m.grilla(piso, n, k, hacia=ARRIBA)
    L, en = Y.contorno(A, A, r)
    for _ in range(0 if malla.BAJO else 16):                 # sillares sueltos del borde, alguno corrido
        p, nn = en(m.r.uniform(0, L))
        m.bloque(p - nn * .030 + ARRIBA * (PLAT - .018), (m.r.uniform(.10, .19), .075, .046), "sillar", .010, math.atan2(nn.x, -nn.y) + m.r.uniform(-.06, .06), tono=por(CALIZA, m.r.uniform(.82, 1.04)), sin=("z-",), jit=.004)
    for x, y, a in ((PORTON - .52, -1.06, .16), (PORTON + .1, -.80, .24), (-.30, -.95, .18), (.62, -.62, .20)):
        m.mancha(V((x, y, PLAT)), "barro", a, 0, .9)
    gradas(m)


@pieza
def gradas(m):
    """Dos escalones de piedras desparejas, gastadas al medio."""
    for i, (y0, y1, z) in enumerate(((-1.355, -1.24, PLAT), (-1.465, -1.35, PLAT * .5))):
        x, fin = PORTON - .37 + .03 * i, PORTON + .37 - .02 * i
        while x < fin - .04:
            w = m.r.uniform(.12, .25)
            w = fin - x if fin - x - w < .08 else w
            hunde = .012 * (1 - abs(x + w / 2 - PORTON) / .37)
            m.bloque((x + w / 2, (y0 + y1) / 2 + m.r.uniform(-.008, .008), (z - hunde) / 2), (w - .008, y1 - y0, z - hunde), "sillar", .014, m.r.uniform(-.03, .03), tono=por(CALIZA, m.r.uniform(.74, .98)), sin=("z-",), jit=.007)
            x += w


def _lados(A, r, a=0.0, b=None):
    """Un contorno cuadrado de esquinas redondas, partido después de cada esquina, así cada lado tiene su lugar en el mapa propio:
    [[(punto, afuera, distancia)]]. a y b = desde y hasta dónde; si no, entero."""
    L, en = Y.contorno(A, A, r)
    b = a + L if b is None else b
    cortes, s = [a], 0.0
    for q in (A - r, math.pi * r / 2, 2 * (A - r), math.pi * r / 2, 2 * (A - r), math.pi * r / 2, 2 * (A - r), math.pi * r / 2, A - r) * 2:
        s += q
        if a + .02 < s < b - .02:
            cortes.append(s)
    cortes.append(b)
    paso, tramos = .30 if malla.BAJO else .14, []
    for x, y in zip(cortes, cortes[1:]):
        k = max(1, round((y - x) / paso))
        ss = [x + (y - x) * i / k for i in range(k + 1)]
        q = [(*en(s), s - a) for s in ss]
        if tramos and y - x < math.pi * r / 2 + .01 and len(tramos[-1]) > 2:      # la esquina va con el lado de antes
            tramos[-1] += q[1:]
        else:
            tramos.append(q)
    return tramos


def _camino():
    """El pie del muro, desde el portón hacia la derecha y todo alrededor."""
    L, en = Y.contorno(MURO, MURO, .10)
    return _lados(MURO, .10, Y.frente(L, PORTON + ANCHO_P / 2 - .04), Y.frente(L, PORTON - ANCHO_P / 2 + .04) + L), en


def _banda(m, C, e0, z0, e1, z1, reg, tono, hacia, v0=.004, alto=None, u0=0.0):
    """Una faja a lo largo del muro, entre dos perfiles: (cuánto sale del pie, altura)."""
    alto = alto if alto is not None else math.hypot(e1 - e0, z1 - z0)
    al = min(alto, alto_reg(reg) - v0 - .004)
    for T in C:
        m.grilla(lambda i, j: ((T[i][0] + T[i][1] * (e1 if j else e0)) + ARRIBA * (z1 if j else z0), uvr(reg, u0 + T[i][2], v0 + al * (1 - j)), por(tono, 1 + .05 * ruido(T[i][0], 2.3, 5))), len(T) - 1, 1,
                 hacia=lambda p: hacia(p))


@pieza
def muralla(m):
    """El muro: talud de lajas estucado, cornisa pintada del color del reino, el pretil y el adarve por donde camina la guardia."""
    C, en = _camino()
    af = lambda p: Y._afuera(V((p[0], p[1], 0)), MURO, MURO, .10) + ARRIBA * .1
    ad = lambda p: -af(p)
    ar = lambda p: ARRIBA
    ta = .055                                                                # cuánto se mete el talud
    _banda(m, C, 0, PLAT - .02, -ta, Z_CORNISA, "estuco", CREMA, af)
    _banda(m, C, -ta, Z_CORNISA, -.012, Z_CORNISA + .004, "sillar", (.5, .46, .4), lambda p: -ARRIBA)
    _banda(m, C, -.012, Z_CORNISA, -.020, Z_ADARVE, "cenefa", 1.0, af, .003, .10)
    _banda(m, C, -.020, Z_ADARVE, -.060, Z_ADARVE + .010, "sillar", CALIZA, ar, .2)
    _banda(m, C, -.060, Z_ADARVE + .010, -.064, Z_PRETIL, "estuco", CREMA, af, .02)
    _banda(m, C, -.064, Z_PRETIL, -.130, Z_PRETIL, "sillar", CALIZA, ar, .3)
    _banda(m, C, -.130, Z_PRETIL, -.130, Z_ADARVE, "estuco", por(CREMA, .85), ad, .02)
    _banda(m, C, -.130, Z_ADARVE, -GR, Z_ADARVE - .01, "revoque", (1.04, .94, .80), ar, .1)
    _banda(m, C, -GR, Z_ADARVE - .01, -GR, PLAT - .01, "estuco", por(CREMA, .88), ad)
    L = 8 * MURO
    for i in range(34):                                      # el agua que corre por debajo de la cornisa y del pretil
        p, nn = en(L * (i + m.r.uniform(-.3, .3)) / 34)
        m.mancha(p - nn * .02 + ARRIBA * (Z_CORNISA if i % 3 else Z_PRETIL), "chorro", m.r.uniform(.05, .11), m.r.uniform(.18, .42), m.r.uniform(.7, 1.0))
    return en


@pieza
def almena(m, p, n, k=1.0, rota=False):
    """Una almena escalonada, de dos piedras. rota = le falta la de arriba."""
    g = math.atan2(n.x, -n.y)
    o = p - n * .097
    m.bloque(o + ARRIBA * (Z_PRETIL + .040 * k), (.200 * m.r.uniform(.92, 1.06), .072, .082 * k), "sillar", .013, g + m.r.uniform(-.03, .03), tono=por(CALIZA, m.r.uniform(.78, 1.02)), sin=("z-",), jit=.007)
    if not rota:
        m.bloque(o + ARRIBA * (Z_PRETIL + .112 * k), (.098, .066, .066 * k), "sillar", .012, g + m.r.uniform(-.04, .04), tono=por(CALIZA, m.r.uniform(.80, 1.06)), sin=("z-",), jit=.008)
    m.mancha(p + ARRIBA * Z_PRETIL + V((-n.y, n.x, 0)) * .10, "chorro", .08, .48, 1.0)


def almenas(m, en):
    """Adelante, al oeste y en la mitad de adelante del este."""
    L, _ = Y.contorno(MURO, MURO, .10)
    for x in (-1.02, -.74, -.46, .98):
        almena(m, *en(Y.frente(L, x)))
    for y in (-.98, -.70, -.42):                          # el este
        p, n = V((MURO, y, 0)), V((1, 0, 0))
        almena(m, p, n)
    for y in (-.98, -.70, -.42, -.14, .14, .42, .70, .98):
        almena(m, V((-MURO, y, 0)), V((-1, 0, 0)), rota=y in (-.42, .70))


@pieza
def empalizada(m):
    """Estacas atadas sobre el muro de atrás y el fondo del este, como en Dos Pilas y Aguateca."""
    e = MURO - .155
    linea = [V((e, -.22, 0)), V((e, e, 0)), V((-e, e, 0))]
    paso = .125 if malla.BAJO else .072
    for a, b in zip(linea, linea[1:]):
        d = b - a
        k = round(d.length / paso)
        f = V((d.y, -d.x, 0)).normalized()                 # afuera
        for i in range(k):
            p = a + d * ((i + .5) / k)
            h = 1.02 + .06 * ruido(p, 2.0, 7) + m.r.uniform(-.045, .045)
            r = m.r.uniform(.028, .036) * (1.35 if malla.BAJO else 1)
            m.tubo(p + ARRIBA * (Z_ADARVE - .02), p + f * m.r.uniform(.0, .03) + ARRIBA * h, r, r * .92, 7, tono=por(Y.PALO, m.r.uniform(.62, 1.12)), punta=.085, tono_punta=1.45, caps=(False, False))
        for z in (.70, .92):
            m.tubo(a - f * .040 + ARRIBA * z, b - f * .040 + ARRIBA * (z + m.r.uniform(-.015, .015)), .017, .015, 6, tono=por(Y.PALO, .9), caps=(False, False))


# ---------- el portón ----------
@pieza
def portada(m):
    """El arco falso de Labná: cada hilada avanza sobre la de abajo hasta que se tocan; arriba, el friso de grecas entre dos cornisas y una cresta."""
    y0, y1, w = -1.285, -.945, ANCHO_P
    luz, za, zb = .245, .60, .985                         # media luz, dónde empieza a cerrarse y dónde se cierra
    p = lambda x, y, z: V((PORTON + x, y, z))
    k = 4 if malla.BAJO else 6
    hil = [(PLAT - .02, za, luz)] + [(za + (zb - za) * i / k, za + (zb - za) * (i + 1) / k, luz - (luz - .035) * (i + 1) / k) for i in range(k)] + [(zb, 1.045, 0.0)]
    tono = por(CALIZA, 1.10)
    for (z0, z1, l) in hil:
        t = por(tono, m.r.uniform(.96, 1.04))
        for sg in (-1, 1):
            xa, xb = sg * l, sg * w / 2
            for y, s in ((y0, -1), (y1, 1)):
                q = [p(xa, y, z0), p(xb, y, z0), p(xb, y, z1), p(xa, y, z1)]
                m.cara(q, [uvr("sillar", 6.6 + c.x, .03 + (1.05 - c.z) * .92) for c in q], (0, s, 0), t)
            q = [p(xa, y0, z0), p(xa, y1, z0), p(xa, y1, z1), p(xa, y0, z1)]                # la cara de adentro y el vuelo de cada hilada
            if l:
                m.cara(q, [uvr("sillar", 1 + c.y, .03 + (1.05 - c.z) * .92) for c in q], (-sg, 0, 0), por(t, .80))
            q = [p(xa, y0, z0), p(xa, y1, z0), p(sg * min(w / 2, l + .06), y1, z0), p(sg * min(w / 2, l + .06), y0, z0)]
            m.cara(q, [uvr("sillar", .5 + c.y, .2 + abs(c.x)) for c in q], -ARRIBA, por(t, .55))
    for sg in (-1, 1):
        q = [p(sg * w / 2, y0, PLAT - .02), p(sg * w / 2, y1, PLAT - .02), p(sg * w / 2, y1, 1.045), p(sg * w / 2, y0, 1.045)]
        m.cara(q, [uvr("sillar", 8.4 + c.y, .03 + (1.05 - c.z) * .92) for c in q], (sg, 0, 0), tono)
    # las piedras labradas de la boca: las jambas y, arriba, cada hilada que avanza
    q = 3 if malla.BAJO else 5
    boca = [(luz, PLAT + (za - PLAT) * i / q, PLAT + (za - PLAT) * (i + 1) / q) for i in range(q)] + [(l, z0, z1) for z0, z1, l in hil[1:-1]]
    for i, (l, z0, z1) in enumerate(boca):
        for sg in (-1, 1):
            an = (.112 if (i + sg) % 2 else .084) + m.r.uniform(-.008, .008)
            m.bloque(p(sg * (l + an / 2 - .004), y0 + .014, (z0 + z1) / 2), (an, .052, (z1 - z0) * .95), "sillar", .010, jit=.004, tono=por(tono, m.r.uniform(.92, 1.10)), sin=("y+",))
    m.bloque(p(0, y0 + .012, 1.013), (.17, .056, .058), "sillar", .010, tono=por(tono, 1.12), sin=("y+",))
    # cornisas, friso y remate
    losa(m, _rect(PORTON, (y0 + y1) / 2, w / 2 + .030, (y1 - y0) / 2 + .030), 1.045, .062, "cenefa", 1.0, por(CALIZA, 1.1))
    fr = _rect(PORTON, (y0 + y1) / 2, w / 2 - .010, (y1 - y0) / 2 - .010)
    faja(m, fr, fr, 1.107, 1.245, "greca", 1.08)
    losa(m, _rect(PORTON, (y0 + y1) / 2, w / 2 + .024, (y1 - y0) / 2 + .024), 1.245, .042, "sillar", por(CALIZA, 1.1), por(CALIZA, 1.1))
    z = 1.287                                              # el remate, en escalones
    for an, h, k in ((.56, .088, 3), (.37, .080, 2), (.17, .085, 1)):
        for i in range(k):
            m.bloque(p(an * ((i + .5) / k - .5) + m.r.uniform(-.004, .004), y0 + .085, z + h / 2), (an / k * .98, .105, h), "sillar", .012, m.r.uniform(-.02, .02), tono=por(CALIZA, m.r.uniform(.90, 1.08)), sin=("z-",), jit=.005)
        z += h
    for x in (-.30, .30):
        m.mancha(p(x, y0, 1.04), "chorro", .08, .6, .9)
    return [incensario(m, p(sg * .385, y0 + .10, 1.287)) for sg in (-1, 1)]


@pieza
def incensario(m, p):
    """Un brasero de barro. Devuelve de dónde sale la llama."""
    p = V(p)
    m.torno(p, [(.052, 0), (.036, .020), (.034, .055), (.066, .100), (.072, .125), (.058, .122), (.040, .100), (.001, .096)], 11, "arcilla", (.80, .64, .54))
    for k in range(0 if malla.BAJO else 6):
        a = 2 * math.pi * k / 6
        m.torno(p + V((math.cos(a) * .062, math.sin(a) * .062, .085)), [(.012, 0), (.001, .016)], 4, "arcilla", (.8, .64, .54))
    m.mancha(p + ARRIBA * .16, "hollin", .10, 0, .8)
    return p + ARRIBA * .105


@pieza
def hojas(m):
    """Las dos hojas: tablones de zapote atados con soga a sus travesaños, cortados por arriba siguiendo el arco, con la faja del reino."""
    y, luz, za, zb = -1.165, .245, .60, .985
    tope = lambda x: za + (zb - za) * max(0.0, 1 - max(0.0, abs(x) - .035) / (luz - .035)) - .012
    m.cara([V((PORTON + a, y + .06, b)) for a, b in ((-luz, PLAT), (luz, PLAT), (luz, za), (.03, zb), (-.03, zb), (-luz, za))], [uvr("hueco", .1, .05)] * 6, (0, -1, 0))
    k = 6
    for i in range(k):
        x = -luz + 2 * luz * (i + .5) / k
        w = 2 * luz / k
        m.tabla(V((PORTON + x, y + m.r.uniform(-.006, .006), PLAT + .015)), V((PORTON + x + m.r.uniform(-.004, .004), y, tope(x))), w * .93, .036, (0, -1, 0), (1.42, 1.26, 1.06), segs=2, comba=.004)
    for z, al in ((.215, .060), (.60, .055)):
        for s in (-1, 1):
            m.viga(V((PORTON + s * .010, y - .030, z)), V((PORTON + s * (luz - .01), y - .030, z + m.r.uniform(-.008, .008))), .030, al, tono=(.86, .72, .60), oculta=V((0, 1, 0)))
    for i in range(3 if not malla.BAJO else 1):
        z = .315 + (.072 * i if not malla.BAJO else .072)
        for s in (-1, 1):
            m.viga(V((PORTON + s * .008, y - .026, z)), V((PORTON + s * (luz - .008), y - .026, z)), .016, .068 if not malla.BAJO else .212, reg="tabla", bisel=.1, tono=m.r.uniform(.9, 1.12), x=1.0, oculta=V((0, 1, 0)))
    if not malla.BAJO:
        for i in range(k):                                 # las ataduras en cruz
            x = PORTON - luz + 2 * luz * (i + .5) / k
            for z in (.215, .60):
                for s in (-1, 1):
                    m.tubo((x - .022 * s, y - .046, z - .036), (x + .022 * s, y - .046, z + .036), .0065, .0065, 4, reg="cuerda", tono=1.1, caps=(False, False))
        m.torno((PORTON + .055, y - .030, .47), [(.030, 0), (.036, .008), (.030, .016), (.022, .008)], 10, "cuerda", 1.1, giro=Matrix.Rotation(math.pi / 2, 3, 'X'))


@pieza
def postes_porton(m):
    """A cada lado del portón, una lanza clavada, con la tela del reino enrollada: los dos postes del dibujo."""
    for x, h, ix in ((PORTON - .545, 1.62, -.02), (PORTON + .535, 1.86, .025)):
        q = V((x, -1.345, 0))
        lanza(m, q, h, .40, .150, (ix, 0), .1, ((1.0, 1.0), (CRUDA, None)))
        for i in range(1 if malla.BAJO else 3):
            a = (.80, .24) if malla.BAJO else (.80 + .080 * i, .082)
            e = V((ix, 0, 1)).normalized()
            m.tubo(q + e * a[0], q + e * (a[0] + a[1]), .058, .055, 8, reg="manto", tono=m.r.uniform(.85, 1.05), caps=(False, False))
        O.piedras_al_pie(m, [q + V((math.cos(t) * .08, math.sin(t) * .07, 0)) for t in (.3, 2.6, 4.6)], m.r, (.030, .048))


# ---------- el cuerpo alto ----------
def _rect(cx, cy, a, b):
    return [V((cx + x * a, cy + y * b, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _metidas(cx, cy, a, b, e=.055):
    """Un rectángulo con las esquinas metidas, como los basamentos de Tikal. En sentido antihorario, desde la punta oeste del frente."""
    q = [(-a + e, -b), (a - e, -b), (a - e, -b + e), (a, -b + e), (a, b - e), (a - e, b - e), (a - e, b), (-a + e, b), (-a + e, b - e), (-a, b - e), (-a, -b + e), (-a + e, -b + e)]
    return [V((cx + x, cy + y, 0)) for x, y in q]


def faja(m, P0, P1, z0, z1, reg, tono, u=None, sombra=1.0):
    """La cara de alrededor entre dos contornos iguales a dos alturas. En una franja que no se repite, cada lado usa su medio."""
    n, s, rep = len(P0), m.r.uniform(0, 4) if u is None else u, REPITE(reg)
    alto = max((b - a).length for a, b in zip([p + ARRIBA * z0 for p in P0], [p + ARRIBA * z1 for p in P1]))
    al = min(alto, alto_reg(reg) - .008)
    for i in range(n):
        a, b, c, d = P0[i], P0[(i + 1) % n], P1[(i + 1) % n], P1[i]
        L = (b - a).length
        lu = L if rep else min(L, ancho_reg(reg) - .008)
        u0 = s if rep else (ancho_reg(reg) - lu) / 2
        fuera = V(((b - a).y, -(b - a).x, 0)) + ARRIBA * .1
        k = max(1, round(L / (.5 if malla.BAJO else .22)))
        t = terna(tono)
        m.grilla(lambda x, y: ((a.lerp(b, x / k)).lerp(d.lerp(c, x / k), y) + ARRIBA * (z1 if y else z0), uvr(reg, u0 + lu * x / k, .004 + al * (1 - y)), por(t, 1.0 if y else sombra)), k, 1, hacia=fuera)
        s += L


def REPITE(reg):
    return malla.se_repite(reg)


def losa(m, P, z, h, reg, tono, tapa, vuelo=0.0, adentro=None):
    """Una cornisa: el canto, la cara de abajo y la de arriba. adentro = el contorno de lo que apoya encima; sin él, va tapada entera."""
    faja(m, P, P, z, z + h, reg, tono)
    n = len(P)
    c = sum(P, V((0, 0, 0))) / n
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        A, B = (adentro[i], adentro[(i + 1) % n]) if adentro else (c, c)
        q = [a, b, B, A] if adentro else [a, b, c]
        m.cara([v + ARRIBA * (z + h) for v in q], [uvr("sillar", 2 + v.x, .5 + (v.y - c.y) * .5) for v in q], ARRIBA, tapa)
        q = [a, b, b.lerp(c, .25), a.lerp(c, .25)]
        m.cara([v + ARRIBA * z for v in q], [uvr("sillar", 2 + v.x, .5 + (v.y - c.y) * .5) for v in q], -ARRIBA, por(tapa, .45))


CUERPOS = [(.525, .500, PLAT - .02, .475), (.425, .405, .580, .910), (.330, .315, 1.020, 1.290)]      # media planta al pie, desde y hasta dónde va la laja de cada uno
ALTO_T = 1.390                          # el piso del templete


def basamento(m):
    """Tres cuerpos de lajas pardas en talud, con las esquinas metidas y su cornisa del color del reino."""
    cx, cy = TORRE
    for i, (a, b, z0, z1) in enumerate(CUERPOS):
        t = .050
        P0, P1 = _metidas(cx, cy, a, b), _metidas(cx, cy, a - t, b - t)
        faja(m, P0, P1, z0, z1, "lajas", PARDA, sombra=.86)
        zc = CUERPOS[i + 1][2] + .005 if i < 2 else ALTO_T
        otro = _metidas(cx, cy, *CUERPOS[i + 1][:2]) if i < 2 else None
        losa(m, _metidas(cx, cy, a - t + .026, b - t + .026), z1, zc - z1, "cenefa", 1.0, por(CALIZA, 1.02), adentro=otro)
    bordes(m)


@pieza
def bordes(m):
    """Las piedras claras del canto de cada cuerpo, y las que asoman o ya se cayeron de la laja."""
    if malla.BAJO:
        return
    cx, cy = TORRE
    for i, (a, b, z0, z1) in enumerate(CUERPOS):
        z = (CUERPOS[i + 1][2] if i < 2 else ALTO_T)
        P = _metidas(cx, cy, a - .040, b - .040)
        for u, v in zip(P, P[1:] + P[:1]):
            L, d = (v - u).length, (v - u).normalized()
            if L < .1:
                continue
            x, g = 0.0, math.atan2(d.y, d.x)
            while x < L - .03:
                w = min(m.r.uniform(.09, .19), L - x)
                n = d.cross(ARRIBA)
                if m.r.random() > .10:
                    m.bloque(u + d * (x + w / 2) - n * .020 + ARRIBA * (z + .008), (w * .97, .075, .030), "sillar", .009, g, jit=.004, tono=por(CALIZA, m.r.uniform(.86, 1.10)), sin=("z-", "y+"))
                x += w
        P0, P1 = _metidas(cx, cy, a, b), _metidas(cx, cy, a - .05, b - .05)
        for _ in range(16 - 3 * i):
            k = m.r.choice((0, 3, 3, 6, 9))
            f, h = m.r.uniform(.05, .95), m.r.uniform(.08, .92)
            p = P0[k].lerp(P0[k + 1], f).lerp(P1[k].lerp(P1[k + 1], f), h) + ARRIBA * (z0 + (z1 - z0) * h)
            d = (P0[k + 1] - P0[k]).normalized()
            m.bloque(p - d.cross(ARRIBA) * .012, (m.r.uniform(.09, .20), .055, m.r.uniform(.026, .046)), "piedra", .007, math.atan2(d.y, d.x), jit=.004, tono=por((.92, .72, .55), m.r.uniform(.72, 1.18)), sin=("y+",))


@pieza
def escalinata(m):
    """Un tobogán de escalones gastados, empinado hasta el vértigo, entre dos alfardas: la de la lámina."""
    cx, cy = TORRE
    y1, y0 = cy - .295, cy - 1.00                          # arriba y abajo
    z1, z0, w = ALTO_T, PLAT, .255
    k = 9 if malla.BAJO else 18
    P = lambda x, f, e=0.0: V((cx + x, y0 + (y1 - y0) * f, z0 + (z1 - z0) * f + e))
    for i in range(k):
        a, b = P(0, i / k), P(0, (i + 1) / k)
        c = V((cx, (a.y + b.y) / 2 + .02, (a.z + b.z) / 2 - .02))
        m.bloque(c + V((0, .0, .02)), (w, b.y - a.y + .045, b.z - a.z), "sillar", .012, m.r.uniform(-.012, .012), tono=por(CALIZA, m.r.uniform(.92, 1.10)), sin=("z-", "y+", "x-", "x+"), jit=.005)
    pend = (z1 - z0) / (y1 - y0)
    e = .058
    for s in (-1, 1):
        xa, xb = s * w / 2, s * (w / 2 + e)
        q = [P(xa, -.02, .075), P(xb, -.02, .075), P(xb, 1, .075), P(xa, 1, .075)]
        n = V((0, -pend, 1)).normalized()
        L = (q[2] - q[1]).length
        kk = 1 if malla.BAJO else 5
        for i in range(kk):
            f0, f1 = i / kk, (i + 1) / kk
            r = [q[0].lerp(q[3], f0), q[1].lerp(q[2], f0), q[1].lerp(q[2], f1), q[0].lerp(q[3], f1)]
            m.cara(r, [uvr("sillar", 5 + L * f, g) for f, g in ((f0, .10), (f0, .10 + e), (f1, .10 + e), (f1, .10))], n, por(CALIZA, m.r.uniform(.98, 1.10)))
        for x, sg in ((xb, s), (xa, -s)):
            r = [P(x, -.02, .075), P(x, 1, .075), P(x, 1, -.30), V((cx + x, y0 + .20, z0)), V((cx + x, P(x, -.02).y, z0))]
            m.cara(r, [uvr("sillar", 1 + c.y, .05 + (1.45 - c.z) * .6) for c in r], (sg, 0, 0), por(CALIZA, .86))
        r = [V((cx + xa, P(0, -.02).y, z0)), V((cx + xb, P(0, -.02).y, z0)), q[1], q[0]]
        m.cara(r, [uvr("sillar", 1 + c.x, .5 - c.z) for c in r], (0, -1, 0), CALIZA)
        m.torno(V((cx + s * (w / 2 + e / 2), y0 - .015, z0)), [(.050, 0), (.055, .06), (.045, .105), (.001, .118)], 9, "sillar", por(CALIZA, .98))       # la cabeza de serpiente del pie, gastada
    m.mancha(P(0, .55), "chorro", .12, .5, .5)


@pieza
def mascarones(m):
    """Los dos monstruos de estuco, a los lados de la escalinata, con la nariz y los ojos de bulto."""
    cx, cy = TORRE
    a, b, z0, z1 = CUERPOS[1]
    for s in (-1, 1):
        x, w, h = cx + s * .292, .200, .310
        y = cy - b - .010
        f = lambda u, v, e=0.0: V((x + u * w / 2, y - .030 + .045 * v - e, z0 + .035 + h * v))      # v = altura
        uv = lambda u, v: uvr("mascaron", .012 + (ancho_reg("mascaron") - .024) * (u + 1) / 2, .012 + (alto_reg("mascaron") - .024) * (1 - v))
        q = [f(-1, 0), f(1, 0), f(1, 1), f(-1, 1)]
        m.cara(q, [uv(-1, 0), uv(1, 0), uv(1, 1), uv(-1, 1)], (0, -1, 0), 1.12 * V((1, 1, 1)))
        r = [V((p.x, cy - b + .06, p.z)) for p in q]
        for i, d in ((0, (0, 0, -1)), (1, (1, 0, 0)), (2, (0, 0, 1)), (3, (-1, 0, 0))):
            j = (i + 1) % 4
            m.cara([q[i], q[j], r[j], r[i]], [uvr("sillar", *g) for g in ((.1, .1), (.35, .1), (.35, .2), (.1, .2))], d, por(CALIZA, 1.05 if i == 2 else .8))
        if malla.BAJO:
            continue
        for sg in (-1, 1):                                  # la nariz: dos caras
            q = [f(0, .72, .015), f(sg * .10, .72, .002), f(sg * .19, .36, .004), f(0, .36, .070)]
            m.cara(q, [uv(0, .72), uv(sg * .08, .72), uv(sg * .17, .36), uv(0, .36)], (sg * .5, -1, 0), 1.18 * V((1, 1, 1)))
            q = [f(sg * .56 - .20, .74, .004), f(sg * .56 + .18, .74, .004), f(sg * .56 + .18, .82, .030), f(sg * .56 - .20, .82, .030)]      # y las cejas
            m.cara(q, [uv(sg * .34 - .18, .73), uv(sg * .34 + .18, .73), uv(sg * .34 + .18, .81), uv(sg * .34 - .18, .81)], (0, -1, -.4), 1.1 * V((1, 1, 1)))
            q = [f(sg * .56 - .20, .82, .030), f(sg * .56 + .18, .82, .030), f(sg * .56 + .18, .86, .0), f(sg * .56 - .20, .86, .0)]
            m.cara(q, [uv(sg * .34 - .18, .74), uv(sg * .34 + .18, .74), uv(sg * .34 + .18, .82), uv(sg * .34 - .18, .82)], (0, -1, 1), 1.2 * V((1, 1, 1)))
        q = [f(-.19, .36, .004), f(0, .36, .070), f(.19, .36, .004)]
        m.cara(q, [uv(-.1, .37), uv(0, .39), uv(.1, .37)], (0, 0, -1), .7 * V((1, 1, 1)))


# ---------- el templete ----------
TA, TB, T_MURO = .285, .235, .335       # media planta y alto de la pared


@pieza
def templete(m):
    """Tres puertas al frente, el techo en faldón corto con el friso y, arriba, la crestería calada. Devuelve de dónde sale el asta."""
    cx, cy = TORRE
    cy += .035
    z, zp = ALTO_T, ALTO_T + T_MURO
    for i, (o, d, L) in enumerate(O.lados(2 * TA, 2 * TB, cx, cy)):
        hue = [(.052, 0, .125, .250), (.2225, 0, .125, .250), (.393, 0, .125, .250)] if i == 0 else [(.17, 0, .13, .245)] if i in (1, 3) else []
        m.muro(o + ARRIBA * z, d, L, T_MURO, "estuco", hue, paso=.2, fondo=.07, tono=por(CREMA, 1.06))
        n = d.cross(ARRIBA)
        g = math.atan2(d.y, d.x)
        for x, _, w, h in hue:
            m.cara([o + d * (x + q) - n * .062 + ARRIBA * (z + r) for q, r in ((0, 0), (w, 0), (w, h), (0, h))], [uvr("hueco", .1, .05)] * 4, n, (.45, .42, .40))
        for x, _, w, h in hue:                               # el marco blanco de cada puerta
            m.bloque(o + d * (x + w / 2) + n * .008 + ARRIBA * (z + h + .018), (w + .045, .030, .038), "sillar", .007, g, tono=por(CALIZA, 1.18), sin=("y+",))
            for s in (-1, 1) if not malla.BAJO else ():
                m.bloque(o + d * (x + w / 2 + s * (w / 2 + .010)) + n * .006 + ARRIBA * (z + h / 2), (.022, .024, h), "sillar", .005, g, tono=por(CALIZA, 1.15), sin=("y+", "z-"))
            m.mancha(o + d * (x + w / 2) + n * .02 + ARRIBA * (z + h), "hollin", .07, 0, .35)
    losa(m, _rect(cx, cy, TA + .045, TB + .045), zp, .058, "cenefa", 1.0, por(CALIZA, 1.08))
    a, b = _rect(cx, cy, TA + .020, TB + .020), _rect(cx, cy, TA - .045, TB - .070)
    faja(m, a, b, zp + .058, zp + .245, "friso", 1.10)
    losa(m, _rect(cx, cy, TA - .020, TB - .045), zp + .245, .044, "sillar", por(CALIZA, 1.12), por(CALIZA, 1.05))
    zt = zp + .289
    cresteria(m, cx, cy + .02, zt, False)
    return m.M @ V((cx + TA * .30, cy + .125, zt))


@pieza
def cresteria(m, cx, cy, z, cae):
    """La cresta calada, pintada: tres pisos de pilares con huecos entre uno y otro, que se achican hacia arriba, y dientes en la punta.
    cae = False, lo que siempre está; True, lo que falta cuando el fuerte está dañado."""
    g, H = .062, .60
    ar, al = ancho_reg("cresta"), alto_reg("cresta")
    uv = lambda x, h: uvr("cresta", ar / 2 + x * (ar - .03) / .60, .012 + (al - .024) * (1 - h / H))

    def caja(suelta, x0, x1, h0, h1, k=1.0, e=0.0):
        t = m.r.uniform(.96, 1.08) * k * V((1.08, 1.08, 1.08))
        if suelta != cae:
            return
        gg = g / 2 + e
        for s in (-1, 1):
            m.cara([V((cx + x, cy + s * gg, z + h)) for x, h in ((x0, h0), (x1, h0), (x1, h1), (x0, h1))], [uv(x0, h0), uv(x1, h0), uv(x1, h1), uv(x0, h1)], (0, s, 0), t)
        for x, s in ((x0, -1), (x1, 1)):
            m.cara([V((cx + x, cy - gg, z + h0)), V((cx + x, cy + gg, z + h0)), V((cx + x, cy + gg, z + h1)), V((cx + x, cy - gg, z + h1))], [uvr("cenefa", *q) for q in ((1.1, .02), (1.16, .02), (1.16, .06), (1.1, .06))], (s, 0, 0), por(t, .85))
        for h, s in ((h0, -1), (h1, 1)):
            m.cara([V((cx + x, cy + y * gg, z + h)) for x, y in ((x0, -1), (x1, -1), (x1, 1), (x0, 1))], [uvr("cenefa", *q) for q in ((1.1, .02), (1.3, .02), (1.3, .06), (1.1, .06))], (0, 0, s), por(t, 1.0 if s > 0 else .6))
    caja(False, -.29, .29, 0, .060, e=.012)
    caja(False, -.095, .095, .060, .250)                     # el señor sentado, macizo
    caja(True, -.095, .095, .250, .440)
    for h0, h1, W, cols in ((.060, .205, .27, 2), (.245, .375, .235, 2)):
        for s in (-1, 1):
            suelta = s > 0 or h0 > .1
            for i in range(cols):
                x = .095 + (W - .095) * (i + 1) / cols
                a, b = sorted((s * (x - .036), s * x))
                caja(suelta, a, b, h0, h1)
            a, b = sorted((s * .095, s * (W + .008)))
            caja(suelta, a, b, h1, h1 + .040, e=.006)
    caja(True, -.205, .205, .415, .470, e=.008)
    for x, w, h in ((-.165, .060, .06), (-.080, .070, .10), (0, .090, .15), (.080, .070, .10), (.165, .060, .06)):
        caja(True, x - w / 2, x + w / 2, .470, .470 + h)


@pieza
def quebrado(m, cx, cy, z):
    """Lo que se ve donde estaba la crestería: los muñones, y los pedazos en el techo del templete, en la escalinata y al pie."""
    for x, h, a in ((.11, .05, .05), (.17, .09, .05), (.235, .035, .05), (-.05, .035, .07), (.04, .055, .06)):
        z0 = .245 if abs(x) < .09 else .058
        m.bloque((cx + x, cy, z + z0 + h / 2), (a, .056, h), "sillar", .010, m.r.uniform(-.1, .1), (m.r.uniform(-.12, .12), m.r.uniform(-.2, .2)), tono=por(CALIZA, .84), sin=("z-",), jit=.012)
    tx, ty = TORRE
    for x, y, zz, w in ((tx + .20, ty - .16, ALTO_T + .60, .10), (tx + .40, ty - .36, .610, .12), (tx + .47, ty + .05, .600, .10), (tx + .05, ty - .60, .90, .09), (tx - .06, ty - .78, .55, .10),
                        (tx + .30, ty - .80, PLAT + .03, .15), (tx + .50, ty - .66, PLAT + .03, .11), (tx + .37, ty - .28, 1.05, .09)):
        m.bloque((x, y, zz), (w, w * m.r.uniform(.5, .7), w * m.r.uniform(.45, .6)), m.r.choice(("sillar", "cenefa")), .012, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(CALIZA, m.r.uniform(.8, 1.0)), jit=.010)
    for _ in range(4 if malla.BAJO else 12):
        m.roca((tx + m.r.uniform(.15, .60), ty - m.r.uniform(.55, .95), PLAT + .01), m.r.uniform(.018, .034), .7, m.r.uniform(.6, .9))


# ---------- los techos de palma y la sombra ----------
LA_GUARDIA = (-.625, -.590, 0, 4)


def guardia(m):
    """La casa de la guardia, adelante a la izquierda: puntas redondas y palos embarrados."""
    with Y.puesto(m, *LA_GUARDIA):
        Y.pared(m, .255, .205, .19, PLAT, .70, "embarro", (1.22, 1.14, 1.0), sombra=.66)
        Y.puerta(m, .12, -.212, PLAT, .15, .36, cortina="petate")
    return V((-.46, -.56, 1.17))


@pieza
def techo_quemado(m):
    """El de la guardia, después del fuego: la mitad de abajo, negra, y las varas peladas hasta la cumbrera."""
    with Y.puesto(m, *LA_GUARDIA):
        Y.techo_palma(m, .315, .262, .235, .670, 1.10, .11, tono=(.30, .25, .20), panza=.22, corona=0, hasta=.52, pisos=2, collar=False, flecos=.5, sem=22.0)
        L, en = Y.contorno(.300, .248, .22)
        m.tubo((-.18, 0, 1.105), (.15, .01, 1.085), .017, .015, 6, tono=(.30, .24, .20))
        for i in range(6 if malla.BAJO else 13):
            p, n = en(L * (i + m.r.uniform(-.2, .2)) / (6 if malla.BAJO else 13))
            if m.r.random() < .15:
                continue
            c = V((max(-.15, min(.14, p.x)), 0, 1.095))
            m.tubo(p + ARRIBA * .69, (p + ARRIBA * .69).lerp(c, m.r.uniform(.72, 1.02)), .013, .009, 5, tono=(.34, .27, .22), caps=(False, False))
        m.mancha((0, 0, .95), "hollin", .30, 0, 1.0)


def techo_guardia(m):
    """Su techo de palma, con la manta del reino en la cumbrera."""
    with Y.puesto(m, *LA_GUARDIA):
        Y.techo_palma(m, .345, .290, .26, .69, 1.17, .13, tono=por(Y.DORADA, (.90, .92, .98)), panza=.26, corona=.14, vetas=.15, oscuras=.30, pisos=3, flecos=.7, sem=21.0)
        Y.cumbrera(m, -.20, .20, 1.165, .052, reino=True, cruces=5)
        m.mancha((.18, 0, 1.18), "hollin", .13, 0, .6)


@pieza
def mirador(m):
    """El puesto de vigía del este: cuatro horcones altos, un piso de varas, baranda y techo de palma."""
    x, y, z, w = .735, .20, .86, .185
    for a in (-1, 1):
        for b in (-1, 1):
            m.tubo((x + a * w * 1.12, y + b * w * 1.12, PLAT - .02), (x + a * w, y + b * w, 1.30), .030, .025, 8, tono=por(Y.PALO_OSCURO, 1.35), segs=2, combado=.008, caps=(False, False))
    m.bloque((x, y, z - .016), (2 * w + .10, 2 * w + .10, .034), "tabla", .004, tono=(.80, .66, .54))
    with Y.puesto(m, x, y):
        Y.pared(m, w, w, .03, z, z + .165, tono=(1.45, 1.30, 1.12), sombra=.9)
        Y.techo_palma(m, .265, .265, .20, 1.235, 1.68, tono=por(Y.MIEL, .93), oscuras=.28, panza=.24, corona=.20, pisos=3, vetas=.16, flecos=.7, sem=23.0)
        Y.olla_punta(m, (0, 0, 1.68), .055, reino=True)
    for s in (-1, 1):
        m.viga((x - w * 1.1, y + s * w * 1.1, .30), (x + w * 1.05, y + s * w * 1.05, .78), .022, .026, tono=por(Y.PALO, .9), caps=False)
    ob_escalera(m, V((x - .09, y - .43, PLAT)), V((x - .09, y - w - .02, z + .05)))
    # la manta que cuelga de la baranda
    Y.tela(m, (x - w - .02, y - w - .022, z + .175), (x + w * .98, y - w - .022, z + .165), (x + w * .94, y - w - .030, z - .120), (x - w * .97, y - w - .030, z - .100))


def ob_escalera(m, a, b, w=.10):
    for s in (-1, 1):
        m.tubo(a + V((s * w / 2, 0, 0)), b + V((s * w / 2, 0, .06)), .011, .009, 5, tono=por(Y.PALO, 1.1))
    k = 4 if malla.BAJO else 7
    for i in range(k):
        q = a.lerp(b, (i + .7) / k)
        m.tubo(q - V((w * .66, 0, 0)), q + V((w * .66, 0, 0)), .009, .009, 5, tono=por(Y.PALO, 1.25))


@pieza
def sombra(m):
    """La sombra de mantas entre la pirámide y el muro de las armas, sobre cuatro palos: ahí se guardan y se arreglan."""
    q = [V((-.985, .66, .93)), V((-.50, .66, 1.02)), V((-.52, -.13, .99)), V((-.985, -.13, .88))]
    for p, base in zip(q, (Z_ADARVE - .02, PLAT, PLAT, Z_ADARVE - .02)):
        m.tubo((p.x, p.y, base), p + ARRIBA * .035, .018, .015, 6, tono=por(Y.PALO, .95))
    c, nu = .055, 3 if malla.BAJO else 7
    en = lambda s, t, e=0.0: q[0].lerp(q[1], s).lerp(q[3].lerp(q[2], s), t) - ARRIBA * (c * math.sin(math.pi * s) * (.4 + .6 * t) + c * .6 * math.sin(math.pi * t) - e)
    # lisa, del color del reino: se ve de arriba. El tejido de rombos va en las dos orillas
    nv = 2 if malla.BAJO else 5
    for e, som, sg in ((0, 1.45, 1), (-.004, .80, -1)):
        m.grilla(lambda i, j: (en(i / nu, j / nv, e), uvr("manto", .1 + .80 * j / nv, .05 + .50 * i / nu), por((1, 1, 1), som * (1 + .10 * ruido((i, j, sg), .6, 4)))), nu, nv, hacia=ARRIBA * sg)
    for t0, t1 in ((0, .17), (.83, 1)):
        m.grilla(lambda i, j: (en(i / nu, t0 + (t1 - t0) * j, .007), uvr("manta", .01 + (ancho_reg("manta") - .02) * i / nu, .01 + .20 * j), (1.05, 1.05, 1.05)), nu, 1, hacia=ARRIBA)
    for a, b in ((0, 1), (3, 2)):
        m.tubo(q[a] - V((.03, 0, -.004)), q[b] + V((.03, 0, .004)), .011, .011, 5, tono=Y.PALO)


# ---------- las armas ----------
# (qué es, en qué lugar del muro oeste, alto, largo de la cabeza, ancho, cuánto se inclina al este y al norte, cuánto mira de costado)
ARMAS = [("garrote", -.62, 1.74, .64, .108, -.105, -.03, 0), ("lanza", -.38, 2.02, .54, .195, .030, -.01, .15), ("macuahuitl", -.12, 2.36, 1.12, .235, -.100, 0, -.18),
         ("lanza", .12, 2.70, .62, .215, .075, 0, .10), ("garrote", .38, 3.00, 1.05, .165, -.080, .02, 0), ("lanza", .64, 2.38, .56, .200, -.200, .03, -.10), ("macuahuitl", .86, 2.28, 1.06, .235, .100, .04, .15)]


@pieza
def armas(m):
    """El manojo de armas gigantes del oeste, más altas que todo, atadas con varas: lo que más se recuerda del fuerte."""
    pies = []
    for que, y, h, hoja, ancho, ix, iy, g in ARMAS:
        p = V((-MURO - .125, y, 0))
        if que == "garrote":
            garrote(m, p, h, hoja, ancho, (ix, iy))
        elif que == "macuahuitl":
            macuahuitl(m, p, h, hoja, ancho, (ix, iy), g)
        else:
            lanza(m, p, h, hoja, ancho, (ix, iy), g)
        pies.append((p, V((ix, iy, 1)).normalized()))
    for z in (.46, .88):
        for (p, e), (q, f) in zip(pies, pies[1:]):
            u, v = p + e * z - V((.052, 0, 0)), q + f * z - V((.052, 0, 0))
            s = (v - u) * .08
            m.tubo(u - s + ARRIBA * m.r.uniform(-.015, .015), v + s + ARRIBA * m.r.uniform(-.015, .015), .021, .018, 6, tono=por(Y.PALO, m.r.uniform(.9, 1.3)))
        for p, e in pies:
            O.atadura(m, p + e * (z - .025), .060)
    for p, e in pies:
        O.piedras_al_pie(m, [p + V((m.r.uniform(-.09, -.04), m.r.uniform(-.07, .07), 0))], m.r, (.028, .046))


def franja_del_reino(m):
    """La franja del reino que en el dibujo corre al pie de las armas: mantas colgadas de la cornisa."""
    for y in (-.92, .22, .72):
        Y.tela(m, (-MURO - .004, y + .13, .50), (-MURO - .004, y - .13, .50), (-MURO - .046, y - .125, .16), (-MURO - .046, y + .125, .17), tono=1.0, nu=4, nv=3)


@pieza
def escudos(m):
    """El gigante, colgado de la esquina a la derecha del portón, y los dos de la guardia."""
    c, n = V((1.130, -1.305, .600)), V((.20, -.95, .22))
    escudo(m, c, n, .345, 34, .165, True)
    for s in (-1, 1):                                       # las sogas de las que cuelga
        m.tubo(c + V((s * .17, .06, .30)), V((1.04 + s * .06, -1.10, .78)), .010, .010, 5, reg="cuerda", tono=1.1, caps=(False, False))
    for x, g in ((-.86, .06), (-.46, -.05)):
        escudo(m, V((x, -1.205, .335)), V((g, -1, .16)), .118, 14, .070)


# ---------- lo que se usa ----------
@pieza
def afuera(m):
    """Lo de la guardia, al pie del muro: la estera donde se tallan navajas de obsidiana, cántaros, la leña y un manojo de lanzas."""
    with Y.puesto(m, -.66, -1.385, 0, -8):
        m.cara([(x * .13, y * .085, .010) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("petate", *q) for q in ((.05, .4), (.42, .4), (.42, .15), (.05, .15))], ARRIBA, (1.0, .92, .78))
        for i in range(3 if malla.BAJO else 9):
            q = V((m.r.uniform(-.10, .10), m.r.uniform(-.06, .06), .016))
            a = m.r.uniform(0, 3.1)
            e, f = V((math.cos(a), math.sin(a), 0)) * .034, V((-math.sin(a), math.cos(a), 0)) * .012
            m.cara([q - e, q - f, q + e, q + f], [uvr("obsidiana", *g) for g in ((.1, .05), (.15, .02), (.2, .05), (.15, .09))], ARRIBA, (1.3, 1.3, 1.3))
        m.roca((.05, .03, .022), .032, .8, .30)
    Y.olla(m, -.98, -1.335, .062)
    Y.olla(m, -1.12, -1.36, .048, tono=(.72, .56, .46))
    Y.canasto(m, -.30, -1.360, .058, .070)
    ob.lena(m, (-1.325, -.95, 0), 1.50, .20, 3, .025)


@pieza
def pie_del_muro(m):
    """Piedras caídas y yuyos, a manchones."""
    L, en = Y.contorno(1.29, 1.29, .16)
    for _ in range(16):
        p, n = en(m.r.uniform(0, L))
        if abs(p.x - PORTON) < .42 and p.y < -1:
            continue
        m.roca(p + n * m.r.uniform(0, .05) + ARRIBA * .006, m.r.uniform(.022, .046), .7, m.r.uniform(.70, 1.02))
    for _ in range(14):
        s = m.r.uniform(0, L)
        for _ in range(m.r.choice((2, 4, 5))):
            p, n = en(s + m.r.uniform(-.09, .09))
            if abs(p.x - PORTON) < .42 and p.y < -1:
                continue
            ob.yuyo(m, (p + n * m.r.uniform(-.01, .06)).to_tuple(), m.r.uniform(.05, .12), 5)


@pieza
def matas(m):
    """Lo que crece donde se junta tierra: en las cornisas de la pirámide y arriba del muro."""
    cx, cy = TORRE
    for x, y, z in ((cx + .47, cy - .43, .585), (cx - .46, cy - .30, .585), (cx + .36, cy + .10, 1.025), (cx + .49, cy + .22, .585), (cx - .345, cy - .33, 1.025),
                    (1.10, -.56, .57), (-1.10, -.55, .57), (PORTON - .43, -1.02, 1.29), (cx + .25, cy + .10, 1.97)):
        for _ in range(1 if malla.BAJO else 2):
            ob.yuyo(m, (x + m.r.uniform(-.03, .03), y + m.r.uniform(-.03, .03), z), m.r.uniform(.05, .09), 5)


@pieza
def asta(m, top):
    """El asta de la bandera, atrás de la crestería, con el penacho de plumas del mástil de los pueblos."""
    M = m.M
    m.M = Matrix.Identity(4)
    m.tubo(top - ARRIBA * .02, top + ARRIBA * 1.36, .017, .012, 7, tono=(1.10, .84, .62), segs=2, combado=.004)
    m.torno(top + ARRIBA * 1.34, [(.016, 0), (.030, .014), (.027, .032), (.010, .044)], 8, "arcilla", (.80, .55, .42))
    collar(m, top + ARRIBA * 1.37, ARRIBA, .006, .16, .045, 9, ((JADE, None), (CRUDA, None)), .55, True)
    m.M = M


LUGARES = {}        # lo que Godot agrega: lo deja armar()


def _torre():
    return O.en(0, 0, GIRO) @ O.en(*TORRE, GIRO_T) @ O.en(-TORRE[0], -TORRE[1])


def armar():
    """Tres nodos: el fuerte; sano_alto, lo que está sólo sin daño (el techo de la guardia y lo alto de la crestería); y dano1_ruina, lo que se ve después."""
    m, sano, ruina = Malla(2360), Malla(2361), Malla(2362)
    for q in (m, sano, ruina):
        q.M = O.en(0, 0, GIRO)
    cuenta, antes = [], 0

    def van(q, m=m):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    plataforma(m); van("plataforma")
    en = muralla(m); van("muro")
    almenas(m, en); van("almenas")
    empalizada(m); van("empalizada")
    llamas = portada(m); van("portada")
    hojas(m); van("hojas")
    postes_porton(m); van("postes")
    m.M = _torre()                                           # el cuerpo alto va más girado que el muro
    basamento(m); van("cuerpos")
    escalinata(m); van("escalinata")
    mascarones(m); van("mascarones")
    top = templete(m); van("templete")
    matas(m)
    m.M = O.en(0, 0, GIRO)
    fogon = guardia(m); van("guardia")
    mirador(m); van("mirador")
    sombra(m); van("sombra")
    armas(m); van("armas")
    franja_del_reino(m); van("mantas")
    escudos(m); van("escudos")
    afuera(m)
    pie_del_muro(m); van("afuera")
    asta(m, top); van("asta")
    techo_guardia(sano)
    techo_quemado(ruina)
    sano.M = ruina.M = _torre()
    cresta = TORRE[0], TORRE[1] + .055, ALTO_T + T_MURO + .289
    cresteria(sano, *cresta, True)
    quebrado(ruina, *cresta)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, sano, ruina):
        q.deformar(.010, 1.5, 3)
    m.hornear(32, otras=(sano,), sem=3)
    sano.hornear(32, otras=(m,), sem=3)
    ruina.hornear(32, otras=(m,), sem=3)
    G = m.M
    LUGARES.update({"Antorcha1": G @ llamas[0], "Antorcha2": G @ llamas[1], "Fogon": G @ fogon, "asta": top})
    return {"fuerte": m, "sano_alto": sano, "dano1_ruina": ruina}


def bandera():
    ob.bandera(l=.95, h=.40, reg="insignia", cola=.0).objeto("bandera", "normando_viento").location = LUGARES["asta"] + ARRIBA * 1.13 + V((.012, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su asta; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["asta"] + ARRIBA * 1.13, True), **{n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2", "Fogon")}}
    taller.sacar("maya_fuerte", armar, (1024, 1024), 3, extras=bandera, salida=etnia.carpeta(D), obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], Y, O, ob))
    taller.anotar("edificios/edificio5_etnia2.tscn", {k: v for k, v in LUGARES.items() if k != "asta"})
