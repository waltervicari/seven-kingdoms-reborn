# La sangre de un golpe: la salpicadura, las gotas que quedan en el suelo y el charco del que cae. Las manchas del cuerpo las dibuja el sombreador de cada
# persona (arte/personas/sangre.gdshaderinc); de acá sale cuánta vida le falta a cada uno y qué tan nueva es la herida.
#
# Es sólo aspecto. Sangra quien en esta foto perdió vida **y** tiene quien se la sacó: uno que terminó su golpe contra él, o un tiro que le llegó. El hambre
# no saca vida en este juego; el fuego, un rayo, un temblor o un tornado sí, de a poco y a todos por igual, y no salpican. De ahí sale también para dónde empuja.
# Sangran la gente y los monstruos de carne (oscura); nunca los dioses, las armas ni los barcos. A los tres monstruos que no son de carne les saltan astillas de hueso,
# cascotes o fibras con un poco de polvo, y no dejan charco.
#
# Dos órdenes de dibujo: lo que vuela y lo que queda. Todo se mueve en la placa, con un reloj: acá sólo se trabaja cuando alguien recibe un golpe.
# Tropa.con_sangre se puede cambiar en cualquier momento. 7k-moderno. GPL-3.0-or-later.
class_name Sangre3D
extends Node3D

const SECOS := {25: Color(0.80, 0.74, 0.60), 30: Color(0.52, 0.50, 0.47), 36: Color(0.62, 0.45, 0.22)}      # UNIDAD_TIPO: deezboanz, de hueso; rokken, de piedra; karrotten, de fibras secas
const NO_PINCHAN := [50, 52]         # PROYECTIL_SPRITE: el fuego de los dioses dragón. La llama del lanzallamas es de clase F
const PEGA := 0.26                   # en qué parte de su paso cae el golpe de un monstruo: los 0,355 s del movimiento, con cinco cuadros. El de una persona, al empezar: pelea3d.gd
const LLEGA := 0.70                  # y el tiro, que vuela hasta el cuerpo (tiros3d.gd)
const VUELA := 0.95                  # segundos que dura la salpicadura, con las gotas ya en el suelo
const CAE := 0.42                    # y los que tarda en estar en el suelo el que muere, si no es de los que caen de cuatro maneras: Entidades3D.CAE_A_LOS
const SE_NOTA := 0.03                # con menos que esto no hay mancha: sangre.gdshaderinc
const CADA := 1.3                    # segundos entre dos manchas en el suelo del mismo herido
const SECA := 16.0                   # segundos hasta que la herida deja de brillar
const LEJOS := 14.0                  # casilleros por fuera de lo que se ve: más allá no se anota nada
const COLOR_DE := {72: Color(0.33, 0.046, 0.034), 77: Color(0.18, 0.055, 0.036)}      # de la gente, y de los monstruos

var mapa: Mapa3D
var pelea: Pelea3D                   # de los golpes de cerca de una persona sabe ella; de los demás, le avisa ésta
var salpicaron := 0                  # cuántas en total: para las pruebas
var charcos := 0
var ultimos: Array[int] = []         # a quiénes les pegaron en la última foto, y se vio

var _gotas := Estelas3D.nodo("res://sombreadores/sangre_gotas.gdshader", {}, _cuadraditos(40))
var _suelo := Estelas3D.nodo("res://sombreadores/sangre_suelo.gdshader", {}, _pano())
var reloj := 0.0                     # no anda en pausa
var _numero := 0
var _pegaron: Array[Entidades3D.Ser] = []
var _perdieron: Array[Entidades3D.Ser] = []
var _caen: Array[Entidades3D.Ser] = []
var _esperan: Array[Dictionary] = [] # {ser, va, fuerza, en, numero}: el golpe se vio en la foto, y cae un poco después
var _caidos: Array[Entidades3D.Ser] = []      # los que esperan su charco: hasta que se los dibuja no se sabe para dónde caen
var _tiros := {}                     # proyectiles que ya pegaron -> en qué foto se los vio por última vez
var _chispas := {}                   # efecto -> [foto, si pegó en una persona, o en alguien que sangró]
var _en_el_aire: Array[Dictionary] = []      # {hasta, t, c, propio}
var _manchas: Array[Dictionary] = []
var _cambio := [false, false]
var _repasa := 0.0                   # cuándo toca mirar cuáles del suelo ya se fueron
var _medio := Vector2.ZERO
var _radio := 1e9


