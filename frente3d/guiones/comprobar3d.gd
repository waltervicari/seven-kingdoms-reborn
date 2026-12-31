# Las pruebas de partida3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends Node


## Un lugar del mapa que valga la pena mirar, en casilleros: "pelea", "pueblo", "fuerte", "obra", "mina", "fabrica", "mercado"; o el nombre
## de una unidad que no es gente (Unidades.NOMBRES): el lugar donde hay más de ésas.
static func buscar(p: Partida3D, que: String) -> Vector2:
	var sim := p.sim
	var e := sim.edificios()
	var u := sim.unidades()
	var t := sim.pueblos()
	var donde := Vector2.ZERO
	match que:
		"pelea":
			return _amontonadas(u, func(i: int) -> bool: return u[i + Simulacion.UNIDAD_ACCION] == 5)
		"fuerte":
			for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
				if e[i + Simulacion.EDIFICIO_TIPO] == 5 and not e[i + Simulacion.EDIFICIO_EN_OBRA]:
					return Vector2(e[i + Simulacion.EDIFICIO_X1] + 1.5, e[i + Simulacion.EDIFICIO_Y1] + 1.5)
		"obra":
			for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
				if e[i + Simulacion.EDIFICIO_EN_OBRA] and e[i + Simulacion.EDIFICIO_TIPO] != 5:
					return Vector2(e[i + Simulacion.EDIFICIO_X1] + 1.5, e[i + Simulacion.EDIFICIO_Y1] + 1.5)
		"mina", "fabrica", "mercado":      # el que más mercadería muestra
			var mejor := 0
			for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
				if e[i + Simulacion.EDIFICIO_TIPO] == {"mina": 6, "fabrica": 2, "mercado": 4}.get(que):
					var bultos: int = Mercaderia3D.de_la_foto(e, i).reduce(func(suma: int, q: Array) -> int: return suma + q[1], 0)
					if bultos > mejor:
						mejor = bultos
						donde = Vector2(e[i + Simulacion.EDIFICIO_X1] + 1.5, e[i + Simulacion.EDIFICIO_Y1] + 1.5)
			if mejor:
				return donde
		"posada", "torre", "guerra", "puerto":
			for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
				if e[i + Simulacion.EDIFICIO_TIPO] == {"posada": 3, "torre": 7, "guerra": 8, "puerto": 9}.get(que) and not e[i + Simulacion.EDIFICIO_EN_OBRA]:
					return Vector2(e[i + Simulacion.EDIFICIO_X1] + 1.5, e[i + Simulacion.EDIFICIO_Y1] + 1.5)
		"pueblo":
			var mejor := -1
			for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
				var v := t[i + Simulacion.PUEBLO_POBLACION] + (100 if t[i + Simulacion.PUEBLO_PROPIO] else 0) + (50 if p.mapa.vegetacion.con_casas.has(t[i + Simulacion.PUEBLO_RAZA]) else 0) + (20 if t[i + Simulacion.PUEBLO_REINO] else 0)
				if v > mejor:
					mejor = v
					que = "%d,%d" % [t[i + Simulacion.PUEBLO_X1] + 2, t[i + Simulacion.PUEBLO_Y1] + 2]
			if mejor >= 0:
				return Vector2(float(que.get_slice(",", 0)), float(que.get_slice(",", 1)))
	if que.begins_with("pueblo:"):           # pueblo:china, el que tiene más gente
		var suyo := Vector2.INF
		var hay := -1
		for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
			if t[i + Simulacion.PUEBLO_RAZA] == Gente.ETNIAS.find(que.get_slice(":", 1)) and t[i + Simulacion.PUEBLO_POBLACION] > hay:
				hay = t[i + Simulacion.PUEBLO_POBLACION]
				suyo = Vector2(t[i + Simulacion.PUEBLO_X1] + 2, t[i + Simulacion.PUEBLO_Y1] + 2)
		if suyo != Vector2.INF:
			return suyo
	var tipo: Variant = Unidades.NOMBRES.find_key(que)
	if tipo:
		return _amontonadas(u, func(i: int) -> bool: return u[i + Simulacion.UNIDAD_TIPO] == tipo)
	if que == "quienes":                     # cuántos hay afuera de cada etnia y aspecto, para saber qué semilla mirar con gente:ETNIA:ASPECTO
		var son := {}
		for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
			if u[i + Simulacion.UNIDAD_CLASE] == 72:
				var k := "%s:%s" % [Gente.ETNIAS[u[i + Simulacion.UNIDAD_RAZA]], Gente.ASPECTOS[Gente.aspecto(u, i)]]
				son[k] = son.get(k, 0) + 1
		push_warning("quienes: ", son)
	if que.begins_with("gente:"):             # gente:normanda:aldeano, donde haya más de ésos afuera
		var raza := Gente.ETNIAS.find(que.get_slice(":", 1))
		var cual := Gente.ASPECTOS.find(que.get_slice(":", 2))
		var es := func(i: int) -> bool: return u[i + Simulacion.UNIDAD_CLASE] == 72 and u[i + Simulacion.UNIDAD_RAZA] == raza and (cual < 0 or Gente.aspecto(u, i) == cual)
		push_warning("%s: %d afuera" % [que, range(0, u.size(), Simulacion.UNIDAD_CAMPOS).filter(es).size()])      # con 0, la foto es de cualquier lado
		return _amontonadas(u, es)
	return _amontonadas(u, func(_i: int) -> bool: return true)


# El medio del lugar de 9x9 con más unidades de las que cumplen.
static func _amontonadas(u: PackedInt32Array, cumple: Callable) -> Vector2:
	var cuenta := {}
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if not cumple.call(i):
			continue
		var c := Vector2i(u[i + Simulacion.UNIDAD_X] / 32, u[i + Simulacion.UNIDAD_Y] / 32)
		for a in range(-4, 5):
			for b in range(-4, 5):
				var k := c + Vector2i(a, b)
				cuenta[k] = cuenta.get(k, 0.0) + 1.0 - 0.01 * (absi(a) + absi(b))
	var mejor := Vector2i(100, 100)
	for k in cuenta:
		if cuenta[k] > cuenta.get(mejor, 0.0):
			mejor = k
	return Vector2(mejor) + Vector2(0.5, 0.5)


# ---------- las pruebas: --prueba=mapa | saltos | entera | cenital | lugares | orilla | apuro | costuras | sonido | oido | frenado | pantalla | edificios | obra | aguante | memoria | pueblos | mercaderia | gente | unidades | campo | niveles | terrenos, y las de
# costo3d.gd: costo |
# barrido | procesador

const PX := 8                      # píxeles por casillero en la vista desde arriba

var p: Partida3D
var fallas := 0
var niebla_dibujada: Image


func _ready() -> void:
	p = get_parent()
	p.set_process(false)
	var r := {}
	match p.argumentos.prueba:
		"mapa": r = await _mapa()
		"saltos": r = await _saltos()
		"cenital": r = await _cenital(p.argumentos.salida)
		"entera": r = await _entera()
		"costo", "barrido", "procesador": r = await _costo()
		"lugares": r = await _lugares()
		"orilla": r = await _orilla()
		"apuro": r = await _apuro()
		"costuras": r = await _costuras()
		"sonido": r = _sonido()
		"oido": r = await _oido()
		"frenado": r = await _frenado()
		"pantalla": r = await load("res://guiones/probar_pantalla.gd").new(p).correr()
		"pueblos": r = await load("res://guiones/probar_pueblos.gd").new(p, _falla).correr()
		"edificios": r = await load("res://guiones/probar_edificios.gd").new(p, _falla).correr()
		"obra": r = await load("res://guiones/probar_obra.gd").new(p, _falla).correr()
		"aguante": r = await load("res://guiones/probar_aguante.gd").new(p, _falla).correr()
		"memoria": r = await load("res://guiones/probar_memoria.gd").new(p, _falla).correr()
		"mercaderia": r = load("res://guiones/probar_mercaderia.gd").new(p, _falla).correr()
		"gente": r = load("res://guiones/probar_gente.gd").new(p, _falla).correr()
		"unidades": r = load("res://guiones/probar_unidades.gd").new(p, _falla).correr()
		"pelea": r = load("res://guiones/probar_pelea.gd").new(p, _falla).correr()
		"ver_pelea": r = await load("res://guiones/ver_pelea.gd").new(p, _falla).correr()
		"mirar_restos": r = await load("res://guiones/mirar_restos.gd").new(p, _falla).correr()
		"mirar_fuego": r = await load("res://guiones/mirar_fuego.gd").new(p, _falla).correr()
		"batalla": r = await load("res://guiones/mirar_batalla.gd").new(p, _falla).correr()
		"rapido": r = await load("res://guiones/probar_rapido.gd").new(p, _falla).correr()
		"marcas": r = await load("res://guiones/probar_marcas.gd").new(p, _falla).correr()
		"campo": r = await load("res://guiones/probar_campo.gd").new(p, _falla).correr()
		"niveles": r = await load("res://guiones/probar_niveles.gd").new(p, _falla).correr()
		"terrenos": r = await load("res://guiones/probar_terrenos.gd").new(p, _falla).correr()
		_: r = {"error": "no conozco la prueba " + p.argumentos.prueba}
	r["fallas"] = fallas
	print("PRUEBA ", JSON.stringify(r))
	p.sonido.set_process(false)      # si no, en el cuadro siguiente toca lo que quedó pendiente, o pone otra música, y se sale con eso sonando
	p.sonido.callar()
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < 100:      # si se sale con algo sonando, Godot avisa que quedó memoria tomada
		await get_tree().process_frame
	Entidades3D.salir(get_tree(), 1 if fallas or r.has("error") else 0)


