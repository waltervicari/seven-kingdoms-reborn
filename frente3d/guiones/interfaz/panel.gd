# El panel de lo elegido, a la derecha y abajo del minimapa, como en el 2D. Acá está lo común: cuándo se rehace, el encabezado, los
# renglones de datos y los botones de las órdenes. Qué lleva cada uno: panel_unidad.gd, panel_pueblo.gd y panel_edificio.gd.
#
# Los botones son los que da acciones(): la simulación dice cuáles hay, cuánto cuestan y por qué uno está apagado.
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name PanelInterfaz
extends PanelContainer

const CADA := 0.15             # segundos entre dos puestas al día, si algo cambió
const ARRIBA := 12.0           # del borde a lo que se corre
const ABAJO := 11.0
const TIPOS := 60              # de unidad: hay menos
const FLECHA := " → "
# FALTA_GENTE dice «No hay suficiente gente», y en cada botón es otra cosa
const SIN_GENTE := {Simulacion.ORDEN_SACAR_TRABAJADORES: "nadie_adentro", Simulacion.ORDEN_PATRULLAR: "nadie_adentro", Simulacion.ORDEN_DESEMBARCAR: "nadie_adentro",
		Simulacion.ORDEN_CONTRATAR_CARAVANA: "mas_aldeanos", Simulacion.ORDEN_RECLUTAR: "sin_desocupados", Simulacion.ORDEN_ENTRENAR: "sin_desocupados"}
const PREGUNTAN := {Simulacion.ORDEN_VENDER: "pregunta_vender", Simulacion.ORDEN_DEMOLER: "pregunta_demoler", Simulacion.ORDEN_DESBANDAR: "pregunta_licenciar"}      # no tienen vuelta
# Lo que no cuesta y tampoco tiene vuelta. Con lo que cuesta, lo que no acepta un clic que era para otro: ver BotonInterfaz
const SIN_VUELTA := [Simulacion.ORDEN_VENDER, Simulacion.ORDEN_DEMOLER, Simulacion.ORDEN_DESBANDAR, Simulacion.ORDEN_ASCENDER, Simulacion.ORDEN_DEGRADAR, Simulacion.ORDEN_CORONAR,
		Simulacion.ORDEN_DEJAR_DE_ESPIAR, Simulacion.ORDEN_CANCELAR_OBRA, Simulacion.ORDEN_SACAR_JEFE, Simulacion.ORDEN_TIRAR_MERCADERIA, Simulacion.ORDEN_CANCELAR_FABRICACION, Simulacion.ORDEN_INVOCAR_DIOS,
		Simulacion.ORDEN_CANCELAR_ENTRENAMIENTO, Simulacion.ORDEN_COBRAR_IMPUESTO, Simulacion.ORDEN_SUBVENCIONAR, Simulacion.ORDEN_PREMIAR, Simulacion.ORDEN_PREMIAR_EN_EDIFICIO, Simulacion.ORDEN_PREMIAR_ESPIA,
		Simulacion.ORDEN_ASESINAR, Simulacion.ORDEN_TOMAR_CON_ESPIA, Simulacion.ORDEN_TOMAR_EDIFICIO, Simulacion.ORDEN_FABRICAR, Simulacion.ORDEN_ENTRENAR, Simulacion.ORDEN_CONTRATAR, Simulacion.ORDEN_CONTRATAR_CARAVANA]
# Las listas que se abren en el panel, y la orden que dan. Si deja de estar entre las acciones, porque cayó el fuerte o ya no queda qué investigar, se cierran
const LISTAS := {"construir": Simulacion.ORDEN_CONSTRUIR, "entrenar": Simulacion.ORDEN_ENTRENAR, "fabricar": Simulacion.ORDEN_FABRICAR, "investigar": Simulacion.ORDEN_INVESTIGAR,
		"producir": Simulacion.ORDEN_PRODUCIR, "impuesto": Simulacion.ORDEN_IMPUESTO_AUTOMATICO, "subvencion": Simulacion.ORDEN_SUBVENCION_AUTOMATICA, "mudar": Simulacion.ORDEN_MIGRAR}

