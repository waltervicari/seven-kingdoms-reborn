# Lo que quedó de los que cayeron, guardado al lado de la partida: los cuerpos, la sangre del suelo y las huellas en la nieve. Las reglas no saben de nada de esto, y
# el archivo de la partida tampoco: va en otro, X.CAIDOS, como el campo (Mapa3D.campo_de). Si falta, está dañado o es de otra partida, se empieza con el suelo limpio.
# También cuán mojado quedó el suelo y cuán oscuro el cielo ("clima"): un archivo de antes no lo trae, y empieza según lo que llueve.
# Anota en qué paso se guardó: si en el medio la partida siguió en otro lado (la vista clásica), todo es más viejo por lo que duró, y lo que ya no estaría no se pone.
# El que todavía está cayendo se guarda como va a quedar. Si no hay nada que guardar no hay archivo. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Caidos3D

const FIRMA := "7KCAIDOS1"
const SUMA := 32
const TOPE := 1 << 25                # bytes, sin apretar


static func archivo_de(ruta: String) -> String:
	return ruta.get_basename() + ".CAIDOS"


static func borrar(ruta: String) -> void:
	if FileAccess.file_exists(archivo_de(ruta)):
		DirAccess.remove_absolute(archivo_de(ruta))


## La partida guardada cambió de nombre.
static func mudar(ruta: String, a: String) -> void:
	borrar(a)
	if FileAccess.file_exists(archivo_de(ruta)):
		DirAccess.rename_absolute(archivo_de(ruta), archivo_de(a))


## Después de guardar la partida en ese archivo. ritmo: a cuántos pasos por segundo siguió desde esta foto, si no es la misma.
static func anotar(p: Partida3D, ruta: String, ritmo := Partida3D.NORMAL) -> void:
	borrar(ruta)
	var que := _juntar(p)
	if que.is_empty():
		return
	que.cuadro = p.entidades.paso_visto()      # y no el de la simulación: al volver a la que se apartó, está cerrada
	que.ritmo = ritmo
	_escribir(ruta, que)


static func _escribir(ruta: String, que: Dictionary) -> void:
	var suelto := var_to_bytes(que)
	if suelto.size() > TOPE:
		return
	var apretado := suelto.compress(FileAccess.COMPRESSION_ZSTD)
	var parte := archivo_de(ruta) + ".parte"
	var f := FileAccess.open(parte, FileAccess.WRITE)
	if f == null:
		return
	f.store_buffer(FIRMA.to_ascii_buffer())
	f.store_buffer(FileAccess.get_md5(ruta).to_ascii_buffer())
	f.store_buffer(_suma(apretado))
	f.store_32(suelto.size())
	f.store_buffer(apretado)
	f.close()
	if _leer(parte, ruta).is_empty() or DirAccess.rename_absolute(parte, archivo_de(ruta)) != OK:      # con el disco lleno
		DirAccess.remove_absolute(parte)


## Con la partida recién cargada y su primera foto ya puesta.
static func recordar(p: Partida3D, ruta: String) -> void:
	var que := _leer(archivo_de(ruta), ruta)
	if que.is_empty():
		return
	var pasos: int = p.entidades.paso_visto() - que.get("cuadro", p.entidades.paso_visto())
	if pasos < 0:                        # en el 2D se abrió una más vieja, del mismo mapa
		return
	var hace: float = pasos / que.get("ritmo", Partida3D.NORMAL)
	if que.has("clima"):
		p.interfaz.lluvia.recordar(que.clima.lluvia, hace)
		p.entidades.cielo.trueno.recordar(que.clima.tormenta, hace, pasos)
	_poner_restos(p, que.restos, hace)
	for q: Dictionary in que.cayendo:
		_poner_cayendo(p, q, hace)
	var s := p.entidades.sangre
	for q: Array in que.manchas:         # [cuándo tocó el suelo, cuánto le queda, sus números], contando desde ahora
		if q[1] <= hace:
			continue
		var fila: PackedFloat32Array = q[2]
		fila[16] = s.reloj + q[0] - hace
		s._manchas.append({"hasta": s.reloj + q[1] - hace, "fila": fila})
	s._cambio[1] = true
	p.huellas.recordar(que.huellas, hace)


static func _suma(b: PackedByteArray) -> PackedByteArray:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_MD5)
	if b:
		h.update(b)
	return h.finish().hex_encode().to_ascii_buffer()


static func _leer(archivo: String, ruta: String) -> Dictionary:
	var f := FileAccess.open(archivo, FileAccess.READ)
	if f == null or f.get_length() <= FIRMA.length() + SUMA * 2 + 4:
		return {}
	if f.get_buffer(FIRMA.length()) != FIRMA.to_ascii_buffer() or f.get_buffer(SUMA) != FileAccess.get_md5(ruta).to_ascii_buffer():
		return {}
	var suma := f.get_buffer(SUMA)
	var suelto := f.get_32()
	var apretado := f.get_buffer(f.get_length() - f.get_position())
	if suelto > TOPE or _suma(apretado) != suma:
		return {}
	var que: Variant = bytes_to_var(apretado.decompress(suelto, FileAccess.COMPRESSION_ZSTD))
	return que if que is Dictionary and que.has_all(["restos", "cayendo", "manchas", "huellas"]) else {}


