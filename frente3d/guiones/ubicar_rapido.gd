# El lado de Godot de rust/src/ubicar.rs: dónde se ve cada persona en pie y en qué pose. Con cada foto le cuenta a Rust lo que decide el resto del juego (de qué cuerpo es,
# su herida, su pelea); en cada cuadro le pide las filas de todas juntas, una llamada, y las deja en su Tropa. Lo que no es gente, y el que cae, lo sigue haciendo
# Entidades3D: soltar() le devuelve a cada uno lo suyo, por donde iba.
#
# Con las dos a la par (Rapido.LAS_DOS) manda Entidades3D como siempre, y acá se comparan las filas, los lugares y las sacudidas.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name UbicarRapido
extends RefCounted

const POR_UNO := Tropa.POR_UNO

var manda := false                   # lo de Rust es lo que se ve
var a_mano := {}                     # id -> los que no son de Rust
var cambian: Array[Entidades3D.Ser] = []      # los que en esta foto aparecieron o cambiaron de cuerpo, de vida o de tiro. Los suma Entidades3D: mirarlos a todos cuesta casi lo que se gana

var _r: Object
var _e: Entidades3D
var _cuerpos := {}                   # Tropa -> su número
var _tropas: Array[Tropa] = []
var _clips := {}                     # movimiento -> su número
var _nombres: Array[String] = []
var _anotados := {}                  # id -> su fila, su lugar y su asoma, de Entidades3D
var _cuadro := 0


static func nueva(e: Entidades3D) -> UbicarRapido:
	var r := Rapido.pieza(&"Ubicar")
	if r == null:
		return null
	var u := UbicarRapido.new()
	u._r = r
	u._e = e
	u.manda = Rapido.elegido() == Rapido.RUST
	var tiran := PackedInt32Array()
	for raza: int in Gente.TIRAN:
		for ataque: int in Gente.TIRAN[raza]:
			tiran.append_array([raza, ataque])
	var bien: bool = r.empezar(PackedInt32Array([Simulacion.UNIDAD_CAMPOS, Simulacion.UNIDAD_ID, Simulacion.UNIDAD_CLASE, Simulacion.UNIDAD_MOVIL, Simulacion.UNIDAD_REINO, Simulacion.UNIDAD_X, Simulacion.UNIDAD_Y, Simulacion.UNIDAD_X_ANTES, Simulacion.UNIDAD_Y_ANTES,
			Simulacion.UNIDAD_SEGUIDA, Simulacion.UNIDAD_DIR, Simulacion.UNIDAD_ACCION, Simulacion.UNIDAD_CUADRO, Simulacion.UNIDAD_ESPERA, Simulacion.UNIDAD_GUARDIA, Simulacion.UNIDAD_RAZA, Simulacion.UNIDAD_ATAQUE]), tiran, Sangre3D.SECA, e.mapa.relieve)
	return u if bien else null


# ---------- con cada foto

func antes_de_la_foto() -> void:
	if not manda:
		return
	var v: PackedFloat64Array = _r.sacudidas()
	for i in range(0, v.size(), 4):
		var s: Entidades3D.Ser = _e._seres.get(int(v[i]))
		if s and s.lucha:
			s.lucha.hace = v[i + 1]
			s.lucha.viene = Vector2(v[i + 2], v[i + 3])


