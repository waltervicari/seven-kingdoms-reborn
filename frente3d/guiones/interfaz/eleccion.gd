# Elegir con el mouse y mandar con el clic derecho. Qué orden sale de cada clic lo decide la simulación (mandar y que_haria).
#
# Clic: elegir lo que hay ahí. Arrastrar: las unidades propias del recuadro; entre la tropa, las caravanas no. Con Mayúsculas, sumar o sacar.
# Doble clic en una propia: toda su tropa, que en el 2D es con el clic derecho, y acá ése siempre manda. Clic en el suelo: queda lo que estaba, como en el 2D.
# Clic derecho: mandar; dos seguidos, marchar sin contestar ataques; con Mayúsculas, un punto de paso, y detonar un puercoespín propio (con Alt, siempre
# un punto de paso, como en el 2D). Con una caravana, sobre un mercado, una mina o una fábrica: sumarlo a su ruta.
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name EleccionInterfaz
extends Node

signal cambio(sigue: bool)     # "sigue": lo elegido es lo mismo, y sólo se fue alguno del grupo

const CARAVANA := 67           # "C", en UNIDAD_CLASE
const ARRASTRE := 7.0          # píxeles que hay que mover el mouse para que sea un recuadro
const ALTOS := {"p": 1.0, "e": 1.3, "s": 0.4}
const ALTO_EDIFICIO := {1: 1.5, 7: 1.9, 9: 0.5, 6: 0.7, 4: 0.7}      # los que todavía son un bloque; los demás lo dicen en su escena
const HASTA := 14.0            # más alto que esto no hay nada: ni el techo más alto en la meseta más alta
const EMPINADO := 12.0         # más que cualquier risco: metros que sube el suelo por metro

var i: Interfaz3D
var clase := ""                # lo elegido: "u", "e", "p", "s" o ""
var ids: Array[int] = []       # si son unidades, primero la que manda
var adentro := {}              # {id, fila}: la caravana o el barco elegido, de paso por una parada. Vuelve a quedar elegido al salir, como en el 2D
var raton := Vector2(-100, -100)
var sobre := 0                 # id de lo que está bajo el mouse, o 0
var suelo: Variant = null      # el punto del suelo bajo el mouse, en casilleros, o null
var orden := 0                 # en qué orden se convertiría un clic derecho ahí: ORDEN_*

var _fila := PackedInt32Array()        # de la única unidad elegida, su registro en la última foto
var _apretado := false
var _doble := false            # el clic que se está haciendo es el segundo de dos
var _desde := Vector2.ZERO
var recuadro := Rect2()        # mientras se arrastra


func vaciar() -> void:
	_poner("", [])
	_apretado = false
	recuadro = Rect2()
	sobre = 0


func recnos() -> PackedInt32Array:
	return i.indice.recnos(ids)


func elegir(que: String, cuales: Array[int]) -> void:
	_poner(que, cuales)


func _poner(que: String, cuales: Array[int], sigue := false) -> void:
	if que == "u" and cuales.size() > 1:
		var primera := i.indice.id_de("u", i.sim.la_que_manda(i.indice.recnos(cuales)))
		if primera in cuales:
			cuales = cuales.duplicate()
			cuales.erase(primera)
			cuales.push_front(primera)
	if clase == que and ids == cuales and not adentro:
		return
	adentro = {}
	clase = que if cuales else ""
	ids = cuales
	_anotar()
	cambio.emit(sigue and not ids.is_empty())


func _anotar() -> void:
	if clase == "u" and ids.size() == 1 and i.indice.esta(ids[0]):
		var f := i.indice.fila(ids[0])
		_fila = i.indice.unidades.slice(f, f + Simulacion.UNIDAD_CAMPOS)
	else:
		_fila = PackedInt32Array()


# Entra o sale de una parada: sigue siendo la elegida, así que ni el panel vuelve al principio ni se suelta lo que se estaba por fijar
func _de_paso(entra: bool, id: int) -> void:
	adentro = {"id": id, "fila": _fila} if entra else {}
	clase = "" if entra else "u"
	var quedan: Array[int] = []
	if not entra:
		quedan.append(id)
	ids = quedan
	cambio.emit(true)