# ---------- los cuerpos

# Quién es una tropa, para encontrarla en otra partida: raza y aspecto, o el tipo de unidad. Y el tamaño de su tabla de movimientos: si otra versión del juego la
# cambió, los números de la pose ya no son los mismos
static func _quien(p: Partida3D, t: Tropa) -> Array:
	var medida := Vector2i(t._movimientos.textura.get_size())
	var clave: Variant = p.entidades.gente.tropas.find_key(t)
	if clave != null:
		return ["g", clave, medida]
	var tipo: Variant = Unidades.NOMBRES.find_key(String(t.name))
	return ["u", tipo, medida] if tipo != null else []


static func _cual(p: Partida3D, quien: Array) -> Tropa:
	var t: Tropa
	if quien[0] == "g":
		t = p.entidades.gente.tropa(quien[1] / 100, quien[1] % 100)
	else:
		t = p.entidades.unidades.tropa(quien[1])
	return t if t and Vector2i(t._movimientos.textura.get_size()) == quien[2] else null


static func _juntar(p: Partida3D) -> Dictionary:
	var e := p.entidades
	var restos := []
	for u in e.restos.lista:
		var quien := _quien(p, u.tropa)
		if quien:
			restos.append([quien, u.id, u.fila, u.piso, u.edad(Restos3D.reloj) / e.restos.dura, u.apuro > 0.0])
	var cayendo := []
	for s in e._cuerpos:
		if s.tropa == null or s.movil != 76 or s.clase == 71 or s.tropa.name == &"puercoespin":      # un barco se hunde, un dios se va y el carro explosivo revienta
			continue
		var quien := _quien(p, s.tropa)
		if quien:
			cayendo.append({"quien": quien, "id": s.id, "azar": s.azar, "clase": s.clase, "tipo": s.tipo, "raza": s.raza, "color": s.color, "donde": s.ahora, "rumbo": s.rumbo_ahora,
					"cae": s.lucha.cae if s.lucha else "", "falta": s.falta, "sangro": s.sangro})
	var manchas := []
	for q in e.sangre._manchas:
		if q.fila[19] == 0.0:                # a ésta le construyeron encima: ya se está yendo
			manchas.append([q.fila[16] - e.sangre.reloj, q.hasta - e.sangre.reloj, q.fila])
	var huellas := p.huellas.guardar()
	var clima := {"lluvia": p.interfaz.lluvia.guardar(), "tormenta": e.cielo.trueno.guardar()}
	var algo: bool = clima.lluvia.max() > 0.0 or clima.tormenta.max() > 0.0
	return {"restos": restos, "cayendo": cayendo, "manchas": manchas, "huellas": huellas, "clima": clima} if restos or cayendo or manchas or huellas or algo else {}


static func _poner_restos(p: Partida3D, lista: Array, hace: float) -> void:
	var r := p.entidades.restos
	for q: Array in lista:
		var t := _cual(p, q[0])
		var fila: PackedFloat32Array = q[2]
		if t == null or fila.size() != Restos3D.POR_UNO or q[4] * r.dura + hace >= r.dura:
			continue
		r.recibir(q[1], t, fila, q[4] * r.dura + hace)
		var u := r.lista[-1]
		u.fila[7] += u.piso - q[3]
		u.fila[19] = fila[19]
		if q[5]:
			u.apuro = Restos3D.reloj
			u.fila[18] = u.apuro


# Lo mismo que hace Entidades3D con el que cae sin que se lo vea: se lo pone una vez, ya tendido
static func _poner_cayendo(p: Partida3D, q: Dictionary, hace: float) -> void:
	var t := _cual(p, q.quien)
	if t == null or hace >= p.entidades.restos.dura or q.cae and not t.clips.has(q.cae):
		return
	var s := Entidades3D.Ser.new()
	s.id = q.id
	s.azar = q.azar
	s.clase = q.clase
	s.tipo = q.tipo
	s.raza = q.raza
	s.color = q.color
	s.movil = 76
	s.forma = Entidades3D._forma(s.clase, s.raza)
	s.tropa = t
	if s.clase == 72 or s.clase == 77:
		s.gesto = Gestos.new(s.azar)
	s.antes = q.donde
	s.ahora = q.donde
	s.visto_en = q.donde
	s.rumbo_antes = q.rumbo
	s.rumbo_ahora = q.rumbo
	s.rumbo = q.rumbo
	s.accion = Entidades3D.MUERE
	s.cuadros = 8
	s.falta = q.falta
	s.herida = q.falta
	s.sangro = q.sangro
	if q.cae:
		s.lucha = Pelea3D.Lucha.new()
		s.lucha.cae = q.cae
	s.pasos = 999.0
	s.hace = 9.0
	p.entidades._termina_de_caer(s, 0.0, s.ahora + Vector2.ONE * 1000.0, 1.0)