var i: Interfaz3D
var submenu := ""              # "", "espias", o una de LISTAS
var raza := 0                  # la elegida en la lista de un pueblo
var trabajador := 0            # el elegido en un edificio: su "cual"
var estadistica := ""          # la que se muestra al lado de cada cara en un edificio: ver PanelEdificio. Vacía, el número de siempre
var vive_en := 0               # el pueblo del trabajador elegido
var contratable := PackedInt32Array()      # el elegido en una posada, como vino en contratables()
var contratado := PackedInt32Array()       # al que se pidió contratar, hasta que la orden entre
var espia := 0                 # de los propios que hay adentro, el elegido: los botones de abajo son de él
var soborno_en := 0            # el edificio donde se ofreció uno, hasta que se sepa cómo salió
var resultado := []            # cómo salió un soborno o un asesinato: [cuál de los textos, si es algo bueno] por renglón
var cargaba := {}              # "unidad_parada_edificio" -> qué cargaba ahí: ver PanelUnidad._que_carga
var acciones := {}             # ORDEN_* -> filas de ACCION_*
var marcada := -1              # con el teclado, el renglón de la lista que aprieta Intro, y al que le suman el = y el -; -1, ninguno

var _piezas: PiezasInterfaz
var _corre := TemaInterfaz.corredizo()
var _sucio := true
var _recien := false           # se armó y no se midió
var _espera := false
var _desde := 0.0
var _retratos := {}
var _guerreros := {}           # etnia -> su tipo de unidad
var _bajado := 0               # hasta dónde lo bajó quien juega, aunque por un rato sea más corto y no llegue
var _quedo := 0                # y dónde quedó: si aparece en otro lado, lo corrió él
var _que_es := []              # de lo elegido, la última vez que se armó, lo que dice qué botones lleva: su reino, y de una unidad, su rango, su oficio y si es espía


func _init() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	TemaInterfaz.de_piedra(self)
	# Lo de adentro, igual de lejos de los dos filetes; y la barra, cuando hace falta, afuera del filete, tallada en el granito: no le saca lugar a nada ni corre nada
	var pared := TemaInterfaz.pared(0.0)
	pared.costado = TemaInterfaz.COSTADO
	var ancho := TemaInterfaz.COLUMNA + 2.0 * TemaInterfaz.MARGEN
	var barra := ancho - TemaInterfaz.COSTADO - ArteInterfaz.GRANITO + 2.0      # dónde empieza
	var al_lado := (ancho - TemaInterfaz.CONTENIDO) / 2.0
	pared.content_margin_left = al_lado - LosasInterfaz.SALE.x      # adentro de lo que se corre, para que no corte la orilla de las losas
	pared.content_margin_right = ancho - barra - TemaInterfaz.BARRA
	pared.content_margin_top = ARRIBA
	pared.content_margin_bottom = ABAJO
	add_theme_stylebox_override("panel", pared)
	add_child(_corre)
	var v := LosasInterfaz.new()
	var aire := TemaInterfaz.con_aire(v, int(barra - ancho + al_lado))
	aire.add_theme_constant_override("margin_left", int(LosasInterfaz.SALE.x))
	aire.add_theme_constant_override("margin_top", 3)
	aire.add_theme_constant_override("margin_bottom", 5)
	_corre.add_child(aire)
	_piezas = PiezasInterfaz.new(v)


func ensuciar() -> void:
	_sucio = true


## Se eligió otra cosa.
func de_nuevo() -> void:
	estadistica = ""
	raza = 0
	resultado = []
	_desde_cero()
	armar()


func _desde_cero() -> void:
	submenu = ""
	trabajador = 0
	contratable = PackedInt32Array()
	espia = 0
	marcada = -1
	_subir()
	_piezas.soltar_fijos()


func abrir(cual: String) -> void:
	submenu = "" if submenu == cual else cual
	marcada = -1
	_subir()
	ensuciar()


