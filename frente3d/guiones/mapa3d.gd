# El terreno de una partida de verdad: 200 x 200 casilleros, con las alturas, el agua, las mesetas, las rampas, los
# árboles, las rocas y los sitios que tiene la simulación. Las cuentas las hace Relieve (frente3d/puente/src/relieve.h);
# acá se suben sus mapas a la placa y se reparte todo en sectores, para dibujar sólo lo que se ve.
#
# Usa los materiales y sombreadores de la propuesta (G-07) sin tocarlos: leen los mapas del mundo como parámetros
# globales, y acá esos parámetros apuntan a los de la partida. Lo que comparte con ella está en suelo3d.gd.
#
#   var m := Mapa3D.new(); add_child(m)
#   m.actualizar(sim)            # después de cada foto: hace algo sólo si el mapa cambió
#   var y := m.altura(x, z)      # 1 casillero = 1 unidad, con el medio del mapa en (0, 0)
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Mapa3D
extends Suelo3D

signal suelo_cambio(sectores: PackedInt32Array)      # lo que hay en esos sectores de 8x8 tiene que volver a apoyarse

const LADO := 200
const MITAD := 100.0
const AGUA := -0.35
const ESPERA := 0.4          # segundos entre dos arreglos del suelo mientras se juega
const CRECE := 3.5            # segundos que tarda el pasto en volver donde terminó de irse una ruina
const SE_PISA := 1.0         # y en quedar pisado donde empieza una obra, con el camino que le llega y la tira arada que se va
const CRECE_CADA := 0.033    # cada cuántos se sube a la placa
const A_LA_VISTA := 64.0     # más lejos que esto del medio de la pantalla, cambia de una vez: no se ve
const SOMBRAS_POR_PASO := 3  # sectores donde sólo cambió la sombra de un árbol: de a poco
const PASOS_DE_APURO := 4    # si entre dos cuadros pasaron más pasos que estos, el juego va a toda velocidad
const CADA_TANTO := 6        # y ahí el suelo se arregla cada tantos cuadros, y de a pocos sectores: casi siempre hay algún edificio nuevo
const CADA_TURNOS := 2       # lo mismo, contado en turnos: ver Partida3D._mostrar_de_a_partes()
const CON_APURO := 4
const DE_UNA := 2            # por turnos, los que se rehacen en el mismo cuadro en que se vio el cambio
const DESPUES := 3           # y los que se rehacen en cada uno de los que siguen
const DE_GOLPE := 200        # si cambian más sectores que éstos, se sube el mapa entero
const FALDA := 1.0           # lo que cuelga cada sector de suelo por sus cuatro lados
const AFUERA := 24           # casilleros de suelo y de mar que siguen después de la orilla: a los 18, la niebla de guerra ya los tapó
const SE_COPIA := 32         # y hasta qué distancia adentro puede estar lo que se ve ahí (adentro(), en mundo.gdshaderinc)
# El suelo de una obra, y el que traiga un edificio, se tiñe como la tierra de este mundo: su sombreador tiene "tono" para eso. El que ya no exista se
# saltea. Medido en la partida: la tierra de la obra tiene 1,07 veces la luz de la de al lado
const PISADOS := {"res://arte/obra/suelo_obra.tres": Vector3(0.61, 0.69, 0.71), "res://arte/normandos/suelo_pueblo.tres": Vector3(0.67, 0.76, 0.86),
		"res://arte/normandos/suelo_fuerte.tres": Vector3(0.67, 0.76, 0.86)}
# Y por cuánto se multiplica en cada terreno: el barro helado es más gris, y el polvo del árido, tres veces más claro
const TIERRA_DE: Array[Vector3] = [Vector3.ONE, Vector3(1.25, 1.55, 2.45), Vector3(2.75, 2.85, 2.95)]
# De qué color es el agua, si no es la del normal, que está en agua.gdshaderinc: la del nevado, fría y oscura; la del árido, turbia de arena en la orilla
const AGUAS: Array[Dictionary] = [{},
	{"color_bajo": Color(0.42, 0.52, 0.56), "color_medio": Color(0.13, 0.23, 0.30), "color_hondo": Color(0.045, 0.105, 0.165), "charca_bajo": Color(0.36, 0.43, 0.47), "charca_hondo": Color(0.10, 0.15, 0.19)},
	{"color_bajo": Color(0.52, 0.50, 0.36), "color_medio": Color(0.17, 0.31, 0.30), "color_hondo": Color(0.055, 0.165, 0.195), "charca_bajo": Color(0.40, 0.34, 0.20), "charca_hondo": Color(0.15, 0.17, 0.11)}]
