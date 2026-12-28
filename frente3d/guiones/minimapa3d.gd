# El minimapa: el mapa, un ícono por cosa, las peleas, y el pedazo que ve la cámara. Late lo que atacan o ataca, y donde se pelea hay dos espadas, donde el 2D
# pone una cruz. El mapa se dibuja aparte, a la resolución de la pantalla, sólo cuando cambió algo y de a tiras (minimapa_horno.gdshader): en cada cuadro no
# cuesta más que una imagen. Los íconos dicen lo mismo que se ve al ir a ese lugar, y nada más: los edificios
# de lo explorado, que el 2D dibuja siempre, con la niebla encima; las unidades, sólo si se ven. Un clic lleva la cámara ahí, y uno derecho manda ahí a lo elegido.
# Con sus globos (BarraInterfaz) o el teclado cambia de modo (MapMatrix::toggle_map_mode): el terreno, de quién es cada lugar, o liso, con los pueblos y las unidades. Se guarda con
# la partida, y es el mismo dato que usa el 2D.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Minimapa3D
extends Control

signal ir(donde: Vector2)         # en casilleros
signal mandar(donde: Vector2)

const ATACA := 5                  # SPRITE_ATTACK
const TIERRA := 76                # UNIT_LAND, 'L'
const MAR := 83                   # UNIT_SEA, 'S'
const CAPAS := {"suelo": Simulacion.CAPA_SUELO, "cosas": Simulacion.CAPA_COSAS, "vista": Simulacion.CAPA_VISTA, "territorio": Simulacion.CAPA_TERRITORIO,
		"fuego": Simulacion.CAPA_FUEGO}
const MODOS := ["mapa_terreno", "mapa_reinos", "mapa_puntos"]      # su nombre, en textos.cpp
const REINOS := 1
# De cada terreno: sin explorar, agua, los dos llanos, la meseta, la colina y los árboles. El nevado es gris y no blanco, para que se vean un pueblo libre, que es
# claro, y el borde de un mineral
const SUELOS: Array[PackedVector3Array] = [
	[Vector3(), Vector3(0.10, 0.27, 0.40), Vector3(0.24, 0.33, 0.12), Vector3(0.34, 0.39, 0.17), Vector3(0.58, 0.50, 0.28), Vector3(0.40, 0.31, 0.16), Vector3(0.075, 0.225, 0.065)],
	[Vector3(), Vector3(0.10, 0.23, 0.36), Vector3(0.56, 0.60, 0.65), Vector3(0.63, 0.66, 0.70), Vector3(0.72, 0.74, 0.76), Vector3(0.17, 0.18, 0.20), Vector3(0.14, 0.27, 0.25)],
	[Vector3(), Vector3(0.10, 0.28, 0.38), Vector3(0.36, 0.33, 0.16), Vector3(0.46, 0.39, 0.22), Vector3(0.62, 0.50, 0.29), Vector3(0.38, 0.25, 0.13), Vector3(0.10, 0.24, 0.07)]]

# Los de los otros dos modos, como en el 2D: el suelo, el agua, la colina y los árboles
const LISOS: PackedVector3Array = [Vector3(0.60, 0.59, 0.57), Vector3(0.29, 0.44, 0.65), Vector3(0.47, 0.30, 0.11), Vector3(0.10, 0.30, 0.12)]

const TIRAS := 20                 # en cuántos cuadros se rehace el mapa, para que ninguno se note
const CADA := 0.30                # segundos entre una vez y la que sigue
# Los íconos, en el orden de arte/interfaz/iconos_mapa.py
enum { PUEBLO, FUERTE, SEDE, GUARIDA, MINA, PUERTO, BLOQUE, TROPA, BARCO, VUELA, YACIMIENTO, PELEA, TORNADO, ARO }
const DE_EDIFICIO := {1: SEDE, 5: FUERTE, 6: MINA, 9: PUERTO, 10: GUARIDA}      # FIRM_*; los demás, el cuadrado del 2D
const LLENA := 0.655              # cuánto de su cuadro ocupa el cuadrado, y cuánto el redondo
const MIDE := {PUEBLO: 13.5, FUERTE: 13.0, SEDE: 12.5, GUARIDA: 12.5, MINA: 11.5, PUERTO: 12.0, BARCO: 11.0, VUELA: 11.0, YACIMIENTO: 8.5, PELEA: 14.0, TORNADO: 14.0}
# Los cuatro que hay que reconocer, dibujados píxel por píxel para verse así de chicos (los mismos números que en iconos_mapa.py): [ancho, alto], en píxeles
const CHICOS: Array[Dictionary] = [{PUEBLO: Vector2(10, 11), FUERTE: Vector2(12, 12), SEDE: Vector2(13, 13), GUARIDA: Vector2(12, 13)},
		{PUEBLO: Vector2(14, 15), FUERTE: Vector2(16, 16), SEDE: Vector2(17, 17), GUARIDA: Vector2(16, 17)}]
