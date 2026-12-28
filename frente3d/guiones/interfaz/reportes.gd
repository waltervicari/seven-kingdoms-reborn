# Los ocho reportes del 2D, F1 a F8, con sus mismos números, y la diplomacia: proponer un tratado, ver las cartas y decidir a quién se
# puede atacar. La partida sigue mientras se miran. Un clic en una fila lleva a esa cosa; en un reino, muestra lo suyo.
# Los textos y los números llegan hechos del puente (SimApi::reporte); acá sólo se acomodan. GPL-3.0-or-later. Parte de 7k-moderno.
class_name ReportesInterfaz
extends PanelContainer

const REINOS := Simulacion.REPORTE_REINOS
const NOMBRES := ["", "reinos", "pueblos", "economia", "comercio", "militar", "tecnologia", "espias", "clasificacion"]      # por REPORTE_*
const ICONOS := ["", "rey", "pueblos", "tesoro", "comercio", "atacar", "tecnologia", "espia", "clasificacion"]
const ORILLA := 14.0           # del borde a lo escrito, arriba y abajo
const AL_COSTADO := 21.5       # y a los lados: a la derecha entra la barra, a dos puntos del filete
const AIRE := 3
const ANCHO := 1108.0
const ANGOSTO := 760.0
const RENDIRSE := 20           # TALK_SURRENDER: se pregunta como un tema más, pero es otra orden
const CADA := 0.4              # segundos entre una lectura y otra

var i: Interfaz3D
var cual := 0                  # REPORTE_*, o 0 si está cerrado
var reino := 0                 # el elegido
var espia := 0                 # si es un informe robado, quién lo robó; y a qué reino
var robado := 0
var parte := "datos"           # de un reino: "datos", "hablar" o "cartas"

var _barcos := false           # comercio: qué viaja
var _lugares := 0              # y qué lugares: mercados, fábricas, minas o todos
var _tema := 0                 # lo que se está proponiendo, y su primer dato
var _dato := 0
var _enviado := false
var _desde := 0.0
var _arriba: PiezasInterfaz
var _cuerpo: PiezasInterfaz
var _corre := TemaInterfaz.corredizo()
var _partida := RegEx.create_from_string("(\\p{L})- (?=\\p{Ll})")
var _guion := RegEx.create_from_string("(\\p{L}-) (?=\\p{L})")


func _init() -> void:
	visible = false
	mouse_filter = MOUSE_FILTER_STOP
	var hoja := CajaPiedra.de("losa", Color(1.06, 1.02, 0.93), [], ORILLA)      # la hoja la dibuja él mismo: PreferenciasInterfaz la aclara, y no a lo escrito
	hoja.marco = true
	hoja.content_margin_left = AL_COSTADO
	hoja.content_margin_right = AL_COSTADO - AIRE - TemaInterfaz.BARRA
	add_theme_stylebox_override("panel", hoja)
	TemaInterfaz.de_piedra(self)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	add_child(v)
	var h := HBoxContainer.new()
	v.add_child(TemaInterfaz.con_aire(h, AIRE + TemaInterfaz.BARRA))
	_arriba = PiezasInterfaz.new(h)
	v.add_child(_corre)
	var c := VBoxContainer.new()
	c.size_flags_horizontal = SIZE_EXPAND_FILL
	c.add_theme_constant_override("separation", 10)
	_corre.add_child(TemaInterfaz.con_aire(c, AIRE))
	_cuerpo = PiezasInterfaz.new(c)


## Abre ése; si ya estaba abierto, lo cierra. Al que perdió o mira, como en el 2D, sólo le queda la clasificación.
func abrir(nuevo: int) -> void:
	if (nuevo == cual and not espia) or not se_puede(nuevo):
		cerrar()
		return
	_dejar_de_espiar()
	_mostrar(nuevo)


## Uno de otro reino, con un espía metido ahí. Al dejar de mirarlo, de la manera que sea, la simulación sortea si lo delató.
func robar(quien: int, nuevo: int, a_quien: int) -> void:
	_dejar_de_espiar()
	if not i.sim.mirar_secretos(quien, nuevo):
		i.avisar_motivo(Simulacion.MOTIVO_NO_ESTA)      # murió, o ya no está adentro
		return
	espia = quien
	robado = a_quien
	reino = a_quien
	parte = "datos"
	_mostrar(nuevo)


func _dejar_de_espiar() -> void:
	if espia:
		espia = 0
		reino = 0
		i.sim.mirar_secretos(0, 0)
		i.p.orden_dada()           # si lo delató, que en pausa también entre


func _mostrar(nuevo: int) -> void:
	cual = nuevo
	if i.avisos.registro:
		i.avisos.abrir_registro()      # lo cierra
	_soltar()
	visible = true
	_corre.scroll_vertical = 0
	i.obra.dejar()
	armar()


