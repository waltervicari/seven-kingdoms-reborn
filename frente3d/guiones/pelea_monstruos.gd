# Cómo se ve pelear a los monstruos: qué golpe dan, cuándo les llega, qué tan cerca se ponen y cuánto los mueve lo que reciben. Es sólo dibujo: lee la foto y no cambia
# nada. Trabaja para Pelea3D, que reparte los golpes de todos, y usa su Lucha; el cuerpo lo mueve Gestos, igual que a la gente.
#
# La simulación saca vida en el último cuadro del ataque, y el que tira suelta el tiro en uno del medio. FICHA dice en qué segundo de cada movimiento toca el
# arma: hasta ahí el movimiento se estira lo que haga falta, casi todo al cargar, así el golpe en sí conserva su velocidad; después sigue a su paso.
#
# PARA EL QUE REHACE LOS MOVIMIENTOS DE UNO (arte/unidades/NOMBRE.py): con agregarle estos nombres se usan solos.
#   guardia-loop   entre golpe y golpe. Si no está va "quieto", que se ve como que dejó de pelear. Los ataques empiezan y terminan en ella
#   golpeado       medio segundo, recibiendo. Si no está, el golpe sólo lo inclina
#   morir_2        para adelante, si le pegaron de atrás
#   atacar_3...    más golpes: hay que sumarlos a la FICHA. Se alternan con el que dice la simulación, nunca tres veces seguidas el mismo
# Y si cambia un ataque, su renglón de la FICHA: el segundo en que toca, y hasta dónde llega, que lo mide «./sk probar unidades» y avisa si no coincide.
# Verlo pelear: pruebas/unidades/pelea_monstruo.sh NOMBRE. GPL-3.0-or-later. Parte de 7k-moderno.
class_name PeleaMonstruos
extends RefCounted

const CUADRO := 1.0 / 12.0
## De cada ataque, en qué segundo toca y a cuántos casilleros del medio llega el arma ahí; si pega de costado, a cuánto del medio se la busca. "pesa": cuánto menos lo corre un golpe que a una persona. "empuja": cuánto
## más corre él a quien le pega. "queda": hasta dónde va su "morir", si después el movimiento lo entierra: de enterrarlo se ocupa Entidades3D, varios segundos más tarde
const FICHA := {
	&"deezboanz": {"pesa": 0.8, "empuja": 1.1, "atacar_1": [0.50, 1.36]},
	&"rattus": {"pesa": 0.9, "empuja": 1.0, "atacar_1": [0.4167, 1.12], "atacar_2": [0.4167, 1.06]},
	&"broosken": {"pesa": 1.6, "empuja": 1.7, "atacar_1": [1.0, 1.38]},
	&"haubudam": {"pesa": 2.6, "empuja": 2.0, "atacar_1": [0.3333, 1.32], "atacar_2": [0.3333, 1.34]},
	&"pfith": {"pesa": 0.9, "empuja": 1.1, "atacar_1": [0.42, 1.26], "atacar_2": [0.50, 1.12]},
	&"rokken": {"pesa": 5.0, "empuja": 2.2, "atacar_1": [0.4667, 1.03], "atacar_2": [0.6667, 1.14]},
	&"doink": {"pesa": 1.0, "empuja": 1.0, "atacar_1": [0.42, 0.00]},
	&"wyrm": {"pesa": 1.6, "empuja": 1.3, "atacar_1": [0.4167, 1.34], "atacar_2": [0.50, 1.31]},
	&"droog": {"pesa": 1.8, "empuja": 1.8, "atacar_1": [0.50, 1.27], "atacar_2": [0.50, 1.28]},
	&"ick": {"pesa": 0.8, "empuja": 1.0, "atacar_1": [0.4167, 0.99], "atacar_2": [0.50, 0.98]},
	&"sauroid": {"pesa": 1.8, "empuja": 1.7, "atacar_1": [0.4667, 1.23], "atacar_2": [0.50, 1.17]},
	&"karrotten": {"pesa": 1.2, "empuja": 1.2, "atacar_1": [0.6333, 1.21], "atacar_2": [0.5833, 1.22]},
	&"holgh": {"pesa": 1.5, "empuja": 1.5, "atacar_1": [0.42, 1.38], "atacar_2": [0.60, 1.38]},
}


