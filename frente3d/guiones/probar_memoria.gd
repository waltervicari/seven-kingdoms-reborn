# Cargar la misma partida muchas veces seguidas: lo que ocupa el programa en la PC no puede crecer. Mira el RSS y no la memoria que cuenta Godot, que no ve lo que piden el
# puente en C++ y lo de Rust: ahí se perdían 90 MB por carga. Y mira que de la partida anterior no quede vivo nada de lo que la muestra. La llama comprobar3d.gd con
# --prueba=memoria, y va adentro de ./sk probar puente. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const CARGAS := 9
const TIBIA := 4                   # hasta ésta, todavía se carga por primera vez algo, y el sistema se queda con lo que se soltó
const TOPE := 45.0                # MB por carga, de ahí en adelante. Bien, son de 5 a 25; con el suelo sin soltar eran 90

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


## Lo que ocupa el programa en la memoria de la PC, en MB. 0 si no es Linux.
static func ocupa() -> float:
	var f := FileAccess.open("/proc/self/status", FileAccess.READ)
	while f:
		var l := f.get_line()
		if l.begins_with("VmRSS:"):
			return l.to_int() / 1024.0
		if l == "":
			break
	return 0.0


func correr() -> Dictionary:
	p.set_process(true)
	var esta := p.archivo
	var mb: Array[float] = []
	var quedan := {}
	var gente := 0
	var con_rust := false
	for k in CARGAS:
		var e := p.entidades
		gente = maxi(gente, e._seres.size())
		con_rust = con_rust or e.ubicar != null
		var de_antes := {"el suelo (Relieve)": weakref(p.mapa.relieve), "la pelea": weakref(e.pelea), "lo que ubica a la gente": weakref(e.ubicar) if e.ubicar else null}
		for id: int in e._seres:
			de_antes["la unidad %d" % id] = weakref(e._seres[id])
		e = null
		if not p.empezar({"partida": esta}, 0):
			falla.call("la carga %d no empezó: %s" % [k + 1, p.por_que_no])
			break
		p.interfaz.menu.cerrar()
		for i in 40:
			await p.get_tree().process_frame
		for que: String in de_antes:
			if de_antes[que] and de_antes[que].get_ref():
				quedan[que.get_slice(" ", 0) + " " + que.get_slice(" ", 1)] = que
		mb.append(snappedf(ocupa(), 0.1))
	if quedan:
		falla.call("de la partida anterior sigue en memoria: %s" % ", ".join(quedan.values()))
	if gente < 10:
		falla.call("con %d unidades a la vista no se prueba nada" % gente)
	var crece: float = (mb[-1] - mb.slice(0, TIBIA).max()) / (mb.size() - TIBIA) if mb.size() > TIBIA else 0.0
	if crece > TOPE:
		falla.call("cada carga deja %.0f MB sin devolver, y el tope es %.0f: %s" % [crece, TOPE, mb])
	return {"cargas": mb.size(), "mb": mb, "crece": snappedf(crece, 0.1), "unidades": gente, "rust": con_rust}      # sin la biblioteca de Rust, el suelo se soltaba igual
