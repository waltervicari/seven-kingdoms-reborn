# Se carga antes que el juego: si una actualización quedó cortada, la termina o la deshace y abre de nuevo (Actualizador.retomar). Tiene que ser acá, porque sin la
# biblioteca del puente el resto no abre. Después queda para que las otras copias sepan que ésta está abierta. En el repositorio no hace nada.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

const CADA := 0.5              # segundos. Actualizador._sola() espera más que esto

var _a: Actualizador
var _falta := CADA


func _init() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	if Instalado.si() and not Instalado.de_la_tienda():
		_a = Actualizador.new()
		_a.retomar()


func _ready() -> void:
	set_process(_a != null)
	if not _a:
		queue_free()


func _process(d: float) -> void:
	_falta -= d
	if _falta <= 0.0:
		_falta = CADA
		_a.anunciar()


func _exit_tree() -> void:
	if _a:
		_a.free()
