# La interfaz de la partida en 3D: la única puerta por la que partida3d.gd le habla. Junta la barra, el minimapa, el panel, los
# avisos, los reportes, el menú, lo que se elige con el mouse y las marcas sobre el mundo.
#
#   interfaz.empezar()            una partida nueva
#   interfaz.foto()               hubo un paso y ya se sacó la foto
#   interfaz.dibujar(delta)       en cada cuadro, después de poner las cosas en su lugar
#   interfaz.termino()            se terminó: mostrar cómo
#
# No decide reglas ni sabe textos: pregunta al puente (Simulacion) qué se puede, cuánto cuesta, por qué no y cómo se dice. Mirar y
# usar la interfaz no cambia la partida; sólo la cambian las órdenes, que pasan todas por dar() o por eleccion.gd y obra.gd.
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Interfaz3D
extends CanvasLayer

const AJUSTES := "user://interfaz.cfg"
const SOBRESALE := 1.0         # las banderas y las armas de un fuerte, arriba del alto que cuenta para el clic
const ALTO := 1080.0           # la pantalla para la que están pensadas las medidas
const MUEVEN := [Simulacion.ORDEN_MANDAR, Simulacion.ORDEN_MOVER, Simulacion.ORDEN_MARCHAR, Simulacion.ORDEN_PUNTO_DE_PASO, Simulacion.ORDEN_PARAR, Simulacion.ORDEN_ATACAR_UNIDAD,
		Simulacion.ORDEN_ATACAR_EDIFICIO, Simulacion.ORDEN_ATACAR_PUEBLO, Simulacion.ORDEN_ENTRAR_A_EDIFICIO, Simulacion.ORDEN_ENTRAR_A_PUEBLO, Simulacion.ORDEN_SUBIR_A_BARCO, Simulacion.ORDEN_ASENTAR,
		Simulacion.ORDEN_VOLVER_AL_FUERTE]      # las que hacen caminar a lo elegido: marcas.mandaron()

var p: Partida3D
var sim: Simulacion
var mapa: Mapa3D
var entidades: Entidades3D
var camara: Camara3DPartida
var minimapa: Minimapa3D
var _marco := MarcoMinimapa.new()
var indice := IndiceInterfaz.new()
var idioma := "en"
var escala := 1.0
var _toca_mirar_orillas := 0     # en qué cuadro se vuelve a mirar qué hay contra las orillas

var eleccion := EleccionInterfaz.new()
var obra := ObraInterfaz.new()
var suelo := SueloInterfaz.new()
var marcas := MarcasInterfaz.new()
var enlaces := EnlacesInterfaz.new()
var barra := BarraInterfaz.new()
var panel := PanelInterfaz.new()
var avisos := AvisosInterfaz.new()
var leccion := LeccionInterfaz.new()
var reportes := ReportesInterfaz.new()
var menu := MenuInterfaz.new()
var actualizador: Actualizador      # sólo en un juego instalado
var lamina := LaminaInterfaz.new()
var teclado := TecladoInterfaz.new()
var rutas := RutasInterfaz.new()
var rendimiento := RendimientoInterfaz.new()

var _raiz := Control.new()
var _ayuda := PanelContainer.new()
var lluvia := Lluvia3D.new()
var _copia := BackBufferCopy.new()      # el mundo sin nada escrito, para lo que lo deja ver: VidrioInterfaz
var _vidrios: Array[VidrioInterfaz] = []
var _llueve := 0
var _que_ayuda := TemaInterfaz.letrero("", TemaInterfaz.CHICA + 1)
var _de_tecnologia := {}
var _dibujos := {}
var _nombres := {}
var _plantas := {}
var _ordenes := 0              # cuántas se dieron en esta partida
# La ayuda de abajo es para quien juega por primera vez: sale en una partida, hasta la tercera orden, y no vuelve en cada carga. Cuenta como vista con la primera orden,
# o si estuvo un rato a la vista
const RATO_DE_LA_AYUDA := 20.0
var _ayuda_vista := false
var _con_ayuda := true         # en esta partida
var _a_la_vista := 0.0
var _con_jugador := false      # hay a quién preguntarle al final. No alcanza con mirar su reino: si perdió, ya no está


func _init(partida: Partida3D) -> void:
	p = partida
	sim = p.sim
	layer = 10


