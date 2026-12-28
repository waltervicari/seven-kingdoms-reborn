# El nivel de calidad gráfica, en un solo lugar: 0 baja, 1 media, 2 alta, 3 máxima. Qué cambia en cada uno: docs/ESTANDAR-VISUAL.md, «cuatro niveles
# de calidad». Quien dibuje algo distinto según el nivel lo lee de acá, desde cualquier guion, haya o no una partida abierta:
#
#   if Nivel3D.actual >= Nivel3D.ALTA: ...                    en el momento: es una variable, y se puede mirar en cada cuadro
#   Nivel3D.cambio.connect(_otro_nivel)                       y si hay algo armado que rehacer: func _otro_nivel(nivel: int) -> void
#
# "actual" es siempre uno de los cuatro: si en el menú dice Automática, acá ya está el que salió de medir. Sin menú ni partida (las escenas de revisión,
# una prueba, una captura) es la media, que es como se vio siempre. "cambio" avisa sólo si el nivel es otro, y cuando "actual" ya lo dice; al que se conecta
# no le avisa del que hay: que lo lea. Si el que se conectó es un nodo y se borra, se desconecta solo.
#
# Lo cambia nitidez3d.gd, que es quien sabe qué se eligió en el menú, y nadie más. Para probar otro: --calidad=baja, media, alta o maxima en la partida, y en
# una escena de revisión, Nivel3D.poner(Nivel3D.BAJA).
#
# Automática mide la placa una sola vez, con la partida abierta y en la media, y de ahí sale el nivel: nitidez3d.gd, «automática».
#
# La regla de los cuatro: se juega igual. Con el nivel no cambia nada que haga falta para decidir: ni qué hay, ni dónde, ni de quién es, ni cómo está.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Nivel3D

enum { BAJA, MEDIA, ALTA, MAXIMA }

## Como se llaman en --calidad y en los textos del menú, en ese orden.
const NOMBRES: Array[String] = ["baja", "media", "alta", "maxima"]

## Lo que vale cada cosa en cada nivel, en ese orden. La media es como se hizo el juego hasta G-74: sus números no se tocan sin mirar las capturas de antes.
const VALORES := {
	# nitidez3d.gd
	"pixeles": [1280 * 720, 1920 * 1080, 0, 0],                  # con cuántos se dibuja el mundo, como mucho: 0, los de la pantalla
	"bordes": [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X, Viewport.MSAA_4X],
	"con_fsr": [false, true, true, true],                        # cómo se agranda. En 4K, FSR cuesta 4 ms
	"triangulos": [2.0, 1.0, 1.0, 1.0],                          # cuántos píxeles puede correrse un contorno al simplificar una malla
	"mapa_de_sombra": [2048, 2048, 4096, 4096],                  # el tamaño no cuesta, y con menos el borde se veía en escalones
	"cascadas": [1, 2, 4, 4],
	"filtro_de_sombra": [RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM],
	"ancho_del_sol": [0.0, 0.0, 0.0, 0.7],                       # en grados: con él, una sombra es más blanda cuanto más lejos cae
	"texturas_a_la_mitad": [true, false, false, false],          # texturas3d.gd
	"personas_a_la_mitad": [2, 2, 1, 0],                         # las de la gente, que con diez etnias no entran enteras en 1 GB: 2 todas, 1 las que menos se ven
	# mapa3d.gd
	"reflejos": [false, false, false, true],                     # en el agua, los barcos, los puertos y la orilla. Lo que la baja no tiene lo saltea su sombreador
	# vegetacion.gd y mapa3d_vegetacion.gd
	"pasto_con_sombra": [false, false, true, true],              # la que hacen las matas de cerca, unas sobre otras: 2 ms, y es lo que más se nota
	"pasto": [0.5, 1.0, 1.5, 2.0],                               # qué parte de las matas. La baja usa sólo el reparto ralo, que ya es la mitad: queda un cuarto
	"pasto_ralo": [0.0, 1.0, 1.0, 2.0],                          # hasta dónde van las tupidas: por lo que diga cada mundo
	"pasto_hasta": [26.0, 38.0, 76.0, 76.0],
	"adorno": [0.25, 1.0, 1.0, 2.0],                             # flores, cardos, helechos, cantos
	"adorno_lejos": [1.0, 1.0, 2.0, 2.0],                        # más cerca, con la cámara andando aparecían de golpe en el medio de la pantalla
	"suelto_lejos": [1.0, 1.0, 2.0, 2.0],                        # y las piedritas y las flores de lo que está en la partida: una roca, un yacimiento
	"arbol_de_cerca": [1.0, 1.0, 2.0, 2.0],                      # el de lejos a la distancia de juego se ve ralo, y ahorra 0,3 ms
	# reino.gd y piezas3d.gd: a cuántas veces la distancia de siempre, 11 casilleros, un edificio pasa a su modelo de lejos. La cámara de juego está a 18
	"modelo_de_cerca": [0.0, 1.0, 2.0, 4.0],
	# tropa.gd, todo lo que se mueve: desde cuántos píxeles por casillero va su modelo de cerca, y el de juego los que lo tienen (con la cámara de juego, a
	# 1080p, son 80); y cuántos triángulos entre todos: si se pasan, los que son más van con uno más liviano
	"tropa_cerca": [INF, 115.0, 58.0, 30.0],
	"tropa_juego": [115.0, 50.0, 26.0, 14.0],
	"tropa_triangulos": [250000, 340000, 3500000, 12000000],
	# sangre3d.gd: cuántas manchas a la vez en el suelo, cuántos golpes salpicando, y con cuántas gotas cada uno
	"sangre_suelo": [36, 100, 220, 400],
	"sangre_vuela": [12, 32, 64, 96],
	"sangre_gotas": [10, 18, 28, 36],
	# restos3d.gd: cuántos segundos tarda en deshacerse un cuerpo, cuántos hay a la vez, y desde cuántos píxeles por casillero va el esqueleto detallado
	"restos_duran": [24.0, 40.0, 45.0, 45.0],
	"restos_cuerpos": [30, 60, 160, 240],
	"restos_cerca": [INF, 150.0, 90.0, 45.0],
	# pueblo3d.gd y edificio3d.gd
	"chimeneas": [0, 3, 99, 99],                                 # cuántas echan humo en un pueblo. El humo y el fuego de un edificio dañado o que trabaja están siempre
	"particulas": [0.5, 1.0, 1.0, 1.75],
}

