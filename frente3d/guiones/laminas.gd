# Hace las láminas de los menús con lo que se ve en la partida: las de la Enciclopedia, los carteles de los escenarios y del entrenamiento, las del final y el fondo
# del salón de la fama. Son fotos del mundo 3D sacadas a la altura de una persona, en vez de las del juego de 1997. Se rehacen con arte/laminas/construir.sh, y hay que
# hacerlo cuando cambian los modelos.
#
#   ./sk godot partida3d -- --prueba=laminas --cuales=1:1,4:*,salon --carpeta=/ruta     clase y tema de la Enciclopedia; "salon"; "final:RAZA" o "final:0", perder
#   --cuales=restos:72:1:0:3.2                             cómo se deshace lo que cae (restos3d.gd): clase, tipo, aspecto y casilleros entre uno y otro
#   --con=gente, mandos_y_oficios, mandos u oficios                                         lo mismo, para cuando cambia la gente, o nada más que los reyes, los generales o los de un oficio
#   --con=isis, thor, wyrm...: uno de Unidades.NOMBRES                                     lo mismo, para cuando cambia un dios, un monstruo, un arma o un barco
#   --con=camello                                                                          sólo las que lo muestren, y dice cuántos píxeles mide en cada una; con --lista, no saca ninguna
#   --cuales=escenarios o lecciones, con --desde y --hasta_cual                            un cartel de cada uno, en su propio mapa
#
# La partida queda quieta, y en un prado vacío se pone a quien haga falta: los dibuja Entidades3D, como a los demás. GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

const RAZAS := [6, 8, 3, 7, 2, 9, 1, 5, 4, 10]           # RACE_*, en el orden de la Enciclopedia
const ARMAS := [9, 10, 12, 13, 11, 44]                   # UNIT_*
const BARCOS := [14, 15, 16, 17]
const EDIFICIOS := [5, 2, 8, 4, 6, 3, 7, 9]              # FIRM_*
const DIOSES := [19, 22, 20, 18, 24, 23, 21, 41, 43, 42]
const DE_CADA_RAZA := {1: 18, 2: 23, 3: 22, 4: 21, 5: 20, 6: 19, 7: 24, 8: 41, 9: 42, 10: 43}      # el dios de cada una
const FRYHTANS := [27, 25, 31, 33, 28, 37, 34, 36, 29, 26, 30, 35, 32]
const GUARIDAS := [[26, 25, 29, 31], [23, 28, 22], [27, 32, 21], [20, 30, 24]]      # firm_build_id
const COMPUESTOS := ["cartel_ftfrautn", "cartel_kukulcns", "cartel_norman", "cartel_desbow"]      # en su mapa no hay desde dónde: contra el borde, o todo encimado. Se arman como una lección
const DIFICILES := ["cartel_scn_13", "cartel_scn_12", "cartel_scn_09", "cartel_newworld"]      # todo apretado o poco explorado: más vale mostrar menos, y entero
const CON_AGUA := ["cartel_scn_11"]      # los Grandes Lagos: que se vean
const POCO_VISTO := ["cartel_meltpot", "cartel_pirates", "cartel_scn_05", "cartel_scn_09"]      # con tan poco explorado, no entra nada entero sin que asome lo demás
const ALTOS := ["cartel_1bas_mil", "cartel_10captur", "cartel_8fryhtan", "cartel_loyalty", "cartel_spying", "cartel_norman", "cartel_ftfrautn", "cartel_desbow"]      # con un fuerte o una guarida
const ENTRA := Rect2(-0.985, -0.96, 1.97, 1.92)      # la foto, con un poco de aire
const CARTEL_CAMPO := 14.0     # de lejos y con aumento: menos perspectiva, y no entra el borde del mapa
const CARTEL_INCLINA := 28.0
const DE_CERCA := 90.0         # píxeles: una figura más alta que esto se mira
const CIELO := """shader_type spatial;
render_mode unshaded, cull_front, fog_disabled, shadows_disabled, depth_draw_never;
uniform vec3 arriba : source_color; uniform vec3 abajo : source_color; uniform vec3 nube : source_color; uniform vec3 panza : source_color;
uniform float cuanta = 0.5; uniform vec2 corrida; uniform vec3 sol; uniform vec3 color_sol : source_color; uniform float fuerza = 1.35;
varying vec3 v;
float azar(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float ruido(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int k = 0; k < 8; k++) { s += a * ruido(p); p = mat2(vec2(1.6, 1.2), vec2(-1.2, 1.6)) * p + 7.3; a *= 0.5; } return s; }
void vertex() { v = VERTEX; }
void fragment() {
	vec3 d = normalize(v);
	float h = max(d.y, 0.0);
	vec3 c = mix(abajo, arriba, pow(h, 0.45));
	c += color_sol * (pow(max(dot(d, sol), 0.0), 8.0) * 0.35 + pow(max(dot(d, sol), 0.0), 90.0) * 0.8);
	vec2 p = d.xz / (h + 0.16) * 0.95 + corrida;
	p += 0.35 * vec2(fbm(p * 1.3 + 3.0), fbm(p * 1.3 + 9.0));
	float n = fbm(p), m = fbm(p + sol.xz * 0.16);
	float hay = smoothstep(1.0 - cuanta - 0.17, 1.0 - cuanta + 0.17, n);
	float luz = clamp(0.62 + (n - m) * 6.0 - (n - (1.0 - cuanta)) * 0.75, 0.0, 1.0);
	c = mix(c, mix(panza, nube, luz), hay * smoothstep(0.0, 0.10, h));
	c = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 1.35);
	ALBEDO = max(c, 0.0) * fuerza;
}"""
const CIELOS := {             # arriba, abajo, nube, panza, cuánta, color del sol, luz de la partida
	"dia": [Color(0.16, 0.36, 0.72), Color(0.66, 0.78, 0.90), Color(1.0, 0.99, 0.96), Color(0.50, 0.57, 0.70), 0.56, Color(1.0, 0.92, 0.75), "mediodia"],
	"claro": [Color(0.20, 0.42, 0.74), Color(0.74, 0.82, 0.90), Color(1.0, 0.99, 0.97), Color(0.60, 0.67, 0.78), 0.50, Color(1.0, 0.94, 0.80), "mediodia"],
	"tarde": [Color(0.30, 0.40, 0.60), Color(0.98, 0.76, 0.46), Color(1.0, 0.86, 0.62), Color(0.60, 0.44, 0.36), 0.54, Color(1.0, 0.78, 0.40), "dorada"],
	"fuego": [Color(0.44, 0.20, 0.12), Color(1.0, 0.62, 0.18), Color(1.0, 0.72, 0.30), Color(0.42, 0.15, 0.10), 0.56, Color(1.0, 0.70, 0.25), "dorada"],
	"tormenta": [Color(0.10, 0.12, 0.17), Color(0.44, 0.45, 0.48), Color(0.52, 0.53, 0.56), Color(0.13, 0.14, 0.18), 0.66, Color(0.3, 0.3, 0.3), "mediodia"],
	"gloria": [Color(0.04, 0.12, 0.31), Color(0.55, 0.68, 0.85), Color(1.0, 0.93, 0.82), Color(0.20, 0.25, 0.40), 0.49, Color(1.0, 0.74, 0.42), "dorada"]}

var p: Partida3D
var e: Entidades3D
var camara: Camera3D
var domo := MeshInstance3D.new()
var prado := Vector2.ZERO      # el medio, en el mundo
var prados: Array[Vector2] = []      # ése y otros, separados: para que las lecciones no compartan el fondo
var mar := Vector2.ZERO
var puerto := []
var _numero := 900000
var _puestos: Array[int] = []
var _huellas := PackedInt32Array()
var _alto_vista := 1.0
var _conocido := PackedByteArray()
var _exige := 1.0
var _con_agua := false
var _cosas := PackedByteArray()
var _mal := false              # alguna no pasó _con_todo_el_detalle()
var _otro_mapa := false        # el de un escenario, y no el del prado


func _ready() -> void:
	p = get_parent()
	p.interfaz.visible = false
	p.set_process(false)
	p.niebla.visible = false
	domo.mesh = SphereMesh.new()
	(domo.mesh as SphereMesh).radius = 480.0
	(domo.mesh as SphereMesh).height = 960.0
	domo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	domo.extra_cull_margin = 1000.0
	domo.sorting_offset = -1000.0
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = CIELO
	domo.material_override = m
	p.add_child(domo)
	camara = Camera3D.new()
	camara.far = 1000.0
	camara.near = 0.05
	p.add_child(camara)
	camara.make_current()
	_empezo()
	for cual: String in p.argumentos.get("cuales", "1:1").split(","):
		if cual in ["escenarios", "lecciones"]:
			await _carteles(cual)
			continue
		var clase := int(cual.get_slice(":", 0))
		if clase == 0:
			if cual.begins_with("restos"):
				await _los_restos(cual.split(":"))
			elif cual.begins_with("salon"):      # "salon", o "salon:1" y "salon:2", las otras dos propuestas
				await _el_salon(cual.get_slice(":", 1) if ":" in cual else "")
			else:
				await _el_final(int(cual.get_slice(":", 1)))
			continue
		var cuantos: int = [0, RAZAS.size(), ARMAS.size(), BARCOS.size(), EDIFICIOS.size(), RAZAS.size(), DIOSES.size(), FRYHTANS.size(), GUARIDAS.size()][clase]
		for k in cuantos if cual.ends_with("*") else [int(cual.get_slice(":", 1)) - 1]:
			await _de_la_enciclopedia(clase, k)
	print("LAMINAS listas")
	Entidades3D.salir(get_tree(), int(_mal))


