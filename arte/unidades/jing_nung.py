"""Jing Nung, el dragón celestial de los chinos: cuerpo de serpiente con escamas de oro viejo de borde claro, panza de placas, cabeza de escultura imperial (nariz de
león, cejas y carrillos en llamas, colmillos, ojos de brasa), cuernos de ciervo, cinco garras de águila, bigotes largos, y la melena y la cresta del lomo del color del
reino, como en su dibujo de 1997 y en su lámina. Vuela nadando en el aire y escupe fuego. Su mapa es de 2048 y su material, jing_nung.gdshaderinc.
arte/unidades/construir.sh jing_nung. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import taller_sabios as S
from taller_sabios import cinta, fractal, lomos, mezcla, paso_suave, ruido, unidad

S.LADO = 512 if S.BORRADOR else 2048
LARGO = 6.2                                       # del cuello a la punta de la cola
E = .92                                           # lo que mide la cabeza
NODOS = 26
_s = np.linspace(0, LARGO, NODOS)
RADIO = np.array([(0, .135), (.45, .150), (1.2, .200), (2.4, .212), (3.4, .200), (4.3, .150), (5.2, .092), (5.9, .042), (LARGO, .014)])
PATA_DEL, PATA_TRA = 1.15, 3.55
A = np.array


def radio(s):
    return np.interp(s, _rs, _rr)


_rs = np.linspace(0, LARGO, 200)
_rr = np.interp(_rs, *RADIO.T)
for _ in range(12):
    _rr[1:-1] = (_rr[:-2] + _rr[1:-1] * 2 + _rr[2:]) / 4
_fase = np.concatenate([[0], np.cumsum(np.diff(_rs) / (.40 * np.maximum(_rr[1:], .02)))])       # cuántas hileras de escamas van desde el cuello


# ---------------------------------------------------------------- el lomo, y con qué hueso va cada punto
def lomo(P):
    q = np.clip(P[:, 1], 0, LARGO) / LARGO * (NODOS - 1)
    i = np.floor(q + .5).astype(int)              # tres nodos por punto: se dobla redondo, sin quebrarse en cada uno
    f = q - i
    W = np.zeros((len(P), NODOS + 1))
    for d, w in ((-1, .5 * (.5 - f) ** 2), (0, .75 - f * f), (1, .5 * (.5 + f) ** 2)):
        np.add.at(W, (np.arange(len(P)), np.clip(i + d, 0, NODOS - 1)), w)
    k = paso_suave(.10, -.10, P[:, 1])            # el cuello entra en la cabeza
    W[:, :NODOS] *= (1 - k)[:, None]
    W[:, NODOS] = k
    return [f"e{j:02d}" for j in range(NODOS)] + ["cabeza"], W


def al_derecho(m):
    """Los triángulos, dados vuelta los que miran para adentro: si no, la placa toma la normal al revés y la pieza se alumbra por dentro."""
    V, T = m["V"], np.array(m["T"])
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    mal = (n * m["N"][T].sum(1)).sum(1) < 0
    UV = np.array(m["UV"])
    T[mal], UV[mal] = T[mal][:, ::-1], UV[mal][:, ::-1]
    return dict(m, T=T, UV=UV)


def cuerpo(nivel):
    n, k = ((176, 10), (72, 7), (22, 4))[nivel]
    r = []
    for mitad in (0, 1):
        s = np.linspace(LARGO / 2 * mitad, LARGO / 2 * (mitad + 1), n // 2 + 1)
        for lado in (1, -1):
            a = np.linspace(0, math.pi, k + 1)
            R = radio(s)[:, None]
            x = np.sin(a) * R * .94 * lado
            z = -np.cos(a) * R * np.where(a > math.pi / 2, 1.10, .96)       # más alto que ancho, y el lomo en quilla
            P = np.stack([x, np.repeat(s[:, None], k + 1, 1), z], -1)
            V, T, UV = S.grilla(P)
            N = np.stack([np.sin(a) * lado * np.ones_like(R), -np.gradient(radio(s), s)[:, None] * np.ones_like(a), -np.cos(a) * np.ones_like(R)], -1).reshape(-1, 3)
            r.append((mitad, al_derecho(dict(V=V, T=T, UV=UV, N=unidad(N), hueso=lomo))))
    return r


def escamas(s, v):
    """s = casilleros desde el cuello; v = 0 en la panza, 1 en el lomo."""
    R = radio(s)
    fi = np.interp(s, _rs, _fase)
    PANZA = .235
    # ------------ las escamas del costado: la de adelante tapa a la de atrás
    w = (v - PANZA) / (1 - PANZA) * 9
    i0 = np.floor(fi)

    def una(i):
        c = np.floor(w - .5 * (i % 2)) + .5 + .5 * (i % 2)
        dw = w - c
        largo = fi - i
        punta = 1.02 + .60 * np.clip(1 - np.abs(dw / .5) ** 2.4, 0, 1) ** .62
        return c, dw, largo, punta - largo
    c1, d1, l1, e1 = una(i0 - 1)
    c0, d0, l0, e0 = una(i0)
    arriba = e1 > 0
    c, d, l, e = (np.where(arriba, a, b) for a, b in ((c1, c0), (d1, d0), (l1, l0), (e1, e0)))
    i = np.where(arriba, i0 - 1, i0)
    azar = np.modf(np.abs(np.sin(i * 12.9898 + c * 78.233) * 43758.5453))[0]
    otro = np.modf(azar * 91.7)[0]
    borde = paso_suave(.0, .10, e)
    abanico = np.arctan2(d, 2.15 - l)                                        # las estrías salen de la raíz y se abren
    estria = .5 + .5 * np.sin(abanico * 62 + azar * 9)
    adentro = paso_suave(.10, .30, e) * paso_suave(.25, .7, l)
    canto = np.exp(-((e - .085) / .055) ** 2) * borde
    quilla = np.exp(-(d / .055) ** 2) * borde * paso_suave(.25, .8, l) * paso_suave(.02, .30, e)
    grano = ruido(np.stack([s * 58, v * 88, azar * 7], 1), 1.0)
    alto = R * ((.018 + .085 * l / 1.6 + .045 * np.clip(1 - (d / .5) ** 2, 0, 1)) * borde + .014 * canto + .016 * quilla + .0045 * estria * adentro + .003 * grano)
    lom = paso_suave(.55, 1.0, v)
    base = mezcla(np.broadcast_to([.80, .50, .10], (len(s), 3)), [.70, .39, .060], lom ** 1.3)
    base = mezcla(base, [.58, .22, .045], .50 * paso_suave(.55, 1.0, otro))                      # unas cobrizas, otras con verdín
    base = mezcla(base, [.72, .54, .13], .30 * paso_suave(.32, .0, otro))
    base = mezcla(base, [.62, .31, .05], .35 * paso_suave(-.1, .5, ruido(np.stack([s * 1.9, v * 2.6, s * 0], 1), 1.0, 2)))
    col = base * (.80 + .34 * azar + .13 * (estria - .5) * adentro + .10 * grano)[:, None]
    col = mezcla(col, [.30, .10, .020], .72 * paso_suave(.60, .05, l + .10 * grano) * (1 - .6 * canto))     # la raíz, siempre a la sombra y con mugre vieja
    col = mezcla(col, [1.0, .82, .40], np.clip(.95 * canto * (.72 + .4 * azar) + .34 * quilla, 0, 1))          # y el canto, gastado hasta el oro claro
    col = mezcla([.050, .022, .010] * np.ones((len(s), 3)), col, borde)
    metal, rug = .42 + .34 * canto + .15 * quilla, .38 - .20 * canto + .10 * grano + .10 * paso_suave(.9, .2, l) - .06 * azar
    ao = .45 + .55 * borde * paso_suave(-.1, .75, l)
    # ------------ la panza, de placas anchas de marfil viejo
    q = fi * .80 + .10 * np.cos(v / PANZA * math.pi / 2)
    fr = q - np.floor(q)
    placa = paso_suave(0, .10, fr) * paso_suave(1.0, .93, fr)
    az = np.modf(np.abs(np.sin(np.floor(q) * 91.7) * 4375.85))[0]
    veta = ruido(np.stack([s * 70, v * 13, az * 5], 1), 1.0, 4)
    ap = R * (.02 + .12 * fr + .012 * veta) * placa
    cp = mezcla(np.broadcast_to([.93, .74, .41], (len(s), 3)), [.72, .37, .115], paso_suave(.15, 1.0, v / PANZA)) * (.84 + .22 * az + .10 * veta)[:, None]
    cp = mezcla(cp, [.40, .17, .055], .62 * paso_suave(.42, .0, fr))
    cp = mezcla(cp, [1.0, .92, .66], .60 * np.exp(-((fr - .88) / .05) ** 2))
    cp = mezcla([.12, .050, .020] * np.ones((len(s), 3)), cp, placa)
    k = paso_suave(PANZA + .008, PANZA - .008, v)
    junta = np.exp(-((v - PANZA) / .014) ** 2)
    return dict(color=np.clip(mezcla(col, cp, k) * (1 - .55 * junta)[:, None], 0, 1), alto=alto * (1 - k) + ap * k + R * .03 * junta, rug=rug * (1 - k) + (.46 - .08 * veta) * k,
                metal=metal * (1 - k) + .12 * k, ao=ao * (1 - k) + (.45 + .55 * placa * paso_suave(-.1, .5, fr)) * k)


# ---------------------------------------------------------------- el pelo: cada mechón, dibujado hebra por hebra
def hebras(grupos, sem, cuantas, fina=.017, onda=.06):
    """grupos = [(de dónde sale a lo ancho, cuánto se abre ahí, dónde junta la punta, hasta qué largo)]: cada uno es un mechoncito que termina en punta."""
    def dibuja(u, v):
        g = np.random.RandomState(sem)
        alfa, alto, tono, hondo = np.zeros(len(u)), np.full(len(u), -1.0), np.zeros(len(u)), np.zeros(len(u))
        for j, (a, ab, b, largo) in enumerate(grupos):
            fase, monta = g.uniform(0, 6.28), g.uniform(0, .5)
            for h in range(cuantas):
                x = g.uniform(-1, 1)
                L = largo * (1 - .30 * abs(x) ** 1.5) * g.uniform(.80, 1.0)
                f1, f2, cl, z = g.uniform(0, 6.28), g.uniform(-1, 1), g.uniform(0, 1), g.uniform(0, 1)
                q = np.clip(u / L, 0, 1)
                junta = (1 - q) ** .80 * (.45 + .55 * paso_suave(0, .22, u))
                c = a + (b - a) * q ** 1.35 + x * ab * (junta * (1 + .55 * np.sin(q * 3.1)) + .10 * q) + onda * np.sin(q * 5.2 + fase) * q + .012 * f2 * np.sin(q * 11 + f1)
                an = fina * (.75 + .5 * cl) * np.clip(1 - q ** 3.2, 0, 1) * np.minimum(1, .55 + q * 5)
                d = (v - c) / np.maximum(an, 1e-4)
                m = np.where((u < L) & (u > .05 * z * abs(x)), np.clip((1 - np.abs(d)) * an * 110, 0, 1), 0)
                hz = monta + z * .5 + .3 * np.sqrt(np.clip(1 - d * d, 0, 1))
                gana = (m > .30) & (hz > alto)
                lomo_ = np.sqrt(np.clip(1 - d * d, 0, 1))
                tono = np.where(gana, (.30 + .34 * cl + .30 * q ** 1.6) * (.45 + .55 * lomo_), tono)
                hondo = np.where(gana, z * .5 + monta, hondo)
                alto = np.where(gana, hz, alto)
                alfa = np.maximum(alfa, m)
        lum = tono * (.42 + .58 * paso_suave(0, .30, u)) * (.62 + .42 * hondo)
        alt = np.where(alto > -1, alto, 0)
        return dict(color=np.repeat(np.clip(lum, .02, 1)[:, None], 3, 1), alfa=alfa, alto=alt * .030, rug=.46, metal=0, ao=.45 + .55 * np.clip(hondo + .15, 0, 1))
    return dibuja


MECHAS = [hebras([(.50, .30, .50, 1.0), (.40, .20, .30, .88), (.62, .18, .72, .80)], 1, 26, onda=.07), hebras([(.46, .28, .56, 1.0), (.60, .22, .40, .93), (.34, .16, .22, .72)], 2, 26, onda=.09),
          hebras([(.50, .26, .44, 1.0), (.42, .22, .60, .95), (.66, .16, .80, .66), (.32, .14, .16, .60)], 3, 21, onda=.05), hebras([(.52, .32, .52, 1.0), (.5, .3, .5, .85)], 4, 38, onda=.10)]
ALETA = hebras([(.80, .16, .97, .50), (.64, .17, .84, .70), (.46, .18, .66, .86), (.26, .18, .44, 1.0)], 5, 24, fina=.020, onda=.02)


def crin_(u, v):
    k = np.minimum((v * 4).astype(int), 3)
    r = [f(u, v * 4 - j) for j, f in enumerate(MECHAS)]
    return {q: np.choose(k[:, None] if r[0][q].ndim == 2 else k, [x[q] for x in r]) if np.ndim(r[0][q]) else r[0][q] for q in r[0]}


def aletas(nivel):
    """La cresta: una sola fila parada y peinada para atrás, que desde arriba deja ver el oro de los costados."""
    r = []
    if nivel == 2:                                # de lejos, una sola tira que zigzaguea: con hojas sueltas parecían banderitas
        n = 26
        s = np.linspace(.10, LARGO - .16, n + 1)
        R = radio(s)
        al = R * 1.15 + .060 + .022 * np.where(np.arange(n + 1) % 2, 1, -1)
        x = np.where(np.arange(n + 1) % 2, .42, -.42) * al
        P = np.stack([np.stack([0 * s, s, R * .97], 1), np.stack([x, s + al * .95, R * .97 + al * .85], 1)], 1)
        V, T, _ = S.grilla(P)
        q = np.tile([0., 1.], n + 1)
        uv = np.stack([.06 + .66 * q, np.repeat(np.where(np.arange(n + 1) % 2, .72, .30), 2)], 1)
        return [dict(V=V, T=T, UV=uv[T], N=unidad(np.stack([V[:, 0] * 2, 0 * q, 0 * q + 1], 1)), hueso=lomo, cera=np.stack([.90 + 0 * q, .40 * q, 1 + 0 * q], 1), tapa=False)]
    paso = (.080, .165, .40)[nivel]
    s, j = .16, 0
    while s < LARGO - .22:
        R = float(radio(s))
        alto = R * 1.15 + .070 + .045 * math.sin(s * 3.1) * math.sin(s * 7.7)
        largo = alto * (2.0 if nivel < 2 else 2.5)
        ladea = (.24 if j % 2 else -.24) * (1.0 if nivel < 2 else 1.4)
        n = (5, 3, 1)[nivel]
        q = np.linspace(0, 1, n + 1)
        sube = np.sin(q * 1.25)[:, None] * alto
        d = A([math.sin(ladea), 0, math.cos(ladea)])
        eje = A([0, s, R * 1.00]) + sube * d + np.stack([q * 0, q * largo * .80, q * 0], 1)
        afuera = A([math.cos(ladea), 0, -math.sin(ladea)]) * (1 if ladea > 0 else -1)
        m = cinta(eje, afuera, largo * (.52 if nivel < 2 else .8) * np.linspace(1, .75 if nivel < 2 else .12, n + 1), 1)
        k = np.repeat(q, 2)
        cera = np.stack([.90 * np.ones(len(k)), .40 * k, np.ones(len(k))], 1)
        r.append(dict(m, hueso=lomo, cera=cera, tapa=False, N=unidad(m["N"] * .5 + d * .8)))
        s += paso * (.55 + R * 2.2)
        j += 1
    return r


GRUPOS = {"i": 75, "a": 0, "d": -75}              # la melena se mueve en tres partes: la izquierda, la de arriba y la derecha
NACE, TRAMO = -.10, .27                           # dónde empieza y cada cuánto se dobla, para atrás


def _de_crin(eje, grupo, base="cabeza", suyos=3):
    """Con qué hueso va cada punto de un mechón: de la raíz, que está en la piel, a la punta, que llega última."""
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))]) / E

    def f(P):
        q = l[np.linalg.norm(P[:, None] - eje[None], axis=2).argmin(1)] / TRAMO
        k = np.stack([np.interp(q, [0] + [.55 + j for j in range(suyos)], y) for y in np.eye(suyos + 1)], 1)
        return [base] + [f"{grupo}{j + 1}" for j in range(suyos)], k
    return f


# De lejos terminan en punta: con esa malla se hace la sombra, que no ve lo recortado
def _mechon(p, sale, cae, largo, ancho, nivel, hueso, segs=(9, 5, 1), rizo=.35, gira=0.0, cual=0, cols=(2, 1, 1)):
    """Un mechón que nace en p, sale para un lado y termina yendo para otro, con la punta que se riza para arriba. hueso: el nombre, o "crin:grupo" para que lo siga con retraso."""
    n = segs[nivel]
    q = np.linspace(0, 1, n + 1)[:, None]
    sale, cae = unidad(A(sale, float)), unidad(A(cae, float))
    d = sale * (1 - q) ** 1.5 + cae * (1 - (1 - q) ** 1.5) + A([0, 0, 1]) * (rizo * q ** 3 - .42 * np.sin(q * 5.2) * q ** .5 * (nivel < 2))
    eje = A(p, float) + np.concatenate([[[0, 0, 0]], np.cumsum(unidad((d[1:] + d[:-1]) / 2) * largo / n, 0)])
    af = np.cross(np.cross(cae, sale if abs(cae @ sale) < .98 else A([0, 0, 1.0])), cae)
    af = unidad(af if np.linalg.norm(af) > 1e-3 else A([0, 0, 1.0]))
    lat = np.cross(cae, af)
    af = unidad(af * math.cos(gira) + lat * math.sin(gira))
    c = cols[nivel]
    m = cinta(eje, af, ancho * np.interp(q[:, 0], (0, .3, 1), (.75, 1, .8) if nivel < 2 else (.95, .8, .12)), c, comba=.20, v=((cual % 4 + .03) / 4, (cual % 4 + .97) / 4))
    k = np.repeat(q[:, 0], c + 1)
    clara = .80 + .20 * np.modf(abs(math.sin(p[0] * 91.7 + p[1] * 47.3 + p[2] * 23.1)) * 437.5)[0]      # unos mechones más claros que otros
    if isinstance(hueso, str) and ":" in hueso:
        b, g = hueso.split(":")
        hueso = _de_crin(eje, g, b, 2 if g == "barba" else 3)
    return dict(m, hueso=hueso, cera=np.stack([clara + 0 * k, .70 * k, 1 + 0 * k], 1), tapa=False)


def melena(nivel):
    r, azar = [], np.random.RandomState(5)
    # cinco coronas alrededor de la nuca, de la mandíbula para arriba y del otro lado: las de adelante, cortas, dejan ver la cara
    for corona, (y, R, n, largo, atras) in enumerate(((-.235, .172, 23, .40, 1.5), (-.16, .182, 26, .56, 1.6), (-.08, .180, 26, .72, 1.9), (.01, .168, 24, .86, 2.4), (.12, .150, 18, .92, 3.4))):
        n = (n, round(n * .62), 7 if corona % 2 else 0)[nivel]
        for i in range(n):
            a = math.radians(-138 + 276 * (i + .5 * (corona % 2)) / (n - (0 if corona % 2 else 1)))
            if abs(a) > math.radians(140):
                continue
            d = A([math.sin(a), 0, math.cos(a)])
            p = A([0, y, .055]) * E + d * A([1.0, 1, 1.02]) * R * E * 1.02 + azar.uniform(-.012, .012, 3)
            alto = abs(a) < .75
            va = d * (.80 - .55 * alto) + A([0, atras, .10]) + azar.normal(size=3) * .13
            gr = min(GRUPOS, key=lambda g: abs(math.degrees(a) - GRUPOS[g]))
            r.append(_mechon(p, d + A([0, .35 + 1.0 * alto, 0]), va, largo * E * azar.uniform(.78, 1.18), (.17, .24, .52)[nivel] * E * azar.uniform(.8, 1.2), nivel, "cabeza:crin" + gr,
                             rizo=.25 + .55 * azar.rand(), gira=azar.uniform(-.6, .6), cual=azar.randint(4)))
    if nivel < 2:
        for x in (1, -1):                         # las cejas largas, la barba del mentón y la de los carrillos
            for i in range((3, 2)[nivel]):
                r.append(_mechon(A([x * (.180 + .014 * i), -.30 + .05 * i, .232]) * E, (x * .8, .3, .6), (x * .60, 1, .40), (.34 - .03 * i) * E, .085 * E, nivel, "cabeza", (4, 2, 1), .6, cual=i))
            for i in range((7, 3)[nivel]):
                r.append(_mechon(nato(A([x * (.022 + .016 * i), -.90 + .085 * i * (1, 2)[nivel], -.170]) * E), (x * .12 * i, .05, -1), (x * (.05 * i - .03), .80, -.9), (.50 - .025 * i) * E, (.11, .17)[nivel] * E, nivel, "mandibula:barba", (8, 4, 1), .15, cual=i))
            for i in range((4, 2)[nivel]):
                r.append(_mechon(A([x * .150, -.20 - .09 * i, -.13]) * E, (x * .5, .3, -.8), (x * .30, 1, -.55), .42 * E, (.12, .18)[nivel] * E, nivel, "mandibula:barba", (5, 3, 1), .2, cual=i + 1))
    for ys, ps in ((PATA_DEL, "d"), (PATA_TRA, "t")):             # y en los codos
        for x, l in ((1, "i"), (-1, "d")):
            for i in range((6, 3, 1)[nivel]):
                r.append(_mechon((x * (.262 + .006 * i), ys + .085, -.17 - .030 * i * (1, 2, 1)[nivel]), (x * .3, 1, -.1), (x * .25, 1, .10 - .10 * i), .36 - .02 * i, (.095, .15, .28)[nivel], nivel, f"muslo_{ps}{l}", (4, 2, 1), .3, cual=i))
    return r


def cola(nivel):
    r, n = [], (30, 13, 3)[nivel]
    for i in range(n):
        a = 2 * math.pi * i * .618 + .4
        d = A([math.sin(a) * .55, 0, math.cos(a)])
        s = LARGO - .62 + .52 * ((i * 5) % n) / n
        p = A([0, s, 0]) + d * float(radio(s)) * .8
        r.append(_mechon(p, d * .8 + A([0, 1, 0]), d * .26 + A([0, 1, .05]), (1.0, .72, .86)[i % 3], (.15, .22, .5)[nivel], nivel, lomo, (9, 5, 1), .12, gira=(i % 3 - 1) * .8, cual=i))
    return r


BIGOTE = [(.092, -.955, .080), (.205, -1.075, .110), (.350, -1.085, .135), (.480, -.960, .180), (.570, -.750, .270), (.630, -.490, .325), (.705, -.230, .340), (.800, .010, .390), (.885, .200, .520), (.905, .310, .690)]


def bigotes(nivel):
    r = []
    n, k = ((54, 7), (18, 4), (6, 3))[nivel]
    B = S.suave(nato(A(BIGOTE) * E), n)
    q = np.linspace(0, 1, n + 1)
    R = (.0125 * (1 - q) ** .8 + .0026) * E * (1, 1.25, 2.2)[nivel]
    t = unidad(np.gradient(B, axis=0))
    X = unidad(np.cross(t, A([0, 0, 1.0]) + A([.3, 0, 0])))
    Y = np.cross(t, X)
    a = np.linspace(0, 2 * math.pi, k + 1)
    N = X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]
    P = B[:, None] + N * R[:, None, None]
    for x, l in ((1, "i"), (-1, "d")):
        V, T, UV = S.grilla(P * [x, 1, 1])
        f = np.repeat(q, k + 1)
        r.append(al_derecho(dict(V=V, T=T, UV=UV, N=(N * [x, 1, 1]).reshape(-1, 3), hueso=de_bigote(l), cera=np.stack([.90 + 0 * f, .25 * f * f, 1 + 0 * f], 1), tapa=False)))
    return r


def dibujo_bigote(u, v):
    aro = .5 + .5 * np.sin(u * 150 + 1.5 * np.sin(v * 6.28))
    lum = (.34 + .30 * u + .10 * aro) * (1 - .35 * paso_suave(.06, .0, u))
    return dict(color=np.repeat(lum[:, None], 3, 1), alto=.0022 * aro * (1 - u), rug=.38)


# ---------------------------------------------------------------- la cabeza
C = lambda *p: A(p, float) * E


def nato(P):
    """La cabeza se esculpe y se pinta derecha, y después se acorta el hocico y se le levanta la nariz: de cocodrilo a dragón."""
    P = np.array(P, float)
    k = np.minimum(P[..., 1] / E + .46, 0)
    P[..., 1] = (np.maximum(P[..., 1] / E, -.46) + k * .60) * E
    P[..., 2] = P[..., 2] * (1 + .06 * -k / .5) + .05 * k * k / .5 * E
    P[..., 0] *= 1 + .06 * -k / .5
    return P


def _derecho(P):
    P = np.array(P, float)
    k = np.minimum(P[..., 1] / E + .46, 0) / .60
    P[..., 1] = (np.maximum(P[..., 1] / E, -.46) + k) * E
    P[..., 2] = (P[..., 2] - .05 * k * k / .5 * E) / (1 + .06 * -k / .5)
    P[..., 0] /= 1 + .06 * -k / .5
    return P


def torcida(a, f):
    """(malla, pintura) de una pieza de la cabeza ya acortada."""
    V, T = S.media(a) if a.o[0] > -.02 else a.malla()

    def g(P, N, cav, ao, d):
        r = f(_derecho(P), N, cav, ao, d)
        if "alto" in r:
            h = r["alto"]
            r["alto"] = lambda Q: h(_derecho(Q))
        return r
    return (nato(V), T), g


OJO, GLOBO = (.142, -.400, .200), (.070, .072, .064)          # saltones, como los de los dragones de palacio: se ven de frente y desde arriba
ALZA = OJO[2] - .168                              # cuánto suben con él los párpados y las cejas
# las llamas de la cara, por la izquierda: la ceja, que sube en lenguas; las del carrillo, que se abren para atrás; y el rulo del labio
CEJAS = [([(.054, -.573, .205), (.089, -.458, .255), (.144, -.348, .315), (.199, -.243, .355), (.229, -.138, .440)], (.022, .038, .048, .036, .005)),
         ([(.114, -.428, .285), (.139, -.348, .355), (.154, -.278, .430), (.154, -.228, .500)], (.024, .032, .022, .004)),
         ([(.089, -.508, .245), (.099, -.448, .310), (.109, -.388, .370), (.109, -.348, .425)], (.018, .025, .017, .004)),
         ([(.174, -.278, .310), (.239, -.203, .355), (.294, -.108, .385), (.339, -.018, .460)], (.024, .032, .022, .004))]
CARRILLOS = [([(.160, -.300, .075), (.225, -.215, .095), (.285, -.105, .115), (.350, -.010, .180)], (.022, .034, .025, .004)),
             ([(.165, -.265, .015), (.235, -.175, .015), (.300, -.060, .010), (.375, .030, .050)], (.024, .038, .028, .004)),
             ([(.160, -.250, -.040), (.225, -.165, -.065), (.280, -.060, -.095), (.345, .020, -.090)], (.022, .034, .025, .004))]
RULO = ([(.050, -1.010, .022), (.115, -1.020, .000), (.170, -.985, .030), (.185, -.930, .085), (.155, -.905, .110)], (.026, .030, .026, .018, .006))


def _de_llamas(P, cuales):
    """(a cuántos radios está de la llama más cercana, por dónde de ella: 0 la raíz, 1 la punta)"""
    p = P / E * [1, 1, 1]
    p[:, 0] = np.abs(p[:, 0])
    mejor, q = np.full(len(p), 9.0), np.zeros(len(p))
    for pts, rad in cuales:
        c, ra = S.suave(pts, 12), np.maximum(S.suave(rad, 12), .004)
        for i in range(12):
            e = c[i + 1] - c[i]
            h = np.clip((p - c[i]) @ e / (e @ e), 0, 1)
            d = np.linalg.norm(p - c[i] - h[:, None] * e, axis=1) / (ra[i] + (ra[i + 1] - ra[i]) * h)
            q = np.where(d < mejor, (i + h) / 12, q)
            mejor = np.minimum(mejor, d)
    return mejor, q


def craneo():
    a = S.Arcilla((-.0036, -1.14 * E, -.20 * E), C(.42, .10, .50), .0036)
    a.bola(C(0, -.20, .085), C(.165, .23, .150))
    a.curva([C(0, -.30, .10), C(0, -.55, .085), C(0, -.78, .080), C(0, -.93, .085)], [.135 * E, .108 * E, .092 * E, .086 * E], .05, chato=((0, 0, 1), .80))
    a.bola(C(0, -.270, .215), C(.060, .110, .060), .05)                                      # el bulto de la frente
    for x in (1, -1):
        a.curva([C(x * .100, -.32, .035), C(x * .088, -.55, .050), C(x * .080, -.80, .052), C(x * .060, -.95, .060)], np.array([.075, .054, .048, .044]) * E, .025)       # las paredes del hocico, hasta el labio
        a.bola(C(x * .150, -.235, .010), C(.088, .115, .092), .05)                          # el carrillo
        a.curva([C(x * .150, -.44, .060), C(x * .180, -.34, .075), C(x * .205, -.22, .085), C(x * .235, -.08, .110)], [.012 * E, .034 * E, .040 * E, .012 * E], .025)      # el pómulo
        a.curva([C(x * .060, -.985, .020), C(x * .100, -.90, .000), C(x * .112, -.76, .012), C(x * .122, -.60, -.012), C(x * .142, -.44, -.045), C(x * .152, -.30, -.040)], np.array([.030, .034, .027, .030, .032, .026]) * E, .014)     # el labio
        a.curva([C(x * .030, -.66, .150), C(x * .058, -.80, .152), C(x * .080, -.92, .150)], [.012 * E, .024 * E, .032 * E], .022)
        a.curva([C(x * .050, -.52, .120), C(x * .100, -.60, .085), C(x * .122, -.70, .060), C(x * .118, -.80, .062)], [.014 * E, .020 * E, .016 * E, .006 * E], .014)      # el pliegue del gruñido
        a.bola(C(x * .080, -.975, .122), C(.058, .062, .056), .016)                          # la aleta de la nariz, de león
        a.curva([C(x * .130, -.985, .160), C(x * .150, -.940, .125), C(x * .128, -.915, .085), C(x * .095, -.935, .070)], np.array([.012, .017, .016, .008]) * E, .010)   # y su voluta
    a.bola(C(0, -1.010, .128), C(.054, .050, .054), .016)
    a.curva([C(0, -1.040, .100), C(0, -1.045, .045), C(0, -1.030, .010)], [.018 * E, .012 * E, .016 * E], .014)
    for i in range(6):                                                                       # las arrugas del hocico
        y = -.565 - .058 * i
        a.curva([C(-.092, y + .040, .112), C(-.050, y + .004, .172 - .003 * i), C(0, y - .016, .190 - .005 * i), C(.050, y + .004, .172 - .003 * i), C(.092, y + .040, .112)], [.004 * E, .014 * E, .019 * E, .014 * E, .004 * E], .009)
    for i, (y, z, al) in enumerate(((-.80, .165, .030), (-.70, .172, .036), (-.60, .180, .044), (-.50, .188, .052), (-.40, .215, .062), (-.29, .262, .075), (-.18, .245, .085))):      # la cresta, de la nariz a la nuca
        a.curva([C(0, y - .020, z), C(0, y + .008, z + al * .62), C(0, y + .062, z + al)], [.024 * E, .019 * E, .005 * E], .010, chato=((1, 0, 0), .85))
    for x in (1, -1):
        m = lambda c: [C(x * q[0], q[1], q[2]) for q in c]
        a.bola(C(x * .100, -1.030, .112), C(.019, .034, .014), .008, saca=True)
        a.bola(C(x * .088, -.990, .120), C(.011, .030, .009), .008, saca=True)
        a.bola(C(x * .090, -.360, .170), C(.075, .085, .070), .05)                              # el hueso de arriba, que lo sostiene
        a.bola(C(x * (OJO[0] + .002), OJO[1], OJO[2]), C(.072, .078, .066), .010, saca=True)               # la cuenca
        for pts, rad in CEJAS + CARRILLOS:                                                     # de dónde sale cada llama, que es una pieza aparte
            a.curva(m(pts[:3]), np.array([rad[0], rad[1] * .85, rad[2] * .3]) * E, .020)
        a.curva(m(RULO[0]), np.array(RULO[1]) * E, .010)
        a.curva([C(x * .098, -.476, .162 + ALZA), C(x * .150, -.432, .240 + ALZA), C(x * .196, -.348, .232 + ALZA), C(x * .200, -.300, .172 + ALZA)], [.008 * E, .018 * E, .018 * E, .008 * E], .007)      # los párpados
        a.curva([C(x * .098, -.476, .156 + ALZA), C(x * .166, -.462, .106 + ALZA), C(x * .206, -.372, .100 + ALZA), C(x * .202, -.300, .160 + ALZA)], [.008 * E, .015 * E, .015 * E, .008 * E], .007)
        a.curva([C(x * .125, -.488, .105), C(x * .182, -.440, .092), C(x * .216, -.345, .096)], [.004 * E, .009 * E, .005 * E], .006)        # y la bolsa de abajo
    a.bola(C(0, -.66, -.062), C(.078, .30, .056), .015, saca=True)                             # el paladar
    for i in range(6):
        a.curva([C(-.055, -.42 - .075 * i, -.004), C(0, -.44 - .075 * i, .002), C(.055, -.42 - .075 * i, -.004)], [.006 * E, .009 * E, .006 * E], .006)
    a.relieve(lambda P: .0028 * fractal(P, 24, 3) + .0045 * (lomos(P, (9, 26, 13), 2, 3) - .7) * paso_suave(-.42, -.62, P[..., 1] / E), .03)
    return a


def llamas():
    a = S.Arcilla(C(.02, -.62, -.16), C(.42, .08, .52), .0034)
    for pts, rad in CEJAS + CARRILLOS:
        a.curva([C(*q) for q in pts], np.array(rad) * 1.06 * E, .006)
        a.curva([C(*(A(q) + (0, 0, .75 * w))) for q, w in zip(pts, rad)][1:], np.array(rad[1:]) * .30 * E, .005, saca=True)          # un canal por el medio
    a.relieve(lambda P: .0022 * (lomos(P, (14, 14, 14), 2, 3) - .7), .02)
    return a


def quijada():
    a = S.Arcilla((-.0036, -1.06 * E, -.36 * E), C(.30, -.02, .04), .0036)
    for x in (1, -1):
        a.curva([C(x * .150, -.19, -.055), C(x * .150, -.30, -.118), C(x * .122, -.52, -.135), C(x * .096, -.74, -.132), C(x * .050, -.90, -.135)], np.array([.050, .058, .044, .038, .042]) * E, .03)
        a.curva([C(x * .125, -.36, -.082), C(x * .110, -.56, -.095), C(x * .085, -.76, -.095), C(x * .035, -.93, -.098)], np.array([.018, .022, .021, .022]) * E, .012)
        for i in range(4):                                                                   # espinas en el borde de la quijada
            y = -.32 - .12 * i
            a.curva([C(x * (.158 - .012 * i), y, -.150), C(x * (.196 - .014 * i), y + .035, -.185), C(x * (.222 - .016 * i), y + .100, -.200)], [.024 * E, .017 * E, .003 * E], .012)
    a.bola(C(0, -.89, -.142), C(.066, .062, .050), .035)
    a.curva([C(0, -.28, -.165), C(0, -.55, -.172), C(0, -.82, -.165)], [.080 * E, .066 * E, .052 * E], .04, chato=((0, 0, 1), .5))
    a.bola(C(0, -.64, -.085), C(.072, .27, .040), .012, saca=True)
    a.relieve(lambda P: .0028 * fractal(P, 24, 3, 7) + .0035 * (lomos(P, (10, 24, 12), 2, 5) - .7), .03)
    return a


def lengua():
    a = S.Arcilla(C(-.09, -1.22, -.16), C(.09, -.32, .02), .005)
    a.curva([C(0, -.36, -.118), C(0, -.58, -.098), C(0, -.80, -.090), C(0, -.95, -.098), C(0, -1.05, -.100), C(0, -1.11, -.045)], np.array([.050, .062, .060, .052, .036, .008]) * E, chato=((0, 0, 1), .34))
    a.palo(C(0, -.45, -.055), C(0, -1.0, -.070), .010 * E, .006 * E, .012, saca=True)
    return a


def dientes(arriba):
    a = S.Arcilla(C(-.16, -1.06, -.20), C(.16, -.30, .12), .0040)
    if arriba:
        z = lambda y: np.interp(y, (-.985, -.90, -.76, -.60, -.44, -.30), (.020, .000, .012, -.012, -.045, -.040))
        xs = lambda y: np.interp(y, (-.985, -.90, -.76, -.60, -.44), (.052, .092, .102, .112, .132))
        for x in (1, -1):
            a.curva([C(x * .092, -.895, .000), C(x * .098, -.905, -.075), C(x * .090, -.935, -.150)], [.024 * E, .019 * E, .003 * E])
            for y, l in ((-.985, .05), (-.82, .05), (-.76, .055), (-.70, .05), (-.64, .055), (-.58, .05), (-.52, .06), (-.46, .045)):
                a.palo(C(x * xs(y), y, z(y)), C(x * xs(y) * .97, y - .012, z(y) - l - .012), .0145 * E, .003 * E)
        a.palo(C(-.017, -1.0, .02), C(-.018, -1.01, -.04), .014 * E, .005 * E)
        a.palo(C(.017, -1.0, .02), C(.018, -1.01, -.04), .014 * E, .005 * E)
    else:
        for x in (1, -1):
            a.curva([C(x * .062, -.86, -.095), C(x * .072, -.885, -.030), C(x * .070, -.905, .040)], [.021 * E, .016 * E, .003 * E])
            for y, u in ((-.93, .028), (-.78, .082), (-.71, .092), (-.64, .100), (-.57, .108), (-.50, .114)):
                a.palo(C(x * u, y, -.095), C(x * u, y - .01, -.035), .0135 * E, .003 * E)
    return a


ASTA = [([(.080, -.165, .235), (.112, -.080, .365), (.150, .060, .470), (.200, .240, .560), (.255, .400, .690), (.262, .500, .840)], (.047, .041, .036, .031, .021, .005)),
        ([(.125, -.030, .420), (.155, -.105, .530), (.155, -.135, .660)], (.030, .021, .004)),
        ([(.182, .180, .530), (.255, .160, .650), (.290, .090, .780)], (.027, .019, .004)),
        ([(.225, .310, .605), (.305, .400, .630), (.385, .490, .700)], (.022, .015, .003)),
        ([(.255, .420, .720), (.205, .455, .790), (.170, .455, .870)], (.016, .011, .003))]


def cuerno():
    a = S.Arcilla(C(.01, -.26, .16), C(.42, .56, .92), .0040)
    for i, (p, ra) in enumerate(ASTA):
        a.curva([C(*q) for q in p], np.array(ra) * E, .018 if i else 0)
    a.relieve(lambda P: .0050 * (lomos(P, (34, 13, 9), 2) - .6) + .0025 * ruido(P, 38), .02)
    for q, R, g in (((.084, -.155, .252), .050, .0140), ((.092, -.135, .285), .046, .0090)):            # la virola de oro
        a.aro(C(*q), (.22, .5, .84), R * E, g * E, .004)
    return a


def oreja():
    a = S.Arcilla(C(.12, -.28, .06), C(.52, .18, .40), .0044)
    a.curva([C(.165, -.200, .150), C(.265, -.130, .190), C(.360, -.030, .245), C(.450, .090, .310)], np.array([.026, .066, .052, .004]) * E, chato=((-.45, -.55, .75), .34))
    a.curva([C(.200, -.190, .185), C(.280, -.135, .224), C(.365, -.020, .272)], np.array([.008, .040, .006]) * E, .012, saca=True, chato=((-.45, -.55, .75), .6))
    a.relieve(lambda P: .0030 * (lomos(P, (16, 9, 16), 2, 3) - .7), .02)
    return a


def ojo():
    a = S.Arcilla(C(.06, -.49, .12), C(.23, -.31, .28), .0036)
    return a.bola(C(*OJO), C(*GLOBO))


BIG = nato(A(BIGOTE) * E)
DOBLA = (0, 1, 2, 3, 4, 5, 6, 7, 8)                           # en qué puntos se dobla el bigote


# ---------------------------------------------------------------- una pata: la misma para las cuatro
CADERA_P, RODILLA_P, TOBILLO_P = A([.125, 0, -.04]), A([.270, .135, -.225]), A([.262, -.070, -.440])
DEDOS = [([.262, -.070, -.440], [.192, -.150, -.450], [.145, -.225, -.500]), ([.262, -.070, -.440], [.236, -.195, -.444], [.222, -.295, -.503]),      # cinco: es el del emperador
         ([.262, -.070, -.440], [.293, -.198, -.444], [.308, -.298, -.503]), ([.262, -.070, -.440], [.340, -.150, -.450], [.390, -.222, -.500]), ([.262, -.055, -.440], [.262, .035, -.462], [.262, .090, -.505])]


def pata():
    a = S.Arcilla((.02, -.38, -.56), (.46, .28, .16), .0042)
    a.bola((.125, .01, -.01), (.085, .150, .125))
    a.curva([CADERA_P, (.205, .060, -.110), RODILLA_P], [.098, .082, .052], .04)
    a.bola((.245, .070, -.140), (.050, .080, .075), .03)
    a.curva([RODILLA_P, (.272, .040, -.320), TOBILLO_P], [.050, .044, .029], .02)
    a.bola((.282, .065, -.285), (.030, .040, .055), .02)
    a.bola(RODILLA_P + (0, .022, 0), .036, .02)
    a.bola(TOBILLO_P + (0, -.012, -.004), (.042, .046, .030), .02)
    for d in DEDOS:
        a.curva(d, [.026, .020, .017], .010)
        a.bola(d[1], .0255, .008)
        a.bola(A(d[1]) * .45 + A(d[2]) * .55, (.0225, .0235, .0225), .006)
        a.bola(d[2], .0215, .006)
    for i in range(3):                                                         # el tendón de atrás, y las puntas del codo
        a.curva([(.285, .150 - .055 * i, -.215 - .055 * i), (.296, .200 - .055 * i, -.220 - .050 * i), (.300, .250 - .055 * i, -.200 - .050 * i)], [.017, .012, .003], .010)
    a.relieve(lambda P: .0030 * fractal(P, 26, 3, 2) + .0045 * (lomos(P, (12, 12, 30), 2, 4) - .7) * paso_suave(-.28, -.42, P[..., 2]), .03)
    return a


def unas():
    a = S.Arcilla((.10, -.46, -.66), (.48, .20, -.44), .0040)
    for d in DEDOS:
        p, v = A(d[2]), unidad(A(d[2]) - A(d[1]))
        a.curva([p - v * .012, p + v * .045 + (0, 0, .012), p + v * .095 - (0, 0, .012), p + v * .118 - (0, 0, .058)], [.0190, .0160, .0100, .0014])
    return a


def de_pata(cual):
    def f(P):
        z = P[:, 2] + .30 * 0
        q1 = paso_suave(-.17, -.27, P[:, 2])
        q2 = paso_suave(-.405, -.455, P[:, 2])
        return [f"muslo_{cual}", f"cana_{cual}", f"pie_{cual}"], np.stack([1 - q1, q1 * (1 - q2), q1 * q2], 1)
    return f


def de_bigote(l):
    c = S.suave(BIG, 90)
    q = np.linspace(0, len(BIG) - 1, 91)

    def f(P):
        s = q[np.linalg.norm(P[:, None] * [1 if l == "i" else -1, 1, 1] - c[None], axis=2).argmin(1)]
        i = np.floor(s + .5).astype(int)
        g, k = s - i, np.zeros((len(s), len(DOBLA) + 1))      # tres por punto, como el lomo
        for d, w in ((-1, .5 * (.5 - g) ** 2), (0, .75 - g * g), (1, .5 * (.5 + g) ** 2)):
            np.add.at(k, (np.arange(len(s)), np.clip(i + d, 0, len(DOBLA))), w)
        return ["cabeza"] + [f"bigote_{l}{j + 1}" for j in range(len(DOBLA))], k
    return f


# ---------------------------------------------------------------- la pintura
def pinta_cabeza(P, N, cav, ao, _):
    p = P / E
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    d1, d2, q = S.celdas(P, 34, 1)
    liso = paso_suave(-.66, -.48, y) * paso_suave(-.02, .05, z)                  # escamas en los carrillos y la frente; el hocico, de cuero
    junta = paso_suave(.02, .20, d2 - d1)
    c = mezcla(np.broadcast_to([.97, .66, .20], (len(P), 3)), [.86, .52, .13], paso_suave(.10, .27, z))
    c = mezcla(c, [.90, .50, .13], paso_suave(-.55, -.90, y) * .55)
    c = mezcla(c, [.62, .56, .24], .30 * paso_suave(.1, .6, ruido(P, 7, 5)))
    c = c * (.82 + .34 * q[:, None] * liso[:, None] + .17 * (1 - liso)[:, None])
    c = mezcla(c, [.10, .045, .020], .80 * liso * (1 - junta))
    c = mezcla(c, [1.0, .88, .52], .55 * liso * paso_suave(.22, .55, d2 - d1))
    c = mezcla(c, [.15, .055, .020], .80 * paso_suave(-.12, -.85, cav))                      # la mugre de los pliegues
    e1, e2, eq = S.celdas(P * [1, .72, 1], 44, 4)
    escudo = paso_suave(.125, .075, x) * paso_suave(.09, .14, z) * (1 - liso) * paso_suave(-1.02, -.90, y)
    c = mezcla(c, c * (.72 + .5 * eq)[:, None], escudo)
    c = mezcla(c, [.20, .080, .025], .85 * escudo * paso_suave(.20, .03, e2 - e1))
    c = mezcla(c, [1.0, .88, .52], .55 * escudo * paso_suave(.25, .6, e2 - e1))
    pl = np.abs(np.sin((y * 46 + z * 20 + 1.6 * ruido(P, 9, 8)))) ** .6
    c = mezcla(c, [.34, .13, .035], .62 * paso_suave(.55, .05, pl) * paso_suave(.05, .09, x) * (1 - liso) * (1 - escudo) * paso_suave(-.98, -.88, y))
    ojo_ = np.exp(-(((x - OJO[0]) / .066) ** 2 + ((y - OJO[1]) / .092) ** 2 + ((z - OJO[2]) / .066) ** 2))
    c = mezcla(c, [.58, .030, .012], np.clip(ojo_ * 1.5, 0, 1) * .88)            # colorado alrededor del ojo, como en 1997
    labio = np.exp(-((z - np.interp(y, (-1, -.90, -.76, -.60, -.44, -.30), (.018, .000, .010, -.014, -.047, -.042))) / .026) ** 2) * (N[:, 2] < .45)
    c = mezcla(c, [.50, .045, .020], .85 * labio * paso_suave(-.25, -.35, y))
    # las llamas, de laca colorada en la raíz y de oro en la punta; el rulo del labio, igual
    f, fq = _de_llamas(P, CEJAS + CARRILLOS)
    ll = paso_suave(1.45, 1.05, f)
    cresta_ = paso_suave(.030, .014, x) * paso_suave(.02, .05, z - np.interp(y, (-.80, -.60, -.40, -.18), (.165, .180, .215, .235))) * (y > -.84) * (y < -.08)
    fuego = mezcla(np.broadcast_to([.52, .050, .018], (len(P), 3)), [.97, .62, .17], paso_suave(.10, .40, fq))
    fuego = mezcla(fuego, [1.0, .90, .58], np.clip(paso_suave(.55, 1.0, fq) + .8 * paso_suave(.10, .55, cav), 0, 1))
    fuego = mezcla(fuego, [.20, .030, .012], .60 * paso_suave(-.05, -.7, cav))
    c = mezcla(c, fuego, ll)
    c = mezcla(c, [1.0, .80, .38], .85 * cresta_)
    gasta = np.clip(paso_suave(.12, .60, cav), 0, 1) * (1 - ll) * (1 - ojo_)
    c = mezcla(c, [1.0, .84, .47], .72 * gasta)                                                # los lomos, gastados hasta el oro
    boca = paso_suave(-.25, -.60, N[:, 2]) * paso_suave(.112, .095, x) * paso_suave(.035, .01, z) * (y < -.30)
    c = mezcla(c, np.array([.44, .045, .040]) * (.8 + .3 * paso_suave(-.3, .4, cav))[:, None], boca)
    nariz = np.exp(-(((x - .098) / .024) ** 2 + ((y + 1.03) / .042) ** 2 + ((z - .113) / .019) ** 2))
    c = c * (1 - .92 * np.clip(nariz * 1.3, 0, 1))[:, None] * (.94 + .14 * ruido(P, 46))[:, None]
    oro = np.clip(gasta + cresta_ + ll * paso_suave(.35, .8, fq), 0, 1)
    laca = ll * paso_suave(.35, .1, fq)
    return dict(color=np.clip(c, 0, 1), rug=.50 - .22 * oro - .22 * boca - .20 * laca - .12 * ojo_ + .06 * ruido(P, 30, 2), metal=np.clip(.36 + .36 * oro, 0, 1) * (1 - boca) * (1 - .9 * laca) * (1 - .8 * ojo_),
                alto=lambda Q: _alto_cabeza(Q))


def _alto_cabeza(Q):
    d1, d2, _ = S.celdas(Q, 34, 1)
    y, z = Q[:, 1] / E, Q[:, 2] / E
    f, fq = _de_llamas(Q, CEJAS + CARRILLOS + [RULO])
    ll = paso_suave(1.55, 1.05, f)
    liso = paso_suave(-.66, -.48, y) * paso_suave(-.02, .05, z) * (1 - ll)
    poro = S.celdas(Q, 95, 3)[0]
    x = np.abs(Q[:, 0]) / E
    e1, e2, _ = S.celdas(Q * [1, .72, 1], 44, 4)                                  # el lomo del hocico, de escudos chicos
    escudo = paso_suave(.125, .075, x) * paso_suave(.09, .14, z) * (1 - liso) * (1 - ll) * paso_suave(-1.02, -.90, y)
    pliegue = np.abs(np.sin((y * 46 + z * 20 + 1.6 * ruido(Q, 9, 8)))) ** .6 * paso_suave(.05, .09, x) * (1 - liso) * (1 - ll) * paso_suave(-.98, -.88, y)
    return (.0060 * paso_suave(.0, .32, e2 - e1) * escudo + .0030 * pliegue * (1 - escudo) + .0062 * paso_suave(.0, .34, d2 - d1) * (1 - .5 * d1) * liso + .0014 * fractal(Q, 90, 2, 3) + (.0024 * lomos(Q, (30, 70, 40), 1, 6) - .0014 * paso_suave(.45, .1, poro)) * (1 - liso) * (1 - ll)
            + .0016 * np.sin(fq * 46) * ll)


def pinta_quijada(P, N, cav, ao, _):
    p = P / E
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    abajo = paso_suave(-.3, -.8, N[:, 2])
    c = mezcla(np.broadcast_to([.90, .62, .23], (len(P), 3)), [.96, .80, .48], abajo)
    placas = np.modf(np.abs(y) * 13)[0]
    c = c * (1 - .55 * abajo * (1 - paso_suave(0, .14, placas)))[:, None]
    pu = paso_suave(np.interp(y, (-.70, -.30), (.128, .168)), np.interp(y, (-.70, -.30), (.170, .215)), x) * (z < -.135)      # las espinas
    c = mezcla(c, [.98, .80, .42], pu)
    c = mezcla(c, [.10, .042, .018], .85 * paso_suave(-.06, -.7, cav))
    c = mezcla(c, [1.0, .85, .50], .6 * paso_suave(.15, .6, cav))
    adentro = paso_suave(.15, .5, N[:, 2]) * paso_suave(.110, .090, x) * (y < -.34)
    c = mezcla(c, [.44, .045, .040], adentro)
    labio = np.exp(-((z + .085) / .022) ** 2) * (1 - adentro) * (y < -.33)
    c = mezcla(c, [.50, .045, .020], .85 * labio)
    return dict(color=np.clip(c * (.94 + .14 * ruido(P, 40))[:, None], 0, 1), rug=.48 - .24 * adentro - .15 * labio, metal=(.14 + .3 * pu) * (1 - adentro) * (1 - labio),
                alto=lambda Q: .0018 * fractal(Q, 80, 2, 5) + .004 * paso_suave(0, .2, np.modf(np.abs(Q[:, 1] / E) * 13)[0]) * paso_suave(-.13, -.16, Q[:, 2] / E))


def pinta_lengua(P, N, cav, ao, _):
    pap = S.celdas(P, 110, 2)[0]
    return dict(color=mezcla(np.broadcast_to([.60, .070, .060], (len(P), 3)), [.82, .22, .15], paso_suave(-.7, -1.1, P[:, 1] / E)) * (1 + .5 * np.clip(cav, -.9, .5))[:, None] * (1.08 - .25 * pap)[:, None],
                rug=.22 + .15 * pap, alto=lambda Q: .0016 * paso_suave(.7, .1, S.celdas(Q, 110, 2)[0]))


def pinta_marfil(P, N, cav, ao, _):
    v = ruido(P, (70, 70, 9), 3)
    return dict(color=mezcla(np.broadcast_to([.95, .90, .76], (len(P), 3)), [.52, .30, .12], np.clip(.75 * paso_suave(.55, .12, ao) + .12 * v, 0, 1)), rug=.20 + .08 * v, alto=lambda Q: .0006 * ruido(Q, (70, 70, 9), 3))


def pinta_cuerno(P, N, cav, ao, _):
    d = np.min([np.linalg.norm(P - C(*p[-1]), axis=1) for p, _r in ASTA], 0) / E
    punta = paso_suave(.30, .02, d)
    v = lomos(P, (60, 22, 14), 2)
    q = P / E
    aro = paso_suave(.066, .052, np.abs(np.linalg.norm(q - [.088, -.147, .268], axis=1) - 0) ) * paso_suave(.036, .030, np.abs((q - [.088, -.147, .268]) @ unidad(A([.22, .5, .84]))))
    c = mezcla(np.broadcast_to([.27, .135, .055], (len(P), 3)), [.78, .62, .38], paso_suave(.30, .62, P[:, 2] / E))
    c = mezcla(c, [.98, .93, .78], punta) * (.55 + .58 * v)[:, None]
    c = mezcla(c, [.10, .050, .025], .7 * paso_suave(-.05, -.6, cav))
    c = mezcla(c, mezcla(np.broadcast_to([.95, .66, .20], (len(P), 3)), [.30, .13, .03], paso_suave(.05, -.5, cav)), aro)
    return dict(color=np.clip(c, 0, 1), rug=(.58 - .26 * punta) * (1 - aro) + .24 * aro, metal=.9 * aro, alto=lambda Q: .0032 * lomos(Q, (60, 22, 14), 2))


def pinta_oreja(P, N, cav, ao, _):
    dentro = np.clip(paso_suave(-.1, -.8, cav) + paso_suave(.2, .8, N @ unidad(A([-.45, -.55, .75]))), 0, 1)
    c = mezcla(np.broadcast_to([.86, .58, .20], (len(P), 3)), [.40, .075, .035], dentro)
    c = mezcla(c, [1.0, .82, .44], .8 * paso_suave(.15, .6, cav)) * (.88 + .2 * lomos(P, (40, 20, 40), 1, 3))[:, None]
    return dict(color=np.clip(c, 0, 1), rug=.50, metal=.30 * (1 - dentro), alto=lambda Q: .002 * fractal(Q, 60, 2) + .0018 * lomos(Q, (40, 20, 40), 1, 3))


def pinta_ojo(P, N, cav, ao, _):
    c, mira = C(*OJO), unidad(A([.56, -.76, .30]))
    d = unidad(P - c)
    a = np.degrees(np.arccos(np.clip(d @ mira, -1, 1)))
    lat = d @ unidad(np.cross(mira, [0, 0, 1.0]))
    gi = np.arctan2(d[:, 2] - mira[2] * (d @ mira), lat)
    fib = .62 + .42 * ruido(np.stack([np.cos(gi) * 9, np.sin(gi) * 9, a * .05], 1), 1.0) + .25 * ruido(np.stack([np.cos(gi) * 22, np.sin(gi) * 22, a * .03], 1), 1.0, 2)
    k = mezcla(np.broadcast_to([.95, .16, .012], (len(P), 3)), [1.0, .80, .20], paso_suave(30, 9, a)) * np.clip(fib, .25, 1.2)[:, None]        # brasa: oro adentro, rojo afuera
    k = mezcla(k, [.012, .0, .0], np.clip(paso_suave(.15, .085, np.abs(lat) * (1 + (a / 30) ** 2)) * paso_suave(31, 25, a) + .92 * np.exp(-((a - 37) / 5) ** 2), 0, 1))
    k = mezcla(k, [.20, .030, .012], paso_suave(38, 46, a))
    return dict(color=np.clip(k, 0, 1), rug=.06)


def pinta_pata(P, N, cav, ao, _):
    z = P[:, 2]
    pie = paso_suave(-.30, -.42, z)
    d1, d2, q = S.celdas(P * [1, 1, .8], 34, 2)
    c = mezcla(np.broadcast_to([.97, .66, .20], (len(P), 3)), [.95, .47, .10], pie)        # los pies, anaranjados
    c = mezcla(c, [.46, .42, .17], .35 * paso_suave(.1, .6, ruido(P, 6, 5)) * (1 - pie))
    aro = np.modf(np.abs(P[:, 1] * 30 + P[:, 2] * 34))[0]
    c = c * (.78 + .38 * q)[:, None]
    c = mezcla(c, [.095, .042, .018], .85 * np.clip((1 - pie) * paso_suave(.20, .02, d2 - d1) + .65 * pie * paso_suave(.22, .0, aro), 0, 1))
    c = mezcla(c, [1.0, .86, .50], .55 * (1 - pie) * paso_suave(.25, .6, d2 - d1) + .35 * pie * paso_suave(.55, .95, aro))
    c = mezcla(c, [.60, .34, .11], .45 * paso_suave(.2, .8, N[:, 2]) * (1 - pie))
    c = mezcla(c, [.10, .042, .018], .75 * paso_suave(-.08, -.7, cav))
    gasta = paso_suave(.15, .6, cav)
    c = mezcla(c, [1.0, .84, .47], .6 * gasta)
    return dict(color=np.clip(c, 0, 1), rug=.46 - .16 * gasta + .05 * ruido(P, 40), metal=np.clip(.36 * (1 - .4 * pie) + .30 * gasta, 0, 1), alto=lambda Q: _alto_pata(Q))


def _alto_pata(Q):
    d1, d2, _ = S.celdas(Q * [1, 1, .8], 34, 2)
    pie = paso_suave(-.30, -.42, Q[:, 2])
    return .0056 * paso_suave(0, .34, d2 - d1) * (1 - .5 * d1) * (1 - pie) + .0038 * paso_suave(0, .3, np.modf(np.abs(Q[:, 1] * 30 + Q[:, 2] * 34))[0]) * pie + .0008 * fractal(Q, 90, 2, 4)


def pinta_unas(P, N, cav, ao, _):
    v = ruido(P, (60, 14, 14), 3)
    return dict(color=np.clip(mezcla(np.broadcast_to([.050, .030, .022], (len(P), 3)), [.80, .64, .36], paso_suave(-.525, -.60, P[:, 2] + .012 * v)) * (.9 + .2 * v)[:, None], 0, 1), rug=.16 + .08 * v, alto=lambda Q: .0007 * ruido(Q, (60, 14, 14), 3))


# ---------------------------------------------------------------- cómo se mueve
BISAGRA = C(0, -.20, -.055)
HUESOS = {f"e{j:02d}": (0, s, 0) for j, s in enumerate(_s)}
HUESOS |= {"cabeza": (0, 0, 0), "mandibula": tuple(BISAGRA)}
# lo que sigue a la cabeza con retraso: nombre -> los puntos donde se dobla, y dónde termina
CADENAS = {f"crin{g}": [C(math.sin(math.radians(a)) * .17, NACE + TRAMO * k, .055 + math.cos(math.radians(a)) * .17 + (.05 * k if g == "a" else 0)) for k in range(4)] for g, a in GRUPOS.items()}
CADENAS["barba"] = [nato(C(0, -.80, -.17)), nato(C(0, -.66, -.36)), nato(C(0, -.46, -.56))]
CADENAS |= {f"bigote_{l}": [BIG[j] * [x, 1, 1] for j in (*DOBLA, 9)] for l, x in (("i", 1), ("d", -1))}
HUESOS |= {f"{n}{k + 1}": tuple(p) for n, ps in CADENAS.items() for k, p in enumerate(ps[:-1])}
for _l, _x in (("i", 1), ("d", -1)):
    for _p, _y in (("d", PATA_DEL), ("t", PATA_TRA)):
        for _n, _q in (("muslo", CADERA_P), ("cana", RODILLA_P), ("pie", TOBILLO_P)):
            HUESOS[f"{_n}_{_p}{_l}"] = tuple((_q + [0, _y, 0]) * [_x, 1, 1])


def espina(pts):
    """La curva por esos puntos (x, y, z), del cuello a la cola, con el largo de verdad: (puntos en cada nodo, para dónde sigue)."""
    p = S.suave(A(pts, float), 40 * (len(pts) - 1))
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    if l[-1] < LARGO + .1:
        p = np.concatenate([p, [p[-1] + unidad(p[-1] - p[-6]) * (LARGO + .1 - l[-1])]])
        l = np.append(l, LARGO + .1)
    en = lambda s: np.stack([np.interp(s, l, p[:, k]) for k in range(3)], 1)
    t = unidad(en(np.minimum(_s + .06, LARGO + .1)) - en(np.maximum(_s - .06, 0)))
    return en(_s), t


def poner(pts, cabeza=(0, 0, 0), boca=0.0, patas=None, luz=0.0, deshace=0.0):
    """pts = la espina; cabeza = (cabeceo: + mira abajo, giro a un lado, ladeo), en grados, respecto de mirar derecho al frente; boca = cuánto se abre de más."""
    p, t = espina(pts)
    r = {}
    X = unidad(A([1.0, 0, 0]) - t * t[:, :1])
    Z = np.cross(X, t)
    for j in range(NODOS):
        m = np.eye(4)
        m[:3, :3] = np.stack([X[j], t[j], Z[j]], 1)
        m[:3, 3] = p[j] - m[:3, :3] @ A([0, _s[j], 0])
        r[f"e{j:02d}"] = m
    cab = np.eye(4)
    cab[:3, :3] = S.giro(cabeza[0], cabeza[2], cabeza[1])
    cab[:3, 3] = p[0]
    r["cabeza"] = cab
    r["mandibula"] = cab @ S.alrededor(BISAGRA, S.giro(boca, 0, 0))
    for l, x in (("i", 1), ("d", -1)):
        for c, y in (("d", PATA_DEL), ("t", PATA_TRA)):
            q = y / LARGO * (NODOS - 1)
            i = int(q)
            f = q - i
            b = r[f"e{i:02d}"] * (1 - f) + r[f"e{i + 1:02d}"] * f
            u, _, w = np.linalg.svd(b[:3, :3])
            b = b.copy()
            pivote = b[:3, :3] @ A([0, y, 0]) + b[:3, 3]
            b[:3, :3] = u @ w
            b[:3, 3] = pivote - b[:3, :3] @ A([0, y, 0])
            g = (patas or {}).get(c + l, (0, 0, 0))
            m = b
            for n, a in zip(("muslo", "cana", "pie"), g):
                m = m @ S.alrededor(HUESOS[f"{n}_{c}{l}"], S.giro(a, 0, 0))
                r[f"{n}_{c}{l}"] = m
    r[S.LUZ] = S.mover(luz, 0, deshace)
    return r


def vivo(base, dura, ciclo, viento=1.0, vueltas=2):
    """El movimiento, con la melena, la barba y los bigotes atrás de la cabeza: cada tramo va a donde ella estaba hace un ratito, y además flota."""
    def antes(q, t, d):
        r = base((q - d / dura) % 1.0, (t - d) % dura) if ciclo else base(max(t - d, 0) / dura, max(t - d, 0))
        return r

    def f(q, t):
        r = base(q, t)
        for n, J in CADENAS.items():
            hueso = "mandibula" if n == "barba" else "cabeza"
            yo, p = r[hueso], None
            for k in range(len(J) - 1):
                d = {"i": .028, "b": .045, "c": .055}["i" if "bigote" in n else n[0]] * (k + 1)
                ella = antes(q, t, d)[hueso]
                Rd = ella[:3, :3]
                va = J[k + 1] - J[k]
                L = np.linalg.norm(va)
                p = yo[:3, :3] @ J[k] + yo[:3, 3] if p is None else p
                tira = (ella[:3, :3] @ J[k + 1] + ella[:3, 3]) - (yo[:3, :3] @ J[k + 1] + yo[:3, 3])
                tira *= min(1, .85 * L / max(np.linalg.norm(tira), 1e-6))
                fa = 2 * math.pi * vueltas * (q if ciclo else t / 2.0) - k * (.62 if "bigote" in n else 1.05) + {"i": 0, "a": 1.4, "d": 2.6}.get(n[-1], .7)
                am = viento * L * ((.13 if n[0] == "c" else .07) + (.07 if n[0] == "c" else .015) * k)
                sopla = A([math.sin(fa), .25 * math.sin(fa * 1 + 2.0), .75 * math.sin(fa + 1.1)]) * am
                quiere = Rd @ va + .75 * tira + sopla
                R = S.gira_a(Rd @ va, quiere) @ Rd
                m = np.eye(4)
                m[:3, :3], m[:3, 3] = R, p - R @ J[k]
                r[f"{n}{k + 1}"] = m
                p = R @ J[k + 1] + m[:3, 3]
        return r
    return f


# la espina, en trece puntos del cuello a la cola: (a un lado, atrás, arriba). Serpentea a los lados además de subir y bajar, que desde arriba es lo que se ve
QUIETO = A([(0, -1.02, 1.00), (0, -.62, 1.30), (.02, -.16, 1.22), (.08, .12, .84), (.10, .10, .36), (-.02, .04, -.10), (-.24, .30, -.44), (-.34, .84, -.50), (-.14, 1.38, -.28), (.20, 1.86, -.08), (.32, 2.42, -.24), (.06, 2.95, -.28), (-.20, 3.5, .05)])
ENCOGE = A([(0, -.42, 1.35), (0, .02, 1.62), (.06, .42, 1.38), (.18, .34, .94), (.14, -.12, .66), (-.12, -.36, .24), (-.34, -.06, -.20), (-.32, .46, -.34), (.02, .88, -.08), (.30, 1.16, .34), (.24, 1.52, .68), (-.08, 1.98, .86), (-.24, 2.5, .80)])
SALTA = A([(0, -1.85, .42), (0, -1.36, .74), (-.04, -.80, .92), (-.12, -.22, .84), (-.10, .28, .50), (.06, .70, .08), (.24, 1.18, -.26), (.24, 1.72, -.36), (.02, 2.24, -.18), (-.22, 2.74, .08), (-.24, 3.24, .20), (0, 3.74, .10), (.20, 4.3, 0)])
_g = np.linspace(0, 1, 13)
COLUMNA = np.stack([.42 * np.sin(_g * 13) * np.clip(_g * 4, 0, 1), -.20 + .42 * np.cos(_g * 13 + math.pi) * np.clip(_g * 4, 0, 1) - .25 * (1 - _g) ** 3, 1.25 - 3.0 * _g + .35 * np.sin(np.clip(_g * 5, 0, math.pi))], 1)      # sube enroscado, como un remolino de agua
_k = np.linspace(0, 1, 13)
RECOGIDAS = {"di": (28, -35, 40), "dd": (18, -22, 30), "ti": (40, -20, 45), "td": (30, -12, 35)}


def respira(pts, f, cuanto=1.0):
    a = 2 * math.pi * f
    o = np.stack([(.17 * np.sin(a - _k * 7) + .05 * np.sin(2 * a - _k * 9)) * _k ** .8 * 1.25, .03 * np.sin(a - _k * 5), .085 * np.sin(a - _k * 6.5) * (.35 + _k)], 1)
    return pts + o * cuanto


def _patas(f, cuanto=1.0):
    a = 2 * math.pi * f
    return {k: tuple(g + cuanto * d * math.sin(a + fa - i * .7) for i, (g, d) in enumerate(zip(RECOGIDAS[k], (10, 9, 18)))) for k, fa in (("di", 0), ("dd", 2.4), ("ti", 1.3), ("td", 3.9))}


def quieto(f, t):
    a = 2 * math.pi * f
    return poner(respira(QUIETO, f), (10 + 4 * math.sin(a - .6), 11 * math.sin(a) + 3 * math.sin(2 * a + .6), 4 * math.sin(a + 1)), 4 + 4 * math.sin(a * 2), _patas(f))


def caminar(f, t):
    a = 2 * math.pi * f
    s = np.linspace(0, LARGO + .4, 22)
    fa = 2 * math.pi * s / 4.3 - a
    am = .08 + .25 * np.clip(s / 2.2, 0, 1)
    pts = np.stack([.33 * np.sin(fa * 1.0 + 1.25) * np.clip(s / 1.8, 0, 1) ** 1.3, -1.95 + s * .84, .30 - .02 * s + am * np.sin(fa) + .22 * np.exp(-s / .5)], 1)
    return poner(pts, (4 + 5 * math.sin(a + .5), 5 * math.sin(a), 5 * math.sin(a + 1.5)), 5 + 3 * math.sin(a),
                 {k: tuple(g + d * math.sin(a + fa_ - i * .8) for i, (g, d) in enumerate(zip((48, -18, 50), (24, 20, 24)))) for k, fa_ in (("di", 0), ("dd", 3.14), ("ti", 1.2), ("td", 4.3))})


def _ataque(claves, dura):
    """claves = [(segundos, espina, (cabeceo), boca, luz)]. La cabeza va primero: el resto del cuerpo le sigue, cada punto un poco después, como un látigo."""
    def f(q, t):
        pts = np.stack([S.pasa(max(t - .0085 * j, 0), *((c[0], c[1][j]) for c in claves)) for j in range(13)])
        d = {k: tuple(S.pasa(t, *((c[0], A(RECOGIDAS[k]) + (A([-55, 45, -40]) if c[3] > 25 and k[0] == "d" else 0)) for c in claves))) for k in RECOGIDAS}
        return poner(pts, (float(S.pasa(t, *((c[0], c[2]) for c in claves))), 0, 0), float(S.pasa(t, *((c[0], c[3]) for c in claves))), d, float(S.pasa(t, *((c[0], c[4]) for c in claves))))
    return dura, vivo(f, dura, False)


_q0 = (respira(QUIETO, 0), 7.6, 4)
_K2 = SALTA * .8 + ENCOGE * .2
ATACA1 = _ataque([(0, *_q0, 0), (.20, ENCOGE, 24, 6, .6), (.30, SALTA, -4, 34, 1), (.42, SALTA + [0, -.12, 0], 2, 30, .8), (.62, SALTA, 6, 12, .2), (1.0, *_q0, 0)], 1.0)
ATACA2 = _ataque([(0, _K2, 12, 8, .4), (.0667, SALTA + [0, -.10, .08], -4, 34, 1), (.20, SALTA + [0, -.16, .04], 0, 30, .7), (.40, _K2, 8, 8, .3), (.8, *_q0, 0)], .8)
ATACA3 = _ataque([(0, _K2, 12, 8, .4), (.0667, SALTA + [0, -.18, -.08], 2, 36, 1), (.25, SALTA + [0, -.10, -.06], 4, 26, .6), (.50, SALTA, 6, 10, .2), (1.0, *_q0, 0)], 1.0)


def morir(f, t):
    pts = S.pasa(t, (0, respira(QUIETO, 0)), (.40, ENCOGE), (1.05, COLUMNA), (1.8, COLUMNA * [.45, .45, .80] + [0, 0, .20]))
    g = max(t - .45, 0) * 2.4                      # y gira sobre sí
    c, s = math.cos(g), math.sin(g)
    pts = np.stack([pts[:, 0] * c - pts[:, 1] * s * _k ** .5, pts[:, 1] * (1 - _k ** .5) + (pts[:, 0] * s + pts[:, 1] * c) * _k ** .5, pts[:, 2]], 1)
    return poner(pts, (float(S.pasa(t, (0, 7.6), (.40, -30), (1.0, -8), (1.8, -40))), 0, 10 * math.sin(t * 4) * min(t, 1)), float(S.pasa(t, (0, 4), (.3, 30), (1.0, 14))), None,
                 float(S.pasa(t, (0, 0), (.4, .6), (1.4, 1))), float(S.pasa(t, (.35, 0), (1.72, 1.0))))


def _planchas(V, F, tope=.42):
    """A qué plancha va cada triángulo, y para dónde mira ésa: se crece desde el más grande mientras los vecinos miren casi para el mismo lado."""
    import heapq
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    ar = np.linalg.norm(n, axis=1)
    n = n / np.maximum(ar, 1e-15)[:, None]
    lados = {}
    for i, t in enumerate(F.tolist()):
        for a in range(3):
            lados.setdefault((min(t[a], t[a - 1]), max(t[a], t[a - 1])), []).append(i)
    vec = [[] for _ in F]
    for v in lados.values():
        for x in v:
            vec[x] += [y for y in v if y != x]
    cual, dirs = np.full(len(F), -1), []
    for s in np.argsort(-ar, kind="stable"):
        if cual[s] >= 0:
            continue
        k, suma, cola = len(dirs), n[s] * 0, [(0.0, int(s))]
        while cola:
            c, x = heapq.heappop(cola)
            d = suma / max(np.linalg.norm(suma), 1e-15)
            if cual[x] >= 0 or suma.any() and n[x] @ d < tope + .12:
                continue
            cual[x] = k
            suma = suma + n[x] * ar[x]
            for y in vec[x]:
                if cual[y] < 0:
                    heapq.heappush(cola, (float(1 - n[y] @ d), int(y)))
        dirs.append(suma / max(np.linalg.norm(suma), 1e-15))
    for vuelta in range(6):                       # las migas, a la vecina que mejor le quede
        son = np.bincount(cual, minlength=len(dirs))
        for x in np.nonzero(son[cual] < 7)[0]:
            c = [cual[y] for y in vec[x] if cual[y] != cual[x] and son[cual[y]] >= son[cual[x]] and n[x] @ dirs[cual[y]] > .12]
            if c:
                cual[x] = max(c, key=lambda q: n[x] @ dirs[q])
    return cual, np.array(dirs)


def _abrir(partes, cuadro):
    """El lugar de cada parte en el mapa. Las llamas y los rulos no se pueden desplegar sin estirarlos: se los retrata de a planchas casi chatas, todas a la misma escala."""
    import bpy
    V, F, U, P, n = [], [], [], [], 0
    for i, p in enumerate(partes):
        q, dirs = _planchas(p.V, p.T)
        D = dirs[q]
        X = unidad(np.cross(np.where(np.abs(D[:, 2:]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]), D))
        Y = np.cross(D, X)
        e = p.V[p.T]
        U.append(np.stack([(e * X[:, None]).sum(2), (e * Y[:, None]).sum(2)], 2) * p.nitido + q[:, None, None] * [[[3.0, 0]]] + [0, 3.0 * i])
        V.append(p.V)
        F.append(p.T + n)
        P.append(np.full(len(q), i))
        n += len(p.V)
        print(f"  {p.nombre}: {len(np.unique(q))} planchas", flush=True)
    V, F, U, P = (np.concatenate(q) for q in (V, F, U, P))
    me = bpy.data.meshes.new("mapa")
    me.from_pydata(V.tolist(), [], F.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(np.float32).ravel())
    ob = bpy.data.objects.new("mapa", me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True, margin_method="FRACTION", margin=.0035, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(F) * 6)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    uv = uv - np.floor(uv.reshape(-1, 2).min(0))
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    print(f"  mapa: ocupan el {50 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum():.0f} % de su cuadro, de {uv.min():.3f} a {uv.max():.3f}", flush=True)
    uv = (uv * cuadro[2] + [cuadro[0], cuadro[1]]) / 1024
    for i, p in enumerate(partes):
        p.UV = uv[P == i].copy()
    bpy.data.objects.remove(ob)


S._abrir = _abrir


def _en_orden(mp, hueso):
    return mp[0], hueso, mp[1]


def armar():
    P = S.Parte
    otras = lambda g: [(de_pata("ti"), np.eye(3), A([0, PATA_TRA - PATA_DEL, 0])), (de_pata("dd"), np.diag([-1.0, 1, 1]), A([0, 0, 0])), (de_pata("td"), np.diag([-1.0, 1, 1]), A([0, PATA_TRA - PATA_DEL, 0]))]

    def correr(a):
        V, T = a.malla()
        return V + [0, PATA_DEL, 0], T

    def en_su_lugar(f):                           # la pata se pinta donde se la modeló
        def g(P_, N, cav, ao, d):
            r = f(P_ - [0, PATA_DEL, 0], N, cav, ao, d)
            if "alto" in r:
                h = r["alto"]
                r["alto"] = lambda Q: h(Q - [0, PATA_DEL, 0])
            return r
        return g
    cara = lambda V: .35 + .65 * paso_suave(-.10, -.35, V[:, 1] / E)
    partes = [
        P("craneo", *_en_orden(torcida(craneo(), pinta_cabeza), "cabeza"), 4100, espejo="cabeza", mitad=True, nitido=1.55, reparte=1.45, cuida=cara, calma=8),
        P("llamas", *_en_orden(torcida(llamas(), pinta_cabeza), "cabeza"), 1150, espejo="cabeza", nitido=1.25, calma=5, cera=(.22, 0, 0)),
        P("quijada", *_en_orden(torcida(quijada(), pinta_quijada), "mandibula"), 1000, espejo="mandibula", mitad=True, nitido=1.25, cortes=5, calma=8),
        P("lengua", *_en_orden(torcida(lengua(), pinta_lengua), "mandibula"), 420, cortes=2, niveles=2, cera=(.4, 0, 0)),
        P("dientes_arriba", torcida(dientes(True), pinta_marfil)[0], "cabeza", pinta_marfil, 900, cortes=2, niveles=2, nitido=.8, cera=(.25, 0, 0)),
        P("dientes_abajo", torcida(dientes(False), pinta_marfil)[0], "mandibula", pinta_marfil, 620, cortes=2, niveles=2, nitido=.8, cera=(.25, 0, 0)),
        P("cuerno", cuerno(), "cabeza", pinta_cuerno, 950, espejo="cabeza", cortes=4, reparte=1.15),
        P("oreja", oreja(), "cabeza", pinta_oreja, 260, espejo="cabeza", cortes=2, niveles=2, cera=(.16, .1, 0)),
        P("ojo", ojo(), "cabeza", pinta_ojo, 200, espejo="cabeza", nitido=2.6, cortes=2, cera=(0, 0, .35)),
        P("pata", correr(pata()), de_pata("di"), en_su_lugar(pinta_pata), 1300, copias=otras(0), cortes=5, nitido=1.05),
        P("unas", correr(unas()), de_pata("di"), en_su_lugar(pinta_unas), 300, copias=otras(0), cortes=2, nitido=.8, niveles=2),
    ]
    for p in partes:                              # el granito de la arcilla no se tiene que ver
        p.HN = unidad(np.stack([S._calmar(p.HT, p.HN[:, j], 3) for j in range(3)], 1))
        if p.nombre in ("craneo", "quijada"):
            p.HN = S._canto(p.HV, p.HN)
    R = 1.0 * math.pi * .2
    laminas = [
        S.Lamina("cuerpo_adelante", (0, 664, 1024, 178), lambda k: [m for q, m in cuerpo(k) if q == 0], lambda u, v: escamas(u * LARGO / 2, v), (LARGO / 2, R)),
        S.Lamina("cuerpo_atras", (0, 846, 1024, 178), lambda k: [m for q, m in cuerpo(k) if q == 1], lambda u, v: escamas(LARGO / 2 + u * LARGO / 2, v), (LARGO / 2, R * .7)),
        S.Lamina("crin", (668, 0, 356, 436), lambda k: melena(k) + cola(k), crin_, (.8, .8)),
        S.Lamina("aleta", (668, 442, 356, 176), aletas, ALETA, (.5, .3)),
        S.Lamina("bigote", (668, 624, 356, 34), bigotes, dibujo_bigote, (1.9, .1)),
    ]
    return partes, laminas


if __name__ == "__main__":
    partes, laminas = armar()
    S.sacar("jing_nung", partes, laminas, HUESOS, {"quieto-loop": (4, vivo(quieto, 4, True)), "caminar-loop": (1.2, vivo(caminar, 1.2, True, .8, 1)), "atacar_1": ATACA1, "atacar_2": ATACA2, "atacar_3": ATACA3,
                                                      "morir": (1.8, vivo(morir, 1.8, False))},
            paso=3.0, cuadro=(0, 0, 660), material={"luz_propia": "Color(1, 0.55, 0.16, 1)", "debajo": "Color(0.9, 0.42, 0.18, 1)", "sube": "0.35", "brillo": "2.6"})
    f = S.SALIDA / "jing_nung.tres"               # con su propio material: escamas, oro y pelo piden otra luz que la carne de los otros dos
    f.write_text(f.read_text().replace("sabios_tropa.gdshader", "jing_nung_tropa.gdshader")
                 # dónde está cada nudo del lomo en la pose de modelado, en los ejes de Godot: por ahí le van las nubes (jing_nung3d.gd)
                 + "metadata/lomo = PackedVector3Array(" + ", ".join(f"{x:.3f}, {z:.3f}, {-y:.3f}" for x, y, z in espina(respira(QUIETO, 0))[0]) + ")\n")
