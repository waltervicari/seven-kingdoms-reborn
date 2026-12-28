"""El mercante: un barco redondo de carga, a la romana. El dibujo es VESSEL.SPR y la lámina, ENCYC/UNIT/VESSEL.ICN.

Lo que lo hace reconocible, del dibujo: casco claro y bajo con el borde oscuro, una vela mayor enorme de franjas acostadas, crudas y del color del reino, otra chica de
franjas paradas en un palo volcado sobre la proa, los fardos en el medio y la casilla de madera clara atrás. De la lámina: el cuello de cisne enroscado en la popa, la
casilla con arcos y baranda, el triángulo de tela arriba de la verga y las galerías de los costados, de donde salen los dos remos de timón.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import taller_unidad as T

T.familia("velas")
import barco_piezas as B  # noqa: E402
import malla  # noqa: E402
from formas import volumen  # noqa: E402
from malla import ARRIBA, V, pieza, por, uvr  # noqa: E402

# ---------- medidas
C = B.Casco(proa=(-.62, -.90), popa=(.56, .78), manga=[.012, .185, .275, .312, .322, .318, .300, .235, .030], borda=[.44, .315, .245, .210, .200, .210, .245, .305, .400],
            quilla=[-.08, -.17, -.20, -.21, -.21, -.21, -.20, -.17, -.08], fino=[.95, .60, .46, .40, .38, .40, .46, .58, .9], mete=.10, parte=.47)
PISO = .115
PALO, ALTO = V((0, .085, 0)), 1.50
VERGA, BAJO = 1.24, .40
ARTE_A, ARTE_B = V((0, -.56, .13)), V((0, -1.00, .98))          # el palo de proa, volcado para adelante
CASA = (.235, .575, .190, .270)                                   # la casilla: y de adelante, y de atrás, medio ancho y alto

CLARA, REGALA, CUBIERTA, CASILLA = (1.48, 1.24, .95), (.46, .31, .22), (1.32, 1.18, .97), (1.62, 1.42, 1.12)

yq = C.punto(C.parte, 0).y
HUESOS = {"casco": ((0, 0, .05), None), "proa": ((0, yq, 0), "casco"), "popa": ((0, yq, 0), "casco"),
          "palo": ((0, PALO.y, .12), "popa"), "mayor": ((0, PALO.y, VERGA), "palo"), "mayor_p": ((0, PALO.y - .1, .9), "mayor"),
          "arte": (tuple(ARTE_A), "proa"), "chica": ((0, -.93, .84), "arte"), "chica_p": ((0, -.95, .7), "chica"),
          "timon_b": ((.355, .47, .30), "popa"), "timon_e": ((-.355, .47, .30), "popa"), "flama": ((0, PALO.y, ALTO - .03), "palo")}


def casco(m):
    B.forro(m, C, 5, 11, lambda f, u: por(CLARA, (.92, 1.0, .88, 1.05, .82)[f % 5]), viva=.46, lejos=1)
    B.cinton(m, C, .90, 9, .018, .026, REGALA)
    B.borda(m, C, lambda u: PISO, 10, CLARA, REGALA, .02, .98)
    B.cubierta(m, C, lambda u: PISO, .03, .97, 8, CUBIERTA)
    B.quiebre(m, C, lambda u: PISO)
    with m.en("proa"):                                 # la roda, que sube y termina en un taco
        p = [C.punto(0, v) + V((0, -.012, 0)) for v in ((0, .35, .7, 1.0) if not malla.BAJO else (.3, 1.0))] + [V((0, -.955, .535))]
        for a, b in zip(p, p[1:]):
            m.viga(a, b, .042, .046, arriba=(0, -1, .3), tono=REGALA, bisel=.2, caps=b is p[-1])
    with m.en("popa"):                                 # el cuello de cisne: sube del codaste y se enrosca hacia la popa
        eje = [((0, .60, -.02), .024, .034, .034), ((0, .735, .24), .032, .042, .042), ((0, .795, .44), .038, .048, .048), ((0, .798, .60), .040, .049, .049), ((0, .772, .76), .040, .048, .048), ((0, .800, .895), .039, .046, .046),
               ((0, .895, .940), .037, .043, .043), ((0, .975, .880), .034, .038, .038), ((0, .975, .780), .030, .033, .033), ((0, .900, .745), .024, .026, .026), ((0, .876, .800), .016, .016, .016), ((0, .902, .826), .008, .008, .008)]
        volumen(m, eje, 16 if not malla.BAJO else 14, 7, "viga", lambda p, n, u, a: por(REGALA, 1.12 if n.y < 0 else .92), arriba=(0, 1, .2))


@pieza
def casilla(m):
    y0, y1, w, h = CASA
    z0, z1 = PISO, PISO + h
    with m.en("popa"):
        esq = [V((w, y0, 0)), V((-w, y0, 0)), V((-w, y1, 0)), V((w, y1, 0))]
        for k in range(4):
            a, b = esq[k], esq[(k + 1) % 4]
            n = V(((a + b).x, (a + b).y - (y0 + y1), 0)).normalized()
            l = (b - a).length
            v = m.r.randrange(3) * 22 / malla.PX
            m.cara([a + ARRIBA * z0, b + ARRIBA * z0, b + ARRIBA * z1, a + ARRIBA * z1], [uvr("tabla", .5 + e, .01 + v + d * h) for e, d in ((0, 1), (l, 1), (l, 0), (0, 0))], n, por(CASILLA, (.95, .88, .9, .88)[k]))
            m.viga(a + ARRIBA * z0, a + ARRIBA * (z1 + .075), .024, .024, tono=por(CASILLA, .85), bisel=0, caps=not malla.BAJO)
            d = (b - a).normalized()
            for i in range({0: 2, 1: 2, 2: 1, 3: 2}[k]):          # los arcos, oscuros, con su marco
                c = a + d * l * ((i + .5) / (1 if k == 2 else 2)) + ARRIBA * (z0 + .012) + n * .004
                r, al = .046, .135
                arco = [c - d * r, c + d * r, c + d * r + ARRIBA * al] + [c + ARRIBA * al + (d * math.cos(g) + ARRIBA * math.sin(g)) * r for g in ((.8, 1.57, 2.34) if not malla.BAJO else (1.57,))] + [c - d * r + ARRIBA * al]
                m.cara(arco, [uvr("hueco", .1, .05)] * len(arco), n)
                if not malla.BAJO:
                    for p, q in zip(arco[1:], arco[2:]):
                        m.viga(p + n * .004, q + n * .004, .012, .012, arriba=n, tono=por(REGALA, 1.2), bisel=0, caps=False, oculta=-n)
        # el techo, que es otra cubierta, con su alero y su baranda
        a = .022
        m.cara([V((sx * (w + a), y, z1 + .006)) for sx, y in ((1, y0 - a), (-1, y0 - a), (-1, y1 + a), (1, y1 + a))],
               [uvr("forro", .3 + y - y0, .002 + (sx + 1) * .13) for sx, y in ((1, y0), (-1, y0), (-1, y1), (1, y1))], ARRIBA, por(CUBIERTA, 1.02))
        e = [V((w + a, y0 - a, z1)), V((-w - a, y0 - a, z1)), V((-w - a, y1 + a, z1)), V((w + a, y1 + a, z1))]
        for p, q in zip(e, e[1:] + e[:1]):
            m.viga(p, q, .020, .022, tono=por(REGALA, 1.1), bisel=0, caps=False)
        B.baranda(m, [p * 1 for p in [V((w, y0, z1 + .01)), V((-w, y0, z1 + .01)), V((-w, y1, z1 + .01)), V((w, y1, z1 + .01))]], .070, .085, por(CASILLA, .85), cerrada=True)
        B.escala(m, V((.10, y0 - .075, PISO)), V((.10, y0 - .02, z1)), .062, 5)


@pieza
def galerias(m):
    """Las dos cajas de los costados de popa, y los remos de timón que pasan por ellas."""
    for s, l in ((1, "b"), (-1, "e")):
        with m.en("popa"):
            y0, y1 = .34, .62
            q = [C.punto(C.u_de(y0), .96, s), C.punto(C.u_de(y1), .96, s)]
            x = s * .395
            for dz in (.0, .075):
                a, b = V((x, y0, .275 + dz)), V((x, y1, .305 + dz))
                m.viga(a, b, .020, .022, tono=REGALA, bisel=0)
                if not malla.BAJO or not dz:
                    m.viga(q[0] + ARRIBA * dz * .6, a, .020, .020, tono=REGALA, bisel=0, caps=False)
                    m.viga(q[1] + ARRIBA * dz * .6, b, .020, .020, tono=REGALA, bisel=0, caps=False)
            for k in (0, .5, 1) if not malla.BAJO else ():
                p = V((x, y0 + (y1 - y0) * k, .275 + .03 * k))
                m.viga(p, p + ARRIBA * .075, .016, .016, tono=REGALA, bisel=0, caps=False)
        with m.en(f"timon_{l}"):
            a, b = V((s * .30, .36, .60)), V((s * .425, .80, -.20))
            c = a.lerp(b, .62)
            m.tubo(a, c, .013, .016, n=6, tono=por(CLARA, .9), caps=(True, False))
            f = (b - a).normalized()
            n = V((s, 0, 0)) - f * f.x * s
            d = f.cross(n.normalized())
            for g in (1, -1):
                m.cara([c - d * .016 + n * g * .008, c + d * .016 + n * g * .008, c.lerp(b, .35) + d * .062 + n * g * .006, b + d * .058 + n * g * .004, b - d * .045 + n * g * .004, c.lerp(b, .35) - d * .050 + n * g * .006],
                       [uvr("tabla", .2 + u, .02 + v) for u, v in ((0, .03), (0, .06), (.1, .10), (.3, .10), (.3, 0), (.1, 0))], n * g, por(CLARA, .82))


@pieza
def carga(m):
    """Los fardos entre el palo y la proa, los rollos y las ánforas."""
    G = (1.02, 1.0, .90)
    fardos = [(.125, -.085, .22, .20, .15, 4), (-.125, -.10, .23, .20, .16, -5), (.115, -.315, .22, .19, .15, -4), (-.115, -.33, .21, .18, .14, 6), (0, -.50, .16, .21, .13, 90)]
    for i, (x, y, l, w, h, g) in enumerate(fardos):
        with m.en(C.de(y)):
            B.fardo(m, V((x, y, PISO)), l, w, h, math.radians(g), tono=por(G, (1.0, .84, .92, 1.06, .88)[i]))
    with m.en("proa"):
        B.fardo(m, V((.01, -.20, PISO + .135)), .24, .19, .13, math.radians(80), tono=por(G, 1.08))
    with m.en("popa"):
        B.tonel(m, V((.215, .165, PISO)), .040, .098)
        B.tonel(m, V((-.225, .150, PISO)), .038, .092, tono=.85)
        if not malla.BAJO:
            B.rollo_de_soga(m, V((-.13, .185, PISO)))
    for x, y, z in ((.215, -.455, .0), (-.205, -.465, .0), (.235, -.20, .02)) if not malla.BAJO else ():      # ánforas
        with m.en("proa"):
            m.torno(V((x, y, PISO + z)), [(.012, 0), (.030, .035), (.034, .070), (.014, .098), (.013, .118), (.019, .124)], 6, "ladrillo", (1.5, 1.25, 1.0))


def aparejo(m):
    with m.en("palo"):
        B.palo(m, PALO + ARRIBA * (PISO - .02), PALO + ARRIBA * ALTO, .034, .014, zunchos=(.20, .34, .50))
        for s in (-1, 1):
            B.obenques(m, PALO + V((s * .01, .02, VERGA + .10)), [C.fuera(C.u_de(PALO.y + d), 1.0, s, .02) for d in (.03, .12, .21)], 6, 2)
        B.soga(m, [PALO + V((0, .01, ALTO - .06)), V((0, .79, .55))], .0055, .65, lejos=True)
    with m.en("proa"):
        B.soga(m, [PALO + V((0, -.02, VERGA + .06)), V((0, -.95, .52))], .0055, .65, lejos=True)
    with m.en("mayor"):
        y, w = PALO.y - .045, .56
        B.verga(m, (w, y, VERGA), (-w, y, VERGA), .021, puntas=.5, zunchos=(.5, .3, .7))
        B.envergues(m, (.51, y, VERGA), (-.51, y, VERGA), .021, 7)
        # el triángulo de tela, de la verga al tope
        a, b, c = V((.50, y + .012, VERGA + .025)), V((-.50, y + .012, VERGA + .025)), V((0, PALO.y - .020, ALTO - .03))
        for lado in (1, -1):
            for p, q in ((a, c), (c, b)):
                k = (a + b) / 2
                g = (p + q + k) / 3 + V((0, -.035, 0))
                n = V((0, -lado, .15 * lado))
                uv = lambda w_: uvr("manto", .2 + w_.x + .5, .05 + (ALTO - w_.z))
                for r0, r1 in ((p, q), (q, k), (k, p)):
                    m.cara([r0, r1, g], [uv(r0), uv(r1), uv(g)], n, (1.25, 1.25, 1.25) if lado > 0 else (.95, .95, .95))
    baja = B.vela(m, "v_listas", [(.51, y - .014, VERGA - .012), (-.51, y - .014, VERGA - .012), (-.545, y - .03, BAJO), (.545, y - .03, BAJO)], .26, 9, 7, "mayor", lejos=(5, 4), tono=1.12, alunada=.07)
    with m.en("mayor"):
        for s, e in ((0, 1), (1, -1)):
            B.soga(m, [baja(s, 1), C.punto(C.u_de(.30), 1, e)], .0050, .9, lejos=True)
            B.soga(m, [V((e * .54, y, VERGA)), PALO + ARRIBA * (ALTO - .05)], .0042, .9)
            B.soga(m, [V((e * .54, y, VERGA)), V((e * .20, .60, PISO + .30))], .0040, .9, cae=.03)
    with m.en("arte"):
        B.palo(m, ARTE_A, ARTE_B, .026, .012, zunchos=(.25, .55), n=7)
    with m.en("chica"):
        y, z = -.965, .845
        B.verga(m, (.30, y, z), (-.30, y, z), .014)
        B.envergues(m, (.27, y, z), (-.27, y, z), .014, 5)
    baja = B.vela(m, "v_rayas", [(.27, y - .010, z - .010), (-.27, y - .010, z - .010), (-.285, y - .015, .44), (.285, y - .015, .44)], .13, 6, 4, "chica", lejos=(4, 3), tono=1.12)
    with m.en("chica"):
        for s, e in ((0, 1), (1, -1)):
            B.soga(m, [baja(s, 1), C.punto(.10, 1, e)], .0042, .9, lejos=True)
    B.gallardete(m, PALO + V((0, .012, ALTO - .03)), .34, .070, "flama", 5, tono=1.1)


armar = B.armar_con(casco, casilla, galerias, carga, aparejo)


# ---------- cómo se mueve
def timones(f, g):
    return {"timon_b": (0, 0, g * B.onda(f)), "timon_e": (0, 0, g * B.onda(f))}


def caminar(f, t):
    return B.mecido(f, 2.2, 3.6, .014) | B.viento(f, 1.0, 1.0, ["mayor", "chica"], panza=.16) | {"flama": B.flamea(f)} | timones(f, 7)


def quieto(f, t):
    return B.mecido(f, 1.0, 2.4, .010) | B.viento(f, .25, .8, ["mayor", "chica"], panza=.16) | {"flama": B.flamea(f)} | timones(f, 2)


def morir(f, t):
    r = B.hundido(t, C, 1.2, (42, 40), (1.55, 1.50), 20)
    q = t / 1.2
    cae = T.pasa(q, (0, 0), (.12, 0), (.80, 1), (1, 1.05))
    return r | {"palo": (-50 * cae, -46 * cae, 0), "arte": (24 * cae, 20 * cae, 0), "mayor": (0, 14 * cae, 0), "mayor_p": ((0, 0, 0), (0, .20 * T.pasa(q, (0, 0), (.3, 1), (1, .7)), 0)),
                "timon_b": (0, 0, 30 * cae), "timon_e": (0, 0, -30 * cae)}


T.sacar("mercante", armar, HUESOS, {"quieto-loop": (5, quieto), "caminar-loop": (4, caminar), "morir": (1.2, morir)}, paso=5.0, sem=23, barro=.05, piso=False)
B.datos("mercante", C)
