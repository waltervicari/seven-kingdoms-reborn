# Cómo pelea la gente en una partida (entidades3d.gd): cuánto tarda, y que lo que se ve vaya con lo que dice la simulación. La llama comprobar3d.gd con --prueba=pelea,
# sobre una partida de pruebas/unidades/pelea.sh. --pasos=N, cuántos se juegan; --cuenta=ID, además escribe ese, cuadro por cuadro; --volcar=RUTA
# deja lo que recibe la placa, para que arte/personas/medir_andar.py RUTA diga cuánto patinan y se sacuden peleando.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted


var p: Partida3D
var falla: Callable
var _ruta := ""
var _datos := PackedFloat32Array()
var _quienes := {}                   # id -> su tropa


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var e := p.entidades
	_ruta = p.argumentos.get("volcar", "")
	var por_paso := 10 if _ruta else 4      # cuadros de pantalla cada dos pasos: 60 o 24 por segundo a velocidad normal
	var pasos := int(p.argumentos.get("pasos", "300"))
	var de_foto := PackedFloat32Array()
	var de_dibujo := PackedFloat32Array()
	var antes := {}                  # id -> su fila en la foto anterior
	var cuenta := int(p.argumentos.get("cuenta", "0"))
	var r := {"golpes": {}, "caen": {}, "vecinos": [0, 0], "vidas": 0, "muertes": 0, "gente": 0}
	var pelean := []
	var lleva := 0.0
	for k in pasos:
		p.sim.paso()
		p.pasos += 1
		p.sim.foto()
		var iban := {}
		for s: Entidades3D.Ser in e._seres.values():
			if s.clase == 72 and s.lucha and s.lucha.que == Pelea3D.ATACA:
				iban[s] = [s.lucha.clip, s.lucha.t1, s.lucha.pega, s.lucha.golpe, s.lucha.cuenta]
		var t := Time.get_ticks_usec()
		e.foto(p.sim)
		de_foto.append(Time.get_ticks_usec() - t)
		var u := p.sim.unidades()
		for s: Entidades3D.Ser in iban:
			var l := s.lucha
			if l and l.que == Pelea3D.ATACA and l.cuenta != iban[s][4]:      # pegó, y va por otro
				r.golpes[iban[s][0]] = r.golpes.get(iban[s][0], 0) + 1
				if l.golpe == iban[s][3]:
					falla.call("%s y %s: repite el golpe" % [iban[s][0], l.clip])
				if absf(iban[s][1] - iban[s][2]) > 0.02:
					falla.call("%s: la simulación pegó y la hoja iba por %.3f de %.3f" % iban[s].slice(0, 3))
		for s: Entidades3D.Ser in e._seres.values():      # cuántos vecinos dan a la vez el mismo golpe
			if s.lucha and s.lucha.que == Pelea3D.ATACA:
				for paso: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
					var o := e.pelea._quien(s.casilla, paso)
					if o and o.lucha and o.lucha.que == Pelea3D.ATACA and o.rumbo_ahora == s.rumbo_ahora:
						r.vecinos[0 if o.lucha.golpe != s.lucha.golpe else 1] += 1
		var hay := 0
		for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
			if u[f + Simulacion.UNIDAD_CLASE] != 72:
				continue
			hay += 1
			var id := u[f + Simulacion.UNIDAD_ID]
			var fila := u.slice(f, f + Simulacion.UNIDAD_CAMPOS)
			if antes.has(id):
				var a: PackedInt32Array = antes[id]
				if fila[Simulacion.UNIDAD_VIDA] < a[Simulacion.UNIDAD_VIDA]:
					r.vidas += 1
				if fila[Simulacion.UNIDAD_ACCION] == Entidades3D.ATACA and id not in pelean:
					pelean.append(id)
					if p.argumentos.has("quienes"):
						print("PELEA %d raza %d tira %s en %d,%d dir %d paso %d" % [id, fila[Simulacion.UNIDAD_RAZA], Gente.tira(fila[Simulacion.UNIDAD_RAZA], fila[Simulacion.UNIDAD_ATAQUE]), fila[Simulacion.UNIDAD_OCUPA_X], fila[Simulacion.UNIDAD_OCUPA_Y], fila[Simulacion.UNIDAD_DIR], k])
				if fila[Simulacion.UNIDAD_ACCION] == Entidades3D.MUERE and a[Simulacion.UNIDAD_ACCION] != Entidades3D.MUERE:
					r.muertes += 1
					var l: Pelea3D.Lucha = e._seres[id].lucha
					r.caen[l.cae if l else "vieja"] = r.caen.get(l.cae if l else "vieja", 0) + 1
			antes[id] = fila
			if id == cuenta:
				print("PASO %d accion %d cuadro %d/%d espera %d ataque %d vida %d dir %d golpe %d" % [k, fila[Simulacion.UNIDAD_ACCION], fila[Simulacion.UNIDAD_CUADRO], fila[Simulacion.UNIDAD_CUADROS],
						fila[Simulacion.UNIDAD_ESPERA], fila[Simulacion.UNIDAD_ATAQUE], fila[Simulacion.UNIDAD_VIDA], fila[Simulacion.UNIDAD_DIR], e._seres[id].golpe])
		r.gente = maxi(r.gente, hay)
		lleva += por_paso / 2.0
		while lleva >= 1.0:
			lleva -= 1.0
			var alfa := 1.0 - lleva / (por_paso / 2.0)
			t = Time.get_ticks_usec()
			e.dibujar(alfa, 1.0 / (por_paso * 6.0), 2.0 / por_paso, p.camara, p.camara.centro(), 300.0)
			de_dibujo.append(Time.get_ticks_usec() - t)
			if _ruta:
				_anotar(de_dibujo.size())
			if cuenta and e._seres.has(cuenta):
				var s: Entidades3D.Ser = e._seres[cuenta]
				print("   %s %.3f" % [s.clip, s.t])
	if _ruta:
		_volcar(_ruta)
	de_foto.sort()
	de_dibujo.sort()
	r.foto_us = [de_foto[0], de_foto[de_foto.size() / 10], de_foto[de_foto.size() / 2], de_foto[de_foto.size() * 95 / 100]]
	r.dibujo_us = [de_dibujo[0], de_dibujo[de_dibujo.size() / 10], de_dibujo[de_dibujo.size() / 2], de_dibujo[de_dibujo.size() * 95 / 100]]
	r.pelean = pelean
	return r


