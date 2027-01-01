/* sim.h: la simulación original como biblioteca (lib7ksim.so). GPL-3.0-or-later.
 *
 * Es lo único que comparten los dos lados: acá no hay nada del juego ni de Godot, sólo C.
 * Se carga con dlopen y se pide la tabla con sim_api(). Reglas:
 *
 * - Todo es global en el juego: una sola partida a la vez por proceso, y nunca dos llamadas al mismo tiempo.
 * - La foto sólo lee. Nunca gasta azar ni cambia la partida: lo vigila "./sk probar puente".
 * - La foto respeta lo que el 2D le oculta al jugador: unidades en la niebla, espías ajenos y lo no
 *   explorado no están. Lo que no figura en la foto, no se puede dibujar.
 * - Un error interno del juego no cierra el programa: la llamada devuelve SIM_ERROR, error() dice qué
 *   pasó, y desde ahí la simulación queda muerta hasta reiniciar el proceso.
 *
 * Todos los registros son de int32_t, sin huecos: del lado de Godot se copian de golpe a un
 * PackedInt32Array y los nombres de los campos salen de estas mismas listas.
 */
#ifndef SIM_H
#define SIM_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SIM_VERSION 26		/* cambia con cualquier cosa de este archivo */

enum { SIM_MAPA = 200, SIM_PARCHE = 8, SIM_PARCHES = SIM_MAPA / SIM_PARCHE };	/* el mapa es siempre de 200x200 */

enum { SIM_ERROR = -1, SIM_TERMINADA = 0, SIM_SIGUE = 1, SIM_ESPERA = 2 };		/* SIM_ESPERA: en red, el paso no se dio: falta el mensaje de alguien, o está en pausa */

/* ------------------------------------------------------------------ empezar */

enum {
	SIM_DEMO,		/* sólo reinos de la máquina, con el mapa a la vista */
	SIM_NUEVA,		/* el reino de una persona, que juega con ordenar() */
	SIM_CARGAR,		/* una partida guardada (.SAV) */
	SIM_ESCENARIO,	/* uno de los del 2D: ver SimApi::escenarios. Lo juega "jugador" */
	SIM_LECCION,	/* una de las del 2D: ver SimApi::lecciones */
	SIM_RED			/* con otras personas: la de la sala que está en la etapa "empieza". Ver SimApi::red_crear */
};

/* Las opciones de una partida nueva, las de las cuatro hojas del menú del 2D, en su orden. A(nombre, desde, hasta) */
#define SIM_AJUSTES(A) \
	A(dificultad, 1, 6)			/* el nivel; 6, a medida: se tocó alguna de las que fija el nivel */ \
	A(reinos, 2, 7)				/* contando el de la persona. Lo fija el nivel */ \
	A(terreno, 1, 3)			/* normal, nevado, árido */ \
	A(tierra, 1, 3)				/* poca, media, mucha */ \
	/* de acá a sucesos, los fija el nivel */ \
	A(explorado, 0, 1) A(niebla, 0, 1) \
	A(tesoro, 1, 4) A(tesoro_rivales, 1, 4) A(agresividad, 1, 4) \
	A(fryhtans, 0, 2)			/* ninguno, defensivos, ofensivos */ \
	A(reinos_al_azar, 0, 1) \
	A(recursos, 1, 10) A(recursos_cerca, 0, 1) \
	A(pueblos, 1, 30)			/* el 2D ofrece 7, 15 y 30 */ \
	A(resistencia, 1, 3) A(surgen_pueblos, 0, 1) A(surgen_reinos, 0, 1) \
	A(sucesos, 0, 3)			/* nunca ... a menudo */ \
	/* con qué se gana, además de vencer a todos: 1 si cuenta, y cuánto hay que juntar */ \
	A(meta_aliados, 0, 1)		/* ganan juntos los que queden, si son todos aliados entre sí */ \
	A(meta_fryhtans, 0, 1) \
	A(meta_poblacion, 0, 1) A(cuanta_poblacion, 100, 5000) \
	A(meta_economia, 0, 1) A(cuanta_economia, 100, 5000) \
	A(meta_puntaje, 0, 1) A(cuanto_puntaje, 100, 10000) \
	A(meta_plazo, 0, 1) A(cuantos_anios, 1, 100)

typedef struct {
#define SIM_AJUSTE(nombre, desde, hasta) int32_t nombre;
	SIM_AJUSTES(SIM_AJUSTE)
#undef SIM_AJUSTE
} SimAjustes;

/* En lo que vale 0 se usa lo que trae el juego. */
typedef struct {
	const char *datos;		/* carpeta juego/data */
	const char *config;		/* carpeta propia donde escribir. Acá se lee config.txt, si hay. No la del juego 2D */
	const char *partida;	/* SIM_CARGAR: archivo .SAV. SIM_ESCENARIO y SIM_LECCION: cuál, como lo dan escenarios() y lecciones() */
	const char *idiomas;	/* carpeta con los catálogos compilados (.sk/locale). Sin esto, todo en inglés */
	const char *idioma;		/* "es", "de", "pt_BR"... Vacío o desconocido = inglés. Se juega igual, pero ver nation_name_str en 01, sección 9 */
	const char *ordenes;	/* archivo con una grabacion(): empieza esa partida y repite sus órdenes solas */
	int32_t modo;
	int32_t semilla;		/* 0 = según la hora */
	int32_t dificultad;		/* 1 muy fácil ... 5 muy difícil. Fija también niebla, reinos y lo demás de cada nivel */
	int32_t reinos;			/* 1 a 7, contando el de la persona */
	int32_t raza;			/* 1 a 10, la del reino de la persona */
	int32_t color;			/* 1 a 7 */
	int32_t tierra;			/* 1 poca, 2 media, 3 mucha */
	int32_t terreno;		/* 1 a 3, juego de suelos y árboles */
	/* Sólo SIM_NUEVA: todas las opciones, y no las cuatro de arriba (dificultad, reinos, tierra y terreno). La partida que empieza es la del
	   menú del 2D con ese número de mapa. Sin esto, la de "7kaa -newgame", que no es la misma: ver armar_partida(), en sim.cpp */
	const SimAjustes *ajustes;
	const char *jugador;	/* el nombre de la persona, en UTF-8: entran 20 bytes. Vacío = el que trae el juego */

	/* para las pruebas: lo mismo que -testreport, -teststate, -testinterval y -testframes. Rutas absolutas */
	const char *informe;
	const char *partes;
	int32_t cada;
	int32_t cuadros;
	int32_t velocidad;		/* SIM_CARGAR: a cuál queda (SimEstado). 0 = la que pone el 2D al cargar desde el menú principal; -1 = con la que se guardó, como el 2D adentro de una partida: puede ser 0, en pausa */
	int32_t voces;			/* con qué azar se elige, de las voces de una unidad, cuál suena. 0 = según la hora, como en el 2D */
} SimOpciones;

/* ------------------------------------------------------------------ estado de la partida */

enum { SIM_EN_CURSO, SIM_GANO, SIM_PERDIO, SIM_GANO_OTRO, SIM_SE_RETIRO, SIM_SIN_JUGADOR, SIM_CORTADA };	/* resultado */

#define SIM_CAMPOS_ESTADO(X) \
	X(cuadro)			/* pasos desde que empezó. 10 son un día */ \
	X(anio) X(mes) X(dia) \
	X(cuadro_dia)		/* 0 a 9 */ \
	X(velocidad)		/* pasos por segundo que pide la partida: 1000/velocidad ms cada uno. 0 = pausa */ \
	X(jugador)			/* reino de la persona, 0 si no hay */ \
	X(terminada) X(resultado) \
	X(semilla)			/* la del mapa */ \
	X(azar)				/* el generador, para comparar partidas */ \
	X(terreno) X(tierra) \
	X(dificultad)		/* 1 a 5, o 6 si las opciones no son las de ningún nivel */ \
	X(niebla)			/* 1 si hay niebla de guerra */ \
	X(altura_exacta)	/* 1 si la capa ALTURA es la del generador; 0 si se dedujo del tipo de suelo */ \
	X(lluvia)			/* 0 a 12 */ \
	X(nieve)			/* 0 a 8 */ \
	X(nubes)			/* 0 a 10 */ \
	X(temperatura) \
	X(viento)			/* 0 a 100 */ \
	X(viento_dir)		/* grados */ \
	X(nieve_suelo)		/* 0 a 0x1800 */ \
	X(rayo)				/* 110 a 105 destello, hasta 101 se apaga, 100 o menos nada */ \
	X(truena)			/* 1 si hay tormenta eléctrica, también entre un rayo y otro */ \
	X(temblor) X(temblor_x) X(temblor_y) \
	X(toca_guardar)		/* 1 en el paso en el que el 2D guarda solo: el día 1 de un mes de cada dos, si hay una persona jugando */ \
	X(minimapa)			/* 0 el terreno, 1 de quién es cada lugar, 2 liso: el del 2D, que se guarda con la partida. Una nueva empieza en 0 */ \
	X(minimapa_en_el_suelo)	/* 1 si, con el minimapa en 1, los reinos se pintan también en el terreno */

/* ------------------------------------------------------------------ registros de la foto
 *
 * "id" identifica al objeto mientras vive; los recno se reciclan. Las posiciones son píxeles del juego
 * original, 32 por casillero; "x1..y2" son casilleros. "reino" es el que se ve: 0 = independiente.
 */

