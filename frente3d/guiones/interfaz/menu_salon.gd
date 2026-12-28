# El salón de la fama: los seis mejores puntajes, con la misma regla que el 2D (HallOfFame::add_hall_of_fame), en un archivo propio. Con un botón, los del 2D, que
# sólo se leen: HALLFAME.DAT no se escribe nunca. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuSalon
extends RefCounted

const PUESTOS := 6
const DEL_2D := "HALLFAME.DAT"

enum { NOMBRE, PUNTAJE, POBLACION, DESDE, HASTA, DIFICULTAD, DIA }      # las columnas del archivo: las de Simulacion.salon(), y el día en que se anotó


# En una prueba, en su carpeta
static func ruta() -> String:
	var pedida := OS.get_environment("SKCONFIG")
	return (pedida if pedida else "user://").path_join("salon3d.tsv")


static func leer() -> Array[PackedStringArray]:
	return _puestos(FileAccess.get_file_as_string(ruta()) if FileAccess.file_exists(ruta()) else "")


static func _puestos(texto: String) -> Array[PackedStringArray]:
	var r: Array[PackedStringArray] = []
	for l in texto.split("\n", false):
		var c := l.split("\t")
		if c.size() > DIFICULTAD:
			r.append(c)
	return r


## Al terminar una partida, una sola vez. Devuelve en qué puesto entró, o 0. Con el mismo puntaje que otro, va abajo.
static func anotar(sim: Simulacion) -> int:
	var este := _puestos(sim.salon())
	if este.is_empty() or int(este[0][PUNTAJE]) <= 0:
		return 0
	var puestos := leer()
	var k := 0
	while k < puestos.size() and int(este[0][PUNTAJE]) <= int(puestos[k][PUNTAJE]):
		k += 1
	if k >= PUESTOS:
		return 0
	este[0].append(Time.get_date_string_from_system())
	puestos.insert(k, este[0])
	var parte := ruta() + ".parte"         # entero o nada
	var f := FileAccess.open(parte, FileAccess.WRITE)
	if f == null:
		push_error("no se pudo anotar en el salón de la fama: ", parte)
		return 0
	for p in puestos.slice(0, PUESTOS):
		f.store_line("\t".join(p))
	f.close()
	return k + 1 if DirAccess.rename_absolute(parte, ruta()) == OK else 0


var del_original := false      # se ven los del 2D
var _menu: MenuInterfaz


func _los_del_2d(menu: MenuInterfaz) -> Array[PackedStringArray]:
	var r: Array[PackedStringArray] = []
	for carpeta in menu._carpetas():
		for c in _puestos(menu.i.sim.salon(carpeta.path_join(DEL_2D))):
			if not c in r:
				r.append(c)
	r.sort_custom(func(a: PackedStringArray, b: PackedStringArray) -> bool: return int(a[PUNTAJE]) > int(b[PUNTAJE]))
	return r


## El título y las seis placas de OGAMHALL.cpp. Los puntajes hechos en el 2D, con el botón de abajo.
func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	var h := menu.piedra
	var viejos := _los_del_2d(menu)
	del_original = del_original and not viejos.is_empty()
	var puestos := viejos if del_original else leer()
	h.pared("fondo", 195.0)
	if LaminasMenu.de("salon"):
		var fondo := h._hay["pared"].pieza as TextureRect
		h._hay["pared"].mide = func(_u: float) -> void:
			fondo.texture = LaminasMenu.del_salon(h.size.aspect())
			var t := fondo.texture.get_size()
			fondo.size = t * maxf(h.size.x / t.x, h.size.y / t.y)
			fondo.position = (h.size - fondo.size) / 2.0
	h.letra("titulo_salon", Rect2(60, 18, 680, 62), menu._t("salon"), "cartel_grande")
	if del_original:
		h.letra("titulo_2d", Rect2(200, 74, 400, 22), menu._t("salon_del_2d"), "nota")
	for k in PUESTOS:
		var r := Rect2(102, 97 + k * 76, 593, 64)
		var este: bool = not del_original and k + 1 == menu.puesto
		h.losa("placa%d" % k, r, {"radios": Vector2(2, 2), "canto": 3.6, "alto": 1.2, "filete": 0.8, "hilo": 4.6 if este else 0.0, "sombra": 5.0, "tono": Color(1.06, 0.98, 0.80) if este else Color(1.05, 1.05, 1.05), "corrida": Vector2(k * 61, k * 37)})
		if k >= puestos.size():
			continue
		var c := puestos[k]
		h.letra("nombre%d" % k, Rect2(r.position + Vector2(16, 6), Vector2(420, 28)), "%d. %s %s" % [k + 1, menu._t("rey"), c[NOMBRE] if c[NOMBRE] else menu._t("sin_nombre")], "solapa", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "grupo": "nombres"})
		if c.size() > DIA:
			h.letra("dia%d" % k, Rect2(r.position + Vector2(440, 8), Vector2(140, 24)), c[DIA], "renglon_chico", {"lado": HORIZONTAL_ALIGNMENT_RIGHT, "grupo": "dias"})
		var van := [["puntos", TemaInterfaz.miles(int(c[PUNTAJE]))], ["poblacion", TemaInterfaz.miles(int(c[POBLACION]))], ["periodo", "%s-%s" % [c[DESDE], c[HASTA]]], ["dificultad", c[DIFICULTAD]]]
		for q in 4:
			h.letra("%s%d" % [van[q][0], k], Rect2(r.position + Vector2([36, 158, 292, 444][q], 34), Vector2([118, 130, 148, 142][q], 24)), menu._t("rotulo_y_valor") % [menu._t(van[q][0]), van[q][1]], "rotulo", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "grupo": "datos"})
	MenuPortada._placa(h, 0, "volver", menu._t("volver"), menu.atras)
	if viejos:
		h.boton("de_cual", Rect2(635, 557, 155, 39), {"forma": "oscura", "renglones": 2, "texto": menu._t("salon" if del_original else "salon_del_2d"), "tocar": func() -> void:
			del_original = not del_original
			menu.armar()}, HojaMenu.ABAJO_DERECHA)