## Después de cada foto: lo que ya no está, entró en algún lado o está cayendo deja de estar elegido.
func revisar() -> void:
	if adentro:
		if i.indice.esta(adentro.id):
			_de_paso(false, adentro.id)
		elif not i.sim.de_paso(adentro.fila[Simulacion.UNIDAD_RECNO]):
			_poner("", [])
	elif _fila and not i.indice.esta(ids[0]) and i.sim.de_paso(_fila[Simulacion.UNIDAD_RECNO]):
		_de_paso(true, ids[0])
	var quedan: Array[int] = []
	for id in ids:
		if i.indice.esta(id) and not (clase == "u" and i.indice.unidades[i.indice.fila(id) + Simulacion.UNIDAD_ACCION] == Entidades3D.MUERE):
			quedan.append(id)
	if quedan.size() != ids.size():
		_poner(clase, quedan, true)
	_anotar()


# ---------- qué hay en un punto de la pantalla

## El punto del suelo, en casilleros con decimales. Null si es el cielo o queda afuera del mapa.
func suelo_en(donde: Vector2) -> Variant:
	var o := i.camara.project_ray_origin(donde)
	var r := i.camara.project_ray_normal(donde)
	if r.y > -0.02:
		return null
	var t := (o.y - 3.0) / -r.y
	var se_acerca := EMPINADO * Vector2(r.x, r.z).length() - r.y      # lo más que puede acercarse al suelo por cada metro que avanza
	for k in 1500:                 # avanza lo que seguro no alcanza a tocar: de a pasos iguales, salteaba el filo de un risco
		var p := o + r * t
		var falta := p.y - maxf(i.mapa.altura(p.x, p.z), Mapa3D.AGUA)
		if falta < 0.004:
			var c := Vector2(p.x, p.z) + Vector2.ONE * Mapa3D.MITAD
			return c if Rect2(0, 0, Mapa3D.LADO, Mapa3D.LADO).has_point(c) else null
		t += maxf(falta / se_acerca, 0.02)
	return null


# Para una esquina del recuadro que cae afuera del mapa: dónde tocaría el agua si siguiera. Sin ella, el recuadro busca sólo entre las otras esquinas
func _suelo_o_afuera(donde: Vector2) -> Vector2:
	var c: Variant = suelo_en(donde)
	if c != null:
		return c
	var o := i.camara.project_ray_origin(donde)
	var r := i.camara.project_ray_normal(donde)
	var p := o + r * (o.y - Mapa3D.AGUA) / maxf(-r.y, 0.02)
	return (Vector2(p.x, p.z) + Vector2.ONE * Mapa3D.MITAD).clampf(0.0, Mapa3D.LADO)


## El id de lo que se ve ahí, o 0. Primero las unidades, que son chicas; después lo construido. A un arma o a un barco se lo elige por donde se lo ve: la vela,
## la proa o una rueda; a una persona, apuntándole cerca. Si las dos cosas están ahí, gana la persona que esté justo abajo del mouse.
func que_hay(donde: Vector2) -> int:
	var mejor := 0
	var cerca := 1.0
	var maquina := 0
	var delante := INF
	var vuela := false             # un dios, justo ahí: tapa a la gente que tenga atrás, en el suelo
	var rayos := []
	for d: Vector2 in [Vector2.ZERO, Vector2(5, 0), Vector2(-5, 0), Vector2(0, 5), Vector2(0, -5)]:
		rayos.append([i.camara.project_ray_origin(donde + d), i.camara.project_ray_normal(donde + d)])
	var casillero := i.pixeles_por_casillero()
	for id: int in i.entidades.lugares:
		if i.indice.clase(id) != "u":
			continue
		var lugar := i.entidades.cuerpo_de(id)
		if i.camara.is_position_behind(lugar):
			continue
		var f := i.indice.fila(id)
		var barco: bool = i.indice.unidades[f + Simulacion.UNIDAD_MOVIL] == 83
		var pies := i.camara.unproject_position(lugar)
		var largo := i.entidades.largo(id)
		if absf(pies.x - donde.x) > casillero * (1.5 + largo) or absf(pies.y - donde.y) > casillero * (2.0 + 2.0 * largo):
			continue
		if largo:
			var toca := INF
			for k in rayos.size():      # si no hay nada justo abajo, vale lo que esté a cinco puntos: una soga, una rueda
				toca = minf(toca, i.entidades.toca(id, rayos[k][0], rayos[k][1]) + (1000.0 if k else 0.0))
			if toca < delante:
				delante = toca
				maquina = id
				vuela = toca < 1000.0 and i.indice.unidades[f + Simulacion.UNIDAD_MOVIL] == 65
		var cabeza := i.camara.unproject_position(lugar + Vector3.UP * 0.8)
		var lejos := Geometry2D.get_closest_point_to_segment(donde, pies, cabeza).distance_to(donde) / maxf(casillero * (0.75 if barco else 0.34), 11.0)
		if lejos < cerca:
			cerca = lejos
			mejor = id
	if maquina and (vuela or cerca > 0.5 or i.entidades.largo(mejor)):
		return maquina
	if mejor:
		return mejor
	var o := i.camara.project_ray_origin(donde)
	var r := i.camara.project_ray_normal(donde)
	var antes := INF
	var pasa := _por_donde_pasa(o, r)
	for que in ["e", "p", "s"]:
		var filas := i.indice.filas(que)
		var largo: int = {"e": Simulacion.EDIFICIO_CAMPOS, "p": Simulacion.PUEBLO_CAMPOS, "s": Simulacion.SITIO_CAMPOS}[que]
		for k in range(0, filas.size(), largo):
			if que == "s" and filas[k + Simulacion.SITIO_TAPADO]:
				continue
			if not pasa.intersects(_planta(que, filas, k)):
				continue
			var caja := volumen(filas[k])
			if (caja.get_center() - o).length_squared() > pow(i.camara.alcanza(), 2):
				continue
			var golpe: Variant = caja.grow(0.02).intersects_ray(o, r)
			if golpe != null and (golpe as Vector3).distance_to(o) < antes:
				antes = (golpe as Vector3).distance_to(o)
				mejor = filas[k]
	return mejor


