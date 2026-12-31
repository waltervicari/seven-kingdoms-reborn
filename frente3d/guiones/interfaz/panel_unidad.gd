# El panel de una unidad o de varias: OUNITIF, OU_CARAIF, OU_MARIF y OU_GODIF del 2D. Los datos van arriba, en un lugar reservado, y los botones
# en lugares fijos: lo demás que puede cambiar de alto, abajo. GPL-3.0-or-later. Parte de 7k-moderno.
class_name PanelUnidad
extends RefCounted

const BIENES := 6
# Con tres paradas, todo entra justo, sin correr la lista
const ALTO_PARADA := 32
const ALTO_CARGA := 40         # dos renglones de "nada_que_cargar"


static func armar(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	var id := i.eleccion.ids[0]
	var u := i.indice.unidades
	var f := i.indice.fila(id)
	var recno := i.indice.recno(id)
	var reino := u[f + Simulacion.UNIDAD_REINO]
	var retrato := n.retrato(u[f + Simulacion.UNIDAD_TIPO], Gente.aspecto(u, f))
	var que := i.sim.nombre("k", recno)

	if n.submenu == "construir" and n.acciones.has(Simulacion.ORDEN_CONSTRUIR):
		return _construir(n, p, id)

	n.encabezar(p, i.sim.nombre("U", recno) if que else i.sim.nombre("u", recno), GenteInterfaz.de_unidad(i, f), reino, retrato,
			RetratosInterfaz.vivo(u[f + Simulacion.UNIDAD_TIPO], Gente.aspecto(u, f)))
	n.vida(p, u[f + Simulacion.UNIDAD_VIDA], u[f + Simulacion.UNIDAD_VIDA_MAX])
	var arriba := p.reserva("arriba")      # como en el 2D, antes de los botones
	n.datos(arriba, "u", recno, [Simulacion.ROTULO_CARGA])
	arriba.terminar()
	var g := p.fijos("botones")
	n.si_hay(g, Simulacion.ORDEN_CORONAR)
	if n.acciones.has(Simulacion.ORDEN_CONSTRUIR):
		n.suelto(g, "construir", i.sim.nombre("b", Simulacion.ORDEN_CONSTRUIR).get_slice("\n", 0), func() -> void: n.abrir("construir"),
				{"ayuda": i.sim.nombre("b", Simulacion.ORDEN_CONSTRUIR), "figura": "martillo"})
	if n.acciones.has(Simulacion.ORDEN_ASENTAR):
		n.de_accion(g, n.acciones[Simulacion.ORDEN_ASENTAR][0], {"tocar": func() -> void: i.obra.empezar(Simulacion.ORDEN_ASENTAR, i.eleccion.ids)})
	if n.acciones.has(Simulacion.ORDEN_AGRESIVAS) and char(u[f + Simulacion.UNIDAD_CLASE]) in ["H", "W"]:      # las demás, en el 2D, no lo llevan
		var a: PackedInt32Array = n.acciones[Simulacion.ORDEN_AGRESIVAS][0]
		n.de_accion(g, a, {"variante": 1000 if a[Simulacion.ACCION_VALOR] else 0, "prendido": a[Simulacion.ACCION_VALOR] == 1})
	if u[f + Simulacion.UNIDAD_RANGO] == 2:       # con el rey al frente, el 2D no ofrece premiar ni licenciar al grupo
		n.acciones.erase(Simulacion.ORDEN_PREMIAR)
		n.acciones.erase(Simulacion.ORDEN_DESBANDAR)
	for orden in [Simulacion.ORDEN_PARAR, Simulacion.ORDEN_ASCENDER, Simulacion.ORDEN_DEGRADAR, Simulacion.ORDEN_PREMIAR, Simulacion.ORDEN_VOLVER_AL_FUERTE]:
		n.si_hay(g, orden)
	for a: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_PODER_DIVINO, []):
		var dios := u[f + Simulacion.UNIDAD_DIOS]
		var cual := a[Simulacion.ACCION_DATO2]
		var alcance := a[Simulacion.ACCION_VALOR]
		var mas := {"variante": 1000 * dios + 100 * cual, "nombre": "poder%d" % cual, "tocar": func() -> void: i.obra.empezar(Simulacion.ORDEN_PODER_DIVINO, i.eleccion.ids, cual, alcance)}
		n.de_accion(g, a, mas)
	if n.acciones.has(Simulacion.ORDEN_AVISAR_DESERCION):
		var a: PackedInt32Array = n.acciones[Simulacion.ORDEN_AVISAR_DESERCION][0]
		n.de_accion(g, a, {"variante": 1000 if a[Simulacion.ACCION_VALOR] else 0, "prendido": a[Simulacion.ACCION_VALOR] == 1})
	n.si_hay(g, Simulacion.ORDEN_DEJAR_DE_ESPIAR)
	if n.acciones.has(Simulacion.ORDEN_DESEMBARCAR):
		var a: PackedInt32Array = n.acciones[Simulacion.ORDEN_DESEMBARCAR][0]
		n.de_accion(g, a, {"motivo": i.sim.texto("a_la_costa") if a[Simulacion.ACCION_VALOR] else n.motivo_de(Simulacion.ORDEN_DESEMBARCAR, Simulacion.MOTIVO_FALTA_GENTE)}
				if a[Simulacion.ACCION_MOTIVO] == Simulacion.MOTIVO_NO_CORRESPONDE else {})
	if n.acciones.has(Simulacion.ORDEN_COMERCIO_AUTOMATICO):
		var a: PackedInt32Array = n.acciones[Simulacion.ORDEN_COMERCIO_AUTOMATICO][0]
		n.de_accion(g, a, {"prendido": a[Simulacion.ACCION_VALOR] == 1})
	n.si_hay(g, Simulacion.ORDEN_DESBANDAR)
	g.terminar()

	if i.eleccion.ids.size() > 1:
		_grupo(n, p)

	if n.acciones.has(Simulacion.ORDEN_DISFRAZAR):
		_disfraz(n, p)
	if n.acciones.has(Simulacion.ORDEN_DESEMBARCAR):      # como en el 2D, primero la gente
		_a_bordo(n, p, recno)
	if n.acciones.has(Simulacion.ORDEN_PARADA):
		_paradas(n, p, recno)
	_carga(n, p, recno)


