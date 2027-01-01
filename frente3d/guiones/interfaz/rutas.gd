# Las rutas de las caravanas y los barcos propios: cuando una de sus paradas deja de servir (se vendió el edificio, lo destruyeron, lo tomaron o se terminó
# el tratado) y ya no quedan dos, se queda quieta sin que el juego diga nada. Acá se anota, y avisos.gd lo pone entre las noticias. Si la parada la sacó
# el jugador, no. GPL-3.0-or-later. Parte de 7k-moderno.
class_name RutasInterfaz
extends RefCounted

const PARADAS := 3

var i: Interfaz3D
var avisos := []               # {id, tipo, numero, cuadro, empezo, dia}: la más nueva al final. empezo: el cuadro en el que empezó ese día

var _rutas := {}               # id -> los edificios donde para


func de_nuevo() -> void:
	avisos.clear()
	_rutas.clear()


## De vez en cuando, y también en pausa.
func revisar() -> void:
	var u := i.indice.unidades
	for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if not u[f + Simulacion.UNIDAD_PROPIA] or not char(u[f + Simulacion.UNIDAD_CLASE]) in ["C", "S"]:
			continue
		var id := u[f + Simulacion.UNIDAD_ID]
		var recno := u[f + Simulacion.UNIDAD_RECNO]
		var antes: Array = _rutas.get(id, [])
		_rutas[id] = Array(edificios(recno)).filter(func(e: int) -> bool: return e > 0)
		if antes.size() > 1 and _rutas[id].size() < 2 and antes.any(func(e: int) -> bool: return not e in _rutas[id] and not _puede_parar(recno, 1, e)):
			var e := i.sim.estado()
			avisos.append({"id": id, "tipo": u[f + Simulacion.UNIDAD_TIPO], "numero": u[f + Simulacion.UNIDAD_NOMBRE], "cuadro": e.cuadro, "empezo": e.cuadro - e.cuadro_dia, "dia": e.anio * 372 + e.mes * 31 + e.dia})
			i.avisar(dice(avisos[-1]))
			i.avisos.ensuciar()


## En el idioma de ahora. El nombre se arma como Unit::unit_name: la unidad puede no estar más.
func dice(aviso: Dictionary) -> String:
	return i.sim.texto("sin_ruta").replace("%s", "%s %d" % [i.sim.nombre("t", aviso.tipo), aviso.numero])


## La ruta ya tiene sus tres paradas y el clic derecho sobre un mercado sólo la acercó: si ahí puede parar, cómo se cambia una. Un barco todavía las agrega sólo con el panel.
func como_se_agrega(unidades: PackedInt32Array, edificio: int) -> void:
	if unidades.size() != 1 or edificio in edificios(unidades[0]):
		return
	var hay := edificios(unidades[0])
	var llena := hay.size() == PARADAS and not 0 in hay
	if range(1, PARADAS + 1).any(func(cual: int) -> bool: return _puede_parar(unidades[0], cual, edificio)):
		i.avisar(i.sim.texto("ruta_llena" if llena else "como_parada").replace("%s", i.sim.texto("fijar_parada")))


## Dónde para. 0, donde el edificio que era ya no está.
func edificios(recno: int) -> PackedInt32Array:
	var l := i.sim.paradas(recno)
	var r := PackedInt32Array()
	for k in range(0, l.size(), Simulacion.PARADA_CAMPOS):
		r.append(l[k + Simulacion.PARADA_EDIFICIO])
	return r


func _puede_parar(recno: int, cual: int, edificio: int) -> bool:
	return i.sim.puedo(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([recno, cual, edificio])) == 0
