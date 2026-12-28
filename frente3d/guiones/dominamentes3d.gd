# Lo que acompaña al Dominamentes de los japoneses y no es su cuerpo (arte/unidades/dominamentes.py): la nube de cada pie, la luz que junta en la mano, el poder y la despedida.
# Sale de la foto de la simulación: es sólo aspecto. Cuelga de dioses_sabios3d.gd, que le pasa empezar(), dios(), poder() y subir().
#
# El poder, en tres tiempos (DURA, en segundos de verdad, vaya la partida a la velocidad que vaya):
#   junta   la luz de la mano crece y chupa hilos del aire, mientras en el suelo se dibuja hasta dónde llega: la zona de UnitGod::cast_power
#   golpe   una onda la recorre del medio al borde, y a cada uno de los alcanzados se le prende una corona de hilos en la cabeza, atada con un hilo a la mano del dios
#   tira    por los hilos corre hacia la mano lo que les saca; las coronas se achican, saltan, y la mano se apaga
# Dónde están sus manos y sus pies se lee del modelo, cuadro por cuadro (metadata/lugares de dominamentes.tres y la textura de sus huesos).
# Cuatro órdenes de dibujo y dos luces, y ninguna si no está; cuántas partículas, según Nivel3D («particulas»). 7k-moderno. GPL-3.0-or-later.
extends Node3D

const MODELO := "res://arte/unidades/dominamentes"
const DURA := 2.8
const GOLPE := 0.06                  # en qué parte de DURA sale la onda
const VIOLETA := Color(0.62, 0.24, 1.0)
const ROSA := Color(1.0, 0.52, 0.96)
const CLARO := Color(0.93, 0.80, 1.0)

enum { HUMO, CHISPA, HALO, ESTELA }       # qué es una partícula: dominamentes_luz.gdshader

var de_donde: Callable               # (Vector2, alto) -> el punto del mundo sobre el suelo

var _nubes := Estelas3D.nodo("res://sombreadores/dominamentes_nube.gdshader", {"humo": "res://arte/normandos/humo_color.webp"}, QuadMesh.new())
var _suelo := Estelas3D.nodo("res://sombreadores/dominamentes_suelo.gdshader", {}, _pano())
var _luz := Estelas3D.nodo("res://sombreadores/dominamentes_luz.gdshader", {"humo": "res://arte/normandos/humo_color.webp"}, QuadMesh.new())
var _hilos := Estelas3D.nodo("res://sombreadores/dominamentes_hilo.gdshader", {}, _tira(20))
var _coronas := Estelas3D.nodo("res://sombreadores/dominamentes_corona.gdshader", {}, _anillo(28))
var _lamparas: Array[OmniLight3D] = []
var _van := 0
var _reloj := 0.0
var _parte := 1.0                    # Nivel3D «particulas»
var _mundo := -1                     # Mundos3D.actual, la última vez que se miró
var _dioses := {}                    # id -> {donde, mano, pies, visto}
var _poderes: Array[Dictionary] = []
var _huesos: Image
var _columnas := {}
var _clips := {}
var _lugares := {}


func _ready() -> void:
	for n: MultiMeshInstance3D in [_suelo, _nubes, _coronas, _hilos, _luz]:
		add_child(n)
	_coronas.material_override.render_priority = 2
	_hilos.material_override.render_priority = 2
	_luz.material_override.render_priority = 3
	for k in 2:
		var l := OmniLight3D.new()
		l.shadow_enabled = false
		l.visible = false
		l.omni_attenuation = 1.5
		l.light_specular = 0.7
		add_child(l)
		_lamparas.append(l)


static func _pano() -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2(9.6, 9.6)
	p.subdivide_width = 47
	p.subdivide_depth = 47
	return p


# Una tira de n tramos: x es a lo largo (0 a 1), y para qué lado (-1 o 1). El sombreador la curva y la pone de cara a la cámara
static func _tira(n: int) -> ArrayMesh:
	var v := PackedVector3Array()
	var t := PackedInt32Array()
	for i in n + 1:
		v.append(Vector3(i / float(n), -1, 0))
		v.append(Vector3(i / float(n), 1, 0))
		if i < n:
			t.append_array([i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3])
	return _malla(v, t)


