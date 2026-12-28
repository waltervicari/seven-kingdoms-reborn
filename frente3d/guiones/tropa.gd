# Dibuja cientos de copias animadas del mismo modelo con una orden de dibujo por nivel de detalle: gente, y cualquier cosa con huesos.
# Los movimientos van en una textura (una fila por cuadro) y los aplica la tarjeta gráfica: la CPU sólo dice dónde está cada uno, qué hace
# y en qué momento va.
#
#   var t := Tropa.new()
#   add_child(t)
#   t.preparar("res://arte/normandos/soldado.glb", 400)
#   t.en_terreno(true) # si el suelo es el de mapa_alturas; si no, se supone plano
#   t.poner(i, Transform3D(...), "caminar", segundos, color_reino, tono)
#   t.subir()          # una vez por cuadro
#
# "tono" (0 a 1) es la seña de cada individuo: de ahí salen yelmo, barba, piel, teñido de la túnica y golpes del
# escudo (soldado.gdshaderinc). El mismo tono da siempre el mismo soldado.
#
# Las personas realistas (arte/personas) traen tres niveles (_cerca, _juego y _lejos) con la piel, la ropa y el pelo en superficies aparte, y al lado un
# ETNIA.json en vez de un .tres: qué textura va con cada una. Cuál de los tres se dibuja: repartir().
#
# Un .glb puede traer varios aspectos (mallas "minero_cerca", "minero_lejos"...) y usar los movimientos de otro: ver gente.gd.
# Las armas, los barcos y los monstruos (unidades.gd) se hacen con arte/unidades. Qué tiene que tener cualquier otro .glb: arte/gente/LEEME.md,
# «Otra cosa que no sea gente».
#
# 7k-moderno. GPL-3.0-or-later.
class_name Tropa
extends Node3D

const FPS := HornearTropa.FPS
const POR_UNO := 20        # 12 de posición, 4 de color, 4 propios
const POR_CICLO := 0.75    # casilleros que avanza una persona en un ciclo de "caminar"
## Cómo caminan sus tres caras, el joven, el adulto y el mayor, y cuánto avanzan por ciclo: arte/personas/movimientos.py, JOVEN y MAYOR
const DE_EDAD := [["caminar_joven", 0.80], ["caminar", 0.75], ["caminar_mayor", 0.67]]
const VUELTA := 16384       # más filas de movimientos que éstas no entran en empacar()
const FILAS := 8192         # lo más alta que puede ser una textura en cualquier placa: _en_columnas()
# Qué hace un modelo que no trae un movimiento: con quieto, caminar, morir y, si pelea, atacar_1, alcanza
const SUPLENTES := {"guardia": "quieto", "quieto_2": "quieto", "quieto_3": "quieto", "guardia_2": "guardia", "avanzar": "caminar", "atacar_1": "quieto", "atacar_2": "atacar_1", "ballesta": "atacar_2",
		"cubrirse": "guardia", "golpeado": "guardia", "caminar_joven": "caminar", "caminar_mayor": "caminar"}

## Si se ve la sangre. Lo prende y lo apaga el jugador en Opciones; se puede cambiar en cualquier momento.
static var con_sangre := true

var clips := {}            # nombre -> [primera fila, segundos, se repite]
var paso := POR_CICLO      # casilleros por ciclo de "caminar": lo que diga "metadata/paso" en el .tres del modelo
var alto := 0.0            # lo más alto del modelo en su pose de modelado
var largo := 0.0           # la mitad de su lado más largo, visto de arriba
var con_heridas := false   # si su sombreador sabe mostrarlas: las personas realistas (arte/personas/sangre.gdshaderinc)
var apoyo := Vector2.ONE   # a qué distancia del medio apoya, de costado y de largo: para inclinarse en una cuesta
var cuantos := 0
var archivo := ""          # su .glb
var _modelo := {}
var _movimientos := {}
var _forma: TriangleMesh   # para saber si el mouse lo toca
var caminan: Array[String] = ["caminar"]      # de cada una de sus personas, cuál es su manera de caminar, y cuánto avanza por ciclo
var pasos: Array[float] = [POR_CICLO]
var _tallas: Array[float] = [1.0]      # lo que mide de más o de menos cada una de sus personas: talla_de()
var _datos := PackedFloat32Array()
var _cerca: MultiMeshInstance3D
var _juego: MultiMeshInstance3D          # falta en los modelos de dos niveles
var _lejos: MultiMeshInstance3D
var _sombra: MultiMeshInstance3D
var _contacto: MultiMeshInstance3D       # falta si el modelo no tiene pies
var _siluetas: Array[MultiMeshInstance3D] = []      # lo que le tapan un edificio, un árbol o un risco: silueta.gdshaderinc. El cuerpo y su contorno
var _reposo := -1.0                      # la fila de "reposo", si es gente
var _simple := false
var _nivel := 0                          # 0 cerca, 1 a la cámara de juego, 2 lejos
var _toca := 0                           # el que le va tocando, adentro de repartir()
var _suyo := 0                           # y el que le tocaría si estuviera solo
var _otra := false
var _espera := 0                         # hace cuántos cuadros le toca uno mejor
var _triangulos: Array[int] = [0, 0, 0]  # los de cada nivel


