# Lo que se lee sobre cada cosa del mundo: la vida del herido o del elegido, si es rey, general, soldado, constructor, minero, obrero o investigador, el nombre de
# los pueblos, dónde hay un espía propio y el nombre de lo que está bajo el mouse. Va en la pantalla y no en el mundo, así se lee de cerca y de lejos.
# La marca de cada unidad es un dibujo aparte que se guarda y en cada cuadro sólo se corre: hacer de nuevo los círculos es lo caro. Mientras se
# acerca o se aleja la cámara, los que hay se estiran, y se rehacen de a pocos. De lejos se achican y se aclaran, para que en una batalla grande se vea a la
# gente: menos la de los heridos y los jefes, y nada las de lo elegido y lo que está bajo el mouse.
# Las marcas de las unidades están también en Rust: rust/src/marcas.rs y marcas_rapido.gd. Lo que se cambie en _poner_unidades(), en _leer() o en cómo se dibujan se cambia allá.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name MarcasInterfaz
extends Control

const GOLPE := 0.7             # segundos que dura la marca de "a dónde se mandó"
const LIDERAZGO := 2           # SKILL_*
const OFICIOS := {1: "constructor", 3: "minero", 4: "obrero", 5: "investigador"}
const NOMBRES_HASTA := 46.0    # ancho de la vista desde el que ya no van los nombres de los pueblos
const TURNOS := 16             # en cuántos cuadros se rehacen todas cuando cambia el tamaño
const LEJOS := Vector2(22.0, 50.0)       # el ancho de la vista desde el que las marcas se achican, y en el que terminan
const DE_LEJOS := {"rango": 0.42, "jefe": 0.66, "vida": 0.55, "claro": 0.72}      # cuánto queda del tamaño; y cuánto tapa el rango de la tropa
const CHAPA := 0.76            # la insignia, del medio al borde, por el lado de la marca; y lo que ocupa la figura, a lo ancho
const FIGURA := 1.06
const AIRE := 3.0               # puntos entre la figura y lo que va arriba
const GRUPO := 6               # con más elegidas que éstas: un solo camino para las que van al mismo lado, y la insignia, sólo a los jefes y a los malheridos
const MAL_HERIDA := 0.66       # desde ahí la barra ya no es verde: TemaInterfaz.de_vida()
const CADA_TANTO := 5           # en cuántos pasos se vuelve a mirar quién va con quién, si nadie cambió de destino: en eso se anda menos de un casillero
const PASITOS := [20.0, 12.0]   # casilleros: lo que le puede faltar, para no mostrar el camino, a la que ya pegó o se mueve por su cuenta, y a la que va con otras que ya pegan
const TARDA := 15               # en cuántos pasos, como mucho, le llega una orden: en red tarda más
const ATACA := 5                # UNIDAD_ACCION
const MARCA_DE_LLEGADA := [0.95, 0.30]      # los dos anillos, en casilleros
const LETRERO := 19            # la letra de los carteles
const SE_CORRE := 64.0         # cuánto, como mucho, un cartel que choca con otro; y el aire entre los dos
const ENTRE_CARTELES := 3.0
const RUTAS_POR_FOTO := 40      # de cuántas se vuelve a preguntar el camino en cada paso: con más elegidas, por turnos
const NEGRO := Color(0.05, 0.035, 0.02, 0.9)
const FILETE := Color(0.72, 0.58, 0.31)      # la barra de vida, como el caño de los paneles: un filete de oro viejo, el hueco y lo que lo llena, con su brillo
const HUECO := Color(0.09, 0.075, 0.06)
const BRILLO := Color(1.0, 1.0, 1.0, 0.26)
const DE_ORDEN := {
	Simulacion.ORDEN_MOVER: "mover", Simulacion.ORDEN_ATACAR_UNIDAD: "atacar", Simulacion.ORDEN_ATACAR_EDIFICIO: "atacar", Simulacion.ORDEN_ATACAR_PUEBLO: "atacar",
	Simulacion.ORDEN_ENTRAR_A_EDIFICIO: "entrar", Simulacion.ORDEN_ENTRAR_A_PUEBLO: "entrar", Simulacion.ORDEN_SUBIR_A_BARCO: "entrar",
	Simulacion.ORDEN_PARADA: "comerciar", Simulacion.ORDEN_PUNTO_DE_PASO: "bandera",
}

var i: Interfaz3D

var coronilla := CoronillaInterfaz.new()
var _rutas := {}               # id -> _leer_ruta(), de lo elegido que va a algún lado
var escrito := {}              # [id, "nombre", "vida" o "espia"] -> dónde quedó, de los pueblos y edificios: para las pruebas
var tardo := 0                 # microsegundos del último dibujo, para medir

var partes := {}               # y de cada parte

var rapidas: MarcasRapido      # las de las unidades, en Rust, si se las pidió y están: rapido.gd
var sin_rapidas := false       # para medir: con los guiones aunque estén
var _pedidas_con := []

var _golpes := []              # [lugar en el mundo, color, hace, id]
var _nombres := {}             # id -> nombre, de los pueblos
var _espia := ""               # "(Espía)"
var _techos := {}              # id -> [si está en obra, dónde va la vida de cada edificio, en el mundo]
var _con_algo := PackedInt32Array()      # las filas de los edificios golpeados o con un espía propio, en la última lectura del índice
var _leido := -1
var _letra: Font
var _manda := {}               # id -> la que dibuja el camino de su grupo, de las que van con otras: _agrupar()
var _agrupadas := []           # cuándo, con qué elegidas y con qué caminos
var _cambios := 0              # cuántas veces una cambió de destino o de orden
var _peleando := {}            # las órdenes en las que alguna ya está pegando
var _callada_en := []
var _sabe := {}                # id -> {orden: el número de lo último que le mandó el jugador, o 0; hasta: en qué paso termina de llegarle; fin: a dónde la mandó, si no fue a atacar; pega: si desde entonces ya pegó}
var _ordenes := {}             # de cada orden que lleva varias: dónde está su marca de llegada, y cuántas eran
var rumbos := {}               # id -> hasta dónde va su raya por lo que no se exploró. Para la prueba
var _corridos := {}            # cartel -> [a cuánto de su lugar va, a cuánto está, en qué cuadro se lo escribió]
var _ocupado: Array[Rect2] = []      # donde ya hay un cartel, una barra o un nudo, en este cuadro
var _cuadro := 0
var _marcas := {}              # id -> Marca
var _capa := Control.new()     # de ella cuelgan las marcas de las unidades, y _encima va arriba de todas
var _titulos := Control.new()  # sobre las marcas y las barras de vida, los nombres de los pueblos: si no, en una pelea no se leían
var _titulo := RenderingServer.canvas_item_create()      # lo que cuelga de ahí: se dibuja con todo lo demás, y no cuando le toque a ese nodo
var _encima := Control.new()
var _foto := 0                 # cuántas hubo
var _vuelta := 0               # cuántas veces se pusieron las marcas