## Que ese botón quede a la vista, si la lista es larga.
func traer(b: Control) -> void:
	_corre.ensure_control_visible(b)


func _subir() -> void:
	_corre.scroll_vertical = 0
	_bajado = 0
	_quedo = 0


# Un barco que entra a un puerto tiene por un rato un panel más corto, y Godot lo sube; cuando vuelve a ser largo, vuelve a donde estaba
func _seguir_donde_estaba() -> void:
	var barra := _corre.get_v_scroll_bar()
	var tope := int(maxf(barra.max_value - barra.page, 0.0))
	if _corre.scroll_vertical != _quedo and not (_corre.scroll_vertical == tope and tope < _quedo):
		_bajado = _corre.scroll_vertical
	elif _corre.scroll_vertical != _bajado:
		_corre.scroll_vertical = _bajado
	_quedo = _corre.scroll_vertical


func olvidar_retratos() -> void:
	_retratos.clear()


func mirar(delta: float) -> void:
	_desde += delta
	if _sucio and _desde >= CADA:
		armar()
	_seguir_donde_estaba()
	_piezas.seguir_reservas(not get_global_rect().has_point(get_global_mouse_position()))
	# tan alto como lo que tiene, hasta donde llega la pantalla
	var pide := TemaInterfaz.alto_de(_corre)
	var entra := get_viewport_rect().size.y - position.y - ARRIBA - ABAJO
	# lo recién armado todavía no tiene ancho, y un texto sin ancho pide un renglón por letra: antes de crecer, espera un cuadro, uno solo
	_espera = _recien and not _espera and pide > _corre.custom_minimum_size.y
	_recien = false
	if _espera:
		return
	_corre.custom_minimum_size.y = minf(pide, entra)
	size.y = 0.0
	modulate.a = 1.0


func armar() -> void:
	_sucio = false
	_recien = true
	_desde = 0.0
	var e := i.eleccion
	var estaba := visible
	visible = not e.adentro.is_empty() or (e.clase != "" and i.indice.esta(e.ids[0]))
	if visible and not estaba:     # todavía no tiene su alto: se veía un cuadro como una tira de pocos píxeles
		modulate.a = 0.0
	acciones.clear()
	vive_en = 0
	if not visible:
		_piezas.vaciar()
		i.enlaces.leer(PackedInt32Array())
		return
	_piezas.escala = i.escala
	if e.adentro:
		_piezas.empezar()
		PanelUnidad.de_paso(self, _piezas, e.adentro.fila)
		_piezas.terminar()
		return
	var id := e.ids[0]
	var que_es := [i.indice.jugador if i.indice.es_propio(id) else i.indice.reino_de(id)]      # un espía propio disfrazado sigue siendo propio
	if e.clase == "u":
		for campo in [Simulacion.UNIDAD_RANGO, Simulacion.UNIDAD_OFICIO, Simulacion.UNIDAD_ESPIA]:
			que_es.append(i.indice.unidades[i.indice.fila(id) + campo])
	if que_es != _que_es:          # se rindió, lo tomaron o lo ascendieron: los botones son otros, y van en su orden
		_desde_cero()
	_que_es = que_es
	if e.clase != "s":
		var a := i.sim.acciones(e.clase, e.recnos())
		for k in range(0, a.size(), Simulacion.ACCION_CAMPOS):
			acciones.get_or_add(a[k], []).append(a.slice(k, k + Simulacion.ACCION_CAMPOS))
	if LISTAS.has(submenu) and not acciones.has(LISTAS[submenu]):
		submenu = ""
		marcada = -1
		_subir()
	_piezas.empezar()
	match e.clase:
		"u": PanelUnidad.armar(self, _piezas)
		"e": PanelEdificio.armar(self, _piezas)
		"p": PanelPueblo.armar(self, _piezas)
		"s": _armar_sitio()
	_piezas.terminar()
	i.enlaces.leer(i.sim.enlaces(e.clase, i.indice.recno(id)) if e.clase in ["e", "p"] and i.indice.es_propio(id) else PackedInt32Array())      # ya se sabe la raza elegida