const HASTA: Array[float] = [1.2, 1.7]       # hasta qué escala de la interfaz va cada juego de chicos (1 en 1080, 1,33 en 1440); más allá, los grandes
const COPA := 4.3                 # cada cuántos píxeles de la pantalla va una copa del bosque

var entidades: Entidades3D
var camara: Camara3DPartida
var elegidas: Array[int] = []     # los id de las unidades elegidas: de ellas se dibuja el camino
var lado := 300.0
var modo := 0
var en_el_suelo := false          # pedir otra vez el de reinos pinta también el terreno: ver Territorio3D

var _horno := SubViewport.new()
var _tinta := ColorRect.new()      # lo que se dibuja adentro
var _fondo := TextureRect.new()
var _iconos := Control.new()
var _alertas := Control.new()      # lo que late: en cada cuadro, si hay algo
var _encima := Control.new()       # lo que ve la cámara
var _texturas := {}
var _visto := {}
var _fijos := 0                    # cuántos no son unidades
var _puntos: Array = []            # [rectángulo en casilleros, color, si titila, ícono]
var _cruces := PackedVector2Array()
var _tornados := PackedVector2Array()
var _caminos: Array = []           # [desde, hasta, color, si es de los marcados con Alt], de lo elegido
var _reloj := 0.0
var _camara := []                  # por dónde mira, la última vez que se dibujó
var _destellaba := false
var _titila := false
var _sucio := true
var _tira := -1                    # por cuál va; -1 si no se está rehaciendo
var _hace := 1.0
var _terreno := -1
var _escala := 0.0                 # píxeles de la pantalla por punto de la interfaz
var _chicos := -1                  # cuál de CHICOS; -1, los grandes
var _rapido: Object                # lo mismo en Rust, si está (rust/src/minimapa.rs): los puntos y sus íconos
var _manda := false                # y es lo que se ve: _puntos queda vacío
var _laten := PackedVector2Array() # entonces, el medio de cada cosa que atacan o ataca
var _anota := false                # en vez de dibujar los íconos, se anotan en _pedidos, para comparar
var _pedidos := PackedFloat32Array()


func _init(de_lado := 300.0) -> void:
	lado = de_lado


func _ready() -> void:
	_rapido = Rapido.pieza(&"CuentasMinimapa")
	if _rapido:
		_rapido.empezar(PackedInt32Array([Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_TIPO, Simulacion.EDIFICIO_REINO, Simulacion.EDIFICIO_X1, Simulacion.EDIFICIO_Y1, Simulacion.EDIFICIO_X2, Simulacion.EDIFICIO_Y2, Simulacion.EDIFICIO_ATACADO,
				Simulacion.PUEBLO_CAMPOS, Simulacion.PUEBLO_REINO, Simulacion.PUEBLO_X1, Simulacion.PUEBLO_Y1, Simulacion.PUEBLO_ATACADO, Simulacion.SITIO_CAMPOS, Simulacion.SITIO_X, Simulacion.SITIO_Y,
				Simulacion.UNIDAD_CAMPOS, Simulacion.UNIDAD_X, Simulacion.UNIDAD_Y, Simulacion.UNIDAD_MOVIL, Simulacion.UNIDAD_REINO, Simulacion.UNIDAD_ACCION]), lado)
		_manda = Rapido.elegido() == Rapido.RUST
	custom_minimum_size = Vector2.ONE * lado
	size = custom_minimum_size
	clip_contents = true
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/minimapa_horno.gdshader")
	m.set_shader_parameter("lisos", LISOS)
	_tinta.material = m
	_horno.disable_3d = true
	_horno.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
	_horno.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_horno.add_child(_tinta)
	add_child(_horno)
	_fondo.texture = _horno.get_texture()
	_fondo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_fondo.show_behind_parent = true
	var de_icono := ShaderMaterial.new()
	de_icono.shader = load("res://sombreadores/minimapa_icono.gdshader")
	for c: Control in [_fondo, _iconos, _alertas, _encima]:
		c.size = size
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if c != _fondo else CanvasItem.TEXTURE_FILTER_LINEAR
		if c == _iconos or c == _alertas:
			c.material = de_icono
		add_child(c)
	_iconos.draw.connect(_dibujar_iconos)
	_alertas.draw.connect(_dibujar_alertas)
	_encima.draw.connect(_dibujar_camara)


