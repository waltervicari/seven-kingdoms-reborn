// Lo que comparten los archivos de lib7ksim entre sí. GPL-3.0-or-later.
#pragma once

#include "sim.h"

#include <string>
#include <vector>

// El juego hizo algo de lo que no puede volver. No vuelve a quien la llama: sale directo de la función de
// sim_api que se había llamado, que devuelve SIM_ERROR.
void sim_falla(const char *formato, ...) __attribute__((noreturn, format(printf, 1, 2)));

// Algo salió mal pero la partida sigue. Queda en error().
void sim_aviso(const char *formato, ...) __attribute__((format(printf, 1, 2)));

// aislar.cpp; en Windows, windows/sistema.cpp
bool es_absoluta(const char *ruta);
std::string ruta_entera(const char *ruta);		// sin "..", ni enlaces, ni la barra del final. Vacía si no está

extern std::string carpeta_datos;		// terminan en "/"
extern std::string carpeta_config;
extern std::string carpeta_idiomas;

// Las alturas del último mapa generado (sim.cpp), por vértice
enum { SIM_VERTICES = SIM_MAPA + 1 };
extern uint8_t altura_generada[SIM_VERTICES * SIM_VERTICES];

// foto.cpp
void foto_empezar(bool alturaExacta);		// la partida es otra: no queda nada de la anterior
const SimFoto *foto_sacar();
bool foto_a_la_vista(int clase, int recno);	// si el jugador lo puede ver ahora; clase como en SimApi::nombre
bool foto_estaba(int clase, int recno);		// si salió en la última foto
const SimEdificio *foto_edificio(int recno);	// como estaba en la última; NULL si no figuraba
void foto_baja(int recno, int motivo);		// ese edificio ya no existe: SIM_BAJA_*
const SimUnidad *foto_unidad(int recno);	// como estaba en la última; NULL si no figuraba
void foto_licenciada(int recno);				// esa unidad, tampoco: la licenció un jugador
void foto_asustada(int recno, int dios);	// a esa unidad la alcanzó el poder de ese genio
const uint8_t *paleta_del_juego();			// 256 colores de tres bytes, los del 2D
void leer_estado(SimEstado *estado);		// sim.cpp

// ajustes.cpp: las opciones de una partida nueva
class Config;
void ajustes_poner(const SimAjustes &ajustes, Config &config);
void ajustes_sacar(const Config &config, SimAjustes &ajustes);
short latitud_de(int terreno);		// la que va con ese juego de terreno, 1 a 3
const char *ajustes_revisar(const SimAjustes &ajustes);		// cuál está fuera de lugar, o NULL
void ajustes_con_nivel(SimAjustes *ajustes, int32_t nivel);		// SimApi::ajustar
int32_t ajustes_dificultad(const SimAjustes *ajustes);
std::string ajustes_en_texto(const SimAjustes &ajustes);
bool ajustes_leer(const char *nombre, const char *valor, SimAjustes &ajustes);

// ordenes.cpp
struct Orden
{
	int32_t tipo;				// SIM_ORDEN_*
	int32_t dato[5];
	std::vector<int32_t> unidades;
};

void ordenes_empezar(const std::string &partida);	// partida: el encabezado de la grabación
void ordenes_aplicar();						// justo antes de Sys::process()
bool ordenes_se_va();						// está por entrar la de retirarse
int32_t orden_revisar(const Orden &orden);	// un SIM_MOTIVOS, 0 si se puede. Sólo lee
int32_t orden_encolar(const Orden &orden);
int32_t orden_que_haria(const Orden &mandar);
const char *ordenes_grabacion();
bool ordenes_leer(const char *renglon);		// de una grabación: se repite a su tiempo
void ordenes_olvidar();						// lo que falte repetir
void ordenes_seguir();						// anota que la persona siguió después del final
bool orden_dejar_leccion();				// falso si no hay ninguna, o si se está repitiendo una grabación
bool ordenes_toca_seguir();				// la grabación que se repite dice que acá siguió

