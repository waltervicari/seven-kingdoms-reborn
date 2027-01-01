# La calidad gráfica que se elige en el menú: automática, o uno de los cuatro niveles. Acá está lo que cambia en toda la imagen: con cuántos píxeles se dibuja
# el mundo, los bordes y las sombras. Lo demás lo cambia cada uno leyendo Nivel3D, y todos los números están ahí. Qué cuesta cada nivel, en el análisis 08, 5.1.
# Lo que se dibuja con menos píxeles que la pantalla se agranda después; la interfaz va siempre a la resolución de la pantalla. Es un nodo de la escena:
# se acomoda solo si cambia el tamaño de la ventana.
# --calidad=baja la elige sin recordarla; --nitidez=0.5 fuerza la escala. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Nitidez3D
extends Node

const OPCIONES: Array[String] = ["automatica", "maxima", "alta", "media", "baja"]      # en el orden del menú
const GRANDE := 2560 * 1440         # una pantalla con más píxeles que estos
const BAJA_EN_GRANDE := 1920 * 1080      # en 4K la baja dibuja más: con un tercio del ancho el pasto se ve en manchas, y agrandado sin FSR cuesta lo mismo
const FILO := 0.8                   # 0 es lo más filoso, y el pasto se vuelve ruido; 2 no afila
const BORDES := "rendering/anti_aliasing/quality/msaa_3d"
const CORTES := {2: [0.42], 4: [0.42, 0.56, 0.75]}      # dónde termina cada cascada. El suelo que se ve empieza cerca de 0,4: la primera es para lo que está más alto

# Automática. Con la partida abierta y en la media se mira lo que tarda la placa (Medida, abajo), y de ahí sale cuánto tardaría en cada nivel: COMPARADO es cuántas
# veces más que la media cuesta cada uno, medido en una placa integrada (AMD Vega) con los mismos píxeles . Se mide una sola vez y se recuerda;
# si quedó en duda, una más, al abrir la partida siguiente. Se vuelve a medir si se elige Automática de nuevo, si cambió la placa, o si VERSION es otra.
# Mientras se juega, el nivel nunca cambia solo
const VERSION := 1                  # subirla si cambia lo que cuesta la media: lo medido antes ya no sirve
const COMPARADO := {2: 1.8, 3: 3.4}
const FLUIDO := 13.0                # ms de placa: con esto entran 60 cuadros por segundo, y queda algo de lugar para una batalla
const ALCANZA := 26.0               # con más que esto en la media ya no entran 30: va la baja
const PRIMEROS := 10                # cuadros que no cuentan: todavía informan lo de antes

var calidad := "automatica"
## En una prueba o una captura no se mide ni se lee lo que se midió: automática es la media, siempre.
var mide := true
var midio := 0                      # cuántas veces, y cuántos segundos la última: para las pruebas
var tardo := 0.0

## Con cuánto del ancho se dibuja el mundo durante una batalla que la placa no alcanza a dibujar fluida: _mirar_la_pelea(). 1, como siempre.
var achicado := 1.0

var _pelea_cada := 0.0
var _pelea_ms := PackedFloat32Array()
var _lentas := 0                    # medidas seguidas que no llegan
var _calma := 0.0                   # segundos desde la última pelea grande
var _mira_la_pelea := false
var _texturas_cada := 0.0
var _sombras_puestas := []
var _siempre := false               # está abierto el panel de rendimiento

@onready var _sol: DirectionalLight3D = $"../Sol"


func _ready() -> void:
	get_viewport().size_changed.connect(acomodar)
	Nivel3D.cambio.connect(func(_nivel: int) -> void: acomodar())
	acomodar()


func _process(delta: float) -> void:
	_texturas_cada += delta
	if _texturas_cada > 2.0:            # por lo que se cargó después de elegirla, como los edificios de otra nación
		_texturas_cada = 0.0
		Texturas3D.acomodar()
	if _mira_la_pelea:
		_pelea_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
	_pelea_cada += delta
	if _pelea_cada >= 0.5:
		_mirar_la_pelea(_pelea_cada, _pelea_grande())
		_pelea_cada = 0.0