/* Una fila por unidad a la vista: las que están adentro de algo no figuran. */
#define SIM_CAMPOS_UNIDAD(X) \
	X(id) X(recno) \
	X(tipo)				/* UNIT_*, 1 a 44 */ \
	X(nombre)			/* name_id de las personas */ \
	X(clase)			/* 'H' persona, 'C' caravana, 'W' arma, 'S' barco, 'M' monstruo, 'G' dios */ \
	X(movil)			/* 'L' tierra, 'S' mar, 'A' aire */ \
	X(sprite) X(reino) X(raza) \
	X(x) X(y)			/* esquina superior izquierda; el centro es +16 */ \
	X(x_antes) X(y_antes)	/* dónde estaba en la foto anterior */ \
	X(seguida)			/* 1 = interpolar desde antes; 0 = apareció: ponerla de una en x,y */ \
	X(ocupa_x) X(ocupa_y)	/* la esquina del casillero que ocupa: al marchar, el siguiente */ \
	X(va_x) X(va_y)		/* hasta dónde sigue derecho; sólo si el 2D muestra su camino, si no es lo mismo que ocupa */ \
	X(dir)				/* 0 norte, 1 noreste ... 7 noroeste */ \
	X(dir_final) X(giro)	/* giro: -60 a 60, avance hacia la dirección vecina */ \
	X(velocidad)		/* píxeles por paso */ \
	X(accion)			/* 1 quieta, 2 por marchar, 3 marcha, 4 espera, 5 ataca, 6 gira, 7 barco a la playa, 8 muere */ \
	X(cuadro) X(cuadros)	/* cuadro de la animación, desde 1, y cuántos tiene */ \
	X(ataque)			/* cuál de sus ataques, 0 a 2 */ \
	X(espera)			/* cuadros que faltan para el próximo golpe */ \
	X(guardia)			/* 0, o cuánto lleva cubriéndose */ \
	X(vida) X(vida_max) \
	X(rango)			/* 0 soldado, 1 general, 2 rey */ \
	X(oficio)			/* SKILL_*, sólo si el 2D lo muestra; si no, 0 */ \
	X(nivel)			/* nivel de combate; -1 si el 2D no lo muestra */ \
	X(propia)			/* 1 si obedece al jugador, incluidos sus espías disfrazados */ \
	X(espia)			/* 1 si es un espía del jugador */ \
	X(dios) X(monstruo)	/* god_id, get_monster_id */ \
	X(version)			/* nivel del arma */ \
	X(vaiven)			/* barcos: píxeles de balanceo */ \
	X(en_playa) \
	X(pasajeros)		/* barcos; -1 si el 2D no lo muestra */ \
	X(detonada)			/* la carreta explosiva ya se encendió */ \
	X(grupo)			/* 1 a 9: el que le puso el jugador con agrupar(). 0 si no tiene, o si no es de su color */ \
	X(poder_x) X(poder_y)	/* un dios que está usando su poder: en qué casillero; si no, -1 */

#define SIM_CAMPOS_EDIFICIO(X) \
	X(id) X(recno) \
	X(tipo)				/* FIRM_* */ \
	X(modelo)			/* firm_build_id: con la raza o la orientación incluida */ \
	X(reino) X(raza) \
	X(x1) X(y1) X(x2) X(y2) \
	X(vida) X(vida_max) \
	X(en_obra) X(etapa) X(etapas)	/* etapa: desde 0, sólo en obra */ \
	X(activo)			/* 1 si está produciendo */ \
	X(cuadro) X(cuadros) \
	X(atacado)			/* 1 si lo atacaron en los últimos dos días */ \
	X(propio) X(espia)	/* espia: 1 si hay un espía del jugador adentro */ \
	X(trabajadores)		/* -1 si el 2D no lo muestra */ \
	/* las pilas que se ven afuera: 1 a 3 materia prima (arcilla, cobre, hierro), 11 a 13 sus productos */ \
	X(pila1) X(pila1_cantidad) \
	X(pila2) X(pila2_cantidad) \
	X(pila3) X(pila3_cantidad) \
	X(pila_max)

#define SIM_CAMPOS_PUEBLO(X) \
	X(id) X(recno) \
	X(nombre)			/* town_name_id */ \
	X(reino) X(raza)	/* raza: la mayoría */ \
	X(x1) X(y1) X(x2) X(y2) \
	X(traza)			/* layout_id, 1 a 78 */ \
	X(primer_lugar) X(lugares)	/* sus filas en la lista de lugares */ \
	X(poblacion) X(atacado) X(propio) X(espia)

/* Cada casa, planta, cultivo o bandera de un pueblo. */
#define SIM_CAMPOS_LUGAR(X) \
	X(pueblo)			/* id del pueblo */ \
	X(tipo)				/* 1 casa, 2 planta, 3 cultivo, 4 bandera (sólo si el pueblo tiene reino) */ \
	X(objeto)			/* casa: fila de TOWNBULD. planta: dibujo de plant_res. cultivo: 1 a 9 */ \
	X(raza) X(codigo)	/* de las casas */ \
	X(x) X(y)			/* píxeles del mapa: el medio de la base. De un cultivo, la esquina de arriba a la izquierda */

#define SIM_CAMPOS_PROYECTIL(X) \
	X(id) X(recno) X(sprite) \
	X(clase)			/* 'S' recto, 'P' parábola, 'H' sigue al blanco, 'F' llama */ \
	X(reino) \
	X(x) X(y) X(x_antes) X(y_antes) X(seguida) \
	X(altura) X(altura_antes)	/* píxeles sobre el piso */ \
	X(origen_x) X(origen_y) X(destino_x) X(destino_y) \
	X(blanco_x) X(blanco_y)	/* el casillero al que le tira, en píxeles. El destino está corrido por el dibujo del 2D: hasta tres casilleros más cerca */ \
	X(paso) X(pasos) \
	X(dir) X(accion) X(cuadro) X(cuadros) \
	X(blanco)			/* a qué le tira: 'L', 'S' o 'A' */

/* Chispas, humo y magia de los dioses, y los tornados. */
#define SIM_CAMPOS_EFECTO(X) \
	X(id) X(recno) \
	X(tornado) X(sprite) \
	X(x) X(y) X(x_antes) X(y_antes) X(seguida) \
	X(dir) X(accion) X(cuadro) X(cuadros) \
	X(vida)				/* cuadros que le quedan */ \
	X(capa)				/* 8 = en el aire */

#define SIM_CAMPOS_SITIO(X) \
	X(id) X(recno) \
	X(tipo)				/* 1 mineral, 2 pergamino, 3 monedas */ \
	X(objeto)			/* mineral: 1 a 3. pergamino: raza. monedas: cuánto valen */ \
	X(reserva) X(con_mina) \
	X(tapado)			/* 1 si tiene algo construido encima: el 2D lo muestra sólo en el minimapa */ \
	X(x) X(y)			/* casillero */

#define SIM_CAMPOS_ROCA(X) \
	X(id) X(recno) \
	X(suelo)			/* 0 roca que estorba, 1 suelo decorativo que se pisa */ \
	X(modelo)			/* rock_recno */ \
	X(x1) X(y1) X(x2) X(y2) \
	X(cuadro)

/* Un edificio que se está derrumbando. */
#define SIM_CAMPOS_RUINA(X) \
	X(id) X(recno) X(tipo) X(modelo) X(reino) \
	X(x1) X(y1) X(x2) X(y2) \
	X(cuadro)			/* 1 a 6 */

/* Un edificio que estaba en la foto anterior y ya no existe. */
enum {
	SIM_BAJA_DESTRUIDO = 1,	/* se quedó sin vida, terminado o en obra: lo atacaron, un incendio, un terremoto, un tornado */
	SIM_BAJA_VENDIDO,
	SIM_BAJA_CANCELADO,		/* el dueño dejó la obra */
	SIM_BAJA_DEMOLIDO,		/* el dueño lo demolió. También el que se queda sin vida por un saboteador: las reglas anotan lo mismo */
	SIM_BAJA_CERRADO		/* se terminó su reino */
};
#define SIM_CAMPOS_BAJA(X) \
	X(id) X(recno) \
	X(motivo)			/* SIM_BAJA_* */

/* Una unidad que estaba a la vista en la foto anterior y ya no existe porque un jugador la licenció: para las reglas se va, y en pantalla cae como si la mataran. */
#define SIM_CAMPOS_LICENCIADA(X) \
	X(id) X(recno)

/* A esa unidad, el poder del genio le sacó lealtad desde la foto anterior. Sólo si el genio o ella son del jugador. */
#define SIM_CAMPOS_ASUSTADA(X) \
	X(id) X(dios)		/* los dos, como en unidades */

#define SIM_CAMPOS_REINO(X) \
	X(recno) \
	X(esquema)			/* color_scheme_id, 1 a 7 */ \
	X(color)			/* 0xRRGGBB, el del minimapa original */ \
	X(raza) X(maquina)	/* maquina: 1 si lo maneja la IA */ \
	X(propio) X(contacto) \
	X(relacion)			/* con el jugador: 0 guerra, 1 tensión, 2 neutral, 3 amistad, 4 alianza; -1 sin jugador */ \
	X(caja) X(comida) X(reputacion) X(poblacion)	/* sólo el propio, o todos si no hay jugador; si no, -1 */ \
	X(caja_anio) X(comida_anio) X(reputacion_anio)	/* cuánto cambiaron en 365 días, lo que la barra del 2D pone entre paréntesis; si no, 0 */

/* La lista de listas: nombre en plural, nombre en singular, campos. */
#define SIM_LISTAS(L) \
	L(unidades, Unidad, UNIDAD) \
	L(edificios, Edificio, EDIFICIO) \
	L(pueblos, Pueblo, PUEBLO) \
	L(lugares, Lugar, LUGAR) \
	L(proyectiles, Proyectil, PROYECTIL) \
	L(efectos, Efecto, EFECTO) \
	L(sitios, Sitio, SITIO) \
	L(rocas, Roca, ROCA) \
	L(ruinas, Ruina, RUINA) \
	L(bajas, Baja, BAJA) \
	L(licenciadas, Licenciada, LICENCIADA) \
	L(asustadas, Asustada, ASUSTADA) \
	L(reinos, Reino, REINO)

