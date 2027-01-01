# Una partida de verdad, en 3D: la simulación original corre, esto la muestra, y se juega con el mouse (guiones/interfaz/).
#
#   ./sk ver3d partida3d                                             en una ventana, con el menú para elegir
#   ./sk godot partida3d                                             una partida ya empezada, en marcha: mide y captura
#   ./sk godot partida3d -- --sim='{"semilla": 777, "reinos": 7}' --hasta=9000 --camara=30,100
#
# Mouse: ver guiones/interfaz/eleccion.gd. Teclas: las del 2D, en interfaz/teclado.gd; flechas o el borde, mover; rueda, acercar; F12, la luz;
# F11, pantalla completa; Esc, cerrar lo que esté abierto (un reporte, las noticias, una lista, una hoja) o, si no hay nada, el menú; Ctrl+G, soltar el mouse o encerrarlo.
#
# Parámetros después de "--" (en casilleros del juego, de 0 a 200):
#   --sim=JSON            opciones de Simulacion.iniciar(); {"partida": "/ruta/X.SAV"} carga una guardada
#   --hasta=N             adelanta hasta el paso N antes de mostrar nada
#   --camara=x,z[,ancho[,inclinación[,giro]]]   o pelea, pueblo, fuerte, costa, meseta, caravana, galeon, quienes, gente:normanda:aldeano...: busca uno
#   --velocidad=N         pasos por segundo; 0 en pausa
#   --luz=mediodia|dorada
#   --fijo=N              el reloj avanza 1/N de segundo por cuadro, tarde lo que tarde: dos corridas dan lo mismo
#   --sin=pasto,arboles   apaga partes, por grupo
#   --secuencia=RUTA,N,CADA   guarda N capturas, una cada tantos cuadros, y termina; con ,X,Y,ANCHO,ALTO al final, sólo ese pedazo y en .jpg
#   --prueba=NOMBRE       corre una prueba de comprobar3d.gd y termina; jugar, botones, de_todo, perder, ganar, paneles y nueva, las de probar_mouse.gd; menus, con --menu, la de probar_menus.gd
#   --teclado=clasico     moderno o clasico; si no, el que se eligió en el menú. En una prueba, siempre moderno
#   --calidad=baja        automatica, maxima, alta, media o baja; si no, la que se eligió en el menú. En una prueba, siempre automática, que ahí es la media
#   --como=2              la dibuja como si fuera de otro terreno (1 normal, 2 nevado, 3 árido): para medir lo mismo en los tres
#   --lluvia=2 --nieve=1  cuánta cae (0 a 12) y cuánta hay en el suelo (0 a 1), diga lo que diga la simulación: para las fotos
#   --medir               en una prueba, que automática mida la placa, como cuando se juega
#   --idioma=es           el de los textos; si no, el que se eligió en el menú o el del sistema
#   --idiomas=CARPETA     otros catálogos compilados (también SK_IDIOMAS)
#   --menu=portada         el menú sin ninguna partida, en esa hoja: ver MenuInterfaz.mostrar
#   --hoja=principal      y con una partida, esa hoja encima: ver MenuInterfaz.hoja. O un reporte: reporte2. Con «final» o «final2», se retira
#   --intro               la intro, aunque ya se haya visto; --sin_intro, nunca
#   --con_musica          las opciones, como si la música estuviera instalada
#   --elegir=pueblo|fuerte|general|...     para las capturas: ver probar_mouse.gd
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Partida3D
extends Node3D

const VELOCIDADES := [0, 3, 6, 9, 12, 15, 18, 21, 24, 99]       # Sys::process_key: teclas 0 a 9
const SIN_LIMITE := 99
const NORMAL := 12.0                                            # la velocidad de fábrica
const AL_CARGAR := 9                                            # la que pone el 2D al cargar: a ésa sigue la que se guardó en pausa (Sys::load_game)
const POR_CUADRO_US := 2500                                     # a toda velocidad, cuánto se simula por cuadro de pantalla (análisis 08, 5)
const FOTO_CADA := 5              # y ahí no hace falta una foto por paso, que es la mitad de lo que tarda: sólo la última se ve. No menos seguido: el juego vuelve a usar
                                  # los números de lo que ya no está a los 30 pasos, y la foto tiene que haber visto que faltaba
const DE_MUESTRA := {"semilla": 42, "reinos": 7, "dificultad": 4}

@export var luces: Dictionary[String, Environment]

var sim := Simulacion.new()
var mapa: Mapa3D
var entidades: Entidades3D
var velocidad := 12
var hay_partida := false
var sigue := false
var velocidades_red := Vector2i(1, 9)      # entre cuáles se puede cambiar: lo eligió quien creó la partida
var en_red := false             # con otras personas: cada paso es de todos, y el menú no la para
var se_mira := false            # la de otros, por Internet
var entra := false              # a una de Internet ya empezada: repasa lo que pasó, atrás del menú, hasta que surge su reino
var tandas := 0                 # en cuántas partes viene lo que pasó
var _lugares := -1              # los que se le dijeron al servidor
var internet: Internet          # la conexión, si es por Internet
var _se_apura := false
var fijo := 0.0
var alfa := 1.0                    # entre la foto anterior y la última
var tardo_us := 0                   # lo que llevan todos los pasos de la simulación, en microsegundos: para el panel de rendimiento
var pasos := 0
var con_final := false             # en una prueba, mostrar también las preguntas del final
var pasos_por_cuadro := 0          # a toda velocidad, siempre los mismos, y no los que entren: para una prueba que se repita igual
var argumentos := {}
var comprueba := true              # probar un archivo guardado antes de abrirlo
var por_que_no := ""               # por qué no se pudo empezar(), en textos.cpp
var tardo_en_guardar := 0          # microsegundos, la última vez que se guardó sola
var automatica := false           # una captura o una prueba: no hay nadie jugando
var archivo := ""                  # el de la partida, si se cargó o se guardó

var _acumulado := 0.0
var _queda := false                # lo que puede esperar de la última foto todavía no se hizo
var _sin_sembrar := false          # el cuadro pasado no se sembró
var _turno := 0                    # a toda velocidad, qué parte de la foto toca en este cuadro: ver _mostrar_de_a_partes()
var _atrasado := false             # y quedó algo sin poner al día
var _pasos_vistos := 0
var _por_entrar := false           # hay una orden recién dada, que en pausa no puede esperar al próximo paso
var _antes_de_pausa := 12
var _nieblas: Array[ImageTexture] = []
var _niebla_vista := 0
var _todo_a_la_vista := true
var _luz := ""
var _territorio := Territorio3D.new()
var nieve := Nieve3D.new()
var huellas := Huellas3D.new()
var interfaz: Interfaz3D
var sonido: Sonido3D
var pantalla: Pantalla3D
var clasica: VistaClasica
var intro: IntroInterfaz            # mientras se ve