const RANGOS := [[63, 0.0, 30.0], [31, 0.0, 44.0], [15, 44.0, 82.0], [7, 82.0, 0.0]]     # divisiones, desde, hasta

# Lo que no está en el juego original. En false, ese adorno no se hace, y nada más cambia:
#   caminos    los de carro entre construcciones, y los senderos de cada pueblo a su campo y al agua
#   tiras      las tiras aradas al lado de los pueblos, con su centeno y sus brotes
#   nenufares  los de las charcas
static var adornos := {"caminos": true, "tiras": true, "nenufares": true}

const FUERTE := 5                    # FIRM_CAMP
const PUERTO := 9                    # FIRM_HARBOR
const GUARIDA := 10                  # FIRM_MONSTER

var relieve := Relieve.new()
var pisos := {}                      # tipo de edificio -> clase de su huella para Relieve, si no es la común (entidades3d.gd)
var quedan: Array[Rect2i] = []       # dónde se está cayendo un edificio que ya no existe: hasta que termina, el suelo sigue pisado y llano
var vegetacion: Mapa3DVegetacion

var _material_suelo: ShaderMaterial = load("res://arte/terreno/suelo.tres")
var _material_agua: ShaderMaterial = load("res://arte/terreno/agua.tres")
var _pisados: Array[ShaderMaterial] = []      # si nadie los tiene agarrados, se sueltan, y el edificio los vuelve a leer sin teñir
var _texturas: Array[Texture2D] = []
var _rd: RenderingDevice
var _rids: Array[RID] = []
var _placas := {}                    # divisiones -> malla del suelo
var _suelos: Array[Node] = []        # por sector de 8x8: su nodo, con un hijo por nivel de detalle
var _afueras: Array[Node] = []       # los que siguen después de la orilla: los sombreadores copian ahí lo que hay adentro
var _con_borde := PackedByteArray()  # por sector: si pasa un acantilado
var _aguas := {}
var _rocas := {}                     # sector de 16x16 -> pared de roca
var _visto := {}                     # capa -> número de la última foto que se usó
var _huellas := PackedInt32Array()
var _pisaban: Array[Rect2i] = []     # "quedan", la última vez que se miró
var _crece := {}                     # sector -> {de: cómo se veía cada mapa, cuales cambian, t: hace cuánto}, donde se fue una ruina: ver _de_a_poco()
var _se_pisa := {}                   # y lo mismo donde se empezó algo
var _tarda := SE_PISA
var _paso_del_pasto := 0.0
var _desde_arreglo := 1e9
var _foto := 0
var _espera := Callable()
var con_apuro := false                # la partida va a toda velocidad: lo dice partida3d.gd en cada cuadro
var se_ve_hasta := A_LA_VISTA         # y a cuántos casilleros del medio de la pantalla ya no se ve nada
var _arreglos := 0                    # a toda velocidad, los turnos que pasaron
var _venia_con_apuro := false
var _salteados := 0
var _en_partes := false


func _ready() -> void:
	relieve.llevar(adornos.caminos, adornos.tiras, Mundos3D.actual == Mundos3D.NEVADO)
	vegetacion = Mapa3DVegetacion.new()
	vegetacion.name = "Vegetacion"
	vegetacion.mapa = self
	add_child(vegetacion)
	_rd = RenderingServer.get_rendering_device()
	_del_terreno()
	_crear_texturas()
	_crear_suelo()
	_agua_del_nivel()
	Nivel3D.cambio.connect(func(_nivel: int) -> void: _agua_del_nivel())
	for p: String in PISADOS:
		if ResourceLoader.exists(p):
			_pisados.append(load(p))
			_pisados[-1].set_shader_parameter("tono", PISADOS[p] * Mundos3D.de(TIERRA_DE))


