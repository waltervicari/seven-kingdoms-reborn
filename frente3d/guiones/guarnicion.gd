# La tropa de la propuesta: guardia del portón, reserva, una patrulla que da la vuelta por el camino y una escaramuza
# al pie de la rampa, donde cada pareja se turna para pegar y cubrirse, y en cada vuelta uno cae y otro sale del monte
# a ocupar su lugar. La dibuja tropa.gd.
# Es decorado: no lee ni toca la simulación. Cada soldado es función del reloj, sin memoria: el mismo momento da
# siempre la misma imagen. 7k-moderno. GPL-3.0-or-later.
class_name Guarnicion
extends Node3D

const SOLDADO := "res://arte/normandos/soldado.glb"
const PASO := 1.1                        # celdas por segundo al caminar
const POR_CICLO := 0.75                  # celdas que avanza en un ciclo de "caminar"
const GOLPE := 0.355                     # segundo de "atacar_*" en que la hoja llega
const CUBIERTO := 0.13                   # segundo de "cubrirse" en que el escudo ya está arriba
const COMBATE := Vector2(-1.35, -4.0)    # al pie de la rampa
# la patrulla sale por el lado del mar, dobla antes de la playa y vuelve por la otra mano
const RONDA: Array[Vector2] = [Vector2(4.75, 1.50), Vector2(3.6, 1.62), Vector2(1.8, 2.05), Vector2(-1.0, 3.20), Vector2(-3.8, 4.05),
	Vector2(-6.5, 3.95), Vector2(-8.6, 3.75), Vector2(-10.0, 3.35), Vector2(-10.9, 3.25), Vector2(-11.55, 3.50), Vector2(-11.85, 4.10),
	Vector2(-11.55, 4.70), Vector2(-10.9, 4.95), Vector2(-10.0, 4.90), Vector2(-8.6, 4.75), Vector2(-6.5, 4.68), Vector2(-3.8, 4.80),
	Vector2(-1.0, 3.95), Vector2(1.8, 3.05), Vector2(3.6, 3.12), Vector2(4.75, 3.20), Vector2(5.35, 2.95), Vector2(5.60, 2.35), Vector2(5.35, 1.75)]
# el duelo donde uno cae: el de casa no se mueve; los otros dos se turnan en dos puestos, así ninguno pisa al que cayó
const DUELO := Vector2(-3.45, -4.45)
const PUESTOS: Array[Vector2] = [Vector2(-3.09, -3.52), Vector2(-3.87, -3.54)]
const SENDAS: Array[Array] = [        # salen de abajo del roble del oeste, donde la copa los tapa, y rodean al caído
	[Vector2(-5.9, -4.0), Vector2(-5.05, -3.62), Vector2(-4.45, -2.95), Vector2(-4.0, -2.2), Vector2(-3.4, -2.35), Vector2(-3.12, -2.95), Vector2(-3.09, -3.52)],
	[Vector2(-5.9, -4.0), Vector2(-5.05, -3.62), Vector2(-4.4, -3.35), Vector2(-3.87, -3.54)]]
const LLEGA := 4.6                       # del ciclo del duelo: cuándo entra en guardia el que viene
const CAE := 13.2                        # cuándo le entra el último golpe
const CICLO := 13.5                      # cada cuánto sale uno
const SE_HUNDE := 21.6                   # cuándo se lo empieza a tragar la tierra
const HUNDIRSE := 3.6                    # y cuánto tarda en irse
const DESFASE := 6.9                     # por dónde va la patrulla en el momento 0

@export_range(0, 7) var reino := 2
@export_range(0, 7) var enemigo := 1

var terreno: Terreno

var _tropa: Tropa
var _ronda := Recorrido.new(RONDA)
var _relevo: Recorrido                   # por donde los de refuerzo van y vienen
var _puestos: Array[Dictionary] = []