## Que se pueda leer cuánto tarda cada cuadro, aunque no haya ninguna batalla.
func medir_siempre(si: bool) -> void:
	_siempre = si
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), si or _mira_la_pelea)


# ---------- en una batalla grande

# Lo que cuesta es por píxel: de los 21 ms de una de 48 contra 48, los soldados son menos de tres. En Automática, y sólo mientras muchos pelean a la vista, si la
# placa no llega a 60 cuadros por segundo el mundo se dibuja algo más chico y se agranda; la interfaz no. Unos segundos después de la batalla vuelve a ser como era.
# No cambia el nivel, ni qué se dibuja, ni hace falta ningún programa nuevo de la placa
const PELEAN := 16                  # a la vista
const LENTO := 15.5                 # ms de placa
const ACHICA := 0.78                # a 1080p, de 21 ms a 15
const EN_CALMA := 4.0               # segundos

func _pelea_grande() -> bool:
	var p := get_parent() as Partida3D
	if p == null or not mide or calidad != "automatica" or not p.hay_partida or p.interfaz.menu.visible or p.velocidad == 0:
		return false
	return p.entidades.peleando(p.camara.centro(), p.camara.radio()) >= PELEAN


func _mirar_la_pelea(paso: float, hay: bool) -> void:
	if hay != _mira_la_pelea:
		_mira_la_pelea = hay
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), hay or _siempre)
		_pelea_ms.clear()
		_lentas = 0
	if not hay:
		_calma += paso
		if achicado < 1.0 and _calma >= EN_CALMA:
			achicado = 1.0
			_escalar()
		return
	_calma = 0.0
	if achicado == 1.0 and not _pelea_ms.is_empty():
		_pelea_ms.sort()
		_lentas = _lentas + 1 if _pelea_ms[_pelea_ms.size() / 2] > LENTO else 0
		if _lentas >= 3:
			achicado = ACHICA
			_escalar()
	_pelea_ms.clear()


## La que se eligió la última vez.
static func recordada() -> String:
	var c := ConfigFile.new()
	return str(c.get_value("graficos", "calidad", "automatica")) if c.load(Interfaz3D.AJUSTES) == OK else "automatica"


## El nivel que le toca a una de las OPCIONES. Automática sin medir todavía es la media.
func nivel_de(cual: String) -> int:
	if cual in Nivel3D.NOMBRES:
		return Nivel3D.NOMBRES.find(cual)
	var m := medida()
	return elige(m.ms, _pantalla()) if m else Nivel3D.MEDIA


func elegir(cual: String, recordar := true) -> void:
	calidad = cual if cual in OPCIONES else "automatica"
	Nivel3D.poner(nivel_de(calidad))
	acomodar()
	if recordar:
		var c := ConfigFile.new()
		c.load(Interfaz3D.AJUSTES)
		c.set_value("graficos", "calidad", calidad)
		c.save(Interfaz3D.AJUSTES)


# ---------- automática

## El nivel más alto que esa placa puede dibujar bien en una pantalla de ese tamaño, si en la media y a 1080p tarda "ms".
static func elige(ms: float, pantalla: Vector2i) -> int:
	var veces := pantalla.x * pantalla.y / float(Nivel3D.VALORES.pixeles[Nivel3D.MEDIA])      # la alta y la máxima dibujan todos los de la pantalla
	if veces < 1.0:                     # con menos píxeles, los triángulos y las sombras son los mismos: no baja todo a la par (una estimación)
		veces = 0.4 + 0.6 * veces
	for nivel: int in [Nivel3D.MAXIMA, Nivel3D.ALTA]:
		if ms * COMPARADO[nivel] * veces <= FLUIDO:
			return nivel
	return Nivel3D.MEDIA if ms * minf(veces, 1.0) <= ALCANZA else Nivel3D.BAJA