## aspecto: cuál, si el .glb trae varios. comun: lo que comparten las tropas de un mismo .glb; el que las crea les pasa siempre el mismo
## diccionario, que la primera llena. Si trae "movimientos" (lo de HornearTropa.movimientos), el .glb no necesita tener los suyos.
func preparar(ruta: String, capacidad: int, aspecto := "", comun := {}) -> void:
	archivo = ruta
	if not comun.has("modelo"):
		_abrir(ruta, comun)
	var m: Dictionary = comun.modelo
	_movimientos = comun.movimientos
	assert(comun.movimientos.huesos.get_height() < VUELTA)
	_modelo = m
	var de := aspecto + "_" if aspecto else ""
	var lejos := de + "lejos" if m.mallas.has(de + "lejos") else de + "cerca"
	paso = comun.paso
	pasos = [paso]
	clips = clips_de(comun.movimientos.clips, comun.maneras.get(aspecto, []))
	var caja: AABB = m.mallas[de + "cerca"].get_aabb()
	if m.mallas.has(de + "juego") and not comun.has("ficha"):
		caja = caja.merge(m.mallas[lejos].get_aabb())      # la nube de Thor está sólo en la de lejos
	alto = caja.end.y
	largo = maxf(caja.size.x, caja.size.z) / 2.0
	apoyo = Vector2(caja.size.x, caja.size.z) * 0.33
	_datos.resize(capacidad * POR_UNO)
	con_heridas = comun.has("ficha")
	if comun.has("ficha"):
		_tallas.assign(_personas(comun, aspecto).map(func(q: Dictionary) -> float: return q.talla))
		if _tallas.size() == DE_EDAD.size() and comun.movimientos.clips.has(DE_EDAD[0][0]):
			caminan.assign(DE_EDAD.map(func(q: Array) -> String: return q[0]))
			pasos.assign(DE_EDAD.map(func(q: Array) -> float: return q[1]))
		_cerca = _persona(m.mallas[de + "cerca"], comun, aspecto, "", capacidad)
		_juego = _persona(m.mallas[de + "juego"], comun, aspecto, "_lejos", capacidad)
		_lejos = _persona(m.mallas[lejos], comun, aspecto, "_lejos", capacidad, true)
	else:
		_cerca = _multimalla(m.mallas[de + "cerca"], comun.cerca, capacidad)
		if m.mallas.has(de + "juego"):       # los dioses y los monstruos ricos también traen tres
			_juego = _multimalla(m.mallas[de + "juego"], comun.lejos, capacidad)
		_lejos = _multimalla(m.mallas[lejos], comun.lejos, capacidad)
	for n in 3:
		_triangulos[n] = _cuenta([_cerca, _juego if _juego else _cerca, _lejos][n].multimesh.mesh)
	# la sombra siempre la hace el modelo liviano: a esa escala no se distingue y cuesta la cuarta parte
	var de_la_sombra: ShaderMaterial = comun.sombra
	if comun.has("ficha"):                   # cada aspecto tiene su cuerpo, y la sombra también es de la cara que toca
		de_la_sombra = comun.sombra.duplicate()
		_decir_caras(de_la_sombra, comun, aspecto)
		_reposo = _fila_reposo(comun)
	_sombra = _multimalla(m.sombras[lejos], de_la_sombra, capacidad)
	_sombra.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var tapados := _muchos(_sombra.multimesh.mesh)      # con la malla de la sombra, y sólo los que puedan tener algo delante
	_siluetas = siluetas(self, tapados, "silueta_persona" if comun.has("ficha") else "silueta")
	for n in _siluetas:
		var suya: ShaderMaterial = n.material_override
		suya.set_shader_parameter("tex_huesos", comun.movimientos.textura)
		if clips.has("morir"):
			suya.set_shader_parameter("muere", _filas_de_morir(comun.movimientos.clips))
		if comun.has("ficha"):
			_decir_caras(suya, comun, aspecto)
	if comun.has("contacto"):
		_contacto = _multimalla(comun.placa, comun.contacto, capacidad)
	nivel(true)