func _agua_del_nivel() -> void:
	_material_agua.shader = Mundos3D.sombreador("agua_reflejos" if Nivel3D.de("reflejos") else "agua")


# El suelo y el agua de este terreno: normal, nevado o árido. Los dos materiales son los mismos toda la vida, así que hay que ponerles todo cada vez
func _del_terreno() -> void:
	_material_suelo.shader = Mundos3D.sombreador("terreno")
	for t in ["suelo_color", "suelo_normal"]:
		_material_suelo.set_shader_parameter(t, load(Mundos3D.arte(t)))
	var agua: Dictionary = Mundos3D.de(AGUAS)
	for k: String in ["color_bajo", "color_medio", "color_hondo", "charca_bajo", "charca_hondo"]:
		_material_agua.set_shader_parameter(k, agua.get(k))
	_material_agua.set_shader_parameter("hielo", load(Mundos3D.CARPETA + "hielo.png") if Mundos3D.actual == Mundos3D.NEVADO else null)


func altura(x: float, z: float) -> float:
	return relieve.altura(x, z)


func mirada(x: float, z: float) -> float:
	return maxf(relieve.altura(x, z), AGUA)      # el mar, y no su fondo


func debajo(y: float) -> float:
	return maxf(y - AGUA, 0.0)


## Mira qué cambió desde la última vez y rehace sólo eso. Va después de cada foto. Con "puede_esperar", lo que no se nota si llega un cuadro después (un
## árbol que creció, lo que ve un explorador, la sombra de otro árbol) queda para lo_que_espera(): así no cae en el mismo cuadro que el paso.
func actualizar(sim: Simulacion, delta := 1e9, puede_esperar := false) -> void:
	_espera = Callable()
	_desde_arreglo += delta
	vegetacion.leer_pueblos(sim)
	var primera := _visto.is_empty()
	var ponerse_al_dia := _venia_con_apuro      # lo que se fue dejando para después
	_venia_con_apuro = false
	var apuro := sim.numero_de_foto() - _foto > PASOS_DE_APURO and not primera and not ponerse_al_dia
	_foto = sim.numero_de_foto()
	_salteados = _salteados + 1 if apuro else 0
	if apuro and _salteados % CADA_TANTO:
		_cambiaron(relieve.continuar(CON_APURO))
		_poner_rocas(1)
		return
	var huellas := _leer_huellas(sim)
	var suelo := primera
	for c in [Simulacion.CAPA_SUELO, Simulacion.CAPA_ALTURA]:
		suelo = suelo or sim.capa_cambio(c) > _visto.get(c, 0)
	var cosas: bool = primera or sim.capa_cambio(Simulacion.CAPA_COSAS) > _visto[Simulacion.CAPA_COSAS] \
			or sim.capa_cambio(Simulacion.CAPA_DATO) > _visto[Simulacion.CAPA_DATO]
	# lo construido no espera: el edificio ya está ahí. Un árbol que creció, o lo que ve un explorador, sí
	if huellas == _huellas and (not (suelo or cosas) or _desde_arreglo < ESPERA) and not primera and not ponerse_al_dia:
		if puede_esperar:
			_espera = _seguir_con_las_sombras
		else:
			_seguir_con_las_sombras()
		return
	if puede_esperar and huellas == _huellas and not primera and not ponerse_al_dia:
		_espera = _rehacer.bind(sim, huellas, suelo, primera, apuro)
	else:
		_rehacer(sim, huellas, suelo, primera, apuro)