int32_t unidad_que_manda(const std::vector<int32_t> &unidades);	// la que mostraría el panel del 2D
class Unit;
int lugar_para(Unit *unidad, int tipo, int x, int y);	// un SIM_MOTIVOS. tipo: FIRM_*, o 0 para fundar un pueblo

// Armar un diálogo escribe en talk_res y en los nombres de los reinos, que se guardan con la partida. Esto los
// repone al salir.
struct SinTocar
{
	SinTocar();
	~SinTocar();
	char cabecera[2000];
	char nombres[7][200];
};
bool preparar_dialogo(int reino, int tema, int dato1, int dato2);		// adentro de un SinTocar
bool ofrecida(int dato);					// si está entre las opciones que dejó preparar_dialogo()
int puedo_hablar(int reino);				// un SIM_MOTIVOS

// consultas.cpp
const SimAccion *acciones_sacar(int clase, const int32_t *recnos, int cuantos, int32_t *cantidad);
const void *detalle_sacar(int cual, int clase, int recno, int32_t *cantidad);
const int32_t *unidades_en(int x1, int y1, int x2, int y2, int32_t *cantidad);
const int32_t *tropa_de(int recno, int32_t *cantidad);
const int32_t *las_guaridas(int32_t *cantidad);
const uint8_t *lugares_para(int unidad, int tipo);
int32_t la_que_manda(const int32_t *recnos, int cuantos);
std::string texto_limpio(const char *texto);	// en UTF-8 y sin las marcas de color del 2D
std::string texto_de_reino(const char *texto);	// y sin los espacios que quedan donde iba el color: para lo que dicen los reinos y las noticias
std::string texto_de(int clase, int cual);
std::string texto_dialogo(int reino, int tema, int dato1);

// fichas.cpp
struct Worker;
class Firm;
void datos_de(int clase, int recno, std::vector<SimDato> &filas);
void plantas_de(std::vector<SimPlanta> &filas);
int lealtad_del_trabajador(Worker *trabajador, Firm *edificio);		// -1 si el 2D pone "N/D"
int meta_del_trabajador(Worker *trabajador, Firm *edificio);
int meta_del_jefe(Unit *jefe, Firm *edificio);
std::string nombre_con_nivel(int clase, int cual);
std::string texto_de_rotulo(int cual, int de);
const uint8_t *dibujo_de(int clase, int cual, int rango, int32_t *ancho, int32_t *alto);

// reportes.cpp
std::string reporte_de(int cual, int modo, int elegido);
std::string salon_de_este_final();
std::string salon_del_2d(const char *ruta);

// secretos.cpp
void secretos_olvidar();					// la partida es otra
void secretos_revisar();					// después de cada paso: si el espía murió o se fue, se cierra el informe
bool secretos_mirar(int espia, int cual);
int secretos_de(int cual);					// el reino al que se le está mirando ese reporte, o 0
int secretos_espia();
void secretos_de_un_espia(int espia, std::vector<SimSecreto> &filas);

// ordenes.cpp
int de_paso_por(int recno);				// consultas.cpp: ver SimApi::de_paso
bool sorteo_de_espia(int espia);			// si mirar un informe secreto lo delató

// textos.cpp
const char *texto_de_interfaz(const char *nombre);
std::string que_es_la_unidad(Unit *unidad);
const char *quien_sabe(int oficio);
std::string frase(int clase, int cual);
std::string nombre_del_boton(const char *codigo);		// de un botón del 2D
int orden_del_boton(const char *codigo);		// SIM_ORDEN_*, con su variante, como en nombre('b'); 0 si no es de una orden

// aprender.cpp
std::string enciclopedia_de(int clase, int cual);
std::string enciclopedia_foto(int clase, int cual);
std::string escenarios_de(const char *cual);
std::string escenario_foto(int cual);
bool es_escenario(const std::string &cual);
void escenario_empezar(const std::string &cual, const std::string &jugador);		// después de cargar su partida

std::string lecciones_de(const char *cual);
std::string paginas_en_texto(const char *cual);

