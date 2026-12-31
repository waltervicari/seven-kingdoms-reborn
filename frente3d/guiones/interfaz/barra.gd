# La barra de arriba, de piedra como la del 2D: los rótulos de los ocho informes; el pan, las monedas, la fecha y la reputación, con cuánto cambiaron en el
# año; el reino y la velocidad; y, arriba del minimapa, sus tres globos, la brújula y MENÚ. Lo que sobra de ancho queda entre las cosas del medio.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name BarraInterfaz
extends PanelContainer

const COSAS := ["comida", "tesoro", "fecha", "reputacion"]
const DIBUJOS := {"comida": ["pan", 60.0, 42.0], "tesoro": ["monedas", 52.0, 46.0], "reputacion": ["mano", 1.0, 1.0]}      # lo que miden, en su tamaño
const DE_COSTADO := {"comida": 47.0, "tesoro": 47.0, "fecha": 38.0, "reputacion": 38.0}      # de ahí al número
const GLOBOS := ["terreno", "reinos", "liso"]
const TINTA := Color(0.10, 0.065, 0.035)
const TINTA_VERDE := Color(0.03, 0.23, 0.03)
const TINTA_ROJA := Color(0.50, 0.02, 0.01)
const GRANDE := 22             # la letra de los valores
const MONTADOS := ArteInterfaz.GRANITO
const ROLLO := Vector2(108, 156)      # lo que puede medir un rótulo
const CORRIDOS := 7.0          # el segundo renglón de rótulos, como en el 2D
const DE_VELOCIDAD := 90.0
const DEL_GLOBO := 53.0
const DE_LOS_GLOBOS := 238.0

var i: Interfaz3D

var _adentro := Control.new()
var _reino := LetraMenu.new()
var _color := Control.new()
var _valores := {}
var _fecha_puesta := []        # qué dice, y en cuánto lugar
var _cambios := {}
var _cajas := {}               # los contenedores de cada cosa
var _pausa: BotonBarra
var _lento: BotonBarra
var _rapido: BotonBarra
var _menu: BotonBarra
var _reportes: Array[BotonBarra] = []
var _globos: Array[BotonBarra] = []
var _brujula: BotonBarra       # devuelve la cámara a su ángulo; la aguja marca el norte, y está hundida si no hay nada que devolver
var _velocidad := _letrero(GRANDE - 4)
var _partes: Array[Rect2] = []
var _adornos: Array[Rect2] = []      # lo que queda vacío entre una columna y otra
var _subio := true            # la reputación, en el año: el pulgar para arriba o para abajo, como en el 2D
var _desde := 1.0
var _visto := []


func _init() -> void:
	add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_adentro.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	_adentro.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_adentro)
	_adentro.draw.connect(_pintar)
	_adentro.resized.connect(_ubicar)
	for k in range(1, ReportesInterfaz.NOMBRES.size()):
		_reportes.append(_boton("rollo", "reporte%d" % k))
	for que: String in COSAS:
		var c := HBoxContainer.new()
		c.mouse_filter = MOUSE_FILTER_STOP
		c.name = que
		c.add_theme_constant_override("separation", 7)
		_adentro.add_child(c)
		_cajas[que] = c
		_valores[que] = _letrero(GRANDE)
		_cambios[que] = _letrero(GRANDE - 4)
		c.add_child(_aire(DE_COSTADO[que]))      # su dibujo, que también da la explicación
		c.add_child(_valores[que])
		c.add_child(_cambios[que])
	_color.custom_minimum_size = Vector2(26, 26)
	_color.mouse_filter = MOUSE_FILTER_IGNORE
	_color.draw.connect(func() -> void:
		_color.draw_rect(Rect2(3, 3, 20, 20), i.indice.color(i.indice.jugador))
		_color.draw_colored_polygon([Vector2(3, 3), Vector2(23, 3), Vector2(3, 23)], Color(1, 1, 1, 0.16))
		ArteInterfaz.suelta(_color, "engaste", Rect2(-1.8, -1.8, 29.6, 29.6)))
	_adentro.add_child(_color)
	_adentro.add_child(_reino)
	_lento = _boton("boton", "lento")
	_adentro.add_child(_velocidad)
	_velocidad.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_velocidad.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_rapido = _boton("boton", "rapido")
	_pausa = _boton("boton", "pausa")
	for g: String in GLOBOS:
		_globos.append(_boton("globo", "mapa%d" % _globos.size(), g))
	_brujula = _boton("globo", "brujula", "brujula")
	_menu = _boton("menu", "menu")