#define SIM_CAMPO(nombre) int32_t nombre;
typedef struct { SIM_CAMPOS_ESTADO(SIM_CAMPO) } SimEstado;
typedef struct { SIM_CAMPOS_UNIDAD(SIM_CAMPO) } SimUnidad;
typedef struct { SIM_CAMPOS_EDIFICIO(SIM_CAMPO) } SimEdificio;
typedef struct { SIM_CAMPOS_PUEBLO(SIM_CAMPO) } SimPueblo;
typedef struct { SIM_CAMPOS_LUGAR(SIM_CAMPO) } SimLugar;
typedef struct { SIM_CAMPOS_PROYECTIL(SIM_CAMPO) } SimProyectil;
typedef struct { SIM_CAMPOS_EFECTO(SIM_CAMPO) } SimEfecto;
typedef struct { SIM_CAMPOS_SITIO(SIM_CAMPO) } SimSitio;
typedef struct { SIM_CAMPOS_ROCA(SIM_CAMPO) } SimRoca;
typedef struct { SIM_CAMPOS_RUINA(SIM_CAMPO) } SimRuina;
typedef struct { SIM_CAMPOS_BAJA(SIM_CAMPO) } SimBaja;
typedef struct { SIM_CAMPOS_LICENCIADA(SIM_CAMPO) } SimLicenciada;
typedef struct { SIM_CAMPOS_ASUSTADA(SIM_CAMPO) } SimAsustada;
typedef struct { SIM_CAMPOS_REINO(SIM_CAMPO) } SimReino;
#undef SIM_CAMPO

/* ------------------------------------------------------------------ el mapa, por capas
 *
 * Cada capa es una matriz de SIM_MAPA x SIM_MAPA por filas, lista para subir como textura. Todo lo no
 * explorado vale 0 en todas.
 */
#define SIM_CAPAS(X) \
	X(SUELO, 1)			/* bits 0-2: tipo que manda (1 agua, 2 pasto oscuro, 3 pasto claro, 4 meseta), 0 = sin explorar. */ \
						/* bits 3-5: tipo secundario. bit 7: se cubre de nieve */ \
	X(ESQUINAS, 4)		/* NO, NE, SO, SE: tipo en los 4 bits bajos, y en los altos 1 bajo, 2 medio, 4 alto o sus sumas */ \
	X(TERRENO, 2)		/* uint16, terrain_id: la baldosa del 2D */ \
	X(COSAS, 1)			/* bits 0-3: 1 colina, 2 árbol, 3 pueblo, 4 edificio, 5 muro, 15 roca. bits 4-7: 1 sitio, 3 suelo decorativo */ \
	X(DATO, 4)			/* uint32, según COSAS. Los 16 bits bajos y los 8 siguientes son: */ \
						/* colina: bloque de arriba y bloque de abajo. árbol: x | y<<8 adentro del casillero, y dibujo. */ \
						/* pueblo, edificio y roca: recno. muro: vida<<8, y tipo. */ \
						/* con sitio o suelo decorativo, los 8 siguientes son su recno */ \
	X(PASO, 1)			/* bit 0: hoy se puede caminar. 1: navegar. 2: costa. 3: ahí se puede hacer un puerto */ \
	X(TERRITORIO, 1)	/* reino dueño; 8 = en disputa */ \
	X(VISTA, 1)			/* 0 sin explorar, 30 recordado, 87 a la vista */ \
	X(FUEGO, 1)			/* 0 a 100 */ \
	X(ALTURA, 1)		/* de los vértices: SIM_MAPA+1 por lado. 0 a 255; el agua llega a 59 y la meseta empieza en 200 */

#define SIM_CAPA(nombre, bytes) SIM_CAPA_##nombre,
enum { SIM_CAPAS(SIM_CAPA) SIM_CANTIDAD_CAPAS };
#undef SIM_CAPA

typedef struct {
	const uint8_t *datos;
	int32_t lado;			/* SIM_MAPA, o uno más en ALTURA */
	int32_t bytes;			/* por casillero */
	int32_t cambio;			/* número de la última foto en la que cambió algo */
	const int32_t *parches;	/* lo mismo por parche de 8x8: SIM_PARCHES x SIM_PARCHES, por filas */
} SimCapa;

typedef struct {
	int32_t numero;			/* sube en cada foto y no vuelve a empezar: para recordar hasta dónde se dibujó */
	SimEstado estado;
	SimCapa capas[SIM_CANTIDAD_CAPAS];
#define SIM_LISTA(plural, Tipo, X) const Sim##Tipo *plural; int32_t cantidad_##plural;
	SIM_LISTAS(SIM_LISTA)
#undef SIM_LISTA
} SimFoto;

/* ------------------------------------------------------------------ órdenes del jugador
 *
 * Una orden es un tipo, hasta cinco números y, en las que lo dicen, una lista de unidades (recno). Son del reino de la
 * persona: no hay forma de mandar por otro. ordenar() la revisa y la pone en una cola que se vacía al empezar el próximo
 * paso(), donde se revisa otra vez, porque las anteriores pudieron cambiar algo. Ahí se convierte en los mismos mensajes
 * MSG_* que se mandan dos PC en red, y los procesa el mismo código. La tabla completa, con qué hace el 2D en cada caso y
 * qué órdenes no tienen mensaje, está en docs/analisis/10-caminos-y-ordenes.md.
 *
 * De la lista de unidades se usan las que sirven y se ignoran las demás (ajenas, muertas, adentro de algo), como en el 2D.
 *
 * O(NOMBRE, método, con lista de unidades, cuántos números, nombre de cada número...)
 */
#define SIM_ORDENES(O) \
	/* unidades en el mapa */ \
	O(MANDAR, mandar, 1, 4, "x", "y", "clase", "recno")	/* el clic derecho del 2D en ese casillero, con eso debajo ('u', 'e' o 'p' */ \
							/* y su recno, o 0 y 0): decide si es mover, atacar, entrar... Qué va a ser, lo dice que_haria() */ \
	O(MOVER, mover, 1, 2, "x", "y") \
	O(MARCHAR, marchar, 1, 2, "x", "y")				/* mover sin contestar los ataques: el doble clic del 2D */ \
	O(PUNTO_DE_PASO, punto_de_paso, 1, 2, "x", "y")	/* se suma al camino: Alt en el 2D */ \
	O(PARAR, parar, 1, 0)							/* el 2D no tiene botón para esto */ \
	O(ATACAR_UNIDAD, atacar_unidad, 1, 1, "unidad") \
	O(ATACAR_EDIFICIO, atacar_edificio, 1, 1, "edificio") \
	O(ATACAR_PUEBLO, atacar_pueblo, 1, 1, "pueblo") \
	O(ENTRAR_A_EDIFICIO, entrar_a_edificio, 1, 1, "edificio")	/* a trabajar, a mandar, a defender o a reparar, según quién sea */ \
	O(ENTRAR_A_PUEBLO, entrar_a_pueblo, 1, 1, "pueblo") \
	O(SUBIR_A_BARCO, subir_a_barco, 1, 1, "barco") \
	O(ASENTAR, asentar, 1, 2, "x", "y")				/* fundar un pueblo de 4x4 con esa esquina */ \
	O(CONSTRUIR, construir, 0, 4, "unidad", "tipo", "x", "y")	/* tipo: FIRM_*. x, y: la esquina */ \
	O(VOLVER_AL_FUERTE, volver_al_fuerte, 1, 0) \
	O(AGRESIVAS, agresivas, 1, 1, "valor")			/* si atacan por su cuenta: 0 o 1 */ \
	O(PREMIAR, premiar, 1, 0) \
	O(DESBANDAR, desbandar, 1, 0) \
	O(ASCENDER, ascender, 0, 1, "unidad")			/* de soldado a general */ \
	O(DEGRADAR, degradar, 0, 1, "unidad") \
	O(CORONAR, coronar, 0, 1, "unidad")				/* el sucesor, cuando murió el rey */ \
	O(PODER_DIVINO, poder_divino, 0, 4, "unidad", "cual", "x", "y")	/* cual: 1, o 2 el tornado del dios nórdico */ \
	/* espías sueltos */ \
	O(DISFRAZAR, disfrazar, 1, 1, "reino")			/* 0 = independiente */ \
	O(AVISAR_DESERCION, avisar_desercion, 1, 1, "valor")	/* si el reino del disfraz se entera cuando se van */ \
	O(DEJAR_DE_ESPIAR, dejar_de_espiar, 1, 0) \
	/* caravanas y barcos */ \
	O(PARADA, parada, 0, 3, "unidad", "cual", "edificio")	/* cual: 1 a 3 */ \
	O(QUITAR_PARADA, quitar_parada, 0, 2, "unidad", "cual") \
	O(CARGAR_EN_PARADA, cargar_en_parada, 0, 3, "unidad", "cual", "bien")	/* 0 lo que haya, 1 a 3 materias, 4 a 6 productos (prende o apaga), 7 nada */ \
	O(COPIAR_RUTA, copiar_ruta, 0, 2, "unidad", "modelo") \
	O(COMERCIO_AUTOMATICO, comercio_automatico, 0, 2, "barco", "valor") \
	O(DESEMBARCAR, desembarcar, 0, 1, "barco") \
	O(DESEMBARCAR_A_UNO, desembarcar_a_uno, 0, 2, "barco", "cual")	/* cual: desde 1, el orden de a_bordo() */ \
	/* cualquier edificio */ \
	O(VENDER, vender, 0, 1, "edificio") \
	O(DEMOLER, demoler, 0, 1, "edificio")			/* sólo si está tan roto que nadie lo compra */ \
	O(CANCELAR_OBRA, cancelar_obra, 0, 1, "edificio") \
	O(PEDIR_REPARACION, pedir_reparacion, 0, 1, "edificio")	/* manda al constructor libre más cercano */ \
	O(SACAR_CONSTRUCTOR, sacar_constructor, 0, 1, "edificio") \
	O(SACAR_TRABAJADOR, sacar_trabajador, 0, 2, "edificio", "cual")	/* cual: desde 1, el orden de trabajadores() */ \
	O(SACAR_TRABAJADORES, sacar_trabajadores, 0, 1, "edificio") \
	O(SACAR_JEFE, sacar_jefe, 0, 1, "edificio") \
	O(PREMIAR_EN_EDIFICIO, premiar_en_edificio, 0, 2, "edificio", "cual")	/* cual: 0 el jefe */ \
	O(MUDAR_TRABAJADOR, mudar_trabajador, 0, 3, "edificio", "cual", "pueblo")	/* al pueblo donde ya vive: deja el trabajo */ \
	O(TRAER_GENTE, traer_gente, 0, 3, "edificio", "pueblo", "raza") \
	O(ENLAZAR_EDIFICIOS, enlazar_edificios, 0, 3, "edificio", "otro", "valor") \
	O(ENLAZAR_EDIFICIO, enlazar_edificio, 0, 3, "edificio", "pueblo", "valor") \
	O(ENLAZAR_PUEBLO, enlazar_pueblo, 0, 3, "pueblo", "edificio", "valor") \
	/* cada edificio lo suyo */ \
	O(PATRULLAR, patrullar, 0, 1, "fuerte") \
	O(DEFENDER, defender, 0, 2, "fuerte", "valor")	/* si salen a defender los pueblos cercanos */ \
	O(CONTRATAR, contratar, 0, 2, "posada", "cual")	/* cual: desde 1, el orden de contratables() */ \
	O(TIRAR_MERCADERIA, tirar_mercaderia, 0, 2, "mercado", "cual")	/* cual: 1 a 3 */ \
	O(CAMBIAR_REPOSICION, cambiar_reposicion, 0, 1, "mercado")	/* pasa a la que sigue: todo, productos, materias, nada */ \
	O(CONTRATAR_CARAVANA, contratar_caravana, 0, 1, "mercado") \
	O(INVESTIGAR, investigar, 0, 2, "torre", "tecnologia") \
	O(INVESTIGAR_EN_TODAS, investigar_en_todas, 0, 1, "tecnologia") \
	O(FABRICAR, fabricar, 0, 3, "edificio", "tipo", "cantidad")	/* armas o barcos: tipo es UNIT_* */ \
	O(QUITAR_DE_LA_COLA, quitar_de_la_cola, 0, 3, "edificio", "tipo", "cantidad") \
	O(CANCELAR_FABRICACION, cancelar_fabricacion, 0, 1, "edificio")	/* lo que está en marcha */ \
	O(ZARPAR, zarpar, 0, 2, "puerto", "barco") \
	O(PRODUCIR, producir, 0, 2, "fabrica", "producto")	/* 1 a 3 */ \
	O(PRODUCIR_SOLA, producir_sola, 0, 2, "fabrica", "valor")	/* si pasa sola a la materia prima que le llega. Elegir un producto lo apaga */ \
	O(INVOCAR_DIOS, invocar_dios, 0, 1, "sede") \
	/* pueblos */ \
	O(RECLUTAR, reclutar, 0, 2, "pueblo", "raza") \
	O(ENTRENAR, entrenar, 0, 4, "pueblo", "oficio", "raza", "cantidad")	/* oficio: SKILL_*, 1 a 6 */ \
	O(QUITAR_ENTRENAMIENTO, quitar_entrenamiento, 0, 3, "pueblo", "oficio", "cantidad") \
	O(CANCELAR_ENTRENAMIENTO, cancelar_entrenamiento, 0, 1, "pueblo")	/* el que está en marcha */ \
	O(MIGRAR, migrar, 0, 4, "pueblo", "destino", "raza", "cantidad") \
	O(COBRAR_IMPUESTO, cobrar_impuesto, 0, 1, "pueblo") \
	O(SUBVENCIONAR, subvencionar, 0, 1, "pueblo")	/* propio, o ajeno con un fuerte cerca */ \
	O(IMPUESTO_AUTOMATICO, impuesto_automatico, 0, 2, "pueblo", "lealtad")	/* 30 a 100 de a 10, 0 = nunca. pueblo 0 = todos */ \
	O(SUBVENCION_AUTOMATICA, subvencion_automatica, 0, 2, "pueblo", "lealtad") \
	/* espías adentro de un pueblo o un edificio */ \
	O(CAMBIAR_MISION, cambiar_mision, 0, 1, "espia")	/* pasa a la que sigue */ \
	O(SACAR_ESPIA, sacar_espia, 0, 1, "espia") \
	O(PREMIAR_ESPIA, premiar_espia, 0, 1, "espia") \
	O(ASESINAR, asesinar, 0, 1, "espia")			/* al jefe del edificio donde está */ \
	O(TOMAR_CON_ESPIA, tomar_con_espia, 0, 1, "espia") \
	O(DELATAR, delatar, 0, 1, "espia")				/* lo descubrieron por mirar un informe secreto: ver mirar_secretos(), que la da sola */ \
	O(TOMAR_EDIFICIO, tomar_edificio, 0, 1, "edificio")	/* si ahí ya son todos del jugador */ \
	O(SOBORNAR, sobornar, 0, 4, "edificio", "espia", "cual", "monto")	/* cual: 0 el jefe. monto: 500, 1000, 1500, 2000, 3000 o 4000 */ \
	/* reinos */ \
	O(PROPONER, proponer, 0, 4, "reino", "tema", "dato1", "dato2")	/* tema: TALK_*, 1 a 20. Los datos, los que da dialogo() */ \
	O(CONTESTAR, contestar, 0, 2, "mensaje", "acepta") \
	O(ATACABLE, atacable, 0, 2, "reino", "valor")	/* si las unidades pueden atacarlo */ \
	O(RENDIRSE, rendirse, 0, 1, "reino")			/* entregarle todo a ese reino. Termina la partida */ \
	O(RETIRARSE, retirarse, 0, 0)

