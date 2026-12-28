# Lo que acompaña al Gran Sanador y no es su cuerpo: la nube con luz adentro, el polvo de luz que le flota alrededor, las plumas que pierde, la luz que junta en las palmas, su
# cura y cómo se va. Lo tiene DiosesSabios3D, que le pasa lo que dice entidades3d.gd; es sólo aspecto. Los sombreadores se llaman gran_sanador_*.gdshader.
#
# La cura, que en la simulación es un instante (UnitGod::cast_power), se cuenta en tres partes: junta la luz contra el pecho hasta los 0,33 s, que es cuando pega; la suelta, y
# una onda recorre los casilleros que alcanza; y a cada curado lo envuelve un rayo y le suben motas. Con el reloj propio, que se para en la pausa.
# Cuántas partículas, según Nivel3D («particulas»). Cuatro órdenes de dibujo, y ninguna si no hay un Sanador. 7k-moderno. GPL-3.0-or-later.
class_name GranSanador3D
extends Node3D

const DURA := 2.4                    # segundos que se ve la cura, vaya la partida a la velocidad que vaya
const TURQUESA := Color(0.42, 0.95, 0.92)
const ORO := Color(1.0, 0.86, 0.52)
const PERLA := Color(0.90, 0.845, 0.80)
const PARDO := Color(0.70, 0.585, 0.54)
## Dónde está la palma izquierda en cada momento de atacar_1: lo dice gran_sanador.py al armarlo
const PALMA := [[0.0, Vector3(1.16, -0.43, 0.82)], [0.1, Vector3(1.04, 0.64, 0.98)], [0.2, Vector3(0.90, 1.08, 0.82)], [0.3, Vector3(0.73, 0.71, 1.60)],
		[0.5, Vector3(0.68, 0.51, 1.70)], [0.8, Vector3(0.68, 0.76, 1.60)], [1.1, Vector3(0.98, 0.27, 1.46)], [1.4, Vector3(1.16, -0.43, 0.82)]]
const EFECTOS := "res://arte/unidades/gran_sanador_efectos_%s_propio.webp"

var mapa: Mapa3D

var _nube := Estelas3D.nodo("res://sombreadores/gran_sanador_nube.gdshader", {"bocanadas": EFECTOS % "nube"}, QuadMesh.new())
var _suelo := Estelas3D.nodo("res://sombreadores/gran_sanador_suelo.gdshader", {}, _pano())
var _brillos := Estelas3D.nodo("res://sombreadores/gran_sanador_brillo.gdshader", {"dibujos": EFECTOS % "luz"}, QuadMesh.new())
var _luces: Array[OmniLight3D] = []
var _curas: Array[Dictionary] = []   # {donde, hace, azar, a: ids de los curados, id: el dios}
var _dioses := {}                    # id -> dónde se lo dibujó
var _anda := {}                      # id -> cuánto avanza, de 0 a 1: la nube no salta de una forma a la otra
var _copos: Array = []               # la nube de este cuadro, para ordenarla de atrás para adelante
var _reloj := 0.0
var _delta := 0.0
var _van := 0


func _ready() -> void:
	for n: Node in [_suelo, _nube, _brillos]:
		add_child(n)
	_brillos.material_override.render_priority = 3
	for k in 3:
		var l := OmniLight3D.new()
		l.shadow_enabled = false
		l.visible = false
		l.omni_attenuation = 1.3
		add_child(l)
		_luces.append(l)


static func _pano() -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2(9.6, 9.6)
	p.subdivide_width = 47
	p.subdivide_depth = 47
	return p


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_delta = delta
	_van = 0
	_copos.clear()
	for n: MultiMeshInstance3D in [_nube, _suelo, _brillos]:
		n.set_meta("cuantos", 0)