## Lo mismo, a toda velocidad: en un turno se arregla el suelo de lo que cambió, y en el otro se sigue con lo que faltaba. Los pueblos ya los leyó quien llama.
func actualizar_con_apuro(sim: Simulacion, delta: float, arreglar: bool) -> void:
	_espera = Callable()
	_desde_arreglo += delta
	_foto = sim.numero_de_foto()
	_venia_con_apuro = true
	_arreglos += int(arreglar)
	if not arreglar or _arreglos % CADA_TURNOS:
		_cambiaron(relieve.continuar(DESPUES))
		_poner_rocas(1)
		return
	var suelo: bool = sim.capa_cambio(Simulacion.CAPA_SUELO) > _visto[Simulacion.CAPA_SUELO] or sim.capa_cambio(Simulacion.CAPA_ALTURA) > _visto[Simulacion.CAPA_ALTURA]
	_rehacer(sim, _leer_huellas(sim), suelo, false, true)


## Lo que actualizar() dejó para después, si dejó algo. Antes de la próxima foto.
func lo_que_espera() -> void:
	if _espera.is_valid():
		var que := _espera
		_espera = Callable()
		que.call()


func _seguir_con_las_sombras() -> void:
	_cambiaron(relieve.continuar(SOMBRAS_POR_PASO))
	_poner_rocas(1)


## El primer actualizar(), en dos partes, para que entre las dos se dibuje el menú: lo largo es el suelo.
func empezar_a_actualizar(sim: Simulacion) -> void:
	_en_partes = true
	actualizar(sim)
	_en_partes = false


func terminar_de_actualizar() -> void:
	_lo_de_encima(true, true)


func _rehacer(sim: Simulacion, huellas: PackedInt32Array, suelo: bool, primera: bool, apuro: bool) -> void:
	_desde_arreglo = 0.0
	_tarda = SE_PISA if _pisaban.all(func(q: Rect2i) -> bool: return q in quedan) else CRECE
	_pisaban = quedan.duplicate()
	vegetacion.leer(sim)
	_huellas = huellas
	for c in [Simulacion.CAPA_SUELO, Simulacion.CAPA_ALTURA, Simulacion.CAPA_COSAS, Simulacion.CAPA_DATO]:
		_visto[c] = sim.numero_de_foto()
	_cambiaron(relieve.actualizar(sim.capa(Simulacion.CAPA_SUELO), sim.capa(Simulacion.CAPA_COSAS),
			sim.capa(Simulacion.CAPA_ALTURA), huellas, vegetacion.sombras(), (DE_UNA if con_apuro else CON_APURO) if apuro else Relieve.SECTORES * Relieve.SECTORES))
	if not _en_partes:
		_lo_de_encima(suelo, primera)


func _lo_de_encima(suelo: bool, primera: bool) -> void:
	var movidos := relieve.movidos()
	if movidos.size():
		if suelo:
			_marcar_bordes()
			_poner_agua()
		_poner_rocas(1000 if primera else 1)
		vegetacion.apoyar(movidos, _tarda)
		suelo_cambio.emit(movidos)


# ---------- el campo, en la partida guardada

# Los caminos y las tiras aradas dependen de lo que pasó, y las reglas no saben de ellos: sin esto, al cargar se elegían de nuevo, y aparecía un campo
# donde no había. Van en un archivo al lado de la partida, X.CAMPO: el .SAV es el del juego y no cambia (docs/analisis/03, 5.4). Adentro: FIRMA, la
# suma de control de la partida, para no usarlo con otra que se guardó encima, cuánto ocupa suelto, y el campo comprimido
const FIRMA := "7kCAMPO2"
const SUMA := 32                # las letras de un md5

static func campo_de(ruta: String) -> String:
	return ruta.get_basename() + ".CAMPO"


## Después de guardar la partida en ese archivo. Se arma aparte, como ella: si no se puede, el que estaba lleva la suma de otra partida y no se usa.
func anotar_en(ruta: String) -> bool:
	var parte := campo_de(ruta) + ".parte"
	var f := FileAccess.open(parte, FileAccess.WRITE)
	if f == null:
		return false
	var suelto := relieve.memoria()
	var apretado := suelto.compress(FileAccess.COMPRESSION_ZSTD)
	f.store_buffer(FIRMA.to_ascii_buffer())
	f.store_buffer(FileAccess.get_md5(ruta).to_ascii_buffer())
	f.store_32(suelto.size())
	f.store_buffer(apretado)
	f.close()
	f = FileAccess.open(parte, FileAccess.READ)      # con el disco lleno, get_error() no siempre lo dice: lo último se escribe al cerrar
	var entero := f != null and f.get_length() == FIRMA.length() + SUMA + 4 + apretado.size()
	f = null
	if entero and DirAccess.rename_absolute(parte, campo_de(ruta)) == OK:
		return true
	DirAccess.remove_absolute(parte)
	return false