# Una faja redonda, de radio 1 y alto 1, para la corona de cada alcanzado
static func _anillo(n: int) -> ArrayMesh:
	var v := PackedVector3Array()
	var t := PackedInt32Array()
	for i in n + 1:
		v.append(Vector3(i / float(n), 0, 0))
		v.append(Vector3(i / float(n), 1, 0))
		if i < n:
			t.append_array([i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3])
	return _malla(v, t)


static func _malla(v: PackedVector3Array, t: PackedInt32Array) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_INDEX] = t
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


# ---------- dónde está cada parte del cuerpo

func _leer_modelo() -> void:
	var e: Node = (load(MODELO + ".glb") as PackedScene).instantiate()
	var m: Dictionary = e.get_meta("tropa")
	e.free()
	_huesos = m.huesos
	_columnas = m.columnas
	_clips = m.clips
	_lugares = (load(MODELO + ".tres") as Material).get_meta("lugares", {})


## Una parte del cuerpo ("palma", "pie_i", "pie_d", "pecho", "cabeza") en los ejes del dios, en ese momento.
func lugar(que: String, clip: String, t: float) -> Vector3:
	if _huesos == null:
		_leer_modelo()
	var de: Array = _lugares[que]
	var c: Array = _clips.get(clip, _clips.quieto)
	var f: float = c[0] + (fposmod(t, c[1]) if c[2] else clampf(t, 0.0, c[1])) * Tropa.FPS
	var y := mini(int(f), _huesos.get_height() - 1)
	return _en_fila(de, y).lerp(_en_fila(de, mini(y + 1, _huesos.get_height() - 1)), f - floorf(f))


func _en_fila(de: Array, y: int) -> Vector3:
	var p: Vector3 = de[1]
	var k: int = _columnas[de[0]] * 3
	var r := Vector3.ZERO
	for e in 3:
		var c := _huesos.get_pixel(k + e, y)
		r[e] = c.r * p.x + c.g * p.y + c.b * p.z + c.a
	return r


# ---------- poner una cosa

func _poner_nube(p: Vector3, talla: float, c: Color, tapa: float, azar: float, luz: float, vieja: float) -> void:
	if tapa > 0.01:
		Estelas3D.poner(_nubes, Transform3D(Basis().scaled(Vector3.ONE * talla), p), c, Color(tapa, fposmod(azar, 1.0), luz, vieja))


func _poner_luz(p: Vector3, talla: float, c: Color, fuerza: float, azar: float, clase: int, edad := 0.5) -> void:
	if fuerza > 0.01:
		Estelas3D.poner(_luz, Transform3D(Basis().scaled(Vector3.ONE * talla), p), c, Color(fuerza, fposmod(azar, 1.0), clase, edad))


# Un hilo de a hasta b, que pasa cerca de medio. edad: por dónde va lo que corre por adentro, y cuánto queda de él: ver el sombreador
func _poner_hilo(a: Vector3, b: Vector3, medio: Vector3, c: Color, fuerza: float, ancho: float, azar: float, corre: float) -> void:
	if fuerza > 0.01:
		Estelas3D.poner(_hilos, Transform3D(Basis(b - a, medio - (a + b) * 0.5, Vector3(0, 0, 1)), a), Color(c.r, c.g, c.b, ancho), Color(fuerza, fposmod(azar, 1.0), corre, 0))


func _lampara(p: Vector3, c: Color, fuerza: float, alcance: float) -> void:
	if _van < _lamparas.size() and fuerza > 0.03:
		var l := _lamparas[_van]
		_van += 1
		l.position = p
		l.light_color = c
		l.light_energy = fuerza
		l.omni_range = alcance


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_van = 0
	_parte = Nivel3D.de("particulas")
	if _mundo != Mundos3D.actual:
		_mundo = Mundos3D.actual
		for n: MultiMeshInstance3D in [_suelo, _luz, _hilos, _coronas, _nubes]:
			(n.material_override as ShaderMaterial).set_shader_parameter("claro", 1.0 if _mundo == Mundos3D.NEVADO else 0.0)
	for n: MultiMeshInstance3D in [_nubes, _suelo, _luz, _hilos, _coronas]:
		n.set_meta("cuantos", 0)


# ---------- el dios, en cada cuadro