## En cada cuadro. donde: cómo se dibujó. clip y t: qué hace. anda: si avanza.
func dios(id: int, donde: Transform3D, clip: String, t: float, anda: bool, azar: float) -> void:
	_dioses[id] = donde
	var m := move_toward(_anda.get(id, 1.0 if anda else 0.0), 1.0 if anda else 0.0, _delta * 1.6)
	_anda[id] = m
	var muere := clip == "morir"
	var queda := smoothstep(1.45, 0.35, t) if muere else 1.0
	var carga := smoothstep(0.02, 0.30, t) * smoothstep(1.25, 0.62, t) if clip == "atacar_1" else 0.0
	_poner_nube(donde, azar, queda, m, carga, clampf(t / 1.6, 0.0, 1.0) if muere else 0.0)
	_polvo(donde, azar, queda, m)
	if clip == "atacar_1":
		_juntar(donde, t, carga, azar)
	if muere:
		_irse(donde, t, azar)
	# la luz que lleva adentro la nube, y la que junta: alumbran su cuerpo y lo de abajo
	_luz(donde * Vector3(0, -0.15 + 0.5 * carga, 0.25 + 1.3 * carga), TURQUESA.lerp(Color.WHITE, 0.25), (0.42 + 0.06 * sin(_reloj * 1.7 + azar * 6.0) + 1.2 * carga) * queda, 3.2 + 2.6 * carga)


static func _parte(k: int, por: float, mas := 0.0) -> float:
	return fposmod(k * por + mas, 1.0)


func _copo(p: Vector3, talla: float, c: Color, tapa: float, azar: float, luz: float, gira: float) -> void:
	if tapa > 0.01:
		_copos.append([p, talla, c, Color(tapa, azar, luz, gira)])


# luz: 0 mota, 1 estrella, 3 pluma, 4 rayo, 5 resplandor. alto: si no es cuadrado
func _brillo(p: Vector3, talla: float, c: Color, fuerza: float, azar: float, cual: int, gira := 0.0, alto := 0.0, blanco := 0.8) -> void:
	if fuerza > 0.01:
		Estelas3D.poner(_brillos, Transform3D(Basis(Vector3(talla, 0, 0), Vector3(0, talla, 0), Vector3(0, 0, alto if alto > 0.0 else talla)), p), Color(c, blanco), Color(fuerza, fposmod(azar, 1.0), cual, gira))


# Una hebra de luz, a lo largo de «hacia»
func _hebra(p: Vector3, hacia: Vector3, ancho: float, c: Color, fuerza: float, azar: float) -> void:
	var largo := hacia.length()
	if fuerza > 0.01 and largo > 0.02:
		var x := hacia / largo
		var z := x.cross(Vector3.UP if absf(x.y) < 0.9 else Vector3.RIGHT).normalized()
		Estelas3D.poner(_brillos, Transform3D(Basis(x * largo, z.cross(x), z * ancho), p), Color(c, 0.8), Color(fuerza, fposmod(azar, 1.0), 2, 0))