func _ready() -> void:
	var azar := RandomNumberGenerator.new()
	azar.seed = 1066
	_formar(azar)
	_tropa = Tropa.new()
	_tropa.add_to_group("tropa")
	add_child(_tropa)                    # antes de preparar: fuera del árbol, la animación se hornea quieta
	_tropa.preparar(SOLDADO, _puestos.size())
	_tropa.en_terreno(true)


func _formar(azar: RandomNumberGenerator) -> void:
	# reserva: dos filas al sur, cada uno parado a su manera; dos conversan
	var esperas := ["quieto", "quieto_2", "quieto", "quieto_3", "quieto", "quieto_3", "quieto", "quieto_2", "quieto_3", "quieto"]
	for i in 10:
		var g := azar.randf_range(-0.44, 0.44)
		if i == 2: g = 0.95
		if i == 3: g = -1.05
		_alistar(Vector2(2.4 + (i % 5) * 0.66, 3.95 + (i / 5) * 0.82) + _corrido(azar, 0.09), g, esperas[i], azar, true)
	_alistar(Vector2(4.62, 0.52), -0.16, "quieto_2", azar, true)      # guardia del portón
	_alistar(Vector2(6.42, 0.62), 0.30, "quieto", azar, true)
	for i in 8:                                                       # patrulla de a dos por el camino
		_alistar(Vector2(0.24 if i % 2 else -0.24, -(i / 2) * 0.95) + _corrido(azar, 0.05), 0.0, "patrulla", azar, true)
	# escaramuza: los de casa cierran la rampa y los otros vienen del sur
	var plan_duelo := {"dura": CICLO, "corre": 6.1, "golpes": [
			{"t": 0.7, "quien": 1, "con": "atacar_2", "cubre": true}, {"t": 2.0, "quien": 0, "con": "atacar_1", "cubre": true},
			{"t": 3.4, "quien": 0, "con": "atacar_2", "cubre": false}, {"t": 4.6, "quien": 1, "con": "atacar_1", "cubre": true},
			{"t": 6.1, "quien": 1, "con": "atacar_2", "cubre": false}, {"t": 7.3, "quien": 0, "con": "atacar_2", "cubre": true}]}
	for g: Dictionary in plan_duelo.golpes:
		g.t += LLEGA
	plan_duelo.golpes.append({"t": CAE - GOLPE, "quien": 0, "con": "atacar_1", "cubre": false, "mata": true})
	for i in 3:
		_alistar(DUELO if i == 0 else PUESTOS[i - 1], 0.0, "duelo" if i == 0 else "cae", azar, i == 0)
		_puestos[-1].merge({"plan": plan_duelo, "lado": mini(i, 1), "cual": i - 1, "guardia": ["guardia", "guardia_2", "guardia"][i]})
		if i > 0:
			_puestos[-1].senda = _senda(SENDAS[i - 1])
	for i in range(1, 5):
		var c := COMBATE + Vector2((i - 2) * 0.88, sin(i * 2.1) * 0.34)
		var g := azar.randf_range(-0.42, 0.42)
		var d := Vector2(sin(g), cos(g)) * 0.50
		var plan := _pelea(azar, i)
		for lado in 2:
			_alistar(c + d * (1 if lado else -1), g + (PI if lado else 0.0) + azar.randf_range(-0.10, 0.10), "pelea", azar, lado == 0)
			_puestos[-1].plan = plan
			_puestos[-1].lado = lado
			_puestos[-1].guardia = ["guardia", "guardia_2"][(i + lado + (1 if i == 3 else 0)) % 2]
	for i in 3:
		_alistar(COMBATE + Vector2((i - 1) * 1.05 + 0.2, -1.55) + _corrido(azar, 0.10), azar.randf_range(-0.40, 0.40), "ballesta", azar, true)
		_puestos[-1].fase = i * 1.07 + azar.randf() * 0.4
	# tres de refuerzo: llegan en cuña abierta, esperan un rato detrás de la línea y dan la vuelta por el oeste. El radio de
	# las curvas (1,15) es bastante más que lo que se separan a los costados: si no, el de adentro se amontona
	var a := COMBATE + Vector2(0.40, 3.60)
	_relevo = Recorrido.new([a, a + Vector2(-0.22, -0.68), a + Vector2(-0.79, -1.09), a + Vector2(-1.51, -1.09), a + Vector2(-2.08, -0.68),
			a + Vector2(-2.3, 0.0), a + Vector2(-2.3, 0.50), a + Vector2(-2.08, 1.18), a + Vector2(-1.51, 1.59),
			a + Vector2(-0.79, 1.59), a + Vector2(-0.22, 1.18), a + Vector2(0.0, 0.50)] as Array[Vector2])
	for i in 3:
		_alistar(Vector2([-0.66, 0.0, 0.70][i], [-0.90, 0.0, -1.0][i]) + _corrido(azar, 0.05), 0.0, "avanza", azar, false)
	for c in [[Vector2(2.45, 1.10), 2.2, false], [Vector2(-2.95, -0.90), -0.7, true]]:
		_alistar(COMBATE + c[0], c[1], "caido", azar, c[2])