func _ready() -> void:
	camara = p.camara
	_raiz.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_raiz.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_raiz.theme = TemaInterfaz.tema()
	add_child(_raiz)
	for n: Object in [eleccion, obra, marcas, enlaces, barra, panel, avisos, leccion, reportes, menu, teclado, rutas, rendimiento]:
		n.set("i", self)
	p.add_child(suelo)
	p.add_child(obra)
	add_child(eleccion)
	add_child(teclado)

	for n: Control in [marcas, enlaces]:      # escriben sobre el mundo, sin lo demás del tema
		n.theme = Theme.new()
		n.theme.default_font = TemaInterfaz.titulos()
		n.theme.default_font_size = TemaInterfaz.NORMAL
	add_child(lluvia)               # está en el mundo, y no en la pantalla
	_copia.copy_mode = BackBufferCopy.COPY_MODE_RECT
	_raiz.add_child(_copia)
	_raiz.add_child(marcas)
	_raiz.add_child(enlaces)
	_raiz.add_child(avisos)
	barra.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	barra.custom_minimum_size.y = TemaInterfaz.BARRA_ALTO
	_raiz.add_child(barra)
	minimapa = Minimapa3D.new(TemaInterfaz.MINIMAPA)
	minimapa.camara = camara
	minimapa.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	minimapa.position = Vector2(-TemaInterfaz.MARGEN - (TemaInterfaz.COLUMNA + TemaInterfaz.MINIMAPA) / 2.0, TemaInterfaz.BARRA_ALTO + MarcoMinimapa.ARRIBA)
	_raiz.add_child(minimapa)
	_marco.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_marco.position = Vector2(-TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN, TemaInterfaz.BARRA_ALTO - ArteInterfaz.GRANITO)
	_marco.size = Vector2(TemaInterfaz.COLUMNA + 2 * TemaInterfaz.MARGEN, TemaInterfaz.MINIMAPA + 2 * TemaInterfaz.MARGEN)
	_raiz.add_child(_marco)
	minimapa.visibility_changed.connect(func() -> void: _marco.visible = minimapa.visible)
	minimapa.ir.connect(ir_al_casillero)
	eleccion.cambio.connect(func(_sigue: bool) -> void: rutas_del_minimapa())
	minimapa.mandar.connect(func(c: Vector2) -> void: eleccion.mandar_a(Vector2i(c), 0, false, false, Input.is_key_pressed(KEY_SHIFT)))
	panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	panel.custom_minimum_size.x = _marco.size.x      # sigue la columna del minimapa: los dos marcos comparten el granito
	panel.position = Vector2(-_marco.size.x, _marco.position.y + _marco.size.y - ArteInterfaz.GRANITO)
	_raiz.add_child(panel)
	_ayuda.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ayuda.add_theme_stylebox_override("panel", TemaInterfaz.velo(9))
	TemaInterfaz.de_piedra(_ayuda)
	_que_ayuda.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_que_ayuda.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_ayuda.add_child(_que_ayuda)
	_raiz.add_child(_ayuda)
	_raiz.add_child(leccion)
	_vidrios = [avisos.vidrio, VidrioInterfaz.new(reportes)]
	_raiz.add_child(_vidrios[1])
	_raiz.add_child(reportes)
	_raiz.add_child(rendimiento)
	_raiz.add_child(menu)
	_raiz.add_child(lamina)
	_mostrar(false)
	AyudaInterfaz.acomodar(get_tree(), menu)

	eleccion.cambio.connect(func(sigue: bool) -> void:
		if sigue:                  # sólo se fue alguno del grupo: los botones no se mueven
			panel.ensuciar()
		else:
			obra.dejar()
			panel.de_nuevo())
	get_viewport().size_changed.connect(escalar)
	poner_idioma(p.argumentos.get("idioma", _idioma_guardado()), false)
	if p.argumentos.has("actualizacion"):
		actualizador = Actualizador.de_muestra(int(p.argumentos.actualizacion))
		add_child(actualizador)
	elif Instalado.si() and not p.automatica and not Instalado.de_la_tienda():
		actualizador = Actualizador.new()
		actualizador.sale = Entidades3D.salir.bind(get_tree())
		actualizador.aviso = p.argumentos.get("aviso", Actualizador.AVISO)      # para probar con otra página: igual tiene que venir firmado
		add_child(actualizador)
		actualizador.cambio.connect(menu.hay_novedades)
		if PreferenciasInterfaz.de("actualizaciones"):
			actualizador.buscar()
	_ayuda_vista = not _es_prueba() and _ayuda_anotada()
	escalar()


