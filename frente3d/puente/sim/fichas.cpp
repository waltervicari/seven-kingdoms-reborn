// Los números que muestra el panel del 2D para cada cosa, qué dice cada renglón, y cuánto ocupa cada edificio.
// GPL-3.0-or-later.
//
// Sólo lee. Cada función sigue a la del panel que copia, con su misma condición para mostrarse: Unit::disp_unit_info
// (OUNITIF), Town::disp_train_info (OTOWNIF), OF_FACTIF, OF_MINEIF, OF_MARKIF, OF_RESEIF, OF_WARIF, OF_HARBIF, OF_BASEIF,
// OU_CARAIF y OU_MARIF. "./sk probar puente" los compara, uno por uno, con lo que escribe el 2D en la partida de ejemplo.
#include "interno.h"

#include <ALL.h>
#include <gettext.h>
#include <COLCODE.h>
#include <IconInitial.h>
#include <OCONFIG.h>
#include <OFILE.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OF_BASE.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_MARK.h>
#include <OF_MINE.h>
#include <OF_RESE.h>
#include <OF_WAR.h>
#include <OGAME.h>
#include <OGODRES.h>
#include <OMISC.h>
#include <ONATION.h>
#include <ORACERES.h>
#include <ORAWRES.h>
#include <ORESX.h>
#include <OSKILL.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OU_CARA.h>
#include <OU_MARI.h>

#include <algorithm>

extern const char *producing_product_msg[];		// OF_FACTIF
extern const char *mining_raw_msg[];			// OF_MINEIF
extern const char *restocking_msg[];			// OF_MARKIF

static std::vector<SimDato> *salida;

static void poner(int cual, int forma, int valor = 0, int otro = 0, int de = 0)
{
	salida->push_back({ cual, forma, de, valor, otro });
}

static void poner_avance(int cual, int de, float hecho, float entero)
{
	float parte = entero > 0 ? hecho / entero : 0;
	poner(cual, SIM_FORMA_AVANCE, int(1000 * std::max(0.f, std::min(1.f, parte))), 1000, de);
}

// Info::disp_loyalty: sin plata para pagarles, todos van hacia 0
static int meta(int lealtad_meta, int reino)
{
	return nation_array[reino]->cash <= 0 ? 0 : lealtad_meta;
}

int lealtad_del_trabajador(Worker *w, Firm *f)
{
	if( !w->race_id || (w->town_recno && town_array[w->town_recno]->nation_recno != f->nation_recno) || !f->nation_recno )
		return -1;
	return w->loyalty();
}

int meta_del_trabajador(Worker *w, Firm *f)
{
	return lealtad_del_trabajador(w, f) < 0 ? -1 : meta(w->target_loyalty(f->firm_recno), f->nation_recno);
}

int meta_del_jefe(Unit *u, Firm *f)
{
	return f->nation_recno ? meta(u->target_loyalty, f->nation_recno) : u->target_loyalty;
}

static void carga(const short *materias, const short *productos)
{
	for( int i = 0; i < MAX_RAW; i++ )
		poner(SIM_ROTULO_CARGA, SIM_FORMA_NUMERO, materias[i], 0, i+1);
	for( int i = 0; i < MAX_PRODUCT; i++ )
		poner(SIM_ROTULO_CARGA, SIM_FORMA_NUMERO, productos[i], 0, MAX_RAW+i+1);
}