func _empezo() -> void:
	e = p.entidades
	for id: int in e._seres:
		_puestos.append(id)
	_vaciar()
	_buscar_lugares()


# ---------- los lugares

# Un prado llano y vacío, con árboles atrás, y un pedazo de mar abierto con la costa atrás. Atrás es hacia el -z: la cámara mira al norte, y el sol da de frente
func _buscar_lugares() -> void:
	var tapado := {}
	for que: Array in [[p.sim.edificios(), Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_X1], [p.sim.pueblos(), Simulacion.PUEBLO_CAMPOS, Simulacion.PUEBLO_X1]]:
		for f in range(0, que[0].size(), que[1]):
			tapado[Vector2i(que[0][f + que[2]], que[0][f + que[2] + 1])] = true
			if que[2] == Simulacion.EDIFICIO_X1 and que[0][f + Simulacion.EDIFICIO_TIPO] == 9 and que[0][f + Simulacion.EDIFICIO_EN_OBRA] == 0:
				puerto.append([Vector2(que[0][f + que[2]] + 1.5, que[0][f + que[2] + 1] + 1.5) - Vector2.ONE * Mapa3D.MITAD, que[0][f + Simulacion.EDIFICIO_MODELO]])
	var cosas := p.sim.capa(Simulacion.CAPA_COSAS)
	var arboles := {}
	for k in cosas.size():
		if (cosas[k] & 15) in [1, 2, 15]:
			arboles[Vector2i(k % Mapa3D.LADO, k / Mapa3D.LADO)] = true
	var hay := []
	var mejor := -INF
	var mejor_mar := -INF
	for x in range(30, 170, 2):
		for y in range(45, 175, 2):
			var c := Vector2i(x, y)
			var h := func(a: int, b: int) -> float: return p.mapa.altura(x + a - Mapa3D.MITAD, y + b - Mapa3D.MITAD)
			var medio: float = h.call(0, 0)
			var es_mar := medio < Mapa3D.AGUA
			var desnivel := 0.0
			var estorba := 0
			var fondo := 0
			for a in range(-7, 8):
				for b in range(-8, 9):
					var alto: float = h.call(a, b)
					if es_mar:
						estorba += int(alto > Mapa3D.AGUA)
					else:
						desnivel = maxf(desnivel, absf(alto - medio))
						estorba += int(arboles.has(c + Vector2i(a, b))) + 20 * int(tapado.has(c + Vector2i(a, b)))
			for a in range(-14, 15):
				for b in range(-32, -9):
					if es_mar:
						fondo += int(h.call(a, b) > Mapa3D.AGUA)
					else:
						fondo += int(arboles.has(c + Vector2i(a, b))) - 12 * int(tapado.has(c + Vector2i(a, b))) - 2 * int(h.call(a, b) < Mapa3D.AGUA)
			var vale := minf(fondo, 130.0) - estorba * 12.0 - maxf(desnivel - 0.12, 0.0) * 300.0
			if es_mar and vale > mejor_mar:
				mejor_mar = vale
				mar = Vector2(x, y) - Vector2.ONE * Mapa3D.MITAD
			elif not es_mar:
				var vecinos := 0           # un cartel es muy ancho: que no asome el pueblo de al lado
				for a in range(-19, 20):
					for b in range(-15, 10):
						vecinos += int(tapado.has(c + Vector2i(a, b)))
				hay.append([vale - 80.0 * vecinos, Vector2(x, y) - Vector2.ONE * Mapa3D.MITAD])
			if not es_mar and vale > mejor:
				mejor = vale
				prado = Vector2(x, y) - Vector2.ONE * Mapa3D.MITAD
	hay.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	prados.clear()
	for q: Array in hay:
		if prados.size() < 6 and prados.all(func(o: Vector2) -> bool: return o.distance_to(q[1]) > 12.0):
			prados.append(q[1])
	if p.argumentos.has("prado"):
		var q := (p.argumentos.prado as String).split_floats(":")
		prado = Vector2(q[0], q[1])
	print("LAMINAS prados %s" % [hay.slice(0, 3)])
	print("LAMINAS prado %s (%d), mar %s (%d), puertos %s" % [prado, mejor, mar, mejor_mar, puerto])


# ---------- quiénes

func _vaciar() -> void:
	for id in _puestos:
		if e._obras.has(id):
			e._demoler(id)
	_puestos.clear()
	e._seres.clear()
	e._cuerpos.clear()
	e.restos.olvidar()
	_huellas = p.mapa._leer_huellas(p.sim)


## donde: desde el medio del lugar, en casilleros. rumbo en grados: 0 mira a la cámara. clase: 72 persona, 87 arma, 83 barco, 71 dios, 77 fryhtan
func ser(clase: int, tipo: int, donde: Vector2, rumbo := 0.0, mas := {}) -> Entidades3D.Ser:
	var s := Entidades3D.Ser.new()
	_numero += 1
	s.id = _numero
	s.azar = mas.get("azar", fmod(_numero * 0.61803, 1.0))
	s.clase = clase
	s.tipo = tipo
	s.movil = {83: 83, 71: 65}.get(clase, 76)
	s.raza = tipo if clase == 72 else 0
	s.forma = Entidades3D._forma(clase, s.raza)
	s.tropa = e.gente.tropa(tipo, mas.get("aspecto", 0)) if clase == 72 else e.unidades.tropa(tipo)
	s.color = Reino.COLORES[mas.get("reino", 1)]
	s.ahora = donde
	s.antes = donde
	s.visto_en = donde
	s.rumbo_ahora = deg_to_rad(rumbo)
	s.rumbo_antes = s.rumbo_ahora
	s.rumbo = s.rumbo_ahora
	s.accion = mas.get("accion", 1)
	s.cuadro = mas.get("cuadro", 1)
	s.cuadros = 8
	s.golpe = mas.get("golpe", 0)
	s.ataque = mas.get("ataque", 0)
	s.cubierta = mas.get("cubierta", false)
	s.alto = 0.0
	e._seres[s.id] = s
	return s


func edificio(tipo: int, modelo: int, etnia: int, medio: Vector2, mas := {}) -> Dictionary:
	_numero += 1
	var f := e.ficha(tipo, modelo, etnia)
	var lado: Vector2i = p.interfaz.planta_de(tipo)
	if mas.has("lado"):
		lado = mas.lado
	var desde := Vector2i((medio + Vector2.ONE * Mapa3D.MITAD - Vector2(lado) / 2.0).round())
	var h := Rect2i(desde, lado)
	var d := PackedInt32Array()
	d.resize(Simulacion.EDIFICIO_CAMPOS)
	d[Simulacion.EDIFICIO_ID] = _numero
	d[Simulacion.EDIFICIO_TIPO] = tipo
	d[Simulacion.EDIFICIO_MODELO] = modelo
	d[Simulacion.EDIFICIO_REINO] = mas.get("reino", 1)
	d[Simulacion.EDIFICIO_X1] = h.position.x
	d[Simulacion.EDIFICIO_Y1] = h.position.y
	d[Simulacion.EDIFICIO_X2] = h.end.x - 1
	d[Simulacion.EDIFICIO_Y2] = h.end.y - 1
	d[Simulacion.EDIFICIO_VIDA] = mas.get("vida", 100)
	d[Simulacion.EDIFICIO_VIDA_MAX] = 100
	d[Simulacion.EDIFICIO_ACTIVO] = 1
	d[Simulacion.EDIFICIO_CUADROS] = 1
	if tipo in Mercaderia3D.EN:
		for k in 3 if tipo == Mercaderia3D.MERCADO else 1:
			d[Simulacion.EDIFICIO_PILA1 + k * 2] = [11, 12, 13][k] if tipo != 6 else 3
			d[Simulacion.EDIFICIO_PILA1_CANTIDAD + k * 2] = 400
		d[Simulacion.EDIFICIO_PILA_MAX] = 500
	e._etnias[_numero] = etnia
	pisar(h, {5: Relieve.FUERTE, 10: Relieve.GUARIDA}.get(tipo, p.mapa.pisos.get(tipo, Relieve.EDIFICIO)))
	_puestos.append(_numero)
	e._construir(_numero, [d[Simulacion.EDIFICIO_REINO], 0, 0, true, Reino.COLORES[d[Simulacion.EDIFICIO_REINO]]], f.clave, d, PackedInt32Array(), h)
	if tipo in Mercaderia3D.EN:
		e._apilar(e._obras[_numero], d, 0)
	return {"medio": Vector2(h.get_center()) + Vector2(h.size % 2) * 0.5 - Vector2.ONE * Mapa3D.MITAD, "lado": Vector2(lado), "alto": f.alto}


## Ahí la tierra queda pisada, sin pasto alto
func pisar(h: Rect2i, clase := Relieve.EDIFICIO) -> void:
	_huellas.append_array([h.position.x, h.position.y, h.end.x - 1, h.end.y - 1, clase])
	p.mapa._rehacer(p.sim, _huellas, true, false, false)
	for id: int in e._obras:
		e._apoyar(e._obras[id])


# ---------- la foto

func cielo(cual: String, semilla: int, para_donde := 0.0) -> void:
	var c: Array = CIELOS[cual]
	p.poner_luz(c[6])
	var m := domo.material_override as ShaderMaterial
	for k in 6:
		m.set_shader_parameter(["arriba", "abajo", "nube", "panza", "cuanta", "color_sol"][k], c[k])
	m.set_shader_parameter("corrida", Vector2(semilla * 3.71, semilla * 1.93))
	m.set_shader_parameter("sol", Vector3(-0.55, 0.42, -0.72).rotated(Vector3.UP, deg_to_rad(para_donde)).normalized())
	if cual == "tormenta":
		p.sol.light_energy = 1.3
		Luz3D.tomar(p.sol)