# Lo que cruza el rayo desde lo más alto que hay hasta abajo del mar, visto desde arriba, en casilleros: lo que no está ahí no lo puede tocar. Armar la caja de
# las 200 cosas del mapa en cada cuadro era un milisegundo, y de ésas quedan dos o tres
static func _por_donde_pasa(o: Vector3, r: Vector3) -> Rect2:
	if r.y > -0.02:
		return Rect2(-1e6, -1e6, 2e6, 2e6)
	var a := o + r * maxf((HASTA - o.y) / r.y, 0.0)
	var b := o + r * maxf((Mapa3D.AGUA - 1.0 - o.y) / r.y, 0.0)
	return Rect2(a.x + Mapa3D.MITAD, a.z + Mapa3D.MITAD, 0, 0).expand(Vector2(b.x, b.z) + Vector2.ONE * Mapa3D.MITAD).grow(0.1)


# La misma huella que da el índice, sin buscarla por su id
static func _planta(que: String, f: PackedInt32Array, k: int) -> Rect2:
	match que:
		"e": return Rect2(f[k + Simulacion.EDIFICIO_X1], f[k + Simulacion.EDIFICIO_Y1], f[k + Simulacion.EDIFICIO_X2] - f[k + Simulacion.EDIFICIO_X1] + 1, f[k + Simulacion.EDIFICIO_Y2] - f[k + Simulacion.EDIFICIO_Y1] + 1)
		"p": return Rect2(f[k + Simulacion.PUEBLO_X1], f[k + Simulacion.PUEBLO_Y1], f[k + Simulacion.PUEBLO_X2] - f[k + Simulacion.PUEBLO_X1] + 1, f[k + Simulacion.PUEBLO_Y2] - f[k + Simulacion.PUEBLO_Y1] + 1)
	return Rect2(f[k + Simulacion.SITIO_X], f[k + Simulacion.SITIO_Y], 1, 1)


## El espacio que ocupa un pueblo, un edificio o un sitio, para el clic y para poner su nombre arriba.
func volumen(id: int) -> AABB:
	var h := i.indice.huella(id)
	var que := i.indice.clase(id)
	var c := Vector2(h.position) + Vector2(h.size) / 2.0 - Vector2.ONE * Mapa3D.MITAD
	var y := i.mapa.altura(c.x, c.y)
	var alto: float = ALTOS.get(que, 1.0)
	if que == "e":
		var f := i.indice.fila(id)
		var tipo := i.indice.edificios[f + Simulacion.EDIFICIO_TIPO]
		var en_obra := i.indice.edificios[f + Simulacion.EDIFICIO_EN_OBRA] == 1
		var suya := i.entidades.la_que_hay(tipo, i.indice.edificios[f + Simulacion.EDIFICIO_MODELO], i.entidades.etnia_de(id, i.indice.edificios[f + Simulacion.EDIFICIO_REINO]))
		if suya:
			alto = suya.alto_obra if en_obra else suya.alto
		else:
			alto = ALTO_EDIFICIO.get(tipo, 1.2) * (0.5 if en_obra else 1.0)
		if tipo == Entidades3D.PUERTO:
			y = Mapa3D.AGUA
	return AABB(Vector3(h.position.x - Mapa3D.MITAD, y - 0.1, h.position.y - Mapa3D.MITAD), Vector3(h.size.x, alto + 0.1, h.size.y))


