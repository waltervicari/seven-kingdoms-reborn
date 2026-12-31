# El sol lo tapan la lluvia (lluvia3d.gd) y la tormenta (thor3d.gd), y al pasar tiene que volver justo al valor de antes. Y la lluvia: en pausa queda quieta, y no pasa
# de una partida a otra. La simulación no anda: lo que llueve y lo que truena se pone a mano, y los cuadros son los de la partida, de corrido. La llama
# probar_niveles.gd. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func _comprobar(bien: bool, que: String) -> void:
	if not bien:
		falla.call(que)


## Tantos segundos de juego. Devuelve lo que menos alumbró.
func _pasan(segundos: float) -> float:
	var menos := INF
	for k in int(segundos * 20.0):
		p._process(0.05)
		menos = minf(menos, p.sol.light_energy)
	return menos


func correr() -> Dictionary:
	var i := p.interfaz
	var l := i.lluvia
	var trueno := p.entidades.cielo.trueno
	var iba := [p.velocidad, p.sigue, i._llueve, p.fijo]
	p.set_process(false)
	p.sigue = false                # ni pasos ni fotos nuevas
	p.velocidad = 12
	p.fijo = 20.0
	i._llueve = 0
	l.empezar(0)
	_pasan(0.5)
	var entero := p.sol.light_energy
	_comprobar(entero > 1.0 and entero == Luz3D.entera, "despejado, el sol alumbra %f y no %f" % [entero, Luz3D.entera])
	# dos veces, con la tormenta en el medio de la lluvia, que es como viene; en la segunda se cambia de luz mientras truena
	i._llueve = 10
	var llueve := _pasan(8.0)
	var menos := llueve
	for vez in 2:
		trueno._tormenta = 40
		trueno._pasan.append({"que": "aviso", "donde": Vector3.ZERO, "hace": 0.0, "dura": 0.45, "azar": 0.5})
		menos = minf(menos, _pasan(3.0))
		if vez:
			p.otra_luz()
			_pasan(1.0)
			p.otra_luz()
			_comprobar(Luz3D.entera == entero, "al cambiar de luz dos veces, el sol entero quedó en %f y no en %f" % [Luz3D.entera, entero])
		trueno._tormenta = 0
		_pasan(3.0)
		_comprobar(is_equal_approx(p.sol.light_energy, llueve), "pasó la tormenta y sigue lloviendo: el sol alumbra %f, y antes %f" % [p.sol.light_energy, llueve])
	_comprobar(llueve < entero * 0.9 and menos < llueve * 0.9 and menos > entero * 0.2, "el sol entero, con lluvia y con tormenta: %s" % [[entero, llueve, menos]])
	i._llueve = 0
	_pasan(1.0)
	# en pausa no cambia nada
	i._llueve = 10
	p.velocidad = 0
	var quieta := [l.fuerza, l.mojado, p.sol.light_energy]
	_pasan(2.0)
	_comprobar([l.fuerza, l.mojado, p.sol.light_energy] == quieta, "en pausa, la lluvia pasó de %s a %s" % [quieta, [l.fuerza, l.mojado, p.sol.light_energy]])
	p.velocidad = 12
	i._llueve = 0
	_pasan(30.0)
	_comprobar(p.sol.light_energy == entero and l.mojado == 0.0 and not l.visible, "ya seco, el sol alumbra %f, y antes de llover %f" % [p.sol.light_energy, entero])
	# otra partida, o ninguna
	l.empezar(10)
	p._process(0.05)
	_comprobar(l.fuerza > 9.0 and l.mojado == 1.0 and l.visible and p.sol.light_energy < entero * 0.9, "una partida guardada lloviendo empieza seca")
	trueno._tormenta = 40
	_pasan(1.0)
	i.ocultar()                    # mientras se arma la otra
	Luz3D.despejar()
	_comprobar(l.fuerza == 0.0 and l.mojado == 0.0 and not l.visible and p.sol.light_energy == entero, "queda lluvia de la partida anterior")
	i._mostrar(true)
	trueno._tormenta = 0
	trueno._nublado = 0.0
	p.velocidad = iba[0]
	p.sigue = iba[1]
	i._llueve = iba[2]
	p.fijo = iba[3]
	l.empezar(i._llueve)
	p.set_process(true)
	return {"sol": [entero, snappedf(llueve, 0.01), snappedf(menos, 0.01)]}