func _falla(que: String) -> void:
	fallas += 1
	if fallas <= 12:
		print("FALLA ", que)


## A toda velocidad lo que cambió se pone por turnos: lo que está en la pantalla no puede atrasarse más que unos cuadros, y al volver a velocidad normal, al
## pausar o al abrir el menú, en ese mismo cuadro tiene que estar todo como dice la simulación.
func _apuro() -> Dictionary:
	const ESPERA := 12                 # cuadros: medio segundo
	var r := {"pasos": p.pasos, "peor_espera": 0, "nuevos": 0}
	var donde := buscar(p, "pueblo") - Vector2.ONE * Mapa3D.MITAD
	p.camara.mirar(donde.x, donde.y)
	p.set_process(true)
	for como: String in ["al volver a velocidad normal", "en pausa", "con el menú"]:
		p.interfaz.menu.cerrar()
		p.velocidad = Partida3D.SIN_LIMITE
		var espera := {}               # id -> cuántos cuadros seguidos hace que no es lo que dice la simulación
		var habia := p.entidades._obras.keys()
		for cuadro in 200:
			await get_tree().process_frame
			for id: int in espera.keys():
				espera[id][0] = false
			for id: int in _atrasados():
				if p.entidades._en_la_pantalla(p.interfaz.indice.huella(id)):
					espera[id] = [true, espera.get(id, [true, 0])[1] + 1]
					r.peor_espera = maxi(r.peor_espera, espera[id][1])
			for id: int in espera.keys():
				if not espera[id][0]:
					espera.erase(id)
		if r.peor_espera > ESPERA:
			_falla("a toda velocidad, algo que está en la pantalla esperó %d cuadros" % r.peor_espera)
		match como:
			"en pausa": p.velocidad = 0
			"con el menú": p.interfaz.menu.abrir()
			_: p.velocidad = 12
		await get_tree().process_frame      # acá recién empieza un cuadro, con lo que hizo el anterior
		var mal := _atrasados()
		for id: int in p.entidades._obras:
			if not p.interfaz.indice.esta(id):
				mal.append(id)
		if mal:
			_falla("%s quedaron sin poner al día %s" % [como, mal])
		# la ruina que terminó de hundirse en este mismo cuadro ya no está, y el suelo la suelta en el que sigue: se compara con las que había al arreglarlo
		var ruinas := p.mapa.quedan.duplicate()
		p.mapa.quedan.assign(p.mapa._pisaban)
		if p.mapa._huellas != p.mapa._leer_huellas(p.sim):
			_falla("%s, el suelo no es el de lo que hay construido" % como)
		p.mapa.quedan.assign(ruinas)
		r.nuevos += p.entidades._obras.keys().filter(func(id: int) -> bool: return not id in habia).size()
	r.pasos = p.pasos - r.pasos
	if r.nuevos < 3:
		_falla("se construyeron %d cosas nada más: así esta prueba no dice nada" % r.nuevos)
	return r


# Los edificios y los pueblos que la escena no muestra como dice la última foto
func _atrasados() -> Array[int]:
	var mal: Array[int] = []
	var e := p.sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		var o: Dictionary = p.entidades._obras.get(e[i + Simulacion.EDIFICIO_ID], {})
		if not o or o.nodo == null and o.letrero == null or o.firma[0] != e[i + Simulacion.EDIFICIO_REINO] or o.firma[1] != e[i + Simulacion.EDIFICIO_EN_OBRA] or o.nodo and o.vida != e[i + Simulacion.EDIFICIO_VIDA]:
			mal.append(e[i + Simulacion.EDIFICIO_ID])
	var t := p.sim.pueblos()
	var l := p.sim.lugares()
	for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		var o: Dictionary = p.entidades._obras.get(t[i + Simulacion.PUEBLO_ID], {})
		var desde := t[i + Simulacion.PUEBLO_PRIMER_LUGAR] * Simulacion.LUGAR_CAMPOS
		if not o or t[i + Simulacion.PUEBLO_POBLACION] and o.lugares != l.slice(desde, desde + t[i + Simulacion.PUEBLO_LUGARES] * Simulacion.LUGAR_CAMPOS):
			mal.append(t[i + Simulacion.PUEBLO_ID])
	return mal


## Lo que se dibujó de verdad: el mapa desde arriba, con la altura de cada píxel, sacada de la profundidad que dejó la
## placa. No se le pregunta nada a Relieve ni a las capas. Sólo suelo y roca: lo demás se apaga. afuera: cuántos casilleros más, de cada lado.
func alturas_dibujadas(afuera := 0) -> Image:
	var apagados := []
	for g in ["pasto", "arboles", "arbustos", "piedras_sueltas", "flores", "agua", "construcciones", "marcadores", "tropa"]:
		for n in get_tree().get_nodes_in_group(g):
			if n.visible:
				n.visible = false
				apagados.append(n)
	for s in [p.mapa.vegetacion._sueltos, p.mapa.vegetacion._adornos]:       # piedras: comparten grupo con el acantilado
		for v in s.values():
			for n in v:
				if n.visible:
					n.visible = false
					apagados.append(n)
	p.niebla.visible = false
	niebla_dibujada = null
	# el detalle que se ve a la distancia de juego, en todo el mapa: la cámara de acá está lejos de todo
	var rangos := []
	for n: Node in p.mapa._suelos + p.mapa._afueras:
		var de_cerca: int = 0 if (n.get_child(0) as Node3D).visible else 1
		for k in n.get_child_count():
			var h := n.get_child(k) as MeshInstance3D
			rangos.append([h, h.visible, h.visibility_range_begin, h.visibility_range_end])
			h.visible = k == de_cerca
			h.visibility_range_begin = 0.0
			h.visibility_range_end = 0.0
	var v := SubViewport.new()
	v.size = Vector2i.ONE * (Mapa3D.LADO + 2 * afuera) * PX
	v.world_3d = p.get_world_3d()
	v.use_hdr_2d = true
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	var c := Camera3D.new()
	c.projection = Camera3D.PROJECTION_ORTHOGONAL
	c.size = Mapa3D.LADO + 2 * afuera
	c.near = 1.0
	c.far = 60.0
	c.rotation_degrees.x = -90
	c.position.y = 30.0
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	c.environment = e
	v.add_child(c)
	c.current = true
	var q := MeshInstance3D.new()
	q.mesh = QuadMesh.new()
	q.mesh.size = Vector2(2, 2)
	q.extra_cull_margin = 16384
	var m := ShaderMaterial.new()
	m.render_priority = 127
	m.shader = Shader.new()
	m.shader.code = """shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;
uniform sampler2D prof : hint_depth_texture, filter_nearest;
void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }
void fragment() {
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(prof, SCREEN_UV).r, 1.0);
	float y = (INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).y;
	ALBEDO = vec3(y * 0.1 + 0.5);
	ALPHA = 1.0;
}"""
	q.material_override = m
	c.add_child(q)
	for i in 6:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var foto := v.get_texture().get_image()
	# y con la niebla de verdad sobre un fondo blanco: qué casilleros tapa
	var blanco := ShaderMaterial.new()      # otro, y no el mismo con otro código: si Godot todavía lo está compilando en otro hilo, lo suelta desde ahí, y no puede
	blanco.render_priority = 100
	blanco.shader = Shader.new()
	blanco.shader.code = """shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;
void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }
void fragment() { ALBEDO = vec3(1.0); ALPHA = 1.0; }"""
	q.material_override = blanco
	var tapa := MeshInstance3D.new()
	tapa.mesh = q.mesh
	tapa.extra_cull_margin = 16384
	tapa.material_override = p.niebla.material_override
	c.add_child(tapa)
	for i in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	niebla_dibujada = v.get_texture().get_image()
	v.queue_free()
	for n in apagados:
		if is_instance_valid(n):         # entre un cuadro y otro se pudo ir: las plantas de un pueblo que cambió, una ruina
			n.visible = true
	for r in rangos:
		r[0].visible = r[1]
		r[0].visibility_range_begin = r[2]
		r[0].visibility_range_end = r[3]
	foto.convert(Image.FORMAT_RF)
	return foto


