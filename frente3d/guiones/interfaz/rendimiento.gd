# Cómo anda el juego en esta PC, con Ctrl+F: los cuadros por segundo, cuánto tardan la placa y el procesador en cada uno, la memoria, cuánto hay en la partida, y
# qué lo frena. Mientras está cerrado no mide nada. No tapa los clics: se juega con él abierto. GPL-3.0-or-later. Parte de 7k-moderno.
class_name RendimientoInterfaz
extends PanelContainer

const ENTRE := 0.5                  # segundos entre una lectura y otra: más seguido, los números no se pueden leer
const RATO := 5.0                   # el momento más lento es el de los últimos tantos segundos
const SOBRA := 0.6                  # si usa menos que esta parte del tiempo de un cuadro, hay lugar para más calidad
const ANCHO := 400.0
const GB := 1073741824.0

var i: Interfaz3D
var placa := 0.0                    # milisegundos por cuadro, los del medio desde la última lectura
var procesador := 0.0
var veredicto := ""                 # la clave del texto

var _filas := GridContainer.new()
var _dice := TemaInterfaz.letrero("", TemaInterfaz.CHICA + 1, TemaInterfaz.ORO)
var _titulo := TemaInterfaz.letrero("", TemaInterfaz.NORMAL, TemaInterfaz.ORO, true)
var _valores := {}
var _de_placa := PackedFloat32Array()
var _de_procesador := PackedFloat32Array()
var _cuadros := []                  # [cuándo terminó, cuánto tardó], de los últimos RATO segundos
var _empezo := 0
var _ultimo := 0
var _desde := 0.0
var _partida_us := 0
var _partida_pasos := 0


func _init() -> void:
	visible = false
	mouse_filter = MOUSE_FILTER_IGNORE
	TemaInterfaz.de_piedra(self)
	add_theme_stylebox_override("panel", CajaPiedra.de("losa", Color(1.06, 1.02, 0.93), ["losa", "filete_fino"], 9.0))      # como la de las noticias
	var v := VBoxContainer.new()
	v.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(v)
	_filas.columns = 2
	_filas.mouse_filter = MOUSE_FILTER_IGNORE
	_filas.add_theme_constant_override("h_separation", 14)
	_filas.add_theme_constant_override("v_separation", 1)
	_dice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dice.custom_minimum_size.x = ANCHO
	for n: Control in [_titulo, _filas, _dice]:
		v.add_child(n)


func cambiar() -> void:
	visible = not visible
	i.p.nitidez.medir_siempre(visible)
	if visible:
		get_tree().process_frame.connect(_empieza)
		RenderingServer.frame_pre_draw.connect(_dibuja)
		_cuadros.clear()
		_ultimo = 0
		_desde = 0.0
		_partida_us = i.p.tardo_us
		_partida_pasos = i.p.pasos
		_escribir()
	else:
		get_tree().process_frame.disconnect(_empieza)
		RenderingServer.frame_pre_draw.disconnect(_dibuja)


func _empieza() -> void:
	_empezo = Time.get_ticks_usec()
	if _ultimo:
		_cuadros.append([_empezo, (_empezo - _ultimo) / 1000.0])
	_ultimo = _empezo
	while _cuadros and _cuadros[0][0] < _empezo - RATO * 1e6:
		_cuadros.pop_front()


# Lo que hace el procesador en un cuadro: lo del juego, hasta acá, y preparar el dibujo. Sin lo que espera a la pantalla, que no es trabajo
func _dibuja() -> void:
	if _empezo == 0:
		return
	var vp := get_viewport().get_viewport_rid()
	_de_procesador.append((Time.get_ticks_usec() - _empezo) / 1000.0 + RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu())
	_de_placa.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))


## En cada cuadro.
func mirar(delta: float) -> void:
	if not visible:
		return
	_desde += delta
	if _desde >= ENTRE:
		_desde = 0.0
		_escribir()
	size = Vector2.ZERO
	position = Vector2(get_parent_area_size().x - TemaInterfaz.COLUMNA - 3 * TemaInterfaz.MARGEN - size.x, TemaInterfaz.BARRA_ALTO + TemaInterfaz.MARGEN)


static func _del_medio(v: PackedFloat32Array) -> float:
	if v.is_empty():
		return 0.0
	v.sort()
	return v[v.size() / 2]


## Qué lo frena: la clave del texto. "cabe", los milisegundos que tiene un cuadro para que entren todos los de la pantalla.
static func que_frena(cuadros: float, de_placa: float, de_procesador: float, cabe: float, es_la_maxima := false) -> String:
	if cuadros >= 0.93 * 1000.0 / cabe:
		if maxf(de_placa, de_procesador) > cabe * SOBRA:
			return "rinde_justo"
		return "rinde_de_sobra_ya" if es_la_maxima else "rinde_de_sobra"
	return "frena_la_placa" if de_placa >= de_procesador else "frena_el_procesador"