static void de_unidad(Unit *u)
{
	if( !u->should_show_info() )
		return;
	int clase = unit_res[u->unit_id]->unit_class;
	if( clase == UNIT_CLASS_CARAVAN )
		return carga(((UnitCaravan *) u)->raw_qty_array, ((UnitCaravan *) u)->product_raw_qty_array);
	if( clase == UNIT_CLASS_SHIP )
	{
		if( unit_res[u->unit_id]->carry_goods_capacity )
			carga(((UnitMarine *) u)->raw_qty_array, ((UnitMarine *) u)->product_raw_qty_array);
		return;
	}
	if( !u->race_id )
		return;

	Spy *espia = u->spy_recno && spy_array[u->spy_recno]->true_nation_recno == nation_array.player_recno ? spy_array[u->spy_recno] : NULL;
	if( u->rank_id != RANK_KING )
	{
		if( espia )
			poner(SIM_ROTULO_LEALTAD, SIM_FORMA_NUMERO, espia->spy_loyalty);
		else if( u->nation_recno )
			poner(SIM_ROTULO_LEALTAD, SIM_FORMA_META, u->loyalty, meta(u->target_loyalty, u->nation_recno));
	}
	poner(SIM_ROTULO_COMBATE, SIM_FORMA_NUMERO, u->skill.combat_level);
	if( u->skill.skill_id )
		poner(SIM_ROTULO_OFICIO, SIM_FORMA_NUMERO, u->skill.skill_level, 0, u->skill.skill_id);
	if( espia )
		poner(SIM_ROTULO_ESPIONAJE, SIM_FORMA_NUMERO, espia->spy_skill);
	if( !u->is_civilian() && u->rank_id != RANK_KING )
		poner(SIM_ROTULO_CONTRIBUCION, SIM_FORMA_NUMERO, u->nation_contribution);
}

static void de_pueblo(Town *t)
{
	if( t->rebel_recno )
		poner(SIM_ROTULO_REBELDES, SIM_FORMA_TEXTO);
	if( t->train_unit_recno && t->nation_recno == nation_array.player_recno )
	{
		Unit *u = unit_array[t->train_unit_recno];
		int dias = config.fast_build ? TOTAL_TRAIN_DAYS/2 : TOTAL_TRAIN_DAYS;
		poner_avance(SIM_ROTULO_ENTRENA, u->spy_recno && !u->skill.skill_id ? int(SKILL_SPYING) : u->skill.skill_id,
			sys.frame_count - t->start_train_frame_no, dias * FRAMES_PER_DAY);
	}
}

static void de_mercado(FirmMarket *m)
{
	if( nation_array.player_recno && !nation_array[m->nation_recno]->get_relation(nation_array.player_recno)->trade_treaty )
		return poner(SIM_ROTULO_SIN_COMERCIO, SIM_FORMA_TEXTO);
	for( int i = 0; i < MAX_MARKET_GOODS; i++ )
	{
		MarketGoods &g = m->market_goods_array[i];
		if( !g.raw_id && !g.product_raw_id )
			continue;
		int bien = g.raw_id ? g.raw_id : MAX_RAW + g.product_raw_id;
		poner(SIM_ROTULO_BIEN, SIM_FORMA_TEXTO, i+1, 0, bien);
		poner(SIM_ROTULO_DEPOSITO, SIM_FORMA_LUGAR, g.stock_qty, m->max_stock_qty, bien);
		poner(SIM_ROTULO_VENTAS, SIM_FORMA_PLATA, g.sales_365days(), 0, bien);
		poner(SIM_ROTULO_DEMANDA, SIM_FORMA_NUMERO, g.month_demand, 0, bien);
	}
	if( config.show_ai_info || m->own_firm() )
	{
		poner(SIM_ROTULO_INGRESO, SIM_FORMA_PLATA, m->income_365days());
		poner(SIM_ROTULO_REPONE, SIM_FORMA_NOMBRE, m->restock_type);
	}
}

