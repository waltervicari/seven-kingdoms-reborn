# Lo que un incendio le hace al suelo: la mancha chamuscada que queda donde ardió, los rescoldos y el resplandor sobre lo que hay al lado; y las brasas y el humo que suben de las
# llamas. Es sólo dibujo: sale de las llamas que ya se ven (tiros3d.gd) y no va a la partida guardada; al cargar una, está quemado lo que arde en ese momento.
#
# Lo quemado es un mapa de un punto por casillero: cuánto se quemó, cuánto calor queda y hasta qué altura (la del árbol, si hay). Se pinta sobre lo que ya se dibujó (suelo, pasto, el pie de los troncos y de las paredes),
# leyendo la profundidad, sólo adentro de cajas de LADO casilleros donde hay algo. No toca el sombreador del terreno ni el del pasto. Tres órdenes de dibujo, y ninguna si nada arde ni
# ardió hace poco. 7k-moderno. GPL-3.0-or-later.
class_name Quemado3D
extends Node3D

# Los segundos son a la velocidad de siempre: con la partida más rápida pasan más rápido, como en las obras (partida3d.gd: _al_ritmo), y nunca más de 8 veces. Así,
# a la mayor, una mancha dura 10 segundos de los de verdad: se llega a ver
const DURA := 80.0                   # segundos desde que se apaga hasta que no se nota más. Hasta la cuarta parte está entera, y después se va a manchones
const SE_ENFRIA := 7.0               # los rescoldos
const SE_QUEMA := 2.5                # lo que tarda en ponerse negro
const EN_ESCOMBROS := 9.0            # lo que sigue quemándose un edificio después de caer ardiendo
const LADO := 4                      # casilleros de cada caja
const MAS_ALTO := 4.0                # un árbol, en el mapa
const DEL_SUELO := 0.9               # hasta dónde llega lo que se pinta donde no hay ninguno
const CADA := 0.25                   # segundos entre dos repasos del mapa
const HUMOS := 34                    # columnas a la vez, como mucho y en la media: con más, un monte que arde no deja ver a la gente
const BOCANADAS := 4                 # por columna

var mapa: Mapa3D

var _cajas := Estelas3D.nodo("res://sombreadores/quemado.gdshader", {}, _caja())
var _brasas := Estelas3D.nodo("res://sombreadores/brasas_de_incendio.gdshader", {}, QuadMesh.new())
var _humo := Estelas3D.nodo("res://sombreadores/humo_de_incendio.gdshader", {"copos": "res://arte/normandos/humo_color.webp"}, QuadMesh.new())
var _cuanto := {}                    # casillero -> cuánto se quemó, de 0 a 1
var _apagado := {}                   # casillero -> a qué hora se apagó; si arde, no está
var _escombros := {}                 # casillero -> hasta qué hora se queman
var _hechas := {}                    # rincón de cada caja -> [cuántos casilleros la necesitan, qué tan alta es]
var _bytes := PackedByteArray()
var _imagen: ImageTexture
var _reloj := 0.0
var _repasado := -1.0


func _ready() -> void:
	_cajas.name = "Quemado"
	_cajas.material_override.render_priority = -1     # abajo de la sangre que cae después y de los anillos de lo elegido
	_brasas.name = "Brasas"
	_humo.name = "Humo"
	_brasas.material_override.render_priority = 3
	_humo.material_override.render_priority = 2
	_bytes.resize(Mapa3D.LADO * Mapa3D.LADO * 4)
	_imagen = ImageTexture.create_from_image(_foto())
	_cajas.material_override.set_shader_parameter("quemado", _imagen)
	_cajas.material_override.set_shader_parameter("agua", Mapa3D.AGUA)
	for n: Node in [_cajas, _brasas, _humo]:
		add_child(n)


## En cada cuadro. vivas: casillero -> cuánto se ve arder, de 0 a 1. de_una: al abrir la partida, lo que arde ya venía ardiendo. delta = 0 en pausa.
func dibujar(vivas: Dictionary, delta: float, de_una: bool) -> void:
	_reloj += delta * Edificio3D.ritmo
	if vivas.is_empty() and _cuanto.is_empty() and _escombros.is_empty():
		_repasado = _reloj                   # la calma no cuenta: si no, el primer fuego ennegrecía de golpe
		return
	if not de_una and _reloj - _repasado < CADA:
		return
	var pasan := _reloj - _repasado
	_repasado = _reloj
	for c: int in vivas:
		_quemar(c, vivas[c], pasan, de_una)
	for c: int in _escombros.keys():
		if _reloj > _escombros[c]:
			_escombros.erase(c)
		elif not vivas.has(c):
			_quemar(c, 0.5, pasan, false)
	for c: int in _cuanto.keys():
		if vivas.has(c) or _escombros.has(c):
			continue
		if not _apagado.has(c):
			_apagado[c] = _reloj
		var hace: float = _reloj - _apagado[c]
		var queda: float = _cuanto[c] * (1.0 - smoothstep(0.25, 1.0, hace / DURA))
		if hace >= DURA:
			_cuanto.erase(c)
			_apagado.erase(c)
			_sumar(c, -1)
		_anotar(c, queda, 0.42 * maxf(1.0 - hace / SE_ENFRIA, 0.0))
	_imagen.update(_foto())


