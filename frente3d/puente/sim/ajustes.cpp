// Las opciones de una partida nueva: las cuatro hojas del menú del 2D (OGAMSING.cpp), sin sus botones. GPL-3.0-or-later.
//
// Las reglas son las del juego: qué cambia cada nivel lo dice Config::change_difficulty(), y cuánto vale el puntaje,
// Config::single_player_difficulty(). Acá sólo se pasa de un lado al otro.
#include "interno.h"

#include <OCONFIG.h>

#include <stdlib.h>
#include <string.h>

// Las que se guardan igual en los dos lados. Faltan dificultad y reinos, que el juego cuenta desde 0, y la latitud, que sale del terreno
#define IGUALES(X) \
	X(terreno, terrain_set) X(tierra, land_mass) \
	X(explorado, explore_whole_map) X(niebla, fog_of_war) \
	X(tesoro, start_up_cash) X(tesoro_rivales, ai_start_up_cash) X(agresividad, ai_aggressiveness) \
	X(fryhtans, monster_type) X(reinos_al_azar, random_start_up) \
	X(recursos, start_up_raw_site) X(recursos_cerca, start_up_has_mine_nearby) \
	X(pueblos, start_up_independent_town) X(resistencia, independent_town_resistance) \
	X(surgen_pueblos, new_independent_town_emerge) X(surgen_reinos, new_nation_emerge) X(sucesos, random_event_frequency) \
	X(meta_aliados, goal_allied_victory) X(meta_fryhtans, goal_destroy_monster) \
	X(meta_poblacion, goal_population_flag) X(cuanta_poblacion, goal_population) \
	X(meta_economia, goal_economic_score_flag) X(cuanta_economia, goal_economic_score) \
	X(meta_puntaje, goal_total_score_flag) X(cuanto_puntaje, goal_total_score) \
	X(meta_plazo, goal_year_limit_flag) X(cuantos_anios, goal_year_limit)

static const struct { const char *nombre; int32_t SimAjustes::*campo; int32_t desde, hasta; } todos[] =
{
#define SIM_AJUSTE(nombre, desde, hasta) { #nombre, &SimAjustes::nombre, desde, hasta },
	SIM_AJUSTES(SIM_AJUSTE)
#undef SIM_AJUSTE
};

short latitud_de(int terreno)
{
	static const short latitudes[3] = { 45, 70, 20 };		// las de OGAMSING: de ahí sale el clima
	return latitudes[terreno-1];
}

void ajustes_poner(const SimAjustes &a, Config &c)
{
	c.difficulty_level = a.dificultad-1;
	c.ai_nation_count = a.reinos-1;
#define X(nuestro, suyo) c.suyo = a.nuestro;
	IGUALES(X)
#undef X
	c.latitude = latitud_de(a.terreno);
	c.difficulty_rating = c.single_player_difficulty();
}

void ajustes_sacar(const Config &c, SimAjustes &a)
{
	a.dificultad = c.difficulty_level+1;
	a.reinos = c.ai_nation_count+1;
#define X(nuestro, suyo) a.nuestro = c.suyo;
	IGUALES(X)
#undef X
}

const char *ajustes_revisar(const SimAjustes &a)
{
	for( const auto &t : todos )
		if( a.*t.campo < t.desde || a.*t.campo > t.hasta )
			return t.nombre;
	return NULL;
}

void ajustes_con_nivel(SimAjustes *a, int32_t nivel)
{
	Config c;
	SimAjustes comunes;

	memset((void *) &c, 0, sizeof(c));		// no la del juego, que está en uso
	c.default_game_setting();
	ajustes_sacar(c, comunes);
	if( !a->dificultad )
		*a = comunes;
	for( const auto &t : todos )
		if( a->*t.campo < t.desde || a->*t.campo > t.hasta )
			a->*t.campo = comunes.*t.campo;
	if( nivel < 1 || nivel > OPTION_VERY_HARD+1 )
		return;
	ajustes_poner(*a, c);
	c.change_difficulty(nivel-1);
	ajustes_sacar(c, *a);
}

int32_t ajustes_dificultad(const SimAjustes *a)
{
	Config c;

	if( ajustes_revisar(*a) )
		return 0;
	memset((void *) &c, 0, sizeof(c));
	ajustes_poner(*a, c);
	return c.difficulty_rating;
}

// ------------------------------------------------------------------ en una grabación: "ajuste niebla=1"

static const char ADELANTE[] = "ajuste ";

std::string ajustes_en_texto(const SimAjustes &a)
{
	std::string s;
	for( const auto &t : todos )
		s += ADELANTE + std::string(t.nombre) + "=" + std::to_string(a.*t.campo) + "\n";
	return s;
}

bool ajustes_leer(const char *nombre, const char *valor, SimAjustes &a)
{
	if( strncmp(nombre, ADELANTE, strlen(ADELANTE)) )
		return false;
	for( const auto &t : todos )
		if( !strcmp(nombre+strlen(ADELANTE), t.nombre) )
		{
			a.*t.campo = atoi(valor);
			return true;
		}
	return false;
}