# De qué fila a cuál están todas las caídas ("morir", "morir_2", "morir__suelto"...). Van juntas: los movimientos se guardan por orden alfabético
static func _filas_de_morir(todos: Dictionary) -> Vector2:
	var r := Vector2(1e9, -9.0)
	for n: String in todos:
		if n.begins_with("morir"):
			r = Vector2(minf(r.x, todos[n][0] - 0.5), maxf(r.y, todos[n][0] + todos[n][1] * FPS + 0.5))
	return r


## Los movimientos de la gente son más filas que las que acepta una placa floja: ahí van en dos columnas. La segunda empieza repitiendo la última fila de la
## primera, así entre una fila y la que sigue siempre se puede mezclar. Lo lee en_columna(), en huesos.gdshaderinc. La imagen, para los guiones, sigue entera.
static func _en_columnas(i: Image) -> Image:
	var n := i.get_height()
	if n <= FILAS:
		return i
	var alto_ := (n + 2) / 2
	assert(alto_ <= FILAS)
	var r := Image.create_empty(i.get_width() * 2, alto_, false, i.get_format())
	r.blit_rect(i, Rect2i(0, 0, i.get_width(), alto_), Vector2i.ZERO)
	r.blit_rect(i, Rect2i(0, alto_ - 1, i.get_width(), n - alto_ + 1), Vector2i(i.get_width(), 0))
	return r


func _abrir(ruta: String, comun: Dictionary) -> void:
	var escena: Node = (load(ruta) as PackedScene).instantiate()
	# lo normal es que ya venga preparado del importador (importar_tropa.gd)
	comun.modelo = escena.get_meta("tropa") if escena.has_meta("tropa") else HornearTropa.modelo(escena)
	escena.free()
	if not comun.has("movimientos"):
		comun.movimientos = {"clips": comun.modelo.clips, "huesos": comun.modelo.huesos}
	if not comun.movimientos.has("textura"):
		comun.movimientos.textura = ImageTexture.create_from_image(_en_columnas(comun.movimientos.huesos))
	var huesos: Texture2D = comun.movimientos.textura
	if ResourceLoader.exists(ruta.get_basename() + ".json"):
		comun.ficha = (load(ruta.get_basename() + ".json") as JSON).data
		comun.ruta = ruta.get_basename()
		comun.materiales = {}
		comun.maneras = {}
		comun.paso = POR_CICLO
		for a: String in comun.ficha.aspectos:
			comun.maneras[a] = comun.ficha.aspectos[a].maneras
	else:
		var base: ShaderMaterial = load(ruta.get_basename() + ".tres")
		comun.cerca = _material(base, "", huesos)
		comun.lejos = _material(base, "_lejos", huesos)
		comun.maneras = comun.cerca.get_meta("maneras", {})
		comun.paso = comun.cerca.get_meta("paso", POR_CICLO)
	comun.sombra = ShaderMaterial.new()
	comun.sombra.shader = load("res://arte/personas/persona_sombra.gdshader" if comun.has("ficha") else comun.cerca.get_meta("sombra", "res://arte/normandos/soldado_sombra.gdshader"))
	comun.sombra.set_shader_parameter("tex_huesos", huesos)
	if comun.modelo.reposo.has_all(["pie_d", "pie_i", "punta_d", "punta_i", "cadera", "cabeza"]):
		comun.contacto = _material_contacto(comun.modelo, huesos)
		comun.contacto.set_shader_parameter("reposo", _fila_reposo(comun))
		comun.placa = _placa()


## De todos los movimientos, los de una persona, con su nombre de siempre: para cada uno, el de la primera de sus maneras que lo tenga
## ("caminar__asta"), o el común. Al que no tira, "ballesta" le da un golpe más.
static func clips_de(todos: Dictionary, maneras: Array) -> Dictionary:
	var r := {}
	for n: String in todos:
		if n.contains("__"):
			continue
		r[n] = todos[n]
		for m: String in maneras:
			if todos.has(n + "__" + m):
				r[n] = todos[n + "__" + m]
				break
	if maneras and r.has("ballesta") and not maneras.any(func(m: String) -> bool: return m == "ballesta" or todos.has("ballesta__" + m)):
		r.ballesta = r.atacar_2
	for n: String in SUPLENTES:
		if not r.has(n) and r.has(SUPLENTES[n]):
			r[n] = r[SUPLENTES[n]]
	return r