# La de una unidad. Si no cambia nada de lo que tiene dibujado, sólo se corre.
class Marca:
	var dibujo := RenderingServer.canvas_item_create()      # la barra de vida, y donde se cuelga el rango
	var rango := RenderingServer.canvas_item_create()
	var foto := -1             # de cuál se leyó lo que sigue
	var viva := false
	var herida := false
	var vida := 0.0
	var alto := Vector3.UP
	var de_mas := 0.0          # cuánto más arriba que parado tiene la cabeza: coronilla.gd
	var icono := ""
	var lado := 0.0
	var color := Color.BLACK
	var con_barra := false
	var con_rango := true
	var va_barra := 0.0        # el tamaño que le toca a cada parte
	var va_rango := 0.0
	var talla_barra := 0.0     # con cuál está dibujada; 0, hay que hacerla ya
	var talla_rango := 0.0
	var sobre := 0.0           # el de la barra que había abajo del rango cuando se lo dibujó
	var claro := 1.0
	var se_ve := true
	var lugar := Vector2.INF   # en la pantalla
	var orden := 0
	var vuelta := 0

	func _init(capa: RID) -> void:
		RenderingServer.canvas_item_set_parent(dibujo, capa)
		RenderingServer.canvas_item_set_parent(rango, dibujo)
		RenderingServer.canvas_item_set_default_texture_filter(rango, RenderingServer.CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS)

	func _notification(que: int) -> void:
		if que == NOTIFICATION_PREDELETE:
			RenderingServer.free_rid(rango)
			RenderingServer.free_rid(dibujo)


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	for c: Control in [_capa, _titulos, _encima]:
		c.mouse_filter = MOUSE_FILTER_IGNORE
		c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		add_child(c)
	_encima.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	RenderingServer.canvas_item_set_parent(_titulo, _titulos.get_canvas_item())
	_encima.draw.connect(_poner_encima)


func _notification(que: int) -> void:
	if que == NOTIFICATION_PREDELETE:
		RenderingServer.free_rid(_titulo)


func olvidar_nombres() -> void:
	_nombres.clear()
	_techos.clear()
	_corridos.clear()
	_espia = i.sim.texto("hay_espia")


## Hubo un paso: lo que se leyó de cada cosa ya no vale.
func foto() -> void:
	_foto += 1


static func _vida_de(e: PackedInt32Array, f: int) -> float:
	return float(e[f + Simulacion.EDIFICIO_VIDA]) / maxf(e[f + Simulacion.EDIFICIO_VIDA_MAX], 1.0)


## Cambió la altura en algún lado: los techos pueden estar en otra.
func suelo_cambio() -> void:
	_techos.clear()


## Se mandó algo ahí (en casilleros), quizás sobre algo.
func golpe(donde: Vector2, color: Color, id := 0) -> void:
	_golpes.append([donde, color, 0.0, id])


## Lo que va pegado al suelo. En cada cuadro, antes de dibujar.
func en_el_suelo(s: SueloInterfaz, delta: float) -> void:
	for id in i.eleccion.ids:
		_marcar(s, id, 0.82)
	if i.eleccion.sobre and not i.eleccion.sobre in i.eleccion.ids and not i.obra.activa:
		_marcar(s, i.eleccion.sobre, 0.45)
	_las_rutas(s)
	for g: Array in _golpes:
		g[2] += delta
		var f: float = g[2] / GOLPE
		var c := Color(g[1], clampf(2.0 * (1.0 - f), 0.0, 1.0))
		if g[3] and i.indice.esta(g[3]) and i.indice.clase(g[3]) in ["e", "p"]:
			s.contorno(Rect2(i.indice.huella(g[3])).grow(0.35 * (1.0 - f)), c, 0.13)
		else:
			var p := (g[0] as Vector2) - Vector2.ONE * Mapa3D.MITAD
			s.anillo(Vector3(p.x, maxf(i.mapa.altura(p.x, p.y), Mapa3D.AGUA), p.y), lerpf(0.75, 0.22, f), c)
	_golpes = _golpes.filter(func(g: Array) -> bool: return g[2] < GOLPE)


func _marcar(s: SueloInterfaz, id: int, fuerza: float) -> void:
	if not i.indice.esta(id):
		return
	var c := Color(_color_de(id), fuerza)
	if i.indice.clase(id) == "u":
		if i.entidades.lugares.has(id):
			var barco := i.indice.unidades[i.indice.fila(id) + Simulacion.UNIDAD_MOVIL] == 83
			var l := i.entidades.cuerpo_de(id)
			var largo := i.entidades.largo(id)
			s.anillo(Vector3(l.x, maxf(i.mapa.altura(l.x, l.z), Mapa3D.AGUA), l.z), largo * 0.92 if largo else 0.95 if barco else 0.42, c)
	else:
		s.contorno(Rect2(i.indice.huella(id)).grow(0.12), c)


# Verde lo propio, rojo con quien se está en guerra, amarillo lo demás
func _color_de(id: int) -> Color:
	if i.indice.es_propio(id):
		return TemaInterfaz.VERDE
	var r := i.indice.reino_de(id)
	return TemaInterfaz.ROJO if r and i.indice.reino(r, Simulacion.REINO_RELACION) == 0 else TemaInterfaz.AMARILLO


# ---------- lo que va en la pantalla

func _draw() -> void:
	_capa.visible = i.hay_partida()
	_titulos.visible = i.hay_partida()
	_encima.queue_redraw()
	if not i.hay_partida():
		return
	var empieza := Time.get_ticks_usec()
	_letra = get_theme_default_font()
	var pantalla := get_viewport_rect().grow(60)
	var talla := clampf(i.pixeles_por_casillero() / 80.0, 0.62, 1.3)
	escrito.clear()
	_empezar_carteles()
	_poner_edificios(pantalla, talla)
	partes.edificios = Time.get_ticks_usec() - empieza
	_poner_nombres(pantalla)
	partes.nombres = Time.get_ticks_usec() - empieza - partes.edificios
	_poner_rumbos()
	var t := Time.get_ticks_usec()
	poner_unidades(pantalla, talla, get_process_delta_time())
	partes.unidades = Time.get_ticks_usec() - t
	tardo = Time.get_ticks_usec() - empieza


