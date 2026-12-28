# Elegir un lugar o un blanco: dónde va un edificio o un pueblo nuevo, dónde para una caravana, dónde cae un poder. Lo que se construye
# se ve como una figura sobre el terreno, verde donde entra y roja donde no: lo dice la simulación (donde_construir).
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name ObraInterfaz
extends Node3D

const CADA := 1.0              # segundos entre una pregunta y otra de dónde entra: en el camino algo puede haber cambiado
const VERDE := Color(0.35, 0.95, 0.30, 0.40)
const ROJO := Color(1.0, 0.22, 0.16, 0.45)
const AMARILLO := Color(1.0, 0.80, 0.20, 0.45)
const BLANCO := Color(1.0, 1.0, 1.0, 0.38)
const MINA := 6                # FIRM_MINE

var i: Interfaz3D
var activa := false
var orden := 0                 # ORDEN_CONSTRUIR, ORDEN_ASENTAR, ORDEN_PARADA u ORDEN_PODER_DIVINO
var tipo := 0                  # FIRM_*, 0 un pueblo
var planta := Vector2i.ONE
var esquina := Vector2i(-1, -1)
var entra := false
var se_suma := false           # fundar un pueblo, encima de uno donde esa gente puede entrar: como en el 2D, va a vivir ahí
var enlaces := PackedInt32Array()      # con qué quedaría conectado ahí
var sin_mineral := false       # una mina donde no se ve ningún yacimiento: las reglas la dejan, y no sirve

var _ids: Array[int] = []      # quién lo hace
var _cual := 0                 # qué parada, o qué poder
var _alcance := 0              # de ese poder: ver ACCION_VALOR
var _barco := false            # para quién es la parada
var _donde := PackedByteArray()
var _desde := 0.0
var _figura: Node3D


func empezar(que: int, quienes: Array[int], cual := 0, alcance := 0) -> void:
	dejar()
	activa = true
	orden = que
	se_suma = false
	_ids = quienes.duplicate()
	_cual = cual
	_alcance = alcance
	_barco = _quien() > 0 and char(i.indice.unidades[i.indice.fila(_ids[0]) + Simulacion.UNIDAD_CLASE]) == "S"
	sin_mineral = false
	tipo = cual if que == Simulacion.ORDEN_CONSTRUIR else 0
	planta = i.planta_de(tipo) if _con_figura() else Vector2i.ONE
	_desde = CADA
	esquina = Vector2i(-1, -1)
	if _con_figura():
		_poner_figura()
	explicar()


## El cartel que dice qué hay que hacer.
func explicar() -> void:
	i.avisar(_que_hacer() + "  " + i.sim.texto("clic_derecho_cancela")
			+ ("\n" + i.sim.rotulo(Simulacion.ROTULO_EXTRAE, 0) if sin_mineral else ""), true)


func _que_hacer() -> String:
	if _con_figura():
		return i.sim.nombre("l", tipo)
	if orden == Simulacion.ORDEN_PODER_DIVINO:
		return i.sim.texto("donde_poder" if _alcance else "donde_poder_ir")
	return i.sim.texto("donde_puerto" if _barco else "donde_parada")


# De los que figuran en la foto, que son los que el jugador ya descubrió
func _hay_mineral() -> bool:
	var s := i.indice.sitios
	for f in range(0, s.size(), Simulacion.SITIO_CAMPOS):
		if s[f + Simulacion.SITIO_TIPO] == 1 and Rect2i(esquina, planta).has_point(Vector2i(s[f + Simulacion.SITIO_X], s[f + Simulacion.SITIO_Y])):
			return true
	return false


func dejar() -> void:
	if not activa:
		return
	activa = false
	enlaces = PackedInt32Array()
	if _figura:
		_figura.queue_free()
		_figura = null
	i.callar()


func icono() -> String:
	if se_suma:
		return "bandera"
	if _con_figura():
		return "" if entra else "prohibido"
	return "bandera" if entra else "prohibido"


func _con_figura() -> bool:
	return orden == Simulacion.ORDEN_CONSTRUIR or orden == Simulacion.ORDEN_ASENTAR


func _quien() -> int:
	return i.indice.recno(_ids[0]) if _ids and i.indice.esta(_ids[0]) else 0


func _de_paso() -> bool:
	return not i.eleccion.adentro.is_empty() and i.eleccion.adentro.id in _ids