func _ready() -> void:
	if "--sin-sangre" in OS.get_cmdline_user_args():      # para comparar capturas
		Tropa.con_sangre = false
	add_child(_suelo)
	add_child(_gotas)
	_suelo.material_override.render_priority = 0
	_suelo.material_override.set_shader_parameter("agua", Mapa3D.AGUA)
	_gotas.material_override.render_priority = 2


static func sangra(clase: int, tipo: int) -> bool:
	return clase == 72 or clase == 77 and tipo not in SECOS


static func _seco(s: Entidades3D.Ser) -> bool:
	return s.clase == 77 and s.tipo in SECOS


# ---------- lo que avisa Entidades3D.foto() mientras lee cada unidad, antes de ponerle lo nuevo

## Terminó su golpe: el juego lo cuenta en el último cuadro del ataque.
func pego(s: Entidades3D.Ser) -> void:
	_pegaron.append(s)


func cambio_la_vida(s: Entidades3D.Ser, vida: int, entera: int) -> void:
	if s.vida_vista >= 0 and vida < s.vida_vista:
		s.perdio = float(s.vida_vista - vida) / maxf(entera, 1.0)
		_perdieron.append(s)
	s.vida_vista = vida
	s.falta = clampf(1.0 - float(vida) / maxf(entera, 1.0), 0.0, 1.0) if s.clase == 72 else 0.0      # sólo las personas saben mostrarla
	if s.falta < SE_NOTA:
		s.falta = 0.0
		s.herida = 0.0


func cae(s: Entidades3D.Ser) -> void:
	_caen.append(s)


## Después de leer las unidades: quién le pegó a cada uno. salteada: pasó más de un paso desde la foto anterior, y no se sabe.
func foto(u: PackedInt32Array, proyectiles: PackedInt32Array, efectos: PackedInt32Array, salteada: bool) -> void:
	_numero += 1
	ultimos.clear()
	var llegan: Array[Array] = []        # [dónde pegó, desde dónde, a cuánto alcanza]
	for i in range(0, proyectiles.size(), Simulacion.PROYECTIL_CAMPOS):
		if proyectiles[i + Simulacion.PROYECTIL_ACCION] != Tiros3D.MUERE:
			continue
		var id := proyectiles[i + Simulacion.PROYECTIL_ID]
		if not _tiros.has(id) and char(proyectiles[i + Simulacion.PROYECTIL_CLASE]) != "F" and proyectiles[i + Simulacion.PROYECTIL_SPRITE] not in NO_PINCHAN:
			var blanco := Vector2(Entidades3D.mundo(proyectiles[i + Simulacion.PROYECTIL_BLANCO_X]), Entidades3D.mundo(proyectiles[i + Simulacion.PROYECTIL_BLANCO_Y]))
			llegan.append([blanco, Vector2(Entidades3D.mundo(proyectiles[i + Simulacion.PROYECTIL_ORIGEN_X]), Entidades3D.mundo(proyectiles[i + Simulacion.PROYECTIL_ORIGEN_Y])),
					2.4 if Tiros3D.COSAS.get(proyectiles[i + Simulacion.PROYECTIL_SPRITE], "") in ["bala", "piedra"] else 1.45, proyectiles[i + Simulacion.PROYECTIL_REINO]])
		_tiros[id] = _numero
	if not salteada:
		for s in _perdieron:
			if sangra(s.clase, s.tipo) or _seco(s):
				_a_quien_le_pegaron(s, llegan, u)
	if Tropa.con_sangre and not salteada:
		for s in _caen:
			if s.sangro:                     # el que murió quemado, o de un rayo, no deja charco
				_caidos.append(s)
	for i in range(0, efectos.size(), Simulacion.EFECTO_CAMPOS):
		var id := efectos[i + Simulacion.EFECTO_ID]
		if efectos[i + Simulacion.EFECTO_SPRITE] not in Tiros3D.CHISPAZO:
			continue
		if not _chispas.has(id):
			var p := Vector2(Entidades3D.mundo(efectos[i + Simulacion.EFECTO_X]), Entidades3D.mundo(efectos[i + Simulacion.EFECTO_Y]))
			_chispas[id] = [_numero, _hay_alguien(u, p)]
		_chispas[id][0] = _numero
	for de: Dictionary in [_tiros, _chispas]:
		if de.size() > 32:
			for id: int in de.keys():
				if (de[id] if de == _tiros else de[id][0]) < _numero:
					de.erase(id)
	_perdieron.clear()
	_pegaron.clear()
	_caen.clear()


