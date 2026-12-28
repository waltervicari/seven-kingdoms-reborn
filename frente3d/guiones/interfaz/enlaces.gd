# Con qué se conecta el pueblo o el edificio propio elegido, como las líneas del 2D: dorada si anda, cortada si alguno de los dos lados la
# cortó. Un clic en la línea, o en su nudo, la corta o la une. Con el derecho en el nudo va gente: del pueblo, uno a trabajar en ese
# edificio; del edificio, el trabajador elegido a vivir en ese pueblo. En los otros pueblos de la misma red, clic muda a uno y el derecho
# a diez. Qué se puede, lo dice la simulación. GPL-3.0-or-later. Parte de 7k-moderno.
class_name EnlacesInterfaz
extends Control

const ABIERTO := Color(0.42, 0.31, 0.16)      # el esmalte del nudo
const CERRADO := Color(0.24, 0.20, 0.17)
const RADIO := 14.0            # del nudo, en píxeles
const AL_LADO := 6.0           # a cuánto de la línea cuenta como tocarla
const NUDO := 0.62             # a qué altura de la línea va
const MUDANZA := 10            # cuánta gente con el clic derecho

var i: Interfaz3D
var sobre := {}                # el que tiene el mouse encima, o vacío
var lista: Array[Dictionary] = []


func _init() -> void:
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)


## Cada vez que se arma el panel.
func leer(filas: PackedInt32Array) -> void:
	lista.clear()
	var e := i.eleccion
	if not e.clase in ["e", "p"] or not e.ids or not i.indice.esta(e.ids[0]) or not i.indice.es_propio(e.ids[0]):
		sobre = {}
		return
	var yo := i.indice.recno(e.ids[0])
	for f in range(0, filas.size(), Simulacion.ENLACE_CAMPOS):
		var clase := char(filas[f + Simulacion.ENLACE_CLASE])
		var otro := filas[f + Simulacion.ENLACE_RECNO]
		if i.indice.id_de(clase, otro):
			lista.append({"que": "enlace", "clase": clase, "recno": otro, "id": i.indice.id_de(clase, otro), "aca": filas[f + Simulacion.ENLACE_PRENDIDO] == 1,
					"alla": filas[f + Simulacion.ENLACE_PRENDIDO_ALLA] == 1, "se_cambia": filas[f + Simulacion.ENLACE_SE_CAMBIA] == 1})
	if e.clase == "p":
		for otro in destinos(yo):
			lista.append({"que": "mudar", "clase": "p", "recno": otro, "id": i.indice.id_de("p", otro), "aca": true, "alla": true, "se_cambia": true})


## Los pueblos a donde se puede mudar gente de éste, de la raza elegida en su panel.
func destinos(yo: int) -> Array[int]:
	var r: Array[int] = []
	var t := i.indice.pueblos
	for f in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		var otro := t[f + Simulacion.PUEBLO_RECNO]
		if otro != yo and t[f + Simulacion.PUEBLO_PROPIO] and i.sim.puedo(Simulacion.ORDEN_MIGRAR, PackedInt32Array(), PackedInt32Array([yo, otro, i.panel.raza, 1])) == 0:
			r.append(otro)
	return r