## Todo está medido para 1080 de alto. En otra pantalla se agranda entero, y las letras se vuelven a dibujar a ese tamaño.
func escalar() -> void:
	var v := get_window()
	var nueva := clampf(snappedf(minf(v.size.y / ALTO, v.size.x / 1500.0), 0.01), 0.6, 4.0)
	if is_equal_approx(nueva, escala) and is_equal_approx(v.content_scale_factor, nueva):
		return
	escala = nueva
	v.content_scale_factor = nueva
	BotonInterfaz.medidas(nueva)
	rotular()


func _ya_vio_la_ayuda() -> void:
	if not _ayuda_vista:
		_ayuda_vista = true
		if not _es_prueba():
			_anotar_la_ayuda()


func _anotar_la_ayuda() -> void:
	var c := ConfigFile.new()
	c.load(AJUSTES)
	c.set_value("interfaz", "ayuda_vista", true)
	c.save(AJUSTES)


func _ayuda_anotada() -> bool:
	var c := ConfigFile.new()
	return c.load(AJUSTES) == OK and c.get_value("interfaz", "ayuda_vista", false) == true


func _mostrar(si: bool) -> void:
	for n: Control in [marcas, enlaces, barra, minimapa, avisos, _ayuda]:
		n.visible = si
	panel.visible = panel.visible and si


# ---------- idioma

func _es_prueba() -> bool:
	return p.argumentos.has("captura") or p.argumentos.has("prueba") or p.argumentos.has("secuencia")


func _idioma_guardado() -> String:
	if _es_prueba():
		return "es"            # una prueba no puede depender de lo que alguien eligió en el menú
	var c := ConfigFile.new()
	return c.get_value("interfaz", "idioma", OS.get_locale()) if c.load(AJUSTES) == OK else OS.get_locale()


## Lo que hay que sumar a las opciones de iniciar() o preparar().
func opciones_de_idioma() -> Dictionary:
	var d := {"idioma": idioma}.merged(Instalado.opciones())
	var carpeta: String = p.argumentos.get("idiomas", OS.get_environment("SK_IDIOMAS"))
	return d.merged({"idiomas": carpeta}, true) if carpeta else d


## "es", "de", "pt_BR"... o el del sistema, "es_AR". Si no está, inglés.
func poner_idioma(codigo: String, recordar: bool) -> void:
	var hay := MenuInterfaz.IDIOMAS.keys()
	var corto := codigo.get_slice(".", 0)
	idioma = corto if corto in hay else corto.get_slice("_", 0) if corto.get_slice("_", 0) in hay else "pt_BR" if corto.begins_with("pt") else "en"
	if sim.activa():
		sim.idioma(idioma)
	elif not sim.preparar(opciones_de_idioma()):
		push_error("no se pudieron leer los textos: ", sim.error())
	if recordar:
		var c := ConfigFile.new()
		c.load(AJUSTES)
		c.set_value("interfaz", "idioma", idioma)
		c.save(AJUSTES)
	rotular()


## Vuelve a escribir y a dibujar todo: cambió el idioma o el tamaño.
func rotular() -> void:
	TemaInterfaz.separar_como(sim.texto("mil"))
	_nombres.clear()
	_dibujos.clear()
	marcas.olvidar_nombres()
	barra.rotular()
	_que_ayuda.text = sim.texto("ayuda_ordenes") + "\n" + sim.texto("ayuda_camara") + "\n" + sim.texto("ayuda_angulo")
	panel.ensuciar()
	avisos.ensuciar()
	leccion.armar()
	reportes.armar()
	menu.olvidar()
	menu.armar()
	if entidades:
		entidades.renombrar()


# ---------- la partida

func hay_partida() -> bool:
	return p.hay_partida


## De cuáles dibuja el camino: las elegidas, si en «Rutas de las unidades» está el minimapa.
func rutas_del_minimapa() -> void:
	minimapa.elegidas.assign(eleccion.ids if eleccion.clase == "u" and PreferenciasInterfaz.de("rutas") & 2 else [])
	if p.hay_partida:
		minimapa.caminos(sim)


## Si un clic en el mundo hace algo.
func se_juega() -> bool:
	return p.hay_partida and not menu.visible


