# Que las cuentas de Rust den lo mismo que las de los guiones (rapido.gd), y cuánto tarda cada una. La llama comprobar3d.gd con --prueba=rapido, y desde afuera ./sk probar rapido.
#   --cuentas=las_dos       compara a la par, número por número. --equivocarse=N: con un error a propósito en el cuadro N, para ver que lo encuentra
#   --huella=RUTA           con guion o con rust: una línea por cuadro con la suma de todo lo que va a la placa, de los que caen también. Las dos tienen que ser iguales
#   --medir --lugares=...   microsegundos de las dos en el mismo proceso, alternando; "nombre=x,z,ancho;..." en casilleros. Con --velocidad=60 hay una foto en cada cuadro
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const CUADROS := 900
const D := 1.0 / 45.0

var p: Partida3D
var falla: Callable
var _del_minimapa := 0


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	if p.argumentos.has("medir_mapa"):
		return await _medir_mapa()
	return await _medir() if p.argumentos.has("medir") else _comparar()


func _un_cuadro(d: float, limpio := false) -> Dictionary:
	var e := p.entidades
	var n := p.pasos
	var van := p.avanzar(d)
	var r := {"foto": -1}
	if p.pasos != n:
		e.despedir(p.sim)
		p.mapa.actualizar(p.sim, d)
		var t := Time.get_ticks_usec()
		e.foto(p.sim)
		r.foto = Time.get_ticks_usec() - t
		if not limpio:
			p.interfaz.foto()
	if limpio:
		p.mapa.vegetacion.seguir(p.camara.centro())
	var t := Time.get_ticks_usec()
	p.dibujar(d, van)
	r.dibujar = Time.get_ticks_usec() - t
	r.ubicar = e.tardo_ubicar
	r.todo = maxi(r.foto, 0) + r.dibujar      # con foto o sin ella: lo que se siente
	return r


# La cámara recorre donde hay gente, se acerca y se aleja: así entran y salen de la vista. En el medio, una pausa, un rato apurado y el suelo que cambia
func _comparar() -> Dictionary:
	var e := p.entidades
	var ruta: String = p.argumentos.get("huella", "")
	var f := FileAccess.open(ruta, FileAccess.WRITE) if ruta else null
	var error := int(p.argumentos.get("equivocarse", "-1"))
	var r := {"cuadros": 0, "a_la_vista": 0, "caidos": 0, "marcas": 0, "del_minimapa": 0, "laten": 0}
	var mapita := p.interfaz.minimapa
	var visto := -1
	var sembrado := 0
	if error >= 0 and e.ubicar:
		e.ubicar.equivocarse(0, error)
	p.velocidad = 12
	for k in CUADROS:
		if k % 90 == 0:
			var que: Array[String] = ["pelea", "pueblo", "fuerte", "pelea", "todo"]
			var donde: Vector2 = get_script_de_comprobar().buscar(p, que[k / 90 % que.size()]) - Vector2.ONE * Mapa3D.MITAD
			p.camara.mirar(donde.x, donde.y, [24.0, 40.0, 12.0][k / 90 % 3])
		elif k % 3 == 0:
			var c := p.camara.centro()
			p.camara.mirar(c.x + 0.12, c.z - 0.08, 24.0 + 10.0 * sin(k * 0.05))
		p.velocidad = 0 if k % 300 > 280 else 24 if k % 300 > 200 else 12
		if k % 250 == 249:
			e._reapoyar(PackedInt32Array(range(Relieve.SECTORES * Relieve.SECTORES)))
		if k % 7 == 3:                       # lo que hacen las marcas: mirar a una que está en pie
			for s: Entidades3D.Ser in e._seres.values():
				if s.en_rapido:
					s.al_dia()
		if k % 120 == 60:                    # y las marcas, con algunas elegidas
			var ids: Array[int] = []
			ids.assign(e.lugares.keys().filter(p.interfaz.indice.esta))
			ids.sort()
			ids.resize(mini(ids.size(), 12) if k % 240 == 60 else 0)
			p.interfaz.eleccion.elegir("u" if ids else "", ids)
		_un_cuadro(D * (1.0 + 0.4 * (k % 3)))
		p.interfaz.marcas.poner_unidades(p.get_viewport().get_visible_rect().grow(60), clampf(p.interfaz.pixeles_por_casillero() / 80.0, 0.62, 1.3), D)
		var hay := p.interfaz.marcas.de_unidades().size()
		r.marcas = maxi(r.marcas, hay)
		p.mapa.vegetacion.seguir(p.camara.centro())
		sembrado = hash([sembrado, p.mapa.vegetacion._adornos.keys(), p.mapa.vegetacion._cultivos.keys()])
		if p.pasos != visto:
			visto = p.pasos
			mapita._escala = [1.0, 1.33, 2.0][k % 3]      # los dos juegos de íconos chicos y los grandes, como en 1080, 1440 y 4K
			mapita._chicos = [0, 1, -1][k % 3]
			var antes := Rapido.comparados
			mapita.foto(p.sim)
			r.del_minimapa += Rapido.comparados - antes
			r.laten = maxi(r.laten, mapita._laten.size())
			_del_minimapa = hash([mapita.pedidos(false, mapita._manda), mapita.pedidos(true, mapita._manda), mapita.lugares()])
		r.cuadros += 1
		r.a_la_vista = maxi(r.a_la_vista, e.gente.todas().reduce(func(a: int, t: Tropa) -> int: return a + t.cuantos, 0))
		r.caidos = maxi(r.caidos, e._cuerpos.size() + e.restos.lista.size())
		if f:
			f.store_line("%d %d %s sembrado:%x" % [k, p.pasos, _huella(), sembrado])
	r["comparados"] = Rapido.comparados
	r["distintos"] = Rapido.distintos
	r["unidades"] = e._seres.size()
	r["nieve"] = p.sim.estado().nieve_suelo / float(Nieve3D.TODA)
	r["marcas_de_rust"] = p.interfaz.marcas.rapidas._r.cuantas() if p.interfaz.marcas.rapidas and p.interfaz.marcas.rapidas.manda else 0
	r["minimapa_de_rust"] = mapita._manda
	r["de_rust"] = e.ubicar.cuantas() if e.ubicar and e.ubicar.manda else 0
	if Rapido.distintos and error < 0:
		falla.call("%d números distintos" % Rapido.distintos)
	return r