#define SIM_ORDEN(NOMBRE, metodo, lista, cantidad, ...) SIM_ORDEN_##NOMBRE,
enum { SIM_ORDEN_NINGUNA, SIM_ORDENES(SIM_ORDEN) SIM_CANTIDAD_ORDENES };
#undef SIM_ORDEN

typedef struct {
	int32_t tipo;				/* SIM_ORDEN_* */
	int32_t dato[5];			/* los que lleva, en el orden de la tabla */
	const int32_t *unidades;	/* sus recno, si lleva lista */
	int32_t cantidad;
} SimOrden;

/* Por qué no se puede. 0 es que sí. */
#define SIM_MOTIVOS(M) \
	M(SE_PUEDE, se_puede) \
	M(SIN_JUGADOR, sin_jugador)			/* no hay partida, es una demo, o su reino ya cayó */ \
	M(MAL_PEDIDA, mal_pedida)			/* un número fuera de lo que admite esa orden */ \
	M(NO_ESTA, no_esta)					/* lo que se nombra no existe más, o no se ve */ \
	M(AJENO, ajeno)						/* no es del jugador, o ninguna de las unidades lo es */ \
	M(NO_SABE, no_sabe)					/* esa unidad no hace eso */ \
	M(NO_CORRESPONDE, no_corresponde)	/* no con eso, o no ahora: ya está hecho, no hay nada que sacar... */ \
	M(EN_OBRA, en_obra) \
	M(OCUPADO, ocupado)					/* el lugar: hay algo, no es el suelo que hace falta, no entra en el mapa o no está explorado */ \
	M(NO_LLEGA, no_llega)				/* está en otra tierra */ \
	M(FALTA_DINERO, falta_dinero) \
	M(FALTA_TECNOLOGIA, falta_tecnologia) \
	M(FALTA_GENTE, falta_gente) \
	M(FALTA_LEALTAD, falta_lealtad) \
	M(FALTA_FUERTE, falta_fuerte)		/* un fuerte propio enlazado con ese pueblo */ \
	M(FALTA_CONSTRUCTOR, falta_constructor) \
	M(LLENO, lleno)						/* el edificio, el pueblo o la cola */ \
	M(SIN_ENLACE, sin_enlace)			/* están lejos, o esos dos no se enlazan */ \
	M(EN_PAZ, en_paz)					/* ese reino está marcado para no atacarlo: ver ATACABLE */ \
	M(ENEMIGOS_CERCA, enemigos_cerca)	/* un espía no se cambia el disfraz a la vista de otros */ \
	M(SIN_CONTACTO, sin_contacto)		/* todavía no se conocen */ \
	M(MUCHOS_MENSAJES, muchos_mensajes)	/* ese reino tiene tres sin contestar */ \
	M(REPITIENDO, repitiendo)			/* se está repitiendo una grabación */ \
	M(FALTA_JEFE, falta_jefe)			/* nadie manda en ese edificio */ \
	M(FALTAN_ORACIONES, faltan_oraciones)	/* en la sede del poder */ \
	M(YA_HAY_UNO, ya_hay_uno)			/* esa sede ya tiene su dios en el mundo */ \
	M(FALTA_COMIDA, falta_comida) \
	M(ES_PROPIO, es_propio)				/* el blanco es del jugador, y no se lo ataca */ \
	M(NO_SE_SOBORNA, no_se_soborna)		/* es un rey, un arma, o alguien que ya espía para el jugador */ \
	M(VIVEN_AHI, viven_ahi)				/* los de ese edificio viven adentro, y no en un pueblo */ \
	M(NADIE_TRABAJA, nadie_trabaja)		/* en esa clase de edificio no trabaja nadie */

#define SIM_MOTIVO(NOMBRE, texto) SIM_MOTIVO_##NOMBRE,
enum { SIM_MOTIVOS(SIM_MOTIVO) SIM_CANTIDAD_MOTIVOS };
#undef SIM_MOTIVO

/* ------------------------------------------------------------------ consultas para armar un panel
 *
 * Todas son del momento en que se piden, no de la foto. Sólo leen. Muestran lo mismo que el panel del 2D: de lo ajeno, nada
 * que el jugador no pueda saber. "clase" es 'u', 'e', 'p' o 'r', como en nombre().
 */

/* Qué puede hacer lo elegido: una fila por botón. Con falta = 0, la orden ya está completa; si no, es el primero de sus
 * números que hay que pedir (el lugar, el blanco...), y los que siguen también. Las que llevan lista de unidades la llevan
 * aparte. No están las que se dan con un clic en el mapa: para eso está MANDAR. Los enlaces, en enlaces(). */
#define SIM_CAMPOS_ACCION(X) \
	X(orden) \
	X(dato1) X(dato2) X(dato3) X(dato4) X(dato5) \
	X(falta) \
	X(motivo)			/* por qué el botón está apagado, o 0 */ \
	X(costo)			/* negativo si es una entrada */ \
	X(valor)			/* cómo está ahora: si es de prender y apagar, 0 o 1; si es de una cola, cuántos hay; si es un poder divino,
						   el alcance; si no, su número. El área de un alcance n: las filas a menos de n del blanco, y en la fila d, las
						   columnas a menos de n - d/2 (UnitGod::cast_power) */