## Ahí había algo que se cae ardiendo: su lugar se sigue quemando un rato, sin llamas, y queda chamuscado.
func quemar(donde: Rect2i) -> void:
	for z in range(maxi(donde.position.y, 0), mini(donde.end.y, Mapa3D.LADO)):
		for x in range(maxi(donde.position.x, 0), mini(donde.end.x, Mapa3D.LADO)):
			_escombros[z * Mapa3D.LADO + x] = _reloj + EN_ESCOMBROS


## Las brasas y el humo de esas llamas, cuando las llamas se vuelven a poner: [dónde, cuánto mide, azar] de la más grande de cada casillero a la vista.
func sueltan(llamas: Array[Array]) -> void:
	_brasas.set_meta("cuantos", 0)
	_humo.set_meta("cuantos", 0)
	var mucho: float = Nivel3D.de("particulas")
	var parte := minf(HUMOS * mucho / maxf(llamas.size(), 1.0), 0.6)
	for l in llamas:
		var azar: float = l[2]
		for k in maxi(roundi(4.0 * mucho), 1):
			Estelas3D.poner(_brasas, Transform3D(Basis().scaled(Vector3.ONE * l[1]), l[0]), Color.WHITE, Color(fmod(azar + k * 0.618, 1.0), fmod(azar * 7.0 + k * 0.381, 1.0), 0, 0))
		if fmod(azar * 91.7, 1.0) < parte:
			for k in BOCANADAS:
				Estelas3D.poner(_humo, Transform3D(Basis().scaled(Vector3.ONE * l[1]), l[0]), Color.WHITE, Color((k + azar) / BOCANADAS, fmod(azar * 13.0 + k * 0.618, 1.0), 0, 0))
	Estelas3D.subir_uno(_brasas)
	Estelas3D.subir_uno(_humo)


func _quemar(c: int, arde: float, pasan: float, de_una: bool) -> void:
	if not _cuanto.has(c):
		_cuanto[c] = 0.0
		_sumar(c, 1)
	_cuanto[c] = 1.0 if de_una else minf(_cuanto[c] + pasan / SE_QUEMA * arde, 1.0)
	_apagado.erase(c)
	_anotar(c, _cuanto[c], arde)


func _anotar(c: int, cuanto: float, calor: float) -> void:
	_bytes[c * 4] = int(clampf(cuanto, 0.0, 1.0) * 255.0)
	_bytes[c * 4 + 1] = int(clampf(calor, 0.0, 1.0) * 255.0)
	_bytes[c * 4 + 2] = int(minf(mapa.vegetacion.arbol_en(c).y / MAS_ALTO, 1.0) * 255.0)


func _foto() -> Image:
	return Image.create_from_data(Mapa3D.LADO, Mapa3D.LADO, false, Image.FORMAT_RGBA8, _bytes)


# Un casillero se pinta en su caja y, por el borde deshilachado, también en las de los de al lado
func _sumar(c: int, cuanto: int) -> void:
	var suyas := {}
	for z: int in [-1, 1]:
		for x: int in [-1, 1]:
			suyas[Vector2i((c % Mapa3D.LADO + x) / LADO, (c / Mapa3D.LADO + z) / LADO)] = true
	var alta := maxf(mapa.vegetacion.arbol_en(c).y + 0.2, DEL_SUELO)
	var cambio := false
	for k: Vector2i in suyas:
		if not _hechas.has(k):
			_hechas[k] = [0, DEL_SUELO]
			cambio = true
		_hechas[k][0] += cuanto
		if cuanto > 0 and alta > _hechas[k][1]:
			_hechas[k][1] = alta
			cambio = true
		if _hechas[k][0] == 0:
			_hechas.erase(k)
			cambio = true
	if not cambio:
		return
	_cajas.set_meta("cuantos", 0)
	for k: Vector2i in _hechas:
		var medio := (Vector2(k) + Vector2.ONE * 0.5) * LADO - Vector2.ONE * Mapa3D.MITAD
		var bajo := INF
		var alto := -INF
		for z in 3:
			for x in 3:
				var y := mapa.altura(medio.x + (x - 1) * LADO * 0.5, medio.y + (z - 1) * LADO * 0.5)
				bajo = minf(bajo, y)
				alto = maxf(alto, y)
		alto += _hechas[k][1]
		bajo -= 0.3
		Estelas3D.poner(_cajas, Transform3D(Basis().scaled(Vector3(LADO, alto - bajo, LADO)), Vector3(medio.x, (alto + bajo) * 0.5, medio.y)), Color.WHITE, Color(0, 0, 0, 0))
	Estelas3D.subir_uno(_cajas)


static func _caja() -> BoxMesh:
	return BoxMesh.new()
