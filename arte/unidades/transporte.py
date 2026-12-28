"""El transporte: una barcaza ancha con casa para la tropa. El dibujo es TRANSPOR.SPR y la lámina, ENCYC/UNIT/TRANSPOR.ICN.

Lo que lo hace reconocible, del dibujo: el toldo largo y redondo que cubre casi todo el barco, pardo, con sus cinchas oscuras y un tramo más alto a popa; la proa
redonda de tablas muy claras, que termina en un rulo; el timón ancho, y dos velas de damero, crudas y del color del reino, con el borde de abajo en jirones y las
vergas torcidas. De la lámina: las paredes de tabla con sus ventanas y su puerta, el rulo oscuro de la proa y los maderos atados.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import taller_unidad as T

T.familia("velas")
import barco_piezas as B  # noqa: E402
import malla  # noqa: E402
from barco_piezas import suave  # noqa: E402
from formas import volumen  # noqa: E402
from malla import ARRIBA, V, pieza, por, uvr  # noqa: E402

# ---------- medidas
C = B.Casco(proa=(-.66, -.93), popa=(.86, .92), manga=[.030, .225, .295, .325, .335, .335, .328, .305, .270], borda=[.36, .265, .205, .180, .175, .180, .195, .225, .270],
            quilla=[-.05, -.16, -.19, -.20, -.20, -.20, -.20, -.18, -.15], fino=[.60, .42, .36, .33, .32, .32, .34, .38, .42], mete=.08, parte=.50)
PISO = .115
CASA = [(-.44, .36), (.36, .74)]                                 # los dos tramos: el largo y, a popa, el alto
PARED, MEDIO = (.315, .375), .272                                 # hasta qué altura van las paredes de cada tramo, y su medio ancho
FLECHA = .165                                                     # lo que sube el toldo en el medio
PROEL, POPEL = V((0, -.33, 0)), V((0, .60, 0))
ALTO_A, ALTO_B = 1.34, 1.46

PARDA, REGALA, PROA, TOLDO = (.62, .46, .36), (.50, .36, .27), (1.95, 1.76, 1.42), (.84, .72, .64)

yq = C.punto(C.parte, 0).y
HUESOS = {"casco": ((0, 0, .05), None), "proa": ((0, yq, 0), "casco"), "popa": ((0, yq, 0), "casco"), "timon": ((0, .93, .1), "popa"),
          "palo_a": ((0, PROEL.y, .30), "proa"), "palo_b": ((0, POPEL.y, .36), "popa"), "flama": ((0, POPEL.y, ALTO_B - .03), "palo_b")}
VELAS = {"proel": ("a", PROEL, 1.21, .50, .50, .16, 16, 12), "popel": ("b", POPEL, 1.33, .46, .74, .15, 14, 11)}      # palo, dónde, alto de la verga, medio ancho, alto de abajo, panza, cuánto se tuerce y se cruza
for n, (p, d, z, *_) in VELAS.items():
    HUESOS |= {n: ((0, d.y - .05, z), f"palo_{p}"), n + "_p": ((0, d.y - .1, z - .25), n)}


def cubierta_proa(u):
    """El piso, que en la proa sube hasta casi la borda: es la cuchara clara del dibujo."""
    return PISO + .125 * suave(.25, .10, u)


def casco(m):
    B.forro(m, C, 5, 11, lambda f, u: por(PARDA, (.90, 1.0, .84, 1.06, .92)[f % 5]), viva=.46, lejos=1)
    B.cinton(m, C, .92, 10, .024, .042, REGALA)
    B.borda(m, C, cubierta_proa, 10, PARDA, por(REGALA, 1.1), .01, 1.0)
    B.cubierta(m, C, cubierta_proa, .015, 1.0, 9, PROA)
    B.quiebre(m, C, lambda u: PISO)
    B.espejo_liso(m, C, 0, 1, por(PARDA, .9), 5)
    with m.en("popa"):
        m.viga(C.punto(1, 1, 1) + V((.012, 0, .01)), C.punto(1, 1, -1) + V((-.012, 0, .01)), .045, .030, tono=REGALA, bisel=.2)
        for s in (-1, 1):
            m.viga(C.punto(1, .1, s) + V((0, .012, 0)), C.punto(1, 1, s) + V((0, .012, .02)), .026, .026, tono=por(REGALA, .8), bisel=0)
    with m.en("proa"):                                 # la roda clara, que termina en un rulo hacia adentro
        eje = [((0, -.60, -.10), .020, .03, .03), ((0, -.80, .06), .030, .036, .036), ((0, -.915, .27), .040, .040, .040), ((0, -.985, .43), .042, .040, .040), ((0, -1.015, .57), .040, .038, .038), ((0, -.985, .685), .037, .036, .036),
               ((0, -.905, .710), .034, .033, .033), ((0, -.850, .650), .030, .029, .029), ((0, -.875, .590), .025, .023, .023), ((0, -.925, .605), .016, .014, .014), ((0, -.920, .635), .006, .006, .006)]
        volumen(m, eje, 15 if not malla.BAJO else 13, 7, "viga", lambda p, n, u, a: por(PROA, .86 + .22 * suave(.3, .6, p.z)), arriba=(0, -.3, 1))
        # los baos de la proa: tres maderos cruzados sobre las tablas
        for u in (.075, .135, .20):
            z = cubierta_proa(u) + .012
            a, b = C.adentro(u, z, 1), C.adentro(u, z, -1)
            m.viga(a, b, .022, .020, tono=por(REGALA, 1.15), bisel=0, caps=False)
        B.rollo_de_soga(m, V((.10, -.60, PISO + .10)))
        B.tonel(m, V((-.135, -.545, PISO + .05)), .042, .10)
        for s in (-1, 1):
            B.soga(m, [C.punto(.12, 1, s) + ARRIBA * .02, V((0, -.98, .50))], .005, .8)


def timon(m):
    with m.en("timon"):
        q = [V((0, .945, -.17)), V((0, 1.12, -.16)), V((0, 1.10, .05)), V((0, 1.00, .22)), V((0, .955, .24))]
        for s in (-1, 1):
            m.cara([w + V((s * .018, 0, 0)) for w in q], [uvr("tabla", .3 + w.z, .02 + (w.y - .94)) for w in q], (s, 0, 0), por(PARDA, .86))
        for w0, w1 in zip(q[1:], q[2:]):
            m.cara([w0 + V((.018, 0, 0)), w1 + V((.018, 0, 0)), w1 - V((.018, 0, 0)), w0 - V((.018, 0, 0))], [uvr("viga", .1, .02), uvr("viga", .3, .02), uvr("viga", .3, .05), uvr("viga", .1, .05)], (0, 1, .1), por(PARDA, 1.05))
        m.viga((0, .965, .18), (0, .93, .44), .030, .030, tono=REGALA, bisel=0)
        m.viga((0, .965, .425), (0, .78, .455), .018, .018, tono=por(REGALA, 1.3), bisel=0)
        for z in (-.05, .12) if not malla.BAJO else ():
            m.viga((0, .925, z), (0, 1.06, z), .044, .020, reg="hierro", tono=.7, bisel=0)


@pieza
def casa(m):
    """Las paredes de tabla y el toldo de estera sobre sus cerchas."""
    for k, ((y0, y1), pared) in enumerate(zip(CASA, PARED)):
        w, pisa = MEDIO + (.012 if k else 0), PISO - .01
        cortes = [y0, min(max(yq, y0), y1), y1] if y0 < yq < y1 else [y0, y1]
        arco = lambda a, mas=0.0: V(((w + mas) * math.sin(a), 0, pared + (FLECHA + (.018 if k else 0) + mas) * math.cos(a)))
        ang = math.radians(97)
        for a, b in zip(cortes, cortes[1:]):
            with m.en("proa" if b <= yq + 1e-6 else "popa"):
                for s in (-1, 1):
                    v = m.r.randrange(4) * 22 / malla.PX
                    m.cara([V((s * w, a, pisa)), V((s * w, b, pisa)), V((s * w, b, pared + .01)), V((s * w, a, pared + .01))], [uvr("tabla", .4 + a + e, .01 + v + d * (pared - pisa)) for e, d in ((0, 1), (b - a, 1), (b - a, 0), (0, 0))], (s, 0, 0), por(PARDA, 1.12))
                # el toldo: la estera, un poco hundida entre cercha y cercha
                nu, nv = (4, 10) if not malla.BAJO else (1, 6)
                lw, lh = malla.ancho_reg("estera"), malla.alto_reg("estera")

                def f(i, j):
                    y, g = a - .012 + (b - a + .024) * i / nu, -ang + 2 * ang * j / nv
                    p = arco(g, .012 - .010 * (i % 2) * (nu > 1))
                    q = (y - y0) / .80
                    return V((p.x, y, p.z)), uvr("estera", .004 + (lw - .008) * min(q, .999), .004 + (lh - .008) * abs(2 * (j / nv) - 1) * .98), por(TOLDO, 1 - .14 * abs(math.sin(g)))
                m.grilla(f, nu, nv, hacia=lambda p: V((p[0], 0, p[2] - pared)))
        # las cinchas, oscuras, y los arcos de las puntas
        for y, r in [(y0, .020), (y1, .020)] + [(y0 + (y1 - y0) * q, .013) for q in ((.27, .52, .78) if not k else (.5,))]:
            with m.en("proa" if y < yq else "popa"):
                pts = [V((p.x, y, p.z)) for p in (arco(-ang + 2 * ang * j / (8 if not malla.BAJO else 6), .014) for j in range(9 if not malla.BAJO else 7))]
                from formas import cordon
                cordon(m, pts, r, "viga", por(REGALA, .58), 4, chato=.55, hacia=lambda p: V((p.x, 0, p.z - pared)), cinta=malla.BAJO)
        # los hastiales: tablas paradas, con su puerta
        for y, d in ((y0, -1), (y1, 1)):
            if k == 1 and d == -1 and malla.BAJO:
                continue
            with m.en("proa" if y < yq else "popa"):
                n = 8 if not malla.BAJO else 4
                q = [V((-w, y, pisa)), V((w, y, pisa))] + [V((p.x, y, p.z)) for p in (arco(ang * .96 - 2 * ang * .96 * j / n) for j in range(n + 1))]
                m.cara(q, [uvr("tabla", .8 + p.z, .24 + p.x * .75) for p in q], (0, d, 0), por(PARDA, .95))
                if (k, d) != (0, 1):
                    c, al = V((0, y + d * .005, pisa + .005)), .20
                    m.cara([c + V((s * .058, 0, z)) for s, z in ((-1, 0), (1, 0), (1, al), (-1, al))], [uvr("hueco", .1, .05)] * 4, (0, d, 0))
                    for a, b in (((-.062, 0), (-.062, al)), ((.062, 0), (.062, al)), ((-.075, al), (.075, al))) if not malla.BAJO else ():
                        m.viga(c + V((a[0], 0, a[1])), c + V((b[0], 0, b[1])), .018, .018, tono=por(REGALA, 1.3), bisel=0, caps=False)
        for y in ((-.24, .02, .24) if not k else (.54,)):               # las ventanas, con su postigo levantado
            for s in (-1, 1):
                with m.en("proa" if y < yq else "popa"):
                    z = pared - .062
                    c = V((s * (w + .004), y, z))
                    m.cara([c + V((0, a, b)) for a, b in ((-.045, -.030), (.045, -.030), (.045, .030), (-.045, .030))], [uvr("hueco", .1, .05)] * 4, (s, 0, 0))
                    q = [c + V((s * a, b, e)) for a, b, e in ((.004, -.050, .036), (.004, .050, .036), (.050, .050, .004), (.050, -.050, .004))]
                    m.cara(q, [uvr("tabla", .1 + a, .10 + b) for a, b in ((0, 0), (.1, 0), (.1, .045), (0, .045))], V((s * .6, 0, 1)), por(PARDA, 1.5))
                    if not malla.BAJO:
                        m.viga(c + V((s * .004, -.05, -.034)), c + V((s * .004, .05, -.034)), .014, .014, tono=por(REGALA, 1.3), bisel=0, caps=False)


@pieza
def bagajes(m):
    """Lo que la tropa lleva: los remos largos, bultos, un rollo de lona y la planchada para bajar a la playa."""
    for s in (-1, 1):
        with m.en("popa"):                                 # los remos, atados a lo largo de la pared
            for i in range(2 if not malla.BAJO else 1):
                z = PARED[0] - .115 - .030 * i
                B.soga(m, [V((s * (MEDIO + .022 + .006 * i), .335, z)), V((s * (MEDIO + .020), .06, z + .004))], .009, por(PROA, .72), 4, "viga", lejos=True)
    with m.en("popa"):
        B.fardo(m, V((.13, .825, PISO)), .13, .20, .12, math.radians(84), tono=(1.0, .92, .80))
        B.tonel(m, V((-.17, .815, PISO)), .045, .11, tono=.9)
    with m.en("proa"):                                    # sobre el toldo
        z = PARED[0] + FLECHA + .018
        if not malla.BAJO:
            volumen(m, [((.10, -.02, z + .012), .004, .004, .004), ((.10, -.015, z + .012), .026, .026, .026), ((.105, -.20, z + .014), .028, .028, .028), ((.11, -.255, z + .012), .025, .025, .025), ((.11, -.26, z + .012), .004, .004, .004)], 4, 7, "lona", (1.1, 1.0, .84))
        for i in (-1, 0, 1) if not malla.BAJO else (0,):
            m.viga((-.105 + i * .040, -.10, z), (-.115 + i * .040, -.415, z - .004), .036 if not malla.BAJO else .11, .014, tono=por(PROA, .8), bisel=0)


def aparejo(m):
    for q, base, alto in (("a", PROEL, ALTO_A), ("b", POPEL, ALTO_B)):
        pared = PARED[0 if q == "a" else 1]
        with m.en(f"palo_{q}"):
            B.palo(m, base + ARRIBA * (pared + FLECHA - .06), base + ARRIBA * alto, .030, .013, zunchos=(.12, .30), n=7)
            for s in (-1, 1):
                B.obenques(m, base + V((0, .015, alto - .17)), [C.fuera(C.u_de(base.y + d), 1.0, s, .024) for d in (.05, .17)], 0, 2)
    for n, (q, base, z, w, zb, panza, tuerce, cruza) in VELAS.items():
        a, b = math.radians(tuerce), math.radians(cruza)
        d = V((math.cos(a) * math.cos(b), -math.sin(b) * math.cos(a), math.sin(a)))       # a lo largo de la verga: una punta más alta, y cruzada
        f = V((-math.sin(b), -math.cos(b), 0))
        c = base + V((0, 0, z)) + f * .045
        baja = V((-math.sin(a) * .35, 0, -1))
        h = z - zb
        with m.en(n):
            B.verga(m, c + d * (w + .06), c - d * (w + .06), .019, puntas=.6, zunchos=(.5, .28, .72))
            B.envergues(m, c + d * w, c - d * w, .019, 6)
        p = [c + d * w + baja * .014 + f * .008, c - d * w + baja * .014 + f * .008]
        v = B.vela(m, "v_damero", [p[0], p[1], p[1] + baja * h * .86 + d * .02, p[0] + baja * h * 1.10 - d * .02], panza, 9, 6, n, lejos=(6, 3), espejada=n == "popel", rota=.20, sale=f, tono=1.12, alunada=.02)
        with m.en(n):
            for s, e in ((0, 1), (1, -1)):
                B.soga(m, [v(s, .93), C.punto(C.u_de(base.y + .22), 1, e)], .0050, .9, lejos=True)
                B.soga(m, [c + d * (w + .03) * (1 - 2 * s), base + ARRIBA * ((ALTO_A if q == "a" else ALTO_B) - .03)], .0042, .9)
    with m.en("proa"):
        B.soga(m, [PROEL + ARRIBA * (ALTO_A - .05), V((0, -1.0, .62))], .0055, .65, lejos=True)

    def entre(p):
        k = suave(PROEL.y, POPEL.y, p.y)
        return {"palo_a": 1 - k, "palo_b": k} if 0 < k < 1 else {"palo_b": 1.0} if k else {"palo_a": 1.0}
    with m.en(entre):
        B.soga(m, [POPEL + ARRIBA * (ALTO_B - .06), PROEL + ARRIBA * .62], .0050, .65)
    B.gallardete(m, POPEL + V((0, .012, ALTO_B - .035)), .32, .070, "flama", 5, tono=1.1)


armar = B.armar_con(casco, timon, casa, bagajes, aparejo)


# ---------- cómo se mueve
def caminar(f, t):
    return B.mecido(f, 1.8, 3.2, .012) | B.viento(f, 1.0, 1.1, VELAS, panza=.11) | {"flama": B.flamea(f), "timon": (0, 0, 7 * B.onda(f))}


def quieto(f, t):
    return B.mecido(f, .8, 2.0, .010) | B.viento(f, .25, .9, VELAS, panza=.11) | {"flama": B.flamea(f), "timon": (0, 0, 2 * B.onda(f))}


def morir(f, t):
    r = B.hundido(t, C, 1.2, (40, 38), (1.60, 1.65), 18)
    q = t / 1.2
    cae = T.pasa(q, (0, 0), (.12, 0), (.80, 1), (1, 1.05))
    return r | {"palo_a": (58 * cae, 34 * cae, 0), "palo_b": (-48 * cae, -42 * cae, 0), "proel": (0, -16 * cae, 0), "popel": (0, 18 * cae, 0), "timon": (0, 0, 35 * cae),
                "proel_p": ((0, 0, 0), (0, .13 * T.pasa(q, (0, 0), (.3, 1), (1, .7)), 0)), "popel_p": ((0, 0, 0), (0, .13 * T.pasa(q, (0, 0), (.3, 1), (1, .7)), 0))}


T.sacar("transporte", armar, HUESOS, {"quieto-loop": (5, quieto), "caminar-loop": (4, caminar), "morir": (1.2, morir)}, paso=5.0, sem=31, barro=.05, piso=False)
B.datos("transporte", C)