## El mapa entero desde arriba, tal cual se ve, para mirarlo al lado del minimapa del 2D.
func _cenital(ruta: String) -> Dictionary:
	p.alfa = 1.0
	p.entidades.todas = true
	p.dibujar(0.0, 0.0)
	var v := SubViewport.new()
	v.size = Vector2i.ONE * 1200
	v.world_3d = p.get_world_3d()
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	var c := Camera3D.new()
	c.projection = Camera3D.PROJECTION_ORTHOGONAL
	c.size = Mapa3D.LADO
	c.far = 90.0
	c.rotation_degrees.x = -90
	c.position.y = 60.0
	v.add_child(c)
	c.current = true
	for i in 8:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	return {"guardada": v.get_texture().get_image().save_png(ruta) == OK}


## Capturas de varios lugares en una sola corrida: --lugares="nombre=x,z,ancho,inclinación,giro;..." --carpeta=RUTA, en
## casilleros. En vez de x,z puede ir rampaN, pueblo, fuerte, pelea... Con el reloj de Godot fijo (--fixed-fps) y --fijo, dos
## corridas dan las mismas imágenes, bit a bit (menos el humo, que se sortea): así se comparan dos versiones. Con --ejemplo, los edificios que
## todavía no tienen modelo llevan el de cajas.
func _lugares() -> Dictionary:
	p.set_process(true)
	if p.argumentos.has("ejemplo"):
		load("res://guiones/probar_edificios.gd").con_ejemplo(p)
	DirAccess.make_dir_recursive_absolute(p.argumentos.carpeta)
	var sacadas := 0
	for texto: String in p.argumentos.lugares.split(";", false):
		var c := texto.get_slice("=", 1).split(",")
		var donde := Vector2(100, 100)
		if c[0].is_valid_float():
			donde = Vector2(float(c[0]), float(c[1]))
			c = c.slice(2)
		else:
			var rampas := p.mapa.relieve.rampas()
			var cual := int(c[0].trim_prefix("rampa")) * 4
			donde = Vector2(rampas[cual] + 0.5, rampas[cual + 1] + 0.5) if c[0].begins_with("rampa") and cual < rampas.size() else buscar(p, c[0])
			c = c.slice(1)
		p.camara.mirar(donde.x - Mapa3D.MITAD, donde.y - Mapa3D.MITAD, float(c[0]) if c.size() > 0 else p.camara.ANCHO,
				float(c[1]) if c.size() > 1 else 0.0, float(c[2]) if c.size() > 2 else 0.0)
		while not p.mapa.vegetacion.listo(p.camara.centro()):
			pass
		for i in 24:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		sacadas += int(get_viewport().get_texture().get_image().save_png("%s/%s.png" % [p.argumentos.carpeta, texto.get_slice("=", 0)]) == OK)
	return {"sacadas": sacadas, "rampas": p.mapa.relieve.rampas()}


## La cámara llevada contra cada lado y cada esquina del mundo, de cerca y de lejos y para cualquier lado que mire. El último casillero tiene
## que verse sin nada encima y poderse elegir; y de lo que queda libre de la pantalla, cuánto es negro.
func _orilla() -> Dictionary:
	const U := Mapa3D.LADO - 1
	var peor := {"negro": 0.0}
	var probadas := 0
	var t := get_viewport().get_visible_rect().size
	var arriba := TemaInterfaz.BARRA_ALTO + 4.0
	var libre := Rect2(4.0, arriba, t.x - TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN - 4.0, t.y - arriba - 70.0)      # las noticias, sin ninguna
	var hasta: float = RenderingServer.shader_get_parameter_default((p.niebla.material_override as ShaderMaterial).shader.get_rid(), "orilla")
	for ancho: float in [p.camara.cerca, 12.0, p.camara.ANCHO, 40.0, p.camara.alejada]:
		for giro in range(0, 360, 15):
			for x in [-1, 0, 1]:
				for z in [-1, 0, 1]:
					if x == 0 and z == 0:
						continue
					p.camara.mirar(x * 500.0, z * 500.0, ancho, 0.0, giro)
					var c := Vector2i(clampi(int(p.camara.blanco.x + Mapa3D.MITAD), 0, U) if x == 0 else (x + 1) / 2 * U, clampi(int(p.camara.blanco.y + Mapa3D.MITAD), 0, U) if z == 0 else (z + 1) / 2 * U)
					var m := Vector2(c) + Vector2(0.5, 0.5) - Vector2.ONE * Mapa3D.MITAD
					var q := p.camara.unproject_position(Vector3(m.x, maxf(p.mapa.altura(m.x, m.y), Mapa3D.AGUA), m.y))
					var elegido: Variant = p.interfaz.eleccion.suelo_en(q)
					var como := "ancho %.0f, giro %d, casillero %s: " % [ancho, giro, c]
					if not libre.has_point(q):
						_falla(como + "queda en %s, tapado o afuera de la pantalla" % q)
					elif elegido == null or Vector2i(elegido) != c:
						_falla(como + "un clic ahí elige %s" % str(elegido))
					var negros := 0
					for k in 20 * 12:
						var punto := libre.position + Vector2(k % 20 + 0.5, k / 20 + 0.5) / Vector2(20, 12) * libre.size
						var o := p.camara.project_ray_origin(punto)
						var d := p.camara.project_ray_normal(punto)
						var s := o - d * o.y / minf(d.y, -0.01)
						negros += int(Vector2(maxf(absf(s.x) - Mapa3D.MITAD, 0.0), maxf(absf(s.z) - Mapa3D.MITAD, 0.0)).length() > hasta)
					if negros / 240.0 > peor.negro:
						peor = {"negro": negros / 240.0, "donde": como}
					probadas += 1
	if peor.negro > 0.15:
		_falla("%d %% de la pantalla queda negro con %s" % [peor.negro * 100, peor.donde])
	var r := {"probadas": probadas, "peor": peor}
	r.merge(_en_los_riscos())
	r.merge(await _afuera())
	return r


## Con la cámara sobre los riscos, desde cualquier lado, clics al azar: el casillero que se elige es el que se ve, el primero que toca un rayo que avanza
## de a un centímetro. Se perdona alguno que pasa justo por la raya entre dos.
func _en_los_riscos() -> Dictionary:
	var riscos := range(Mapa3D.LADO * Mapa3D.LADO).filter(func(k: int) -> bool: return p.mapa.relieve.celdas()[k] == Relieve.COLINA)
	var azar := RandomNumberGenerator.new()
	azar.seed = 5
	var clics := 0
	var otros := 0
	for k in 250:
		var c: int = riscos[azar.randi() % riscos.size()]
		p.camara.mirar(c % Mapa3D.LADO + 0.5 - Mapa3D.MITAD, c / Mapa3D.LADO + 0.5 - Mapa3D.MITAD, [p.camara.cerca, 12.0, p.camara.ANCHO][k % 3], 0.0, azar.randf() * 360.0)
		for n in 4:
			var q := Vector2(azar.randf(), azar.randf()) * get_viewport().get_visible_rect().size
			var o := p.camara.project_ray_origin(q)
			var r := p.camara.project_ray_normal(q)
			var s := o + r * (o.y - 3.0) / maxf(-r.y, 0.02)
			while s.y > p.mapa.mirada(s.x, s.z) and s.y > -5.0:
				s += r * 0.01
			var ve := Vector2(s.x, s.z) + Vector2.ONE * Mapa3D.MITAD
			if not Rect2(1, 1, Mapa3D.LADO - 2, Mapa3D.LADO - 2).has_point(ve):
				continue
			var elegido: Variant = p.interfaz.eleccion.suelo_en(q)
			clics += 1
			otros += int(elegido == null or Vector2i(elegido) != Vector2i(ve))
	if clics < 500 or otros > clics / 50:
		_falla("de %d clics cerca de un risco, %d eligen otro casillero que el que se ve" % [clics, otros])
	return {"en_riscos": clics, "otro_casillero": otros}