## A qué distancia lo toca un rayo del mundo, si está puesto así, o INF. Contra el modelo de lejos, en su pose de modelado.
func toca(donde: Transform3D, desde: Vector3, rayo: Vector3) -> float:
	if _forma == null:
		_forma = _lejos.multimesh.mesh.generate_triangle_mesh()
	var v := donde.affine_inverse()
	var r := _forma.intersect_ray(v * desde, (v.basis * rayo).normalized())
	return (donde * (r.position as Vector3)).distance_to(desde) if r else INF


# De cerca o de lejos, y nada más: para las escenas de revisión. En la partida lo dice repartir().
func nivel(cerca: bool) -> void:
	_nivel = 0 if cerca else 2


## Uno en particular, para mirarlo: "cerca", "juego" o "lejos".
func fijar(cual: String) -> void:
	_nivel = ["cerca", "juego", "lejos"].find(cual) if _juego or cual != "juego" else 2


## Con qué nivel se dibuja cada uno, si un casillero mide esos píxeles en la pantalla. Una sola regla para todo lo que se mueve, con sus números en
## Nivel3D.VALORES: el que toca por lo que se ve, y si entre todos se pasan de "tropa_triangulos", uno menos, empezando por los que son más. Así, en una
## batalla se aliviana el montón, y el rey y los pocos que hay de otra cosa siguen con lo suyo. Cuenta los del cuadro anterior ("cuantos").
## caidos: de cada tropa, los triángulos de los suyos que cayeron, con cada nivel (Restos3D.triangulos). Entran en la misma cuenta y bajan con ella: si se sumara
## lo que se está dibujando, al bajar uno sobraría lugar, subiría, faltaría, y así varias veces por segundo.
static func repartir(cuales: Array[Tropa], pixeles: float, caidos := {}) -> void:
	var desde: Array[float] = [Nivel3D.de("tropa_cerca"), Nivel3D.de("tropa_juego")]
	var tope: int = Nivel3D.de("tropa_triangulos")
	var hay: Array[Tropa] = []
	var suma := 0
	for t in cuales:
		t._toca = 0 if pixeles >= desde[0] else 1 if t._juego and pixeles >= desde[1] else 2
		t._otra = t._toca != t._suyo         # se acercó la cámara, o cambió la calidad
		t._suyo = t._toca
		if t.cuantos or caidos.has(t):
			hay.append(t)
			suma += t._entre_todos(t._toca, caidos)
	if suma > (tope if _apretada else tope * 5 / 4):        # que no vaya y venga
		var ya := _apretada
		_apretada = true
		hay.sort_custom(func(a: Tropa, b: Tropa) -> bool: return a._entre_todos(0, caidos) > b._entre_todos(0, caidos))
		while suma > tope:
			var antes := suma
			for t in hay:
				if suma > tope and t._toca < 2:
					suma -= t._entre_todos(t._toca, caidos)
					t._toca += 1 if t._juego else 2
					suma += t._entre_todos(t._toca, caidos)
			if suma == antes:                # ya van todos con el de lejos
				break
		for t in hay:                        # y ninguno sube hasta que le toque un buen rato: con la cuenta justa, el último iba y venía en cada cuadro
			t._espera = t._espera + 1 if ya and not t._otra and t._toca < t._nivel else 0
			if t._espera and t._espera < SUBE_A_LOS:
				t._toca = t._nivel
	else:
		_apretada = false
	for t in cuales:
		t._nivel = t._toca


const SUBE_A_LOS := 30       # cuadros
static var _apretada := false


func _entre_todos(nivel: int, caidos: Dictionary) -> int:
	return cuantos * _triangulos[nivel] + (caidos[self][nivel] if caidos.has(self) else 0)


# El suelo es el del mundo (mapa_alturas): la mancha de contacto se apoya en su relieve.
func en_terreno(si: bool) -> void:
	if _contacto:
		(_contacto.material_override as ShaderMaterial).set_shader_parameter("en_terreno", si)


# Fila de la textura para un momento de un clip. Sirve para interpolar entre cuadros de la simulación.
func fila(clip: String, segundos: float) -> float:
	var c: Array = clips[clip]
	var t := fposmod(segundos, c[1]) if c[2] else clampf(segundos, 0.0, c[1])
	return c[0] + t * FPS


