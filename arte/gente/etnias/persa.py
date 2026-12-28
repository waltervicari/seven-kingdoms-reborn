"""Los persas: túnica larga con guarda, barba cerrada, lanza, arco y una aljaba grande a la espalda.

Los dibujos: arte/gente/originales.py persa hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.10, 1.06, 1.04), (.80, .75, .72))
PELO = [(.07, .05, .04), (.10, .07, .05), (.15, .10, .07), (.30, .27, .25)]
CON_BARBA, CON_BIGOTE = .95, .05

PIEL, LANA, PURPURA = rgb(.74, .52, .37), rgb(.77, .67, .48), rgb(.42, .12, .30)
guarda_ = lambda ancho: [(ruedo(ancho), OSCURO), (y(rombos(26, ancho, .20), ruedo(ancho * .92)), CREMA)]
tejida = [(y(rombos(16, .050, .10), altura(.0, .74)), rgb(.60, .49, .31))]

cabeza, manos = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL))
barba_, sandalias = barba(.066, 1.05), Z.pie(piel(PIEL, [(altura(-.01, .014), CUERO), (altura(.036, .050), CUERO), (altura(.058, .068), CUERO)]))
canilla = Z.pierna(piel(PIEL), 1.0, .075, .30, "canilla")
mangas = [Z.brazo(tela(LANA, tejida), 1.32, 1.0, 1.0, "manga"), Z.antebrazo(tela(LANA, [(arriba(.022), OSCURO)]), 1.40, hasta=.78, boca=1.85, nombre="manga_ancha"), Z.antebrazo(piel(PIEL, [(arriba(.040), "reino")]), nombre="muñeca", solo="cerca")]
tunica_ = tunica(tela(LANA, [*tejida, *guarda_(.030), (delante(.011), OSCURO)]), .130, .152, .002, 1.04, nombre="tunica")
faja = cinto(tela("reino"), .570, .056, .010, "faja")
turbante_ = turbante(tela("reino", [(altura(.0, .902), ORO)], polvo=False), .080, .882, .072)
hombros = cuello(tela("reino", [(ruedo(.016), OSCURO)]), .146, .706, .788, nombre="hombros")
cuerpo = [cabeza, barba_, manos, canilla, sandalias, mangas, tunica_, faja, hombros]
lanza = [asta(madera(MADERA)), moharra(metal(ACERO))]
arco_ = [arco_de_tiro(madera(MADERA, [(altura(.42, .48), CREMA)])), cuerda_de_arco(color(LINO)), flecha(madera(MADERA_CLARA))]
carcaj = aljaba(cuero("reino", [(arriba(.020), ORO), (ruedo(.016), ORO)]), plumas([CREMA, "reino"], 9, 1.0), r=.050, largo=.36)
saco = tunica(tela("reino", [(ruedo(.018), CREMA), (delante(.010), CREMA)]), .290, .140, .002, 1.02, nombre="saco")
trabaja = [cabeza, barba_, manos, Z.pierna(tela(LANA, tinte=1.0), 1.18, nombre="pantalon", bajo=.98), sandalias, saco, Z.brazo(tela("reino"), 1.24, .98, 1.0, "manga_saco"), Z.antebrazo(tela(LANA, tinte=1.0), 1.12, nombre="puno_saco"),
           cinto(tela(LANA * .8), nombre="faja_lana"), arco_]

ASPECTOS = {
    "soldado": (("asta", "dos", "arco"), [cuerpo, turbante_, lanza, arco_, carcaj]),
    "general": (("asta", "dos", "arco"), [cuerpo[:-1], lanza, arco_, carcaj, coraza(escamas(BRONCE, 20, .026), .010, .53, .775), hombreras(escamas(BRONCE, 9, .026), .095, .062), capa(tela("reino", [(bordes(.018), ORO)]), .18, .180, .155),
                                          turbante(tela("reino", [(franjas(5, .22), ORO)], polvo=False), .092, .884, .090, "turbante_general"), pluma(color(CREMA), .940, .120, 0, -.085, .04)]),
    "rey": (("asta", "suelto", "arco"), [cabeza, barba(.110, 1.15, "barba_rey", True), melena(.045), manos, canilla, sandalias, arco_,
                                         tunica(tela("reino", [(ruedo(.040), ORO), (delante(.022), ORO), (menos(rombos(11, .085, .12), ruedo(.05)), ORO)]), .085, .162, .004, 1.06, nombre="toga_rey"),
                                         Z.brazo(tela("reino"), 1.36, 1.0, 1.0, "manga_rey"), Z.antebrazo(tela("reino", [(arriba(.030), ORO)]), 1.45, hasta=.78, boca=1.9, nombre="manga_ancha_rey"), cinto(metal(ORO), .570, .044, .012, "cinto_rey"),
                                         cuello(tela(PURPURA, [(ruedo(.018), ORO)]), .162, .692, .790, nombre="esclavina_rey"), capa(tela("reino", [(bordes(.024), ORO), (menos(franjas(5, .10), bordes(.04)), PURPURA)]), .07, .200, .180, "manto_rey"),
                                         copa(metal(ORO, [(franjas(14, .40), "reino")]), [(.890, .066, .076, .078), (.900, .074, .084, .086), (.985, .080, .090, .092), (1.020, .084, .094, .096), (1.024, .060, .068, .070)], "tiara", ul=8),
                                         asta(metal(ORO), -.54, .56, .0130, "cetro"), moharra(metal(ORO), .54, .10, .034, .030, "remate")]),
    "aldeano": (("libre", "suelto", "arco"), [trabaja, garrote(), casquete(tela(LANA, polvo=False), .884, .982, .009, "bonete", punta=.2)]),
    "constructor": (("carga", "suelto", "arco"), [trabaja, turbante(tela(LINO, polvo=False), .080, .884, .072, "turbante_lino"), de_constructor()]),
    "minero": (("hombro", "suelto", "arco"), [trabaja, velo(tela(LINO, [(altura(.90, .915), OSCURO)]), .745), casquete(tela(LINO, polvo=False), .890, .972, .008, "panuelo"), de_minero()]),
    "obrero": (("arma", "suelto", "arco"), [trabaja, casquete(cuero(CUERO), .890, .975, .008, "bonete_cuero"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, barba(.105, 1.08, "barba_sabio", True), manos, canilla, sandalias, mangas, tunica(tela(LINO, [(ruedo(.030), "reino"), (delante(.045), "reino")]), .085, .152, .002, 1.08, nombre="toga"),
                                         cuello(tela("reino", [(ruedo(.014), CREMA)]), .150, .700, .790, nombre="esclavina"),
                                         copa(tela("reino", [(altura(.0, .915), CREMA)], polvo=False), [(.888, .062, .070, .074), (.895, .068, .077, .080), (.990, .046, .052, .056), (1.030, .030, .034, .036)], "bonete_alto"), de_cientifico()]),
    "espia": (("libre", "suelto", "arco"), [cabeza, barba_, manos, trabaja[3], sandalias, arco_, Z.brazo(tela(OSCURO), 1.22, .98, 1.0, "manga_oscura"), Z.antebrazo(tela(OSCURO), 1.10, nombre="puno_oscuro"), tunica(tela(OSCURO), .330, .138, nombre="saco_oscuro"), de_espia()]),
}