static void de_edificio(Firm *f)
{
	if( f->under_construction )
		return poner(SIM_ROTULO_EN_OBRA, SIM_FORMA_TEXTO);
	if( f->firm_id == FIRM_MARKET )
		return de_mercado((FirmMarket *) f);
	if( !f->should_show_info() )
		return;
	switch( f->firm_id )
	{
	case FIRM_FACTORY:
	{
		FirmFactory *x = (FirmFactory *) f;
		poner(SIM_ROTULO_PRODUCE, SIM_FORMA_TEXTO, 0, 0, x->product_raw_id);
		poner(SIM_ROTULO_PRODUCCION, SIM_FORMA_NUMERO, x->production_30days());
		poner(SIM_ROTULO_MATERIA, SIM_FORMA_LUGAR, x->raw_stock_qty, x->max_raw_stock_qty);
		poner(SIM_ROTULO_TERMINADO, SIM_FORMA_LUGAR, x->stock_qty, x->max_stock_qty);
		break;
	}
	case FIRM_MINE:
	{
		FirmMine *x = (FirmMine *) f;
		poner(SIM_ROTULO_EXTRAE, SIM_FORMA_TEXTO, 0, 0, x->raw_id);
		if( !x->raw_id )
			break;
		poner(SIM_ROTULO_PRODUCCION, SIM_FORMA_NUMERO, x->production_30days());
		poner(SIM_ROTULO_EXTRAIDO, SIM_FORMA_LUGAR, x->stock_qty, x->max_stock_qty);
		poner(SIM_ROTULO_RESERVA, SIM_FORMA_NUMERO, x->reserve_qty);
		break;
	}
	case FIRM_RESEARCH:
	{
		FirmResearch *x = (FirmResearch *) f;
		if( x->tech_id )
			poner_avance(SIM_ROTULO_INVESTIGA, x->tech_id, tech_res[x->tech_id]->get_progress(f->nation_recno), 100);
		break;
	}
	case FIRM_WAR_FACTORY:
	{
		FirmWar *x = (FirmWar *) f;
		if( x->build_unit_id )
			poner_avance(SIM_ROTULO_FABRICA, x->build_unit_id, x->build_progress_days
				+ (float) (sys.frame_count - x->last_process_build_frame_no) / FRAMES_PER_DAY * (float) (f->worker_count*6 + f->productivity/2) / 100,
				unit_res[x->build_unit_id]->build_days);
		break;
	}
	case FIRM_HARBOR:
	{
		FirmHarbor *x = (FirmHarbor *) f;
		if( x->build_unit_id && f->nation_recno == nation_array.player_recno )
			poner_avance(SIM_ROTULO_FABRICA, x->build_unit_id, sys.frame_count - x->start_build_frame_no,
				(float) unit_res[x->build_unit_id]->build_days * FRAMES_PER_DAY);
		break;
	}
	case FIRM_BASE:
		poner_avance(SIM_ROTULO_ORACION, god_res[((FirmBase *) f)->god_id]->unit_id, ((FirmBase *) f)->pray_points, MAX_PRAY_POINTS);
		break;
	}
}

void datos_de(int clase, int recno, std::vector<SimDato> &filas)
{
	salida = &filas;
	if( !foto_a_la_vista(clase, recno) && !(clase == 'u' && de_paso_por(recno)) )
		return;
	if( clase == 'u' )
		de_unidad((Unit *) unit_array.get_ptr(recno));
	if( clase == 'p' )
		de_pueblo(town_array[recno]);
	if( clase == 'e' )
		de_edificio(firm_array[recno]);
}

void plantas_de(std::vector<SimPlanta> &filas)
{
	filas.push_back({ 0, STD_TOWN_LOC_WIDTH, STD_TOWN_LOC_HEIGHT });
	for( int t = 1; t <= MAX_FIRM_TYPE; t++ )
		filas.push_back({ t, firm_res[t]->loc_width, firm_res[t]->loc_height });
}

// ------------------------------------------------------------------ qué dicen

static std::string con_nivel(const char *nombre, int nivel)
{
	std::string s = texto_limpio(nombre);
	return nivel > 1 ? s + " " + misc.roman_number(nivel) : s;
}

std::string nombre_con_nivel(int clase, int cual)
{
	int reino = nation_array.player_recno;
	if( clase == 'a' && cual >= 1 && cual <= MAX_UNIT_TYPE )
	{
		bool arma = unit_res[cual]->unit_class == UNIT_CLASS_WEAPON;
		return con_nivel(_(unit_res[cual]->name), arma && reino ? unit_res[cual]->get_nation_tech_level(reino) : 0);
	}
	if( clase == 'i' && cual >= 1 && cual <= tech_res.tech_count )
		return con_nivel(tech_res[cual]->tech_des(), reino ? tech_res[cual]->get_nation_tech_level(reino)+1 : 0);
	return "";
}

std::string nombre_de_bien(int cual)
{
	if( cual >= 1 && cual <= MAX_RAW )
		return texto_limpio(_(raw_res[cual]->name));
	return cual > MAX_RAW && cual <= MAX_RAW+MAX_PRODUCT ? texto_limpio(raw_res.product_name(cual-MAX_RAW)) : "";
}

