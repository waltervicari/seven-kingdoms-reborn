"""Los vikingos: túnica, piel al hombro, casco con cuernos y hacha de dos hojas; el escudo va a la espalda.

Los dibujos: arte/gente/originales.py vikinga hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.10, 1.03, 1.00), (.84, .76, .72))
PELO = [(.66, .46, .24), (.58, .28, .12), (.78, .62, .38), (.34, .22, .13)]
CON_BARBA, CON_BIGOTE = .78, .12

PIEL, LOBO, OSO, HUESO = rgb(.84, .62, .49), rgb(.56, .54, .50), rgb(.27, .19, .13), rgb(.86, .80, .66)

cabeza, manos = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL))
barba_, barbon = barba(.050), barba(.085, nombre="barbon", siempre=True)
calzon = Z.pierna(tela(rgb(.36, .29, .22), [(altura(.05, .215), LOBO), (menos(aros(.030, .25), altura(.215, .6)), CUERO)], tinte=1.0), 1.14, nombre="calzon")
botas = [Z.pie(cuero(CUERO), 1.18), Z.pierna(pelaje(OSO, largo=.8), 1.42, .150, .215, "vuelta_de_piel")]
mangas = [Z.brazo(tela("reino"), 1.20, .98, 1.0, "manga"), Z.antebrazo(tela("reino", [(arriba(.045), CUERO)]), 1.12, nombre="puno_manga")]
sayo = tunica(tela("reino", [(ruedo(.022), CREMA), (y(zigzag(22, .022, .16), ruedo(.022)), rgb(.45, .16, .10))]), .345, .145, nombre="sayo")
correa = cinto(cuero(CUERO, [(delante(.016), HIERRO, {"metal": 1})]))
cuerpo = [cabeza, manos, calzon, botas, mangas, sayo, correa]
piel_ = cuello(pelaje(LOBO, largo=1.4), .170, .690, .795, .008, "piel_de_lobo", 11, .008)
casco = [casquete(metal(ACERO, [(altura(.86, .905), BRONCE, {"metal": 1}), (delante(.008), BRONCE, {"metal": 1})]), .886, .985, .010, "casco"), nasal(metal(BRONCE)), cuernos(color(HUESO, .55))]
hacha = [asta(madera(MADERA), -.16, .46, .0130, "cabo_hacha"), hoja_hacha(metal(ACERO), .375, .150, .140, 1, "hacha_1", .014), hoja_hacha(metal(ACERO), .375, .150, .140, -1, "hacha_2", .014)]
rodela = escudo_redondo(madera(rgb(.66, .50, .32), [(rayos(4, .5), rgb(.60, .13, .09)), (anillo(.128, .2), HIERRO, {"metal": 1}), (anillo(-.1, .036), HIERRO, {"metal": 1})], veta=(1, 1, .1)), .150, .020, .022, "rodela", espalda=True)

ASPECTOS = {
    "soldado": (("arma", "suelto"), [cuerpo, barba_, piel_, casco, hacha, rodela]),
    "general": (("arma", "suelto"), [cuerpo, barbon, hacha, cuello(pelaje(OSO, largo=1.5), .182, .680, .797, .010, "piel_de_oso", 11, .009), capa(tela("reino", [(bordes(.018), CREMA)]), .20),
                                     casquete(metal(ORO, [(franjas(4, .5), ACERO, {"metal": 1})]), .886, .988, .011, "casco_general"), nasal(metal(ORO), nombre="nasal_oro"), cuernos(color(HUESO, .55), .150, .105, .021, "cuernos_general")]),
    "rey": (("arma", "suelto"), [cabeza, manos, calzon, botas, hacha, barba(.120, 1.15, "barba_rey", True), melena(.085),
                                 tunica(tela(rgb(.30, .18, .12), [(ruedo(.034), ORO), (delante(.018), ORO)]), .230, .152, nombre="tunica_rey"), cinto(cuero(CUERO, [(franjas(10, .5), ORO, {"metal": 1})]), nombre="cinto_rey"),
                                 Z.brazo(escamas(ACERO, 16, .020), 1.22, .98, 1.0, "manga_cota"), Z.antebrazo(cuero(CUERO, [(aros(.034, .4), ORO, {"metal": 1})]), 1.16, nombre="muñequera"),
                                 capa(tela("reino", [(bordes(.026), LOBO)]), .070, .205, .190, "manto_rey"), cuello(pelaje(rgb(.84, .82, .78), largo=1.6), .190, .675, .800, .012, "piel_blanca", 11, .010),
                                 corona(metal(ORO), .902, .060, .070, 6), cuernos(metal(ORO, [(arriba(.05), HUESO)]), .135, .100, .021, "cuernos_rey", 0, .915)]),
    "aldeano": (("libre", "suelto"), [cuerpo, barba_, melena(.050, nombre="melena_corta"), garrote()]),
    "constructor": (("carga", "suelto"), [cuerpo, barba_, casquete(tela(LOBO, polvo=False), .885, .985, .009, "gorro_lana", punta=.3), coraza(cuero(CUERO_CLARO, [(bordes(.0), CUERO)]), .010, .52, .765, "chaleco"), de_constructor()]),
    "minero": (("hombro", "suelto"), [cuerpo, barba_, capucha(cuero(rgb(.38, .25, .15)), "caperuza"), de_minero()]),
    "obrero": (("arma", "suelto"), [cabeza, manos, calzon, botas, sayo, barbon, Z.brazo(piel(PIEL), nombre="brazo_piel"), Z.antebrazo(piel(PIEL, [(arriba(.055), CUERO)]), nombre="antebrazo_piel"),
                                    casquete(cuero(OSCURO), .892, .975, .007, "bonete"), de_obrero()]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, botas[0], barba(.140, 1.1, "barba_escaldo", True), melena(.080, nombre="melena_escaldo"), tunica(tela("reino", [(ruedo(.030), CREMA), (delante(.012), CREMA)]), .090, .150, .002, 1.10, nombre="toga"),
                                         Z.brazo(tela("reino"), 1.28, 1.0, 1.0, "manga_toga"), Z.antebrazo(tela("reino", [(arriba(.018), CREMA)]), 1.32, hasta=.80, boca=1.7, nombre="manga_ancha"),
                                         cuello(pelaje(LOBO, largo=1.0), .150, .704, .792, .004, "piel_angosta"), casquete(pelaje(OSO, largo=.8), .888, .980, .014, "gorro_piel"), de_cientifico()]),
    "espia": (("libre", "suelto"), [cabeza, manos, calzon, botas, mangas, barba_, tunica(tela(OSCURO), .370, .138, nombre="sayo_oscuro"), de_espia()]),
}