# Lo que tapa a las marcas
func _poner_encima() -> void:
	if not i.hay_partida():
		return
	_poner_nombre_bajo_el_mouse()
	if i.eleccion.recuadro.size != Vector2.ZERO:
		_encima.draw_rect(i.eleccion.recuadro, Color(TemaInterfaz.VERDE, 0.13))
		_encima.draw_rect(i.eleccion.recuadro, Color(0, 0, 0, 0.6), false, 3.0)
		_encima.draw_rect(i.eleccion.recuadro, TemaInterfaz.VERDE, false, 1.5)
	_poner_al_lado_del_mouse()


static func _barra(en: RID, medio: Vector2, ancho: float, alto: float, parte: float) -> void:
	var r := Rect2(medio - Vector2(ancho, alto) / 2.0, Vector2(ancho, alto))
	var lleno := ancho * clampf(parte, 0.04, 1.0)
	RenderingServer.canvas_item_add_rect(en, r.grow(2.5), NEGRO)
	RenderingServer.canvas_item_add_rect(en, r.grow(1.5), FILETE)
	RenderingServer.canvas_item_add_rect(en, r.grow(0.5), HUECO)
	RenderingServer.canvas_item_add_rect(en, Rect2(r.position, Vector2(lleno, alto)), TemaInterfaz.de_vida(parte))
	RenderingServer.canvas_item_add_rect(en, Rect2(r.position, Vector2(lleno, alto * 0.4)), BRILLO)


# Devuelve lo que ocupa
func _texto(en: RID, que: String, medio: Vector2, color: Color) -> Rect2:
	var r := _lo_que_ocupa(que, medio)
	var p := Vector2(r.position.x, medio.y).round()
	_letra.draw_string_outline(en, p, que, HORIZONTAL_ALIGNMENT_LEFT, -1, LETRERO, 6, Color(0.05, 0.035, 0.02, 0.92))
	_letra.draw_string(en, p, que, HORIZONTAL_ALIGNMENT_LEFT, -1, LETRERO, color)
	r.position += p - Vector2(r.position.x, medio.y)
	return r


# Un cartel con el renglón apoyado ahí, y centrado
func _lo_que_ocupa(que: String, medio: Vector2) -> Rect2:
	var ancho := _letra.get_string_size(que, HORIZONTAL_ALIGNMENT_LEFT, -1, LETRERO).x
	return Rect2(medio - Vector2(ancho / 2.0, _letra.get_ascent(LETRERO)), Vector2(ancho, _letra.get_height(LETRERO)))


func _empezar_carteles() -> void:
	_cuadro += 1
	for clave: Array in _corridos.keys():
		if _corridos[clave][2] < _cuadro - 2:
			_corridos.erase(clave)
	_ocupado.clear()
	for l in i.enlaces.lista:
		if l.get("se_ve", false) and l.se_cambia:
			_ocupado.append(Rect2(l.nudo, Vector2.ZERO).grow(EnlacesInterfaz.RADIO + 3.0))


# Cuánto sube o baja un cartel para no pisar lo que ya hay. Los que se escriben primero mandan, siempre en el mismo orden. Se mide desde su lugar en el mundo, sigue del lado al que
# ya se había corrido, no vuelve hasta que sobra lugar, y va de a poco: así no tiembla al mover la cámara. Si no hay dónde, queda en el suyo
func _donde_entra(clave: Array, r: Rect2) -> float:
	var c: Array = _corridos.get(clave, [])
	var recien := c.is_empty()
	if recien:
		c = [0.0, 0.0, 0]
		_corridos[clave] = c
	var va := 0.0
	if _choca(r, 0.0, ENTRE_CARTELES if c[0] == 0.0 else ENTRE_CARTELES + 7.0):
		var mejor := INF
		for o in _ocupado:
			if o.end.x + ENTRE_CARTELES <= r.position.x or o.position.x - ENTRE_CARTELES >= r.end.x:
				continue
			for d: float in [o.position.y - ENTRE_CARTELES - r.end.y, o.end.y + ENTRE_CARTELES - r.position.y]:
				var cuesta := absf(d) + (16.0 if d * c[0] < 0.0 else 0.0)
				if cuesta < mejor and absf(d) <= SE_CORRE and not _choca(r, d, ENTRE_CARTELES - 0.1):
					mejor = cuesta
					va = d
	c[0] = va
	c[1] = va if recien or absf(c[1] - va) < 0.25 else lerpf(c[1], va, 1.0 - exp(-(20.0 if _choca(r, c[1], 0.0) else 12.0) * get_process_delta_time()))      # si está pisando a otro, sale rápido
	c[2] = _cuadro
	_ocupado.append(Rect2(r.position + Vector2(0, va), r.size))
	if absf(c[1] - va) > 1.0:                 # y mientras va, también ocupa donde se lo ve
		_ocupado.append(Rect2(r.position + Vector2(0, c[1]), r.size))
	return c[1]


func _choca(r: Rect2, corrido: float, aire: float) -> bool:
	var q := Rect2(r.position + Vector2(0, corrido), r.size).grow(aire)
	for o in _ocupado:
		if q.intersects(o):
			return true
	return false


# Un espía propio, que si no se confunde con los demás
func _es_espia(id: int) -> bool:
	return i.indice.clase(id) == "u" and i.indice.unidades[i.indice.fila(id) + Simulacion.UNIDAD_ESPIA] == 1


## Las de las unidades, con lo de Rust si está. La llama también probar_rapido.gd, que no dibuja.
func poner_unidades(pantalla: Rect2, talla: float, delta: float) -> void:
	_vuelta += 1
	var siempre: bool = PreferenciasInterfaz.de("insignias_siempre")
	var con_vida := {i.eleccion.sobre: true}        # aunque estén sanas
	var en_grupo := {}                              # las que van sin insignia, salvo los jefes, los malheridos y los espías propios
	for id in i.eleccion.ids:
		con_vida[id] = true
		if i.eleccion.ids.size() > GRUPO and id != i.eleccion.sobre and not siempre and not _es_espia(id):
			en_grupo[id] = true
	var lejos := smoothstep(LEJOS.x, LEJOS.y, i.camara.ancho)
	var de_rango := maxf(talla, 0.78)
	var achica := func(que: String) -> float: return lerpf(1.0, DE_LEJOS[que], lejos)
	var va_tropa: float = de_rango * achica.call("rango")
	var va_jefe: float = de_rango * achica.call("jefe")
	var va_vida: float = talla * achica.call("vida")
	var claro: float = achica.call("claro")
	var con := [i.entidades.get_instance_id(), i.entidades.ubicar.get_instance_id() if i.entidades.ubicar else 0, sin_rapidas]
	if _pedidas_con != con:
		if not _pedidas_con or _pedidas_con[0] != con[0]:      # otra partida: los cuerpos son otros, y los de antes ya no están
			coronilla = CoronillaInterfaz.new()
		_pedidas_con = con
		rapidas = null if sin_rapidas else MarcasRapido.nueva(i, _capa.get_canvas_item(), coronilla)
	if not rapidas or not rapidas.manda:
		_poner_unidades(pantalla, talla, delta, con_vida, en_grupo, de_rango, va_tropa, va_jefe, va_vida, claro, siempre)
	else:
		_marcas.clear()
	if rapidas:
		rapidas.cuadro(PackedFloat64Array([pantalla.position.x, pantalla.position.y, pantalla.size.x, pantalla.size.y, talla, va_vida, de_rango, va_jefe, va_tropa, claro, siempre, delta, _vuelta]), con_vida, en_grupo, siempre, _foto)
		if not rapidas.manda:
			rapidas.comparar(_marcas)


