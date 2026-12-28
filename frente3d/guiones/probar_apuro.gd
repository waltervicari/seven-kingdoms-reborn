# Clics apurados (G-107), con el mouse y el reloj de verdad: el segundo de dos seguidos no gasta en otro que quedó abajo del mouse solo, uno que llega justo cuando
# cambió tampoco, y dos a propósito en lo mismo valen los dos.
# La corre probar_mouse.gd con --solo=apuro: ./sk probar jugar3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const PUEBLO := 32
const POSADA := 50
const FUERTE := 44

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D
var sim: Simulacion


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i
	sim = m.sim


func correr() -> void:
	await m.con_tamano()
	var ejemplo := p.archivo
	for caso: Array in [[3, 200], [12, 360], [24, 430], [9, 583]]:
		await _abrir(ejemplo)
		await _dos_en_la_posada(caso[0], caso[1])
	await _abrir(ejemplo)
	await _se_lo_llevan()
	await _abrir(ejemplo)
	await _se_lo_llevan(true)
	await _abrir(ejemplo)
	await _los_honores()
	await _abrir(ejemplo)
	_las_propuestas()
	await _a_proposito()


func _abrir(ruta: String) -> void:
	await p.elegir({"partida": ruta})
	p.pasos_por_cuadro = 1
	await m._cuadros(4)


func _pasan(ms: int) -> void:
	var hasta := Time.get_ticks_msec() + ms
	while Time.get_ticks_msec() < hasta:
		await m._cuadros(1)


# Como un clic, pero sin mover el mouse ni esperar
func _apretar(donde: Vector2) -> void:
	await m._boton(donde, MOUSE_BUTTON_LEFT, true)
	await m._boton(donde, MOUSE_BUTTON_LEFT, false)


func _gente() -> Array:            # sin el lugar, que cambia cuando alguien se va
	return m.filas(sim.contratables(POSADA), Simulacion.CONTRATABLE_CAMPOS).map(func(c: PackedInt32Array) -> PackedInt32Array: return c.slice(1))


func _faltan(antes: Array) -> int:
	var quedan := _gente()
	return antes.filter(func(q: PackedInt32Array) -> bool: return not q in quedan).size()


# El mouse va hasta el botón y se queda. Devuelve dónde
func _encima(b: Control) -> Vector2:
	await m._traer(b)
	var donde := b.get_global_rect().get_center()
	await m.mover(donde)
	await _pasan(BotonInterfaz.APURO + 50)
	return donde


func _dos_en_la_posada(velocidad: int, ms: int) -> void:
	await m._tocar("e", POSADA)
	await m._pausa(true)
	await m._cuadros(12)
	var antes := _gente()
	var b: Control = m.buscar("%d:" % Simulacion.ORDEN_CONTRATAR)
	if not m.comprobar(b != null and antes.size() > 1, "hay dos a quienes contratar"):
		return
	var donde := await _encima(b)
	p.poner_velocidad(velocidad)
	await _apretar(donde)
	await _pasan(ms)
	await _apretar(donde)
	await m._cuadros(30)
	m.comprobar(_faltan(antes) == 1, "dos clics en «Contratar», a %d ms y a velocidad %d: se contrató a %d" % [ms, velocidad, _faltan(antes)])


# Otro se lleva al elegido con el mouse quieto sobre «Contratar», y el panel pasa al que sigue: justo antes del clic, o entre apretar y soltar
func _se_lo_llevan(apretado := false) -> void:
	await m._tocar("e", POSADA)
	await m._pausa(true)
	await m._cuadros(12)
	var antes := _gente()
	var donde := await _encima(m.buscar("%d:" % Simulacion.ORDEN_CONTRATAR))
	var era: PackedInt32Array = i.panel.contratable
	if apretado:
		await m._boton(donde, MOUSE_BUTTON_LEFT, true)
	p.poner_velocidad(9)                   # en pausa no se va nadie
	var motivo := sim.ordenar(Simulacion.ORDEN_CONTRATAR, PackedInt32Array(), PackedInt32Array([POSADA, era[Simulacion.CONTRATABLE_CUAL]]))
	i.panel.ensuciar()
	var hasta := Time.get_ticks_msec() + 3000
	while i.panel.contratable == era and Time.get_ticks_msec() < hasta:
		await m._cuadros(1)
	await m._cuadros(2)
	m.comprobar(i.panel.contratable != era and _faltan(antes) == 1, "se fue el elegido, y abajo del mouse quedó otro (%d)" % motivo)
	if apretado:
		await m._boton(donde, MOUSE_BUTTON_LEFT, false)
	else:
		await _apretar(donde)
	await m._cuadros(12)
	m.comprobar(_faltan(antes) == 1, "un clic %s no se lleva al otro" % ("que ya estaba apretado" if apretado else "en ese momento"))
	await _pasan(BotonInterfaz.APURO + 50)
	await _apretar(donde)
	await m._cuadros(12)
	m.comprobar(_faltan(antes) == 2, "y uno después, con calma, sí")


