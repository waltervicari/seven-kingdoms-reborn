# La raíz de todo edificio que se construye, se daña y se derrumba pieza por pieza. Le pasa al nodo "Piezas" (piezas3d.gd) lo que le va diciendo el
# juego, y avisa cuando terminó de caer. Es la misma para todos: uno nuevo lleva este guion en la raíz y, al lado de "Modelo", el nodo Piezas con sus
# datos y su material. Nada de Obra, Ruina, fuego_, sano_ ni dano_: eso es de los edificios simples, y el juego no los toca cuando están estos métodos.
# Qué llega y cuándo, en edificio3d.gd; cómo se hacen las piezas, en docs/obra-y-derrumbe.md. GPL-3.0-or-later. Parte de 7k-moderno.
class_name EdificioVivo
extends Edificio3D

## Ya terminó de caer o de desarmarse: se puede sacar.
signal termino
## Un golpe pesado, para el sonido: ver Piezas3D.golpe.
signal golpe(lugar: Vector3, fuerza: float, material: String)

@onready var piezas: Piezas3D = $Piezas


func _ready() -> void:
	piezas.numero = numero
	piezas.termino.connect(termino.emit)
	piezas.golpe.connect(golpe.emit)


func pintar(de: Node = self) -> void:
	super(de)
	if de == self and is_node_ready():
		piezas.repintar(COLORES[reino])


## Una vez, al empezar la partida, con la escena todavía afuera del árbol: que la primera obra no dé un tirón.
func preparar() -> void:
	var suyas: Piezas3D = $Piezas
	Piezas3D.preparar(suyas.datos, suyas.material)


## A medio construir y con lo que arde: es todo lo que la placa no dibujó todavía. Ver edificio3d.gd.
func ensayar() -> Material:
	piezas.ensayar()
	return piezas.material


## avance de 0 a 1, de los puntos de vida mientras se construye.
func obra(avance: float, trabajando: bool) -> void:
	piezas.obra(avance, trabajando)


## De 0 a 1, ya terminado.
func vida(parte: float) -> void:
	piezas.vida(parte)


## Si tiene llamas: donde cae así, el suelo queda quemado.
func arde() -> bool:
	return piezas.arde()


## "destruido", "vendido" o "cancelado". Después avisa con termino.
func terminar(por_que: String) -> void:
	piezas.pegado = pegado
	piezas.terminar(por_que)


func pausa(si: bool) -> void:
	piezas.pausa(si)


func a_la_vista(si: bool) -> void:
	piezas.a_la_vista(si)


## Lejos de la cámara no trabaja: ver Piezas3D.cerca().
func cerca(si: bool) -> void:
	piezas.cerca(si)


## Construyen encima de la ruina: se va en poco más de un segundo.
func apurar() -> void:
	piezas.apurar()