func dios(id: int, donde: Transform3D, clip: String, t: float, anda: bool, azar: float) -> void:
	var d: Dictionary = _dioses.get(id, {})
	var ahora := {}
	for que: String in ["palma", "pie_i", "pie_d"]:
		ahora[que] = lugar(que, clip, t)
	if d.is_empty() or d.clip != clip:      # el cuerpo tarda en pasar de un movimiento a otro (Entidades3D.CAMBIO), y lo que lleva va con él
		d = {"clip": clip, "cambia": _reloj, "antes": d.get("ahora", ahora)}
	d.ahora = {}
	var pasa := clampf((_reloj - d.cambia) / Entidades3D.CAMBIO, 0.0, 1.0)
	for que: String in ahora:
		d.ahora[que] = (d.antes[que] as Vector3).lerp(ahora[que], pasa)
	d.donde = donde
	_dioses[id] = d
	var muere := clip == "morir"
	var queda := smoothstep(1.35, 0.35, t) if muere else 1.0
	for k in 2:
		_nube_del_pie(donde, d.ahora[["pie_i", "pie_d"][k]], azar + k * 0.37, queda, anda, k)
	if muere:
		_irse(donde, t, azar)
	else:
		_mano(donde, d.ahora.palma, clip, t, azar, anda)


# Corre con una nube en cada pie: un vellón apretado que gira debajo de la planta, y una cola que se deshilacha hacia atrás
func _nube_del_pie(donde: Transform3D, pie: Vector3, azar: float, queda: float, anda: bool, cual: int) -> void:
	var n := maxi(int(13 * minf(_parte, 1.4)), 7)
	for k in n:
		var q := (k + 0.5) / n
		var a := k * 2.39996 + _reloj * (0.55 + 0.25 * q) + cual * 2.0
		var lejos := sqrt(q) * 0.30
		var late := 1.0 + 0.07 * sin(_reloj * 1.7 + k * 1.9)
		_poner_nube(donde * (pie + Vector3(sin(a) * lejos, -0.13 - 0.05 * cos(k * 2.3 + _reloj * 0.8) + 0.10 * q * q, cos(a) * lejos * 1.15 - 0.05)), (0.50 - 0.16 * q) * late,
				Color(0.80, 0.75, 0.96).lerp(Color(1.0, 0.92, 0.80), 0.5 * float(k % 4 == 0)), 0.86 * queda, k * 0.37 + azar, 0.10, 0.10 + 0.25 * q)
	var m := maxi(int(12 * _parte), 6)
	for k in m:
		var f := fposmod(k / float(m) + _reloj * (0.85 if anda else 0.26) + cual * 0.05, 1.0)
		var a := k * 2.7 + azar * 9.0
		var atras := f * (1.75 if anda else 0.62)
		_poner_nube(donde * (pie + Vector3(0.16 * sin(a + _reloj * 1.3) * (0.3 + f), -0.10 + 0.16 * f + 0.05 * sin(a * 1.7), -0.16 - atras)), 0.34 + 0.22 * f,
				Color(0.72, 0.66, 0.94).lerp(Color(0.36, 0.40, 0.55), f), 0.62 * queda * smoothstep(0.0, 0.12, f) * (1.0 - f), k * 0.41 + azar, 0.08, 0.25 + 0.75 * f)
	for k in int(3 * _parte):                    # polvo de luz que se le cae
		var f := fposmod(k / 3.0 + _reloj * 0.30 + azar, 1.0)
		_poner_luz(donde * (pie + Vector3(0.34 * sin(k * 2.1 + floorf(_reloj * 0.30 + k / 3.0 + azar) * 1.9), -0.15 - 0.35 * f, -0.25 * cos(k * 3.3) - 0.3 * f)), 0.055, CLARO, 0.8 * sin(f * PI) * queda, k * 0.3 + azar, CHISPA)