## Lo que sigue después de la orilla, mirado en lo que dibujó la placa: la sombra empieza de a poco, sin una raya, y hacia afuera no vuelve a aclarar, que
## era lo que dejaba manchas negras; pero oscurece, para que se note dónde termina. Y ninguna costa sigue derecha hacia afuera: eso es el último casillero repetido.
func _afuera() -> Dictionary:
	const M := 20
	const L := Mapa3D.LADO
	var alto := await alturas_dibujadas(M)
	var luz := niebla_dibujada
	# un punto a lo largo de la orilla y otro hacia afuera, en píxeles, para cada lado: norte, sur, oeste y este
	var punto := func(lado: int, a: int, d: int) -> Vector2i:
		var q := Vector2i(M * PX + a, M * PX - 1 - d if lado % 2 == 0 else (M + L) * PX + d)
		return q if lado < 2 else Vector2i(q.y, q.x)
	var r := {"raya": 0.0, "aclara": 0.0, "a_los_4": 0.0, "a_los_18": 0.0, "costas": 0, "derechas": 0}
	for lado in 4:
		for a in range(0, L * PX, 2):
			var antes := -1.0
			for d in range(-PX / 2, 19 * PX):
				var q: Vector2i = punto.call(lado, a, d)
				var v := pow(maxf(luz.get_pixelv(q).r, 0.0), 1.0 / 2.2)      # como lo ve el ojo
				if antes >= 0.0:
					r.raya = maxf(r.raya, (antes - v) * PX)
					r.aclara = maxf(r.aclara, v - antes)
				antes = v
				if d == 4 * PX:
					r.a_los_4 = maxf(r.a_los_4, v)
				elif d == 18 * PX:
					r.a_los_18 = maxf(r.a_los_18, v)
		# dónde cruza la costa cada renglón paralelo a la orilla. La que está en el mismo lugar en todos, sigue derecha
		var cruces := []
		for d in range(2, 14):
			var suyos := []
			for a in range((1 - M) * PX, (L + M) * PX):
				if (_alto(alto, punto.call(lado, a, d * PX).x, punto.call(lado, a, d * PX).y) < Mapa3D.AGUA) != (_alto(alto, punto.call(lado, a - 1, d * PX).x, punto.call(lado, a - 1, d * PX).y) < Mapa3D.AGUA):
					suyos.append(a)
			cruces.append(suyos)
		r.costas += cruces[0].size()
		for a: int in cruces[0]:
			if cruces.all(func(suyos: Array) -> bool: return suyos.any(func(b: int) -> bool: return absi(b - a) <= 2)):
				r.derechas += 1
				_falla("del lado %s, la costa sigue derecha hacia afuera desde el casillero %.1f" % [["norte", "sur", "oeste", "este"][lado], a / float(PX)])
	for k: String in ["raya", "aclara", "a_los_4", "a_los_18"]:
		r[k] = snappedf(r[k], 0.001)
	if r.raya > 0.2:
		_falla("la sombra de afuera hace una raya: oscurece %.2f en un casillero" % r.raya)
	if r.aclara > 0.01:
		_falla("hacia afuera vuelve a aclarar (%.2f): deja manchas" % r.aclara)
	if r.a_los_4 > 0.8 or r.a_los_18 > 0.15:
		_falla("no se nota dónde termina el mapa: a los 4 casilleros queda %.2f de la luz y a los 18, %.2f" % [r.a_los_4, r.a_los_18])
	# y con una franja contra la orilla que todavía no se exploró, o que ahora no se ve: lo de más adentro no puede asomar afuera, del otro lado de ella
	for caso: Array in [["sin explorar", 0], ["que no se ve", Entidades3D.RECORDADO]]:
		var vista := PackedByteArray()
		vista.resize(L * L)
		for i in L * L:
			vista[i] = 87 if mini(mini(i % L, L - 1 - i % L), mini(i / L, L - 1 - i / L)) >= 3 else caso[1]
		for cual: String in ["vista", "vista_antes"]:
			(p.niebla.material_override as ShaderMaterial).set_shader_parameter(cual, ImageTexture.create_from_image(Image.create_from_data(L, L, false, Image.FORMAT_RG8, Relieve.niebla(vista))))
		await alturas_dibujadas(M)
		if p.argumentos.has("carpeta"):
			niebla_dibujada.convert(Image.FORMAT_RGB8)
			niebla_dibujada.save_png("%s/%s.png" % [p.argumentos.carpeta, caso[0].replace(" ", "-")])
		var asoma := 0.0
		for lado in 4:
			for a in range(0, L * PX, 2):
				var menos := 9.0
				for d in range(PX / 2, 19 * PX):
					var v := pow(maxf(niebla_dibujada.get_pixelv(punto.call(lado, a, d)).r, 0.0), 1.0 / 2.2)
					asoma = maxf(asoma, v - menos)
					menos = minf(menos, v)
		r["asoma_" + str(caso[1])] = snappedf(asoma, 0.001)
		if asoma > 0.05:               # lo recordado tiene su propio veteado, de 0,03
			_falla("con una franja %s contra la orilla, afuera asoma lo de más adentro (%.2f)" % [caso[0], asoma])
	return r


## El suelo no tiene rendijas por donde se vea el fondo: entre dos sectores con distinto detalle, una de un píxel se ve negra. Se deja sólo el
## suelo, el agua y la roca, con el fondo de un color que no hay en el mapa, y se cuentan los píxeles que lo dejan ver. Cámaras al azar, siempre
## las mismas, de cerca y de lejos; con --lugares, además, ésas. Con --carpeta, una foto de las que fallan.
func _costuras() -> Dictionary:
	for g in ["pasto", "arboles", "arbustos", "piedras_sueltas", "flores", "cantos", "construcciones", "marcadores", "tropa", "humo"]:
		for n in get_tree().get_nodes_in_group(g):
			n.visible = false
	p.niebla.visible = false
	p.interfaz.visible = false
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(1, 0, 1)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color.WHITE
	e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED      # que el agua no lo refleje
	(p.get_node("Ambiente") as WorldEnvironment).environment = e
	var azar := RandomNumberGenerator.new()
	azar.seed = 42
	var vistas := []
	for texto: String in p.argumentos.get("lugares", "").split(";", false):
		vistas.append(Array(texto.split_floats(",")))
	for k in 24:
		vistas.append([azar.randf_range(10, 190), azar.randf_range(10, 190), lerpf(p.camara.cerca, p.camara.alejada, k / 23.0), azar.randf_range(0, 360) if k % 2 else 0.0])
	var r := {"vistas": vistas.size(), "con_rendijas": 0, "pixeles": 0}
	for v: Array in vistas:
		p.camara.mirar(v[0] - Mapa3D.MITAD, v[1] - Mapa3D.MITAD, v[2], 0.0, v[3] if v.size() > 3 else 0.0)
		for k in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var foto := get_viewport().get_texture().get_image()
		foto.convert(Image.FORMAT_RGB8)
		var d := foto.get_data()
		var hay := 0
		for k in range(0, d.size(), 3):
			if mini(d[k], d[k + 2]) > d[k + 1] + 40:
				hay += 1
		if hay:
			r.con_rendijas += 1
			r.pixeles += hay
			_falla("mirando a (%.0f, %.0f), con %.0f casilleros de ancho y girada %.0f: %d píxeles sin suelo" % [v[0], v[1], v[2], v[3] if v.size() > 3 else 0.0, hay])
			if p.argumentos.has("carpeta"):
				foto.save_png("%s/costura-%d.png" % [p.argumentos.carpeta, r.con_rendijas])
	return r


static func _alto(i: Image, x: int, z: int) -> float:
	return (i.get_pixel(clampi(x, 0, i.get_width() - 1), clampi(z, 0, i.get_height() - 1)).r - 0.5) * 10.0


