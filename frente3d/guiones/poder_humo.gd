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


## Un dios usó su poder. donde: x, z del mundo. Mira en la foto a quién le toca.
func lanzar(dios: int, id: int, reino: int, donde: Vector2, sim: Simulacion) -> void:
	var c := Vector2i((donde + Vector2.ONE * Mapa3D.MITAD).floor())
	var a := []
	var enemigos := _enemigos(sim, reino)
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if char(u[i + Simulacion.UNIDAD_CLASE]) != "H":
			continue
		var d := Vector2i((Vector2(Entidades3D.mundo(u[i + Simulacion.UNIDAD_X]), Entidades3D.mundo(u[i + Simulacion.UNIDAD_Y])) + Vector2.ONE * Mapa3D.MITAD).floor()) - c
		var de: int = u[i + Simulacion.UNIDAD_REINO]
		if dios == MOGOL and de in enemigos and PoderGenio.alcanza(d) \
				or dios == ZULU and de == reino and d == Vector2i.ZERO and u[i + Simulacion.UNIDAD_RAZA] == RAZA_ZULU and u[i + Simulacion.UNIDAD_RANGO] > 0:
			a.append(u[i + Simulacion.UNIDAD_ID])
	if dios == MOGOL:
		genio.lanzar(id, c, a)
		return
	var fuerte := Rect2i()           # el general puede estar adentro del suyo
	var e := sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		if e[i + Simulacion.EDIFICIO_REINO] == reino and e[i + Simulacion.EDIFICIO_TIPO] == FUERTE:
			var esquina := Vector2i(e[i + Simulacion.EDIFICIO_X1], e[i + Simulacion.EDIFICIO_Y1])
			var suyo := Rect2i(esquina, Vector2i(e[i + Simulacion.EDIFICIO_X2], e[i + Simulacion.EDIFICIO_Y2]) - esquina + Vector2i.ONE)
			if suyo.has_point(c):
				fuerte = suyo
	viejo.lanzar(id, Vector2(c) + Vector2.ONE * (0.5 - Mapa3D.MITAD), a, fuerte)


# A quiénes puede atacar ese reino (NationArray::should_attack), hasta donde lo sabe el jugador: los que están en guerra o neutrales. Entre dos reinos ajenos no se
# sabe, y no se marca a nadie
static func _enemigos(sim: Simulacion, reino: int) -> Array:
	var ellos := []
	var propio := 0
	var q := sim.reinos()
	for i in range(0, q.size(), Simulacion.REINO_CAMPOS):
		if q[i + Simulacion.REINO_PROPIO]:
			propio = q[i + Simulacion.REINO_RECNO]
		elif q[i + Simulacion.REINO_RELACION] in [0, 2]:
			ellos.append(q[i + Simulacion.REINO_RECNO])
	return ellos if reino == propio else [propio] if reino in ellos else []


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