# La luz de la palma: el corazón, su halo, los hilos que le dan vuelta y los que le llegan del aire. Con el poder, primero chupa, después estalla y después tira
func _mano(donde: Transform3D, palma: Vector3, clip: String, t: float, azar: float, anda: bool) -> void:
	var p := donde * palma
	var junta := 0.0
	var suelta := 0.0
	if clip == "atacar_1":
		junta = smoothstep(0.0, 0.17, t) * smoothstep(0.30, 0.22, t)
		suelta = smoothstep(0.20, 0.25, t) * smoothstep(1.15, 0.30, t)
	var late := 0.5 + 0.5 * sin(_reloj * 2.3 + azar * 6.0)
	var talla := 0.17 + 0.02 * late + 0.10 * junta + 0.15 * suelta
	var fuerza := (0.72 if anda else 0.85) + 0.12 * late + 0.7 * junta + 0.9 * suelta
	_poner_luz(p, talla * 4.6, VIOLETA, 0.36 * fuerza, azar, HALO)
	_poner_luz(p, talla * 1.35, VIOLETA.lerp(ROSA, 0.35), fuerza, azar + 0.3, ESTELA)
	_poner_luz(p, talla * 0.80, CLARO, 0.9 * fuerza, azar + 0.6, HALO)
	var ejes := donde.basis.orthonormalized()
	for k in maxi(int(5 * _parte), 3):           # los hilos que le dan vuelta: arcos de un ovillo
		var a := _reloj * (1.5 + 0.22 * k) * (1.0 if k % 2 else -1.0) + k * 2.1
		var giro := Basis(ejes.x.rotated(ejes.y, k * 1.3), k * 0.9 + 0.3 * sin(_reloj * 0.7 + k))
		var r := talla * (1.05 + 0.25 * sin(k * 2.2 + _reloj))
		var u := giro * Vector3(cos(a), 0, sin(a)) * r
		var v := giro * Vector3(cos(a + 2.2), 0, sin(a + 2.2)) * r
		_poner_hilo(p + u, p + v, p + (u + v).normalized() * r, ROSA.lerp(VIOLETA, fposmod(k * 0.4, 1.0)), 0.65 * fuerza, 0.013, k * 0.21, fposmod(_reloj * 0.9 + k * 0.3, 1.0))
	var n := int((4 + 14 * junta) * _parte)
	for k in n:                                  # lo que le llega del aire
		var f := fposmod(k * 0.618 + _reloj * (0.45 + 1.6 * junta), 1.0)
		var turno := floorf(k * 0.618 + _reloj * (0.45 + 1.6 * junta))
		var va := Vector3(sin(k * 2.4 + turno * 1.7), 0.25 + 0.75 * sin(k * 1.7 + turno), cos(k * 2.4 + turno * 1.7)).normalized() * (0.62 + 0.75 * junta) * pow(1.0 - f, 1.4)
		_poner_luz(p + va.rotated(ejes.y, f * 1.8), 0.075 + 0.05 * junta, ROSA.lerp(CLARO, f), 0.9 * sin(f * PI) * (0.55 + junta), k * 0.37, CHISPA)
	if suelta > 0.0 and t < 0.55:
		_poner_luz(p, 0.6 + 1.5 * smoothstep(0.22, 0.50, t), VIOLETA.lerp(ROSA, 0.4), 0.55 * smoothstep(0.52, 0.24, t), azar, HALO)
	_lampara(p + ejes.z * 0.10, VIOLETA.lerp(ROSA, 0.3), 1.1 * fuerza + 2.4 * suelta, 2.0 + 1.4 * suelta)