## En cada cuadro, antes de dibujar el suelo.
func mirar(s: SueloInterfaz, delta: float) -> void:
	if not activa:
		return
	if _ids.size() > 1:            # de un grupo, los que quedan
		_ids.assign(_ids.filter(func(id: int) -> bool: return id in i.eleccion.ids))
	if not _quien():               # murió, o entró en algún lado; si está de paso por una parada, se la espera
		entra = false
		if not _de_paso():
			dejar()
		return
	_desde += delta
	var suelo: Variant = i.eleccion.suelo
	if not _con_figura():
		var id := i.eleccion.sobre
		entra = suelo != null and (orden == Simulacion.ORDEN_PODER_DIVINO or (id and i.indice.clase(id) == "e"
				and i.sim.puedo(orden, PackedInt32Array(), PackedInt32Array([_quien(), _cual, i.indice.recno(id)])) == 0))
		if entra and _alcance:
			_area(s, Vector2i(suelo as Vector2))
		return
	if _desde >= CADA:
		_donde = i.sim.donde_construir(_quien(), tipo)
		_desde = 0.0
	entra = false
	enlaces = PackedInt32Array()
	var encima := i.eleccion.sobre
	se_suma = suelo != null and orden == Simulacion.ORDEN_ASENTAR and encima != 0 and i.indice.clase(encima) == "p" \
			and i.sim.puedo(Simulacion.ORDEN_ENTRAR_A_PUEBLO, i.indice.recnos(_ids), PackedInt32Array([i.indice.recno(encima)])) == 0
	if _figura:
		_figura.visible = suelo != null and not se_suma
	if suelo == null:
		return
	if se_suma:
		s.contorno(i.indice.huella(encima), Color(VERDE, 1.0))
		return
	esquina = Vector2i((suelo as Vector2 - Vector2(planta) / 2.0).round()).clamp(Vector2i.ZERO, Vector2i.ONE * Mapa3D.LADO - planta)
	entra = _donde[esquina.y * Mapa3D.LADO + esquina.x] != 0
	if entra:                      # como en el 2D, sólo donde se puede
		enlaces = i.sim.enlaces("f", (tipo * Mapa3D.LADO + esquina.y) * Mapa3D.LADO + esquina.x)
	var antes := sin_mineral
	sin_mineral = entra and orden == Simulacion.ORDEN_CONSTRUIR and tipo == MINA and not _hay_mineral()
	if sin_mineral != antes:
		explicar()
	var color := ROJO if not entra else AMARILLO if sin_mineral else VERDE
	for y in planta.y:
		for x in planta.x:
			s.casillero(esquina + Vector2i(x, y), color)
	s.contorno(Rect2(esquina, planta), Color(color, 1.0))
	if _figura:
		var c := Vector2(esquina) + Vector2(planta) / 2.0 - Vector2.ONE * Mapa3D.MITAD
		_figura.position = Vector3(c.x, maxf(i.mapa.altura(c.x, c.y), Mapa3D.AGUA) + 0.04, c.y)
		if entra and tipo == Entidades3D.PUERTO and _figura is Edificio3D:
			_figura.modelo = Entidades3D.MIRA.get(_donde[esquina.y * Mapa3D.LADO + esquina.x], 13)
		if _figura.has_meta("tinte"):
			(_figura.get_meta("tinte") as StandardMaterial3D).albedo_color = Color(color, 0.38)


# A quién alcanza el poder: los mismos casilleros que pinta el 2D
func _area(s: SueloInterfaz, blanco: Vector2i) -> void:
	for y in range(1 - _alcance, _alcance):
		var ancho := _alcance - absi(y) / 2
		for x in range(1 - ancho, ancho):
			var c := blanco + Vector2i(x, y)
			if Rect2i(0, 0, Mapa3D.LADO, Mapa3D.LADO).has_point(c):
				s.casillero(c, BLANCO)


## Por qué está en rojo. De lo que no se exploró no se dice nada: preguntarlo delataría si ahí hay un yacimiento, agua o alguien.
func _porque() -> int:
	var vista := i.sim.capa(Simulacion.CAPA_VISTA)
	for y in planta.y:
		for x in planta.x:
			if vista[(esquina.y + y) * Mapa3D.LADO + esquina.x + x] == 0:
				return Simulacion.MOTIVO_OCUPADO
	var datos := PackedInt32Array([_quien(), tipo, esquina.x, esquina.y]) if orden == Simulacion.ORDEN_CONSTRUIR else PackedInt32Array([esquina.x, esquina.y])
	var motivo := i.sim.puedo(orden, PackedInt32Array() if orden == Simulacion.ORDEN_CONSTRUIR else i.indice.recnos(_ids), datos)
	return motivo if motivo else Simulacion.MOTIVO_OCUPADO