## Terreno, mesetas, agua y posiciones contra lo que dice la simulación; y con --salida=RUTA, un JSON con lo que se ve
## en la escena, con la misma forma que el de probar_sim, para compararlo con el minimapa del juego 2D.
func _mapa() -> Dictionary:
	p.entidades.todas = true
	# --jugar=N: que lo que se compara no sea un mapa recién armado, sino uno arreglado de a pedazos mientras se jugaba
	var antes := p.sim.edificios().size() / Simulacion.EDIFICIO_CAMPOS
	var vistos_antes := Mapa3D.LADO * Mapa3D.LADO - p.sim.capa(Simulacion.CAPA_VISTA).count(0)
	for i in int(p.argumentos.get("jugar", "0")):
		p._paso()
		p._mostrar_foto(1.0 / 12.0)
		p.mapa.vegetacion.seguir(p.camara.centro())
	p.mapa.actualizar(p.sim, 1e9)
	p.mapa._subir(p.mapa.relieve.continuar(1000))
	p.mapa._process(10.0)          # que termine de cambiar donde se acaba de construir
	p.alfa = 1.0
	p.mapa._poner_rocas(1000)
	p.dibujar(5.0, 0.0)            # y que todo se haya asentado
	for i in 3:                    # lo que se borró jugando sigue en la escena hasta el cuadro siguiente
		await get_tree().process_frame
	var foto := await alturas_dibujadas()
	const L := Mapa3D.LADO
	var suelo := p.sim.capa(Simulacion.CAPA_SUELO)
	var cosas := p.sim.capa(Simulacion.CAPA_COSAS)
	var vista := p.sim.capa(Simulacion.CAPA_VISTA)
	var alto := PackedFloat32Array()
	var quiebra := PackedByteArray()       # si por el casillero pasa una pared
	var estorba := PackedByteArray()       # y si pasa por el medio, por donde se camina
	estorba.resize(L * L)
	alto.resize(L * L)
	quiebra.resize(L * L)
	for z in L:
		for x in L:
			var suma := 0.0
			for d in [Vector2i(3, 3), Vector2i(4, 3), Vector2i(3, 4), Vector2i(4, 4)]:
				suma += _alto(foto, x * PX + d.x, z * PX + d.y)
			alto[z * L + x] = suma / 4.0
			# el escalón más grande entre dos píxeles vecinos: una rampa sube 0,08; una pared, medio metro de golpe
			var salto := 0.0
			var bajo := 99.0
			var arriba := -99.0
			for k in PX * PX:
				var h := _alto(foto, x * PX + k % PX, z * PX + k / PX)
				bajo = minf(bajo, h)
				arriba = maxf(arriba, h)
				var s := 0.0
				if k % PX < PX - 1:
					s = absf(h - _alto(foto, x * PX + k % PX + 1, z * PX + k / PX))
				if k / PX < PX - 1:
					s = maxf(s, absf(h - _alto(foto, x * PX + k % PX, z * PX + k / PX + 1)))
				salto = maxf(salto, s)
				if s > 0.30 and Rect2i(2, 2, 3, 3).has_point(Vector2i(k % PX, k / PX)):
					estorba[z * L + x] = 1
			quiebra[z * L + x] = 1 if bajo > Mapa3D.AGUA and (salto > 0.30 or arriba - bajo > 0.55) else 0
	var trabado := _penascos()
	var tapado := 0
	for i in L * L:
		# lo que la niebla deja ver en el centro de cada casillero. Lo que no se exploró queda negro
		var se_ve := niebla_dibujada.get_pixel(i % L * PX + PX / 2, i / L * PX + PX / 2).r > 0.12
		tapado += int(not se_ve)
		if se_ve != (vista[i] > 0):
			_falla("niebla en (%d, %d): %s y la vista es %d" % [i % L, i / L, "se ve" if se_ve else "está tapado", vista[i]])
	var cuenta := {"agua": 0, "llano": 0, "meseta": 0, "colina": 0, "colina_con_penasco": 0, "pared_de_mas": 0}
	for i in L * L:
		var donde := "(%d, %d)" % [i % L, i / L]
		if not vista[i]:
			continue
		var manda := suelo[i] & 7
		var colina := cosas[i] & 15 == 1
		if (alto[i] < Mapa3D.AGUA) != (manda == 1):
			_falla("agua en %s: altura %.2f y es de tipo %d" % [donde, alto[i], manda])
		if colina:
			cuenta.colina += 1
			if not quiebra[i]:
				cuenta.colina_con_penasco += 1
				if not trabado.has(i):
					_falla("colina en %s: parece suelo común (linde %.2f)" % [donde, p.mapa.relieve.dato(Relieve.LINDE, i % L - 99.5, i / L - 99.5)])
		elif manda == 4:
			cuenta.meseta += 1
			var rampa := (suelo[i] >> 3 & 7) != 4        # su centro queda a mitad de camino
			if alto[i] < (0.75 if rampa else 1.3):
				_falla("%s baja en %s: %.2f" % ["rampa" if rampa else "meseta", donde, alto[i]])
		elif manda == 1:
			cuenta.agua += 1
		else:
			cuenta.llano += 1
			if alto[i] > 1.3:
				_falla("llano alto en %s: %.2f" % [donde, alto[i]])

		if quiebra[i] and not colina:
			cuenta.pared_de_mas += 1       # el pie de la roca asoma por el borde de un casillero que se pisa
			if estorba[i]:
				_falla("roca en el medio de %s, que se pisa" % donde)
			quiebra[i] = 0

	# las mesetas y las aberturas, contadas en la imagen: dónde está alto, y por dónde se pasa sin una pared en el medio.
	# De la simulación sale sólo qué casilleros se pisan
	var alta := func(i: int) -> bool: return vista[i] and alto[i] > 1.3 and cosas[i] & 15 != 1
	var de_quien := {}
	var mesetas := 0
	var aberturas := 0
	for i in L * L:
		if not alta.call(i):
			continue
		if not de_quien.has(i):
			mesetas += 1
			de_quien[i] = mesetas
			var cola := [i]
			while cola:
				var c: int = cola.pop_back()
				for d in [1, -1, L, -L]:
					var o: int = c + d
					if o >= 0 and o < L * L and absi(o % L - c % L) <= 1 and not de_quien.has(o) and alta.call(o) \
							and not _pared(foto, Vector2i(c % L, c / L), Vector2i(o % L, o / L)):
						de_quien[o] = mesetas
						cola.append(o)
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var a := Vector2i(i % L, i / L)
			var b: Vector2i = a + d
			if b.x >= 0 and b.y >= 0 and b.x < L and b.y < L and vista[b.y * L + b.x] and cosas[b.y * L + b.x] & 15 != 1 and alto[b.y * L + b.x] <= 1.3 and not _pared(foto, a, b):
				aberturas += 1

	var r := {"casilleros": cuenta, "jugado": {"edificios": [antes, p.sim.edificios().size() / Simulacion.EDIFICIO_CAMPOS], "vistos": [vistos_antes, L * L - tapado]}, "tapados": tapado, "mesetas": mesetas, "aberturas": aberturas}
	r.merge(_apoyados(foto))
	if p.argumentos.has("salida"):
		for i in trabado:
			quiebra[i] = 1
		await _exportar(p.argumentos.salida, alto, quiebra)
	return r


# Los casilleros donde el adorno puso un peñasco o un matorral, leídos de las mallas que están en la escena.
func _penascos() -> Dictionary:
	var r := {}
	var mallas: Array = p.mapa.vegetacion.mallas_de("piedra") + p.mapa.vegetacion.mallas_de("arbusto")
	for c in range(-96, 97, 16):       # sembrar el mapa entero
		for f in range(-96, 97, 16):
			while not p.mapa.vegetacion.listo(Vector3(c, 0, f)):
				pass
			for nodos in p.mapa.vegetacion._adornos.values():
				for n: MultiMeshInstance3D in nodos:
					if n.multimesh.mesh in mallas:
						var b := n.multimesh.buffer
						for i in range(0, b.size(), 16):
							if b[i + 5] > 0.78:
								r[int(b[i + 11] + Mapa3D.MITAD) * Mapa3D.LADO + int(b[i + 3] + Mapa3D.MITAD)] = true
	return r


# Si yendo derecho del centro de un casillero al del otro hay una pared.
static func _pared(foto: Image, a: Vector2i, b: Vector2i) -> bool:
	var de := Vector2(a) * PX + Vector2(3.5, 3.5)
	var hasta := Vector2(b) * PX + Vector2(3.5, 3.5)
	var antes := _alto(foto, roundi(de.x), roundi(de.y))
	for k in range(1, PX + 1):
		var q := de.lerp(hasta, float(k) / PX)
		var h := _alto(foto, roundi(q.x), roundi(q.y))
		if absf(h - antes) > 0.22:
			return true
		antes = h
	return false