func _armar_sitio() -> void:
	var f := i.indice.fila(i.eleccion.ids[0])
	var s := i.indice.sitios
	encabezar(_piezas, i.nombre_de(i.eleccion.ids[0]), "", 0, i.dibujo("g", s[f + Simulacion.SITIO_OBJETO]) if s[f + Simulacion.SITIO_TIPO] == 1 else null)
	if s[f + Simulacion.SITIO_TIPO] == 1:
		_piezas.fila("reserva", i.sim.rotulo(Simulacion.ROTULO_RESERVA), TemaInterfaz.miles(s[f + Simulacion.SITIO_RESERVA]))


# ---------- piezas comunes

## Color del reino, nombre, y abajo qué es. Tocarlo lleva la cámara ahí, como en el 2D.
func encabezar(p: PiezasInterfaz, nombre: String, que: String, reino: int, retrato: Texture2D, vivo := "") -> void:
	var c := p.pieza("encabezado", func() -> Control: return EncabezadoInterfaz.new()) as EncabezadoInterfaz
	c.poner(nombre, que, i.indice.color(reino), retrato, vivo)
	c.tocar = func() -> void:
		if i.eleccion.ids:
			i.ir_a(i.eleccion.ids[0])


func vida(p: PiezasInterfaz, tiene: int, maxima: int) -> void:
	var parte := float(tiene) / maxf(maxima, 1.0)
	var c := p.tiene("encabezado") as EncabezadoInterfaz
	(c.al_lado if c and c.con_cara() else p).barra("vida", parte, "%d / %d" % [tiene, maxima], TemaInterfaz.de_vida(parte), 24)
	if c and c.con_cara():
		c.al_lado.terminar()


## Los renglones de datos(): números, dinero, metas, depósitos y avances.
func datos(p: PiezasInterfaz, clase: String, recno: int, salvo: Array = []) -> void:
	var d := i.sim.datos(clase, recno)
	for k in range(0, d.size(), Simulacion.DATO_CAMPOS):
		if d[k + Simulacion.DATO_CUAL] in salvo:
			continue
		dato(p, d.slice(k, k + Simulacion.DATO_CAMPOS), i.sim.nombre("w", recno) if clase == "u" and d[k + Simulacion.DATO_FORMA] == Simulacion.FORMA_META else "")


## Con "de_quien", una etnia, dice de quién es ese dato.
func dato(p: PiezasInterfaz, d: PackedInt32Array, ayuda := "", de_quien := 0) -> void:
	var cual := d[Simulacion.DATO_CUAL]
	var rotulo := GenteInterfaz.con_etnia(i, de_quien, i.sim.rotulo(cual, d[Simulacion.DATO_DE]))
	var valor := d[Simulacion.DATO_VALOR]
	var otro := d[Simulacion.DATO_OTRO]
	var nombre := "dato%d_%d" % [cual, d[Simulacion.DATO_DE]]
	match d[Simulacion.DATO_FORMA]:
		Simulacion.FORMA_TEXTO: p.texto(nombre, rotulo, TemaInterfaz.NORMAL, TemaInterfaz.ORO)
		Simulacion.FORMA_NUMERO: p.fila(nombre, rotulo, TemaInterfaz.miles(valor))
		Simulacion.FORMA_PLATA: p.fila(nombre, rotulo, TemaInterfaz.plata(valor))
		Simulacion.FORMA_META: p.fila(nombre, rotulo, con_meta(valor, otro), color_de_meta(valor, otro), ayuda)
		Simulacion.FORMA_LUGAR: p.fila(nombre, rotulo, "%d / %d" % [valor, otro])
		Simulacion.FORMA_NOMBRE: p.fila(nombre, rotulo, i.sim.rotulo(cual, 1 + valor))
		Simulacion.FORMA_AVANCE:
			p.texto(nombre + "t", rotulo, TemaInterfaz.NORMAL, TemaInterfaz.ORO)
			p.barra(nombre, valor / float(otro), "%d %%" % (valor * 100 / otro), TemaInterfaz.ORO)