# Sale de la nube de la cintura para arriba. Tres pisos: la panza ancha y parda, el cuerpo, y la espuma clara de arriba, que le rodea la faja; al andar, se estira para atrás.
# Se deshace para afuera
func _poner_nube(donde: Transform3D, azar: float, queda: float, anda: float, carga: float, deshace: float) -> void:
	var por := clampf(Nivel3D.de("particulas"), 0.7, 1.4)
	var n := int(48 * por)
	for k in n:
		var q := (k + 0.5) / n
		var piso := 0 if q < 0.30 else 1 if q < 0.72 else 2
		var a: float = k * 2.39996 + _reloj * [0.10, 0.17, 0.24][piso] + azar * 7.0
		var lejos: float = sqrt(_parte(k, 0.7549)) * [0.92, 0.86, 0.42][piso] + [0.0, 0.08, 0.40][piso]
		var alto: float = [-0.90, -0.62, -0.30][piso] + 0.13 * (_parte(k, 0.5698) - 0.5) + 0.05 * sin(k * 1.9 + _reloj * 0.8)
		lejos *= (1.0 + 1.3 * deshace) * (1.0 + 0.17 * sin(3.0 * a + azar * 9.0 - _reloj * 0.2) + 0.10 * sin(5.0 * a + 2.0 + piso))      # con bultos: no es una pelota
		var p := Vector3(sin(a) * lejos * 1.10, alto + 0.35 * deshace * _parte(k, 0.33), cos(a) * lejos * 0.94)
		p.z -= anda * (0.12 + 0.95 * maxf(-p.z, 0.0) + 0.10 * (2 - piso))
		var talla: float = [1.70, 1.45, 0.98][piso] * (0.72 + 0.60 * _parte(k, 0.618)) * (1.0 + 0.05 * sin(_reloj * 0.9 + k)) * (1.0 + 0.5 * deshace)
		var c: Color = PARDO.lerp(PERLA, [0.10, 0.45, 0.95][piso] + 0.25 * (_parte(k, 0.73) - 0.5))
		_copo(donde * p, talla, c, [0.70, 0.88, 0.74][piso] * queda * (1.0 - 0.45 * smoothstep(0.62, 0.95, lejos)), _parte(k, 0.377, azar), (0.20 + 0.05 * sin(_reloj * 1.7 + azar * 6.0) + 0.55 * carga) * (1.25 - 0.45 * piso), k * 1.7 + _reloj * (_parte(k, 0.91) - 0.5) * 0.30)
	for k in int(11 * por):                      # y va dejando copos atrás
		var f := _parte(k, 1.0 / int(11 * por), _reloj * lerpf(0.10, 0.40, anda) + azar)
		var p := Vector3(0.72 * sin(k * 2.1 + azar * 5.0) * (1.0 - 0.3 * f), -0.62 + 0.30 * f * sin(k * 3.3), -0.75 - f * lerpf(0.55, 2.3, anda))
		_copo(donde * p, 1.05 * (1.0 - 0.40 * f), PARDO, 0.55 * queda * sin(f * PI), _parte(k, 0.41), 0.10 * (1.0 - f), k * 2.2 + f)


# En reposo: motas doradas y turquesas que suben despacio alrededor, y cada tanto una pluma que se le cae
func _polvo(donde: Transform3D, azar: float, queda: float, anda: float) -> void:
	var n := int(15 * float(Nivel3D.de("particulas")))
	for k in n:
		var f := _parte(k, 0.381, _reloj * (0.11 + 0.05 * _parte(k, 0.27)) + azar)
		var a := k * 2.39996 + _reloj * 0.35 + azar * 4.0
		var lejos := 0.75 + 0.75 * _parte(k, 0.618)
		var p := donde * Vector3(sin(a) * lejos, -0.75 + 2.5 * f, cos(a) * lejos * 0.8 - anda * f * 1.4)
		_brillo(p, 0.17 + 0.15 * _parte(k, 0.77), ORO if k % 3 else TURQUESA, 0.75 * queda * sin(f * PI) * (0.6 + 0.4 * sin(_reloj * 3.1 + k * 2.0)), k * 0.37, 0, k)
	var f := fposmod(_reloj * lerpf(0.16, 0.34, anda) + azar, 1.0)
	var vez := floorf(_reloj * lerpf(0.16, 0.34, anda) + azar)
	if fposmod(vez * 0.618 + azar, 1.0) < 0.45:
		_pluma(donde * Vector3(1.5 if fposmod(vez * 0.37, 1.0) < 0.5 else -1.5, 0.9, -0.5 - anda * f * 1.8), f, vez * 0.21 + azar, queda * sin(f * PI))


# Baja hamacándose
func _pluma(de: Vector3, f: float, azar: float, tapa: float) -> void:
	var a := f * 9.0 + azar * 20.0
	_brillo(de + Vector3(0.24 * sin(a), -1.9 * f, 0.10 * cos(a)), 0.26, Color(1.0, 0.97, 0.92), clampf(tapa * 1.6, 0.0, 1.0), azar, 3, 0.7 * cos(a) + azar * 6.0)