## id -> Marca, las haya hecho quien las haya hecho. Para las pruebas.
func de_unidades() -> Dictionary:
	return rapidas.como_marcas(_capa.get_canvas_item()) if rapidas and rapidas.manda else _marcas


# Qué lleva cada unidad se lee una vez por foto; dónde va, si se ve y si está elegida, en cada cuadro.
func _poner_unidades(pantalla: Rect2, talla: float, delta: float, con_vida: Dictionary, en_grupo: Dictionary, de_rango: float, va_tropa: float, va_jefe: float, va_vida: float, claro: float, siempre: bool) -> void:
	coronilla.mirar(i.camara)
	var lugares := i.entidades.lugares
	var asoma := i.entidades.asoma
	var camara := i.camara
	var orden := 0
	for id: int in lugares:
		var m: Marca = _marcas.get(id)
		if m == null:
			m = Marca.new(_capa.get_canvas_item())
			_marcas[id] = m
		m.vuelta = _vuelta
		if m.foto != _foto:
			m.foto = _foto
			_leer(m, id)
		var elegida := con_vida.has(id)
		var con_barra := m.herida or elegida
		var p := Vector2.INF
		var con_rango: bool = m.icono and (siempre or elegida) and (m.lado > 20.0 or m.vida <= MAL_HERIDA or not en_grupo.has(id))
		if m.viva and (con_barra or con_rango) and not camara.is_position_behind(lugares[id]):
			var pies: Vector3 = asoma[id] if asoma.has(id) else lugares[id]
			var s: Entidades3D.Ser = i.entidades._seres.get(id)
			if s:
				s.al_dia()
			if coronilla.sabe(s, i.entidades._seres):
				pies += Vector3(s.gesto.corre.x, 0.0, s.gesto.corre.y)      # nadie está parado en el medio justo del casillero
				var medio := camara.unproject_position(pies + Vector3.UP).x      # de costado, sobre el cuerpo: la punta más alta puede ser un cuerno
				if m.lado <= 20.0:
					pies += coronilla.parada(s)
				else:                          # al rey y al general, que llevan lo más alto, se los sigue cuando se echan adelante; si no, la marca no se hamaca
					var arriba := coronilla.hacia_arriba(pies)
					var punta := coronilla.mirando(s, arriba)
					var de_mas := maxf(coronilla.ahora(s, arriba) - punta.dot(arriba), 0.0)
					m.de_mas = lerpf(m.de_mas, de_mas, 1.0 - exp(-delta * (25.0 if de_mas > m.de_mas else 4.0)))
					pies += punta + camara.global_basis.y * m.de_mas
				p = Vector2(medio, camara.unproject_position(pies).y)
			else:
				p = camara.unproject_position(pies + m.alto)
		var se_ve := pantalla.has_point(p)
		if se_ve != m.se_ve:
			m.se_ve = se_ve
			RenderingServer.canvas_item_set_visible(m.dibujo, se_ve)
		if not se_ve:
			continue
		p.y -= AIRE
		if con_barra != m.con_barra:
			m.con_barra = con_barra
			m.talla_barra = 0.0
			m.talla_rango = 0.0
		if con_rango != m.con_rango:
			m.con_rango = con_rango
			RenderingServer.canvas_item_set_visible(m.rango, con_rango)
		var jefe := m.lado > 20.0
		m.va_barra = talla if elegida else va_vida
		m.va_rango = de_rango if elegida else va_jefe if jefe else va_tropa
		var tapa := 1.0 if elegida or jefe else claro
		if tapa != m.claro:
			m.claro = tapa
			RenderingServer.canvas_item_set_modulate(m.rango, Color(1, 1, 1, tapa))
		if m.talla_barra != m.va_barra:
			_dibujar_barra(m)
		if (m.talla_rango != m.va_rango or m.sobre != m.va_barra) and (m.icono or m.talla_rango == 0.0):
			if m.talla_rango == 0.0 or (m.orden + _vuelta) % TURNOS == 0:
				_dibujar_rango(m)
			else:
				_estirar_rango(m)
		if p != m.lugar:
			m.lugar = p
			RenderingServer.canvas_item_set_transform(m.dibujo, Transform2D(0.0, p))
		if m.orden <= orden:                        # la que viene después tapa a la de antes
			m.orden = orden + 1
			RenderingServer.canvas_item_set_draw_index(m.dibujo, m.orden)
		orden = m.orden
	for id: int in _marcas.keys():
		if (_marcas[id] as Marca).vuelta != _vuelta:
			_marcas.erase(id)


func _leer(m: Marca, id: int) -> void:
	var u := i.indice.unidades
	m.viva = i.indice.clase(id) == "u" and u[i.indice.fila(id) + Simulacion.UNIDAD_ACCION] != Entidades3D.MUERE
	if not m.viva:
		return
	var f := i.indice.fila(id)
	var suyo := i.entidades.unidades.alto(u[f + Simulacion.UNIDAD_TIPO])
	m.alto = Vector3.UP * (suyo if suyo > 0.0 else 1.35 if u[f + Simulacion.UNIDAD_MOVIL] == 83 else 1.0)
	var vida := float(u[f + Simulacion.UNIDAD_VIDA]) / maxf(u[f + Simulacion.UNIDAD_VIDA_MAX], 1.0)
	var icono := ""
	var lado := 0.0
	match u[f + Simulacion.UNIDAD_RANGO]:
		2:
			icono = "rey"
			lado = 30.0
		1:
			icono = "general"
			lado = 25.0
		_:
			if u[f + Simulacion.UNIDAD_ESPIA]:
				icono = "espia"
				lado = 19.0
			elif u[f + Simulacion.UNIDAD_OFICIO] == LIDERAZGO:
				icono = "soldado"
				lado = 18.0
			elif OFICIOS.has(u[f + Simulacion.UNIDAD_OFICIO]) and u[f + Simulacion.UNIDAD_PROPIA]:
				icono = OFICIOS[u[f + Simulacion.UNIDAD_OFICIO]]
				lado = 17.0
	var color := i.indice.color(u[f + Simulacion.UNIDAD_REINO])
	if vida != m.vida:
		m.talla_barra = 0.0
	if icono != m.icono or color != m.color:
		m.talla_rango = 0.0
	m.vida = vida
	m.herida = vida < 0.995
	m.icono = icono
	m.lado = lado
	m.color = color


