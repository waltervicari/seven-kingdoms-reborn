# La simulación original corriendo adentro de Godot, sin arte: el mapa por capas y un punto por cosa. GPL-3.0-or-later.
#
#   ./sk godot prueba_simulacion --nombre sim -- --sim='{"semilla": 42, "reinos": 7}' --hasta=9000
#
# Parámetros después de "--":
#   --sim=JSON      opciones de Simulacion.iniciar()
#   --hasta=N       corre a toda velocidad hasta el paso N y se queda ahí. Sin esto va al ritmo del juego
#   --salir         termina apenas llega (o termina la partida), con el resultado en un renglón "SIM {...}"
#   --sin-foto      no saca la foto en cada paso, sólo al final: para medir y para comparar
extends Node2D

const LADO := 5.0  # píxeles por casillero
const CAPAS := {
	"suelo": Simulacion.CAPA_SUELO, "cosas": Simulacion.CAPA_COSAS, "territorio": Simulacion.CAPA_TERRITORIO,
	"vista": Simulacion.CAPA_VISTA, "fuego": Simulacion.CAPA_FUEGO, "altura": Simulacion.CAPA_ALTURA,
}

var sim := Simulacion.new()
var hasta := 0
var salir := false
var con_foto := true
var sigue := false
var dibujada := 0  # número de la última foto que se subió a la placa
var desde_paso := 0.0
var velocidad := 12
var pasos := 0
var us_paso := 0
var us_foto := 0
var texturas := {}
var colores: PackedColorArray

@onready var mapa: ColorRect = $Mapa
@onready var letrero: Label = $Letrero


func _ready() -> void:
	var opciones := {"semilla": 1234}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--sim="):
			opciones = JSON.parse_string(a.trim_prefix("--sim="))
		elif a.begins_with("--hasta="):
			hasta = int(a.trim_prefix("--hasta="))
		elif a == "--salir":
			salir = true
		elif a == "--sin-foto":
			con_foto = false
	sigue = sim.iniciar(opciones)
	if not sigue:
		letrero.text = sim.error()
		if salir:
			get_tree().quit(1)
		return
	velocidad = sim.estado().velocidad
	sim.foto()
	mostrar()


func _process(delta: float) -> void:
	if not sigue:
		return
	if hasta:
		var fin := Time.get_ticks_usec() + 30_000  # un rato por cuadro, para que la ventana responda
		while sigue and pasos < hasta and Time.get_ticks_usec() < fin:
			avanzar()
	else:
		desde_paso += delta * velocidad
		if desde_paso >= 1.0:
			desde_paso = 0.0
			avanzar()
	if (hasta and pasos >= hasta) or not sigue:
		llegar()
	if con_foto or not sigue:
		mostrar()


func avanzar() -> void:
	var t := Time.get_ticks_usec()
	sigue = sim.paso()
	pasos += 1
	us_paso += Time.get_ticks_usec() - t
	if con_foto:
		t = Time.get_ticks_usec()
		sim.foto()
		us_foto += Time.get_ticks_usec() - t


func llegar() -> void:
	sigue = false
	if sim.error():
		if salir:
			get_tree().quit(1)
		return
	sim.foto()
	var e := sim.estado()
	print("SIM ", JSON.stringify({
		"pasos": pasos, "cuadro": e.cuadro, "fecha": "%d-%02d-%02d" % [e.anio, e.mes, e.dia], "azar": e.azar,
		"resultado": e.resultado, "unidades": sim.unidades().size() / Simulacion.UNIDAD_CAMPOS,
		"us_paso": us_paso / maxi(pasos, 1), "us_foto": us_foto / maxi(pasos, 1), "con_foto": con_foto,
	}))
	if salir:
		get_tree().quit(0)


# ------------------------------------------------------------------ dibujo