## La caravana o el barco que está de paso por una de sus paradas: no recibe órdenes hasta que sale, pero se ve por dónde va y qué lleva
static func de_paso(n: PanelInterfaz, p: PiezasInterfaz, u: PackedInt32Array) -> void:
	var i := n.i
	var recno := u[Simulacion.UNIDAD_RECNO]
	n.encabezar(p, i.sim.nombre("u", recno), "", u[Simulacion.UNIDAD_REINO], n.retrato(u[Simulacion.UNIDAD_TIPO], Gente.aspecto(u, 0)),
			RetratosInterfaz.vivo(u[Simulacion.UNIDAD_TIPO], Gente.aspecto(u, 0)))
	n.vida(p, u[Simulacion.UNIDAD_VIDA], u[Simulacion.UNIDAD_VIDA_MAX])
	p.texto("de_paso", i.sim.texto("de_paso"), TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var hechas := i.sim.paradas(recno)
	for k in range(0, hechas.size(), Simulacion.PARADA_CAMPOS):
		var cual := hechas[k + Simulacion.PARADA_CUAL]
		p.linea("linea_parada%d" % cual)
		_donde_para(n, p, cual, hechas[k + Simulacion.PARADA_EDIFICIO], hechas[k + Simulacion.PARADA_PROXIMA] == 1)
	_carga(n, p, recno)


# Si vendieron el edificio, la parada sigue anotada hasta que la partida avanza: en pausa, que se sepa
static func _donde_para(n: PanelInterfaz, p: PiezasInterfaz, cual: int, edificio: int, proxima: bool) -> void:
	p.fila("parada%d" % cual, n.i.sim.texto("parada%d" % cual), n.i.sim.nombre("e", edificio) if edificio else n.i.sim.nombre("v", Simulacion.MOTIVO_NO_ESTA),
			TemaInterfaz.ROJO if not edificio else TemaInterfaz.ORO if proxima else TemaInterfaz.LETRA)


# "Unidades: 12", y cuántas de cada cosa
static func _grupo(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	p.texto("cuantas", "%s: %d" % [i.sim.texto("unidades"), i.eleccion.ids.size()], TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var cuenta := {}
	var u := i.indice.unidades
	for id in i.eleccion.ids:
		if i.indice.esta(id):
			var f := i.indice.fila(id)
			var r := u[f + Simulacion.UNIDAD_RECNO]
			var que := i.sim.nombre("k", r)
			que = que if que else i.sim.nombre("t", u[f + Simulacion.UNIDAD_TIPO])
			var c: Array = cuenta.get_or_add(que, [0, 0.0])
			c[0] += 1
			c[1] += float(u[f + Simulacion.UNIDAD_VIDA]) / maxf(u[f + Simulacion.UNIDAD_VIDA_MAX], 1.0)
	for que: String in cuenta:
		p.barra("clase_" + que, cuenta[que][1] / cuenta[que][0], "%s: %d" % [que, cuenta[que][0]], TemaInterfaz.de_vida(cuenta[que][1] / cuenta[que][0]))
	p.texto("etnias_elegidas", GenteInterfaz.cuantos(i, i.eleccion.ids.filter(i.indice.esta).map(func(id: int) -> int: return GenteInterfaz.etnia(i, i.indice.fila(id)))), TemaInterfaz.CHICA, TemaInterfaz.LETRA_SUAVE)      # abajo no hay botones: si son muchas, más renglones


static func _construir(n: PanelInterfaz, p: PiezasInterfaz, id: int) -> void:
	var i := n.i
	p.texto("titulo", i.sim.nombre("b", Simulacion.ORDEN_CONSTRUIR).get_slice("\n", 0), TemaInterfaz.GRANDE, TemaInterfaz.LETRA, true)
	var renglon := 0
	for f: PackedInt32Array in n.acciones[Simulacion.ORDEN_CONSTRUIR]:
		var tipo := f[Simulacion.ACCION_DATO2]
		var raza := i.indice.unidades[i.indice.fila(id) + Simulacion.UNIDAD_RAZA] if tipo == PanelEdificio.SEDE else 0      # cada una tiene la suya
		n.de_accion(p, f, {"texto": i.sim.nombre("f", tipo), "dibujo": i.dibujo("f", tipo, raza), "lado": Vector2(50, 42),
				"ayuda": "%s\n%s\n\n%s" % [i.sim.nombre("f", tipo), i.sim.nombre("F", tipo + 100 * raza), i.sim.texto("costo").replace("%s", TemaInterfaz.plata(f[Simulacion.ACCION_COSTO]))],
				"tocar": func() -> void:
					n.submenu = ""
					n.ensuciar()
					i.obra.empezar(Simulacion.ORDEN_CONSTRUIR, [id], tipo)}.merged(n.marca(renglon)))
		renglon += 1
	n.volver(p)


static func _disfraz(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	p.texto("disfraz", i.sim.texto("disfraz"), TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)
	var g := p.grupo("disfraces", 7)
	for f: PackedInt32Array in n.acciones[Simulacion.ORDEN_DISFRAZAR]:
		var reino := f[Simulacion.ACCION_DATO1]
		var nombre := i.nombre_de_reino(reino)
		if f[Simulacion.ACCION_MOTIVO]:
			nombre += "\n" + i.sim.nombre("v", f[Simulacion.ACCION_MOTIVO])
		n.de_accion(g, f, {"texto": "", "dibujo": i.mancha(i.indice.color(reino)), "lado": Vector2(20, 20), "ayuda": nombre, "motivo_a_la_vista": false,
				"prendido": f[Simulacion.ACCION_VALOR] == reino})
	g.terminar()


# Las tres paradas de una caravana o un barco: dónde, qué carga ahí, y cambiarla
static func _paradas(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	var hechas := i.sim.paradas(recno)
	for f: PackedInt32Array in n.acciones[Simulacion.ORDEN_PARADA]:
		var cual := f[Simulacion.ACCION_DATO2]
		var k := (cual - 1) * Simulacion.PARADA_CAMPOS
		var hay := k < hechas.size()
		var edificio := hechas[k + Simulacion.PARADA_EDIFICIO] if hay else 0
		p.linea("linea_parada%d" % cual)
		if hay:
			_donde_para(n, p, cual, edificio, hechas[k + Simulacion.PARADA_PROXIMA] == 1)
			hay = edificio > 0
		else:
			p.fila("parada%d" % cual, i.sim.texto("parada%d" % cual), "")
		var g := p.grupo("de_parada%d" % cual, 0)
		var chico := {"alto": ALTO_PARADA, "letra": TemaInterfaz.CHICA}
		n.de_accion(g, f, {"texto": i.sim.texto("fijar_parada"), "tocar": func() -> void: i.obra.empezar(Simulacion.ORDEN_PARADA, i.eleccion.ids, cual)}.merged(chico))
		if hay:
			n.suelto(g, "ver%d" % cual, i.sim.texto("ver_parada"), func() -> void: i.ir_a(i.indice.id_de("e", edificio)), chico)
			for q: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_QUITAR_PARADA, []):
				if q[Simulacion.ACCION_DATO2] == cual:
					n.de_accion(g, q, {"texto": i.sim.texto("quitar_parada")}.merged(chico))
		g.terminar()
		for b: BotonInterfaz in g.caja.get_children():      # cada uno, el ancho de lo que dice: si no, en esperanto hacen falta dos renglones
			b.size_flags_stretch_ratio = b.ancho_de_lo_que_dice()
		if hay:
			_que_carga(n, p, recno, hechas.slice(k, k + Simulacion.PARADA_CAMPOS))


# Como en el 2D, sólo lo que esa parada tiene, y "lo que haya" y "nada" si hay más de una cosa. Si no tiene nada, el juego vuelve solo a "nada":
# en lugar de los botones, y del mismo alto, lo dice; y si acaba de pasar, también un cartel
static func _que_carga(n: PanelInterfaz, p: PiezasInterfaz, recno: int, parada: PackedInt32Array) -> void:
	var i := n.i
	var cual := parada[Simulacion.PARADA_CUAL]
	var hay := parada[Simulacion.PARADA_HAY]
	var clave := "%d_%d_%d" % [recno, cual, parada[Simulacion.PARADA_EDIFICIO]]
	const NADA := 1 << (BIENES + 1)
	var cargaba: int = n.cargaba.get(clave, NADA)      # si es la primera vez que se la ve, no se sabe: no se avisa
	n.cargaba[clave] = parada[Simulacion.PARADA_BIENES]
	if not hay:
		var l := p.texto("vacia%d" % cual, i.sim.texto("nada_que_cargar"), TemaInterfaz.CHICA, TemaInterfaz.ORO)
		l.custom_minimum_size.y = ALTO_CARGA
		if cargaba != NADA and parada[Simulacion.PARADA_BIENES] == NADA:
			i.avisar("%s: %s" % [i.sim.nombre("e", parada[Simulacion.PARADA_EDIFICIO]), i.sim.texto("nada_que_cargar")])
		return
	var varios := hay & (hay - 1) != 0
	var g := p.grupo("carga%d" % cual, BIENES + 2, 3)
	for f: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_CARGAR_EN_PARADA, []):
		if f[Simulacion.ACCION_DATO2] != cual:
			continue
		var bien := f[Simulacion.ACCION_DATO3]
		var es_bien := bien >= 1 and bien <= BIENES
		var que := i.sim.texto("automatico") if bien == 0 else i.sim.texto("nada") if bien > BIENES else i.sim.rotulo(Simulacion.ROTULO_CARGA, bien)
		var esta := varios if bien == 0 or bien > BIENES else hay >> bien & 1 == 1
		var porque := "" if esta else i.sim.texto("uno_solo" if bien == 0 or bien > BIENES else "no_hay_aca")
		n.de_accion(g, f, {"texto": "" if es_bien else i.inicial(bien == 0), "letra": TemaInterfaz.GRANDE, "alto": ALTO_CARGA, "ayuda": i.sim.texto("recoge") + " " + que + ("\n" + porque if porque else ""), "prendido": f[Simulacion.ACCION_VALOR] == 1, "motivo": porque,
				"dibujo": i.dibujo("g", bien) if es_bien else null, "lado": Vector2(27, 27), "motivo_a_la_vista": false})
	g.terminar()


static func _carga(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	var d := i.sim.datos("u", recno)
	var g: PiezasInterfaz = null
	for k in range(0, d.size(), Simulacion.DATO_CAMPOS):
		if d[k + Simulacion.DATO_CUAL] != Simulacion.ROTULO_CARGA:
			continue
		if g == null:
			p.linea("linea_carga")
			p.texto("bienes", i.sim.texto("bienes"), TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)
			g = p.grupo("bienes_g", 3)
		var bien := d[k + Simulacion.DATO_DE]
		g.boton("bien%d" % bien, {"texto": str(d[k + Simulacion.DATO_VALOR]), "alto": ALTO_PARADA, "dibujo": i.dibujo("g", bien), "lado": Vector2(26, 26), "ayuda": i.sim.rotulo(Simulacion.ROTULO_CARGA, bien)})
	if g:
		g.terminar()


static func _a_bordo(n: PanelInterfaz, p: PiezasInterfaz, recno: int) -> void:
	var i := n.i
	var l := i.sim.a_bordo("u", recno)      # con su vida, como en el 2D
	p.texto("a_bordo", "%s: %d" % [i.sim.texto("unidades"), l.size() / Simulacion.ABORDO_CAMPOS], TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)
	var g := p.grupo("gente", 4)
	for f: PackedInt32Array in n.acciones.get(Simulacion.ORDEN_DESEMBARCAR_A_UNO, []):
		var k := (f[Simulacion.ACCION_DATO2] - 1) * Simulacion.ABORDO_CAMPOS
		n.de_accion(g, f, {"dibujo": n.retrato(l[k + Simulacion.ABORDO_TIPO], Gente.cargo(l[k + Simulacion.ABORDO_RANGO], l[k + Simulacion.ABORDO_OFICIO])), "lado": Vector2(34, 28),
				"ayuda": "%s\n%s %d\n%s %d" % [_pasajero(i, l, k), i.sim.texto("vida"), l[k + Simulacion.ABORDO_VIDA],
				i.sim.rotulo(Simulacion.ROTULO_COMBATE, 0), l[k + Simulacion.ABORDO_COMBATE]], "motivo_a_la_vista": false,
				"motivo": i.sim.texto("a_la_costa") if f[Simulacion.ACCION_MOTIVO] == Simulacion.MOTIVO_NO_CORRESPONDE else n.motivo_de(Simulacion.ORDEN_DESEMBARCAR_A_UNO, f[Simulacion.ACCION_MOTIVO])}
				.merged(GenteInterfaz.numero(l[k + Simulacion.ABORDO_VIDA])))
	g.terminar()
	GenteInterfaz.renglon(p, i, "etnias_a_bordo", range(0, l.size(), Simulacion.ABORDO_CAMPOS).map(func(k: int) -> int: return l[k + Simulacion.ABORDO_RAZA]))


static func _pasajero(i: Interfaz3D, l: PackedInt32Array, k: int) -> String:
	return GenteInterfaz.adentro(i, l[k + Simulacion.ABORDO_TIPO], l[k + Simulacion.ABORDO_RAZA], l[k + Simulacion.ABORDO_RANGO], l[k + Simulacion.ABORDO_OFICIO])
