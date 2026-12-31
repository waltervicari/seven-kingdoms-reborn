"""La obra y el derrumbe del fuerte chino: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de todos los fuertes, en ../ayuda_obra.py.
Lo corre fuerte.py. u al este, v al norte, z arriba, en casilleros desde el centro, con el fuerte derecho.
Sin grúa: la tierra de la muralla se apisona por tongadas, desde andamios. Primero la muralla, los baluartes y el cuerpo de la torre; después la puerta con su
pabellón, el farol de la torre, el granero y la tienda; al final las armas, el escudo, las telas y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import TECHO, V

P = A.Plano(12, ("lienzo", "baluarte", "patio"))
aca = P.aca

PARTES = ("lienzo", "almenas", "baluarte", "patio", "macizo", "entrada", "pabellon", "cuerpo_torre", "farol", "en_punta", "paños_torre", "tienda", "toldo", "granero", "mastil", "armas", "paños_muro", "afuera")
JUNTAS = ("guandao", "ji", "lanza", "escudo_tigre", "tambor", "banderola", "fogata", "guardian", "antorcha", "borla", "tinaja", "canasto")

PLAN = {
    "patio": (.030, .070), "lienzo": (.045, .300), "baluarte": (.060, .380), "almenas": (.390, .470),
    "macizo": (.130, .400), "entrada": (.330, .450), "pabellon": (.455, .600, {TECHO: (.540, .650)}),
    "cuerpo_torre": (.110, .440), "farol": (.450, .560), "en_punta": (.555, .640),
    "granero": (.420, .580, {TECHO: (.550, .620)}), "tienda": (.600, .680), "toldo": (.580, .670),
    "armas": (.700, .880), "paños_muro": (.885, .905), "paños_torre": (.870, .890), "escudo_tigre": (.880, .884), "guardian": (.840, .870), "tambor": (.860, .866),
    "mastil": (.900, .930), "*": (.890, .945),
}

# De dónde sale el humo cuando está dañado: el pabellón, la tienda y el farol
FOCOS = [(.470, -1.170, 1.34, 1.0), (-.450, -.800, .90, 1.0), (.080, -.080, 2.48, .8)]
CORRAL = (1.75, 1.85)
armas = A.Armas(P, ("guandao", "ji", "lanza"), [(-1.32, v) for v in (-.62, -.36, -.12, .12, .40, .66, .97)])
T = (.06, .14)      # la torre: medio lado, .39 al pie

PUERTA = [P.afloja(.45, .20, -1.12, .95, 2.4, .9), P.afloja(.60, -.62, .64, .6, 2.4, .7), P.afloja(.50, -.58, -.49, .6, 2.4, .7)]
SUELTOS = lambda a, b: [P.voltea(a, "mastil", (.44, .74), (-1, -.8), .8, .45), P.voltea(b, "escudo_tigre", (.95, -1.45), (-1, .30), .7, .40)]
GUIONES = [
    # la torre se viene abajo sobre la puerta
    [P.saca(.04, (-.40, .52), (-.32, .14), (.08, .80), (T[0], .55)), P.empuja(.10, T[0], 1.0, 1.9), P.afloja(.60, *T, 1.5, 2.6, 1.6), *armas.voltear((0, 6, 2, 4, 1, 5, 3)), *SUELTOS(.10, .55), *PUERTA, *P.final()],
    # se va para atrás, sobre el muro del norte
    [P.saca(.04, (-.40, .52), (.14, .60), (.08, .80), (T[0], -.25)), P.empuja(.08, T[0], -.75, 1.9, 22, 1.4), P.afloja(.65, T[0], .4, 1.4, 2.8, 1.8), *armas.voltear((6, 3, 5, 1, 4, 0, 2)), *SUELTOS(.10, .30), *PUERTA, *P.final()],
    # se sienta sobre su propia huella
    [P.saca(.05, (-.40, .52), (-.32, .60), (.08, .70), T, .14), P.afloja(.14, *T, .5, 2.8, 2.2, .04), *armas.voltear((3, 1, 5, 0, 4, 2, 6)), *SUELTOS(.15, .60), *PUERTA, *P.final()],
]
BAJA = (.30, [P.saca(.08, (-1.35, -.95), (-.6, .1), (.08, .40), (0, 0), .28), P.saca(.25, (-.45, .55), (-.40, .65), (.08, 1.5), T, .26), P.saca(.40, (.95, 1.35), (-.3, .4), (.08, .40), (0, 0), .28),
              P.saca(.55, (-.4, .3), (.95, 1.35), (.08, .40), (0, 0), .28), P.saca(.70, (-.3, .75), (-1.42, -.83), (.10, .60), (.2, -.8), .26), (.30, "suelta", dict(altura=.16, en=1.1))])


def turnos(ed):
    A.ordenar(ed, PLAN, ("pabellon", "granero", ("cuerpo_torre", "farol", "en_punta"), "tienda", "toldo"), {"farol": "en_punta"})
    armas.turnos(ed, .700, .880)
    ed.apoyar()
    A.atrasadas(ed, PLAN)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(piso=lambda p: .08 if p.lo.z > .08 else 0.0)
    armas.ajustar(ed)
    A.firme(ed, "lienzo", "baluarte", "macizo", "entrada", "patio")
    A.se_cae(ed, lambda p: A.es(p, "almenas"), .30)
    A.se_cae(ed, lambda p: A.es(p, "pabellon", "en_punta", "granero") and p.rango == TECHO, .22)
    for p in ed.piezas:
        if p.junta == "escudo_tigre":
            A.espera(p, .800, aca(-.62, -.04))
        if A.es(p, "mastil") and p.largo > 1:
            p.hacia = aca(-1, -1)
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra(P.tierra((-.75, -1.55, .14), (1.52, -.60, .15), (1.52, .70, .15), (.40, 1.52, .14), (-.70, 1.52, .15)), turno=(.014, .035), hasta=(.14, .34))
    u.pila_piedra(*aca(-.90, -1.60).xy, P.g, (.10, .42), filas=(4, 1, 2), reg="ladrillo")
    u.pila_piedra(*aca(1.05, -1.58).xy, P.g + .3, (.12, .46), filas=(3, 2, 2), reg="ladrillo")
    u.pila_madera(*aca(1.55, .80).xy, P.g + math.pi / 2, (.36, .60), filas=(4, 2), turno=.050)
    u.caballetes(*aca(.62, -.55).xy, P.g, turno=.200, sale=.560)
    c = aca(0, 0)
    u.andamio((c.x, c.y, 2.38, 2.38), .70, [("lienzo", 2)], "SE", nivel=.32, paso=.60, sep=.17, giro=P.g, sale=.400, salvo=lambda p: p.turno > .385)
    c = aca(*T)
    u.andamio((c.x, c.y, .80, .80), 1.80, [("cuerpo_torre", 0)], "SEO", nivel=.45, paso=.45, sep=.16, piso=.08, giro=P.g, sale=.570, salvo=lambda p: p.turno > .56)


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("patio", "pabellon", "en_punta", "granero")
GRUESO = {"lienzo": .10, "baluarte": .10, "macizo": .10, "*": .05}