## A dónde va a parar, en los ejes del modelo, un punto que en la pose de modelado está ahí y se mueve con ese hueso: la boca, la punta de un arma.
func punto(p: Vector3, hueso: String, clip: String, segundos: float) -> Vector3:
	var img: Image = _movimientos.huesos
	var k: int = _modelo.columnas[hueso] * 3
	var y := clampi(int(fila(clip, segundos) + 0.5), 0, img.get_height() - 1)
	var r := Vector3.ZERO
	for e in 3:
		var c := img.get_pixel(k + e, y)
		r[e] = c.r * p.x + c.g * p.y + c.b * p.z + c.a
	return r


## Dónde está un hueso en la pose de modelado.
func reposo(hueso: String) -> Vector3:
	return _modelo.reposo.get(hueso, Vector3.ZERO)


## Si hay más que la capacidad pedida, se agranda sola. herida: cuánta vida le falta, de 0 a 1, para la sangre. sacude: cuánto lo mueve el golpe que acaba
## de recibir, de 0 a 1. fresca: qué tan nueva es la herida, de 0 a 1; sin decirla, "herida" va entera, que es como la leen los dioses para deshacerse.
## antes, antes_segundos y mezcla: la pose que se va y cuánto queda. A la gente la mueve Gestos, que hace más que eso.
func poner(i: int, lugar: Transform3D, clip: String, segundos: float, reino: Color, tono: float,
		antes := "", antes_segundos := 0.0, mezcla := 0.0, herida := 0.0, sacude := 0.0, fresca := -1.0) -> void:
	var k := i * POR_UNO
	if k >= _datos.size():
		_datos.resize(maxi(_datos.size() * 2, k + POR_UNO))
	var b := lugar.basis
	var o := lugar.origin
	_datos[k] = b.x.x; _datos[k + 1] = b.y.x; _datos[k + 2] = b.z.x; _datos[k + 3] = o.x
	_datos[k + 4] = b.x.y; _datos[k + 5] = b.y.y; _datos[k + 6] = b.z.y; _datos[k + 7] = o.y
	_datos[k + 8] = b.x.z; _datos[k + 9] = b.y.z; _datos[k + 10] = b.z.z; _datos[k + 11] = o.z
	var c := reino.srgb_to_linear()
	_datos[k + 12] = c.r; _datos[k + 13] = c.g; _datos[k + 14] = c.b; _datos[k + 15] = tono
	_datos[k + 16] = fila(clip, segundos)
	_datos[k + 17] = empacar(fila(antes, antes_segundos), mezcla) if antes != "" else 0.0
	_datos[k + 18] = 0.0
	_datos[k + 19] = golpe_y_herida(herida, sacude, fresca) if herida or sacude else 0.0      # casi siempre no hay nada, y eso no cuesta
	cuantos = maxi(cuantos, i + 1)


## Una pose que se está yendo, en un número: su fila y cuánto queda de ella, de 0 a 1. Lo separa huesos.gdshaderinc. Gestos.poner hace la misma cuenta.
static func empacar(fila_: float, queda: float) -> float:
	return floorf(fila_ * 8.0 + 0.5) * 128.0 + floorf(clampf(queda, 0.0, 1.0) * 127.0 + 0.5)


## La sacudida, la herida y qué tan nueva es, en un número: personas.gdshaderinc lo separa.
static func golpe_y_herida(herida: float, sacude: float, fresca := -1.0) -> float:
	return floorf(clampf(sacude, 0.0, 1.0) * 63.0) + (clampf(herida, 0.0, 1.0) * 0.99 if fresca < 0.0
			else (floorf(clampf(herida, 0.0, 1.0) * 63.0) + clampf(fresca, 0.0, 1.0) * 0.98) / 64.0)


## Lo mismo que poner(), con todo ya resuelto: para Gestos, que lo llama por cada persona en cada cuadro. co y se: el coseno y el seno del rumbo, por la talla;
## arriba: su eje. x, y, z, w: INSTANCE_CUSTOM (huesos.gdshaderinc).
func poner_filas(co: float, se: float, arriba: Vector3, o: Vector3, color: Color, tono: float, x: float, y: float, z: float, w: float) -> void:
	var k := cuantos * POR_UNO
	if k >= _datos.size():
		_datos.resize(maxi(_datos.size() * 2, k + POR_UNO))
	_datos[k] = co; _datos[k + 1] = arriba.x; _datos[k + 2] = se; _datos[k + 3] = o.x
	_datos[k + 4] = 0.0; _datos[k + 5] = arriba.y; _datos[k + 6] = 0.0; _datos[k + 7] = o.y
	_datos[k + 8] = -se; _datos[k + 9] = arriba.z; _datos[k + 10] = co; _datos[k + 11] = o.z
	_datos[k + 12] = color.r; _datos[k + 13] = color.g; _datos[k + 14] = color.b; _datos[k + 15] = tono
	_datos[k + 16] = x; _datos[k + 17] = y; _datos[k + 18] = z; _datos[k + 19] = w
	cuantos += 1


