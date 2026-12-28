"""Los egipcios: faldellín, collar ancho, peto de escamas claras, corona azul y khopesh. Mucho oro y lino.

Los dibujos: arte/gente/originales.py egipcia hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.10, 1.06, 1.03), (.76, .70, .66))
PELO = [(.05, .04, .035)]
CON_BARBA, CON_BIGOTE = .0, .0

PIEL, TURQUESA, LEOPARDO, KOHL = rgb(.72, .49, .32), rgb(.16, .50, .55), rgb(.80, .60, .33), rgb(.05, .05, .05)
kohl = [(lambda L: np.maximum(suave(1.75, 1.35, ((np.abs(L.p[..., 0]) - .0190) / .0098) ** 2 + ((L.p[..., 2] - .8735) / .0044) ** 2) * suave(.90, 1.1, ((np.abs(L.p[..., 0]) - .0180) / .0086) ** 2 + ((L.p[..., 2] - .8735) / .0034) ** 2) * (L.p[..., 1] < 0), 0), KOHL)]

cabeza, manos = Z.cabeza(cara(PIEL, "rapado", kohl)), Z.mano(piel(PIEL))
torso, brazo, pierna = Z.torso(piel(PIEL, musculo=.8)), Z.brazo(piel(PIEL, [(altura(.655, .672), ORO)])), Z.pierna(piel(PIEL))
brazal, antebrazo = Z.antebrazo(piel(PIEL, [(arriba(.075), ORO, {"metal": 1})]), 1.04, nombre="brazal"), Z.antebrazo(piel(PIEL))
sandalias = Z.pie(piel(PIEL, [(altura(-.01, .012), CREMA)]))
collar = cuello(tela("reino", [(aros(.022, .30), ORO), (ruedo(.012), ORO)], polvo=False), .148, .698, .782, nombre="collar_ancho")
faldellin = falda(tela("reino", [(ruedo(.014), ORO), (altura(.548, .60), ORO)]), .372, .592, .130, .104, 11, .009, "faldellin")
hombro = Z.brazo(tela("reino", [(arriba(.012), ORO)]), 1.22, .34, 1.05, "manga_corta")
peto = coraza(escamas(rgb(.86, .85, .80), 18, .026, False), .006, .55, .765, "peto")
paño = taparrabo(tela(LINO * 1.1, [(bordes(.008), ORO), (aros(.036, .22), "reino")]), .260, .044)
khopesh = [hoja_curva(metal(ACERO), [(0, .03), (0, .13), (.034, .20), (.070, .285), (.062, .375), (.022, .440)], [.0135, .0140, .0200, .0240, .0230, .004]), puno(cuero(CUERO), -.06, .05), guarda(metal(ORO), ancho=.020, nombre="guarda")]
corona_azul = copa(tela("reino", [(altura(.0, .908), ORO), (y(altura(.985, .993), altura(.9, 1.1)), ORO)], polvo=False), [(.886, .060, .068, .072), (.892, .066, .075, .078), (.950, .070, .078, .084), (1.010, .080, .080, .094, .002), (1.030, .066, .064, .078, .006), (1.036, .040, .040, .050, .008)], "corona_azul")
arco_ = [arco_de_tiro(madera(MADERA, [(altura(.42, .48), ORO)])), cuerda_de_arco(color(LINO)), flecha(madera(MADERA_CLARA))]
cuerpo = [cabeza, manos, torso, brazo, pierna, sandalias]
nemes = lambda a, b, n: [velo(tela(a, [(aros(.026, .5), b)], polvo=False), .725, .096, n + "_caida", 0, 122), casquete(tela(a, [(franjas(16, .5), b), (altura(.0, .902), ORO)], polvo=False), .884, .978, .012, n)]
trabaja = [cuerpo, antebrazo, faldellin, arco_, cuello(tela("reino", [(ruedo(.014), ORO)], polvo=False), .154, .692, .784, nombre="collar_llano")]
panuelo = casquete(tela("reino", [(altura(.0, .908), LINO)], polvo=False), .884, .975, .010, "panuelo")

ASPECTOS = {
    "soldado": (("arma", "suelto", "arco"), [cuerpo, brazal, collar, faldellin, hombro, peto, paño, khopesh, corona_azul, arco_]),
    "general": (("arma", "suelto", "arco"), [cuerpo, brazal, collar, faldellin, hombro, paño, khopesh, arco_, coraza(escamas(ORO, 18, .026), .008, .55, .765, "peto_oro"), nemes("reino", ORO, "nemes_general"),
                                             pluma(tela(TURQUESA, polvo=False), .965, .150, .026, -.020, .02, .020, "pluma_1"), pluma(tela(TURQUESA, polvo=False), .965, .150, -.026, -.020, .02, .020, "pluma_2"),
                                             capa(pelaje(LEOPARDO, [(ocelos(26), OSCURO)], .5), .33, .168, .150, "leopardo")]),
    "rey": (("asta", "suelto", "arco"), [cuerpo, brazal, arco_, nemes(ORO, "reino", "nemes"), rodete(tela(rgb(.12, .10, .10), polvo=False), .800, .015, -.066, "barba_postiza", 0, 2.4),
                                         copa(tela(BLANCO, polvo=False), [(.945, .050, .056, .058), (.990, .046, .052, .054), (1.060, .032, .034, .038, .004), (1.095, .022, .024, .026, .008), (1.115, .016, .016, .018, .010)], "corona_blanca"),
                                         cuello(tela(ORO, [(aros(.024, .36), TURQUESA)], polvo=False), .172, .680, .784, nombre="collar_rey"), falda(tela(BLANCO, [(ruedo(.018), ORO), (altura(.546, .60), ORO)]), .200, .592, .142, .104, 14, .010, "falda_rey"),
                                         taparrabo(tela("reino", [(bordes(.010), ORO), (aros(.050, .24), ORO)]), .190, .060, "pano_rey"), capa(tela("reino", [(bordes(.022), ORO), (menos(franjas(9, .12), bordes(.04)), ORO)]), .08, .195, .175, "manto_rey"),
                                         asta(tela(ORO, [(aros(.06, .5), "reino")], polvo=False), -.50, .46, .0140, "cayado"), hoja_curva(metal(ORO), [(0, .45), (0, .55), (-.035, .61), (-.080, .59), (-.090, .53)], [.0145] * 4 + [.008], .0145, "gancho", 2.0)]),
    "aldeano": (("libre", "suelto", "arco"), [cuerpo, antebrazo, arco_, garrote(), melena(.012, .009, "peluca"), casquete(pelo(1.2), .888, .980, .009, "coronilla", clase=Z.PELO), falda(tela(LINO, [(ruedo(.016), "reino"), (altura(.546, .60), "reino")]), .340, .592, .130, .104, 11, .009, "falda_lino"),
                                              cuello(tela("reino", [(ruedo(.014), LINO)]), .152, .694, .782, nombre="paño_hombros")]),
    "constructor": (("carga", "suelto", "arco"), [trabaja, panuelo, de_constructor()]),
    "minero": (("hombro", "suelto", "arco"), [trabaja, nemes(LINO, LINO * .86, "toca"), de_minero()]),
    "obrero": (("arma", "suelto", "arco"), [trabaja, casquete(cuero(CUERO), .888, .975, .008, "bonete"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, sandalias, antebrazo, Z.pierna(piel(PIEL), 1.0, .075, .28, "canilla"), tunica(tela(BLANCO, [(ruedo(.022), "reino"), (delante(.024), "reino")]), .090, .148, 0, 1.03, nombre="toga"),
                                         Z.brazo(tela(BLANCO, [(arriba(.016), "reino")]), 1.24, .80, 1.1, "manga_toga"), cuello(tela("reino", [(aros(.024, .30), ORO), (ruedo(.012), ORO)], polvo=False), .158, .690, .784, nombre="collar_docto"),
                                         capita(pelaje(LEOPARDO, [(ocelos(26), OSCURO)], .5), .46, .168, "leopardo_corto"), de_cientifico(papel=rgb(.84, .74, .50))]),
    "espia": (("libre", "suelto", "arco"), [cuerpo, antebrazo, arco_, falda(tela(OSCURO), .360, .592, .130, .104, 9, .010, "falda_oscura"), de_espia()]),
}