static func con_meta(valor: int, meta: int) -> String:
	return str(valor) if valor == meta or meta < 0 else "%d%s%d" % [valor, FLECHA, meta]


static func color_de_meta(valor: int, meta: int) -> Color:
	return TemaInterfaz.LETRA if valor == meta or meta < 0 else TemaInterfaz.VERDE if meta > valor else TemaInterfaz.ROJO


## El botón de una fila de acciones(). "mas" cambia lo que haga falta: texto, extra, prendido, tocar...
func de_accion(p: PiezasInterfaz, f: PackedInt32Array, mas := {}) -> void:
	var orden := f[Simulacion.ACCION_ORDEN]
	var variante: int = mas.get("variante", 0)
	var dicho := i.sim.nombre("b", orden + variante).split("\n", true, 1)
	var costo := f[Simulacion.ACCION_COSTO]
	var ayuda := "\n".join(dicho)
	if costo > 0:
		ayuda += "\n\n" + i.sim.texto("costo").replace("%s", TemaInterfaz.plata(costo))
	var clave := "%s:%s" % [orden, ",".join(Array(f.slice(1, 6)).map(func(n: int) -> String: return str(n)))]
	var hacer := func() -> void: i.dar(orden, f.slice(1, 6))
	var d := {"texto": dicho[0], "ayuda": ayuda, "clave": clave, "cuida": costo > 0 or SIN_VUELTA.has(orden), "motivo": motivo_de(orden, f[Simulacion.ACCION_MOTIVO]),
			"tocar": (func() -> void: i.preguntar(i.sim.texto(PREGUNTAN[orden]), hacer)) if PREGUNTAN.has(orden) else hacer}
	d.figura = FigurasInterfaz.de(orden, variante)
	if costo:
		d.extra = TemaInterfaz.plata(costo) if costo > 0 else "+" + TemaInterfaz.plata(-costo)
		if costo < 0:
			d.color_extra = TemaInterfaz.VERDE
	d.merge(mas, true)
	p.boton(d.get("nombre", "orden%d" % orden if p.fijo else "orden" + clave), d)      # en su lugar fijo, aunque cambien los datos


## Un clic en una lista de lo que se entrena o se fabrica, o el derecho, que saca: con Mayúsculas, de a varios, como en el 2D. "cuantos": su lugar en los datos.
func de_a_varios(orden: int, datos: PackedInt32Array, cuantos: int, lote: int) -> void:
	var van := datos.duplicate()
	if Input.is_key_pressed(KEY_SHIFT):
		van[cuantos] = lote
	i.dar(orden, van)


func motivo_de(orden: int, motivo: int) -> String:
	if motivo == Simulacion.MOTIVO_FALTA_GENTE and SIN_GENTE.has(orden):
		return i.sim.texto(SIN_GENTE[orden])
	return i.sim.nombre("v", motivo) if motivo else ""


## Si está entre las acciones, su botón.
func si_hay(p: PiezasInterfaz, orden: int, mas := {}) -> bool:
	if not acciones.has(orden):
		return false
	de_accion(p, acciones[orden][0], mas)
	return true


## En una lista que se puede manejar con el teclado, lo que hay que sumarle al renglón número "cual".
func marca(cual: int) -> Dictionary:
	return {"prendido": cual == marcada} if marcada >= 0 else {}


func es_puerto() -> bool:
	return i.eleccion.clase == "e" and i.indice.edificios[i.indice.fila(i.eleccion.ids[0]) + Simulacion.EDIFICIO_TIPO] == PanelEdificio.PUERTO


## Un botón que no es de una orden sino de la interfaz: abre una lista, vuelve...
func suelto(p: PiezasInterfaz, nombre: String, texto: String, tocar: Callable, mas := {}) -> BotonInterfaz:
	return p.boton(nombre, {"texto": texto, "tocar": tocar, "clave": nombre}.merged(mas, true))