const TIRA := 5                      # UNIDAD_CUADRO en el que el Doink, el único que pelea de lejos, tiene el tiro por salir: uno menos que el de la tabla de ataques
const TOCA := 0.10                   # cuánto se mete el arma en el cuerpo del otro
const CONTRA_LA_PARED := 0.55        # a qué distancia tiene la pared el que le pega a un edificio
const SE_CORRE := [-0.50, 0.40]      # lo más que se para atrás o se adelanta de su casillero para que el arma llegue justo
const SALE_A := 0.9                  # y a qué velocidad, en casilleros por segundo
## Cuándo suena cada ataque en el juego: su sonido y en qué cuadro lo pide. El golpe es en el último, y se lo hace esperar hasta ahí (sonido.gd). El tercero, cuántos
## pasos tarda esa onda en llegar a lo más fuerte
const SUENA := {
	&"deezboanz": [["SK_A1", 4, 0.2]], &"rattus": [["LY_A1", 3, 0.1]], &"broosken": [["HO_A1", 3, 0.6]], &"haubudam": [["ET_A1", 3, 0.9], ["ET_A1", 2, 0.9]],
	&"pfith": [["GI_A1", 3, 0.1], ["GI_A1", 3, 0.1]], &"rokken": [["RO_A1", 1, 0.8], ["RO_A2", 2, 1.4]], &"wyrm": [["GI_A1", 4, 0.1], ["HO_A1", 7, 0.6]],
	&"droog": [["VI_A1", 6, 0.2], ["VI_A1", 6, 0.2]], &"ick": [["LY_A1", 4, 0.1], ["LY_A1", 5, 0.1]], &"sauroid": [["VI_A1", 5, 0.2]], &"karrotten": [["ET_A1", 6, 0.9]],
	&"holgh": [["VI_A1", 4, 0.2], ["VI_A1", 6, 0.2]],
}

var pelea: Pelea3D:                  # sin sujetarla: es la dueña de ésta, y si las dos se sujetan no se borra ninguna, ni su partida, ni el suelo que mira Rust (90 MB por carga)
	get: return _de.get_ref()
	set(una): _de = weakref(una)
var _de: WeakRef
var suenan := {}                     # sonido -> cuántos pasos tiene que esperar el que se pidió en esta foto


static func sabe(s: Entidades3D.Ser) -> bool:
	return s.clase == 77 and s.tropa != null and FICHA.has(s.tropa.name)


## Uno que ataca, o que todavía hace algo de una pelea; i, dónde empieza su fila en u. Va después de leer su acción y su cuadro.
func paso(s: Entidades3D.Ser, u: PackedInt32Array, i: int) -> void:
	var l := s.lucha
	if l == null:
		if not sabe(s):
			return
		l = Pelea3D.Lucha.new()
		s.lucha = l
	var ataca := s.accion == Entidades3D.ATACA
	l.t0 = l.t1
	l.seguido = false
	if ataca and s.cuadro > 1:
		var dir := u[i + Simulacion.UNIDAD_DIR]
		if l.que != Pelea3D.ATACA or s.cuadro <= l.venia:
			_empezar(s, l, dir)
		l.dir = dir
		l.t0 = (s.cuadro - 2) * CUADRO
		l.t1 = l.t0 + CUADRO
		if s.cuadro == s.cuadros - 1 and not _tira(s):
			pelea._amagan.append(s)
		var suyos: Array = SUENA.get(s.tropa.name, [])
		if s.ataque < suyos.size() and s.cuadro == suyos[s.ataque][1] + 1:
			suenan[suyos[s.ataque][0]] = s.cuadros - suyos[s.ataque][1] - suyos[s.ataque][2]
	elif l.que == Pelea3D.ATACA:
		if l.venia >= l.cuadros:             # pegó recién: el movimiento sigue de largo y se recoge, aunque la simulación ya diga cuál es el próximo
			if not _tira(s):
				pelea._pegan.append(s)
				l.t0 = l.tarda
			l.que = Pelea3D.TERMINA
			l.t1 = l.t0 + CUADRO
		else:                                # lo dejó por la mitad
			l.que = Pelea3D.GUARDIA
			l.t1 = 0.0
		l.quieto = 0
	elif l.que == Pelea3D.TERMINA or l.que == Pelea3D.RECIBE:
		l.t1 = l.t0 + CUADRO
		if (l.corrido(l.t0) if l.tarda else l.t0) >= s.tropa.clips[l.clip][1]:
			l.que = Pelea3D.GUARDIA
			l.quieto = 0
	elif l.que == Pelea3D.GUARDIA:
		l.quieto += 1
		if l.quieto > Pelea3D.ATENTO and not ataca:
			l.que = Pelea3D.NADA
	if l.que and (s.accion == Entidades3D.MARCHA or s.accion == Entidades3D.PLAYA or s.parada == 0):
		l.que = Pelea3D.NADA
	l.venia = s.cuadro if ataca else 1


static func _tira(s: Entidades3D.Ser) -> bool:
	return s.tropa.name == &"doink"


