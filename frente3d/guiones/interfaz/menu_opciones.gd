# Las opciones, en la hoja del 2D (OOPTMENU.cpp): los mismos grupos, en su lugar y con sus nombres. Lo que sólo tiene el 3D va en dos placas a los costados del
# idioma, donde el 2D no tenía nada, y cada una abre su hoja: la calidad gráfica y la pantalla (menu_calidad.gd), y el teclado (menu_teclado.gd). Lo que ahora no
# haría nada no está: la velocidad del juego sin una partida, y la música si no está instalada. «Volver» deja lo que se cambió, y «Cancelar» repone lo de antes.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuOpciones
extends RefCounted

const LOSA := {"radios": Vector2(5, 5), "canto": 3.0, "alto": 0.9, "sombra": 3.5, "tono": Color(1.05, 1.05, 1.05)}
const RAZAS := [6, 3, 7, 2, 5, 1, 4]      # RACE_*, en el orden de race_table
const SIN_TOPE := 31           # donde la perilla de la velocidad vale 99, como en el 2D

var _menu: MenuInterfaz
var _antes := {}


## Al entrar desde el juego o la portada; no al volver de elegir el idioma, la calidad o de mirar las teclas
func abrir(menu: MenuInterfaz) -> void:
	_menu = menu
	var p := menu.i.p
	_antes = {"idioma": menu.i.idioma, "efectos": p.sonido.efectos, "musica": p.sonido.musica, "calidad": p.nitidez.calidad, "completa": p.pantalla.completa(), "teclado": menu.i.teclado.modo,
			"velocidad": p.velocidad, "tras_la_pausa": p._antes_de_pausa, "otras": PreferenciasInterfaz.todas()}


func cancelar() -> void:
	var i := _menu.i
	if i.idioma != _antes.idioma:
		i.poner_idioma(_antes.idioma, true)
	i.p.sonido.poner_volumen(_antes.efectos, _antes.musica)
	i.teclado.poner(_antes.teclado)
	PreferenciasInterfaz.poner(i, _antes.otras)
	_poner_velocidad(_antes.velocidad)
	i.p._antes_de_pausa = _antes.tras_la_pausa
	if i.p.pantalla.completa() != _antes.completa:
		i.p.pantalla.cambiar()
	if i.p.nitidez.calidad != _antes.calidad:
		await i.p.elegir_calidad(_antes.calidad)
	_menu.atras()


func _poner_velocidad(v: int) -> void:
	if v != _menu.i.p.velocidad:       # pedir la pausa dos veces la saca
		_menu.i.p.poner_velocidad(v)


