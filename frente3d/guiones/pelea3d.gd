# Cómo se ve pelear a la gente: qué golpe da cada uno y en qué momento va, quién lo recibe y cómo, y para dónde cae el que muere. Es sólo dibujo: lee la
# foto y no cambia nada. La usa entidades3d.gd; los movimientos están en arte/personas/pelea.py.
#
# La simulación pega en el último cuadro de la animación, y cuántos tiene depende de la etnia (5 a 7; análisis 10, 5). Acá el movimiento se estira o se
# encoge lo que haga falta para que la hoja llegue justo cuando la foto baja la vida: en "atacar_1", en el segundo 0,355; en "sigue_12", que va del
# impacto de un golpe al del otro, al final. Mientras no para de pelear va de un "sigue" al otro, que empiezan y terminan en la misma pose: sin mezclas.
#
# Costo: el que no pelea no tiene Lucha. Buscar al rival y a los de al lado se hace una vez por golpe, con el casillero de cada uno (casillas).
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Pelea3D
extends RefCounted

const CUADRO := 1.0 / 12.0
const GOLPE := 0.355                 # el impacto en "atacar_*"
const SIGUE := 0.6                   # y en "sigue_*"
const APURADO := 0.36                # si entre dos golpes hay menos segundos que éstos, no se ve el principio de "sigue_*"
const TAPA := 0.13                   # cuándo recibe el golpe el que hace "cubrirse"
const DESTIEMPO := 0.065             # segundos que se corre, como mucho, lo que hay entre dos golpes: el de al lado, para el otro lado
const SUELTO := 0.11                 # hasta cuándo, después de pegar, se puede terminar el golpe en vez de seguir con otro sin que se note
const ATENTO := 18                   # pasos que sigue en guardia después de pelear
const TIEMBLA := 0.070               # segundos hasta que un golpe lo corre lo máximo
const CORRE_HERIDO := 0.115          # y cuánto, a la altura de la cabeza
const CORRE_CUBIERTO := 0.045        # el golpe que no le sacó vida
const ESPERANDO: Array[String] = ["guardia", "guardia", "guardia_2"]
const HACIA: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0), Vector2i(-1, -1)]
const DE_ESPALDAS := "morir"         # le pegaron de frente
const DE_BOCA := "morir_2"           # de atrás
const A_SU_DERECHA := "morir_3"
const A_SU_IZQUIERDA := "morir_4"

enum { NADA, ATACA, TERMINA, GUARDIA, RECIBE }


class Lucha:
	var que := NADA
	var clip := ""
	var t0 := 0.0                  # el segundo del clip al empezar y al terminar este paso
	var t1 := 0.0
	var seguido := false           # el clip nuevo empieza donde termina el otro: no hay que mezclarlos
	var golpe := 0                 # 1 a 3, el último
	var pega := GOLPE              # cuándo es el impacto en ese clip
	var fin := ""                  # "_l" si el rival está en diagonal
	var dir := 0                   # hacia dónde fue el último
	var cuadros := 6               # de su animación de ataque
	var venia := 1                 # el cuadro de la foto anterior
	var quieto := 0                # pasos seguidos sin golpear
	var cuenta := 0
	var hace := 9.0                # segundos desde que lo golpearon; negativo, si le está por llegar
	var en := -1                   # en qué foto fue: Ser.numero
	var fuerza := 0.0
	var corre := Vector2.ZERO      # cuánto está corrido ahora, a la altura de la cabeza; y lo que todavía le está llegando
	var llega := Vector2.ZERO
	var viene := Vector2.ZERO
	var empuja := Vector2.ZERO     # hacia dónde, en x, z del mundo
	var cae := ""
	var sale := 0.0                # cuánto se le corrió la marca para adelante, en casilleros
	var a_destiempo := 0.0         # cuánto se apura o se demora en cargar el golpe
	var tarda := 0.0               # sólo un monstruo: a los cuántos segundos de haber empezado saca vida, y cuánto se corre para que el arma llegue justo
	var adelanta := 0.0

	## El golpe cae cuando tiene que caer, pero uno levanta el brazo enseguida y el otro se lo guarda: si no, una fila entera pega como un solo hombre
	func corrido(t: float) -> float:
		if tarda:
			return PeleaMonstruos.momento(self, t)
		var u := t / pega
		u *= maxf(1.0 - u, 0.0)
		return t + a_destiempo * u * u


