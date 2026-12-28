# Lo que el 3D todavía muestra de los datos de 1997, para las pruebas: sólo pueden ser caras de personas, de dioses y de monstruos, y la caravana, hasta que
# cada una tenga su retrato (interfaz/retratos.gd). Todo dibujo viejo pasa por Simulacion.dibujo(), que anota cada pedido. La vista clásica es otro programa.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Viejo3D
extends RefCounted

const ARMAS_Y_BARCOS := [9, 10, 11, 12, 13, 44, 14, 15, 16, 17]      # UNIT_*


## [si está bien, qué decir]: todo lo que se pidió desde que se abrió el programa. Lo imprime, para saber qué caras faltan.
static func pedidos(sim: Simulacion) -> Array:
	var caras := 0
	var mal := PackedStringArray()
	for que in Simulacion.dibujos_pedidos():
		var tipo := int(que.substr(1).get_slice(":", 0))
		if que[0] == "t" and not tipo in ARMAS_Y_BARCOS:
			caras += 1
		elif que[0] != "L":                    # sólo dice si va la lámina del final: ver laminas()
			mal.append("%s (%s)" % [que, sim.nombre(que[0], tipo).get_slice("\n", 0) if que[0] in ["t", "x", "z", "f", "o"] else ""])
	print("DEL 2D ", " ".join(Simulacion.dibujos_pedidos()))
	return [mal.is_empty(), "de los datos de 1997 no salió ningún dibujo" + ("" if caras == 0 else ", salvo %d caras que todavía no tienen su retrato" % caras) if mal.is_empty() else "de los datos de 1997 salieron: " + ", ".join(mal)]


## Todas las láminas y los botones de los que hablan las lecciones, los haya abierto la prueba o no: los que no tienen el suyo nuevo.
static func laminas(sim: Simulacion) -> Array:
	var hay := 0
	var mal := PackedStringArray()
	var van := PackedStringArray()
	for raza in 11:
		van.append("final%d" % raza)
	for clase in range(1, MenuEnciclopedia.CLASES + 1):
		for cual in range(1, sim.enciclopedia(clase).split("\n", false).size()):
			var varias := Array(sim.enciclopedia(clase, cual).split("\n")).filter(func(l: String) -> bool: return l.begins_with("@")).size()
			for k in maxi(varias, 1):
				van.append("enciclopedia%d_%d" % [clase, cual] + ("_%d" % (k + 1) if varias else ""))
	for l in sim.escenarios().split("\n", false) + sim.lecciones().split("\n", false):
		van.append("cartel_" + l.get_slice("\t", 0).get_file().get_basename().to_lower())
	for cual in van:
		if LaminasMenu.de(cual):
			hay += 1
		else:
			mal.append(cual)
	for l in sim.lecciones().split("\n", false):
		for pagina in sim.paginas(l.get_slice("\t", 0)).split("\n", false):
			var codigo := pagina.get_slice("\t", 0)
			if codigo:
				hay += 1
				if FigurasInterfaz.de_boton(sim, codigo) == "":
					mal.append("el botón " + codigo)
	return [hay, mal]