## Cambió algo del mapa que no está en las capas: la altura, la orilla.
func ensuciar() -> void:
	_sucio = true


# A la medida de la pantalla; en una de hasta 1440, al doble, y al mostrarla queda más suave
func _medir() -> void:
	var escala := get_window().content_scale_factor
	if escala != _escala:
		_escala = escala
		_chicos = -1 if escala > HASTA[1] else 1 if escala > HASTA[0] else 0
		_iconos.queue_redraw()
	var en_pantalla := lado * escala
	var va := roundi(en_pantalla * (2.0 if en_pantalla < 500.0 else 1.0))
	if _horno.size.x == va:
		return
	_horno.size = Vector2i(va, va)
	(_tinta.material as ShaderMaterial).set_shader_parameter("tamano", Vector2(va, va))
	(_tinta.material as ShaderMaterial).set_shader_parameter("copas", clampf(COPA * Simulacion.MAPA / en_pantalla, 1.35, 2.7))
	_de_una()


# Entero en el cuadro que viene: al cambiar de modo o de pantalla no se espera
func _de_una() -> void:
	_tinta.position = Vector2.ZERO
	_tinta.size = Vector2(_horno.size)
	_horno.render_target_update_mode = SubViewport.UPDATE_ONCE
	_tira = -1
	_sucio = false
	_hace = 0.0


func _hornear(delta: float) -> void:
	_medir()
	_hace += delta
	if _tira < 0:
		if not _sucio or _hace < CADA:
			return
		_sucio = false
		_tira = 0
	var alto := ceili(float(_horno.size.y) / TIRAS)
	_tinta.position = Vector2(0, _tira * alto)
	_tinta.size = Vector2(_horno.size.x, alto)
	_horno.render_target_update_mode = SubViewport.UPDATE_ONCE
	_tira += 1
	if _tira == TIRAS:
		_tira = -1
		_hace = 0.0


func foto(sim: Simulacion) -> void:
	var m := _tinta.material as ShaderMaterial
	for n in CAPAS:
		var capa: int = CAPAS[n]
		if sim.capa_cambio(capa) <= _visto.get(n, 0):
			continue
		_visto[n] = sim.numero_de_foto()
		_sucio = true
		var i := Image.create_from_data(Simulacion.MAPA, Simulacion.MAPA, false, Image.FORMAT_R8, sim.capa(capa))
		if _texturas.has(n):
			_texturas[n].update(i)
		else:
			_texturas[n] = ImageTexture.create_from_image(i)
			m.set_shader_parameter(n, _texturas[n])
	if _terreno != Mundos3D.actual:
		_terreno = Mundos3D.actual
		m.set_shader_parameter("suelos", Mundos3D.de(SUELOS))
		m.set_shader_parameter("suelo_color", load(Mundos3D.arte("suelo_color")))
		_sucio = true
	if entidades.colores.size() == 9:
		m.set_shader_parameter("colores", entidades.colores)
	var las_dos := Rapido.elegido() == Rapido.LAS_DOS
	if _rapido and (_manda or las_dos):
		_laten = _rapido.foto(sim.edificios(), sim.pueblos(), sim.sitios(), sim.unidades(), entidades.colores)
	if not _manda:
		_leer_puntos(sim)
		if _rapido and las_dos:
			_comparar(sim.numero_de_foto())
	caminos(sim)
	_cruces.clear()
	var w := sim.peleas()
	for i in range(0, w.size(), Simulacion.PELEA_CAMPOS):
		_cruces.append(Vector2(w[i + Simulacion.PELEA_X], w[i + Simulacion.PELEA_Y]))
	_tornados.clear()
	var f := sim.efectos()
	for i in range(0, f.size(), Simulacion.EFECTO_CAMPOS):
		if f[i + Simulacion.EFECTO_TORNADO]:
			_tornados.append(Vector2(f[i + Simulacion.EFECTO_X], f[i + Simulacion.EFECTO_Y]) / 32.0 + Vector2.ONE * 0.5)
	_titila = _cruces.size() > 0 or _tornados.size() > 0 or (_laten.size() > 0 if _manda else _puntos.any(func(q: Array) -> bool: return q[2]))
	_iconos.queue_redraw()
	_alertas.queue_redraw()