## mira: el punto del medio, en el mundo. alto: lo que se ve de arriba a abajo a esa distancia, en casilleros. giro, desde dónde; inclina, grados hacia abajo.
func foto(mira: Vector3, alto: float, giro: float, inclina: float, archivo: String, campo := 26.0, desenfoque := 0.0) -> void:
	if _esta(archivo):
		return
	var lejos := alto / 2.0 / tan(deg_to_rad(campo / 2.0))
	camara.fov = campo
	camara.position = mira + Vector3(0, sin(deg_to_rad(inclina)), cos(deg_to_rad(inclina))).rotated(Vector3.UP, deg_to_rad(giro)) * lejos
	camara.position.y = maxf(camara.position.y, maxf(p.mapa.altura(camara.position.x, camara.position.z), Mapa3D.AGUA) + 0.28)
	camara.look_at(mira)
	domo.position = camara.position
	p.sol.directional_shadow_max_distance = lejos + 26.0
	if desenfoque > 0.0:
		var a := CameraAttributesPractical.new()
		a.dof_blur_far_enabled = true
		a.dof_blur_far_distance = lejos + alto * 0.6
		a.dof_blur_far_transition = lejos
		a.dof_blur_amount = desenfoque
		camara.attributes = a
	else:
		camara.attributes = null
	_alto_vista = alto
	if p.argumentos.has("con"):
		for k in 3:                       # variantes3d.gd acomoda lo suelto recién en el cuadro que sigue
			_dibujar(0.0, 0.0, mira)
			await get_tree().process_frame
		var mide := _se_ve(p.argumentos.con)
		print("LAMINA %s, %s: %s" % [archivo, p.argumentos.con, "%d píxeles" % mide if mide else "no hay"])
		if mide == 0 or p.argumentos.has("lista"):
			return
	for k in 170:
		p.mapa.vegetacion.seguir(camara.position)
		_dibujar(1.0 / 30.0, 0.4, mira)
		get_tree().set_group("siluetas", "layers", 0)      # la ayuda para ver a los que están tapados: en una foto son manchas de color
		await get_tree().process_frame
	for k in 400:
		if p.mapa.vegetacion.listo(camara.position):
			break
		_dibujar(0.0, 0.0, mira)
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	if not _con_todo_el_detalle(archivo):
		return
	var img := get_viewport().get_texture().get_image()
	var ruta: String = (p.argumentos.get("carpeta", "user://") as String).path_join(archivo)
	DirAccess.make_dir_recursive_absolute(ruta.get_base_dir())
	img.save_png(ruta + ".png")
	print("LAMINA ", archivo)


# Cuánto mide en la foto lo más grande que haya de eso, en píxeles; 0 si no hay. "camello": las caravanas y los echados de los mercados
func _se_ve(que: String) -> int:
	var cajas: Array[AABB] = []
	for s: Entidades3D.Ser in e._seres.values():
		if que == "camello" and s.forma == "caravana" or s.forma == que or s.clase != 72 and Unidades.NOMBRES.get(s.tipo) == que or que in ["gente", "mandos", "oficios", "mandos_y_oficios"] and s.clase == 72 and _es_de(s, que):
			cajas.append(AABB(Vector3(s.ahora.x - 0.5, s.piso, s.ahora.y - 0.5), Vector3(1.0, 1.1, 1.0)))
	for n: Node in p.find_children(que, "MeshInstance3D", true, false):
		var caja := (n as MeshInstance3D).global_transform * (n as MeshInstance3D).get_aabb()
		var c := caja.get_center()
		if (n as MeshInstance3D).is_visible_in_tree() and c.y > p.mapa.altura(c.x, c.z):      # los que ensaya la placa están bajo tierra
			cajas.append(caja)
	var pantalla := get_viewport().get_visible_rect()
	var r := 0.0
	for c in cajas:
		var medio := c.get_center()
		if camara.is_position_behind(medio):
			continue
		var en_foto := Rect2(camara.unproject_position(medio), Vector2.ZERO)
		for k in 8:
			en_foto = en_foto.expand(camara.unproject_position(c.get_endpoint(k)))
		if en_foto.intersects(pantalla):
			r = maxf(r, en_foto.size.y)
	return ceili(r)


# mandos: reyes y generales; oficios: constructores, mineros, obreros y científicos
func _es_de(s: Entidades3D.Ser, que: String) -> bool:
	if que == "gente":
		return true
	var clave: Variant = e.gente.tropas.find_key(s.tropa)
	if clave == null:
		return false
	var cual := (clave as int) % 100
	return cual in [1, 2] and "mandos" in que or cual >= 4 and "oficios" in que


# Como la partida, pero todos con su modelo de más detalle: Tropa.repartir() lo elige por lo que se ve, y acá la foto se mira quieta y de cerca
func _dibujar(delta: float, pasos: float, mira: Vector3) -> void:
	e.dibujar(1.0, delta, pasos, camara, mira, 60.0)
	for t in _tropas():
		t.fijar("cerca")
		t.subir()


func _tropas() -> Array[Tropa]:
	var r: Array[Tropa] = e.gente.todas()
	r.append_array(e.unidades.todas())
	r.append_array(e.tropas.values())
	return r


func _realistas() -> Array:
	return e.gente.tropas.keys().filter(func(q: int) -> bool: return Gente.realista(q / 100, q % 100)).map(func(q: int) -> Tropa: return e.gente.tropas[q])


# Lo que hace fea una foto y no da ningún error: un modelo liviano, texturas a la mitad, o una figura de las de antes (los oficios que arte/personas todavía no
# tiene) en primer plano. Si pasa, la lámina no se guarda. De lejos, una figura de antes se avisa: es para rehacerla cuando llegue la nueva
func _con_todo_el_detalle(archivo: String) -> bool:
	var mal: Array[String] = []
	if Nivel3D.actual != Nivel3D.MAXIMA:
		mal.append("va con la calidad %s, y no la máxima" % Nivel3D.NOMBRES[Nivel3D.actual])
	for t in _tropas():
		if t.cuantos and not t._cerca.visible:
			mal.append("%s no va con su modelo de cerca" % t.name)
	var pantalla := get_viewport().get_visible_rect()
	var viejas := {}
	var nuevas := _realistas()
	for s: Entidades3D.Ser in e._seres.values():
		if s.clase != 72 or not s.tropa or s.tropa in nuevas:
			continue
		var pie := Vector3(s.ahora.x, s.piso, s.ahora.y)
		var cabeza := pie + Vector3.UP * s.tropa.alto
		if camara.is_position_behind(pie) or not pantalla.has_point(camara.unproject_position(pie.lerp(cabeza, 0.5))):
			continue
		var mide := camara.unproject_position(pie).distance_to(camara.unproject_position(cabeza))
		viejas[str(s.tropa.name)] = maxf(viejas.get(str(s.tropa.name), 0.0), mide)
	for q: String in viejas:
		if viejas[q] > DE_CERCA:
			mal.append("%s es una figura de las de antes y está de cerca: %d píxeles" % [q, viejas[q]])
		else:
			print("LAMINA %s, para rehacer cuando haya otra figura: %s" % [archivo, q])
	for q in mal:
		_mal = true
		print("LAMINA MAL %s: %s" % [archivo, q])
	return mal.is_empty()


# Ya la sacó otra pasada: ./sk godot corta al minuto y medio, y construir.sh vuelve por las que faltan
func _esta(archivo: String) -> bool:
	return archivo in (p.argumentos.get("hechas", "") as String).split(",")


func en(c: Vector2, y: float) -> Vector3:
	return Vector3(c.x, maxf(p.mapa.altura(c.x, c.y), Mapa3D.AGUA) + y, c.y)


