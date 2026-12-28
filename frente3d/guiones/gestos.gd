# Cómo se mueve el cuerpo de una persona: qué hace, cómo pasa de una cosa a la otra, cómo arranca, frena y dobla. La simulación dice dónde está y en qué anda;
# Entidades3D elige el movimiento y acá se lo hace sin saltos. Uno por persona. Es sólo dibujo: no cambia dónde está nadie ni cuándo pega.
#
# Para el que agrega o cambia movimientos:
#   - Entidades3D llama a vestir() y poner(movimiento, segundo...) en cada cuadro. El segundo de lo que manda no se toca nunca: el golpe cae a los 0,355 s de haber empezado.
#   - Cuánto tarda en irse la pose anterior lo dice el movimiento que llega: TARDA. Mientras se va, sigue corriendo: por eso no hay frenada. Si otro cambio
#     lo agarra por la mitad, se mezclan las tres; el mismo golpe que vuelve a empezar también es un cambio.
#   - Las piernas, la capa y las armas se van cada una a su modo: resto_de, en arte/normandos/huesos.gdshaderinc.
#   - "golpe_y_herida" va derecho a la placa: Tropa.golpe_y_herida(). Un movimiento que empieza en la misma pose en que termina el otro: sin_mezclar.
#
# Corre por cada persona en cada cuadro: lo que se puede se averigua una sola vez, al cambiar de movimiento. paseo_gente.gd lo muestra y lo mide.
# Está también en Rust (rust/src/ubicar.rs): lo que se cambie acá se cambia allá, y «./sk probar rapido» dice si dan distinto.
# 7k-moderno. GPL-3.0-or-later.
class_name Gestos
extends RefCounted

## Segundos que tarda en irse la pose de antes, según cuál llega. Las que faltan, COMUN
const TARDA := {"quieto": 0.42, "caminar": 0.28, "avanzar": 0.26, "guardia": 0.24, "atacar": 0.24, "sigue": 0.12, "ballesta": 0.24, "cubrirse": 0.10, "golpeado": 0.10, "morir": 0.14}      # por cómo empieza su nombre
const COMUN := 0.20
const ENTRE_ESPERAS := 0.85          # y de una manera de esperar a otra
const DEMORA := 0.075                # segundos: el cuerpo sale y llega con impulso, y en las esquinas dobla redondo. Va a lo sumo un décimo de casillero detrás
const GIRA := 12.0                   # qué tan rápido giran las piernas y la cadera
const GIRA_TOPE := 8.0               # radianes por segundo, como mucho, las piernas: media vuelta lleva medio segundo, y no gira como un trompo
const GIRA_ALTO := 21.0              # y la cabeza y los hombros, que van adelante
const TUERCE := 1.2                  # cuánto más, como mucho: huesos.gdshaderinc
const PLANTADO := 0.27               # en qué parte del ciclo de caminar está el pie derecho abajo del cuerpo y el otro pasa al lado: por ahí se arranca
const ESPERAS: Array[String] = ["quieto", "quieto_2", "quieto", "quieto_3"]

var rumbo := 0.0
var quieto_en := Vector2.INF         # dónde está y para dónde mira, si seguir() ya no tiene nada que hacer
var quieto_hacia := 0.0
var corre := Vector2.ZERO            # cada uno está parado un poco a su modo, y no en el medio justo del casillero: una fila no queda hecha con regla
var mira := 0.0                      # ni mira justo para el mismo lado, cuando no camina
var sin_mezclar := false             # lo que viene empieza en la misma pose en que termina lo que está: se apaga sola

