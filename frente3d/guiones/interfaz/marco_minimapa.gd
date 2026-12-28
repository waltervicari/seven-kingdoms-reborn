# El marco de piedra y oro del minimapa, igual a los de la barra que tiene encima. Va arriba del mapa, para que su sombra le caiga adentro, y sólo recibe el
# mouse en la orilla: lo demás es del mapa. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MarcoMinimapa
extends Control


const ARRIBA := TemaInterfaz.MARGEN - ArteInterfaz.GRANITO      # del final de la barra al mapa: los dos marcos comparten el granito


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _mapa() -> Rect2:
	return Rect2((size - Vector2.ONE * TemaInterfaz.MINIMAPA) / 2.0, Vector2.ONE * TemaInterfaz.MINIMAPA)


func _has_point(donde: Vector2) -> bool:
	return Rect2(Vector2.ZERO, size).has_point(donde) and not _mapa().has_point(donde)


func _draw() -> void:
	var m := _mapa()
	var c := m.grow(TemaInterfaz.MARGEN)      # los dos filetes lo abrazan con el mismo margen en los cuatro lados
	ArteInterfaz.marco(self, c)
	var ancho := c.position.x + ArteInterfaz.GRANITO / 2.0      # lo que falta hasta el ancho del panel, de granito: tapa el canto de afuera del marco
	draw_texture_rect_region(ArteInterfaz.de("costado"), Rect2(0.0, 0.0, ancho, size.y), Rect2(0.0, 0.0, ancho * ArteInterfaz.PUNTO, 288.0 * ArteInterfaz.PUNTO))
	draw_texture_rect_region(ArteInterfaz.de("costado"), Rect2(size.x - ancho, 0.0, ancho, size.y), Rect2((24.0 - ancho) * ArteInterfaz.PUNTO, 0.0, ancho * ArteInterfaz.PUNTO, 288.0 * ArteInterfaz.PUNTO))
	draw_rect(m.grow(0.7), Color(0.04, 0.035, 0.03), false, 1.4)      # el canto donde está metido
	# la sombra del marco sobre el mapa, y la de todo sobre el mundo
	ArteInterfaz.sombra(self, m.position, m.position + Vector2(m.size.x, 0), Vector2(0, 7), 0.42)
	ArteInterfaz.sombra(self, m.position, m.position + Vector2(0, m.size.y), Vector2(7, 0), 0.42)
	ArteInterfaz.sombra(self, Vector2.ZERO, Vector2(0, size.y), Vector2(-14, 0), 0.40)
