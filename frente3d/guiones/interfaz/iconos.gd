# Los signos de los botones chicos (cerrar, volver, pasar de página), en tinta: se rasterizan al tamaño justo de la pantalla, así que son nítidos en 1080p y en 4K.
# Los que son una cosa y no un signo están tallados: figuras.gd.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name IconosInterfaz
extends RefCounted

# En un cuadro de 24x24
const FORMAS := {
	"cerrar": '<path d="M6 6 L18 18 M18 6 L6 18" stroke="#3a2110" stroke-width="2.8" stroke-linecap="round"/>',
	"al_principio": '<path d="M18.4 4 L8.4 12 L18.4 20 Z" fill="#3a2110"/><rect x="4.6" y="4" width="3" height="16" rx="1" fill="#3a2110"/>',
	"pagina_anterior": '<path d="M17.6 3.6 L4.4 12 L17.6 20.4 Z" fill="#3a2110"/>',
	"pagina_siguiente": '<path d="M6.4 3.6 L19.6 12 L6.4 20.4 Z" fill="#3a2110"/>',
	"achicar": '<path d="M5 15.4 L12 8.4 L19 15.4" stroke="#3a2110" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
	"agrandar": '<path d="M5 8.6 L12 15.6 L19 8.6" stroke="#3a2110" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
	"volver": '<path d="M10 5 L3.6 11.4 L10 17.8 M4 11.4 L15.4 11.4 C19 11.4 20.6 13.6 20.6 18.6" stroke="#3a2110" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
}

static var _hechos := {}
static var _escala := 0.0


## Un icono de "lado" píxeles de 1080p, dibujado para la escala que tiene ahora la interfaz.
static func de(nombre: String, lado: float, escala: float) -> Texture2D:
	if escala != _escala:
		_hechos.clear()
		_escala = escala
	var clave := [nombre, lado]
	if not _hechos.has(clave):
		var i := Image.new()
		var svg := '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">%s</svg>' % FORMAS[nombre]
		i.load_svg_from_string(svg, lado * escala / 24.0)
		var t := ImageTexture.create_from_image(i)
		t.set_size_override(Vector2i(roundi(lado), roundi(lado)))
		_hechos[clave] = t
	return _hechos[clave]
