# Las láminas de los menús hechas con el mundo 3D (arte/laminas; las hace guiones/laminas.gd): las de la Enciclopedia, los carteles de los escenarios y del
# entrenamiento, las del final y el fondo del salón de la fama. Si falta una, quien la pide muestra la del 2D. GPL-3.0-or-later. Parte de 7k-moderno.
class_name LaminasMenu

const CARPETA := "res://arte/laminas/%s.webp"


static func de(cual: String) -> Texture2D:
	var ruta := CARPETA % cual
	return load(ruta) if ResourceLoader.exists(ruta) else null


## Las del salón, por la forma de la pantalla (ancho sobre alto): en cada una los dioses entran enteros al costado de la tabla. La más parecida.
const DEL_SALON := {"salon_4x3": 4.0 / 3.0, "salon_16x10": 1.6, "salon": 16.0 / 9.0, "salon_21x9": 21.0 / 9.0}


static func del_salon(forma: float) -> Texture2D:
	var mejor := "salon"
	for q: String in DEL_SALON:
		if absf(DEL_SALON[q] - forma) < absf(DEL_SALON[mejor] - forma):
			mejor = q
	var foto := de(mejor)
	return foto if foto else de("salon")


## Dibuja la foto llenando ese lugar: lo que sobra de un lado, se corta parejo.
static func llenar(en: CanvasItem, foto: Texture2D, r: Rect2) -> void:
	var t := foto.get_size()
	var k := minf(t.x / r.size.x, t.y / r.size.y)
	en.draw_texture_rect_region(foto, r, Rect2((t - r.size * k) / 2.0, r.size * k))


## Un velo claro u oscuro que se va de un borde al otro, para leer encima de una foto: abajo o arriba.
static func velo(h: HojaMenu, nombre: String, lugar: Rect2, color: Color, desde_abajo: bool) -> void:
	var v := h.pieza(nombre, lugar, func() -> Control:
		var n := TextureRect.new()
		n.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
		n.texture = GradientTexture2D.new()
		n.texture.width = 4
		n.texture.height = 256
		return n) as TextureRect
	var g := Gradient.new()
	g.set_color(0, color)
	g.set_color(1, Color(color, 0.0))
	g.add_point(0.55, Color(color, color.a * 0.85))
	var t := v.texture as GradientTexture2D
	t.gradient = g
	t.fill_from = Vector2(0, 1 if desde_abajo else 0)
	t.fill_to = Vector2(0, 0 if desde_abajo else 1)
