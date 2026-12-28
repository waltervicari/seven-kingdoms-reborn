"""El puercoespín («Porcupine», el carro explosivo). El dibujo del mapa y la lámina: un trípode de tres ruedas macizas, una adelante y dos atrás; encima, un disco grueso de
madera; sobre él, un cono de troncos apoyados como una carpa, con dos vueltas de púas de hierro que miran para afuera; una corona de madera, y en lo más alto una púa enorme.
El bonete y los listones van del color del reino. Entre los troncos se ven los barriles de pólvora y la mecha. No lleva gente ni ataca: revienta, y esa es su muerte, como en
los dieciséis cuadros del original: el destello, la bola de fuego, el humo y los pedazos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import armas as A
from armas import ARRIBA, V, X, atado, clavo, cordon, llamarada, madero, malla, onda, pieza, pintada, por, pua, rodar, rueda, uvr

T = A.T

R = .158
RUEDAS = {"rueda_1": (0, -.460), "rueda_2": (-.435, .270), "rueda_3": (.435, .270)}
DISCO, RADIO = .430, .405                                       # la altura de arriba del disco y su radio
CUELLO, CIMA = .870, .985                                       # donde se juntan los troncos, y la corona
TRONCOS = 10
PASO = 2 * math.pi * R
rumbo = lambda i, n=TRONCOS: 2 * math.pi * (i + .5) / n
hacia = lambda g: V((math.cos(g), math.sin(g), 0))

HUESOS = {"chasis": ((0, 0, .20), None), "tripode": ((0, 0, .20), "chasis"), "disco_i": ((.18, 0, DISCO), "chasis"), "disco_d": ((-.18, 0, DISCO), "chasis"), "bonete": ((0, 0, .80), "chasis"), "corona": ((0, 0, CIMA), "chasis"),
          "polvora": ((0, 0, .52), "chasis"), **{f"tronco_{i}": (tuple(hacia(rumbo(i)) * .24 + ARRIBA * .64), "chasis") for i in range(TRONCOS)}, **{n: ((x, y, R), "raiz") for n, (x, y) in RUEDAS.items()},
          **{n: ((0, 0, .50), "raiz") for n in ("bola", "chispas")}}
A.ESCONDIDOS |= {"bola", "chispas"}
A.LUZ |= A.ESCONDIDOS


@pieza
def tripode(m):
    with m.en("tripode"):
        # las horquillas: dos brazos por rueda, del disco al eje, con el listón del reino encima
        for x, y in RUEDAS.values():
            afuera = V((x, y, 0)).normalized()
            for s in (-1, 1):
                e = V((x + s * .115, y, R))
                a = V((x * .35 + s * .060, y * .35, .355))
                madero(m, a, e - ARRIBA * .012 + afuera * .012, .040, .058, (1.02, .94, .85), segs=1 if malla.BAJO else 2)
                atado(m, a, e, .30, .036, 2, .012)
                if not malla.BAJO:
                    m.torno(e + X * s * .018, [(.032, 0), (.026, .016), (.001, .020)], 6, "hierro", 1.4, giro=(X * s).to_track_quat("Z", "Y").to_matrix())
            m.tubo((x - .128, y, R), (x + .128, y, R), .024, n=7, reg="madero", tono=.85)
            q = V((x, y, 0))
            pintada(m, q * .46 + ARRIBA * .372, q * 1.02 + ARRIBA * (R * 2 + .052), .085, .030, arriba=(0, 0, 1))
            for f in (.12, .90):
                clavo(m, (q * .46 + ARRIBA * .372).lerp(q * 1.02 + ARRIBA * (R * 2 + .052), f) + ARRIBA * .017, ARRIBA, .013)
        m.torno((0, 0, .250), [(.070, 0), (.085, .020), (.085, .110), (.130, .140)], 9, "madero", .8)
        for i in range(3):
            g = math.pi * (1 / 6 + 2 * i / 3)
            madero(m, hacia(g) * .05 + ARRIBA * .34, hacia(g) * .345 + ARRIBA * .355, .055, .050, .85)


@pieza
def disco(m):
    """La tapa redonda, en dos mitades: tablones por arriba y el canto de dientes de madera de la lámina."""
    k = 12 if malla.BAJO else 24
    for h, s in (("disco_i", 1), ("disco_d", -1)):
        with m.en(h):
            borde = [V((s * math.sin(math.pi * i / (k // 2)) * RADIO, -math.cos(math.pi * i / (k // 2)) * RADIO, 0)) for i in range(k // 2 + 1)]
            for z, d, t in ((DISCO, 1, 1.0), (DISCO - .062, -1, .6)):
                c = [V((0, 0, z)) + p for p in borde]
                m.cara(c, [uvr("tablon", 1.2 + p.y * .98, .285 + p.x * .64) for p in borde], ARRIBA * d, por((1.0, .84, .70), t))
            for p, q in zip(borde, borde[1:]):
                n = (p + q).normalized()
                t = por((1.0, .92, .84), m.r.uniform(.72, 1.22))
                sale, u = 1.0 if malla.BAJO else m.r.uniform(.99, 1.035), m.r.uniform(0, 1)
                a, b = p * sale + (q - p) * .04, q * sale - (q - p) * .04
                m.cara([a + ARRIBA * (DISCO + .004), b + ARRIBA * (DISCO + .004), b + ARRIBA * (DISCO - .064), a + ARRIBA * (DISCO - .064)],
                       [uvr("madero", u, .02), uvr("madero", u, .12), uvr("madero", u + .068, .12), uvr("madero", u + .068, .02)], n, t)
                if not malla.BAJO:
                    m.cara([a + ARRIBA * (DISCO + .004), b + ARRIBA * (DISCO + .004), b * .94 + ARRIBA * (DISCO + .004), a * .94 + ARRIBA * (DISCO + .004)],
                           [uvr("testa", .10, .10), uvr("testa", .18, .10), uvr("testa", .18, .13), uvr("testa", .10, .13)], ARRIBA, por(t, 1.1))
            # el aro pintado que ajusta los dientes
            pts = [p * 1.030 + ARRIBA * (DISCO - .030) for p in borde]
            for a, b in zip(pts, pts[1:]):
                n = (a + b - ARRIBA * 2 * a.z).normalized()
                m.cara([a - ARRIBA * .013, b - ARRIBA * .013, b + ARRIBA * .013, a + ARRIBA * .013], [uvr("pintado", 0, .04), uvr("pintado", .1, .04), uvr("pintado", .1, .07), uvr("pintado", 0, .07)], n, (1.1,) * 3, x=1.0)


@pieza
def carpa(m):
    """Los troncos apoyados en ronda, con sus púas; entre uno y otro, lo oscuro y los barriles."""
    for i in range(TRONCOS):
        g = rumbo(i)
        d, lado = hacia(g), hacia(g + math.pi / 2)
        with m.en(f"tronco_{i}"):
            a = d * .350 + lado * m.r.uniform(-.012, .012) + ARRIBA * (DISCO - .005)
            b = d * .098 + lado * m.r.uniform(-.010, .010) + ARRIBA * (CUELLO + m.r.uniform(-.015, .02))
            r = m.r.uniform(.048, .056)
            t = por((1.32, 1.10, .88), m.r.uniform(.85, 1.15))
            m.tubo(a, b, r * 1.08, r * .80, 8, reg="viga", tono=t, segs=2, combado=.006, caps=(False, True))
            eje = (b - a).normalized()
            fuera = (d - eje * d.dot(eje)).normalized()
            for f, largo, gr, alza in ((.20, .190, .036, .28), (.60, .160, .031, .42)):              # las dos vueltas de púas
                p = a.lerp(b, f) + fuera * r * .75
                pua(m, p, d + ARRIBA * alza + lado * m.r.uniform(-.10, .10), largo * m.r.uniform(.92, 1.08), gr, lados=6, tono=1.08, base=False)
            if i % 2:                                                                             # un listón pintado, uno sí y uno no
                q0, q1 = a.lerp(b, .30) + fuera * (r + .006), a.lerp(b, .94) + fuera * (r * .82 + .010)
                pintada(m, q0, q1, .058, .016, arriba=fuera, bisel=0)
            if not malla.BAJO:
                atado(m, a, b, .905, r * .86, 1, .013)
    with m.en("polvora"):
        m.torno((0, 0, DISCO), [(.262, 0), (.200, .170), (.085, .400)], 10, "hueco", 1.6)
        for i in range(0 if malla.BAJO else 5):                                                   # los barriles, que asoman
            g = 2 * math.pi * (i + .2) / 5
            m.torno(hacia(g) * .262 + ARRIBA * DISCO, [(.052, 0), (.064, .055), (.064, .095), (.052, .150), (.004, .152)], 8, "madero", por((1.0, .74, .56), m.r.uniform(.9, 1.2)))
            if not malla.BAJO:
                for z in (.110,):
                    m.torno(hacia(g) * .262 + ARRIBA * (DISCO + z), [(.061, 0), (.066, .008), (.060, .018)], 8, "hierro", 1.3)
        # la mecha: sale de atrás, da una vuelta por el disco y cuelga
        cordon(m, [(.03, .300, DISCO + .12), (.07, .365, DISCO + .030), (.02, .400, DISCO + .012), (-.05, .412, DISCO + .010), (-.075, .440, DISCO - .050), (-.060, .445, DISCO - .150)], .0085, tono=(1.05, .92, .72))


@pieza
def remate(m):
    with m.en("bonete"):                                                                          # la cúpula pintada, con sus dos púas de atrás
        n = 7 if malla.BAJO else 12
        perfil = [(.185, .800), (.178, .850), (.150, .910), (.108, .958)] if not malla.BAJO else [(.185, .800), (.165, .885), (.108, .958)]
        for i in range(n):
            g0, g1 = 2 * math.pi * i / n + .02, 2 * math.pi * (i + 1) / n - .02
            u, t = m.r.uniform(0, 1), m.r.uniform(.95, 1.22)
            l = 0.0
            for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
                L = math.hypot(r1 - r0, z1 - z0)
                nn = lambda g: (hacia(g) * (z1 - z0) + ARRIBA * (r0 - r1)).normalized()
                q = [hacia(g0) * r0 + ARRIBA * z0, hacia(g1) * r0 + ARRIBA * z0, hacia(g1) * r1 + ARRIBA * z1, hacia(g0) * r1 + ARRIBA * z1]
                m.cara(q, [uvr("pintado", u + l, .006), uvr("pintado", u + l, .136), uvr("pintado", u + l + L, .136), uvr("pintado", u + l + L, .006)], nn((g0 + g1) / 2), (t,) * 3, normales=[nn(g0), nn(g1), nn(g1), nn(g0)], x=1.0)
                l += L
        A._vuelta(m, V((0, 0, 0)), A.V((0, 0, 1)).to_track_quat("Z", "Y").to_matrix(), [(.190, .800), (.060, .802)], n, "hueco", (1, 1, 1), None)
        m.torno((0, 0, .806), [(.183, -.012), (.194, -.008), (.194, .010), (.182, .014)], 7 if malla.BAJO else 12, "hierro", 1.3)
        for s in (-1, 1):
            pua(m, (s * .100, .100, .885), (s * .22, .30, 1), .250, .030, lados=6, tono=1.1)
            pua(m, (s * .125, -.060, .890), (s * .55, -.25, 1), .150, .024, lados=6, tono=1.1)
    with m.en("corona"):
        A.anillo(m, (0, 0, CIMA), (0, 0, 1), .140, .070, .058, "madero", (1.15, 1.05, .92), lados=14)
        if not malla.BAJO:
            for i in range(7):
                g = 2 * math.pi * i / 7
                clavo(m, hacia(g) * .140 + ARRIBA * CIMA, hacia(g), .013, 1.7)
        A.tubo_de_hierro(m, (0, 0, CIMA - .030), (0, 0, CIMA + .385), [(0, .082), (.45, .046), (1, .002)] if malla.BAJO else [(0, .082), (.12, .078), (.45, .046), (.80, .016), (1, .002)], 10, tono=lambda f: 1.5 + .4 * f)


def armar(m):
    tripode(m)
    disco(m)
    carpa(m)
    remate(m)
    for n, (x, y) in RUEDAS.items():
        with m.en(n):
            rueda(m, (x, y, R), R, .165, 0, lados=8, panza=.84, maza=.34, mazas=(-1, 1) if x == 0 and not malla.BAJO else (-1,) if x < 0 else (1,))
    # lo que se ve cuando revienta, chico y escondido entre los barriles
    c = V((0, 0, .50))
    with m.en("bola"):
        for i in range(2 if malla.BAJO else 5):
            g = 2 * math.pi * i / (2 if malla.BAJO else 5)
            llamarada(m, c, hacia(g) * .9 + ARRIBA * (.55 + .5 * (i % 2)), .80, .66, 2, abre=.5)
    with m.en("chispas"):
        for i in range(3 if malla.BAJO else 6):
            g = 2.4 * i
            llamarada(m, c, hacia(g) + ARRIBA * (.25 + .16 * (i % 5)), 1.25, .16, 1)


# ---------- cómo se mueve ----------
def quieto(f, t):
    return {"chasis": (.15 * onda(f), .10 * onda(f, .3), 0), "corona": (0, .15 * onda(2 * f), 0)}


def caminar(f, t):
    return rodar(f, *RUEDAS) | {"chasis": ((.7 * onda(2 * f), .9 * onda(f, .15) + .4 * onda(3 * f), 0), (0, 0, .005 * onda(4 * f))), "corona": (.6 * onda(3 * f, .1), .7 * onda(2 * f, .3), 0), "bonete": (.4 * onda(3 * f), .4 * onda(2 * f, .2), 0)}


def vuela(t, desde, d, lejos, alto, piso, vueltas, dura=.95):
    """Un pedazo que sale disparado hacia d, da vueltas, cae y rebota apenas. piso = cuánto baja respecto de donde estaba."""
    q = max(0, (t - desde) / dura)
    if q <= 0:
        return (0, 0, 0), (0, 0, 0)
    if q < 1:
        z = piso * q * q + 4 * alto * q * (1 - q)
        h = 1 - (1 - q) ** 1.5
    else:
        k = min(1, (q - 1) / .25)
        z, h = piso + .05 * math.sin(math.pi * k), 1 + .06 * k
    g = min(1.0, q) + (.04 * min(1, (q - 1) / .25) if q > 1 else 0)
    return tuple(v * g for v in vueltas), (d[0] * lejos * h, d[1] * lejos * h, z)


def morir(f, t):
    """Tiembla un instante, revienta, y los pedazos caen en ronda. La bola de fuego y el humo los pone tiros3d.gd: transparentes de verdad."""
    B = .10
    r = {"chasis": ((0, 0, 0), (0, 0, 0))}
    if t < B:
        k = math.sin(t * 160) * t / B
        return {"chasis": ((2.5 * k, 2 * k, 0), (0, 0, .015 * t / B)), "chispas": ((0, 0, 0), (0, 0, 0), A.sale(t, .05, .9, .9))}
    for i in range(TRONCOS):
        d = hacia(rumbo(i))
        s = (-1) ** i
        r[f"tronco_{i}"] = vuela(t, B, d, .62 + .16 * (i * 7 % 5) / 2, .34 + .10 * (i * 3 % 4), -.60, (230 * d.y * s + 90 * d.y, -230 * d.x * s - 60 * d.x, 70 * s), .80 + .05 * (i % 4))
    r["disco_i"] = vuela(t, B, (.95, -.30), .55, .22, -.385, (190, 170, 30), .85)
    r["disco_d"] = vuela(t, B, (-.90, .42), .60, .30, -.385, (-170, 188, -40), .90)
    r["bonete"] = vuela(t, B, (.45, .85), .75, .62, -.72, (-160, 140, 60), 1.05)
    r["corona"] = vuela(t, B, (-.35, -.80), .85, .85, -.90, (262, 30, 80), 1.12)
    r["polvora"] = ((0, 0, 0), (0, 0, 0), A.NADA)
    r["tripode"] = ((8 * min(1, (t - B) / .3), -6 * min(1, (t - B) / .3), 0), (0, 0, -.10 * min(1, (t - B) / .25)))      # lo que queda parado
    for n, d, l, v in (("rueda_1", (.25, -1), .55, (-420, 86, 0)), ("rueda_2", (-1, .35), .50, (120, -84, 40)), ("rueda_3", (1, .45), .48, (-150, 82, -30))):
        r[n] = vuela(t, B, d, l, .20, -.075, v, .80)
    # el fuego: el destello, la bola que se abre y sube, y las chispas largas; todo se apaga antes de que caigan los pedazos
    r["chispas"] = ((0, 0, 60 * t), (0, 0, 0), A.sale(t, .05, .55, 1.25))
    r["bola"] = ((0, 0, 50 * t), (0, 0, .15 * (t - B)), A.sale(t, B - .02, .85, 1.15))
    return r


T.sacar("puercoespin", armar, HUESOS, {"quieto-loop": (3, quieto), "caminar-loop": (1, caminar), "morir": (1.8, morir)}, paso=PASO, sem=21, **A.SACAR)