# Se va como en 1997: gira, los hilos de su seda lo envuelven en vueltas que se cierran hacia arriba, y no queda nada
func _irse(donde: Transform3D, t: float, azar: float) -> void:
	var f := clampf(t / 1.8, 0.0, 1.0)
	var sube := sin(clampf(f * 1.08, 0.0, 1.0) * PI)
	var n := maxi(int(22 * _parte), 10)
	for k in n:
		var q := k / float(n)
		var nace := clampf((f - q * 0.22) / 0.72, 0.0, 1.0)
		var a := k * 2.39996 - t * (7.0 + 2.0 * sin(k * 1.7)) - 2.5 * nace * nace
		var r := (0.55 + 0.75 * sin(PI * clampf(q * 0.8 + 0.2, 0.0, 1.0))) * sin(PI * clampf(nace * 0.88 + 0.12, 0.0, 1.0))
		var y := -1.15 + 2.6 * q + 0.9 * nace * nace
		var u := Vector3(sin(a) * r, y, cos(a) * r)
		var v := Vector3(sin(a + 1.9) * r * 0.92, y + 0.20, cos(a + 1.9) * r * 0.92)
		_poner_hilo(donde * u, donde * v, donde * (Vector3(sin(a + 0.95) * r, y + 0.10, cos(a + 0.95) * r)), [VIOLETA, ROSA, Color(1.0, 0.78, 0.42)][k % 3], 1.15 * sin(nace * PI), 0.034 - 0.018 * nace, k * 0.17, nace)
	for k in int(34 * _parte):
		var nace := fposmod(k * 0.381, 1.0) * 0.62
		var h := clampf((f - nace) / 0.36, 0.0, 1.0)
		var a := k * 2.39996 + azar * 6.0 + h * 2.4
		var lejos := 0.20 + 0.55 * fposmod(k * 0.618, 1.0) + 0.35 * h
		_poner_luz(donde * Vector3(sin(a) * lejos, -1.0 + 2.4 * fposmod(k * 0.381 + 0.1, 1.0) + 1.1 * h * h, cos(a) * lejos), 0.07 + 0.06 * fposmod(k * 0.77, 1.0), ROSA.lerp(CLARO, fposmod(k * 0.29, 1.0)), 1.2 * sin(h * PI), k * 0.37, CHISPA)
	for k in int(8 * _parte):
		var h := clampf((f - 0.12 - 0.06 * k) / 0.5, 0.0, 1.0)
		_poner_luz(donde * Vector3(0.45 * sin(k * 2.3), -0.7 + 0.32 * k + 0.6 * h, 0.45 * cos(k * 2.3)), 0.9 + 0.7 * h, VIOLETA, 0.30 * sin(h * PI), k * 0.23, HUMO, h)
	_poner_luz(donde * Vector3(0, 0.3 + 0.8 * f, 0), 1.2 + 1.4 * f, VIOLETA, 0.45 * sube, azar, HALO)
	_poner_luz(donde * Vector3(0, 1.2, 0), 0.80 * smoothstep(0.80, 0.93, f), VIOLETA.lerp(ROSA, 0.4), 0.9 * smoothstep(1.0, 0.92, f) * smoothstep(0.80, 0.90, f), azar, HALO)
	_lampara(donde * Vector3(0, 0.4, 0.4), VIOLETA.lerp(ROSA, 0.3), 3.6 * sube, 5.5)


# ---------- el poder

## Lo usó ahí: centro, en x, z del mundo. a: los id de la gente ajena que alcanza.
func poder(id: int, centro: Vector2, azar: float, a: Array[int]) -> void:
	_poderes.append({"id": id, "donde": centro, "hace": 0.0, "azar": azar, "a": a})