func _leer_puntos(sim: Simulacion) -> void:
	_puntos.clear()
	# de abajo para arriba, como Sys::disp_frame: edificios, pueblos, sitios, unidades, peleas y tornados; de los edificios, primero los cuadrados, y antes que
	# nada los pueblos de nadie, que con su ícono taparían lo de un reino
	var nadie := Color.WHITE       # lo de nadie va blanco, como en el 2D
	var e := sim.edificios()
	var p := sim.pueblos()
	_de_pueblos(p, true)
	var con_mina := {}
	for vuelta in 2:
		for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
			var que: int = DE_EDIFICIO.get(e[i + Simulacion.EDIFICIO_TIPO], BLOQUE)
			if (que == BLOQUE) != (vuelta == 0):
				continue
			var desde := Vector2(e[i + Simulacion.EDIFICIO_X1], e[i + Simulacion.EDIFICIO_Y1])
			var mide := Vector2(e[i + Simulacion.EDIFICIO_X2], e[i + Simulacion.EDIFICIO_Y2]) - desde + Vector2.ONE
			if not e[i + Simulacion.EDIFICIO_REINO] and mide == Vector2(4, 4):      # una guarida, más chica que un pueblo
				mide = Vector2(3, 3)
			var r := Rect2(desde, mide)
			if que == MINA:
				con_mina[r] = true
			var reino := e[i + Simulacion.EDIFICIO_REINO]
			_puntos.append([r, entidades.colores[reino] if reino else nadie, e[i + Simulacion.EDIFICIO_ATACADO] == 1, que])
	_de_pueblos(p, false)
	var s := sim.sitios()
	for i in range(0, s.size(), Simulacion.SITIO_CAMPOS):
		var donde := Rect2(s[i + Simulacion.SITIO_X] - 1, s[i + Simulacion.SITIO_Y] - 1, 3, 3)
		var tapado := con_mina.keys().any(func(r: Rect2) -> bool: return r.has_point(donde.get_center()))      # el ícono de la mina ya lo dice
		_puntos.append([donde, Color.BLACK, false, -1 if tapado else YACIMIENTO])
	_fijos = _puntos.size()
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		var de_tierra := u[i + Simulacion.UNIDAD_MOVIL] == TIERRA
		var donde := Vector2(u[i + Simulacion.UNIDAD_X], u[i + Simulacion.UNIDAD_Y]) / 32.0 - (Vector2.ZERO if de_tierra else Vector2.ONE)
		var reino := u[i + Simulacion.UNIDAD_REINO]
		_puntos.append([Rect2(donde, Vector2.ONE * (2 if de_tierra else 3)), entidades.colores[reino] if reino else nadie, u[i + Simulacion.UNIDAD_ACCION] == ATACA,
				TROPA if de_tierra else BARCO if u[i + Simulacion.UNIDAD_MOVIL] == MAR else VUELA])