func empezar() -> void:
	mapa = p.mapa
	entidades = p.entidades
	marcas.olvidar_ordenes()
	suelo.mapa = mapa
	mapa.suelo_cambio.connect(func(_sectores: PackedInt32Array) -> void:
		marcas.suelo_cambio()
		minimapa.ensuciar())
	minimapa.entidades = entidades
	var e := sim.estado()
	minimapa.mostrar(e.minimapa, e.minimapa_en_el_suelo == 1)
	menu.puesto = 0
	menu.nueva.empezo(e.semilla)
	obra.dejar()
	eleccion.vaciar()
	_nombres.clear()
	_plantas.clear()
	_dibujos.clear()               # los edificios llevan los colores del reino
	marcas.olvidar_nombres()
	avisos.de_nuevo()
	rutas.de_nuevo()
	reportes.de_nuevo()
	leccion.empezar()
	_ordenes = 0
	_con_ayuda = not _ayuda_vista
	_a_la_vista = 0.0
	_mostrar(true)
	sim.eventos()
	foto()
	lluvia.empezar(_llueve)
	_con_jugador = indice.jugador > 0
	barra.velocidad()


## Entró con la partida empezada, y acaba de surgir su reino: hasta ahora no tenía ninguno.
func surgio() -> void:
	_nombres.clear()
	_plantas.clear()
	_dibujos.clear()
	marcas.olvidar_nombres()
	minimapa.ensuciar()
	foto()
	_con_jugador = indice.jugador > 0
	_con_ayuda = not _ayuda_vista


## Mientras se arma otra. La vuelve a mostrar empezar().
func ocultar() -> void:
	lluvia.empezar(0)
	_mostrar(false)


## Se dejó la partida para ir al menú principal: que no quede nada suyo.
func dejar() -> void:
	lluvia.empezar(0)
	obra.dejar()
	eleccion.vaciar()
	reportes.cerrar()
	menu.puesto = 0
	leccion.cual = 0
	leccion.armar()
	_mostrar(false)


# Lo alto que está construido contra las orillas del mundo, para que la cámara lo deje ver entero (Camara3DPartida.en_la_orilla). La punta está al
# medio de la planta: cuanto más adentro, menos se pasa del último casillero en la pantalla, que mira al suelo con unos 32 grados allá arriba.
func _mirar_las_orillas() -> void:
	var techos: Array[PackedFloat32Array] = [PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array()]
	for que: Array in [[indice.edificios, Simulacion.EDIFICIO_CAMPOS], [indice.pueblos, Simulacion.PUEBLO_CAMPOS]]:
		for f in range(0, que[0].size(), que[1]):
			var h := indice.huella(que[0][f])
			if Rect2i(6, 6, Mapa3D.LADO - 12, Mapa3D.LADO - 12).encloses(h):
				continue
			var medio := Vector2(h.position) + Vector2(h.size) / 2.0
			var hasta := [Mapa3D.LADO - medio.x, Mapa3D.LADO - medio.y, medio.x, medio.y]
			for k in 4:
				var pasa: float = eleccion.volumen(que[0][f]).size.y + SOBRESALE - hasta[k] * 0.62
				if pasa <= 0.0:
					continue
				if techos[k].is_empty():
					techos[k].resize(Mapa3D.LADO)
				for c in range(h.position[1 - k % 2], h.end[1 - k % 2]):
					techos[k][c] = maxf(techos[k][c], pasa)
	camara.en_la_orilla = techos


## Hubo un paso: qué cambió y qué pasó.
func foto() -> void:
	indice.leer(sim)
	Siluetas3D.poner_al_dia(get_tree())
	if Engine.get_process_frames() >= _toca_mirar_orillas:
		_toca_mirar_orillas = Engine.get_process_frames() + 60
		_mirar_las_orillas()
	_llueve = sim.estado().get("lluvia", 0)
	avisos.entraron_las_respuestas()
	panel.contratado = PackedInt32Array()
	marcas.foto()
	eleccion.revisar()
	var e := sim.eventos()
	var salen: Array[int] = []
	var suelta := false
	for k in range(0, e.size(), Simulacion.EVENTO_CAMPOS):
		match e[k + Simulacion.EVENTO_TIPO]:
			Simulacion.EV_SALEN:       # las que salen por orden del jugador quedan elegidas, como en el 2D
				salen.clear()
				suelta = true
			Simulacion.EV_SALE:
				var id := indice.id_de("u", e[k + Simulacion.EVENTO_RECNO])
				if id:
					salen.append(id)
			Simulacion.EV_NOTICIA:
				avisos.ensuciar()
			Simulacion.EV_OBJETO:
				if e[k + Simulacion.EVENTO_CAMBIO] in [Simulacion.SOBORNADO, Simulacion.ASESINADO]:
					_salio(e[k + Simulacion.EVENTO_RECNO], e[k + Simulacion.EVENTO_CAMBIO], e[k + Simulacion.EVENTO_DATO1])
			Simulacion.EV_NO_SE_PUDO:
				avisar_motivo(e[k + Simulacion.EVENTO_DATO1])
	if salen:
		eleccion.elegir("u", salen)
	elif suelta and eleccion.clase == "u":
		eleccion.elegir("", [])
	panel.ensuciar()