// creditos.cpp: la página 1, 2, 3, 4 o 6 de los créditos del original
std::string creditos_de(int pagina);
std::string boton_de_la_pagina(int leccion, int pagina);
std::string leccion_codigo(int cual);
std::string leccion_partida(const std::string &codigo);
void leccion_empezar(const std::string &codigo);		// después de cargar su partida
int leccion_en_marcha(int32_t *pagina);
void leccion_pagina(int cual);

// guardar.cpp
void vista_dejar();
void vista_leer(int32_t *x, int32_t *y);
void minimapa_poner(int modo, bool en_el_suelo);
void minimapa_leer(int32_t *modo, int32_t *en_el_suelo);
const char *partida_guardar(const std::string &carpeta, const std::string &nombre, int x, int y);	// NULL si anduvo
const char *partida_guardar_sola(const std::string &carpeta, int x, int y);
std::string partida_nombre(const std::string &carpeta);
std::string partida_dice(const char *ruta);

// teclas.cpp
int grupo_de(Unit *unidad);
int32_t agrupar_a(int grupo, const int32_t *recnos, int cuantos);
const SimBuscado *buscado(int que, int clase, int recno, int desde);

// eventos.cpp
void eventos_empezar();
void sonido_al_caer(char clase, int cual, int x, int y);		// sonidos.cpp: lo que se oye cuando matan a uno de ésos ('S') o destruyen un edificio ('F')
void eventos_juntar();						// antes de vaciar la cola
void eventos_no_se_pudo(int orden, int motivo);
const SimEvento *eventos_sacar(int32_t *cantidad);
const char *nombre_de_sonido(int cual);
int numero_de_sonido_de(const char *nombre);

// sonidos.cpp
void sonidos_empezar(int voces);
void sonidos_juntar();						// antes de vaciar la cola
void sonidos_del_clima();					// después de cada paso
void sonidos_hablar(int que, int clase, int recno, int cual);
const SimSonido *sonidos_sacar(int x, int y, int giro, int libres, int32_t *cantidad);
extern int se_escucha_x, se_escucha_y;	// el casillero que se mira: de ahí sale qué tan lejos está cada sonido
const uint8_t *onda_de(const char *nombre, int32_t *largo);

// red.cpp: jugar con otras personas. Lo que sale de acá al juego, sólo desde adentro de proteger()
struct NewNationPara;
bool red_hay();			// esta biblioteca trae la red
bool red_viva();		// hay una partida en red en marcha: las órdenes viajan, en vez de entrar
bool red_abierta();		// o al menos una sala
int32_t red_abrir(const char *jugador);
int32_t red_crear_sala(const char *nombre, const char *clave);
int32_t red_entrar(int32_t cual, const char *direccion, const char *clave);
int32_t red_otra_clave(const char *clave);
void red_escuchar();
std::string red_lista(), red_en_la_sala(), red_dichos(), red_que_avisa();
int32_t red_pedir(const char *que, int32_t valor);
void red_ver_ajustes(SimAjustes *ajustes);
int32_t red_cambiar_ajustes(const SimAjustes &ajustes);
int32_t red_hablar(const char *texto);
const char *red_arrancar(NewNationPara *reinos, int *cuantos);		// por qué no se pudo, o NULL
void red_empezo(const NewNationPara *reinos, int cuantos);
bool red_se_puede_ir_a(int velocidad);		// si entra en lo que eligió quien creó la partida
bool red_toca(bool *mandar);		// si no está en pausa; y si lo que se ordene ahora sale en este cuadro
bool red_todos();		// llegó lo de todos, y ya entró: se puede dar el paso
void red_comparar();		// después del paso
void red_cerrar();
int32_t red_por_internet(int32_t papel, int32_t cual_soy, const char *nombre);		// después de red_abrir()
bool red_mirando();
int32_t red_faltan_pasos();
bool red_se_acabo();
int32_t red_entrada();
void red_surgir();
int32_t red_lugares();
void red_soltar();		// sin hacer andar nada del juego: para cuando falló