static func palma(t: float) -> Vector3:
	for k in PALMA.size() - 1:
		if t < PALMA[k + 1][0]:
			return PALMA[k][1].lerp(PALMA[k + 1][1], smoothstep(PALMA[k][0], PALMA[k + 1][0], t))
	return PALMA[-1][1]


# La luz que junta en las palmas: motas y hebras que le llegan de todos lados, cada vez más ligero, y al soltarla, un destello
func _juntar(donde: Transform3D, t: float, carga: float, azar: float) -> void:
	var p := palma(t)
	var destello := smoothstep(0.24, 0.34, t) * smoothstep(0.62, 0.36, t)
	var n := int(13 * float(Nivel3D.de("particulas")))
	for lado in 2:
		var q := Vector3(p.x * (1 - 2 * lado), p.y, p.z)
		var mano := donde * (q + Vector3(0, 0.04, 0.10))
		_brillo(mano, 0.90 + 0.4 * destello, TURQUESA, 0.75 * carga, azar, 5)
		_brillo(mano, 0.40 + 0.25 * carga + 0.35 * destello, TURQUESA, 0.9 * carga + 0.25 * destello, azar, 0, _reloj * 2.0 + lado)
		_brillo(mano, 0.50 + 0.65 * destello, TURQUESA, 0.35 * carga + 0.75 * destello, azar, 1, 0.0, 0.0, 1.0)
		for k in n:                              # llegan antes del golpe
			var f := (t + 0.02 - 0.20 * _parte(k, 0.618)) / 0.20
			if f <= 0.0 or f >= 1.0:
				continue
			var a := k * 2.39996 + lado
			var de := Vector3(sin(a), 0.75 * cos(k * 1.7), cos(a)) * (0.95 + 0.45 * _parte(k, 0.77))
			var lugar := q + de.rotated(Vector3.UP, f * 1.6) * (1.0 - f * f)
			_brillo(donde * lugar, 0.24, TURQUESA if k % 3 else ORO, 1.1 * sin(f * PI), k * 0.31, 0, k)
			if k % 2 == 0:
				var antes := q + de.rotated(Vector3.UP, (f - 0.14) * 1.6) * (1.0 - (f - 0.14) * (f - 0.14))
				_hebra(donde * ((lugar + antes) * 0.5), donde.basis * (lugar - antes) * 1.7, 0.20, TURQUESA, 0.9 * sin(f * PI), k * 0.2)


# Se va para arriba: un rayo que lo envuelve, su polvo que sube y las plumas que quedan bajando
func _irse(donde: Transform3D, t: float, azar: float) -> void:
	var por := float(Nivel3D.de("particulas"))
	var f := clampf(t / 1.8, 0.0, 1.0)
	_brillo(donde * Vector3(0, 0.9, 0), 2.6, TURQUESA.lerp(ORO, 0.35), 0.85 * sin(f * PI), azar, 4, 0.0, 5.0)
	_brillo(donde * Vector3(0, 0.5 + f, 0), 3.4, TURQUESA, 0.42 * sin(f * PI), azar, 5)
	var n := int(64 * por)
	for k in n:
		var nace := _parte(k, 0.618) * 0.62
		var h := (f - nace) / 0.38
		if h <= 0.0 or h >= 1.0:
			continue
		var a := k * 2.39996 + azar * 6.0 + h * 1.5
		var lejos := 0.25 + 1.35 * _parte(k, 0.7549)
		_brillo(donde * Vector3(sin(a) * lejos, -0.6 + 2.0 * _parte(k, 0.381) + 1.5 * h * h, cos(a) * lejos * 0.8), 0.22 + 0.26 * _parte(k, 0.77), ORO if k % 2 else TURQUESA, sin(h * PI) * 1.15, k * 0.37, 1 if k % 7 == 0 else 0, k if k % 7 else 0.0)
	for k in int(12 * por):
		var h := (f - 0.10 - 0.25 * _parte(k, 0.618)) / 0.65
		if h > 0.0 and h < 1.0:
			var a := k * 2.39996
			_pluma(donde * Vector3(sin(a) * (0.7 + 0.9 * _parte(k, 0.77)), 1.6, cos(a) * 0.7), h, k * 0.13 + azar, sin(h * PI))
	_luz(donde.origin + Vector3.UP * (0.4 + f), TURQUESA.lerp(ORO, 0.4), 3.0 * sin(f * PI), 5.5)