func _alistar(lugar: Vector2, rumbo: float, hace: String, azar: RandomNumberGenerator, propio: bool) -> void:
	# el tono avanza con la proporción áurea: dos vecinos nunca salen parecidos
	_puestos.append({"lugar": lugar, "rumbo": rumbo, "hace": hace, "fase": azar.randf() * 8.0, "propio": propio,
			"tono": fposmod(0.137 + _puestos.size() * 0.61803, 1.0), "talla": azar.randf_range(0.95, 1.05)})


func _corrido(azar: RandomNumberGenerator, cuanto: float) -> Vector2:
	return Vector2(azar.randf_range(-cuanto, cuanto), azar.randf_range(-cuanto, cuanto))


## El intercambio de una pareja: quién pega, cuándo, y si el otro llega a cubrirse. Se repite.
func _pelea(azar: RandomNumberGenerator, cual: int) -> Dictionary:
	var golpes := []
	var t := 0.0
	var ultimo := cual % 2
	for i in 5:
		# casi siempre contesta el que recibió; a veces el mismo insiste
		var quien := ultimo if azar.randf() < 0.25 else 1 - ultimo
		golpes.append({"t": t, "quien": quien, "con": "atacar_1" if azar.randf() < 0.55 else "atacar_2", "cubre": azar.randf() < 0.62})
		ultimo = quien
		t += azar.randf_range(1.15, 2.1)
	return {"golpes": golpes, "dura": t, "corre": azar.randf() * t}


func en_momento(t: float) -> void:
	var cam := get_viewport().get_camera_3d()
	_tropa.nivel(cam != null and cam.position.y < 9.0)
	var contra := enemigo if enemigo != reino else reino % 7 + 1
	for i in _puestos.size():
		var p := _puestos[i]
		var e: Dictionary = {"lugar": p.lugar, "rumbo": p.rumbo, "clip": p.hace, "t": t + p.fase}
		match p.hace:
			"patrulla": _andar(e, p, _ronda, t * PASO + DESFASE, "caminar", t)
			"pelea": _pelear(e, p, t)
			"avanza": _avanzar(e, p, t)
			"ballesta": _tirar(e, p, t)
			"duelo": _batirse(e, p, t)
			"cae": _caer(e, p, t)
			"caido":
				e.clip = "morir"
				e.t = 99.0
		var b := Basis(Vector3.UP, e.rumbo).scaled(Vector3.ONE * p.talla * (0.0001 if e.has("no_esta") else 1.0))
		_tropa.poner(i, Transform3D(b, Vector3(e.lugar.x, terreno.altura(e.lugar.x, e.lugar.y) - e.get("bajo", 0.0), e.lugar.y)), e.clip, e.t,
				Reino.COLORES[reino if p.propio else contra], p.tono, e.get("antes", ""), e.get("antes_t", 0.0), e.get("mezcla", 0.0))
	_tropa.subir()