func _de_la_enciclopedia(clase: int, k: int) -> void:
	_vaciar()
	var nombre := "enciclopedia%d_%d" % [clase, k + 1]
	var aspecto := get_viewport().get_visible_rect().size.aspect()
	match clase:
		1:
			cielo("claro", 10 + k)
			pisar(Rect2i(Vector2i(prado + Vector2.ONE * Mapa3D.MITAD) - Vector2i(1, 1), Vector2i(3, 3)))
			# en guardia; el normando y el griego, en descanso: con el escudo en alto no se les ve la cara
			ser(72, RAZAS[k], prado + Vector2(-0.10, 0), 14.0, {"cubierta": false, "reino": 1 + k % 7, "accion": 1 if RAZAS[k] in [1, 3] else 5, "azar": 0.31})
			for c: Array in [[-1.5, -3.4], [1.35, -3.0], [2.4, -4.6], [-2.7, -5.0], [0.4, -5.4], [3.6, -6.0]]:
				ser(72, RAZAS[k], prado + Vector2(c[0], c[1]), 8.0 + c[0] * 5.0, {"reino": 1 + k % 7})
			await foto(en(prado, 0.61), 1.52, 0.0, 3.0, nombre, 24.0, 0.05)
		2, 7:
			cielo("claro" if clase == 2 else ["dia", "tormenta", "tarde"][k % 3], 30 + clase * 20 + k)
			var tipo: int = (ARMAS if clase == 2 else FRYHTANS)[k]
			var t := e.unidades.tropa(tipo)
			pisar(Rect2i(Vector2i(prado + Vector2.ONE * Mapa3D.MITAD) - Vector2i(1, 1), Vector2i(3, 3)))
			var mide := maxf(t.alto * (1.62 if clase == 2 else 1.45), t.largo * 2.0 * 1.12 / aspecto * 1.15)
			ser(87 if clase == 2 else 77, tipo, prado, 38.0 if clase == 2 else 16.0, {"reino": 1 + k % 7})
			ser(87 if clase == 2 else 77, tipo, prado + Vector2(1.5, -2.6) * maxf(mide, 1.0), 30.0, {"reino": 1 + k % 7})
			ser(87 if clase == 2 else 77, tipo, prado + Vector2(-1.7, -3.9) * maxf(mide, 1.0), 20.0, {"reino": 1 + k % 7})
			await foto(en(prado, mide * (0.40 if clase == 2 else 0.27)), mide, 0.0, 6.0 if clase == 2 else 2.0, nombre, 26.0, 0.05)
		3:
			cielo("dia", 90 + k)
			var t := e.unidades.tropa(BARCOS[k])
			var mide := maxf(t.alto * 1.55, t.largo * 2.0 / aspecto * 1.25)
			ser(83, BARCOS[k], mar, 58.0, {"reino": 1 + k})
			ser(83, BARCOS[k], mar + Vector2(-1.6, -3.6), 66.0, {"reino": 1 + k})
			ser(83, BARCOS[k], mar + Vector2(2.4, -5.4), 70.0, {"reino": 1 + k})
			await foto(en(mar, mide * 0.37), mide, 0.0, 6.0, nombre, 28.0, 0.03)
		4, 5:
			var tipo: int = EDIFICIOS[k] if clase == 4 else 1
			cielo("dia" if clase == 4 else "tarde", 120 + clase * 11 + k)
			if tipo == 9:
				if puerto.is_empty():
					print("no hay ningún puerto en este mapa")
					return
				var q: Array = puerto[mini(int(p.argumentos.get("puerto", "0")), puerto.size() - 1)]
				await foto(en(q[0], 0.95), 3.9, {13: 0.0, 14: 90.0, 15: -90.0, 16: 180.0}.get(q[1], 0.0) + 28.0, 7.0,      # desde el agua
					 nombre, 30.0)
				return
			var b := edificio(tipo, 0 if clase == 4 else RAZAS[k], [1, 4, 6, 8, 5, 7, 3, 9][k] if clase == 4 else 0, prado, {"reino": 1 + k % 7})
			var mide := maxf(b.alto * (2.95 if tipo == 7 else 1.75), (b.lado.x + b.lado.y * 0.45) / aspecto * 1.12)      # la esfera de la torre sobresale
			await foto(en(b.medio, mide * 0.36), mide, 24.0, 8.0, nombre, 30.0)
		6:
			cielo("fuego" if k % 2 == 0 else "tarde", 170 + k)
			var t := e.unidades.tropa(DIOSES[k])
			var mide := maxf(t.alto * (2.1 if DIOSES[k] == 21 else 1.75), t.largo * 2.0 / aspecto * 1.12)      # Thor levanta el martillo
			ser(71, DIOSES[k], prado, 24.0, {"reino": 1 + k % 7})
			await foto(en(prado, Entidades3D.VUELO + t.alto * 0.5 - mide * 0.07), mide, 0.0, -7.0, nombre, 34.0)
		8:
			for q: int in GUARIDAS[k].size():
				_vaciar()
				cielo(["dia", "tormenta", "tarde"][(k + q) % 3], 200 + k * 5 + q)
				var b := edificio(10, GUARIDAS[k][q], 0, prado, {"reino": 0})
				var mide: float = maxf(b.alto * 1.5, (b.lado.x + b.lado.y * 0.45) / aspecto * 1.05) if q < 2 or GUARIDAS[k].size() == 4 else b.alto * (2.1 if k == 2 else 2.9)
				if q == 2 and GUARIDAS[k].size() == 3:      # va sola en su fila, a lo ancho
					get_window().size.y /= 2
				await foto(en(b.medio, mide * 0.36), mide, 20.0, 10.0, "%s_%d" % [nombre, q + 1], 30.0)
				get_window().size.y = int(get_window().size.x / 1228.0 * 1152.0)


# ---------- el salón de la fama

# Las placas tapan el medio, de punta a punta: lo que se tiene que ver va a los costados y arriba. En una pantalla de 4:3 se pierde una octava parte de cada lado
func _el_salon(cual: String) -> void:
	_vaciar()
	match cual:
		"1": await _salon_de_piedra("salon1")
		"2": await _salon_de_las_sedes("salon2")
		_: await _salon_de_los_dioses(int(p.argumentos.get("dios", "19")))


# La sala: dos hileras de columnas, antorchas, los estandartes de los siete reinos y un guerrero de cada nación de guardia. Va armada en el aire, lejos del pasto
func _salon_de_piedra(archivo: String) -> void:
	const PISO := 40.0
	const LADO := 3.35         # de las columnas, desde el medio
	const CADA := 3.1
	cielo("tarde", 7)
	Antorcha.noche = 1.0
	var sala := Node3D.new()
	p.add_child(sala)
	sala.position = Vector3(prado.x, PISO, prado.y)
	var piedra := _material("menus/losa.webp", Color(0.80, 0.66, 0.50), 0.42)
	var muro := _material("terreno/risco_arido_color.webp", Color(0.62, 0.52, 0.44), 0.22)
	var suelo := _material("menus/losa.webp", Color(0.34, 0.27, 0.22), 0.30)
	suelo.roughness = 0.28
	var oro := StandardMaterial3D.new()
	oro.albedo_color = Color(0.78, 0.50, 0.16)
	oro.metallic = 0.75
	oro.roughness = 0.34
	var alfombra := StandardMaterial3D.new()
	alfombra.albedo_color = Color(0.36, 0.020, 0.022)
	alfombra.roughness = 0.95
	_caja(sala, Vector3(0, -0.25, -10), Vector3(16, 0.5, 34), suelo)
	_caja(sala, Vector3(0, 0.012, -10), Vector3(2.7, 0.024, 34), alfombra)
	for s: float in [-1.0, 1.0]:
		_caja(sala, Vector3(1.28 * s, 0.016, -10), Vector3(0.09, 0.032, 34), oro)
	_caja(sala, Vector3(0, 7.4, -10), Vector3(16, 0.6, 34), muro)
	_caja(sala, Vector3(0, 3.5, -24.5), Vector3(16, 8, 0.6), muro)
	var fuste := _columna(0.40, 4.6, 18)
	for k in 8:
		var z := 0.9 - k * CADA
		_caja(sala, Vector3(0, 6.35, z), Vector3(16, 0.75, 0.62), piedra)      # la viga
		if k > 1:      # en las dos primeras quedaría justo atrás del título, oro sobre oro
			_caja(sala, Vector3(0, 5.94, z), Vector3(16, 0.07, 0.68), oro)
		for s: float in [-1.0, 1.0]:
			var x := LADO * s
			_caja(sala, Vector3(x, 0.14, z), Vector3(1.14, 0.28, 1.14), piedra)
			for q: Array in [[0.36, 0.50, 0.16, piedra], [0.50, 0.45, 0.10, oro], [5.16, 0.46, 0.09, oro], [5.32, 0.52, 0.22, piedra]]:
				var aro := CylinderMesh.new()
				aro.height = q[2]
				aro.top_radius = q[1] * (1.12 if q[0] > 5.2 else 0.95)
				aro.bottom_radius = q[1]
				aro.radial_segments = 48
				_pieza(sala, aro, Vector3(x, q[0], z), q[3])
			_pieza(sala, fuste, Vector3(x, 0.55, z), piedra)
			_caja(sala, Vector3(x, 5.68, z), Vector3(1.20, 0.50, 1.20), piedra)
			# el muro de la nave, con una ventana alta entre columna y columna
			var m := 6.6 * s
			_caja(sala, Vector3(m, 1.2, z - CADA / 2.0), Vector3(0.6, 2.9, CADA), muro)
			_caja(sala, Vector3(m, 6.5, z - CADA / 2.0), Vector3(0.6, 1.6, CADA), muro)
			_caja(sala, Vector3(m, 4.0, z), Vector3(0.6, 4.0, 1.7), muro)
			# la antorcha, del lado de la cámara
			var a := (load("res://escenas/antorcha.tscn") as PackedScene).instantiate() as Antorcha
			a.energia = 1.15
			a.scale = Vector3.ONE * 2.6
			a.position = Vector3(x - 0.34 * s, 2.62, z + 0.52)
			sala.add_child(a)
			var luz := a.get_node("Luz") as OmniLight3D
			luz.omni_range = 6.0
			luz.omni_attenuation = 1.2
			luz.shadow_enabled = false      # la copa cortaba la luz en la columna con un borde duro
			var copa := CylinderMesh.new()
			copa.height = 0.34
			copa.top_radius = 0.13
			copa.bottom_radius = 0.035
			_pieza(sala, copa, a.position - Vector3(0, 0.13, 0), oro)
			_caja(sala, a.position + Vector3(0.10 * s, -0.22, -0.14), Vector3(0.05, 0.05, 0.34), oro)
			# el estandarte, colgado de la viga y mirando a la cámara: los de adelante, del lado de afuera, que en el medio los tapa la tabla y asoman cortados bajo el título
			var cuelga := Vector3((4.95 if k < 2 else LADO - 1.42) * s, 5.88 if k > 1 else 5.5, z - 0.1)
			var tela := PlaneMesh.new()
			tela.orientation = PlaneMesh.FACE_Z
			tela.size = Vector2(1.16, 2.9)
			tela.subdivide_width = 24
			tela.subdivide_depth = 40
			var de := ShaderMaterial.new()
			de.shader = Shader.new()
			de.shader.code = ESTANDARTE
			de.set_shader_parameter("campo", Color(Reino.COLORES[1 + (k * 2 + int(s > 0.0)) % 7]))
			de.set_shader_parameter("fase", k * 1.7 + s)
			_pieza(sala, tela, cuelga - Vector3(0, 1.43, 0), de)
			_caja(sala, cuelga, Vector3(1.34, 0.06, 0.06), oro)
			# y la guardia
			var g := ser(72, RAZAS[(k * 2 + int(s > 0.0)) % 10], prado + (Vector2(3.05 * s, z + 0.95) if k == 0 else Vector2((LADO - 0.92) * s, z + 0.35)), -26.0 * s, {"reino": 1 + (k * 2 + int(s > 0.0)) % 7})
			g.pisa = g.ahora
			g.piso = PISO
	var ambiente := Environment.new()
	ambiente.background_mode = Environment.BG_COLOR
	ambiente.background_color = Color(1.0, 0.80, 0.52)
	ambiente.background_energy_multiplier = 1.1
	ambiente.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ambiente.ambient_light_color = Color(0.50, 0.56, 0.78)
	ambiente.ambient_light_energy = 0.26
	ambiente.tonemap_mode = Environment.TONE_MAPPER_ACES
	ambiente.tonemap_exposure = 0.8
	ambiente.ssao_enabled = true
	ambiente.ssao_radius = 0.8
	ambiente.ssao_intensity = 2.5
	ambiente.ssr_enabled = true
	ambiente.glow_enabled = true
	ambiente.glow_intensity = 0.35
	ambiente.volumetric_fog_enabled = true
	ambiente.volumetric_fog_density = 0.007
	ambiente.volumetric_fog_albedo = Color(0.95, 0.86, 0.74)
	ambiente.volumetric_fog_length = 40.0
	camara.environment = ambiente
	domo.visible = false
	var era := p.sol.global_transform
	var energia := p.sol.light_energy
	p.sol.look_at_from_position(Vector3.ZERO, Vector3(0.80, -0.62, -0.28))      # de costado, por las ventanas
	p.sol.light_energy = 2.2
	p.sol.light_volumetric_fog_energy = 1.6
	await foto(Vector3(prado.x, PISO + 2.45, prado.y), 6.9, 0.0, -1.0, archivo, 46.0)
	p.sol.global_transform = era
	p.sol.light_energy = energia
	p.sol.light_volumetric_fog_energy = 1.0
	camara.environment = null
	Antorcha.noche = 0.0
	domo.visible = true
	sala.queue_free()