var _casillas := PackedInt32Array()      # quién está en cada una: su id. Puede ser viejo: el que la mira compara con Ser.casilla
var _pegan: Array[Entidades3D.Ser] = []
var _amagan: Array[Entidades3D.Ser] = []      # están por pegar: el de enfrente llega a cubrirse
var _heridos: Array[Entidades3D.Ser] = []
var monstruos := PeleaMonstruos.new()


func _init() -> void:
	_casillas.resize(Mapa3D.LADO * Mapa3D.LADO)
	monstruos.pelea = self


# ---------- con cada foto

## Cambió de casillero.
func esta_en(s: Entidades3D.Ser, x: int, y: int) -> void:
	s.casilla = y / 32 * Mapa3D.LADO + x / 32
	_casillas[s.casilla] = s.id


## La primera vez que pelea con ese cuerpo.
func nueva_lucha(s: Entidades3D.Ser) -> Lucha:
	s.lucha = Lucha.new()
	pelean[s.id] = s
	return s.lucha


## Cae sin que nadie le pegue: para cualquier lado.
func cae_solo(s: Entidades3D.Ser) -> void:
	if not _sabe(s):
		return
	if s.lucha == null:
		nueva_lucha(s)
	s.lucha.cae = _para_donde_cae(s, Vector2.ZERO, 0)


## Le bajó la vida.
func herir(s: Entidades3D.Ser) -> void:
	s.herido = true
	_heridos.append(s)


## Uno que ataca, o que todavía hace algo de una pelea; i, dónde empieza su fila en u. Va después de leer su acción y su cuadro.
func paso(s: Entidades3D.Ser, u: PackedInt32Array, i: int) -> void:
	if s.clase != 72:
		monstruos.paso(s, u, i)
		return
	var l := s.lucha
	if l == null:
		if s.accion != Entidades3D.ATACA or s.tropa == null or not s.tropa.clips.has("sigue_12"):      # los de arte/gente pelean como antes
			return
		l = nueva_lucha(s)
	l.t0 = l.t1
	l.seguido = false
	if s.accion == Entidades3D.ATACA and l.que == ATACA and s.cuadro > 1 and l.venia == s.cuadro - 1 and l.dir == u[i + Simulacion.UNIDAD_DIR]:      # sigue el golpe: es casi siempre
		var faltan := maxi(l.cuadros - l.venia, 1)
		l.t1 += (l.pega - l.t0) / faltan
		l.venia = s.cuadro
		if faltan == 2:
			_amagan.append(s)
		return
	if s.accion == Entidades3D.ATACA and not Gente.tira(s.raza, s.ataque):
		_atacando(s, l, u[i + Simulacion.UNIDAD_ESPERA], u[i + Simulacion.UNIDAD_GUARDIA] > 0, u[i + Simulacion.UNIDAD_DIR])
	else:
		_sin_atacar(s, l)
		if s.golpe > 0 and l.que != RECIBE:      # está tirando
			l.que = NADA
	l.venia = s.cuadro if s.accion == Entidades3D.ATACA else 1


