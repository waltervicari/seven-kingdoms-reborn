"""Los mogoles de la India: turbante, casaca, faja blanca, sable curvo y rodela con bochas.

Los dibujos: arte/gente/originales.py mogola hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.12, 1.08, 1.05), (.78, .74, .70))
PELO = [(.05, .04, .035), (.07, .05, .04), (.10, .075, .055), (.36, .33, .31)]
CON_BARBA, CON_BIGOTE = .50, .45

PIEL, GRANATE, VERDE, AZAFRAN = rgb(.62, .42, .28), rgb(.52, .10, .12), rgb(.10, .36, .26), rgb(.88, .56, .16)

cabeza, manos, barba_ = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL)), barba(.034, .95)
calzas = Z.pierna(tela(rgb(.60, .60, .60), [(aros(.024, .10), rgb(.45, .45, .46))]), 1.08)
babuchas = Z.pie(tela(AZAFRAN), 1.04, "babucha", .016)
mangas = [Z.brazo(tela("reino"), 1.22, .98, 1.0, "manga"), Z.antebrazo(tela("reino", [(arriba(.022), CREMA)]), 1.10, nombre="puno_manga")]
casaca = tunica(tela("reino", [(ruedo(.018), CREMA), (bandolera(.014, -1), BLANCO)]), .315, .150, .001, 1.0, nombre="casaca", ondas=10, amp=.019)
faja = [cinto(tela(BLANCO), .568, .050, .014, "faja"), taparrabo(tela(BLANCO, [(ruedo(.014), AZAFRAN)]), .330, .034, "caida_faja", y=.114)]
turbante_ = turbante(tela(BLANCO, polvo=False), .090, .884, .088)
sable = [hoja_curva(metal(rgb(.84, .855, .87)), [(0, .04), (.004, .16), (.022, .29), (.058, .41), (.108, .505), (.128, .535)], [.0170, .0180, .0205, .0235, .0180, .003]), puno(metal(ORO), -.06), guarda(metal(ORO), ancho=.044)]
rodela = escudo_redondo(cuero(rgb(.42, .24, .13), [(anillo(.140, .2), BLANCO), (bochas(6, .088, .017), ORO, {"metal": 1}), (anillo(-.1, .026), ORO, {"metal": 1}), (anillo(.112, .128), "reino")]), .168, .046, 0)
cuerpo = [cabeza, manos, barba_, calzas, babuchas, mangas, casaca]
trabaja = [cabeza, manos, barba_, Z.pierna(tela(LINO, tinte=1.0), 1.30, .15, nombre="pantalon", bajo=1.0), Z.pierna(piel(PIEL), 1.0, .075, .17, "canilla"), Z.pie(piel(PIEL, [(altura(-.01, .013), CUERO)])),
           tunica(tela("reino", [(ruedo(.014), CREMA), (y(delante(.008), altura(.62, .80)), CREMA)]), .345, .140, .001, 1.03, nombre="camisa"), Z.brazo(tela("reino", [(arriba(.012), CREMA)]), 1.22, .74, 1.06, "manga_corta"), Z.antebrazo(piel(PIEL)), Z.brazo(piel(PIEL), nombre="brazo_piel"),
           cinto(tela(LINO), nombre="faja_lino")]

ASPECTOS = {
    "soldado": (("escudo_arma",), [cuerpo, faja, turbante_, sable, rodela]),
    "general": (("escudo_arma",), [cuerpo, sable, rodela, cinto(tela(AZAFRAN), .568, .050, .014, "faja_general"), coraza(metal(ACERO, [(bordes(.0), ORO), (altura(.655, .667), ORO, {"metal": 1}), (franjas(4, .06), ORO, {"metal": 1})]), .010, .588, .762, "espejos"),
                                   hombreras(metal(ACERO, [(ruedo(.0), ORO), (arriba(.012), ORO)]), .100, .064), turbante(tela(VERDE, [(altura(.0, .905), ORO)], polvo=False), .096, .884, .098, "turbante_general"), pluma(pelaje(BLANCO), .945, .140, 0, -.092, .05, .020),
                                   capa(tela("reino", [(bordes(.018), ORO)]), .20)]),
    "rey": (("arma", "suelto"), [cabeza, manos, babuchas, sable, barba(.075, 1.05, "barba_rey", True), Z.pierna(tela(BLANCO), 1.1, .075, .32, "calza_rey"),
                                 tunica(tela(rgb(.80, .58, .22), [(menos(rombos(14, .060, .12), ruedo(.03)), GRANATE), (ruedo(.028), GRANATE), (delante(.012), GRANATE)]), .140, .164, .003, 1.0, nombre="casaca_rey", ondas=11, amp=.020),
                                 Z.brazo(tela("reino"), 1.26, .98, 1.0, "manga_rey"), Z.antebrazo(tela("reino", [(arriba(.028), ORO)]), 1.12, nombre="puno_rey"), cinto(tela("reino", [(aros(.018, .3), ORO)]), .568, .054, .015, "faja_rey"),
                                 cuello(tela("reino", [(ruedo(.020), ORO)]), .160, .692, .790, nombre="esclavina_rey"), capa(tela("reino", [(bordes(.026), ORO), (menos(rombos(9, .10, .10), bordes(.05)), ORO)]), .065, .205, .188, "manto_rey"),
                                 turbante(tela(GRANATE, [(franjas(6, .24), ORO)], polvo=False), .104, .882, .110, "turbante_rey"), pluma(plumas([BLANCO, NEGRO], 2, 1.0), .950, .170, 0, -.098, .06, .026, "airon"), rodete(metal(ORO), .925, .016, -.108, "joya", 0)]),
    "aldeano": (("libre", "suelto"), [trabaja, garrote(), turbante(tela(LINO, polvo=False), .080, .886, .068, "turbante_chico"), bulto(tela(LINO, [(franjas(3, .3), "reino")]), .050, .700, .115, "manta")]),
    "constructor": (("carga", "suelto"), [trabaja, turbante(tela(AZAFRAN, polvo=False), .082, .886, .072, "turbante_azafran"), de_constructor()]),
    "minero": (("hombro", "suelto"), [trabaja, casquete(tela(LINO, polvo=False), .888, .975, .009, "panuelo"), de_minero()]),
    "obrero": (("arma", "suelto"), [trabaja, turbante(tela(rgb(.40, .22, .16), polvo=False), .080, .886, .064, "turbante_pardo"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, babuchas, barba(.115, 1.05, "barba_docta", True), tunica(tela(LINO * 1.1, [(ruedo(.024), "reino")]), .085, .156, .001, 1.06, nombre="toga"), tunica(tela("reino", [(ruedo(.016), CREMA), (delante(.012), CREMA)]), .330, .152, .008, 1.05, nombre="sobretodo"),
                                         Z.brazo(tela("reino"), 1.30, 1.0, 1.0, "manga_docta"), Z.antebrazo(tela(LINO * 1.1, [(arriba(.018), "reino")]), 1.35, hasta=.80, boca=1.8, nombre="manga_ancha"), turbante(tela(BLANCO, polvo=False), .100, .884, .078, "turbante_docto"), de_cientifico()]),
    "espia": (("libre", "suelto"), [cabeza, manos, barba_, trabaja[3], trabaja[4], trabaja[5], tunica(tela(OSCURO), .350, .138, nombre="camisa_oscura"), Z.brazo(tela(OSCURO), 1.18, .98, 1.0, "manga_oscura"), Z.antebrazo(tela(OSCURO), 1.08, nombre="puno_oscuro"), de_espia()]),
}