static func get_script_de_comprobar() -> GDScript:
	return load("res://guiones/comprobar3d.gd")


# Sin mirar el orden: los que caen van al final si a los demás los pone Rust
func _huella() -> String:
	var r := ""
	for t in p.entidades.gente.todas() + p.entidades.unidades.todas():
		var suma := 0
		for i in t.cuantos:
			suma += hash(t._datos.slice(i * Tropa.POR_UNO, (i + 1) * Tropa.POR_UNO))
		if t.cuantos:
			r += " %s:%d:%x" % [t.name, t.cuantos, suma & 0xffffffff]
	var suyos := 0
	for id: int in p.entidades.lugares:
		suyos += hash([id, p.entidades.lugares[id], p.entidades.asoma.get(id)])
	var marcas := 0
	var hay := 0
	var suyas := p.interfaz.marcas
	var de := suyas.rapidas.estado() if suyas.rapidas and suyas.rapidas.manda else {}
	if not de:
		for id: int in suyas._marcas:
			de[id] = MarcasRapido.de_una(suyas._marcas[id])
	for id: int in de:
		if de[id][0]:                        # la que no se ve se pone al día al entrar
			hay += 1
			var v: PackedFloat64Array = de[id]
			v[14] = 0.0                      # a cuál le toca rehacer su rango mientras se acerca la cámara depende del orden, y el que cae va al final si a los demás los pone Rust
			v[15] = 0.0
			marcas += hash([id, v])
	r += " marcas:%d:%x" % [hay, marcas & 0xffffffff]
	return r + " lugares:%d:%x minimapa:%x" % [p.entidades.lugares.size(), suyos & 0xffffffff, _del_minimapa]