## Antes del primer actualizar(). Una partida que guardó el 2D, o que se copió sin su campo, no lo trae: los campos se eligen como en una nueva.
func recordar_de(ruta: String) -> bool:
	var f := FileAccess.open(campo_de(ruta), FileAccess.READ)
	if f == null or f.get_length() <= FIRMA.length() + SUMA + 4:
		return false
	if f.get_buffer(FIRMA.length()).get_string_from_ascii() != FIRMA or f.get_buffer(SUMA).get_string_from_ascii() != FileAccess.get_md5(ruta):
		return false
	var suelto := f.get_32()
	if suelto > 1 << 24:
		return false
	return relieve.recordar(f.get_buffer(f.get_length() - f.get_position()).decompress(suelto, FileAccess.COMPRESSION_ZSTD))


## Cuántos mapas lleva hechos y cuánto tardó el último: para las pruebas.
func tiempos() -> Dictionary:
	return relieve.tiempos()


func _leer_huellas(sim: Simulacion) -> PackedInt32Array:
	var h := PackedInt32Array()
	var e := sim.edificios()
	const CLASES := {PUERTO: Relieve.PUERTO, FUERTE: Relieve.FUERTE, GUARIDA: Relieve.GUARIDA}
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		var tipo := e[i + Simulacion.EDIFICIO_TIPO]
		h.append_array([e[i + Simulacion.EDIFICIO_X1], e[i + Simulacion.EDIFICIO_Y1], e[i + Simulacion.EDIFICIO_X2],
				e[i + Simulacion.EDIFICIO_Y2], CLASES[tipo] if CLASES.has(tipo) else pisos.get(tipo, Relieve.EDIFICIO)])
	var vacios := vegetacion.vacios()
	for q in quedan:
		if not q in vacios:
			h.append_array([q.position.x, q.position.y, q.end.x - 1, q.end.y - 1, Relieve.EDIFICIO])
	var p := sim.pueblos()
	for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
		h.append_array([p[i + Simulacion.PUEBLO_X1], p[i + Simulacion.PUEBLO_Y1], p[i + Simulacion.PUEBLO_X2], p[i + Simulacion.PUEBLO_Y2],
				Relieve.PUEBLO if vegetacion.con_casas.has(vegetacion.gente_de(p[i + Simulacion.PUEBLO_ID], p[i + Simulacion.PUEBLO_RAZA])) else Relieve.DE_YESO])      # entre casas crece pasto; en los de yeso asomaba por la base
	for q: Rect2i in vacios:             # mientras se cae, el de un pueblo sigue como estaba, con sus senderos y su campo arado: se van con la ruina
		h.append_array([q.position.x, q.position.y, q.end.x - 1, q.end.y - 1, Relieve.PUEBLO])
	# lo que está tirado en el mapa no pisa el pasto, pero ahí no va un campo arado ni un sendero
	var t := sim.sitios()
	for i in range(0, t.size(), Simulacion.SITIO_CAMPOS):
		h.append_array([t[i + Simulacion.SITIO_X], t[i + Simulacion.SITIO_Y], t[i + Simulacion.SITIO_X], t[i + Simulacion.SITIO_Y],
				Relieve.YACIMIENTO if t[i + Simulacion.SITIO_TIPO] == 1 and not t[i + Simulacion.SITIO_TAPADO] else Relieve.TIRADO])
	var r := sim.rocas()
	for i in range(0, r.size(), Simulacion.ROCA_CAMPOS):
		if not r[i + Simulacion.ROCA_SUELO]:
			h.append_array([r[i + Simulacion.ROCA_X1], r[i + Simulacion.ROCA_Y1], r[i + Simulacion.ROCA_X2], r[i + Simulacion.ROCA_Y2], Relieve.TIRADO])
	return h