func se_puede(que: int) -> bool:
	return i.hay_partida() and (i.indice.jugador > 0 or que == Simulacion.REPORTE_CLASIFICACION)


func cerrar() -> void:
	_dejar_de_espiar()
	cual = 0
	visible = false
	i.barra.rotular()


func de_nuevo() -> void:
	reino = 0
	parte = "datos"
	if visible:
		cerrar()


func mirar(delta: float) -> void:
	_desde += delta
	if visible and _desde >= CADA:
		if se_puede(cual) and (espia == 0 or i.sim.mirando() == espia):      # si murió o se fue, no hay más que mirar
			armar()
		else:
			cerrar()
	if visible:                    # crece con lo que tiene, hasta donde entra
		var v := get_viewport_rect().size
		var lado := v.x - TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN - 2.0      # hasta el panel, que comparte su marco
		var alto := v.y - TemaInterfaz.BARRA_ALTO - 2 * TemaInterfaz.MARGEN
		var al_lado := lado - i.avisos.ancho_de_propuestas()       # sin tapar la que espera respuesta, si se puede
		custom_minimum_size.x = minf(ANCHO, al_lado if al_lado >= ANGOSTO else lado)
		_corre.custom_minimum_size.y = minf(TemaInterfaz.alto_de(_corre), alto - 56.0 - 2.0 * ORILLA)
		size = Vector2.ZERO
		position = Vector2(v.x - TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN - custom_minimum_size.x, TemaInterfaz.BARRA_ALTO + TemaInterfaz.MARGEN)


func armar() -> void:
	if not visible:
		return
	_desde = 0.0
	_arriba.escala = i.escala
	_arriba.empezar()
	for k in range(1, NOMBRES.size()):
		if se_puede(k):
			_arriba.boton("de%d" % k, {"texto": i.sim.texto(NOMBRES[k]), "clave": "solapa%d" % k, "prendido": k == cual and not espia, "alto": 34, "letra": TemaInterfaz.CHICA + 1, "ayuda": "F%d" % k,
					"tocar": func() -> void:
						if k == cual and not espia:
							armar()            # que quede prendida
						else:
							abrir(k)})
	var x := _arriba.boton("cerrar", {"dibujo": IconosInterfaz.de("cerrar", 18, i.escala), "lado": Vector2(18, 18), "clave": "cerrar_reporte", "alto": 34, "tocar": cerrar})
	x.size_flags_horizontal = SIZE_FILL
	x.custom_minimum_size.x = 36
	_arriba.terminar()

	_cuerpo.escala = i.escala
	_cuerpo.empezar()
	if espia:
		var e := _cuerpo.pieza("robado", func() -> Control: return EncabezadoInterfaz.new()) as EncabezadoInterfaz
		e.poner("%s: %s" % [i.nombre_de_reino(robado), i.sim.texto(NOMBRES[cual])], i.sim.texto("espionaje_menu"), i.indice.color(robado), null)
	match cual:
		REINOS: _reinos()
		Simulacion.REPORTE_COMERCIO: _comercio()
		Simulacion.REPORTE_ECONOMIA: _de_a_dos(0, 1, _leer(cual))
		Simulacion.REPORTE_CLASIFICACION:
			var t := _leer(cual, 0, _reino_o(i.indice.jugador))
			_tabla(_cuerpo, "t0", t[0], "r%d" % reino, func(clave: String) -> bool: return clave != "-", _elegir_reino)
			_de_a_dos(1, 2, t)
		_:
			var t := _leer(cual)
			for k in t.size():
				_tabla(_cuerpo, "t%d" % k, t[k])
	_cuerpo.terminar()


# ---------- las tablas

# El texto del puente, partido: [títulos, filas] por tabla
func _leer(que: int, modo := 0, elegido := 0) -> Array:
	var r := []
	for l in i.sim.reporte(que, modo, elegido).split("\n", false):
		var c := l.split("\t")
		if c[0] == "#" or r.is_empty():
			var titulos := c.slice(1) if c[0] == "#" else PackedStringArray(["<"])
			for k in titulos.size():       # "Handels- vertrag": el 2D lo parte en dos renglones, y acá entra en uno
				titulos[k] = _guion.sub(_partida.sub(titulos[k], "$1", true), "$1", true)
			r.append([titulos, [] as Array[PackedStringArray]])
		if c[0] != "#":
			if c[0] != "+":
				c.insert(1, "-")
			(r[-1][1] as Array[PackedStringArray]).append(c)
	return r