# Cómo salió un soborno o un asesinato: en el panel de ese edificio, hasta «Continuar», como en el 2D. Si ya no es el elegido, un cartel
func _salio(edificio: int, que: int, como: int) -> void:
	if que == Simulacion.SOBORNADO and panel.soborno_en != edificio:
		return                     # lo intentó un espía de otro reino, y eso no se cuenta
	var bien := como == 1 or (que == Simulacion.ASESINADO and como == 2)
	var dice := [[("soborno_" if que == Simulacion.SOBORNADO else "asesinato_") + ("bien" if bien else "mal"), bien]]
	if que == Simulacion.ASESINADO and como == 1:
		dice.append(["espia_escapo", true])
	elif not bien or que == Simulacion.ASESINADO:
		dice.append(["espia_ejecutado", false])
	panel.soborno_en = 0
	if eleccion.clase == "e" and eleccion.ids[0] == indice.id_de("e", edificio):
		panel.resultado = dice
	else:                          # salió bien, pero el espía murió: ni verde ni rojo
		var todo := dice.all(func(d: Array) -> bool: return d[1] == bien)
		avisos.decir("\n".join(dice.map(func(d: Array) -> String: return sim.texto(d[0]))), false, TemaInterfaz.LETRA if not todo else TemaInterfaz.VERDE if bien else TemaInterfaz.ROJO)


func _input(e: InputEvent) -> void:
	if e is InputEventMouse:
		BotonInterfaz.el_mouse = e.position


# La rueda sobre un panel, un menú o un reporte es suya aunque no tenga qué correr: si no, Godot se la pasa a la cámara
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_LEFT, MOUSE_BUTTON_WHEEL_RIGHT] and raton_sobre_la_interfaz():
		get_viewport().set_input_as_handled()


func dibujar(delta: float) -> void:
	lluvia.mirar(_llueve, delta, p.velocidad > 0 and se_juega(), camara.centro(), camara.ancho)
	suelo.empezar()
	if se_juega():
		enlaces.mirar()
		eleccion.mirar()
		obra.mirar(suelo, delta)
		_ayuda.visible = _con_ayuda and _ordenes < 3 and not reportes.visible and not obra.activa and indice.jugador > 0
		if _ayuda.visible and not menu.visible and _ayuda.modulate.a > 0.0:
			_a_la_vista += delta
			if _a_la_vista > RATO_DE_LA_AYUDA:
				_ya_vio_la_ayuda()
	if _ayuda.visible:             # al lado de las noticias, sin pisarlas. También con el menú abierto: ahí se cambia el idioma
		var desde := avisos.fin_de_las_noticias() + TemaInterfaz.MARGEN
		var hasta := _raiz.size.x - TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN
		_que_ayuda.custom_minimum_size.x = minf(_que_ayuda.get_theme_default_font().get_multiline_string_size(_que_ayuda.text, 0, -1, TemaInterfaz.CHICA + 1).x + 4.0, hasta - desde - 16.0)
		_que_ayuda.size.x = _que_ayuda.custom_minimum_size.x      # ya, y que cuente sus renglones: recién puesto no tiene ancho, pide uno por letra,
		_que_ayuda.get_line_count()                               # y en el primer cuadro el recuadro era una franja de arriba a abajo
		_ayuda.reset_size()
		_ayuda.position = Vector2(maxf((_raiz.size.x - _ayuda.size.x) / 2.0, desde), _raiz.size.y - _ayuda.size.y - TemaInterfaz.MARGEN)
	marcas.en_el_suelo(suelo, delta)
	suelo.terminar()
	marcas.queue_redraw()
	enlaces.queue_redraw()
	BotonInterfaz.mirar(get_tree())
	panel.mirar(delta)
	barra.mirar(delta)
	avisos.mirar(delta)
	leccion.mirar()
	reportes.mirar(delta)
	rendimiento.mirar(delta)
	var copiar := Rect2()
	for v in _vidrios:
		var suyo := v.seguir()
		copiar = suyo if not copiar.has_area() else copiar.merge(suyo) if suyo.has_area() else copiar
	_copia.visible = copiar.has_area()
	_copia.rect = copiar
	suelo.tapar(_vidrios[1], _raiz.size)


