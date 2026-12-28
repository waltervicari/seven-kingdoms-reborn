# Lo que queda de los que cayeron: se pudren, asoman los huesos, y se los traga el pasto. En 1997 eran cinco dibujos: tendido, desollado, costillas con carne,
# costillar pelado y nada; acá es de corrido, y dura lo suficiente para verlo jugando.
#
# Entidades3D dibuja la caída; cuando el cuerpo quedó quieto lo entrega (recibir), y desde ahí es cosa de este nodo. El que está vivo no paga nada por esto: lo caído
# se dibuja aparte, con la misma malla y en la misma pose, y otros sombreadores (arte/restos/*_restos.gdshader), que con el cuerpo recién caído dan la misma imagen. Por
# dónde va cada uno lo calcula la placa con un reloj; acá sólo se rehacen las listas cuando algo cambió, o unas veces por segundo.
#
# Abajo del cuerpo va su esqueleto (arte/restos/NOMBRE.glb, arte/restos/esqueletos.py): uno por cada esqueleto de animación, no por modelo. **Una etnia, un oficio o
# un aspecto nuevo no necesita nada**, y un monstruo nuevo sin esqueleto se deshace igual, sin huesos.
# Es sólo aspecto. 7k-moderno. GPL-3.0-or-later.
class_name Restos3D
extends Node3D

const CARPETA := "res://arte/restos/"
const POR_UNO := Tropa.POR_UNO
const APURO := 5.0                   # pudrir.gdshaderinc
const DESDE_HUESOS := 0.24           # cuándo aparece el esqueleto (esqueleto_restos.gdshader),
const ENTERO := [0.20, 0.55, 9.0, 0.42, 0.42]      # por familia: hasta cuándo no tiene agujeros (pudrir.gdshaderinc). Sin ellos cuesta la mitad
const SIN_RELIEVE := 0.30           # cuándo a una persona ya se le fueron las manchas y el relieve: sigue el _gastado, que cuesta la quinta parte (persona_*.gdshaderinc),
const CEDE := 0.38                   # y desde cuándo está tan cambiado que alcanza con el modelo de lejos: antes se nota, en un casco o una cresta
const SIN_PIEL := 0.62               # cuándo a una persona ya no le queda piel ni pelo, y va sólo la ropa (pudrir.gdshaderinc),
const SIN_CUERPO := 0.99             # cuándo ya no queda nada del cuerpo,
const SIN_SOMBRA := 0.62             # cuándo deja de hacer sombra el que es de carne,
const SIN_CONTACTO := 0.80           # y su mancha oscura en el suelo (contacto.gdshaderinc),
const CADA := 0.4                    # segundos entre dos repasos
const LEJOS := 5.0                   # casilleros por fuera de lo que se ve
const VUELTA := 4096.0               # segundos: el reloj de la placa no crece para siempre, que perdería precisión

enum { CARNE, HUESO, PIEDRA, PLANTA, MADERA }
## Los que no son de carne. Las armas de guerra se encuentran solas, por su sombreador
const FAMILIAS := {"deezboanz": HUESO, "rokken": PIEDRA, "karrotten": PLANTA}
const DUROS := ["espada", "escudo", "ballesta", "vaina", "arma", "maza", "lanza", "carga"]      # cómo empiezan los huesos que llevan algo que no se pudre
const TELAS := ["capa", "falda"]
const CABEZAS := ["cabeza"]


class Uno:
	var id := 0
	var tropa: Tropa
	var fila: PackedFloat32Array     # como la de Tropa._datos
	var lugar := Vector2.ZERO
	var piso := 0.0
	var nace := 0.0
	var apuro := 0.0

	func edad(reloj: float) -> float:
		return reloj - nace + (maxf(reloj - apuro, 0.0) * APURO if apuro else 0.0)


class Grupo:
	var familia := CARNE
	var cuerpo: Array[MultiMeshInstance3D] = [null, null, null]      # entero, por nivel; dos pueden ser el mismo
	var roto: Array[MultiMeshInstance3D] = [null, null]      # con agujeros: alcanza con un modelo más simple
	var gastado: Array[MultiMeshInstance3D] = [null, null]   # desde SIN_RELIEVE. Si es una persona, con otro sombreador, que cuesta la quinta parte; si no, el de antes
	var harapos: Array[MultiMeshInstance3D] = [null, null]   # desde SIN_PIEL
	var sombra: MultiMeshInstance3D
	var contacto: MultiMeshInstance3D
	var huesos: Array = []           # [de cerca, de lejos], que comparten todos los del mismo esqueleto


static var reloj := 1.0              # no anda en pausa. En 0 no: apuro = 0 es que no está apurado

