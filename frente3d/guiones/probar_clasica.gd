# «Vista clásica» (G-105): con el botón de verdad, la partida va al juego original en 2D y vuelve, varias veces; y las que salen mal. El 2D es el de verdad, con su ventana en la
# misma pantalla virtual; lo abre un guión de ./sk probar clasica (SK_CLASICO), que lee en "modo" qué le toca hacer. Que la partida quede idéntica lo compara ./sk, con FIN.SAV.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

const PASOS := 300
const EN_2D := 300              # los que da el guión en el modo "cuadros"
const VUELTAS := 3

@onready var p := get_parent() as Partida3D
@onready var i := p.interfaz
@onready var m := i.menu
@onready var carpeta: String = p.argumentos.carpeta
var bien := true
var hecho: Array[String] = []
var idas := []
var vueltas := []


func _ready() -> void:
	p.pasos_por_cuadro = 20
	var corta: bool = p.argumentos.has("corta")      # en otro idioma: una vuelta, y lo que se ve
	var copias := 0
	for k in 1 if corta else VUELTAS:
		await _jugar()
		var antes := p.sim.estado()
		var ancho := 30.0 + k * 6.0
		p.camara.mirar(p.camara.blanco.x + 3.0, p.camara.blanco.y, ancho, 0.0, 0.5)
		var mira := p._mira()
		var blanco := p.camara.blanco
		var elegido := _elegir(["p", "u", "e"][k])
		_un_caido()
		await _ir("cuadros")
		var e := p.sim.estado()
		comprobar(e.cuadro - p.pasos == antes.cuadro + EN_2D and e.semilla == antes.semilla and not m.visible, "vuelta %d: sale en el cuadro %d y vuelve en el %d, sin menú" % [k + 1, antes.cuadro, e.cuadro - p.pasos])
		comprobar(p._mira() == mira and is_equal_approx(p.camara.ancho, ancho) and is_equal_approx(p.camara.giro, 0.5), "y la cámara quedó donde estaba: %s, %s" % [mira, p._mira()])
		comprobar(p.camara.blanco.is_equal_approx(blanco), "en el mismo punto, y no en el medio del casillero: %s, %s" % [blanco, p.camara.blanco])
		var queda: Array = elegido.filter(func(q: Array) -> bool: return i.indice.id_de(["p", "u", "e"][k], q[0]) != 0)
		comprobar(elegido.size() > 0 and queda.size() > 0 and i.eleccion.clase == ["p", "u", "e"][k] and i.eleccion.ids.size() >= queda.size() - 1 and i.eleccion.ids.size() <= elegido.size(), "sigue elegido lo que estaba: %d, y eran %d" % [i.eleccion.ids.size(), elegido.size()])
		_el_caido()
		comprobar(p.velocidad == 99 and i.idioma == p.argumentos.idioma, "con la misma velocidad y el mismo idioma")
		copias = maxi(copias, p.clasica.pendientes().size())      # si entretanto se guardó sola, ya no hace falta y no está
		comprobar(_en_cargar() == 0, "mientras se juega esa partida, su copia no figura en «Cargar»")
		idas.append(p.clasica.tardo.ida)
		vueltas.append(p.clasica.tardo.vuelta)
	comprobar(corta or copias == 1, "pero está, por si el programa se corta")
	await _jugar()
	var fin := p.sim.estado()
	comprobar(p.sim.traspasar(carpeta.path_join("FIN.SAV"), p._mira()), "queda guardada para compararla")

	# en pausa va en pausa
	p.poner_velocidad(12)
	p.poner_velocidad(0)
	i.lluvia._mojar(0.75)
	p.entidades.cielo.trueno._tormenta = 40
	p.entidades.cielo.trueno._nublado = 1.0
	for modo: String in ["tecla", "menu"]:
		await _ir(modo)
		comprobar(p.sim.estado().cuadro == fin.cuadro and p.velocidad == 0 and p._antes_de_pausa == 12, "en pausa va y vuelve en pausa, con %s del 2D" % {"tecla": "F12", "menu": "el botón del menú"}[modo])
		comprobar(is_equal_approx(i.lluvia.mojado, maxf(0.75, minf(p.sim.estado().lluvia / 5.0, 1.0))) and p.entidades.cielo.trueno._nublado == 1.0, "y con el suelo mojado y la tormenta como estaban: %f, %f" % [i.lluvia.mojado, p.entidades.cielo.trueno._nublado])
	p.poner_velocidad(24)          # a toda velocidad entrarían miles de cuadros, y quien no juega pierde

	# cerrar la ventana del 2D es volver
	if not corta:
		await _ir("cerrar")
		comprobar(p.sim.estado().cuadro > fin.cuadro and not m.visible, "cerrar la ventana del 2D vuelve al 3D en ese punto")

	# lo que sale mal
	m.abrir()
	await _cuadros(2)
	var ahora: int = p.sim.estado().cuadro
	var quedan := _quedan()
	await _ir("no_abre")
	comprobar(p.sim.estado().cuadro == ahora and p.sigue and m.hoja == "principal" and m._aviso == p.sim.texto("clasica_no_abrio") and _quedan() == quedan, "si el 2D no abre, sigue en el 3D, y lo dice")
	await _foto("no_abre")
	await _sin_el_2d(8)
	OS.set_environment("SK_CLASICO", p.argumentos.clasico)
	if not corta:
		await _lo_demas(ahora)
	await _lo_ultimo(corta, fin)


