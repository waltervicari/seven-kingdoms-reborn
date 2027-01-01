# El panel de un edificio: OFIRMIF y los OF_*IF del 2D. Los botones van arriba y en lugares fijos: la gente entra y sale sola, y más
# abajo no corre a ninguno. GPL-3.0-or-later. Parte de 7k-moderno.
class_name PanelEdificio
extends RefCounted

const SEDE := 1
const FUERTE := 5
const ALTO_DE_UNO := 40.0      # el botón de cada uno, con su cara
const PUERTO := 9
const NO_TIENE := "—"
const ANCHOS := [1.0, 0.6]     # de una estadística: el rótulo y el valor
const AVANCES := [Simulacion.ROTULO_INVESTIGA, Simulacion.ROTULO_FABRICA]


static func armar(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	var id := i.eleccion.ids[0]
	var recno := i.indice.recno(id)
	var e := i.indice.edificios
	var f := i.indice.fila(id)
	var reino := e[f + Simulacion.EDIFICIO_REINO]
	var tipo := e[f + Simulacion.EDIFICIO_TIPO]
	if n.submenu == "fabricar" and n.acciones.has(Simulacion.ORDEN_FABRICAR):
		return _fabricar(n, p, recno, tipo)
	if n.submenu == "investigar" and n.acciones.has(Simulacion.ORDEN_INVESTIGAR):
		return _investigar(n, p)
	if n.submenu == "producir" and n.acciones.has(Simulacion.ORDEN_PRODUCIR):
		return _producir(n, p)

	n.encabezar(p, i.sim.nombre("e", recno), i.nombre_de_reino(reino), reino, null)
	n.vida(p, e[f + Simulacion.EDIFICIO_VIDA], e[f + Simulacion.EDIFICIO_VIDA_MAX])
	if n.resultado:                        # de un soborno o un asesinato: tapa lo demás, aunque el espía haya muerto
		for r: Array in n.resultado:
			p.texto("resultado_" + r[0], i.sim.texto(r[0]), TemaInterfaz.GRANDE - 2, TemaInterfaz.VERDE if r[1] else TemaInterfaz.ROJO, false, true)
		n.suelto(p, "seguir_resultado", i.sim.texto("seguir_hablando"), func() -> void:
			n.resultado = []
			n.ensuciar())
		return
	if n.submenu == "espias" and i.sim.espias("e", recno).is_empty():
		return n.abrir("")                 # se fue el último
	if n.submenu == "espias":
		_gente(n, p, recno, tipo)          # para elegir a quién sobornar
		n.espias(p, "e", recno)
		SecretosInterfaz.armar(n, p)
		_sobornar(n, p, recno)
		return n.volver(p)
	# Uno propio tiene siempre uno de estos tres, y sólo uno. Va primero, como en el 2D: es el único lugar que no depende de qué otros botones haya.
	# En obra no hay otro, y ocupa toda la fila: en la mitad no se lee. En obra, propio y ajeno son tres grupos, porque puede cambiar mientras está elegido
	var dejarlo := [Simulacion.ORDEN_CANCELAR_OBRA, Simulacion.ORDEN_VENDER, Simulacion.ORDEN_DEMOLER].filter(func(orden: int) -> bool: return n.acciones.has(orden))
	var en_obra := n.acciones.has(Simulacion.ORDEN_CANCELAR_OBRA)
	var g := p.fijos("obra" if en_obra else "botones" if dejarlo else "ajeno", 1 if en_obra else 2)
	for orden in dejarlo:
		n.si_hay(g, orden, {"nombre": "vender"})
	if n.acciones.has(Simulacion.ORDEN_FABRICAR):
		var dicho := i.sim.nombre("b", Simulacion.ORDEN_FABRICAR + (1000 if tipo == PUERTO else 0))
		n.suelto(g, "fabricar", dicho.get_slice("\n", 0), func() -> void: n.abrir("fabricar"), {"ayuda": dicho, "figura": FigurasInterfaz.de(Simulacion.ORDEN_FABRICAR, 1000 if tipo == PUERTO else 0)})
	if n.acciones.has(Simulacion.ORDEN_INVESTIGAR):
		var dicho := i.sim.nombre("b", Simulacion.ORDEN_INVESTIGAR)
		n.suelto(g, "investigar", dicho.get_slice("\n", 0), func() -> void: n.abrir("investigar"), {"ayuda": dicho, "figura": "telescopio"})
	if n.acciones.has(Simulacion.ORDEN_PRODUCIR):
		var dicho := i.sim.nombre("b", Simulacion.ORDEN_PRODUCIR)
		n.suelto(g, "producir", dicho.get_slice("\n", 0), func() -> void: n.abrir("producir"), {"ayuda": dicho, "figura": "cambia"})
	if n.acciones.has(Simulacion.ORDEN_PRODUCIR_SOLA):
		var a: PackedInt32Array = n.acciones[Simulacion.ORDEN_PRODUCIR_SOLA][0]
		n.de_accion(g, a, {"variante": 1000 if a[Simulacion.ACCION_VALOR] else 0, "prendido": a[Simulacion.ACCION_VALOR] == 1})
	n.si_hay(g, Simulacion.ORDEN_PATRULLAR)
	if n.acciones.has(Simulacion.ORDEN_DEFENDER):
		var a: PackedInt32Array = n.acciones[Simulacion.ORDEN_DEFENDER][0]
		n.de_accion(g, a, {"variante": 1000 if a[Simulacion.ACCION_VALOR] else 0, "prendido": a[Simulacion.ACCION_VALOR] == 1})
	if n.acciones.has(Simulacion.ORDEN_PEDIR_REPARACION) and n.acciones[Simulacion.ORDEN_PEDIR_REPARACION][0][Simulacion.ACCION_MOTIVO] \
			and e[f + Simulacion.EDIFICIO_VIDA] >= e[f + Simulacion.EDIFICIO_VIDA_MAX]:
		n.acciones.erase(Simulacion.ORDEN_PEDIR_REPARACION)      # sano y sin constructores: el 2D no lo ofrece
	for orden in [Simulacion.ORDEN_INVOCAR_DIOS, Simulacion.ORDEN_CONTRATAR_CARAVANA, Simulacion.ORDEN_SACAR_TRABAJADORES]:
		n.si_hay(g, orden, {"motivo": i.sim.texto("viven_afuera")} if orden == Simulacion.ORDEN_SACAR_TRABAJADORES and e[f + Simulacion.EDIFICIO_TRABAJADORES] > 0
				and n.acciones.has(orden) and n.acciones[orden][0][Simulacion.ACCION_MOTIVO] == Simulacion.MOTIVO_FALTA_GENTE else {})
	for orden in [Simulacion.ORDEN_PEDIR_REPARACION, Simulacion.ORDEN_SACAR_CONSTRUCTOR]:      # o uno o el otro
		n.si_hay(g, orden, {"nombre": "constructor"})
	n.si_hay(g, Simulacion.ORDEN_TOMAR_EDIFICIO)
	n.boton_de_espias(g, "e", recno)
	g.terminar()

	_gente(n, p, recno, tipo)
	if tipo == 4:
		_mercado(n, p, recno)
	else:
		n.datos(p, "e", recno, AVANCES)
	_posada(n, p, recno)
	_barcos(n, p, recno)
	_en_marcha(n, p, recno, tipo)
	var parado := i.sim.nombre("d", recno)      # al final, porque aparece y desaparece solo
	if parado:
		p.linea("linea_parado")
		p.texto("parado", parado, TemaInterfaz.CHICA + 1, TemaInterfaz.ORO)


# Lo que se investiga o fabrica. Abajo de los botones, porque aparece y desaparece solo: arriba los correría justo antes del clic
static func _en_marcha(n: PanelInterfaz, p: PiezasInterfaz, recno: int, tipo: int) -> void:
	var d := n.i.sim.datos("e", recno)
	for k in range(0, d.size(), Simulacion.DATO_CAMPOS):
		if d[k + Simulacion.DATO_CUAL] in AVANCES:
			n.dato(p, d.slice(k, k + Simulacion.DATO_CAMPOS))
	n.si_hay(p, Simulacion.ORDEN_CANCELAR_FABRICACION, {"variante": 1000 if tipo == PUERTO else 0})


# El que manda, los que trabajan, y los datos del elegido con lo que se puede hacer con él
static func _gente(n: PanelInterfaz, p: PiezasInterfaz, recno: int, tipo: int) -> void:
	var i := n.i
	var t := i.sim.trabajadores(recno)
	var id := i.eleccion.ids[0]
	var en_obra := i.indice.edificios[i.indice.fila(id) + Simulacion.EDIFICIO_EN_OBRA] == 1
	if t.is_empty() and (en_obra or not (tipo in [SEDE, FUERTE] and i.indice.es_propio(id))):
		return
	var filas: Array[PackedInt32Array] = []
	for k in range(0, t.size(), Simulacion.TRABAJADOR_CAMPOS):
		filas.append(t.slice(k, k + Simulacion.TRABAJADOR_CAMPOS))
	var jefe: PackedInt32Array = filas.pop_front() if filas and filas[0][Simulacion.TRABAJADOR_CUAL] == 0 else PackedInt32Array()
	# Firm::sort_worker: el más hábil primero
	filas.sort_custom(func(a: PackedInt32Array, b: PackedInt32Array) -> bool:
		return a[Simulacion.TRABAJADOR_NIVEL] > b[Simulacion.TRABAJADOR_NIVEL] or (a[Simulacion.TRABAJADOR_NIVEL] == b[Simulacion.TRABAJADOR_NIVEL] and a[Simulacion.TRABAJADOR_CUAL] < b[Simulacion.TRABAJADOR_CUAL]))
	var esta := jefe
	if jefe.is_empty() and tipo in [SEDE, FUERTE]:
		p.boton("jefe", {"texto": "—", "alto": 60.0, "motivo": i.sim.nombre("v", Simulacion.MOTIVO_FALTA_JEFE), "motivo_a_la_vista": false})
	elif jefe:
		p.boton("jefe", {"alto": 60.0, "texto": _que_es(i, jefe) + "\n" + i.sim.nombre("j", recno), "extra": _de_cada_uno(i, n.estadistica, jefe) if n.estadistica else str(jefe[Simulacion.TRABAJADOR_NIVEL]), "vida": _vida(jefe), "dibujo": n.retrato(jefe[Simulacion.TRABAJADOR_TIPO], Gente.cargo(jefe[Simulacion.TRABAJADOR_RANGO], jefe[Simulacion.TRABAJADOR_OFICIO])),
				"lado": Vector2(46, 38), "clave": "trabajador0", "prendido": n.trabajador == 0, "ayuda": _ayuda(i, jefe), "derecho": _sacar(n, Simulacion.ORDEN_SACAR_JEFE, 0),
				"tocar": func() -> void:
					n.trabajador = 0
					n.ensuciar()})
	var de_a := 2 if n.estadistica == "reside" else 4      # el nombre de un pueblo no entra en un cuarto
	var g := p.grupo("trabajadores", de_a)
	for w in filas:
		var cual := w[Simulacion.TRABAJADOR_CUAL]
		if cual == n.trabajador:
			esta = w
		var espia: Texture2D = FigurasInterfaz.textura("ojo") if w[Simulacion.TRABAJADOR_ESPIA] else null
		var numero := {"texto": _de_cada_uno(i, n.estadistica, w), "letra": TemaInterfaz.CHICA, "sello": espia} if n.estadistica else {"marca": espia} if espia \
				else GenteInterfaz.numero(w[Simulacion.TRABAJADOR_COMBATE if tipo == FUERTE else Simulacion.TRABAJADOR_NIVEL])
		g.boton("trabajador%d" % cual, {
				"dibujo": n.retrato(w[Simulacion.TRABAJADOR_TIPO], Gente.cargo(w[Simulacion.TRABAJADOR_RANGO], w[Simulacion.TRABAJADOR_OFICIO])), "lado": Vector2(34, 28), "clave": "trabajador%d" % cual, "prendido": n.trabajador == cual,
				"vida": _vida(w), "ayuda": _ayuda(i, w), "derecho": _sacar(n, Simulacion.ORDEN_SACAR_TRABAJADOR, cual),
				"tocar": func() -> void:
					n.trabajador = 0 if n.trabajador == cual else cual
					n.ensuciar()}.merged(numero))
	var lugares := maxi(de_a * 2, ceili(filas.size() / float(de_a)) * de_a) if tipo != SEDE or filas else 0
	for k in range(filas.size(), lugares):      # los lugares libres, a la vista: el que entra no corre lo de abajo
		g.pieza("lugar%d" % k, _lugar)
	g.terminar()
	if lugares:
		GenteInterfaz.renglon(p, i, "etnias_adentro", filas.map(func(w: PackedInt32Array) -> int: return w[Simulacion.TRABAJADOR_RAZA]))
	if esta.is_empty():
		n.trabajador = 0
		if n.estadistica:              # que se sepa qué son los números, y se pueda dejar
			_estadistica(n, p, n.estadistica, "")
		return
	_uno(n, p, esta, tipo)


static func _lugar() -> Control:
	var c := Panel.new()
	c.custom_minimum_size.y = ALTO_DE_UNO
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_theme_stylebox_override("panel", CajaPiedra.de("piedra", Color(0.66, 0.64, 0.61), ["hueco"]))
	return c


static func _vida(w: PackedInt32Array) -> float:
	return clampf(float(w[Simulacion.TRABAJADOR_VIDA]) / maxf(w[Simulacion.TRABAJADOR_VIDA_MAX], 1.0), 0.0, 1.0)


# Lo que va al lado de su cara. Un oficio es "oficio" y su número: el que tiene otro, o ninguno, no tiene ése
static func _de_cada_uno(i: Interfaz3D, cual: String, w: PackedInt32Array) -> String:
	match cual:
		"reside":
			return i.sim.nombre("p", w[Simulacion.TRABAJADOR_PUEBLO]) if w[Simulacion.TRABAJADOR_PUEBLO] else NO_TIENE
		"lealtad":
			return str(w[Simulacion.TRABAJADOR_LEALTAD]) if w[Simulacion.TRABAJADOR_RANGO] != 2 and w[Simulacion.TRABAJADOR_LEALTAD] >= 0 else NO_TIENE
		"combate":
			return str(w[Simulacion.TRABAJADOR_COMBATE]) if w[Simulacion.TRABAJADOR_RAZA] else NO_TIENE
		"vida":
			return str(w[Simulacion.TRABAJADOR_VIDA])
	return str(w[Simulacion.TRABAJADOR_NIVEL]) if w[Simulacion.TRABAJADOR_RAZA] and cual == "oficio%d" % w[Simulacion.TRABAJADOR_OFICIO] else NO_TIENE


# Un renglón de lo del elegido. Con un clic, todos los de adentro la muestran al lado de su cara, hasta que se la toque de nuevo
static func _estadistica(n: PanelInterfaz, p: PiezasInterfaz, cual: String, valor: String, color := TemaInterfaz.LETRA, ayuda := "") -> void:
	var i := n.i
	var c := p.pieza("w_oficio" if cual.begins_with("oficio") else "w_" + cual, func() -> Control: return ColumnasInterfaz.new(&"Dato")) as ColumnasInterfaz
	c.tooltip_text = (ayuda + "\n\n" if ayuda else "") + i.sim.texto("ver_en_todos")
	c.clave = "dato_" + cual
	c.al_tocar = func() -> void:
		n.estadistica = "" if n.estadistica == cual else cual
		n.ensuciar()
	c.poner([i.sim.nombre("h", int(cual)) if cual.begins_with("oficio") else i.sim.texto(cual), valor], ANCHOS, [TemaInterfaz.LETRA_SUAVE, color], true, n.estadistica == cual)


static func _que_es(i: Interfaz3D, w: PackedInt32Array) -> String:
	return GenteInterfaz.adentro(i, w[Simulacion.TRABAJADOR_TIPO], w[Simulacion.TRABAJADOR_RAZA], w[Simulacion.TRABAJADOR_RANGO], w[Simulacion.TRABAJADOR_OFICIO])


static func _ayuda(i: Interfaz3D, w: PackedInt32Array) -> String:
	return "%s\n%s %d / %d" % [_que_es(i, w), i.sim.texto("vida"), w[Simulacion.TRABAJADOR_VIDA], w[Simulacion.TRABAJADOR_VIDA_MAX]]


# Con el clic derecho sale, como en el 2D
static func _sacar(n: PanelInterfaz, orden: int, cual: int) -> Callable:
	for f: PackedInt32Array in n.acciones.get(orden, []):
		if (orden == Simulacion.ORDEN_SACAR_JEFE or f[Simulacion.ACCION_DATO2] == cual) and f[Simulacion.ACCION_MOTIVO] == 0:
			return func() -> void: n.i.dar(orden, f.slice(1, 6))
	return Callable()


# Quién es, aunque cambie de lugar en la lista. Sin su lealtad ni su vida, que cambian todo el tiempo
static func _persona(w: PackedInt32Array) -> Array:
	return [w[Simulacion.TRABAJADOR_CUAL] == 0, w[Simulacion.TRABAJADOR_TIPO], w[Simulacion.TRABAJADOR_RAZA], w[Simulacion.TRABAJADOR_RANGO], w[Simulacion.TRABAJADOR_OFICIO], w[Simulacion.TRABAJADOR_PUEBLO],
			w[Simulacion.TRABAJADOR_NIVEL], w[Simulacion.TRABAJADOR_VIDA_MAX]]


static func _uno(n: PanelInterfaz, p: PiezasInterfaz, w: PackedInt32Array, tipo: int) -> void:
	var i := n.i
	var cual := w[Simulacion.TRABAJADOR_CUAL]
	var es_jefe := cual == 0
	n.vive_en = w[Simulacion.TRABAJADOR_PUEBLO]
	var g := p.fijos("w_botones")
	for orden in [Simulacion.ORDEN_PREMIAR_EN_EDIFICIO, Simulacion.ORDEN_SACAR_TRABAJADOR]:
		for f: PackedInt32Array in n.acciones.get(orden, []):
			if f[Simulacion.ACCION_DATO2] == cual:
				n.de_accion(g, f, {"nombre": "sacar"} if orden == Simulacion.ORDEN_SACAR_TRABAJADOR else {"sobre": _persona(w)})
	if es_jefe:
		n.si_hay(g, Simulacion.ORDEN_SACAR_JEFE, {"nombre": "sacar"})
	g.terminar()
	if not es_jefe:                    # él ya lo dice en su botón
		p.texto("w_quien", _que_es(i, w), TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var estan := []
	if w[Simulacion.TRABAJADOR_PUEBLO]:
		estan.append("reside")
		_estadistica(n, p, "reside", i.sim.nombre("p", w[Simulacion.TRABAJADOR_PUEBLO]))
	if w[Simulacion.TRABAJADOR_RANGO] != 2:
		var lealtad := w[Simulacion.TRABAJADOR_LEALTAD]
		var meta := w[Simulacion.TRABAJADOR_LEALTAD_META]
		estan.append("lealtad")
		_estadistica(n, p, "lealtad", i.sim.texto("nd") if lealtad < 0 else PanelInterfaz.con_meta(lealtad, meta), PanelInterfaz.color_de_meta(lealtad, meta),
				i.sim.nombre("W", i.indice.recno(i.eleccion.ids[0]) * 100 + cual))
	if w[Simulacion.TRABAJADOR_OFICIO]:
		estan.append("oficio%d" % w[Simulacion.TRABAJADOR_OFICIO])
		_estadistica(n, p, estan[-1], str(w[Simulacion.TRABAJADOR_NIVEL]) if w[Simulacion.TRABAJADOR_RAZA] else i.sim.texto("nd"))
	if tipo == FUERTE:
		estan.append("combate")
		_estadistica(n, p, "combate", str(w[Simulacion.TRABAJADOR_COMBATE]) if w[Simulacion.TRABAJADOR_RAZA] else i.sim.texto("nd"))
	if tipo == FUERTE or es_jefe:
		estan.append("vida")
		_estadistica(n, p, "vida", "%d / %d" % [w[Simulacion.TRABAJADOR_VIDA], w[Simulacion.TRABAJADOR_VIDA_MAX]])
	if n.estadistica and not n.estadistica in estan:      # éste no la tiene, y los demás la siguen mostrando
		_estadistica(n, p, n.estadistica, _de_cada_uno(i, n.estadistica, w))


static func _mercado(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	var d := i.sim.datos("e", recno)
	for k in range(0, d.size(), Simulacion.DATO_CAMPOS):
		var f := d.slice(k, k + Simulacion.DATO_CAMPOS)
		if f[Simulacion.DATO_CUAL] != Simulacion.ROTULO_BIEN:
			n.dato(p, f)
			continue
		var bien := f[Simulacion.DATO_DE]
		p.linea("linea_bien%d" % bien)
		var tirar := {}
		for a: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_TIRAR_MERCADERIA, []):
			if a[Simulacion.ACCION_DATO2] == f[Simulacion.DATO_VALOR]:
				tirar = {"ayuda": i.sim.nombre("b", Simulacion.ORDEN_TIRAR_MERCADERIA), "tocar": func() -> void: i.dar(Simulacion.ORDEN_TIRAR_MERCADERIA, a.slice(1, 6))}
		var h := p.grupo("bien%d" % bien, 2)
		h.texto("nombre", i.sim.rotulo(Simulacion.ROTULO_BIEN, bien), TemaInterfaz.NORMAL, TemaInterfaz.ORO).size_flags_horizontal = Control.SIZE_EXPAND_FILL
		if tirar:
			h.boton("tirar", {"texto": i.sim.texto("tirar"), "clave": "tirar%d" % bien, "cuida": true}.merged(tirar)).size_flags_stretch_ratio = 0.45
		h.terminar()
	if n.acciones.has(Simulacion.ORDEN_CAMBIAR_REPOSICION):
		n.de_accion(p, n.acciones[Simulacion.ORDEN_CAMBIAR_REPOSICION][0])


# Como en el 2D: el clic en alguien lo elige y muestra lo suyo, y contratarlo es otro botón. Va arriba de la lista, que cambia sola: así no se corre
static func _posada(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	var c := i.sim.contratables(recno)
	var filas: Array = n.acciones.get(Simulacion.ORDEN_CONTRATAR, [])
	if c.is_empty() or filas.is_empty():
		return
	var gente: Array[PackedInt32Array] = []
	for k in range(0, c.size(), Simulacion.CONTRATABLE_CAMPOS):
		gente.append(c.slice(k, k + Simulacion.CONTRATABLE_CAMPOS))
	_que_contratable(n, gente)
	for f: PackedInt32Array in filas:
		if f[Simulacion.ACCION_DATO2] == n.contratable[Simulacion.CONTRATABLE_CUAL]:
			_uno_de_la_posada(n, p, recno, f)
	var g := p.fijos("contratables", 1, true)
	for w in gente:
		var dice := GenteInterfaz.contratable(i, w[Simulacion.CONTRATABLE_RAZA], w[Simulacion.CONTRATABLE_OFICIO], w[Simulacion.CONTRATABLE_NIVEL], w[Simulacion.CONTRATABLE_COMBATE])
		g.boton("%d %s %d" % [w[Simulacion.CONTRATABLE_TIPO], dice, w[Simulacion.CONTRATABLE_COSTO]], {"texto": dice, "extra": TemaInterfaz.plata(w[Simulacion.CONTRATABLE_COSTO]),
				"dibujo": n.retrato(w[Simulacion.CONTRATABLE_TIPO], Gente.cargo(0, w[Simulacion.CONTRATABLE_OFICIO])), "lado": Vector2(46, 38), "clave": "contratable%d" % w[Simulacion.CONTRATABLE_CUAL], "prendido": w == n.contratable,
				"tocar": func() -> void:
					n.contratable = w
					n.ensuciar()})
	g.terminar()


# El elegido sigue siendo la misma persona aunque cambie de lugar en la lista. Si se fue, el que quedó en su lugar, y al principio, el primero
static func _que_contratable(n: PanelInterfaz, gente: Array[PackedInt32Array]) -> void:
	var estaba := n.contratable
	n.contratable = gente[clampi(estaba[Simulacion.CONTRATABLE_CUAL] - 1 if estaba else 0, 0, gente.size() - 1)]
	for w in gente:
		if estaba and w.slice(1) == estaba.slice(1):
			n.contratable = w
			return


static func _uno_de_la_posada(n: PanelInterfaz, p: PiezasInterfaz, recno: int, f: PackedInt32Array) -> void:
	var i := n.i
	var w := n.contratable
	p.texto("c_quien", GenteInterfaz.una(i, w[Simulacion.CONTRATABLE_RAZA]), TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	p.fila("c_combate", i.sim.texto("combate"), str(w[Simulacion.CONTRATABLE_COMBATE]))
	if w[Simulacion.CONTRATABLE_OFICIO]:
		p.fila("c_oficio", i.sim.nombre("h", w[Simulacion.CONTRATABLE_OFICIO]), str(w[Simulacion.CONTRATABLE_NIVEL]))
	n.de_accion(p, f, {"nombre": "contratar", "sobre": w.slice(1), "tocar": func() -> void: _contratar(n, recno, w)})


# El segundo de un doble clic llega cuando el contratado ya se fue y el panel todavía lo muestra, o antes de que la orden entre: no puede llevarse al que sigue
static func _contratar(n: PanelInterfaz, recno: int, quien: PackedInt32Array) -> void:
	if n.contratado == quien:
		return
	var c := n.i.sim.contratables(recno)
	for k in range(0, c.size(), Simulacion.CONTRATABLE_CAMPOS):
		if c.slice(k + 1, k + Simulacion.CONTRATABLE_CAMPOS) == quien.slice(1):
			if n.i.dar(Simulacion.ORDEN_CONTRATAR, PackedInt32Array([recno, c[k + Simulacion.CONTRATABLE_CUAL]])) == 0:
				n.contratado = quien
			return


static func _barcos(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	var l := i.sim.a_bordo("e", recno)
	for f: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_ZARPAR, []):
		for k in range(0, l.size(), Simulacion.ABORDO_CAMPOS):
			if l[k + Simulacion.ABORDO_RECNO] == f[Simulacion.ACCION_DATO2]:
				n.de_accion(p, f, {"texto": "%s: %s" % [i.sim.nombre("t", l[k + Simulacion.ABORDO_TIPO]), i.sim.nombre("b", Simulacion.ORDEN_ZARPAR).get_slice("\n", 0)],
						"dibujo": n.retrato(l[k + Simulacion.ABORDO_TIPO]), "lado": Vector2(46, 38)})


static func _fabricar(n: PanelInterfaz, p: PiezasInterfaz, recno: int, tipo: int) -> void:
	var i := n.i
	p.texto("titulo", i.sim.nombre("b", Simulacion.ORDEN_FABRICAR + (1000 if tipo == PUERTO else 0)).get_slice("\n", 0), TemaInterfaz.GRANDE, TemaInterfaz.LETRA, true)
	var renglon := 0
	var lote: int = TecladoInterfaz.LOTE.barcos if tipo == PUERTO else TecladoInterfaz.LOTE.fabricar
	for f: PackedInt32Array in n.acciones[Simulacion.ORDEN_FABRICAR]:
		var que := f[Simulacion.ACCION_DATO2]
		var cuantos := f[Simulacion.ACCION_VALOR]
		var quitar := Callable()
		for q: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_QUITAR_DE_LA_COLA, []):
			if q[Simulacion.ACCION_DATO2] == que and q[Simulacion.ACCION_MOTIVO] == 0:
				quitar = n.de_a_varios.bind(Simulacion.ORDEN_QUITAR_DE_LA_COLA, q.slice(1, 6), 2, lote)
		var precio := TemaInterfaz.plata(f[Simulacion.ACCION_COSTO])
		n.de_accion(p, f, {"texto": i.sim.nombre("a", que), "extra": precio, "cuantos": cuantos, "derecho": quitar,
				"tocar": n.de_a_varios.bind(Simulacion.ORDEN_FABRICAR, f.slice(1, 6), 2, lote),
				"dibujo": n.retrato(que), "lado": Vector2(46, 38), "ayuda": i.sim.texto("costo").replace("%s", precio)}.merged(n.marca(renglon)))
		renglon += 1
	n.volver(p)
	_en_marcha(n, p, recno, tipo)


static func _investigar(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	p.texto("titulo", i.sim.nombre("b", Simulacion.ORDEN_INVESTIGAR).get_slice("\n", 0), TemaInterfaz.GRANDE, TemaInterfaz.LETRA, true)
	var renglon := 0
	for f: PackedInt32Array in n.acciones[Simulacion.ORDEN_INVESTIGAR]:
		var que := f[Simulacion.ACCION_DATO2]
		n.de_accion(p, f, {"texto": i.sim.nombre("i", que), "dibujo": i.dibujo("x", que), "lado": Vector2(46, 38), "prendido": f[Simulacion.ACCION_VALOR] == 1,
				"derecho": func() -> void: i.dar(Simulacion.ORDEN_INVESTIGAR_EN_TODAS, PackedInt32Array([que])),
				"tocar": func() -> void:
					i.dar(Simulacion.ORDEN_INVESTIGAR, f.slice(1, 6))
					n.abrir("")}.merged(n.marca(renglon), true))
		renglon += 1
	n.volver(p)


static func _producir(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	p.texto("titulo", i.sim.nombre("b", Simulacion.ORDEN_PRODUCIR).get_slice("\n", 0), TemaInterfaz.GRANDE, TemaInterfaz.LETRA, true)
	var renglon := 0
	for f: PackedInt32Array in n.acciones[Simulacion.ORDEN_PRODUCIR]:
		var que := f[Simulacion.ACCION_DATO2]
		n.de_accion(p, f, {"texto": i.sim.rotulo(Simulacion.ROTULO_PRODUCE, que), "dibujo": i.dibujo("g", 3 + que), "lado": Vector2(28, 28), "prendido": f[Simulacion.ACCION_VALOR] == que, "motivo": "",
				"tocar": func() -> void:
					if f[Simulacion.ACCION_MOTIVO] == 0:
						i.dar(Simulacion.ORDEN_PRODUCIR, f.slice(1, 6))
					n.abrir("")}.merged(n.marca(renglon), true))
		renglon += 1
	n.volver(p)


# Al jefe o a un trabajador de otro, con un espía propio adentro
static func _sobornar(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	if not n.acciones.get(Simulacion.ORDEN_SOBORNAR, []).any(func(f: PackedInt32Array) -> bool: return f[Simulacion.ACCION_DATO2] == n.espia):
		return
	var a_quien := i.sim.nombre("j", recno)      # al elegido arriba, entre la gente
	var t := i.sim.trabajadores(recno)
	var persona := []
	for k in range(0, t.size(), Simulacion.TRABAJADOR_CAMPOS):
		if t[k + Simulacion.TRABAJADOR_CUAL] == n.trabajador:
			persona = _persona(t.slice(k, k + Simulacion.TRABAJADOR_CAMPOS))
		if n.trabajador and t[k + Simulacion.TRABAJADOR_CUAL] == n.trabajador:
			a_quien = "%s (%d)" % [_que_es(i, t.slice(k, k + Simulacion.TRABAJADOR_CAMPOS)), t[k + Simulacion.TRABAJADOR_NIVEL]]
	p.texto("soborno", "%s: %s" % [i.sim.nombre("b", Simulacion.ORDEN_SOBORNAR).get_slice("\n", 0), a_quien], TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var g := p.grupo("montos", 3)
	for monto in [500, 1000, 1500, 2000, 3000, 4000]:
		var d := PackedInt32Array([recno, n.espia, n.trabajador, monto])
		var motivo := i.sim.puedo(Simulacion.ORDEN_SOBORNAR, PackedInt32Array(), d)
		n.suelto(g, "soborno%d" % monto, TemaInterfaz.plata(monto), func() -> void: i.dar(Simulacion.ORDEN_SOBORNAR, d),
				{"cuida": true, "sobre": [n.espia, persona], "ayuda": i.sim.texto("soborno").replace("%s", TemaInterfaz.plata(monto)), "motivo": i.sim.nombre("v", motivo) if motivo else "", "motivo_a_la_vista": false})
	g.terminar()