## Después de que todos leyeron la suya.
func foto(u: PackedInt32Array) -> void:
	var colores := PackedColorArray()
	for c in _e.colores:
		colores.append(c.srgb_to_linear())
	_r.foto(u, colores, _e._numero)
	var suyos := PackedFloat64Array()
	for s in cambian:
		if s.clase != 72 or s.accion == Entidades3D.MUERE or s.tropa == null or s.movil != 76:
			if s.en_rapido:
				soltar(s)
			a_mano[s.id] = s
			continue
		if manda and s.en_rapido == null:
			s.en_rapido = self
			a_mano.erase(s.id)
		suyos.append_array([s.id, _cuerpo(s.tropa), s.falta, s.herido_en, s.sangro, s.tiro])
	cambian.clear()
	var luchas := PackedFloat64Array()
	for s: Entidades3D.Ser in _e.pelea.pelean.values():
		var l := s.lucha
		if s.clase != 72 or l == null and s.dada == null:
			continue
		if l == null:
			s.dada = null
			luchas.append_array([s.id, 0, 0, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
			continue
		var otra := l != s.dada
		var recien := otra or l.en == s.numero
		if l.que or recien or s.dado_que:
			s.dada = l
			s.dado_que = l.que
			luchas.append_array([s.id, otra, recien, l.que, _clip(l.clip), l.t0, l.t1, l.seguido, l.pega, l.a_destiempo, l.cuenta, l.quieto, l.hace, l.fuerza, l.empuja.x, l.empuja.y, l.viene.x, l.viene.y])
	if suyos:
		_r.suyos(suyos)
	if luchas:
		_r.luchas(luchas)


func _clip(nombre: String) -> int:
	if not _clips.has(nombre):
		_clips[nombre] = _r.clip(nombre)
		while _nombres.size() <= _clips[nombre]:
			_nombres.append(String(_r.nombre(_nombres.size())))
	return _clips[nombre]


func _cuerpo(t: Tropa) -> int:
	if not _cuerpos.has(t):
		var clips := PackedFloat64Array()
		for n: String in t.clips:
			clips.append_array([_clip(n), t.clips[n][0], t.clips[n][1], t.clips[n][2]])
		_cuerpos[t] = _r.sumar_cuerpo(clips, PackedFloat64Array(t._tallas), PackedInt32Array(t.caminan.map(_clip)), PackedFloat64Array(t.pasos), t.con_heridas, t._datos.size() / POR_UNO)
		_tropas.append(t)
	return _cuerpos[t]


## Sigue el guion, por donde iba. El orden es el de Ubicar::soltar(), en ubicar.rs.
func soltar(s: Entidades3D.Ser) -> void:
	s.en_rapido = null
	s.dada = null
	a_mano[s.id] = s
	var v: PackedFloat64Array = _r.soltar(s.id)
	if not v:
		return
	s.visto_en = Vector2(v[0], v[1])
	s.rumbo = v[2]
	s.a_la_vista = v[3] != 0.0
	s.alto = v[4]
	s.corrido = v[5]
	s.pisa = Vector2(v[6], v[7])
	s.piso = v[8]
	s.clip = _nombres[int(v[9])]
	s.t = v[10]
	s.herida = v[11]
	var g := s.gesto
	g.quieto_en = Vector2(v[12], v[13])
	g._donde = Vector2(v[14], v[15])
	g.rumbo = v[16]
	g.quieto_hacia = v[17]
	g.sin_mezclar = v[18] != 0.0
	g.de = _tropas[int(v[19])] if v[19] >= 0.0 else null
	g._talla = v[20]
	g._camina = _nombres[int(v[21])]
	g._paso_suyo = v[22]
	g._nuevo = v[23] != 0.0
	g._alto = v[24]
	g._gira = v[25]
	g._gira_alto = v[26]
	g._fase = v[27]
	g._paso = v[28]
	g._anduvo = v[29]
	g._clip = _nombres[int(v[30])]
	g._anda = v[31] != 0.0
	g._vuelve = v[32] != 0.0
	g._desde = v[33]
	g._dura = v[34]
	g._t = v[35]
	g._anda1 = v[36] != 0.0
	g._vuelve1 = v[37] != 0.0
	g._desde1 = v[38]
	g._dura1 = v[39]
	g._t1 = v[40]
	g._anda2 = v[41] != 0.0
	g._vuelve2 = v[42] != 0.0
	g._desde2 = v[43]
	g._dura2 = v[44]
	g._t2 = v[45]
	g._hecho = v[46]
	g._ritmo = v[47]
	g._hecho1 = v[48]
	g._ritmo1 = v[49]
	g._arranca = v[50] != 0.0
	g._rapido = v[51] != 0.0
	g._zurdo = v[52] != 0.0
	g._hasta = v[53]
	g._espera = int(v[54])
	g._veces = int(v[55])
	g._reposa = v[56] != 0.0
	g._girado = INF
	if s.lucha and v.size() > 57:
		s.lucha.hace = v[57]
		s.lucha.corre = Vector2(v[58], v[59])
		s.lucha.llega = Vector2(v[60], v[61])
		s.lucha.viene = Vector2(v[62], v[63])
		s.lucha.sale = v[64]


## Lo que miran las marcas y la sangre de una que sigue en pie.
func al_dia(s: Entidades3D.Ser) -> void:
	var v: PackedFloat64Array = _r.vista(s.id)
	if not v:
		return
	s.visto_en = Vector2(v[0], v[1])
	s.rumbo = v[2]
	s.gesto.rumbo = v[3]
	s.gesto._clip = _nombres[int(v[4])]
	s.gesto._t = v[5]
	s.gesto._talla = v[6]
	s.gesto.de = _tropas[int(v[7])] if v[7] >= 0.0 else null


func poner_en(s: Entidades3D.Ser) -> void:
	_r.poner_en(s.id, s.ahora, s.accion, s.golpe)


func reapoyar(sectores: PackedInt32Array) -> void:
	_r.reapoyar(sectores, Relieve.SECTOR, Relieve.SECTORES)


# ---------- en cada cuadro

func cuadro(alfa: float, delta: float, medio: Vector2, radio: float) -> void:
	_cuadro += 1
	_anotados.clear()
	_de_rust.assign([_e.lugares, _e.asoma] if manda else [{}, {}])
	_con_gente = _r.cuadro(alfa, delta, _e._pasa, medio, radio, _e.todas, _e._reloj, _e.sangre.reloj, Tropa.con_sangre, _de_rust[0], _de_rust[1])
	if manda:
		for k in _con_gente:
			var t := _tropas[k]
			var datos: PackedFloat32Array = _r.datos(k)
			if datos.size() < t._datos.size():      # el guion la agrandó, para los que caen
				datos.resize(t._datos.size())
			t._datos = datos
			t.cuantos = _r.cuantos(k)


var _de_rust: Array[Dictionary] = []
var _con_gente := PackedInt32Array()


## Lo que acaba de dibujar el guion.
func anotar(s: Entidades3D.Ser) -> void:
	if s.clase == 72 and s.tropa and s.movil == 76 and s.accion != Entidades3D.MUERE:
		_anotados[s.id] = _todo(s.tropa.ultima_fila(), s.id, _e.lugares, _e.asoma)


# La fila, el lugar y dónde asoma, en una sola tira
static func _todo(fila: PackedFloat32Array, id: int, lugares: Dictionary, asoma: Dictionary) -> PackedFloat32Array:
	var l: Vector3 = lugares.get(id, Vector3.INF)
	var a: Vector3 = asoma.get(id, Vector3.ZERO)
	fila.append_array([l.x, l.y, l.z, a.x, a.y, a.z])
	return fila


func comparar() -> void:
	var son := 0
	for k in _con_gente:
		var datos: PackedFloat32Array = _r.datos(k)
		var quienes: PackedInt64Array = _r.quienes(k)
		son += quienes.size()
		for i in quienes.size():
			var id := quienes[i]
			Rapido.comparar("ubicar " + _tropas[k].name, _cuadro, id, _anotados.get(id, PackedFloat32Array()), _todo(datos.slice(i * POR_UNO, (i + 1) * POR_UNO), id, _de_rust[0], _de_rust[1]))
	if son != _anotados.size():
		Rapido.comparar("ubicar, cuántas a la vista", _cuadro, 0, [_anotados.size()], [son])
	var v: PackedFloat64Array = _r.peleas()
	for i in range(0, v.size(), 5):
		var s: Entidades3D.Ser = _e._seres.get(int(v[i]))
		if s and s.lucha:
			Rapido.comparar("ubicar, la sacudida", _cuadro, s.id, [s.lucha.hace, s.lucha.sale, s.lucha.corre.x, s.lucha.corre.y], [v[i + 1], v[i + 2], v[i + 3], v[i + 4]])


## Para medir: pasar de uno a otro con la partida andando.
func mandar(si: bool) -> void:
	manda = si
	for s: Entidades3D.Ser in _e._seres.values():
		if s.en_rapido:
			soltar(s)
		s.dada = null
		s.dado_que = 0
		cambian.append(s)
	_r.vaciar()
	a_mano.clear()
	foto(_e.sim.unidades())


func cuantas() -> int:
	return _r.cuantas()


func equivocarse(id: int, dentro_de: int) -> void:
	_r.equivocarse(id, dentro_de)
