# El poder del genio y el de uNkulunkulu: acá se averigua a quién le toca, como en UnitGod::cast_power; lo que se ve es de poder_genio.gd y poder_unkulunkulu.gd.
#   El genio      los enemigos que alcanza le pierden lealtad a su rey, de miedo.
#   uNkulunkulu   un general zulú propio manda mejor, esté a la intemperie o adentro de su fuerte.
# Es sólo aspecto: qué hacen está en la simulación. 7k-moderno. GPL-3.0-or-later.
class_name PoderHumo
extends Node3D

const MOGOL := 9                     # GOD_*
const ZULU := 10
const RAZA_ZULU := 10                # RACE_ZULU
const FUERTE := 5                    # FIRM_CAMP
const DE := {"genio": MOGOL, "unkulunkulu": ZULU}

var mapa: Mapa3D
var genio := PoderGenio.new()
var viejo := PoderUnkulunkulu.new()


func _ready() -> void:
	for n: Node3D in [genio, viejo]:
		n.set("mapa", mapa)
		add_child(n)


static func atiende(dios: int) -> bool:
	return dios in [MOGOL, ZULU]


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	genio.empezar(delta)
	viejo.empezar(delta)


## Un dios usó su poder. donde: x, z del mundo. A qué general zulú le toca se mira en la foto; a quiénes asusta el genio llega después, en foto().
func lanzar(dios: int, id: int, reino: int, donde: Vector2, sim: Simulacion) -> void:
	var c := Vector2i((donde + Vector2.ONE * Mapa3D.MITAD).floor())
	if dios == MOGOL:
		genio.lanzar(id, c)
		return
	var a := []
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if char(u[i + Simulacion.UNIDAD_CLASE]) != "H":
			continue
		var d := Vector2i((Vector2(Entidades3D.mundo(u[i + Simulacion.UNIDAD_X]), Entidades3D.mundo(u[i + Simulacion.UNIDAD_Y])) + Vector2.ONE * Mapa3D.MITAD).floor()) - c
		if u[i + Simulacion.UNIDAD_REINO] == reino and d == Vector2i.ZERO and u[i + Simulacion.UNIDAD_RAZA] == RAZA_ZULU and u[i + Simulacion.UNIDAD_RANGO] > 0:
			a.append(u[i + Simulacion.UNIDAD_ID])
	var fuerte := Rect2i()           # el general puede estar adentro del suyo
	var e := sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		if e[i + Simulacion.EDIFICIO_REINO] == reino and e[i + Simulacion.EDIFICIO_TIPO] == FUERTE:
			var esquina := Vector2i(e[i + Simulacion.EDIFICIO_X1], e[i + Simulacion.EDIFICIO_Y1])
			var suyo := Rect2i(esquina, Vector2i(e[i + Simulacion.EDIFICIO_X2], e[i + Simulacion.EDIFICIO_Y2]) - esquina + Vector2i.ONE)
			if suyo.has_point(c):
				fuerte = suyo
	viejo.lanzar(id, Vector2(c) + Vector2.ONE * (0.5 - Mapa3D.MITAD), a, fuerte)


## A quiénes les sacó lealtad de verdad: lo cuentan las reglas en el momento en que pasa, que es cuando el genio suelta su poder.
func foto(sim: Simulacion) -> void:
	var a := sim.asustadas()
	for i in range(0, a.size(), Simulacion.ASUSTADA_CAMPOS):
		genio.asusta(a[i + Simulacion.ASUSTADA_DIOS], a[i + Simulacion.ASUSTADA_ID])


## Uno de los dos en este cuadro: cómo se dibujó y qué hace.
func ser(id: int, nombre: String, donde: Transform3D, clip: String, t: float, azar: float) -> void:
	if nombre == "genio":
		genio.ser(donde, clip, t, azar)
	else:
		viejo.ser(id, donde, clip, t, azar)


## Después de poner a todos. lugares: id -> dónde quedó cada uno. delta = 0 en pausa.
func subir(lugares: Dictionary, delta: float) -> void:
	genio.subir(lugares, delta)
	viejo.subir(lugares, delta)
