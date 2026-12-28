# El panel de un pueblo: OTOWNIF del 2D. GPL-3.0-or-later. Parte de 7k-moderno.
class_name PanelPueblo
extends RefCounted

const MAS_LARGA := "100 → 100"
const AIRE := 6.0              # de más entre los títulos de la tabla
const TITULO_MENOR := 11


static func armar(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	var id := i.eleccion.ids[0]
	var recno := i.indice.recno(id)
	var t := i.indice.pueblos
	var f := i.indice.fila(id)
	var reino := t[f + Simulacion.PUEBLO_REINO]
	if n.submenu == "impuesto":
		return _automatico(n, p, Simulacion.ORDEN_IMPUESTO_AUTOMATICO, "auto_impuesto", recno)
	if n.submenu == "subvencion":
		return _automatico(n, p, Simulacion.ORDEN_SUBVENCION_AUTOMATICA, "auto_subvencion", recno)

	n.encabezar(p, i.sim.nombre("p", recno), i.nombre_de_reino(reino), reino, null)
	if n.submenu == "":
		_gente(n, p, recno, reino)
		_botones(n, p, id, recno)
		var falta := i.sim.nombre("E", recno)
		if falta:                          # uno de otro reino, disgustado: en el 2D no se sabe por qué no se entrega
			p.texto("se_entrega", falta, TemaInterfaz.CHICA, TemaInterfaz.LETRA_SUAVE)
		return _en_entrenamiento(n, p, recno)
	_gente(n, p, recno, reino)
	if n.submenu == "espias" and n.espias(p, "p", recno):
		SecretosInterfaz.armar(n, p)
		return n.volver(p)
	if n.submenu == "mudar" and i.indice.es_propio(id):
		return _mudar(n, p, recno)
	if n.submenu == "entrenar" and n.acciones.has(Simulacion.ORDEN_ENTRENAR):
		return _entrenar(n, p, recno)
	n.abrir("")


# Abajo de la tabla, que con el mouse acá no cambia de alto aunque llegue otra raza. Por renglones, y cada «Automático» en el de lo suyo: si el pueblo consigue un fuerte con el
# panel abierto, los que aparecen van abajo de los que estaban
static func _botones(n: PanelInterfaz, p: PiezasInterfaz, id: int, recno: int) -> void:
	var i := n.i
	var propio := i.indice.es_propio(id)
	var todos := p.fijos("botones", 1)
	if propio:
		var g := todos.fijos("gente")
		for a: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_RECLUTAR, []):
			if a[Simulacion.ACCION_DATO2] == n.raza:
				n.de_accion(g, a)
		var dicho := i.sim.nombre("b", Simulacion.ORDEN_ENTRENAR)
		if n.acciones.has(Simulacion.ORDEN_ENTRENAR):
			n.suelto(g, "entrenar", dicho.get_slice("\n", 0), func() -> void: n.abrir("entrenar"), {"ayuda": dicho, "figura": "entrena"})
		else:                              # sin un fuerte cerca el 2D no pone el botón; acá se ve por qué
			var motivo := i.sim.puedo(Simulacion.ORDEN_ENTRENAR, PackedInt32Array(), PackedInt32Array([recno, 1, n.raza, 1]))
			n.suelto(g, "entrenar", dicho.get_slice("\n", 0), Callable(), {"ayuda": dicho, "figura": "entrena", "motivo": i.sim.nombre("v", motivo)})
		g.terminar()
	if n.acciones.has(Simulacion.ORDEN_COBRAR_IMPUESTO):
		var g := todos.fijos("impuestos")
		n.si_hay(g, Simulacion.ORDEN_COBRAR_IMPUESTO)
		_boton_automatico(n, g, Simulacion.ORDEN_IMPUESTO_AUTOMATICO, "impuesto", "auto_impuesto")
		g.terminar()
	# a uno ajeno, si no hay un fuerte cerca, el 2D no lo ofrece
	if n.acciones.has(Simulacion.ORDEN_SUBVENCIONAR) and (propio or n.acciones[Simulacion.ORDEN_SUBVENCIONAR][0][Simulacion.ACCION_MOTIVO] != Simulacion.MOTIVO_FALTA_FUERTE):
		var g := todos.fijos("subvenciones")
		n.si_hay(g, Simulacion.ORDEN_SUBVENCIONAR, {} if propio else {"variante": 1000})
		_boton_automatico(n, g, Simulacion.ORDEN_SUBVENCION_AUTOMATICA, "subvencion", "auto_subvencion")
		g.terminar()
	var se_mudan := n.acciones.has(Simulacion.ORDEN_MIGRAR) and not i.enlaces.destinos(recno).is_empty()
	if se_mudan or i.sim.espias("p", recno):
		var g := todos.fijos("lo_demas")
		if se_mudan:
			n.suelto(g, "mudar", i.sim.texto("mudar"), func() -> void: n.abrir("mudar"), {"ayuda": i.sim.texto("mudar_ayuda")})
		n.boton_de_espias(g, "p", recno)
		g.terminar()
	todos.terminar()