## En cada cuadro: dónde va cada uno en la pantalla y cuál tiene el mouse encima.
func mirar() -> void:
	sobre = {}
	if lista.is_empty() or not i.eleccion.ids or not i.indice.esta(i.eleccion.ids[0]):
		return
	var a := i.eleccion.volumen(i.eleccion.ids[0]).get_center()
	var entra := Rect2(Vector2.ZERO, get_viewport_rect().size).grow_individual(-RADIO - 4, -TemaInterfaz.BARRA_ALTO - RADIO - 4, -TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN - RADIO, -RADIO - 4)
	var libre := not i.raton_sobre_la_interfaz() and not i.obra.activa and i.eleccion.recuadro.size == Vector2.ZERO
	var cerca := INF
	var tapan := i.avisos.tapan()
	for l in lista:
		l.se_ve = false
		if not i.indice.esta(l.id):
			continue
		var b := i.eleccion.volumen(l.id).get_center()
		if i.camara.is_position_behind(a) or i.camara.is_position_behind(b):
			continue
		l.desde = i.camara.unproject_position(a)
		l.hasta = i.camara.unproject_position(b)
		l.se_ve = true
		# el nudo, cerca del otro; si ahí no se ve, más acá. El de mudar va en el pueblo
		var parte := NUDO if l.que == "enlace" else 1.0
		var tope := 0.2 if l.que == "enlace" else 0.7
		while parte > tope and not _al_aire((l.desde as Vector2).lerp(l.hasta, parte), entra, tapan):
			parte -= 0.04
		l.nudo = (l.desde as Vector2).lerp(l.hasta, parte)
		if l.que == "mudar" and parte <= tope:
			l.se_ve = false                    # para el que no está a la vista, la lista del panel
		if libre and l.se_ve and l.se_cambia:
			var lejos := (l.nudo as Vector2).distance_to(i.eleccion.raton)
			if lejos <= RADIO + 3.0 and lejos < cerca:
				cerca = lejos
				sobre = l
	if sobre or not libre or i.eleccion.que_hay(i.eleccion.raton):
		return
	for l in lista:                    # la línea, donde no tape nada que se pueda elegir
		if l.se_ve and l.se_cambia and l.que == "enlace":
			var lejos := Geometry2D.get_closest_point_to_segment(i.eleccion.raton, l.desde, l.hasta).distance_to(i.eleccion.raton)
			if lejos <= AL_LADO and lejos < cerca:
				cerca = lejos
				sobre = l


func _al_aire(p: Vector2, entra: Rect2, tapan: Array[Rect2]) -> bool:
	return entra.has_point(p) and not tapan.any(func(r: Rect2) -> bool: return r.grow(RADIO + 3.0).has_point(p))


## Un clic. Cierto si era acá, aunque no se haya podido.
func tocar(derecho: bool) -> bool:
	if sobre.is_empty():
		return false
	var yo := i.indice.recno(i.eleccion.ids[0])
	var otro: int = sobre.recno
	if sobre.que == "mudar":
		mudar(otro, MUDANZA if derecho else 1)
	elif not derecho:
		var orden: int = Simulacion.ORDEN_ENLAZAR_PUEBLO if i.eleccion.clase == "p" else Simulacion.ORDEN_ENLAZAR_EDIFICIO if sobre.clase == "p" else Simulacion.ORDEN_ENLAZAR_EDIFICIOS
		i.dar(orden, PackedInt32Array([yo, otro, int(not sobre.aca)]))
	elif i.eleccion.clase == "p":
		i.dar(Simulacion.ORDEN_TRAER_GENTE, PackedInt32Array([otro, yo, i.panel.raza]))
	elif sobre.clase == "p" and i.panel.trabajador:
		i.dar(Simulacion.ORDEN_MUDAR_TRABAJADOR, PackedInt32Array([yo, i.panel.trabajador, otro]))
	return true


func mudar(destino: int, cuantos: int) -> void:
	i.dar(Simulacion.ORDEN_MIGRAR, PackedInt32Array([i.indice.recno(i.eleccion.ids[0]), destino, i.panel.raza, cuantos]))


func _draw() -> void:
	if not i.hay_partida():
		return
	if i.obra.activa:
		_de_la_obra()
		return
	for l in lista:
		if l.get("se_ve", false) and l.que == "enlace":
			_linea(l)
	for l in lista:
		if l.get("se_ve", false) and l.se_cambia:
			var lado := RADIO * (1.25 if l == sobre else 1.0)
			FigurasInterfaz.chapa(get_canvas_item(), l.nudo, lado + 3.0, ABIERTO if l.aca and l.alla else CERRADO)
			var que := "mudar" if l.que == "mudar" else "enlace" if l.aca and l.alla else "cortado"
			FigurasInterfaz.poner(get_canvas_item(), que, l.nudo, lado * 1.72)
	if sobre:
		_decir()