const ESTANDARTE := """shader_type spatial;
render_mode cull_disabled;
uniform vec3 campo : source_color; uniform float fase;
float pliegue(vec2 u) { return sin(u.x * 17.0 + fase + u.y * 1.3) * 0.5 + sin(u.x * 8.0 - fase * 1.7 + u.y * 2.1) * 0.7; }
void vertex() { VERTEX.z += pliegue(UV) * 0.045 * (0.3 + 0.7 * UV.y); NORMAL = normalize(vec3(-(pliegue(UV + vec2(0.01, 0.0)) - pliegue(UV)) * 0.045 / 0.0116, 0.0, 1.0)); }
float caja(vec2 p, vec2 b) { vec2 d = abs(p) - b; return max(d.x, d.y); }
void fragment() {
	vec2 u = vec2(UV.x - 0.5, (UV.y - 0.5) * 2.5);      // el ancho vale 1
	float borde = 1.25 - 0.36 * (1.0 - abs(u.x) * 2.0) * -1.0 - 0.36;      // termina en dos puntas
	if (u.y > borde) discard;
	float orla = min(min(0.5 - abs(u.x), u.y + 1.25), (borde - u.y) * 0.8);
	vec2 q = u - vec2(0.0, -0.10);
	float c = caja(q - vec2(0.0, 0.20), vec2(0.27, 0.045));      // la corona: la banda, cinco puntas y sus perlas
	for (int k = -2; k <= 2; k++) {
		float x = float(k) * 0.125, alto = 0.27 + (k == 0 ? 0.09 : k == -2 || k == 2 ? 0.02 : -0.04);
		vec2 r = q - vec2(x * 1.10, 0.13);
		c = min(c, max(abs(r.x) - 0.066 * (1.0 + r.y / alto), max(r.y - 0.02, -r.y - alto)));
		c = min(c, length(r - vec2(0.0, -alto - 0.012)) - 0.030);
	}
	float hay = max(smoothstep(0.004, -0.004, c), smoothstep(0.012, 0.018, orla) * smoothstep(0.066, 0.060, orla));
	float trama = 0.92 + 0.08 * sin(UV.x * 420.0) * sin(UV.y * 1000.0);
	ALBEDO = mix(campo * 0.75, vec3(0.86, 0.58, 0.18), hay) * trama;
	METALLIC = hay * 0.55; ROUGHNESS = mix(0.9, 0.42, hay);
}"""


# Una piedra o una pintura de los menús o del terreno, que se repite sin costuras sobre cualquier forma
static func _material(cual: String, tono: Color, cada: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://arte/" + cual)
	m.albedo_color = tono
	m.normal_enabled = true
	m.normal_texture = load("res://arte/terreno/risco_arido_normal.jpg")
	m.normal_scale = 0.35
	m.roughness = 0.72
	m.uv1_triplanar = true
	m.uv1_scale = Vector3.ONE * cada
	return m


static func _pieza(en_que: Node3D, malla: Mesh, donde: Vector3, de: Material) -> void:
	var n := MeshInstance3D.new()
	n.mesh = malla
	n.material_override = de
	n.position = donde
	en_que.add_child(n)


static func _caja(en_que: Node3D, donde: Vector3, lados: Vector3, de: Material) -> void:
	var b := BoxMesh.new()
	b.size = lados
	_pieza(en_que, b, donde, de)


# Un fuste acanalado, apenas más fino arriba
static func _columna(radio: float, alto: float, canales: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var vueltas := canales * 8
	var punto := func(k: int, y: float) -> Vector3:
		var a := TAU * k / vueltas
		var r := (radio - 0.045 * pow(absf(sin(a * canales / 2.0)), 0.7)) * (1.0 - 0.13 * y * y)
		return Vector3(cos(a) * r, y * alto, sin(a) * r)
	for j in 12:
		for k in vueltas:
			var a: Vector3 = punto.call(k, j / 12.0)
			var b: Vector3 = punto.call(k + 1, j / 12.0)
			var c: Vector3 = punto.call(k + 1, (j + 1) / 12.0)
			var d: Vector3 = punto.call(k, (j + 1) / 12.0)
			for v: Vector3 in [a, b, c, a, c, d]:
				st.add_vertex(v)
	st.index()
	st.generate_normals()
	return st.commit()


# La avenida: las sedes de seis naciones a los dos lados, al caer el sol, y la guardia formada
func _salon_de_las_sedes(archivo: String) -> void:
	cielo("tarde", 33)
	pisar(Rect2i(Vector2i(prado + Vector2.ONE * Mapa3D.MITAD) - Vector2i(1, 16), Vector2i(3, 22)))
	var de := [[3, 9], [8, 7], [5, 6]]
	for fila in 3:
		for lado in 2:
			edificio(1, de[fila][lado], 0, prado + Vector2(-5.4 if lado == 0 else 5.4, -2.0 - fila * 5.5), {"reino": [1, 6, 3, 2, 5, 4][fila * 2 + lado]})
	for k in 9:
		for s: float in [-1.0, 1.0]:
			ser(72, RAZAS[(k * 2 + int(s > 0.0)) % 10], prado + Vector2(2.9 * s, 1.9 - k * 1.35), -70.0 * s, {"reino": 1 + k % 7})
	await foto(en(prado + Vector2(0, -1.0), 1.75), 6.3, 0.0, 6.0, archivo, 40.0)


# Dos dioses en el cielo, uno de cada lado, y el mundo abajo. Una foto por forma de pantalla: con la tabla en el medio, en 4:3 queda la mitad de costado que en 16:9,
# y cada dios tiene que entrar entero en el suyo. LaminasMenu.del_salon() elige la que va
const PLACAS := 593.0          # lo que ocupa la tabla de los 600 de alto: MenuSalon
## Hacia dónde mira, cuánto ocupa en casilleros, de ancho y de alto, y dónde le queda el medio
const EN_EL_CIELO := {21: [22.0, Vector2(2.65, 3.1), Vector2(-0.38, -0.15)], 18: [-50.0, Vector2(4.0, 3.0), Vector2(0, 0)], 19: [-50.0, Vector2(2.95, 2.8), Vector2(0.06, -0.6)],
	22: [-50.0, Vector2(4.0, 3.0), Vector2(0, 0)], 23: [-50.0, Vector2(4.0, 3.0), Vector2(0, 0)]}


func _salon_de_los_dioses(cual: int) -> void:
	const CAMPO := 38.0
	const ALTO := 9.0
	var forma := get_viewport().get_visible_rect().size.aspect()
	var archivo := "salon"
	for q: String in LaminasMenu.DEL_SALON:
		if absf(LaminasMenu.DEL_SALON[q] - forma) < absf(LaminasMenu.DEL_SALON[archivo] - forma):
			archivo = q
	cielo("gloria", 12)
	var lugar := prados[int(p.argumentos.get("lugar", "1"))]
	var mira := en(lugar + Vector2(0, -4.0), 7.0)
	var inclina := -6.3      # con el horizonte más arriba, entre placa y placa asoman puntas de torres
	var tan_ := tan(deg_to_rad(CAMPO / 2.0))
	var ojo := Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-inclina)), mira + Vector3(0, sin(deg_to_rad(inclina)), cos(deg_to_rad(inclina))) * ALTO / 2.0 / tan_)
	var costado := (600.0 * forma - PLACAS) / 2.0
	for lado: int in [-1, 1]:
		var tipo := 21 if lado < 0 else cual
		var q: Array = EN_EL_CIELO[tipo]
		var mide: float = minf((costado - 26.0) / q[1].x, 330.0 / q[1].y)      # cuánto se ve un casillero, para que entre a lo ancho y a lo alto
		var lejos := 300.0 / tan_ / mide
		var donde := ojo * Vector3(lado * (PLACAS + costado) / 2.0 / mide - q[2].x, 10.0 / mide - q[2].y, -lejos)
		var d := ser(71, tipo, Vector2(donde.x, donde.z), q[0], {"reino": 1, "azar": 0.31})
		d.pisa = d.ahora
		d.piso = donde.y - Entidades3D.VUELO - d.tropa.alto / 2.0
	var frente := DirectionalLight3D.new()      # de adelante y de arriba, tibia: que se les vean la cara y las manos
	frente.light_color = Color(1.0, 0.90, 0.76)
	frente.light_energy = 0.9
	p.add_child(frente)
	frente.look_at_from_position(Vector3.ZERO, Vector3(0.25, -0.45, -1.0))
	await foto(mira, ALTO, 0.0, inclina, archivo + str(p.argumentos.get("mas", "")), CAMPO)
	frente.queue_free()