std::string texto_de_rotulo(int cual, int de)
{
	switch( cual )
	{
	case SIM_ROTULO_LEALTAD:		return texto_limpio(_("Loyalty"));
	case SIM_ROTULO_COMBATE:		return texto_limpio(_("Combat"));
	case SIM_ROTULO_ESPIONAJE:		return texto_limpio(_("Spying"));
	case SIM_ROTULO_CONTRIBUCION:	return texto_limpio(_("Contribution"));
	case SIM_ROTULO_OFICIO:
	case SIM_ROTULO_ENTRENA:		return texto_de('h', de);
	case SIM_ROTULO_PRODUCE:		return de >= 1 && de <= MAX_RAW ? texto_limpio(_(producing_product_msg[de-1])) : "";
	case SIM_ROTULO_EXTRAE:			return texto_limpio(de >= 1 && de <= MAX_RAW ? _(mining_raw_msg[de-1]) : _("No Natural Resources"));
	case SIM_ROTULO_PRODUCCION:		return texto_limpio(_("Monthly Production"));
	case SIM_ROTULO_MATERIA:		return texto_limpio(_("Raw Material Stock"));
	case SIM_ROTULO_TERMINADO:		return texto_limpio(_("Product Stock"));
	case SIM_ROTULO_EXTRAIDO:		return texto_limpio(_("Mined Stock"));
	case SIM_ROTULO_RESERVA:		return texto_limpio(_("Untapped Reserve"));
	case SIM_ROTULO_BIEN:
	case SIM_ROTULO_CARGA:			return nombre_de_bien(de);
	case SIM_ROTULO_DEPOSITO:		return texto_limpio(_("Stock"));
	case SIM_ROTULO_VENTAS:			return texto_limpio(_("Sales"));
	case SIM_ROTULO_DEMANDA:		return texto_limpio(_("Demand"));
	case SIM_ROTULO_INGRESO:		return texto_limpio(_("Yearly Income"));
	case SIM_ROTULO_REPONE:			return texto_limpio(de >= 1 && de <= 4 ? _(restocking_msg[de-1]) : _("Restock From"));
	case SIM_ROTULO_SIN_COMERCIO:	return texto_limpio(_("You're not permitted to trade with this market."));
	case SIM_ROTULO_INVESTIGA:		return nombre_con_nivel('i', de);
	case SIM_ROTULO_FABRICA:		return nombre_con_nivel('a', de);
	case SIM_ROTULO_ORACION:		return texto_de('t', de);
	case SIM_ROTULO_EN_OBRA:		return texto_limpio(_("Under Construction"));
	case SIM_ROTULO_REBELDES:		return texto_limpio(_("Controlled by Rebels"));
	}
	return "";
}

// ------------------------------------------------------------------ dibujos del 2D

// De I_ICON.RES, que en el 2D es image_icon. A los de recoger todo o nada el 2D les escribe encima la inicial, en el idioma elegido
static const char *icono(const char *nombre, int inicial = 0)		// inicial: 1 la de todo, 2 la de nada
{
	static ResourceIdx archivo;
	static std::vector<char> copia;
	if( !archivo.init_flag )
		archivo.init(DIR_RES "I_ICON.RES", 1, 0);
	const char *b = archivo.read(nombre);
	if( !b || !inicial )
		return b;
	const short *medidas = (const short *) b;
	copia.assign(b, b + 2*sizeof(short) + medidas[0]*medidas[1]);
	write_pick_initial(copia.data(), inicial == 1);
	return copia.data();
}