func _atacando(s: Entidades3D.Ser, l: Lucha, espera: int, cubierto: bool, dir: int) -> void:
	var va := s.cuadro > 1
	var termino := l.venia >= l.cuadros or espera > 0
	if not cubierto:                       # parado en el primer cuadro ya dice los del golpe que viene: el segundo ataque de los griegos tiene tres
		l.cuadros = s.cuadros
	if l.venia > 1 and s.cuadro < l.venia and l.que == ATACA and not termino:      # lo dejó por la mitad
		_soltar(l)
		return
	if l.venia > 1 and s.cuadro < l.venia and l.que == ATACA:      # pegó recién
		_pegan.append(s)
		var otro := _elegir(s, l, dir)
		var fin := "_l" if dir & 1 else ""
		var igual := dir == l.dir      # si se dio vuelta hacia otro, no encadena: adelantado como está, los pies barrerían el suelo. Sale de la guardia
		l.seguido = igual
		l.clip = "sigue_%d%d%s" % [l.golpe, otro, fin] if igual else "atacar_%d%s" % [otro, fin]
		l.golpe = otro
		l.fin = fin
		l.pega = SIGUE if igual else GOLPE
		l.t0 = 0.0
		l.quieto = 0
	elif l.que != ATACA:
		if not va and (l.que != NADA or espera > 0):      # todavía no arrancó
			if l.que == NADA:
				l.que = GUARDIA
			_sin_atacar(s, l)
			return
		l.golpe = _elegir(s, l, dir)
		l.fin = "_l" if dir & 1 else ""
		l.clip = "atacar_%d%s" % [l.golpe, l.fin]
		l.que = ATACA
		l.pega = GOLPE
		l.t0 = 0.0
		l.quieto = 0
	elif dir != l.dir:                     # se da vuelta en medio de un golpe: lo saca de nuevo desde la guardia, lo que alcance
		l.fin = "_l" if dir & 1 else ""
		l.clip = "atacar_%d%s" % [l.golpe, l.fin]
		l.pega = GOLPE
		l.t0 = maxf(GOLPE - (l.cuadros - s.cuadro + 1 if va else espera + l.cuadros) * CUADRO * 1.3, 0.0)
	l.dir = dir
	l.quieto = l.quieto + 1 if not va and espera == 0 else 0
	if l.quieto > 2:                       # el rival se corrió, o se murió: vuelve a la guardia
		_soltar(l)
		return
	var faltan := l.cuadros - s.cuadro + 1 if va else espera + l.cuadros - 1 if espera else l.cuadros
	if l.t0 == 0.0 and l.pega == SIGUE and faltan * CUADRO < APURADO:      # no alcanza para recogerse: va directo a cargar el otro
		l.t0 = SIGUE - faltan * CUADRO * 1.7
		l.seguido = false
	l.t1 = l.t0 + (l.pega - l.t0) / maxi(faltan, 1)
	var lado := 1.0 if (s.casilla ^ s.casilla / Mapa3D.LADO) & 1 else -1.0
	l.a_destiempo = lado * (0.45 + 0.55 * fmod(s.azar * 17.0 + l.cuenta * 0.618, 1.0)) * DESTIEMPO * 16.0 * l.pega / SIGUE


# Uno de los otros dos, y si puede ser, no el que está haciendo el de al lado
func _elegir(s: Entidades3D.Ser, l: Lucha, dir: int) -> int:
	l.cuenta += 1
	var a := (l.golpe + hash(s.id * 7919 + l.cuenta) % 2) % 3 + 1 if l.golpe else hash(s.id) % 3 + 1
	var lado := HACIA[(dir + 2) & 7]
	for q: int in [1, -1]:
		var o := _quien(s.casilla, lado * q)
		if o and o.lucha and o.lucha.que == ATACA and o.lucha.golpe == a:
			var b := 6 - a - l.golpe if l.golpe else a % 3 + 1
			return b
	return a


# Los tiros se eligen igual, sin el de al lado: dónde pone los pies
static func otro_tiro(s: Entidades3D.Ser) -> int:
	return (s.tiro + 1 + hash(s.id * 31 + s.numero) % 2) % 3


func _sin_atacar(s: Entidades3D.Ser, l: Lucha) -> void:
	match l.que:
		ATACA:
			_soltar(l)
		TERMINA, RECIBE:
			l.t1 = l.t0 + CUADRO
			if l.t0 >= s.tropa.clips[l.clip][1]:
				l.que = GUARDIA
				l.quieto = 0
		GUARDIA:
			l.quieto += 1
			if l.quieto > ATENTO and s.accion != Entidades3D.ATACA:
				l.que = NADA
	if l.que != NADA and (s.accion == Entidades3D.MARCHA or s.accion == Entidades3D.PLAYA or s.parada == 0):
		l.que = NADA