## Lo licenció un jugador: cae con la herida, la salpicadura y el charco del que matan de un golpe.
func licenciado(s: Entidades3D.Ser) -> void:
	s.vida_vista = 0
	s.falta = 1.0 if s.clase == 72 else 0.0
	if not Tropa.con_sangre or not (sangra(s.clase, s.tipo) or _seco(s)):
		return
	s.perdio = 1.0
	if not _seco(s):
		s.sangro = true
		s.herido_en = reloj
		_caidos.append(s)
	_esperan.append({"ser": s, "va": -Vector2(sin(s.rumbo_ahora), cos(s.rumbo_ahora)), "fuerza": 1.0, "en": 0.0, "numero": _numero})


# Una persona en ese casillero, haya perdido un punto entero de vida o menos; o un monstruo que sangró
func _hay_alguien(u: PackedInt32Array, p: Vector2) -> bool:
	for g in _esperan:
		if g.numero == _numero and g.ser.ahora.distance_to(p) < 1.0:
			return true
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[i + Simulacion.UNIDAD_CLASE] == 72 and absf(Entidades3D.mundo(u[i + Simulacion.UNIDAD_X]) - p.x) < 0.7 and absf(Entidades3D.mundo(u[i + Simulacion.UNIDAD_Y]) - p.y) < 0.7:
			return true
	return false


## Si esas chispas pegaron en alguien que sangra: no se dibujan.
func tapa(efecto: int) -> bool:
	return Tropa.con_sangre and _chispas.has(efecto) and _chispas[efecto][1]


func _a_quien_le_pegaron(s: Entidades3D.Ser, llegan: Array[Array], u: PackedInt32Array) -> void:
	var reino := u[s.fila + Simulacion.UNIDAD_REINO]
	var mejor := 0.0
	var va := Vector2.ZERO
	var en := PEGA
	var de_cerca := Pelea3D.le_pegaron(s)
	if de_cerca:
		mejor = 1.0
		va = de_cerca
		en = 0.0
	for q in _pegaron:
		if de_cerca or q == s or q.numero != s.numero or u[q.fila + Simulacion.UNIDAD_REINO] == reino and reino:
			continue
		var d := s.ahora - q.ahora
		var lejos := maxf(absf(d.x), absf(d.y))
		var mira := Vector2(sin(q.rumbo_ahora), cos(q.rumbo_ahora))
		var cuanto := mira.dot(d.normalized()) + 0.2 / maxf(lejos, 0.5)
		if lejos < (1.45 if q.clase == 72 else 3.1) and cuanto > maxf(mejor, 0.75):
			mejor = cuanto
			va = d.normalized().lerp(mira, 0.3).normalized()
			en = 0.0 if q.lucha else PEGA
	if not mejor:
		for t in llegan:
			var lejos: float = maxf(absf(s.ahora.x - t[0].x), absf(s.ahora.y - t[0].y))
			if lejos < t[2] and t[3] != reino and 3.0 - lejos > mejor:
				mejor = 3.0 - lejos
				va = (t[0] - t[1]).normalized()
				en = LLEGA
	if not mejor:
		return
	if va == Vector2.ZERO:
		va = Vector2.DOWN
	if pelea and not de_cerca:
		pelea.le_dieron(s, va, en)
	if not Tropa.con_sangre:                 # se mueve igual
		return
	if not _seco(s):
		s.sangro = true
		s.herido_en = reloj
		ultimos.append(s.id)
	_esperan.append({"ser": s, "va": va, "fuerza": clampf(0.45 + s.perdio * 5.0 + (0.35 if s.vida_vista == 0 else 0.0), 0.45, 1.25), "en": en, "numero": _numero})


# ---------- un cuadro de pantalla