func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	var h := menu.piedra
	var i := menu.i
	var s := i.p.sonido
	var t := menu._t
	h.pared("hoja")
	h.marco()
	h.con_intro = menu.atras
	var con_2d := not menu._en_curso() and VistaClasica.hay()      # en medio de una partida, está en su menú
	var x := [57.0, 177.0, 513.0, 631.0] if con_2d else [98.0, 220.0, 591.0]
	h.losa("de_calidad", Rect2(x[0], 20, 112, 62), LOSA)
	h.boton("calidad", Rect2(x[0] + 8, 33, 96, 34), {"texto": t.call("calidad"), "renglones": 2, "grupo": "costados", "aire": 3.0, "tocar": menu.abrir.bind("calidad")})
	h.losa("de_idioma", Rect2(x[1], 20, 328 if con_2d else 361, 62), LOSA)
	h.boton("globo", Rect2(x[1] + 15, 32, 36, 36), {"forma": "nada", "dibujo": ArteMenus.de("globo"), "tocar": menu.abrir.bind("idioma")})
	h.letra("titulo_idioma", Rect2(x[1] + 61, 32, 82 if con_2d else 104, 36), t.call("idioma"), "solapa", {"renglones": 2, "lado": HORIZONTAL_ALIGNMENT_LEFT})
	h.boton("idioma", Rect2(x[1] + (145 if con_2d else 172), 32, 172, 34), {"texto": MenuInterfaz.IDIOMAS.get(i.idioma, i.idioma), "estilo": "solapa", "tocar": menu.abrir.bind("idioma")})
	h.losa("de_teclado", Rect2(x[2], 20, 112, 62), LOSA)
	h.boton("teclado", Rect2(x[2] + 8, 33, 96, 34), {"texto": t.call("teclado"), "renglones": 2, "grupo": "costados", "aire": 3.0, "tocar": menu.abrir.bind("teclado")})
	if con_2d:
		h.losa("de_clasica", Rect2(x[3], 20, 112, 62), LOSA)
		h.boton("clasica", Rect2(x[3] + 8, 33, 96, 34), {"texto": t.call("vista_clasica"), "renglones": 2, "grupo": "costados", "aire": 3.0, "tocar": i.p.clasica.ir})

	var efectos := func(n: int) -> void:
		s.poner_volumen(n, s.musica)
		s.tocar(Sonido3D.PRENDE)
	if s.hay_musica():
		h.losa("de_sonido", Rect2(57, 96, 686, 115), LOSA)
		_titulo(h, "volumen_efectos", Rect2(65, 116, 191, 34))
		_perilla(h, "volumen_efectos", Vector2(264, 123), {"valor": s.efectos, "mover": efectos}, [[0, "silencio"], [52, "bajo"], [108, "alto"]])
		_titulo(h, "volumen_musica", Rect2(430, 116, 130, 34))
		_perilla(h, "volumen_musica", Vector2(566, 123), {"valor": s.musica, "mover": func(n: int) -> void: s.poner_volumen(s.efectos, n)}, [[0, "silencio"], [52, "bajo"], [108, "alto"]])
		_titulo(h, "tocar_musica", Rect2(65, 162, 112, 34))
		for k in RAZAS.size():
			h.boton("musica%d" % RAZAS[k], Rect2(181 + k * 78, 162, 78, 32), {"texto": t.call("raza%d" % RAZAS[k]), "renglones": 2, "grupo": "botones", "aire": 2.5, "tocar": s.tema.bind(RAZAS[k] + 1)})
	else:
		h.losa("de_sonido", Rect2(57, 121, 686, 64), LOSA)
		_titulo(h, "volumen_efectos", Rect2(194, 138, 191, 34))
		_perilla(h, "volumen_efectos", Vector2(393, 145), {"valor": s.efectos, "mover": efectos}, [[0, "silencio"], [52, "bajo"], [108, "alto"]])

	h.losa("de_ayuda", Rect2(57, 226, 312, 64), LOSA)
	_titulo(h, "ayuda", Rect2(65, 244, 52, 33))
	_elegir(h, "ayuda", Vector2(120, 244), [["ayuda0", 0], ["ayuda1", 1], ["ayuda2", 2]])
	h.losa("de_informes", Rect2(383, 226, 360, 64), LOSA)
	_titulo(h, "fondo_informes", Rect2(391, 244, 175, 33))
	_elegir(h, "informes_opacos", Vector2(572, 244), [["opaco", true], ["transparente", false]])
	h.losa("de_noticias", Rect2(57, 304, 312, 64), LOSA)
	_titulo(h, "mostrar_noticias", Rect2(65, 320, 128, 33))
	_elegir(h, "todas_las_noticias", Vector2(198, 320), [["noticias_todas", true], ["noticias_importantes", false]])
	h.losa("de_insignias", Rect2(383, 304, 360, 64), LOSA)
	_titulo(h, "insignias", Rect2(391, 320, 175, 33))
	_elegir(h, "insignias_siempre", Vector2(572, 320), [["insignias_siempre", true], ["insignias_al_apuntar", false]])

	h.losa("de_velocidades", Rect2(57, 384, 312, 110), LOSA)
	var corre := menu._en_curso()
	if corre:
		_titulo(h, "velocidad", Rect2(65, 402, 127, 34))
		_perilla(h, "velocidad", Vector2(196, 410), {"valor": mini(i.p.velocidad, SIN_TOPE), "hasta": SIN_TOPE, "paso": 1, "salto": 1, "mover": func(n: int) -> void:
			_poner_velocidad(n if n < SIN_TOPE else Partida3D.SIN_LIMITE)}, [[0, "parada"], [48, "lenta"], [108, "rapida"]])
	var y := 454.0 if corre else 432.0
	_titulo(h, "velocidad_mapa", Rect2(65, y - 7, 127, 34))
	_perilla(h, "velocidad_mapa", Vector2(196, y), {"valor": PreferenciasInterfaz.de("velocidad_mapa"), "hasta": 10, "paso": 1, "salto": 1, "mover": func(n: int) -> void:
		PreferenciasInterfaz.poner(i, {"velocidad_mapa": n})}, [[0, "lenta"], [108, "rapida"]])
	h.losa("de_rutas", Rect2(383, 384, 360, 110), LOSA)
	_titulo(h, "rutas", Rect2(391, 422, 175, 34))
	_elegir(h, "rutas", Vector2(572, 408), [["no", 0], ["minimapa", 2], ["rutas1", 1], ["rutas3", 3]])

	h.boton("volver", Rect2(200, 520, 165, 46), {"forma": "placa", "texto": t.call("cerrar_opciones"), "tocar": menu.atras, "grupo": "placas"})
	h.boton("cancelar_opciones", Rect2(416, 520, 165, 46), {"forma": "placa", "texto": t.call("cancelar"), "tocar": cancelar, "grupo": "placas"})


