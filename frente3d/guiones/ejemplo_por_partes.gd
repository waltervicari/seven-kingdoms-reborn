# El edificio de ejemplo, animado por su cuenta: se arma por partes con obra() y se cae con terminar(). Muestra qué recibe una escena y cuándo
# (guiones/edificio3d.gd), y anota las llamadas para la prueba. Nada más: el arte de verdad va en cada edificio. GPL-3.0-or-later. Parte de 7k-moderno.
extends Edificio3D

signal termino

const DURA := 1.7

var llamadas := PackedStringArray()      # lo que le fueron diciendo, para probar_edificios.gd
var avance := 1.0
var parte := 1.0
var en_pausa := false

var _partes: Array[Node3D] = []          # de abajo para arriba, cada una con la suya de lejos al lado
var _lugar: Array[Vector3] = []
var _cae := -1.0


func _ready() -> void:
	for de: Node3D in [$Modelo, $Lejos]:
		for n: Node3D in de.get_children():
			if n.name.begins_with("dano"):
				n.visible = false
			else:
				_partes.append(n)
	_partes.sort_custom(func(a: Node3D, b: Node3D) -> bool: return a.position.y < b.position.y)
	for n in _partes:
		_lugar.append(n.position)


func obra(cuanto: float, trabajando: bool) -> void:
	llamadas.append("obra")
	avance = cuanto
	for k in _partes.size():
		var suya := clampf(cuanto * _partes.size() - k, 0.0, 1.0)      # cada parte baja a su lugar en su turno
		_partes[k].visible = suya > 0.0
		_partes[k].position = _lugar[k] + Vector3.UP * (1.0 - suya) * (0.9 if trabajando else 0.7)


func vida(cuanta: float) -> void:
	llamadas.append("vida")
	parte = cuanta
	for k in _partes.size():
		_partes[k].rotation.x = (1.0 - cuanta) * 0.12 * (1.0 if k % 2 else -1.0)


func terminar(motivo_: String) -> void:
	llamadas.append("terminar " + motivo_)
	_cae = 0.0


func apurar() -> void:
	llamadas.append("apurar")
	_cae = maxf(_cae, DURA - 0.5)


func pausa(si: bool) -> void:
	llamadas.append("pausa" if si else "sigue")
	en_pausa = si


func _process(delta: float) -> void:
	if _cae < 0.0 or en_pausa:
		return
	_cae += delta
	for k in _partes.size():
		var t := maxf(_cae - 0.25 * (1.0 - float(k) / _partes.size()), 0.0)      # primero lo de arriba
		var va := Vector3(sin(k * 2.4), 0, cos(k * 2.4)) * 0.8
		_partes[k].position = _lugar[k] + va * t + Vector3.DOWN * minf(4.0 * t * t, _lugar[k].y + 0.4 * t)
		_partes[k].rotation = Vector3(va.z, 0, -va.x) * t * 1.6
	if _cae >= DURA:
		_cae = -1.0
		termino.emit()