# De abajo hacia arriba: la vida si hace falta, y el rango. El fondo de la marca es el color del reino. El (0, 0) es el lugar de la marca.
func _dibujar_barra(m: Marca) -> void:
	m.talla_barra = m.va_barra
	RenderingServer.canvas_item_clear(m.dibujo)
	if m.con_barra:
		_barra(m.dibujo, Vector2(0, -2.5 * m.va_barra - 2.0), 40.0 * m.va_barra, 5.0 * m.va_barra + 1.0, m.vida)


func _dibujar_rango(m: Marca) -> void:
	m.talla_rango = m.va_rango
	m.sobre = m.va_barra
	RenderingServer.canvas_item_clear(m.rango)
	if m.icono == "":
		return
	var p := Vector2.ZERO
	if m.con_barra:
		p.y -= 5.0 * m.va_barra + 5.0
	var lado := m.lado * m.va_rango
	var c := p - Vector2(0, lado * CHAPA)
	FigurasInterfaz.chapa(m.rango, c, lado * CHAPA, m.color)
	FigurasInterfaz.poner(m.rango, m.icono, c, lado * FIGURA)
	RenderingServer.canvas_item_set_transform(m.rango, Transform2D.IDENTITY)


# El que está dibujado para otro tamaño, llevado a éste: queda igual, salvo el grosor del borde por una fracción de píxel
func _estirar_rango(m: Marca) -> void:
	var k := m.va_rango / m.talla_rango
	var y := k * (5.0 * m.sobre + 5.0) - (5.0 * m.va_barra + 5.0) if m.con_barra else 0.0
	RenderingServer.canvas_item_set_transform(m.rango, Transform2D(Vector2(k, 0), Vector2(0, k), Vector2(0, y)))


# La vida y, arriba, si hay un espía propio, como lo escribe el 2D (ZoomMatrix::disp_text)
func _poner_edificios(pantalla: Rect2, talla: float) -> void:
	var e := i.indice.edificios
	var de_cerca := i.camara.ancho <= NOMBRES_HASTA
	if _leido != i.indice.lecturas:
		_leido = i.indice.lecturas
		_con_algo.clear()
		for f in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
			if e[f + Simulacion.EDIFICIO_ESPIA] == 1 or _vida_de(e, f) <= 0.995:
				_con_algo.append(f)
	var cuales := _con_algo
	if i.eleccion.clase == "e" or i.eleccion.sobre:      # aunque estén sanos
		cuales = cuales.duplicate()
		for id: int in i.eleccion.ids + [i.eleccion.sobre]:
			if i.indice.clase(id) == "e" and not i.indice.fila(id) in cuales:
				cuales.append(i.indice.fila(id))
		cuales.sort()
	for f in cuales:
		var id := e[f]
		var vida := _vida_de(e, f)
		var elegido := id in i.eleccion.ids or id == i.eleccion.sobre
		var con_barra := vida <= 0.995 or elegido
		var espia := de_cerca and e[f + Simulacion.EDIFICIO_ESPIA] == 1
		if not con_barra and not espia:
			continue
		if not _techos.has(id) or _techos[id][0] != e[f + Simulacion.EDIFICIO_EN_OBRA]:
			var caja := i.eleccion.volumen(id)
			_techos[id] = [e[f + Simulacion.EDIFICIO_EN_OBRA], caja.get_center() + Vector3.UP * (caja.size.y / 2.0 + 0.35)]
		var arriba: Vector3 = _techos[id][1]
		if i.camara.is_position_behind(arriba):
			continue
		var p := i.camara.unproject_position(arriba)
		if not pantalla.has_point(p):
			continue
		var barra := Vector2(90.0 * talla, 7.0 * talla + 1.0)
		if con_barra:
			_barra(get_canvas_item(), p, barra.x, barra.y, vida)
			escrito[[id, "vida"]] = Rect2(p - barra / 2.0, barra).grow(2.5)
			_ocupado.append(escrito[[id, "vida"]])
		if espia:
			p.y -= barra.y / 2.0 + 3.0 + ENTRE_CARTELES + _letra.get_descent(LETRERO)
			p.y += _donde_entra([id, "espia"], _lo_que_ocupa(_espia, p))
			escrito[[id, "espia"]] = _texto(get_canvas_item(), _espia, p, TemaInterfaz.ORO)


# El 2D escribe siempre el nombre de cada pueblo, y abajo si hay un espía propio: acá, al lado
func _poner_nombres(pantalla: Rect2) -> void:
	RenderingServer.canvas_item_clear(_titulo)
	if i.camara.ancho > NOMBRES_HASTA:
		return
	var t := i.indice.pueblos
	for f in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		var id := t[f]
		var h := i.indice.huella(id)
		var c := Vector2(h.position) + Vector2(h.size.x / 2.0, 0.3) - Vector2.ONE * Mapa3D.MITAD
		var lugar := Vector3(c.x, i.mapa.altura(c.x, c.y) + 1.25, c.y)      # atrás y arriba de los techos: adelante sale la gente
		if i.camara.is_position_behind(lugar):
			continue
		var p := i.camara.unproject_position(lugar)
		if not pantalla.has_point(p):
			continue
		if not _nombres.has(id):
			_nombres[id] = i.sim.nombre("p", t[f + Simulacion.PUEBLO_RECNO])
		var reino := t[f + Simulacion.PUEBLO_REINO]
		var dice := "%s  %d" % [_nombres[id], t[f + Simulacion.PUEBLO_POBLACION]]
		var suyo := _lo_que_ocupa(_espia, p).size.x + 9.0 if t[f + Simulacion.PUEBLO_ESPIA] else 0.0
		p.x -= suyo / 2.0
		var todo := _lo_que_ocupa(dice, p)
		var ancho := todo.size.x
		p.y += _donde_entra([id, "nombre"], todo.grow_individual(20.0 if reino else 0.0, 0.0, suyo, 0.0))
		if suyo:
			escrito[[id, "espia"]] = _texto(_titulo, _espia, p + Vector2((ancho + suyo + 9.0) / 2.0, 0), TemaInterfaz.ORO)
		escrito[[id, "nombre"]] = _texto(_titulo, dice, p, TemaInterfaz.LETRA)
		if reino:
			var r := Rect2(p + Vector2(-ancho / 2.0 - 19, -13), Vector2(13, 13))
			RenderingServer.canvas_item_add_rect(_titulo, r.grow(1.5), NEGRO)
			RenderingServer.canvas_item_add_rect(_titulo, r, i.indice.color(reino))