@onready var camara: Camara3DPartida = $Camara
@onready var sol: DirectionalLight3D = $Sol
@onready var niebla: MeshInstance3D = $Camara/Niebla
@onready var nitidez: Nitidez3D = $Nitidez


# La X de la ventana: el juego se cierra solo, cuando no queda nada a medio leer
func _notification(que: int) -> void:
	if que == NOTIFICATION_WM_CLOSE_REQUEST and not (clasica and clasica.no_cerrar):
		Entidades3D.salir(get_tree())


# Se cierra el juego: que el hilo de Internet se despida y termine antes que lo demás
func _exit_tree() -> void:
	if internet:
		sim.terminar()
	dejar_internet()
	if interfaz and interfaz.menu.red.internet:
		interfaz.menu.red.salir()


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			argumentos[a.trim_prefix("--").get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else ""
			if a.count("=") > 1:
				argumentos[a.trim_prefix("--").get_slice("=", 0)] = a.substr(a.find("=") + 1)
	if has_node("/root/Paseo"):        # ./sk ver3d: esta escena ya trae su cámara y sus teclas
		get_node("/root/Paseo").queue_free()
	DisplayServer.window_set_title(MenuPortada.VENTANA)
	get_tree().auto_accept_quit = false      # ver _notification()
	fijo = float(argumentos.get("fijo", "0"))
	camara.sol = sol
	_luz = argumentos.get("luz", "mediodia")
	poner_luz(_luz)
	interfaz = Interfaz3D.new(self)
	interfaz.add_to_group("interfaz")          # --sin=interfaz: una captura limpia
	add_child(interfaz)
	sonido = Sonido3D.new(self)
	add_child(sonido)
	automatica = argumentos.has("captura") or argumentos.has("prueba") or argumentos.has("secuencia")
	if not automatica:
		Instalado.avisar_sin_vulkan(interfaz.idioma, VistaClasica.hay())
	camara.con_mouse = not automatica
	camara.alcance = func(_a: float) -> float: return Mapa3D.MITAD      # frena antes, según lo que se ve: _despejar()
	get_viewport().size_changed.connect(_despejar)
	_despejar()
	pantalla = Pantalla3D.new(self)
	add_child(pantalla)
	add_child(CursorInterfaz.new(self))
	clasica = VistaClasica.new(self)
	add_child(clasica)
	camara.add_child(_territorio)
	add_child(nieve)
	add_child(huellas)
	interfaz.teclado.poner(argumentos.get("teclado", "moderno" if automatica else TecladoInterfaz.recordado()), false)
	nitidez.mide = not automatica or argumentos.has("medir")
	var de_prueba := OS.get_environment("SK_CALIDAD")      # ./sk probar partida3d --calidad baja
	nitidez.elegir(argumentos.get("calidad", (de_prueba if de_prueba else "automatica") if automatica else Nitidez3D.recordada()), false)
	if argumentos.get("prueba", "") == "red":      # dos juegos en la misma PC: ./sk probar red
		interfaz.menu.abrir()
		add_child(load("res://guiones/probar_red.gd").new())
	elif argumentos.has("menu"):         # sin partida: lo que se ve al abrir el programa
		interfaz.menu.mostrar(argumentos.menu)
		if argumentos.has("intro"):
			IntroInterfaz.poner(self)
		if argumentos.get("prueba", "") == "menus":
			add_child(load("res://guiones/probar_menus.gd").new())
		elif argumentos.get("prueba", "") == "arranque":
			add_child(load("res://guiones/mirar_arranque.gd").new())
	elif argumentos.has("sim") or automatica:
		var opciones: Variant = JSON.parse_string(argumentos.get("sim", "{}"))
		if not opciones is Dictionary:
			push_error("--sim no es un JSON: ", argumentos.sim)
			Entidades3D.salir(get_tree(), 1)
			return
		comprueba = false              # no hay ninguna que cuidar, y las de las pruebas pueden ser sólo para mirarlas quietas
		if not empezar(opciones if opciones else DE_MUESTRA, int(argumentos.get("hasta", "0" if argumentos.has("sim") else "9000"))):
			Entidades3D.salir(get_tree(), 1)
			return
		comprueba = true
		if argumentos.has("lluvia"):
			interfaz.lluvia.a_mano(float(argumentos.lluvia))
		if argumentos.has("nieve"):
			nieve.a_mano(float(argumentos.nieve), 0.0)
		if argumentos.has("hoja"):
			if str(argumentos.hoja).begins_with("reporte"):
				interfaz.reportes.abrir(int(argumentos.hoja))
			elif argumentos.hoja in ["final", "final2"]:      # retirándose: las cuentas de esa partida
				sim.ordenar(Simulacion.ORDEN_RETIRARSE, PackedInt32Array(), PackedInt32Array())
				sigue = sim.aplicar()
				interfaz.menu.abrir("final")
				if argumentos.hoja == "final2":
					interfaz.menu.final.pasar()
			else:
				interfaz.menu.abrir(argumentos.hoja)
		for parte in argumentos.get("sin", "").split(",", false):
			for n in get_tree().get_nodes_in_group(parte):
				n.visible = false
		if argumentos.get("prueba", "") in ["jugar", "perder", "ganar", "botones", "de_todo", "paneles", "nueva", "noticias"] or argumentos.has("elegir"):
			add_child(load("res://guiones/probar_mouse.gd").new())
		elif argumentos.get("prueba", "") == "clasica":
			add_child(load("res://guiones/probar_clasica.gd").new())
		elif argumentos.get("prueba", "") == "laminas":
			add_child(load("res://guiones/laminas.gd").new())
		elif argumentos.get("prueba", "") == "filmar":
			add_child(load("res://guiones/filmar.gd").new())
		elif argumentos.has("prueba"):
			add_child(load("res://guiones/comprobar3d.gd").new())
		elif argumentos.has("secuencia"):
			_secuencia(argumentos.secuencia.split(","))
	else:
		interfaz.menu.abrir()
		if IntroInterfaz.toca(self):
			IntroInterfaz.poner(self)


# Lo que no tapan la barra, la columna de la derecha y las noticias: hasta ahí llega la orilla del mundo
func _despejar() -> void:
	var t := get_viewport().get_visible_rect().size
	var desde := Vector2(24, TemaInterfaz.BARRA_ALTO + 30)
	camara.despejado = Rect2(desde / t, (t - desde - Vector2(TemaInterfaz.COLUMNA + 2 * TemaInterfaz.MARGEN + 24, 150)) / t)


func poner_luz(nombre: String) -> void:
	Luz3D.poner(nombre, luces, $Ambiente, sol)


# ---------- empezar

func elegir(opciones: Dictionary) -> void:
	_elige += 1
	var esta := _elige
	interfaz.menu.empieza = true
	preparando = true                    # desde ya: la pared y el cartel, sin ningún botón que se pueda tocar
	interfaz.menu.avisar(sim.texto("preparando"))
	await get_tree().process_frame
	await get_tree().process_frame
	if esta != _elige:
		return
	var habia := hay_partida
	var bien: bool = await empezar_de_a_poco(opciones)
	if esta != _elige:                   # se pidió otra en el medio: el menú es de ella
		return
	if bien:
		await _conocer_la_placa()
		if esta != _elige:
			return
		if entra:
			bien = await _surgir()
			if esta != _elige:
				return
	interfaz.menu.empieza = false
	if bien:
		interfaz.menu.cerrar()
		return
	if habia and not hay_partida:
		dejar()
	if opciones.has("partida"):
		interfaz.menu.abrir("cargar")
		interfaz.menu.partidas.elegida = opciones.partida      # si está: para borrarla, o ver cuál era
	interfaz.menu.avisar(sim.texto(por_que_no))        # más, en la consola: es para quien programa


# Entra con la partida empezada. Con el mundo ya armado, así nadie lo espera: alcanza a los demás, pide su reino y, cuando surge, se abre el telón ahí
func _surgir() -> bool:
	var esta := _elige
	sim.red_surgir()
	while sigue and sim.red_entrada() not in [Simulacion.ENTRA_NADA, Simulacion.ENTRA_NO, Simulacion.ENTRA_NADIE]:
		var quieta: bool = velocidad == 0 and sim.red_entrada() != Simulacion.ENTRA_REPASA
		interfaz.menu.avisar(sim.texto("red_volviendo" if internet and internet.volviendo() else "red_surge_despues" if quieta else "red_poniendo_al_dia"))
		await get_tree().process_frame
		if esta != _elige:
			return false
	if not sigue or sim.red_entrada():
		por_que_no = "red_llena" if sim.red_entrada() == Simulacion.ENTRA_NO else "red_no_esta"
		_dejar()
		return false
	entra = false
	_se_apura = false
	_la_cambio = ""
	_sacar_foto()
	_mostrar_foto(1e9)
	interfaz.surgio()
	var t := sim.pueblos()
	for k in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		if t[k + Simulacion.PUEBLO_PROPIO]:
			camara.mirar((t[k + Simulacion.PUEBLO_X1] + t[k + Simulacion.PUEBLO_X2] + 1) / 2.0 - Mapa3D.MITAD, (t[k + Simulacion.PUEBLO_Y1] + t[k + Simulacion.PUEBLO_Y2] + 1) / 2.0 - Mapa3D.MITAD)
	sonido.empezar()
	while not _dibuja_todo():
		await get_tree().process_frame
		if esta != _elige:
			return false
	return sigue


# Antes de armar el mundo, todo lo que pasó, sin dibujar nada
func _repasar() -> bool:
	while sigue and sim.red_entrada() == Simulacion.ENTRA_REPASA:
		var fin := Time.get_ticks_msec() + REPASA_MS
		while sigue and Time.get_ticks_msec() < fin and sim.red_entrada() == Simulacion.ENTRA_REPASA:
			sigue = sim.paso()
			if sim.espera():
				break
		var va := sim.red_tanda()
		interfaz.menu.avisar(sim.texto("red_volviendo") if internet and internet.volviendo() else "%s %d %%" % [sim.texto("red_poniendo_al_dia"), clampi(va * 100 / maxi(tandas, 1), 0, 99) if va >= 0 else 99])
		sim.red_atender()
		var esta := _carga
		await get_tree().process_frame
		if esta != _carga:
			return false
	_respiro = Time.get_ticks_msec()
	return sigue and not sim.error()


const REPASA_MS := 30                # de cada cuadro: con el cartel solo, la pantalla no necesita más


## Desde que se elige una hasta que está toda puesta: el menú tapa el mundo entero, y no avanza nada.
var preparando := false
var _elige := 0                      # cuántas veces se eligió una
var _carga := 0                      # cuántas se empezaron a armar: la vigente es la última
var _armando := false                # el mundo todavía no está: nada avanza ni se dibuja
var _respiro := 0                    # cuándo fue el último cuadro
var _nuevos := []                    # lo que se dibuja y entró al árbol desde entonces
var _sin_dibujo := []                # y todo lo que espera el suyo: ver _de_a_poco()
var _viejos := []                    # el mundo de antes, escondido: mientras esté, lo que comparten los dos no se vuelve a leer del disco
var respira_ms := 150                # cada cuánto, mientras se arma, se dibuja el menú con el porcentaje: más seguido alarga la espera, que cada cuadro son unos 16 ms. En 0, después de cada paso: para la prueba
const ANTES_DE_LO_LARGO := 30        # y si lo que sigue es de los que no se parten
const TANDA_MS := 400                # para lo que hay que armar. Con 2000 y de a 10, la primera vez en una PC había cuadros de 5 s; así, de 1 a 2, y tarda un 10 % más
const TANDA := 3                      # y nunca menos cosas que éstas: cada una son unos cuatro programas, y de a pocos quedan núcleos sin hacer nada


# La primera vez en una PC, y con cada nivel nuevo, la placa arma cientos de programas: decenas de segundos con la imagen quieta, porque Godot los pide por todo lo
# que hay, se vea o no, y en ese cuadro espera a que estén. Acá se le saca el dibujo a cada cosa, y se le va devolviendo de a tandas: la primera de cada clase, y
# al final las repetidas. Entre una y otra la ventana sigue viva y el aviso dice cuánto falta. Con los programas ya guardados en el disco son unos pocos cuadros
func _de_a_poco() -> void:
	var esta := _carga
	dibujar(0.0, 1.0)                    # que esté el ensayo, que tiene una de cada clase
	entidades.ensayo_quieto = true
	preparando = true
	interfaz.menu.armar()
	if get_tree().node_added.is_connected(_entro):      # recién armado: lo que sigue es en otro cuadro
		if not await _respirar(100.0, 0):
			return
	var ya := {}
	var nuevas: Array[GeometryInstance3D] = []
	var repetidas: Array[GeometryInstance3D] = []
	for g: GeometryInstance3D in entidades.los_del_ensayo() + find_children("*", "GeometryInstance3D", true, false) + _sin_dibujo.filter(is_instance_valid):
		if ya.has(g):
			continue
		ya[g] = true
		var clase := Entidades3D.clase_de(g)
		(repetidas if ya.has(clase) else nuevas).append(g)
		ya[clase] = true
		_sacar_dibujo(g)
	_dejar_de_anotar()
	var todas := nuevas + repetidas
	var van := 0
	var cuantas := TANDA
	var empezo := Time.get_ticks_msec()
	while van < todas.size():
		if Time.get_ticks_msec() - empezo > 600:      # con todo guardado termina antes, y no hay nada que decir
			interfaz.menu.avisar("%s %d %%" % [sim.texto("preparando_graficos"), mini(van, nuevas.size()) * 100 / nuevas.size()])
		for k in range(van, mini(van + cuantas, todas.size())):
			if is_instance_valid(todas[k]):
				_devolver_dibujo(todas[k])
		van += cuantas
		var antes := Time.get_ticks_msec()
		await get_tree().process_frame       # llega después de dibujar éste; frame_post_draw no llega con la ventana minimizada
		if esta != _carga:
			return
		var tardo := Time.get_ticks_msec() - antes
		cuantas = clampi(cuantas * TANDA_MS / maxi(tardo, 25), TANDA, cuantas * 2)
	for g in todas:
		var lejos := _su_lejos(g) if is_instance_valid(g) and g.is_inside_tree() else null
		if lejos:
			RenderingServer.instance_set_visibility_parent(g.get_instance(), lejos.get_instance())
	entidades.ensayo_quieto = false
	preparando = false
	interfaz.menu.armar()


func _sacar_dibujo(g: GeometryInstance3D) -> void:
	RenderingServer.instance_set_visibility_parent(g.get_instance(), RID())      # también si no es suyo: ver _su_lejos()
	RenderingServer.instance_set_base(g.get_instance(), RID())


# El modelo de lejos que lo tapa: el suyo, o el del que lo tiene adentro, porque en Godot se hereda. Si uno sin dibujo queda enganchado, es un error cuando cambia el de lejos
func _su_lejos(g: Node3D) -> GeometryInstance3D:
	while g:
		if g.visibility_parent:
			return g.get_node(g.visibility_parent)
		g = g.get_parent_node_3d()
	return null


func _entro(n: Node) -> void:
	if n is GeometryInstance3D:
		_nuevos.append(n)


func _dejar_de_anotar() -> void:
	if get_tree().node_added.is_connected(_entro):
		get_tree().node_added.disconnect(_entro)
	_nuevos.clear()
	_sin_dibujo.clear()


# Entre un paso y otro del armado: si ya pasó un rato, un cuadro, con el porcentaje. A lo que entró se le saca antes el dibujo, o en ese cuadro la placa armaría de
# una vez todos sus programas (ver _de_a_poco()). Falso si mientras tanto se empezó otra, se la dejó o la simulación no puede seguir: quien llama se va sin tocar
# nada más, y de lo último se ocupa empezar_de_a_poco()
func _respirar(van: float, cada := respira_ms) -> bool:
	if Time.get_ticks_msec() - _respiro < mini(cada, respira_ms):
		return true
	for g: Variant in _nuevos:
		if is_instance_valid(g):
			_sacar_dibujo(g)
			_sin_dibujo.append(g)
	_nuevos.clear()
	interfaz.menu.avisar("%s %d %%" % [sim.texto("preparando"), mini(int(van), 99)])
	if en_red:
		sim.red_atender()                # que los demás no la den por perdida. Si se cortó, queda en sim.error()
	var esta := _carga
	await get_tree().process_frame
	_respiro = Time.get_ticks_msec()
	return esta == _carga and not sim.error()


func _devolver_dibujo(g: GeometryInstance3D) -> void:
	var suya := g.get_instance()
	RenderingServer.instance_set_base(suya, g.get_base())
	var m := g as MeshInstance3D         # con el dibujo se fueron sus materiales sueltos
	for k in m.get_surface_override_material_count() if m else 0:
		var de := m.get_surface_override_material(k)
		if de:
			RenderingServer.instance_set_surface_override_material(suya, k, de.get_rid())


# La primera vez en esta PC, con el mapa ya dibujado atrás del menú, automática mira cuánto tarda la placa. Es un segundo, y se avisa
func _conocer_la_placa() -> void:
	if not nitidez.falta_medir():
		return
	interfaz.menu.avisar(sim.texto("midiendo"))
	var era := Nivel3D.actual
	await nitidez.medir(_dibuja_todo)
	if Nivel3D.actual != era:
		await _de_a_poco()
	while not _dibuja_todo():          # el nivel que salió puede ser otro: que no se arme adelante de quien juega
		await get_tree().process_frame


# Con el aviso a la vista no hace falta sembrar de a un sector por cuadro: en la máxima, eso solo eran cuatro segundos
func _dibuja_todo() -> bool:
	for k in 8:
		if mapa.vegetacion.listo(camara.centro()):
			return not entidades.ensayando()
	return false


## Al menú principal, dejando la partida: Sys::signal_exit_flag = 2 del 2D.
func dejar() -> void:
	_elige += 1                          # si se estaba por empezar una, tampoco
	interfaz.menu.empieza = false
	_dejar()


## Después de sim.terminar() o de red_salir(): así lo último que dijo el juego, sale
func dejar_internet() -> void:
	if internet:
		internet.terminar()
	internet = null


func _dejar() -> void:
	_carga += 1
	_ya_se_armo()
	preparando = false
	hay_partida = false
	sigue = false
	en_red = false
	se_mira = false
	entra = false
	_lugares = -1
	sim.terminar()
	dejar_internet()
	for n: Node3D in [mapa, entidades]:
		if n:
			n.visible = false
	archivo = ""
	clasica.olvidar()
	interfaz.dejar()
	Luz3D.despejar()
	sonido.tema(1)
	interfaz.menu.abrir()


## La calidad gráfica, desde el menú. Con otro nivel hay que sembrar de nuevo y, la primera vez, la placa arma sus programas: la imagen se para unos segundos.
## Se avisa antes, como al preparar el mapa, y hasta que terminó.
func elegir_calidad(cual: String) -> void:
	if cual == "automatica" and nitidez.mide:      # elegirla de nuevo es medir de nuevo
		nitidez.olvidar()
		nitidez.elegir(cual)
		if hay_partida:
			interfaz.menu.empieza = true
			await _conocer_la_placa()
			interfaz.menu.empieza = false
			interfaz.menu.avisar("")
			interfaz.menu.armar()
		else:
			interfaz.menu.armar()
	elif hay_partida and nitidez.nivel_de(cual) != Nivel3D.actual:
		var dice := sim.texto("preparando")
		interfaz.menu.empieza = true       # que el mundo se dibuje, y se vea atrás del aviso
		nitidez.calidad = cual             # el botón ya se ve elegido
		interfaz.menu.avisar(dice)
		await get_tree().process_frame
		await get_tree().process_frame
		nitidez.elegir(cual)
		await _de_a_poco()
		while not _dibuja_todo():
			await get_tree().process_frame
		interfaz.menu.empieza = false
		interfaz.menu.avisar("")
	else:
		nitidez.elegir(cual)
		interfaz.menu.armar()


## Si no se puede, falso, por_que_no dice el motivo (en textos.cpp), y la que estaba sigue igual: un archivo guardado se prueba antes de tocarla. Si aun así falla, se
## vuelve a ella con una copia exacta. Sólo si ni eso se pudo no queda ninguna.
## De una vez, con la imagen quieta: para las pruebas y para lo que se pide desde la consola. El juego usa empezar_de_a_poco().
func empezar(opciones: Dictionary, hasta: int) -> bool:
	if not _iniciar(opciones):
		return false
	_mostrar_la_nueva(opciones, hasta, false)
	preparando = false
	return true


## La misma, y queda igual, pero con el menú vivo mientras se arma y el porcentaje. Tiene que estar abierto, con "empieza". Falso si no quedó ninguna.
func empezar_de_a_poco(opciones: Dictionary) -> bool:
	preparando = true
	if not _iniciar(opciones):
		preparando = false
		return false
	var esta := _carga
	await _mostrar_la_nueva(opciones, 0, true)
	if esta == _carga and entra and not sigue and not sim.error():      # mientras la repasaba se fueron todos
		por_que_no = "red_no_esta"
		_dejar()
		return false
	if esta == _carga and not sim.error():
		await _de_a_poco()
	if esta == _carga and sim.error():      # se cortó en el medio: el mundo quedó a medio armar, o quieto para siempre
		por_que_no = "no_empezo"
		_dejar()
	return hay_partida


func _iniciar(opciones: Dictionary) -> bool:
	var guardada := str(opciones.get("partida", ""))
	por_que_no = "no_empezo"
	if guardada and not FileAccess.file_exists(guardada):
		por_que_no = "no_esta"
		return false
	if guardada and comprueba and not _sirve(guardada, opciones):
		por_que_no = "no_sirve"
		return false
	var copia := clasica.apartar() if hay_partida and sigue else {}
	sim.terminar()
	hay_partida = false
	_carga += 1
	_ya_se_armo()
	if sim.iniciar(interfaz.opciones_de_idioma().merged(opciones, true)):
		clasica.olvidar()
		clasica.soltar(copia)
		return true
	if guardada:
		por_que_no = "no_sirve"
	if copia:
		var que := por_que_no
		clasica.devolver(copia, opciones)
		por_que_no = que
	return false


# Lo que dejó el traspaso al lado (HandOver.h) es un agregado: si lo dañado es eso, la partida se abre sin él
func _sirve(guardada: String, opciones: Dictionary) -> bool:
	opciones = Instalado.opciones().merged(opciones, true)      # sin saber dónde están los datos, la prueba no prueba nada
	if sim.sirve(guardada, opciones):
		return true
	var agregado := guardada.get_basename() + ".TRASPASO"
	if not FileAccess.file_exists(agregado) or DirAccess.rename_absolute(agregado, agregado + ".NO") != OK:
		return false
	var bien := sim.sirve(guardada, opciones)
	if bien:
		DirAccess.remove_absolute(agregado + ".NO")
	else:
		DirAccess.rename_absolute(agregado + ".NO", agregado)
	return bien


# Lo que quedaba de un armado: el que terminó, o el que se dejó por la mitad
func _ya_se_armo() -> void:
	_armando = false
	_dejar_de_anotar()
	if mapa in _viejos:                  # se la dejó antes de que la nueva tuviera el suyo
		mapa = null
	if entidades in _viejos:
		entidades = null
	for n: Node3D in _viejos:
		n.queue_free()
	_viejos.clear()


# Con de_a_cuadros, entre un paso y otro se dibuja el menú; sin eso no espera nunca, y al volver está todo. Los pasos son los mismos. Después de cada _respirar()
# puede haber empezado otra: ahí se termina. Los números son por dónde va, medidos en una partida nueva
func _mostrar_la_nueva(opciones: Dictionary, hasta: int, de_a_cuadros: bool) -> void:
	_viejos.append_array([mapa, entidades].filter(func(n: Node3D) -> bool: return n != null))      # si se dejó una por la mitad, puede faltar alguno
	en_red = opciones.get("modo", "") == "red"
	var al_empezar: int = sim.estado().velocidad
	Luz3D.despejar()
	var leidos: Array[Resource] = []
	if de_a_cuadros:
		_armando = true
		_respiro = Time.get_ticks_msec()
		get_tree().node_added.connect(_entro)
		interfaz.ocultar()               # la barra y el mapa de la que estaba
		for n: Node3D in _viejos:
			n.visible = false
			n.process_mode = Node.PROCESS_MODE_DISABLED
		var faltan := Entidades3D.para_leer()
		for k in faltan.size():      # de a uno; después, quien los pide los tiene al instante
			leidos.append(load(faltan[k]))
			if not await _respirar(30.0 * k / faltan.size()):
				return
	sigue = true
	if entra and not await _repasar():
		return
	Mundos3D.poner(int(argumentos.get("como", sim.estado().terreno)))
	mapa = Mapa3D.new()
	add_child(mapa)
	if de_a_cuadros and not await _respirar(33.0):
		return
	entidades = Entidades3D.new()
	entidades.por_pasos = true
	entidades.mapa = mapa
	entidades.sim = sim
	add_child(entidades)
	var faltan := entidades.pasos()
	for k in faltan.size():
		while faltan[k].call():
			if de_a_cuadros and not await _respirar(33.0 + 37.0 * k / faltan.size()):
				return
		if de_a_cuadros and not await _respirar(33.0 + 37.0 * k / faltan.size()):
			return
	entidades.golpe.connect(sonido.golpe)
	Edificio3D.ritmo = 1.0
	interfaz.minimapa.entidades = entidades
	camara.mapa = mapa
	sigue = true
	archivo = str(opciones.get("partida", ""))
	if archivo:
		mapa.recordar_de(archivo)
	pasos = 0
	while sigue and pasos < hasta:
		sigue = sim.paso()
		pasos += 1
	velocidad = int(argumentos.get("velocidad", str(sim.estado().velocidad)))
	if en_red and not entra:      # si la cambiaron mientras se armaba, _atender_la_red() lo tiene que notar, y decir quién fue
		velocidad = al_empezar
	_antes_de_pausa = velocidad if velocidad else AL_CARGAR if archivo else 12
	_acumulado = 0.0
	_pasos_vistos = pasos
	_nieblas.clear()
	_niebla_vista = 0
	_sacar_foto()
	faltan = entidades.pasos_de_las_fichas()
	for k in faltan.size():
		faltan[k].call()
		if de_a_cuadros and not await _respirar(70.0 + 10.0 * k / faltan.size()):
			return
	if de_a_cuadros and not await _respirar(80.0, ANTES_DE_LO_LARGO):      # el suelo, que son 0,2 a 0,3 s
		return
	if de_a_cuadros and not sim.error():      # _mostrar_foto(), en varios cuadros
		entidades.despedir(sim)
		mapa.empezar_a_actualizar(sim)
		if not await _respirar(88.0):
			return
		mapa.terminar_de_actualizar()
		if not await _respirar(91.0):
			return
		_mostrar_lo_de_encima(false)
	else:
		_mostrar_foto(1e9)
	if de_a_cuadros and not await _respirar(95.0):
		return
	hay_partida = true
	nieve.foto(sim, true)
	huellas.empezar()
	if archivo:
		Caidos3D.recordar(self, archivo)
	interfaz.empezar()
	_primera_mirada()
	sonido.empezar()
	while not mapa.vegetacion.listo(camara.centro()):      # que al aparecer ya esté todo sembrado
		if de_a_cuadros and not await _respirar(97.0):
			return
	if de_a_cuadros and not await _respirar(99.0, ANTES_DE_LO_LARGO):      # el ensayo, en _de_a_poco()
		return
	_armando = false
	for n: Node3D in _viejos:
		n.queue_free()
	_viejos.clear()
	Texturas3D.acomodar()              # y en la baja, las texturas a la mitad: las de esta partida se acaban de cargar


## El lugar que pide --camara o, si no pide ninguno, donde se guardó la partida, o lo más importante del jugador (o el pueblo más grande).
func _primera_mirada() -> void:
	camara.enderezar()
	var c: PackedStringArray = argumentos.get("camara", "").split(",", false)
	if c.size() and c[0].is_valid_float():
		var n := argumentos.camara.split_floats(",") as PackedFloat64Array
		camara.mirar(n[0] - Mapa3D.MITAD, n[1] - Mapa3D.MITAD, n[2] if n.size() > 2 else camara.ANCHO, n[3] if n.size() > 3 else 0.0, n[4] if n.size() > 4 else 0.0)
		return
	var guardada := sim.vista()
	if c.is_empty() and guardada.x >= 0:       # donde estaba quien la guardó
		camara.mirar(guardada.x + 0.5 - Mapa3D.MITAD, guardada.y + 0.5 - Mapa3D.MITAD)
		return
	var donde: Vector2 = load("res://guiones/comprobar3d.gd").buscar(self, c[0] if c.size() else "pueblo")
	camara.mirar(donde.x - Mapa3D.MITAD, donde.y - Mapa3D.MITAD, float(c[1]) if c.size() > 1 else camara.ANCHO, float(c[2]) if c.size() > 2 else 0.0, float(c[3]) if c.size() > 3 else 0.0)


func orden_dada() -> void:
	_por_entrar = true


## Para el 2D o para acá, mirando a donde está la cámara.
func guardar(ruta: String, pisar: bool) -> bool:
	if not _con_su_velocidad(sim.guardar.bind(ruta, _mira(), pisar)):
		return false
	mapa.anotar_en(ruta)
	Caidos3D.anotar(self, ruta)
	archivo = ruta
	clasica.ya_se_guardo()
	return true


# ---------- el reloj

func _process(delta: float) -> void:
	_encerrar_mouse()
	if not hay_partida or _armando:
		return
	if en_red and sigue:
		_atender_la_red()
	var d := 1.0 / fijo if fijo > 0.0 else minf(delta, 0.25)
	var antes := pasos
	var fraccion := avanzar(d)
	var entraron := false
	if pasos == antes and _por_entrar and velocidad == 0 and sigue and not interfaz.menu.visible:
		sigue = sim.aplicar()      # sin dar el paso: lo que se manda en pausa se ve en el momento, como en el 2D
		_sacar_foto()
		entraron = true
	var hubo_foto := pasos != antes or entraron
	var apuro := (velocidad >= SIN_LIMITE or _se_apura and (se_mira or entra)) and sigue and not interfaz.menu.visible
	mapa.con_apuro = apuro
	mapa.se_ve_hasta = camara.radio()
	if hubo_foto or _atrasado and not apuro:      # al dejar de ir a toda velocidad, todo al día en ese mismo cuadro
		_por_entrar = false
		if apuro:
			_mostrar_de_a_partes(d)
		else:
			_mostrar_foto(d, not _queda and not _atrasado)      # con un paso en cada cuadro no hay en cuál ponerlo: no se deja nunca dos veces seguidas
			_atrasado = false
		interfaz.foto()
		if not sigue and (not automatica or con_final):
			interfaz.termino()
	elif _queda:
		_lo_que_espera()
	if apuro and _turno != 2 or hubo_foto and not apuro and not _sin_sembrar:
		_sin_sembrar = true
	else:
		_sin_sembrar = false
		mapa.vegetacion.seguir(camara.centro())
	if not interfaz.menu.visible:
		camara.mover(d)
	dibujar(d, fraccion)
	interfaz.dibujar(d)
	Luz3D.alumbrar()


var _la_cambio := ""      # quién cambió la velocidad, hasta que se dice


# Lo que llegó de los demás, también en pausa: la velocidad es de todos, y a quien falta se lo nombra
func _atender_la_red() -> void:
	if not sim.red_atender():
		sigue = false
		return
	var quedan := sim.red_lugares()
	if internet and quedan >= 0 and quedan != _lugares:      # le toca a uno solo decirle al servidor cuántos reinos más entran
		_lugares = quedan
		internet.pedir({"t": "lugares", "n": quedan})
	var v: int = sim.estado().velocidad
	var dicen := ""
	for r in sim.red_aviso().split("\n", false):
		var c := r.split("\t")
		if c[0] != "velocidad":
			dicen += r + "\n"
		elif v != velocidad and int(c[2]) != velocidad:      # pueden venir varias juntas, y haber quedado como estaba
			_la_cambio = sim.texto("red_velocidad_paro") % c[1] if c[2] == "0" else sim.texto("red_velocidad_siguio") % c[1] if velocidad == 0 and int(c[2]) == _antes_de_pausa \
					else sim.texto("red_velocidad_puso") % [c[1], paso_de(int(c[2]))]
	if v != velocidad:
		if velocidad:
			_antes_de_pausa = velocidad
		velocidad = v
		interfaz.barra.velocidad()
	if internet and internet.volviendo():
		interfaz.de_la_red("internet\t" + sim.texto("red_volviendo"))
	elif _se_apura:
		interfaz.de_la_red("internet\t" + sim.texto("red_poniendo_al_dia"))
	else:
		interfaz.de_la_red("" if se_mira else dicen)
		if _la_cambio and (se_mira or not dicen):      # lo de esperar a alguien va antes
			interfaz.avisos.decir(_la_cambio)
			_la_cambio = ""


const MUY_ATRAS := 400                    # pasos. El servidor da de a diez segundos
const ALCANZADA := 150


## Hace andar la simulación lo que toca. Devuelve cuántos pasos de reloj pasaron, con decimales.
func avanzar(d: float) -> float:
	if velocidad == 0 and not (entra and sim.red_faltan() > 0) or not sigue or (interfaz.menu.visible or preparando) and not en_red:
		return 0.0
	if se_mira or entra:                             # quien llega tarde la ve pasar rápido hasta alcanzarla, y después sigue al paso de los que juegan
		var faltan := sim.red_faltan()
		_se_apura = entra or faltan > (ALCANZADA if _se_apura else MUY_ATRAS)
	if velocidad >= SIN_LIMITE and not en_red or (se_mira or entra) and (_se_apura or velocidad == 0):
		var fin := Time.get_ticks_usec() + POR_CUADRO_US
		var tope := pasos + (pasos_por_cuadro if pasos_por_cuadro else 1000000)
		var sin_foto := 0
		while sigue and pasos < tope and (pasos_por_cuadro or Time.get_ticks_usec() < fin):
			_paso(false)
			if en_red and sim.espera():
				break
			sin_foto += 1
			if sin_foto == FOTO_CADA:
				_otra_foto()
				sin_foto = 0
		if not sim.error():
			if sin_foto:
				_otra_foto()
			_leer_niebla()
		alfa = 1.0
		return 1.0
	var van := d * velocidad
	_acumulado += van
	for i in mini(int(_acumulado), 4):       # si la pantalla se atrasó mucho, no se corre a alcanzarla
		_paso()
		if sim.espera():                    # falta lo de alguien: ese paso se pide de nuevo en el próximo cuadro
			_acumulado = 1.0
			alfa = 1.0
			return 0.0 if i == 0 else van
	_acumulado = fmod(_acumulado, 1.0)
	alfa = _acumulado
	return van


# Una foto por paso: así "antes" es el paso anterior y lo que falta en una foto de verdad se fue. A toda velocidad, una cada tantos y sin mirar la niebla: eso va
# al final del cuadro.
func _paso(con_foto := true) -> void:
	if not sigue:
		return
	var empieza := Time.get_ticks_usec()
	sigue = sim.paso()
	tardo_us += Time.get_ticks_usec() - empieza
	if sim.espera():
		return
	pasos += 1
	if sim.error():
		return
	if sim.toca_guardar() and not en_red:
		_guardar_sola()
	if con_foto:
		_sacar_foto()


# La velocidad y la pausa se llevan acá, y el 2D las guarda con la partida. En red la velocidad es la de todos, y no se guarda: no hay nada que poner
func _con_su_velocidad(guarda: Callable) -> bool:
	if en_red:
		return guarda.call()
	var suya: int = sim.estado().velocidad
	sim.red_velocidad(velocidad)
	var bien: bool = guarda.call()
	sim.red_velocidad(suya)
	return bien


# Cada dos meses, como el 2D: en la misma carpeta que las demás. En una prueba, sólo si le dieron una
func _guardar_sola() -> void:
	if automatica and not OS.has_environment("SKCONFIG"):
		return
	var empieza := Time.get_ticks_usec()
	var carpeta: String = interfaz.menu.carpeta_para_guardar()
	if _con_su_velocidad(sim.guardar_sola.bind(carpeta, _mira())):      # la de antes pasó a ser AUTO3D2, y su campo va con ella
		var esta := carpeta.path_join("AUTO3D.SAV")
		if FileAccess.file_exists(Mapa3D.campo_de(esta)):
			DirAccess.rename_absolute(Mapa3D.campo_de(esta), Mapa3D.campo_de(carpeta.path_join("AUTO3D2.SAV")))
			Caidos3D.mudar(esta, carpeta.path_join("AUTO3D2.SAV"))
		mapa.anotar_en(esta)
		Caidos3D.anotar(self, esta)
		clasica.ya_se_guardo()
	else:
		interfaz.avisar(sim.texto("no_guardo"))
	tardo_en_guardar = Time.get_ticks_usec() - empieza


func _mira() -> Vector2i:
	return Vector2i((camara.blanco + Vector2.ONE * Mapa3D.MITAD).floor())


## Quedarse después de ganar o perder.
func seguir() -> bool:
	sigue = sim.seguir()
	return sigue


func _sacar_foto() -> void:
	_otra_foto()
	_leer_niebla()


# Cada foto dice sólo lo que se cayó desde la anterior, y en un cuadro entran varias: sin juntarlo, casi nada de lo que cae a toda velocidad dejaba ruina
func _otra_foto() -> void:
	sim.foto()
	entidades.anotar_bajas(sim)


func _leer_niebla() -> void:
	if sim.capa_cambio(Simulacion.CAPA_VISTA) > _niebla_vista or _nieblas.size() < 2:
		var vista := sim.capa(Simulacion.CAPA_VISTA)
		var i := Image.create_from_data(Mapa3D.LADO, Mapa3D.LADO, false, Image.FORMAT_RG8, Relieve.niebla(vista))
		if _nieblas.size() < 2:
			_nieblas.append(ImageTexture.create_from_image(i))
			if _nieblas.size() < 2:
				_nieblas.append(ImageTexture.create_from_image(i))
		else:
			_nieblas.reverse()
			_nieblas[1].update(i)
		_todo_a_la_vista = vista.count(87) == vista.size()
		_niebla_vista = sim.numero_de_foto()
	elif _nieblas[0] != _nieblas[1]:
		_nieblas[0] = _nieblas[1]        # quedó quieta: no hay nada que mezclar


# A velocidad normal uno de cada tres cuadros trae un paso, y ése es el que tarda. Con "puede_esperar", lo que no se nota si llega un cuadro después (el
# minimapa, las sombras de los árboles) no va en ése: queda para _lo_que_espera(), que también anda en pausa.
func _mostrar_foto(d: float, puede_esperar := false) -> void:
	if sim.error():
		sigue = false
		return
	entidades.despedir(sim)          # antes: abajo de lo que se está cayendo, el suelo no cambia
	mapa.actualizar(sim, d, puede_esperar)
	_mostrar_lo_de_encima(puede_esperar)


func _mostrar_lo_de_encima(puede_esperar: bool) -> void:
	entidades.foto(sim)
	huellas.foto(sim, nieve.hay)
	_queda = true
	if not puede_esperar:
		_lo_que_espera()


# A toda velocidad cada cuadro trae un paso, y casi siempre cambió algo de todo: las unidades y lo que se cae van en todos los cuadros, y lo demás por turnos.
# Ahí pasan casi tres segundos de juego por cuadro: que una casa se vea dos cuadros después no se nota, y que la imagen se trabe, sí.
func _mostrar_de_a_partes(d: float) -> void:
	if sim.error():
		sigue = false
		return
	_atrasado = true
	_turno = (_turno + 1) % 3
	var construcciones := _turno == 0 or entidades.quedan_a_la_vista
	entidades.despedir(sim)
	if construcciones:
		mapa.vegetacion.leer_pueblos(sim)      # antes de entidades.foto(): dice cuáles se acaban de fundar
	if _turno:
		mapa.actualizar_con_apuro(sim, d, _turno == 1)
	entidades.foto(sim, construcciones, true)
	if _turno == 2:
		nieve.foto(sim)
		interfaz.minimapa.foto(sim)


func _lo_que_espera() -> void:
	_queda = false
	mapa.lo_que_espera()
	nieve.foto(sim)
	interfaz.minimapa.foto(sim)


func dibujar(d: float, van: float) -> void:
	var m := niebla.material_override as ShaderMaterial
	m.set_shader_parameter("vista_antes", _nieblas[0])
	m.set_shader_parameter("vista", _nieblas[1])
	m.set_shader_parameter("mezcla", alfa)
	niebla.visible = not _todo_a_la_vista or _se_ve_el_borde()
	var quieta := velocidad == 0 or (interfaz.menu.visible or preparando) and not en_red
	entidades.pausar(quieta)
	nieve.dibujar(0.0 if quieta else d, camara.centro(), camara.ancho)
	huellas.dibujar(0.0 if quieta else d, nieve.cae)
	_al_ritmo(d)
	_territorio.mirar(interfaz.minimapa)
	entidades.dibujar(alfa, d, van, camara, camara.centro(), camara.radio())


# Lo que acompaña a la obra va tan rápido como la partida. A toda velocidad se cuentan los pasos que entraron, que cambian de un cuadro a otro
func _al_ritmo(d: float) -> void:
	if velocidad and d > 0.0:
		var van := float(velocidad) if velocidad < SIN_LIMITE else (pasos - _pasos_vistos) / d
		Edificio3D.ritmo = lerpf(Edificio3D.ritmo, clampf(van / NORMAL, 0.5, 8.0), 1.0 - exp(-d * 6.0))
	_pasos_vistos = pasos


# Con todo el mapa a la vista la niebla sólo hace falta si se ve lo de afuera: apagada no cuesta nada.
func _se_ve_el_borde() -> bool:
	var t := get_viewport().get_visible_rect().size
	for q in [Vector2.ZERO, Vector2(t.x, 0), t, Vector2(0, t.y)]:
		var o := camara.project_ray_origin(q)
		var r := camara.project_ray_normal(q)
		if r.y > -0.02:
			return true
		var p := o - r * (o.y + 1.5) / r.y
		if maxf(absf(p.x), absf(p.z)) > Mapa3D.MITAD - 1.0:
			return true
	return false


# ---------- el mouse, adentro de la ventana

# Mientras se juega, el mouse no sale: con otro monitor al lado, o con la barra de título arriba, no habría forma de apoyarlo en el borde que mueve la
# cámara. Lo sueltan el menú, perder el foco, Ctrl+G, como en el 2D, y Alt o Super: con el mouse tomado, el escritorio no podría abrir su Alt+Tab.
# Para encerrarlo tiene que haber entrado solo: a quien arrastra la ventana desde la barra de título no se le saca el mouse de la mano.
func _encerrar_mouse() -> void:
	var v := get_window()
	var puede := camara.con_mouse and hay_partida and not interfaz.menu.visible and not camara.suelto and v.has_focus() \
			and not Input.is_key_pressed(KEY_ALT) and not Input.is_key_pressed(KEY_META)
	if Input.mouse_mode == Input.MOUSE_MODE_CONFINED:
		if not puede:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif puede and not Input.get_mouse_button_mask() and Rect2i(v.position, v.size).has_point(DisplayServer.mouse_get_position()):
		Input.mouse_mode = Input.MOUSE_MODE_CONFINED


# ---------- velocidad, luz y Esc

## De 0 a 9, como las teclas del 2D.
func paso_de_velocidad() -> int:
	return paso_de(velocidad)


static func paso_de(cual: int) -> int:
	for k in VELOCIDADES.size():
		if cual <= VELOCIDADES[k]:
			return k
	return VELOCIDADES.size() - 1


func cambiar_velocidad(cuanto: int) -> void:
	poner_velocidad(VELOCIDADES[clampi((paso_de_velocidad() if velocidad else 0) + cuanto, 1, VELOCIDADES.size() - 1)])


func poner_velocidad(v: int) -> void:
	if v == 0 and velocidad == 0:
		v = _antes_de_pausa
	if en_red and not sim.red_velocidad(v):      # es la de todos
		if v and not se_mira:
			var de := velocidades_red
			var dice: String = sim.texto("red_velocidad_no") if de.x == de.y else sim.texto("red_velocidad_fuera") % [de.x, de.y]
			if interfaz.menu.visible:
				interfaz.menu.avisar(dice)
			else:
				interfaz.avisos.decir(dice)
		return
	if velocidad:
		_antes_de_pausa = velocidad
	velocidad = v
	interfaz.barra.velocidad()


func otra_luz() -> void:
	var nombres := luces.keys()
	_luz = nombres[(nombres.find(_luz) + 1) % nombres.size()]
	poner_luz(_luz)


# Esc va antes que los controles: con un cartelito de ayuda a la vista, Godot se lo queda para cerrarlo y habría que apretarlo dos veces
func _input(e: InputEvent) -> void:
	if not e is InputEventKey or e.keycode != KEY_ESCAPE or not e.pressed or e.echo:
		return
	get_viewport().set_input_as_handled()
	if interfaz.obra.activa:
		interfaz.obra.dejar()
	elif interfaz.reportes.visible and not interfaz.menu.visible:
		interfaz.reportes.cerrar()
	elif interfaz.avisos.registro and not interfaz.menu.visible:      # en el 2D es un reporte más
		interfaz.avisos.abrir_registro()
	elif interfaz.menu.visible:
		interfaz.menu.atras()
	elif interfaz.panel.visible and interfaz.panel.submenu:
		interfaz.panel.abrir("")
	else:
		interfaz.menu.abrir()


# ---------- capturas seguidas

func _secuencia(p: PackedStringArray) -> void:
	DirAccess.make_dir_recursive_absolute(p[0])
	for i in 40:
		await get_tree().process_frame
	for i in int(p[1]):
		for k in int(p[2]):
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im := get_viewport().get_texture().get_image()
		if p.size() > 6:
			im.get_region(Rect2i(int(p[3]), int(p[4]), int(p[5]), int(p[6]))).save_jpg("%s/%02d.jpg" % [p[0], i], 0.92)
		else:
			im.save_png("%s/%02d.png" % [p[0], i])
	print("SECUENCIA lista")
	Entidades3D.salir(get_tree())