# Cada unidad y cada construcción, contra la altura que dibujó la placa justo ahí.
func _apoyados(foto: Image) -> Dictionary:
	var u := p.sim.unidades()
	var peor := 0.0
	var peor_obra := 0.0
	var n := 0
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		var id := u[i + Simulacion.UNIDAD_ID]
		var lugar: Variant = p.entidades.lugares.get(id)
		if lugar == null:
			_falla("la unidad %d no se dibujó" % id)
			continue
		var quiso := Vector2(u[i + Simulacion.UNIDAD_X] + 16, u[i + Simulacion.UNIDAD_Y] + 16) / 32.0 - Vector2.ONE * Mapa3D.MITAD
		if quiso.distance_to(Vector2(lugar.x, lugar.z)) > 0.001:
			_falla("la unidad %d está en otro lado" % id)
		if u[i + Simulacion.UNIDAD_MOVIL] != 76:
			continue
		n += 1
		var h := _alto(foto, int((lugar.x + Mapa3D.MITAD) * PX), int((lugar.z + Mapa3D.MITAD) * PX))
		peor = maxf(peor, absf(h - lugar.y))
		if absf(h - lugar.y) > 0.08:
			_falla("la unidad %d flota o se hunde %.2f en %s" % [id, lugar.y - h, quiso + Vector2.ONE * Mapa3D.MITAD])
	for o: Dictionary in p.entidades._obras.values():
		if o.edificio and o.edificio[Simulacion.EDIFICIO_TIPO] == 9:
			continue
		var c: Rect2i = o.huella
		for a in range(c.position.x * PX + 2, c.end.x * PX - 2, 3):
			for b in range(c.position.y * PX + 2, c.end.y * PX - 2, 3):
				peor_obra = maxf(peor_obra, absf(_alto(foto, a, b) - o.y))
				if absf(_alto(foto, a, b) - o.y) > 0.06:
					_falla("la construcción de %s no apoya en (%.1f, %.1f): %.2f" % [c, a / 8.0, b / 8.0, _alto(foto, a, b) - o.y])
	return {"unidades": u.size() / Simulacion.UNIDAD_CAMPOS, "de_tierra": n, "peor_unidad": snappedf(peor, 0.001), "construcciones": p.entidades._obras.size(), "peor_construccion": snappedf(peor_obra, 0.001)}


# Lo que se ve en la escena, dicho con los nombres de la foto: pruebas/puente/minimapa.py lo compara con el 2D.
# Qué pinta el minimapa en cada casillero, en sus tres modos: su propio sombreador con sus propias capas, dibujado aparte con colores bien distintos y leído
# de la placa. 0 nada, 1 agua, 2 y 3 los llanos, 4 la meseta, 5 colina, 6 árboles, 7 fuego, 8 de nadie, 9 + el número del reino
func _pintado() -> Array:
	const L := Mapa3D.LADO
	const CADA := 9                # píxeles por casillero: el del medio es de ése, y los bordes, que son curvas, no llegan
	var suelos := PackedVector3Array([Vector3.ZERO, Vector3(0.25, 0.1, 0.8), Vector3(0, 0.8, 0), Vector3(0.8, 0.8, 0), Vector3(0.8, 0, 0.8), Vector3(0, 0.36, 0.8), Vector3(0.8, 0, 0.25)])
	# ninguno tiene el tono de otro, tampoco el de un reino: sólo se compara el tono
	var reinos := PackedColorArray([Color.WHITE, Color(1, 0, 0), Color(0, 1, 0), Color(0, 0, 1), Color(1, 1, 0), Color(1, 0, 1), Color(0, 1, 1), Color(1, 0.45, 0), Color.WHITE])
	var v := SubViewport.new()
	v.size = Vector2i.ONE * L * CADA
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var r := ColorRect.new()
	r.size = Vector2.ONE * L * CADA
	r.material = p.interfaz.minimapa._tinta.material.duplicate()
	var m := r.material as ShaderMaterial
	m.set_shader_parameter("suelos", suelos)
	m.set_shader_parameter("tamano", Vector2(v.size))
	m.set_shader_parameter("grano", 0.0)      # sin la textura del suelo, que tiñe
	m.set_shader_parameter("colores", reinos)
	m.set_shader_parameter("lisos", PackedVector3Array([Vector3.ONE * 0.5, suelos[1], suelos[5], suelos[6]]))
	v.add_child(r)
	add_child(v)
	var res := []
	for modo in 3:
		m.set_shader_parameter("modo", modo)
		for i in 3:
			await get_tree().process_frame
		var foto := v.get_texture().get_image()
		# cómo se ve cada cosa en ese modo: el color entero, que la luz y la niebla sólo oscurecen
		var son := {}
		if modo == 0:
			for k in range(1, 7):
				son[k] = [suelos[k]]
			son[7] = [Vector3(1.0, 0.24, 0.05)]
		else:
			son = {1: [suelos[1]], 5: [suelos[5]], 6: [suelos[6]], 8: [Vector3.ONE]}
			for k in range(1, 8):
				var c := Vector3(reinos[k].r, reinos[k].g, reinos[k].b)
				var gris := Vector3.ONE * 0.5
				son[9 + k] = [c, gris.lerp(gris * c, 0.6).lerp(c, 0.62)]
		var pinta := PackedByteArray()
		pinta.resize(L * L)
		for i in L * L:
			var c := foto.get_pixel(i % L * CADA + CADA / 2, i / L * CADA + CADA / 2)
			var q := Vector3(c.r, c.g, c.b)
			if maxf(q.x, maxf(q.y, q.z)) < 0.03:
				continue
			var mejor := INF
			for k: int in son:
				for t: Vector3 in son[k]:
					var d := q.normalized().distance_squared_to(t.normalized())
					if d < mejor:
						mejor = d
						pinta[i] = k
		res.append(pinta.hex_encode())
	v.queue_free()
	return res


func _exportar(ruta: String, alto: PackedFloat32Array, quiebra: PackedByteArray) -> void:
	const L := Mapa3D.LADO
	var cosas := PackedByteArray()
	var paso := PackedByteArray()
	var vista := PackedByteArray()
	cosas.resize(L * L)
	paso.resize(L * L)
	vista.resize(L * L)
	for i in L * L:
		vista[i] = 87 if niebla_dibujada.get_pixel(i % L * PX + PX / 2, i / L * PX + PX / 2).r > 0.12 else 0
		cosas[i] = 1 if quiebra[i] else 0
		paso[i] = 2 if alto[i] < Mapa3D.AGUA else 1
	# lo que no se ve en la escena, pero sí en el minimapa: los árboles, el suelo, los fuegos y de quién es cada lugar
	var de_verdad := p.sim.capa(Simulacion.CAPA_COSAS)
	for i in L * L:
		if not cosas[i] and de_verdad[i] & 15 == 2:
			cosas[i] = 2
	var d := {"COSAS": cosas.hex_encode(), "PASO": paso.hex_encode(), "VISTA": vista.hex_encode(),
			"SUELO": p.sim.capa(Simulacion.CAPA_SUELO).hex_encode(), "FUEGO": p.sim.capa(Simulacion.CAPA_FUEGO).hex_encode(),
			"TERRITORIO": p.sim.capa(Simulacion.CAPA_TERRITORIO).hex_encode(), "estado": {"terreno": p.sim.estado().terreno},
			"PINTADO": await _pintado(), "PUNTOS": p.interfaz.minimapa.lugares(),
			"reinos": [], "edificios": [], "pueblos": [], "sitios": [], "unidades": []}
	var r := p.sim.reinos()
	for i in range(0, r.size(), Simulacion.REINO_CAMPOS):
		d.reinos.append({"recno": r[i], "color": r[i + Simulacion.REINO_COLOR], "esquema": r[i + Simulacion.REINO_ESQUEMA]})
	var e := p.sim.edificios()
	var t := p.sim.pueblos()
	var atacado := {}
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		atacado[e[i]] = e[i + Simulacion.EDIFICIO_ATACADO]
	for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		atacado[t[i]] = t[i + Simulacion.PUEBLO_ATACADO]
	for id in p.entidades._obras:
		var o: Dictionary = p.entidades._obras[id]
		# desde el nodo o el letrero, que es lo que está en la escena
		var n: Node3D = o.nodo if o.nodo else o.letrero
		var medio := Vector2(n.position.x, n.position.z - (0.0 if o.nodo else p.entidades._chapa(o))) + Vector2.ONE * Mapa3D.MITAD
		var esquina := Vector2i((medio - Vector2(o.huella.size) / 2.0).round())
		d["edificios" if o.edificio else "pueblos"].append({"x1": esquina.x, "y1": esquina.y, "x2": esquina.x + o.huella.size.x - 1, "y2": esquina.y + o.huella.size.y - 1,
				"reino": o.firma[0], "atacado": atacado[id]})
	var s := p.sim.sitios()
	for i in range(0, s.size(), Simulacion.SITIO_CAMPOS):
		d.sitios.append({"x": s[i + Simulacion.SITIO_X], "y": s[i + Simulacion.SITIO_Y]})
	var u := p.sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		var lugar: Vector3 = p.entidades.lugares[u[i]]
		d.unidades.append({"x": roundi((lugar.x + Mapa3D.MITAD) * 32.0) - 16, "y": roundi((lugar.z + Mapa3D.MITAD) * 32.0) - 16, "reino": u[i + Simulacion.UNIDAD_REINO],
				"accion": u[i + Simulacion.UNIDAD_ACCION], "movil": u[i + Simulacion.UNIDAD_MOVIL]})
	var f := FileAccess.open(ruta, FileAccess.WRITE)
	f.store_string(JSON.stringify(d))
	f.close()