func _poner_poder(o: Dictionary, lugares: Dictionary) -> void:
	var h: float = o.hace / DURA
	var medio: Vector3 = de_donde.call(o.donde, 0.0)
	Estelas3D.poner(_suelo, Transform3D(Basis(), medio), VIOLETA, Color(h, o.azar, 0, 0))
	var d: Dictionary = _dioses.get(o.id, {})
	var mano: Vector3 = d.donde * (d.ahora.palma as Vector3) if d else medio + Vector3.UP * Entidades3D.VUELO
	var pega := smoothstep(GOLPE - 0.03, GOLPE + 0.04, h) * smoothstep(1.0, 0.45, h)
	_lampara(medio + Vector3.UP * 1.3, VIOLETA, 4.2 * pega, 6.5)
	for k in int(26 * _parte):                   # lo que se levanta del suelo detrás de la onda
		var q := Vector2(fposmod(k * 0.7549 + o.azar, 1.0), fposmod(k * 0.5698 + o.azar * 3.0, 1.0)) * 8.0 - Vector2.ONE * 4.0
		if absf(q.x) + absf(q.y) * 0.5 > 4.2:
			continue
		var f: float = (h - GOLPE - 0.06 * q.length() * 0.55) / (0.34 + 0.12 * fposmod(k * 0.31, 1.0))
		if f > 0.0 and f < 1.0:
			var p: Vector3 = de_donde.call(o.donde + q, 0.12 + 0.9 * f * f)
			if k % 3:
				_poner_luz(p, 0.08, ROSA.lerp(CLARO, fposmod(k * 0.4, 1.0)), sin(f * PI), k * 0.37, CHISPA)
			else:
				_poner_luz(p, 0.9 + 0.8 * f, VIOLETA, 0.26 * sin(f * PI), k * 0.23, HUMO, f)
	var n := 0
	for id: int in o.a:
		if not lugares.has(id):
			continue
		var p: Vector3 = lugares[id]
		n += 1
		var suyo := fposmod(id * 0.618, 1.0)
		var tarda := GOLPE + 0.022 * Vector2(p.x - o.donde.x, p.z - o.donde.y).length() + 0.03 * suyo      # la onda le llega
		var f := clampf((h - tarda) / (0.97 - tarda), 0.0, 1.0)
		if f <= 0.0 or f >= 1.0:
			continue
		var cabeza := p + Vector3.UP * 0.92
		var prende := smoothstep(0.0, 0.10, f)
		var suelta := smoothstep(1.0, 0.80, f)
		var fuerza := prende * suelta
		# la corona: dos fajas de hilos que giran cruzadas, se le cierran sobre la frente y al final saltan
		var r := lerpf(0.75, 0.29, prende) + 0.05 * smoothstep(0.70, 0.80, f) + 0.45 * smoothstep(0.84, 1.0, f)
		for k in 2:
			var b := Basis(Vector3(cos(id + k * 1.6), 0, sin(id + k * 1.6)).normalized(), 0.26 + 0.12 * sin(_reloj * 2.0 + id)) * Basis(Vector3.UP, _reloj * (3.4 if k else -2.6) + id)
			Estelas3D.poner(_coronas, Transform3D(b.scaled(Vector3(r, 0.20 + 0.10 * k, r)), cabeza - Vector3.UP * (0.10 + 0.04 * k)), VIOLETA if k else ROSA, Color(fuerza, suyo + k * 0.4, f, 0))
		_poner_luz(cabeza, 0.75 + 0.9 * smoothstep(0.10, 0.0, f), VIOLETA, 0.30 * fuerza + 0.5 * smoothstep(0.12, 0.02, f) * prende, suyo, HALO)
		if n > 30:                               # de ahí en más, la corona alcanza para entender
			continue
		# el hilo que lo ata a la mano, y lo que le saca
		var alto := cabeza.lerp(mano, 0.45) + Vector3(sin(id * 1.7 + _reloj * 1.4) * 0.22, 0.75, cos(id * 2.3 + _reloj * 1.2) * 0.22)
		for k in 2 if _parte >= 1.0 else 1:
			_poner_hilo(cabeza, mano, alto + Vector3(sin(id + k * 3.0 + _reloj * 2.1), 0.4 * k, cos(id + k * 2.0 - _reloj * 1.7)) * 0.16, ROSA.lerp(VIOLETA, 0.6 * k), fuerza * smoothstep(0.04, 0.22, f) * (0.95 - 0.35 * k), 0.034 - 0.010 * k,
					suyo + k * 0.5, fposmod(_reloj * 1.15 + suyo + k * 0.37, 1.0))
		for k in int(3 * _parte):
			var g := fposmod(_reloj * 0.75 + suyo + k / 3.0, 1.0)
			var va := cabeza.lerp(mano, g) + (alto - (cabeza + mano) * 0.5) * 4.0 * 0.5 * g * (1.0 - g)
			_poner_luz(va, 0.13 * (1.0 - 0.4 * g), CLARO, 1.1 * fuerza * sin(g * PI) * smoothstep(0.10, 0.25, f), k * 0.3 + suyo, CHISPA)


## Después de poner todo. lugares: id -> dónde se dibujó cada uno. delta = 0 en pausa.
func subir(delta: float, lugares: Dictionary) -> void:
	if _poderes:
		for o in _poderes:
			o.hace += delta
		_poderes = _poderes.filter(func(o: Dictionary) -> bool: return o.hace < DURA)
		for o in _poderes:
			_poner_poder(o, lugares)
	elif _dioses.size() > 8:
		_dioses.clear()
	for k in _lamparas.size():
		_lamparas[k].visible = k < _van
	for n: MultiMeshInstance3D in [_nubes, _suelo, _luz, _hilos, _coronas]:
		Estelas3D.subir_uno(n)
