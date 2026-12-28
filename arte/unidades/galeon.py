"""El galeón: el barco de guerra más grande. El dibujo es GALLEON.SPR y la lámina, ENCYC/UNIT/GALLEON.ICN.

Lo que lo hace reconocible, del dibujo: casco pardo oscuro y ancho con la popa altísima, dos canastas redondas enormes en los palos, cada palo con dos velas
cuadradas crudas que llevan un paño ancho del color del reino en el medio, una vela triangular cruda atrás y una cuadradita, también cruda, abajo del botalón.
De la lámina, el carácter: tablas curvas, balcones de madera tallada en la popa, barandas y jarcia. Tira con las dos bandas: el juego lo pone de costado.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import taller_unidad as T

T.familia("velas")
import barco_piezas as B  # noqa: E402
import malla  # noqa: E402
from barco_piezas import suave  # noqa: E402
from formas import volumen  # noqa: E402
from malla import ARRIBA, V, por, uvr  # noqa: E402

# ---------- medidas
C = B.Casco(proa=(-.62, -1.02), popa=(.80, .93), manga=[.012, .205, .310, .355, .372, .368, .350, .325, .300], borda=[.47, .385, .315, .280, .270, .275, .300, .345, .400],
            quilla=[-.12, -.20, -.23, -.24, -.24, -.24, -.23, -.21, -.17], fino=[.95, .62, .46, .40, .38, .38, .42, .52, .66], mete=.22, parte=.50, grueso=.024)
PISO = .155
CP = B.Castillo(C, .655, 1.0, lambda u: .60 + .16 * suave(.655, 1.0, u), .50, mete=.36, lanza=.42)         # el alcázar
TO = B.Castillo(C, .81, 1.0, lambda u: .90 + .12 * suave(.81, 1.0, u), .78, mete=.36, lanza=.42)           # la toldilla, encima
PR = B.Castillo(C, .0, .235, lambda u: .52 + .03 * suave(.235, 0, u), .435, mete=.10, lanza=.30)           # el castillo de proa
MAYOR, TRINQUETE, MESANA = V((0, .115, 0)), V((0, -.545, 0)), V((0, .640, 0))
ALTO_M, ALTO_T, ALTO_Z = 1.92, 1.60, 1.46
COFA_M, COFA_T = 1.04, .87
BOTA, BOTB = V((0, -.88, .47)), V((0, -1.40, .70))                                                          # el botalón
CANONES = (.30, .40, .54, .64, .74)                                                                         # en u
V_CANON = .74

OSCURA, REGALA, CUBIERTA = (.40, .275, .205), (.70, .47, .32), (.92, .78, .62)
CRUDA = 1.12

HUESOS = {"casco": ((0, 0, .05), None), "proa": ((0, C.punto(C.parte, 0).y, .0), "casco"), "popa": ((0, C.punto(C.parte, 0).y, .0), "casco"),
          "palo_m": ((0, MAYOR.y, .17), "popa"), "palo_t": ((0, TRINQUETE.y, .40), "proa"), "palo_z": ((0, MESANA.y, .46), "popa"),
          "bat_b": ((.33, 0, .16), "casco"), "bat_e": ((-.33, 0, .16), "casco"), "flama": ((0, MAYOR.y, ALTO_M - .05), "palo_m"),
          "botalon": (tuple(BOTA), "proa")}
VELAS = {   # nombre: (palo, z de la verga, medio ancho arriba, z de abajo, medio ancho abajo, panza)
    "mayor": ("m", .95, .52, .36, .55, .31), "gavia": ("m", 1.76, .37, 1.15, .48, .25),
    "trinq": ("t", .79, .42, .455, .44, .20), "velacho": ("t", 1.47, .29, .975, .38, .20)}
PALOS = {"m": (MAYOR, ALTO_M, .15), "t": (TRINQUETE, ALTO_T, .13)}
for n, (p, z, *_) in VELAS.items():
    HUESOS |= {n: ((0, PALOS[p][0].y, z), f"palo_{p}"), n + "_p": ((0, PALOS[p][0].y - .05, z - .2), n)}
HUESOS |= {"mesana": ((0, MESANA.y, .95), "palo_z"), "mesana_p": ((0, MESANA.y, .85), "mesana"), "cebadera": ((0, -1.24, .60), "botalon"), "cebadera_p": ((0, -1.24, .5), "cebadera")}


def casco(m):
    B.forro(m, C, 6, 10, lambda f, u: por(OSCURA, (1.0, .86, 1.08, .92, 1.12, .95)[f % 6]), viva=.44, lejos=1)
    B.cinton(m, C, .56, 9, .018, .034, por(REGALA, .62))
    B.cinton(m, C, .90, 9, .020, .032, por(REGALA, .85))
    B.borda(m, C, lambda u: PISO, 9, REGALA, por(REGALA, 1.05), .20, .68)
    B.cubierta(m, C, lambda u: PISO, .20, .68, 7, CUBIERTA)
    B.quiebre(m, C, lambda u: PISO)
    B.espejo_liso(m, C, .0, .62, por(OSCURA, .9), 4)
    # la roda y el tajamar, con su voluta
    with m.en("proa"):
        pts = [C.punto(0, v) for v in ((.0, .3, .6, .85, 1.0) if not malla.BAJO else (.3, 1.0))]
        for a, b in zip(pts, pts[1:]):
            m.viga(a + V((0, -.010, 0)), b + V((0, -.010, 0)), .040, .050, arriba=(0, -1, .3), tono=por(REGALA, .75), bisel=.2, caps=False)
        volumen(m, [((0, -.90, .30), .020, .035, .035), ((0, -1.05, .41), .022, .040, .040), ((0, -1.16, .52), .020, .034, .034), ((0, -1.21, .60), .018, .028, .028), ((0, -1.18, .665), .016, .024, .024),
                    ((0, -1.125, .650), .013, .018, .018), ((0, -1.13, .612), .006, .008, .008)], 8, 5, "viga", por(REGALA, .95), arriba=(0, -.4, 1))
        for s in (-1, 1) if not malla.BAJO else ():     # los brazales, del casco al tajamar
            for z in (.0, .085):
                m.viga(C.punto(.045, .80, s) + V((0, 0, z)), V((s * .012, -1.13, .47 + z * .8)), .016, .026, tono=por(REGALA, .85), bisel=0)
    with m.en("popa"):                                 # el codaste y el timón
        a, b = C.punto(1, .0), C.punto(1, .60)
        m.viga(a + V((0, .012, 0)), b + V((0, .012, 0)), .045, .035, arriba=(0, 1, 0), tono=por(REGALA, .6), bisel=0)
        q = [V((0, .835, -.20)), V((0, .985, -.19)), V((0, .960, .02)), V((0, .935, .17)), V((0, .875, .18))]
        for s in (-1, 1):
            m.cara([w + V((s * .018, 0, 0)) for w in q], [uvr("tabla", .3 + w.z, .02 + (w.y - .82)) for w in q], (s, 0, 0), por(OSCURA, .95))
        for w0, w1 in zip(q[1:], q[2:]):
            m.cara([w0 + V((.018, 0, 0)), w1 + V((.018, 0, 0)), w1 - V((.018, 0, 0)), w0 - V((.018, 0, 0))], [uvr("viga", .1, .02), uvr("viga", .3, .02), uvr("viga", .3, .05), uvr("viga", .1, .05)], (0, 1, .1), por(OSCURA, 1.1))


def castillos(m):
    B.castillo(m, CP, 5, 5, OSCURA, CUBIERTA, REGALA, frente=PISO, borda_reino=None)
    B.castillo(m, TO, 4, 2, por(OSCURA, 1.1), CUBIERTA, REGALA, frente=CP.piso, puerta=True)
    B.castillo(m, PR, 2, 3, por(OSCURA, 1.05), CUBIERTA, REGALA, frente=PISO)
    B.espejo_alto(m, TO, C.punto(1, .60).z, .985, tono=(.98, .86, .74), filas=4 if not malla.BAJO else 2)
    with m.en("popa"):
        # el remate de la toldilla: un madero tallado, y tres faroles
        a, b = TO.punto(1, 1.035, 1, -.012), TO.punto(1, 1.035, -1, -.012)
        m.viga(a, b, .030, .045, tono=por(REGALA, 1.05), bisel=.2)
        c = (a + b) / 2
        m.viga(c + V((-.09, 0, .030)), c + V((.09, 0, .030)), .024, .040, tono=REGALA, bisel=.2)
        B.farol(m, c + V((0, .02, .045)), .12)
        for s in (-1, 1) if not malla.BAJO else ():
            B.farol(m, V((a.x * s * .92, a.y + .02, 1.055)), .085)
        # el balcón: una cornisa que sale, con sus balaustres
        z = .56
        e, f = CP.punto(1, z, 1, -.03) + V((0, .055, 0)), CP.punto(1, z, -1, -.03) + V((0, .055, 0))
        m.viga(e - V((0, .03, 0)), f - V((0, .03, 0)), .075, .022, arriba=(0, 0, 1), tono=por(REGALA, .95), bisel=0)
        B.baranda(m, [e + ARRIBA * .008, f + ARRIBA * .008], .055, .062, por(REGALA, 1.1), r=.011)
        # la baranda que mira al combés, y las escalas
        for k in (CP, TO):
            a, b = k.punto(k.u0, k.piso + .015, 1, .03), k.punto(k.u0, k.piso + .015, -1, .03)
            B.baranda(m, [a, b], .055, .095, REGALA)
        y = CP.punto(CP.u0, .3).y
        for s in (-1, 1):
            B.escala(m, V((s * .20, y - .13, PISO)), V((s * .20, y - .005, CP.piso + .01)))
        y = TO.punto(TO.u0, .7).y
        B.escala(m, V((.11, y - .10, CP.piso)), V((.11, y - .005, TO.piso + .01)), .055, 4)
        # la rueda no existía: la caña del timón, y la bitácora
        if not malla.BAJO:
            m.viga((0, .52, CP.piso + .045), (0, .66, CP.piso + .035), .014, .014, tono=1.1, bisel=0)
            m.bloque((0, .47, CP.piso + .035), (.05, .04, .07), "viga", .005, tono=por(REGALA, .9))
    with m.en("proa"):
        a, b = PR.punto(PR.u1, PR.piso + .015, 1, .03), PR.punto(PR.u1, PR.piso + .015, -1, .03)
        B.baranda(m, [a, b], .055, .095, REGALA)
        B.escala(m, V((-.16, a.y + .13, PISO)), V((-.16, a.y + .005, PR.piso + .01)))


def combes(m):
    """Lo que hay en la cubierta del medio y colgado del casco."""
    with m.en("proa"):
        B.escotilla(m, (0, -.20), .20, .17, PISO)
        B.rollo_de_soga(m, V((.20, -.31, PISO + .005)))
        if not malla.BAJO:
            B.tonel(m, V((-.23, -.08, PISO)))
            B.tonel(m, V((-.245, -.155, PISO)), .032, .078)
        for s in (-1, 1):
            p = C.fuera(.10, .95, s, .03)
            B.ancla(m, p, C.punto(.12, 1, s) - C.punto(.06, 1, s), .19)
    with m.en("popa"):                                  # la lancha, boca abajo sobre sus calzos
        if not malla.BAJO:
            volumen(m, [((-.13, .02, PISO + .02), .01, .01, .02), ((-.13, .05, PISO + .03), .035, .035, .02), ((-.13, .15, PISO + .03), .060, .055, .02), ((-.13, .27, PISO + .03), .055, .050, .02), ((-.13, .31, PISO + .03), .012, .012, .02)],
                    5, 8, "forro", (1.0, .80, .60), desde=0, hasta=1)
        else:
            m.bloque((-.13, .16, PISO + .035), (.10, .26, .06), "viga", 0, tono=(.95, .75, .56), sin=("z-",))


def artilleria(m):
    for u in CANONES:
        for lado, hueso in ((1, "bat_b"), (-1, "bat_e")):
            p, n = C.punto(u, V_CANON, lado), C.normal(u, V_CANON, lado)
            with m.en(C.mitades(u - 1e-4, u + 1e-4)[0][0]):
                B.porta(m, p + n * .012, lado, .070, .062, 78, giro=math.atan2(n.y * lado, n.x * lado) * lado)
            with m.en(hueso):
                B.canon(m, p + n * .006, lado, .115, .021)


def aparejo(m):
    for q, (p, alto, _) in PALOS.items():
        with m.en(f"palo_{q}"):
            B.palo(m, p + V((0, 0, PISO - .02)), p + V((0, 0, alto)), .034 if q == "m" else .030, .012, n=7, zunchos=(.22, .38))
            z = COFA_M if q == "m" else COFA_T
            B.cofa(m, p + V((0, 0, z)), .235 if q == "m" else .195, .130 if q == "m" else .120)
            for s in (-1, 1):                           # los obenques, de la borda a la cofa, y de la cofa al tope
                us = [C.u_de(p.y + dy) for dy in (.02, .09, .16, .23)]
                B.obenques(m, p + V((s * .06, .03, z - .02)), [C.fuera(u, 1.0, s, .022) for u in us] if q == "m" else [PR.punto(min(u, .30), C.punto(u, 1).z + .02, s, -.02) for u in us], 4)
                B.obenques(m, p + V((0, .0, alto - .20)), [p + V((s * .20 * k, d, z + .12)) for k, d in ((1.0, -.02), (.92, .06), (.75, .12))], 3, 1, vigotas=False)
    with m.en("palo_z"):
        B.palo(m, MESANA + V((0, 0, CP.piso - .02)), MESANA + V((0, .02, ALTO_Z)), .024, .010, zunchos=(.25,))
        for s in (-1, 1):
            B.obenques(m, MESANA + V((0, .015, ALTO_Z - .16)), [CP.punto(C.u_de(MESANA.y + d), .66, s, -.01) for d in (.03, .10)], 3, 1, vigotas=False)
    with m.en("botalon"):
        B.palo(m, BOTA, BOTB, .028, .013, n=7, zunchos=(.12, .62))
    # las velas cuadradas, cada una con su verga
    for n, (q, z, w, zb, wb, panza) in VELAS.items():
        p = PALOS[q][0]
        y = p.y - (.050 if z < COFA_M + .1 else .035)
        with m.en(n):
            B.verga(m, (w + .05, y, z + .018), (-w - .05, y, z + .018), .019 if w > .35 else .015)
            B.envergues(m, (w, y, z + .018), (-w, y, z + .018), .019 if w > .35 else .015, 5)
        baja = B.vela(m, "v_medio", [(w, y - .012, z), (-w, y - .012, z), (-wb, y - .03, zb), (wb, y - .03, zb)], panza, 7, 5, n, lejos=(4, 3) if n != "trinq" else (4, 2), tono=CRUDA, espejada=n in ("gavia", "trinq"))
        for s, e in ((0, 1), (1, -1)):                  # escotas: del puño a la borda, o a la verga de abajo
            a = baja(s, 1)
            b = C.punto(C.u_de(p.y + .26), 1, e) if zb < .6 else V((e * (VELAS["mayor" if q == "m" else "trinq"][2] + .03), y, VELAS["mayor" if q == "m" else "trinq"][1] + .02))
            with m.en(n):
                B.soga(m, [a, b], .0042, .9)
    # la mesana: latina y cruda
    with m.en("mesana"):
        a, b = V((.035, 1.03, 1.32)), V((.035, .39, .70))
        B.verga(m, a + V((0, .03, .027)), b - V((0, .03, .027)), .014)
        B.envergues(m, a, b, .014, 5)
    B.latina(m, "lona", V((.035, 1.01, 1.29)), V((.035, .415, .71)), V((.035, .985, 1.07)), .07, 5, 3, "mesana", lejos=(3, 2), tono=(.92, .88, .80))
    # la cebadera, colgada del botalón
    with m.en("cebadera"):
        y, z = -1.235, .60
        B.verga(m, (.25, y, z), (-.25, y, z), .013)
    B.vela(m, "lona", [(.22, y - .008, z - .012), (-.22, y - .008, z - .012), (-.235, y - .02, z - .26), (.235, y - .02, z - .26)], .07, 5, 3, "cebadera", lejos=(3, 2), tono=(.92, .88, .80))
    # la jarcia firme: los estays, de palo a palo y al botalón
    with m.en("proa"):
        B.soga(m, [TRINQUETE + V((0, 0, ALTO_T - .10)), BOTB - V((0, -.04, .01))], .0048, .6, lejos=True)
        B.soga(m, [TRINQUETE + V((0, -.02, COFA_T - .03)), BOTA.lerp(BOTB, .45)], .0055, .6, lejos=True)

    def entre(p):
        k = suave(TRINQUETE.y, MAYOR.y, p.y)
        return {"palo_t": 1 - k, "palo_m": k} if k < 1 else {"palo_m": 1.0}
    with m.en(entre):
        B.soga(m, [MAYOR + V((0, -.02, COFA_M - .03)), TRINQUETE + V((0, .04, .47))], .0060, .6, lejos=True)
        B.soga(m, [MAYOR + V((0, 0, ALTO_M - .12)), TRINQUETE + V((0, 0, COFA_T + .10))], .0045, .6)
    B.gallardete(m, MAYOR + V((0, .012, ALTO_M - .045)), .44, .085, "flama", 5, tono=1.1)
    B.gallardete(m, TRINQUETE + V((0, .012, ALTO_T - .04)), .26, .060, "palo_t", 3, tono=1.1)


armar = B.armar_con(casco, castillos, combes, artilleria, aparejo)


# ---------- cómo se mueve ----------
CUADRAS, LATINAS = [*VELAS, "cebadera"], ["mesana"]


def caminar(f, t):
    return B.mecido(f, 1.5, 3.0, .012) | B.viento(f, 1.0, 1.0, CUADRAS, LATINAS) | {"flama": B.flamea(f)}


def quieto(f, t):
    return B.mecido(f, .7, 1.8, .008) | B.viento(f, .35, .8, CUADRAS, LATINAS) | {"flama": B.flamea(f)}


def atacar(f, t, banda=1):
    """La andanada: los cañones de esa banda saltan para atrás y vuelven, y el barco se recuesta para el otro lado."""
    salta = T.pasa(t, (0, 0), (.066, 0), (.10, 1), (.16, .9), (.333, .25))
    r = quieto(t / 5, t)
    r["casco"] = ((0, 1.6 * -banda * T.pasa(t, (.06, 0), (.16, 1), (.333, -.3)), 0), (0, 0, 0))
    r["bat_b" if banda > 0 else "bat_e"] = ((0, 0, 0), (-.075 * banda * salta, 0, 0))
    for n in VELAS:
        r[n + "_p"] = ((0, 0, 0), (0, .06 - .05 * salta, 0))
    return r


def morir(f, t):
    r = B.hundido(t, C, 1.2, (44, 36), (1.95, 1.90), 18)
    q = t / 1.2
    cae = T.pasa(q, (0, 0), (.15, 0), (.85, 1), (1, 1.05))
    r |= {"palo_t": (62 * cae, 30 * cae, 0), "palo_m": (-52 * cae, -44 * cae, 0), "palo_z": (-40 * cae, 38 * cae, 0), "bat_b": B.se_caen(q), "bat_e": B.se_caen(q)}
    for n in VELAS:
        r[n + "_p"] = ((0, 0, 0), (0, .14 * T.pasa(q, (0, 0), (.3, 1), (1, .6)), 0))
        r[n] = (0, 12 * cae * (1 if n in ("mayor", "velacho") else -1), 0)
    return r


T.sacar("galeon", armar, HUESOS, {"quieto-loop": (5, quieto), "caminar-loop": (4, caminar), "atacar_1": (10 / 30, atacar), "atacar_estribor": (10 / 30, lambda f, t: atacar(f, t, -1)), "morir": (1.2, morir)}, paso=4.5, sem=17, barro=.05, piso=False)
B.datos("galeon", C, bocas=B.bocas(C, CANONES, V_CANON))