func mostrar() -> void:
	if not sim.numero_de_foto():
		return
	for nombre in CAPAS:
		var capa: int = CAPAS[nombre]
		if sim.capa_cambio(capa) <= dibujada:
			continue
		var lado: int = Simulacion.MAPA + (1 if capa == Simulacion.CAPA_ALTURA else 0)
		var imagen := Image.create_from_data(lado, lado, false, Image.FORMAT_R8, sim.capa(capa))
		if texturas.has(nombre):
			texturas[nombre].update(imagen)
		else:
			texturas[nombre] = ImageTexture.create_from_image(imagen)
			mapa.material.set_shader_parameter(nombre, texturas[nombre])
	dibujada = sim.numero_de_foto()

	colores.resize(9)
	colores.fill(Color(0.93, 0.93, 0.93))  # los independientes
	var r := sim.reinos()
	for i in range(0, r.size(), Simulacion.REINO_CAMPOS):
		colores[r[i + Simulacion.REINO_RECNO]] = Color.hex((r[i + Simulacion.REINO_COLOR] << 8) | 0xff)
	mapa.material.set_shader_parameter("colores", colores)

	var e := sim.estado()
	var lineas := ["%d-%02d-%02d   paso %d" % [e.anio, e.mes, e.dia, e.cuadro],
		"%d unidades a la vista" % (sim.unidades().size() / Simulacion.UNIDAD_CAMPOS),
		"%d edificios" % (sim.edificios().size() / Simulacion.EDIFICIO_CAMPOS),
		"%d pueblos" % (sim.pueblos().size() / Simulacion.PUEBLO_CAMPOS), ""]
	if pasos:
		lineas.append("un paso: %d µs" % (us_paso / pasos))
		lineas.append("la foto: %d µs" % (us_foto / pasos))
	letrero.text = "\n".join(lineas)
	queue_redraw()


func _draw() -> void:
	if not sim.numero_de_foto():
		return
	var px := LADO / 32.0  # de píxeles del juego a los de acá
	var origen := mapa.position

	var p := sim.pueblos()
	for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
		_casilleros(p[i + Simulacion.PUEBLO_X1], p[i + Simulacion.PUEBLO_Y1], p[i + Simulacion.PUEBLO_X2],
				p[i + Simulacion.PUEBLO_Y2], colores[p[i + Simulacion.PUEBLO_REINO]], 0.55)
	var l := sim.lugares()
	for i in range(0, l.size(), Simulacion.LUGAR_CAMPOS):
		if l[i + Simulacion.LUGAR_TIPO] == 1:
			var donde := origen + Vector2(l[i + Simulacion.LUGAR_X], l[i + Simulacion.LUGAR_Y]) * px
			draw_rect(Rect2(donde - Vector2(1.5, 3), Vector2(3, 3)), Color(0.25, 0.16, 0.1))
	var d := sim.edificios()
	for i in range(0, d.size(), Simulacion.EDIFICIO_CAMPOS):
		_casilleros(d[i + Simulacion.EDIFICIO_X1], d[i + Simulacion.EDIFICIO_Y1], d[i + Simulacion.EDIFICIO_X2],
				d[i + Simulacion.EDIFICIO_Y2], colores[d[i + Simulacion.EDIFICIO_REINO]], 1.0)
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		var ahora := Vector2(u[i + Simulacion.UNIDAD_X] + 16, u[i + Simulacion.UNIDAD_Y] + 16)
		var antes := Vector2(u[i + Simulacion.UNIDAD_X_ANTES] + 16, u[i + Simulacion.UNIDAD_Y_ANTES] + 16)
		var donde := origen + (ahora if hasta else antes.lerp(ahora, desde_paso)) * px
		draw_circle(donde, 4.0, Color.BLACK)
		draw_circle(donde, 3.0, colores[u[i + Simulacion.UNIDAD_REINO]])


func _casilleros(x1: int, y1: int, x2: int, y2: int, color: Color, fuerza: float) -> void:
	var zona := Rect2(mapa.position + Vector2(x1, y1) * LADO, Vector2(x2 - x1 + 1, y2 - y1 + 1) * LADO)
	draw_rect(zona, Color(color, fuerza))
	draw_rect(zona, Color(0, 0, 0, fuerza), false, 1.0)