# Si el 2D no vino con el juego, el menú no lo ofrece, y no se dice nada
func _sin_el_2d(botones: int) -> void:
	OS.set_environment("SK_CLASICO", carpeta.path_join("nada"))
	m.abrir()
	await _cuadros(3)
	var a_la_vista := m.piedra.find_children("*", "Button", false, false).filter(func(b: Node) -> bool: return b.is_visible_in_tree())
	comprobar(not a_la_vista.any(func(b: Node) -> bool: return b.name == "clasica") and m._aviso == "" and (botones == 0 or a_la_vista.size() == botones), "sin el 2D, el menú «%s» no lo ofrece: %d botones, «%s»" % [m.hoja, a_la_vista.size(), m._aviso])
	await _foto("sin_2d-" + m.hoja)
	OS.set_environment("SK_CLASICO", p.argumentos.clasico)


# Lo que no depende del idioma
func _lo_demas(ahora: int) -> void:
	p.poner_velocidad(80)          # a 99 entrarían miles de cuadros, y quien no juega pierde
	await _ir("matar")
	comprobar(p.sim.estado().cuadro > ahora and p.sigue and m._aviso == p.sim.texto("clasica_se_corto"), "si el 2D se corta, sigue desde lo último que guardó solo: del cuadro %d al %d" % [ahora, p.sim.estado().cuadro])
	comprobar(_quedan() == 1, "y esa copia queda hasta que se guarde")
	comprobar(p.guardar(carpeta.path_join("MIA.SAV"), true) and _quedan() == 0, "al guardar, la copia se borra")

	# lo que vuelve está dañado, o se corta sin haber guardado nada: dice qué pasó y desde dónde sigue, y en «Cargar» queda la última que se puede abrir
	for caso: Array in [["danada_sola", "clasica_vino_mala", "SOLA.SAV"], ["danada", "clasica_vino_mala_ida", "IDA.SAV"], ["matar_ya", "clasica_se_corto_ida", ""]]:
		p.poner_velocidad(80 if caso[0] == "danada_sola" else 12)
		ahora = p.sim.estado().cuadro
		await _ir(caso[0])
		var lista := p.clasica.pendientes()
		var donde: int = p.sim.estado().cuadro
		comprobar(p.sigue and m._aviso == p.sim.texto(caso[1]) and (donde > ahora if caso[2] == "SOLA.SAV" else donde == ahora) and "".join(lista).get_file() == caso[2], "%s: del cuadro %d sigue en el %d, y en «Cargar» está «%s»: %s" % [caso[0], ahora, donde, "".join(lista).get_file(), m._aviso])
		await _foto(caso[0])
		for ruta in lista:
			VistaClasica._borrar(ruta.get_base_dir())
		comprobar(_quedan() == 0, "%s: no queda nada más" % caso[0])
	p.clasica.olvidar()

	# sin lugar en el disco para la vuelta: el 2D lo dice y no se cierra
	p.poner_velocidad(12)
	ahora = p.sim.estado().cuadro
	await _ir("lleno")
	var dejo := FileAccess.get_file_as_string(carpeta.path_join("lleno-queda"))
	comprobar(FileAccess.file_exists(carpeta.path_join("lleno-sigue")) and not dejo.contains("VUELTA") and not dejo.contains("NUEVA"), "sin lugar en el disco, el 2D sigue abierto y no deja nada a medias: %s" % " ".join(dejo.split("\n", false)))
	comprobar(p.sim.estado().cuadro > ahora and p.sigue and not m.visible, "y cuando hay lugar, vuelve")

	# otro 3D mientras tanto: ni la espera ni la toma, salvo que el primero ya no esté
	await _ir("otro")
	comprobar(FileAccess.get_file_as_string(carpeta.path_join("otro-dice")) == "1 0 0\n2 1 1\n", "con el 2D abierto, un segundo 3D no toma la partida; si el primero ya no está, sí: %s" % FileAccess.get_file_as_string(carpeta.path_join("otro-dice")).replace("\n", "; "))
	comprobar(p.sigue and not m.visible, "y vuelve al primero")
	_cortadas()

	# retirarse y cerrar la ventana en las pantallas del final
	var antes := _quedan()
	await _ir("retira")
	comprobar(not p.hay_partida and m.hoja == "portada" and _quedan() == antes, "retirarse en el 2D y cerrar la ventana en el final termina la partida")

	# una lección, en la página en la que iba, y la que juega sola la computadora
	comprobar(p.empezar({"leccion": p.sim.lecciones().get_slice("\t", 0), "config": carpeta}, 0), "empieza la primera lección")
	i.leccion.pasar(2)
	var va := p.sim.leccion()
	p.poner_velocidad(12)
	await _ir("tecla")
	comprobar(p.sim.leccion() == va and i.leccion.pagina == 2 and p.pasos < 100 and p.sigue, "la lección vuelve en su página: %s, %s" % [va, p.sim.leccion()])
	comprobar(p.empezar({"modo": "demo", "semilla": 99, "reinos": 7, "dificultad": 4, "config": carpeta}, 0), "empieza una que juega sola la computadora")
	p.poner_velocidad(12)
	await _ir("tecla")
	comprobar(i.indice.jugador == 0 and p.sigue and p.sim.estado().cuadro > p.pasos and not m.visible, "y vuelve más adelante, sin jugador")

	# una grande: cuánto tarda
	comprobar(p.empezar({"partida": p.argumentos.grande, "config": carpeta}, 0), "empieza una partida grande")
	p.poner_velocidad(12)
	await _ir("tecla")
	comprobar(p.sigue and p.sim.estado().cuadro > p.pasos, "la grande vuelve")
	p.clasica.ya_se_guardo()
	idas.append(p.clasica.tardo.ida)
	vueltas.append(p.clasica.tardo.vuelta)