# Cuánto tarda la placa de verdad, aunque esté dormida o la use otro. Lo que la demora sólo suma: nunca parece más rápida de lo que es. Así que vale el cuadro
# más rápido, y se sigue mirando mientras aparezca uno mejor: una placa que arranca con el reloj bajo tarda en despertarse. Es sólo la cuenta, sin placa:
# la prueba le da tiempos inventados.
class Medida:
	const MENOS := 2.0                  # segundos que se mira por lo menos
	const PACIENCIA := 1.2              # y desde el último cuadro que fue mejor que todos los de antes
	const TOPE := 5.0
	const MEJORA := 0.97                # con menos que un 3 % no es otro reloj, es azar
	const PAREJOS := 1.25               # si lo común tarda más que esto contra lo mejor, algo la estaba demorando

	var mejor := INF
	var segundos := 0.0
	var _marca := INF
	var _ultima := 0.0
	var _vistos := PackedFloat32Array()

	## Lo que tardó la placa en un cuadro, y cuánto pasó desde el anterior. Devuelve si ya alcanza.
	func suma(ms: float, paso: float) -> bool:
		segundos += paso
		if ms > 0.0:
			if ms < _marca * MEJORA:      # contra la última marca y no contra el mejor: de a un 1 % por cuadro también es despertarse
				_marca = ms
				_ultima = segundos
			mejor = minf(mejor, ms)
			_vistos.append(ms)
		return segundos >= TOPE or segundos >= MENOS and segundos - _ultima >= PACIENCIA

	## Si puede ser más rápida de lo que se vio: seguía mejorando cuando se cortó, o los cuadros de la segunda mitad son muy desparejos.
	func duda() -> bool:
		if _vistos.is_empty():
			return true
		var final := _vistos.slice(_vistos.size() / 2)
		final.sort()
		return segundos >= TOPE and segundos - _ultima < PACIENCIA or final[final.size() / 2] > mejor * PAREJOS


## Lo que queda anotado después de medir otra vez: lo mejor de las dos, y si hay que mirar de nuevo la próxima partida. Con dos ya no se duda más: el nivel
## puede subir una vez, y nunca ir y venir.
static func juntar(antes: Dictionary, ms: float, duda: bool) -> Dictionary:
	if antes:
		return {"ms": minf(ms, antes.ms), "duda": false}
	return {"ms": ms, "duda": duda}


## Si es automática y en esta placa nunca se midió, o quedó en duda.
func falta_medir() -> bool:
	var m := medida()
	return calidad == "automatica" and mide and (m.is_empty() or m.duda)


## Mide con la partida abierta y el menú arriba, que ya avisó, y deja puesto el nivel. "listo": si terminó lo que se arma al empezar, que no hay que contar.
func medir(listo: Callable) -> void:
	_mira_la_pelea = false
	achicado = 1.0
	_escalar()
	Nivel3D.poner(Nivel3D.MEDIA)
	while not listo.call():
		await get_tree().process_frame
	var vp := get_viewport().get_viewport_rid()
	var habia := DisplayServer.window_get_vsync_mode()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)      # esperando a la pantalla, una placa rápida se duerme entre cuadro y cuadro, y parece lenta
	RenderingServer.viewport_set_measure_render_time(vp, true)
	var esta := Medida.new()
	for k in PRIMEROS:
		await get_tree().process_frame
	var reloj := Time.get_ticks_usec()
	while true:
		await get_tree().process_frame
		var ya := Time.get_ticks_usec()
		if esta.suma(RenderingServer.viewport_get_measured_render_time_gpu(vp), (ya - reloj) / 1e6) or Nivel3D.actual != Nivel3D.MEDIA:
			break
		reloj = ya
	RenderingServer.viewport_set_measure_render_time(vp, _siempre)
	DisplayServer.window_set_vsync_mode(habia)
	if Nivel3D.actual != Nivel3D.MEDIA or is_inf(esta.mejor):      # mientras tanto eligieron otro en el menú, o la placa no informa: esto no midió la media
		return
	var t := _pantalla()
	var tope: int = Nivel3D.de("pixeles")
	var queda := juntar(medida(), esta.mejor * tope / mini(t.x * t.y, tope), esta.duda())
	_recordar(queda.merged({"placa": RenderingServer.get_video_adapter_name(), "version": VERSION}))
	midio += 1
	tardo = esta.segundos
	Nivel3D.poner(nivel_de(calidad))