## A dónde van las elegidas, sólo si el 2D lo muestra: [si va por agua, dónde está, a qué casillero va]
func caminos() -> Array:
	var r := []
	if i.eleccion.clase != "u":
		return r
	var u := i.indice.unidades
	for id in i.eleccion.ids:
		if not i.indice.esta(id) or not i.entidades.lugares.has(id):
			continue
		var f := i.indice.fila(id)
		var va := Vector2i(u[f + Simulacion.UNIDAD_VA_X], u[f + Simulacion.UNIDAD_VA_Y])
		if va == Vector2i(u[f + Simulacion.UNIDAD_OCUPA_X], u[f + Simulacion.UNIDAD_OCUPA_Y]):
			continue
		r.append([u[f + Simulacion.UNIDAD_MOVIL] == 83, i.entidades.lugares[id], va])
	return r


# Por dónde va cada una, giro por giro, y sus puntos de paso: lo mismo que el 2D (draw_unit_path_on_zoom_map), y también sólo de lo propio, que es de lo que la
# simulación lo dice. Debajo de lo que no se exploró no se ve, que ahí el camino diría qué hay que rodear: de ahí en más, derecho hasta donde se la mandó
func _las_rutas(s: SueloInterfaz) -> void:
	var siguen := {}
	var filas := PackedFloat32Array()
	var u := i.indice.unidades
	var son := i.eleccion.ids.size() if i.eleccion.clase == "u" and PreferenciasInterfaz.de("rutas") & 1 else 0
	var turnos := maxi(ceili(son / float(RUTAS_POR_FOTO)), 1)
	for id: int in i.eleccion.ids if son else []:
		if not i.indice.esta(id) or not i.entidades.lugares.has(id):
			continue
		var f := i.indice.fila(id)
		var va := Vector2i(u[f + Simulacion.UNIDAD_VA_X], u[f + Simulacion.UNIDAD_VA_Y])
		var r: Dictionary = _rutas.get(id, {})
		if r.is_empty() or r.va != va or r.foto != _foto and (id + _foto) % turnos == 0:
			var era := r
			r = _leer_ruta(id, va, va == Vector2i(u[f + Simulacion.UNIDAD_OCUPA_X], u[f + Simulacion.UNIDAD_OCUPA_Y]))
			r.callada = era.get("callada", false)
			if era and era.fin == r.fin and era.orden == r.orden and era.pasos == r.pasos:
				r.meta = era.meta
			else:
				_cambios += 1
		siguen[id] = r
	_rutas = siguen
	_callar()
	_agrupar()
	son = 0
	var marcadas := {}
	for id: int in _rutas:
		var r: Dictionary = _rutas[id]
		if r.sale == Vector2.INF or r.callada or _la_lleva_otra(id):
			continue
		son += 1
		if r.armada != r.meta:                # sólo las que se dibujan
			_armar(id, r)
		var esta: Vector3 = i.entidades.lugares[id]
		SueloInterfaz.tramo(filas, Vector2(esta.x, esta.z), r.sale, r.largo, false)
		filas.append_array(r.filas)
		var llega: Vector2 = r.pasos[-1] if r.pasos else r.meta
		if _manda.get(id, 0) == id and not marcadas.has(llega) and _conocido(llega):      # a dónde va el grupo
			marcadas[llega] = true
			for radio: float in MARCA_DE_LLEGADA:
				s.anillo(Vector3(llega.x, maxf(i.mapa.altura(llega.x, llega.y), Mapa3D.AGUA), llega.y), radio, Color(TemaInterfaz.VERDE, 0.9))
		for p: Vector2 in r.pasos:
			s.anillo(Vector3(p.x, maxf(i.mapa.altura(p.x, p.y), Mapa3D.AGUA), p.y), 0.24, Color(TemaInterfaz.VERDE, 0.9))
	s.rutas(filas, lerpf(1.0, 0.5, smoothstep(6.0, 60.0, son)))


# Con muchas elegidas, los caminos que se repiten los dibuja una sola. Sólo saca repeticiones: van juntas las de una misma orden, de la misma clase, con los mismos puntos de paso, que llegan
# alrededor del mismo lugar y que tienen al lado el camino que se dibuja. Ante la duda, cada una con el suyo
func _agrupar() -> void:
	var con := [_foto / CADA_TANTO, i.eleccion.ids.hash(), _cambios]
	if con == _agrupadas:
		return
	_agrupadas = con
	var ordenes := {}              # [orden, clase, por dónde anda, puntos de paso] -> quiénes
	if _rutas.size() > GRUPO:
		var u := i.indice.unidades
		for id: int in _rutas:
			var r: Dictionary = _rutas[id]
			if r.sale != Vector2.INF and r.orden and not r.callada:
				var f := i.indice.fila(id)
				ordenes.get_or_add([r.orden, u[f + Simulacion.UNIDAD_CLASE], u[f + Simulacion.UNIDAD_MOVIL], r.pasos], []).append(id)
	var antes := _manda
	_manda = {}
	var siguen := {}
	for orden: Array in ordenes:
		var son: Array = ordenes[orden]
		if son.size() < 2:
			continue
		var g: Dictionary = _ordenes.get(orden, {"meta": Vector2.INF, "eran": 0})
		siguen[orden] = g
		g.eran = maxi(g.eran, son.size())
		var lugar := 3.0 + sqrt(g.eran)         # lo que ocupan todas, paradas o andando
		g.meta = _meta(orden[3], son, g.meta, lugar)
		son = son.filter(func(id: int) -> bool: return _rutas[id].fin.distance_to(g.meta) <= lugar)
		while son.size() > 1:                   # si vienen de varios lados, un camino por cada uno
			var mejor := []
			for id: int in _candidatas(son, antes):
				var van := son.filter(func(otra: int) -> bool: return otra == id or _al_lado(otra, id) <= lugar * (1.4 if antes.get(otra, 0) == id else 1.0))
				if van.size() > mejor.size():
					mejor = [id] + van.filter(func(otra: int) -> bool: return otra != id)
				if antes.get(id, 0) == id and van.size() > 1:      # la que ya lo dibujaba sigue mientras sirva
					break
			if mejor.size() < 2 or mejor.size() == 2 and not antes.has(mejor[0]):      # por dos no vale la pena: en plena pelea aparecería y se iría
				break
			for id: int in mejor:
				_manda[id] = mejor[0]
				son.erase(id)
			_rutas[mejor[0]].meta = g.meta
	_ordenes = siguen
	for id: int in _rutas:                    # la que dejó de mandar vuelve a lo suyo
		if _manda.get(id, 0) != id:
			_rutas[id].meta = _rutas[id].fin