// El del botón que construye ese edificio, de I_BUTTON.RES, sin el borde ni el lugar del nombre. Como put_bitmap_trans_remap_decompress(): viene comprimido, y
// los colores del reino se cambian por los del jugador
static const char *edificio_del_boton(int tipo, int raza)
{
	enum { BORDE = 2, ANCHO = 64 };
	static ResourceIdx archivo;
	static std::vector<char> copia;
	if( !archivo.init_flag )
		archivo.init(DIR_RES "I_BUTTON.RES", 1, 0);
	std::string nombre = "F-" + std::to_string(tipo) + (tipo == FIRM_BASE ? "-" + std::to_string(raza) : "");
	const char *b = archivo.read(nombre.c_str());
	if( !b )
		return NULL;
	const short *medidas = (const short *) b;
	const uint8_t *p = (const uint8_t *) b + 2*sizeof(short), *colores = (const uint8_t *) game.get_color_remap_table(nation_array.player_recno, 0);
	std::vector<char> entero;
	while( entero.size() < size_t(medidas[0]*medidas[1]) )
	{
		uint8_t c = colores[*p++];
		int cuantos = c < MIN_TRANSPARENT_CODE ? 1 : c == MANY_TRANSPARENT_CODE ? *p++ : 256-c;
		entero.insert(entero.end(), cuantos, c < MIN_TRANSPARENT_CODE ? c : TRANSPARENT_CODE);
	}
	short recorte[2] = { ANCHO, short(medidas[1] - 2*BORDE) };
	copia.assign((const char *) recorte, (const char *) (recorte+2));
	for( int y = BORDE; y < medidas[1]-BORDE; y++ )
		copia.insert(copia.end(), entero.begin() + y*medidas[0] + BORDE, entero.begin() + y*medidas[0] + BORDE+ANCHO);
	return copia.data();
}

// En RGBA. b: ancho, alto y un byte por punto; transparente: el color que no se pinta, o -1
static const uint8_t *pintar(const char *b, const uint8_t *paleta, int transparente, int32_t *ancho, int32_t *alto)
{
	static std::vector<uint8_t> puntos;
	const short *medidas = (const short *) b;
	const uint8_t *p = (const uint8_t *) b + 2*sizeof(short);
	*ancho = medidas[0];
	*alto = medidas[1];
	puntos.resize(*ancho * *alto * 4);
	for( int i = 0; i < *ancho * *alto; i++ )
	{
		const uint8_t *color = paleta + p[i]*3;
		puntos[i*4] = color[0];
		puntos[i*4+1] = color[1];
		puntos[i*4+2] = color[2];
		puntos[i*4+3] = p[i] == transparente ? 0 : 255;
	}
	return puntos.data();
}

// IMGbltTransDecompress: un byte desde 0xF8 son varios puntos transparentes; 0xF8 trae cuántos en el que sigue
static std::vector<uint8_t> descomprimir(const char *b)
{
	const short *medidas = (const short *) b;
	const uint8_t *p = (const uint8_t *) b + 2*sizeof(short);
	std::vector<uint8_t> puntos;
	while( puntos.size() < size_t(medidas[0]*medidas[1]) )
		if( *p < 0xF8 )
			puntos.push_back(*p++);
		else
		{
			int cuantos = *p == 0xF8 ? p[1] : 0x100 - *p;
			p += *p == 0xF8 ? 2 : 1;
			puntos.insert(puntos.end(), cuantos, 255);
		}
	return puntos;
}

// Button3D::paint, sin apretar: el fondo de los de la derecha y, en el medio, su dibujo
static const uint8_t *boton_del_2d(const std::string &codigo, int32_t *ancho, int32_t *alto)
{
	static ResourceIdx botones;
	if( codigo.empty() )
		return NULL;
	if( !botones.init_flag )
		botones.init(DIR_RES "I_BUTTON.RES", 1, 0);
	const char *fondo = botones.read("BUTUP_A"), *dibujo = botones.read(codigo.c_str());
	if( !fondo || !dibujo )
		return NULL;
	const short *de_fondo = (const short *) fondo, *de_dibujo = (const short *) dibujo;
	std::vector<uint8_t> puntos = descomprimir(fondo), encima = descomprimir(dibujo);
	for( int y = 0; y < de_dibujo[1]; y++ )
		for( int x = 0; x < de_dibujo[0]; x++ )
			if( encima[y*de_dibujo[0] + x] != 255 )
				puntos[(y + (de_fondo[1]-de_dibujo[1])/2) * de_fondo[0] + x + (de_fondo[0]-de_dibujo[0])/2] = encima[y*de_dibujo[0] + x];
	std::vector<char> todo(fondo, fondo + 2*sizeof(short));
	todo.insert(todo.end(), puntos.begin(), puntos.end());
	return pintar(todo.data(), paleta_del_juego(), 255, ancho, alto);
}