var mapa: Mapa3D
var lista: Array[Uno] = []           # del más viejo al más nuevo
var dura := 45.0                     # segundos

var triangulos := {}                 # Tropa -> cuántos son los suyos con cada nivel de ella: Tropa.repartir()

var _grupos := {}                    # Tropa -> Grupo
var _huesos := {}                    # nombre del esqueleto -> [de cerca, de lejos]
var _materiales := {}                # [el de los vivos, cómo está] -> el de los caídos
var _van := {}                       # MultiMeshInstance3D -> sus filas, mientras se rehacen
var _leidos: Array[Resource] = []    # mientras estén acá, load() los da al instante
var _toca := 0.0
var _medio := Vector2.INF
var _niveles := 0


func _ready() -> void:
	dura = Nivel3D.de("restos_duran")
	for archivo in ResourceLoader.list_directory(CARPETA):      # leer uno del disco son 20 ms: que no sea cuando cae el primero
		if archivo.ends_with(".glb"):
			_leidos.append(load(CARPETA + archivo))


## Se la prepara antes de que haga falta: el primer muerto no tiene que frenar la imagen (Entidades3D._una_de_cada).
func preparar(tropas: Array) -> void:
	for t: Tropa in tropas:
		if t and not _es_dios(t):
			_grupo(t)


## La primera de éstas que todavía no lo está, y nada más: son hasta 8 ms, y así no caen dos en el mismo cuadro. Si faltaba alguna.
func preparar_una(tropas: Array) -> bool:
	for t: Tropa in tropas:
		if t and not _grupos.has(t) and not _es_dios(t):
			_grupo(t)
			return true
	return false


static func _es_dios(t: Tropa) -> bool:
	return Unidades.NOMBRES.find_key(String(t.name)) in range(18, 25) + [41, 42, 43]


## Quedó quieto: fila son sus números tal como se lo dibujó por última vez. hace: segundos desde que cayó.
func recibir(id: int, t: Tropa, fila: PackedFloat32Array, hace: float) -> void:
	var u := Uno.new()
	u.id = id
	u.tropa = t
	u.fila = fila
	u.lugar = Vector2(fila[3], fila[11])
	u.piso = mapa.altura(u.lugar.x, u.lugar.y) if mapa else 0.0
	u.nace = reloj - hace
	fila[17] = u.nace
	fila[18] = 0.0
	fila[19] = fposmod(fila[19], 1.0)
	lista.append(u)
	_toca = 0.0


func olvidar() -> void:
	lista.clear()
	_toca = 0.0


## El suelo cambió: lo aplanó una obra.
func reapoyar() -> void:
	for u in lista:
		var y := mapa.altura(u.lugar.x, u.lugar.y)
		u.fila[7] += y - u.piso
		u.piso = y
	_toca = 0.0


## delta = 0 en pausa. pixeles: lo que mide un casillero en la pantalla.
func dibujar(delta: float, medio: Vector2, radio: float, pixeles: float) -> void:
	reloj += delta
	if reloj > VUELTA:                       # a los sesenta y ocho minutos, y cada tanto
		reloj -= VUELTA - 1024.0
		for u in lista:
			u.nace -= VUELTA - 1024.0
			u.fila[17] = u.nace
			if u.apuro:
				u.apuro -= VUELTA - 1024.0
				u.fila[18] = u.apuro
		_toca = 0.0
	var ahora: float = Nivel3D.de("restos_duran")
	if ahora != dura:                        # cambió la calidad: cada uno sigue por donde iba
		for u in lista:
			u.nace = reloj - u.edad(reloj) / dura * ahora
			u.apuro = 0.0
			u.fila[17] = u.nace
			u.fila[18] = 0.0
		dura = ahora
		_toca = 0.0
	RenderingServer.global_shader_parameter_set("restos", Vector4(reloj, dura, 0.0 if Tropa.con_sangre else 1.0, 0.0))
	if lista.is_empty() and _van.is_empty():
		return
	_toca -= delta
	var niveles := 0
	for t: Tropa in _grupos:
		niveles = niveles * 3 + t._nivel
	if _toca > 0.0 and medio.distance_to(_medio) < LEJOS * 0.4 and niveles == _niveles:
		return
	_toca = CADA
	_medio = medio
	_niveles = niveles
	_repasar()
	_repartir(medio, radio + LEJOS, pixeles)


func _repasar() -> void:
	lista = lista.filter(func(u: Uno) -> bool: return u.edad(reloj) < dura)
	var tope: int = Nivel3D.de("restos_cuerpos")
	if lista.size() > tope * 2:              # una matanza sin fin: ni apurándolos alcanza
		lista = lista.slice(lista.size() - tope * 2)
	var sobran := lista.size() - tope
	for i in lista.size():
		var u := lista[i]
		if not u.apuro and (i < sobran or tapado(u.lugar)):
			u.apuro = reloj
			u.fila[18] = reloj