## En cada cuadro: qué hay bajo el mouse y qué pasaría con un clic derecho.
func mirar() -> void:
	if i.raton_sobre_la_interfaz():
		sobre = 0
		orden = 0
		suelo = null
		return
	if i.enlaces.sobre:
		sobre = 0
		orden = 0
		return
	suelo = suelo_en(raton)
	sobre = que_hay(raton)
	orden = 0
	if clase == "u" and ids and suelo != null and not i.obra.activa:
		var c := casillero_de(sobre, suelo)
		orden = i.sim.que_haria(recnos(), c.x, c.y, _clase_para_mandar(sobre), i.indice.recno(sobre) if sobre else 0)
		if sobre and paradas_para(sobre):
			orden = Simulacion.ORDEN_PARADA
		# ahí ya para, o no le queda lugar en la ruta: el clic sólo la acerca. Que la flecha no prometa otra cosa
		if orden == Simulacion.ORDEN_MOVER and sobre and i.indice.clase(sobre) == "e" and i.indice.unidades[i.indice.fila(ids[0]) + Simulacion.UNIDAD_CLASE] == CARAVANA:
			orden = 0
		if ids.size() == 1 and sobre == ids[0]:      # sobre sí misma no hay nada que mandar: un barco no se embarca en él
			orden = 0
		if Input.is_key_pressed(KEY_SHIFT) and i.indice.esta(ids[0]) and i.indice.es_propio(ids[0]):
			orden = Simulacion.ORDEN_ATACAR_UNIDAD if _se_detona(sobre) else Simulacion.ORDEN_PUNTO_DE_PASO


# Con Mayúsculas, el clic derecho también ataca a uno propio, si es de los que se detonan: cuáles son, lo sabe la simulación
func _se_detona(id: int) -> bool:
	return id != 0 and ids != [id] and i.indice.clase(id) == "u" and i.indice.es_propio(id) and i.sim.puedo(Simulacion.ORDEN_ATACAR_UNIDAD, recnos(), PackedInt32Array([i.indice.recno(id)])) == 0


func _clase_para_mandar(id: int) -> String:
	var que := i.indice.clase(id) if id else ""
	return que if que != "s" else ""


# De un edificio, el casillero suyo más cercano al punto: el rayo pudo tocarlo alto, con el suelo de atrás.
func casillero_de(id: int, punto: Vector2) -> Vector2i:
	var c := Vector2i(punto)
	if id:
		var h := i.indice.huella(id)
		c = c.clamp(h.position, h.end - Vector2i.ONE)
	return c.clamp(Vector2i.ZERO, Vector2i.ONE * (Mapa3D.LADO - 1))


# ---------- el mouse

# Mientras se arrastra, aunque el mouse pase por arriba de un panel
func _input(e: InputEvent) -> void:
	if e is InputEventMouse:
		raton = e.position
	if not _apretado or not i.se_juega():
		return
	if e is InputEventMouseMotion:
		if recuadro.size != Vector2.ZERO or raton.distance_to(_desde) > ARRASTRE:
			recuadro = Rect2(_desde, Vector2.ZERO).expand(raton)
			recuadro.size = recuadro.size.max(Vector2.ONE)
			get_viewport().set_input_as_handled()
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and not e.pressed:
		_apretado = false
		if recuadro.size != Vector2.ZERO:
			_elegir_recuadro(e.shift_pressed)
		else:
			_elegir_punto(_desde, e.shift_pressed, _doble)
		recuadro = Rect2()
		get_viewport().set_input_as_handled()