static std::vector<char> leer_imagen(const std::string &ruta)
{
	std::vector<char> todo;
	File archivo;
	if( !ruta.empty() && archivo.file_open(ruta.c_str(), 0) )		// la vacía sería la carpeta de los datos
	{
		todo.resize(archivo.file_size());
		archivo.file_read(todo.data(), todo.size());
		archivo.file_close();
	}
	return todo;
}

// Una foto con su propia paleta, como en VgaUtil::disp_image_file(): ahí el 255 es un color como los demás. ruta: sin la extensión
static const uint8_t *lamina(const std::string &ruta, int32_t *ancho, int32_t *alto)
{
	enum { ENCABEZADO = 8 };		// de un .COL
	std::vector<char> imagen = leer_imagen(ruta + ".ICN"), paleta = leer_imagen(ruta + ".COL");
	const short *medidas = (const short *) imagen.data();
	if( imagen.size() < 2*sizeof(short) || imagen.size() < 2*sizeof(short) + medidas[0]*medidas[1] || paleta.size() < ENCABEZADO + 256*3 )
		return NULL;
	return pintar(imagen.data(), (const uint8_t *) paleta.data() + ENCABEZADO, -1, ancho, alto);
}

// La que elige Game::show_game_end()
static const uint8_t *lamina_del_final(int32_t *ancho, int32_t *alto)
{
	const GameResult &r = game.result;
	return r.retire_flag ? NULL : lamina(std::string(DIR_IMAGE) + (r.player_won ? race_res[r.race_id]->code : "LOSEGAME"), ancho, alto);
}

const uint8_t *dibujo_de(int clase, int cual, int rango, int32_t *ancho, int32_t *alto)
{
	const char *b = NULL;

	if( clase == 'L' )
		return lamina_del_final(ancho, alto);
	if( clase == 'E' )
	{
		std::string ruta = enciclopedia_foto(cual/100, cual%100);
		return ruta.empty() ? NULL : lamina(ruta, ancho, alto);
	}
	if( clase == 'S' )		// el fondo de esas pantallas tiene la paleta de siempre, y el 255 es un color
	{
		std::vector<char> imagen = leer_imagen(escenario_foto(cual));
		return imagen.empty() ? NULL : pintar(imagen.data(), paleta_del_juego(), -1, ancho, alto);
	}
	if( clase == 'T' )
	{
		static ResourceIdx carteles;
		if( !carteles.init_flag )
			carteles.init(DIR_RES "TUT_PICT.RES", 1, 0);
		std::string leccion = leccion_codigo(cual);
		b = leccion.empty() ? NULL : carteles.read(leccion.c_str());
		return b ? pintar(b, paleta_del_juego(), -1, ancho, alto) : NULL;
	}
	if( clase == 'B' )
		return boton_del_2d(boton_de_la_pagina(cual/100, cual%100), ancho, alto);

	if( clase == 't' && cual >= 1 && cual <= MAX_UNIT_TYPE )
		b = unit_res[cual]->get_large_icon_ptr(rango);
	if( clase == 'x' && cual >= 1 && cual <= tech_res.tech_count )
		b = tech_res[cual]->tech_large_icon();
	if( clase == 'g' && cual >= 1 && cual <= MAX_RAW+MAX_PRODUCT )
		b = cual <= MAX_RAW ? raw_res.small_raw_icon(cual) : raw_res.small_product_icon(cual-MAX_RAW);
	if( clase == 'z' && cual >= 1 && cual <= MAX_RACE )
		b = race_res[cual]->icon_bitmap_ptr;
	if( clase == 'f' && cual >= 1 && cual <= MAX_FIRM_TYPE )
		b = edificio_del_boton(cual, rango);
	if( clase == 'a' )
		b = cual ? icono("AUTOPICK", 1) : icono("NOPICK", 2);
	if( clase == 'o' && ((cual >= 1 && cual <= MAX_SKILL) || cual == SIM_OFICIO_GENERAL || cual == SIM_OFICIO_REY) )
		b = icono(cual == SIM_OFICIO_REY ? "U_KING" : cual == SIM_OFICIO_GENERAL ? "U_GENE" : (std::string("U_") + Skill::skill_code_array[cual-1]).c_str());
	return b ? pintar(b, paleta_del_juego(), 255, ancho, alto) : NULL;		// 255: el que put_bitmap_trans no pinta
}