func _tabla(p: PiezasInterfaz, nombre: String, datos: Array, elegida := "", se_toca := _se_ve, al_tocar := _ir) -> void:
	var t := p.pieza(nombre, func() -> Control: return TablaInterfaz.new(i)) as TablaInterfaz
	t.se_toca = se_toca
	t.al_tocar = al_tocar
	t.poner(datos[0], datos[1], elegida)


# Dos al lado, y las que sigan, abajo
func _de_a_dos(a: int, b: int, t: Array) -> void:
	if b < t.size():
		var g := _cuerpo.grupo("al_lado", 2, 14)
		_tabla(g, "a", t[a])
		_tabla(g, "b", t[b])
		g.terminar()
	elif a < t.size():
		_tabla(_cuerpo, "a", t[a])
	for k in range(b + 1, t.size()):
		_tabla(_cuerpo, "t%d" % k, t[k])


func _id(clave: String) -> int:
	return i.indice.id_de(clave[0], int(clave.substr(1))) if clave.length() > 1 else 0


func _se_ve(clave: String) -> bool:
	return i.indice.esta(_id(clave)) if _id(clave) else false


func _ir(clave: String) -> void:
	var id := _id(clave)
	cerrar()
	i.eleccion.elegir(clave[0], [id] as Array[int])
	i.ir_a(id)


## Para el cartel de los dibujos.
func que_es(letra: String, n: int) -> String:
	match letra:
		"c": return i.nombre_de_reino(n)
		"g": return i.sim.rotulo(Simulacion.ROTULO_BIEN, n)
		"z": return i.sim.nombre("z", n)
		"t": return GenteInterfaz.del_retrato(i, n / 10, n % 10)
		"o": return i.sim.texto("rey" if n == Simulacion.OFICIO_REY else "general") if n >= Simulacion.OFICIO_GENERAL else i.sim.nombre("h", n)
		"a": return i.sim.texto("automatico" if n else "nada")
	return ""


# ---------- comercio

func _comercio() -> void:
	# si hay una caravana, un barco o un puerto elegido, los lugares que le quedan a mano
	var elegido := 0
	if i.eleccion.ids.size() == 1 and i.indice.esta(i.eleccion.ids[0]) and i.indice.es_propio(i.eleccion.ids[0]):
		elegido = i.indice.recno(i.eleccion.ids[0]) * (1 if i.eleccion.clase == "u" else -1 if i.eleccion.clase == "e" else 0)
	var t := _leer(cual, _lugares + (10 if _barcos else 0), elegido)
	_tabla(_cuerpo, "viajan", t[0])
	var g := _cuerpo.grupo("filtros", 7, 4)
	for k in 4:
		_opcion(g, "lugares%d" % k, ["mercado", "fabrica", "mina", "cualquiera"][k], _lugares == k, func() -> void: _lugares = k)
	var hueco := g.pieza("hueco", func() -> Control: return Control.new())
	hueco.custom_minimum_size.x = 30
	for k in 2:
		_opcion(g, "viajan%d" % k, ["caravana", "barco"][k], _barcos == (k == 1), func() -> void: _barcos = k == 1)
	g.terminar()
	_tabla(_cuerpo, "lugares", t[1])


func _opcion(p: PiezasInterfaz, clave: String, texto: String, prendido: bool, tocar: Callable) -> void:
	p.boton(clave, {"texto": i.sim.texto(texto), "clave": clave, "prendido": prendido, "alto": 32, "letra": TemaInterfaz.CHICA + 1, "tocar": func() -> void:
		tocar.call()
		armar()})


# ---------- los reinos

func _reino_o(otro: int) -> int:
	if not i.indice.hay_reino(reino):
		reino = otro
	return reino


func _elegir_reino(clave: String) -> void:
	reino = int(clave.substr(1))
	_soltar()
	armar()


func _soltar() -> void:
	_tema = 0
	_dato = 0
	_enviado = false


func _reinos() -> void:
	var dueno := robado if espia else i.indice.jugador
	_reino_o(dueno)
	var t := _leer(cual, 0, reino)
	_tabla(_cuerpo, "t0", t[0], "r%d" % reino, func(clave: String) -> bool: return clave != "-", _elegir_reino)
	var g := _cuerpo.grupo("partes", 3, 4)
	for que in ["datos", "hablar", "cartas"] if not espia else ["datos", "cartas"]:
		_opcion(g, "parte_" + que, "de_" + que, parte == que, func() -> void:
			parte = que
			_soltar()
			if parte != "datos" and reino == dueno:        # con uno mismo no hay de qué hablar
				var otros: Array = Array(t[0][1]).map(func(f: PackedStringArray) -> int: return int(f[1].substr(1))).filter(func(r: int) -> bool: return r != reino)
				if otros:
					reino = otros[0])
	g.terminar()
	var propio := reino == dueno
	if parte == "cartas":
		_tabla(_cuerpo, "cartas", _leer(Simulacion.REPORTE_CARTAS, 0, reino)[0])
	elif parte == "hablar" and not propio:
		_hablar()
	elif parte == "datos":
		if not propio and not espia:
			_atacar(t[1][1])
		for k in range(1, t.size()):
			_tabla(_cuerpo, "t%d" % k, t[k])