## El último que se puso, acostado sobre una cuesta que sube así, por casillero, para el lado de x y para el de z.
func sobre_la_cuesta(sube: Vector2) -> void:
	var k := (cuantos - 1) * POR_UNO
	_datos[k + 4] = _datos[k] * sube.x + _datos[k + 8] * sube.y
	_datos[k + 6] = _datos[k + 2] * sube.x + _datos[k + 10] * sube.y


## Los números del último que se puso, tal cual van a la placa.
func ultima_fila() -> PackedFloat32Array:
	return _datos.slice((cuantos - 1) * POR_UNO, cuantos * POR_UNO)


static func _fila_reposo(comun: Dictionary) -> float:
	var c: Dictionary = comun.movimientos.clips
	return float(c.reposo[0]) if c.has("reposo") else -1.0


func subir() -> void:
	_cerca.visible = cuantos > 0 and _nivel == 0
	if _juego:
		_juego.visible = cuantos > 0 and _nivel == 1
	_lejos.visible = cuantos > 0 and _nivel == 2
	if _reposo >= 0.0 and _simple != (_nivel == 2):      # la sombra y la silueta, con la misma pose que el cuerpo
		_simple = _nivel == 2
		for n: GeometryInstance3D in [_sombra] + _siluetas:
			(n.material_override as ShaderMaterial).set_shader_parameter("reposo", -1.0 if _simple else _reposo)
	_sombra.visible = cuantos > 0           # sin nadie, ni una orden de dibujo
	_subir_tapados()
	if _contacto:
		_contacto.visible = cuantos > 0
	for m: MultiMeshInstance3D in [_cerca, _juego, _lejos, _sombra, _contacto]:
		if m and m.visible:
			if m.multimesh.instance_count * POR_UNO != _datos.size():
				m.multimesh.instance_count = _datos.size() / POR_UNO
			m.multimesh.buffer = _datos
			m.multimesh.visible_instance_count = cuantos


# ---------- a quién puede taparle algo. No decide qué se ve, que es cosa de la placa píxel por píxel: es para no mandarle a los que están en campo abierto,
# que son casi todos y costaban 1,2 ms

const ALTO_LO_HECHO := 4.2           # lo más alto que tapa un edificio o un pueblo, y un árbol o un risco, en casilleros
const ALTO_LO_DEMAS := 3.2
const GRANDE := 0.8                  # al que mide más que esto de medio a punta, no se le pregunta

static var _cosas := PackedByteArray()      # Simulacion.CAPA_COSAS. Vacía, sin partida: van todos
static var _puede := PackedByteArray()      # por casillero: 0 no se sabe, 1 no, 2 sí. Vale mientras no cambien el mapa ni la cámara
static var _al_ojo := Vector3.ZERO          # hacia la cámara


## Lo que hay en cada casillero.
static func que_tapa(cosas: PackedByteArray) -> void:
	if cosas != _cosas:
		_cosas = cosas
		_puede.fill(0)


static func _puede_estar_tapado(x: float, z: float) -> bool:
	var cx := int(x + Mapa3D.MITAD)
	var cz := int(z + Mapa3D.MITAD)
	if cx < 0 or cz < 0 or cx >= Mapa3D.LADO or cz >= Mapa3D.LADO:
		return true
	var c := cz * Mapa3D.LADO + cx
	if _puede[c] == 0:
		_puede[c] = 1
		var va := Vector2(_al_ojo.x, _al_ojo.z)
		var sube := _al_ojo.y / maxf(va.length(), 0.05)      # lo que sube la mirada por casillero
		va = va.normalized()
		var d := 0.0
		while _puede[c] == 1 and d * sube < ALTO_LO_HECHO and d < 9.0:
			for lado: float in [-0.9, 0.0, 0.9]:
				var qx := int(cx + 0.5 + va.x * d - va.y * lado)
				var qz := int(cz + 0.5 + va.y * d + va.x * lado)
				if qx >= 0 and qz >= 0 and qx < Mapa3D.LADO and qz < Mapa3D.LADO:
					var que := _cosas[qz * Mapa3D.LADO + qx] & 15
					if que == 3 or que == 4 or que and d * sube < ALTO_LO_DEMAS:
						_puede[c] = 2
			d += 0.7
	return _puede[c] == 2