# Desde la figura de lo que se va a construir, con qué quedaría enlazado
func _de_la_obra() -> void:
	if i.obra.enlaces.is_empty():
		return
	var c := Vector2(i.obra.esquina) + Vector2(i.obra.planta) / 2.0 - Vector2.ONE * Mapa3D.MITAD
	var a := Vector3(c.x, i.mapa.altura(c.x, c.y) + 0.6, c.y)
	if i.camara.is_position_behind(a):
		return
	var desde := i.camara.unproject_position(a)
	for f in range(0, i.obra.enlaces.size(), Simulacion.ENLACE_CAMPOS):
		var id := i.indice.id_de(char(i.obra.enlaces[f + Simulacion.ENLACE_CLASE]), i.obra.enlaces[f + Simulacion.ENLACE_RECNO])
		if not id:
			continue
		var b := i.eleccion.volumen(id).get_center()
		if i.camara.is_position_behind(b):
			continue
		var hasta := i.camara.unproject_position(b)
		draw_line(desde, hasta, Color(0.05, 0.035, 0.02, 0.6), 5.0, true)
		draw_line(desde, hasta, TemaInterfaz.ORO, 2.5, true)
		draw_circle(hasta, 6.0, Color(0.05, 0.035, 0.02, 0.9), true, -1.0, true)
		draw_circle(hasta, 4.5, TemaInterfaz.ORO, true, -1.0, true)


func _linea(l: Dictionary) -> void:
	var vive: bool = l.clase == "p" and l.recno == i.panel.vive_en         # la casa del trabajador elegido
	var grosor := 4.0 if l == sobre or vive else 2.0
	if l.aca and l.alla:
		draw_line(l.desde, l.hasta, Color(TemaInterfaz.ORO, 0.9 if l == sobre or vive else 0.5), grosor, true)
	else:
		draw_dashed_line(l.desde, l.hasta, Color(TemaInterfaz.ROJO if l == sobre else Color(0.16, 0.13, 0.10), 0.75), grosor, 10.0, true, true)


# Con quién es, y qué hace cada botón del mouse
func _decir() -> void:
	var t := PackedStringArray([i.nombre_de(sobre.id)])
	if sobre.que == "mudar":
		t.append(i.sim.texto("mudar_ayuda"))
	else:
		t.append(i.sim.texto("cortar_enlace" if sobre.aca else "unir_enlace"))
		if sobre.aca and not sobre.alla:
			t.append(i.sim.texto("enlace_ajeno"))
		if i.eleccion.clase == "p" and i.indice.es_propio(sobre.id):
			t.append(i.sim.texto("enlace_gente"))
		elif i.eleccion.clase == "e" and sobre.clase == "p" and i.panel.trabajador:
			t.append(i.sim.texto("enlace_mudar"))
	var letra := get_theme_default_font()
	var ancho := 0.0
	for r in t:
		ancho = maxf(ancho, letra.get_string_size(r, HORIZONTAL_ALIGNMENT_LEFT, -1, TemaInterfaz.CHICA + 1).x)
	var caja := Rect2(sobre.nudo + Vector2(RADIO + 12, -14), Vector2(ancho + 20, t.size() * 21 + 12))
	caja.position = caja.position.clamp(Vector2(4, TemaInterfaz.BARRA_ALTO + 4), (get_viewport_rect().size - caja.size - Vector2(TemaInterfaz.COLUMNA + 20, 4)).max(Vector2(4, 50)))
	draw_style_box(TemaInterfaz.caja(Color(TemaInterfaz.FONDO, 0.96), TemaInterfaz.BORDE, 1, 0, 4), caja)
	for k in t.size():
		draw_string(letra, caja.position + Vector2(10, 22 + k * 21), t[k], HORIZONTAL_ALIGNMENT_LEFT, -1, TemaInterfaz.CHICA + 1, TemaInterfaz.ORO if k == 0 else TemaInterfaz.LETRA)