# ---------- cómo se mueven

# Lo que recibe la placa de cada persona, a 60 cuadros por segundo, para arte/personas/medir_andar.py: el mismo archivo que hace paseo_gente.gd
func _anotar(cuadro: int) -> void:
	var van := {}                    # tropa -> cuántos se pusieron: van en este orden (Entidades3D.dibujar)
	for s: Entidades3D.Ser in p.entidades._seres.values():
		if s.clase != 72 or s.tropa == null:
			continue
		var i: int = van.get(s.tropa, 0)
		van[s.tropa] = i + 1
		if s.tropa._tallas.size() < 3:      # la gente vieja tiene otros movimientos
			continue
		_datos.append_array([cuadro, s.id, s.accion, s.golpe, s.parada, s.ahora.x, s.ahora.y, 1.0 if s.lucha and s.lucha.que else 0.0])
		_datos.append_array(s.tropa._datos.slice(i * 20, i * 20 + 20))
		_quienes[s.id] = s.tropa


func _volcar(ruta: String) -> void:
	var ids := _quienes.keys()
	ids.sort()
	var m: Dictionary = _quienes[ids[0]]._movimientos
	var f := FileAccess.open(ruta + ".huesos", FileAccess.WRITE)
	f.store_32(m.huesos.get_width())
	f.store_32(m.huesos.get_height())
	f.store_buffer(m.huesos.get_data())
	f.close()
	f = FileAccess.open(ruta + ".json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"clips": m.clips, "columnas": _quienes[ids[0]]._modelo.columnas, "de": ids.map(func(id: int) -> Dictionary: return _quienes[id].clips)}))
	f.close()
	f = FileAccess.open(ruta + ".cuadros", FileAccess.WRITE)
	f.store_buffer(_datos.to_byte_array())
	f.close()
