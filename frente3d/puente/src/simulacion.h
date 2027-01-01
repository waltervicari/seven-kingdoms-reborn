// Simulacion: la partida del juego original, para GDScript. GPL-3.0-or-later.
//
//	var sim := Simulacion.new()
//	if sim.iniciar({"semilla": 1234, "reinos": 7}):
//		while sim.paso():
//			sim.foto()
//			var u := sim.unidades()						# PackedInt32Array, una fila detrás de otra
//			for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
//				var x := u[i + Simulacion.UNIDAD_X]
//
// Las órdenes del jugador son un método cada una, y devuelven por qué no se puede: 0 (MOTIVO_SE_PUEDE) es que sí.
//
//	var m := sim.construir(rey, 5, x, y)
//	if m: print(Simulacion.motivo(m))		# "falta_dinero"
//	var libres := sim.donde_construir(rey, 5)		# el mapa entero, para la figura de lo que se va a construir: 0 es que ahí no.
//	fantasma.visible = libres[y*200 + x] != 0		# Sobre lo que no se exploró contesta lo mismo en todos lados, y puedo() también
//
// Qué quiere decir cada campo, cada capa y cada orden está en ../sim/sim.h: los nombres salen de ahí.
// Todo es global en el juego: una sola partida a la vez, y nunca dos llamadas al mismo tiempo desde hilos distintos.
#pragma once

#include "sim.h"

#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/string.hpp>

class Simulacion : public godot::RefCounted {
	GDCLASS(Simulacion, godot::RefCounted)

public:
	~Simulacion();