# Le construyeron encima
static func tapado(p: Vector2) -> bool:
	var x := int(p.x + Mapa3D.MITAD)
	var z := int(p.y + Mapa3D.MITAD)
	return Tropa._cosas.size() == Mapa3D.LADO * Mapa3D.LADO and x >= 0 and z >= 0 and x < Mapa3D.LADO and z < Mapa3D.LADO and Tropa._cosas[z * Mapa3D.LADO + x] & 15 in [3, 4]


func _repartir(medio: Vector2, radio: float, pixeles: float) -> void:
	var antes := _van.keys()
	triangulos.clear()
	_van.clear()
	var cual := 0 if pixeles >= Nivel3D.de("restos_cerca") else 1
	for u in lista:
		if u.lugar.distance_squared_to(medio) > radio * radio:
			continue
		var g := _grupo(u.tropa)
		var p := u.edad(reloj) / dura
		var con_margen := p + CADA * (1.0 + (APURO if u.apuro else 0.0)) / dura      # lo que va a andar hasta el próximo repaso
		var son: Array = triangulos.get_or_add(u.tropa, [0, 0, 0])
		if p < SIN_CUERPO:
			for nivel in 3:
				var con := g.cuerpo[nivel]
				if con_margen >= ENTERO[g.familia]:
					var simple := maxi(nivel - 1, 0)
					con = g.roto[simple] if p < SIN_RELIEVE else (g.gastado if p < SIN_PIEL else g.harapos)[maxi(simple, cual if p > CEDE else 0)]
				son[nivel] += int(con.get_meta("triangulos"))
				if nivel == u.tropa._nivel:
					_sumar(con, u.fila)
		if g.sombra and p < (SIN_SOMBRA if g.familia == CARNE else 0.96):
			_sumar(g.sombra, u.fila)
		if g.contacto and p < SIN_CONTACTO:
			_sumar(g.contacto, u.fila)
		if g.huesos and con_margen > DESDE_HUESOS:
			_sumar(g.huesos[cual], u.fila)
			for nivel in 3:
				son[nivel] += int(g.huesos[cual].get_meta("triangulos"))
	for n: MultiMeshInstance3D in antes:
		if not _van.has(n):
			n.visible = false
	for n: MultiMeshInstance3D in _van:
		var datos: PackedFloat32Array = _van[n]
		var son := datos.size() / POR_UNO
		if n.multimesh.instance_count < son:
			n.multimesh.instance_count = maxi(son * 2, 8)
		datos.resize(n.multimesh.instance_count * POR_UNO)
		n.multimesh.buffer = datos
		n.multimesh.visible_instance_count = son
		n.visible = true


func _sumar(n: MultiMeshInstance3D, fila: PackedFloat32Array) -> void:
	if not _van.has(n):
		_van[n] = PackedFloat32Array()
	_van[n].append_array(fila)


# ---------- con qué se dibuja cada uno

func _grupo(t: Tropa) -> Grupo:
	if _grupos.has(t):
		return _grupos[t]
	var g := Grupo.new()
	_grupos[t] = g
	var de: ShaderMaterial = t._cerca.material_override if t._cerca.material_override else t._cerca.multimesh.mesh.surface_get_material(0)
	var programa := de.shader.resource_path.get_file()
	g.familia = FAMILIAS.get(String(t.name), MADERA if programa.begins_with("armas") else CARNE)
	var mide := clampf(t.alto / 1.05, 0.7, 1.6)
	if t.name == &"caravana":
		mide = 1.25
	var hechos := {}
	var modelos := [t._cerca, t._juego if t._juego else t._cerca, t._lejos]
	for n in 3:
		if not hechos.has(modelos[n]):
			hechos[modelos[n]] = _copia(modelos[n], g.familia, mide, t, "_entero")
		g.cuerpo[n] = hechos[modelos[n]]
	for n in 2:
		g.roto[n] = _copia(modelos[n + 1], g.familia, mide, t)
		g.gastado[n] = _copia(modelos[n + 1], g.familia, mide, t, "_gastado") if t.con_heridas else g.roto[n]
		g.harapos[n] = _copia(modelos[n + 1], g.familia, mide, t, "_gastado", true) if t.con_heridas else g.roto[n]
	g.sombra = _copia(t._sombra, g.familia, mide, t)
	g.sombra.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	if t._contacto:
		g.contacto = _copia(t._contacto, g.familia, mide, t)
	if g.familia == CARNE:
		g.huesos = _esqueleto(t, mide)
	return g