## Moderno y clásico: en la hoja de las teclas
static func modos(menu: MenuInterfaz, h: HojaMenu, donde: Vector2) -> void:
	for k in TecladoInterfaz.MODOS.size():
		var cual: String = TecladoInterfaz.MODOS[k]
		h.boton("teclado_" + cual, Rect2(donde + Vector2(k * 133, 0), Vector2(132, 32)), {"texto": menu._t("teclado_" + cual), "prendido": menu.i.teclado.modo == cual, "grupo": "modos", "tocar": func() -> void:
			menu.i.teclado.poner(cual)
			menu.armar()})


func _titulo(h: HojaMenu, que: String, lugar: Rect2) -> void:
	h.letra("titulo_" + que, lugar, _menu._t(que), "solapa", {"renglones": 2, "lado": HORIZONTAL_ALIGNMENT_LEFT, "grupo": "rotulos"})


# Los botones de una preferencia, de a dos por fila si son cuatro: [texto, valor]
func _elegir(h: HojaMenu, cual: String, donde: Vector2, son: Array) -> void:
	for k in son.size():
		var valor: Variant = son[k][1]
		var va := Vector2(k % 2 * 78, k / 2 * 32) if son.size() == 4 else Vector2(k * 78, 0)
		h.boton("%s_%s" % [cual, son[k][0]], Rect2(donde + va, Vector2(78, 32)), {"texto": _menu._t(son[k][0]), "prendido": PreferenciasInterfaz.de(cual) == valor, "renglones": 2, "grupo": "botones", "aire": 2.5, "tocar": func() -> void:
			PreferenciasInterfaz.poner(_menu.i, {cual: valor})
			_menu.armar()})


# Los rótulos van arriba de la canaleta: [desde, texto]
func _perilla(h: HojaMenu, nombre: String, donde: Vector2, datos: Dictionary, rotulos: Array) -> void:
	var b := h.pieza(nombre, Rect2(donde, Vector2(157, 24)), func() -> Control: return PerillaMenu.new()) as PerillaMenu
	b.poner({"clave": nombre}.merged(datos))
	for r: Array in rotulos:
		h.letra("%s_%s" % [nombre, r[1]], Rect2(donde + Vector2(r[0], -19), Vector2(50, 16)), _menu._t(r[1]), "renglon_chico", {"grupo": "de_perilla"})
