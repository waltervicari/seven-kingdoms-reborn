# El lado de Godot de rust/src/marcas.rs: dónde va la marca de cada unidad, y dibujarla. Las personas en pie las toma Rust directo de su Ubicar (ubicar.rs), sin pasar por acá;
# las demás (caravanas, armas, barcos, monstruos) van juntas en una tira. Los nombres, los edificios y lo que va en el suelo siguen en interfaz/marcas.gd.
#
# Con las dos a la par (Rapido.LAS_DOS) dibuja marcas.gd como siempre, y acá se compara cada marca. Ahí todos van en la tira.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name MarcasRapido
extends RefCounted

const ICONOS: Array[String] = ["", "rey", "general", "espia", "soldado", "constructor", "minero", "obrero", "investigador"]      # su número es el de marcas.rs
const CAMPOS := 21             # de cada marca, en estado()

var manda := false
var ubicar: UbicarRapido       # los números de cuerpo y de movimiento son los suyos

var _r: Object
var _i: Interfaz3D
var _coronilla: CoronillaInterfaz
var _leido := -1
var _foto := -1
var _altos := {}               # tipo de unidad -> hasta dónde llega, en esta foto
var _dadas := {}               # Tropa -> true: ya se le contó hasta dónde le llega la cabeza
var _contadas := 0
var _cuadro := 0


## Null si no se la pidió, si no está la biblioteca o si a la gente la ubican los guiones.
static func nueva(i: Interfaz3D, capa: RID, coronilla: CoronillaInterfaz) -> MarcasRapido:
	if i.entidades.ubicar == null:
		return null
	var r := Rapido.pieza(&"Marcas")
	if r == null:
		return null
	var m := MarcasRapido.new()
	m._r = r
	m._i = i
	m._coronilla = coronilla
	m.ubicar = i.entidades.ubicar
	m.manda = Rapido.elegido() == Rapido.RUST
	r.empezar(PackedInt32Array([Simulacion.UNIDAD_CAMPOS, Simulacion.UNIDAD_ID, Simulacion.UNIDAD_ACCION, Simulacion.UNIDAD_VIDA, Simulacion.UNIDAD_VIDA_MAX, Simulacion.UNIDAD_RANGO,
			Simulacion.UNIDAD_ESPIA, Simulacion.UNIDAD_OFICIO, Simulacion.UNIDAD_PROPIA, Simulacion.UNIDAD_REINO]), capa, m.manda, PackedColorArray([TemaInterfaz.VERDE, TemaInterfaz.AMARILLO, TemaInterfaz.ROJO]))
	var figuras := [["insignia_esmalte", Color.WHITE], ["insignia_aro", Color.WHITE]]
	for n in ICONOS.slice(1):
		figuras.append(["figura_" + FigurasInterfaz.EN_EL_MAPA[n][0], FigurasInterfaz.EN_EL_MAPA[n][1]])
	for f: Array in figuras:
		var t := ArteInterfaz.de(f[0])
		r.sumar_figura(t.get_rid(), t.get_height() / float(t.get_width()), f[1])
	return m


## Un cuadro. k: lo que espera Marcas::cuadro(), en marcas.rs. foto: cuántas hubo.
func cuadro(k: PackedFloat64Array, con_vida: Dictionary, en_grupo: Dictionary, siempre: bool, foto: int) -> void:
	_cuadro += 1
	if _leido != _i.indice.lecturas or _foto != foto:
		_leido = _i.indice.lecturas
		_foto = foto
		_altos.clear()
		var colores := PackedColorArray()
		var u := _i.indice.unidades
		var hasta := 0
		for f in range(Simulacion.UNIDAD_REINO, u.size(), Simulacion.UNIDAD_CAMPOS):
			hasta = maxi(hasta, u[f])
		for reino in hasta + 1:
			colores.append(_i.indice.color(reino))
		_r.foto(u, colores, foto)
	var directo: Object = ubicar._r if manda and ubicar.manda else null
	var falta: int = _r.juntar(directo, _los_otros(directo != null), PackedInt64Array(con_vida.keys()), PackedInt64Array(en_grupo.keys()), siempre, _i.camara)
	if falta >= 0 or _contadas != _coronilla.cuantas():
		if falta >= 0 and manda:
			var s: Entidades3D.Ser = _i.entidades._seres[falta]
			s.al_dia()
			_coronilla.sabe(s, _i.entidades._seres)
		_contar_cabezas()
	_r.cuadro(k, _i.camara, ubicar._r)