func _copia(n: MultiMeshInstance3D, familia: int, mide: float, t: Tropa, como := "_restos", sin_piel := false) -> MultiMeshInstance3D:
	var malla: Mesh = n.multimesh.mesh
	if n.material_override == null:          # las personas: un material por superficie, y es de la malla
		malla = _la_ropa(malla) if sin_piel else malla.duplicate()
		for s in malla.get_surface_count():
			malla.surface_set_material(s, _material(malla.surface_get_material(s), familia, mide, t, como))
	return _nuevo(malla, _material(n.material_override, familia, mide, t, como) if n.material_override else null)


# De una persona, sólo lo que lleva puesto. Si va desnuda, todo: no se dibuja nada igual
static func _la_ropa(de: Mesh) -> Mesh:
	var r := ArrayMesh.new()
	for s in de.get_surface_count():
		if (de.surface_get_material(s) as ShaderMaterial).shader.resource_path.get_file().begins_with("persona_ropa"):
			r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, de.surface_get_arrays(s), [], {}, de.surface_get_format(s))
			r.surface_set_material(r.get_surface_count() - 1, de.surface_get_material(s))
	if r.get_surface_count() == 0:
		return de.duplicate()
	r.custom_aabb = de.get_aabb()
	return r


func _nuevo(malla: Mesh, m: Material) -> MultiMeshInstance3D:
	var r := MultiMeshInstance3D.new()
	r.multimesh = Tropa._muchos(malla)
	r.material_override = m
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	r.visible = false
	r.set_meta("triangulos", range(malla.get_surface_count()).reduce(func(a: int, s: int) -> int: return a + (malla.surface_get_array_index_len(s) / 3 if malla is ArrayMesh else 0), 0))
	add_child(r)
	return r


func _material(de: ShaderMaterial, familia: int, mide: float, t: Tropa, como: String) -> ShaderMaterial:
	if _materiales.has([de, como]):
		return _materiales[[de, como]]
	var m: ShaderMaterial = de.duplicate()
	var nombre := CARPETA + de.shader.resource_path.get_file().get_basename().trim_suffix("_lejos").trim_suffix("_tropa")
	m.shader = load(nombre + (como if ResourceLoader.exists(nombre + como + ".gdshader") else "_restos") + ".gdshader")      # el pelo tiene agujeros desde siempre
	m.set_shader_parameter("familia", familia)
	m.set_shader_parameter("porte", mide)
	m.set_shader_parameter("duros", _cuales(t, DUROS))
	m.set_shader_parameter("telas", _cuales(t, TELAS))
	m.set_shader_parameter("cabezas", _cuales(t, CABEZAS))
	_materiales[[de, como]] = m
	return m


# Qué columnas de la textura de huesos son de ésos, un bit cada una
static func _cuales(t: Tropa, empiezan: Array) -> Vector2i:
	var r := Vector2i.ZERO
	var columnas: Dictionary = t._modelo.columnas
	for h: String in columnas:
		var c: int = columnas[h]
		if c < 64 and empiezan.any(func(e: String) -> bool: return h.begins_with(e)):
			var bit := 1 << (c % 32)
			if bit >= 1 << 31:               # el último, en un entero con signo
				bit -= 1 << 32
			r[c / 32] |= bit
	return r


## Cómo se llama el esqueleto que le toca: el de las personas es uno solo.
static func esqueleto_de(t: Tropa) -> String:
	if t.con_heridas:
		return "persona"
	if Unidades.NOMBRES.find_key(String(t.name)):
		return t.name
	return "soldado" if t.archivo == Gente.SOLDADO_NORMANDO else "gente"


func _esqueleto(t: Tropa, mide: float) -> Array:
	var nombre := esqueleto_de(t)
	if not _huesos.has(nombre):
		_huesos[nombre] = []
		var archivo := CARPETA + nombre + ".glb"
		if ResourceLoader.exists(archivo):
			var escena: Node = (load(archivo) as PackedScene).instantiate()
			var modelo: Dictionary = escena.get_meta("tropa")
			escena.free()
			if modelo.columnas != t._modelo.columnas:
				push_error(archivo, " no tiene los mismos huesos que ", t.name, ": arte/restos/construir.sh ", nombre)
				return []
			for cual in ["cerca", "lejos"]:
				var m := ShaderMaterial.new()
				m.shader = load(CARPETA + "esqueleto_restos.gdshader")
				m.set_shader_parameter("tex_huesos", t._movimientos.textura)
				m.set_shader_parameter("porte", mide)
				_huesos[nombre].append(_nuevo(modelo.mallas[cual], m))
	return _huesos[nombre]
