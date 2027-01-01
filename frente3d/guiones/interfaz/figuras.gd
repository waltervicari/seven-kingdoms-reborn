# La figura tallada que lleva cada orden al lado de su texto, donde el botón del 2D tiene una. Salen de arte/interfaz/figuras.py.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name FigurasInterfaz
extends RefCounted

const MEDIDAS: Array[Vector2] = [Vector2(35, 30), Vector2(28, 24)]      # la que entre sin achicar la letra
const CHICA := Vector2(24, 20)      # y si no entra ninguna, ésta o una de ésas con la letra más chica: BotonInterfaz._achicar()
const DE := {
	Simulacion.ORDEN_CORONAR: "corona", Simulacion.ORDEN_CONSTRUIR: "martillo", Simulacion.ORDEN_ASENTAR: "bandera", Simulacion.ORDEN_AGRESIVAS: "soldado",
	Simulacion.ORDEN_ASCENDER: "estrella", Simulacion.ORDEN_DEGRADAR: "espada", Simulacion.ORDEN_PREMIAR: "medalla", Simulacion.ORDEN_PREMIAR_EN_EDIFICIO: "medalla", Simulacion.ORDEN_ZARPAR: "zarpa", Simulacion.ORDEN_VOLVER_AL_FUERTE: "al_fuerte",
	Simulacion.ORDEN_DEJAR_DE_ESPIAR: "tachado", Simulacion.ORDEN_AVISAR_DESERCION: "corre", Simulacion.ORDEN_DESEMBARCAR: "desembarca",
	Simulacion.ORDEN_VENDER: "monedas", Simulacion.ORDEN_DEMOLER: "bomba", Simulacion.ORDEN_CANCELAR_OBRA: "cancela", Simulacion.ORDEN_FABRICAR: "yunque",
	Simulacion.ORDEN_INVESTIGAR: "telescopio", Simulacion.ORDEN_PRODUCIR: "cambia", Simulacion.ORDEN_PRODUCIR_SOLA: "engranaje", Simulacion.ORDEN_PATRULLAR: "patrulla", Simulacion.ORDEN_DEFENDER: "soldado",
	Simulacion.ORDEN_INVOCAR_DIOS: "invoca", Simulacion.ORDEN_CONTRATAR_CARAVANA: "camello", Simulacion.ORDEN_SACAR_TRABAJADORES: "salen",
	Simulacion.ORDEN_PEDIR_REPARACION: "llave", Simulacion.ORDEN_TOMAR_EDIFICIO: "toma",
	Simulacion.ORDEN_RECLUTAR: "recluta", Simulacion.ORDEN_CONTRATAR: "recluta", Simulacion.ORDEN_CANCELAR_ENTRENAMIENTO: "cancela", Simulacion.ORDEN_ENTRENAR: "entrena", Simulacion.ORDEN_COBRAR_IMPUESTO: "cobra", Simulacion.ORDEN_SUBVENCIONAR: "regala",
	Simulacion.ORDEN_CAMBIAR_MISION: "ojo", Simulacion.ORDEN_PREMIAR_ESPIA: "medalla", Simulacion.ORDEN_SACAR_ESPIA: "salen", Simulacion.ORDEN_ASESINAR: "punal",
	Simulacion.ORDEN_TOMAR_CON_ESPIA: "toma",
}
# Las del mapa: la insignia de cada uno, lo que va al lado de la flecha del mouse y el nudo de un enlace. Con qué color se tiñe la piedra
const ORO := Color(1.0, 0.80, 0.36)
const ROJO := Color(1.0, 0.50, 0.40)
const VERDE := Color(0.66, 0.98, 0.52)
const EN_EL_MAPA := {
	"rey": ["corona", ORO], "general": ["estrella", Color.WHITE], "soldado": ["espada", Color.WHITE], "constructor": ["martillo", Color.WHITE], "minero": ["pico", Color.WHITE],
	"obrero": ["engranaje", Color.WHITE], "investigador": ["telescopio", Color.WHITE], "espia": ["vigila", Color.WHITE],
	"atacar": ["ataca", ROJO], "entrar": ["entra", ORO], "mover": ["mueve", VERDE], "prohibido": ["prohibido", ROJO], "bandera": ["bandera", VERDE],
	"enlace": ["enlace", ORO], "cortado": ["cortado", ROJO], "mudar": ["salen", Color.WHITE], "comerciar": ["monedas", ORO],
}
const ANCHO := 44.0            # de la figura con su aire, en los puntos en que está dibujada: el alto es 38
const DE_BOTON := {"SPYMENU": "ojo"}      # los botones del 2D que no dan ninguna orden
const DE_VARIANTE := {      # la que cambia con la variante del texto: la de un puerto, la de quien avisa
	[Simulacion.ORDEN_FABRICAR, 1000]: "astillero", [Simulacion.ORDEN_AVISAR_DESERCION, 1000]: "saluda",
}
const DE_DIOS := {2: "anima", 4: "lluvia", 5: "cura", 7: "mente", 8: "gente", 9: "elefante", 10: "escudo"}      # GOD_*
const DE_OFICIO := {1: "martillo", 2: "espada", 3: "pico", 4: "engranaje", 5: "telescopio", 6: "ojo", 7: "invoca", Simulacion.OFICIO_GENERAL: "estrella", Simulacion.OFICIO_REY: "corona"}      # SKILL_*


## "" si no lleva.
static func de(orden: int, variante := 0) -> String:
	if orden == Simulacion.ORDEN_PODER_DIVINO:
		return "tornado" if variante % 1000 == 200 else DE_DIOS.get(variante / 1000, "")
	return DE_VARIANTE.get([orden, variante], DE.get(orden, ""))


## La del botón que en el 2D tiene ese código: el de la página de una lección. "" si no lleva.
static func de_boton(sim: Simulacion, codigo: String) -> String:
	var orden := int(sim.texto("orden:" + codigo))
	return DE_BOTON.get(codigo, de(orden % 1000, orden - orden % 1000) if orden else "")


## La pone en el mapa, con ese ancho para la figura sola. Quien la dibuja tiene que filtrar con mipmaps.
static func poner(en: RID, cual: String, medio: Vector2, ancho: float) -> void:
	var va: Array = EN_EL_MAPA[cual]
	var t := textura(va[0])
	var m := Vector2(1.0, t.get_height() / float(t.get_width())) * ancho * ANCHO / 40.0
	RenderingServer.canvas_item_add_texture_rect(en, Rect2(medio - m / 2.0, m), t.get_rid(), false, va[1])


## Lo que lleva abajo una insignia o el nudo de un enlace: esmalte de ese color, en un aro de oro.
static func chapa(en: RID, medio: Vector2, radio: float, color: Color) -> void:
	var r := Rect2(medio, Vector2.ZERO).grow(radio)
	RenderingServer.canvas_item_add_texture_rect(en, r, ArteInterfaz.de("insignia_esmalte").get_rid(), false, color)
	RenderingServer.canvas_item_add_texture_rect(en, r, ArteInterfaz.de("insignia_aro").get_rid())


static func textura(cual: String) -> Texture2D:
	return ArteInterfaz.de("figura_" + cual)