# ---------- los mapas del mundo, en la placa

func _crear_texturas() -> void:
	RenderingServer.global_shader_parameter_set("mundo_lado", float(LADO))
	if _rd == null:      # sin ventana: no se dibuja, pero las alturas y todo lo demás andan
		return
	for i in 3:
		var f := RDTextureFormat.new()
		f.format = RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT if i == Relieve.ALTURAS else RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM
		f.width = Relieve.MUESTRAS
		f.height = Relieve.MUESTRAS
		f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT
		var t := Texture2DRD.new()
		_rids.append(_rd.texture_create(f, RDTextureView.new()))
		t.texture_rd_rid = _rids[i]
		_texturas.append(t)
		RenderingServer.global_shader_parameter_set(["mapa_alturas", "mapa_mascaras", "mapa_zonas"][i], t.get_rid())


# Muchos sectores: el mapa entero. Pocos: un parche por sector, copiado adentro de la textura que ya está.
func _subir(sectores: PackedInt32Array) -> void:
	if _rd == null or sectores.is_empty():
		return
	if sectores.size() > DE_GOLPE:
		_crece.clear()
		_se_pisa.clear()
		for i in 3:
			_rd.texture_update(_rids[i], 0, relieve.textura(i, 0, 0, Relieve.MUESTRAS, Relieve.MUESTRAS))
		return
	for s in sectores:
		_subir_uno(s)


func _subir_uno(s: int) -> void:
	const M := Relieve.SECTOR * Relieve.POR_CELDA
	var c: Dictionary = _crece.get(s, _se_pisa.get(s, {}))
	for i: int in c.get("cuales", [0, 1, 2]):
		var mapa := relieve.textura(i, s % Relieve.SECTORES * M, s / Relieve.SECTORES * M, M, M)
		if c:
			mapa = Relieve.entre_dos(i, c.de[i], mapa, _parte(s))
		var f := RDTextureFormat.new()
		f.format = RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT if i == Relieve.ALTURAS else RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM
		f.width = M
		f.height = M
		f.usage_bits = RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
		var parche := _rd.texture_create(f, RDTextureView.new(), [mapa])
		_rd.texture_copy(parche, _rids[i], Vector3.ZERO, Vector3(s % Relieve.SECTORES * M, s / Relieve.SECTORES * M, 0), Vector3(M, M, 1), 0, 0, 0, 0)
		_rd.free_rid(parche)


# ---------- donde se construye o se termina de ir una ruina, el suelo cambia de a poco

# Los tres mapas de un sector como se ven, si los calculados son éstos: iguales, o a mitad de camino desde como estaba
func _como_se_ve(s: int, es: Array) -> Array:
	var c: Dictionary = _crece.get(s, _se_pisa.get(s, {}))
	return range(3).map(func(i: int) -> PackedByteArray: return Relieve.entre_dos(i, c.de[i], es[i], _parte(s))) if c else es


func _parte(s: int) -> float:
	return smoothstep(0.0, CRECE, _crece[s].t) if _crece.has(s) else smoothstep(0.0, SE_PISA, _se_pisa[s].t) if _se_pisa.has(s) else 1.0


# Los sectores que se acaban de rehacer. Lo que cambió porque se construyó algo, o porque terminó de irse, sale desde como se veía recién, y _process()
# lo lleva hasta como quedó: la tierra pisada, el camino nuevo y la tira arada que ya no va. El mapa recién empezado o cargado, un pedazo que se descubre
# y la sombra de un árbol aparecen como son. Es sólo lo que se ve; las alturas que usan los demás (altura()) cambian ya, y son un par de centésimas
func _cambiaron(sectores: PackedInt32Array) -> void:
	for s in sectores if sectores.size() <= DE_GOLPE else PackedInt32Array():
		var era := relieve.antes(s)
		if era.is_empty():
			continue
		vegetacion.resembrar(s, _tarda)
		if _rd:
			const M := Relieve.SECTOR * Relieve.POR_CELDA
			var de := _como_se_ve(s, era)
			var cuales := range(3).filter(func(i: int) -> bool: return de[i] != relieve.textura(i, s % Relieve.SECTORES * M, s / Relieve.SECTORES * M, M, M))
			_crece.erase(s)
			_se_pisa.erase(s)
			if vegetacion.lejos_de_la_vista(s) < (minf(A_LA_VISTA, se_ve_hasta + Relieve.SECTOR) if con_apuro else A_LA_VISTA):
				(_crece if _tarda == CRECE else _se_pisa)[s] = {"de": de, "cuales": cuales, "t": 0.0}
	_subir(sectores)