func clic(seguir: bool) -> void:
	var quien := _quien()
	if not quien and _de_paso():
		i.avisos.decir(i.sim.texto("de_paso"), false, TemaInterfaz.ROJO)
	if not quien or i.eleccion.suelo == null:
		return
	var motivo := 0
	var c := Vector2i(i.eleccion.suelo as Vector2)
	match orden:
		Simulacion.ORDEN_CONSTRUIR:
			motivo = i.sim.construir(quien, tipo, esquina.x, esquina.y) if entra else _porque()
		Simulacion.ORDEN_ASENTAR:
			var id := i.eleccion.sobre
			if id and i.indice.clase(id) == "p" and not entra:      # como en el 2D: asentarse en uno que ya está
				motivo = i.sim.entrar_a_pueblo(i.indice.recnos(_ids), i.indice.recno(id))
			else:
				motivo = i.sim.asentar(i.indice.recnos(_ids), esquina.x, esquina.y) if entra else _porque()
		Simulacion.ORDEN_PARADA:
			var id := i.eleccion.sobre
			motivo = i.sim.parada(quien, _cual, i.indice.recno(id)) if id and i.indice.clase(id) == "e" else Simulacion.MOTIVO_NO_CORRESPONDE
		Simulacion.ORDEN_PODER_DIVINO:
			motivo = i.sim.poder_divino(quien, _cual, c.x, c.y)
			if not motivo:
				i.entidades.blancos[_ids[0]] = Vector2(c) + Vector2(0.5, 0.5) - Vector2.ONE * Mapa3D.MITAD
	if motivo:
		if orden == Simulacion.ORDEN_PARADA and motivo in [Simulacion.MOTIVO_NO_CORRESPONDE, Simulacion.MOTIVO_NO_ESTA]:      # ahí no se para: dónde sí
			i.avisos.decir(_que_hacer(), false, TemaInterfaz.ROJO)
		else:
			i.avisar_motivo(motivo)
		return
	i.anotar_orden()
	i.p.sonido.orden(orden)
	i.marcas.golpe(Vector2(esquina) + Vector2(planta) / 2.0 if _con_figura() else Vector2(c) + Vector2(0.5, 0.5), TemaInterfaz.VERDE)
	i.panel.ensuciar()
	if not (seguir and orden == Simulacion.ORDEN_CONSTRUIR):
		dejar()


# El modelo si lo hay, transparente; si no, un bloque del tamaño del edificio
func _poner_figura() -> void:
	var escena: PackedScene
	var raza := i.indice.unidades[i.indice.fila(_ids[0]) + Simulacion.UNIDAD_RAZA]
	if tipo:
		# las sedes son una por raza, y su modelo es la raza; los demás, como los hace la gente del rey
		escena = i.entidades.ficha(tipo, raza, i.indice.reino(i.indice.jugador, Simulacion.REINO_RAZA)).get("escena")
	else:
		escena = i.entidades.pueblo_de(raza)
	if escena:
		var n: Reino = escena.instantiate()
		n.reino = i.indice.reino(i.indice.jugador, Simulacion.REINO_ESQUEMA)
		_figura = n
		add_child(n)                   # antes: lo de lejos se arma al entrar, y también va transparente
		if n is Pueblo3D:              # como uno recién fundado: la distribución A-30, sin las plantas
			n.poner(PackedInt32Array([0, 1, 0, raza, 13, 92, 73, 0, 3, 2, 0, 0, 38, 74, 0, 3, 2, 0, 0, 46, 107, 0, 4, 0, 0, 0, 27, 50]), Vector2i.ZERO, false)
		for g: GeometryInstance3D in n.find_children("*", "GeometryInstance3D", true, false):
			g.transparency = 0.45
			g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if g.name.begins_with("suelo_"):
				g.visible = false
	else:
		var m := MeshInstance3D.new()
		var caja := BoxMesh.new()
		var alto: float = Entidades3D.ALTOS.get(tipo, 0.6) if tipo else 0.5
		caja.size = Vector3(planta.x - 0.5, alto, planta.y - 0.5)
		m.mesh = caja
		m.position.y = alto / 2.0
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var tinte := StandardMaterial3D.new()
		tinte.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		tinte.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
		m.material_override = tinte
		_figura = Node3D.new()
		_figura.add_child(m)
		_figura.set_meta("tinte", tinte)
	if not _figura.is_inside_tree():
		add_child(_figura)