## Camina por un recorrido, en su lugar de la formación (p.lugar = al costado, adelante). La pisada sale de lo andado.
func _andar(e: Dictionary, p: Dictionary, por: Recorrido, andado: float, clip: String, t: float) -> void:
	var r := por.en(andado + p.lugar.y + 0.05 * sin(t * 0.37 + p.fase), p.lugar.x)
	e.lugar = r[0]
	e.rumbo = r[1]
	e.clip = clip
	e.t = (r[2] / (POR_CICLO * p.talla) + p.fase) * _tropa.clips[clip][1]


## Va hasta detrás de la línea, espera en guardia y da la vuelta para volver a entrar.
func _avanzar(e: Dictionary, p: Dictionary, t: float) -> void:
	const ESPERA := 9.0                   # lo que se quedan en guardia, mirando la pelea
	const ARRANQUE := 0.45               # segundos que tarda en tomar velocidad y en frenar
	var andando := _relevo.largo / PASO + ARRANQUE
	var u := fposmod(t - 3.4 + andando, andando + ESPERA)      # 0 = empieza a caminar; llegan en el segundo 3,4
	var s := 0.0
	if u < andando:
		var x := minf(u, andando - u)
		s = PASO * (x * x / (2.0 * ARRANQUE) if x < ARRANQUE else x - ARRANQUE / 2.0)
		if u > andando / 2.0:
			s = _relevo.largo - s
	else:
		s = _relevo.largo
	_andar(e, p, _relevo, s, "avanzar", 0.0)
	var quieto := smoothstep(0.30, 0.0, minf(u, andando - u)) if u < andando else 1.0
	if quieto > 0.0:
		e.antes = "avanzar"
		e.antes_t = e.t
		e.mezcla = 1.0 - quieto
		e.clip = "guardia_2" if p.lugar.x == 0.0 else "guardia"
		e.t = t + p.fase


## El ballestero pasa casi todo el tiempo apuntando, con el arma al hombro: baja sólo para tensar.
func _tirar(e: Dictionary, p: Dictionary, t: float) -> void:
	const VUELTA := 3.6
	const APUNTADO := 0.19                # segundo del clip en que ya está al hombro; el tiro sale en 0,27
	var u := fposmod(t + p.fase, VUELTA)
	var clip: float = _tropa.clips.ballesta[1]
	if u < clip - APUNTADO:               # tira, baja el arma y tensa
		e.t = APUNTADO + u
	elif u < clip + 0.35:
		e.t = clip
	else:
		e.t = minf((u - clip - 0.35) * 0.45, APUNTADO)      # la sube sin apuro
		e.rumbo += 0.05 * sin((u - clip) * 1.9 + p.fase)    # y sigue a alguien con la mira


## El de casa en el duelo: pelea, remata, y gira a esperar al que sigue en el otro puesto.
func _batirse(e: Dictionary, p: Dictionary, t: float) -> void:
	var de := func(cual: int) -> float: return (PUESTOS[cual] - DUELO).angle_to(Vector2.DOWN)
	var vuelta: float = floorf((t + p.plan.corre) / CICLO)
	var cual := posmod(int(vuelta), 2)
	e.rumbo = lerp_angle(de.call(1 - cual), de.call(cual), smoothstep(LLEGA - 2.6, LLEGA - 1.2, fposmod(t + p.plan.corre, CICLO)))
	_pelear(e, p, t)