func volver(p: PiezasInterfaz) -> void:
	suelto(p, "volver", i.sim.texto("volver"), func() -> void: abrir(""), {"dibujo": IconosInterfaz.de("volver", 20, i.escala), "lado": Vector2(20, 20)})


## La cara de los de ese tipo y cargo (Gente.cargo): acá y en ningún otro lado. Puede ser una textura viva (ViewportTexture): quien la muestra no la copia ni la guarda, y la pide de nuevo
## cada vez que se arma. La marca "retrato" es la que le pone el marco de oro en un botón.
func retrato(tipo: int, cargo := 0) -> Texture2D:
	var t := i.dibujo("t", tipo, cargo)
	if t:
		t.set_meta(&"retrato", true)
	return t


## La de la gente de un pueblo: la de su aldeano. En el 2D era la del guerrero, porque cada etnia tenía una sola.
func cara_de(raza_de: int) -> Texture2D:
	if not _guerreros.has(raza_de):
		var se_llama := i.sim.nombre("z", raza_de)
		_guerreros[raza_de] = 0
		for tipo in range(1, TIPOS):
			if i.sim.nombre("t", tipo) == se_llama:
				_guerreros[raza_de] = tipo
				break
	return retrato(_guerreros[raza_de], Gente.cargo(0, 0)) if _guerreros[raza_de] else null


## Si hay espías propios adentro, el botón que abre su lista, como en el 2D.
func boton_de_espias(p: PiezasInterfaz, clase: String, recno: int) -> void:
	var cuantos := i.sim.espias(clase, recno).size() / Simulacion.AGENTE_CAMPOS
	if cuantos:
		suelto(p, "espias", i.sim.texto("menu_espias"), func() -> void: abrir("espias"), {"figura": "ojo", "extra": str(cuantos)})


## Los espías propios que hay adentro, por su nombre, y lo que se le puede mandar al elegido: una lista y un solo juego de botones, como
## en el 2D. Falso si no hay ninguno.
func espias(p: PiezasInterfaz, clase: String, recno: int) -> bool:
	var l := i.sim.espias(clase, recno)
	if l.is_empty():
		return false
	var elegido := 0
	for k in range(0, l.size(), Simulacion.AGENTE_CAMPOS):
		if l[k + Simulacion.AGENTE_RECNO] == espia:
			elegido = k
	espia = l[elegido + Simulacion.AGENTE_RECNO]
	p.linea("linea_espias")
	p.texto("espias", i.sim.texto("espia"), TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)
	for k in range(0, l.size(), Simulacion.AGENTE_CAMPOS):
		var cual := l[k + Simulacion.AGENTE_RECNO]
		suelto(p, "espia%d" % cual, "%s\n%s" % [i.sim.nombre("Q", cual), GenteInterfaz.con_etnia(i, l[k + Simulacion.AGENTE_RAZA], i.sim.nombre("q", cual))], func() -> void:
			espia = cual
			ensuciar(), {"prendido": cual == espia, "de_lista": true, "dibujo": FigurasInterfaz.textura("ojo"), "lado": FigurasInterfaz.MEDIDAS[0]})
	p.fila("espia_h", i.sim.texto("espionaje"), str(l[elegido + Simulacion.AGENTE_HABILIDAD]))
	p.fila("espia_l", i.sim.texto("lealtad"), str(l[elegido + Simulacion.AGENTE_LEALTAD]))
	var g := p.grupo("espia_b", 2)
	for orden in [Simulacion.ORDEN_CAMBIAR_MISION, Simulacion.ORDEN_PREMIAR_ESPIA, Simulacion.ORDEN_SACAR_ESPIA, Simulacion.ORDEN_ASESINAR, Simulacion.ORDEN_TOMAR_CON_ESPIA]:
		for f: PackedInt32Array in acciones.get(orden, []):
			if f[Simulacion.ACCION_DATO1] == espia:
				de_accion(g, f)
	g.terminar()
	return true