# Ganar: la sede de su gente, su dios en el cielo, y su rey con la tropa que festeja. Perder: su fuerte en llamas y los suyos caídos
func _el_final(raza: int) -> void:
	_vaciar()
	cielo("tarde" if raza else "tormenta", 230 + raza)
	if raza == 0:
		edificio(5, 0, 1, prado + Vector2(0.5, -2.5), {"reino": 1, "vida": 12})
		for k in 26:
			var a := fmod(k * 0.61803, 1.0) * 9.0 - 4.5
			ser(72, 1, prado + Vector2(a, -0.2 + fmod(k * 0.38, 1.0) * 2.4), k * 77.0, {"accion": 8, "cuadro": 60, "reino": 1})
		for k in 9:
			ser(72, 6, prado + Vector2(-3.4 + k * 0.85, 3.6 + 0.3 * (k % 2)), 180.0 + 10.0 * sin(k * 2.1), {"reino": 7, "aspecto": 1 if k == 4 else 0})
		await foto(en(prado + Vector2(0, 0.5), 1.35), 4.3, 8.0, 7.0, "final0", 34.0)
		return
	edificio(1, raza, 0, prado + Vector2(-0.8, -4.0), {"reino": 1})
	# su rey, de frente entre dos generales, y la tropa que le abre un pasillo para que se lo vea
	for k in 3:
		ser(72, raza, prado + Vector2(0.25 + (k - 1) * 0.85, -0.7 - 0.3 * absf(k - 1.0)), [18.0, 4.0, -18.0][k], {"reino": 1, "aspecto": 2 if k == 1 else 1})
	for k in 40:
		var fila := k / 10
		ser(72, raza, prado + Vector2((k % 10 - 4.5) * 0.82 + (1.0 if k % 10 > 4 else -0.6) + (fila % 2) * 0.2, 0.4 + fila * 0.85), 176.0 + 14.0 * sin(k * 2.3), {"reino": 1, "accion": 5, "golpe": 2 + k % 4})
	ser(71, DE_CADA_RAZA[raza], prado + Vector2(3.0, -4.6), -14.0, {"reino": 1})
	await foto(en(prado + Vector2(0.4, -1.5), 1.9), 5.4, 0.0, 3.0, "final%d" % raza, 36.0)


# El mismo caído, siete veces: cada uno más viejo que el de al lado. Con --pasos=0,0.3,... los que se digan, y con --inclina, desde qué altura
func _los_restos(que: PackedStringArray) -> void:
	_vaciar()
	e.sangre._olvidar()
	cielo("claro", 7)
	var pasos := (p.argumentos.get("pasos", "0,0.17,0.31,0.44,0.57,0.72,0.87") as String).split_floats(",")
	var ancho := float(que[4]) if que.size() > 4 else 1.7
	var clase := int(que[1])
	if clase == 83:                          # un barco se hunde: cada uno, un cuadro y medio de 1997 después que el de al lado
		for k in pasos.size():
			ser(83, int(que[2]), mar + Vector2((k - (pasos.size() - 1) / 2.0) * ancho, 0.0), 58.0, {"accion": 8, "cuadro": 1 + roundi(k * 14.0 / pasos.size()), "reino": 1})
		await foto(en(mar, 0.3), pasos.size() * ancho / get_viewport().get_visible_rect().size.aspect(), 0.0, 30.0, "restos_83_%s_0" % que[2], 20.0)
		return
	pisar(Rect2i(Vector2i(prado + Vector2.ONE * Mapa3D.MITAD) - Vector2i(7, 1), Vector2i(15, 3)))
	var puestos: Array[Entidades3D.Ser] = []
	for k in pasos.size():
		var s := ser(clase, int(que[2]), prado + Vector2((k - (pasos.size() - 1) / 2.0) * ancho, 0.35), float(p.argumentos.get("rumbo", "25")), {"accion": 8, "cuadro": 60, "reino": 1 + k % 7 if p.argumentos.has("colores") else 1, "aspecto": int(que[3]) if que.size() > 3 else 0, "azar": 0.31})
		s.sangro = Sangre3D.sangra(clase, s.tipo)
		s.falta = 1.0 if clase == 72 else 0.0
		puestos.append(s)
	var mira := en(prado, 0.05)
	for k in 40:
		e.dibujar(1.0, 1.0 / 30.0, 0.4, camara, mira, 60.0)
	for k in puestos.size() if not p.argumentos.has("antes") else 0:      # --antes: como los deja la caída, para comparar
		var s := puestos[k]
		s.tropa.cuantos = 0
		e._poner_ser(s, s.visto_en, 1.0, 1.0 / 30.0)
		e.restos.recibir(s.id, s.tropa, s.tropa.ultima_fila(), pasos[k] * e.restos.dura)
		e._seres.erase(s.id)
		if s.sangro and Tropa.con_sangre:
			e.sangre._charco(s)
			var fila: PackedFloat32Array = e.sangre._manchas[-1].fila
			fila[16] = e.sangre.reloj - pasos[k] * e.restos.dura
			e.sangre._manchas[-1].fila = fila
	e._en_pausa = true
	var aspecto := get_viewport().get_visible_rect().size.aspect()
	await foto(mira, pasos.size() * ancho / aspecto, 0.0, float(p.argumentos.get("inclina", "42")), "restos_%s_%s_%s" % [que[1], que[2], que[3] if que.size() > 3 else "0"], 20.0)
	e._en_pausa = false


# Cada escenario, en su mapa; las lecciones, con algo de lo que enseñan
func _carteles(cuales: String) -> void:
	var l := (p.sim.escenarios() if cuales == "escenarios" else p.sim.lecciones()).split("\n", false)
	for k in range(int(p.argumentos.get("desde", "1")) - 1, mini(int(p.argumentos.get("hasta_cual", "99")), l.size())):
		var clave := l[k].split("\t")[0]
		var archivo := "cartel_" + clave.get_file().get_basename().to_lower()
		if _esta(archivo):
			continue
		var c := p.sim.texto("cartel:" + clave.get_file().get_basename()).split("\t")
		var a_la_derecha := c.size() < 5 or (int(c[0]) + int(c[2])) / 2 > 379      # de qué lado va el nombre
		if archivo in COMPUESTOS and _otro_mapa:
			p.empezar(JSON.parse_string(p.argumentos.sim), int(p.argumentos.hasta))
			p.interfaz.visible = false
			p.niebla.visible = false
			camara.make_current()
			_otro_mapa = false
			puerto.clear()
			_empezo()
		if cuales == "lecciones" or archivo in COMPUESTOS:
			await _leccion(k, archivo, a_la_derecha)
			continue
		if not p.empezar({"escenario": clave}, 12):
			push_error("no empezó ", clave)
			continue
		_otro_mapa = true
		p.interfaz.visible = false
		p.niebla.visible = false
		camara.make_current()
		e = p.entidades
		cielo(["claro", "tarde"][k % 2], k)
		_exige = 0.2 if archivo in POCO_VISTO else 3.0 if archivo in DIFICILES else 1.0
		_con_agua = archivo in CON_AGUA
		var va := _encuadrar(a_la_derecha)
		_despejar(va, a_la_derecha)
		var nuevas := _realistas()
		for s: Entidades3D.Ser in e._seres.values():      # los generales y los reyes que andan por el mapa, hasta que tengan su figura nueva
			if s.clase == 72 and not s.tropa in nuevas:
				e._seres.erase(s.id)
		await foto(va[0], va[1], va[2], CARTEL_INCLINA, archivo, CARTEL_CAMPO)


# ---------- el encuadre de un cartel