	// Opciones, todas optativas: modo ("demo", "nueva", "cargar", "escenario" o "leccion"), semilla, dificultad, reinos, raza, color, tierra,
	// terreno, partida, escenario (cuál, como lo da escenarios(), y "jugador", quién lo juega), leccion (ídem, lecciones()), datos, config, idioma, idiomas, ordenes (un archivo con una grabacion(), que se repite), y para
	// las pruebas informe, partes, cada y cuadros. Falso si no pudo: ver error().
	// Una partida nueva con todas las opciones del menú del 2D: {"modo": "nueva", "semilla": 1234, "raza": 4, "color": 1, "jugador": "Ana",
	// "ajustes": ajustes(3)}
	bool iniciar(const godot::Dictionary &opciones);
	// Las opciones de una partida nueva, por su nombre en SIM_AJUSTES: las de ese nivel (1 a 5). Las que el nivel no fija son las de
	// "antes" o, si no están, las que trae el juego. Con nivel 0, todas las de "antes" que sirvan
	godot::Dictionary ajustes(int nivel, const godot::Dictionary &antes) const;
	int dificultad(const godot::Dictionary &ajustes) const;		// el número que el 2D pone en "Dificultad"
	// Adelanta hasta tantos pasos. Falso cuando la partida terminó o falló.
	bool paso(int cuantos);
	// En red, el último paso() no se dio: falta alguien, o está en pausa. Hay que pedirlo de nuevo en el próximo cuadro
	bool espera() const;
	// ---- con otras personas, por la red: ver SimApi::red_crear. Textos con columnas separadas por tabulación. Con la sala en la etapa "empieza", iniciar({"modo": "red"})
	bool red_buscar(const godot::Dictionary &opciones);
	godot::String red_partidas() const;		// cuál, nombre, si tiene contraseña, si está llena
	bool red_crear(const godot::Dictionary &opciones, const godot::String &nombre, const godot::String &clave);
	bool red_unirse(int cual, const godot::String &direccion, const godot::String &clave);
	bool red_clave(const godot::String &clave);
	bool red_atender();		// en cada cuadro, también jugando en pausa
	godot::String red_sala();		// y atiende. "#", etapa, soy quien la creó, puedo empezar, raza, color, motivo, mapa; después, uno por jugador: número, nombre, listo, soy yo
	bool red_elegir(const godot::String &que, int valor);
	godot::Dictionary red_ajustes() const;
	bool red_poner_ajustes(const godot::Dictionary &ajustes);
	godot::String red_charla() const;		// quién, qué
	bool red_decir(const godot::String &texto);
	void red_salir();
	bool red_hay() const;		// la biblioteca trae la red
	godot::String red_aviso() const;
	bool red_velocidad(int velocidad);
	// Por Internet: ver SimApi::red_internet. Salvo la primera y la última, son para el hilo de la conexión (guiones/interfaz/internet.gd)
	bool red_internet(const godot::Dictionary &opciones, int papel, int cual_soy, const godot::String &nombre);
	godot::PackedByteArray red_sale() const;
	void red_entra(const godot::PackedByteArray &datos) const;
	void red_enlace(bool volvio) const;
	int red_tanda() const;
	int red_faltan() const;
	int red_entrada() const;
	void red_surgir();
	int red_lugares() const;
	// Seguir después de ganar o perder (estado().resultado): el que perdió queda mirando. Falso si no corresponde
	bool seguir();
	void terminar();
	// Las órdenes que esperan el próximo paso entran ya: para la pausa. Falso si con eso terminó
	bool aplicar();
	// "Rey Elena<TAB>22 oct 1006<TAB>color" de un archivo guardado; vacío si no es una partida
	godot::String que_partida(const godot::String &ruta) const;
	// Si esa partida se puede jugar: se prueba en otro proceso, que es lo único que aguanta un archivo dañado (comprobar/comprobar_partida.cpp).
	// No toca la que está en curso. Si no se pudo probar, dice que sí. Con las opciones de iniciar(): usa datos y config
	bool sirve(const godot::String &ruta, const godot::Dictionary &opciones) const;
	// Guarda en esa ruta, para que el 2D la abra mirando a ese casillero. Sin pisar, no toca un archivo que ya esté
	bool guardar(const godot::String &ruta, const godot::Vector2i &lugar, bool pisar);
	bool traspasar(const godot::String &ruta, const godot::Vector2i &lugar);		// para seguirla en el 2D, exactamente igual: guardar() y lo que se pierde al cargar
	bool toca_guardar() const;		// lo mismo que estado().toca_guardar, sin armar el diccionario: se pregunta en cada paso
	bool guardar_sola(const godot::String &carpeta, const godot::Vector2i &lugar);		// AUTO3D.SAV, y la anterior a AUTO3D2.SAV
	godot::String nombre_para_guardar(const godot::String &carpeta) const;		// ELEN_001.SAV, el primero sin usar
	godot::Vector2i vista() const;		// a dónde miraba quien guardó la partida cargada; (-1, -1) si es una nueva
	// Los secretos de otro reino, con un espía propio metido ahí: abre un informe de secretos(espia), y reporte() pasa a dar ése de los
	// de él. Con 0 se cierra, y ahí se sortea si lo delató. mirando(): el espía del informe abierto, o 0
	bool mirar_secretos(int espia, int cual);
	int mirando() const;
	// En qué edificio está esa caravana o ese barco propio, de paso por una parada; 0 si no
	int de_paso(int recno) const;
	// Los grupos de Ctrl + número. La de cada unidad, en UNIDAD_GRUPO. Devuelve cuántas quedaron, o 0 si no son del jugador
	int agrupar(int grupo, const godot::PackedInt32Array &unidades);
	// Una tecla de "ir a" del 2D: "K", "G", "Y", "H", "F", "J", "+", "-", ">" o "<". Una fila BUSCADO_*, o vacío. Ver SimApi::buscar
	godot::PackedInt32Array buscar(const godot::String &que, const godot::String &clase, int recno, int desde) const;
	void minimapa(int modo, bool en_el_suelo);		// cómo se lo mira, para guardarlo con la partida: estado().minimapa
	// Un reporte del 2D, en texto: ver SimApi::reporte en sim.h
	godot::String reporte(int cual, int modo, int elegido) const;
	// Lo que hay para anotar de este final, o los puestos de un HALLFAME.DAT del 2D, que sólo se lee: ver SimApi::salon
	godot::String salon(const godot::String &archivo) const;
	// Los temas de una clase de la Enciclopedia del 2D, o una lámina: ver SimApi::enciclopedia. La foto, dibujo("E", clase*100 + cual)
	godot::String enciclopedia(int clase, int cual) const;
	// La lista de los escenarios del 2D o, con uno de ellos, de qué se trata: ver SimApi::escenarios. La imagen, dibujo("S", su lugar)
	godot::String escenarios(const godot::String &cual) const;
	// La lista de las lecciones, de qué trata una, y sus páginas: ver SimApi::lecciones y paginas. La imagen, dibujo("T", su lugar), y el botón del que habla una
	// página, dibujo("B", lección*100 + página)
	godot::String lecciones(const godot::String &cual) const;
	godot::String paginas(const godot::String &cual) const;
	godot::Vector2i leccion() const;		// la que se está jugando y en qué página va, desde 1; (0, 0) si no hay
	void pasar_pagina(int cual);
	bool dejar_leccion();		// la partida sigue como una común
	bool activa() const;
	godot::String error() const;