## Lo que tapa el fondo de los informes y de las noticias: con 1, no se ve nada detrás.
func hojas(cuanto: float) -> void:
	reportes.self_modulate.a = cuanto
	avisos.opacidad(cuanto)
	for v in _vidrios:
		v.opaco = cuanto >= 1.0


## Se terminó: la lámina, y abajo cómo, las estadísticas y el puntaje, donde se elige qué hacer. Quien sólo miraba vuelve al menú.
func termino() -> void:
	var r: int = sim.estado().resultado
	p.sonido.tema(9 if r == Simulacion.GANO else 10)
	menu.puesto = MenuSalon.anotar(sim)
	menu.abrir("final" if r == Simulacion.SE_RETIRO or (_con_jugador and r in [Simulacion.GANO, Simulacion.PERDIO, Simulacion.GANO_OTRO]) else "principal")
	lamina.mostrar(sim.dibujo("L", 0))


## Quedarse después del final. El que perdió queda mirando.
func seguir() -> void:
	_con_jugador = sim.estado().resultado == Simulacion.GANO
	if p.seguir():
		menu.cerrar()
	else:
		menu.abrir()


# ---------- para las demás partes

## Da una orden sobre lo elegido. Devuelve por qué no se pudo, o 0.
func dar(orden: int, datos: PackedInt32Array) -> int:
	var motivo := sim.ordenar(orden, eleccion.recnos() if eleccion.clase == "u" else PackedInt32Array(), datos)
	if motivo:
		avisar_motivo(motivo)
	else:
		if orden == Simulacion.ORDEN_SOBORNAR:
			panel.soborno_en = datos[0]
		anotar_orden(orden in MUEVEN)
		p.sonido.orden(orden, datos)
	panel.ensuciar()
	return motivo


func anotar_orden(mueve := true) -> void:
	_ordenes += 1
	if mueve and eleccion.clase == "u":
		marcas.mandaron(eleccion.ids)
	if _ayuda.visible:
		_ya_vio_la_ayuda()
	p.orden_dada()


## Antes de algo que no tiene vuelta. Mientras pregunta, la partida espera.
func preguntar(texto: String, si: Callable) -> void:
	menu.preguntar(texto, func() -> void:
		menu.cerrar()
		si.call(), menu.cerrar)


func avisar(que: String, queda := false) -> void:
	avisos.decir(que, queda)


func callar() -> void:
	avisos.callar()


var _de_la_red := ""


## Lo que dice Simulacion.red_aviso(), en cada cuadro de una partida en red: a quién se espera, o que las partidas ya no son iguales. Queda mientras dure
func de_la_red(que: String) -> void:
	if que == _de_la_red:
		return
	if que == "":
		avisos.callar()
	else:
		var f := que.get_slice("\n", 0).split("\t")
		avisos.decir(sim.texto("red_distinta") if f[0] == "distinta" else f[1], true)
	_de_la_red = que


func avisar_motivo(motivo: int) -> void:
	avisos.decir(sim.nombre("v", motivo))


func ayuda_de_orden(orden: int) -> String:
	return sim.nombre("b", orden).get_slice("\n", 1)


func raton_sobre_la_interfaz() -> bool:
	return get_viewport().gui_get_hovered_control() != null


func pixeles_por_casillero() -> float:
	return get_viewport().get_visible_rect().size.x / camara.ancho


func ir_al_casillero(c: Vector2) -> void:
	camara.mirar(c.x - Mapa3D.MITAD, c.y - Mapa3D.MITAD, camara.ancho, 0.0, camara.giro)


func ir_a(id: int) -> void:
	if indice.esta(id):
		var h := indice.huella(id)
		ir_al_casillero(Vector2(h.position) + Vector2(h.size) / 2.0)