## Uno de los dos que se turnan contra él: sale del monte, llega, pelea, cae, queda tendido y se lo traga la tierra.
func _caer(e: Dictionary, p: Dictionary, t: float) -> void:
	var u := fposmod(t + p.plan.corre - p.cual * CICLO, 2.0 * CICLO)
	var frente := (DUELO - p.lugar as Vector2).angle_to(Vector2.DOWN)
	var falta: float = (LLEGA - u) * PASO
	e.rumbo = frente
	if falta > p.senda.largo or u > SE_HUNDE + HUNDIRSE:
		e.no_esta = true
		e.clip = "guardia"
	elif u < LLEGA:
		var r := _en_senda(p.senda, p.senda.largo - falta)
		e.lugar = r[0]
		e.rumbo = lerp_angle(frente, r[1], smoothstep(0.1, 0.6, falta))
		e.clip = "avanzar"
		e.t = (-falta / (POR_CICLO * p.talla) + p.fase) * _tropa.clips.avanzar[1]
		if falta < 0.35:
			e.antes = "avanzar"
			e.antes_t = e.t
			e.mezcla = falta / 0.35
			e.clip = p.guardia
			e.t = t + p.fase
	elif u < CAE:
		_pelear(e, p, t - p.cual * CICLO)
	else:
		e.antes = p.guardia
		e.antes_t = t + p.fase
		e.mezcla = maxf(1.0 - (u - CAE) / 0.08, 0.0)
		e.clip = "morir"
		e.t = u - CAE
		# el golpe lo hace girar mientras cae: así queda tendido a un costado del que viene después
		e.rumbo = frente + (0.55 if p.cual else -0.30) * smoothstep(0.05, 0.55, u - CAE)
		e.bajo = 0.24 * clampf((u - SE_HUNDE) / HUNDIRSE, 0.0, 1.0)      # acostado mide 0,2 de alto


## Camino abierto por los puntos dados: posiciones cada tanto y lo andado hasta cada una.
func _senda(puntos: Array) -> Dictionary:
	var lugar := PackedVector2Array()
	var andado := PackedFloat32Array([0.0])
	for i in puntos.size() - 1:
		for k in 16:
			lugar.append((puntos[i] as Vector2).cubic_interpolate(puntos[i + 1], puntos[maxi(i - 1, 0)], puntos[mini(i + 2, puntos.size() - 1)], k / 16.0))
	lugar.append(puntos[-1])
	for i in lugar.size() - 1:
		andado.append(andado[i] + lugar[i].distance_to(lugar[i + 1]))
	return {"lugar": lugar, "andado": andado, "largo": andado[-1]}


func _en_senda(senda: Dictionary, s: float) -> Array:
	var i := clampi(senda.andado.bsearch(s) - 1, 0, senda.lugar.size() - 2)
	var punto := func(x: float) -> Vector2:
		var j := clampi(senda.andado.bsearch(x) - 1, 0, senda.lugar.size() - 2)
		return (senda.lugar[j] as Vector2).lerp(senda.lugar[j + 1], clampf((x - senda.andado[j]) / maxf(senda.andado[j + 1] - senda.andado[j], 1e-4), 0.0, 1.0))
	var d: Vector2 = punto.call(s + 0.22) - punto.call(s - 0.22)
	if d.length() < 0.01:
		d = senda.lugar[i + 1] - senda.lugar[i]
	return [punto.call(s), atan2(d.x, d.y)]


## Pega, se cubre o recibe según el plan de la pareja; el resto del tiempo, en guardia.
func _pelear(e: Dictionary, p: Dictionary, t: float) -> void:
	var u := fposmod(t + p.plan.corre, p.plan.dura)
	e.clip = p.guardia
	for g: Dictionary in p.plan.golpes:
		if g.has("mata") and p.lado == 1:
			continue                          # a ése le toca caer: lo cuenta _caer
		var clip: String = g.con
		var desde: float = g.t
		if g.quien != p.lado:
			clip = "cubrirse" if g.cubre else "golpeado"
			desde += GOLPE - (CUBIERTO if g.cubre else 0.02)
		var x: float = fposmod(u - desde + 0.5, p.plan.dura) - 0.5
		var dura: float = _tropa.clips[clip][1]
		if x < 0.0 or x > dura + 0.2:
			continue
		if x < dura:
			e.antes = p.guardia
			e.antes_t = e.t
			e.mezcla = maxf(1.0 - x / 0.09, 0.0)
			e.clip = clip
			e.t = x
		else:
			e.antes = clip
			e.antes_t = dura
			e.mezcla = 1.0 - (x - dura) / 0.2
