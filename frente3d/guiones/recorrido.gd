# Camino cerrado y suave para gente que da vueltas: pasa por los puntos dados sin quiebres, así el giro por segundo
# tiene techo (velocidad / radio de la curva más cerrada) y nadie da media vuelta en el lugar. Cada uno va por su
# carril y sabe cuánto anduvo de verdad por él: con eso se mueven los pies y no patinan en las curvas.
# Todo sale de la distancia, sin memoria: se puede preguntar por cualquier momento. 7k-moderno. GPL-3.0-or-later.
class_name Recorrido
extends RefCounted

const TRAMO := 0.05

var largo := 0.0
var _p := PackedVector2Array()       # puntos cada TRAMO, más o menos
var _d := PackedVector2Array()       # hacia dónde se camina en cada uno
var _carriles := {}


func _init(puntos: Array[Vector2]) -> void:
	var fino := PackedVector2Array()
	var n := puntos.size()
	for i in n:
		for k in 24:
			fino.append(puntos[i].cubic_interpolate(puntos[(i + 1) % n], puntos[i - 1], puntos[(i + 2) % n], k / 24.0))
	fino.append(fino[0])
	for i in fino.size() - 1:
		largo += fino[i].distance_to(fino[i + 1])
	var cuantos := int(largo / TRAMO)
	var i := 0
	var antes := 0.0
	for k in cuantos:
		var s := largo * k / cuantos
		while antes + fino[i].distance_to(fino[i + 1]) < s:
			antes += fino[i].distance_to(fino[i + 1])
			i += 1
		_p.append(fino[i].move_toward(fino[i + 1], s - antes))
	for k in cuantos:                   # el rumbo se promedia en media celda: gira el cuerpo antes de doblar
		_d.append((_p[(k + 5) % cuantos] - _p[k - 5]).normalized())


## Lugar, rumbo (radianes, 0 = sur) y lo andado por ese carril después de "s" celdas por el centro del camino.
func en(s: float, al_costado := 0.0) -> Array:
	var n := _p.size()
	var vuelta := floorf(s / largo)
	var x := (s / largo - vuelta) * n
	var i := mini(int(x), n - 1)
	var f := x - i
	var j := (i + 1) % n
	var d := _d[i].lerp(_d[j], f).normalized()
	var c := _carril(al_costado)
	return [_p[i].lerp(_p[j], f) + d.orthogonal() * al_costado, atan2(d.x, d.y), vuelta * c[n] + lerpf(c[i], c[i + 1], f)]


## Lo más rápido que gira alguien que va por el centro a esa velocidad, en grados por segundo.
func giro_maximo(velocidad: float) -> float:
	var g := 0.0
	for i in _d.size():
		g = maxf(g, absf(_d[i - 1].angle_to(_d[i])))
	return rad_to_deg(g) * velocidad / (largo / _d.size())


func _carril(al_costado: float) -> PackedFloat32Array:
	if not _carriles.has(al_costado):
		var c := PackedFloat32Array([0.0])
		var n := _p.size()
		for i in n:
			var j := (i + 1) % n
			c.append(c[i] + (_p[i] + _d[i].orthogonal() * al_costado).distance_to(_p[j] + _d[j].orthogonal() * al_costado))
		_carriles[al_costado] = c
	return _carriles[al_costado]