## Cuánto ocupa un tipo de edificio; 0, un pueblo.
func planta_de(tipo: int) -> Vector2i:
	if _plantas.is_empty():
		var l := sim.plantas()
		for k in range(0, l.size(), Simulacion.PLANTA_CAMPOS):
			_plantas[l[k + Simulacion.PLANTA_TIPO]] = Vector2i(l[k + Simulacion.PLANTA_ANCHO], l[k + Simulacion.PLANTA_ALTO])
	return _plantas.get(tipo, Vector2i.ONE)


## El nombre para mostrar, con el título. Se guarda: se pide en cada cuadro.
func nombre_de(id: int) -> String:
	var que := indice.clase(id)
	if que == "s":
		var f := indice.fila(id)
		return sim.rotulo(Simulacion.ROTULO_CARGA, indice.sitios[f + Simulacion.SITIO_OBJETO]) if indice.sitios[f + Simulacion.SITIO_TIPO] == 1 \
				else sim.texto("pergamino" if indice.sitios[f + Simulacion.SITIO_TIPO] == 2 else "tesoro")
	var clave := [id, indice.unidades[indice.fila(id) + Simulacion.UNIDAD_RANGO] if que == "u" else 0]
	if not _nombres.has(clave):
		_nombres[clave] = sim.nombre(que, indice.recno(id))
	return _nombres[clave]


func nombre_de_reino(cual: int) -> String:
	return sim.nombre("r", cual) if cual else sim.texto("independiente")


## «Lo que haya» y «nada», en lo que carga una caravana: su inicial, como en el 2D, escrita con la letra de la interfaz.
func inicial(automatico: bool) -> String:
	return sim.texto("automatico" if automatico else "nada").left(1).to_upper()


## Un dibujo del 2D: retrato, arma, edificio o bien. El que ya se rehízo, el nuevo. El edificio, con el color del reino y como lo hace su etnia: ver obra.gd.
## En un retrato, «rango» es el cargo: Gente.cargo().
func dibujo(clase: String, cual: int, rango := 0) -> Texture2D:
	if clase == "g":
		return FigurasInterfaz.textura("bien_%d" % cual)
	if clase == "o" and FigurasInterfaz.DE_OFICIO.has(cual):
		return FigurasInterfaz.textura(FigurasInterfaz.DE_OFICIO[cual])
	if clase == "z":                           # un pueblo: la cara de su gente
		return panel.cara_de(cual)
	if clase == "x" and _unidad_de(cual):      # lo que se investiga es un arma o un barco: su retrato
		return panel.retrato(_unidad_de(cual))
	var es_edificio := clase == "f"
	var clave := [clase, cual, rango] if not es_edificio else [clase, cual, rango, indice.reino(indice.jugador, Simulacion.REINO_RAZA), indice.reino(indice.jugador, Simulacion.REINO_ESQUEMA)]
	if not _dibujos.has(clave):
		var nuevo := RetratosInterfaz.de(cual, rango) if clase == "t" else RetratosInterfaz.de_edificio(entidades.clave_de(cual, rango, clave[3]), clave[4]) if es_edificio else null
		if nuevo:
			_dibujos[clave] = nuevo
			return nuevo
		var img := sim.dibujo(clase, cual, rango if clase != "t" or rango < 3 else 0)      # en 1997 los oficios no tenían el suyo
		if img:
			img.fix_alpha_edges()
			img.generate_mipmaps()
		_dibujos[clave] = ImageTexture.create_from_image(img) if img else null
	return _dibujos[clave]


# De una tecnología, su UNIT_*. Se reconoce por el nombre, como PanelInterfaz.cara_de()
func _unidad_de(tecnologia: int) -> int:
	if not _de_tecnologia.has(tecnologia):
		var se_llama := sim.nombre("x", tecnologia)
		for tipo: int in Unidades.NOMBRES:
			if sim.nombre("t", tipo) == se_llama:
				_de_tecnologia[tecnologia] = tipo
	return _de_tecnologia.get(tecnologia, 0)


## Una mancha de color, para los reinos.
func mancha(color: Color) -> Texture2D:
	var clave := ["mancha", color]
	if not _dibujos.has(clave):
		var img := Image.create(8, 8, false, Image.FORMAT_RGBA8)
		img.fill(color)
		_dibujos[clave] = ImageTexture.create_from_image(img)
	return _dibujos[clave]