# Se cortaron los dos antes de que el 2D guardara nada: queda la de la ida
func _cortadas() -> void:
	var una := carpeta.path_join("traspaso/1-1")
	DirAccess.make_dir_recursive_absolute(una)
	p.sim.traspasar(una.path_join("IDA.SAV"), p._mira())
	var suya := una.path_join("IDA.SAV")
	for caso: Array in [["frente 1 1\n", "proceso 1\n", true], ["frente 1 1\n", "", true], [VistaClasica._quien_soy(), "", false], [VistaClasica._quien_soy(), "proceso 1\n", true],
			["frente 99999999 no\n", "", true]]:      # la última, donde no se puede saber si sigue abierto
		FileAccess.open(una.path_join("IDA.TXT"), FileAccess.WRITE).store_string(caso[0])
		if caso[1]:
			FileAccess.open(una.path_join("ABIERTA.TXT"), FileAccess.WRITE).store_string(caso[1])
		else:
			DirAccess.remove_absolute(una.path_join("ABIERTA.TXT"))
		var esta := m._guardadas().any(func(a: Array) -> bool: return a[1] == suya)
		comprobar(esta == caso[2], "la de la ida, con %s: %s en «Cargar»" % [" ".join((caso[0] + caso[1]).split("\n", false)), "está" if esta else "no está"])
	VistaClasica._borrar(una)


func _lo_ultimo(corta: bool, fin: Dictionary) -> void:
	# lo que se lee si se mira esta ventana mientras tanto
	m.abrir()
	m.empieza = true
	m.avisar(p.sim.texto("clasica_abierta"))
	await _cuadros(3)
	await _foto("mientras")
	m.empieza = false

	# desde la portada
	p.dejar()
	var quedan := _quedan()             # las que se dejaron sin guardar
	comprobar(corta or quedan == 3 and _en_cargar() == 3, "las tres que se dejaron sin guardar están en «Cargar»: %d" % quedan)
	m.abrir("cargar")
	await _cuadros(3)
	await _foto("cargar")
	m.abrir()
	await _ir("tecla")
	comprobar(m.hoja == "portada" and not p.hay_partida and _quedan() == quedan, "de la portada al menú principal del 2D, y de vuelta a la portada")
	await _foto("portada")
	await _sin_el_2d(0)
	m.abrir()
	for caso: Array in [] if corta else [["matar_ya", "clasica_se_corto_nada"], ["danada_portada", "clasica_vino_mala_nada"]]:
		await _ir(caso[0])
		comprobar(m.hoja == "portada" and not p.hay_partida and m._aviso == p.sim.texto(caso[1]), "%s, desde la portada: %s" % [caso[0], m._aviso])
		await _foto(caso[0] + "-portada")
	for h in hecho:
		print("  ", h)
	print("CLASICA ", JSON.stringify({"bien": bien, "comprobadas": hecho.size(), "cuadro": fin.cuadro, "ida": idas, "vuelta": vueltas}))
	Entidades3D.salir(get_tree(), 0 if bien else 1)


