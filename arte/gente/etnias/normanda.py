"""Los normandos. El soldado es el de arte/normandos/soldado, más detallado; acá están los otros ocho, con sus mismas piezas.

Los dibujos: arte/gente/originales.py normanda hoja.png. 7k-moderno. GPL-3.0-or-later.
"""
from pinceles import *
from vestuario import *
import piezas as Z

TEZ = ((1.10, 1.02, .98), (.76, .68, .62))
PELO = [(.26, .17, .10), (.46, .32, .19), (.47, .24, .12), (.61, .48, .31)]
CON_BARBA, CON_BIGOTE = .34, .18

PIEL, LANA, ARMINO = rgb(.80, .585, .455), rgb(.42, .33, .23), rgb(.90, .88, .82)
galon = [(ruedo(.020), CREMA)]
S = Z.del_soldado

cabeza, manos = Z.cabeza(cara(PIEL, "corto")), Z.mano(piel(PIEL))
calzas = Z.pierna(tela(LANA, [(altura(.06, .22), LINO * .8)], tinte=1.0), 1.10)
botas = Z.pie(cuero(CUERO), 1.12)
cintura = cinto(cuero(CUERO, [(delante(.014), BRONCE, {"metal": 1})]))
mangas = [Z.brazo(tela("reino", [(arriba(.014), CREMA)]), 1.18, .98, 1.05, "manga"), Z.antebrazo(tela(LINO, tinte=.8), 1.10, nombre="puño")]
sayo = tunica(tela("reino", [(ruedo(.020), CREMA), (arriba(.012), CREMA)]), .330, .142, nombre="sayo")
gente_ = [cabeza, manos, calzas, botas, cintura, mangas, sayo]
tiro = S("tablero", "arco", "cuerda", "estribo")
espada = S("hoja", "guarda", "empunadura", "pomo")

ASPECTOS = {
    "general": (("escudo_arma", "ballesta"), [S("sobreveste", "cota_baja", "manto", "cabeza", "manga", "antebrazo", "mano", "pulgar", "pierna", "bota", "escudo_frente", "escudo_lejos", "escudo_atras", "escudo_canto"),
                                              espada, tiro,
                                              casquete(metal(ACERO, [(altura(.88, .902), ORO, {"metal": 1}), (franjas(4, .16), ORO, {"metal": 1})]), .884, .992, .008, "yelmo_general", punta=.35), nasal(metal(ORO)),
                                              cresta(plumas(["reino", CREMA], 11, 1.0), .070, .150, .015, .985, nombre="cimera"),
                                              capa(tela("reino", [(bordes(.018), CREMA)]), .20)]),
    "rey": (("arma", "suelto", "ballesta"), [cabeza, manos, calzas, botas, espada, tiro, melena(.075), barba(.060, nombre="barba_rey", siempre=True),
                                             tunica(tela(rgb(.52, .11, .10), [(ruedo(.034), ORO), (delante(.020), ORO)]), .130, .158, nombre="toga_rey"), cinto(cuero(CUERO, [(franjas(12, .4), ORO, {"metal": 1})]), nombre="cinto_rey"),
                                             Z.brazo(tela(rgb(.52, .11, .10), [(arriba(.020), ORO)]), 1.22, .98, 1.1, "manga_rey"), Z.antebrazo(tela(LINO), 1.10, nombre="puño_rey"),
                                             capa(tela("reino", [(bordes(.026), ARMINO), (menos(rombos(9, .085, .10), bordes(.034)), ORO)]), .055, .205, .190, "manto_rey"),
                                             cuello(pelaje(ARMINO, [(manchas(34, .66), NEGRO)], .7), .162, .690, .795, .004, "armiño"), corona(metal(ORO), .905, .070, .068, 6)]),
    "aldeano": (("libre", "suelto", "ballesta"), [gente_, garrote(), tiro, casquete(tela(LINO, polvo=False), .872, .972, .006, "cofia")]),
    "constructor": (("carga", "suelto", "ballesta"), [gente_, tiro, de_constructor(), copa(tela(LANA, polvo=False), [(.893, .070, .080, .080), (.900, .076, .086, .086), (.925, .060, .070, .070), (.972, .036, .040, .044)], "birrete")]),
    "minero": (("hombro", "suelto", "ballesta"), [gente_, tiro, de_minero(), capucha(cuero(CUERO), "caperuza")]),
    "obrero": (("arma", "suelto", "ballesta"), [cabeza, manos, calzas, botas, sayo, Z.brazo(tela("reino", [(arriba(.016), CREMA)]), 1.22, .62, 1.05, "manga_corta"), Z.antebrazo(piel(PIEL), nombre="brazo_desnudo"), Z.brazo(piel(PIEL), nombre="brazo_piel"),
                                                tiro, de_obrero(), casquete(cuero(OSCURO), .895, .972, .007, "bonete")]),
    "cientifico": (("rollo", "suelto"), [cabeza, manos, botas, Z.pierna(tela(LANA), 1.0, .075, .28, "media"), de_cientifico(), barba(.085, nombre="barba_docta", siempre=True), melena(.03, nombre="melena_corta"),
                                         tunica(tela("reino", [(ruedo(.026), CREMA), (delante(.012), CREMA)]), .085, .150, .002, 1.12, nombre="toga"), Z.brazo(tela("reino"), 1.30, 1.0, 1.0, "manga_toga"),
                                         Z.antebrazo(tela("reino", [(arriba(.018), CREMA)]), 1.35, hasta=.80, boca=1.75, nombre="manga_ancha"),
                                         cuello(tela(LINO), .140, .706, .792, nombre="esclavina"), copa(tela(OSCURO, polvo=False), [(.890, .064, .072, .074), (.930, .070, .078, .080), (.968, .066, .072, .076), (.975, .040, .045, .048)], "gorra_docta")]),
    "espia": (("libre", "suelto", "ballesta"), [cabeza, manos, calzas, botas, cintura, mangas, tiro, tunica(tela(OSCURO), .380, .135, nombre="sayo_oscuro"), de_espia()]),
}
