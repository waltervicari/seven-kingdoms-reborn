"""Los griegos: coraza de bronce, casco corintio con penacho, tiras de cuero y escudo redondo.

Los dibujos: arte/gente/originales.py griega hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.10, 1.05, 1.02), (.80, .74, .70))
PELO = [(.13, .09, .06), (.20, .13, .08), (.28, .19, .11), (.42, .38, .34)]
CON_BARBA, CON_BIGOTE = .45, .05

PIEL = rgb(.76, .55, .41)
LAUREL = rgb(.36, .44, .16)


def musculos(L):
    r = piel(PIEL, musculo=1.9)[0]
    r(L)
    return L.h


def con_relieve(p):
    """La coraza lleva marcado el pecho."""
    _, pintar = p

    def relieve(L):
        musculos(L)
    return relieve, pintar


cabeza, manos = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL))
brazo, antebrazo = Z.brazo(piel(PIEL)), Z.antebrazo(piel(PIEL))
pierna = Z.pierna(piel(PIEL))
sandalias = Z.pie(piel(PIEL, [(altura(-.01, .013), CUERO), (altura(.034, .046), CUERO), (altura(.056, .066), CUERO)]))
grebas = Z.pierna(piel(PIEL, [(altura(.06, .268), BRONCE, {"metal": 1})]), 1.05, nombre="grebas")
espada = [hoja_curva(metal(ACERO), [(0, .03), (0, .12), (0, .26), (0, .36), (0, .43)], [.020, .019, .026, .022, .002]), puno(cuero(CUERO)), guarda(metal(BRONCE), ancho=.034)]
hombro = Z.brazo(tela("reino", [(arriba(.014), CREMA)]), 1.28, .42, 1.05, "manga_corta")
tiras = [(franjas(16, .62), CREMA), (y(franjas(16, .62), ruedo(.020)), BRONCE), (altura(.545, .60), BRONCE)]
pollera = falda(tela("reino", tiras), .385, .592, .140, .104, 16, .007, "tiras", dens=1.1)
casco = [casquete(metal(BRONCE), .888, .985, .010, "casco"), carrilleras(metal(BRONCE)), nasal(metal(BRONCE))]
escudo = escudo_redondo(metal(BRONCE, [(anillo(-.1, .135), "reino"), (y(rayos(8, .5), anillo(.03, .108)), CREMA), (anillo(.0, .040), BRONCE, {"metal": 1})]), .172, .042, 0)
himation = lambda col, n: tunica(tela(col, [(ruedo(.022), "reino"), (bandolera(.034), "reino")]), .100, .140, 0, 1.08, nombre=n)
corto = tunica(tela("reino", [(ruedo(.016), CREMA)]), .360, .138, nombre="quiton", cuello=.765)
pilos = casquete(tela(rgb(.62, .50, .34), polvo=False), .888, 1.000, .010, "pilos", punta=.45)
trabaja = [cabeza, manos, brazo, antebrazo, pierna, sandalias, corto, cinto(cuero(CUERO), nombre="soga")]

ASPECTOS = {
    "soldado": (("escudo_arma",), [cabeza, manos, brazo, antebrazo, grebas, sandalias, hombro, pollera, espada, casco, escudo, coraza(con_relieve(metal(BRONCE))), cresta(plumas(["reino"], 15, 1.0), .085, .165, .015, .968)]),
    "general": (("escudo_arma",), [cabeza, manos, brazo, antebrazo, grebas, sandalias, hombro, pollera, espada, escudo, coraza(con_relieve(metal(ORO)), nombre="coraza_oro"),
                                   casquete(metal(ORO), .888, .985, .010, "casco_oro"), carrilleras(metal(ORO), nombre="carrilleras_oro"),
                                   cresta(plumas(["reino", CREMA], 15, 1.0), .105, .215, .018, .960, atras=.0, nombre="cresta_general", traves=True), capa(tela("reino", [(bordes(.016), ORO)]), .22)]),
    "rey": (("asta", "suelto"), [cabeza, manos, brazo, antebrazo, sandalias, Z.pierna(piel(PIEL), 1.0, .075, .28, "canilla"), barba(.062, siempre=True), melena(.02, nombre="rizos"),
                                 himation(BLANCO, "himation_rey"), capa(tela("reino", [(bordes(.026), ORO), (menos(zigzag(12, .10, .10), bordes(.05)), ORO)]), .075, .200, .185, "manto_rey"),
                                 cuello(tela("reino", [(ruedo(.018), ORO)]), .160, .690, .788, nombre="manto_hombros"), corona(metal(ORO), .908, .060, .066, 7, abre=1.16),
                                 asta(metal(ORO), -.54, .60, .0130, "cetro"), moharra(metal(ORO), .58, .09, .034, .030, "remate")]),
    "aldeano": (("libre", "suelto"), [cabeza, manos, brazo, antebrazo, pierna, sandalias, garrote(), tunica(tela(LINO, [(ruedo(.022), "reino")], .5), .330, .140, nombre="quiton_lino", cuello=.765),
                                      capita(tela("reino", [(ruedo(.014), CREMA)]), .470, .172), cuello(tela("reino"), .150, .700, .786, nombre="embozo")]),
    "constructor": (("carga", "suelto"), [trabaja, pilos, de_constructor()]),
    "minero": (("hombro", "suelto"), [trabaja, casquete(tela(LINO, polvo=False), .890, .972, .006, "panuelo"), de_minero()]),
    "obrero": (("arma", "suelto"), [trabaja, casquete(cuero(CUERO), .890, .975, .007, "bonete"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, brazo, antebrazo, sandalias, Z.pierna(piel(PIEL), 1.0, .075, .28, "canilla_sabio"), barba(.090, nombre="barba_sabio", siempre=True),
                                         himation(LINO, "himation"), tunica(tela("reino", [(ruedo(.014), CREMA)]), .400, .150, .006, 1.05, nombre="sobretoga", cuello=.742),
                                         corona(color(LAUREL), .912, .030, .062, 9, "laurel", abre=1.05), de_cientifico()]),
    "espia": (("libre", "suelto"), [cabeza, manos, brazo, antebrazo, pierna, sandalias, tunica(tela(OSCURO), .370, .135, nombre="quiton_oscuro"), de_espia()]),
}