func _subir_tapados() -> void:
	var mm := _siluetas[0].multimesh
	var van := PackedFloat32Array()
	var ojo := get_viewport().get_camera_3d() if cuantos and is_inside_tree() else null
	if ojo:
		if _cosas.size() != Mapa3D.LADO * Mapa3D.LADO or largo > GRANDE:
			van = _datos.slice(0, cuantos * POR_UNO)
		else:
			if _puede.size() != _cosas.size() or ojo.global_basis.z.dot(_al_ojo) < 0.9995:
				_al_ojo = ojo.global_basis.z
				_puede.resize(_cosas.size())
				_puede.fill(0)
			var lente := ojo.get_camera_projection() * Projection(ojo.get_camera_transform().affine_inverse())
			for k in range(0, cuantos * POR_UNO, POR_UNO):
				if _puede_estar_tapado(_datos[k + 3], _datos[k + 11]):
					var q := lente * Vector4(_datos[k + 3], _datos[k + 7], _datos[k + 11], 1.0)
					if maxf(absf(q.x), absf(q.y)) < q.w + 3.0:      # y que esté en la pantalla
						van.append_array(_datos.slice(k, k + POR_UNO))
	var son := van.size() / POR_UNO
	for n in _siluetas:
		n.visible = son > 0
	if son:
		if mm.instance_count < son:
			mm.instance_count = maxi(son, mm.instance_count * 2)
		van.resize(mm.instance_count * POR_UNO)
		mm.buffer = van
		mm.visible_instance_count = son


## Las dos pasadas que marcan lo tapado de una multimalla que ya se dibuja: el cuerpo y su contorno. Van antes que el territorio y la niebla (126 y 127).
static func siluetas(en: Node3D, de: MultiMesh, sombreador: String) -> Array[MultiMeshInstance3D]:
	var r: Array[MultiMeshInstance3D] = []
	for borde in 2:
		var m := ShaderMaterial.new()
		m.shader = load("res://sombreadores/%s.gdshader" % sombreador)
		m.set_shader_parameter("borde", float(borde))
		m.render_priority = 110 + borde
		var n := MultiMeshInstance3D.new()
		n.multimesh = de
		n.material_override = m
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.add_to_group("siluetas")
		en.add_child(n)
		r.append(n)
	return r


static func _cuenta(malla: ArrayMesh) -> int:
	var r := 0
	for s in malla.get_surface_count():
		r += (malla.surface_get_array_index_len(s) if malla.surface_get_array_index_len(s) else malla.surface_get_array_len(s)) / 3
	return r


static func _muchos(malla: Mesh) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = malla
	mm.custom_aabb = AABB(Vector3(-120, -2, -120), Vector3(240, 12, 240))
	return mm


func _multimalla(malla: Mesh, mat: Material, capacidad: int) -> MultiMeshInstance3D:
	var mm := _muchos(malla)
	mm.instance_count = capacidad
	mm.visible_instance_count = 0
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = mat
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	return n


# Quiénes llevan ese aspecto: todas las de la etnia si el modelo trae las tres caras ("caras", armar.py), o la suya sola.
static func _personas(comun: Dictionary, aspecto: String) -> Array:
	var f: Dictionary = comun.ficha
	if f.get("caras", 1) == 1:
		return [f.personas[str(int(f.aspectos[aspecto].persona))]]
	return range(f.caras).map(func(i: int) -> Dictionary: return f.personas[str(i)])


## Cuál de sus personas es ese individuo: la misma cuenta que cara_de, en personas.gdshaderinc.
func cara_de(tono: float) -> int:
	var x := fposmod(tono * 7.0, 1.0)
	return mini(0 if x < 0.38 else 1 if x < 0.76 else 2, _tallas.size() - 1)


func talla_de(tono: float) -> float:
	return _tallas[cara_de(tono)]


# Una persona realista: cada superficie de la malla se llama como lo suyo. "piel0", la piel, sobre el cuerpo de la persona 0; "pelo", el de todas; y la otra, la ropa de ese aspecto
func _persona(malla: ArrayMesh, comun: Dictionary, aspecto: String, que: String, capacidad: int, simple := false) -> MultiMeshInstance3D:
	for s in malla.get_surface_count():
		var cual := malla.surface_get_name(s)
		var clave := cual + que + ("_simple" if simple else "")
		if not comun.materiales.has(clave):
			comun.materiales[clave] = _de_persona(cual, comun, aspecto, que)
			if simple:                   # de lejos, la mezcla de poses sencilla: el giro de la cabeza y el pie que se levanta no se ven, y en una ciudad eran 0,4 ms de placa
				comun.materiales[clave].set_shader_parameter("reposo", -1.0)
		malla.surface_set_material(s, comun.materiales[clave])
	return _multimalla(malla, null, capacidad)