# Dónde va la marca de llegada: el punto que se marcó, si se sabe, y si no el medio de donde llegan, llevado a uno de esos lugares. Mientras la mitad siga yendo ahí, no se mueve
func _meta(pasos: Array, son: Array, era: Vector2, lugar: float) -> Vector2:
	if pasos:
		return pasos[0]
	if era != Vector2.INF and son.filter(func(id: int) -> bool: return _rutas[id].fin.distance_to(era) <= lugar).size() * 2 >= son.size():
		return era
	var x := son.map(func(id: int) -> float: return _rutas[id].fin.x)
	var y := son.map(func(id: int) -> float: return _rutas[id].fin.y)
	x.sort()
	y.sort()
	var medio := Vector2(x[son.size() / 2], y[son.size() / 2])
	var r := Vector2.INF
	for id: int in son:
		if _rutas[id].fin.distance_squared_to(medio) < r.distance_squared_to(medio):
			r = _rutas[id].fin
	return r


# Quién puede dibujar el camino de todas: la que ya lo hacía, la que viene más atrás, que pasa por donde están las otras, y la más cercana al medio
func _candidatas(son: Array, antes: Dictionary) -> Array:
	var medio := Vector2.ZERO
	for id: int in son:
		medio += _lugar(id) / son.size()
	var r := son.filter(func(id: int) -> bool: return antes.get(id, 0) == id)
	var falta := func(id: int) -> float: return _rutas[id].largo + _lugar(id).distance_to(_rutas[id].sale)
	var atras := 0
	var al_medio := 0
	for id: int in son:
		if not atras or falta.call(id) > falta.call(atras):
			atras = id
		if not al_medio or _lugar(id).distance_squared_to(medio) < _lugar(al_medio).distance_squared_to(medio):
			al_medio = id
	return r + [atras, al_medio] if atras else r


func _lugar(id: int) -> Vector2:
	var l: Vector3 = i.entidades.lugares[id]
	return Vector2(l.x, l.z)


# A cuánto está una del camino de otra
func _al_lado(id: int, de: int) -> float:
	var q := _lugar(id)
	var a := _lugar(de)
	var r := INF
	for b: Vector2 in _rutas[de].giros:
		r = minf(r, q.distance_to(Geometry2D.get_closest_point_to_segment(q, a, b)))
		a = b
	return r


# Si su camino lo dibuja otra, que además lo tiene que estar dibujando
func _la_lleva_otra(id: int) -> bool:
	var otra: int = _manda.get(id, id)
	return otra != id and _rutas.has(otra) and _rutas[otra].sale != Vector2.INF and not _rutas[otra].callada


## A éstas el jugador les acaba de mandar algo: lo de antes no cuenta, y su camino se ve enseguida.
func mandaron(ids: Array[int]) -> void:
	for id in ids:
		_sabe[id] = {"orden": 0, "hasta": i.p.pasos + TARDA, "fin": Vector2.INF, "pega": false}
	_callada_en = []


## Otra partida: los números y los pasos empiezan de nuevo.
func olvidar_ordenes() -> void:
	_sabe = {}
	_peleando = {}
	_callada_en = []


# En plena pelea cada una da pasitos para alcanzar a otro enemigo, hacerse lugar o volver a donde estaba: eso no es una orden, y llenaba el suelo de líneas que aparecían y se iban. El juego
# les cambia el número de orden solo, así que cuál es la del jugador se anota al mandarla. Lo que va lejos o tiene puntos de paso se ve siempre
func _callar() -> void:
	var quienes := i.eleccion.ids.hash()
	if _callada_en == [_foto, quienes]:
		return
	_callada_en = [_foto, quienes]
	var u := i.indice.unidades
	var paso := i.p.pasos
	var siguen := {}
	for id: int in _rutas:
		var r: Dictionary = _rutas[id]
		var orden: int = r.orden
		var s: Dictionary = _sabe.get(id, {})
		if s.is_empty():
			s = {"orden": 0, "hasta": 0, "fin": Vector2.INF, "pega": false}
			_sabe[id] = s
		var llegando: bool = paso <= s.hasta
		var pega: bool = s.pega
		if orden and (llegando or not pega and not s.orden):
			s.orden = orden
			if r.sale != Vector2.INF and not r.ataca:
				s.fin = r.fin
		if not pega and not llegando and u[i.indice.fila(id) + Simulacion.UNIDAD_ACCION] == ATACA:
			pega = true
			s.pega = true
		var suya: int = s.orden
		var otras: bool = _peleando.has(suya)
		if suya and (pega or otras):
			siguen[suya] = true
		var calla := false
		if not llegando and (pega or otras or orden != suya) and r.sale != Vector2.INF and r.pasos.is_empty() and (r.ataca or r.fin != s.fin):
			var hasta: float = PASITOS[0] if pega or orden and orden != suya else PASITOS[1] if r.ataca and otras else 0.0
			calla = hasta > 0.0 and _lugar(id).distance_to(r.sale) + r.falta <= hasta * (1.5 if r.callada else 1.0)
		if calla != r.callada:
			r.callada = calla
			_cambios += 1
	_peleando = siguen
	if _sabe.size() > 200 + _rutas.size() * 2:      # los que ya no están
		for id: int in _sabe.keys():
			if not i.indice.esta(id):
				_sabe.erase(id)


# {va, foto; orden: el número de la orden que se le dio, que es el mismo para todas las que la recibieron juntas; giros; pasos: los puntos de paso; fin: a dónde llega;
# meta: hasta dónde se dibuja, que es fin o, si dibuja por varias, la marca de llegada; y lo que arma _armar()}
func _leer_ruta(id: int, va: Vector2i, llego: bool) -> Dictionary:
	var t: PackedInt32Array = i.sim.tramos(i.indice.recno(id))
	var r := {"va": va, "foto": _foto, "orden": 0, "ataca": false, "callada": false, "falta": 0.0, "sale": Vector2.INF, "fin": Vector2.INF, "meta": Vector2.INF, "largo": 0.0, "filas": PackedFloat32Array(), "giros": PackedVector2Array(), "pasos": [],
			"oscuro": Vector2.INF, "armada": Vector2.INF}
	var giros := PackedVector2Array()
	for k in range(0, t.size(), Simulacion.TRAMO_CAMPOS):
		var a := _casillero(t[k], t[k + 1])
		var b := _casillero(t[k + 2], t[k + 3])
		r.orden = t[k + Simulacion.TRAMO_ORDEN]
		r.ataca = t[k + Simulacion.TRAMO_ATACA] == 1
		if t[k + Simulacion.TRAMO_DE_PASO]:
			if r.pasos.is_empty():
				r.pasos.append(a)
			r.pasos.append(b)
		else:
			giros.append(b)
	if giros.is_empty() and not llego:
		giros.append(Vector2(Entidades3D.mundo(va.x), Entidades3D.mundo(va.y)))
	r.giros = giros
	if giros:
		r.sale = giros[0]
		r.fin = giros[-1]
		r.meta = r.fin
		for k in range(1, giros.size()):
			r.largo += giros[k - 1].distance_to(giros[k])
		r.falta = r.largo
	return r


