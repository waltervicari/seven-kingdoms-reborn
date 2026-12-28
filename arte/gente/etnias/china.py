"""Los chinos: armadura de placas atadas, alabarda, calzones y mangas de color, bufanda y botas claras.

Los dibujos: arte/gente/originales.py china hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.08, 1.05, 1.02), (.82, .78, .72))
PELO = [(.05, .045, .04), (.07, .055, .05), (.06, .05, .05), (.34, .32, .31)]
CON_BARBA, CON_BIGOTE = .12, .40

PIEL, LACA, SEDA_ROJA, BOTA = rgb(.82, .63, .45), rgb(.50, .34, .18), rgb(.66, .12, .09), rgb(.74, .73, .69)

cabeza, manos = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL))
calzon = Z.pierna(tela("reino"), 1.20, .16, nombre="calzon", bajo=1.05)
botas = [Z.pie(tela(BOTA, [(altura(-.01, .014), OSCURO)]), 1.15), Z.pierna(tela(BOTA, [(arriba(.014), LINO)]), 1.22, .075, .235, "cana")]
mangas = [Z.brazo(tela("reino"), 1.22, .98, 1.0, "manga"), Z.antebrazo(tela("reino", [(arriba(.042), BLANCO)]), 1.16, nombre="puno_manga")]
placas = dict(cordon=CREMA, metalico=False)
peto = coraza(laminillas(LACA, 15, .040, **placas), .010, .54, .772)
faldon = [falda(laminillas(LACA, 15, .040, **placas), .420, .572, .134, .108, 8, .006, "faldon"), falda(tela("reino", [(ruedo(.014), CREMA)]), .360, .540, .138, .108, 9, .012, "sayo_bajo")]
hombro = hombreras(laminillas(LACA, 7, .036, **placas), .100, .064)
bufanda = cuello(tela("reino", [(arriba(.012), BLANCO)]), .118, .722, .806, .004, "bufanda", 7, .004)
faja = cinto(tela(BLANCO), .572, .046, .014, "faja")
rodete_ = rodete()
casco = [copa(metal(rgb(.62, .62, .60)), [(.898, .088, .100, .096), (.894, .094, .106, .102), (.912, .070, .080, .080), (.955, .058, .066, .068), (.985, .030, .034, .036), (1.008, .010, .010, .010)], "casco"),
         velo(tela("reino", [(ruedo(.012), CREMA)]), .765, .080, "cubrenuca", 0, 112)]
cuerpo = [cabeza, manos, calzon, botas, mangas, faldon]
alabarda = [asta(madera(rgb(.46, .20, .12))), moharra(metal(ACERO), .60, .20, .030), hoja_hacha(metal(ACERO), .585, .085, .120, 1, "media_luna_hoja", .009)]
arco_ = [arco_de_tiro(madera(rgb(.46, .20, .12)), recurvo=.10), cuerda_de_arco(color(LINO)), flecha(madera(MADERA_CLARA))]
cruzado = [(ruedo(.016), CREMA), (y(bandolera(.010), altura(.60, .80)), CREMA)]
saco = tunica(tela("reino", cruzado), .355, .138, .002, 1.02, nombre="saco")
trabaja = [cabeza, manos, Z.pierna(tela(LINO, tinte=1.0), 1.22, .115, nombre="pantalon", bajo=1.05), Z.pierna(tela(LINO), 1.02, .075, .16, "media"), Z.pie(tela(NEGRO), 1.05, "zapatilla"), saco, mangas, cinto(tela(OSCURO), nombre="faja_oscura"), arco_]
toga = lambda color_, capas_, n: [tunica(tela(color_, capas_), .070, .156, .003, 1.08, nombre=n), Z.brazo(tela(color_), 1.34, 1.0, 1.0, n + "_manga"),
                                  Z.antebrazo(tela(color_, [(arriba(.026), capas_[0][1])]), 1.45, hasta=.80, boca=2.2, nombre=n + "_ancha")]

ASPECTOS = {
    "soldado": (("asta", "dos", "arco"), [cuerpo, peto, hombro, bufanda, faja, casco, alabarda, arco_]),
    "general": (("asta", "dos", "arco"), [cuerpo, coraza(laminillas(ACERO, 15, .036, SEDA_ROJA), .012, .54, .772, "peto_acero"), hombreras(laminillas(ACERO, 7, .034, SEDA_ROJA), .118, .072, "hombreras_acero"), bufanda, faja, alabarda, arco_,
                                          copa(metal(ORO), [(.892, .072, .082, .082), (.900, .076, .086, .086), (.950, .062, .070, .072), (.990, .030, .034, .036), (1.030, .010, .010, .010)], "casco_oro"), velo(laminillas(ACERO, 14, .032, SEDA_ROJA), .770, .082, "cubrenuca_general", 0, 116),
                                          pluma(pelaje(SEDA_ROJA), 1.00, .135, 0, -.010, .07, .026, "borla"), capa(tela("reino", [(bordes(.018), ORO)]), .18)]),
    "rey": (("libre", "suelto", "arco"), [cabeza, manos, Z.pie(tela(NEGRO), 1.2, "bota_negra"), barba(.105, .72, "barba_rey", True), arco_,
                                          toga("reino", [(ruedo(.034), ORO), (delante(.024), ORO), (menos(ocelos(20, 8), ruedo(.05)), ORO)], "toga_rey"), cinto(metal(ORO), .572, .042, .014, "cinto_rey"),
                                          cuello(tela(SEDA_ROJA, [(ruedo(.018), ORO)]), .156, .700, .792, nombre="esclavina_rey"), taparrabo(tela(SEDA_ROJA, [(bordes(.010), ORO)]), .16, .040, "banda_rey", y=.120),
                                          copa(tela(NEGRO, [(altura(.0, .915), ORO)], polvo=False), [(.892, .062, .070, .074), (.900, .067, .076, .078), (.975, .060, .068, .070), (.982, .050, .055, .058)], "gorro_rey"),
                                          tabla_de_corona(color(NEGRO, .4), .070, .125), hoja_curva(metal(ACERO), [(0, .03), (0, .2), (0, .40), (0, .46)], [.017, .017, .014, .002], nombre="espada_recta"), puno(cuero(SEDA_ROJA), nombre="puno_recto")]),
    "aldeano": (("libre", "suelto", "arco"), [trabaja, rodete_, garrote()]),
    "constructor": (("carga", "suelto", "arco"), [trabaja, sombrero_cono(paja((.80, .67, .40), trenza=24)), de_constructor()]),
    "minero": (("hombro", "suelto", "arco"), [trabaja, casquete(tela(BLANCO, polvo=False), .890, .975, .008, "panuelo"), rodete(tela(BLANCO, polvo=False), nombre="nudo", clase=0), de_minero(cesto=paja((.66, .52, .28), trenza=26))]),
    "obrero": (("arma", "suelto", "arco"), [trabaja, rodete_, casquete(tela(OSCURO, polvo=False), .905, .930, .008, "vincha"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, Z.pie(tela(NEGRO), 1.2, "bota_docta"), barba(.080, .55, "barba_docta", True), toga("reino", [(ruedo(.026), NEGRO), (bandolera(.016), NEGRO)], "toga"), cinto(tela(NEGRO), nombre="faja_docta"),
                                         copa(tela(NEGRO, polvo=False), [(.890, .062, .070, .074), (.900, .067, .076, .078), (.945, .062, .062, .072), (.950, .040, .030, .070, .010), (.990, .034, .022, .050, .012)], "gorro_docto"), alas(color(NEGRO, .5)), de_cientifico()]),
    "espia": (("libre", "suelto", "arco"), [cabeza, manos, Z.pierna(tela(OSCURO), 1.18, .115, nombre="pantalon_oscuro", bajo=1.0), trabaja[3], trabaja[4], arco_, Z.brazo(tela(OSCURO), 1.2, .98, 1.0, "manga_oscura"), Z.antebrazo(tela(OSCURO), 1.1, nombre="puno_oscuro"),
                                            tunica(tela(OSCURO), .380, .132, nombre="saco_oscuro"), de_espia()]),
}
