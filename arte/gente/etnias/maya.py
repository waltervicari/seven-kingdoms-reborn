"""Los mayas: pecho descubierto, collar de plumas, faldellín con paño por delante y maza con púas. Jade, jaguar y quetzal.

Los dibujos: arte/gente/originales.py maya hoja.png. Cómo se escribe este archivo: ../LEEME.md.
7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.10, 1.06, 1.04), (.78, .74, .72))
PELO = [(.05, .04, .035), (.08, .06, .05), (.10, .07, .05)]
CON_BARBA, CON_BIGOTE = .0, .06

PIEL, JADE, QUETZAL, ROJO = rgb(.66, .44, .29), rgb(.20, .52, .38), rgb(.08, .42, .28), rgb(.62, .16, .10)
JAGUAR, GRIS_PANO = rgb(.78, .56, .28), rgb(.60, .59, .54)

torso, pierna = Z.torso(piel(PIEL, musculo=1.0)), Z.pierna(piel(PIEL, [(altura(.200, .232), "reino")]))
cabeza = Z.cabeza(cara(PIEL, "corto"))
brazos = [Z.brazo(piel(PIEL)), Z.antebrazo(piel(PIEL, [(arriba(.040), "reino")])), Z.mano(piel(PIEL))]
pies = Z.pie(piel(PIEL, [(altura(-.01, .012), CUERO), (altura(.040, .054), CUERO_CLARO)]))
cuerpo = [torso, pierna, cabeza, brazos, pies]

faldellin = falda(tela("reino", [(ruedo(.018), CREMA), (altura(.545, .60), ROJO)]), .400, .592, .128, .104, 8, .010, "faldellin")
pano_gris = taparrabo(tela(GRIS_PANO, [(bordes(.008), OSCURO), (y(rombos(2, .06, .16), altura(.28, .52)), OSCURO)]), .225, .056)
collar = cuello(plumas(["reino", "reino_oscuro"], 26, 1.0, CREMA), .168, .690, .785, nombre="collar", ondas=13, amp=.006)
vincha = casquete(tela("reino", [(altura(.900, .926), CREMA)], polvo=False), .884, .972, .010, "vincha")
chal = cuello(tela("reino", [(ruedo(.014), CREMA)]), .152, .694, .786, nombre="chal")
maza = [maza_puas(madera((.30, .18, .10))), puas(color(BLANCO, .5))]

ASPECTOS = {
    "soldado": (("arma", "suelto"), [cuerpo, faldellin, pano_gris, collar, vincha, maza]),
    "general": (("arma", "suelto"), [cuerpo, faldellin, pano_gris, collar, maza,
                                     casquete(pelaje(JAGUAR, [(ocelos(26), OSCURO)], .5), .880, .980, .014, "casco_jaguar"),
                                     penacho(plumas([QUETZAL, "reino"], 13, 1.0, JADE), .150, .150, .925, .020, .40),
                                     capa(pelaje(JAGUAR, [(ocelos(22), OSCURO)], .6), .34, .165, .150, "capa_jaguar")]),
    "rey": (("asta", "suelto"), [torso, pierna, cabeza, brazos, pies,
                                 falda(tela("reino", [(ruedo(.030), ORO), (altura(.545, .60), ORO)]), .340, .592, .140, .104, 8, .010, "falda_rey"),
                                 taparrabo(tela(ROJO, [(bordes(.010), ORO), (rombos(2, .05, .16), ORO)]), .170, .062, "pano_rey"),
                                 cuello(escamas(JADE, 22, .022, False, [(ruedo(.022), ORO)]), .172, .680, .790, nombre="pectoral"),
                                 copa(metal(ORO, [(altura(.905, .925), JADE)]), [(.888, .064, .074, .076), (.892, .070, .080, .082), (.955, .076, .086, .084), (.965, .060, .070, .068)], "tiara"),
                                 penacho(plumas([QUETZAL, QUETZAL, ROJO], 17, 1.0, JADE), .250, .250, .930, .026, .42, "penacho_rey"),
                                 capa(tela("reino", [(bordes(.024), ORO), (franjas(6, .10), QUETZAL)]), .13, .200, .185, "manto_rey"),
                                 asta(madera((.34, .16, .10), [(aros(.12, .16), ORO)]), -.52, .56, .0140, "cetro"), moharra(metal(ORO), .54, .15, .050, .016, "remate")]),
    "aldeano": (("libre", "suelto"), [cuerpo, chal, garrote(), falda(tela("reino", [(ruedo(.014), CREMA), (altura(.55, .60), LINO)]), .350, .592, .132, .104, 8, .012, "falda_llana"),
                                      capita(tela(LINO, [(ruedo(.020), "reino"), (aros(.075, .20), "reino")], .6), .56, .160)]),
    "constructor": (("carga", "suelto"), [cuerpo, chal, faldellin, vincha, de_constructor()]),
    "minero": (("hombro", "suelto"), [cuerpo, chal, faldellin, vincha, de_minero()]),
    "obrero": (("arma", "suelto"), [cuerpo, chal, falda(tela("reino", [(ruedo(.014), CREMA)]), .350, .592, .130, .104, 8, .012, "falda_obrero"), vincha, de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, brazos[1:], pies, Z.pierna(piel(PIEL), 1.0, .075, .30, "pierna_baja"),
                                         tunica(tela(LINO, [(ruedo(.040), "reino"), (delante(.030), "reino"), (altura(.552, .584), ROJO)]), .125, .150, 0, 1.05, nombre="toga"),
                                         Z.brazo(tela(LINO, [(arriba(.020), "reino")]), 1.25, 1.0, 1.15, "manga_toga"),
                                         cuello(tela("reino", [(ruedo(.014), CREMA)]), .150, .700, .788, nombre="esclavina"),
                                         copa(tela(LINO, [(aros(.034, .34), "reino")], polvo=False), [(.888, .060, .068, .072), (.892, .066, .075, .078), (.960, .062, .070, .072), (1.045, .070, .076, .080), (1.050, .050, .055, .060)], "gorro_alto"),
                                         de_cientifico()]),
    "espia": (("libre", "suelto"), [cuerpo, faldellin, de_espia()]),
}