/* Los de un edificio, en su orden: "cual" es el que piden las órdenes. El jefe es el 0. */
#define SIM_CAMPOS_TRABAJADOR(X) \
	X(cual) X(tipo) X(nombre) X(raza) X(rango) \
	X(oficio) X(nivel) X(combate) X(vida) X(vida_max) \
	X(lealtad)			/* -1 si el 2D pone "N/D": un arma, o alguien de un pueblo de otro reino */ \
	X(lealtad_meta)		/* hacia dónde va */ \
	X(pueblo)			/* donde vive, o 0 */ \
	X(espia)			/* recno, si es del jugador */ \
	X(propio)			/* obedece al dueño del edificio */

#define SIM_CAMPOS_RAZA(X)		/* la gente de un pueblo */ \
	X(raza) X(poblacion) X(sin_trabajo) \
	X(lealtad) X(lealtad_meta)	/* si es independiente, la resistencia contra el jugador, que sólo baja */

#define SIM_CAMPOS_ENCOLA(X)		/* lo que entrena un pueblo o fabrica un edificio, primero lo que está en marcha */ \
	X(tipo)				/* SKILL_* en un pueblo, UNIT_* en un edificio */ \
	X(raza) X(en_marcha)

#define SIM_CAMPOS_CONTRATABLE(X)	/* los que esperan en una posada */ \
	X(cual) X(tipo) X(raza) X(oficio) X(nivel) X(combate) X(costo)

#define SIM_CAMPOS_PARADA(X)		/* de una caravana o un barco */ \
	X(cual) \
	X(edificio)			/* 0 si el que era ya no está: la regla saca la parada en alguno de los próximos pasos */ \
	X(bienes)			/* bit 0 lo que haya, bits 1 a 6 cada bien, bit 7 nada: los números de CARGAR_EN_PARADA */ \
	X(hay)				/* los mismos bits 1 a 6: qué se puede cargar ahí ahora. Si no hay nada, el juego vuelve solo a "nada"; y el 2D ofrece
						   "lo que haya" y "nada" sólo si hay más de uno */ \
	X(proxima)

#define SIM_CAMPOS_TRAMO(X)			/* por dónde va a ir una unidad: lo que el 2D dibuja en el minimapa cuando está elegida. Sin nada si no es del jugador o eligió no verlo */ \
	X(x1) X(y1) X(x2) X(y2)	/* casilleros */ \
	X(de_paso)			/* 1 si es de los puntos que marcó con Alt, y no del camino que ya está haciendo */ \
	X(orden)			/* unit_group_id: el mismo en todas las que recibieron la orden juntas */ \
	X(ataca)			/* 1 si va a atacar, porque se lo mandaron o por su cuenta: is_action_attack() */

#define SIM_CAMPOS_ABORDO(X)		/* la gente de un barco, o los barcos de un puerto */ \
	X(cual) X(recno) X(tipo) X(raza) X(rango) X(oficio) X(nivel) X(combate) X(vida) X(vida_max) X(lealtad)

#define SIM_CAMPOS_AGENTE(X)		/* los espías del jugador */ \
	X(recno) \
	X(clase) X(donde)	/* 'u' suelto, 'p' o 'e', y su recno */ \
	X(raza) X(nombre) X(habilidad) X(lealtad) \
	X(disfraz)			/* reino */ \
	X(mision)			/* 0 nada, 1 sembrar discordia, 2 sabotear */

/* Con qué pueblos y edificios se conecta. Con clase 'f', con qué quedaría conectado un edificio que todavía no está: "recno" es
   su tipo (0, un pueblo) * SIM_MAPA * SIM_MAPA + y * SIM_MAPA + x, con x e y la esquina de arriba a la izquierda */
#define SIM_CAMPOS_ENLACE(X) \
	X(clase) X(recno) \
	X(prendido)			/* de este lado */ \
	X(prendido_alla) \
	X(se_cambia)		/* 1 si el jugador puede tocarlo */

#define SIM_CAMPOS_MENSAJE(X)		/* propuestas de otros reinos que esperan respuesta. El texto: nombre('m', recno) */ \
	X(recno) X(reino) X(tema) X(dato1) X(dato2) \
	X(dias)				/* los que quedan para contestar */ \
	X(se_acepta)		/* 0 si no alcanza lo que hay para cumplirlo: sólo se puede rechazar */

#define SIM_CAMPOS_NOTICIA(X)		/* las del jugador, de la más nueva a la más vieja. El texto: nombre('n', cual) */ \
	X(cual)				/* su lugar en la lista, que se corre: vale hasta el próximo paso() */ \
	X(tipo)				/* NEWS_* */ \
	X(anio) X(mes) X(dia) X(dias)	/* dias: hace cuánto. El 2D las saca de la pantalla a los 60 */ \
	X(color1) X(color2)	/* esquemas de color de los reinos, -1 si no hay */ \
	X(x) X(y)			/* casillero, -1 si no es de un lugar */ \
	X(mensaje)			/* si es de diplomacia: su recno en mensajes() mientras espere respuesta, o 0 */ \
	X(importante)

/* Los renglones de números del panel del 2D para esa unidad, ese edificio o ese pueblo, en su orden y sólo si el jugador los puede
 * ver. Qué dice cada uno: rotulo(cual, de). Lo que tiene su propia lista (trabajadores, razas, cola...) no se repite. */
#define SIM_CAMPOS_DATO(X) \
	X(cual)				/* SIM_ROTULO_* */ \
	X(forma)			/* SIM_FORMA_* */ \
	X(de)				/* de qué oficio, bien, tecnología o tipo de unidad, si hace falta decirlo */ \
	X(valor) X(otro)

/* Cómo se escribe */
enum {
	SIM_FORMA_TEXTO,	/* sólo el rótulo */
	SIM_FORMA_NUMERO,
	SIM_FORMA_PLATA,
	SIM_FORMA_META,		/* valor, y hacia dónde va: otro */
	SIM_FORMA_LUGAR,	/* valor de los otro que entran */
	SIM_FORMA_AVANCE,	/* una barra: valor de 1000 */
	SIM_FORMA_NOMBRE	/* el rótulo, y rotulo(cual, 1+valor) */
};

#define SIM_ROTULOS(R) \
	R(LEALTAD) R(COMBATE) \
	R(OFICIO)			/* de: SKILL_* */ \
	R(ESPIONAJE) R(CONTRIBUCION) \
	R(PRODUCE)			/* una fábrica; de: el producto, 1 a 3 */ \
	R(EXTRAE)			/* una mina; de: el mineral, 1 a 3, o 0 si ahí no hay nada */ \
	R(PRODUCCION)		/* en 30 días */ \
	R(MATERIA) R(TERMINADO) R(EXTRAIDO) R(RESERVA) \
	R(BIEN)				/* encabeza los tres que siguen; de: 1 a 3 materias, 4 a 6 productos. valor: su lugar en el mercado, 1 a 3 */ \
	R(DEPOSITO) R(VENTAS) R(DEMANDA) \
	R(INGRESO) R(REPONE) \
	R(SIN_COMERCIO)		/* un mercado de otro reino, sin tratado */ \
	R(INVESTIGA)		/* de: la tecnología */ \
	R(FABRICA)			/* de: UNIT_* */ \
	R(ENTRENA)			/* de: SKILL_* */ \
	R(ORACION)			/* de: UNIT_* del dios */ \
	R(CARGA)			/* de una caravana o un barco; de: el bien, como en BIEN */ \
	R(EN_OBRA) R(REBELDES)

#define SIM_ROTULO(NOMBRE) SIM_ROTULO_##NOMBRE,
enum { SIM_ROTULOS(SIM_ROTULO) SIM_CANTIDAD_ROTULOS };
#undef SIM_ROTULO

#define SIM_CAMPOS_PLANTA(X)		/* cuánto ocupa cada tipo de edificio, en casilleros. tipo 0: un pueblo */ \
	X(tipo) X(ancho) X(alto)

#define SIM_CAMPOS_HEREDERO(X)		/* sólo si el reino del jugador se quedó sin rey: quién puede ser, primero el que mejor manda */ \
	X(recno) \
	X(clase) X(donde)	/* él mismo, 'u' si está a la vista; si no, el edificio 'e' o el barco 'u' en el que está; si el barco está en un puerto, el puerto */ \
	X(rango) X(liderazgo) X(raza)

#define SIM_CAMPOS_SECRETO(X)		/* los reportes ajenos que puede robar un espía del jugador que está en un lugar de otro reino */ \
	X(reporte)			/* SIM_REPORTE_* */ \
	X(habilidad)		/* la de espionaje que hace falta */ \
	X(alcanza)

#define SIM_CAMPOS_PELEA(X)			/* las cruces que titilan en el minimapa del 2D, donde se peleó hace poco */ \
	X(x) X(y)			/* casillero: el medio de una zona de 8x8 */ \
	X(fuerza)			/* 1 a 16, y baja sola */

#define SIM_CAMPOS_BUSCADO(X)		/* a dónde lleva una tecla de "ir a": ver buscar() */ \
	X(clase) X(recno)	/* lo que queda elegido: 'u', 'e', 'p' o 's'. Quien está adentro de un edificio o un barco, ese lugar. 0 si ahí no se ve nada */ \
	X(x) X(y)			/* casillero */ \
	X(quien)			/* recno de la unidad que se buscaba, aunque esté adentro de algo; 0 si no era una unidad */

/* D(lista en plural, Registro, CAMPOS, con clase: si no la lleva, alcanza con el recno; para "noticias" y "mensajes", 0) */
#define SIM_DETALLES(D) \
	D(trabajadores, Trabajador, TRABAJADOR, 0) \
	D(razas, Raza, RAZA, 0) \
	D(cola, EnCola, ENCOLA, 1) \
	D(contratables, Contratable, CONTRATABLE, 0) \
	D(paradas, Parada, PARADA, 0) \
	D(tramos, Tramo, TRAMO, 0) \
	D(a_bordo, ABordo, ABORDO, 1) \
	D(espias, Agente, AGENTE, 1)		/* clase 0: todos */ \
	D(enlaces, Enlace, ENLACE, 1) \
	D(datos, Dato, DATO, 1) \
	D(plantas, Planta, PLANTA, 0) \
	D(mensajes, Mensaje, MENSAJE, 0) \
	D(noticias, Noticia, NOTICIA, 0) \
	D(herederos, Heredero, HEREDERO, 0) \
	D(peleas, Pelea, PELEA, 0) \
	D(secretos, Secreto, SECRETO, 0)	/* recno: el espía */

