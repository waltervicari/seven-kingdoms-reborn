"""Los japoneses: casco con astas, placas atadas con cordón, hombreras grandes y sable a dos manos.

Los dibujos: arte/gente/originales.py japonesa hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.08, 1.04, 1.01), (.82, .77, .72))
PELO = [(.05, .045, .045), (.06, .05, .05), (.08, .06, .05), (.32, .31, .30)]
CON_BARBA, CON_BIGOTE = .06, .16

PIEL, PIZARRA, ROJO, SOMBRA = rgb(.83, .64, .48), rgb(.36, .37, .41), rgb(.62, .11, .08), rgb(.16, .165, .20)

cabeza, manos = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL))
hakama = Z.pierna(tela("reino"), 1.30, .17, nombre="hakama", bajo=1.06)
canilleras = Z.pierna(metal(PIZARRA, [(aros(.040, .14), CUERO), (arriba(.012), "reino")]), 1.16, .075, .245, "canilleras")
pies = Z.pie(tela(SOMBRA), 1.02)
mangas = [Z.brazo(tela("reino"), 1.24, .98, 1.0, "manga"), Z.antebrazo(tela("reino", [(menos(altura(.40, .62), arriba(.010)), PIZARRA, {"metal": 1})]), 1.12, nombre="guantelete")]
peto = coraza(laminillas(ACERO, 17, .032, "reino"), .012, .545, .772)
faldon = falda(laminillas(PIZARRA, 15, .034, "reino"), .375, .575, .146, .108, 7, .009, "faldon", 2.6)
sode = hombreras(laminillas("reino", 8, .030, CREMA, False), .150, .080, "sode", .016, 1.25)
casco = [casquete(metal(PIZARRA, [(franjas(10, .10), ACERO, {"metal": 1}), (altura(.86, .902), "reino")]), .884, .985, .014, "casco"), velo(laminillas(PIZARRA, 16, .026, "reino"), .795, .092, "cubrenuca", 0, 122)]
astas = media_luna(color("reino", .45))
vaina = [vaina_al_cinto(cuero(NEGRO, [(ruedo(.02), ORO)]), .46, .019, .05), puno_al_cinto(cuero(OSCURO, [(rombos(2, .03, .16), CREMA)]))]
katana = [hoja_curva(metal(rgb(.86, .875, .89)), [(0, .04), (-.004, .18), (-.018, .34), (-.044, .50), (-.066, .585)], [.0155, .0155, .0150, .0140, .003]), puno(cuero(OSCURO, [(rombos(2, .03, .16), CREMA)]), -.10), guarda(metal(ORO), ancho=.026, redonda=True)]
armado = [cabeza, manos, hakama, canilleras, pies, mangas, vaina, katana]
rodete_ = rodete(z=.978, r=.021, y=.016)
kimono = tunica(tela("reino", [(ruedo(.014), CREMA), (y(bandolera(.012), altura(.62, .80)), CREMA)]), .330, .136, .002, 1.03, nombre="kimono")
trabaja = [cabeza, manos, Z.pierna(tela(rgb(.62, .60, .54), tinte=1.0), 1.12, .13, nombre="pantalon"), Z.pierna(piel(PIEL), 1.0, .075, .15, "canilla"), Z.pie(paja((.72, .58, .34)), 1.0, "sandalia"), kimono,
           Z.brazo(tela("reino"), 1.30, 1.0, 1.05, "manga_ancha"), Z.antebrazo(piel(PIEL), nombre="antebrazo_piel"), cinto(tela(SOMBRA), nombre="obi")]
toga = lambda c, borde, n: [tunica(tela(c, [(ruedo(.022), borde), (bandolera(.013), borde)]), .075, .160, .004, 1.08, nombre=n), Z.brazo(tela(c), 1.38, 1.0, 1.0, n + "_manga"), Z.antebrazo(tela(c, [(arriba(.022), borde)]), 1.5, hasta=.80, boca=2.4, nombre=n + "_ancha")]

ASPECTOS = {
    "soldado": (("libre", "sable", "suelto"), [armado, peto, faldon, sode, casco, astas]),
    "general": (("libre", "sable", "suelto"), [armado, faldon, sode, casco, coraza(laminillas(ROJO, 17, .032, ORO, False), .012, .545, .772, "peto_rojo"), media_luna(metal(ORO), .135, .125, .925, -.090, .010, "luna_general"),
                                               capa(tela("reino", [(bordes(.018), ORO)]), .24, .180, .155)]),
    "rey": (("libre", "sable", "suelto"), [armado, casquete(metal(ORO), .884, .990, .016, "casco_oro"), velo(laminillas(NEGRO, 16, .026, ORO, False), .785, .100, "cubrenuca_rey", 0, 122), media_luna(metal(ORO), .165, .170, .925, -.092, .012, "luna_rey"),
                                           coraza(laminillas(NEGRO, 17, .032, ORO, False), .012, .545, .772, "peto_rey"), falda(laminillas(NEGRO, 15, .034, ORO, False), .360, .575, .152, .108, 7, .009, "faldon_rey", 2.6),
                                           hombreras(laminillas(ORO, 8, .030, "reino"), .160, .086, "sode_rey", .018, 1.25), capa(tela("reino", [(bordes(.026), ORO), (menos(rombos(8, .12, .10), bordes(.05)), CREMA)]), .055, .205, .190, "manto_rey")]),
    "aldeano": (("libre", "suelto"), [trabaja, rodete_, garrote()]),
    "constructor": (("carga", "suelto"), [trabaja, rodete_, casquete(tela(BLANCO, polvo=False), .905, .932, .009, "vincha"), de_constructor()]),
    "minero": (("hombro", "suelto"), [trabaja, sombrero_cono(paja((.78, .64, .38), trenza=24), .125, .895, .975), de_minero()]),
    "obrero": (("arma", "suelto"), [trabaja, rodete_, casquete(tela(SOMBRA, polvo=False), .890, .975, .008, "panuelo"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, Z.pie(tela(NEGRO), 1.1, "zueco"), toga("reino", BLANCO, "toga"), cinto(tela(SOMBRA), nombre="obi_docto"), barba(.060, .5, "barba_docta", True),
                                         copa(tela(NEGRO, polvo=False), [(.900, .056, .064, .066), (.908, .060, .068, .070), (.960, .046, .050, .066, .004), (1.045, .034, .030, .050, .020), (1.055, .022, .020, .034, .024)], "eboshi"), de_cientifico()]),
    "espia": (("libre", "suelto"), [cabeza, manos, Z.pierna(tela(SOMBRA), 1.14, .115, nombre="pantalon_oscuro"), Z.pierna(tela(SOMBRA), 1.0, .075, .15, "media_oscura"), pies, Z.brazo(tela(SOMBRA), 1.16, .98, 1.0, "manga_oscura"), Z.antebrazo(tela(SOMBRA), 1.08, nombre="puno_oscuro"),
                                    tunica(tela(SOMBRA), .390, .128, nombre="saco_oscuro"), de_espia()]),
}