## Un valor, grabado en la piedra.
static func _letrero(tamano: int) -> Label:
	var l := TemaInterfaz.letrero("", tamano, TINTA, true)
	l.add_theme_color_override("font_shadow_color", Color(1, 1, 1, 0.5))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	return l


static func _aire(ancho: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size.x = ancho
	c.mouse_filter = MOUSE_FILTER_IGNORE
	return c


func _boton(forma: String, clave: String, globo := "") -> BotonBarra:
	var b := BotonBarra.new(forma, globo)
	b.clave = clave
	_adentro.add_child(b)
	return b


# ---------- los lugares

func _ubicar() -> void:
	var t := _adentro.size
	if t.x < 100.0:
		return
	var m := ArteInterfaz.MARCO
	var alto := t.y - 2.0 * m
	# de derecha a izquierda: MENÚ y los globos, justo encima del minimapa y su marco; los rótulos; y en el medio, lo que quede
	var columna := float(TemaInterfaz.COLUMNA + 2 * TemaInterfaz.MARGEN)
	var de_menu := Rect2(t.x - columna + DE_LOS_GLOBOS - MONTADOS, 0, columna - DE_LOS_GLOBOS + MONTADOS, t.y)
	var de_globos := Rect2(t.x - columna, 0, DE_LOS_GLOBOS, t.y)
	var rollo := clampf(t.x * 0.074, ROLLO.x, ROLLO.y)
	var de_rollos := Rect2(0, 0, 2.0 * m + 4.0 * rollo + 3.0 * 4.0 + CORRIDOS + 8.0, t.y)
	var medio := Rect2(de_rollos.end.x - MONTADOS, 0, de_globos.position.x - de_rollos.end.x + 2.0 * MONTADOS, t.y)
	_partes = [de_rollos, medio, de_globos, de_menu]
	for k in _reportes.size():
		_reportes[k].ubicar(Rect2(m + 4.0 + k % 4 * (rollo + 4.0) + (CORRIDOS if k > 3 else 0.0), m + (alto / 2.0 if k > 3 else 1.0), rollo, alto / 2.0 - 2.25))
	var redondos := _globos + ([_brujula] as Array[BotonBarra])
	for k in redondos.size():
		var paso := (de_globos.size.x - 2.0 * m) / redondos.size()
		redondos[k].ubicar(Rect2(de_globos.position.x + m + paso * (k + 0.5) - DEL_GLOBO / 2.0, (t.y - DEL_GLOBO) / 2.0, DEL_GLOBO, DEL_GLOBO))
	_menu.ubicar(de_menu.grow(-m - 3.0))
	# el medio, en tres columnas: el pan y las monedas; la fecha y la mano; el reino y la velocidad
	var anchos := [minf(262.0, medio.size.x * 0.372), 182.0, 204.0]
	var aire := maxf(medio.size.x - 2.0 * m - anchos[0] - anchos[1] - anchos[2] - 8.0, 0.0) / 6.0
	var x := medio.position.x + m + 4.0 + aire
	var renglon := alto / 2.0
	var en := {}
	for k in 3:
		en[k] = x
		x += anchos[k] + 2.0 * aire
	_adornos.clear()
	for k in 2:
		_adornos.append(Rect2(en[k] + anchos[k], m, 2.0 * aire, alto))
	for que: String in COSAS:
		var k := 0 if que in ["comida", "tesoro"] else 1
		var abajo := que in ["tesoro", "reputacion"]
		_cajas[que].position = Vector2(en[k], m + (renglon if abajo else 0.0))
		_cajas[que].size = Vector2(anchos[k], renglon)
	var r: float = en[2]
	_color.position = Vector2(r, m + (renglon - 26.0) / 2.0)
	_color.size = _color.custom_minimum_size
	_reino.position = Vector2(r + 33.0, m)
	_reino.size = Vector2(anchos[2] - 33.0, renglon)
	_lento.ubicar(Rect2(r, m + renglon + 1.5, 38, renglon - 3.0))
	_velocidad.position = Vector2(r + 38.0, m + renglon)
	_velocidad.size = Vector2(DE_VELOCIDAD, renglon)
	_rapido.ubicar(Rect2(r + anchos[2] - 80.0, m + renglon + 1.5, 38, renglon - 3.0))
	_pausa.ubicar(Rect2(r + anchos[2] - 38.0, m + renglon + 1.5, 38, renglon - 3.0))
	_letras()
	_adentro.queue_redraw()


# Los ocho rótulos, con la letra del que menos lugar tiene
func _letras() -> void:
	if _partes.is_empty() or _menu.letra.estilo == "":
		return
	var chica := 99
	for b in _reportes:
		chica = mini(chica, b.letra.entrar(b.letra.size, 1.5))
	for b in _reportes:
		b.letra.usar(chica)
	_menu.letra.usar(_menu.letra.entrar(_menu.letra.size, 1.75))
	if _reino.text:
		_reino.entrar(_reino.size, 1.2)


func _pintar() -> void:
	var t := _adentro.size
	ArteInterfaz.piedra(_adentro, Rect2(Vector2.ZERO, t))
	_adentro.draw_texture_rect_region(ArteInterfaz.de("piedra"), Rect2(_partes[3].position, _partes[3].size), Rect2(Vector2(300, 500), _partes[3].size * ArteInterfaz.PUNTO), Color(0.62, 0.60, 0.57))
	for r in _partes:
		ArteInterfaz.marco(_adentro, r)
	for a in _adornos:             # en una pantalla ancha, la piedra lleva un friso tallado; con menos lugar, la corona sola
		var cual := "friso" if a.size.x > 268.0 else "floron" if a.size.x > 130.0 else ""
		if cual:
			var mide := ArteInterfaz.de(cual).get_size() / ArteInterfaz.PUNTO
			ArteInterfaz.suelta(_adentro, cual, Rect2(a.get_center() - mide / 2.0, mide))
	for que: String in DIBUJOS:
		if _cajas[que].visible:
			var d: Array = DIBUJOS[que]
			var alto: float = {"comida": 30.0, "tesoro": 37.0, "reputacion": 51.0}[que]
			var lado := Vector2(alto * d[1] / d[2], alto)
			var c: Control = _cajas[que]
			var y: float = {"comida": 3.0, "tesoro": -5.0, "reputacion": -23.5}[que]
			ArteInterfaz.suelta(_adentro, d[0] if que != "reputacion" or _subio else "mano_abajo", Rect2(Vector2(c.position.x + DE_COSTADO[que] + 7.0 - lado.x - {"comida": 6.0, "tesoro": 7.0, "reputacion": 1.0}[que], c.position.y + y), lado))
	# la sombra que echa sobre el mundo
	ArteInterfaz.sombra(_adentro, Vector2(0, t.y), t, Vector2(0, 15), 0.52)


# ---------- lo que dice

## Lo que depende del idioma y del tamaño, que cambian poco.
func rotular() -> void:
	var t := i.sim.texto
	for que: String in COSAS:
		_cajas[que].tooltip_text = t.call(que)
	_lento.vestir({"clave": "lento", "tallado": "lento", "ayuda": t.call("mas_lento"), "tocar": func() -> void: i.p.cambiar_velocidad(-1)})
	_rapido.vestir({"clave": "rapido", "tallado": "rapido", "ayuda": t.call("mas_rapido"), "tocar": func() -> void: i.p.cambiar_velocidad(1)})
	_menu.vestir({"clave": "menu", "rotulo": t.call("menu_corto"), "ayuda": t.call("menu"), "tocar": func() -> void: i.menu.abrir()})
	for k in range(1, ReportesInterfaz.NOMBRES.size()):
		var b := _reportes[k - 1]
		b.vestir({"clave": "reporte%d" % k, "rotulo": t.call(ReportesInterfaz.NOMBRES[k]), "ayuda": "%s (F%d)" % [t.call(ReportesInterfaz.NOMBRES[k]), k], "prendido": i.reportes.cual == k,
				"tocar": func() -> void:
					i.reportes.abrir(k)
					rotular()})
		b.visible = i.reportes.se_puede(k)
	for k in _globos.size():
		var tecla: String = ("%s+" % t.call("tecla_ctrl") if i.teclado.modo == "moderno" else "") + OS.get_keycode_string(TecladoInterfaz.DE_LA_CAMARA["mapa%d" % k])
		_globos[k].vestir({"clave": "mapa%d" % k, "ayuda": "%s (%s)" % [t.call(Minimapa3D.MODOS[k]), tecla] + ("\n\n" + t.call("mapa_reinos_otra_vez") if k == Minimapa3D.REINOS else ""),
				"tocar": func() -> void: i.minimapa.poner_modo(k)})
	_brujula.vestir({"clave": "brujula", "ayuda": "%s (%s)\n\n%s" % [t.call("volver_la_camara"), t.call("tecla_inicio"), t.call("ayuda_angulo")], "tocar": i.camara.volver})
	_velocidad.tooltip_text = t.call("velocidad")
	_velocidad.mouse_filter = MOUSE_FILTER_STOP
	velocidad()
	_letras()


func velocidad() -> void:
	var parada := i.p.velocidad == 0
	_velocidad.text = i.sim.texto("pausa") if parada else "%d / 9" % i.p.paso_de_velocidad()
	_velocidad.add_theme_color_override("font_color", TINTA_ROJA if parada else TINTA)
	var letra := GRANDE - 4
	while letra > 12 and _velocidad.get_theme_font("font").get_string_size(_velocidad.text, HORIZONTAL_ALIGNMENT_LEFT, -1, letra).x > DE_VELOCIDAD - 4.0:
		letra -= 1
	_velocidad.add_theme_font_size_override("font_size", letra)
	_pausa.vestir({"clave": "pausa", "tallado": "andar" if parada else "pausa", "ayuda": i.sim.texto("reanudar" if parada else "pausa"),
			"tocar": func() -> void: i.p.poner_velocidad(0)})


# En algunos idiomas, con el mes más largo, no entra en su columna: ésa, un poco más chica
func _poner_fecha(dice: String) -> void:
	var l: Label = _valores.fecha
	var c: Control = _cajas.fecha
	if _fecha_puesta == [dice, c.size.x]:
		return
	_fecha_puesta = [dice, c.size.x]
	l.text = dice
	var letra := GRANDE
	l.add_theme_font_size_override("font_size", letra)
	while letra > TemaInterfaz.CHICA and c.get_combined_minimum_size().x > c.size.x - 2.0:
		letra -= 1
		l.add_theme_font_size_override("font_size", letra)


func mirar(delta: float) -> void:
	for k in _globos.size():
		_globos[k].hundido = i.minimapa.modo == k
	_brujula.aguja = i.camara.giro
	_brujula.hundido = i.camara.es_la_de_siempre()
	var flecha := 0 if i.minimapa.modo != Minimapa3D.REINOS else -1 if i.minimapa.en_el_suelo else 1
	if _globos[Minimapa3D.REINOS].flecha != flecha:
		_globos[Minimapa3D.REINOS].flecha = flecha
		_globos[Minimapa3D.REINOS].queue_redraw()
	_desde += delta
	if _desde < 0.25:
		return
	_desde = 0.0
	_poner_fecha(i.sim.nombre("c", 0))
	for k in _reportes.size():
		_reportes[k].visible = i.reportes.se_puede(k + 1)
		if _reportes[k].button_pressed != (i.reportes.cual == k + 1):
			_reportes[k].set_pressed_no_signal(i.reportes.cual == k + 1)
			_reportes[k].queue_redraw()
	var hay := i.indice.propio >= 0
	for que in ["comida", "tesoro", "reputacion"]:
		_cajas[que].visible = hay
	_reino.visible = hay
	_color.visible = hay
	var es := [hay, i.indice.jugador, i.indice.color(i.indice.jugador), i.nombre_de_reino(i.indice.jugador) if hay else ""]
	if es != _visto:
		_visto = es
		_adentro.queue_redraw()
		_color.queue_redraw()
		_reino.poner(es[3], "renglon", 1, HORIZONTAL_ALIGNMENT_LEFT)
		_letras()
	if not hay:
		return
	var r := i.indice.reinos
	var f := i.indice.propio
	_valor("comida", r[f + Simulacion.REINO_COMIDA], r[f + Simulacion.REINO_COMIDA_ANIO])
	_valor("tesoro", r[f + Simulacion.REINO_CAJA], r[f + Simulacion.REINO_CAJA_ANIO])
	_valor("reputacion", r[f + Simulacion.REINO_REPUTACION], r[f + Simulacion.REINO_REPUTACION_ANIO])


# "4514 (+1035)", igual que en el 2D
func _valor(que: String, valor: int, cambio: int) -> void:
	_valores[que].text = str(valor)
	_valores[que].add_theme_color_override("font_color", TINTA_ROJA if valor < 0 else TINTA)
	_cambios[que].text = "(%+d)" % cambio if cambio else ""
	_cambios[que].add_theme_color_override("font_color", TINTA_VERDE if cambio > 0 else TINTA_ROJA)
	if que == "reputacion" and _subio != (cambio >= 0):
		_subio = cambio >= 0
		_adentro.queue_redraw()