/* ------------------------------------------------------------------ eventos
 *
 * Lo que pasó en los pasos y las órdenes desde la última vez que se pidieron: para sonidos, avisos y para saber qué panel
 * refrescar. No dicen nada que el jugador no pueda ver. Los que tiran las reglas están en juego/include/SimEvent.h.
 */
enum {
	SIM_EV_OBJETO = 1,	/* a clase/recno le pasó "cambio" */
	SIM_EV_SONIDO,		/* que se oye cerca de x, y */
	SIM_EV_SONIDO_LEJOS,	/* se oye siempre, más fuerte cerca */
	SIM_EV_AMBIENTE,	/* también, y "sonido" es el nombre del efecto */
	SIM_EV_AVISO,		/* un gong: no es de ningún lugar */
	SIM_EV_SALEN,		/* van a salir unidades por orden del jugador: el 2D las deja elegidas, y suelta lo que estaba */
	SIM_EV_SALE,		/* una de ellas. dato1: 1 si las manda */
	SIM_EV_TERRITORIO,	/* cambió de quién es la tierra */
	SIM_EV_NOTICIA,		/* llegó una. recno: su "cual" en noticias(), si se pide antes del próximo paso() */
	SIM_EV_NO_SE_PUDO	/* una orden que ya estaba en la cola. recno: ORDEN_*. dato1: por qué */
};

/* "cambio" de un objeto */
enum { SIM_ACTUALIZADO, SIM_CAMBIADO, SIM_RENOVADO, SIM_BORRADO, SIM_ESCONDIDO, SIM_LLEGO, SIM_TRABAJADORES, SIM_SE_FUE_UNO,
	SIM_SE_FUERON_DE_LA_POSADA,
	SIM_SOBORNADO,		/* un espía de cualquier reino lo intentó ahí. dato1: 1 salió bien; 2 no, y lo mataron */
	SIM_ASESINADO,		/* un espía del jugador intentó matar al jefe. dato1: 0 no pudo, y lo mataron; 1 pudo y escapó; 2 pudo, y lo mataron */
	SIM_LICENCIADO,		/* un jugador licenció a esa unidad; enseguida viene SIM_BORRADO */
	SIM_ASUSTADO };		/* el poder del genio le sacó lealtad. dato1: recno del genio */

#define SIM_CAMPOS_EVENTO(X) \
	X(tipo) X(clase) X(recno) X(cambio) X(dato1) X(dato2) \
	X(x) X(y)			/* casillero, o -1 */ \
	X(sonido)			/* nombre('s', sonido): "ATTACK1", "DIE", "SEL"... 0 si no es un sonido */ \
	X(cuadro)			/* de la animación: el juego lo hace sonar sólo en el que dice su tabla */

/* Un sonido ya resuelto, para tocarlo: ver sonidos() */
enum { SIM_SUENA = 1, SIM_SUENA_SIN_PARAR };	/* el segundo se repite, y viene en cada llamada con el volumen que tiene ahora */
enum { SIM_VOZ_ELEGIDA, SIM_VOZ_ORDEN, SIM_VOZ_CONTRATADA };

#define SIM_CAMPOS_SONIDO(X) \
	X(tipo) \
	X(cual)				/* nombre('s', cual), para onda(): "NO_V1", "RAIN" */ \
	X(volumen)			/* centésimas de decibel: 0 entero, -10000 callado */ \
	X(paneo)			/* -10000 todo a la izquierda, 10000 todo a la derecha */ \
	X(vuelve)			/* de los que se repiten, desde qué muestra */

#define SIM_CAMPO(nombre) int32_t nombre;
typedef struct { SIM_CAMPOS_ACCION(SIM_CAMPO) } SimAccion;
typedef struct { SIM_CAMPOS_EVENTO(SIM_CAMPO) } SimEvento;
typedef struct { SIM_CAMPOS_SONIDO(SIM_CAMPO) } SimSonido;
typedef struct { SIM_CAMPOS_BUSCADO(SIM_CAMPO) } SimBuscado;
#define SIM_DETALLE(plural, Tipo, X, con_clase) typedef struct { SIM_CAMPOS_##X(SIM_CAMPO) } Sim##Tipo;
SIM_DETALLES(SIM_DETALLE)
#undef SIM_DETALLE
#undef SIM_CAMPO

#define SIM_DETALLE(plural, Tipo, X, con_clase) SIM_DETALLE_##X,
enum { SIM_DETALLES(SIM_DETALLE) SIM_CANTIDAD_DETALLES };
#undef SIM_DETALLE

/* ------------------------------------------------------------------ los reportes */

/* Los ocho del 2D, F1 a F8; las cartas con un reino (en el 2D, "Registro diplomático"); y cómo terminó la partida. Ver SimApi::reporte */
#define SIM_REPORTES(R) R(REINOS) R(PUEBLOS) R(ECONOMIA) R(COMERCIO) R(MILITAR) R(TECNOLOGIA) R(ESPIONAJE) R(CLASIFICACION) R(CARTAS) R(FINAL)
#define SIM_REPORTE(NOMBRE) SIM_REPORTE_##NOMBRE,
enum { SIM_REPORTE_NINGUNO, SIM_REPORTES(SIM_REPORTE) SIM_CANTIDAD_REPORTES };
#undef SIM_REPORTE
enum { SIM_OFICIO_GENERAL = 100, SIM_OFICIO_REY };		/* además de los SKILL_* */

/* ------------------------------------------------------------------ la tabla */