## Cuánto se mueve cada unidad entre un cuadro de pantalla y el siguiente, con cuadros parejos, desparejos y a distintas
## velocidades de juego. Nunca puede ser más que lo que avanza en ese rato a su velocidad.
func _saltos() -> Dictionary:
	p.entidades.todas = true
	var azar := RandomNumberGenerator.new()
	azar.seed = 5
	var res := {}
	var cuestas := {}               # casillero -> lo más empinado que subió una unidad ahí
	for caso in [["60 por segundo", 12, func() -> float: return 1.0 / 60.0], ["30 por segundo", 12, func() -> float: return 1.0 / 30.0],
			["desparejo", 12, func() -> float: return azar.randf_range(0.004, 0.09)], ["lento", 3, func() -> float: return 1.0 / 60.0],
			["rápido", 24, func() -> float: return 1.0 / 60.0], ["144 por segundo", 12, func() -> float: return 1.0 / 144.0]]:
		p.velocidad = caso[1]
		p.camara.mirar(0, 0)
		var antes := {}
		var peor := 0.0
		var peor_alto := 0.0
		var medidos := 0
		var movidos := 0
		var saltos := 0
		var pasos := p.pasos
		var dura := {}                  # cuánto se vio cada caído después de que la simulación lo borró
		for cuadro in 1500:
			var d: float = caso[2].call()
			var n := p.pasos
			var van := p.avanzar(d)
			if p.pasos != n:
				p._mostrar_foto(d)
			p.dibujar(d, van)
			var u := p.sim.unidades()
			for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
				var id := u[i]
				var va: Vector3 = p.entidades.lugares[id]
				if antes.has(id) and u[i + Simulacion.UNIDAD_SEGUIDA]:
					# 2v es lo más que se corre una unidad en un paso, en cada eje (análisis 10, sección 4)
					var de: Vector3 = antes[id]
					var tope := van * u[i + Simulacion.UNIDAD_VELOCIDAD] / 32.0 * sqrt(2.0)
					var fue := Vector2(va.x - de.x, va.z - de.z).length()
					medidos += 1
					movidos += int(fue > 0.0)
					peor = maxf(peor, fue / maxf(tope, 1e-6) if fue > 1e-5 else 0.0)
					if fue > tope * 2.0 + 1e-4:
						saltos += 1
						_falla("%s: la unidad %d saltó %.3f, y puede %.3f" % [caso[0], id, fue, tope])
					if fue > 0.004 and u[i + Simulacion.UNIDAD_MOVIL] == 76:
						peor_alto = maxf(peor_alto, absf(va.y - de.y))
						var cuesta := absf(va.y - de.y) / fue
						var donde := Vector2i(int(va.x + Mapa3D.MITAD), int(va.z + Mapa3D.MITAD))
						# el original deja pasar en diagonal, del llano a la meseta, entre dos colinas que se tocan por la punta
						if cuesta > cuestas.get(donde, [0.0])[0] and not _por_la_punta(u, i):
							cuestas[donde] = [cuesta, fue, va.y - de.y, va, p.mapa.relieve.celdas()[donde.y * Mapa3D.LADO + donde.x] if cuesta > 0.6 else 0]
				antes[id] = va
			for id in antes.keys():
				if not p.entidades.lugares.has(id):
					antes.erase(id)
			for s in p.entidades._cuerpos:
				dura[s.id] = s.hace - Entidades3D.CUERPO      # lo que se pasó
			for q in p.entidades.restos.lista:
				dura[q.id] = q.edad(Restos3D.reloj) - p.entidades.restos.dura
			if cuadro % 100 == 0:
				await get_tree().process_frame
		for s in p.entidades._cuerpos:
			dura.erase(s.id)            # estos todavía no terminaron
		for q in p.entidades.restos.lista:
			dura.erase(q.id)
		for id in dura:
			if absf(dura[id]) > 0.1 + Restos3D.CADA * (1.0 + Restos3D.APURO):      # los restos se repasan cada tanto, y al apurado le corre más rápido
				_falla("%s: el cuerpo de %d duró %+.2f s de lo que tenía que durar" % [caso[0], id, dura[id]])
		res[caso[0]] = {"cuerpos": dura.size(), "pasos": p.pasos - pasos, "medidos": medidos, "movidos": movidos, "saltos": saltos, "peor_contra_su_velocidad": snappedf(peor, 0.01),
				"peor_escalon": snappedf(peor_alto, 0.001)}
	# lo más empinado que caminó alguien. Una rampa anda por 0,7; más de 2,5 es un escalón
	var peores := cuestas.keys()
	peores.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return cuestas[a][0] > cuestas[b][0])
	res["cuestas"] = peores.slice(0, 3).map(func(c: Vector2i) -> Array: return [c.x, c.y, snappedf(cuestas[c][0], 0.01)])
	for c in peores:
		if cuestas[c][0] > 2.5:
			_falla("en %s hay un escalón: sube %.2f en %.2f" % [c, cuestas[c][2], cuestas[c][1]])
	return res


