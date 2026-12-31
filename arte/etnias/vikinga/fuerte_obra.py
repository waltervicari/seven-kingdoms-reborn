"""La obra y el derrumbe del fuerte vikingo: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de todos los fuertes, en ../ayuda_obra.py.
Lo corre fuerte.py. u al este, v al norte, z arriba, en casilleros desde el centro, con el fuerte derecho.
Primero el terraplén de tepes y los postes de la torre; después la empalizada tronco por tronco, la casa larga y el portón; los techos de tejuelas, las rodas de
dragón, la carpa; al final las armas, los escudos y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import TECHO, V

P = A.Plano(0, ("terraplen", "patio"))
aca = P.aca

PARTES = ("terraplen", "tronco", "vara", "adarve", "patio", "porton", "pasaje", "hojas", "cuerpo_torre", "dos_pasos", "galeria", "techo_torre", "hastiales", "casa_larga", "carpa", "mastil", "armas", "paños",
          "rodelas", "afuera")
JUNTAS = ("hacha", "lanza", "espada", "dragon", "rodela", "escudo", "caldero", "amoladora", "antorcha", "barril", "saco", "yuyo")

PLAN = {
    "terraplen": (.018, .150), "patio": (.030, .070), "tronco": (.150, .420), "vara": (.420, .470), "adarve": (.300, .460),
    "cuerpo_torre": (.110, .400), "dos_pasos": (.410, .480), "galeria": (.450, .560), "techo_torre": (.560, .680), "hastiales": (.545, .600),
    "casa_larga": (.330, .480, {TECHO: (.480, .580)}), "pasaje": (.340, .500), "hojas": (.640, .670), "porton": (.500, .600), "carpa": (.610, .690),
    "armas": (.700, .880), "paños": (.885, .905), "rodelas": (.870, .900), "escudo": (.880, .884), "caldero": (.850, .860), "mastil": (.900, .930), "*": (.890, .945),
}

# De dónde sale el humo cuando está dañado: el techo de la torre, la carpa y la casa larga
FOCOS = [(.013, .027, 2.35, 1.0), (-.366, -.531, .52, .8), (.460, -.096, .68, 1.0)]
CORRAL = (1.80, 1.85)
armas = A.Armas(P, ("hacha", "lanza", "espada"), [A.polar(191, 1.49), A.polar(181, 1.475), A.polar(169, 1.47), A.polar(159, 1.5), A.polar(148, 1.47), A.polar(139, 1.5)])
T = (-.05, .30)      # la torre: medio lado, .42 al pie
CERCO = (.20, .95)

RESTO = [P.afloja(.45, .56, .02, .5, 2.4, .8), P.afloja(.60, -.43, -.40, .5, 2.4, .6), P.afloja(.40, .05, -1.2, .6, 2.6, .8)]


def sueltos(mastil, roda):
    return [P.voltea(mastil, "mastil", (.42, .68), (-1, -.9), .8, .45), P.voltea(roda, "dragon", (-.45, -1.42), (.6, 1), .7, .40), P.voltea(roda + .15, "dragon", (.62, -1.36), (-.6, 1), .7, .40)]


GUIONES = [
    # la torre se viene abajo sobre el portón
    [P.saca(.05, (-.55, .45), (-.20, .30), (.06, 1.10), (T[0], .80)), P.empuja(.10, T[0], 1.2, 2.0), P.afloja(.60, *T, 1.6, 2.6, 1.8), *armas.voltear((3, 0, 5, 2, 4, 1)), *sueltos(.10, .55),
     *P.ronda(.70, 1.2, (-40, 200, 20, 100, 240, 60, 150), CERCO), *RESTO, *P.final()],
    # se va para atrás, y abre la empalizada del norte
    [P.saca(.05, (-.55, .45), (.30, .85), (.06, 1.10), (T[0], -.15)), P.empuja(.08, T[0], -.65, 2.0, 22, 1.5), P.afloja(.65, T[0], .6, 1.5, 2.8, 1.8), *armas.voltear((5, 2, 4, 1, 3, 0)), *sueltos(.10, .35),
     *P.ronda(.60, 1.2, (90, 45, 135, 0, 180, -40, 225), CERCO), *RESTO, *P.final()],
    # se sienta sobre su propia huella
    [P.saca(.06, (-.55, .45), (-.20, .85), (.06, .90), T, .14), P.afloja(.14, *T, .6, 2.8, 2.2, .04), *armas.voltear((3, 1, 4, 0, 2, 5)), *sueltos(.15, .60),
     *P.ronda(.65, 1.2, (10, 230, 130, -45, 80, 180, 45), CERCO), *RESTO, *P.final()],
]
BAJA = (.30, [P.saca(.11, (-.55, .45), (-.20, .85), (.08, 1.4), T, .26), *P.ronda(.15, 1.2, (-40, 200, 20, 100, 240, 60, 150), CERCO, .09, .26), (.30, "suelta", dict(altura=.10, en=1.1))])


def turnos(ed):
    forro = [p for p in ed.piezas if A.es(p, "adarve") and max(p.tam) > 1.5]      # las tablas que forran el terraplén por adentro son una sola lámina en ronda:
    A.suelo(forro + [p for p in ed.piezas if A.es(p, "terraplen", "patio") and p.mat == "tierra"])      # y van con la loma, que no se cae
    A.nombrar(ed, lambda p: p.lo.z > 1.85, "techo_torre")
    A.ordenar(ed, PLAN, (("cuerpo_torre", "dos_pasos", "galeria", "hastiales", "techo_torre"), "casa_larga", "carpa", ("pasaje", "porton"), "adarve"), {"galeria": "techo_torre"})
    for p in forro:
        p.turno = .152
    armas.turnos(ed, .700, .880)
    ed.apoyar()
    A.atrasadas(ed, PLAN)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(piso=lambda p: .06 if p.lo.z > .06 else 0.0, acuesta=lambda p: (tuple(V((p.c.x, p.c.y, 0)).normalized()), 1.15) if A.es(p, "tronco") else None)
    armas.ajustar(ed, u=-1.60)
    A.firme(ed, "adarve", "pasaje", "cuerpo_torre", "porton", "mastil")
    A.se_cae(ed, lambda p: A.es(p, "tronco"), .10, .20, .50)
    A.se_cae(ed, lambda p: A.es(p, "techo_torre", "casa_larga", "dos_pasos") and p.rango == TECHO, .22)
    for p in ed.piezas:
        if p.junta == "escudo":
            A.espera(p, .800, (-.72, -.30, 0))
        if A.es(p, "mastil") and p.largo > 2:
            p.hacia = aca(-1, -.9)
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(-1.40, -1.35, .15), (1.48, -1.30, .14), (1.45, 1.35, .15), (.40, 1.62, .12)], turno=(.014, .035), hasta=(.10, .20))
    u.pila_madera(-1.42, -1.30, math.radians(-40), (.16, .40), filas=(5, 3), turno=.030)
    u.pila_madera(1.42, 1.38, math.radians(-45), (.20, .42), filas=(5, 3), turno=.040)
    u.pila_madera(1.45, -1.32, math.radians(45), (.42, .66), r0=.036, filas=(4, 5), turno=.060, tablas=True)
    u.caballetes(.55, -.55, .2, turno=.080, sale=.560)
    u.herramientas(-.60, -1.62, .4, turno=.040, sale=.60)
    u.andamio((*T, .92, .92), 1.95, [("cuerpo_torre", 0)], "SEO", nivel=.46, paso=.50, sep=.17, piso=.06, giro=math.radians(13), sale=.690, salvo=lambda p: p.turno > .68)


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("patio", "terraplen", "techo_torre", "casa_larga", "dos_pasos")
GRUESO = {"*": .05}