# "Permitir atacar al reino de X" con sus dos botones, en lugar de la fila que lo dice
func _atacar(filas: Array[PackedStringArray]) -> void:
	var accion := PackedInt32Array()
	var a := i.sim.acciones("r", PackedInt32Array([reino]))
	for k in range(0, a.size(), Simulacion.ACCION_CAMPOS):
		if a[k + Simulacion.ACCION_ORDEN] == Simulacion.ORDEN_ATACABLE:
			accion = a.slice(k, k + Simulacion.ACCION_CAMPOS)
	if accion.is_empty() or filas.size() < 5:
		return
	var h := _cuerpo.grupo("atacar", 3, 8)
	h.texto("dice", filas[4][2]).size_flags_horizontal = SIZE_EXPAND_FILL
	filas.remove_at(4)
	for si in [1, 0]:
		var b := h.boton("atacar%d" % si, {"texto": i.sim.texto("si" if si else "no"), "clave": "atacar%d" % si, "prendido": accion[Simulacion.ACCION_VALOR] == si, "alto": 32, "tocar": func() -> void:
			i.dar(Simulacion.ORDEN_ATACABLE, PackedInt32Array([reino, si]))
			_desde = CADA - 0.1})      # la orden entra en el próximo paso
		b.size_flags_horizontal = SIZE_FILL
		b.custom_minimum_size.x = 90
	h.terminar()


# ---------- diplomacia: las mismas preguntas y respuestas que en el 2D

func _hablar() -> void:
	if _enviado:
		_cuerpo.texto("pregunta", i.sim.texto("mensaje_enviado"), TemaInterfaz.GRANDE - 2, TemaInterfaz.VERDE)
		_respuestas([[0, i.sim.texto("seguir_hablando")]])
		return
	var d := i.sim.dialogo(reino, _tema, _dato)
	if d.is_empty():
		if _tema:                  # mientras se elegía dejó de tener sentido
			_soltar()
			_hablar()
		else:
			_cuerpo.texto("pregunta", i.sim.nombre("v", Simulacion.MOTIVO_MUCHOS_MENSAJES), TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)
		return
	if d.pregunta:
		_cuerpo.texto("pregunta", d.pregunta, TemaInterfaz.GRANDE - 2, TemaInterfaz.ORO)
	var opciones := []
	for o: Dictionary in d.opciones:
		opciones.append([o.dato, o.texto.trim_suffix(".") if _es_un_monto(o.texto) else o.texto])      # en el 2D cada opción es una frase, y un monto quedaba «500.»
	if _tema:
		opciones.append([0, i.sim.texto("cancelar")])
	elif i.sim.puedo(Simulacion.ORDEN_RENDIRSE, PackedInt32Array(), PackedInt32Array([reino])) == 0:
		opciones.append([RENDIRSE, i.sim.texto("rendirse")])
	_respuestas(opciones)


static func _es_un_monto(que: String) -> bool:
	return que.trim_suffix(".").lstrip("$ ").replace(".", "").replace(",", "").replace(" ", "").is_valid_int()


# En lugares fijos: mientras se elige, el otro puede contestar, y lo que se le puede decir cambia
func _respuestas(opciones: Array) -> void:
	var g := _cuerpo.fijos("respuestas%d_%d_%d_%d" % [reino, _tema, _dato, int(_enviado)])
	for o: Array in opciones:
		g.boton("dice%d" % o[0], {"texto": o[1], "clave": "decir%d" % o[0], "cuida": true, "sobre": [reino, _tema, _dato, _enviado], "tocar": _decir.bind(o[0]), "de_lista": true})
	g.terminar()


func _decir(dato: int) -> void:
	if dato == 0:
		_soltar()
	elif _tema == RENDIRSE:
		cerrar()
		i.dar(Simulacion.ORDEN_RENDIRSE, PackedInt32Array([reino]))
		return
	else:
		var datos := PackedInt32Array([reino, _tema if _tema else dato, (_dato if _dato else dato) if _tema else 0, dato if _dato else 0])
		if i.sim.dialogo(reino, datos[1], datos[2]).is_empty() or datos[3]:        # ya no falta nada: va
			_enviado = i.dar(Simulacion.ORDEN_PROPONER, datos) == 0
			_tema = 0
			_dato = 0
		else:
			_tema = datos[1]
			_dato = datos[2]
	armar()