## delta = 0 en pausa. alfa: por dónde va entre la foto anterior y la última.
func dibujar(alfa: float, delta: float, medio: Vector2, radio: float) -> void:
	if not Tropa.con_sangre:
		if visible:
			_olvidar()
			visible = false
		return
	visible = true
	reloj += delta
	_medio = medio
	_radio = radio
	if _esperan:
		var siguen: Array[Dictionary] = []
		for g in _esperan:
			if g.numero == _numero and alfa < g.en:
				siguen.append(g)
			else:
				_salpicar(g)
		_esperan = siguen
	for s in _caidos:
		_charco(s)
	_caidos.clear()
	if _en_el_aire and _en_el_aire[0].hasta < reloj:
		_en_el_aire = _en_el_aire.filter(func(q: Dictionary) -> bool: return q.hasta >= reloj)
		_cambio[0] = true
	if reloj > _repasa:                      # una que ya se fue no se ve: sacarla no corre apuro
		_repasa = reloj + 1.0
		var habia := _manchas.size()
		_manchas = _manchas.filter(func(q: Dictionary) -> bool: return q.hasta >= reloj)
		_cambio[1] = _cambio[1] or habia != _manchas.size()
		for q in _manchas:                   # le construyeron encima: se va enseguida, y no queda sobre el piso de la obra
			var fila: PackedFloat32Array = q.fila
			if fila[19] == 0.0 and Restos3D.tapado(Vector2(fila[3], fila[11])):
				fila[19] = reloj
				q.fila = fila
				q.hasta = minf(q.hasta, reloj + 2.0)
				_cambio[1] = true
	_subir(0, _gotas, _en_el_aire)
	_subir(1, _suelo, _manchas)


func _olvidar() -> void:
	_esperan.clear()
	_caidos.clear()
	_en_el_aire.clear()
	_manchas.clear()
	_cambio = [true, true]
	_subir(0, _gotas, _en_el_aire)
	_subir(1, _suelo, _manchas)


# Sólo cuando hay una más o una menos: cómo se mueve cada una lo sabe el sombreador
func _subir(cual: int, n: MultiMeshInstance3D, lista: Array[Dictionary]) -> void:
	if lista:
		n.material_override.set_shader_parameter("ahora", reloj)
	if not _cambio[cual]:
		return
	_cambio[cual] = false
	n.visible = lista.size() > 0
	if not lista:
		return
	var datos := PackedFloat32Array()
	for q in lista:
		datos.append_array(q.fila)
	if n.multimesh.instance_count < lista.size():
		n.multimesh.instance_count = maxi(lista.size() * 2, 16)
	datos.resize(n.multimesh.instance_count * Estelas3D.POR_UNO)
	n.multimesh.buffer = datos
	n.multimesh.visible_instance_count = lista.size()


# Lo de cada una, como lo pide la placa: dónde, el color y lo propio
static func _fila(t: Transform3D, c: Color, propio: Color) -> PackedFloat32Array:
	var b := t.basis
	var o := t.origin
	return PackedFloat32Array([b.x.x, b.y.x, b.z.x, o.x, b.x.y, b.y.y, b.z.y, o.y, b.x.z, b.y.z, b.z.z, o.z, c.r, c.g, c.b, c.a, propio.r, propio.g, propio.b, propio.a])


func _se_anota(p: Vector2) -> bool:
	return p.distance_to(_medio) < _radio + LEJOS


func _salpicar(g: Dictionary) -> void:
	var s: Entidades3D.Ser = g.ser
	s.al_dia()
	var p := s.visto_en
	if not _se_anota(p):
		return
	salpicaron += 1
	var azar := fposmod(s.azar * 13.0 + g.numero * 0.61803, 1.0)
	var grande := 1.0 if s.clase == 72 or s.tropa == null else clampf(s.tropa.alto / 0.95, 0.8, 1.7)
	var piso := maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA)
	var va := Vector3(g.va.x, 0, g.va.y)
	var alto := ((0.36 if g.en == LLEGA else 0.50) + 0.20 * azar) * grande      # una flecha entra más abajo
	var seco := _seco(s)
	var color: Color = SECOS[s.tipo] if seco else COLOR_DE[s.clase]
	if _en_el_aire.size() >= Nivel3D.de("sangre_vuela"):
		_en_el_aire.pop_front()
	# la base: para dónde empuja, cuánto es, y el lugar. En alfa, a qué altura está del suelo
	_en_el_aire.append({"hasta": reloj + VUELA, "fila": _fila(Transform3D(Basis(va.cross(Vector3.UP), Vector3.UP, va).scaled(Vector3.ONE * g.fuerza * sqrt(grande)), Vector3(p.x, piso + alto, p.y) + va * 0.05 * grande),
			Color(color.r, color.g, color.b, alto), Color(reloj, azar, grande, Nivel3D.de("sangre_gotas") * (-1.0 if seco else 1.0)))})
	_cambio[0] = true
	if reloj - s.goteo < CADA:              # rodeado, a uno le pegan varias veces por segundo: el piso no es un matadero
		return
	s.goteo = reloj
	var q: Vector2 = p + g.va * (0.22 + 0.22 * g.fuerza) * grande
	_manchar(q, g.va, (0.50 + 0.38 * g.fuerza) * grande, color, azar, 15.0 + 7.0 * azar, -1.0 if seco else 0.0, 0.30)