# De a 60 cuadros con cada una, y se tira el primero de cada tanda
func _medir() -> Dictionary:
	var e := p.entidades
	var r := {"en_el_mapa": e._seres.size(), "editor": OS.has_feature("editor")}
	var rapido := e.ubicar
	if rapido == null or not rapido.manda:
		falla.call("para medir hace falta --cuentas=rust, y la biblioteca")
		return r
	for l: String in p.argumentos.lugares.split(";"):
		var d := l.get_slice("=", 1).split_floats(",")
		p.camara.mirar(d[0] - Mapa3D.MITAD, d[1] - Mapa3D.MITAD, d[2])
		for i in 5:
			await p.get_tree().process_frame
		var v := {"guion": {"foto": [], "dibujar": [], "ubicar": [], "todo": []}, "rust": {"foto": [], "dibujar": [], "ubicar": [], "todo": []}}
		for vuelta in int(p.argumentos.get("vueltas", "10")):
			var con := "rust" if vuelta % 2 else "guion"
			if con == "guion":
				rapido.mandar(false)
				for s: Entidades3D.Ser in e._seres.values():
					if s.en_rapido:
						rapido.soltar(s)
				e.ubicar = null
			else:
				e.ubicar = rapido
				rapido.mandar(true)
			for i in 60:
				var m := _un_cuadro(1.0 / 60.0, true)
				if i:
					for k: String in m:
						if m[k] >= 0:
							v[con][k].append(m[k])
				if i % 10 == 0:
					await p.get_tree().process_frame
		e.ubicar = rapido
		rapido.mandar(true)
		var hay := 0
		for t in e.gente.todas():
			hay += t.cuantos
		r[l] = {"personas_a_la_vista": hay}
		for con: String in v:
			for k: String in v[con]:
				var o: Array = v[con][k]
				o.sort()
				var medio: Array = o.slice(o.size() / 10, o.size() * 9 / 10)
				r[l][con + "_" + k] = [medio.reduce(func(a: int, b: int) -> int: return a + b, 0) / maxi(medio.size(), 1), o[int(o.size() * 0.95)]]      # el promedio, sin el décimo de cada punta, y el 95 %
	return r


# Lo del minimapa y lo de sembrar, cuadro por cuadro con la placa: el guion y Rust, de a 60 cuadros con cada uno en la misma partida. Microsegundos por cuadro
func _medir_mapa() -> Dictionary:
	var m := p.interfaz.minimapa
	var v := p.mapa.vegetacion
	if not m._manda or not v._manda:
		falla.call("para medir hace falta --cuentas=rust, y la biblioteca")
		return {}
	m.set_process(false)
	var us := {}
	m._iconos.draw.disconnect(m._dibujar_iconos)
	m._alertas.draw.disconnect(m._dibujar_alertas)
	var tomar := func(que: String, hacer: Callable) -> void:
		var t := Time.get_ticks_usec()
		hacer.call()
		us[que] = us.get(que, 0) + Time.get_ticks_usec() - t
	m._iconos.draw.connect(func() -> void: tomar.call("iconos", m._dibujar_iconos))
	m._alertas.draw.connect(func() -> void: tomar.call("alertas", m._dibujar_alertas))
	var r := {"en_el_mapa": p.entidades._seres.size(), "editor": OS.has_feature("editor")}
	for velocidad: int in [12, 60]:
		p.velocidad = velocidad
		var son := {"guion": {}, "rust": {}}
		for vuelta in int(p.argumentos.get("vueltas", "12")):
			var con := "rust" if vuelta % 2 else "guion"
			m.usar_rust(con == "rust")
			v._manda = con == "rust"
			m.foto(p.sim)
			for i in 60:
				for k: String in ["foto", "iconos", "alertas", "sembrar", "todo"]:      # el mismo diccionario: es el que tiene tomar
					us[k] = 0
				var n := p.pasos
				_un_cuadro(1.0 / 60.0)
				if p.pasos != n:
					tomar.call("foto", m.foto.bind(p.sim))
				tomar.call("sembrar", v.seguir.bind(p.camara.centro()))
				m._process(1.0 / 60.0)
				await p.get_tree().process_frame
				us["todo"] = us.foto + us.iconos + us.alertas + us.sembrar
				if i > 1:
					for k: String in us:
						son[con].get_or_add(k, []).append(us[k])
		for con: String in son:
			for k: String in son[con]:
				var o: Array = son[con][k]
				o.sort()
				r["%s, a %d, %s" % [k, velocidad, con]] = [o.reduce(func(a: int, b: int) -> int: return a + b, 0) / o.size(), o[int(o.size() * 0.95)]]      # el promedio y el 95 %
	return r