func _unhandled_input(e: InputEvent) -> void:
	if not e is InputEventMouseButton or not e.pressed or not i.se_juega():
		return
	if i.obra.activa:
		if e.button_index == MOUSE_BUTTON_LEFT:
			i.obra.clic(e.shift_pressed)
		elif e.button_index == MOUSE_BUTTON_RIGHT:
			i.obra.dejar()
		return
	if e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT] and not _apretado and i.enlaces.tocar(e.button_index == MOUSE_BUTTON_RIGHT):
		return
	if e.button_index == MOUSE_BUTTON_LEFT:
		_apretado = true
		_doble = e.double_click
		_desde = e.position
	elif e.button_index == MOUSE_BUTTON_RIGHT and not _apretado:
		_mandar(e.position, e.double_click, e.alt_pressed, e.shift_pressed)


func _elegir_punto(donde: Vector2, sumar: bool, doble := false) -> void:
	var id := que_hay(donde)
	if not id:
		return
	var que := i.indice.clase(id)
	if doble and que == "u" and i.indice.es_propio(id):
		_elegir_tropa(id, sumar)
	elif sumar and que == "u" and clase == "u" and i.indice.es_propio(id) and i.indice.es_propio(ids[0]):
		var otras := ids.duplicate()
		if id in otras:
			otras.erase(id)
		else:
			otras.append(id)
		_poner("u", otras)
	else:
		_poner(que, [id])
	i.p.sonido.elegida(id)


# Las que salieron juntas de un fuerte, o siguen a la misma persona: quiénes son lo dice la simulación, con la regla del 2D
func _elegir_tropa(id: int, sumar: bool) -> void:
	var suyas: Array[int] = []
	for r in i.sim.tropa_de(i.indice.recno(id)):
		var una := i.indice.id_de("u", r)
		if una:
			suyas.append(una)
	if sumar and clase == "u" and i.indice.es_propio(ids[0]):
		for una in ids:
			if not una in suyas:
				suyas.append(una)
	_poner("u", suyas)


# El puente da las del jugador en un rectángulo de casilleros; con la cámara en perspectiva o girada, el de la pantalla es otra
# figura: se pide el que lo contiene y se dejan las que se ven adentro.
func _elegir_recuadro(sumar: bool) -> void:
	var limites := Rect2(_suelo_o_afuera(recuadro.position), Vector2.ZERO)
	for esquina in [recuadro.position + Vector2(recuadro.size.x, 0), recuadro.end, recuadro.position + Vector2(0, recuadro.size.y)]:
		limites = limites.expand(_suelo_o_afuera(esquina))
	var a := Vector2i(limites.position) - Vector2i.ONE * 3
	var b := Vector2i(limites.end) + Vector2i.ONE * 3
	var suyas: Array[int] = []
	for r in i.sim.unidades_en(a.x, a.y, b.x, b.y):
		var id := i.indice.id_de("u", r)
		if id in i.entidades.lugares and recuadro.has_point(i.camara.unproject_position(i.entidades.cuerpo_de(id) + Vector3.UP * 0.35)):
			suyas.append(id)
	suyas = _sin_caravanas(suyas)
	if suyas.is_empty():
		return
	if sumar and clase == "u" and i.indice.es_propio(ids[0]):
		for id in ids:
			if not id in suyas:
				suyas.append(id)
	_poner("u", suyas)
	i.p.sonido.elegida()


# A quien junta la tropa los camellos que pasan por el medio le estorban: sólo se eligen si en el recuadro no hay otra cosa
func _sin_caravanas(cuales: Array[int]) -> Array[int]:
	var tropa := cuales.filter(func(id: int) -> bool: return not _es_caravana(id))
	return tropa if tropa else cuales


func _es_caravana(id: int) -> bool:
	return i.indice.esta(id) and i.indice.unidades[i.indice.fila(id) + Simulacion.UNIDAD_CLASE] == CARAVANA      # adentro de un mercado sigue elegida, y no está


## Si lo elegido son caravanas y ese edificio sirve para su ruta: [[recno, en cuál de sus paradas queda], ...], de las que todavía no paran ahí y tienen lugar.
func paradas_para(id: int) -> Array:
	var van := []
	if clase != "u" or i.indice.clase(id) != "e" or not ids.all(_es_caravana) or not i.indice.es_propio(ids[0]):
		return van
	var edificio := i.indice.recno(id)
	for recno in recnos():
		var hay := i.rutas.edificios(recno)
		if edificio in hay:
			continue
		for cual in range(1, RutasInterfaz.PARADAS + 1):
			if cual > hay.size() or hay[cual - 1] == 0:
				if i.sim.puedo(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([recno, cual, edificio])) == 0:
					van.append([recno, cual])
				break
	return van