# Lo que hay en el mapa, como cajas: [medio, medio lado, alto, cuánto vale, id]
func _cajas() -> Array:
	var r := []
	var mio := p.sim.estado().jugador as int
	for que: Array in [["e", p.sim.edificios(), Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_ID, Simulacion.EDIFICIO_REINO], ["p", p.sim.pueblos(), Simulacion.PUEBLO_CAMPOS, Simulacion.PUEBLO_ID, Simulacion.PUEBLO_REINO]]:
		for f in range(0, que[1].size(), que[2]):
			var x := Simulacion.EDIFICIO_X1 if que[0] == "e" else Simulacion.PUEBLO_X1
			var lado := Vector2(que[1][f + x + 2] - que[1][f + x] + 1, que[1][f + x + 3] - que[1][f + x + 1] + 1)
			var c := Vector2(que[1][f + x], que[1][f + x + 1]) + lado / 2.0 - Vector2.ONE * Mapa3D.MITAD
			var alto := 2.0
			if que[0] == "e":
				var de: Dictionary = e.ficha(que[1][f + Simulacion.EDIFICIO_TIPO], que[1][f + Simulacion.EDIFICIO_MODELO], e.etnia_de(que[1][f + que[3]], que[1][f + que[4]]))
				alto = maxf(de.get("alto", 1.5) + 0.6, {1: 3.3, 5: 3.1, 7: 3.0, 8: 2.9, 2: 2.4, 3: 2.4}.get(que[1][f + Simulacion.EDIFICIO_TIPO], 1.6))      # las torres, las banderas y lo que gira sobresalen
			r.append([Vector3(c.x, p.mapa.altura(c.x, c.y), c.y), lado / 2.0, alto, 1.6 if que[1][f + que[4]] == mio and mio else 1.0 if que[1][f + que[4]] else 0.6, que[1][f + que[3]]])
	return r


# Prueba muchos lugares y se queda con el que muestra más cosas enteras del lado libre, sin árboles abajo del nombre, y nunca el borde
# del mapa ni lo que el jugador no exploró: de eso la simulación no dice nada, y ahí el suelo sale cortado en línea recta.
# Es la misma cuenta de foto(): devuelve [el punto que mira, lo alto, el giro]
func _encuadrar(a_la_derecha: bool) -> Array:
	var cajas := _cajas()
	_conocido = _lo_explorado()
	_cosas = p.sim.capa(Simulacion.CAPA_COSAS)
	var medio_y := tan(deg_to_rad(CARTEL_CAMPO / 2.0))
	var medio_x := medio_y * get_viewport().get_visible_rect().size.aspect()
	var vale := [-INF, []]
	var orden := cajas.duplicate()
	orden.sort_custom(func(a: Array, b: Array) -> bool: return a[3] > b[3])
	var probar := func(donde: Vector3, alto: float, giro: float, corre: float, lado: float) -> void:
		var de_costado := Basis(Vector3.UP, deg_to_rad(giro))
		var b := de_costado * Basis(Vector3.RIGHT, -deg_to_rad(CARTEL_INCLINA))
		var mira := donde + b.x * alto * medio_x / medio_y / 2.0 * lado * (1.0 if a_la_derecha else -1.0) + Vector3(0, 0.6, 0) + de_costado.z * alto * corre
		var ojo := mira + b.z * alto / 2.0 / medio_y
		var suma := -60.0 * _exige * _sin_conocer(ojo, b, medio_x, medio_y)
		if suma <= vale[0] - 10.0:
			return
		var suelo := _el_suelo(ojo, b, medio_x, medio_y, a_la_derecha)
		suma -= 5.0 * suelo.y
		if _con_agua:
			suma += 9.0 * minf(suelo.x, 0.45)
		for c: Array in cajas:
			if (c[0] as Vector3).distance_squared_to(donde) < 2500.0:
				suma += _se_ve_bien(c, ojo, b, medio_x, medio_y, a_la_derecha)
		if suma > vale[0]:
			vale[0] = suma
			vale[1] = [mira, alto, giro, donde, corre, lado]
	for blanco: Array in orden.slice(0, 40):
		for alto: float in [4.0, 5.0, 6.2]:
			for giro: float in [-30.0, 0.0, 30.0]:
				for corre: float in [-0.25, -0.1, 0.05]:
					for lado: float in [0.44, 0.60]:
						probar.call(blanco[0], alto, giro, corre, lado)
	for vez in 2:                          # y alrededor del mejor, más fino
		if vale[1]:
			var v: Array = vale[1]
			for alto: float in [-0.5, 0.0, 0.5]:
				for giro: float in [-14.0, 0.0, 14.0]:
					for corre: float in [-0.22, -0.1, 0.0, 0.1]:
						for lado: float in [-0.09, 0.0, 0.09]:
							probar.call(v[3], v[1] + alto / (vez + 1), v[2] + giro / (vez + 1), v[4] + corre / (vez + 1), v[5] + lado / (vez + 1))
	print("LAMINA encuadre %.1f %s" % vale)
	return vale[1] if vale[1] else [en(prado, 0.5), 5.2, 0.0]


# Los casilleros explorados, menos los del borde: ahí el suelo ya se mezcla con lo de al lado
func _lo_explorado() -> PackedByteArray:
	const L := Mapa3D.LADO
	var vista := p.sim.capa(Simulacion.CAPA_VISTA)
	for vez in 2:
		var menos := vista.duplicate()
		for y in L:
			for x in L:
				if x < 1 or y < 1 or x > L - 2 or y > L - 2 or not (vista[y * L + x - 1] and vista[y * L + x + 1] and vista[(y - 1) * L + x] and vista[(y + 1) * L + x]):
					menos[y * L + x] = 0
		vista = menos
	return vista


# Qué parte de la foto cae afuera del mapa o en lo que no se exploró
func _sin_conocer(ojo: Vector3, b: Basis, medio_x: float, medio_y: float) -> float:
	var mal := 0
	for j in 3:
		for k in 7:
			var rayo := b * Vector3((k / 3.0 - 1.0) * medio_x, (j - 1.0) * medio_y, -1.0)
			if rayo.y > -0.02:
				mal += 1
				continue
			var suelo := ojo + rayo * ((ojo.y - 0.2) / -rayo.y)
			var c := Vector2i((Vector2(suelo.x, suelo.z) + Vector2.ONE * Mapa3D.MITAD).floor())
			if not Rect2i(0, 0, Mapa3D.LADO, Mapa3D.LADO).has_point(c) or _conocido[c.y * Mapa3D.LADO + c.x] == 0:
				mal += 1
	return mal / 21.0


# Dónde cae una caja en la foto, de -1 a 1. Bien afuera, si está atrás de la cámara
func _en_la_foto(c: Array, ojo: Vector3, b: Basis, medio_x: float, medio_y: float) -> Rect2:
	var r := Rect2()
	for k in 8:
		var q: Vector3 = c[0] + Vector3(c[1].x * (1 if k & 1 else -1), c[2] if k & 2 else 0.0, c[1].y * (1 if k & 4 else -1)) - ojo
		q = q * b                          # a los ejes de la cámara
		if q.z > -0.5:
			return Rect2(9, 9, 0, 0)
		var va := Vector2(q.x / -q.z / medio_x, -q.y / -q.z / medio_y)
		r = Rect2(va, Vector2.ZERO) if k == 0 else r.expand(va)
	return r


# 1, entera y sin pisar el nombre; -1, cortada o abajo del nombre; 0, no se ve
func _como_queda(r: Rect2, a_la_derecha: bool) -> int:
	if not r.intersects(Rect2(-1, -1, 2, 2)):
		return 0
	return 1 if ENTRA.encloses(r) and not r.intersects(_el_nombre(a_la_derecha)) else -1


func _el_nombre(a_la_derecha: bool) -> Rect2:
	return Rect2(0.06 if a_la_derecha else -0.86, -0.85, 0.80, 1.7)


func _se_ve_bien(c: Array, ojo: Vector3, b: Basis, medio_x: float, medio_y: float, a_la_derecha: bool) -> float:
	var r := _en_la_foto(c, ojo, b, medio_x, medio_y)
	match _como_queda(r, a_la_derecha):
		1: return c[3] * clampf(r.get_area() * 14.0, 0.4, 1.5)
		-1: return -0.06                   # se la va a sacar: mejor si no hace falta
	return 0.0


# Lo que quedaría cortado por el borde o abajo del nombre se saca del mapa: es una foto, no la partida
func _despejar(va: Array, a_la_derecha: bool, inclina := CARTEL_INCLINA, y_seres := true) -> void:
	var medio_y := tan(deg_to_rad(CARTEL_CAMPO / 2.0))
	var medio_x := medio_y * get_viewport().get_visible_rect().size.aspect()
	var b := Basis(Vector3.UP, deg_to_rad(va[2])) * Basis(Vector3.RIGHT, -deg_to_rad(inclina))
	var ojo: Vector3 = va[0] + b.z * (va[1] as float) / 2.0 / medio_y
	var fuera := 0
	for c: Array in _cajas():
		if e._obras.has(c[4]) and _como_queda(_en_la_foto(c, ojo, b, medio_x, medio_y), a_la_derecha) < 0:
			e._demoler(c[4])
			fuera += 1
	for id: int in e._seres.keys() if y_seres else []:
		var s: Entidades3D.Ser = e._seres[id]
		var grande := 1.3 if s.clase == 83 else 0.6
		var alto := 2.4 if s.clase == 83 else 1.4
		if s.movil == 65:
			alto += Entidades3D.VUELO
		if _como_queda(_en_la_foto([en(s.ahora, 0.0), Vector2.ONE * grande, alto], ojo, b, medio_x, medio_y), a_la_derecha) < 0:
			e._seres.erase(id)
			fuera += 1
	e._efectos = PackedInt32Array()        # ni un tornado
	print("LAMINA saca %d" % fuera)