# El golpe que dice la simulación. Si ya van dos iguales y sabe otro, el otro: con uno solo, una pelea larga es siempre lo mismo
func _empezar(s: Entidades3D.Ser, l: Pelea3D.Lucha, dir: int) -> void:
	var f: Dictionary = FICHA[s.tropa.name]
	var golpe := s.ataque + 1
	if not f.has("atacar_%d" % golpe) or not s.tropa.clips.has("atacar_%d" % golpe):
		golpe = 1
	l.cuenta = l.cuenta + 1 if golpe == l.golpe else 0
	if l.cuenta >= 2:
		for k in range(1, 4):
			var otro := (golpe + k - 1) % 4 + 1
			if otro != golpe and f.has("atacar_%d" % otro) and s.tropa.clips.has("atacar_%d" % otro):
				golpe = otro
				l.cuenta = 0
				break
	l.golpe = golpe
	l.clip = "atacar_%d" % golpe
	l.que = Pelea3D.ATACA
	l.cuadros = s.cuadros
	l.quieto = 0
	l.pega = f[l.clip][0]
	l.tarda = ((TIRA if _tira(s) else s.cuadros - 1)) * CUADRO
	l.a_destiempo = 0.6 + 0.8 * fmod(s.azar * 17.0 + (s.numero % 97) * 0.618, 1.0)      # qué tan enseguida levanta el arma: si no, varios iguales pegan como uno solo
	l.adelanta = 0.0
	if not _tira(s):
		var lejos := 1.414 if dir & 1 else 1.0
		var r := pelea._quien(s.casilla, Pelea3D.HACIA[dir & 7])
		if r == null:
			lejos = CONTRA_LA_PARED * lejos
		elif r.clase == 72 and r.lucha and r.lucha.que:      # el que pelea se le echa encima
			lejos -= 0.42 if dir & 1 else 0.24
		l.adelanta = clampf(lejos + TOCA - float(f[l.clip][1]), SE_CORRE[0], SE_CORRE[1])


## En qué segundo del movimiento va, si hace "u" que empezó: sale parejo, se demora arriba, y toca a la velocidad con la que se lo dibujó.
static func momento(l: Pelea3D.Lucha, u: float) -> float:
	if u >= l.tarda:
		return l.pega + u - l.tarda
	var x := u / l.tarda
	var y := 1.0 - x
	return x * x * (3.0 - 2.0 * x) * l.pega + x * y * l.tarda * (y * minf(l.a_destiempo, 2.0 * l.pega / l.tarda) - x)


static func hasta(s: Entidades3D.Ser, t: float) -> float:
	return minf(t, FICHA[s.tropa.name].get("queda", INF)) if sabe(s) else t


## Cuánto lo corre un golpe, contra lo que corre a una persona.
static func cede(s: Entidades3D.Ser) -> float:
	return 1.0 / FICHA[s.tropa.name].pesa if sabe(s) else 1.0


static func empuja(s: Entidades3D.Ser) -> float:
	return FICHA[s.tropa.name].empuja if sabe(s) else 1.0


## Dónde queda, en ese momento, lo que de pie está en el medio del cuerpo a esa parte de su altura.
static func tronco(t: Tropa, hueso: String, a_que_alto: float, clip: String, segundos: float) -> Vector3:
	return t.punto(Vector3(0.0, t.alto * a_que_alto, 0.0), hueso, clip, segundos)


## A los cuántos segundos de empezar a caer tiene el pecho en el suelo: para el charco (sangre3d.gd).
static func llega_al_suelo(t: Tropa, clip: String) -> float:
	var fin := tronco(t, "pecho", 0.75, clip, 99.0).y + 0.12
	var a: float = t.clips[clip][1]
	while a > 0.1 and tronco(t, "pecho", 0.75, clip, a).y <= fin:
		a -= CUADRO / 2.0
	return a


## Hasta dónde llega para adelante lo que está entre la rodilla y la cabeza de una persona, y no muy al costado, en ese momento.
static func medir(t: Tropa, clip: String, segundos: float, ancho := 0.35) -> float:
	var a := t._cerca.multimesh.mesh.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var h: PackedByteArray = a[Mesh.ARRAY_CUSTOM0]
	var w: PackedByteArray = a[Mesh.ARRAY_CUSTOM1]
	var img: Image = t._movimientos.huesos
	var y := roundi(t.fila(clip, segundos))
	var r := 0.0
	for i in v.size():
		var p := Vector3.ZERO
		for k in 4:
			var peso := w[i * 4 + k] / 255.0
			if peso > 0.0:
				for e in 3:
					var c := img.get_pixel(h[i * 4 + k] * 3 + e, y)
					p[e] += (c.r * v[i].x + c.g * v[i].y + c.b * v[i].z + c.a) * peso
		if p.y > 0.25 and p.y < 1.15 and absf(p.x) < ancho:
			r = maxf(r, p.z)
	return r