func _escribir() -> void:
	var t := func(que: String) -> String: return i.sim.texto(que)
	_titulo.text = "%s (%s+F)" % [t.call("rendimiento"), t.call("tecla_ctrl")]
	placa = _del_medio(_de_placa)
	procesador = _del_medio(_de_procesador)
	_de_placa.clear()
	_de_procesador.clear()
	var hz := DisplayServer.screen_get_refresh_rate()
	var cabe := 1000.0 / clampf(hz if hz > 0.0 else 60.0, 30.0, 60.0)      # una pantalla de 144 no hace falta llenarla para que se vea fluido
	var suma := 0.0
	var peor := 0.0
	for c: Array in _cuadros:
		suma += c[1]
		peor = maxf(peor, c[1])
	var cuadros := _cuadros.size() * 1000.0 / suma if suma > 0.0 else Engine.get_frames_per_second()
	veredicto = que_frena(cuadros, placa, procesador, cabe, Nivel3D.NOMBRES[Nivel3D.actual] == "maxima")

	var ms := func(n: float) -> String: return "%.1f ms" % n
	var v := get_viewport()
	var pantalla := Vector2(v.size)
	var dibuja := pantalla * v.scaling_3d_scale
	var mide := "%d × %d" % [pantalla.x, pantalla.y]
	if v.scaling_3d_scale < 0.995:
		mide = "%d × %d → %s" % [dibuja.x, dibuja.y, mide]
	_fila("cuadros_por_segundo", "%d" % roundi(cuadros), TemaInterfaz.VERDE if cuadros >= 50.0 else TemaInterfaz.AMARILLO if cuadros >= 28.0 else TemaInterfaz.ROJO)
	_fila("el_mas_lento", "%d" % roundi(1000.0 / peor) if peor > 0.0 else "")
	_fila("tarda_la_placa", ms.call(placa) if placa > 0.0 else "", _color(placa, cabe))
	_fila("tarda_el_procesador", ms.call(procesador), _color(procesador, cabe))
	var dio := i.p.pasos - _partida_pasos
	_fila("tarda_la_partida", ms.call((i.p.tardo_us - _partida_us) / 1000.0 / dio) if dio > 0 else "")
	_partida_us = i.p.tardo_us
	_partida_pasos = i.p.pasos
	_fila("calidad", i.sim.texto("calidad_" + Nivel3D.NOMBRES[Nivel3D.actual]))
	_fila("resolucion", mide)
	_fila("la_placa", RenderingServer.get_video_adapter_name())
	_fila("memoria_de_la_placa", "%.1f GB" % (Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / GB))
	var m := OS.get_memory_info()
	var libre := _memoria_libre(m)
	_fila("memoria_de_la_pc", "%.1f / %.1f GB" % [(m.physical - libre) / GB, m.physical / GB] if m.get("physical", -1) > 0 and libre >= 0 else "")
	_fila("unidades", TemaInterfaz.miles(i.indice.unidades.size() / Simulacion.UNIDAD_CAMPOS))
	_fila("triangulos_dibujados", TemaInterfaz.miles(int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))))
	_dice.text = i.sim.texto(veredicto)


# Lo que otro programa podría pedir ahora. En Linux, lo "libre" que da Godot no cuenta lo que el sistema guarda de los archivos y suelta cuando hace falta:
# la PC parecería siempre casi llena. En Windows sí lo cuenta
static func _memoria_libre(m: Dictionary) -> int:
	var f := FileAccess.open("/proc/meminfo", FileAccess.READ) if OS.get_name() == "Linux" else null
	while f and not f.eof_reached():
		var l := f.get_line()
		if l.begins_with("MemAvailable:"):
			return int(l) * 1024
	return m.get("free", -1)


static func _color(ms: float, cabe: float) -> Color:
	return TemaInterfaz.LETRA if ms <= cabe * SOBRA else TemaInterfaz.AMARILLO if ms <= cabe else TemaInterfaz.ROJO


# Sin nada que decir, no está
func _fila(que: String, dice: String, color := TemaInterfaz.LETRA) -> void:
	if not _valores.has(que):
		var l := TemaInterfaz.letrero("", TemaInterfaz.CHICA, TemaInterfaz.LETRA_SUAVE)
		var r := TemaInterfaz.letrero("", TemaInterfaz.CHICA)
		r.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		r.size_flags_horizontal = SIZE_EXPAND_FILL
		_filas.add_child(l)
		_filas.add_child(r)
		_valores[que] = [l, r]
	_valores[que][0].text = i.sim.texto(que)
	_valores[que][1].text = dice
	_valores[que][1].add_theme_color_override("font_color", TemaInterfaz.en_piedra(color))
	for l: Label in _valores[que]:
		l.visible = dice != ""