# Le dice al material cuántas caras hay y de quién es el cuerpo. Devuelve quiénes son
static func _decir_caras(m: ShaderMaterial, comun: Dictionary, aspecto: String) -> Array:
	var quienes := _personas(comun, aspecto)
	m.set_shader_parameter("caras", quienes.size())
	m.set_shader_parameter("reposo", _fila_reposo(comun))
	m.set_shader_parameter("cuerpo", int(comun.ficha.aspectos[aspecto].persona) if quienes.size() > 1 else 0)
	return quienes


func _de_persona(cual: String, comun: Dictionary, aspecto: String, que: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	var clase := "piel" if cual.begins_with("piel") else "pelo" if cual.begins_with("pelo") else "ropa"
	m.shader = load("res://arte/personas/persona_%s%s.gdshader" % [clase, que])
	m.set_shader_parameter("tex_huesos", comun.movimientos.textura)
	var quienes := _decir_caras(m, comun, aspecto)
	for t in ["color", "normal", "orm"]:
		for de: String in [cual, clase]:         # ETNIA_soldado_color; ETNIA_piel_color, con las tres; ETNIA_piel0_color, si trae una sola
			var archivo := "%s_%s_%s.webp" % [comun.ruta, de, t]
			if ResourceLoader.exists(archivo):
				m.set_shader_parameter("tex_" + t, load(archivo))
				break
	var colores := func(de: Callable, cuantos_: int) -> PackedVector3Array:
		var r := PackedVector3Array()
		for q: Dictionary in quienes:
			for i in cuantos_:
				var c: Array = de.call(q, i)
				r.append(Vector3(c[0], c[1], c[2]))
		while r.size() < 3 * cuantos_:
			r.append(r[r.size() - cuantos_])
		return r
	if clase == "piel":
		m.set_shader_parameter("tez_clara", colores.call(func(q: Dictionary, _i: int) -> Array: return q.tez[0], 1))
		m.set_shader_parameter("tez_oscura", colores.call(func(q: Dictionary, _i: int) -> Array: return q.tez[1], 1))
	elif clase == "pelo":
		m.set_shader_parameter("pelos", colores.call(func(q: Dictionary, i: int) -> Array: return q.pelos[i], 4))
	return m


# El del modelo, con los huesos. De lejos usa el sombreador que se llama igual y termina en "_lejos", si hay.
# (soldado.tres trae el del modelo con esqueleto: el de la multitud se llama soldado_tropa.gdshader.)
func _material(base: ShaderMaterial, que: String, huesos: Texture2D) -> ShaderMaterial:
	var m: ShaderMaterial = base.duplicate()
	var sombreador := base.shader.resource_path.get_basename()
	if not sombreador.ends_with("_tropa"):
		sombreador += "_tropa"
	if ResourceLoader.exists(sombreador + que + ".gdshader"):
		sombreador += que
	m.shader = load(sombreador + ".gdshader")
	m.set_shader_parameter("tex_huesos", huesos)
	return m


func _placa() -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2.ONE
	p.subdivide_width = 1
	p.subdivide_depth = 1
	return p


# Le dice a la mancha qué columnas de la textura leer y dónde están las suelas en la pose de modelado.
func _material_contacto(modelo: Dictionary, huesos: Texture2D) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://arte/normandos/contacto.gdshader")
	m.set_shader_parameter("tex_huesos", huesos)
	var columna: Dictionary = modelo.columnas
	m.set_shader_parameter("cuales", Vector4(columna["pie_d"], columna["pie_i"], columna["cadera"], columna["cabeza"]))
	for l in ["d", "i"]:
		var tobillo: Vector3 = modelo.reposo["pie_" + l]
		var punta: Vector3 = modelo.reposo["punta_" + l]
		m.set_shader_parameter("talon_" + l, Vector3(tobillo.x, 0.0, tobillo.z - 0.015))
		m.set_shader_parameter("punta_" + l, Vector3(punta.x, 0.0, punta.z + 0.025))
	m.set_shader_parameter("cadera", modelo.reposo.cadera)
	m.set_shader_parameter("cabeza", modelo.reposo.cabeza)
	return m