func _de_pueblos(p: PackedInt32Array, libres: bool) -> void:
	for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
		var reino := p[i + Simulacion.PUEBLO_REINO]
		if (reino == 0) == libres:
			_puntos.append([Rect2(p[i + Simulacion.PUEBLO_X1], p[i + Simulacion.PUEBLO_Y1], 4, 4), entidades.colores[reino] if reino else Color.WHITE, p[i + Simulacion.PUEBLO_ATACADO] == 1, PUEBLO])


## Por dónde va lo elegido (UnitArray::draw_dot): en negro, y en blanco los barcos. También en pausa, apenas se elige.
func caminos(sim: Simulacion) -> void:
	queue_redraw()
	_caminos.clear()
	if elegidas.is_empty():
		return
	var k := lado / Simulacion.MAPA
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[i + Simulacion.UNIDAD_ID] in elegidas:
			var c: PackedInt32Array = sim.tramos(u[i + Simulacion.UNIDAD_RECNO])
			for t in range(0, c.size(), Simulacion.TRAMO_CAMPOS):
				_caminos.append([(Vector2(c[t], c[t + 1]) + Vector2.ONE * 0.5) * k, (Vector2(c[t + 2], c[t + 3]) + Vector2.ONE * 0.5) * k,
						Color.WHITE if u[i + Simulacion.UNIDAD_MOVIL] == MAR else Color.BLACK, c[t + Simulacion.TRAMO_DE_PASO] == 1])


func poner_modo(cual: int) -> void:
	mostrar(cual, not en_el_suelo if modo == cual and cual == REINOS else en_el_suelo)
	entidades.sim.minimapa(modo, en_el_suelo)


## Al empezar, como dice la partida.
func mostrar(cual: int, suelo: bool) -> void:
	modo = cual
	en_el_suelo = suelo
	(_tinta.material as ShaderMaterial).set_shader_parameter("modo", modo)
	_de_una()


## Los puntos de los edificios, los pueblos y los sitios, en casilleros: [x, y, ancho, alto]. Para la prueba.
func lugares() -> Array:
	if _manda:
		var l: PackedInt32Array = _rapido.lugares()
		return range(0, l.size(), 4).map(func(i: int) -> Array: return Array(l.slice(i, i + 4)))
	return _puntos.slice(0, _fijos).map(func(q: Array) -> Array: return [roundi(q[0].position.x), roundi(q[0].position.y), roundi(q[0].size.x), roundi(q[0].size.y)])


## La capa de quién es cada lugar, ya subida a la placa.
func territorio() -> Texture2D:
	return _texturas.get("territorio")


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_reloj += delta
	_hornear(delta)
	# son 500 íconos: se dibujan de nuevo sólo si cambia algo
	if _titila:
		_alertas.queue_redraw()
		if _destello() != _destellaba:
			_destellaba = not _destellaba
			_iconos.queue_redraw()
	if camara:
		var mira := [camara.global_transform, camara.fov, camara.centro().y, get_viewport_rect().size]
		if mira != _camara:
			_camara = mira
			_encima.queue_redraw()


func _destello() -> bool:
	return fmod(_reloj, 0.5) < 0.25


# Por dónde va lo elegido: queda debajo de los íconos
func _draw() -> void:
	for claro: bool in [true, false]:
		for c in _caminos:
			var tono: Color = c[2]
			if claro:              # sobre el pasto oscuro, una línea negra sola no se ve
				draw_line(c[0], c[1], Color(1, 1, 1, 0.75) if tono == Color.BLACK else Color(0, 0, 0, 0.7), 3.6, true)
			elif c[3]:
				draw_dashed_line(c[0], c[1], tono, 1.7, 4.0, true, true)
			else:
				draw_line(c[0], c[1], tono, 1.7, true)
	if _caminos:
		var fin: Vector2 = _caminos[-1][1]
		draw_circle(fin, 3.2, Color(1, 1, 1, 0.85), true, -1.0, true)
		draw_circle(fin, 2.0, _caminos[-1][2], true, -1.0, true)


func _icono(en: Control, cual: int, r: Rect2, color: Color) -> void:
	const C := 128.0
	_pintar(en, r, Rect2(cual * C + 1.0, 1.0, C - 2.0, C - 2.0), color)