# sale: el primer giro, al que va desde donde está, o INF si está quieta; largo: de ahí hasta llegar; filas: las piezas desde ese giro; oscuro: desde dónde ya no se conoce el suelo, si donde
# va tampoco; armada: con qué meta
func _armar(id: int, r: Dictionary) -> void:
	r.armada = r.meta
	r.filas = PackedFloat32Array()
	r.largo = 0.0
	r.oscuro = Vector2.INF
	for k in range(1, r.pasos.size()):
		SueloInterfaz.tramo(r.filas, r.pasos[k - 1], r.pasos[k], 0.0, true)
	var giros: PackedVector2Array = r.giros.duplicate()
	if r.meta != r.fin:                       # a la marca del grupo va desde donde su camino le pasa más cerca: si no, haría un gancho
		var cerca := INF
		var hasta := 0
		var dobla := giros[0]
		for k in range(1, giros.size()):
			var q := Geometry2D.get_closest_point_to_segment(r.meta, giros[k - 1], giros[k])
			if q.distance_to(r.meta) < cerca - 0.1:
				cerca = q.distance_to(r.meta)
				hasta = k
				dobla = q
		giros.resize(hasta)
		if hasta and dobla != giros[-1]:
			giros.append(dobla)
		giros.append(r.meta)
	r.sale = giros[0]
	for k in range(giros.size() - 1, 0, -1):
		SueloInterfaz.tramo(r.filas, giros[k - 1], giros[k], r.largo, false)
		r.largo += giros[k - 1].distance_to(giros[k])
	if _conocido(r.meta):
		return
	for k in range(giros.size() - 1, -1, -1):
		var desde := giros[k - 1] if k else _lugar(id)
		for n in range(0, ceili(desde.distance_to(giros[k])) + 1):
			var p := giros[k].move_toward(desde, n)
			if _conocido(p):
				r.oscuro = p
				return


static func _casillero(x: int, y: int) -> Vector2:
	return Vector2(x, y) + Vector2.ONE * (0.5 - Mapa3D.MITAD)


func _conocido(p: Vector2) -> bool:
	var c := Vector2i((p + Vector2.ONE * Mapa3D.MITAD).floor())
	return i.mapa.relieve.conocido(Rect2i(c, Vector2i.ONE))


# Lo que falta en lo que no se exploró, derecho: va en la pantalla, que el suelo ahí es negro. La marca de llegada de un grupo, también, y a la altura del agua: la del suelo diría si hay un cerro
func _poner_rumbos() -> void:
	rumbos.clear()
	var marcadas := {}
	for id: int in _rutas:
		var r: Dictionary = _rutas[id]
		if r.sale == Vector2.INF or r.callada or _la_lleva_otra(id):
			continue
		if r.oscuro != Vector2.INF:
			var a := Vector3(r.oscuro.x, maxf(i.mapa.altura(r.oscuro.x, r.oscuro.y), Mapa3D.AGUA), r.oscuro.y)
			var b := Vector3(r.meta.x, 0.0, r.meta.y)
			rumbos[id] = r.meta
			if not i.camara.is_position_behind(a) and not i.camara.is_position_behind(b):
				draw_dashed_line(i.camara.unproject_position(a), i.camara.unproject_position(b), Color(TemaInterfaz.VERDE, 0.6), 2.0, 9.0, true, true)
		var llega: Vector2 = r.pasos[-1] if r.pasos else r.meta
		if _manda.get(id, 0) == id and not marcadas.has(llega) and not _conocido(llega) and not i.camara.is_position_behind(Vector3(llega.x, 0.0, llega.y)):
			marcadas[llega] = true
			for radio: float in MARCA_DE_LLEGADA:
				var vuelta := PackedVector2Array()
				for k in 25:
					var q := llega + Vector2.from_angle(TAU * k / 24.0) * radio
					vuelta.append(i.camara.unproject_position(Vector3(q.x, 0.0, q.y)))
				draw_polyline(vuelta, Color(TemaInterfaz.VERDE, 0.75), 2.0, true)


func _poner_nombre_bajo_el_mouse() -> void:
	var id := i.eleccion.sobre
	if not id and i.eleccion.ids.size() == 1 and i.eleccion.clase == "u":
		id = i.eleccion.ids[0]
	if not id or not i.indice.esta(id) or i.obra.activa:
		return
	var que := i.indice.clase(id)
	if que == "p" and i.camara.ancho <= NOMBRES_HASTA:
		return
	var nombre := i.nombre_de(id)
	if nombre == "":
		return
	var p: Vector2
	if que == "u":
		if not i.entidades.lugares.has(id):
			return
		p = i.camara.unproject_position(i.entidades.lugares[id]) + Vector2(0, 26)
	else:
		var caja := i.eleccion.volumen(id)
		p = i.camara.unproject_position(caja.get_center() + Vector3(0, -caja.size.y / 2.0, caja.size.z / 2.0)) + Vector2(0, 22)
	var mano := _la_mano()                     # el guante no lo tapa: si le cae encima, el nombre baja
	if absf(p.x - mano.get_center().x) < _lo_que_ocupa(nombre, p).size.x / 2.0 + mano.size.x / 2.0 + 34.0 and p.y > mano.position.y:
		p.y = maxf(p.y, mano.end.y + 2.0 + _letra.get_ascent(LETRERO))
	p.y += _donde_entra([id, "encima"], _lo_que_ocupa(nombre, p))
	_texto(_encima.get_canvas_item(), nombre, p, TemaInterfaz.LETRA)


# Lo que ocupa el cursor
func _la_mano() -> Rect2:
	return Rect2(i.eleccion.raton, Vector2.ONE * CursorInterfaz.lado_para(i.escala) / i.escala)


func _poner_al_lado_del_mouse() -> void:
	if i.raton_sobre_la_interfaz() or i.eleccion.recuadro.size != Vector2.ZERO:
		return
	var que: String = i.obra.icono() if i.obra.activa else DE_ORDEN.get(i.eleccion.orden, "")
	if que:
		var mano := _la_mano()                 # a la derecha del guante, que si no lo tapa
		FigurasInterfaz.poner(_encima.get_canvas_item(), que, Vector2(mano.end.x + 16.0, mano.position.y + 20.0), 34.0)