# La raza elegida en la tabla; si no está más, la primera
static func _que_raza(n: PanelInterfaz, recno: int) -> void:
	var r := n.i.sim.razas(recno)
	var hay := []
	for k in range(0, r.size(), Simulacion.RAZA_CAMPOS):
		hay.append(r[k + Simulacion.RAZA_RAZA])
	if not n.raza in hay:
		n.raza = hay[0] if hay else 0


# La tabla del 2D: una raza por renglón, y el total. La elegida es la que se recluta o entrena
static func _gente(n: PanelInterfaz, afuera: PiezasInterfaz, recno: int, reino: int) -> void:
	var i := n.i
	var p := afuera.reserva("arriba")
	var suave := [TemaInterfaz.LETRA_SUAVE]
	var titulos := ["", i.sim.texto("poblacion"), i.sim.texto("campesinos"), i.sim.texto("lealtad" if reino else "resistencia")]
	# el nombre se lleva lo que sobra; las dos últimas miden lo mismo en todos los renglones
	var letra := TemaInterfaz.titulos()
	var chica := TemaInterfaz.CHICA + 1
	var anchos := []
	while anchos.is_empty() or chica > TITULO_MENOR and letra.get_string_size(titulos[1], HORIZONTAL_ALIGNMENT_LEFT, -1, chica).x + anchos[2] + anchos[3] > TemaInterfaz.CONTENIDO - 28.0:
		chica -= 1                     # en ruso, los tres títulos quedaban pegados
		anchos = [1.0, 0.0, ceilf(letra.get_string_size(titulos[2], HORIZONTAL_ALIGNMENT_LEFT, -1, chica).x) + AIRE,
				ceilf(maxf(letra.get_string_size(titulos[3], HORIZONTAL_ALIGNMENT_LEFT, -1, chica).x, letra.get_string_size(MAS_LARGA, HORIZONTAL_ALIGNMENT_LEFT, -1, TemaInterfaz.NORMAL).x)) + AIRE]
	_renglon(p, "cabeza", titulos, anchos, suave, chica)
	var r := i.sim.razas(recno)
	var cuantas := r.size() / Simulacion.RAZA_CAMPOS
	_que_raza(n, recno)
	var gente := 0
	var libres := 0
	var suma := 0
	for k in range(0, r.size(), Simulacion.RAZA_CAMPOS):
		var esta := r[k + Simulacion.RAZA_RAZA]
		var lealtad := r[k + Simulacion.RAZA_LEALTAD]
		var meta := r[k + Simulacion.RAZA_LEALTAD_META]
		gente += r[k + Simulacion.RAZA_POBLACION]
		libres += r[k + Simulacion.RAZA_SIN_TRABAJO]
		suma += lealtad * r[k + Simulacion.RAZA_POBLACION]
		var c := _renglon(p, "raza%d" % esta, [i.sim.nombre("z", esta), r[k + Simulacion.RAZA_POBLACION], r[k + Simulacion.RAZA_SIN_TRABAJO], PanelInterfaz.con_meta(lealtad, meta)], anchos,
				[TemaInterfaz.LETRA, TemaInterfaz.LETRA, TemaInterfaz.LETRA, PanelInterfaz.color_de_meta(lealtad, meta)], TemaInterfaz.NORMAL, cuantas > 1, esta == n.raza,
				i.sim.nombre("P", recno * 100 + esta), n.cara_de(esta))
		c.clave = "raza%d" % esta
		c.al_tocar = func() -> void:
			n.raza = esta
			n.ensuciar()
	if cuantas > 1:
		p.linea("linea_total")
		_renglon(p, "total", [i.sim.texto("total"), gente, libres, suma / maxi(gente, 1)], anchos, suave, TemaInterfaz.NORMAL)
	p.terminar()