# Deja de atacar. Recién pegó: termina ese golpe, que es la misma pose. Si no, a la guardia
func _soltar(l: Lucha) -> void:
	l.quieto = 0
	l.t0 = l.corrido(l.t0)
	l.a_destiempo = 0.0
	if l.clip.begins_with("s") and l.t0 < SUELTO:
		l.clip = "atacar_%s%s" % [l.clip[6], l.fin]
		l.t0 += GOLPE
		l.t1 = l.t0 + CUADRO
		l.que = TERMINA
		l.seguido = true
	else:
		l.que = GUARDIA


func _quien(casilla: int, hacia: Vector2i) -> Entidades3D.Ser:
	var x := casilla % Mapa3D.LADO + hacia.x
	var y := casilla / Mapa3D.LADO + hacia.y
	if x < 0 or y < 0 or x >= Mapa3D.LADO or y >= Mapa3D.LADO:
		return null
	var c := y * Mapa3D.LADO + x
	var s: Entidades3D.Ser = seres.get(_casillas[c])
	return s if s and s.casilla == c else null


var seres := {}                      # las de Entidades3D
var pelean := {}                     # id -> las que tienen Lucha: para no buscarlas entre todas (ubicar_rapido.gd). Entidades3D saca a la que ya no está


## Cuando ya se leyeron todos: quién le pegó a quién, de cerca.
func repartir(u: PackedInt32Array) -> void:
	for s in _amagan:
		var r := _quien(s.casilla, HACIA[u[s.fila + Simulacion.UNIDAD_DIR] & 7])
		if r and _libre(r) and hash(r.id + s.lucha.cuenta * 31) % 100 < 60:
			_reaccionar(r, "cubrirse", TAPA - 2.0 * CUADRO)
	for s in _pegan:
		var dir := u[s.fila + Simulacion.UNIDAD_DIR] & 7
		var r := _quien(s.casilla, HACIA[dir])
		if r == null:
			continue
		var de_un_monstruo := s.clase != 72
		_empujar(r, Vector2(HACIA[dir]).normalized(), (CORRE_HERIDO if r.herido else CORRE_CUBIERTO) * PeleaMonstruos.empuja(s), 0 if de_un_monstruo else s.lucha.clip.unicode_at(6) - 48)
		if (r.herido or de_un_monstruo and r.clase == 72) and _libre(r):      # el de un monstruo se siente siempre
			_reaccionar(r, "golpeado_2" if hash(r.id + r.vida_vista) % 3 == 0 else "golpeado", 0.0)
	_amagan.clear()
	_pegan.clear()


## Hacia dónde lo empujó en esta foto un golpe de cerca; Vector2.ZERO si no fue eso. La sangre sale para el mismo lado.
static func le_pegaron(r: Entidades3D.Ser) -> Vector2:
	return r.lucha.empuja if r.lucha and r.lucha.en == r.numero else Vector2.ZERO


## Lo hirió otra cosa, una flecha o un monstruo: lo averigua sangre3d.gd. tarda: en qué parte del paso le llega, para que la sangre y el envión sean a la vez.
func le_dieron(r: Entidades3D.Ser, hacia: Vector2, tarda: float) -> void:
	_empujar(r, hacia, CORRE_HERIDO, 0, tarda * CUADRO)
	if _libre(r):
		_reaccionar(r, "golpeado", -tarda * CUADRO)


## Al final: al que se le va la vida sin que nadie le pegue, por el fuego o el hambre, no lo empuja nada; si cae, cae para cualquier lado.
func los_demas() -> void:
	for r in _heridos:
		r.herido = false
		if r.vida_vista <= 0 and (r.lucha == null or r.lucha.cae == "") and _sabe(r):
			if r.lucha == null:
				nueva_lucha(r)
			r.lucha.cae = _para_donde_cae(r, Vector2.ZERO, 0)
	_heridos.clear()


# Si puede dejar lo que hace para atajarse: no está en medio de un golpe, ni tirando, ni caminando
func _libre(r: Entidades3D.Ser) -> bool:
	if r.accion == Entidades3D.ATACA:
		return r.golpe == 0 and (r.lucha == null or r.lucha.que == GUARDIA)
	return r.accion == Entidades3D.QUIETA and r.parada >= Entidades3D.PACIENCIA and (r.lucha == null or r.lucha.que != RECIBE)