var de: Tropa                        # a qué tropa se le pidió lo suyo: vestir()
var _talla := 1.0
var _camina := "caminar"             # el suyo: el joven, el adulto y el mayor no caminan igual
var _paso_suyo := 0.75
var _azar := 0.0
var _nuevo := true                   # recién aparece, o estuvo fuera de la vista: no viene de ninguna parte
var _donde := Vector2.ZERO
var _alto := 0.0                     # hacia dónde miran los hombros
var _gira := 0.0                     # radianes por segundo
var _gira_alto := 0.0
var _fase := 0.0                     # del ciclo de caminar
var _paso := 0.75                    # casilleros por ciclo de lo que camina ahora
var _anduvo := 0.0                   # ciclos en este cuadro
# Lo que manda y hasta dos que se están yendo: su primera fila, lo que dura, si se repite, si camina y en qué segundo va
var _clip := ""
var _anda := false
var _vuelve := false
var _desde := 0.0
var _dura := 1.0
var _t := 0.0
var _anda1 := false
var _vuelve1 := false
var _desde1 := 0.0
var _dura1 := 1.0
var _t1 := 0.0
var _anda2 := false
var _vuelve2 := false
var _desde2 := 0.0
var _dura2 := 1.0
var _t2 := 0.0
var _hecho := 1.0                    # cuánto terminó de reemplazar a la que sigue, de 0 a 1
var _ritmo := 5.0                    # uno sobre los segundos que tarda
var _hecho1 := 1.0
var _ritmo1 := 5.0
var _arranca := false
var _rapido := false                 # un golpe: no hay tiempo de acomodar un pie y después el otro
var _zurdo := false
var _hasta := -1.0                   # cuándo cambia de manera de esperar
var _espera := 0
var _veces := 0
var _reposa := false                 # espera, sin nada que mezclar ni que elegir
var _lento := 0.6                    # a qué velocidad respira
var _girado := INF                   # el rumbo de estos dos
var _co := 0.0
var _se := 0.0
var _color := Color(-1, 0, 0)
var _lineal := Color.BLACK


func _init(azar: float) -> void:
	_azar = azar
	_fase = azar
	_veces = int(azar * 97.0)
	_lento = 0.52 + 0.20 * azar
	corre = Vector2(fmod(azar * 31.7, 1.0) - 0.5, fmod(azar * 57.3, 1.0) - 0.5) * 0.16
	mira = (fmod(azar * 83.1, 1.0) - 0.5) * 0.22


## No se lo dibuja en este cuadro: cuando vuelva, aparece donde esté y haciendo lo que haga.
func perder() -> void:
	_nuevo = true
	quieto_en = Vector2.INF


## Dónde se lo ve, si la simulación lo tiene en p y mira hacia "hacia". pasa: segundos de la simulación desde el cuadro anterior; delta, de reloj.
func seguir(p: Vector2, hacia: float, delta: float, pasa: float) -> Vector2:
	if _nuevo:
		_donde = p
		rumbo = hacia
		_alto = hacia
		_gira = 0.0
		_gira_alto = 0.0
		_anduvo = 0.0
		return p
	if p == _donde and rumbo == hacia and _alto == hacia:      # quieto: hasta que cambie, ni hace falta llamar
		_anduvo = 0.0
		quieto_en = p
		quieto_hacia = hacia
		return p
	quieto_en = Vector2.INF
	if p != _donde:
		var va := (p - _donde) * (1.0 - exp(-pasa / DEMORA))
		_anduvo = va.length()
		if _anduvo < 0.0002:
			va = p - _donde
		_donde += va
	else:
		_anduvo = 0.0
	if rumbo != hacia or _alto != hacia:      # dos resortes bien amortiguados: arrancan y terminan sin tirón
		var d := maxf(delta, pasa)
		var falta := wrapf(rumbo - hacia, -PI, PI)
		var falta_alto := falta + wrapf(_alto - rumbo, -PI, PI)
		var x := GIRA * d
		var e := 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
		var k := (_gira + GIRA * falta) * d
		_gira = (_gira - GIRA * k) * e
		k = (falta + k) * e - falta
		if absf(k) > GIRA_TOPE * d:
			k = GIRA_TOPE * d * signf(k)
			_gira = clampf(_gira, -GIRA_TOPE, GIRA_TOPE)
		falta += k
		x = GIRA_ALTO * d
		e = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
		k = (_gira_alto + GIRA_ALTO * falta_alto) * d
		_gira_alto = (_gira_alto - GIRA_ALTO * k) * e
		falta_alto = (falta_alto + k) * e
		if absf(falta) + absf(falta_alto) < 0.004 and absf(_gira) + absf(_gira_alto) < 0.05:
			falta = 0.0
			falta_alto = 0.0
			_gira = 0.0
			_gira_alto = 0.0
		rumbo = hacia + falta
		_alto = hacia + falta_alto
	return _donde


# Cómo espera ahora: cada uno a su ritmo, y cada tanto cambia
func _esperar(reloj: float) -> String:
	_veces += 1
	_espera = int(fmod(_veces * 0.61803 + _azar * 7.0, 1.0) * 4.0)
	_hasta = reloj + 5.0 + 9.0 * fmod(_veces * 0.41421 + _azar * 13.0, 1.0)
	return ESPERAS[_espera]