static func _renglon(p: PiezasInterfaz, nombre: String, textos: Array, anchos: Array, colores: Array, tamano: int, elegible := false, prendido := false, ayuda := "", cara: Texture2D = null) -> ColumnasInterfaz:
	var c := p.pieza(nombre, func() -> Control: return ColumnasInterfaz.new()) as ColumnasInterfaz
	c.tooltip_text = ayuda
	c.poner(textos, anchos, colores, elegible, prendido, tamano, cara)
	return c


# A cada pueblo de la misma red: ir a verlo, mudar a uno, mudar a diez
static func _mudar(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	p.texto("titulo", i.sim.texto("mudar"), TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var t := i.indice.pueblos
	for otro in i.enlaces.destinos(recno):
		var id := i.indice.id_de("p", otro)
		var g := p.grupo("a%d" % otro, 3)
		n.suelto(g, "ver", i.nombre_de(id), func() -> void: i.ir_a(id), {"extra": str(t[i.indice.fila(id) + Simulacion.PUEBLO_POBLACION]), "color_extra": TemaInterfaz.LETRA_SUAVE, "clave": "ver%d" % otro}).size_flags_stretch_ratio = 2.6
		for cuantos in [1, EnlacesInterfaz.MUDANZA]:
			n.suelto(g, "van%d" % cuantos, "+%d" % cuantos, func() -> void: i.enlaces.mudar(otro, cuantos), {"clave": "mudar%d_%d" % [otro, cuantos], "cuida": true})
		g.terminar()
	n.volver(p)


# Va siempre abajo de todo: aparece y desaparece solo, y si estuviera arriba los botones se correrían justo antes del clic
static func _en_entrenamiento(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var cola := n.i.sim.cola("p", recno)      # primero, el que se está entrenando
	var d := n.i.sim.datos("p", recno)
	for k in range(0, d.size(), Simulacion.DATO_CAMPOS):
		n.dato(p, d.slice(k, k + Simulacion.DATO_CAMPOS), "", cola[Simulacion.ENCOLA_RAZA] if cola and d[k + Simulacion.DATO_CUAL] == Simulacion.ROTULO_ENTRENA else 0)
	_los_que_esperan(n, p, cola)
	if n.acciones.has(Simulacion.ORDEN_CANCELAR_ENTRENAMIENTO):
		n.de_accion(p, n.acciones[Simulacion.ORDEN_CANCELAR_ENTRENAMIENTO][0])


# El resto de la cola, cuántos de cada etnia y oficio, en el orden en que se pidieron. En el 2D sólo se ve adentro de «Entrenar»; acá, también al volver al pueblo
static func _los_que_esperan(n: PanelInterfaz, p: PiezasInterfaz, cola: PackedInt32Array) -> void:
	var cuantos := {}
	for k in range(0, cola.size(), Simulacion.ENCOLA_CAMPOS):
		if not cola[k + Simulacion.ENCOLA_EN_MARCHA]:
			var quien := Vector2i(cola[k + Simulacion.ENCOLA_RAZA], cola[k + Simulacion.ENCOLA_TIPO])
			cuantos[quien] = cuantos.get(quien, 0) + 1
	for quien: Vector2i in cuantos:
		p.fila("espera%d_%d" % [quien.x, quien.y], GenteInterfaz.con_etnia(n.i, quien.x, n.i.sim.nombre("h", quien.y)), str(cuantos[quien]))


static func _entrenar(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	p.texto("titulo", i.sim.texto("entrenar"), TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var renglon := 0
	var cola := i.sim.cola("p", recno)
	for f: PackedInt32Array in n.acciones[Simulacion.ORDEN_ENTRENAR]:
		if f[Simulacion.ACCION_DATO3] != n.raza:
			continue
		var oficio := f[Simulacion.ACCION_DATO2]
		var cuantos := f[Simulacion.ACCION_VALOR] + int(cola and cola[Simulacion.ENCOLA_EN_MARCHA] and cola[Simulacion.ENCOLA_TIPO] == oficio)      # como en el 2D, con el que se está entrenando
		var quitar := Callable()
		for q: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_QUITAR_ENTRENAMIENTO, []):
			if q[Simulacion.ACCION_DATO2] == oficio and q[Simulacion.ACCION_MOTIVO] == 0:
				quitar = n.de_a_varios.bind(Simulacion.ORDEN_QUITAR_ENTRENAMIENTO, q.slice(1, 6), 2, TecladoInterfaz.LOTE.entrenar)
		n.de_accion(p, f, {"texto": i.sim.nombre("h", oficio), "extra": str(cuantos) if cuantos else "", "derecho": quitar, "de_lista": true,
				"tocar": n.de_a_varios.bind(Simulacion.ORDEN_ENTRENAR, f.slice(1, 6), 3, TecladoInterfaz.LOTE.entrenar),
				"figura": FigurasInterfaz.DE_OFICIO.get(oficio, "")}.merged(n.marca(renglon)))
		renglon += 1
	n.volver(p)
	_en_entrenamiento(n, p, recno)


# "Automático: 60" o "Automático: Desactivado"
static func _boton_automatico(n: PanelInterfaz, p: PiezasInterfaz, orden: int, submenu: String, ayuda: String) -> void:
	if not n.acciones.has(orden):
		return
	var lealtad: int = n.acciones[orden][0][Simulacion.ACCION_VALOR]
	n.suelto(p, submenu, n.i.sim.texto("automatico"), func() -> void: n.abrir(submenu),
			{"extra": str(lealtad) if lealtad else "", "ayuda": n.i.sim.texto(ayuda) + " " + (str(lealtad) if lealtad else n.i.sim.texto("nunca"))})


static func _automatico(n: PanelInterfaz, p: PiezasInterfaz, orden: int, titulo: String, recno: int) -> void:
	var i := n.i
	p.texto("titulo", i.sim.texto(titulo), TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var ahora: int = n.acciones[orden][0][Simulacion.ACCION_VALOR] if n.acciones.has(orden) else 0
	for todos in [false, true]:
		p.texto("para%d" % int(todos), i.sim.texto("todos_los_pueblos" if todos else "este_pueblo"), TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)
		var g := p.grupo("lealtades%d" % int(todos), 4)
		for lealtad in [30, 40, 50, 60, 70, 80, 90, 100]:
			_poner_lealtad(n, g, orden, 0 if todos else recno, lealtad, str(lealtad), not todos and ahora == lealtad)
		g.terminar()
		_poner_lealtad(n, p, orden, 0 if todos else recno, 0, i.sim.texto("nunca"), not todos and ahora == 0)
	n.volver(p)


static func _poner_lealtad(n: PanelInterfaz, p: PiezasInterfaz, orden: int, pueblo: int, lealtad: int, texto: String, prendido: bool) -> void:
	n.suelto(p, "auto%d_%d" % [pueblo, lealtad], texto, func() -> void:
		n.i.dar(orden, PackedInt32Array([pueblo, lealtad]))
		n.abrir(""), {"prendido": prendido})