func _pintar(en: Control, r: Rect2, de: Rect2, color: Color) -> void:
	if _anota:
		_pedidos.append_array([r.position.x, r.position.y, r.size.x, r.size.y, de.position.x, de.position.y, de.size.x, de.size.y, color.r, color.g, color.b, color.a])
	else:
		en.draw_texture_rect_region(ArteInterfaz.de("iconos_mapa"), r, de, color)


# En una pantalla de hasta 1440, ícono llevan la sede y el fuerte de un reino, y lo que no es de nadie; lo demás, un cuadrado, para que un pueblo con todo lo que
# tiene alrededor no sea un manchón. Van en píxeles enteros. Dice si lo dibujó
func _chico(q: Array, color: Color) -> bool:
	if _chicos < 0 or q[3] in [TROPA, BARCO, VUELA, YACIMIENTO]:
		return false
	var de_reino: bool = q[1] != Color.WHITE
	if q[3] == BLOQUE or (de_reino and q[3] in [PUEBLO, MINA, PUERTO]):
		var r := _en_pixeles(Rect2(q[0].position * lado / Simulacion.MAPA, q[0].size * lado / Simulacion.MAPA))
		var fondo := Rect2(ARO * 24.0 + 24.0 + 6.0, 128.0 + 6.0, 12.0, 12.0)
		_pintar(_iconos, r.grow(1.0 / _escala), Rect2(fondo.position + Vector2(0, 24), fondo.size), Color(color, 0.8))
		_pintar(_iconos, r, fondo, color)
		return true
	var mide: Vector2 = CHICOS[_chicos].get(q[3], Vector2.ZERO)
	if not mide:
		return false
	var t := (mide + Vector2.ONE) / _escala            # con su sombra
	var en: Vector2 = (q[0].get_center() * lado / Simulacion.MAPA - mide / _escala / 2.0).clamp(Vector2.ZERO, Vector2.ONE * lado - t)
	_pintar(_iconos, Rect2(_en_pixeles(Rect2(en, t)).position, t), Rect2(Vector2(q[3] * 24.0 + 1.0, 128.0 + _chicos * 24.0 + 1.0), mide + Vector2.ONE), color)
	return true


func _en_pixeles(r: Rect2) -> Rect2:
	var o := get_global_transform_with_canvas().origin
	var de := ((r.position + o) * _escala).round()
	var a := ((r.end + o) * _escala).round()
	return Rect2(de / _escala - o, (a - de) / _escala)


# Dónde y de qué tamaño va el ícono de ese punto. El cuadrado y el redondo, como en el 2D; los que son un dibujo, lo que haga falta para leerse
func _lugar(q: Array) -> Rect2:
	var k := lado / Simulacion.MAPA
	var r := Rect2(q[0].position * k, q[0].size * k)
	if q[3] in [BLOQUE, TROPA]:
		return Rect2(r.get_center() - r.size / LLENA / 2.0, r.size / LLENA).grow(1.0 if q[3] == TROPA else 0.0)
	var mide: float = MIDE[q[3]]
	return Rect2((r.get_center() - Vector2.ONE * mide / 2.0).clampf(0.0, lado - mide), Vector2.ONE * mide)


func _dibujar_iconos() -> void:
	if _manda:
		_rapido.dibujar(_iconos.get_canvas_item(), ArteInterfaz.de("iconos_mapa").get_rid(), _destello(), _escala, _chicos, get_global_transform_with_canvas().origin)
	else:
		_poner_iconos(_destello())


## Los íconos que se dibujarían, en números (Pedido, en minimapa.rs): para las pruebas.
func pedidos(destello: bool, con_rust: bool) -> PackedFloat32Array:
	if con_rust:
		return _rapido.pedidos(destello, _escala, _chicos, get_global_transform_with_canvas().origin)
	_pedidos.clear()
	_anota = true
	_poner_iconos(destello)
	_anota = false
	return _pedidos.duplicate()