	godot::Dictionary estado() const;
	godot::String nombre(const godot::String &clase, int recno) const;

	// Saca la foto. Todo lo de abajo devuelve lo de la última.
	bool foto();
	int numero_de_foto() const;
#define SIM_LISTA(plural, Tipo, X) godot::PackedInt32Array plural() const;
	SIM_LISTAS(SIM_LISTA)
#undef SIM_LISTA
	godot::PackedByteArray capa(int cual) const;
	int capa_cambio(int cual) const;
	// Los parches de 8x8 que cambiaron después de esa foto: y*25 + x
	godot::PackedInt32Array parches(int cual, int desde) const;

	// ---- órdenes: entran en el próximo paso(). Todas devuelven un MOTIVO_*
	int puedo(int orden, const godot::PackedInt32Array &unidades, const godot::PackedInt32Array &datos) const;
	int ordenar(int orden, const godot::PackedInt32Array &unidades, const godot::PackedInt32Array &datos);
	// El clic derecho del 2D en un casillero, con eso debajo: clase "u", "e" o "p" y su recno, o "". Mueve, ataca, entra...
	int mandar(const godot::PackedInt32Array &unidades, int x, int y, const godot::String &clase, int recno) {
		return ordenar(SIM_ORDEN_MANDAR, unidades, juntar(x, y, letra(clase), recno));
	}
	// En qué orden se convertiría, un ORDEN_*, o 0 si en nada. Para el cursor
	int que_haria(const godot::PackedInt32Array &unidades, int x, int y, const godot::String &clase, int recno) const;
	static godot::String motivo(int cual);		// su nombre: "falta_dinero"
	// Las órdenes que ya entraron, para guardarlas y repetirlas con iniciar({"ordenes": archivo})
	godot::String grabacion() const;

