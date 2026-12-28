# Qué secretos le puede robar el espía elegido al reino donde está metido: un botón por reporte, apagado si no es bastante hábil. Mirarlo
# puede costarle la vida, y eso lo sortea la simulación al cerrarlo (SimApi::mirar_secretos). GPL-3.0-or-later. Parte de 7k-moderno.
class_name SecretosInterfaz
extends RefCounted


static func armar(n: PanelInterfaz, p: PiezasInterfaz) -> void:
	var i := n.i
	var espia := n.espia
	var s := i.sim.secretos(espia)
	if s.is_empty():
		return
	var dicho := i.sim.nombre("b", Simulacion.ORDEN_DELATAR)
	p.texto("robar", i.sim.texto("robar"), TemaInterfaz.NORMAL, TemaInterfaz.ORO)
	var g := p.grupo("secretos", 2)
	for f in range(0, s.size(), Simulacion.SECRETO_CAMPOS):
		var cual := s[f + Simulacion.SECRETO_REPORTE]
		g.boton("secreto%d" % cual, {"texto": i.sim.texto(ReportesInterfaz.NOMBRES[cual]), "clave": "secreto%d_%d" % [espia, cual], "cuida": true, "ayuda": dicho,
				"motivo": "" if s[f + Simulacion.SECRETO_ALCANZA] else "%s: %d" % [i.sim.texto("espionaje"), s[f + Simulacion.SECRETO_HABILIDAD]],
				"tocar": i.reportes.robar.bind(espia, cual, i.indice.reino_de(i.eleccion.ids[0]))})
	g.terminar()
