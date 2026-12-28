"""La carabela: un barco de guerra angosto con dos flotadores cargados. El dibujo es CARAVEL.SPR y la lámina, ENCYC/UNIT/CARAVEL.ICN.

Lo que lo hace reconocible, del dibujo: tres velas latinas de franjas al sesgo, la de adelante enorme y con su entena que cruza todo el barco hasta pasar la proa; la
cubierta de proa cerrada, de tablas claras a lo largo; el botalón, y a cada lado un casquito largo lleno de bultos blancos, colgado de dos vigas que cruzan el barco.
De la lámina: la borda con su hilera de troneras claras y oscuras, la jaula de maderos de la popa y la red de los flotadores. Tira por las dos bandas, por encima de
los flotadores. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import taller_unidad as T

T.familia("velas")
import barco_piezas as B  # noqa: E402
import malla  # noqa: E402
from barco_piezas import suave  # noqa: E402
from malla import ARRIBA, Matrix, V, pieza, por, uvr  # noqa: E402

# ---------- medidas
C = B.Casco(proa=(-.55, -.95), popa=(.70, .80), manga=[.012, .150, .228, .262, .272, .270, .258, .238, .215], borda=[.46, .400, .350, .325, .315, .320, .335, .360, .395],
            quilla=[-.10, -.19, -.22, -.23, -.23, -.23, -.22, -.19, -.15], fino=[.95, .62, .48, .42, .40, .40, .44, .54, .66], mete=.12, parte=.50)
PISO, PROEL = .185, .345                                          # la cubierta del medio, y la de proa, que es cerrada
CP = B.Castillo(C, .66, 1.0, lambda u: .575 + .06 * suave(.66, 1, u), .455, mete=.20, lanza=.28)
FLOTA_X = .515
F = {l: B.Casco(proa=(-.24, -.44), popa=(.52, .60), manga=[.010, .070, .094, .100, .100, .098, .092, .080], borda=[.25, .185, .160, .150, .150, .155, .165, .185],
                quilla=[-.03, -.10, -.12, -.12, -.12, -.12, -.11, -.08], fino=[.9, .55, .45, .42, .42, .44, .5, .6], grueso=.014, huesos=(f"flota_{l}",) * 2) for l in "be"}
VIGAS = (-.13, .37)                                               # dónde cruzan, en y
ALTO_VIGA = .385
CANONES = (.375, .485, .595)                                      # en u
V_CANON = .815
# cada vela: (su palo: pie y tope), la punta alta de la entena, la baja y el puño
VELAS = {"mayor": ((0, -.40, PISO), (.0, -.50, 1.42), (.200, .27, 1.66), (-.125, -1.27, .74), (.235, .17, .585), .20),
         "media": ((0, .235, PISO), (.0, .24, 1.36), (.155, .78, 1.55), (-.070, -.005, .83), (.180, .72, .72), .13),
         "mesana": ((0, .665, CP.piso), (.0, .69, 1.24), (.125, 1.18, 1.36), (-.055, .48, .80), (.130, 1.10, .74), .10)}

PARDA, REGALA, CUBIERTA, CLARA = (.98, .78, .54), (.68, .47, .33), (1.24, 1.08, .84), (1.30, 1.08, .78)

yq = C.punto(C.parte, 0).y
HUESOS = {"casco": ((0, 0, .05), None), "proa": ((0, yq, 0), "casco"), "popa": ((0, yq, 0), "casco"), "flota_b": ((FLOTA_X, .08, 0), "casco"), "flota_e": ((-FLOTA_X, .08, 0), "casco"),
          "bat_b": ((.25, 0, .27), "casco"), "bat_e": ((-.25, 0, .27), "casco"), "timon": ((0, .82, .1), "popa")}
for n, (pie, tope, *_) in VELAS.items():
    HUESOS |= {f"palo_{n}": (pie, "proa" if pie[1] < yq else "popa"), n: (tuple(V(tope) - V((0, 0, .06))), f"palo_{n}"), n + "_p": ((.08, tope[1], 1.0), n)}
HUESOS["flama"] = ((0, -.50, 1.40), "palo_mayor")


def casco(m):
    B.forro(m, C, 6, 11, lambda f, u: por(PARDA, (.92, 1.04, .86, 1.08, .94, 1.0)[f % 6]), viva=.44, lejos=1)
    B.cinton(m, C, .60, 9, .016, .026, REGALA)
    B.cinton(m, C, .97, 9, .018, .030, REGALA)
    B.borda(m, C, lambda u: PISO, 9, PARDA, por(REGALA, 1.15), .24, .68)
    B.cubierta(m, C, lambda u: PISO, .24, .68, 5, CUBIERTA)
    # la cubierta de proa: cerrada, casi a la altura de la borda, de tablas claras
    B.borda(m, C, lambda u: PROEL + .05 * suave(.12, 0, u), 6, PARDA, por(REGALA, 1.15), .0, .25)
    B.cubierta(m, C, lambda u: PROEL + .05 * suave(.12, 0, u), .012, .25, 5, CLARA)
    B.quiebre(m, C, lambda u: PISO)
    B.espejo_liso(m, C, 0, 1, por(PARDA, .9), 5)
    with m.en("proa"):
        y = C.adentro(.25, PROEL).y                       # el mamparo de esa cubierta, con su puerta
        a, b = C.adentro(.25, PROEL), C.adentro(.25, PISO)
        m.cara([V((a.x, y, PROEL)), V((-a.x, y, PROEL)), V((-b.x, y, PISO)), V((b.x, y, PISO))], [uvr("tabla", .4 + p, .02 + q) for p, q in ((0, 0), (0, .42), (.16, .42), (.16, 0))], (0, 1, 0), por(PARDA, 1.1))
        m.cara([V((s * .045, y + .004, z)) for s, z in ((-1, PISO), (1, PISO), (1, PISO + .115), (-1, PISO + .115))], [uvr("hueco", .1, .05)] * 4, (0, 1, 0))
        m.viga((a.x, y, PROEL + .008), (-a.x, y, PROEL + .008), .024, .024, tono=REGALA, bisel=0, caps=False)
        B.escala(m, V((-.13, y + .11, PISO)), V((-.13, y + .005, PROEL)), .06, 4)
        p = [C.punto(0, v) + V((0, -.012, 0)) for v in ((0, .35, .7, 1.0) if not malla.BAJO else (.3, 1.0))] + [V((0, -.985, .53))]
        for a, b in zip(p, p[1:]):
            m.viga(a, b, .036, .044, arriba=(0, -1, .3), tono=REGALA, bisel=.2, caps=b is p[-1])
        B.palo(m, V((0, -.70, .39)), V((0, -1.42, .62)), .026, .013, zunchos=(.10, .34, .8), n=7)
        for s in (-1, 1):
            B.ancla(m, C.fuera(.10, .92, s, .024), C.punto(.12, 1, s) - C.punto(.06, 1, s), .17)
        m.bloque((0, -.60, PROEL + .035), (.055, .055, .10), "viga", .008, tono=por(REGALA, 1.3))        # la bita
        B.rollo_de_soga(m, V((.10, -.56, PROEL + .008)))
    with m.en("timon"):
        q = [V((0, .725, -.18)), V((0, .87, -.17)), V((0, .865, .05)), V((0, .845, .20)), V((0, .80, .21))]
        for s in (-1, 1):
            m.cara([w + V((s * .016, 0, 0)) for w in q], [uvr("tabla", .3 + w.z, .02 + (w.y - .72)) for w in q], (s, 0, 0), por(PARDA, .86))
        for w0, w1 in zip(q[1:], q[2:]):
            m.cara([w0 + V((.016, 0, 0)), w1 + V((.016, 0, 0)), w1 - V((.016, 0, 0)), w0 - V((.016, 0, 0))], [uvr("viga", .1, .02), uvr("viga", .3, .02), uvr("viga", .3, .05), uvr("viga", .1, .05)], (0, 1, .1), por(PARDA, 1.05))


@pieza
def popa(m):
    B.castillo(m, CP, 3, 4, PARDA, CUBIERTA, por(REGALA, 1.15), frente=PISO)
    with m.en("popa"):
        a, b = CP.punto(1, CP.alto(1), 1), CP.punto(1, CP.alto(1), -1)
        for k in range(3 if not malla.BAJO else 1):          # el remate del espejo, de tablas
            n = 3 if not malla.BAJO else 1
            z0, z1 = .395 + (.24 / n) * k, .395 + (.24 / n) * (k + 1)
            p, q, r, s = CP.punto(1, z0, 1), CP.punto(1, z0, -1), CP.punto(1, z1, -1), CP.punto(1, z1, 1)
            f = m.r.randrange(B.TRACAS) * B.TR
            m.cara([p, q, r, s], [uvr("forro", .2, f + B.TR * .96), uvr("forro", .2 + (p.x - q.x), f + B.TR * .96), uvr("forro", .2 + (p.x - q.x), f + .003), uvr("forro", .2, f + .003)], (0, 1, 0), por(PARDA, m.r.uniform(.85, 1.05)))
        m.viga(a + V((.01, .006, 0)), b + V((-.01, .006, 0)), .034, .034, tono=REGALA, bisel=.2)
        for s in (-1, 1) if not malla.BAJO else ():
            for x in (.09,):
                m.cara([V((s * x + e * .034, a.y - .020, z)) for e, z in ((-1, .47), (1, .47), (1, .545), (-1, .545))], [uvr("hueco", .1, .05)] * 4, (0, 1, 0))
        # la jaula de la popa: cuatro parantes y sus travesaños, como en la lámina
        y0, y1, z = .47, .80, CP.piso
        for s in (-1, 1):
            x = s * .165
            for y in (y0, y1):
                m.viga((x, y, z), (x * .96, y + .012, z + .245), .022, .022, tono=REGALA, bisel=0, caps=False)
            for h in (.135, .245) if not malla.BAJO else (.245,):
                m.viga((x, y0 - .03, z + h), (x, y1 + .04, z + h), .018, .022, tono=por(REGALA, 1.2), bisel=0, caps=not malla.BAJO)
        for y in (y0, y1):
            m.viga((-.20, y + .012, z + .250), (.20, y + .012, z + .250), .018, .022, tono=por(REGALA, 1.2), bisel=0, caps=not malla.BAJO)
        y = CP.punto(CP.u0, .4).y
        B.escala(m, V((.11, y - .12, PISO)), V((.11, y - .005, CP.piso + .01)), .06, 5)
        B.palo(m, V((0, .72, .60)), V((0, 1.12, .665)), .018, .010, n=6)                                      # el palo de popa, donde caza la mesana
        B.farol(m, (a + b) / 2 + V((.12, 0, 0)) + V((0, .01, .015)), .10)
        m.viga((0, .80, CP.piso + .055), (0, .62, CP.piso + .075), .016, .016, tono=1.2, bisel=0)          # la caña


@pieza
def combes(m):
    """La hilera de troneras de la borda, los cañones y lo de la cubierta del medio."""
    n = 13 if not malla.BAJO else 0
    for lado in (1, -1):
        for i in range(n):
            u = .285 + .36 * (i + .5) / n
            with m.en(C.mitades(u - 1e-4, u + 1e-4)[0][0]):
                a, b = C.fuera(u - .0095, .925, lado, .006), C.fuera(u + .0095, .925, lado, .006)
                claro = i % 2
                m.cara([a - ARRIBA * .016, b - ARRIBA * .016, b + ARRIBA * .016, a + ARRIBA * .016], [uvr("tabla", .2, .01), uvr("tabla", .23, .01), uvr("tabla", .23, .04), uvr("tabla", .2, .04)] if claro else [uvr("hueco", .1, .05)] * 4,
                       C.normal(u, .9, lado), (2.0, 1.85, 1.5) if claro else (1.5, 1.3, 1.1))
    for u in CANONES:
        for lado, hueso in ((1, "bat_b"), (-1, "bat_e")):
            p, k = C.punto(u, V_CANON, lado), C.normal(u, V_CANON, lado)
            with m.en(C.mitades(u - 1e-4, u + 1e-4)[0][0]):
                B.porta(m, p + k * .010, lado, .062, .056, 78, giro=math.atan2(k.y * lado, k.x * lado) * lado)
            with m.en(hueso):
                B.canon(m, p + k * .006, lado, .115, .0195)
    with m.en("proa"):
        B.escotilla(m, (0, -.16), .17, .16, PISO)
        B.tonel(m, V((.165, -.30, PISO)), .034, .085)
    with m.en("popa"):
        B.tonel(m, V((-.175, .08, PISO)), .034, .085)
        for x, y, g in ((.14, .10, 10), (.15, .185, -14)) if not malla.BAJO else ():                          # las balas, en sus cajas
            m.bloque((x, y, PISO + .025), (.075, .060, .050), "viga", 0, giro=math.radians(g), tono=REGALA, sin=("z-",))


@pieza
def flotadores(m):
    """Los dos casquitos, lo que cargan, y las vigas que los unen al barco."""
    for s, l in ((1, "b"), (-1, "e")):
        antes, m.M = m.M, m.M @ Matrix.Translation((s * FLOTA_X, 0, 0))
        f = F[l]
        B.forro(m, f, 3, 8, lambda k, u: por(CLARA, (.80, .92, .86)[k % 3]), viva=.52, lejos=1)
        B.borda(m, f, lambda u: .085, 7, CLARA, REGALA, .0, 1.0, ancho=.008)
        B.cubierta(m, f, lambda u: .085, .02, 1, 4, CLARA)
        B.espejo_liso(m, f, 0, 1, por(CLARA, .8), 3)
        with m.en(f"flota_{l}"):
            blanco = (1.42, 1.40, 1.32)
            for i, (y, x, lar, w, h, g) in enumerate(((-.225, 0, .13, .135, .12, 82), (.02, .0, .15, .15, .15, 86), (.19, .0, .14, .15, .13, 97), (.105, .0, .13, .12, .11, 90))):
                if malla.BAJO and i == 3:
                    continue
                B.fardo(m, V((x, y, .085 + (.13 if i == 3 else 0))), lar, w, h, math.radians(g), tono=por(blanco, (.92, 1.0, .84, 1.0)[i]))
            B.tonel(m, V((0, .315, .085)), .040, .095)
            if not malla.BAJO:
                m.bloque((0, .465, .118), (.10, .10, .075), "viga", 0, giro=.12, tono=por(REGALA, 1.25), sin=("z-",))
            for y in VIGAS:                               # los parantes, y sus ataduras
                m.viga((0, y, .06), (0, y, .555 if y > 0 else .60), .026, .026, tono=por(REGALA, 1.1), bisel=0)
                if not malla.BAJO:
                    m.torno(V((0, y, ALTO_VIGA - .032)), [(.027, 0), (.027, .062)], 6, "cuerda", 1.0)
        m.M = antes
        with m.en(f"flota_{l}"):
            for y in VIGAS:
                m.viga((s * .02, y + .026, ALTO_VIGA), (s * .665, y + .026, ALTO_VIGA), .030, .030, tono=REGALA, bisel=.18)
                B.soga(m, [V((s * FLOTA_X, y, .55)), V((s * .20, y, .40 if y < 0 else .47))], .0045, .8)
            for y in VIGAS:
                B.soga(m, [V((s * .655, y + .02, ALTO_VIGA)), V((s * (FLOTA_X + .08), y + .12, .15))], .0042, .8)


def aparejo(m):
    for i, (n, (pie, tope, alto, bajo, puno, panza)) in enumerate(VELAS.items()):
        pie, tope, alto, bajo, puno = map(V, (pie, tope, alto, bajo, puno))
        with m.en(f"palo_{n}"):
            B.palo(m, pie - ARRIBA * .02, tope + (tope - pie).normalized() * .06, (.032, .027, .023)[i], .013, zunchos=(.25, .8), n=7)
            for s in (-1, 1):
                u = [C.u_de(pie.y + d) for d in ((.02, .11, .20) if not i else (.05, .14))]
                en = lambda k: C.fuera(k, 1.0, s, .02) if i < 2 else CP.punto(min(k, .97), CP.alto(min(k, .97)), s, -.012)
                B.obenques(m, tope - V((0, 0, .10)), [en(k) for k in u], (6, 0, 0)[i], (2, 1, 1)[i], vigotas=i < 2)
        d = (bajo - alto).normalized()
        with m.en(n):
            B.verga(m, alto - d * .07, bajo + d * .06, (.022, .017, .015)[i], puntas=.5, zunchos=(.42, .62))
            B.envergues(m, alto, bajo, (.022, .017, .015)[i], (13, 7, 6)[i])
        B.latina(m, "v_sesgo", alto - ARRIBA * .012, bajo - ARRIBA * .012, puno, panza, (10, 6, 5)[i], (5, 4, 3)[i], n, lejos=((5, 3), (4, 2), (3, 2))[i], tono=1.12)
        with m.en(n):
            B.soga(m, [puno, V((0, puno.y + .10, PISO + .10)) if not i else V((0, puno.y + .06, CP.piso + .10)) if i == 1 else V((0, 1.09, .665))], .0050, .9, lejos=True)
            B.soga(m, [alto.lerp(bajo, .18), tope], .0042, .9)
    with m.en("proa"):
        B.soga(m, [V(VELAS["mayor"][1]), V((0, -1.38, .61))], .0050, .65, lejos=True)
    B.gallardete(m, V(VELAS["mayor"][1]) + V((0, .010, .045)), .34, .070, "flama", 5, tono=1.1)


armar = B.armar_con(casco, popa, combes, flotadores, aparejo)


# ---------- cómo se mueve
def comun(f, fuerza, mece, cabecea):
    # los flotadores suben y bajan un poco después que el casco
    r = B.mecido(f, cabecea, mece, .012) | B.viento(f, fuerza, 1.0, latinas=VELAS, panza=.14) | {"flama": B.flamea(f), "timon": (0, 0, 5 * B.onda(f))}
    r["flota_b"] = ((.8 * cabecea * B.onda(2 * f, -.1), 0, 0), (0, 0, .010 * B.onda(f, .15)))
    r["flota_e"] = ((.8 * cabecea * B.onda(2 * f, .1), 0, 0), (0, 0, -.010 * B.onda(f, .15)))
    return r


def caminar(f, t):
    return comun(f, 1.0, 2.2, 1.9)


def quieto(f, t):
    return comun(f, .25, 1.2, .8)


def atacar(f, t, banda=1):
    """La andanada: los cañones de esa banda saltan para atrás y vuelven, y el barco se recuesta para el otro lado."""
    salta = T.pasa(t, (0, 0), (.02, .1), (.066, 1), (.13, .9), (.333, .25))
    r = quieto(t / 5, t)
    r["casco"] = ((0, 1.8 * -banda * T.pasa(t, (.03, 0), (.13, 1), (.333, -.3)), 0), (0, 0, 0))
    r["bat_b" if banda > 0 else "bat_e"] = ((0, 0, 0), (-.070 * banda * salta, 0, 0))
    return r


def morir(f, t):
    r = B.hundido(t, C, 1.2, (42, 38), (1.80, 1.60), 20)
    q = t / 1.2
    cae, baja = T.pasa(q, (0, 0), (.12, 0), (.80, 1), (1, 1.05)), T.pasa(q, (0, 0), (.20, .05), (1, 1))
    r |= {"bat_b": B.se_caen(q), "bat_e": B.se_caen(q), "palo_mayor": (58 * cae, 36 * cae, 0), "palo_media": (-44 * cae, -40 * cae, 0), "palo_mesana": (-30 * cae, 44 * cae, 0),
          "flota_b": ((-24 * cae, 52 * cae, 10 * cae), (.12 * cae, 0, -.75 * baja)), "flota_e": ((26 * cae, -46 * cae, 12 * cae), (-.12 * cae, 0, -.75 * baja))}
    for n in VELAS:
        r[n + "_p"] = ((0, 0, 0), (-.10 * T.pasa(q, (0, 0), (.3, 1), (1, .7)), 0, 0))
    return r


T.sacar("carabela", armar, HUESOS, {"quieto-loop": (5, quieto), "caminar-loop": (4, caminar), "atacar_1": (10 / 30, atacar), "atacar_estribor": (10 / 30, lambda f, t: atacar(f, t, -1)), "morir": (1.2, morir)}, paso=5.0, sem=41, barro=.05, piso=False)
B.datos("carabela", C, flotador=FLOTA_X, bocas=B.bocas(C, CANONES, V_CANON))