const ALCANCE := &"alcance_del_nivel"
const HUMO := &"humo_del_nivel"

## El que hay. Se lee; para cambiarlo, poner().
static var actual := MEDIA
## Pasó a ser otro. Lleva el nivel nuevo.
static var cambio := _senal()


static func poner(nivel: int) -> void:
	nivel = clampi(nivel, BAJA, MAXIMA)
	if nivel == actual:
		return
	actual = nivel
	_avisar()


static func _avisar() -> void:
	RenderingServer.global_shader_parameter_set("nivel_grafico", actual)      # lo leen los sombreadores del campo: mundo.gdshaderinc
	var arbol := Engine.get_main_loop() as SceneTree
	if arbol:
		arbol.get_nodes_in_group(ALCANCE).map(_alcanzar)
		arbol.get_nodes_in_group(HUMO).map(_ahumar)
	cambio.emit(actual)


## Lo que vale en este nivel algo de VALORES.
static func de(que: String) -> Variant:
	return VALORES[que][_prestado.get(que, actual)]


static var _prestado := {}

## Para las pruebas: que un solo renglón valga lo que en otro nivel, y lo demás no. Sin nada, todo como es.
static func prestar(que := "", de_nivel := MEDIA) -> void:
	_prestado = {que: de_nivel} if que else {}
	_avisar()


## Desde y hasta qué distancia de la cámara se ve algo, si depende del nivel: son las de la media, y se multiplican por lo que diga "que". 0 es siempre. Queda
## anotado, y cuando el nivel cambia se acomoda solo.
static func alcance(n: GeometryInstance3D, que: String, desde: float, hasta := 0.0) -> void:
	n.set_meta(ALCANCE, [que, desde, hasta])
	n.add_to_group(ALCANCE)
	_alcanzar(n)


static func _alcanzar(n: GeometryInstance3D) -> void:
	var a: Array = n.get_meta(ALCANCE)
	var por := float(de(a[0]))
	n.visibility_range_begin = maxf(a[1] * por, 0.01) if a[1] > 0.0 else 0.0      # para Godot 0 es sin límite, y acá es nunca
	n.visibility_range_end = maxf(a[2] * por, 0.01) if a[2] > 0.0 else 0.0


## Un humo: en cada nivel, con más o menos bocanadas. También se acomoda solo.
static func humo(n: GPUParticles3D) -> void:
	if not n.has_meta(HUMO):
		n.set_meta(HUMO, n.amount)
		n.add_to_group(HUMO)
	_ahumar(n)


static func _ahumar(n: GPUParticles3D) -> void:
	var van := maxi(roundi(n.get_meta(HUMO) * float(de("particulas"))), 1)
	if n.amount != van:                 # al cambiarlo, empieza de nuevo
		n.amount = van


# GDScript no tiene señales de una clase: ésta es del guion mismo, que está siempre
static func _senal() -> Signal:
	(Nivel3D as Object).add_user_signal("cambio_de_nivel", [{"name": "nivel", "type": TYPE_INT}])
	return Signal(Nivel3D, "cambio_de_nivel")