## La próxima vez que haga falta, se mide de nuevo.
func olvidar() -> void:
	_recordar({})


## Lo que se midió en esta placa: {ms: lo que tarda en la media a 1080p, duda}. Vacío si nunca.
func medida() -> Dictionary:
	var c := ConfigFile.new()
	if not mide or c.load(Interfaz3D.AJUSTES) != OK:
		return {}
	var m: Dictionary = c.get_value("graficos", "medida", {})
	if m.get("placa") != RenderingServer.get_video_adapter_name() or m.get("version") != VERSION:
		return {}
	return {"ms": float(m.ms), "duda": bool(m.get("duda", false))}


func _recordar(m: Dictionary) -> void:
	var c := ConfigFile.new()
	c.load(Interfaz3D.AJUSTES)
	c.set_value("graficos", "medida", m)
	c.save(Interfaz3D.AJUSTES)


# ---------- lo que cambia

func _pantalla() -> Vector2i:
	var v := get_viewport()
	return (v as Window).size if v is Window else (v as SubViewport).size


func _escalar() -> void:
	var v := get_viewport()
	var t := _pantalla()
	var tope: int = Nivel3D.de("pixeles")
	if Nivel3D.actual == Nivel3D.BAJA and t.x * t.y > GRANDE:
		tope = BAJA_EN_GRANDE
	var e := minf(sqrt(float(tope) / (t.x * t.y)), 1.0) if tope else 1.0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--nitidez="):
			e = clampf(float(a.get_slice("=", 1)), 0.25, 1.0)
	v.fsr_sharpness = FILO
	var con_fsr: bool = Nivel3D.de("con_fsr") and e < 1.0 and RenderingServer.get_current_rendering_method() == "forward_plus"      # en Mobile no hay
	v.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if con_fsr else Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale = maxf(e * achicado, minf(e, 0.6)) if Nivel3D.actual == Nivel3D.BAJA else e * achicado      # la baja ya va a dos tercios


func acomodar() -> void:
	var v := get_viewport()
	_escalar()
	v.mesh_lod_threshold = Nivel3D.de("triangulos")
	# con otros bordes la placa necesita otros programas. Los de lo que ya está cargado, Godot los arma todos a la vez si se entera por la opción del
	# proyecto; si no, de a uno, al ir a dibujar cada cosa, y la imagen se para dos o tres veces más
	if ProjectSettings.get_setting(BORDES) != Nivel3D.de("bordes"):
		ProjectSettings.set_setting(BORDES, Nivel3D.de("bordes"))
	v.msaa_3d = Nivel3D.de("bordes")
	_sombras()
	Texturas3D.acomodar()


# Sólo si cambia algo: volver a decirle a Godot la misma calidad de sombra le hace rehacer programas, y la imagen se para al llevar la cámara a otro lado
func _sombras() -> void:
	var son := [Nivel3D.de("mapa_de_sombra"), Nivel3D.de("filtro_de_sombra"), Nivel3D.de("cascadas"), Nivel3D.de("ancho_del_sol")]
	if son == _sombras_puestas:
		return
	_sombras_puestas = son
	RenderingServer.directional_shadow_atlas_set_size(Nivel3D.de("mapa_de_sombra"), true)
	RenderingServer.directional_soft_shadow_filter_set_quality(Nivel3D.de("filtro_de_sombra"))
	var cascadas: int = Nivel3D.de("cascadas")
	_sol.directional_shadow_mode = {1: DirectionalLight3D.SHADOW_ORTHOGONAL, 2: DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS, 4: DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS}[cascadas]
	for k in CORTES.get(cascadas, []).size():
		_sol.set("directional_shadow_split_%d" % (k + 1), CORTES[cascadas][k])
	_sol.light_angular_distance = Nivel3D.de("ancho_del_sol")