func _mandar(donde: Vector2, doble: bool, alt: bool, mayus: bool) -> void:
	var punto: Variant = suelo_en(donde)
	if clase != "u" or punto == null or not i.indice.es_propio(ids[0]):
		return
	var id := que_hay(donde)
	var c := casillero_de(id, punto)
	mandar_a(c, id, doble, alt, mayus)


## También la usa el minimapa.
func mandar_a(c: Vector2i, id := 0, doble := false, alt := false, mayus := false) -> void:
	if clase != "u" or not ids or not i.indice.es_propio(ids[0]):
		return
	var u := recnos()
	var sera := i.sim.que_haria(u, c.x, c.y, _clase_para_mandar(id), i.indice.recno(id) if id else 0)
	var motivo := 0
	var de_paso := alt or mayus and not _se_detona(id)
	var ruta := paradas_para(id) if id and not de_paso else []
	if ruta:
		_comerciar(ruta, c, id)
		return
	if de_paso:
		if doble:                  # el segundo clic en el mismo lugar lo borraría
			return
		motivo = i.sim.punto_de_paso(u, c.x, c.y)
		sera = Simulacion.ORDEN_MOVER
	elif mayus:
		sera = Simulacion.ORDEN_ATACAR_UNIDAD
		motivo = i.sim.atacar_unidad(u, i.indice.recno(id))
	elif doble and sera == Simulacion.ORDEN_MOVER:
		motivo = i.sim.marchar(u, c.x, c.y)
	else:
		motivo = i.sim.mandar(u, c.x, c.y, _clase_para_mandar(id), i.indice.recno(id) if id else 0)
	if motivo:
		i.avisar_motivo(motivo)
		return
	i.anotar_orden()
	i.p.sonido.orden(Simulacion.ORDEN_MANDAR)
	i.marcas.golpe(Vector2(c) + Vector2(0.5, 0.5), TemaInterfaz.ROJO if es_ataque(sera) else TemaInterfaz.ORO if sera != Simulacion.ORDEN_MOVER else TemaInterfaz.VERDE, id)
	if sera == Simulacion.ORDEN_MOVER and id and not de_paso:
		_por_que_no_entra(u, id)
		if i.indice.clase(id) == "e":
			i.rutas.como_se_agrega(u, i.indice.recno(id))


func _comerciar(ruta: Array, c: Vector2i, id: int) -> void:
	for va: Array in ruta:
		var motivo := i.sim.parada(va[0], va[1], i.indice.recno(id))
		if motivo:
			i.avisar_motivo(motivo)
			return
	i.anotar_orden()
	i.p.sonido.orden(Simulacion.ORDEN_MANDAR)
	i.marcas.golpe(Vector2(c) + Vector2(0.5, 0.5), TemaInterfaz.ORO, id)
	i.avisar("%s: %s" % [i.sim.texto("parada%d" % ruta[0][1]), i.nombre_de(id)])
	i.panel.ensuciar()


# Un espía que no entra sólo se arrima, como en el 2D: que se sepa por qué
func _por_que_no_entra(u: PackedInt32Array, id: int) -> void:
	var que := i.indice.clase(id)
	if not que in ["e", "p"] or i.indice.es_propio(id) or not i.indice.reino_de(id) or not i.indice.unidades[i.indice.fila(ids[0]) + Simulacion.UNIDAD_ESPIA]:
		return
	var motivo := i.sim.puedo(Simulacion.ORDEN_ENTRAR_A_EDIFICIO if que == "e" else Simulacion.ORDEN_ENTRAR_A_PUEBLO, u, PackedInt32Array([i.indice.recno(id)]))
	if motivo:
		i.avisar(i.sim.texto("espia_color") if motivo == Simulacion.MOTIVO_AJENO else i.sim.nombre("v", motivo))


static func es_ataque(cual: int) -> bool:
	return cual in [Simulacion.ORDEN_ATACAR_UNIDAD, Simulacion.ORDEN_ATACAR_EDIFICIO, Simulacion.ORDEN_ATACAR_PUEBLO]