typedef struct {
	int32_t version;		/* SIM_VERSION */
	/* SIM_SIGUE o SIM_ERROR. Se puede volver a llamar después de terminar(), pero con la misma carpeta de datos */
	int32_t (*iniciar)(const SimOpciones *opciones);
	int32_t (*paso)(void);					/* SIM_SIGUE, SIM_TERMINADA o SIM_ERROR */
	void (*terminar)(void);
	int32_t (*estado)(SimEstado *estado);	/* sin sacar la foto entera */
	const SimFoto *(*foto)(void);			/* vale hasta la foto siguiente. NULL si no hay partida o hubo un error */
	/* En UTF-8 y en el idioma elegido. clase: 'u' unidad, 'p' pueblo, 'e' edificio, 'r' reino; de una unidad, además, 'U' sin
	   el título, que para las del jugador anda también adentro de un edificio o un barco, y 'k' qué es (rey, general, constructor...); de un edificio, 'j' quién manda ahí. Tipos: 't' de unidad, 'f' de edificio, 'x' tecnología, 'z' raza,
	   'h' oficio, 'o' cómo se llama el que lo sabe (minero, soldado; 0, campesino); con el nivel que se fabricaría o investigaría ahora: 'a' arma o barco, 'i' tecnología. Textos: 'm' mensaje,
	   'n' noticia, 's' sonido, 'c' la fecha de hace tantos días, 'v' un motivo, 'l' dónde construir ese edificio (0: fundar), 'y'
	   cómo terminó la partida, 'q' qué está haciendo un espía propio, 'Q' cómo se llama. 'b' el botón de una orden: su nombre y, en otro renglón, su ayuda; si se prende y apaga, sumarle
	   1000 cuando está prendido, y en PODER_DIVINO, 1000 por el dios y 100 por cuál. Vacío si no se puede ver.
	   Explicaciones, vacías si no hay nada que explicar: 'd' por qué está parado ese edificio propio; por qué baja una lealtad, 'w' la de esa unidad,
	   'W' la de quien trabaja en un edificio, con recno*100 + cual, como en trabajadores(), y 'P' la de una raza de un pueblo, con recno*100 + raza; 'E' qué
	   falta para que ese pueblo de otro reino, que ya está disgustado, se entregue al jugador; 'F' para
	   qué sirve un tipo de edificio, con tipo + raza*100 */
	const char *(*nombre)(int32_t clase, int32_t recno);
	const char *(*error)(void);				/* el último, o "" */

	/* Las tres devuelven un SIM_MOTIVOS: 0 es que sí. SIM_ERROR si el juego falló */
	int32_t (*puedo)(const SimOrden *orden);
	int32_t (*ordenar)(const SimOrden *orden);		/* entra en el próximo paso() */
	/* La orden en la que se convertiría un MANDAR (la primera, si son varias), o 0 si no hace nada. Para el cursor */
	int32_t (*que_haria)(const SimOrden *mandar);
	/* Las órdenes que ya entraron, en texto: ver SimOpciones::ordenes */
	const char *(*grabacion)(void);

	/* Lo que devuelven vale hasta la próxima llamada a la misma función. NULL o cantidad 0 si no hay nada */
	const SimAccion *(*acciones)(int32_t clase, const int32_t *recnos, int32_t cuantos, int32_t *cantidad);	/* varios, sólo unidades */
	const void *(*detalle)(int32_t cual, int32_t clase, int32_t recno, int32_t *cantidad);		/* SIM_DETALLE_*: filas de su registro */
	const SimEvento *(*eventos)(int32_t *cantidad);
	/* El recuadro del 2D: las unidades del jugador en esos casilleros, primero la que manda. Si hay alguna de su color, sólo
	   esas; si no, sus espías disfrazados */
	const int32_t *(*unidades_en)(int32_t x1, int32_t y1, int32_t x2, int32_t y2, int32_t *cantidad);
	/* Dónde entra ese tipo de edificio (0: un pueblo) si lo hace esa unidad: SIM_MAPA x SIM_MAPA, por la esquina de arriba a la
	   izquierda. 1 sí; en un puerto, para dónde mira: 1 norte, 2 sur, 4 oeste, 8 este. Lo no explorado vale 0 */
	const uint8_t *(*donde_construir)(int32_t unidad, int32_t tipo);
	/* Qué se le puede decir a un reino. Primer renglón, la pregunta; después "dato<TAB>texto". Con tema 0, los temas de PROPONER;
	   con tema y dato1, lo que falte. Vacío si la propuesta ya está completa o no se puede */
	const char *(*dialogo)(int32_t reino, int32_t tema, int32_t dato1);
	int32_t (*idioma)(const char *codigo);		/* 0 si no está: queda en inglés */
	/* Después de ganar o perder, no de retirarse: la partida sigue con el próximo paso(). El que perdió queda mirando, con
	   todo el mapa a la vista y sin poder mandar. Queda en la grabación. SIM_ERROR si no corresponde */
	int32_t (*seguir)(void);

	/* Lo mismo que iniciar(), sin partida: para tener textos en el menú. Usa datos, config, idiomas e idioma */
	int32_t (*preparar)(const SimOpciones *opciones);
	/* Un texto de la interfaz, por su nombre en sim/textos.cpp; el que cambia con el número, "meta_plazo:20"; "version:0.1", la palabra y ese número; "basado_en", el juego original y su versión; "cartel:1BAS_MIL", dónde va el título en el cartel de un escenario o una lección; "orden:BUILD", el SIM_ORDEN_* del botón que en el 2D tiene ese código, con su variante como en nombre('b'), o 0; y "creditos:1" a 4 y 6, las páginas de los créditos. NULL si no hay ninguno que se llame así */
	const char *(*texto)(const char *cual);
	const char *(*rotulo)(int32_t cual, int32_t de);	/* SIM_ROTULO_*: ver SIM_CAMPOS_DATO */
	/* Un dibujo del 2D en RGBA, ancho x alto. clase: 't' el retrato de un tipo de unidad (rango: 0 soldado, 1 general, 2 rey),
	   'x' tecnología, 'g' un bien (1 a 6), 'z' raza, 'o' oficio o SIM_OFICIO_*, 'a' una parada: 1 levanta lo que haya, 0 nada.
	   'L' la lámina de pantalla entera, de 800 x 600, que el 2D muestra antes de las estadísticas: la del pueblo del jugador si ganó, y si no, la de la
	   derrota. Al retirarse no hay, ni antes de terminar, ni después de seguir().
	   'E' la foto de una lámina de la Enciclopedia, clase*100 + cual, y 'S' la de un escenario, por su lugar en la lista, desde 1: también sin
	   partida. Ver enciclopedia() y escenarios(). Lo mismo 'T', la de una lección, y 'B', el botón del 2D del que habla una página: lección*100 + página,
	   con lo que lo rodea transparente. 'f' un tipo de edificio, el de la lista de construir; rango: la raza de quien lo construye, si es una sede.
	   NULL si no hay */
	const uint8_t *(*dibujo)(int32_t clase, int32_t cual, int32_t rango, int32_t *ancho, int32_t *alto);
	/* De varias unidades del jugador, la que mostraría el panel del 2D: decide por todas y va primera en acciones(). 0 si no hay */
	int32_t (*la_que_manda)(const int32_t *recnos, int32_t cuantos);

	/* Lo que haría sonar el 2D por lo que pasó desde la última vez, mirando el casillero x, y con la cámara girada tantos grados.
	   libres: cuántos más puede tocar quien llama; si no alcanzan, elige como el 2D. No usa ni cambia eventos() */
	const SimSonido *(*sonidos)(int32_t x, int32_t y, int32_t giro, int32_t libres, int32_t *cantidad);
	/* Lo que contestan al elegirlas o mandarlas: SIM_VOZ_*, clase 'u', 'e' o 'p' y su recno; en CONTRATADA, la posada y a
	   cuál, antes de dar la orden. Sale en el próximo sonidos(). Sólo hablan las del jugador, y una cada 0,6 segundos */
	void (*hablar)(int32_t que, int32_t clase, int32_t recno, int32_t cual);
	/* Un .WAV de los datos del juego, entero. NULL si no está. También sin partida */
	const uint8_t *(*onda)(const char *nombre, int32_t *largo);

	/* Hace entrar ya las órdenes que esperan el próximo paso(), sin darlo: para que en pausa se vea lo que se manda. En la grabación
	   queda igual que si hubieran esperado. SIM_SIGUE, SIM_TERMINADA (se rindió) o SIM_ERROR */
	int32_t (*aplicar)(void);

	/* Guarda la partida en esa ruta, con lo ordenado hasta ahora, para que el 2D la abra mirando a ese casillero. Con pisar en 0,
	   si ya hay un archivo ahí no lo toca. SIM_SIGUE o SIM_ERROR; si falla, el que hubiera queda como estaba */
	int32_t (*guardar)(const char *ruta, int32_t x, int32_t y, int32_t pisar);
	/* Para pasar la partida al 2D y seguirla exactamente igual (HandOver.h): guarda encima de la que haya, y al lado de X.SAV deja X.TRASPASO, con lo
	   que cambiaría al cargarla. Al cargar una partida, si ese archivo está y es suyo, se usa. */
	int32_t (*traspasar)(const char *ruta, int32_t x, int32_t y);
	/* Lo que hace el 2D cuando toca_guardar: en esa carpeta, AUTO3D.SAV pasa a llamarse AUTO3D2.SAV y la de ahora queda en AUTO3D.SAV.
	   Los del 2D, AUTO.SAV y AUTO2.SAV, no se tocan: el 2D abre los cuatro.
	   SIM_SIGUE o SIM_ERROR; si falla, las dos quedan como estaban */
	int32_t (*guardar_sola)(const char *carpeta, int32_t x, int32_t y);
	const char *(*nombre_para_guardar)(const char *carpeta);		/* como los pone el 2D: ELEN_001.SAV, el primero sin usar */
	/* Lo que la lista del 2D dice de un archivo guardado: "Rey Elena<TAB>22 oct 1006<TAB>color", y el color es de 1 a 7. Vacío si no
	   es una partida. No hace falta tener una en marcha, alcanza con preparar() */
	const char *(*que_partida)(const char *ruta);
	/* Un reporte del 2D (SIM_REPORTE_*), con sus mismos textos y números, ya escritos en el idioma elegido. Un renglón por cosa, con las
	   celdas separadas por TAB. Cómo empieza cada uno:
	     #  otra tabla; sus títulos, cada uno con "<" o ">" adelante: de qué lado se apoya la columna
	     +  una fila; primero qué es ("p12", "u5", "e7", "r3", o "-"), para ir a verlo
	     =  los totales, en las mismas columnas
	     :  texto suelto
	   Adentro de una celda, entre dos \x01, un dibujo: una letra y un número. Las de dibujo(), con 't' en unidad*10 + rango, y además
	   'c' el color de un reino (0, ninguno), 'k' un color por su esquema, 1 a 7, y 'b' una barra de avance, en milésimos.
	   COMERCIO: modo es qué viaja (0 caravanas, 10 barcos) más qué lugares (0 mercados, 1 fábricas, 2 minas, 3 todos); elegido, la
	   unidad que viaja, para ver sólo lo que le queda a mano, o un puerto, en negativo. REINOS, CLASIFICACION y CARTAS: elegido es
	   de qué reino es el detalle. FINAL: modo 0, las estadísticas del reinado; 1, la clasificación, el puntaje y su cuenta. El cartel es
	   nombre('y', 0). Es lo de cuando terminó, aunque el reino ya no exista, y sólo hasta seguir().
	   Vacío si no hay reino propio, salvo CLASIFICACION y FINAL */
	const char *(*reporte)(int32_t cual, int32_t modo, int32_t elegido);
	/* Abre un informe de detalle SECRETO: hasta que se cierre, reporte() da ése de los de ese reino. Con cual en 0 lo cierra, y ahí
	   el juego sortea si lo delató (Info::end_viewing_spy); si salió, da la orden DELATAR, que es lo que queda en la grabación. También
	   se cierra solo si el espía muere o se va de ahí. Falso si no puede */
	int32_t (*mirar_secretos)(int32_t espia, int32_t cual);
	int32_t (*mirando)(void);				/* el espía del informe abierto, o 0 */
	/* El edificio en el que está esa caravana o ese barco del jugador, de paso por una de sus paradas; si no, 0. Mientras tanto no figura en
	   la foto ni recibe órdenes, pero el 2D lo deja elegido (deinit_sprite(1)): paradas() y datos() contestan igual */
	int32_t (*de_paso)(int32_t recno);
	int32_t (*vista)(int32_t *x, int32_t *y);		/* a qué casillero miraba quien guardó la partida, ésta o la que se cargó. SIM_ERROR si es una nueva y no se guardó */

	/* Los grupos del 2D, 1 a 9: esas unidades pasan a ser el grupo, y las que estaban dejan de serlo. Cada una está en uno solo. Lo pierde al entrar a
	   un edificio o cambiar de reino. No es una orden, como en el 2D: las reglas no lo miran y no va a la grabación. Se guarda con la partida,
	   y por eso SimOpciones::partes lo cuenta.
	   Devuelve cuántas quedaron; 0, y no cambia nada, si la primera no es del color del jugador */
	int32_t (*agrupar)(int32_t grupo, const int32_t *recnos, int32_t cuantos);
	/* Las teclas del 2D para ir a algo, con sus mismas vueltas: a cuál se va desde lo elegido (clase y recno, o 0 y 0). que:
	     'K' el rey, 'G' un general, 'Y' un espía suelto, 'H' un barco, 'F' un fuerte, 'J' un yacimiento sin mina, y si no queda ninguno, una mina
	     '+' '-' lo que sigue o lo que está antes de la misma clase, de cualquier reino; '>' '<' lo mismo, del reino de lo elegido
	   desde: si no es 0, se sigue después de esa unidad: dos generales en un barco son dos, y en el 2D no se pasa del primero. NULL si no hay */
	const SimBuscado *(*buscar)(int32_t que, int32_t clase, int32_t recno, int32_t desde);
	/* Cómo se mira el minimapa, para que se guarde con la partida: estado().minimapa y minimapa_en_el_suelo. Tampoco es una orden */
	void (*minimapa)(int32_t modo, int32_t en_el_suelo);
	/* El salón de la fama. Un renglón por puesto: "nombre<TAB>puntaje<TAB>población<TAB>año en que empezó<TAB>en que terminó<TAB>dificultad"; el
	   nombre va vacío si es el que trae el juego, "Jugador", para que cambie con el idioma. Con "", lo que el 2D anotaría de este final si le
	   alcanza el puntaje; sólo la primera vez que termina esa partida, así que es uno o ninguno. Con la ruta de un HALLFAME.DAT, los que tiene. Ése es
	   del 2D, y acá no se escribe nunca */
	const char *(*salon)(const char *archivo);

	/* Las opciones con otro nivel, 1 a 5: cambia las que fija la dificultad y deja las demás, como el botón del 2D. Con nivel 0 sólo corrige
	   las que estén fuera de lugar. Si la dificultad viene en 0, empieza por todas las que trae el juego. Se puede llamar sin preparar() */
	void (*ajustar)(SimAjustes *ajustes, int32_t nivel);
	/* El número que el 2D pone en "Dificultad", con el que se multiplica el puntaje al terminar */
	int32_t (*dificultad)(const SimAjustes *ajustes);

	/* La Enciclopedia del 2D. clase, de 1 a 8: naciones, armas, barcos, edificios, sedes, seres superiores, fryhtans y sus guaridas, que en el 2D son la
	   última página de los fryhtans. Con cual en 0, la lista: el primer renglón es el nombre de la clase, y sigue uno por tema, en el orden de los
	   botones del 2D. Con cual desde 1, esa lámina, un renglón por cosa; el primer carácter dice qué es:
	     #  el título
	     :  un párrafo
	     *  encabeza una parte de la ficha de combate, y  -  lo que va debajo de ella
	     @  el nombre de una de las fotos, en las guaridas: "x<TAB>y<TAB>ancho<TAB>alto<TAB>nombre", el lugar que tiene en la lámina, en puntos de ella
	   Vacío si no hay. Alcanza con preparar(), y tener una partida no cambia nada */
	const char *(*enciclopedia)(int32_t clase, int32_t cual);
	/* Los escenarios. Con "", la lista del 2D, en su orden: "cuál<TAB>nombre<TAB>dificultad<TAB>puntos extra<TAB>cómo le fue", uno por renglón. El primero es
	   el que va en SimOpciones::partida; el último, 0 sin jugar, 1 jugado, 2 ganado: se anota en SimOpciones::config, en PLAYSTAT.DAT. Con uno de ellos, de
	   qué se trata y, si el 2D dice otra cosa porque habla de su pantalla, "<TAB>lo del 2D". Alcanza con preparar() */
	const char *(*escenarios)(const char *cual);
	/* Las lecciones. Con "", la lista: "cuál<TAB>nombre", uno por renglón. Con una de ellas, de qué se trata. Alcanza con preparar() */
	const char *(*lecciones)(const char *cual);
	/* El texto de una, un renglón por página: "botón<TAB>nombre del botón<TAB>texto". Los dos primeros, vacíos si esa página no muestra ninguno: el código es
	   del 2D, y el nombre, el que lleva en el 3D. Donde el texto cambia de renglón, "\v". Si ahí el 2D dice o muestra otra cosa, porque habla de su
	   pantalla, siguen "<TAB>su botón<TAB>su texto" */
	const char *(*paginas)(const char *cual);
	/* La lección que se está jugando, desde 1, y en qué página va, también desde 1; o 0. La página se guarda con la partida, y el 2D la abre en la misma */
	int32_t (*leccion)(int32_t *pagina);
	void (*pasar_pagina)(int32_t pagina);
	/* Salir de la lección: la partida sigue, y desde ahí la computadora juega como en cualquiera. Queda en la grabación. SIM_SIGUE, o SIM_ERROR si no hay */
	int32_t (*dejar_leccion)(void);
	/* La tropa de esa unidad del jugador: las suyas a la vista que salieron con ella del mismo fuerte, o que se armaron juntas, con ella. Primero la que
	   manda. Una suelta es la única de la suya. Es lo que en el 2D elige el clic derecho en un soldado */
	const int32_t *(*tropa_de)(int32_t recno, int32_t *cantidad);
	/* Las guaridas de monstruos que hay, también las que el jugador no descubrió: de cada una su modelo y el casillero x, y. Es sólo para ir leyendo sus
	   dibujos: no mostrarlo ni decirlo. cantidad: cuántos números */
	const int32_t *(*guaridas)(int32_t *cantidad);
	/* 1 si el juego falló, o si una partida se cargó por la mitad: lo que quedó en la memoria no sirve, y esta biblioteca ya no hace nada. Para seguir
	   hay que abrir otra copia, desde otro archivo: ver Simulacion::renovar() */
	int32_t (*muerta)(void);

	/* ---- con otras personas, por la red: la misma que usa el 2D (enet), con sus mismos mensajes.
	   Ninguna se puede llamar con una partida en marcha, salvo red_atender, red_aviso, red_velocidad y red_salir. Textos en UTF-8 */
	int32_t (*red_buscar)(const SimOpciones *opciones);		/* empieza a buscar en la red local. Usa lo mismo que preparar(), y jugador */
	const char *(*red_partidas)(void);		/* un renglón por partida: "cuál<TAB>nombre<TAB>con contraseña<TAB>llena" */
	int32_t (*red_crear)(const SimOpciones *opciones, const char *nombre, const char *clave);
	int32_t (*red_unirse)(int32_t cual, const char *direccion, const char *clave);	/* una de red_partidas(), o una dirección. Después de red_buscar() */
	int32_t (*red_clave)(const char *clave);		/* otra contraseña, si la sala pidió */
	/* Hay que llamarla en cada cuadro de pantalla, también en pausa: recibe lo que llegó. SIM_SIGUE, o SIM_ERROR si el juego falló */
	int32_t (*red_atender)(void);
	/* Primer renglón: "#<TAB>etapa<TAB>soy quien la creó<TAB>puedo empezar<TAB>raza<TAB>color<TAB>motivo<TAB>mapa<TAB>velocidad más baja<TAB>más alta"; etapa: nada, buscando, conectando, sala, empieza o
	   cortada; motivo, por qué se cortó, o "clave" si la pide. Después, uno por jugador: "número<TAB>nombre<TAB>listo<TAB>soy yo" */
	const char *(*red_sala)(void);
	int32_t (*red_elegir)(const char *que, int32_t valor);		/* raza, color, listo; y quien la creó, además, mapa, abierta (se puede entrar con la partida empezada; sólo por Internet), velocidades (entre cuáles se puede cambiar jugando: 100*la más baja + la más alta) y empezar */
	void (*red_ajustes)(SimAjustes *ajustes);
	int32_t (*red_poner_ajustes)(const SimAjustes *ajustes);	/* sólo quien la creó */
	const char *(*red_charla)(void);		/* las últimas cuatro: "quién<TAB>qué" */
	int32_t (*red_decir)(const char *texto);
	void (*red_salir)(void);
	/* Ya jugando. Un renglón por cosa: "espera<TAB>texto", a quién se espera hace más de dos segundos; "distinta<TAB>", las partidas dejaron de ser iguales;
	   "velocidad<TAB>quién<TAB>cuál", otro la cambió (0, la puso en pausa), y se dice una sola vez. Si
	   alguien se va, sigue la computadora, y lo dice una noticia */
	const char *(*red_aviso)(void);
	int32_t (*red_hay)(void);		/* 0 si esta biblioteca se compiló sin la red (SIN_RED): el resto contesta que no se puede */
	int32_t (*red_velocidad)(int32_t velocidad);		/* para todos: 0, en pausa. Da error si no entra en las que eligió quien creó la partida. Al revés, la que ponga otro sale en estado(). Sin red, es la que lleva la partida que se guarda, y no cambia nada más */

	/* ---- lo mismo, por Internet: todo pasa por el servidor de servidor/sala, y la conexión la lleva quien llama. Primero se arregla con el servidor (crear,
	   entrar, mirar); con el número que le dio, red_internet(); y desde ahí la sala y la partida son como en la red local. Quien mira pasa solo a "empieza".
	   Las cuatro que siguen a red_internet se pueden llamar desde otro hilo, siempre el mismo, y no hacen andar nada del juego: sólo guardan y entregan */
	int32_t (*red_internet)(const SimOpciones *opciones, int32_t papel, int32_t cual_soy, const char *nombre);		/* papel: SIM_RED_... */
	const uint8_t *(*red_sale)(int32_t *largo);		/* lo que hay para mandar, tal cual, en un mensaje binario. Vale hasta la próxima */
	void (*red_entra)(const uint8_t *datos, int32_t largo);
	void (*red_enlace)(int32_t volvio);		/* 1: se había cortado y volvió. 0: no vuelve más, y los demás se dan por idos */
	int32_t (*red_tanda)(void);		/* mirando: cuál hay que pedirle al servidor, o -1 */
	int32_t (*red_faltan)(void);		/* mirando o entrando: cuántos pasos ya llegaron y no se dieron, más o menos. Ésta es del hilo del juego */
	/* De quien entra con la partida empezada: SIM_ENTRA_REPASA mientras ve todo lo que pasó, sin reino; SIM_ENTRA_AL_DIA cuando la alcanzó, y sigue así hasta red_surgir();
	   SIM_ENTRA_PIDIO mientras espera que surja el suyo; SIM_ENTRA_NO si no quedaba lugar, y SIM_ENTRA_NADIE si ya no juega nadie. SIM_ENTRA_NADA cuando ya tiene su reino (estado().jugador), y para todos los demás */
	int32_t (*red_entrada)(void);
	void (*red_surgir)(void);		/* ya tiene todo listo para jugar: en cuanto esté al día, pide su reino. Se puede llamar desde que empieza a repasar */
	int32_t (*red_lugares)(void);		/* cuántos más pueden entrar, para decírselo al servidor. -1 si no le toca a éste */
} SimApi;

enum { SIM_RED_INVITADO, SIM_RED_CREA, SIM_RED_MIRA, SIM_RED_ENTRA /* con la partida empezada */ };
enum { SIM_ENTRA_NADA, SIM_ENTRA_REPASA, SIM_ENTRA_AL_DIA, SIM_ENTRA_PIDIO, SIM_ENTRA_NO, SIM_ENTRA_NADIE };

const SimApi *sim_api(void);				/* el único símbolo que exporta la biblioteca */

#ifdef __cplusplus
}
#endif

#endif