func _contar_cabezas() -> void:
	_contadas = _coronilla.cuantas()
	for t: Tropa in _coronilla.leidas():
		if _dadas.has(t):
			continue
		_dadas[t] = true
		var puntas := PackedVector3Array()
		var son := PackedInt32Array()
		var suyos := _coronilla.de_cada(t)
		for hueso: String in suyos:
			puntas.append_array(suyos[hueso])
			son.append_array([t._modelo.columnas.get(hueso, 0) * 3, suyos[hueso].size()])
		_r.sumar_cabeza(ubicar._cuerpo(t), puntas, son, t._movimientos.huesos)


# Los que no toma Rust por su cuenta, en el orden en que se dibujan: ver Marcas::juntar()
func _los_otros(sin_la_gente: bool) -> PackedFloat64Array:
	var r := PackedFloat64Array()
	var e := _i.entidades
	var u := _i.indice.unidades
	for id: int in ubicar.a_mano if sin_la_gente else e.lugares:
		if not e.lugares.has(id):
			continue
		var l: Vector3 = e.lugares[id]
		var pies: Vector3 = e.asoma[id] if e.asoma.has(id) else l
		var alto := 1.0
		if _i.indice.clase(id) == "u":
			var f := _i.indice.fila(id)
			var tipo := u[f + Simulacion.UNIDAD_TIPO]
			if not _altos.has(tipo):
				var suyo := e.unidades.alto(tipo)
				_altos[tipo] = suyo if suyo > 0.0 else 1.35 if u[f + Simulacion.UNIDAD_MOVIL] == 83 else 1.0
			alto = _altos[tipo]
		var s: Entidades3D.Ser = e._seres.get(id)
		if s and s.tropa and s.gesto and s.gesto.de == s.tropa:
			var g := s.gesto
			r.append_array([id, l.x, l.y, l.z, pies.x, pies.y, pies.z, alto, ubicar._cuerpo(s.tropa), g.rumbo, g.corre.x, g.corre.y, ubicar._clip(g._clip), g._t, g._talla])
		else:
			r.append_array([id, l.x, l.y, l.z, pies.x, pies.y, pies.z, alto, -1, 0, 0, 0, 0, 0, 0])
	return r


## Los mismos números de una de marcas.gd, sin el id.
static func de_una(m: MarcasInterfaz.Marca) -> PackedFloat64Array:
	return [m.se_ve, m.viva, m.herida, m.vida, ICONOS.find(m.icono), m.lado, m.color.r, m.color.g, m.color.b, m.con_barra, m.con_rango, m.va_barra, m.va_rango, m.talla_barra, m.talla_rango, m.sobre, m.claro, m.lugar.x, m.lugar.y, m.de_mas]


## id -> esos números.
func estado() -> Dictionary:
	var v: PackedFloat64Array = _r.estado()
	var r := {}
	for k in range(0, v.size(), CAMPOS):
		r[int(v[k])] = v.slice(k + 1, k + CAMPOS)
	return r


func comparar(del_guion: Dictionary) -> void:
	var de_rust := estado()
	for id: int in del_guion:
		Rapido.comparar("marcas", _cuadro, id, PackedFloat32Array(Array(de_una(del_guion[id]))), PackedFloat32Array(Array(de_rust.get(id, PackedFloat64Array()))))
	if de_rust.size() != del_guion.size():
		Rapido.comparar("marcas, cuántas", _cuadro, 0, [del_guion.size()], [de_rust.size()])


## Como las de marcas.gd, para las pruebas que las miran.
func como_marcas(capa: RID) -> Dictionary:
	var r := {}
	var e := estado()
	for id: int in e:
		var v: PackedFloat64Array = e[id]
		var m := MarcasInterfaz.Marca.new(capa)
		m.se_ve = v[0] != 0.0
		m.viva = v[1] != 0.0
		m.herida = v[2] != 0.0
		m.vida = v[3]
		m.icono = ICONOS[int(v[4])]
		m.lado = v[5]
		m.con_barra = v[9] != 0.0
		m.con_rango = v[10] != 0.0
		m.lugar = Vector2(v[17], v[18])
		r[id] = m
	return r