func _por_la_punta(u: PackedInt32Array, i: int) -> bool:
	var dir := u[i + Simulacion.UNIDAD_DIR]
	if dir % 2 == 0:
		return false
	var va := Vector2i(u[i + Simulacion.UNIDAD_OCUPA_X] / 32, u[i + Simulacion.UNIDAD_OCUPA_Y] / 32)
	var viene: Vector2i = va - [Vector2i(1, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(-1, -1)][dir / 2]
	var c := p.mapa.relieve.celdas()
	var clases := [va, viene].map(func(q: Vector2i) -> int: return c[clampi(q.y, 0, Mapa3D.LADO - 1) * Mapa3D.LADO + clampi(q.x, 0, Mapa3D.LADO - 1)])
	return clases.has(Relieve.LLANO) and clases.has(Relieve.MESETA)


## Cuánto cuesta: costo3d.gd.
func _costo() -> Dictionary:
	var c: Node = load("res://guiones/costo3d.gd").new()
	c.p = p
	add_child(c)
	return await c.medir(p.argumentos.prueba)


## La partida entera, dibujada, hasta que termina: para comparar con la referencia si mirarla la cambia.
func _entera() -> Dictionary:
	p.set_process(true)
	var cuadros := 0
	while p.sigue:
		await get_tree().process_frame
		cuadros += 1
		if cuadros % 40 == 0:         # pasear la cámara: que se siembre, se borre y se dibuje de todo
			p.camara.mirar(randf_range(-90, 90), randf_range(-90, 90), randf_range(10, 60), 0.0, randf_range(-180, 180))
		if cuadros % 5 == 0:
			_toquetear()
	if p.sim.error():
		return {"error": p.sim.error()}
	if _tocadas < 20:
		_falla("la interfaz se usó sólo %d veces" % _tocadas)
	return {"pasos": p.pasos, "cuadros": cuadros, "elegidas": _tocadas}


var _tocadas := 0

# Elegir cualquier cosa y abrir cualquiera de sus listas, sin mandar nada: tampoco puede cambiar la partida
func _toquetear() -> void:
	var i := p.interfaz
	var ids := i.indice._fila.keys()
	if ids.is_empty():
		return
	var id: int = ids.pick_random()
	i.eleccion.elegir(i.indice.clase(id), [id])
	i.panel.abrir(["", "construir", "entrenar", "fabricar", "investigar", "producir", "espias", "impuesto", "subvencion"].pick_random())
	i.avisos.registro = randf() < 0.5
	if randf() < 0.3:
		i.reportes.reino = randi_range(0, 7)
		i.reportes.parte = ["datos", "hablar", "cartas"].pick_random()
		i.reportes.abrir(randi_range(1, 8))
	i.eleccion.raton = Vector2(randf_range(0, 1200), randf_range(60, 700))
	_tocadas += 1


# ---------- el sonido

## Repite una partida del 2D con la cámara que él tuvo, y escribe lo que se pidió tocar en cada paso (pruebas/eventos/sonido.cpp).
func _sonido() -> Dictionary:
	p.sonido.set_process(false)
	p.sonido.anotar = true
	var camaras := {}
	for l in FileAccess.get_file_as_string(p.argumentos.camaras).split("\n", false):
		var n := l.split_floats(" ")
		camaras[int(n[0])] = Vector2(n[1], n[2])
	for k in range(1, int(p.argumentos.pasos) + 1):
		if camaras.has(k):
			p.camara.mirar(camaras[k].x + 0.5 - Mapa3D.MITAD, camaras[k].y + 0.5 - Mapa3D.MITAD)
		p._paso()
		p.interfaz.foto()              # que también lee los eventos: no se pueden robar los sonidos
		p.sonido.oir(0.1)
	var f := FileAccess.open(p.argumentos.salida, FileAccess.WRITE)
	f.store_string("\n".join(p.sonido.pedidos) + "\n")
	return {"pasos": p.pasos, "sonidos": p.sonido.pedidos.size()} if not p.sim.error() else {"error": p.sim.error()}


# Qué contestan una unidad, un edificio y un pueblo del jugador al elegirlos, y la unidad al mandarla; y dos botones
func _voces() -> Array:
	var i := p.interfaz
	var dicho := []
	var pide := func(que: Callable) -> void:
		await get_tree().create_timer(0.7).timeout      # hablan una vez cada 0,6 segundos
		p.sonido.pedidos.clear()
		que.call()
		p.sonido.oir(0.0)
		dicho.append(_sueltos().map(func(l: String) -> String: return l.get_slice(" ", 1)))
	for n: Node in [p, p.sonido]:
		n.set_process(false)
	for c: Array in [["u", Simulacion.UNIDAD_CAMPOS], ["e", Simulacion.EDIFICIO_CAMPOS], ["p", Simulacion.PUEBLO_CAMPOS]]:
		var filas := i.indice.filas(c[0])
		for k in range(0, filas.size(), c[1]):
			if i.indice.es_propio(filas[k]):
				i.ir_a(filas[k])
				i.eleccion.elegir(c[0], [filas[k]] as Array[int])
				await pide.call(p.sonido.elegida)
				if c[0] == "u":
					await pide.call(func() -> void: p.sonido.orden(Simulacion.ORDEN_MANDAR))
					for valor in [0, 1]:       # como lo manda el panel, con sus cinco datos: hace clic el botón
						await pide.call(func() -> void: i.dar(Simulacion.ORDEN_AGRESIVAS, PackedInt32Array([valor, 0, 0, 0, 0])))
				break
	# el último, el pueblo, a un costado y con la cámara girada: tiene que sonar del lado donde se ve
	var pueblo := Vector2(p.camara.blanco)
	for giro: float in [0.0, 90.0, 200.0]:
		p.camara.mirar(pueblo.x + 9, pueblo.y + 4, 40.0, 0.0, giro)
		await pide.call(p.sonido.elegida)
		dicho.pop_back()
		var en_pantalla := p.camara.unproject_position(Vector3(pueblo.x, p.mapa.altura(pueblo.x, pueblo.y), pueblo.y)).x - get_viewport().get_visible_rect().size.x / 2.0
		var paneo := float(_sueltos()[0].get_slice(" ", 3)) if _sueltos() else 0.0
		if absf(en_pantalla) < 10.0 or signf(paneo) != signf(en_pantalla):
			_falla("con la cámara a %d grados, el pueblo se ve en %d y suena en %d" % [giro, en_pantalla, paneo])
	return dicho


# Lo pedido que no se repite
func _sueltos() -> Array:
	return Array(p.sonido.pedidos).filter(func(l: String) -> bool: return not "~" in l)


## Toca unos cuantos, de a uno, y graba lo que sale del motor: --sonidos=NOMBRE:decibeles:paneo,~SIN_PARAR:decibeles:desde,... Al final, tres
## segundos de la partida andando sola. Escribe un .wav por cada uno en --salida.
func _oido() -> Dictionary:
	p.sonido.set_process(false)
	p.sonido.empezar()
	var graba := AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, graba)
	var k := 0
	for cual in (p.argumentos.sonidos as String).split(",") + PackedStringArray(["PARTIDA:0:0"]):
		var d := cual.split(":")
		graba.set_recording_active(true)
		if d[0] == "PARTIDA":
			p.sonido.anotar = true
			for n: Node in [p, p.sonido]:
				n.set_process(true)
			await get_tree().create_timer(3.0).timeout
		elif d[0].begins_with("~"):
			p.sonido._sin_parar(d[0].trim_prefix("~"), float(d[1]), int(d[2]), 0.0)
			await get_tree().create_timer(1.0 if d[0] != "~FIRE" else p.sonido.onda("FIRE").get_length() + 1.2).timeout
			p.sonido.empezar()
		else:
			p.sonido.tocar(d[0], float(d[1]), float(d[2]))
			await get_tree().create_timer(p.sonido.onda(d[0]).get_length() + 0.25).timeout
		graba.set_recording_active(false)
		graba.get_recording().save_to_wav("%s/%d.wav" % [p.argumentos.salida, k])
		k += 1
	var en_la_partida := _sueltos()
	return {"sonidos": en_la_partida, "voces": await _voces(), "callado": await _callado()}


# Con los efectos en 0, lo más fuerte que hay en unos canales y lo que sale de todos: ninguno se puede escapar de ese volumen
func _callado() -> Dictionary:
	p.sonido.empezar()
	p.sonido.poner_volumen(0, 100, false)
	for k in 50:                       # el hilo del sonido se entera en la próxima mezcla, y hasta ahí sale lo de antes: que se callen, y recién entonces
		await get_tree().create_timer(0.02).timeout
		if maxf(AudioServer.get_bus_peak_volume_left_db(0, 0), AudioServer.get_bus_peak_volume_right_db(0, 0)) < -100.0:
			break
	for paneo: float in [-0.09, 0.0, 0.09]:
		p.sonido.tocar("GONG", 0.0, paneo)
	p.sonido._sin_parar("RAIN", 0.0, 0, 0.0)
	var pico := {}
	for k in 10:
		await get_tree().create_timer(0.03).timeout
		for canal: String in ["Lado-20", "Lado0", "Lado20", "RAIN", "Master"]:
			var n := AudioServer.get_bus_index(canal)
			pico[canal] = maxf(pico.get(canal, -200.0), maxf(AudioServer.get_bus_peak_volume_left_db(n, 0), AudioServer.get_bus_peak_volume_right_db(n, 0)))
	p.sonido.callar()
	return pico


## Una pelea en la que todo suena y cambia de volumen en cada cuadro, mientras ./sk probar sonido3d --frenado atrasa el hilo del sonido. Si algo
## cambia lo que él está copiando, el programa se cierra (G-35). Con --romper se lo cambia a propósito.
func _frenado() -> Dictionary:
	OS.low_processor_usage_mode_sleep_usec = 500      # cuadros cortos: en cada atraso entran varios
	p.set_process(true)
	var cuadros := 0
	var voces := 0
	var hasta := Time.get_ticks_msec() + int(p.argumentos.segundos) * 1000
	while Time.get_ticks_msec() < hasta:
		await get_tree().process_frame
		cuadros += 1
		var decibeles := -float(cuadros % 20)
		for nombre: String in ["RAIN", "WIND", "FIRE"]:
			p.sonido._sin_parar(nombre, decibeles, 0, 0.0)
		p.sonido.tocar(["GONG", "NO_A1", "BUILT"][cuadros % 3], decibeles, (cuadros % 19 - 9) / 100.0)
		voces += p.sonido._voces.filter(func(v: Node) -> bool: return v.playing).size()
		if p.argumentos.has("romper") and cuadros % 16 == 0:      # si es en todos, lo que se libera se usa de nuevo enseguida, y no se nota
			_romper(decibeles)
	return {"cuadros": cuadros, "voces": voces / float(cuadros)}


func _romper(decibeles: float) -> void:
	for quien: AudioStreamPlayer in p.sonido._bucles.values() + p.sonido._voces:
		if quien.playing:
			quien.volume_db = decibeles