# De cada punto de una cuadrícula de la foto, qué hay en el suelo: [cuánto es agua, cuánto del lugar del nombre son árboles]
func _el_suelo(ojo: Vector3, b: Basis, medio_x: float, medio_y: float, a_la_derecha: bool) -> Vector2:
	var agua := 0
	var arboles := 0
	var del_nombre := 0
	for j in 5:
		for k in 15:
			var q := Vector2(k / 7.0 - 1.0, j / 2.0 - 1.0) * 0.94
			var rayo := b * Vector3(q.x * medio_x, -q.y * medio_y, -1.0)
			if rayo.y > -0.02:
				continue
			var suelo := ojo + rayo * ((ojo.y - 0.2) / -rayo.y)
			var c := Vector2i((Vector2(suelo.x, suelo.z) + Vector2.ONE * Mapa3D.MITAD).floor())
			if not Rect2i(0, 0, Mapa3D.LADO, Mapa3D.LADO).has_point(c):
				continue
			agua += int(p.mapa.altura(suelo.x, suelo.z) < Mapa3D.AGUA)
			if _el_nombre(a_la_derecha).has_point(q):
				del_nombre += 1
				arboles += int(_cosas[c.y * Mapa3D.LADO + c.x] & 15 == 2)
	return Vector2(agua / 75.0, float(arboles) / maxf(del_nombre, 1.0))


# ---------- las lecciones

# Cada uno con su figura (Gente.ASPECTOS): 0 soldado, 1 general, 2 rey, 3 aldeano, 4 constructor, 5 minero, 6 obrero, 7 científico

# Cada una con lo que enseña, puesto en un prado o en el mar. Las medidas, en casilleros desde el medio del grupo: x para el lado del nombre, z hacia la cámara
func _leccion(k: int, archivo: String, a_la_derecha: bool) -> void:
	_vaciar()
	cielo(["claro", "dia", "tarde"][k % 3], 300 + k)
	var s := 1.0 if a_la_derecha else -1.0
	var en_el_mar := archivo in ["cartel_5bas_nav", "cartel_6seatrad"]
	var alto := 5.2 if archivo in ALTOS else 4.4
	var c: Vector2 = mar if en_el_mar else prados[k % prados.size()]
	var alla := 90.0 * s           # mirando para el lado del nombre
	match archivo:
		"cartel_1bas_mil":
			edificio(5, 0, 1, c + Vector2(-3.0 * s, -0.8))
			for q in 12:
				ser(72, 1, c + Vector2((0.6 + q % 4 * 0.95) * s, -0.9 + q / 4 * 0.95), alla, {"accion": 3})
			ser(72, 1, c + Vector2(4.6 * s, 0.05), alla, {"aspecto": 1, "accion": 3})
		"cartel_2bas_eco":
			edificio(6, 0, 1, c + Vector2(-3.4 * s, -0.9))
			edificio(2, 0, 1, c + Vector2(0.4 * s, -0.9))
			for q in 5:
				ser(72, 1, c + Vector2((-1.6 + q * 1.25) * s, 1.45 + 0.25 * (q % 2)), alla, {"aspecto": 5 if q < 3 else 6, "accion": 3})
			ser(67, 8, c + Vector2(3.6 * s, 0.2), alla)
		"cartel_2b_trade":
			edificio(4, 0, 1, c + Vector2(-3.0 * s, -0.5))
			for q in 3:
				ser(67, 8, c + Vector2((0.3 + q * 1.9) * s, 0.2 + 0.7 * (q % 2)), alla)
			ser(72, 1, c + Vector2(-0.6 * s, 1.3), alla, {"aspecto": 3})
		"cartel_loyalty":              # el rey, dos generales y su gente alrededor
			ser(72, 1, c + Vector2(0, -0.2), 0.0, {"aspecto": 2})
			ser(72, 1, c + Vector2(-0.9, -0.5), 10.0, {"aspecto": 1})
			ser(72, 1, c + Vector2(0.9, -0.5), -10.0, {"aspecto": 1})
			for q in 16:
				var a := deg_to_rad(-200.0 + q * 27.0)
				var cual := Vector2(cos(a) * (2.5 + 0.35 * (q % 2)), sin(a) * (1.35 + 0.2 * (q % 2)) - 0.1)
				ser(72, 1, c + cual, rad_to_deg(atan2(-cual.x, -cual.y)), {"aspecto": 3})
			edificio(5, 0, 1, c + Vector2(-4.6 * s, -1.6))
		"cartel_7mercena":
			edificio(3, 0, 1, c + Vector2(-3.0 * s, -0.7))
			for q in 6:
				ser(72, [4, 7, 5, 10, 3, 9][q], c + Vector2((-0.3 + q * 0.95) * s, 0.9 + 0.35 * (q % 2)), 20.0 * s, {"reino": 0, "accion": 1})
		"cartel_3researc":
			alto = 5.2
			edificio(7, 0, 1, c + Vector2(-2.0 * s, -0.3))
			for q in 5:
				ser(72, 1, c + Vector2((0.2 + q * 0.95) * s, 1.0 + 0.3 * (q % 2)), [30.0, -60.0, 70.0, -20.0, -80.0][q], {"aspecto": 7})
		"cartel_4weapons":
			edificio(8, 0, 1, c + Vector2(-3.9 * s, -0.7))
			for q in 5:
				ser(87, [9, 10, 12, 11, 44][q], c + Vector2((-1.3 + q * 1.55) * s, 0.9 - 0.8 * (q % 2)), alla * 0.72)
		"cartel_5bas_nav":
			for q: Array in [[17, -3.2, 0.1], [16, -0.6, -1.2], [16, 0.4, 1.0], [15, 2.6, -0.2]]:
				ser(83, q[0], c + Vector2(q[1] * s, q[2]), alla * 0.8, {"accion": 3})
		"cartel_6seatrad":
			for q: Array in [[14, -3.6, -0.5], [14, -1.4, 0.9], [14, 0.6, -0.9], [14, 2.7, 0.5]]:
				ser(83, q[0], c + Vector2(q[1] * s, q[2]), alla * 0.8, {"accion": 3, "reino": 5})
		"cartel_10captur":             # un pueblo ajeno que no aguanta más
			edificio(5, 0, 7, c + Vector2(-2.9 * s, -0.7), {"reino": 2, "vida": 30})
			for q in 15:
				ser(72, 1, c + Vector2((0.0 + q % 5 * 0.95) * s, -1.0 + q / 5 * 1.0), -alla, {"accion": 5, "golpe": 1 + q % 4})
		"cartel_8fryhtan":
			edificio(10, 27, 0, c + Vector2(-3.6 * s, -0.8), {"reino": 0})
			for q in 4:
				ser(77, [27, 27, 33, 28][q], c + Vector2((-1.0 + q * 0.95) * s, 0.7 - 0.9 * (q % 2)), alla, {"reino": 0, "accion": 5, "golpe": 2 + q})
			for q in 5:
				ser(72, 1, c + Vector2((3.5 + 0.7 * (q % 2)) * s, -1.3 + q * 0.65), -alla, {"accion": 5, "golpe": 1 + q % 4})
		"cartel_9seatpow":
			alto = 5.4
			edificio(1, 3, 0, c + Vector2(-2.0 * s, -0.5))
			for q in 6:
				ser(72, 3, c + Vector2((0.9 + q * 0.75) * s, 1.0 + 0.4 * (q % 2)), -alla, {"aspecto": 1 if q == 2 else 3})
		"cartel_ftfrautn":
			edificio(5, 0, 3, c + Vector2(-3.4 * s, -0.8), {"reino": 5})
			for q in 8:
				ser(72, 3, c + Vector2((-0.6 + q % 4 * 0.85) * s, -0.6 + q / 4 * 1.0), alla, {"reino": 5, "accion": 3})
			edificio(10, 28, 0, c + Vector2(4.4 * s, -1.0), {"reino": 0})
		"cartel_kukulcns":
			alto = 5.4
			edificio(1, 2, 0, c + Vector2(-2.9 * s, -0.6), {"reino": 6})
			for q in 9:
				ser(72, 2, c + Vector2((0.2 + q % 5 * 0.95) * s, 0.1 + q / 5 * 1.1), -alla, {"reino": 6, "aspecto": 1 if q == 2 else 0 if q < 5 else 3})
		"cartel_norman":               # el lugar que falta en la fila es para que se vea el camello del mercado
			edificio(5, 0, 1, c + Vector2(-3.4 * s, -0.8), {"reino": 2})
			edificio(4, 0, 1, c + Vector2(1.2 * s, -1.0), {"reino": 2})
			for q in 6:
				ser(72, 1, c + Vector2((-1.2 + q * 0.95 + (0.95 if q > 3 else 0.0)) * s, 1.2 + 0.25 * (q % 2)), alla, {"reino": 2, "aspecto": 1 if q == 4 else 3 if q % 2 else 0, "accion": 3})
		"cartel_desbow":               # los arqueros persas y sus fuertes, que son seis
			for q in 3:
				edificio(5, 0, 5, c + Vector2((-4.4 + q * 3.6) * s, -0.8 - 0.4 * (q % 2)), {"reino": 1})
		"cartel_spying":               # el que sobra entre los de al lado
			edificio(5, 0, 7, c + Vector2(-3.0 * s, -0.7), {"reino": 2})
			for q in 4:
				ser(72, 7, c + Vector2((-0.6 + q * 0.95) * s, -0.4), 0.0, {"reino": 2})
			ser(72, 1, c + Vector2(4.4 * s, 1.0), -alla * 0.9, {"aspecto": 3, "reino": 1})
	var ancho := alto * get_viewport().get_visible_rect().size.aspect()
	var mira := en(c + Vector2(ancho * 0.235 * s, 0.0), alto * 0.25)
	_despejar([mira, alto, 0.0], a_la_derecha, 20.0, false)      # el pueblo de al lado
	await foto(mira, alto, 0.0, 20.0, archivo, CARTEL_CAMPO)