# Los de arte/gente pelean como antes, y lo que no es gente ni un monstruo no pelea así
static func _sabe(r: Entidades3D.Ser) -> bool:
	return r.tropa != null and (r.tropa.clips.has("sigue_12") or PeleaMonstruos.sabe(r))


func _reaccionar(r: Entidades3D.Ser, clip: String, t: float) -> void:
	if not _sabe(r):
		return
	if r.clase != 72:
		if not r.tropa.clips.has("golpeado"):
			return
		clip = "golpeado"
	if r.lucha == null:
		nueva_lucha(r)
	r.lucha.que = RECIBE
	r.lucha.clip = clip
	r.lucha.seguido = false
	r.lucha.a_destiempo = 0.0
	r.lucha.tarda = 0.0
	r.lucha.t0 = t
	r.lucha.t1 = t + CUADRO


func _empujar(r: Entidades3D.Ser, hacia: Vector2, cuanto: float, golpe: int, tarda := 0.0) -> void:
	if r.lucha == null:
		if not _sabe(r):
			return
		nueva_lucha(r)
	var l := r.lucha
	cuanto *= PeleaMonstruos.cede(r)
	if l.hace > 0.08 or cuanto >= l.fuerza:
		l.hace = -tarda
		if tarda == 0.0:
			_envion(l)
		l.en = r.numero
		l.fuerza = cuanto
		l.empuja = hacia
	if r.accion == Entidades3D.MUERE or r.vida_vista <= 0:
		l.cae = _para_donde_cae(r, hacia, golpe)


# golpe: cuál le dieron. El revés (2) lo tira de costado más seguido que los otros
static func _para_donde_cae(r: Entidades3D.Ser, hacia: Vector2, golpe: int) -> String:
	if r.clase != 72:                    # un monstruo, para atrás; para adelante, si sabe y le dieron de atrás
		return DE_BOCA if r.tropa.clips.has(DE_BOCA) and Vector2(sin(r.rumbo_ahora), cos(r.rumbo_ahora)).dot(hacia) > 0.3 else DE_ESPALDAS
	if hacia == Vector2.ZERO:
		return [DE_ESPALDAS, DE_BOCA, A_SU_DERECHA, A_SU_IZQUIERDA][hash(r.id) % 4]
	var frente := Vector2(sin(r.rumbo_ahora), cos(r.rumbo_ahora))
	var azar := fmod(r.azar * 13.7, 1.0) - 0.5
	var gira := frente.angle_to(-hacia) + azar * 1.7 + (0.5 if golpe == 2 else 0.0)      # 0: le vino de adelante
	gira = wrapf(gira, -PI, PI)
	if absf(gira) < PI / 4.0:
		return DE_ESPALDAS
	if absf(gira) > PI * 3.0 / 4.0:
		return DE_BOCA
	return A_SU_DERECHA if gira < 0.0 else A_SU_IZQUIERDA


# ---------- en cada cuadro de pantalla: entidades3d.gd, _poner_soldado. Se llega sólo si el último golpe fue hace menos que DURA

const DURA := 0.45


## Cuánto lo corren en este momento los últimos golpes, a la altura de la cabeza. Uno arriba de otro se suman sin saltos, y en el cuadro del golpe todavía no se corrió.
## pasa: segundos de la simulación, para el que todavía no le llegó. Está también en rust/src/ubicar.rs.
static func sacudida(l: Lucha, delta: float, pasa: float) -> Vector2:
	if l.hace < 0.0:
		l.hace += pasa
		if l.hace >= 0.0:
			l.hace = 0.0
			_envion(l)
	else:
		l.hace += delta
	var x := 2.0 * delta / TIEMBLA
	var k := exp(-x)
	l.corre = (l.corre + x * (l.llega + 0.5 * x * l.viene)) * k
	l.llega = (l.llega + x * l.viene) * k
	l.viene *= k
	return l.corre


static func _envion(l: Lucha) -> void:
	l.viene = (l.viene + l.empuja * (l.fuerza * 3.695)).limit_length(CORRE_HERIDO * 5.0)      # 3,695: así uno solo lo corre justo su fuerza