# ---------- la cura

## Curó ahí: centro, en x, z del mundo. a: los id de su gente alcanzada.
func curar(id: int, centro: Vector2, azar: float, a: Array[int]) -> void:
	_curas.append({"id": id, "donde": centro, "hace": 0.0, "azar": azar, "a": a})


func _poner_cura(o: Dictionary, lugares: Dictionary) -> void:
	var h: float = o.hace / DURA
	var por := float(Nivel3D.de("particulas"))
	var medio := _sobre(o.donde, 0.0)
	Estelas3D.poner(_suelo, Transform3D(Basis(), medio), TURQUESA, Color(h, o.azar, 0, 0))
	_luz(medio + Vector3.UP * 1.5, TURQUESA, 1.5 * sin(clampf(h * 1.3, 0.0, 1.0) * PI), 6.5)
	var suyo: Transform3D = _dioses.get(o.id, Transform3D(Basis(), medio + Vector3.UP * Entidades3D.VUELO))
	# de las palmas al medio de la zona: dos madejas de hebras que se trenzan
	var baja: float = o.hace / 0.62
	if baja < 1.35:
		var n := int(12 * maxf(por, 0.8))
		for lado in 2:
			var p := palma(0.33 + o.hace)
			var de := suyo * Vector3(p.x * (1 - 2 * lado), p.y, p.z + 0.1)
			for k in n:
				var f := baja - 0.35 * k / n
				if f <= 0.02 or f >= 1.0:
					continue
				var aca := _madeja(de, medio, f, lado, k)
				var va := _madeja(de, medio, minf(f + 0.05, 1.0), lado, k) - aca
				_hebra(aca, va.normalized() * (0.75 - 0.25 * f), 0.30, TURQUESA if k % 3 else ORO, 1.1 * sin(clampf(f * 1.1, 0.0, 1.0) * PI) * (1.0 - 0.5 * k / n), k * 0.17)
				if k % 2:
					_brillo(aca, 0.26, ORO if k % 4 == 1 else TURQUESA, 0.9 * sin(f * PI), k * 0.23, 0, k)
	var pega := smoothstep(0.42, 0.60, o.hace) * smoothstep(1.05, 0.62, o.hace)      # y al llegar, se abre
	_brillo(medio + Vector3.UP * 0.35, 2.6, TURQUESA, 0.7 * pega, o.azar, 5)
	_brillo(medio + Vector3.UP * 0.40, 1.5, TURQUESA, 0.8 * pega, o.azar, 1)
	for k in int(46 * por):                      # polvo de luz que brota en toda la zona, cuando pasa la onda
		var q := Vector2(_parte(k, 0.7549, o.azar), _parte(k, 0.5698, o.azar * 3.0)) * 8.6 - Vector2.ONE * 4.3
		var lejos := maxf(absf(q.y), absf(q.x) + absf(q.y) * 0.5) / 5.2
		var f := (h - 0.06 - 0.34 * lejos - 0.12 * _parte(k, 0.27)) / 0.42
		if lejos > 0.84 or f <= 0.0 or f >= 1.0:
			continue
		_brillo(_sobre(o.donde + q, 0.10 + f * (0.7 + 0.6 * _parte(k, 0.91))) + Vector3(0.12 * sin(f * 6.0 + k), 0, 0), 0.20 + 0.20 * _parte(k, 0.618), TURQUESA if k % 3 else ORO, sin(f * PI) * 0.95, k * 0.37, 0, k)
	var n := 0
	for id: int in o.a:
		if not lugares.has(id):
			continue
		n += 1
		if n > 40:
			break
		var p: Vector3 = lugares[id]
		var lejos := Vector2(p.x, p.z).distance_to(o.donde) / 5.2
		var f := (h - 0.10 - 0.26 * lejos) / 0.60      # cuando le llega la onda
		if f <= 0.0 or f >= 1.0:
			continue
		var fuerza := smoothstep(0.0, 0.18, f) * smoothstep(1.0, 0.55, f)
		_brillo(p + Vector3.UP * 0.80, 0.62, TURQUESA, 0.85 * fuerza, id * 0.37, 4, 0.0, 1.7)
		_brillo(p + Vector3.UP * 0.45, 1.05, TURQUESA, 0.40 * fuerza, 0.0, 5)
		for k in maxi(int(8 * por), 3):          # las motas que le suben, en espiral
			var s := f * 1.5 - 0.5 * _parte(k, 0.618)
			if s <= 0.0 or s >= 1.0:
				continue
			var a := k * 2.39996 + s * 3.4 + id
			var r := 0.30 * (1.0 - 0.45 * s)
			_brillo(p + Vector3(sin(a) * r, 0.05 + s * 1.45, cos(a) * r), 0.24 + 0.08 * _parte(k, 0.77), ORO if k % 3 == 0 else TURQUESA, 1.15 * sin(s * PI), k * 0.21 + id * 0.1, 0, k)
		var fin := smoothstep(0.50, 0.62, f) * smoothstep(0.92, 0.66, f)      # y la estrella de 1997: ya está
		_brillo(p + Vector3.UP * (1.05 + 0.35 * f), 0.50, TURQUESA, 1.0 * fin, 0.0, 1, 0.0, 0.0, 1.0)