func _process(delta: float) -> void:
	vegetacion.mudar(delta)
	if _crece.is_empty() and _se_pisa.is_empty():
		return
	_paso_del_pasto += delta
	if _paso_del_pasto < CRECE_CADA:
		return
	for cuales: Array in [[_crece, CRECE], [_se_pisa, SE_PISA]]:
		for s: int in cuales[0].keys():
			cuales[0][s].t += _paso_del_pasto
			if cuales[0][s].t >= cuales[1]:
				cuales[0].erase(s)
			_subir_uno(s)
	_paso_del_pasto = 0.0


func _exit_tree() -> void:
	for t: Texture2DRD in _texturas:
		t.texture_rd_rid = RID()
	for r in _rids:
		_rd.free_rid(r)
	_rids.clear()


# ---------- suelo, agua y roca

func _crear_suelo() -> void:
	for r in RANGOS:
		_placas[r[0]] = _con_faldas(placa(Relieve.SECTOR, r[0], _material_suelo, -2.6, 3.0))
	_con_borde.resize(Relieve.SECTORES * Relieve.SECTORES)
	const DE_MAS := AFUERA / Relieve.SECTOR
	for z in range(-DE_MAS, Relieve.SECTORES + DE_MAS):
		for x in range(-DE_MAS, Relieve.SECTORES + DE_MAS):
			var del_mapa := x >= 0 and z >= 0 and x < Relieve.SECTORES and z < Relieve.SECTORES
			var n := Node3D.new()
			n.position = Vector3((x + 0.5) * Relieve.SECTOR - MITAD, 0, (z + 0.5) * Relieve.SECTOR - MITAD)
			for r in RANGOS if del_mapa else RANGOS.slice(1):
				var m := nodo_de_suelo(_placas[r[0]], r[1], r[2])
				m.visible = r[0] != 63
				n.add_child(m)
			add_child(n)
			(_suelos if del_mapa else _afueras).append(n)


# Donde se tocan dos sectores con distinto detalle los bordes no coinciden, y por la rendija se veía el fondo: un trazo negro de un píxel. Cada uno
# cuelga una falda hacia abajo, que el sombreador pinta como el suelo de ese lugar: por la rendija se ve eso.
func _con_faldas(p: PlaneMesh) -> ArrayMesh:
	var de := p.get_mesh_arrays()
	var puntos: PackedVector3Array = de[Mesh.ARRAY_VERTEX]
	var normales: PackedVector3Array = de[Mesh.ARRAY_NORMAL]
	var caras: PackedInt32Array = de[Mesh.ARRAY_INDEX]
	var ancho := p.subdivide_width + 2
	var largo := p.subdivide_depth + 2
	for lado: Array in [[0, 1, ancho], [ancho * (largo - 1), 1, ancho], [0, ancho, largo], [ancho - 1, ancho, largo]]:      # el primer punto, de a cuántos sigue y cuántos son
		for k: int in lado[2]:
			var arriba: int = lado[0] + lado[1] * k
			puntos.append(puntos[arriba] + Vector3.DOWN * FALDA)
			normales.append(Vector3.UP)
			if k:
				var abajo := puntos.size() - 1
				var antes: int = arriba - lado[1]
				caras.append_array([antes, arriba, abajo, antes, abajo, abajo - 1, antes, abajo, arriba, antes, abajo - 1, abajo])      # de los dos lados
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = puntos
	a[Mesh.ARRAY_NORMAL] = normales
	a[Mesh.ARRAY_INDEX] = caras
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	m.surface_set_material(0, p.material)
	m.custom_aabb = p.custom_aabb          # sin la falda: del medio de la caja sale la distancia a la que cambia el detalle
	return m


