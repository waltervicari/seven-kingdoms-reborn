"""Los zulúes: escudo de cuero de buey, lanza de hoja ancha, flecos de piel y plumas.

Los dibujos: arte/gente/originales.py zulu hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.22, 1.18, 1.14), (.78, .76, .75))
PELO = [(.045, .04, .04), (.06, .05, .045), (.05, .045, .04), (.30, .28, .27)]
CON_BARBA, CON_BIGOTE = .30, .10

PIEL, COLA, LEOPARDO, NUTRIA = rgb(.38, .235, .155), rgb(.80, .72, .52), rgb(.82, .60, .30), rgb(.30, .20, .13)
MANCHA = rgb(.34, .22, .14)

cabeza, manos, torso = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL)), Z.torso(piel(PIEL, musculo=1.0))
brazo, antebrazo = Z.brazo(piel(PIEL, [(altura(.660, .682), ORO)])), Z.antebrazo(piel(PIEL, [(arriba(.022), ORO)]))
pierna = [Z.pierna(piel(PIEL)), Z.pierna(pelaje(COLA, [(arriba(.016), "reino")], 1.5), 1.35, .150, .250, "flecos_pierna", bajo=1.75)]
pie_ = Z.pie(piel(PIEL))
fleco = cuello(pelaje("reino", [(manchas(20, .60), "reino_oscuro")], 1.8), .170, .655, .790, .004, "flecos", 14, .010)
pollera = falda(pelaje(NUTRIA, [(franjas(11, .42), "reino")], 1.7), .375, .592, .142, .104, 11, .014, "pollera")
delante_ = taparrabo(pelaje(COLA, largo=1.0), .330, .050)
vincha = [casquete(pelaje(rgb(.52, .50, .47), largo=1.2), .893, .928, .016, "vincha"), pluma(plumas(["reino"], 2, 1.0), .925, .115, .0, .040, .05, .020)]


def lazos(L):
    """Las dos hileras de lazos de cuero que cosen el escudo a su palo."""
    x, z = np.abs(L.p[..., 0] - EN_ESCUDO[0]), L.p[..., 2] - EN_ESCUDO[2]
    return suave(.030, .027, np.abs(x - .040)) * suave(.30, .28, np.abs(z)) * suave(.27, .23, np.abs(((z / .050) % 1) - .5))


cuero_de_buey = pelaje(rgb(.86, .83, .75), [(manchas(9, .60, 12), MANCHA), (lazos, "reino")], .35)
escudo = [escudo_oval(cuero_de_buey, .68, .158), Pieza("palo_escudo", barra(EN_ESCUDO + V(0, .012, -.40), EN_ESCUDO + V(0, .012, .44), [(0, .008), (.88, .008), (.90, .022), (.97, .020), (1, .008)]), madera(MADERA_CLARA, [(altura(.86, 1.0), "reino")]), "escudo", 5, 4, v=.001, vl=.012)]
iklwa = [asta(madera(MADERA), -.36, .34, .0125), moharra(metal(ACERO), .31, .27, .036, .0080)]
cuerpo = [cabeza, manos, torso, brazo, antebrazo, pierna, pie_]
trabaja = [cabeza, manos, torso, brazo, antebrazo, pierna[0], pie_, falda(cuero(rgb(.46, .29, .17), [(ruedo(.030), "reino"), (altura(.54, .60), "reino")]), .370, .592, .134, .104, 8, .010, "falda_cuero"),
           cuello(tela("reino", [(ruedo(.012), BLANCO)], polvo=False), .152, .694, .786, nombre="collar")]

ASPECTOS = {
    "soldado": (("escudo_asta", "jabalina"), [cuerpo, fleco, pollera, delante_, vincha, escudo, iklwa]),
    "general": (("escudo_asta", "jabalina"), [cuerpo, fleco, pollera, delante_, escudo, iklwa, casquete(pelaje(LEOPARDO, [(ocelos(26), OSCURO)], .8), .888, .950, .020, "vincha_leopardo"), penacho(plumas([NEGRO, "reino"], 9, 1.0, BLANCO), .125, .125, .935, .020, .35),
                                              capa(pelaje(LEOPARDO, [(ocelos(22), OSCURO)], .8), .33, .172, .155, "leopardo")]),
    "rey": (("asta", "suelto"), [cabeza, manos, torso, brazo, antebrazo, pie_, pierna, barba(.030, siempre=True), falda(pelaje(LEOPARDO, [(ocelos(24), OSCURO)], 1.0), .330, .592, .146, .104, 10, .012, "falda_leopardo"),
                                                cuello(pelaje(LEOPARDO, [(ocelos(24), OSCURO)], 1.0), .172, .680, .792, .006, "mantilla_leopardo"), cuello(color(BLANCO, .5), .100, .736, .800, .010, "collar_garras", 12, .008),
                                                capa(pelaje("reino", [(bordes(.028), BLANCO)], .7), .070, .205, .190, "kaross"), casquete(metal(ORO), .893, .930, .018, "aro_rey"), penacho(plumas([BLANCO, NEGRO, "reino"], 15, 1.0), .200, .195, .935, .020, .40, "penacho_rey"),
                                                asta(madera(rgb(.24, .15, .10), [(aros(.10, .2), ORO)]), -.52, .50, .0135, "baston_rey"), moharra(metal(ORO), .48, .16, .040, .012, "remate")]),
    "aldeano": (("libre", "suelto"), [trabaja, garrote(), capa(pelaje(NUTRIA, [(ruedo(.05), "reino")], .8), .36, .160, .145, "cuero_hombros")]),
    "constructor": (("carga", "suelto"), [trabaja, casquete(tela("reino", polvo=False), .896, .926, .009, "vincha_tela"), de_constructor()]),
    "minero": (("hombro", "suelto"), [trabaja, casquete(tela("reino", polvo=False), .890, .972, .009, "panuelo"), de_minero()]),
    "obrero": (("arma", "suelto"), [trabaja, casquete(cuero(CUERO), .890, .972, .008, "bonete"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, antebrazo, pie_, Z.pierna(piel(PIEL), 1.0, .075, .30, "canilla"), barba(.055, 1.0, "barba_sabio", True), tunica(pelaje(rgb(.62, .42, .26), [(ruedo(.05), "reino"), (delante(.030), "reino")], .6), .130, .148, 0, 1.03, nombre="toga", cuello=.765),
                                         brazo, cuello(pelaje("reino", largo=1.4), .160, .680, .790, .006, "flecos_sabio", 12, .009), casquete(pelaje(COLA, largo=1.6), .888, .985, .022, "gorro_piel"), cuernos(color(rgb(.80, .74, .60), .5), .085, .060, .015), de_cientifico(papel=rgb(.80, .64, .44))]),
    "espia": (("libre", "suelto"), [cabeza, manos, torso, brazo, antebrazo, pierna[0], pie_, falda(cuero(OSCURO), .370, .592, .130, .104, 8, .010, "falda_oscura"), de_espia()]),
}