func _madeja(de: Vector3, hasta: Vector3, f: float, lado: int, k: int) -> Vector3:
	var s := f * f * (3.0 - 2.0 * f)
	var a := f * 8.0 + lado * PI + k * 0.5
	return de.lerp(hasta + Vector3.UP * 0.15, s) + Vector3(sin(a), 0.0, cos(a)) * 0.34 * sin(f * PI) + Vector3.UP * 0.75 * sin(f * PI)


# ---------- al final de cada cuadro

func _luz(p: Vector3, c: Color, fuerza: float, alcance: float) -> void:
	if _van < _luces.size() and fuerza > 0.05:
		var l := _luces[_van]
		_van += 1
		l.position = p
		l.light_color = c
		l.light_energy = fuerza
		l.omni_range = alcance


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto if mapa else alto, p.y)


## Después de poner todo. lugares: id -> dónde se dibujó cada uno. delta = 0 en pausa.
func subir(delta: float, lugares: Dictionary) -> void:
	for o in _curas:
		o.hace += delta
	_curas = _curas.filter(func(o: Dictionary) -> bool: return o.hace < DURA)
	for o in _curas:
		_poner_cura(o, lugares)
	if _curas.is_empty() and _dioses.size() > 32:
		_dioses.clear()
		_anda.clear()
	var camara := get_viewport().get_camera_3d() if _copos else null
	if camara:                                   # de atrás para adelante: si no, un copo oscuro del fondo tapa a uno claro de adelante
		var ojo := camara.global_position
		_copos.sort_custom(func(a: Array, b: Array) -> bool: return ojo.distance_squared_to(a[0]) > ojo.distance_squared_to(b[0]))
	for q: Array in _copos:
		Estelas3D.poner(_nube, Transform3D(Basis().scaled(Vector3.ONE * q[1]), q[0]), q[2], q[3])
	for k in _luces.size():
		_luces[k].visible = k < _van
	for n: MultiMeshInstance3D in [_suelo, _nube, _brillos]:
		Estelas3D.subir_uno(n)
		if n.visible and n != _nube:
			(n.material_override as ShaderMaterial).set_shader_parameter("reloj", _reloj)