# Bajo el pecho y la cadera del que cae, donde termina el movimiento
func _charco(s: Entidades3D.Ser) -> void:
	if not _se_anota(s.ahora):
		return
	var p := s.ahora
	var va := Vector2(sin(s.rumbo_ahora), cos(s.rumbo_ahora))
	var tarda := CAE
	var cae := s.lucha.cae if s.lucha and s.lucha.cae else "morir"      # no s.clip: el que cae afuera de lo que se ve todavía no se dibujó, y sus restos sí se van a ver
	if s.tropa and s.clase == 72 and s.tropa.clips.has("morir"):
		var donde := Transform3D(Basis(Vector3.UP, s.rumbo_ahora), Vector3(p.x, 0, p.y))
		var a := donde * s.tropa.punto(s.tropa.reposo("cadera"), "cadera", cae, 99.0)
		var b := donde * s.tropa.punto(s.tropa.reposo("cabeza"), "cabeza", cae, 99.0)
		p = Vector2(a.x, a.z).lerp(Vector2(b.x, b.z), 0.42)
		va = Vector2(b.x - a.x, b.z - a.z).normalized()
		if s.tropa.clips.has("morir_2"):
			tarda = Entidades3D.CAE_A_LOS
	elif PeleaMonstruos.sabe(s):      # está donde se lo dibujó, que no es el medio de su casillero, y cada uno cae a su tiempo
		var donde := s.donde if s.clip == cae else Transform3D(Basis(Vector3.UP, s.rumbo_ahora), Vector3(p.x, 0, p.y))
		var a := donde * PeleaMonstruos.tronco(s.tropa, "cadera", 0.50, cae, 99.0)
		var b := donde * PeleaMonstruos.tronco(s.tropa, "pecho", 0.75, cae, 99.0)
		p = Vector2(b.x, b.z).lerp(Vector2(a.x, a.z), 0.35)
		if Vector2(b.x - a.x, b.z - a.z).length() > 0.05:
			va = Vector2(b.x - a.x, b.z - a.z).normalized()
		tarda = PeleaMonstruos.llega_al_suelo(s.tropa, cae)
	charcos += 1
	var grande := 1.0 if s.clase == 72 or s.tropa == null else clampf(s.tropa.largo / 0.5, 0.9, 1.8)
	_manchar(p, va, (0.86 + 0.30 * s.azar) * grande, COLOR_DE[s.clase], s.azar, Nivel3D.de("restos_duran") * (0.58 + 0.08 * s.azar), 1.0, tarda)


# clase: 0, gotas para el lado de "va"; -1, lo mismo pero astillas; 1, un charco que crece. tarda: segundos hasta que toca el suelo
func _manchar(p: Vector2, va: Vector2, lado: float, color: Color, azar: float, dura: float, clase: float, tarda: float) -> void:
	if mapa.altura(p.x, p.y) < Mapa3D.AGUA + 0.02:
		return
	while _manchas.size() >= Nivel3D.de("sangre_suelo"):      # las gotas más viejas antes que un charco, que tiene un cuerpo arriba
		var fuera := 0
		while fuera < _manchas.size() and _manchas[fuera].fila[15] > 0.5:
			fuera += 1
		_manchas.remove_at(fuera if fuera < _manchas.size() else 0)
	var z := Vector3(va.x, 0, va.y)
	_manchas.append({"hasta": reloj + tarda + dura, "fila": _fila(Transform3D(Basis(Vector3.UP.cross(z), Vector3.UP, z).scaled(Vector3.ONE * lado), Vector3(p.x, 0, p.y)),
			Color(color.r, color.g, color.b, clase), Color(reloj + tarda, azar, dura, 0))})
	_cambio[1] = true


# ---------- las mallas

# Tantos cuadraditos en uno: en UV2.x, cuál es
static func _cuadraditos(cuantos: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in cuantos:
		for q: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(q)
			st.set_uv2(Vector2(k, 0))
			st.add_vertex(Vector3(q.x - 0.5, q.y - 0.5, 0))
	return st.commit()


static func _pano() -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2.ONE
	p.subdivide_width = 5
	p.subdivide_depth = 5
	return p