# Honores a uno que está adentro, y sale: el que queda en su lugar no los recibe
func _los_honores() -> void:
	await m._tocar("e", FUERTE)
	await m._pausa(true)
	await m._cuadros(12)
	await m.apretar("trabajador1", "elegir a uno")
	await m._cuadros(12)
	var b: BotonInterfaz = m.buscar("%d:%d,1" % [Simulacion.ORDEN_PREMIAR_EN_EDIFICIO, FUERTE])
	if not m.comprobar(b != null and not b.disabled, "se le pueden dar honores"):
		return
	var plata := func() -> int: return sim.reinos()[i.indice.propio + Simulacion.REINO_CAJA]
	var donde := await _encima(b)
	var tenia: int = plata.call()
	await _apretar(donde)
	await _pasan(150)
	await _apretar(donde)
	await m._cuadros(12)
	var uno: int = tenia - plata.call()
	m.comprobar(uno == 60, "dos clics en «Honores», a la misma persona, valen los dos: $%d" % uno)
	var quien := b._quien()
	p.poner_velocidad(9)
	var motivo := 0
	var hasta := Time.get_ticks_msec() + 4000
	while is_instance_valid(b) and b._quien() == quien and motivo == 0 and Time.get_ticks_msec() < hasta:      # hasta que el que queda sea distinto
		motivo = sim.ordenar(Simulacion.ORDEN_SACAR_TRABAJADOR, PackedInt32Array(), PackedInt32Array([FUERTE, 1]))
		i.panel.ensuciar()
		await _pasan(150)
	p.poner_velocidad(0)
	tenia = plata.call()
	if m.comprobar(is_instance_valid(b) and b._quien() != quien, "salió, y en su lugar quedó otra persona (%d)" % motivo):
		await _apretar(donde)
		await m._cuadros(12)
		m.comprobar(plata.call() == tenia, "a la que no se eligió no le llegan")


# Aceptar una propuesta puede costar plata, y al contestarla la de abajo ocupa su lugar
func _las_propuestas() -> void:
	var hay := i.avisos.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b is BotonInterfaz and b.is_visible_in_tree() and b.clave.begins_with("contestar"))
	m.comprobar(hay.size() >= 2 and hay.all(func(b: BotonInterfaz) -> bool: return b._cuida and b._sobre != null), "contestar una propuesta también se cuida: %d botones" % hay.size())


func _a_proposito() -> void:
	await m._tocar("p", PUEBLO)
	await m._pausa(true)
	await m._cuadros(12)
	await m.apretar("entrenar", "entrenar")
	await m._cuadros(12)
	var donde := await _encima(m.buscar("%d:%d,%d" % [Simulacion.ORDEN_ENTRENAR, PUEBLO, m.CONSTRUCCION]))
	var en_cola := func() -> int: return sim.cola("p", PUEBLO).size() / Simulacion.ENCOLA_CAMPOS
	var habia: int = en_cola.call()
	await _apretar(donde)
	await _pasan(120)
	await _apretar(donde)
	await m._cuadros(12)
	m.comprobar(en_cola.call() == habia + 2, "dos clics seguidos en «Entrenar» suman dos: de %d a %d" % [habia, en_cola.call()])
	# y en lo que fabrica: el primer edificio propio que sepa
	var hay: Array = m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return e[Simulacion.EDIFICIO_PROPIO] == 1 and sim.puedo(Simulacion.ORDEN_FABRICAR, PackedInt32Array(), PackedInt32Array([e[Simulacion.EDIFICIO_RECNO], 0, 1])) != Simulacion.MOTIVO_NO_CORRESPONDE)
	for e: PackedInt32Array in hay:
		await m._tocar("e", e[Simulacion.EDIFICIO_RECNO])
		await m._cuadros(12)
		if m.buscar("fabricar") == null or (m.buscar("fabricar") as Button).disabled:
			continue
		await m.apretar("fabricar", "fabricar")
		await m._cuadros(12)
		var fila: BotonInterfaz = m.buscar("%d:" % Simulacion.ORDEN_FABRICAR)
		if fila == null:
			continue
		var clave := fila.clave
		var van := func() -> int:
			for f: PackedInt32Array in i.panel.acciones[Simulacion.ORDEN_FABRICAR]:
				if clave.begins_with("%d:%d,%d" % [Simulacion.ORDEN_FABRICAR, f[Simulacion.ACCION_DATO1], f[Simulacion.ACCION_DATO2]]):
					return f[Simulacion.ACCION_VALOR]
			return -1
		donde = await _encima(fila)
		var eran: int = van.call()
		await _apretar(donde)
		await _pasan(120)
		await _apretar(donde)
		await _pasan(300)
		m.comprobar(van.call() == eran + 2, "y en «%s», también: de %d a %d" % [fila._texto.text, eran, van.call()])
		fila = m.buscar(clave)
		m.comprobar(fila._cuantos.text == "× %d" % van.call() and fila._extra.text == TemaInterfaz.plata(int(fila._extra.text.replace("$", "").replace(".", ""))), "los que esperan van aparte del precio: «%s» y «%s»" % [fila._extra.text, fila._cuantos.text])
		await m._guardar("apuro-la-cola")
		return
	m.comprobar(false, "no hay dónde fabricar")