## Un cuadro de pantalla. t: en qué segundo del movimiento va; "caminar", "avanzar" y "quieto" no lo miran: siguen solos, cada uno a su modo. inclina: hacia
## dónde se le va la cabeza, si midiera 1, con los pies en su lugar.
func poner(tropa: Tropa, clip: String, t: float, lugar: Vector3, color: Color, delta: float, pasa: float, reloj: float, golpe_y_herida := 0.0, inclina := Vector3.ZERO) -> void:
	var d := maxf(delta, pasa)
	var x := 0.0
	var y := 0.0
	var z := 0.0
	if _reposa and reloj <= _hasta and _hecho >= 1.0 and clip == "quieto" and not _nuevo:      # sigue esperando igual que recién: lo que hace casi todo el mundo, casi siempre
		_t += d * _lento
		if _t >= _dura:
			_t = fposmod(_t, _dura)
		x = _desde + _t * Tropa.FPS
	else:
		_reposa = clip == "quieto"
		if _reposa:
			clip = _esperar(reloj) if reloj > _hasta else ESPERAS[_espera]
			t = -1.0
		elif clip == "caminar":
			clip = _camina
		if clip != _clip or not _vuelve and t + 0.09 < _t or _nuevo:
			_cambiar(clip)
		if _anda:
			_fase += _anduvo / _paso
			if _fase >= 1.0:
				_fase = fposmod(_fase, 1.0)
			_t = _fase * _dura
		elif t < 0.0:
			_t = fposmod(_t + d * _lento, _dura)
		elif _vuelve:
			var va := fposmod(t, _dura)
			if absf(va - _t) > 0.35 and absf(va - _t) < _dura - 0.35 and _hecho >= 1.0:      # la misma guardia, desde otro momento
				_cambiar(clip)
			_t = va
		else:
			_t = clampf(t, 0.0, _dura)
		x = _desde + _t * Tropa.FPS
		if _hecho < 1.0:
			_hecho += d * _ritmo
			if _hecho < 1.0:
				var queda := 1.0 - _hecho * _hecho * (3.0 - 2.0 * _hecho)
				if _anda1:
					_t1 = fposmod(_t1 + _anduvo / _paso * _dura1, _dura1)
				else:
					_t1 = fposmod(_t1 + d, _dura1) if _vuelve1 else minf(_t1 + d, _dura1)
				if _hecho1 < 1.0:
					_hecho1 += d * _ritmo1
					if _hecho1 < 1.0:
						var de_la_otra := queda * (1.0 - _hecho1 * _hecho1 * (3.0 - 2.0 * _hecho1))
						if _anda2:
							_t2 = fposmod(_t2 + _anduvo / _paso * _dura2, _dura2)
						else:
							_t2 = fposmod(_t2 + d, _dura2) if _vuelve2 else minf(_t2 + d, _dura2)
						queda -= de_la_otra
						z = floorf((_desde2 + _t2 * Tropa.FPS) * 8.0 + 0.5) * 128.0 + floorf(de_la_otra * 127.0 + 0.5)
				y = floorf((_desde1 + _t1 * Tropa.FPS) * 8.0 + 0.5) * 128.0 + floorf(queda * 127.0 + 0.5)
				if _arranca or _rapido:
					y = -y
				if _rapido or _zurdo and not _arranca:
					z = -z if z else -128.0
	if _alto != rumbo:
		var k := floorf(clampf((_alto - rumbo) / TUERCE, -1.0, 1.0) * 63.0 + 64.5)
		if k != 64.0:                    # con 64 no gira nada, y a la placa le cuesta igual
			x += k * 16384.0
	if color != _color:
		_color = color
		_lineal = color.srgb_to_linear()
	if rumbo != _girado:
		_girado = rumbo
		_co = cos(rumbo) * _talla
		_se = sin(rumbo) * _talla
	inclina.y += _talla
	tropa.poner_filas(_co, _se, inclina, lugar, _lineal, _azar, x, y, z, golpe_y_herida)


## Puesto en el mundo, con su talla y mirando para donde mira.
func donde(lugar: Vector3) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, rumbo).scaled(Vector3.ONE * _talla), lugar)


## Lo suyo en esa tropa. Devuelve su talla. Hay que llamarla antes de poner().
func vestir(tropa: Tropa) -> float:
	if tropa != de:                  # recién aparece, o cambió de aspecto
		de = tropa
		var cara := tropa.cara_de(_azar)
		_talla = lerpf(0.96, 1.04, _azar) * tropa.talla_de(_azar)
		_camina = tropa.caminan[cara]
		_paso_suyo = tropa.pasos[cara] * _talla
		_nuevo = true
		quieto_en = Vector2.INF
		_girado = INF
	return _talla