	// ---- consultas: del momento, no de la foto. Listas por filas, como unidades(): ACCION_ORDEN, ACCION_CAMPOS...
	// Qué puede hacer lo elegido: las unidades (clase "u"), o un solo edificio "e", pueblo "p" o reino "r"
	godot::PackedInt32Array acciones(const godot::String &clase, const godot::PackedInt32Array &recnos) const;
	// trabajadores(edificio), razas(pueblo), cola("p" o "e", recno), espias("", 0), mensajes(), noticias()...
	godot::PackedInt32Array detalle(int cual, const godot::String &clase, int recno) const;
#define SIM_DETALLE(plural, Tipo, X, con_clase) \
	godot::PackedInt32Array plural##_de(int recno) const { return detalle(SIM_DETALLE_##X, "", recno); } \
	godot::PackedInt32Array plural##_con_clase(const godot::String &clase, int recno) const { return detalle(SIM_DETALLE_##X, clase, recno); }
	SIM_DETALLES(SIM_DETALLE)
#undef SIM_DETALLE
	// Lo que pasó desde la última vez que se pidieron: EVENTO_*
	godot::PackedInt32Array eventos();
	// Lo que hay que tocar por lo que pasó desde la última vez, SONIDO_*: con cuánto volumen y de qué lado lo dice mirando el
	// casillero x, y. libres: cuántos más se pueden tocar a la vez
	godot::PackedInt32Array sonidos(int x, int y, int giro, int libres);
	void hablar(int que, const godot::String &clase, int recno, int cual);		// VOZ_ELEGIDA, VOZ_ORDEN, VOZ_CONTRATADA
	godot::PackedByteArray onda(const godot::String &nombre) const;		// un .WAV del juego, entero; vacío si no está
	// Las unidades del jugador en un recuadro de casilleros, primero la que manda
	godot::PackedInt32Array unidades_en(int x1, int y1, int x2, int y2) const;
	godot::PackedInt32Array tropa_de(int recno) const;
	// De cada guarida que hay, también las no descubiertas: modelo, x, y. Sólo para leer sus dibujos de antes
	godot::PackedInt32Array guaridas() const;
	// De varias, la que decide por todas y muestra el panel. Va primera al pedir acciones()
	int la_que_manda(const godot::PackedInt32Array &unidades) const;
	// Dónde se puede construir eso: una capa como las de la foto, por la esquina. tipo 0: fundar un pueblo
	godot::PackedByteArray donde_construir(int unidad, int tipo) const;
	// Qué se le puede decir a un reino: {"pregunta": texto, "opciones": [{"dato": 5, "texto": "$500."}]}. Vacío si ya está todo
	godot::Dictionary dialogo(int reino, int tema, int dato1) const;
	bool idioma(const godot::String &codigo);

	// ---- textos y dibujos de la interfaz, en el idioma elegido. Con preparar() andan sin partida, para el menú
	bool preparar(const godot::Dictionary &opciones);		// datos, config, idiomas, idioma: como en iniciar()
	godot::String texto(const godot::String &cual) const;	// por su nombre en ../sim/textos.cpp: texto("pausa")
	godot::String rotulo(int cual, int de) const;			// un ROTULO_* de datos()
	godot::Ref<godot::Image> dibujo(const godot::String &clase, int cual, int rango) const;		// nulo si no hay
	static godot::PackedStringArray dibujos_pedidos();		// los que se le pidieron a dibujo() desde que se abrió el programa: "t8", "t1:2", sin repetir

	// mover(unidades, x, y), construir(unidad, tipo, x, y)...: una por renglón de SIM_ORDENES
	template <int Tipo, typename... N> int orden(N... n) { return ordenar(Tipo, godot::PackedInt32Array(), juntar(n...)); }
	template <int Tipo, typename... N> int orden_en_grupo(const godot::PackedInt32Array &unidades, N... n) {
		return ordenar(Tipo, unidades, juntar(n...));
	}

protected:
	static void _bind_methods();

private:
	bool fallar(const godot::String &que);
	enum Abre { SOLO_PREPARAR, UNA_PARTIDA, UNA_BUSQUEDA, UNA_SALA, POR_INTERNET };
	bool abrir(const godot::Dictionary &opciones, Abre que, const godot::String &nombre = "", const godot::String &clave = "", int papel = 0, int cual_soy = 0);
	bool cargar_biblioteca();
	bool abrir_biblioteca(const godot::String &ruta);
	bool renovar(const SimOpciones &o);
	const SimCapa *capa_de(int cual) const;
	static bool leer_ajustes(const godot::Dictionary &de, SimAjustes &ajustes);		// falso si hay uno que no existe
	static int letra(const godot::String &clase) { return clase.is_empty() ? 0 : clase[0]; }
	template <typename... N> static godot::PackedInt32Array juntar(N... n) {
		godot::PackedInt32Array res;
		(res.push_back(n), ...);
		return res;
	}

	const SimFoto *ultima = nullptr;
	bool en_sala = false;		// abrí una sala o una búsqueda, y todavía no empezó
	bool mia = false;		// esta es la que tiene la partida
	bool esperando = false;
	godot::String falla;
};
