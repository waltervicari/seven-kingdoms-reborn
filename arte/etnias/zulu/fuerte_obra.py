"""La obra y el derrumbe del fuerte zulú: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de todos los fuertes, en ../ayuda_obra.py.
Lo corre fuerte.py. u al este, v al norte, z arriba, en casilleros desde el centro, con el fuerte derecho.
Sin andamios de tablas ni grúa: el cerco se hinca tronco por tronco y se le teje el espino; las casas, primero el canasto de varas y después la paja, curso por
curso; el mirador, sobre su cajón de troncos. Al final las armas, los escudos y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import POSTE, TECHO, V

P = A.Plano(0, ("pie_del_cerco", "piso"))
aca = P.aca

PARTES = ("troncos", "espinar", "ataduras", "pie_del_cerco", "piso", "torre", "cueros_torre", "plataforma", "subida", "choza_del_mirador", "asta", "casa_grande", "techo_sano", "casa_guardia", "corral", "pilares", "arco", "hojas",
          "trofeos", "armas", "flecos_del_reino", "patio", "afuera")
JUNTAS = ("lanza", "iwisa", "isihlangu", "craneo", "vasija", "cesto", "vaca", "antorcha", "tocon", "yuyo", "nudo", "palo_claro")

PLAN = {
    "piso": (.020, .040), "troncos": (.040, .330), "ataduras": (.330, .360), "espinar": (.340, .430), "pie_del_cerco": (.420, .450),
    "torre": (.080, .330), "cueros_torre": (.480, .510), "plataforma": (.340, .430), "subida": (.420, .440), "choza_del_mirador": (.440, .500, {TECHO: (.500, .590)}), "asta": (.900, .910),
    "casa_grande": (.240, .400, {TECHO: (.420, .520)}), "techo_sano": (.360, .440, {TECHO: (.520, .640)}), "casa_guardia": (.300, .430, {TECHO: (.460, .600)}), "nudo": (.640, .660),
    "pilares": (.160, .400), "arco": (.420, .500), "hojas": (.600, .640), "corral": (.600, .670), "trofeos": (.670, .690),
    "armas": (.700, .880), "flecos_del_reino": (.885, .905), "isihlangu": (.870, .900), "*": (.890, .945),
}

# De dónde sale el humo cuando está dañado: la casa grande, el mirador y la casa de la guardia
FOCOS = [(.620, .260, .95, 1.0), (-.200, .400, 2.18, .9), (-.800, .020, .50, 1.0)]
CORRAL = (1.80, 1.85)
armas = A.Armas(P, ("lanza", "iwisa"), [A.polar(a, 1.45) for a in (202, 186, 175, 164, 153, 143, 133)])
T = (-.20, .48)      # el mirador: medio lado, .32 al pie
CERCO = (.02, .90)

CASAS = [P.saca(.45, (.2, 1.2), (-.4, .65), (.05, .40), (.67, .14), .10), P.afloja(.50, .67, .14, .6, 2.4, .9), P.afloja(.60, -.75, .28, .4, 2.4, .7),
         P.saca(.55, (-.38, -.05), (-1.38, -1.05), (.05, .60), (-.4, -1.6), .20), P.saca(.70, (.54, .88), (-1.17, -.84), (.05, .60), (1.1, -1.4), .20)]


def escudo(cuando):
    return P.voltea(cuando, "isihlangu", (1.20, -.95), (-1, .10), .7, .40)


GUIONES = [
    # el mirador se viene abajo sobre el corral
    [P.saca(.04, (-.55, .15), (.05, .48), (.04, 1.20), (T[0], .95)), P.empuja(.10, T[0], 1.4, 2.0), P.afloja(.60, *T, 1.6, 2.6, 1.4), *armas.voltear((0, 6, 2, 4, 1, 5, 3)), escudo(.55), *CASAS,
     *P.ronda(.65, 1.2, (20, 220, 90, 180, 50, 250, 135, -30), CERCO, .10), *P.final(.50, .32)],
    # se va sobre la casa grande
    [P.saca(.04, (-.20, .15), (.05, .92), (.04, 1.20), (-.70, .55)), P.empuja(.08, -1.1, .60, 2.0, 22, 1.4), P.afloja(.65, .1, .4, 1.6, 2.8, 1.6), *armas.voltear((6, 3, 5, 1, 4, 0, 2)), escudo(.30), *CASAS,
     *P.ronda(.60, 1.2, (90, 45, 135, 0, 180, -35, 225, 255), CERCO, .10), *P.final(.50, .32)],
    # se sienta sobre su propia huella
    [P.saca(.05, (-.55, .15), (.05, .92), (.04, 1.00), T, .14), P.afloja(.14, *T, .6, 2.8, 2.0, .04), *armas.voltear((3, 1, 5, 0, 4, 2, 6)), escudo(.60), *CASAS,
     *P.ronda(.65, 1.2, (10, 230, 130, -30, 80, 180, 45, 255), CERCO, .10), *P.final(.50, .32)],
]
BAJA = (.30, [P.saca(.10, (-.60, .20), (.0, .95), (.04, 1.4), T, .24), *P.ronda(.15, 1.2, (-30, 200, 20, 100, 240, 60, 150), CERCO, .09, .24),
              P.saca(.50, (-.38, -.05), (-1.38, -1.05), (.05, .80), (-.4, -1.6), .2), P.saca(.60, (.54, .88), (-1.17, -.84), (.05, .80), (1.1, -1.4), .2), (.30, "suelta", dict(altura=.05, en=1.1))])


def turnos(ed):
    # el espino es una sola masa, en ronda: queda y se hunde con todo, como una loma. Como planta, se encogería hacia el medio del patio
    A.suelo(p for p in ed.piezas if A.es(p, "piso") or A.es(p, "espinar") and p.mat == "planta" and max(p.tam) > 1)
    A.aros(ed)
    for p in ed.piezas:                      # un tronco es una sola pieza y es madera: su veta sale de la franja de la paja, y si no lo cortarían en atados
        if p.junta == "palo_claro":
            p.junta, p.mat = None, "madera"
            if p.parte and p.parte[0] in ("troncos", "corral"):
                p.rango = POSTE
    A.ordenar(ed, PLAN, (("torre", "plataforma", "choza_del_mirador", "cueros_torre", "asta"), ("casa_grande", "techo_sano"), "casa_guardia", ("pilares", "arco"), ("troncos", "espinar", "ataduras")), {"choza_del_mirador": "choza_del_mirador"})
    armas.turnos(ed, .700, .880)
    ed.apoyar()
    A.atrasadas(ed, PLAN)
    A.juntar(ed, (.24, .17), 2.2e-4)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    afuera = lambda p: (tuple(V((p.c.x, p.c.y, 0)).normalized()), 1.1)
    ed.enteras(piso=lambda p: 0.0, acuesta=lambda p: afuera(p) if A.es(p, "troncos") else None)
    armas.ajustar(ed, u=-1.60)
    A.firme(ed, "torre", "plataforma", "pilares", "asta", "subida")
    A.se_cae(ed, lambda p: A.es(p, "troncos"), .08, .20, .50)
    A.se_cae(ed, lambda p: A.es(p, "techo_sano") and p.rango == TECHO, .55)
    A.se_cae(ed, lambda p: A.es(p, "casa_guardia", "choza_del_mirador") and p.rango == TECHO, .20)
    for p in ed.piezas:
        if p.junta == "isihlangu" and p.hi.z - p.lo.z > 1:
            A.espera(p, .800, (-.70, -.35, 0))
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    m, r = u.m, u.r
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(-1.45, -1.30, .13), (1.50, -.90, .13), (1.42, 1.38, .13)], turno=(.014, .035), hasta=(.10, .20))
    u.pila_madera(-1.40, -1.32, math.radians(-42), (.05, .32), filas=(5, 3), turno=.020)
    u.pila_madera(1.42, 1.40, math.radians(-45), (.08, .33), filas=(5, 3), turno=.030)
    u.pila_madera(1.48, -1.30, math.radians(45), (.24, .44), r0=.020, filas=(7, 3), turno=.060)
    for k in range(8):                       # la hierba para los techos, en atados
        q = V((.30 + .17 * (k % 4), -1.62 + .02 * (k % 2), .040 + .065 * (k // 4)))
        d = V((.02, .17, 0))
        u.pieza(lambda: m.viga(q - d, q + d, .14, .065, reg="hierba", tono=r.uniform(.8, 1.1), bisel=.3), .330 + .003 * k, .46 + .022 * (7 - k), 0, (0, 0, .2), (0, 0, .2), .5, mat="planta")
    u.andamio((*T, .66, .66), 1.55, [("torre", 0)], "EN", nivel=.50, paso=.40, sep=.17, giro=math.radians(14), sale=.440, salvo=lambda p: p.turno > .43)


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("piso", "casa_grande", "techo_sano", "casa_guardia", "choza_del_mirador")
GRUESO = {"pilares": .07, "*": .045}