# Con las dos a la par: los íconos apagados y destellando, lo que late y los lugares
func _comparar(foto_numero: int) -> void:
	for destello: bool in [false, true]:
		Rapido.comparar("minimapa, íconos", foto_numero, int(destello), pedidos(destello, false), pedidos(destello, true))
	var suyo := PackedFloat32Array()
	var de_rust := PackedFloat32Array()
	for q in _puntos:
		if q[2]:
			var c := _lugar(q).get_center()
			suyo.append_array([c.x, c.y])
	for c in _laten:
		de_rust.append_array([c.x, c.y])
	Rapido.comparar("minimapa, lo que late", foto_numero, 0, suyo, de_rust)
	suyo.clear()
	for l: Array in lugares():
		suyo.append_array(l)
	Rapido.comparar("minimapa, lugares", foto_numero, 0, suyo, PackedFloat32Array(Array(_rapido.lugares())))


## Para medir las dos en la misma partida: la de Rust, o el guion. Vale desde la foto que viene.
func usar_rust(rust: bool) -> void:
	_manda = rust and _rapido != null
	_puntos.clear()


func _poner_iconos(destello: bool) -> void:
	for q in _puntos:
		if q[3] < 0:
			continue
		var color: Color = Color(0.16, 0.15, 0.17) if q[1] == Color.BLACK else q[1]
		if q[2] and destello:
			color = color.lerp(Color(1.0, 0.45, 0.35) if color == Color.WHITE else Color.WHITE, 0.6)
		if not _chico(q, color):
			_icono(_iconos, q[3], _lugar(q), color)


# Lo que late: un aro que se abre en lo que atacan, y las espadas donde se peleó
func _dibujar_alertas() -> void:
	var k := lado / Simulacion.MAPA
	var va := fmod(_reloj, 1.0)
	var laten := _laten
	if not _manda:
		laten = PackedVector2Array()
		for q in _puntos:
			if q[2]:
				laten.append(_lugar(q).get_center())
	for c in laten:
		_icono(_alertas, ARO, Rect2(c, Vector2.ZERO).grow(lerpf(3.0, 13.0, va)), Color(1.0, 0.45, 0.18, minf(1.0, 1.5 * (1.0 - va))))
	var late := 0.5 + 0.5 * sin(_reloj * TAU * 2.0)
	for c in _cruces:
		_icono(_alertas, PELEA, Rect2(c * k, Vector2.ZERO).grow(MIDE[PELEA] * lerpf(0.46, 0.56, late)), Color(1.0, 0.25, 0.12).lerp(Color(1.0, 0.92, 0.45), late))
	for c in _tornados:
		_icono(_alertas, TORNADO, Rect2(c * k + Vector2(sin(_reloj * 5.0), 0), Vector2.ZERO).grow(MIDE[TORNADO] / 2.0), Color(0.80, 0.83, 0.88))


func _dibujar_camara() -> void:
	if camara == null:
		return
	var k := lado / Simulacion.MAPA
	var t := get_viewport_rect().size
	var v := PackedVector2Array()
	for q in [Vector2(0, 0), Vector2(t.x, 0), t, Vector2(0, t.y)]:
		var o := camara.project_ray_origin(q)
		var d := camara.project_ray_normal(q)
		var l := (o.y - camara.centro().y) / maxf(-d.y, 0.05)
		v.append((Vector2(o.x + d.x * l, o.z + d.z * l) + Vector2.ONE * Mapa3D.MITAD) * k)
	# las puntas redondeadas: cada una, una curva entre los dos lados
	var redondo := PackedVector2Array()
	for i in 4:
		var antes := v[i].move_toward(v[(i + 3) % 4], 4.0)
		var despues := v[i].move_toward(v[(i + 1) % 4], 4.0)
		for j in 6:
			redondo.append(antes.bezier_interpolate(v[i], v[i], despues, j / 5.0))
	redondo.append(redondo[0])
	_encima.draw_polyline(redondo, Color(0, 0, 0, 0.55), 3.6, true)
	_encima.draw_polyline(redondo, Color(1.0, 0.98, 0.90), 1.6, true)


func _gui_input(e: InputEvent) -> void:
	if (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT) or (e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT):
		ir.emit((e as InputEventMouse).position / lado * Simulacion.MAPA)
		accept_event()
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_RIGHT:
		mandar.emit(((e as InputEventMouse).position / lado * Simulacion.MAPA).clampf(0.0, Simulacion.MAPA - 1.0))
		accept_event()
