# Lo que va arriba de los botones sin poder correrlos: los datos de alguien, la gente de un pueblo. Mientras el mouse está sobre el panel conserva su alto, crezca o
# se achique lo que lleva; al salir, se acomoda. Lo maneja PanelInterfaz.mirar(). GPL-3.0-or-later. Parte de 7k-moderno.
class_name ReservaInterfaz
extends Container

const AL_EMPEZAR := 4          # cuadros: lo recién armado todavía no tiene su ancho, ni entonces su alto

var adentro := LosasInterfaz.new()
var _faltan := AL_EMPEZAR
var _vivo := true
var _alto := 0.0


func _init() -> void:
	size_flags_horizontal = SIZE_EXPAND_FILL
	mouse_filter = MOUSE_FILTER_IGNORE
	adentro.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(adentro)


## Se eligió otra cosa: de nuevo, el alto que haga falta.
func soltar() -> void:
	_faltan = AL_EMPEZAR


## En cada cuadro. libre: nadie está por tocar nada del panel.
func seguir(libre: bool) -> void:
	var sigue := libre or _faltan > 0
	_faltan = maxi(_faltan - 1, 0)
	if sigue != _vivo:
		_vivo = sigue
		update_minimum_size()
	var pide := adentro.get_combined_minimum_size().y
	if sigue:
		_alto = pide
		visible = adentro.get_child_count() > 0
	clip_contents = pide > _alto + 0.5


func _get_minimum_size() -> Vector2:
	var pide := adentro.get_combined_minimum_size()
	return pide if _vivo else Vector2(pide.x, _alto)


func _notification(que: int) -> void:
	if que == NOTIFICATION_SORT_CHILDREN:
		fit_child_in_rect(adentro, Rect2(0, 0, size.x, adentro.get_combined_minimum_size().y))