# Las ocho tiras que rodean al mapa, contando de a tres desde el noroeste; la 4 sería el mapa
func _tira(a: int, material: Material) -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2(LADO if a % 3 == 1 else AFUERA, LADO if a / 3 == 1 else AFUERA)
	p.material = material
	return p


func _medio_de_tira(a: int) -> Vector3:
	return Vector3(a % 3 - 1, 0, a / 3 - 1) * (MITAD + AFUERA / 2.0)


# Donde pasa un acantilado, de cerca va una muestra de altura por vértice.
func _marcar_bordes() -> void:
	var c := relieve.celdas()
	for s in _suelos.size():
		var x0 := s % Relieve.SECTORES * Relieve.SECTOR
		var z0 := s / Relieve.SECTORES * Relieve.SECTOR
		var hay := 0
		for z in Relieve.SECTOR:
			for x in Relieve.SECTOR:
				if c[(z0 + z) * LADO + x0 + x] >= Relieve.COLINA:
					hay = 1
		if hay != _con_borde[s]:
			_con_borde[s] = hay
			var fina := _suelos[s].get_child(0) as MeshInstance3D
			var comun := _suelos[s].get_child(1) as MeshInstance3D
			fina.visible = hay == 1
			comun.visibility_range_begin = RANGOS[0][2] if hay else 0.0


func _poner_agua() -> void:
	const L := 40
	var c := relieve.celdas()
	for a in LADO / L * (LADO / L):
		if _aguas.has(a):
			continue
		var x0 := a % (LADO / L) * L
		var z0 := a / (LADO / L) * L
		var hay := false
		for z in L:
			hay = hay or c.slice((z0 + z) * LADO + x0, (z0 + z) * LADO + x0 + L).has(Relieve.AGUA)
		if not hay:
			continue
		var p := PlaneMesh.new()
		p.size = Vector2(L, L)
		p.material = _material_agua
		_aguas[a] = nodo_de_agua(p, Vector3(x0 + L / 2 - MITAD, AGUA, z0 + L / 2 - MITAD))
		add_child(_aguas[a])
	for a in 9:
		if a == 4 or _aguas.has("afuera%d" % a):
			continue
		var de := Vector2i([0, 0, LADO - SE_COPIA][a % 3], [0, 0, LADO - SE_COPIA][a / 3])
		var hay := false
		for z in range(de.y, de.y + (LADO if a / 3 == 1 else SE_COPIA)):
			hay = hay or c.slice(z * LADO + de.x, z * LADO + de.x + (LADO if a % 3 == 1 else SE_COPIA)).has(Relieve.AGUA)
		if hay:
			_aguas["afuera%d" % a] = nodo_de_agua(_tira(a, _material_agua), _medio_de_tira(a) + Vector3(0, AGUA, 0))
			add_child(_aguas["afuera%d" % a])


func _poner_rocas(cuantas: int) -> void:
	var cambios := relieve.acantilado(cuantas, cuantas == 1)        # de a una, en otro hilo: llega un par de pasos después
	for s: int in cambios:
		var partes: Array = cambios[s]
		if _rocas.has(s):
			_rocas[s].queue_free()
			_rocas.erase(s)
		if partes.is_empty():
			continue
		var arreglos: Array = partes[0]
		arreglos[Mesh.ARRAY_INDEX] = partes[1]
		var malla := ArrayMesh.new()
		malla.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arreglos, [], {0.035: partes[2], 0.09: partes[3]})
		_rocas[s] = nodo_de_roca(malla, vegetacion.material_de_risco())
		add_child(_rocas[s])
		var nucleo := []
		nucleo.resize(Mesh.ARRAY_MAX)
		nucleo[Mesh.ARRAY_VERTEX] = partes[4]
		var lisa := ArrayMesh.new()
		lisa.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, nucleo)
		_rocas[s].add_child(nodo_de_nucleo(lisa))