func comprobar(condicion: bool, que: String) -> bool:
	hecho.append(que if condicion else "NO: " + que)
	bien = bien and condicion
	return condicion


# Hasta cinco de los suyos, de esa clase. [[recno, ...]]
func _elegir(clase: String) -> Array:
	var f := i.indice.filas(clase)
	var son: Array[int] = []
	for k in range(0, f.size(), IndiceInterfaz.LARGOS[clase]):
		if i.indice.es_propio(f[k]) and son.size() < (5 if clase == "u" else 1):
			son.append(f[k])
	i.eleccion.elegir(clase, son)
	return p.clasica._lo_elegido()[1] if son else []


# Uno al que le faltan 60 segundos para irse del todo, otro al que le falta 1, y una mancha
func _un_caido() -> void:
	var r := p.entidades.restos
	r.olvidar()
	p.entidades.sangre._manchas.clear()
	var t := p.entidades.gente.tropa(1, 0)
	var donde: Vector2 = load("res://guiones/probar_caidos.gd").new(p, comprobar)._seco()      # en el agua no hay mancha
	for k in 2:
		var d := donde + Vector2(k, 0)
		t.cuantos = 0
		t.poner(0, Transform3D(Basis.IDENTITY, Vector3(d.x, p.mapa.altura(d.x, d.y), d.y)), "morir", 99.0, Color.RED, 0.3, "", 0.0, 0.0, 0.5)
		r.recibir(900001 + k, t, t.ultima_fila(), r.dura - [60.0, 1.0][k])
	t.cuantos = 0
	p.entidades.sangre._manchar(donde, Vector2.DOWN, 0.9, Sangre3D.COLOR_DE[72], 0.5, 60.0, 1.0, 0.0)


# En el 2D pasaron EN_2D pasos, y en el 3D alguno más
func _el_caido() -> void:
	var r := p.entidades.restos
	var esta := r.lista.filter(func(u: Restos3D.Uno) -> bool: return u.id == 900001)
	var falta: float = r.dura - esta[0].edad(Restos3D.reloj) if esta else -1.0
	var toca := 60.0 - EN_2D / Partida3D.NORMAL
	comprobar(falta <= toca + 0.1 and falta > toca - 6.0 and not r.lista.any(func(u: Restos3D.Uno) -> bool: return u.id == 900002), "el cuerpo vuelve con la edad que toca, y el que ya no estaría, no: le quedan %.1f segundos de 60" % falta)
	comprobar(p.entidades.sangre._manchas.any(func(m: Dictionary) -> bool: return absf(m.hasta - p.entidades.sangre.reloj - falta) < 0.5), "y su sangre también")


func _cuadros(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _jugar() -> void:
	m.cerrar()
	p.poner_velocidad(99)
	var hasta := p.pasos + PASOS
	while p.pasos < hasta:
		await get_tree().process_frame
	m.abrir()


func _quedan() -> int:
	return DirAccess.get_directories_at(carpeta.path_join("traspaso")).size()


# Cuántas copias de un traspaso muestra la lista
func _en_cargar() -> int:
	return m._guardadas().filter(func(a: Array) -> bool: return VistaClasica.es_copia(a[1])).size()


# Con el mouse, en el botón del menú
func _ir(modo: String) -> void:
	FileAccess.open(carpeta.path_join("modo"), FileAccess.WRITE).store_string(modo + "\n")
	m.abrir()
	if m.hoja == "portada":      # sin partida, está en las opciones
		m.abrir("opciones")
	await _cuadros(3)
	await _foto("antes-" + modo)
	var donde := (m.piedra.find_child("clasica", false, false) as Control).get_global_rect().get_center() * i.escala
	var mueve := InputEventMouseMotion.new()
	mueve.position = donde
	mueve.global_position = donde
	Input.parse_input_event(mueve)
	await _cuadros(2)
	for apretado: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = apretado
		e.position = donde
		e.global_position = donde
		Input.parse_input_event(e)
		await _cuadros(1)
	comprobar(p.clasica.fuera, "el botón abre el 2D (%s)" % modo)
	while p.clasica.fuera:
		await get_tree().process_frame
	await _cuadros(2)


func _foto(nombre: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(carpeta.path_join("%s-%s.png" % [p.argumentos.idioma, nombre]))
