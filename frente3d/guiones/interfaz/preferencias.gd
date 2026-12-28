# Lo que se elige en «Opciones» (menu_opciones.gd) y en el 2D guardaba CONFIG.DAT: la ayuda, el fondo de los informes, las noticias, las insignias, las rutas y la
# velocidad del mapa; y la sangre, que el 2D no tiene. Son sólo de lo que se ve: no van al puente, porque Config se escribe en las partidas guardadas. Los valores son los de OCONFIG.cpp.
# El volumen lo lleva Sonido3D; la calidad, Nitidez3D; y el teclado, TecladoInterfaz. GPL-3.0-or-later. Parte de 7k-moderno.
class_name PreferenciasInterfaz

const DE_FABRICA := {
	"ayuda": 2,                # help_mode: 0 ninguna, 1 sólo el título, 2 con su explicación
	"informes_opacos": false,  # opaque_report
	"todas_las_noticias": true,      # disp_news_flag
	"insignias_siempre": true, # show_all_unit_icon; si no, las de las elegidas y la que está bajo el mouse
	"rutas": 3,                # show_unit_path: 1 en la pantalla, 2 en el minimapa
	"velocidad_mapa": 5,       # scroll_speed, de 0 a 10
	"sangre": true,            # sangre3d.gd
	"actualizaciones": true,   # si al abrir el juego se fija si hay una versión nueva: actualizador.gd
}
const DEJA_VER := 0.88         # lo que tapa el fondo de un informe transparente, y el de las noticias

static var _son := DE_FABRICA.duplicate()


static func de(cual: String) -> Variant:
	return _son[cual]


static func todas() -> Dictionary:
	return _son.duplicate()


## Al arrancar. Una prueba o una captura no dependen de lo que alguien eligió: van con las de fábrica
static func leer(i: Interfaz3D) -> void:
	_son = DE_FABRICA.duplicate()
	var c := ConfigFile.new()
	if not ["captura", "prueba", "secuencia"].any(func(a: String) -> bool: return i.p.argumentos.has(a)) and c.load(Interfaz3D.AJUSTES) == OK:
		for cual: String in DE_FABRICA:
			var v: Variant = c.get_value("opciones", cual, DE_FABRICA[cual])
			if typeof(v) == typeof(DE_FABRICA[cual]):
				_son[cual] = v
	aplicar(i)


static func poner(i: Interfaz3D, cuales: Dictionary) -> void:
	_son.merge(cuales, true)
	var c := ConfigFile.new()
	c.load(Interfaz3D.AJUSTES)
	for cual: String in _son:
		c.set_value("opciones", cual, _son[cual])
	c.save(Interfaz3D.AJUSTES)
	aplicar(i)


## Lo que no se pregunta en cada cuadro.
static func aplicar(i: Interfaz3D) -> void:
	i.camara.rapidez = (_son.velocidad_mapa + 1) / float(DE_FABRICA.velocidad_mapa + 1)      # como World::process(): espera 500 / (scroll_speed + 1)
	i.hojas(1.0 if _son.informes_opacos else DEJA_VER)
	i._ayuda.modulate.a = 1.0 if _son.ayuda else 0.0
	Tropa.con_sangre = _son.sangre and not "--sin-sangre" in OS.get_cmdline_user_args()
	i.avisos.ensuciar()
	i.rutas_del_minimapa()