static func _suave(x: float) -> float:
	return 1.0 if x >= 1.0 else x * x * (3.0 - 2.0 * x)


static func _de_suave(y: float) -> float:
	return 0.5 - sin(asin(clampf(1.0 - 2.0 * y, -1.0, 1.0)) / 3.0)


static func _tarda(clip: String) -> float:
	return TARDA.get(clip.get_slice("_", 0), COMUN)


func _cambiar(clip: String) -> void:
	var c: Array = de.clips[clip]
	var antes := _clip
	var andaba := _anda
	var a_medias := not _nuevo and _hecho < 0.9      # sigue acomodando los pies del modo en que empezó: si cambiara ahora, saltarían
	if a_medias and not sin_mezclar and _anda1 and _hecho1 >= 1.0 and not _anda and not _arranca and not _rapido and _desde1 == c[0]:
		_retomar(clip)
		return
	if _nuevo:
		_hecho = 1.0
		_hecho1 = 1.0
	elif not sin_mezclar:                # si no, lo que se estaba yendo termina de irse como venía
		var e := _suave(_hecho)
		var pesa1 := (1.0 - e) * _suave(_hecho1)      # hay lugar para dos que se van: si ya eran tres, se deja la que menos se ve
		var pesa2 := 1.0 - e - pesa1
		if pesa2 > 0.001 and e < pesa1 and e < pesa2:
			_desde = _desde1; _dura = _dura1; _vuelve = _vuelve1; _anda = _anda1; _t = _t1
			_desde1 = _desde2; _dura1 = _dura2; _vuelve1 = _vuelve2; _anda1 = _anda2; _t1 = _t2
			_hecho = _de_suave(pesa1 / (pesa1 + pesa2))
		elif pesa2 > pesa1:
			_desde1 = _desde2; _dura1 = _dura2; _vuelve1 = _vuelve2; _anda1 = _anda2; _t1 = _t2
			_hecho = _de_suave(e / (e + pesa2))
		elif pesa2 > 0.001:
			_hecho = _de_suave(e / (e + pesa1))
		_desde2 = _desde1; _dura2 = _dura1; _vuelve2 = _vuelve1; _anda2 = _anda1; _t2 = _t1
		_hecho1 = _hecho
		_ritmo1 = _ritmo
		_desde1 = _desde; _dura1 = _dura; _vuelve1 = _vuelve; _anda1 = _anda; _t1 = _t
		_hecho = 0.0
		_ritmo = 1.0 / (ENTRE_ESPERAS if antes.begins_with("quieto") and clip.begins_with("quieto") else _tarda(clip))
	_clip = clip
	_desde = c[0]
	_dura = c[1]
	_vuelve = c[2]
	_anda = clip.begins_with("caminar") or clip == "avanzar"
	if _anda:
		_paso = _paso_suyo if clip == _camina else Tropa.POR_CICLO * _talla
	var arranca := _anda and not andaba and not _nuevo
	if not sin_mezclar and not a_medias:
		_arranca = arranca
		_rapido = not arranca and _ritmo > 5.5
	sin_mezclar = false
	if arranca and (_hecho1 >= 1.0 or not _anda2):      # el primer paso: un pie queda plantado y el otro sale. Si apenas había frenado, sigue con el paso que traía
		_fase = PLANTADO + (0.5 if _azar * 11.0 - floorf(_azar * 11.0) < 0.5 else 0.0)
	elif andaba and not _anda and not a_medias:      # y el último: primero se acomoda el pie que va por el aire
		_zurdo = _fase < 0.5
	_t = (_azar * 5.0 + _veces) if clip.begins_with("quieto") else 0.0
	_nuevo = false


# Estaba frenando y sigue: se deshace la frenada por donde venía. Lo que queda de una pose es lo que falta de la otra, así que ni el pie se entera
func _retomar(clip: String) -> void:
	var d := _desde; var u := _dura; var v := _vuelve; var t := _t
	_desde = _desde1; _dura = _dura1; _vuelve = _vuelve1; _t = _t1
	_desde1 = d; _dura1 = u; _vuelve1 = v; _t1 = t
	_anda = true
	_anda1 = false
	_clip = clip
	_fase = _t / _dura
	_paso = _paso_suyo if clip == _camina else Tropa.POR_CICLO * _talla
	_hecho = 1.0 - _hecho
	_ritmo = 1.0 / _tarda(clip)
	_zurdo = not _zurdo
